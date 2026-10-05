"""Mesh-derived display scenes and public preview."""
import numpy as np
import trimesh
from PIL import Image, ImageDraw

COLORS = {'carrier': '#247777', 'handle': '#214e5a',
          'bridge': '#82c6bb', 'star': '#eda948', 'cap': '#d67c44'}


def rgba(name):
    value = COLORS[name].lstrip('#')
    return [int(value[i:i + 2], 16) for i in (0, 2, 4)] + [255]


def display(out, name, meshes, rows):
    scene = trimesh.Scene()
    for node, part, transform in rows:
        m = meshes[part].copy()
        m.visual = trimesh.visual.ColorVisuals(m, vertex_colors=rgba(part))
        # STL mm / Z up -> glTF metres / Y up, baked into vertex coordinates.
        m.apply_transform(transform)
        m.vertices = m.vertices[:, [0, 2, 1]] * [0.001, 0.001, -0.001]
        scene.add_geometry(m, node_name=node, geom_name=node)
    scene.export(out / name)


def preview(out, meshes, poses):
    canvas = Image.new('RGB', (2880, 1600), '#f5f2eb')
    draw = ImageDraw.Draw(canvas)
    draw.text((120, 80), 'STAR CHAIN    /    11 PARTS    +    05 SLIDING JOINTS',
              fill='#214e5a', font_size=52)
    for y, key in zip((480, 1140), ('closed', 'extended')):
        triangles = []
        for _, name, transform in poses[key]:
            part = meshes[name].copy().apply_transform(transform)
            for t, normal in zip(part.triangles, part.face_normals):
                if normal[2] <= 0:
                    continue
                shade = .78 + .22 * normal[2] + .16 * normal[1]
                color = tuple(int(v * shade) for v in rgba(name)[:3])
                triangles.append((t[:, 2].mean(), t, color))
        for _, t, color in sorted(triangles, key=lambda row: row[0]):
            xy = t[:, :2] * [9, -9] + [410, y]
            draw.polygon(list(map(tuple, xy)), fill=color)
    canvas.resize((1440, 800), Image.Resampling.LANCZOS).save(out / 'preview.png')
