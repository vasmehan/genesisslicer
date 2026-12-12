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
