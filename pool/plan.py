"""The research plan for the simulation phase, and the generator that opens its batches.

Nobody has to write new jobs by hand: when fewer than LOW jobs are left open, the next
batch of this plan is added to pool/jobs.json (GitHub Actions runs this after every merge).
The plan is fixed and in order, so every computer agrees on the same jobs. After the fixed
batches, explore batches cover every combination on a coarse grid, and then the simulation phase ends.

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
# A redo batch opens once at most this many jobs before it are still open. Those last ones are
# mostly results the check left out because they came out different on GitHub; the computer that
# made them keeps its own copy and never runs them again, so waiting for them would stop the pool.
# They stay open for any other computer.
STRAGGLERS = 300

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


# ---------------------------------------------------------------------------------------------
# After the fixed batches: an endless plan, so runners never run out of work.
#
# Each explore batch is stored in pool/jobs.json only as {"batch", "level", "start", "end"} under
# the key "explore"; its jobs are worked out from those numbers by explore_jobs(), the same on every
# computer. Level 0 is a grid of 117,600 jobs over every part, 14 densities, every 5 degrees of load,
# 1 to 4 walls, four stress-line layouts and three meshes, visited in a spread-out order so every
# batch covers the whole space. Level 1 is a much finer grid (about 7.6 million jobs).
# NEVER change LEVELS or the order below once explore batches exist: add a new level at the end.
# Combinations a fixed batch already ran are skipped.

EXPLORE_SIZE = 1000
LEVELS = [
    {"part": PARTS, "pct": [8, 10, 12, 15, 18, 20, 25, 30, 35, 40, 45, 50, 55, 60],
     "angle": list(range(-85, 95, 5)), "walls": [1, 2, 3, 4], "shift": [0, 0.25, 0.5, 0.75], "area": [0.2, 0.3, 0.5]},
    {"part": PARTS, "pct": list(range(8, 61)), "angle": list(range(-89, 91)), "walls": [1, 2, 3, 4],
     "shift": [i / 8 for i in range(8)], "area": [0.2, 0.25, 0.3, 0.4, 0.5]},
]
_AXES = ["part", "pct", "angle", "walls", "shift", "area"]
# Only the coarse grid (level 0) is opened. Its 51,000+ results already settle the average gain to
# about 0.04 points, so the fine grid (level 1, about 7.6 million jobs) would add no new answer.
EXPLORE_LEVELS = 1


def _level_size(lv):
    n = 1
    for a in _AXES:
        n *= len(LEVELS[lv][a])
    return n


def _stride(n):
    """A step that visits every index of 0..n-1 once, in a spread-out order."""
    from math import gcd
    a = int(n * 0.6180339887) | 1
    while gcd(a, n) != 1:
        a += 2
    return a


def _point(lv, p):
    """The p-th combination of level lv, in the spread-out order."""
    L = LEVELS[lv]
    i = (_stride(_level_size(lv)) * p + 7) % _level_size(lv)
    out = {}
    for a in reversed(_AXES):
        i, r = divmod(i, len(L[a]))
        out[a] = L[a][r]
    return out


def _key(part, pct, angle, walls, shift, area):
    return (part, float(pct), float(angle), int(walls), round(float(shift), 4), round(float(area), 4))


def _skip(lv, q, fixed):
    if _key(*(q[a] for a in _AXES)) in fixed:
        return True
    for k in range(lv):                       # already on an earlier, coarser level
        if all(q[a] in LEVELS[k][a] for a in _AXES):
            return True
    return False


def fixed_keys(d):
    """Combinations the fixed batches already ran (engine 2, no extra refinement). redoblas only runs
    earlier jobs again, so it adds none: with it, the explore batches would lose those jobs."""
    out = set()
    for b in d["batches"]:
        if b["batch"] in FIXUP:
            continue
        for j in b["jobs"]:
            if j.get("engine") == 2 and not j.get("refine"):
                out.add(_key(j["part"], j["infill_pct"], j.get("load_angle_deg", 0), j.get("walls", 2),
                             j.get("shift", 0.0), j["max_triangle_area_mm2"]))
    return out


def _job(name, q):
    pct, t = q["pct"], q["angle"]
    return {"id": f"{name}-{q['part']}-{pct}-{_tag(t)}-w{q['walls']}-s{round(q['shift'] * 1000)}-m{round(q['area'] * 100)}",
            "batch": name, "part": q["part"], "infill_pct": pct, "load_angle_deg": t, "walls": q["walls"],
            "grid_spacing_mm": round(90 / pct, 2), "max_triangle_area_mm2": q["area"], "engine": 2, "shift": q["shift"]}


def explore_jobs(e, fixed):
    """The jobs of one explore batch, from its stored level, start and end."""
    return [_job(e["batch"], q) for q in (_point(e["level"], p) for p in range(e["start"], e["end"]))
            if not _skip(e["level"], q, fixed)]


def explore_batch(e, fixed):
    return {"batch": e["batch"], "engine": 2,
            "title": "Exploring: does the gain hold everywhere, across every part, density, load direction, wall count, layout and mesh?",
            "notes": f"Level {e['level']} of the endless plan, combinations {e['start']} to {e['end'] - 1} in a spread-out order. Simulation only.",
            "jobs": explore_jobs(e, fixed)}


def expand(d):
    """jobs.json as everyone reads it: the stored batches plus the explore batches worked out."""
    if not d.get("explore"):
        return d
    fixed = fixed_keys(d)
    d = dict(d, batches=list(d["batches"]), queue=list(d["queue"]))
    for e in d["explore"]:
        d["batches"].append(explore_batch(e, fixed))
        d["queue"].append(e["batch"])
    return d


def _next_explore(d, fixed):
    ex = d.get("explore") or []
    lv, start = (ex[-1]["level"], ex[-1]["end"]) if ex else (0, 0)
    while lv < EXPLORE_LEVELS:
        n = _level_size(lv)
        if start < n:
            end, got = start, 0
            while end < n and got < EXPLORE_SIZE:
                if not _skip(lv, _point(lv, end), fixed):
                    got += 1
                end += 1
            return {"batch": f"explore{len(ex) + 1}", "level": lv, "start": start, "end": end}
        lv, start = lv + 1, 0
    return None


# ---------------------------------------------------------------------------------------------
# After the whole plan: the 8% cases again, with engine 3.
#
# At 8% infill the stress lines are about 11 mm apart, so one line more or less changes their
# total length by more than the 2% allowed, and engine 2 often could not give the stress lines
# the same plastic as the grid (the hook matched in only about half the cases). Engine 3 takes
# the extra length off the lines laid last, so both infills use the same plastic (see
# genesis/infill.py, matched_stress_lines_exact). Every 8% job of the coarse grid runs again as a
# redo8 job, which names the result it replaces; the old result then no longer counts in the
# statistics. The batch opens only when the rest of the plan is done (all but at most STRAGGLERS
# open jobs), so it runs last.

REDO_PCT = 8
# Later the same for 10% and 12%, where fewer runs missed (about 1 in 10 and 1 in 20). Those two also
# take the runs of the fixed batches at that density; each combination runs once and replaces every
# earlier result with the same settings. They open in this order, each after everything before is done
# (all but at most STRAGGLERS open jobs).
REDO_MORE = [10, 12]


def _redo_keys(d, pct):
    """The combinations a redo batch at pct covers: the fixed batches at pct, then the coarse grid at pct."""
    keys = sorted(k for k in fixed_keys(d) if k[1] == pct) if pct != REDO_PCT else []
    fixed = fixed_keys(d)
    grid = [_key(*(q[a] for a in _AXES)) for q in (_point(0, p) for p in range(_level_size(0)))
            if q["pct"] == pct and not _skip(0, q, fixed)]
    return keys + grid


def redo_size(d=None):
    """How many redo jobs there will be: every point of the coarse grid at 8%, and at 10% and 12%
    also the combinations the fixed batches ran."""
    d = d or json.loads((POOL / "jobs.json").read_text())
    n8 = sum(1 for p in range(_level_size(0)) if _point(0, p)["pct"] == REDO_PCT)
    return n8 + sum(len(_redo_keys(d, pct)) for pct in REDO_MORE)


def redo8(full):
    """The redo8 batch, from the explore batches as everyone works them out (full = expand(jobs.json))."""
    jobs = []
    for b in full["batches"]:
        if not b["batch"].startswith("explore"):
            continue
        for j in b["jobs"]:
            if j["infill_pct"] == REDO_PCT:
                jobs.append({**j, "id": "redo8-" + j["id"].split("-", 1)[1], "batch": "redo8", "engine": 3, "replaces": j["id"]})
    return {"batch": "redo8", "engine": 3,
            "title": "8% again: the same plastic in both infills, every time",
            "notes": "Every 8% job of the coarse grid again with engine 3, which trims the stress lines to exactly the grid's length. Each result replaces the earlier 8% result it names. Simulation only.",
            "jobs": jobs}


def redo_more(full, pct):
    """redo10 or redo12: every engine 2 combination at pct (fixed and explore batches) once more with engine 3."""
    name = f"redo{pct}"
    olds = {}
    for b in full["batches"]:
        if b["batch"] in PHASE or b["batch"].startswith("explore"):
            for j in b["jobs"]:
                if j["infill_pct"] == pct and j.get("engine") == 2 and not j.get("refine"):
                    k = _key(j["part"], j["infill_pct"], j.get("load_angle_deg", 0), j.get("walls", 2),
                             j.get("shift", 0.0), j["max_triangle_area_mm2"])
                    olds.setdefault(k, []).append(j["id"])
    jobs = []
    for k in sorted(olds):
        q = dict(zip(_AXES, (k[0], pct, int(k[2]), k[3], k[4], k[5])))
        jobs.append({**_job(name, q), "engine": 3, "replaces": sorted(olds[k])})
    return {"batch": name, "engine": 3,
            "title": f"{pct}% again: the same plastic in both infills, every time",
            "notes": f"Every {pct}% combination of the plan again with engine 3, which trims the stress lines to exactly the grid's length. Each result replaces the earlier {pct}% results with the same settings. Simulation only.",
            "jobs": jobs}


REDO_ORDER = ["redo8"] + [f"redo{p}" for p in REDO_MORE]

# Results that came out different once every computer used the same maths kernels (16 Dec 2026, PR #744):
# OpenBLAS picks its kernels by processor, and on processors with AVX-512 (some home computers, GitHub's
# check computers) the stress field differs in its last digits, enough for engine 2's rounding to go the
# other way at some points, and the stress lines on curved edges, mostly the hook, come out different. Results
# made and checked that way before PR #744 passed their check, but no longer reproduce. redoblas runs each
# of them once more with the same settings and engine; each job names the result it replaces. It holds
# only results that still count (not already replaced by redo8/10/12), and it is stored in pool/jobs.json
# as it is, not worked out here.
FIXUP = ["redoblas"]


def next_redo(full, have):
    """The next redo batch that is not open yet, or None."""
    for name in REDO_ORDER:
        if name not in have:
            return redo8(full) if name == "redo8" else redo_more(full, int(name[4:]))
    return None


def replaced_ids(jobs_by_id):
    """{old job id: redo job id} for every redo job."""
    out = {}
    for jid, j in jobs_by_id.items():
        r = j.get("replaces")
        for old in ([r] if isinstance(r, str) else r or []):
            out[old] = jid
    return out


# Batches already in pool/jobs.json come first; these are opened one by one after them.
PLAN = [sweep6, sweep7, sweep8, sweep9, sweep10, sweep11]
PHASE = ["sweep2", "sweep3", "sweep4", "sweep5", "heavy1", "sweep6", "sweep7", "sweep8", "sweep9", "sweep10", "sweep11"]   # engine 2 batches of this phase


def phase_total(d=None):
    d = d or json.loads((POOL / "jobs.json").read_text())
    have = {b["batch"]: len(b["jobs"]) for b in d["batches"]}
    return sum(have.get(k) or len(next(f for f in PLAN if f.__name__ == k)()["jobs"]) for k in PHASE)


def plan_size(d=None):
    """Every job of the simulation phase: the fixed batches plus the whole coarse explore grid.
    The site's progress bar counts against this number."""
    d = d or json.loads((POOL / "jobs.json").read_text())
    fixed = fixed_keys(d)
    explore = sum(sum(1 for p in range(_level_size(lv)) if not _skip(lv, _point(lv, p), fixed))
                  for lv in range(EXPLORE_LEVELS))
    fixup = sum(len(b["jobs"]) for b in d["batches"] if b["batch"] in FIXUP)
    return phase_total(d) + explore + redo_size(d) + fixup


def in_plan(job_id):
    """True if a job id belongs to the simulation phase plan (fixed batches, explore batches, the redo batches,
    the redoblas batch)."""
    b = job_id.split("-")[0]
    return b in PHASE or b.startswith("explore") or b in REDO_ORDER or b in FIXUP


def extend(path=POOL / "jobs.json", most=5):
    """Open batches until LOW jobs are open: the next fixed batch, then explore batches. Returns their names."""
    done = {f.stem for f in (POOL / "results").glob("*.json")}
    try:
        from pooljob import sent_job_ids
        done |= sent_job_ids()             # results already sent and waiting for the check
    except ImportError:
        pass
    opened = []
    for _ in range(most):
        d = json.loads(path.read_text())
        full = expand(d)
        open_n = sum(1 for k in full["queue"] for b in full["batches"] if b["batch"] == k for j in b["jobs"] if j["id"] not in done)
        if open_n >= LOW:
            break
        have = {b["batch"] for b in d["batches"]}
        nxt = next((f for f in PLAN if f.__name__ not in have), None)
        if nxt is not None:
            b = nxt()
            d["batches"].append(b)
            d["queue"].append(b["batch"])
            opened.append(f"{b['batch']} with {len(b['jobs'])} jobs")
        else:
            e = _next_explore(d, fixed_keys(d))
            if e is None:
                # the whole plan is open; the redo batches open one by one, each once every job before it is done
                # but at most STRAGGLERS (results that came out different and wait for another computer)
                b = None if open_n > STRAGGLERS else next_redo(full, have)
                if b is None:
                    break
                d["batches"].append(b)
                d["queue"].append(b["batch"])
                opened.append(f"{b['batch']} with {len(b['jobs'])} jobs")
                path.write_text(json.dumps(d, indent=2))
                break
            d.setdefault("explore", []).append(e)
            opened.append(f"{e['batch']} with {len(explore_jobs(e, fixed_keys(d)))} jobs")
        path.write_text(json.dumps(d, indent=2))
    return opened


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
        ex = d.get("explore") or []
        print(f"After that, the endless plan: {len(ex)} explore batch(es) opened"
              + (f", the last one {ex[-1]['batch']} (level {ex[-1]['level']}, up to {ex[-1]['end']} of {_level_size(ex[-1]['level'])})." if ex else "."))
        print(f"Last, the redo with engine 3 (8%, then 10%, then 12%): {redo_size(d)} jobs; open: {', '.join(n for n in REDO_ORDER if n in have) or 'none yet'}.")
        return
    opened = extend()
    print("Opened " + "; ".join(opened) + "." if opened else "No new batch needed right now.")


if __name__ == "__main__":
    main()
