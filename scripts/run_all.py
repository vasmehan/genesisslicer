"""Run the whole simulation round: parts -> STL -> stress field -> infill comparison -> results page.

Usage: python scripts/run_all.py
Writes parts/*.stl, results/*.png, results/results.json and results/index.html.
"""
import json, os, sys, time, datetime, pathlib
# Same numbers on every computer: OpenBLAS (under numpy) picks its maths kernel by processor, and the
# AVX-512 kernels add up in a different order, which moves the stress lines on curved edges (hook).
# Haswell kernels run on every processor with AVX2 and give what ryzen9 (Zen 2) gives anyway.
os.environ.setdefault("OPENBLAS_CORETYPE", "Haswell")
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap

from genesis.parts import all_parts
from genesis.mesh import triangulate, extrude_stl
from genesis.fea import simulate, simulate_cached, PLA
from genesis.infill import (StressField, infill_region, grid_infill, matched_stress_lines,
                            matched_stress_lines_exact, total_length, load_alignment)

GRID_SPACING = 3.0     # mm between lines of one family, about 25-30% infill with a 0.45 mm line
LINE_W = 0.45
CMAP = LinearSegmentedColormap.from_list("gs", ["#f4f1ea", "#f6c9a8", "#e0561b", "#7a2406"])
INK, QUIET, EDGE = "#16181d", "#737885", "#9a9d9f"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": EDGE})


def outline(ax, profile, lw=1.0):
    for ring in [profile.exterior] + list(profile.interiors):
        x, y = ring.xy
        ax.plot(x, y, color=INK, lw=lw)


def regions(ax, part):
    for r in part.regions:
        c = part.profile.centroid
        g = r.shape.centroid
        if r.kind == "load":
            fx, fy = r.force
            n = np.hypot(fx, fy)
            span = max(part.profile.bounds[2] - part.profile.bounds[0], part.profile.bounds[3] - part.profile.bounds[1])
            L = 0.12 * span
            ax.annotate("", xy=(g.x, g.y), xytext=(g.x - fx / n * L, g.y - fy / n * L),
                        arrowprops=dict(arrowstyle="-|>", color="#2457c5", lw=1.6))
        else:
            sh = r.shape
            for q in getattr(sh, "geoms", [sh]):
                if hasattr(q, "exterior"):
                    ax.fill(*q.exterior.xy, color="#2457c5", alpha=0.35, lw=0)


def _frame(part):
    minx, miny, maxx, maxy = part.profile.bounds
    w, h = maxx - minx, maxy - miny
    pad = 0.06 * max(w, h)
    fig_w = 7.0
    fig_h = max(1.8, fig_w * (h + 2 * pad) / (w + 2 * pad))
    fig = plt.figure(figsize=(fig_w, fig_h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(minx - pad, maxx + pad); ax.set_ylim(miny - pad, maxy + pad)
    ax.set_aspect("equal"); ax.axis("off")
    return fig, ax


def _field(ax, sim, alpha=1.0):
    """Smooth (nodal-averaged) von Mises field, so the mesh does not show."""
    m = sim["mesh"]
    p, t = m.p.T, m.t.T
    vm_nodes = StressField(sim).vm(p)
    ax.tripcolor(p[:, 0], p[:, 1], t, np.clip(np.nan_to_num(vm_nodes), 0, sim["p99_vm"]), cmap=CMAP,
                 vmin=0, vmax=sim["p99_vm"], shading="gouraud", alpha=alpha)


def _save(fig, path):
    fig.savefig(path, dpi=170, facecolor="white")
    plt.close(fig)


def plot_stress(part, sim, field, path):
    """Stress field with short ticks along the main principal direction."""
    import shapely
    fig, ax = _frame(part)
    _field(ax, sim)
    minx, miny, maxx, maxy = part.profile.bounds
    step = max(maxx - minx, maxy - miny) / 34
    X, Y = np.meshgrid(np.arange(minx + step / 2, maxx, step), np.arange(miny + step / 2, maxy, step))
    P = np.stack([X.ravel(), Y.ravel()], 1)
    P = P[shapely.contains_xy(part.profile.buffer(-step * 0.3), P[:, 0], P[:, 1])]
    s1d = field.direction(P, 1)
    sxx, syy, sxy = field.tensor(P)
    c, sn = s1d[:, 0], s1d[:, 1]
    sig1 = sxx * c * c + syy * sn * sn + 2 * sxy * c * sn
    c2, s2_ = -sn, c
    sig2 = sxx * c2 * c2 + syy * s2_ * s2_ + 2 * sxy * c2 * s2_
    use2 = np.abs(sig2) > np.abs(sig1)
    d = np.where(use2[:, None], np.stack([c2, s2_], 1), s1d)
    L = step * 0.38
    segs = np.stack([P - d * L, P + d * L], 1)
    ok = np.isfinite(segs).all(axis=(1, 2))
    ax.add_collection(LineCollection(segs[ok], colors=INK, linewidths=0.7, alpha=0.75))
    outline(ax, part.profile, 1.1)
    regions(ax, part)
    _save(fig, path)


def plot_infill(part, sim, lines, color, path):
    fig, ax = _frame(part)
    _field(ax, sim, alpha=0.28)
    segs = [np.asarray(l.coords) for l in lines]
    ax.add_collection(LineCollection(segs, colors=color, linewidths=1.0))
    outline(ax, part.profile, 1.1)
    regions(ax, part)
    _save(fig, path)


def tilt_load(part, degrees):
    """The same part with every load turned by `degrees` in the print plane (positive = counterclockwise)."""
    import dataclasses, math
    if not degrees:
        return part
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    regions = [dataclasses.replace(r, force=(c * r.force[0] - s * r.force[1], s * r.force[0] + c * r.force[1]))
               if r.kind == "load" else r for r in part.regions]
    return dataclasses.replace(part, regions=regions)


def refine_mesh(v, tri, times):
    """Split every triangle into four, `times` times over (same shape, 4x the triangles each time)."""
    if not times:
        return v, tri
    from skfem import MeshTri
    m = MeshTri(np.ascontiguousarray(np.asarray(v, float).T), np.ascontiguousarray(np.asarray(tri, dtype=np.int64).T)).refined(int(times))
    return m.p.T, m.t.T


def analyze(part, max_area=0.8, spacing=GRID_SPACING, load_angle=0, walls=2, refine=0, engine=1, shift=0.0):
    """Stress field, both infills and the comparison numbers for one part.

    engine 2 rounds the stress field so every computer gets the same stress lines (see StressField);
    engine 3 also trims the stress lines to exactly the grid's length (see matched_stress_lines_exact);
    shift moves the first stress line sideways by that part of the spacing, for another valid layout."""
    part = tilt_load(part, load_angle)
    v, tri = triangulate(part.profile, max_area, key=part.key)
    v, tri = refine_mesh(v, tri, refine)
    sim = simulate_cached(part, v, tri)     # saved and reused when GENESIS_FEA_CACHE is set
    field = StressField(sim, stable=engine >= 2)
    reg = infill_region(part.profile, walls, LINE_W)
    grid = grid_infill(reg, spacing)
    Lg = total_length(grid)
    trimmed = None
    if engine >= 3:
        d, lines, Ls, trimmed = matched_stress_lines_exact(field, reg, Lg, spacing, shift=shift)
    else:
        d, lines, Ls = matched_stress_lines(field, reg, Lg, spacing, shift=shift)
    return {
        "trimmed": trimmed,
        "sim": sim, "field": field, "grid": grid, "lines": lines, "d": d, "Lg": Lg, "Ls": Ls,
        "elements": len(tri),
        "grid_alignment": load_alignment(field, grid),
        "stress_alignment": load_alignment(field, lines),
    }


def main():
    from scripts.runlog import Timer, log_run
    timer = Timer()
    out = ROOT / "results"
    (ROOT / "parts").mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)
    rows = []
    for part in all_parts():
        t0 = time.time()
        stl = ROOT / "parts" / f"{part.key}.stl"
        extrude_stl(part.profile, part.height, str(stl))
        a = analyze(part)
        sim, field, grid, lines, d, Lg, Ls = a["sim"], a["field"], a["grid"], a["lines"], a["d"], a["Lg"], a["Ls"]
        stats = {"grid_alignment": a["grid_alignment"], "stress_alignment": a["stress_alignment"]}
        plot_stress(part, sim, field, out / f"{part.key}_stress.png")
        plot_infill(part, sim, grid, "#3d4350", out / f"{part.key}_grid.png")
        plot_infill(part, sim, lines, "#e0561b", out / f"{part.key}_lines.png")
        rows.append({
            "key": part.key, "name": part.name, "description": part.description,
            "load": part.load_note, "print_height_mm": part.height,
            "volume_cm3": round(part.volume / 1000, 2),
            "solid_mass_g_pla": round(part.volume / 1000 * 1.24, 1),
            "peak_stress_mpa": round(sim["p99_vm"], 1),
            "max_displacement_mm": round(sim["max_disp"], 3),
            "grid_length_mm": round(Lg), "stress_length_mm": round(Ls),
            "length_diff_pct": round((Ls - Lg) / Lg * 100, 1),
            "stress_line_spacing_mm": round(d, 2),
            "grid_alignment_pct": round(stats["grid_alignment"] * 100, 1),
            "stress_alignment_pct": round(stats["stress_alignment"] * 100, 1),
            "stl": f"../parts/{part.key}.stl",
            "stress_png": f"{part.key}_stress.png", "grid_png": f"{part.key}_grid.png",
            "lines_png": f"{part.key}_lines.png", "grid_lines": len(grid), "stress_lines": len(lines),
            "seconds": round(time.time() - t0, 1),
        })
        print(f"{part.key:10s} grid {Lg:7.0f} mm  stress {Ls:7.0f} mm  align {stats['grid_alignment']*100:4.1f}% -> {stats['stress_alignment']*100:4.1f}%")
    meta = {
        "round": 1,
        "date": datetime.date.today().isoformat(),
        "kind": "simulation",
        "measured": False,
        "material": {"name": "PLA (nominal)", **PLA, "density_g_cm3": 1.24},
        "infill": {"grid_spacing_mm": GRID_SPACING, "line_width_mm": LINE_W, "perimeters": 2},
        "parts": rows,
    }
    (out / "results.json").write_text(json.dumps(meta, indent=2))
    gains = [r["stress_alignment_pct"] - r["grid_alignment_pct"] for r in rows]
    log_run(
        what="Round 1 simulation: five parts, grid vs stress-line infill",
        seconds=timer.seconds(),
        result=f"+{sum(gains) / len(gains):.1f} points along the load on average, same plastic within "
               f"{max(abs(r['length_diff_pct']) for r in rows):.1f}%",
    )
    from scripts.page import write_page
    write_page(meta, out / "index.html")


if __name__ == "__main__":
    main()
