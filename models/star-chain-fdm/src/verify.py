"""Check printed layout, static assembly and nominal clearances."""
import itertools
import json
import os
from pathlib import Path

import numpy as np
import trimesh

from geometry import solid, states


def require_clear(a, b, label, tolerance=.002):
    volume = max(0., (a ^ b).volume())
    assert volume <= tolerance, f'{label}: {volume:.6f} mm3 interference'
    return volume


def check_plate(out, filename, rows, printed):
    plate = trimesh.load(out / filename, force='mesh')
    chunks = list(plate.split(only_watertight=False))
    assert len(chunks) == len(rows), filename
    assert max(plate.extents[:2]) <= 220.001 and plate.extents[2] < 14
    for row in rows:
        expected = printed[row['part']].copy()
        expected.apply_translation(row['translation_mm'])
        found = min(chunks, key=lambda m: np.linalg.norm(m.bounds - expected.bounds))
        np.testing.assert_allclose(found.bounds, expected.bounds, atol=3e-5)
        assert abs(found.volume - expected.volume) < .02
        chunks.remove(found)
    for a, b in itertools.combinations(plate.split(), 2):
        gap = np.maximum(b.bounds[0, :2] - a.bounds[1, :2], a.bounds[0, :2] - b.bounds[1, :2])
        assert max(gap) >= 4.999, f'{filename}: crowded layout'
    return dict(file=filename, components=len(rows), bounds_mm=plate.bounds.tolist())


def main():
    out = Path(os.environ['MODEL_OUTPUT_DIR'])
    data = json.loads((out / 'geometry.json').read_text())
    p = data['parameters']
    printed, solids = {}, {}
    for name in data['counts']:
        m = trimesh.load(out / f'{name}.stl', force='mesh')
        assert m.is_volume and len(m.split()) == 1, name
        assert abs(m.bounds[0, 2]) < 2e-5, f'{name}: off bed'
        printed[name] = m.copy()
        assert m.nondegenerate_faces().all()
        solids[name] = solid(m)
    check_plate(out, 'all-parts.stl', data['layout'], printed)
    lengths = {}
    for key, rows in states(p).items():
        placed = [(label, solids[name].transform(matrix[:3])) for label, name, matrix in rows]
        for (la, a), (lb, b) in itertools.combinations(placed, 2):
            require_clear(a, b, f'{key}/{la}/{lb}')
        bounds = [part.bounding_box() for _, part in placed]
        lengths[key] = max(b[3] for b in bounds) - min(b[0] for b in bounds)
    assert 0 < p['clearance_mm'] < 2.8
    overlap = p['cap_diameter_mm'] / 2 - (p['post_radius_mm'] + p['clearance_mm'])
    assert overlap > p['clearance_mm'] + p['socket_clearance_mm'] > 0
    report = dict(cap_overlap_mm=overlap, socket_clearance_mm=p['socket_clearance_mm'],
                  span_x_mm=lengths, side_clearance_mm=p['clearance_mm'])
    (out / 'detail-validation.json').write_text(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
