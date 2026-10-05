"""Build the plate, individual parts and display poses."""
import json
import os
from pathlib import Path

import numpy as np
import trimesh

from geometry import ORDER, mesh, parameters, parts, states
from preview import display, preview


def pack(entries, gap=5, max_width=220):
    """Deterministic shelf packing; each item is an independently closed part."""
    x, y, row_height = 0., 0., 0.
    plate, records = [], []
    for label, name, m in entries:
        width, height = m.extents[:2]
        if x and x + width > max_width:
            x, y, row_height = 0., y + row_height + gap, 0.
        translation = np.array([x, y, 0.]) - m.bounds[0]
        placed = m.copy()
        placed.apply_translation(translation)
        plate.append(placed)
        records.append(dict(id=label, part=name, translation_mm=translation.tolist(),
                            bounds_mm=placed.bounds.tolist()))
        x += width + gap
        row_height = max(row_height, height)
    return trimesh.util.concatenate(plate), records


def main():
    out = Path(os.environ['MODEL_OUTPUT_DIR'])
    out.mkdir(parents=True, exist_ok=True)
    p = parameters()
    meshes = {name: mesh(value) for name, value in parts(p).items()}
    for name, part in meshes.items():
        part.export(out / f'{name}.stl')
    plate, layout = pack([(f'{name}-{i}', name, meshes[name])
                          for i, name in enumerate(ORDER, 1)])
    plate.export(out / 'all-parts.stl')
    poses = states(p)
    for name, rows in poses.items():
        display(out, name + '.glb', meshes, rows)
    preview(out, meshes, poses)
    data = dict(parameters=p, counts={k: ORDER.count(k) for k in meshes}, layout=layout)
    (out / 'geometry.json').write_text(json.dumps(data, indent=2) + '\n')


if __name__ == '__main__':
    main()
