"""Assembly animation generated from the four final solids."""

import numpy as np
from tools.assembly_gltf import AssemblyWriter
from .geometry import COLORS

INITIAL_Z = dict(shell=0, keycap=-36, cartridge=-52, base=-68)
STEPS = [
    ("放入按帽", "外壳倒置，按帽从底部穿过导向孔。", ["keycap"], (0, 0, 14)),
    ("弹片落座", "接触垫朝向按帽，缺口对准壳内定位筋。", ["cartridge"], (0, 0, 8)),
    ("插入底盖", "底盖刻线对准外壳宽刻线，轻压到底。", ["base"], (0, 0, 1)),
    ("旋转锁定", "从底面看顺时针旋转 30°，对齐窄刻线。", ["base"], (21, 0, 1)),
    ("检查回弹", "翻正后按压中心和边缘，检查回程。", ["keycap"], (0, 0, 23)),
]


def xyz(v):
    x, y, z = v
    return [x / 1000, z / 1000, -y / 1000]


def write_assembly(parts, mesh_of, path, *, travel):
    writer = AssemblyWriter(
        25,
        steps=[
            dict(
                title=t,
                hint=h,
                targets=targets,
                transparentTargets=["shell"] if i < 4 else [],
                start=i * 5,
                end=i * 5 + 3,
                marker=xyz(marker),
            )
            for i, (t, h, targets, marker) in enumerate(STEPS)
        ],
    )
    for name, part in parts.items():
        m = mesh_of(part)
        vertices = np.array([xyz(v) for v in m.vertices])
        normals = m.vertex_normals[:, [0, 2, 1]].copy()
        normals[:, 2] *= -1
        rgba = [c / 255 for c in COLORS[name]] + [1]
        mesh = writer.mesh(name, vertices, normals, m.faces, rgba)
        node = len(writer.data["nodes"])
        offset = xyz((0, 0, INITIAL_Z[name]))
        writer.data["nodes"].append(dict(name=name, mesh=mesh, translation=offset))
        writer.data["nodes"][0]["children"].append(node)
        if name == "base":
            q = [0, -np.sin(np.pi / 12), 0, np.cos(np.pi / 12)]
            writer.track(
                node,
                "rotation",
                [0, 15, 18, 25],
                [q, q, [0, 0, 0, 1], [0, 0, 0, 1]],
                "VEC4",
            )
        if name == "shell":
            continue
        if name == "keycap":
            times = [0, 3, 20, 21.5, 23, 25]
            poses = [
                offset,
                [0, 0, 0],
                [0, 0, 0],
                xyz((0, 0, -travel)),
                [0, 0, 0],
                [0, 0, 0],
            ]
        else:
            step = next(i for i, s in enumerate(STEPS) if name in s[2])
            start = step * 5
            times = [0, start, start + 3, 25]
            poses = [offset, offset, [0, 0, 0], [0, 0, 0]]
        writer.track(node, "translation", times, poses, "VEC3")
    writer.write(path)
