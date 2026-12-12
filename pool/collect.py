"""Gather pool results into results/pool.json for the results page.

Only files that are in the repository count, and they get there only through a
pull request whose automatic check (pool/validate.py) passed.
"""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from pooljob import POOL, ROOT, load_jobs

MASS_TOL = 2.5   # percent difference in total line length that still counts as "same plastic"


def main():
    batch = load_jobs()
    done = {}
    for f in sorted((POOL / "results").glob("*.json")):
        r = json.loads(f.read_text())
        m = r["metrics"]
        done[r["job"]["id"]] = {"contributor": r.get("contributor"), "seconds": r.get("seconds"),
                                "ai_tokens": r.get("ai_tokens", 0), "finished_utc": r.get("finished_utc"),
                                # the comparison only counts when both infills use the same plastic
                                "mass_matched": m.get("length_diff_pct") is not None and abs(m["length_diff_pct"]) <= MASS_TOL,
                                **m}
    rows = []
    for j in batch["jobs"]:
        rows.append({**j, "result": done.get(j["id"])})
    people = sorted({d["contributor"] for d in done.values() if d.get("contributor")})
    board = {}
    for jid, d in done.items():
        b = board.setdefault(d.get("contributor") or "anonymous", {"name": d.get("contributor") or "anonymous", "jobs": 0, "seconds": 0.0,
                                                                     "parts": set(), "first": None, "last": None})
        b["jobs"] += 1
        b["seconds"] += d.get("seconds") or 0
        b["parts"].add(jid.split("-")[1])
        t = d.get("finished_utc")
        if t:
            b["first"] = min(b["first"] or t, t)
            b["last"] = max(b["last"] or t, t)
    leaderboard = sorted(({**b, "parts": sorted(b["parts"]), "seconds": round(b["seconds"], 1)} for b in board.values()),
                         key=lambda b: (-b["jobs"], b["first"] or ""))
    feed = sorted(({"job": jid, **d} for jid, d in done.items()), key=lambda x: x.get("finished_utc") or "", reverse=True)[:30]
    out = {"batch": batch["batch"], "title": batch["title"], "total": len(rows), "done": len(done),
           "contributors": people, "cpu_seconds": round(sum(d["seconds"] or 0 for d in done.values()), 1),
           "mass_tolerance_pct": MASS_TOL, "leaderboard": leaderboard, "feed": feed, "jobs": rows}
    (ROOT / "results" / "pool.json").write_text(json.dumps(out, indent=2))
    print(f"{out['done']} of {out['total']} jobs done by {len(people)} contributor(s)")


if __name__ == "__main__":
    main()
