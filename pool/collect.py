"""Gather pool results into results/pool.json for the results page.

Only files that are in the repository count, and they get there only through a
pull request whose automatic check (pool/validate.py) passed.
"""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from pooljob import POOL, ROOT, load_jobs, all_batches, queue

MASS_TOL = 2.5   # percent difference in total line length that still counts as "same plastic"


def main():
    current = load_jobs()
    done = {}
    for f in sorted((POOL / "results").glob("*.json")):
        r = json.loads(f.read_text())
        m = r["metrics"]
        done[r["job"]["id"]] = {"contributor": r.get("contributor"), "seconds": r.get("seconds"),
                                "ai_tokens": r.get("ai_tokens", 0), "finished_utc": r.get("finished_utc"),
                                # the comparison only counts when both infills use the same plastic
                                "mass_matched": m.get("length_diff_pct") is not None and abs(m["length_diff_pct"]) <= MASS_TOL,
                                **m}
    checks = []
    for f in sorted((POOL / "checks").glob("*.json")) if (POOL / "checks").exists() else []:
        r = json.loads(f.read_text())
        checks.append({"job": r["job"]["id"], "contributor": r.get("contributor"), "seconds": r.get("seconds"),
                       "finished_utc": r.get("finished_utc"), "matches": bool(r.get("matches")), "kind": "check",
                       "gain_pts": r["metrics"].get("gain_pts")})
    for c in checks:
        if c["job"] in done:
            done[c["job"]].setdefault("checked_by", []).append({"name": c["contributor"], "matches": c["matches"]})

    batches = []
    for b in all_batches():
        rows = [{**j, "result": done.get(j["id"])} for j in b["jobs"]]
        batches.append({"batch": b["batch"], "title": b["title"], "total": len(rows),
                        "done": sum(1 for r in rows if r["result"]), "jobs": rows})
    cur = next(b for b in batches if b["batch"] == current["batch"])

    board = {}
    def person(name):
        n = name or "anonymous"
        return board.setdefault(n, {"name": n, "jobs": 0, "checks": 0, "seconds": 0.0, "parts": set(), "first": None, "last": None})
    for jid, d in done.items():
        b = person(d.get("contributor"))
        b["jobs"] += 1
        b["seconds"] += d.get("seconds") or 0
        b["parts"].add(jid.split("-")[1])
        t = d.get("finished_utc")
        if t:
            b["first"] = min(b["first"] or t, t)
            b["last"] = max(b["last"] or t, t)
    for c in checks:
        b = person(c["contributor"])
        b["checks"] += 1
        b["seconds"] += c.get("seconds") or 0
    leaderboard = sorted(({**b, "parts": sorted(b["parts"]), "seconds": round(b["seconds"], 1)} for b in board.values()),
                         key=lambda b: (-(b["jobs"] + b["checks"]), b["first"] or ""))
    people = sorted(b["name"] for b in board.values() if b["name"] != "anonymous")
    feed = sorted([{"job": jid, "kind": "result", **d} for jid, d in done.items()] + checks,
                  key=lambda x: x.get("finished_utc") or "", reverse=True)[:30]
    out = {"batch": cur["batch"], "title": cur["title"], "total": cur["total"], "done": cur["done"],
           "all_jobs_done": len(done),
           "open_in_queue": sum(1 for b in queue() for j in b["jobs"] if j["id"] not in done),
           "queue": [b["batch"] for b in queue()], "checks": len(checks), "checks_matching": sum(c["matches"] for c in checks),
           "contributors": people,
           "cpu_seconds": round(sum(d["seconds"] or 0 for d in done.values()) + sum(c["seconds"] or 0 for c in checks), 1),
           "mass_tolerance_pct": MASS_TOL, "leaderboard": leaderboard, "feed": feed,
           "jobs": cur["jobs"], "batches": batches}
    (ROOT / "results" / "pool.json").write_text(json.dumps(out, indent=2))
    print(f"Batch {cur['batch']}: {cur['done']} of {cur['total']} jobs done. All batches: {len(done)} results, "
          f"{len(checks)} checks, {len(people)} contributor(s)")


if __name__ == "__main__":
    main()
