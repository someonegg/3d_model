import unittest
from tools.fidget.geometry import make_parts
from tools.fidget.verify import clear


class KeyboardTests(unittest.TestCase):
    def test_square_guide(self):
        parts = make_parts(dict(square=True, travel=2.0, clearance=0.4))
        clear(parts["shell"], parts["keycap"])
        clear(parts["shell"], parts["base"])
