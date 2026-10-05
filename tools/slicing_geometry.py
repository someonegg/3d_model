"""Check archived geometry against the input STL."""
import xml.etree.ElementTree as ET
import numpy as np
import trimesh
from scipy.spatial import cKDTree

def check_archive_geometry(archive, source, *, tolerance=2e-5):
    """Collect mode cannot attach a stale slice to a newer STL."""
    meshes = []
    for name in archive.namelist():
        if not name.endswith('.model'):
            continue
        for mesh in ET.fromstring(archive.read(name)).findall('.//{*}mesh'):
            vertices = [[float(v.attrib[k]) for k in ('x', 'y', 'z')] for v in mesh.findall('./{*}vertices/{*}vertex')]
            faces = [[int(f.attrib[k]) for k in ('v1', 'v2', 'v3')] for f in mesh.findall('./{*}triangles/{*}triangle')]
            meshes.append(trimesh.Trimesh(vertices, faces, process=False))
    actual = trimesh.util.concatenate(meshes)
    expected = trimesh.load(source, force='mesh')
    assert len(actual.faces) == len(expected.faces), 'stale sliced mesh topology'
    for m in (actual, expected):
        m.apply_translation(-m.bounds.mean(axis=0))
    np.testing.assert_allclose(actual.extents, expected.extents, atol=tolerance)
    for a, b in ((actual, expected), (expected, actual)):
        distances, _ = cKDTree(a.triangles_center).query(b.triangles_center)
        assert max(distances) < tolerance, 'sliced geometry differs from current STL'
