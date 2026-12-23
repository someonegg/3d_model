"""Four PLA volumes in mm. Artwork coordinates are pixels in the original badge."""
import json
import os
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh
from PIL import Image, ImageColor, ImageDraw
from scipy import ndimage as nd

from tools.four_color import write_plate

HERE = Path(__file__).resolve().parents[1]
SETTINGS = json.loads((HERE/'slicing.json').read_text())
BASE = .2 + 23*.12
SCALE = np.array([1.2/10.76, -1.2/10.84])
CENTER = np.array([585, 601])
CS = md.CrossSection


def outline(mask, grow=0):
    # Unite horizontal runs, then round the pixel stairs at printing scale.
    y, x = np.nonzero(np.diff(mask, axis=1, prepend=False, append=False))
    start, end = x[::2], x[1::2]
    top = y[::2]
    boxes = np.stack([start, top, start, top+1, end, top+1, end, top], axis=1)
    runs = (boxes.reshape(-1, 4, 2) - CENTER - .5)*SCALE
    shape = CS(list(runs), md.FillRule.NonZero).simplify(.13)
    shape = shape.offset(.22+grow).offset(-.44).offset(.22).simplify(.055)
    return CS.compose([part for part in shape.decompose() if part.area() > .48])


def path(start, *curves):
    """Closed cubic contours traced in the coordinate system of badge.jpg."""
    points = [np.array(start)]
    t = np.linspace(0, 1, 25)[1:, None]
    for curve in curves:
        a, b, c = np.reshape(curve, (3, 2))
        points.extend((1-t)**3*points[-1] + 3*t*(1-t)**2*a + 3*t*t*(1-t)*b + t**3*c)
    return CS([(np.array(points)-CENTER)*SCALE], md.FillRule.EvenOdd).simplify(.035)


def wheat():
    stem = path((1020,775), (1060,665,1072,534,1040,410),
                (1080,510,1079,668,1033,778))
    for px, py, angle in [(1042,426,12),(1020,448,39),(1070,490,-10),
                          (1035,507,35),(1078,551,-16),(1043,569,29),
                          (1074,612,-23),(1042,626,23),(1066,670,-28),(1038,677,15)]:
        leaf = CS.circle(1, 48).scale((1.46,3.43)).rotate(angle)
        stem += leaf.translate((np.array([px,py])-CENTER)*SCALE)
    stem += path((581,1108),(607,1113,653,1106,679,1094),(655,1114,610,1121,581,1116))
    for x,y in [(581,1110),(679,1097)]:
        a = np.arange(10)*np.pi/5
        radius = np.tile([2.25,1.07],5)
        star = CS([np.column_stack([-np.sin(a),np.cos(a)])*radius[:,None]])
        stem += star.translate((np.array([x,y])-CENTER)*SCALE)
    return stem.simplify(.025)


def breakers():
    surf = path((154,609), (150,424,248,407,240,466), (193,444,157,569,189,576),
                (170,685,258,664,275,789), (293,857,345,834,337,785),
                (398,808,367,936,464,969), (263,940,158,765,154,609))
    surf += path((244,455),(313,399,365,510,279,533),(314,497,300,440,244,455))
    surf += path((365,946),(363,895,414,805,450,861),(401,847,433,996,533,1011),
                 (480,1012,406,973,365,946))
    surf += path((513,1015),(452,952,502,853,539,897),(502,904,533,1013,596,1028))
    surf += path((572,1027),(514,973,562,881,601,921),(564,907,586,1049,683,985),
                 (799,925,668,830,775,837),(738,870,807,877,820,795),
                 (895,741,951,828,886,908),(809,992,661,1043,572,1027))
    surf += path((843,779),(849,696,962,625,980,726),(934,673,925,764,914,791))
    surf += path((811,497),(871,418,902,527,955,527),(970,572,926,570,895,510),
                 (825,482,844,545,824,569),(799,552,809,521,831,502))
    for px,py,angle in [(97,506,-12),(71,612,-4),(91,727,15),(129,828,26),(208,901,49)]:
        curl = path((0,0),(-14,-88,72,-89,34,-128),(94,-119,82,-49,40,-59),
                    (70,-76,38,-81,33,-51),(24,-32,13,-9,0,0))
        surf += curl.translate(CENTER*SCALE).rotate(angle).translate((np.array([px,py])-CENTER)*SCALE)
    return surf


def artwork():
    photo = Image.open(HERE.parent/'jiuzhou-class-9/references/badge.jpg').convert('RGB')
    r, g, b = np.asarray(photo, dtype=float).transpose(2, 0, 1)
    y, x = np.indices(r.shape)
    radius = np.hypot((x-585)*SCALE[0], (y-601)*SCALE[1])

    def region(points):
        image = Image.new('1', photo.size)
        ImageDraw.Draw(image).polygon(points, fill=1)
        return np.asarray(image)

    # Keep the tail clear of the brush lettering below it.
    body = region([(361,447),(377,326),(379,240),(478,197),(721,202),(736,365),
                   (687,386),(601,382),(540,382),(541,455),(553,538),(616,468),
                   (651,497),(628,590),(536,623),(430,595),(374,599)])
    tail = region([(540,476),(561,388),(695,383),(791,451),(762,643),
                   (624,735),(600,781),(576,779),(569,735),(677,589),(664,467)])
    claw = region([(330,644),(408,630),(449,598),(532,618),(465,730),(327,723)])
    ink = (r+g+b)/3 < 137
    dragon_mask = ink & (body | tail | claw)
    dragon = outline(nd.binary_closing(dragon_mask, iterations=2), .06)
    dragon = CS.compose([part for part in dragon.decompose() if part.area() > 30])
    # Open a few large crescents through the blue into the white base.
    for px, py, angle in [(421,405,20),(439,422,20),(421,445,20),(446,466,20),
                          (450,387,20),(466,406,20),(636,411,150),(665,420,150),
                          (688,436,150),(680,458,150),(710,511,120),(714,543,120)]:
        cut = CS.circle(1.24, 36) - CS.circle(1.29, 36).translate((.55,.74))
        dragon -= cut.rotate(angle).translate((np.array([px,py])-CENTER)*SCALE)
    fish = outline((r-g > 48) & (r-b > 35) & (x < 1008) & (x < 990 + (y-380)*.12) & (y < 930), .12)
    fish = CS.compose([part for part in fish.decompose() if part.area() > 12])
    fish -= path((218,627),(201,590,229,557,254,531),(227,571,219,594,218,627))
    fish -= path((965,541),(983,570,973,611,951,631),(965,602,970,571,965,541))
    gold = wheat()
    rings = CS.circle(59.7, 720) - CS.circle(58.85, 720)
    rings += CS.circle(48.15, 720) - CS.circle(47.25, 720)
    marks = ink & ~dragon_mask & (radius < 58.25) & (abs(radius-47.72) > 1.12)
    # Retain counters and spacing in the smaller characters.
    lettering = region([(453,838),(569,774),(607,777),(624,749),(775,643),
                        (806,645),(806,748),(569,884),(461,896)])
    text = (radius > 48.8) & ~((x > 980) & (y > 370) & (y < 802)) & ((x > 206) | (y < 380))
    text &= (y < 378) | (y > 918)
    text |= lettering & (y < 890)
    lettering_ink = nd.binary_closing(marks & text, iterations=2)
    lines = outline(lettering_ink, .045)
    lines = CS.compose([p for p in lines.decompose() if p.area() > .93])
    # Two birds and a long curling ribbon above the breakers.
    for px,py in [(746,280),(779,350)]:
        bird = path((px,py),(px+12,py-2,px+28,py+6,px+38,py+18),
                    (px+52,py-3,px+72,py-12,px+88,py-9),
                    (px+64,py+1,px+54,py+10,px+39,py+34),
                    (px+24,py+15,px+17,py+11,px,py+7))
        lines += bird
    lines += path((651,819),(569,956,663,1016,741,915),
                  (784,858,808,859,808,897),(810,952,866,925,895,900),
                  (850,913,829,916,829,877),(826,827,771,847,722,905),
                  (656,983,607,935,676,834))
    lines += path((342,688),(187,734,198,851,275,900),
                  (210,818,265,751,349,702))
    lines += CS.circle(3.55,64).translate((np.array([841,651])-CENTER)*SCALE)
    for px,py,size in [(900,645,1.9),(948,654,1.6),(979,680,1.35)]:
        lines += CS.circle(size,32).translate((np.array([px,py])-CENTER)*SCALE)
    # Four-point stars between the fins and the inscription.
    for px,py,size in [(350,761,3.6),(527,688,2.85),(490,761,2.9)]:
        star = CS([[(0,size),(-.78,.78),(-size,0),(-.78,-.78),
                    (0,-size),(.78,-.78),(size,0),(.78,.78)]])
        lines += star.translate((np.array([px,py])-CENTER)*SCALE)
    lines -= fish.offset(.46) + gold.offset(.75)
    lines = (lines - dragon.offset(.54)).offset(-.15).offset(.15).simplify(.04) + rings
    sparkle = CS([[(-2.72,0),(-.7,.7),(0,2.72),(.7,.7),(2.72,0),
                   (.7,-.7),(0,-2.72),(-.7,-.7)]], md.FillRule.EvenOdd)
    lines -= sparkle.translate((np.array([841,651])-CENTER)*SCALE)
    # Blue underpainting with a thin white cap. Exposed outlines carry the
    # wave design independently of transmission through the white material.
    waves = breakers() ^ CS.circle(58.25, 720)
    waves -= (dragon + fish + gold).offset(.42) + lines.offset(.44)
    waves = waves.offset(-.35).offset(.35).simplify(.06)
    return dragon, lines, waves, fish, gold


def crown(dragon):
    # Distance to the silhouette sets the volume of the two curved strokes.
    image = Image.new('1', (1200, 1200))
    pen = ImageDraw.Draw(image)
    for loop in dragon.to_polygons():
        pen.polygon([tuple(p) for p in loop*10+600], fill=1)
    distance = nd.gaussian_filter(nd.distance_transform_edt(image), 4)

    def sculpt(points):
        u, v, z = points.T
        d = nd.map_coordinates(distance, [v*10+600, u*10+600], order=1)
        t = np.minimum(d/48, 1)
        return np.column_stack([u, v, z*(.84+1.56*t*(2-t))])

    return dragon.extrude(1).refine_to_length(.65).warp_batch(sculpt).simplify(.015)


def mesh(solid):
    data = solid.to_mesh()
    part = trimesh.Trimesh(data.vert_properties[:, :3], data.tri_verts, process=False)
    if (not part.is_volume or not part.nondegenerate_faces().all()
            or any(piece.volume <= 0 for piece in part.split(only_watertight=False, repair=False))):
        raise ValueError(f'Invalid print volume: {solid.status()}')
    return part


def preview(output, volumes, colors):
    image = Image.new('RGB', (2160, 2160), '#edf1f7')
    pen = ImageDraw.Draw(image)
    # Paint upward faces in height order, including the curved blue crown.
    faces = []
    for part, color in zip(volumes, colors):
        for tri, normal in zip(part.triangles, part.face_normals):
            if normal[2] > 0:
                shade = np.clip(.88+.12*normal[2]-.32*normal[0]+.35*normal[1], .6, 1.35)
                rgb = tuple(np.minimum(255, np.array(color)*shade).astype(int))
                faces.append((tri[:,2].mean(), tri[:,:2]*[17,-17]+1080, rgb))
    for _, points, rgb in sorted(faces, key=lambda f: f[0]):
        pen.polygon([tuple(p) for p in points], fill=rgb)
    image.resize((960,960), Image.Resampling.LANCZOS).save(output/'preview.png')


def main():
    output = Path(os.environ['MODEL_OUTPUT_DIR'])
    dragon, lines, waves, fish, gold = artwork()
    blue = crown(dragon) + lines.simplify(.02).extrude(.72) + waves.extrude(.48)
    cap = waves.offset(-.48).offset(-.22).offset(.22).simplify(.05)
    # Leave sweeping blue streaks in the broadest wave faces.
    cap -= path((184,590),(192,671,254,689,249,765),(234,703,178,686,184,590))
    cap -= path((301,812),(326,900,365,930,401,951),(339,920,304,871,301,812))
    cap -= path((648,1015),(735,992,824,956,857,818),(853,949,733,1008,648,1015))
    cap -= path((894,751),(903,717,934,689,965,708),(938,705,915,723,894,751))
    white = cap.extrude(.24).translate((0,0,.48))
    base = CS.circle(60, 720).extrude(BASE)
    solids = [s.translate((0,0,BASE)) for s in (blue, fish.extrude(1.2), gold.extrude(.96), white)]
    solids[-1] += base
    volumes = list(map(mesh, solids))
    labels = ['Blue dragon and lettering', 'Red koi', 'Gold wheat and stars', 'White base and surf']
    colors = [ImageColor.getrgb(c) for c in SETTINGS['colors']]
    preview(output, volumes, colors)
    write_plate(output, SETTINGS, 'jiuzhou-class-9.3mf', 'Class 9',
                [('Badge', 119, 119, volumes)], labels)
    mesh(md.Manifold.batch_boolean(solids, md.OpType.Add).simplify(.002)).export(output/'badge.stl')
    scene = trimesh.Scene()
    for part, name, color in zip(volumes, labels, colors):
        part.visual.face_colors = [*color, 255]
        part.apply_scale(.001)
        scene.add_geometry(part, geom_name=name)
    scene.export(output/'badge.glb', include_normals=True)


if __name__ == '__main__':
    main()
