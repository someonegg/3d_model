import manifold3d as mf
import numpy as np
import trimesh

C = mf.CrossSection
NAMES = dict(shell="外壳", base="旋转底盖", keycap="一体按帽", cartridge="弹片")
COLORS = dict(
    shell=(53, 77, 90),
    base=(114, 137, 149),
    keycap=(239, 173, 97),
    cartridge=(85, 167, 151),
)
PLACEMENTS = dict(
    shell=(-30, -30), base=(30, -30), keycap=(-30, 30), cartridge=(30, 30)
)
PAD_RECT = (1.5, 4, 15.55, 3.9)
CAP_BASE_Z = 11.4
PAD_Z = 7.5
PAD_HEIGHT = 4.7


def disk(r):
    return C.circle(r, 180)


def slab(section, z, h):
    return section.extrude(h).translate((0, 0, z))


def rect(w, h, x=0, y=0):
    return C.square((w, h), center=True).translate((x, y))


def arc(r, R, a, b):
    angles = np.radians(np.linspace(a, b, int(b - a) + 1))
    xy = np.column_stack((np.cos(angles), np.sin(angles)))
    return C([np.vstack((R * xy, r * xy[::-1])).tolist()])


def ring(r, R):
    return disk(R) - disk(r)


def make_parts(p):
    square = p["square"]
    body = rect(44, 44).offset(4, circular_segments=64) if square else disk(26)
    face = rect(18, 18).offset(3, circular_segments=64) if square else disk(13)
    bore = face.offset(p["clearance"], circular_segments=64)
    shell = slab(body - disk(22.5), 0, 13.4) + slab(body - bore, 13.4, 7)
    # Entry windows and circumferential channels, with positive end stops.
    base = slab(disk(22), 0, 2.4) + slab(ring(18.6, 20), 2.4, 4.4)
    for a in (0, 120, 240):
        shell -= slab(arc(21, 24, a - 41, a + 9), 2.4, 2.6) + slab(
            arc(21, 24, a - 41, a - 19), -0.1, 2.6
        )
        # Sloped lead-in below the flat retaining shoulder.
        shell -= slab(arc(21, 24, a - 41, a + 9), 1.6, 0.8) ^ mf.Manifold.cylinder(
            0.8, 22.48, 23.15, 180
        ).translate((0, 0, 1.6))
        lug = arc(19, 23.55, a - 9, a + 9)
        base += slab(lug, 2.4, 2.2)
        base += slab(lug, 1.4, 1) ^ mf.Manifold.cylinder(
            1, 21.98, 22.78, 180
        ).translate((0, 0, 1.4))
        if a != 0:
            continue
        for angle, width in [(a, 3), (a - 30, 6)]:
            shell -= slab(
                arc(24.3, 27, angle - width / 2, angle + width / 2), -0.1, 0.7
            )
        base -= slab(arc(20.2, 23, a - 2.3, a + 2.3), -0.1, 0.7)
    # Flexible rim isolated from the spring support. Round nose crosses a fixed cam.
    base -= slab(arc(19.9, 20.8, 56.3, 114.7) + arc(19.9, 23, 50, 57), -0.1, 2.5)
    base -= slab(arc(21.55, 23, 56.5, 101.3), -0.1, 2.5)
    base += slab(disk(1.05).translate((21.85, 0)).rotate(63), 0, 2.4)
    shell -= slab(arc(22, 23.4, 28, 69), -0.1, 2.8)
    shell += slab(disk(1.5).translate((23.9, 0)).rotate(54), 0, 2.4)
    for s in (-1, 1):
        base -= slab(rect(5, 11, s * 11).offset(2), -0.1, 2.6)

    # Fixed shell key prevents torque transfer to the arms.
    shell += slab(arc(20.8, 23, 144, 156), 7.2, 6.4)
    frame = ring(18.4, 22) - arc(20.3, 23, 142, 158)
    spring = slab(frame, 6.8, 4.6 - p["travel"])
    # Round only one root at a time. Closing the entire section would weld
    # the adjacent free tip across the narrow gap between the two arms.
    arm = rect(35.3, 6.2, -1.3, 3.9)
    rounded = (
        (frame + arm)
        .offset(1.6, circular_segments=48)
        .offset(-1.6, circular_segments=48)
    )
    arm += rounded ^ rect(6, 9.6, -17, 3.9)
    for a in (0, 180):
        spring += slab(arm.rotate(a), 6.8, 1.0)
        spring += slab(rect(*PAD_RECT).rotate(a), PAD_Z, PAD_HEIGHT)

    cap = slab(disk(19.9), CAP_BASE_Z, 2) + slab(face, 13.4, 9.6)
    # Open underside cells leave a continuous face and short roof bridges.
    inside = face.offset(-1.4)
    for x in (-9, -3, 3, 9):
        for y in (-9, -3, 3, 9):
            cell = inside ^ rect(5.1, 5.1, x, y)
            cap -= slab(cell, 11.3, 10.3)
    return dict(shell=shell, base=base, keycap=cap, cartridge=spring)


def mesh_of(solid):
    raw = solid.to_mesh()
    m = trimesh.Trimesh(
        np.asarray(raw.vert_properties)[:, :3], np.asarray(raw.tri_verts), process=True
    )
    m.update_faces(m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    assert m.is_watertight and m.is_winding_consistent
    return m


def printing(solid, name):
    """Orient each print part on the bed."""
    m = mesh_of(solid)
    rotation = 180 if name == "shell" else 0
    matrix = trimesh.transformations.rotation_matrix(np.radians(rotation), [1, 0, 0])
    m.apply_transform(matrix)
    shift = trimesh.transformations.translation_matrix([0, 0, -m.bounds[0, 2]])
    m.apply_transform(shift)
    return (m, shift @ matrix)
