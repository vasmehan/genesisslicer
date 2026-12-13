"""The research plan for the simulation phase, and the generator that opens its batches.

Nobody has to write new jobs by hand: when fewer than LOW jobs are left open, the next
batch of this plan is added to pool/jobs.json (GitHub Actions runs this after every merge).
The plan is fixed and in order, so every computer agrees on the same jobs.

The phase asks one question: do stress-line infills run more of their length along the load
than a grid with the same plastic, across parts, densities, load directions, wall counts,
mesh sizes and stress-line layouts, and by how much? When the plan is done, the simulation
phase ends; the next step is real prints and breaking tests.

  python pool/plan.py          add the next batch if open jobs are low
  python pool/plan.py --show   print the plan and where it stands
"""
import argparse, json, pathlib

POOL = pathlib.Path(__file__).resolve().parent
LOW = 1500

PARTS = ["cantilever", "beam", "l_bracket", "hook", "tensile"]
DENS = [10, 12, 15, 18, 20, 25, 30, 35, 40]


def _tag(t):
    return "t0" if t == 0 else (f"tp{t}" if t > 0 else f"tm{-t}")


def sweep6():
    """Walls and layouts: 1, 3 and 4 walls, three load directions, three stress-line layouts."""
    jobs = []
    for part in PARTS:
        for pct in DENS:
            for t in (0, 15, -15):
                for w in (1, 3, 4):
                    for s in (25, 50, 75):
                        jobs.append({"id": f"sweep6-{part}-{pct}-{_tag(t)}-w{w}-s{s}", "batch": "sweep6", "part": part,
                                     "infill_pct": pct, "load_angle_deg": t, "walls": w, "grid_spacing_mm": round(90 / pct, 2),
                                     "max_triangle_area_mm2": 0.3, "engine": 2, "shift": s / 100})
    return {"batch": "sweep6", "engine": 2,
            "title": "Walls and layouts: does the gain hold with 1, 3 or 4 walls, whichever way the lines start?",
            "notes": "Every part at nine densities, three load directions, 1, 3 or 4 walls, each in three layouts of the stress lines. Simulation only.",
            "jobs": jobs}


def sweep7():
    """Mesh and layouts: coarser and finer meshes, three stress-line layouts."""
    jobs = []
    for part in PARTS:
        for pct in DENS:
            for area, tag in ((0.5, "m05"), (0.2, "m02")):
                for s in (25, 50, 75):
                    jobs.append({"id": f"sweep7-{part}-{pct}-t0-{tag}-s{s}", "batch": "sweep7", "part": part,
                                 "infill_pct": pct, "load_angle_deg": 0, "grid_spacing_mm": round(90 / pct, 2),
                                 "max_triangle_area_mm2": area, "engine": 2, "shift": s / 100})
    return {"batch": "sweep7", "engine": 2,
            "title": "Mesh and layouts: does the gain hold on coarser and finer meshes, whichever way the lines start?",
            "notes": "Every part at nine densities with a coarser and a finer mesh, each in three layouts of the stress lines. Simulation only.",
            "jobs": jobs}


SHIFTS = (0, 25, 50, 75)


def sweep8():
    """Steep loads: the load turned 45, 60 or 90 degrees, four stress-line layouts."""
    jobs = []
    for part in PARTS:
        for pct in DENS:
            for t in (45, -45, 60, -60, 90):
                for s in SHIFTS:
                    jobs.append({"id": f"sweep8-{part}-{pct}-{_tag(t)}-s{s}", "batch": "sweep8", "part": part,
                                 "infill_pct": pct, "load_angle_deg": t, "grid_spacing_mm": round(90 / pct, 2),
                                 "max_triangle_area_mm2": 0.3, "engine": 2, "shift": s / 100})
    return {"batch": "sweep8", "engine": 2,
            "title": "Steep loads: does the gain hold when the load turns 45, 60 or 90 degrees?",
            "notes": "Every part at nine densities, the load turned 45, 60 or 90 degrees, each in four layouts of the stress lines. Simulation only.",
            "jobs": jobs}


def sweep9():
    """Walls under tilted loads: 1, 3 and 4 walls with the load turned 30 degrees either way."""
    jobs = []
    for part in PARTS:
        for pct in DENS:
            for t in (30, -30):
                for w in (1, 3, 4):
                    for s in SHIFTS:
                        jobs.append({"id": f"sweep9-{part}-{pct}-{_tag(t)}-w{w}-s{s}", "batch": "sweep9", "part": part,
                                     "infill_pct": pct, "load_angle_deg": t, "walls": w, "grid_spacing_mm": round(90 / pct, 2),
                                     "max_triangle_area_mm2": 0.3, "engine": 2, "shift": s / 100})
    return {"batch": "sweep9", "engine": 2,
            "title": "Walls under tilted loads: does the gain hold with 1, 3 or 4 walls when the load turns 30 degrees?",
            "notes": "Every part at nine densities, the load turned 30 degrees either way, 1, 3 or 4 walls, each in four layouts of the stress lines. Simulation only.",
            "jobs": jobs}


def sweep10():
    """Mesh check under tilted loads: coarser and finer meshes with the load turned 15 or 30 degrees."""
    jobs = []
    for part in PARTS:
        for pct in DENS:
            for area, tag in ((0.5, "m05"), (0.2, "m02")):
                for t in (15, -15, 30, -30):
                    for s in (0, 50):
                        jobs.append({"id": f"sweep10-{part}-{pct}-{_tag(t)}-{tag}-s{s}", "batch": "sweep10", "part": part,
                                     "infill_pct": pct, "load_angle_deg": t, "grid_spacing_mm": round(90 / pct, 2),
                                     "max_triangle_area_mm2": area, "engine": 2, "shift": s / 100})
    return {"batch": "sweep10", "engine": 2,
            "title": "Mesh check under tilted loads: do the numbers stay put on coarser and finer meshes when the load turns?",
            "notes": "Every part at nine densities with a coarser and a finer mesh, the load turned 15 or 30 degrees either way, two layouts of the stress lines. Simulation only.",
            "jobs": jobs}


def sweep11():
    """All the other load directions: every 5 degrees from -85 to 85 not run yet, two stress-line layouts."""
    angles = [a for a in range(-85, 90, 5) if abs(a) not in (0, 10, 15, 20, 30, 45, 60)]
    jobs = []
    for part in PARTS:
        for pct in DENS:
            for t in angles:
                for s in (0, 50):
                    jobs.append({"id": f"sweep11-{part}-{pct}-{_tag(t)}-s{s}", "batch": "sweep11", "part": part,
                                 "infill_pct": pct, "load_angle_deg": t, "grid_spacing_mm": round(90 / pct, 2),
                                 "max_triangle_area_mm2": 0.3, "engine": 2, "shift": s / 100})
    return {"batch": "sweep11", "engine": 2,
            "title": "Every load direction: does the gain hold all the way round, every 5 degrees?",
            "notes": "Every part at nine densities, the load turned every 5 degrees from -85 to 85 (the angles not run before), two layouts of the stress lines. Simulation only.",
            "jobs": jobs}


# Batches already in pool/jobs.json come first; these are opened one by one after them.
PLAN = [sweep6, sweep7, sweep8, sweep9, sweep10, sweep11]
PHASE = ["sweep2", "sweep3", "sweep4", "sweep5", "heavy1", "sweep6", "sweep7", "sweep8", "sweep9", "sweep10", "sweep11"]   # engine 2 batches of this phase


def phase_total(d=None):
    d = d or json.loads((POOL / "jobs.json").read_text())
    have = {b["batch"]: len(b["jobs"]) for b in d["batches"]}
    return sum(have.get(k) or len(next(f for f in PLAN if f.__name__ == k)()["jobs"]) for k in PHASE)


def extend(path=POOL / "jobs.json"):
    d = json.loads(path.read_text())
    have = {b["batch"] for b in d["batches"]}
    done = {f.stem for f in (POOL / "results").glob("*.json")}
    try:
        from pooljob import sent_job_ids
        done |= sent_job_ids()             # results already sent and waiting for the check
    except ImportError:
        pass
    open_n = sum(1 for k in d["queue"] for b in d["batches"] if b["batch"] == k for j in b["jobs"] if j["id"] not in done)
    nxt = next((f for f in PLAN if f.__name__ not in have), None)
    if nxt is None or open_n >= LOW:
        return None
    b = nxt()
    d["batches"].append(b)
    d["queue"].append(b["batch"])
    path.write_text(json.dumps(d, indent=2))
    return b


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()
    if args.show:
        d = json.loads((POOL / "jobs.json").read_text())
        have = {b["batch"] for b in d["batches"]}
        print(f"Simulation phase: {phase_total(d)} jobs in all.")
        for f in PLAN:
            print(f"  {f.__name__}: {len(f()['jobs'])} jobs, {'open' if f.__name__ in have else 'waiting'}")
        return
    b = extend()
    print(f"Opened batch {b['batch']} with {len(b['jobs'])} jobs." if b else "No new batch needed right now.")


if __name__ == "__main__":
    main()
