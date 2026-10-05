"""Check static fit and nominal guide clearance."""

import json
import os
from itertools import combinations
from pathlib import Path
import manifold3d as mf
import numpy as np
import trimesh
from .geometry import (
    CAP_BASE_Z,
    PAD_HEIGHT,
    PAD_RECT,
    PAD_Z,
    disk,
    make_parts,
    mesh_of,
    rect,
    slab,
)


def clear(a, b):
    overlap = (a ^ b).volume()
    assert overlap < 0.0001, overlap


def solid_of(mesh):
    result = mf.Manifold(
        mf.Mesh(
            np.asarray(mesh.vertices, dtype=np.float32),
            np.asarray(mesh.faces, dtype=np.uint32),
        )
    )
    assert result.status() == mf.Error.NoError
    return result


def main(p):
    out = Path(os.environ["MODEL_OUTPUT_DIR"])
    expected_parts = make_parts(p)
    expected_meshes = {n: mesh_of(v) for n, v in expected_parts.items()}
    rows = json.loads((out / "assembly.json").read_text())["parts"]
    parts = {}
    for row in rows:
        mesh = trimesh.load(out / row["file"])
        assert mesh.is_volume and mesh.body_count == 1 and abs(mesh.bounds[0, 2]) < 1e-5
        mesh.apply_transform(np.linalg.inv(row["assembly_to_print"]))
        assert abs(mesh.volume - expected_meshes[row["id"]].volume) < 0.01
        parts[row["id"]] = solid_of(mesh)

    plate = trimesh.load(out / "all-parts.stl", force="mesh")
    chunks = list(plate.split(only_watertight=False))
    assert len(chunks) == len(rows)
    for a, b in combinations(chunks, 2):
        gap = np.maximum(b.bounds[0, :2] - a.bounds[1, :2], a.bounds[0, :2] - b.bounds[1, :2])
        assert max(gap) > 1.0, "all-parts.stl layout overlap"

    for a, b in combinations(parts, 2):
        if {a, b} == {"keycap", "cartridge"}:
            # Only the two preloaded spring pads may overlap the cap.
            pad = rect(*PAD_RECT)
            preload = PAD_Z + PAD_HEIGHT - CAP_BASE_Z
            pads = slab(pad + pad.rotate(180), CAP_BASE_Z, preload)
            contact = parts[a] ^ parts[b]
            assert (contact - pads).volume() < 0.001
            assert (pads - contact).volume() < 0.001
        else:
            clear(parts[a], parts[b])

    gap = p["clearance"]
    assert gap > 0
    face = rect(18, 18).offset(3, circular_segments=64) if p["square"] else disk(13)
    guide_band = slab(face.offset(gap - 0.001, circular_segments=64), 13.4, 7)
    clear(parts["shell"], guide_band)
    cap_in_guide = parts["keycap"] ^ slab(disk(22), 13.4, 7)
    assert (cap_in_guide - slab(face.offset(0.001, circular_segments=64), 13.4, 7)).volume() < 0.001
    report = dict(scope="basic", guide_clearance_mm=gap, parts=len(parts))
    (out / "detail-validation.json").write_text(json.dumps(report, indent=2) + "\n")
