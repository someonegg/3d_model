"""Coordinates of the artwork are in source pixels. Heights are in mm."""
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.spatial import Delaunay
import trimesh


def relief(photo, radius):
    def area(points):
        mask = Image.new('1', photo.size)
        ImageDraw.Draw(mask).polygon(points, fill=1)
        return np.asarray(mask)

    def dome(mask, foot, crown, width, blur):
        distance = nd.distance_transform_edt(mask)
        t = np.minimum(distance / width, 1)
        return nd.gaussian_filter(foot * mask + crown * np.sqrt(t * (2-t)), blur)

    rgb = np.asarray(photo, dtype=float)
    r, g, b = rgb.transpose(2, 0, 1)
    ink = rgb.mean(2) < 135
    # Separate the two strokes of the dragon from the adjacent lettering.
    body = area([(345,449),(377,326),(379,240),(478,197),(721,202),(730,365),(669,387),
                 (529,382),(491,424),(480,503),(553,538),(616,468),
                 (651,497),(628,590),(536,623),(430,595),(374,599)])
    tail = area([(540,476),(561,388),(695,383),(791,451),(762,643),
                 (624,735),(600,781),(576,779),(569,735),(677,589),(664,467)])
    claw = area([(330,644),(408,630),(449,598),(532,618),(465,730),(327,723)])
    dragon = ink & (body | tail | claw)
    dragon = nd.binary_closing(dragon, iterations=2)
    # Foam and white portions of the fish share the volume of the waves.
    surf = area([(151,570),(196,420),(232,393),(299,386),(354,425),
                 (369,511),(326,570),(345,494),(303,541),(260,534),
                 (315,603),(332,637),(300,709),(312,800),(390,779),
                 (425,754),(452,782),(412,840),(452,837),(455,930),
                 (490,937),(497,884),(534,873),(545,933),(583,891),
                 (609,906),(608,955),(650,975),(699,939),(718,848),
                 (744,836),(749,802),(786,819),(788,785),(851,755),
                 (890,692),(956,656),(999,706),(970,944),(592,1050),
                 (278,966),(144,784)]) & (radius < 39.4)
    surf |= area([(792,482),(859,438),(954,508),(982,636),(941,642),
                  (940,575),(899,515),(856,501),(837,584),(801,590)])
    blue = (b-r > 29) & (b > 125) & ~dragon
    red = (r-g > 50) & (r-b > 35)
    gold = nd.binary_fill_holes(nd.binary_closing((r-b > 60) & (g > 110) & ~red, iterations=4))
    rim = 0.48 * np.clip((radius-39.1)/0.7, 0, 1)
    rim += .38 * np.exp(-((radius-39.8)/.38)**2)
    rim += .48 * np.clip((radius-48.7)/.8, 0, 1)
    letters = dome(ink & ~dragon & (np.abs(radius-39.8) > .65), .39, .31, 6, 1.35)
    waves = dome(surf, .12, 1.22, 60, 7)
    waves += dome(blue, .14, .46, 17, 3)
    fish = dome(red, .48, 1.75, 35, 2.6)
    wheat = dome(gold, .34, .86, 20, 2)
    height = np.maximum.reduce([waves + .36*letters, letters, fish + .45*waves,
                                wheat, dome(dragon, .85, 2.7, 55, 3)])
    return rim + height * np.clip((49.2-radius)/.55, 0, 1)


def main():
    out = Path(os.environ['MODEL_OUTPUT_DIR'])
    photo = Image.open(Path(__file__).parents[1]/'references/badge.jpg').convert('RGB')
    y, x = np.indices((photo.height, photo.width))
    u, v = (x-585)/10.76, (601-y)/10.84
    radius = np.hypot(u, v)
    h = relief(photo, radius)
    # Sample densely at curved edges and sparsely on flat enamel.
    gy, gx = np.gradient(h)
    detail = nd.maximum_filter(np.hypot(gx, gy), 7)
    step = np.select([detail > .055, detail > .008], [2, 4], default=12)
    keep = (radius < 49.78) & (x % step == 0) & (y % step == 0)
    a = np.arange(720)*np.pi/360
    xy = np.vstack([np.column_stack([u[keep], v[keep]]),
                    50*np.column_stack([np.cos(a), np.sin(a)])])
    z = np.r_[h[keep], np.full(len(a), .96)]
    face = trimesh.Trimesh(np.column_stack([xy, z]), Delaunay(xy).simplices,
                           process=False)
    uv = (xy * [10.76, 10.84] + [585.5, photo.height-601.5])/photo.size
    face.visual = trimesh.visual.TextureVisuals(uv=uv, material=trimesh.visual.material.PBRMaterial(
        name='Enamel', baseColorTexture=photo, metallicFactor=.04, roughnessFactor=.52))
    scene = trimesh.Scene()

    def add(mesh, name):
        mesh.apply_scale(.001)
        scene.add_geometry(mesh, geom_name=name, node_name=name)

    add(face, 'Relief')
    profile = [(0,-3.6),(48.9,-3.6),(49.55,-3.43),(49.9,-3.05),
               (50,-2.7),(50,-1.65),(49.88,-1.5),(49.88,-1.2),
               (50,-1.05),(50,.96)]
    edge = trimesh.creation.revolve(profile, sections=720)
    # revolve connects the final profile point back to the axis. Leave the face open.
    edge.update_faces(np.ptp(edge.triangles[:, :, 2], axis=1) < 4)
    edge.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
        name='Midnight blue', baseColorFactor=[23,42,77,255], metallicFactor=.48,
        roughnessFactor=.32))
    add(edge, 'Setting')
    scene.export(out/'model.glb', include_normals=True)

    shade = np.clip((1 + 4*gx + 5*gy)/np.sqrt(1+90*(gx*gx+gy*gy)), .52, 1.14)
    pixels = np.asarray(photo)*shade[..., None]
    pixels[radius > 50] = [239,242,247]
    Image.fromarray(pixels.clip(0,255).astype('uint8')).crop((6,18,1164,1184)).resize(
        (960,960), Image.Resampling.LANCZOS).save(out/'preview.png')


if __name__ == '__main__':
    main()
