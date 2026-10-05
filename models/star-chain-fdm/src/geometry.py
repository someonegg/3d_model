"""Alternating two-level links, open quarter-turn caps. Units are mm."""
import json
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

ORDER = ('handle', 'bridge', 'carrier', 'bridge', 'carrier', 'star') + ('cap',) * 5


def parameters():
    return json.loads((Path(__file__).resolve().parents[1] / 'parameters.json').read_text())


def rect(x0, x1, y0, y1):
    return mf.CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))


def circle(x, y, radius):
    return mf.CrossSection.circle(radius, 64).translate((x, y))


def slab(section, z0, z1):
    return section.extrude(z1 - z0).translate((0, 0, z0))


def box(x0, x1, y0, y1, z0, z1):
    return slab(rect(x0, x1, y0, y1), z0, z1)


def mesh(solid):
    if solid.status() != mf.Error.NoError or solid.is_empty():
        raise ValueError('invalid solid')
    raw = solid.to_mesh()
    return trimesh.Trimesh(np.asarray(raw.vert_properties)[:, :3],
                           np.asarray(raw.tri_verts), process=True)


def solid(m):
    result = mf.Manifold(mf.Mesh(np.asarray(m.vertices, dtype=np.float32),
                                np.asarray(m.faces, dtype=np.uint32)))
    if result.status() != mf.Error.NoError or result.is_empty():
        raise ValueError('invalid mesh solid')
    return result


def capsule(start, end, radius):
    return (circle(start, 0, radius) + circle(end, 0, radius)).hull()


def carrier(p, handle=False):
    pitch = p['carrier_pitch_mm']
    left = -30 if handle else -pitch - 8
    base = slab(rect(left + 2, 6, -11, 11).offset(2), 0, 3.2)
    inner = 10 + p['clearance_mm']
    for y in (-13, inner):
        base += box(-28 if handle else 19 - pitch, -19, y, y + 13 - inner, 3, 6.4)
    # The shoulder seats the cap above the slide. Flare only inside the ears.
    neck = p['neck_radius_mm']
    post = slab(circle(0, 0, p['post_radius_mm']), 3, 6.8)
    post += slab(circle(0, 0, neck), 6.7, 12.6)
    flare = mf.Manifold.cylinder(2.2, neck, neck + 2.2, 64).translate((0, 0, 8.4))
    ears = opposite(sector(0, p['ear_radius_mm'], -17, 17))
    post += (flare ^ slab(ears, 8, 11)) + slab(ears, 10.6, 12.6)
    if not handle:
        base += post.translate((-pitch, 0, 0))
    return base + post


def polar(radius, angle):
    a = np.radians(angle)
    return [radius * np.cos(a), radius * np.sin(a)]


def sector(inner, outer, start, end):
    angles = np.linspace(start, end, int(np.ceil((end - start) / 3)) + 1)
    inside = [polar(inner, a) for a in reversed(angles)] if inner else [[0, 0]]
    return mf.CrossSection([[polar(outer, a) for a in angles] + inside])


def opposite(section):
    return section + section.rotate(180)


def cap(p):
    # Viewed from above, a clockwise cap turn moves each ear from 0 to +90°.
    bore = p['neck_radius_mm'] + p['socket_clearance_mm']
    arm_outer = 7.4
    inner_radius = arm_outer - p['arm_width_mm']
    tip = p['ear_radius_mm'] - p['detent_mm']
    root_angle = -35
    # Round the closed ends of the two slots at the cantilever root.
    def slot(inner, outer, end):
        root = polar((inner + outer) / 2, root_angle)
        return sector(inner, outer, root_angle - .7, end) + circle(*root, (outer - inner) / 2)

    # Each spring grows from the fixed block behind the opposite stop.
    blank = circle(0, 0, p['cap_diameter_mm'] / 2)
    track = circle(0, 0, inner_radius)
    stop = sector(3.85, 6.2, 109, 132)
    grip = blank - track + opposite(stop)
    grip -= opposite(slot(arm_outer, 8.25, 79) + sector(5.6, 8, 70, 79.5))
    cam = mf.CrossSection([[polar(r, a) for r, a in
                            [(6.5, 70), (inner_radius, 70),
                             (tip, 70 - p['return_deg']), (tip, 64),
                             (inner_radius, 47), (6.5, 47)]]])
    body = slab(grip + opposite(cam), 0, 5.8)

    # Keep each spring clear of the lower shelf along its full travel.
    ledge = track - opposite(sector(0, 6, -21, 21))
    ledge -= opposite(slot(5.15, 6.05, 80) + sector(4.15, 6, 45, 76))
    shelf = slab(ledge - circle(0, 0, bore), 0, 3.4)
    relief = mf.Manifold.cylinder(2.2, bore - .2, bore + 2, 64).translate((0, 0, 1.4))
    return body + (shelf - relief.rotate((0, 0, 2.8125)))


def guide(p, terminal=False):
    pitch = p['slot_pitch_mm']
    end = p['star_center_mm'] if terminal else pitch + 12
    section = rect(-10, end - 2, -8, 8).offset(2)
    slot = capsule(0, p['stroke_mm'], p['post_radius_mm'] + p['clearance_mm'])
    if terminal:
        r = p['star_span_mm'] / 2 - 3
        star = mf.CrossSection([[(r, 0), (8, 8), (0, r), (-8, 8),
                                (-r, 0), (-8, -8), (0, -r), (8, -8)]])
        section += star.offset(3, circular_segments=64).translate((end, 0))
    else:
        section -= slot.rotate(180).translate((pitch, 0))
    return slab(section - slot, 0, 3.2)


def parts(p):
    return dict(handle=carrier(p, True), bridge=guide(p),
                carrier=carrier(p), star=guide(p, True), cap=cap(p))


def pose(p, stroke=0, angles=(0, 0, 0, 0, 0)):
    """Walk pivot to pivot. Each pair of slots faces inwards on its bridge."""
    inset = p['stroke_mm'] - stroke
    rows = [('handle-1', 'handle', np.eye(4))]
    caps = []
    pivot = np.zeros(2)
    for i, angle in enumerate(np.cumsum(angles), 1):
        # Ears follow the lower link, including at the far end of a slide.
        lower_angle = angle if not i % 2 else angle - angles[i - 1]
        seat = trimesh.transformations.rotation_matrix(
            np.radians(lower_angle - 90), [0, 0, 1])
        seat[:3, 3] = (*pivot, 6.8)
        caps.append((f'cap-{i+6}', 'cap', seat))
        upper = i % 2
        c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        axis = np.array([c, s])
        origin = pivot + axis * (-inset if upper else p['carrier_pitch_mm'])
        matrix = np.array([[c, -s, 0, origin[0]], [s, c, 0, origin[1]],
                           [0, 0, 1, 3.2 * upper], [0, 0, 0, 1]])
        rows.append((f'{ORDER[i]}-{i+1}', ORDER[i], matrix))
        pivot = origin + axis * (p['slot_pitch_mm'] - inset if upper else 0)
    return rows + caps


def states(p):
    return dict(closed=pose(p), straight=pose(p, p['stroke_mm']),
                extended=pose(p, p['stroke_mm'], (20, -30, -20, 30, 20)))
