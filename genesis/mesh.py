"""Triangle meshes of 2D profiles (for the stress simulation) and extruded STL files (for slicing)."""
import numpy as np
import triangle as tr
import trimesh
from shapely.geometry import Polygon


def _ring_segments(coords, offset):
    pts = np.asarray(coords)[:-1]
    n = len(pts)
    segs = [(offset + i, offset + (i + 1) % n) for i in range(n)]
    return pts, segs


def triangulate(profile: Polygon, max_area=0.8):
    verts, segs, holes = [], [], []
    off = 0
    rings = [profile.exterior] + list(profile.interiors)
    for k, ring in enumerate(rings):
        pts, s = _ring_segments(ring.coords, off)
        verts.append(pts)
        segs += s
        off += len(pts)
        if k > 0:
            holes.append(Polygon(ring).representative_point().coords[0])
    data = {"vertices": np.vstack(verts), "segments": np.array(segs)}
    if holes:
        data["holes"] = np.array(holes)
    m = tr.triangulate(data, f"pq30a{max_area}")
    return m["vertices"], m["triangles"]


def extrude_stl(profile: Polygon, height: float, path: str):
    mesh = trimesh.creation.extrude_polygon(profile, height)
    mesh.export(path)
    return mesh
