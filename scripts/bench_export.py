"""How many workers suit this computer? Runs the same set of pool jobs through export_vectors.py
with several worker counts and measures time, memory and CPU (Windows; read with PowerShell).

Usage:
  python scripts/bench_export.py                  # 4, 8 and 12 workers
  python scripts/bench_export.py --workers 4 8 16

The job set is fixed (results/bench/bench_jobs.txt, made once with a fixed seed) so runs on other
computers or on other days compare: ordinary jobs drawn in proportion to their mesh size, plus a
few heavy ones (refined meshes), which are the ones that use the most memory.
Each run writes to a fresh temporary folder, so results/vectors is never touched.
Results: results/bench/bench-<computer>-<date>.json, and a table on screen.
"""
import argparse, collections, datetime, json, os, pathlib, platform, random, shutil, subprocess, sys, tempfile, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
BENCH = ROOT / "results" / "bench"
LIST = BENCH / "bench_jobs.txt"
N_ORDINARY, N_HEAVY, SEED = 200, 8, 7

SAMPLE_PS = r"""
$w = @(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'spawn_main' -and $_.Name -match '^python' })
$os = Get-CimInstance Win32_OperatingSystem
$cpu = (Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average
@{ n = $w.Count; sum = [double](($w | Measure-Object WorkingSetSize -Sum).Sum); max = [double](($w | Measure-Object WorkingSetSize -Maximum).Maximum);
   free = [double]$os.FreePhysicalMemory * 1KB; total = [double]$os.TotalVisibleMemorySize * 1KB; cpu = $cpu } | ConvertTo-Json -Compress
"""


def job_list():
    if LIST.exists():
        return [l for l in LIST.read_text().splitlines() if l.strip()]
    groups = collections.defaultdict(list)
    for f in sorted((ROOT / "pool" / "results").glob("*.json")):
        j = json.loads(f.read_text())["job"]
        groups[(j["max_triangle_area_mm2"], j.get("refine", 0))].append(f.relative_to(ROOT).as_posix())
    rng = random.Random(SEED)
    ordinary = {k: v for k, v in groups.items() if k[1] == 0}
    heavy = [p for k, v in groups.items() if k[1] > 0 for p in v]
    total = sum(len(v) for v in ordinary.values())
    picked = []
    for k, v in sorted(ordinary.items()):
        picked += rng.sample(v, min(len(v), max(1, round(N_ORDINARY * len(v) / total))))
    picked += rng.sample(sorted(heavy), min(N_HEAVY, len(heavy)))
    rng.shuffle(picked)
    BENCH.mkdir(parents=True, exist_ok=True)
    LIST.write_text("\n".join(picked) + "\n")
    return picked


def sample():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", SAMPLE_PS], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def run(workers, jobs, every=3.0):
    out = pathlib.Path(tempfile.mkdtemp(prefix=f"bench-w{workers}-"))
    env = {**os.environ, "GENESIS_VECTORS_OUT": str(out)}
    cmd = [sys.executable, "-u", str(ROOT / "scripts" / "export_vectors.py"), "--all-jobs",
           "--list", str(LIST), "--workers", str(workers)]
    t0 = time.time()
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    samples = []
    while proc.poll() is None:
        s = sample()
        if s:
            s["t"] = round(time.time() - t0, 1)
            samples.append(s)
        time.sleep(every)
    wall = time.time() - t0
    rows = []
    log = out / "_export_log.csv"
    if log.exists():
        import csv
        rows = list(csv.DictReader(open(log)))
    shutil.rmtree(out, ignore_errors=True)
    GB = 1024 ** 3
    busy = [s for s in samples if s["n"] > 0]
    res = {
        "workers": workers, "jobs": len(jobs), "seconds": round(wall, 1),
        "jobs_per_min": round(len(rows) / wall * 60, 1) if wall else None,
        "done": sum(1 for r in rows if not r["error"]), "failed": sum(1 for r in rows if r["error"]),
        "memory_errors": sum(1 for r in rows if "MemoryError" in r["error"]),
        "differ": sum(1 for r in rows if not r["error"] and r["same_as_saved"] == "0"),
        "peak_workers_gb": round(max((s["sum"] for s in samples), default=0) / GB, 1),
        "peak_one_worker_gb": round(max((s["max"] for s in samples), default=0) / GB, 1),
        "min_free_gb": round(min((s["free"] for s in samples), default=0) / GB, 1),
        "avg_cpu_pct": round(sum(s["cpu"] for s in busy) / len(busy), 1) if busy else None,
        "samples": samples,
    }
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, nargs="+", default=[4, 8, 12])
    args = ap.parse_args()
    jobs = job_list()
    host = platform.node()
    first = sample() or {}
    print(f"{host}: {os.cpu_count()} threads, {first.get('total', 0) / 1024 ** 3:.0f} GB RAM; {len(jobs)} jobs ({LIST.relative_to(ROOT)})")
    results = []
    for w in args.workers:
        print(f"  {w} workers ...", flush=True)
        r = run(w, jobs)
        results.append(r)
        print(f"  {w:2d} workers: {r['seconds'] / 60:5.1f} min, {r['jobs_per_min']} jobs/min, peak {r['peak_workers_gb']} GB "
              f"(one worker {r['peak_one_worker_gb']} GB), min free {r['min_free_gb']} GB, CPU {r['avg_cpu_pct']}%, "
              f"failed {r['failed']} (MemoryError {r['memory_errors']}), differ {r['differ']}", flush=True)
    BENCH.mkdir(parents=True, exist_ok=True)
    out = BENCH / f"bench-{host}-{datetime.datetime.now():%Y%m%d-%H%M}.json"
    out.write_text(json.dumps({"computer": host, "threads": os.cpu_count(),
                               "ram_gb": round(first.get("total", 0) / 1024 ** 3, 1),
                               "python": platform.python_version(), "job_list": LIST.relative_to(ROOT).as_posix(),
                               "runs": results}, indent=1))
    print(f"\nsaved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
