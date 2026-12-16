"""Gather pool results into results/pool.json for the results page.

Only files that are in the repository count, and they get there only through a
pull request whose automatic check (pool/validate.py) passed.
"""
import json, sys, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from plan import phase_total, PHASE, plan_size, in_plan, replaced_ids
from pooljob import POOL, ROOT, load_jobs, all_batches, all_jobs, queue, heavy_batches, needs_second_computer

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

    # A result too big for GitHub's check computers counts only once someone else's check matches it.
    jobs_by_id = all_jobs()
    # A result is replaced once the result of the redo job that names it is in (redo8/10/12: engine 3; redoblas:
    # the same settings with the same maths kernels everywhere):
    # it stays in the files and the gallery, but no longer counts in averages and statistics.
    for old, new in replaced_ids(jobs_by_id).items():
        if old in done and new in done:
            done[old]["superseded_by"] = new
    for jid, d in done.items():
        if needs_second_computer(jobs_by_id.get(jid, {})):
            d["confirmed"] = any(c["matches"] for c in d.get("checked_by", []))

    batches = []
    for b in all_batches():
        rows = [{**j, "result": done.get(j["id"])} for j in b["jobs"]]
        batches.append({"batch": b["batch"], "title": b["title"], "total": len(rows), "heavy": bool(b.get("heavy")),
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
    # every accepted result, newest first, compact: [job id, gain, contributor number, finished, has picture, checked]
    names = sorted({d.get("contributor") or "anonymous" for d in done.values()})
    gallery = [[jid, d.get("gain_pts"), names.index(d.get("contributor") or "anonymous"), d.get("finished_utc") or "",
                int((ROOT / "results" / "thumbs" / f"{jid}.svg").exists()), int(any(c["matches"] for c in d.get("checked_by", [])))]
               for jid, d in sorted(done.items(), key=lambda x: x[1].get("finished_utc") or "", reverse=True)]
    out = {"batch": cur["batch"], "title": cur["title"], "total": cur["total"], "done": cur["done"],
           "all_jobs_done": len(done),
           "open_in_queue": sum(1 for b in queue() for j in b["jobs"] if j["id"] not in done),
           "queue": [b["batch"] for b in queue()],
           "heavy": [{"batch": b["batch"], "title": b["title"], "total": len(b["jobs"]),
                      "done": sum(1 for j in b["jobs"] if j["id"] in done),
                      "waiting_for_second_computer": sum(1 for j in b["jobs"] if done.get(j["id"], {}).get("confirmed") is False),
                      "ram_gb_max": max(j.get("ram_gb", 0) for j in b["jobs"])} for b in heavy_batches()], "checks": len(checks), "checks_matching": sum(c["matches"] for c in checks),
           "contributors": people,
           # results set aside on 12 Dec 2026 until a rerun confirms them (see pool/unverified/README.md)
           # the whole simulation phase: fixed batches plus every explore batch still to come
           "plan_total": plan_size(),
           "plan_done": sum(1 for jid in done if in_plan(jid)),
           # results that a redo result has replaced
           "superseded": sum(1 for d in done.values() if d.get("superseded_by")),
           "last_result_utc": max((d.get("finished_utc") or "" for d in done.values()), default=""),
           "updated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "recent_hours": recent_hours(done),
           # averages count only results where both infills use the same plastic (as on the stats section)
           "avg_gain_same_plastic": round(sum(sp) / len(sp), 2) if (sp := [d["gain_pts"] for d in done.values() if d.get("mass_matched") and d.get("gain_pts") is not None and not d.get("superseded_by")]) else None,
           "best_gain_same_plastic": max(sp) if sp else None,
           "phase_total": phase_total(),
           "phase_done": sum(1 for jid in done if jid.split("-")[0] in PHASE),
           "unverified": len(list((POOL / "unverified" / "results").glob("*.json"))),
           "cpu_seconds": round(sum(d["seconds"] or 0 for d in done.values()) + sum(c["seconds"] or 0 for c in checks), 1),
           "mass_tolerance_pct": MASS_TOL, "leaderboard": leaderboard, "feed": feed,
           "gallery_names": names, "gallery": gallery,
           "jobs": cur["jobs"], "batches": batches}
    # compact: with indents the file passed GitHub's 100 MB limit for one file on 14 Dec 2026 (about 62 MB without)
    (ROOT / "results" / "pool.json").write_text(json.dumps(out, separators=(",", ":")))
    write_gallery(done, jobs_by_id, names)
    write_stats(done, jobs_by_id)
    print(f"Batch {cur['batch']}: {cur['done']} of {cur['total']} jobs done. All batches: {len(done)} results, "
          f"{len(checks)} checks, {len(people)} contributor(s)")


def recent_hours(done, hours=48):
    """Results counted by the UTC hour they finished, for the last 48 hours, so the page can
    work out "the last 24 hours" itself between updates."""
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)).strftime("%Y-%m-%dT%H")
    out = {}
    for d in done.values():
        h = (d.get("finished_utc") or "")[:13]
        if h >= since:
            out[h] = out.get(h, 0) + 1
    return dict(sorted(out.items()))


def write_stats(done, jobs_by_id):
    """results/stats.json: every accepted result of the simulation plan summed up, a few kilobytes,
    for the "All results so far" section of genesisslicer.com. Averages count only results where both
    infills use the same plastic (within MASS_TOL); the others are counted but left out of the gains."""
    import statistics
    rows = []
    for jid, d in done.items():
        if not in_plan(jid) or d.get("gain_pts") is None or d.get("superseded_by"):
            continue
        j = jobs_by_id.get(jid, {})
        rows.append({"part": j.get("part", jid.split("-")[1]), "pct": j.get("infill_pct"),
                     "angle": abs(j.get("load_angle_deg", 0) or 0), "walls": j.get("walls", 2),
                     "mesh": j.get("max_triangle_area_mm2"), "shift": j.get("shift", 0.0),
                     "same": bool(d.get("mass_matched")), "gain": d["gain_pts"],
                     "pic": (ROOT / "results" / "thumbs" / f"{jid}.svg").exists()})

    def summary(rs):
        g = sorted(r["gain"] for r in rs if r["same"])
        q = (lambda p: g[min(len(g) - 1, int(p * len(g)))]) if g else (lambda p: None)
        return {"n": len(rs), "same": len(g), "avg": round(statistics.fmean(g), 1) if g else None,
                "low": q(0.25), "mid": q(0.5), "high": q(0.75),
                "min": g[0] if g else None, "max": g[-1] if g else None,
                "below_zero": sum(1 for x in g if x < 0)}

    def by(key, bucket=lambda v: v):
        groups = {}
        for r in rows:
            groups.setdefault(bucket(r[key]), []).append(r)
        return [{"key": k, **summary(v)} for k, v in sorted(groups.items(), key=lambda kv: (kv[0] is None, kv[0]))]

    hist = {}
    for r in rows:
        if r["same"]:
            b = int(r["gain"] // 5 * 5)
            hist[b] = hist.get(b, 0) + 1
    out = {"format": "genesis-stats/1",
           "updated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "mass_tolerance_pct": MASS_TOL,
           "all": {**summary(rows), "pictures": sum(r["pic"] for r in rows)},
           "by_part": by("part"), "by_density": by("pct"),
           "by_angle": by("angle", lambda a: min(90, int(a // 15 * 15))),
           "by_walls": by("walls"), "by_mesh": by("mesh"), "by_layout": by("shift"),
           # same-plastic share for each part at each density, for the note on low densities
           "same_by_part_density": [{"part": p, "pct": k, "n": len(v), "same": sum(r["same"] for r in v)}
                                    for (p, k), v in sorted(_group(rows, lambda r: (r["part"], r["pct"])).items())],
           "gain_histogram": [{"from": b, "to": b + 5, "n": hist[b]} for b in sorted(hist)]}
    (ROOT / "results" / "stats.json").write_text(json.dumps(out, separators=(",", ":")))
    return out


def _group(rows, key):
    out = {}
    for r in rows:
        out.setdefault(key(r), []).append(r)
    return out


GALLERY_FIELDS = ["id", "batch", "part", "infill_pct", "load_angle_deg", "walls", "shift", "refine", "mesh_mm2",
                  "gain_pts", "grid_alignment_pct", "stress_alignment_pct", "grid_length_mm", "stress_length_mm",
                  "length_diff_pct", "same_plastic", "elements", "peak_stress_mpa", "stress_line_spacing_mm",
                  "who", "finished_utc", "picture", "checked", "seconds"]


def write_gallery(done, jobs_by_id, names):
    """results/gallery.json for the gallery page (genesisslicer.com/gallery/): every accepted result with the
    settings the page filters on and the numbers it shows, one compact row each, newest first."""
    rows = []
    for jid, d in sorted(done.items(), key=lambda x: x[1].get("finished_utc") or "", reverse=True):
        j = jobs_by_id.get(jid, {})
        p = jid.split("-")
        rows.append([jid, j.get("batch", p[0]), j.get("part", p[1]), j.get("infill_pct"),
                     j.get("load_angle_deg", 0), j.get("walls", 2), j.get("shift", 0.0), j.get("refine", 0),
                     j.get("max_triangle_area_mm2"),
                     d.get("gain_pts"), d.get("grid_alignment_pct"), d.get("stress_alignment_pct"),
                     d.get("grid_length_mm"), d.get("stress_length_mm"), d.get("length_diff_pct"),
                     int(bool(d.get("mass_matched"))), d.get("elements"), d.get("peak_stress_mpa"),
                     d.get("stress_line_spacing_mm"), names.index(d.get("contributor") or "anonymous"),
                     d.get("finished_utc") or "",
                     int((ROOT / "results" / "thumbs" / f"{jid}.svg").exists()),
                     int(any(c["matches"] for c in d.get("checked_by", []))), d.get("seconds")])
    out = {"format": "genesis-gallery/1", "fields": GALLERY_FIELDS, "names": names,
           "mass_tolerance_pct": MASS_TOL, "rows": rows}
    (ROOT / "results" / "gallery.json").write_text(json.dumps(out, separators=(",", ":")).replace("],[", "],\n["))


if __name__ == "__main__":
    main()
