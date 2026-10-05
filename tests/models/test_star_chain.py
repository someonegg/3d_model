"""Star chain geometry and static assembly with dual-arm locking caps."""
import importlib.util
from pathlib import Path
import unittest

SOURCE = Path(__file__).resolve().parents[2] / 'models/star-chain-fdm/src'


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, SOURCE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


geometry = load('star_chain_geometry', 'geometry.py')


class StarChainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = geometry.parameters()
        cls.parts = geometry.parts(cls.p)

    def test_link_solids(self):
        for name, part in self.parts.items():
            with self.subTest(name=name):
                mesh = geometry.mesh(part)
                self.assertTrue(mesh.is_volume)
                self.assertEqual(len(mesh.split()), 1)
                self.assertAlmostEqual(mesh.bounds[0, 2], 0)

    def test_straight_lengths(self):
        for key, length in [('closed', 229), ('straight', 284)]:
            rows = geometry.states(self.p)[key]
            self.assertEqual(len(rows), 11)
            bounds = [self.parts[name].transform(matrix[:3]).bounding_box()
                      for _, name, matrix in rows]
            self.assertAlmostEqual(max(b[3] for b in bounds) - min(b[0] for b in bounds),
                                   length, delta=.01)

    def test_closed_guide_clearance(self):
        rows = geometry.pose(self.p)
        slide = self.parts['bridge'].transform(rows[1][2][:3])
        for sign in (-1, 1):
            for offset in (.29, .31):
                moved = slide.translate((0, sign * offset, 0))
                overlap = (self.parts['handle'] ^ moved).volume()
                self.assertEqual(overlap > .001, offset > self.p['clearance_mm'])

    def test_locked_cap_retains_slide_at_zero_and_ninety_degrees(self):
        slide = self.parts['bridge'].translate((-self.p['stroke_mm'] / 2, 0, 0))
        seat = geometry.pose(self.p)[6][2]
        cap = self.parts['cap'].transform(seat[:3])
        for angle in (0, 90):
            # Lift past the cap seat while still below the flared ears.
            plate = slide.rotate((0, 0, angle)).translate((0, 0, 4.2))
            self.assertLess((self.parts['handle'] ^ plate).volume(), .001)
            self.assertGreater((cap ^ plate).volume(), .001)
