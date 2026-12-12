"""Check a pool pull request and merge it by itself when every result reproduces.

Runs in GitHub Actions (.github/workflows/pool-check.yml) with the project's own code from
main. Nothing from the pull request is ever run: its files are only read, as data, with
`git show`, and checked with main's pool/validate.py, which runs each job again from main's
pool/jobs.json.

A pull request is merged by itself only when all of these hold:
  - every changed file is a new file in pool/results/ or pool/checks/, ending in .json;
  - none of them is already in the project;
  - every result and check reproduces here (pool/validate.py);
  - the pull request is still open, not a draft, and has not changed since it was checked.
Anything else is left for a person to look at, with a short note why.

  python pool/automerge.py 12            check pull request 12 and merge it if it passes
  python pool/automerge.py 12 --dry-run  check it, merge nothing
"""
import argparse, json, os, pathlib, re, shutil, subprocess, sys, tempfile

POOL = pathlib.Path(__file__).resolve().parent
ROOT = POOL.parent
REPO = os.environ.get("GITHUB_REPOSITORY", "vasmehan/genesisslicer")
ALLOWED = re.compile(r"^pool/(results|checks)/[A-Za-z0-9_.-]+\.json$")
MAX_BYTES = 100_000
MAX_FILES = 600


def gh(*args, check=True):
    r = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"GitHub API call failed: {' '.join(args[:2])}: {r.stderr.strip()}")
    return r.stdout


def git(*args, check=True):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    if check and r.returncode != 0:
        raise SystemExit(f"git {args[0]} failed: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def summary(text):
    print(text)
    f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f:
        with open(f, "a") as fh:
            fh.write(text + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pr", type=int)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-ram", type=float, default=12)
    args = ap.parse_args()

    pr = json.loads(gh(f"repos/{REPO}/pulls/{args.pr}"))
    sha = pr["head"]["sha"]
    files = []
    for page in range(1, 40):
        batch = json.loads(gh(f"repos/{REPO}/pulls/{args.pr}/files?per_page=100&page={page}"))
        files += batch
        if len(batch) < 100:
            break

    problems = []
    if len(files) > MAX_FILES:
        problems.append(f"{len(files)} files, more than {MAX_FILES} in one pull request")
    for f in files:
        name = f["filename"]
        if not ALLOWED.match(name):
            problems.append(f"changes a file that is not a pool result: {name}")
        elif f["status"] != "added":
            problems.append(f"{f['status']} an existing file instead of adding a new one: {name}")
        elif (ROOT / name).exists():
            problems.append(f"already in the project: {name}")
    if problems:
        summary("Not merged by itself; a person has to look at this pull request:\n" + "\n".join("- " + p for p in problems[:30]))
        sys.exit(1)

    # Read the files as data, straight from the pull request's commit. Nothing is checked out or run.
    git("fetch", "-q", "--no-tags", "origin", f"+refs/pull/{args.pr}/head:refs/pool/pr")
    if git("rev-parse", "refs/pool/pr").decode().strip() != sha:
        summary("The pull request changed while it was being checked; the next run checks the new version.")
        sys.exit(1)
    tmp = pathlib.Path(tempfile.mkdtemp())
    paths = []
    for f in files:
        blob = git("show", f"{sha}:{f['filename']}")
        if len(blob) > MAX_BYTES:
            summary(f"Not merged by itself: {f['filename']} is larger than a result file can be.")
            sys.exit(1)
        dest = tmp / f["filename"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(blob)
        paths.append(str(dest))

    r = subprocess.run([sys.executable, str(POOL / "validate.py"), "--max-ram", str(args.max_ram),
                        "--workers", str(os.cpu_count() or 1), *paths], cwd=ROOT, capture_output=True, text=True)
    print(r.stdout[-20000:])
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode != 0 or "BIG " in r.stdout:
        summary("Not merged by itself: not every result came out the same when run again here (see the list above).")
        sys.exit(1)
    summary(f"All {len(paths)} file(s) reproduced.")

    pr = json.loads(gh(f"repos/{REPO}/pulls/{args.pr}"))
    if args.dry_run or pr["state"] != "open" or pr["draft"]:
        summary("Checked only, not merged (" + ("dry run" if args.dry_run else "closed" if pr["state"] != "open" else "draft") + ").")
        return
    # sha= makes GitHub refuse the merge if anything was pushed after the check.
    gh("-X", "PUT", f"repos/{REPO}/pulls/{args.pr}/merge", "-f", f"sha={sha}", "-f", "merge_method=squash",
       "-f", f"commit_title={pr['title']} (#{args.pr})")
    summary(f"Merged by itself: every one of the {len(paths)} file(s) reproduced.")
    # A merge made by the workflow's own token starts no other workflow, so start the page update here.
    gh("-X", "POST", f"repos/{REPO}/actions/workflows/simulate.yml/dispatches", "-f", "ref=main", check=False)


if __name__ == "__main__":
    main()
