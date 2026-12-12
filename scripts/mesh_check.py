"""Test: do the round 1 numbers hold when the mesh is about 2.7 times finer?

If the comparison only came from a coarse mesh, the gain would move a lot.
Writes results/mesh_check.json and adds an entry to the compute log.
Usage: python scripts/mesh_check.py
"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from genesis.parts import all_parts
from scripts.run_all import analyze
from scripts.runlog import Timer, log_run

COARSE, FINE = 0.8, 0.3   # largest triangle area, mm²


def main():
    timer = Timer()
    rows = []
    for part in all_parts():
        r = {"key": part.key, "name": part.name}
        for label, area in (("coarse", COARSE), ("fine", FINE)):
            a = analyze(part, area)
            r[label] = {
                "max_triangle_area_mm2": area, "elements": a["elements"],
                "peak_stress_mpa": round(a["sim"]["p99_vm"], 1),
                "grid_alignment_pct": round(a["grid_alignment"] * 100, 1),
                "stress_alignment_pct": round(a["stress_alignment"] * 100, 1),
                "gain_pts": round((a["stress_alignment"] - a["grid_alignment"]) * 100, 1),
            }
        r["gain_change_pts"] = round(r["fine"]["gain_pts"] - r["coarse"]["gain_pts"], 1)
        rows.append(r)
        print(f"{part.key:10s} gain coarse {r['coarse']['gain_pts']:5.1f}  fine {r['fine']['gain_pts']:5.1f}  change {r['gain_change_pts']:+.1f}")
    worst = max(abs(r["gain_change_pts"]) for r in rows)
    passed = worst <= 3.0
    out = {"test": "mesh refinement", "coarse_area_mm2": COARSE, "fine_area_mm2": FINE,
           "pass_rule": "gain changes by at most 3 points on every part", "passed": passed,
           "worst_change_pts": worst, "parts": rows}
    (ROOT / "results" / "mesh_check.json").write_text(json.dumps(out, indent=2))
    log_run(
        what="Test: mesh refinement check (2.7x finer mesh)",
        seconds=timer.seconds(),
        result=("Passed" if passed else "Did not pass") + f": the gain moved by at most {worst:.1f} points on a finer mesh",
    )
    from scripts.page import write_page
    meta = json.loads((ROOT / "results" / "results.json").read_text())
    write_page(meta, ROOT / "results" / "index.html")


if __name__ == "__main__":
    main()
