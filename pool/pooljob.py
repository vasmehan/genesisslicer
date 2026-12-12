"""Shared code for the compute pool: run one job and make its result record."""
import datetime, hashlib, json, pathlib, platform, shutil, sys, time, subprocess

POOL = pathlib.Path(__file__).resolve().parent
ROOT = POOL.parent
sys.path.insert(0, str(ROOT))

FORMAT = "genesis-pool-result/1"
REPO = "vasmehan/genesisslicer"
ACTIVITY_ISSUE = 1   # public issue that carries "computing now" notes for the site
# Metrics that must reproduce when someone else reruns the job, and how closely.
TOLERANCE = {"grid_alignment_pct": 0.5, "stress_alignment_pct": 0.5, "gain_pts": 0.7,
             "grid_length_mm": 2.0, "stress_length_mm": 25.0, "peak_stress_mpa": 0.3}


def _jobs_file():
    return json.loads((POOL / "jobs.json").read_text())


def _open(b):
    return [j for j in b["jobs"] if not (POOL / "results" / f"{j['id']}.json").exists()]


def queue():
    """Batches in the order they open. The next one opens by itself when the one before has no open jobs left."""
    d = _jobs_file()
    by = {b["batch"]: b for b in d["batches"]}
    return [by[k] for k in d["queue"]]


def load_jobs():
    """The current batch: the first batch in the queue that still has open jobs (else the last one)."""
    q = queue()
    return next((b for b in q if _open(b)), q[-1])


def open_jobs():
    """Open jobs, current batch first, then the batches after it."""
    q = queue()
    cur = q.index(load_jobs())
    return [j for b in q[cur:] for j in _open(b)]


def all_batches():
    return _jobs_file()["batches"]


def all_jobs():
    """Every job of every batch, by id (results of earlier batches still count)."""
    return {j["id"]: j for b in all_batches() for j in b["jobs"]}


def code_version():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip() or None
    except OSError:
        return None


def run_job(job):
    from genesis.parts import all_parts
    from scripts.run_all import analyze
    part = {p.key: p for p in all_parts()}[job["part"]]
    t0 = time.time()
    a = analyze(part, job["max_triangle_area_mm2"], job["grid_spacing_mm"], job.get("load_angle_deg", 0), job.get("walls", 2))
    metrics = {
        "elements": a["elements"],
        "peak_stress_mpa": round(a["sim"]["p99_vm"], 1),
        "grid_length_mm": round(a["Lg"], 1),
        "stress_length_mm": round(a["Ls"], 1),
        "length_diff_pct": round((a["Ls"] - a["Lg"]) / a["Lg"] * 100, 1) if a["Lg"] else None,
        "stress_line_spacing_mm": round(a["d"], 2),
        "grid_alignment_pct": round(a["grid_alignment"] * 100, 1),
        "stress_alignment_pct": round(a["stress_alignment"] * 100, 1),
        "gain_pts": round((a["stress_alignment"] - a["grid_alignment"]) * 100, 1),
    }
    return metrics, round(time.time() - t0, 1)


def record(job, metrics, seconds, name):
    import numpy, scipy
    body = {"format": FORMAT, "job": job, "metrics": metrics}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    return {**body,
            "contributor": name or "anonymous",
            "seconds": seconds,
            "code_version": code_version(),
            "environment": {"python": platform.python_version(), "numpy": numpy.__version__, "scipy": scipy.__version__,
                            "os": platform.system(), "machine": platform.machine()},
            "ai_tokens": 0,
            "finished_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sha256": digest}


def announce(kind, text, job_id=""):
    """Post a short note to the public activity issue with the contributor's own GitHub CLI.

    Only used with --announce. Needs `gh` installed and logged in on this computer;
    nothing is sent otherwise. Returns True if the note was posted.
    """
    if not shutil.which("gh"):
        return False
    body = f"{text}\n\n<!-- pool:{kind} {job_id} -->"
    r = subprocess.run(["gh", "api", f"repos/{REPO}/issues/{ACTIVITY_ISSUE}/comments", "-f", f"body={body}"],
                       capture_output=True, text=True)
    return r.returncode == 0


def compare(a, b):
    """Return a list of metrics that differ more than the tolerance."""
    bad = []
    for k, tol in TOLERANCE.items():
        x, y = a.get(k), b.get(k)
        if x is None or y is None or abs(x - y) > tol:
            bad.append(f"{k}: {x} vs {y} (allowed ±{tol})")
    return bad
