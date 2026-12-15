"""Curved part with two walls: stress-line infill against a +-45 grid of the same mass.

Part: a 90 degree arc, centreline radius 100 mm, 10 mm wide, two walls of 0.45 mm.
The arc is symmetric: its ends point down-left and down-right, its top is at x = 0.
  A: left end held, 50 N down at the right end
  B: both ends held, 100 N down at the top of the arc

The mesh is a structured mesh of the arc, made here (no 'triangle' package needed), and it is
much finer than the usual 0.8 mm^2 triangles: with the default --nw 20 the elements are about
0.5 x 0.5 mm. Run from the repo root:

    python -m scripts.arc_two_walls
    python -m scripts.arc_two_walls --nw 30 --spacing 3.0 --out results/arc
"""
import argparse
import json
import pathlib
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from shapely.geometry import Polygon

from genesis.parts import Part, Region
from genesis.fea import simulate
from genesis.infill import (StressField, infill_region, grid_infill, matched_stress_lines,
                            total_length, load_alignment)

R = 100.0          # centreline radius, mm
W = 10.0           # width, mm
SWEEP = 90.0       # degrees
HEIGHT = 10.0      # print height (Z), mm; not given, it only scales the stress, not its directions
WALLS = 2
LINE_W = 0.45
A0, A1 = np.radians(90 - SWEEP / 2), np.radians(90 + SWEEP / 2)   # right end, left end


def arc_profile(n=400):
    a = np.linspace(A0, A1, n)
    ro, ri = R + W / 2, R - W / 2
    outer = np.stack([ro * np.cos(a), ro * np.sin(a)], 1)
    inner = np.stack([ri * np.cos(a[::-1]), ri * np.sin(a[::-1])], 1)
    return Polygon(np.vstack([outer, inner]))


def arc_mesh(nw):
    """Structured triangles: nw across the width, about the same size along the arc."""
    na = int(round(np.radians(SWEEP) * R / (W / nw)))
    r = np.linspace(R - W / 2, R + W / 2, nw + 1)
    a = np.linspace(A0, A1, na + 1)
    Rr, Aa = np.meshgrid(r, a)                       # (na+1, nw+1)
    verts = np.stack([(Rr * np.cos(Aa)).ravel(), (Rr * np.sin(Aa)).ravel()], 1)
    idx = np.arange((na + 1) * (nw + 1)).reshape(na + 1, nw + 1)
    p00, p01, p10, p11 = idx[:-1, :-1], idx[:-1, 1:], idx[1:, :-1], idx[1:, 1:]
    # alternate the diagonal so the mesh has no preferred direction
    flip = ((np.arange(na)[:, None] + np.arange(nw)[None, :]) % 2).astype(bool)
    t1 = np.where(flip[..., None], np.stack([p00, p01, p11], -1), np.stack([p00, p01, p10], -1))
    t2 = np.where(flip[..., None], np.stack([p00, p11, p10], -1), np.stack([p01, p11, p10], -1))
    tris = np.vstack([t1.reshape(-1, 3), t2.reshape(-1, 3)])
    # counter-clockwise orientation
    x, y = verts[tris, 0], verts[tris, 1]
    a2 = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    tris[a2 < 0] = tris[a2 < 0][:, [0, 2, 1]]
    return verts, tris.astype(np.int64)


def sector(a_from, a_to, r_in=R - W, r_out=R + W, n=16):
    """Part of the ring between two angles (radians), for held and loaded regions."""
    a = np.linspace(a_from, a_to, n)
    pts = [(r_out * np.cos(t), r_out * np.sin(t)) for t in a] + \
          [(r_in * np.cos(t), r_in * np.sin(t)) for t in a[::-1]]
    return Polygon(pts)


def end_angle(mm):
    return mm / R


def case_a(prof):
    da = end_angle(4.0)       # 4 mm of each end
    return Part("arc_A", "Arc, case A", "left end held, 50 N down at the right end", prof, HEIGHT,
                [Region(sector(A1 - da, A1 + 0.01), "fixed"),
                 Region(sector(A0 - 0.01, A0 + da), "load", (0.0, -50.0))],
                "50 N down at the right end, left end held")


def case_b(prof):
    da = end_angle(4.0)
    top = end_angle(3.0)      # 6 mm of the outer edge at the top
    return Part("arc_B", "Arc, case B", "both ends held, 100 N down at the top", prof, HEIGHT,
                [Region(sector(A1 - da, A1 + 0.01), "fixed"),
                 Region(sector(A0 - 0.01, A0 + da), "fixed"),
                 Region(sector(np.pi / 2 - top, np.pi / 2 + top, r_in=R + W / 2 - 0.3), "load", (0.0, -100.0))],
                "100 N down at the top, both ends held")


def analyze(part, verts, tris, spacing):
    t0 = time.time()
    sim = simulate(part, verts, tris)
    field = StressField(sim, stable=True)
    reg = infill_region(part.profile, WALLS, LINE_W)
    grid = grid_infill(reg, spacing)
    Lg = total_length(grid)
    d, lines, Ls = matched_stress_lines(field, reg, Lg, spacing)
    res = {
        "case": part.key, "load": part.load_note,
        "elements": int(len(tris)), "nodes": int(len(verts)),
        "max_vm_MPa": round(sim["max_vm"], 3), "p99_vm_MPa": round(sim["p99_vm"], 3),
        "max_disp_mm": round(sim["max_disp"], 4),
        "grid_spacing_mm": spacing, "grid_length_mm": round(Lg, 1),
        "stress_line_spacing_mm": round(d, 3), "stress_line_length_mm": round(Ls, 1),
        "length_diff_pct": round(100 * (Ls - Lg) / Lg, 2),
        "grid_alignment": round(load_alignment(field, grid), 4),
        "stress_alignment": round(load_alignment(field, lines), 4),
        "seconds": round(time.time() - t0, 1),
    }
    res["alignment_gain_pct"] = round(100 * (res["stress_alignment"] / res["grid_alignment"] - 1), 1)
    return res, sim, reg, grid, lines


def draw(ax, part, sim, reg, lines, title, color):
    m = sim["mesh"]
    tpc = ax.tripcolor(m.p[0], m.p[1], m.t.T, sim["vm"], cmap="Greys", shading="flat", rasterized=True)
    ax.plot(*part.profile.exterior.xy, color="0.3", lw=0.6)
    ax.plot(*reg.exterior.xy, color="0.55", lw=0.4, ls="--")
    ax.add_collection(LineCollection([np.asarray(l.coords) for l in lines], colors=color, linewidths=0.6))
    for r in part.regions:
        c = "#1f77b4" if r.kind == "fixed" else "#d62728"
        g = r.shape.intersection(part.profile)
        for poly in getattr(g, "geoms", [g]):
            ax.fill(*poly.exterior.xy, color=c, alpha=0.6, lw=0)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9)
    ax.axis("off")
    return tpc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nw", type=int, default=20, help="elements across the 10 mm width (default 20, about 0.5 mm)")
    ap.add_argument("--spacing", type=float, default=3.0, help="grid line spacing in mm (default 3.0, as in run_all)")
    ap.add_argument("--out", default="results/arc", help="output folder")
    args = ap.parse_args()

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    prof = arc_profile()
    verts, tris = arc_mesh(args.nw)
    print(f"mesh: {len(tris)} triangles, {len(verts)} nodes, about {W / args.nw:.2f} mm")

    fig, axes = plt.subplots(2, 2, figsize=(12, 8.5))
    results = []
    for row, make in enumerate((case_a, case_b)):
        part = make(prof)
        print(f"{part.key}: {part.load_note} ...", flush=True)
        res, sim, reg, grid, lines = analyze(part, verts, tris, args.spacing)
        results.append(res)
        print(json.dumps(res, indent=2))
        draw(axes[row, 0], part, sim, reg, grid,
             f"{'AB'[row]}: grid +-45, {args.spacing} mm, {res['grid_length_mm']} mm\n"
             f"load alignment {res['grid_alignment']:.3f}", "#ff7f0e")
        tpc = draw(axes[row, 1], part, sim, reg, lines,
                   f"{'AB'[row]}: stress lines, {res['stress_line_spacing_mm']} mm, {res['stress_line_length_mm']} mm "
                   f"({res['length_diff_pct']:+.1f}%)\nload alignment {res['stress_alignment']:.3f} "
                   f"({res['alignment_gain_pct']:+.1f}% vs grid)", "#2ca02c")
        fig.colorbar(tpc, ax=axes[row, :].tolist(), shrink=0.7, label="von Mises, MPa")
    fig.suptitle(f"Arc R{R:g} mm, {SWEEP:g} deg, {W:g} mm wide, {WALLS} walls x {LINE_W} mm; "
                 f"mesh {len(tris)} triangles. Blue: held, red: load.", fontsize=10)
    png = out / "arc_two_walls.png"
    fig.savefig(png, dpi=200)
    (out / "arc_two_walls.json").write_text(json.dumps(
        {"part": {"radius_mm": R, "sweep_deg": SWEEP, "width_mm": W, "height_mm": HEIGHT,
                  "walls": WALLS, "line_width_mm": LINE_W},
         "mesh": {"nw": args.nw, "triangles": int(len(tris))}, "cases": results}, indent=2))
    print()
    print(f"{'case':8} {'grid':>8} {'stress':>8} {'gain':>8} {'mass diff':>10}")
    for r in results:
        print(f"{r['case']:8} {r['grid_alignment']:8.3f} {r['stress_alignment']:8.3f} "
              f"{r['alignment_gain_pct']:+7.1f}% {r['length_diff_pct']:+9.2f}%")
    print(f"saved {png} and {out / 'arc_two_walls.json'}")


if __name__ == "__main__":
    main()
