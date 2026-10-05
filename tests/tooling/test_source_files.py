import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import trimesh
from tools.model_library.building import build
from tools.model_library.publication import catalog
from tools.model_library.resources import output_directory, source_files


class SourceFileTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[2] / 'tmp/tests'
        root.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(self.temp.cleanup)
        self.library = Path(self.temp.name)
        self.directory = self.library / 'models/example'
        self.directory.mkdir(parents=True)
        self.model = dict(id='example', name='test', description='test', purpose='print', units='mm', up='Z',
                          variants=[dict(id='main', name='main', file='mesh.stl')],
                          preview='preview.png', readme='README.md', build='build.py',
                          inputs=['build.py'], publish=[{'from':'source', 'path':'notes.md'}])
        (self.directory / 'model.json').write_text(json.dumps(self.model))
        (self.directory / 'build.py').write_text('# fixture')
        (self.directory / 'README.md').write_text('readme')
        (self.directory / 'notes.md').write_text('notes')
        self.calls = 0

    def generate(self, script, directory, output):
        self.calls += 1
        trimesh.creation.box().export(output / 'mesh.stl')
        (output / 'preview.png').write_bytes(b'preview')

    def run_build(self, **kwargs):
        with patch('tools.model_library.building.run_model', side_effect=self.generate):
            return build(self.directory, self.model, **kwargs)

    def save_model(self):
        (self.directory / 'model.json').write_text(json.dumps(self.model))

    def test_copy_and_recover_corruption(self):
        self.run_build()
        output = output_directory(self.directory)
        geometry = (output / 'validation.json').read_bytes()
        self.assertEqual((output / 'README.md').read_text(), 'readme')
        self.assertEqual((output / 'notes.md').read_text(), 'notes')
        for name in ('notes.md', 'README.md'):
            (output / name).write_text('broken')
            with self.assertRaises(ValueError):
                catalog(self.library, strict=True)
            self.assertTrue(self.run_build())
            self.assertEqual((output / 'validation.json').read_bytes(), geometry)
        self.assertEqual(self.calls, 1)

    def test_configuration_changes_remove_only_recorded_products(self):
        self.run_build()
        output = output_directory(self.directory)
        (output / 'unrelated.txt').write_text('retain')
        self.model['publish'] = []
        self.save_model()
        self.assertTrue(self.run_build())
        self.assertFalse((output / 'notes.md').exists())
        self.assertEqual((output / 'unrelated.txt').read_text(), 'retain')
        self.assertEqual(self.calls, 1)
        self.model['publish'] = [{'from': 'source', 'path': 'notes.md'}]
        self.save_model()
        self.assertTrue(self.run_build())
        self.assertEqual(self.calls, 1)

    def test_copy_failure_and_changing_inputs_preserve_previous_output(self):
        self.run_build()
        output = output_directory(self.directory)
        before = {p.name: p.read_bytes() for p in output.iterdir()}
        (self.directory / 'notes.md').write_text('changed')
        import shutil
        original = shutil.copy2
        def changing_copy(src, dst, *args, **kwargs):
            result = original(src, dst, *args, **kwargs)
            if Path(src) == self.directory / 'notes.md':
                Path(src).write_text('changed again')
            return result
        with patch('tools.model_library.building.shutil.copy2', side_effect=changing_copy):
            with self.assertRaisesRegex(ValueError, '输入已改变'):
                self.run_build()
        self.assertEqual({p.name: p.read_bytes() for p in output.iterdir()}, before)
        with patch('tools.model_library.building.shutil.copy2', side_effect=OSError('copy failed')):
            with self.assertRaises(OSError):
                self.run_build()
        self.assertEqual({p.name: p.read_bytes() for p in output.iterdir()}, before)

    def test_reject_invalid_copies(self):
        for item in ({'from': 'source', 'path': '../notes.md'},
                     {'from': 'source', 'path': 'mesh.stl'},
                     {'from': 'source', 'path': 'preview.png'},
                     {'from': 'source', 'path': 'README.md'},
                     {'from': 'output', 'path': 'notes.md'},
                     {'from': 'source', 'path': 'src/private.md'}):
            with self.subTest(item=item):
                self.model['publish'] = [item]
                with self.assertRaises(ValueError):
                    source_files(self.directory, self.model)

    def test_copied_file_as_geometry_input(self):
        self.run_build()
        (self.directory / 'notes.md').write_text('new notes')
        self.assertTrue(self.run_build())
        self.assertEqual(self.calls, 1)
        self.model['inputs'].append('notes.md')
        self.save_model()
        self.assertTrue(self.run_build())
        (self.directory / 'notes.md').write_text('geometry input changed')
        self.assertTrue(self.run_build())
        self.assertEqual(self.calls, 3)

    def test_nested_image_copy_and_readme_path_change(self):
        self.model['publish'] = [{'from': 'source', 'path': 'docs/image.png'}]
        (self.directory / 'docs').mkdir()
        (self.directory / 'docs/image.png').write_bytes(b'image')
        self.save_model()
        self.run_build()
        output = output_directory(self.directory)
        self.assertEqual((output / 'docs/image.png').read_bytes(), b'image')
        (self.directory / 'docs/guide.md').write_text('new readme')
        self.model['readme'] = 'docs/guide.md'
        self.save_model()
        self.assertTrue(self.run_build())
        self.assertEqual((output / 'docs/guide.md').read_text(), 'new readme')
        self.assertFalse((output / 'README.md').exists())
        self.assertEqual(self.calls, 1)

    def test_internal_reports_and_metadata_never_enter_public_assets(self):
        from tools.model_library.resources import published_assets
        for name in ('detail-validation.json', 'assembly.json', 'geometry.json',
                     'nested/validation.json', 'build-report.pdf', 'src/preview.png'):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, '内部'):
                    published_assets(self.directory, self.model | {'publish': [name]}, strict=False)
