"""Compute pool runner. Picks open jobs, runs them on this computer, saves results.

  python pool/run.py --name YOUR_GITHUB_NAME                       run one open job
  python pool/run.py --name YOUR_GITHUB_NAME --count 5             run five
  python pool/run.py --name YOUR_GITHUB_NAME --workers auto --forever
        use every processor core and keep going until you press Ctrl+C
  python pool/run.py --job sweep2-hook-20-t0                       run one named job
  python pool/run.py --all                                         run every open job, then stop
  python pool/run.py --verify --count 3                            re-run 3 finished jobs of other people as checks
  (when every job is taken, the runner moves to the next batch, then to checks, so there is always work)
  add --heavy to also take big-memory jobs (very fine meshes, up to about 50 GB each); they are only
  started when this computer has enough free memory. With --forever on a computer with 32 GB or more
  they are taken by themselves; add --no-heavy to stop that.
  add --submit to send the results, 128 at a time in one pull request each, and the rest when you stop
  (needs the GitHub CLI, gh, logged in once); GitHub reruns them and merges them by itself when they match
  add --announce to show on the site, live, that you are computing
  (needs the GitHub CLI, gh, logged in as you; it posts a short public note)

Results go to pool/results/<job id>.json, checks to pool/checks/. Send them as a pull request.
Free: everything runs on your own computer, no account or API key needed.
"""
import os
# One maths thread per job: with several jobs side by side, more threads only slow each other down.
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
# Same numbers on every computer: OpenBLAS (under numpy) picks its maths kernel by processor, and the
# AVX-512 kernels add up in a different order, which moves the stress lines on curved edges (hook).
# Haswell kernels run on every processor with AVX2 and give what ryzen9 (Zen 2) gives anyway.
os.environ.setdefault("OPENBLAS_CORETYPE", "Haswell")
# Each simulation is saved once (compressed) and reused by every job that shares it: same numbers, far less
# memory and time for big jobs. Set GENESIS_FEA_CACHE to another folder, or to nothing to turn it off.
os.environ.setdefault("GENESIS_FEA_CACHE", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache", "fea"))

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
from pooljob import (POOL, ROOT, load_jobs, open_jobs, sent_job_ids, all_jobs, run_job, record, announce, compare,
                     heavy_open_jobs, needs_second_computer, result_is_current)

OUT = POOL / "results"
CHECKS = POOL / "checks"


HEAVY_AUTO_GB = 32        # with --forever, computers with this much memory or more take big-memory jobs by themselves
LIGHT_JOB_GB = 0.5        # what a normal job needs at most


from memory import ram_gb as _ram_gb, out_of_memory   # noqa: E402


def _is_heavy(job):
    return job.get("ram_gb", 0) > 1


def _safe(name):
    return re.sub(r"[^A-Za-z0-9_-]", "-", name or "anonymous")[:39] or "anonymous"


def _work(job, measure=False):
    """Runs in a worker process. measure: the job has the process to itself, so its peak memory is the job's."""
    metrics, seconds = run_job(job)
    if measure:
        from memory import peak_gb
        return job, metrics, seconds, peak_gb()
    return job, metrics, seconds, None


def _describe(job):
    s = f"{job['part']:<11} {job['infill_pct']:>2}% infill"
    if job.get("load_angle_deg"):
        s += f", load turned {job['load_angle_deg']:+d} deg"
    if job.get("walls", 2) != 2:
        s += f", {job['walls']} wall{'s' if job['walls'] > 1 else ''}"
    if job["batch"] == "sweep4":
        s += f", mesh {job['max_triangle_area_mm2']} mm2"
    if job.get("shift"):
        s += f", lines shifted {job['shift']:g}"
    if job.get("refine"):
        s += f", big mesh {job.get('elements', 0) / 1e6:.1f} M triangles (~{job.get('ram_gb', 0)} GB)"
    return s


def _check_candidates(me, named, heavy=False):
    """Finished jobs this computer can check. heavy=True: only big-memory jobs that still wait for a second computer."""
    todo = []
    for j in all_jobs().values():
        if j.get("engine", 1) < 2:
            continue                      # engine 1 results differ a little from computer to computer; only engine 2 is checked
        if _is_heavy(j) != heavy or (heavy and not needs_second_computer(j)):
            continue
        if heavy and any(CHECKS.glob(f"{j['id']}--*.json")):
            continue                      # one confirmation is enough for a big job
        f = OUT / f"{j['id']}.json"
        if not result_is_current(j, f) or (CHECKS / f"{j['id']}--{me}.json").exists():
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


SENT = set()   # jobs already sent by any computer and waiting for the check; refreshed with every git pull


def _next_jobs(n, busy, me, args, force_verify, mem=None):
    """Up to n jobs that are not running yet.

    With big-memory jobs on (mem is a function telling how many GB are still free for them): first the
    biggest big-memory jobs that fit, then their checks; the other places go to normal jobs as usual:
    open jobs first (this batch, then the next ones), then checks."""
    picks = []
    if mem is not None and n > 0:
        room = mem()
        cands = [(j, False) for j in heavy_open_jobs() if j["id"] not in busy] if not force_verify else []
        cands += [(j, True) for j in _check_candidates(me, bool(args.name), heavy=True) if j["id"] not in busy]
        random.shuffle(cands)
        cands.sort(key=lambda c: (c[1], -c[0].get("ram_gb", 0)))   # new jobs before checks, biggest first
        for j, v in cands:
            if len(picks) >= n:
                break
            if j.get("ram_gb", 0) <= room:
                picks.append((j, v))
                room -= j["ram_gb"]
        n -= len(picks)
        busy = busy | {j["id"] for j, _ in picks}
    if n <= 0:
        return picks
    if not force_verify:
        cur = load_jobs()["batch"]
        fresh = [j for j in open_jobs() if j["id"] not in busy and j["id"] not in SENT]
        random.shuffle(fresh)             # spread volunteers over different jobs
        fresh.sort(key=lambda j: j["batch"] != cur)
        if fresh:
            return picks + [(j, False) for j in fresh[:n]]
    return picks + [(j, True) for j in _check_candidates(me, bool(args.name)) if j["id"] not in busy][:n]


def _refresh_sent():
    global SENT
    SENT = sent_job_ids()
    if SENT:
        print(f"{len(SENT)} job(s) already sent by someone and waiting for the check; this computer skips them.")


RECYCLE = 100   # after this many jobs per worker, the worker processes are replaced: memory they keep does not pile up


ALARMED = set()   # pull requests already announced as waiting for a person


def _alarm():
    """Say loudly, and on Windows pop up a message, when pool pull requests wait for a person (pool/alarm.py).
    Each one is announced once; nothing is said while the list only shrinks."""
    global ALARMED
    try:
        from alarm import stuck
        items = stuck()
    except Exception:                     # no gh, no network: the GitHub issue still raises the alarm
        return
    now = {n for n, _, _ in items}
    if now - ALARMED:
        print("!" * 72)
        print(f"!! {len(items)} pool pull request(s) wait for a person; their jobs stay out of the queue until then:")
        for n, url, why in items:
            print(f"!!   {url}  {why}")
        print("!" * 72)
        if os.name == "nt":
            text = (f"GenesisSlicer pool: {len(items)} pull request(s) wait for a person. "
                    + " ".join(f"#{n}" for n in sorted(now)) + f" - https://github.com/{os.environ.get('GITHUB_REPOSITORY', 'vasmehan/genesisslicer')}/pulls")
            try:
                subprocess.Popen(["msg", "*", "/TIME:86400", text])
            except OSError:
                pass
    ALARMED = now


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
        # The workers keep saving results while this runs, so a result for a job that is already in the
        # project can appear between clearing the way and the merge, and the merge then refuses. Clear and
        # try again: otherwise the job list stays old and this computer redoes jobs that are already done.
        for attempt in range(5):
            for line in git("status", "--porcelain", "--untracked-files=all", "--", "pool/results", "pool/checks").stdout.splitlines():
                path = line[3:].strip()
                if line.startswith("??") and path in upstream:
                    theirs = git("show", f"FETCH_HEAD:{path}").stdout
                    try:
                        same = (ROOT / path).read_text() == theirs
                    except FileNotFoundError:  # gone already
                        continue
                    if same:
                        (ROOT / path).unlink()     # the same file is now in the project
                    else:                          # another computer's result for the same job got in first: keep ours aside
                        dest = ROOT / "pool" / "aside" / path.split("/", 1)[1]
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        (ROOT / path).replace(dest)
            r = git("merge", "--ff-only", "-q", "FETCH_HEAD")
            if r.returncode == 0:
                return "fetched the latest jobs" + (f" (on try {attempt + 1})" if attempt else "")
            time.sleep(1)
        why = (r.stderr.strip().splitlines() or ["no reason given"])[0]
        return f"could not update this folder automatically (run 'git pull' yourself later): {why}"
    except (OSError, subprocess.TimeoutExpired):
        return "could not run git"


def _save(job, metrics, seconds, verify, args, me, peak=None):
    rec = record(job, metrics, seconds, args.name, peak_ram_gb=peak)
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
        if result_is_current(job, f):     # someone's result arrived with a git pull meanwhile: keep theirs
            return line + "   (already done meanwhile, not saved)", None
        f.write_text(json.dumps(rec, indent=2))
    if args.announce:
        announce("done", f"Finished {'checking ' if verify else ''}`{job['id']}` in {seconds:.0f} s: "
                         f"{metrics['gain_pts']:+.1f} points along the load", job["id"])
    return line, match


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", help="GitHub account the results are sent as (vasmehan)", default=None)
    ap.add_argument("--count", type=int, default=None, help="how many jobs to run (default 1, or no limit with --forever)")
    ap.add_argument("--job")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--verify", action="store_true",
                    help="re-run jobs that were already finished, as an independent check")
    ap.add_argument("--workers", default="1",
                    help="jobs to run side by side: a number, or 'auto' for one per processor core")
    ap.add_argument("--forever", action="store_true",
                    help="keep going: next batch, then checks, fetch new jobs with git pull now and then; stop with Ctrl+C")
    ap.add_argument("--submit", action="store_true",
                    help="send results to the project, --batch at a time and the rest when you stop (needs the GitHub CLI, gh, logged in once)")
    ap.add_argument("--batch", type=int, default=128,
                    help="with --submit: how many results go in one pull request (default 128)")
    ap.add_argument("--heavy", action="store_true",
                    help="also take big-memory jobs, each only when enough memory is free")
    ap.add_argument("--no-heavy", action="store_true",
                    help="never take big-memory jobs, even on a computer with lots of memory")
    ap.add_argument("--max-ram", type=float, default=None,
                    help="most memory in GB that big-memory jobs may use together (default: three quarters of what is free at the start)")
    ap.add_argument("--announce", action="store_true",
                    help="show on the project site that you are computing (posts a short public note with your own GitHub CLI)")
    args = ap.parse_args()

    cores = os.cpu_count() or 1
    workers = cores if args.workers == "auto" else max(1, int(args.workers))
    limit = None if (args.forever or args.all) else (args.count or 1)
    OUT.mkdir(exist_ok=True)
    me = _safe(args.name)

    total_gb, free_gb = _ram_gb()
    heavy_on = not args.no_heavy and (args.heavy or (args.forever and (total_gb or 0) >= HEAVY_AUTO_GB))
    if heavy_on and free_gb is None and args.max_ram is None:
        print("Could not read how much memory this computer has, so big-memory jobs are off. Add --max-ram 40 (or your number in GB) to turn them on.")
        heavy_on = False
    budget = 0.0
    if heavy_on:
        budget = args.max_ram if args.max_ram is not None else 0.75 * free_gb - LIGHT_JOB_GB * workers

    batch = load_jobs()
    done_before = sum(result_is_current(j) for j in batch["jobs"])
    print("GenesisSlicer compute pool")
    print(f"Batch {batch['batch']}: {done_before} of {len(batch['jobs'])} jobs done so far; {len(open_jobs())} open jobs in all batches")
    print(f"Contributor: {args.name or 'anonymous'} · {workers} job(s) at a time on {cores} processor core(s)"
          + (" · runs until you press Ctrl+C" if args.forever else ""))
    if total_gb:
        print(f"Memory: {total_gb:.0f} GB, {free_gb:.0f} GB free now"
              + (f" · big-memory jobs on, up to {budget:.0f} GB together" if heavy_on else
                 (" · big-memory jobs off (add --heavy to take them)" if heavy_open_jobs() and not args.no_heavy else "")))
    if heavy_on and budget < 2:
        print("Not enough free memory for even the smallest big-memory job right now; they start when memory frees up.")
    if args.verify:
        print("Mode: checks. You run finished jobs again; a second computer getting the same numbers makes a result trustworthy.")
    print()

    if args.job:
        jobs = [j for j in all_jobs().values() if j["id"] == args.job]
        if not jobs:
            sys.exit(f"No job called {args.job}")
        fixed = [(jobs[0], args.verify or result_is_current(jobs[0]))]
        need = jobs[0].get("ram_gb", 0)
        if need > 1 and free_gb is not None and need > 0.9 * free_gb:
            sys.exit(f"{args.job} needs about {need} GB of memory and only {free_gb:.0f} GB are free. Pick a smaller one, or close some programs.")
        limit = 1
    else:
        fixed = None

    pool = None
    too_big = set()                       # big jobs that ran out of memory twice here; left for a bigger computer
    oom = {}                              # job id -> times it ran out of memory here
    retry = []                            # (job, verify) that ran out of memory once: tried again on their own
    own = {}                              # future -> the executor of its own that a big-memory job runs in
    failed_here = set()                   # jobs that stopped with an error here; not started again until a restart
    from concurrent.futures import ProcessPoolExecutor
    from concurrent.futures.process import BrokenProcessPool
    if workers > 1:
        pool = ProcessPoolExecutor(max_workers=workers)
    running = {}                          # future (or job id when no pool) -> (job, verify, started)
    n = jobs_done = checks_done = agree = 0
    cpu = 0.0
    t0 = time.time()
    if args.forever:                      # start from the newest job list, whatever state the folder is in
        print("git pull:", _git_pull())
    last_pull = time.time()
    _refresh_sent(); _alarm()
    said_checks = said_idle = said_wait = False

    sender = {"thread": None, "again": False, "min": 0}

    pending = {"n": 0}
    fresh = {"since": 0}                  # jobs the current worker processes have run

    def send(wait=False, min_files=0):
        """Send new results in the background, so computing never waits. Several finished at once go together."""
        import threading
        from submit import submit

        def worker():
            while True:
                sender["again"] = False
                try:
                    submit(quiet_ok=True, min_files=sender["min"])
                except Exception as e:    # sending never stops the computing
                    print(f"Could not send the results this time: {e}. Will try again with the next result; nothing is lost.")
                if not sender["again"]:
                    break

        t = sender["thread"]
        if t is not None and t.is_alive():
            sender["again"] = True        # a send is running; send the newest results right after it
            sender["min"] = min(sender["min"], min_files)
        else:
            sender["min"] = min_files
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
            try:
                return _work(job)
            except Exception as e:              # one failed job never stops the rest
                print(f"failed: {e}")
                failed_here.add(job["id"])
                return None
        print(f"[{n}] started   {tag}{_describe(job)}")
        if _is_heavy(job):                # a process of its own that ends with the job: its memory comes back at once
            ex = ProcessPoolExecutor(max_workers=1)
            fut = ex.submit(_work, job, True)
            own[fut] = ex
        else:
            fut = pool.submit(_work, job)
        running[fut] = (job, verify, n)
        return None

    def ran_out(job, verify, k):
        """A job ran out of memory: once, it is tried again on its own; twice, it is left for a bigger computer."""
        oom[job["id"]] = oom.get(job["id"], 0) + 1
        if oom[job["id"]] == 1:
            retry.append((job, verify))
            print(f"[{k}] out of memory: {job['id']}; tried again on its own when memory is free")
        else:
            too_big.add(job["id"])
            print(f"[{k}] out of memory again: {job['id']}; left for a computer with more memory")

    def finish(job, verify, metrics, seconds, k=None, peak=None):
        nonlocal jobs_done, checks_done, agree, cpu
        line, match = _save(job, metrics, seconds, verify, args, me, peak)
        cpu += seconds
        fresh["since"] += 1
        if verify:
            checks_done += 1
            agree += bool(match)
        else:
            jobs_done += 1
        prefix = "" if k is None else f"[{k}] finished  {'check ' if verify else ''}{_describe(job)}   "
        print(prefix + line)
        if args.submit:
            pending["n"] += 1
            if pending["n"] >= args.batch:
                pending["n"] = 0
                send(min_files=args.batch)
        if pool is not None:
            print(f"      so far: {jobs_done} job(s), {checks_done} check(s), {cpu / 60:.1f} CPU min in {(time.time() - t0) / 60:.1f} min")

    try:
        while True:
            if args.forever and time.time() - last_pull > 1800:
                print("git pull:", _git_pull()); _refresh_sent(); _alarm()
                last_pull = time.time()
            if pool is not None and fresh["since"] >= RECYCLE * workers and not running:
                pool.shutdown(wait=True)          # replace the worker processes, so memory they keep is given back
                pool = ProcessPoolExecutor(max_workers=workers)
                fresh["since"] = 0
                print("Started fresh worker processes (done now and then, so memory does not pile up).")
            started = n
            want = (workers - len(running)) if limit is None else min(workers - len(running), limit - n)
            if pool is not None and fresh["since"] >= RECYCLE * workers:
                want = 0                          # let the running jobs finish, then replace the workers
            heavy_running = any(_is_heavy(j) for j, _, _ in running.values())
            if want > 0 and retry and not heavy_running:
                job, verify = retry[0]
                _, now = _ram_gb()
                if now is None or now >= 1.2 * max(job.get("ram_gb", 0), LIGHT_JOB_GB) or not running:
                    retry.pop(0)
                    res = start(job, verify)
                    if res is not None:
                        finish(job, verify, res[1], res[2], peak=res[3])
                    continue
            if want > 0 and retry:
                want = 0                          # let memory free up for the retry first
            if want > 0:
                busy = {j["id"] for j, _, _ in running.values()} | too_big | failed_here | {j["id"] for j, _ in retry}
                mem = None
                if heavy_on:
                    def mem():
                        used = sum(j.get("ram_gb", 0) for j, _, _ in running.values() if _is_heavy(j))
                        room = budget - used
                        _, now = _ram_gb()
                        if now is not None:     # other programs may have taken memory since the start
                            room = min(room, 0.9 * now - LIGHT_JOB_GB * workers)
                        return room
                picks = fixed if fixed is not None else _next_jobs(want, busy, me, args, args.verify, mem)
                fixed = [] if fixed is not None else None
                for job, verify in picks[:want]:
                    if verify and not _is_heavy(job) and not said_checks and not args.verify:
                        print("No open jobs left: switching to checks of finished results.")
                        said_checks = True
                    res = start(job, verify)
                    if res is not None:
                        finish(job, verify, res[1], res[2], peak=res[3])
            if running:
                from concurrent.futures import wait, FIRST_COMPLETED
                ready, _ = wait(list(running), timeout=5, return_when=FIRST_COMPLETED)
                broken = False
                for fut in ready:
                    job, verify, k = running.pop(fut)
                    ex = own.pop(fut, None)
                    try:
                        _, metrics, seconds, peak = fut.result()
                    except BrokenProcessPool:
                        # the system stopped a worker, almost always because memory ran out
                        broken = broken or ex is None   # a job in a process of its own takes nothing else down
                        ran_out(job, verify, k)
                        continue
                    except Exception as e:      # one failed job never stops the rest
                        if out_of_memory(e):
                            ran_out(job, verify, k)
                            continue
                        print(f"[{k}] failed    {job['id']}: {e} (not started again on this computer until a restart)")
                        failed_here.add(job["id"])
                        continue
                    finally:
                        if ex is not None:
                            ex.shutdown(wait=False)
                    finish(job, verify, metrics, seconds, k, peak)
                if broken:
                    lost = [j["id"] for f, (j, _, _) in running.items() if f not in own]
                    print("The computer ran out of memory and stopped a worker. Restarting the workers; "
                          + (f"{len(lost)} other job(s) will start again." if lost else ""))
                    for f in [f for f in running if f not in own]:
                        running.pop(f)
                    pool.shutdown(wait=False, cancel_futures=True)
                    pool = ProcessPoolExecutor(max_workers=workers)
                    fresh["since"] = 0
                continue
            if limit is not None and n >= limit:
                break
            if n == started:                     # nothing to run right now
                if not args.forever:
                    if n == 0:
                        print("Nothing left to run or check right now.")
                    break
                if not said_idle:                # first look for new jobs right away
                    said_idle = True
                    print("Nothing left in this folder's job list. Fetching the latest jobs ...")
                    print("git pull:", _git_pull()); _refresh_sent(); _alarm()
                    last_pull = time.time()
                    continue
                if not said_wait:
                    print("Nothing to run right now. Waiting for new jobs (checking every 10 minutes). Press Ctrl+C to stop.")
                    said_wait = True
                time.sleep(600)
                print("git pull:", _git_pull()); _refresh_sent(); _alarm()
                last_pull = time.time()
                continue
    except KeyboardInterrupt:
        print("\nStopping (Ctrl+C). Results that finished are saved; jobs still running are dropped.")
        for ex in own.values():
            ex.shutdown(wait=False, cancel_futures=True)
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
            print("then they appear on the results page.")


if __name__ == "__main__":
    main()
