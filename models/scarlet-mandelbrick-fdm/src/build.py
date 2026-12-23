"""One upright carrier and three interchangeable face-up reliefs, in mm."""
import json
import os
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh

from tools.mandelbrick import aperture, crest, preview
from project import write_project

SETTINGS = json.loads((Path(__file__).parents[1] / 'slicing.json').read_text())
RADIUS = 19.6
SEAT = .8
GAP = .30
FLOOR = 2.4
LID_THICKNESS = 2
LIP = 6
TAB_WIDTH = 8
TAB_PRESS = .4
TAB_CONTACT = 13.6
ANGLES = (0, 120, 240)
# XY in panel space: Y becomes the assembled height.
OUTLINE = [(-14, 3), (14, 3), (29, 120), (17, 146), (-17, 146), (-29, 120)]


def polygon(points):
    return md.CrossSection([points], md.FillRule.EvenOdd)


def section(width):
    points = []
    for angle in ANGLES:
        c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        points.extend(np.array([[-width, -RADIUS], [width, -RADIUS]]) @ [[c,s],[-s,c]])
    return polygon(points)


def upright(piece, angle, distance):
    return piece.rotate((90,0,0)).translate((0,-distance,0)).rotate((0,0,angle))


def cavity():
    # The minor facets constrain the bore near the foot, the main faces at the seats.
    return section(16.8).offset(-4, md.JoinType.Miter)


def spring_tab(face, seated):
    # YZ profile on a short facet. The root flares into the lid. The nose
    # ramps back inside the locating collar for easy insertion.
    back = face - GAP
    outer = [(-.2, back), (0, back)]
    inner = [(-.2, back-2.4), (0, back-2.4)]
    for h in (1, 2, 4, 6, 8, 10, 12, TAB_CONTACT, 14.4, 16):
        t = min(h/TAB_CONTACT, 1)
        # Approximate seated shape for the assembly view and fit check.
        flex = TAB_PRESS*t*t*(3-t)/2 if seated else 0
        pad = (GAP+TAB_PRESS)*np.clip((h-12)/1.6, 0, 1)
        lead = max(0, h-14.4)*.625
        outer.append((h, back+pad-lead-flex))
        inner.append((h, back-1.6-max(0, 2-h)*.4-flex))
    profile = polygon([(y, z) for z,y in outer+inner[::-1]])
    return profile.extrude(TAB_WIDTH).rotate((90,0,90)).translate(
        (-TAB_WIDTH/2, 0, LID_THICKNESS))


def cover(seated=False):
    # Flat outer face on the bed, open locating collar facing up.
    lid = section(19.6).extrude(LID_THICKNESS)
    bore = cavity()
    rim = bore.offset(-GAP, md.JoinType.Miter)
    wall = rim - rim.offset(-2, md.JoinType.Miter)
    face = bore.bounds()[3]
    slot = md.CrossSection.square((TAB_WIDTH+2, 5)).translate((-TAB_WIDTH/2-1, face-4))
    tab = spring_tab(face, seated)
    for angle in ANGLES:
        wall -= slot.rotate(angle)
        lid += tab.rotate((0,0,angle))
    lid += wall.extrude(LIP+.2).translate((0,0,LID_THICKNESS-.2))
    for inset in (3, 7):
        path = section(19.6).offset(-inset, md.JoinType.Miter)
        groove = path - path.offset(-1.2, md.JoinType.Miter)
        lid -= groove.extrude(.6).translate((0,0,-.2))
    return lid - md.Manifold.cube((7,14,10)).translate((-3.5,-24,-1))


def carrier():
    rings = [(0,16.8), (120,31.6), (148,19.6)]
    body = md.Manifold.hull_points([[x,y,z] for z,w in rings
                                    for x,y in section(w).to_polygons()[0]])
    body -= cavity().extrude(150).translate((0,0,FLOOR))

    pocket = polygon(OUTLINE).offset(GAP, md.JoinType.Miter).extrude(2)
    # A sloping roof closes the pocket without a horizontal shelf.
    roof = polygon([(145,0), (146.3,0), (147.3,1), (147.3,2), (145,2)])
    # YZ section swept along the panel's X axis.
    ramp = roof.extrude(34).rotate((90,0,90)).translate((-17,0,0))
    pocket += ramp

    cuts = []
    for angle in ANGLES:
        cuts.append(upright(pocket, angle, RADIUS-SEAT))
        # Broad light well with a pitched roof. The opaque mask on the
        # interchangeable face defines the illuminated silhouette.
        window = polygon([(-13,12),(13,12),(13,124),(0,137),(-13,124)])
        cuts.append(upright(window.extrude(10), angle, 12))
        # Shallow chevron-section vents in the three expanding corners.
        for z in range(15, 106, 4):
            w = 16.8 + (31.6-16.8)*z/120
            r = RADIUS/2 + np.sqrt(3)*w/2
            half = (2*RADIUS-r)/np.sqrt(3)-1.5
            profile = polygon([(r+.5,z-1.6),(r-.75,z-.4),(r-.75,z+.4),(r+.5,z+1.9)])
            vent = profile.extrude(2*half).rotate((90,0,0)).translate((0,half,0))
            cuts.append(vent.rotate((0,0,angle+90)))
    return body - md.Manifold.batch_boolean(cuts, md.OpType.Add)


def reliefs():
    # Sketch dimensions are measured downwards from the top of the assembled prop.
    def draw(points):
        return polygon([(x,150-y) for x,y in points])

    def pair(points):
        right = draw(points)
        return right + right.mirror((1,0))

    def insignia(points):
        return [(x-6.5-.04*(y-8), y+25.2) for x,y in points]

    white = draw(insignia(crest)) - draw(insignia(aperture))
    lens = draw([(0,13),(16.4,32),(6,48),(1,110),(-1,110),(-6,48),(-16.4,32)])
    red = pair([(24,57),(21.2,74),(14,85),(13,93),(5,106),(8,76),
                 (11,78),(11,74)])
    red += pair([(1,128),(15,116),(14,130),(1,141)])
    gold = pair([(27,31),(26.7,34.5),(7.8,48),(7.8,44.5)])
    gold += pair([(21,47),(20.6,50),(8.2,60),(8.2,57)])
    gold += draw([(-14,7),(14,7),(14,9.4),(-14,9.4)])
    for x in (-11,-8,8,11):
        gold -= md.CrossSection.square((1.2,5)).translate((x-.6,139))

    # Translucent red foundation, then a dark stencil with an open lens.
    # No bridges or unsupported lettering across the light well.
    lens -= gold.offset(.65)
    outline = polygon(OUTLINE)
    base = (outline - lens - red).extrude(1).translate((0,0,1))
    armor = pair([(26.3,36.5),(25,49),(8,65),(7,52)])
    armor += pair([(24,52),(11,71),(8,73),(8,68)])
    armor += pair([(20,80),(17,110),(8,117),(5,111),(15,95),(16,87)])
    armor += draw([(0,112),(6,119),(0,125),(-6,119)])
    for y in (16,19,22,25):
        armor += pair([(14,y),(18,y-2),(18,y-.5),(14,y+1.5)])
    armor -= (lens + red + gold).offset(.85)
    base += armor.extrude(1).translate((0,0,1.6))
    backing = outline.extrude(1) + red.extrude(1.8).translate((0,0,.8))
    return [base, backing, gold.extrude(1).translate((0,0,2)),
            white.extrude(1.4).translate((0,0,1))]


def mesh(solid):
    data = md.Manifold(solid.to_mesh()).simplify(1e-5).to_mesh()
    return trimesh.Trimesh(data.vert_properties[:,:3], data.tri_verts)


def main():
    output = Path(os.environ['MODEL_OUTPUT_DIR'])
    core = carrier()
    lid = cover()
    installed = cover(seated=True).rotate((0,180,0)).translate((0,0,150))
    if (installed ^ core).volume() > 1e-5:
        raise ValueError('盖子装配干涉')
    panel = reliefs()
    whole = md.Manifold.batch_boolean(panel, md.OpType.Add)
    mesh(core).export(output/'core.stl')
    mesh(lid).export(output/'lid.stl')
    mesh(whole).export(output/'panel.stl')
    assembled = [core, installed]
    for angle in ANGLES:
        face = upright(whole, angle, RADIUS-SEAT)
        if any((face ^ other).volume() > 1e-5 for other in assembled):
            raise ValueError('面板装配干涉')
        assembled.append(face)

    scene = trimesh.Scene()
    finishes = {}
    for i, (piece, color) in enumerate(zip(panel, SETTINGS['colors'])):
        items = [mesh(upright(piece,a,RADIUS-SEAT)) for a in ANGLES]
        if i == 0:
            items.extend([mesh(core), mesh(installed)])
        obj = trimesh.util.concatenate(items)
        obj.apply_translation([0,0,-75])
        obj.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        obj.apply_scale(.001)
        obj.unmerge_vertices()
        key = ('Graphite','Scarlet','Gold','White')[i]
        mat = trimesh.visual.material.PBRMaterial(name=key, metallicFactor=.25 if i==2 else .07,
            roughnessFactor=.48, baseColorFactor=list(bytes.fromhex(color[1:]))+[255])
        obj.visual = trimesh.visual.TextureVisuals(material=mat)
        scene.add_geometry(obj, geom_name=key, node_name=key)
        finishes[key] = (color[1:], None, None, None)
    scene.export(output/'assembled.glb')
    preview(scene, output/'preview.png', finishes)
    write_project(output, SETTINGS, mesh(core), mesh(lid), [mesh(p) for p in panel])


if __name__ == '__main__':
    main()
