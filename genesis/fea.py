"""2D plane-stress linear elastic simulation with scikit-fem.

This is the first, simple physical model: a solid, isotropic part. It shows where the load
flows and in which direction, which is what stress-line infill needs. It does not predict
breaking force of a printed part; that needs measured material data and real prints.
"""
import numpy as np
from skfem import MeshTri, Basis, ElementVector, ElementTriP1, asm, condense, solve
from skfem.models.elasticity import linear_elasticity, lame_parameters
from shapely.geometry import Point
from shapely.prepared import prep

PLA = {"E": 3500.0, "nu": 0.35}  # MPa; nominal values, to be replaced by measured ones


def simulate(part, verts, tris, material=PLA):
    mesh = MeshTri(verts.T.copy(), tris.T.copy())
    e = ElementVector(ElementTriP1())
    basis = Basis(mesh, e)
    E, nu = material["E"], material["nu"]
    lam, mu = lame_parameters(E, nu)
    lam = 2 * lam * mu / (lam + 2 * mu)  # plane stress
    K = asm(linear_elasticity(lam, mu), basis) * part.height

    f = np.zeros(basis.N)
    fixed_dofs = []
    nodes = mesh.p.T
    for reg in part.regions:
        pr = prep(reg.shape.buffer(1e-6))
        inside = np.array([pr.contains(Point(x, y)) for x, y in nodes])
        idx = np.where(inside)[0]
        if len(idx) == 0:
            raise ValueError(f"{part.key}: region {reg.kind} has no nodes")
        dx = basis.nodal_dofs[0, idx]
        dy = basis.nodal_dofs[1, idx]
        if reg.kind == "fixed":
            fixed_dofs += list(dx) + list(dy)
        elif reg.kind == "roller_y":
            fixed_dofs += list(dy)
        elif reg.kind == "load":
            f[dx] += reg.force[0] / len(idx)
            f[dy] += reg.force[1] / len(idx)
    u = solve(*condense(K, f, D=np.unique(fixed_dofs)))

    # constant strain triangles: stress per element
    ux, uy = u[basis.nodal_dofs[0]], u[basis.nodal_dofs[1]]
    t = mesh.t.T
    p = mesh.p.T
    x, y = p[t, 0], p[t, 1]
    area2 = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    b = np.stack([y[:, 1] - y[:, 2], y[:, 2] - y[:, 0], y[:, 0] - y[:, 1]], 1) / area2[:, None]
    c = np.stack([x[:, 2] - x[:, 1], x[:, 0] - x[:, 2], x[:, 1] - x[:, 0]], 1) / area2[:, None]
    exx = (b * ux[t]).sum(1)
    eyy = (c * uy[t]).sum(1)
    gxy = (c * ux[t]).sum(1) + (b * uy[t]).sum(1)
    k = E / (1 - nu ** 2)
    sxx = k * (exx + nu * eyy)
    syy = k * (eyy + nu * exx)
    sxy = k * (1 - nu) / 2 * gxy
    s_avg = (sxx + syy) / 2
    rad = np.sqrt(((sxx - syy) / 2) ** 2 + sxy ** 2)
    s1, s2 = s_avg + rad, s_avg - rad
    vm = np.sqrt(sxx ** 2 - sxx * syy + syy ** 2 + 3 * sxy ** 2)
    theta1 = 0.5 * np.arctan2(2 * sxy, sxx - syy)  # direction of s1
    centroids = np.stack([x.mean(1), y.mean(1)], 1)
    disp = np.sqrt(ux ** 2 + uy ** 2)
    return {
        "mesh": mesh, "u": u, "ux": ux, "uy": uy,
        "sxx": sxx, "syy": syy, "sxy": sxy, "s1": s1, "s2": s2, "vm": vm,
        "theta1": theta1, "centroids": centroids,
        "max_vm": float(vm.max()), "p99_vm": float(np.percentile(vm, 99)),
        "max_disp": float(disp.max()),
    }


# ---------------------------------------------------------------------------------------------
# Saved simulations
#
# The simulation is the step that needs the most memory and time, and it depends only on the part
# (shape, supports, load and its angle), the mesh and the material, not on the infill. Many jobs share
# one: every density, wall count and line shift of a part, load angle and mesh. simulate_cached() saves
# each simulation once, compressed (numpy's zip format), and later jobs load it instead of solving again.
# The numbers loaded are exactly the ones saved, so results are the same either way.
#
# Off unless the folder is given (argument or GENESIS_FEA_CACHE). The compute pool turns it on; the
# check on GitHub leaves it off, so it always solves from scratch.

_ARRAYS = ("u", "ux", "uy", "sxx", "syy", "sxy", "s1", "s2", "vm", "theta1", "centroids")
_SCALARS = ("max_vm", "p99_vm", "max_disp")


def _cache_key(part, verts, tris, material):
    import hashlib, pathlib, pickle
    h = hashlib.sha256()
    h.update(pathlib.Path(__file__).read_bytes())            # this file's code: a change here starts afresh
    h.update(pickle.dumps((part, sorted(material.items())), protocol=4))
    h.update(np.ascontiguousarray(verts, dtype=np.float64).tobytes())
    h.update(np.ascontiguousarray(tris, dtype=np.int64).tobytes())
    return h.hexdigest()[:32]


def simulate_cached(part, verts, tris, material=PLA, cache_dir=None):
    import os, pathlib
    folder = cache_dir or os.environ.get("GENESIS_FEA_CACHE")
    if not folder:
        return simulate(part, verts, tris, material)
    try:
        key = _cache_key(part, verts, tris, material)
    except Exception:                                       # a part that can't be hashed: just solve
        return simulate(part, verts, tris, material)
    path = pathlib.Path(folder) / f"{part.key}-{key}.npz"
    if path.exists():
        try:
            with np.load(path) as d:
                sim = {k: d[k] for k in _ARRAYS}
                sim.update({k: float(d[k]) for k in _SCALARS})
                sim["mesh"] = MeshTri(d["p"].copy(), d["t"].copy())
            return sim
        except Exception:                                   # unreadable (cut short, older format): solve again
            pass
    sim = simulate(part, verts, tris, material)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp.npz")
        np.savez_compressed(tmp, p=sim["mesh"].p, t=sim["mesh"].t,
                            **{k: sim[k] for k in _ARRAYS}, **{k: np.float64(sim[k]) for k in _SCALARS})
        os.replace(tmp, path)                               # whole file or nothing, even with workers side by side
    except OSError:
        pass                                                # a full disk only means no saving
    return sim
