"""Mesh integrity of STL parts after print plate placement."""
import importlib.util
import io
from pathlib import Path
import unittest

import numpy as np
import trimesh

SOURCE = Path(__file__).resolve().parents[2] / 'models/retractable-shuriken-fdm/src'


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, SOURCE / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


geometry = load('shuriken_geometry', 'geometry.py')
class RetractableShurikenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = geometry.make_parts()

    def test_stl_remains_closed_after_plate_translation(self):
        for name, part in self.parts.items():
            mesh, _ = geometry.print_mesh(part, name)
            mesh.apply_translation([128.123, 125.678, 0])
            raw = trimesh.load(io.BytesIO(mesh.export(file_type='stl')), file_type='stl', process=False)
            vertices, inverse = np.unique(raw.vertices, axis=0, return_inverse=True)
            result = trimesh.Trimesh(vertices, inverse[raw.faces], process=False)
            self.assertTrue(result.is_watertight, name)
            self.assertTrue(result.is_winding_consistent, name)
            self.assertTrue(np.all(result.area_faces > 1e-12), name)
