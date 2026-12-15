"""Report for the curved part with two walls: figure in the agreed design, a plain-language report
and extra checks, so the numbers can be trusted.

Same part and load cases as scripts/arc_two_walls.py (it reuses its geometry):
  A: left end held, 50 N down at the right end
  B: both ends held, 100 N down at the top of the arc

Checks, besides the main result:
  1. layout:  the stress lines start from 4 places (shift 0, 0.25, 0.5, 0.75 of the spacing),
              and the grid is moved by the same parts of its period; this shows how much of the
              result depends on where the first line happens to fall
  2. mass:    engine 3 (matched_stress_lines_exact) trims the stress lines to exactly the grid's
              length, so the comparison is at exactly the same plastic
  3. density: other grid spacings (default 2 and 4 mm), i.e. denser and thinner infill
  4. mesh:    the main case solved again on a coarser mesh (default nw 50)

Run from the repo root:
    python -m scripts.arc_report                 # full run, nw 100 (a few minutes)
    python -m scripts.arc_report --quick         # quick test, coarse mesh, no checks
Writes to results/arc/: arc_report.png, izvestaj.md, arc_report.json
"""
import argparse
import json
import pathlib
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.colors import Normalize
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from shapely import affinity

from genesis.fea import simulate
from genesis.infill import (StressField, infill_region, grid_infill, matched_stress_lines,
                            matched_stress_lines_exact, total_length, load_alignment)
from scripts.arc_two_walls import (arc_profile, arc_mesh, case_a, case_b, sector,
                                   R, W, SWEEP, WALLS, LINE_W, HEIGHT)

BLUE = "#1f4e9c"
GRID_C = "#2b2b2b"
CMAP = "YlOrRd"
ZOOM = {"arc_A": (118, 135), "arc_B": (81, 99)}      # degrees, as in the design
TITLE = {"arc_A": "Slučaj A: levi kraj držan, 50 N nadole na desnom kraju",
         "arc_B": "Slučaj B: oba kraja držana, 100 N nadole na vrhu luka"}


# ----------------------------------------------------------------------------- computation

def grid_at(reg, spacing, off):
    """The +-45 grid, moved sideways by off mm along x (one period is spacing * sqrt(2))."""
    moved = affinity.translate(reg, -off, 0)
    return [affinity.translate(l, off, 0) for l in grid_infill(moved, spacing)]


def variants(field, reg, spacing, shifts, exact):
    out = []
    for s in shifts:
        grid = grid_at(reg, spacing, s * spacing * np.sqrt(2))
        Lg = total_length(grid)
        d, lines, Ls = matched_stress_lines(field, reg, Lg, spacing, shift=s)
        row = {"spacing_mm": spacing, "shift": s,
               "grid_length_mm": round(Lg, 1), "grid_alignment": round(load_alignment(field, grid), 4),
               "stress_spacing_mm": round(d, 3), "stress_length_mm": round(Ls, 1),
               "length_diff_pct": round(100 * (Ls - Lg) / Lg, 2),
               "stress_alignment": round(load_alignment(field, lines), 4)}
        if exact:
            d3, l3, L3, trimmed = matched_stress_lines_exact(field, reg, Lg, spacing, shift=s)
            row.update({"exact_length_mm": round(L3, 1), "exact_trimmed_mm": trimmed,
                        "exact_length_diff_pct": round(100 * (L3 - Lg) / Lg, 2),
                        "exact_alignment": round(load_alignment(field, l3), 4)})
        out.append((row, grid, lines))
        print(f"    spacing {spacing} shift {s}: grid {row['grid_alignment']:.3f}  "
              f"stress {row['stress_alignment']:.3f}" +
              (f"  exact {row['exact_alignment']:.3f}" if exact else ""), flush=True)
    return out


def solve(part, nw):
    verts, tris = arc_mesh(nw)
    sim = simulate(part, verts, tris)
    return sim, StressField(sim, stable=True), len(tris)


def run_case(make, prof, args):
    part = make(prof)
    print(f"{part.key}: {part.load_note}", flush=True)
    t0 = time.time()
    sim, field, ntri = solve(part, args.nw)
    reg = infill_region(part.profile, WALLS, LINE_W)
    main = variants(field, reg, args.spacing, args.shifts, exact=not args.quick)
    dens = [] if args.quick else [variants(field, reg, sp, [0.0], exact=True)[0][0] for sp in args.check_spacings]
    mesh = None
    if not args.quick and args.check_nw:
        sim2, field2, ntri2 = solve(part, args.check_nw)
        r2 = variants(field2, reg, args.spacing, [0.0], exact=False)[0][0]
        mesh = {"nw": args.check_nw, "triangles": ntri2, "p99_vm_MPa": round(sim2["p99_vm"], 3),
                "max_disp_mm": round(sim2["max_disp"], 4), **r2}
    rows = [r for r, _, _ in main]
    # the drawn layout: the one closest to the median, so the picture is a typical one
    sa = np.array([r["stress_alignment"] for r in rows])
    k = int(np.argmin(np.abs(sa - np.median(sa))))
    res = {"case": part.key, "load": part.load_note, "triangles": ntri,
           "p99_vm_MPa": round(sim["p99_vm"], 3), "max_vm_MPa": round(sim["max_vm"], 3),
           "max_disp_mm": round(sim["max_disp"], 4),
           "layouts": rows, "drawn": k, "densities": dens, "mesh_check": mesh,
           "seconds": round(time.time() - t0, 1)}
    return res, part, sim, reg, main[k][1], main[k][2]


# ----------------------------------------------------------------------------- figure

def pick_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    for name in ("Inter", "Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"):
        if name in have:
            return name
    return "DejaVu Sans"


def poly_path(poly):
    return Path(np.asarray(poly.exterior.coords))


def arc_xy(r, a_from, a_to, n=200):
    a = np.radians(np.linspace(a_from, a_to, n))
    return r * np.cos(a), r * np.sin(a)


def draw(ax, part, sim, lines, color, lw, vmax, window=None):
    m = sim["mesh"]
    a_from, a_to = window if window else (90 - SWEEP / 2, 90 + SWEEP / 2)
    shape = part.profile if not window else part.profile.intersection(
        sector(np.radians(a_from), np.radians(a_to)))
    clip = PathPatch(poly_path(shape), transform=ax.transData, fc="none", ec="none")
    ax.add_patch(clip)
    tpc = ax.tripcolor(m.p[0], m.p[1], m.t.T, sim["vm"], cmap=CMAP, shading="flat",
                       norm=Normalize(0, vmax), rasterized=True)
    tpc.set_clip_path(clip)
    for r in part.regions:
        if r.kind != "fixed":
            continue
        g = r.shape.intersection(shape)
        for p in getattr(g, "geoms", [g]):
            if p.is_empty or p.geom_type != "Polygon":
                continue
            ax.fill(*p.exterior.xy, facecolor="#fbf6c4", edgecolor="#4d5f22", hatch="////",
                    linewidth=0, zorder=2)
    lc = LineCollection([np.asarray(l.coords) for l in lines], colors=color, linewidths=lw,
                        capstyle="round", zorder=3)
    lc.set_clip_path(clip)
    ax.add_collection(lc)
    for r_edge in (R + W / 2, R - W / 2):
        ax.plot(*arc_xy(r_edge, a_from, a_to), color="#1a1a1a", lw=1.4 if window else 1.1, zorder=4)
    for r in part.regions:                                  # the load arrow
        if r.kind != "load":
            continue
        c = r.shape.intersection(part.profile).centroid
        tip = (c.x, c.y) if part.key == "arc_A" else (0.0, R + W / 2)
        ang = np.degrees(np.arctan2(tip[1], tip[0]))
        if a_from - 0.5 <= ang <= a_to + 0.5:
            L = 7.0 if window is None else 5.0
            ax.annotate("", xy=tip, xytext=(tip[0], tip[1] + L),
                        arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=2.0, mutation_scale=14), zorder=5)
    bx = shape.bounds
    pad = 1.0
    top = bx[3] + (7.5 if (window and part.key == "arc_B") or (not window and part.key == "arc_B") else 0)
    ax.set_xlim(bx[0] - pad, bx[2] + pad)
    ax.set_ylim(bx[1] - pad, top + pad)
    ax.set_aspect("equal")
    ax.axis("off")


def figure(cases, args, path):
    plt.rcParams.update({"font.family": pick_font(), "hatch.linewidth": 0.6})
    fig = plt.figure(figsize=(13.4, 11.8))
    fig.text(0.5, 0.975, "Zakrivljeni deo sa dva zida: rebra po opterećenju naspram iste rešetke svuda (ista masa)",
             ha="center", va="center", fontsize=15, weight="bold")
    blocks = [(0.945, cases[0]), (0.48, cases[1])]
    for y0, (res, part, sim, reg, grid, lines) in blocks:
        fig.text(0.02, y0, TITLE[part.key], ha="left", va="center", fontsize=14, weight="bold", color=BLUE)
        row = res["layouts"][res["drawn"]]
        vmax = float(np.percentile(sim["vm"], 99))     # relative scale; the 1% peak at the edge of the hold is cut
        for col, (lns, color, name, val) in enumerate((
                (lines, BLUE, "Naša rebra po naponu", row["stress_alignment"]),
                (grid, GRID_C, "Ista rešetka svuda (kao na slici)", row["grid_alignment"]))):
            x0 = 0.03 + col * 0.465
            fig.text(x0 + 0.21, y0 - 0.045, f"{name}\nusklađenost sa opterećenjem {100 * val:.0f}%",
                     ha="center", va="center", fontsize=12, linespacing=1.4)
            ax = fig.add_axes([x0, y0 - 0.24, 0.42, 0.17])
            draw(ax, part, sim, lns, color, 0.9, vmax)
            a1, a2 = ZOOM[part.key]
            fig.text(x0 + 0.21, y0 - 0.262, f"uvećano: {a1}° do {a2}° luka", ha="center", va="center",
                     fontsize=9.5, color="#555555")
            axz = fig.add_axes([x0 + 0.02, y0 - 0.435, 0.38, 0.155])
            draw(axz, part, sim, lns, color, 2.0, vmax, window=(a1, a2))
    cax = fig.add_axes([0.952, 0.20, 0.012, 0.60])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0, 1), cmap=CMAP), cax=cax)
    cb.set_ticks([])
    cb.outline.set_linewidth(0.8)
    cb.set_label("napon (von Mises), relativno: svetlo = malo, tamno = mnogo", fontsize=9.5, labelpad=8)
    cax.yaxis.set_label_position("left")
    fig.text(0.02, 0.008,
             f"Pretpostavke: poluprečnik {R:g} mm, luk {SWEEP:g}°, širina {W:g} mm, {WALLS} zida po {str(LINE_W).replace('.', ',')} mm, "
             f"razmak rešetke {args.spacing:g} mm, ista ukupna dužina linija u oba crteža. "
             f"2D model, pun izotropan PLA; ne predviđa silu loma.",
             ha="left", va="bottom", fontsize=9, color="#444444")
    fig.savefig(path, dpi=args.dpi)
    plt.close(fig)


# ----------------------------------------------------------------------------- report

def dec(x, f):
    return format(x, f).replace(".", ",")


def pct(x):
    return f"{100 * x:.0f}%"


def gain(s, g):
    return f"{100 * (s / g - 1):+.0f}%"


def report(cases, args, path, png_name):
    rs = [c[0] for c in cases]
    L = []
    w = L.append
    w("# Ispuna koja prati opterećenje: zakrivljeni deo sa dva zida\n")
    w(f"![Rebra po naponu naspram iste rešetke svuda]({png_name})\n")
    w("## Šta pokušavamo\n")
    w("3D štampač ne pravi deo pun iznutra. Napravi spoljne zidove, a unutra položi mrežu tankih linija, "
      "ispunu. Ta mreža je danas svuda ista: kosa rešetka, isto gusta i isto okrenuta, bez obzira na to kako "
      "će deo biti opterećen.\n")
    w("Mi prvo izračunamo kako se sila kreće kroz deo, pa linije ispune položimo duž tih pravaca, kao rebra. "
      "Plastike je isto koliko i u rešetki: linije su ukupno iste dužine, deo je iste mase. Razlika je samo u "
      "tome kuda linije idu.\n")
    w("## Deo i opterećenja\n")
    w(f"Luk poluprečnika {R:g} mm, {SWEEP:g}°, širok {W:g} mm, sa {WALLS} zida po {str(LINE_W).replace('.', ',')} mm. "
      f"Rešetka na ±45° sa razmakom {args.spacing:g} mm.\n")
    w("- **Slučaj A:** levi kraj držan, 50 N nadole na desnom kraju. Luk se savija kao prut.")
    w("- **Slučaj B:** oba kraja držana, 100 N nadole na vrhu. Sila se ispod mesta pritiska razliva kao lepeza.\n")
    w("## Rezultat\n")
    w("**Usklađenost sa opterećenjem** govori koliki deo linija ide u pravcu u kom je deo na tom mestu "
      "najviše opterećen; mesta pod većim naponom se više računaju. 100% bi značilo da svaka linija ide "
      "tačno duž sile.\n")
    w("| | Ista rešetka svuda | Rebra po naponu | Razlika |")
    w("|---|---|---|---|")
    for r in rs:
        row = r["layouts"][r["drawn"]]
        w(f"| Slučaj {r['case'][-1]} | {pct(row['grid_alignment'])} | {pct(row['stress_alignment'])} | "
          f"{gain(row['stress_alignment'], row['grid_alignment'])} |")
    w("\nBrojevi su za raspored linija sa slike. Koliko se menjaju kad se linije polože drugačije, "
      "pokazuju provere ispod.\n")
    if args.quick:
        w("_Ovo je brza proba (gruba mreža, bez provera); za izveštaj pokreni pun proračun._\n")
    else:
        w("## Koliko smo sigurni\n")
        w(f"**1. Raspored linija.** Ista ispuna može da se položi na više jednako dobrih načina, zavisno od toga "
          f"gde padne prva linija. Proračun je ponovljen sa {len(args.shifts)} početna položaja i za rebra i za rešetku.\n")
        w("| | Rešetka (min–maks) | Rebra (min–maks) | Razlika (min–maks) |")
        w("|---|---|---|---|")
        for r in rs:
            g = [x["grid_alignment"] for x in r["layouts"]]
            s = [x["stress_alignment"] for x in r["layouts"]]
            d = [x["stress_alignment"] / x["grid_alignment"] - 1 for x in r["layouts"]]
            w(f"| Slučaj {r['case'][-1]} | {pct(min(g))}–{pct(max(g))} | {pct(min(s))}–{pct(max(s))} | "
              f"{100 * min(d):+.0f}% do {100 * max(d):+.0f}% |")
        w("")
        w("**2. Tačno ista masa.** Rebra se prvo traže tako da im je ukupna dužina u okviru 2% od rešetke. "
          "U proveri je višak odsečen, pa je dužina tačno ista kao kod rešetke.\n")
        w("| | Najveće odstupanje dužine | Rebra, tačno ista dužina (min–maks) |")
        w("|---|---|---|")
        for r in rs:
            dd = max(abs(x["length_diff_pct"]) for x in r["layouts"])
            e = [x["exact_alignment"] for x in r["layouts"]]
            w(f"| Slučaj {r['case'][-1]} | {dec(dd, '.1f')}% | {pct(min(e))}–{pct(max(e))} |")
        w("")
        w("**3. Gušća i ređa ispuna.** Ista poređenja sa drugim razmakom rešetke.\n")
        w("| | Razmak | Rešetka | Rebra | Razlika |")
        w("|---|---|---|---|---|")
        for r in rs:
            for x in sorted(r["densities"] + [r["layouts"][0]], key=lambda x: x["spacing_mm"]):
                w(f"| Slučaj {r['case'][-1]} | {dec(x['spacing_mm'], 'g')} mm | {pct(x['grid_alignment'])} | "
                  f"{pct(x['stress_alignment'])} | {gain(x['stress_alignment'], x['grid_alignment'])} |")
        w("")
        if rs[0]["mesh_check"]:
            w("**4. Gustina mreže proračuna.** Isti proračun na ređoj mreži.\n")
            w("| | Mreža | Rešetka | Rebra | Pomeranje | 99. percentil napona |")
            w("|---|---|---|---|---|---|")
            for r in rs:
                m, b = r["mesh_check"], r["layouts"][0]
                w(f"| Slučaj {r['case'][-1]} | {m['triangles']} trouglova | {pct(m['grid_alignment'])} | "
                  f"{pct(m['stress_alignment'])} | {dec(m['max_disp_mm'], '.3f')} mm | {dec(m['p99_vm_MPa'], '.1f')} MPa |")
                w(f"| | {r['triangles']} trouglova | {pct(b['grid_alignment'])} | {pct(b['stress_alignment'])} | "
                  f"{dec(r['max_disp_mm'], '.3f')} mm | {dec(r['p99_vm_MPa'], '.1f')} MPa |")
            w("")
        # one sentence that the numbers decide
        all_rows = [x for r in rs for x in r["layouts"] + r["densities"]]
        worse = [x for x in all_rows if x["stress_alignment"] <= x["grid_alignment"]]
        if not worse:
            w(f"**Ukupno:** u svih {len(all_rows)} varijanti rebra po naponu prate opterećenje bolje od rešetke iste mase.\n")
        else:
            w(f"**Ukupno:** u {len(worse)} od {len(all_rows)} varijanti rebra nisu bolja od rešetke; vidi tabele.\n")
    w("## Šta ovo još ne tvrdi\n")
    w("Usklađenost pokazuje koliko linije prate opterećenje; ne predviđa koliko će deo izdržati. "
      f"Proračun je u 2D, PLA je uzet kao pun, ujednačen materijal, a visina dela kao {HEIGHT:g} mm "
      "(menja samo iznos napona, ne pravce). Da li ovakav deo zaista nosi više, pokazaće štampa i "
      "ispitivanje kidanjem.\n")
    path.write_text("\n".join(L), encoding="utf-8")


# ----------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nw", type=int, default=100, help="elements across the width (default 100)")
    ap.add_argument("--spacing", type=float, default=3.0, help="grid spacing in mm (default 3.0)")
    ap.add_argument("--shifts", type=float, nargs="+", default=[0.0, 0.25, 0.5, 0.75])
    ap.add_argument("--check-spacings", type=float, nargs="*", default=[2.0, 4.0])
    ap.add_argument("--check-nw", type=int, default=50, help="coarser mesh for the mesh check (0: skip)")
    ap.add_argument("--quick", action="store_true", help="coarse mesh, one layout, no checks")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--out", default="results/arc")
    args = ap.parse_args()
    if args.quick:
        args.nw, args.shifts = min(args.nw, 20), [0.0]

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    prof = arc_profile()
    cases = [run_case(make, prof, args) for make in (case_a, case_b)]
    png = out / "arc_report.png"
    figure(cases, args, png)
    report(cases, args, out / "izvestaj.md", png.name)
    (out / "arc_report.json").write_text(json.dumps(
        {"part": {"radius_mm": R, "sweep_deg": SWEEP, "width_mm": W, "height_mm": HEIGHT,
                  "walls": WALLS, "line_width_mm": LINE_W},
         "settings": {"nw": args.nw, "spacing_mm": args.spacing, "shifts": args.shifts,
                      "check_spacings": args.check_spacings, "check_nw": args.check_nw, "quick": args.quick},
         "cases": [c[0] for c in cases], "seconds": round(time.time() - t0, 1)}, indent=2), encoding="utf-8")
    print(f"\nsaved {png}, {out / 'izvestaj.md'}, {out / 'arc_report.json'}  ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
