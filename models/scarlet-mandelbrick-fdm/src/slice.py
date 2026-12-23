from pathlib import Path

from tools.slicing import slice_four_color

if __name__ == '__main__':
    slice_four_color(Path(__file__).resolve().parents[1], 'scarlet-mandelbrick')
