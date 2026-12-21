"""Shared insignia and static previews for the two Mandelbrick models."""
import numpy as np
import trimesh
from PIL import Image

# Trace the white silhouette in the inventory icon's local coordinates.
# Compensate for the tilt of the visible face before placing the relief.
crest = [
    (0, 7), (2.6, 4.2), (1.2, .5), (5.1, 3.8),
    (5.6, 0), (8.3, 5.4), (13, 7.1), (11.1, 14),
    (9.9, 11.2), (7.5, 11.2), (1.1, 16.6), (1.8, 13.8),
    (5.9, 10.1), (3.2, 8.9), (6.5, 6.3), (4.4, 5.3),
    (1.1, 8.4),
]
aperture = [(6.5, 9.6), (8.2, 7), (10.3, 7.9), (9.6, 9.6)]

def preview(scene, path, finishes):
    size = 1200
    pixels = np.full((size,size,3), [19,24,33], dtype=np.uint8)
    depth = np.full((size,size), -np.inf)
    view = scene.copy()
    for angle, axis in [(-.82,[0,1,0]),(.21,[1,0,0])]:
        for part in view.geometry.values():
            part.apply_transform(trimesh.transformations.rotation_matrix(angle, axis))
    for key, mesh in view.geometry.items():
        rgb = np.array(list(bytes.fromhex(finishes[key][0])))
        for tri, normal in zip(mesh.triangles, mesh.face_normals):
            if normal[2] <= 0:
                continue
            a,b,c = tri*[6500,-6500,6500]+[600,600,0]
            lo, hi = np.min([a,b,c],0), np.max([a,b,c],0)
            lo, hi = np.clip([lo, hi], 0, size-1)
            sy,sx = np.s_[int(lo[1]):int(hi[1])+1,int(lo[0]):int(hi[0])+1]
            y,x = np.ogrid[sy,sx]
            u,v = b-a,c-a
            det = u[0]*v[1]-v[0]*u[1]
            if abs(det)<1e-8:
                continue
            s = ((x-a[0])*v[1]-(y-a[1])*v[0])/det
            t = ((y-a[1])*u[0]-(x-a[0])*u[1])/det
            z = a[2]+s*u[2]+t*v[2]
            mask = (s>=0)&(t>=0)&(s+t<=1)&(z>depth[sy,sx])
            depth[sy,sx][mask] = z[mask]
            light = max(0,normal@[-.51,.62,.59])
            shade = 1 if finishes[key][3] else .53+.66*light
            pixels[sy,sx][mask] = np.clip(rgb*shade+65*light**14,0,255)
    Image.fromarray(pixels).resize((600,600), Image.Resampling.LANCZOS).save(path)


