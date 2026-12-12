"""Triangle meshes of 2D profiles (for the stress simulation) and extruded STL files (for slicing)."""
import pathlib
import numpy as np
from shapely.geometry import Polygon

# Ready-made meshes of the test parts. With these, the compute pool needs no mesher at all,
# so it runs on any Python version, and every computer uses exactly the same mesh.
CACHE = pathlib.Path(__file__).resolve().parent / "meshes"


def _ring_segments(coords, offset):
    pts = np.asarray(coords)[:-1]
    n = len(pts)
    segs = [(offset + i, offset + (i + 1) % n) for i in range(n)]
    return pts, segs


def _cache_file(key, max_area):
    return CACHE / f"{key}_a{max_area:g}.npz"


def triangulate(profile: Polygon, max_area=0.8, key=None, use_cache=True):
    """Return (vertices, triangles). Uses the ready-made mesh for a named part if it matches."""
    if key and use_cache:
        f = _cache_file(key, max_area)
        if f.exists():
            d = np.load(f)
            if abs(float(d["profile_area"]) - profile.area) <= 1e-6 * profile.area:
                return d["vertices"], d["triangles"]
    try:
        import triangle as tr
    except ImportError:
        raise SystemExit(
            "This needs the 'triangle' package to make a new mesh, and it is not installed.\n"
            "The compute pool does not need it: its meshes come ready-made in genesis/meshes/.\n"
            "If you changed a part, install it with: pip install triangle  (Python 3.10 to 3.13)")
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


def save_cache(key, profile: Polygon, max_area):
    v, t = triangulate(profile, max_area, use_cache=False)
    CACHE.mkdir(exist_ok=True)
    np.savez_compressed(_cache_file(key, max_area), vertices=v, triangles=t.astype(np.int32),
                        profile_area=np.float64(profile.area))
    return len(t)


def extrude_stl(profile: Polygon, height: float, path: str):
    import trimesh
    mesh = trimesh.creation.extrude_polygon(profile, height)
    mesh.export(path)
    return mesh
