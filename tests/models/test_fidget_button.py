import json
from pathlib import Path
import unittest
from tools.fidget.geometry import make_parts, printing


def parameters(name):
    return json.loads(
        (
            Path(__file__).resolve().parents[2] / "models" / name / "parameters.json"
        ).read_text()
    )


class ButtonTests(unittest.TestCase):
    def test_shared_parts(self):
        round_parts, square_parts = [
            make_parts(parameters(n))
            for n in ("fidget-button-fdm", "keyboard-fidget-fdm")
        ]
        for name in ("base", "cartridge"):
            self.assertAlmostEqual((round_parts[name] - square_parts[name]).volume(), 0)
            self.assertAlmostEqual((square_parts[name] - round_parts[name]).volume(), 0)
        for parts in (round_parts, square_parts):
            for name, part in parts.items():
                mesh, _ = printing(part, name)
                self.assertTrue(mesh.is_volume)
                self.assertEqual(mesh.body_count, 1)
                self.assertAlmostEqual(mesh.bounds[0, 2], 0)
