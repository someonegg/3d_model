"""Check exported geometry and static assembly dimensions."""
import itertools
import json
import os
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

from geometry import P, WING_Z, LID_Z, box


def load_mesh(path):
    source = trimesh.load(path, force='mesh', process=False)
    # Exact welding only. No face deletion, hole filling or other repair.
    vertices, inverse = np.unique(source.vertices, axis=0, return_inverse=True)
    mesh = trimesh.Trimesh(vertices, inverse[source.faces], process=False)
    assert mesh.is_watertight and mesh.is_winding_consistent, path.name
    assert np.all(mesh.area_faces > 1e-12) and mesh.volume > 0, path.name
    return mesh


def solid(mesh):
    result = mf.Manifold(mf.Mesh(np.asarray(mesh.vertices, dtype=np.float32),
                                 np.asarray(mesh.faces, dtype=np.uint32)))
    assert result.status() == mf.Error.NoError
    return result


def overlap(a, b):
    return max(0., (a ^ b).volume())


def clear(a, b, label, tolerance=.0003):
    amount = overlap(a, b)
    assert amount < tolerance, f'{label}: {amount:.6f} mm3 intersection'
    return amount


def main():
    output = Path(os.environ['MODEL_OUTPUT_DIR'])
    info = json.loads((output / 'assembly.json').read_text())
    assembled, solids, print_parts = {}, {}, {}
    for row in info['parts']:
        mesh = load_mesh(output / row['file'])
        assert len(mesh.split(only_watertight=False, repair=False)) == 1
        assert abs(mesh.bounds[0, 2]) < 1e-5
        print_parts[row['id']] = mesh.copy()
        mesh.apply_transform(np.linalg.inv(row['assembly_to_print']))
        assembled[row['id']] = mesh
        solids[row['id']] = solid(mesh)
    assert len(solids) == 7
    np.testing.assert_allclose(assembled['base'].extents, [72, 72, 7.25], atol=1e-5)
    np.testing.assert_allclose(assembled['wing-1'].extents, [24.7, 15, 4.75], atol=1e-5)
    plate = load_mesh(output / 'all-parts.stl')
    chunks = list(plate.split(only_watertight=False, repair=False))
    assert len(chunks) == 7
    for row in info['parts']:
        expected = print_parts[row['id']].copy()
        expected.apply_translation([*row['plate_xy'], 0])
        found = min(chunks, key=lambda m: np.linalg.norm(m.bounds-expected.bounds))
        np.testing.assert_allclose(found.bounds, expected.bounds, atol=1e-5)
        assert abs(found.volume-expected.volume) < .02
        chunks.remove(found)
    for a, b in itertools.combinations(plate.split(only_watertight=False, repair=False), 2):
        gap = np.maximum(b.bounds[0, :2]-a.bounds[1, :2], a.bounds[0, :2]-b.bounds[1, :2])
        assert max(gap) >= 5-1e-5
    # Actual exported wall/wing/pin/clip sections, not just parameter assertions.
    for name, probe, expected in (
        ('base', box(1, 1, 4, x=0, y=18, z=-1), [1, 1, 2]),
        ('wing-1', box(1, 17, 2, x=20, z=2.5), [1, 15, 2]),
        ('wing-1', box(10, 10, 1, x=14.5, z=5.2), [3.2, 3.2, 1]),
    ):
        bounds = np.array((solids[name] ^ probe).bounding_box())
        np.testing.assert_allclose(bounds[3:]-bounds[:3], expected, atol=1e-5)
    for angle in P['clip_angles']:
        probe = box(1, 2.4, 1, x=0, y=33.55, z=LID_Z+.5).rotate((0, 0, angle))
        clipped = (solids['lid'] ^ probe).rotate((0, 0, -angle))
        bounds = np.array(clipped.bounding_box())
        np.testing.assert_allclose(bounds[3:]-bounds[:3], [1, P['clip_width'], 1], atol=.0002)
    for angle in P['clip_angles']:
        shoulder = solids['lid'].rotate((0, 0, -angle)) ^ box(2.02, 3, .1, x=5, y=34.5, z=4.1)
        bounds = np.array(shoulder.bounding_box())
        np.testing.assert_allclose(bounds[4]-34.65, P['clip_deflection'], atol=.0002)
    # Guide clearance: require room for a 15.48 mm rectangular stem throughout
    # the load-bearing region, excluding the chamfer and rounded nose.
    for i in range(4):
        gauge = box(17, P['wing_width']+2*(P['guide_clearance']-.01), 2.38,
                    x=23, z=WING_Z+.01).rotate((0, 0, i*90))
        clear(gauge, solids['base'], f'guide width {i}')
    for a, b in itertools.combinations(solids, 2):
        clear(solids[a], solids[b], f'static/{a}/{b}')
    (output/'detail-validation.json').write_text(json.dumps(dict(scope='basic', parts=len(solids),
        guide_clearance_per_side_mm=P['guide_clearance']), indent=2))


if __name__ == "__main__":
    main()
