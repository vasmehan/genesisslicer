"""Compute pool runner. Picks open jobs, runs them on this computer, saves results.

  python pool/run.py --name YOUR_GITHUB_NAME                       run one open job
  python pool/run.py --name YOUR_GITHUB_NAME --count 5             run five
  python pool/run.py --name YOUR_GITHUB_NAME --workers auto --forever
        use every processor core and keep going until you press Ctrl+C
  python pool/run.py --job sweep2-hook-20-t0                       run one named job
  python pool/run.py --all                                         run every open job, then stop
  python pool/run.py --verify --count 3                            re-run 3 finished jobs of other people as checks
  (when every job is taken, the runner moves to the next batch, then to checks, so there is always work)
  add --submit to send each result as soon as it is done (needs the GitHub CLI, gh, logged in once)
  add --announce to show on the site, live, that you are computing
  (needs the GitHub CLI, gh, logged in as you; it posts a short public note)

Results go to pool/results/<job id>.json, checks to pool/checks/. Send them as a pull request.
Free: everything runs on your own computer, no account or API key needed.
"""
import os
# One maths thread per job: with several jobs side by side, more threads only slow each other down.
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse, json, random, re, subprocess, sys, time, pathlib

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
from pooljob import POOL, ROOT, load_jobs, open_jobs, all_jobs, run_job, record, announce, compare

OUT = POOL / "results"
CHECKS = POOL / "checks"


def _safe(name):
    return re.sub(r"[^A-Za-z0-9_-]", "-", name or "anonymous")[:39] or "anonymous"


def _work(job):
    """Runs in a worker process."""
    metrics, seconds = run_job(job)
    return job, metrics, seconds


def _describe(job):
    s = f"{job['part']:<11} {job['infill_pct']:>2}% infill"
    if job.get("load_angle_deg"):
        s += f", load turned {job['load_angle_deg']:+d} deg"
    if job.get("walls", 2) != 2:
        s += f", {job['walls']} wall{'s' if job['walls'] > 1 else ''}"
    if job["batch"] == "sweep4":
        s += f", mesh {job['max_triangle_area_mm2']} mm2"
    return s


def _check_candidates(me, named):
    todo = []
    for j in all_jobs().values():
        f = OUT / f"{j['id']}.json"
        if not f.exists() or (CHECKS / f"{j['id']}--{me}.json").exists():
            continue
        if named:
            try:
                if _safe(json.loads(f.read_text()).get("contributor")) == me:
                    continue              # a check has to come from someone else
            except ValueError:
                continue
        todo.append(j)
    random.shuffle(todo)
    return todo


def _next_jobs(n, busy, me, args, force_verify):
    """Up to n jobs that are not running yet: open jobs first (this batch, then the next ones), then checks."""
    if not force_verify:
        cur = load_jobs()["batch"]
        fresh = [j for j in open_jobs() if j["id"] not in busy]
        random.shuffle(fresh)             # spread volunteers over different jobs
        fresh.sort(key=lambda j: j["batch"] != cur)
        if fresh:
            return [(j, False) for j in fresh[:n]]
    return [(j, True) for j in _check_candidates(me, bool(args.name)) if j["id"] not in busy][:n]


def _git_pull():
    """Fetch new batches. Result files that are already in the project (yours, merged) are not in the way."""
    if not (ROOT / ".git").exists():
        return "not a git folder (downloaded as ZIP), so no new batches are fetched automatically"
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, timeout=120)
    try:
        if git("fetch", "-q", "origin", "main").returncode != 0:
            return "could not reach GitHub, will try again later"
        upstream = set(git("ls-tree", "-r", "--name-only", "FETCH_HEAD", "--", "pool/results", "pool/checks").stdout.split())
        for line in git("status", "--porcelain", "--untracked-files=all", "--", "pool/results", "pool/checks").stdout.splitlines():
            path = line[3:].strip()
            if line.startswith("??") and path in upstream:
                theirs = git("show", f"FETCH_HEAD:{path}").stdout
                if (ROOT / path).read_text() == theirs:
                    (ROOT / path).unlink()     # the same file is now in the project
        r = git("merge", "--ff-only", "-q", "FETCH_HEAD")
        return "fetched the latest jobs" if r.returncode == 0 else "could not update this folder automatically (run 'git pull' yourself later)"
    except (OSError, subprocess.TimeoutExpired):
        return "could not run git"


def _save(job, metrics, seconds, verify, args, me):
    rec = record(job, metrics, seconds, args.name)
    line = (f"{seconds:5.1f} s   grid {metrics['grid_alignment_pct']:4.1f}% -> stress lines {metrics['stress_alignment_pct']:4.1f}%   "
            f"({metrics['gain_pts']:+.1f} points, same plastic {metrics['length_diff_pct']:+.1f}%)")
    match = None
    if verify:
        orig = json.loads((OUT / f"{job['id']}.json").read_text())
        diff = compare(orig["metrics"], metrics)
        rec.update({"verifies": orig["sha256"], "matches": not diff, "differences": diff})
        CHECKS.mkdir(exist_ok=True)
        (CHECKS / f"{job['id']}--{me}.json").write_text(json.dumps(rec, indent=2))
        match = not diff
        line += "   same as the first run" if not diff else "   DIFFERENT: " + "; ".join(diff)
    else:
        f = OUT / f"{job['id']}.json"
        if f.exists():                    # someone's result arrived with a git pull meanwhile: keep theirs
            return line + "   (already done meanwhile, not saved)", None
        f.write_text(json.dumps(rec, indent=2))
    if args.announce:
        announce("done", f"Finished {'checking ' if verify else ''}`{job['id']}` in {seconds:.0f} s: "
                         f"{metrics['gain_pts']:+.1f} points along the load", job["id"])
    return line, match


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", help="your GitHub name, shown in the public log", default=None)
    ap.add_argument("--count", type=int, default=None, help="how many jobs to run (default 1, or no limit with --forever)")
    ap.add_argument("--job")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--verify", action="store_true",
                    help="re-run jobs that other people already finished, as an independent check")
    ap.add_argument("--workers", default="1",
                    help="jobs to run side by side: a number, or 'auto' for one per processor core")
    ap.add_argument("--forever", action="store_true",
                    help="keep going: next batch, then checks, fetch new jobs with git pull now and then; stop with Ctrl+C")
    ap.add_argument("--submit", action="store_true",
                    help="send each result to the project as soon as it is done, in your one pull request (needs the GitHub CLI, gh, logged in once)")
    ap.add_argument("--announce", action="store_true",
                    help="show on the project site that you are computing (posts a short public note with your own GitHub CLI)")
    args = ap.parse_args()

    cores = os.cpu_count() or 1
    workers = cores if args.workers == "auto" else max(1, int(args.workers))
    limit = None if (args.forever or args.all) else (args.count or 1)
    OUT.mkdir(exist_ok=True)
    me = _safe(args.name)

    batch = load_jobs()
    done_before = sum((OUT / f"{j['id']}.json").exists() for j in batch["jobs"])
    print("GenesisSlicer compute pool")
    print(f"Batch {batch['batch']}: {done_before} of {len(batch['jobs'])} jobs done so far; {len(open_jobs())} open jobs in all batches")
    print(f"Contributor: {args.name or 'anonymous'} · {workers} job(s) at a time on {cores} processor core(s)"
          + (" · runs until you press Ctrl+C" if args.forever else ""))
    if args.verify:
        print("Mode: checks. You run finished jobs again; a second computer getting the same numbers makes a result trustworthy.")
    print()

    if args.job:
        jobs = [j for j in all_jobs().values() if j["id"] == args.job]
        if not jobs:
            sys.exit(f"No job called {args.job}")
        fixed = [(jobs[0], args.verify or (OUT / f"{args.job}.json").exists())]
        limit = 1
    else:
        fixed = None

    pool = None
    if workers > 1:
        from concurrent.futures import ProcessPoolExecutor
        pool = ProcessPoolExecutor(max_workers=workers)
    running = {}                          # future (or job id when no pool) -> (job, verify, started)
    n = jobs_done = checks_done = agree = 0
    cpu = 0.0
    t0 = time.time()
    last_pull = time.time()
    said_checks = said_idle = False

    sender = {"thread": None, "again": False}

    def send(wait=False):
        """Send new results in the background, so computing never waits. Several finished at once go together."""
        import threading
        from submit import submit

        def worker():
            while True:
                sender["again"] = False
                try:
                    submit(quiet_ok=True)
                except Exception as e:    # sending never stops the computing
                    print(f"Could not send the results this time: {e}. Will try again with the next result; nothing is lost.")
                if not sender["again"]:
                    break

        t = sender["thread"]
        if t is not None and t.is_alive():
            sender["again"] = True        # a send is running; send the newest results right after it
        else:
            sender["thread"] = threading.Thread(target=worker, daemon=True)
            sender["thread"].start()
        if wait and sender["thread"] is not None:
            sender["thread"].join()

    def start(job, verify):
        nonlocal n
        n += 1
        if args.announce:
            announce("start", f"{'Checking' if verify else 'Computing'} `{job['id']}`: {_describe(job)}", job["id"])
        tag = "check " if verify else ""
        if pool is None:
            print(f"[{n}] {tag}{_describe(job)} ... ", end="", flush=True)
            return _work(job)
        print(f"[{n}] started   {tag}{_describe(job)}")
        running[pool.submit(_work, job)] = (job, verify, n)
        return None

    def finish(job, verify, metrics, seconds, k=None):
        nonlocal jobs_done, checks_done, agree, cpu
        line, match = _save(job, metrics, seconds, verify, args, me)
        cpu += seconds
        if verify:
            checks_done += 1
            agree += bool(match)
        else:
            jobs_done += 1
        prefix = "" if k is None else f"[{k}] finished  {'check ' if verify else ''}{_describe(job)}   "
        print(prefix + line)
        if args.submit:
            send()
        if pool is not None:
            print(f"      so far: {jobs_done} job(s), {checks_done} check(s), {cpu / 60:.1f} CPU min in {(time.time() - t0) / 60:.1f} min")

    try:
        while True:
            if args.forever and time.time() - last_pull > 1800:
                print("git pull:", _git_pull())
                last_pull = time.time()
            started = n
            want = (workers - len(running)) if limit is None else min(workers - len(running), limit - n)
            if want > 0:
                busy = {j["id"] for j, _, _ in running.values()}
                picks = fixed if fixed is not None else _next_jobs(want, busy, me, args, args.verify)
                fixed = [] if fixed is not None else None
                for job, verify in picks[:want]:
                    if verify and not said_checks and not args.verify:
                        print("No open jobs left: switching to checks of other people's results.")
                        said_checks = True
                    res = start(job, verify)
                    if res is not None:
                        finish(job, verify, res[1], res[2])
            if running:
                from concurrent.futures import wait, FIRST_COMPLETED
                ready, _ = wait(list(running), timeout=5, return_when=FIRST_COMPLETED)
                for fut in ready:
                    job, verify, k = running.pop(fut)
                    try:
                        _, metrics, seconds = fut.result()
                    except Exception as e:      # one failed job never stops the rest
                        print(f"[{k}] failed    {job['id']}: {e}")
                        continue
                    finish(job, verify, metrics, seconds, k)
                continue
            if limit is not None and n >= limit:
                break
            if n == started:                     # nothing to run right now
                if not args.forever:
                    if n == 0:
                        print("Nothing left to run or check right now. Thank you! Watch the repository for the next batch.")
                    break
                if not said_idle:
                    print("Nothing to run right now. Waiting for new jobs (checking every 10 minutes). Press Ctrl+C to stop.")
                    said_idle = True
                time.sleep(600)
                print("git pull:", _git_pull())
                last_pull = time.time()
                continue
    except KeyboardInterrupt:
        print("\nStopping (Ctrl+C). Results that finished are saved; jobs still running are dropped.")
        if pool is not None:
            pool.shutdown(wait=False, cancel_futures=True)
            pool = None
    finally:
        if pool is not None:
            pool.shutdown(wait=True)

    total = jobs_done + checks_done
    if total:
        print(f"\nDone: {jobs_done} job(s) and {checks_done} check(s), {cpu / 60:.1f} CPU minutes in {(time.time() - t0) / 60:.1f} minutes.")
        print("Results are in pool/results/" + (" and pool/checks/" if checks_done else "") + ".")
        if checks_done:
            print(f"{agree} of {checks_done} check(s) matched the first run.")
        if args.announce:
            print("Your progress was shown live on the project site.")
        if args.submit:
            print("Sending the last results ...")
            send(wait=True)
        else:
            print("Send them as a pull request (python pool/submit.py does it in one step). They are checked again automatically,")
            print("then you appear on the results page.")
        print("Thank you for computing for GenesisSlicer!")


if __name__ == "__main__":
    main()
