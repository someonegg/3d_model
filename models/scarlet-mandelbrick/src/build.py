"""Static prop based on https://i.17173cdn.com/2fhnvk/YWxqaGBf/cms3/sybzyFbtyldnBCD.png"""
import os
from pathlib import Path

import manifold3d
import numpy as np
import trimesh
from tools.mandelbrick import aperture, crest, preview

# sRGB, metallic, roughness, linear emission
FINISH = {
    "carbon": ("19191e", .42, .47, None),
    "seam": ("090910", .22, .6, None),
    "armor": ("605852", .55, .39, None),
    "steel": ("39383c", .48, .38, None),
    "edge": ("948776", .65, .32, None),
    "brass": ("dda244", .58, .29, None),
    "ruby": ("880d13", .32, .29, [.19, .001, .002]),
    "scarlet": ("f11b0b", .2, .26, [.78, .009, .002]),
    "hot": ("ff7924", .28, .28, [1, .13, .015]),
    "ivory": ("fff3db", .1, .32, [.85, .68, .56]),
}


# The reference lamp has a 148 mm housing and a 2 mm lid.
# Layout coordinates below span 200 units along the vertical axis.
FACE_RADIUS = 25.2
SHOULDER = 40
SCALE = .150 / 200


def half_width(y):
    return np.interp(y, [2, SHOULDER, 198], [26, 42.6, 21.8])


def corner_radius(y):
    return FACE_RADIUS / 2 + np.sqrt(3) / 2 * half_width(y)


def corner_width(y):
    return (2 * FACE_RADIUS - corner_radius(y)) / np.sqrt(3)


def panel(points, depth, bevel):
    """Extrude in face coordinates, with a mitred front rim."""
    p = np.array(points, dtype=float)
    if np.linalg.det(np.stack([p, np.roll(p, -1, axis=0)], axis=1)).sum() < 0:
        p = p[::-1]
    e = np.roll(p, -1, axis=0) - p
    n = e[:, ::-1] * [-1, 1] / np.linalg.norm(e, axis=1)[:, None]
    bisector = n + np.roll(n, 1, axis=0)
    inset = p + bevel * bisector / (bisector * n).sum(axis=1)[:, None]
    loops = [p, p, inset] if bevel else [p, p]
    levels = [-depth, -bevel, 0] if bevel else [-depth, 0]
    vertices = np.vstack([np.column_stack([q, np.full(len(q), z)])
                          for q, z in zip(loops, levels)])
    faces = list(manifold3d.triangulate([p])[:, ::-1])
    count = len(p)
    faces.extend(manifold3d.triangulate([loops[-1]]) + count * (len(loops)-1))
    for k in range(len(loops)-1):
        for i in range(count):
            a, b = k*count+i, k*count+(i+1)%count
            faces.extend([[a,b,b+count], [a,b+count,a+count]])
    return trimesh.Trimesh(vertices, faces, process=False)


def create():
    parts = {key: [] for key in FINISH}

    def add(key, points, height, depth=1, bevel=0, corner=False, mirror=False):
        outline = np.array(points, dtype=float)
        if not corner:
            outline[:, 0] *= half_width(outline[:, 1]) / 21
        m = panel(outline, depth, bevel)
        x, y, z = m.vertices.T.copy()
        z += (corner_radius(y) if corner else FACE_RADIUS) + height
        m.vertices = np.column_stack([x, 100-y, z])
        m.faces = m.faces[:, ::-1]
        if corner:
            m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/3, [0,1,0]))
        parts[key].append(m)
        if mirror:
            parts[key].append(m.copy().apply_scale([-1,1,1]))

    def bar(key, x, y, w, h, level, **kw):
        add(key, [(x-w/2,y),(x+w/2,y),(x+w/2,y+h),(x-w/2,y+h)], level, **kw)

    # Alternating three broad faces and three narrow corner facets.
    def section(y):
        a = half_width(y)
        face = np.array([[-a, FACE_RADIUS], [a, FACE_RADIUS]])
        ring = []
        for angle in np.arange(3) * 2*np.pi/3:
            c, t = np.cos(angle), np.sin(angle)
            ring.extend(face @ [[c,-t],[t,c]])
        return np.array(ring)

    hull = np.vstack([np.insert(section(y), 1, 100-y, axis=1)
                      for y in (1.9, SHOULDER, 198.1)])
    parts['carbon'].append(trimesh.convex.convex_hull(hull))

    for y, sign in [(2,1),(198,-1)]:
        for offset, scale, key in [(0,1,'steel'),(.7,.89,'seam'),(1,.77,'armor'),
                                   (1.3,.68,'carbon'),(1.6,.47,'ruby'),(1.9,.39,'steel')]:
            ring = section(y) * scale
            m = panel(ring, 2, .25)
            m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]))
            m.apply_scale([1,-sign,1])
            m.apply_translation([0, sign*(98.1+offset), 0])
            parts[key].append(m)

    sides = {key: [] for key in FINISH}
    ends, parts = parts, sides

    def facet(key, top, bottom, fraction, level, bevel=.15):
        a, b = fraction * corner_width(top), fraction * corner_width(bottom)
        add(key,[(-a,top),(a,top),(b,bottom),(-b,bottom)],
            level,level+.2,bevel,corner=True)

    facet('steel',2,39,1,.6)
    facet('edge',3,38,.96,1.2)
    facet('carbon',5,33,.78,1.45)
    facet('steel',7,30,.63,1.7)
    facet('seam',44,197,.93,.35)
    for y in range(51, 177, 4):
        facet('carbon',y,y+3,.88,1.35,.32)
    facet('steel',178,197,.97,1.6)
    facet('seam',179,195,.78,1.9)
    facet('ruby',180,191,.68,2.1)
    facet('scarlet',181,189,.58,2.4)
    facet('edge',194,196,.55,2.2)

    for y in range(16,36,4):
        add('steel',[(16,y),(20,y+2),(20,y+4),(16,y+2)],1,1.2,.32,mirror=True)
    bar('steel',0,2,41,12,2,depth=2.4,bevel=1)
    bar('seam',0,4,35,8,2.3,bevel=.55)
    bar('brass',0,5,32,3,3,bevel=.45)
    bar('hot',0,10,27,1,2.5)
    for x in [-14,-10,10,14]:
        bar('carbon',x,4,1.2,5,3.1)
    add('ruby',[(0,17),(15,42),(6,65),(2,147),(0,163),(-2,147),(-6,65),(-15,42)],1.4,2,.6)
    add('scarlet',[(0,21),(13,43),(5,64),(0,153),(-5,64),(-13,43)],2,1,.35)
    add('hot',[(0,19),(13,42),(0,23),(-13,42)],2.1)
    def crest_points(outline):
        return [((x - 6.5 - .04*(y - 8)) * .68 * half_width(36+y) / 21, 64-y)
                for x, y in outline]

    mark = manifold3d.CrossSection([crest_points(crest), crest_points(aperture)],
                                   manifold3d.FillRule.EvenOdd).extrude(.32).to_mesh()
    relief = trimesh.Trimesh(mark.vert_properties[:, :3], mark.tri_verts)
    relief.apply_translation([0, 0, FACE_RADIUS + 1.95])
    parts['ivory'].append(relief)

    def wing(key, points, h, b=.35):
        add(key, points, h, h+.2, b, mirror=True)

    wing('steel',[(21,40),(5,62),(1,148),(10,174),(21,151)],1.7)
    wing('armor',[(21,40),(5,63),(5,81),(19,60),(21,49)],3.4,.8)
    wing('brass',[(21,40),(4,61),(4,65),(21,44)],3.8)
    wing('brass',[(17,60),(6,77),(6,81),(17,65)],3.6)
    wing('armor',[(20,64),(6,85),(4,115),(12,99),(21,76)],3,.7)
    wing('ruby',[(21,75),(5,104),(3,149),(12,132),(12,119),(21,101)],3.2)
    wing('scarlet',[(20,81),(11,100),(7,99),(5,117),(8,113),(4,141),
                    (11,126),(11,114),(18,103)],3.6,.2)
    wing('armor',[(21,105),(14,118),(14,129),(6,150),(11,168),(21,154)],3.3,.65)
    wing('steel',[(20,124),(16,134),(16,140),(9,154),(12,161),(20,148)],3.9)
    wing('edge',[(21,43),(20,46),(20,66),(21,64)],3.55,0)
    for y in [54,146]:
        for key, size, h in [('edge',1.45,3.9),('seam',.85,4.05)]:
            wing(key,[(18+size*np.cos(t),y+size*np.sin(t)) for t in np.arange(6)*np.pi/3],h,0)
    add('ruby',[(0,147),(21,169),(17,185),(0,195),(-17,185),(-21,169)],2,2.3,.6)
    wing('scarlet',[(1,171),(20,154),(20,171),(14,181),(1,190)],3.7,.55)
    add('steel',[(0,146),(10,163),(0,173),(-10,163)],3,3,.6)
    bar('steel',0,193,40,5,1.6,depth=2,bevel=.65)

    scene = trimesh.Scene()
    for key, (color, metal, rough, emission) in FINISH.items():
        meshes = ends[key]
        side = trimesh.util.concatenate(sides[key])
        for i in range(3):
            rot = trimesh.transformations.rotation_matrix(i*2*np.pi/3,[0,1,0])
            meshes.append(side.copy().apply_transform(rot))
        mesh = trimesh.util.concatenate(meshes)
        mesh.apply_scale(SCALE)
        mesh.unmerge_vertices()
        mat = trimesh.visual.material.PBRMaterial(name=key, metallicFactor=metal,
            roughnessFactor=rough, baseColorFactor=list(bytes.fromhex(color))+[255],
            emissiveFactor=emission)
        mesh.visual = trimesh.visual.TextureVisuals(material=mat)
        scene.add_geometry(mesh, geom_name=key, node_name=key)
    return scene


def main():
    output = Path(os.environ['MODEL_OUTPUT_DIR'])
    scene = create()
    scene.export(output/'model.glb')
    preview(scene, output/'preview.png', FINISH)


if __name__ == '__main__':
    main()
