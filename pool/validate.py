"""Check pool results before they count.

For each result file given (or all of them): the job must exist in jobs.json
with the same settings, the file must be well formed and its hash must match,
and the job is run again here; every metric must match within tolerance.

  python pool/validate.py pool/results/sweep1-hook-20.json
  python pool/validate.py pool/checks/sweep1-hook-20--someone.json
  python pool/validate.py --all
Exit code 1 if anything fails.
"""
import argparse, hashlib, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from pooljob import POOL, FORMAT, all_jobs, run_job, compare


def check(path, jobs):
    rec = json.loads(pathlib.Path(path).read_text())
    if rec.get("format") != FORMAT:
        return ["unknown format"]
    job = jobs.get(rec.get("job", {}).get("id"))
    if job is None:
        return ["job is not in pool/jobs.json"]
    if "verifies" in rec and not isinstance(rec["verifies"], str):
        return ["bad verifies field"]
    if rec["job"] != job:
        return ["job settings were changed"]
    body = {"format": rec["format"], "job": rec["job"], "metrics": rec["metrics"]}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != rec.get("sha256"):
        return ["hash does not match the content"]
    mine, _ = run_job(job)
    return compare(rec["metrics"], mine)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    files = (sorted((POOL / "results").glob("*.json")) + sorted((POOL / "checks").glob("*.json"))) if args.all else args.files
    jobs = all_jobs()
    failed = 0
    for f in files:
        problems = check(f, jobs)
        print(("OK    " if not problems else "FAIL  ") + str(pathlib.Path(f).name) + ("" if not problems else ": " + "; ".join(problems)))
        failed += bool(problems)
    print(f"\n{len(files) - failed} of {len(files)} result(s) reproduced.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
