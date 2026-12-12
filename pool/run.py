"""Compute pool runner. Picks open jobs, runs them on this computer, saves results.

  python pool/run.py --name YOUR_GITHUB_NAME            run one open job
  python pool/run.py --name YOUR_GITHUB_NAME --count 5  run five
  python pool/run.py --job sweep2-hook-20-t0            run one named job
  python pool/run.py --all                              run every open job
  python pool/run.py --verify --count 3                 re-run 3 finished jobs of other people as checks
  (when every job is taken, the runner switches to checks by itself, so there is always work)
  add --announce to show on the site, live, that you are computing
  (needs the GitHub CLI, gh, logged in as you; it posts a short public note)

Results go to pool/results/<job id>.json, checks to pool/checks/. Send them as a pull request.
Free: everything runs on your own computer, no account or API key needed.
"""
import argparse, json, random, re, sys, pathlib

if sys.version_info < (3, 10):
    sys.exit(f"GenesisSlicer needs Python 3.10 or newer. This is Python {sys.version.split()[0]}.\n"
             "Get a newer one at https://www.python.org/downloads/ and run this again.")

_missing = []
for _mod, _pkg in (("numpy", "numpy"), ("scipy", "scipy"), ("skfem", "scikit-fem"),
                   ("shapely", "shapely"), ("matplotlib", "matplotlib")):
    try:
        __import__(_mod)
    except ImportError:
        _missing.append(_pkg)
if _missing:
    sys.exit("A few packages are missing: " + ", ".join(_missing) + ".\n"
             "Install them once, from this folder:\n"
             "    python -m pip install -r pool/requirements.txt\n"
             "then run this again.")

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from pooljob import POOL, load_jobs, open_jobs, all_jobs, run_job, record, announce, compare


def _safe(name):
    return re.sub(r"[^A-Za-z0-9_-]", "-", name or "anonymous")[:39] or "anonymous"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", help="your GitHub name, shown in the public log", default=None)
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--job")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--verify", action="store_true",
                    help="re-run jobs that other people already finished, as an independent check")
    ap.add_argument("--announce", action="store_true",
                    help="show on the project site that you are computing (posts a short public note with your own GitHub CLI)")
    args = ap.parse_args()

    batch = load_jobs()
    jobs = batch["jobs"]
    out = POOL / "results"
    out.mkdir(exist_ok=True)
    checks = POOL / "checks"
    me = _safe(args.name)
    done_before = sum((out / f"{j['id']}.json").exists() for j in jobs)

    verify = args.verify
    if args.job:
        todo = [j for j in all_jobs().values() if j["id"] == args.job]
        if not todo:
            sys.exit(f"No job called {args.job}")
        verify = verify or (out / f"{args.job}.json").exists()
    else:
        todo = []
        if not verify:
            cur = [j for j in jobs if not (out / f"{j['id']}.json").exists()]
            random.shuffle(cur)           # spread volunteers over different jobs
            later = [j for j in open_jobs() if j["batch"] != batch["batch"]]
            todo = cur + later            # when this batch runs out, the next one opens by itself
            if not args.all:
                todo = todo[:args.count]
            verify = not todo
        if verify:
            for j in all_jobs().values():
                f = out / f"{j['id']}.json"
                if not f.exists() or (checks / f"{j['id']}--{me}.json").exists():
                    continue
                if args.name and _safe(json.loads(f.read_text()).get("contributor")) == me:
                    continue              # a check has to come from someone else
                todo.append(j)
            random.shuffle(todo)
            todo = todo if args.all else todo[:args.count]

    print("GenesisSlicer compute pool")
    print(f"Batch {batch['batch']}: {done_before} of {len(jobs)} jobs done so far")
    if verify:
        print("Mode: checks. You run finished jobs again; a second computer getting the same numbers makes a result trustworthy.")
    print(f"Contributor: {args.name or 'anonymous'}, running {len(todo)} job(s) on this computer\n")
    if not todo:
        print("Nothing left to run or check right now. Thank you! Watch the repository for the next batch.")
        return
    total, agree = 0.0, 0
    for n, job in enumerate(todo, 1):
        tilt = f", load turned {job['load_angle_deg']:+d} deg" if job.get("load_angle_deg") else ""
        if job.get("walls", 2) != 2:
            tilt += f", {job['walls']} wall{'s' if job['walls'] > 1 else ''}"
        if job["batch"] == "sweep4":
            tilt += f", mesh {job['max_triangle_area_mm2']} mm2"
        print(f"[{n}/{len(todo)}] {'check ' if verify else ''}{job['part']:<11} {job['infill_pct']:>2}% infill{tilt} ... ", end="", flush=True)
        if args.announce:
            announce("start", f"{'Checking' if verify else 'Computing'} `{job['id']}`: {job['part'].replace('_', '-')} at {job['infill_pct']}% infill{tilt}", job["id"])
        metrics, seconds = run_job(job)
        total += seconds
        rec = record(job, metrics, seconds, args.name)
        line = (f"{seconds:5.1f} s   grid {metrics['grid_alignment_pct']:4.1f}% -> stress lines {metrics['stress_alignment_pct']:4.1f}%   "
                f"({metrics['gain_pts']:+.1f} points, same plastic {metrics['length_diff_pct']:+.1f}%)")
        if verify:
            orig = json.loads((out / f"{job['id']}.json").read_text())
            diff = compare(orig["metrics"], metrics)
            rec.update({"verifies": orig["sha256"], "matches": not diff, "differences": diff})
            checks.mkdir(exist_ok=True)
            (checks / f"{job['id']}--{me}.json").write_text(json.dumps(rec, indent=2))
            agree += not diff
            line += "   same as the first run" if not diff else "   DIFFERENT: " + "; ".join(diff)
        else:
            (out / f"{job['id']}.json").write_text(json.dumps(rec, indent=2))
        if args.announce:
            announce("done", f"Finished {'checking ' if verify else ''}`{job['id']}` in {seconds:.0f} s: "
                             f"{metrics['gain_pts']:+.1f} points along the load", job["id"])
        print(line)
    print(f"\nDone: {len(todo)} job(s) in {total:.0f} s. Results are in {'pool/checks/' if verify else 'pool/results/'}.")
    if verify:
        print(f"{agree} of {len(todo)} matched the first run.")
    if args.announce:
        print("Your progress was shown live on the project site.")
    print("Send them as a pull request. They are checked again automatically, then you appear on the results page.")
    print("Thank you for computing for GenesisSlicer!")


if __name__ == "__main__":
    main()
