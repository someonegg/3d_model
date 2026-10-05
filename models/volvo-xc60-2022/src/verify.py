"""Acceptance of final exported meshes in their recovered assembly coordinates."""
from pathlib import Path
import json
import os
import numpy as np
import trimesh
from geometry import P, AXLES, mesh, solid, union, cyl

OUT = Path(os.environ['MODEL_OUTPUT_DIR'])


def load_part(row):
    obj = trimesh.load(OUT/'parts'/f"{row['name']}.stl", process=False)
    vertices, inverse = np.unique(obj.vertices, axis=0, return_inverse=True)
    obj = trimesh.Trimesh(vertices, inverse[obj.faces], process=False)
    assert obj.is_watertight and obj.is_winding_consistent, row['name']
    assert np.all(obj.area_faces > 1e-12), (row['name'], 'degenerate face')
    components = obj.split(only_watertight=False, repair=False)
    assert len(components) == 1 and components[0].volume > 0, (row['name'], len(components))
    assert abs(obj.bounds[0, 2]) < 2e-4, (row['name'], 'not on print bed')
    assert np.all(obj.extents <= [240, 240, 240]), row['name']
    obj.apply_transform(np.linalg.inv(row['assembly_to_print']))
    np.testing.assert_allclose(obj.bounds, row['bounds'], atol=.008)
    return solid(obj)


def ray_hits(obj, origin, direction):
    # Independent Moller-Trumbore intersections on the exported surface.
    tri=mesh(obj).triangles
    e1=tri[:,1]-tri[:,0]; e2=tri[:,2]-tri[:,0]
    cross=np.cross(direction,e2); det=(e1*cross).sum(axis=1)
    valid=np.abs(det)>1e-8
    inv=np.divide(1,det,out=np.zeros_like(det),where=valid)
    delta=np.asarray(origin)-tri[:,0]
    u=(delta*cross).sum(axis=1)*inv; q=np.cross(delta,e1)
    v=(q*direction).sum(axis=1)*inv; distance=(e2*q).sum(axis=1)*inv
    selected=valid&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)&(distance>=0)
    return np.unique(np.round(distance[selected],4))


def main():
    meta = json.loads((OUT/'assembly.json').read_text())
    assert meta['parameters'] == P, 'stale assembly parameters'
    rows = meta['parts']
    parts = {row['name']:load_part(row) for row in rows}
    assert len(parts) == 52
    body_bounds = np.asarray(parts['body'].bounding_box()).reshape(2, 3)
    assert abs(body_bounds[1,0]-body_bounds[0,0]-4708/24) < .02
    assert abs(AXLES[1]-AXLES[0]-2865/24) < 1e-8
    hood=ray_hits(parts['body'],(-70,0,0),(0,0,1))
    roof=ray_hits(parts['body'],(20,25,0),(0,0,1))
    sides=ray_hits(parts['body'],(50,-60,35),(0,1,0))
    assert len(hood)==2 and len(roof)==2 and len(sides)==4
    walls={'hood':float(hood[1]-hood[0]),'roof':float(roof[1]-roof[0]),
           'left_side':float(sides[3]-sides[2]),'right_side':float(sides[1]-sides[0])}
    assert min(walls.values())>=1.45, walls
    # Every assembled pair is disjoint, except the explicitly elastic door clips.
    overlaps = []
    items = list(parts.items())
    for i, (name, a) in enumerate(items):
        for other, b in items[i+1:]:
            volume = (a^b).volume()
            elastic = {name,other} in [ {'door-card-left','door-clip-left'}, {'door-card-right','door-clip-right'} ]
            if elastic:
                assert .05 < volume < 2, (name,other,volume)
                overlaps.append({'parts':[name,other], 'intentional_friction_mm3':round(volume,6)})
            else:
                assert volume < .025, (name,other,'assembly collision',volume)
    gaps = dict(hinge_radial=(P['hinge_bore_mm'] - P['hinge_pin_mm']) / 2,
                axle_radial=(P['axle_bore_mm'] - P['axle_mm']) / 2,
                hinge_axial=P['hinge_axial_gap_mm'], door=P['door_gap_mm'])
    assert min(gaps.values()) > 0, gaps
    hx, hy = P['hinge_xy_mm']
    for side, suffix in [(1, 'left'), (-1, 'right')]:
        pin = cyl(P['hinge_pin_mm']/2, 20, (hx, side*hy, 37))
        assert (pin ^ union(parts['body'], parts['door-'+suffix])).volume() < .002
    report = dict(scope='basic', parts=len(parts), nominal_gaps_mm=gaps, elastic_contacts=overlaps)
    (OUT/'detail-validation.json').write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
