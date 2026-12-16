"""Check pool results before they count.

For each result file given (or all of them): the job must exist in jobs.json
with the same settings, the file must be well formed and its hash must match,
and the job is run again here; every metric must match within tolerance.

  python pool/validate.py pool/results/sweep1-hook-20.json
  python pool/validate.py pool/checks/sweep1-hook-20--someone.json
  python pool/validate.py --all
Exit code 1 if anything fails.
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
# Same numbers on every computer: OpenBLAS (under numpy) picks its maths kernel by processor, and the
# AVX-512 kernels add up in a different order, which moves the stress lines on curved edges (hook).
# Haswell kernels run on every processor with AVX2 and give what ryzen9 (Zen 2) gives anyway.
os.environ.setdefault("OPENBLAS_CORETYPE", "Haswell")
os.environ.pop("GENESIS_FEA_CACHE", None)   # a check always solves from scratch, never from saved simulations
import argparse, hashlib, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from pooljob import POOL, FORMAT, CI_RAM_GB, all_jobs, run_job, compare


SKIPPED = "too big to run again here"


def check(path, jobs, cached=frozenset(), max_ram=None):
    rec = json.loads(pathlib.Path(path).read_text())
    if rec.get("format") != FORMAT:
        return ["unknown format"]
    job = jobs.get(rec.get("job", {}).get("id"))
    if job is None:
        return ["job is not in pool/jobs.json"]
    if "verifies" in rec and not isinstance(rec["verifies"], str):
        return ["bad verifies field"]
    if rec["job"] != job:
        return ["job settings were changed (or the result was made for an older version of this job)"]
    name, folder = pathlib.Path(path).name, pathlib.Path(path).parent.name
    if folder == "results" and ("verifies" in rec or name != f"{job['id']}.json"):
        return ["a result file must be named after its job and must not be a check"]
    if folder == "checks" and ("verifies" not in rec or not name.startswith(f"{job['id']}--")):
        return ["a check file must be named after its job and say which result it checks"]
    body = {"format": rec["format"], "job": rec["job"], "metrics": rec["metrics"]}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != rec.get("sha256"):
        return ["hash does not match the content"]
    if rec["sha256"] in cached:          # this exact file was already run again and matched
        return []
    if max_ram is not None and job.get("ram_gb", 0) > max_ram:
        return [SKIPPED]                 # counts once a second big computer confirms it (see collect.py)
    mine, _ = run_job(job)
    return compare(rec["metrics"], mine)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--cache", help="file listing results that already passed, so each file is run again only once")
    ap.add_argument("--max-ram", type=float, default=None,
                    help=f"memory of this computer for jobs, in GB: bigger jobs are checked for form only (GitHub's check computers: {CI_RAM_GB})")
    args = ap.parse_args()
    files = (sorted((POOL / "results").glob("*.json")) + sorted((POOL / "checks").glob("*.json"))) if args.all else args.files
    jobs = all_jobs()
    cached = frozenset()
    if args.cache and pathlib.Path(args.cache).exists():
        cached = frozenset(json.loads(pathlib.Path(args.cache).read_text()))
    failed = 0
    def ram(f):
        try:
            return jobs.get(json.loads(pathlib.Path(f).read_text())["job"]["id"], {}).get("ram_gb", 0)
        except (ValueError, KeyError, TypeError):
            return 0
    light = [f for f in files if ram(f) <= 1]
    heavy = [f for f in files if ram(f) > 1]      # big-memory jobs run one at a time, so they never run out of memory together
    got = {}
    if args.workers > 1 and len(light) > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(args.workers) as ex:
            got.update(zip(light, ex.map(check, light, [jobs] * len(light), [cached] * len(light), [args.max_ram] * len(light))))
    else:
        got.update((f, check(f, jobs, cached, args.max_ram)) for f in light)
    got.update((f, check(f, jobs, cached, args.max_ram)) for f in heavy)
    results = [got[f] for f in files]
    if args.cache:
        passed = set(cached)
        for f, problems in zip(files, results):
            if not problems:
                passed.add(json.loads(pathlib.Path(f).read_text())["sha256"])
        pathlib.Path(args.cache).write_text(json.dumps(sorted(passed)))
    print(f"{sum(1 for f in files if json.loads(pathlib.Path(f).read_text()).get('sha256') in cached)} file(s) were already checked in an earlier run of this pull request.")
    skipped = 0
    for f, problems in zip(files, results):
        if problems == [SKIPPED]:
            print("BIG   " + pathlib.Path(f).name + ": well formed; too big to run again here, so it counts once a second computer with enough memory gets the same numbers")
            skipped += 1
            continue
        print(("OK    " if not problems else "FAIL  ") + str(pathlib.Path(f).name) + ("" if not problems else ": " + "; ".join(problems)))
        failed += bool(problems)
    print(f"\n{len(files) - failed - skipped} of {len(files)} result(s) reproduced" + (f", {skipped} waiting for a second big computer." if skipped else "."))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
