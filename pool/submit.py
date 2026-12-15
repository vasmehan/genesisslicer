"""Send your new pool results to the project as a pull request, in one step.

  python pool/submit.py              send everything new in pool/results/ and pool/checks/
  python pool/submit.py --dry-run    show what would be sent, send nothing
  (pool/run.py --submit does this for you, every 128 results, and once more when it stops)

Each send is its own pull request. GitHub runs every job in it again; when all of them
come out the same, it is merged by itself and the results appear on the results page.
Files that are already in a pull request waiting to be merged are not sent twice
(the list is kept in pool/.sent.json on your computer).

You need a free GitHub account and the GitHub CLI (https://cli.github.com), logged in once:
  gh auth login
Only pull requests from the project's own account (vasmehan), sent from a branch of the
project itself, are checked and published (see pool/automerge.py). Your working folder is not
changed: the results are committed on top of the project's latest version, straight from disk.
"""
import argparse, datetime, json, os, pathlib, shutil, subprocess, sys, tempfile

POOL = pathlib.Path(__file__).resolve().parent
ROOT = POOL.parent
REPO = "vasmehan/genesisslicer"
LEDGER = POOL / ".sent.json"          # file -> pull request it was sent in
sys.path.insert(0, str(POOL))
from pooljob import all_jobs, result_is_current


def run(cmd, env=None, check=True):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, env=env)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:3])}: {(r.stderr or r.stdout).strip()}")
    return r.stdout.strip()


def stop(msg):
    print(msg)
    return 1


def _ledger(login):
    """Files sent in pull requests that are still open or were merged. Unmerged, closed ones are sent again."""
    try:
        sent = json.loads(LEDGER.read_text())
    except (OSError, ValueError):
        return {}
    keep = {}
    for number in sorted({v for v in sent.values()}):
        st = run(["gh", "api", f"repos/{REPO}/pulls/{number}", "--jq", "[.state, .merged_at != null] | @tsv"], check=False)
        if st and not st.startswith("closed\tfalse"):
            keep.update({f: n for f, n in sent.items() if n == number})
    return keep


def _in_open_pulls():
    """Result files already in an open pool pull request, so two computers never send the same job twice."""
    out = set()
    prs = run(["gh", "api", f"repos/{REPO}/pulls?state=open&per_page=100", "--jq",
               '.[] | select(.head.ref | startswith("pool-")) | .number'], check=False).split()
    for n in prs:
        for page in range(1, 20):
            names = run(["gh", "api", f"repos/{REPO}/pulls/{n}/files?per_page=100&page={page}", "--jq", ".[].filename"],
                        check=False).split()
            out.update(names)
            if len(names) < 100:
                break
    return out


PER_PULL = 500   # files in one pull request; the check turns down more than 600


def submit(dry_run=False, quiet=False, quiet_ok=False, min_files=0):
    say = (lambda *a: None) if quiet else print
    if not (ROOT / ".git").exists():
        return stop("This folder was downloaded as a ZIP, so it can't send by itself. Send the results in the browser instead:\n"
                    f"  open https://github.com/{REPO}/upload/main/pool/results , drag in the new .json files from pool/results,\n"
                    "  and press 'Propose changes', then 'Create pull request'. GitHub makes the copy (fork) for you.")
    if not shutil.which("gh"):
        return stop("The GitHub CLI (gh) is not installed. Get it from https://cli.github.com , run 'gh auth login' once,\n"
                    "then run this again. Or send the files in the browser: "
                    f"https://github.com/{REPO}/upload/main/pool/results")
    who = subprocess.run(["gh", "api", "user", "--jq", ".login"], capture_output=True, text=True)
    if who.returncode != 0 or not who.stdout.strip():
        return stop("You are not logged in to GitHub yet. Run 'gh auth login' once, then run this again.")
    login = who.stdout.strip()
    run(["git", "fetch", "-q", "--no-prune", f"https://github.com/{REPO}.git", "+refs/heads/main:refs/pool/upstream"])   # --no-prune: with fetch.prune on, git deletes this ref on every other fetch
    base = run(["git", "rev-parse", "refs/pool/upstream"])
    on_main = set(run(["git", "ls-tree", "-r", "--name-only", base, "--", "pool/results", "pool/checks"]).splitlines())
    sent = _ledger(login)
    waiting = _in_open_pulls()   # sent from another computer (yours or someone else's) and not merged yet
    jobs = all_jobs()
    files, stale = [], 0
    for folder in ("results", "checks"):
        for f in sorted((POOL / folder).glob("*.json")) if (POOL / folder).exists() else []:
            rel = f.relative_to(ROOT).as_posix()
            if rel in on_main or rel in sent or rel in waiting:
                continue
            try:
                job = json.loads(f.read_text())["job"]
            except (ValueError, KeyError, TypeError):
                say(f"Skipping {rel}: not a complete result file")
                continue
            if jobs.get(job.get("id")) != job:
                stale += 1                # made for an older version of the job: GitHub would turn it down
                continue
            files.append(rel)
    if stale and not quiet:
        say(f"Not sending {stale} file(s) made for an older version of their job; those jobs are open again.")
    if len(files) < max(min_files, 1):
        if not quiet_ok:
            say("Nothing new to send: every result here is already in the project or waiting in a pull request."
                if not files else f"{len(files)} new file(s); sending when there are {min_files}.")
        return 0
    # The check takes at most MAX_FILES files per pull request (pool/automerge.py), so a long backlog
    # goes out as several pull requests instead of one that is turned down.
    for i in range(0, len(files), PER_PULL):
        _send(files[i:i + PER_PULL], base, login, sent, say, dry_run, quiet_ok, part=i // PER_PULL)
    return 0


def _send(files, base, login, sent, say, dry_run, quiet_ok, part=0):
    """Commit these files on top of main and open one pull request for them."""
    n_res = sum(f.startswith("pool/results/") for f in files)
    n_chk = len(files) - n_res
    say(f"Sending {n_res} result(s) and {n_chk} check(s) as {login}.")

    # Commit the files on top of the project's latest version, without touching the working folder.
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(pathlib.Path(tmp) / "index"),
                   GIT_AUTHOR_NAME=login, GIT_AUTHOR_EMAIL=f"{login}@users.noreply.github.com",
                   GIT_COMMITTER_NAME=login, GIT_COMMITTER_EMAIL=f"{login}@users.noreply.github.com")
        run(["git", "read-tree", base], env=env)
        for i in range(0, len(files), 200):
            run(["git", "add", "-f", "--"] + files[i:i + 200], env=env)
        tree = run(["git", "write-tree"], env=env)
        msg = f"Pool results from {login}: {n_res} result(s), {n_chk} check(s)"
        commit = run(["git", "commit-tree", tree, "-p", base, "-m", msg], env=env)

    branch = f"pool-{login}-{datetime.datetime.now(datetime.timezone.utc):%Y%m%d-%H%M%S}" + (f"-{part + 1}" if part else "")   # one branch per send; parts sent in the same second get their own
    can_push = run(["gh", "api", f"repos/{REPO}", "--jq", ".permissions.push"], check=False) == "true"
    target = REPO if can_push else f"{login}/{REPO.split('/')[1]}"
    if dry_run:
        say(f"Dry run: would push {len(files)} file(s) to {target} branch {branch} and open a pull request. Nothing sent.")
        return
    if not can_push:
        say("Making your copy (fork) of the project on GitHub, if you don't have one yet ...")
        run(["gh", "repo", "fork", REPO, "--clone=false"], check=False)
    run(["gh", "auth", "setup-git"], check=False)      # lets git use your gh login to push
    run(["git", "push", "-q", f"https://github.com/{target}.git", f"+{commit}:refs/heads/{branch}"])
    head = branch if can_push else f"{login}:{branch}"
    body = (f"{n_res} pool result(s) and {n_chk} check(s), computed on my own computer with `pool/run.py`.\n\n"
            "GitHub runs every job in it again. When all of them come out the same, it is merged by itself.")
    out = run(["gh", "api", f"repos/{REPO}/pulls", "-f", f"title={msg}", "-f", f"head={head}", "-f", "base=main",
               "-f", f"body={body}", "--jq", "[.number, .html_url] | @tsv"])
    number, url = out.split("\t")
    sent.update({f: int(number) for f in files})
    LEDGER.write_text(json.dumps(sent, indent=1))
    say(f"Sent {len(files)} file(s): {url}")
    # start the check now if this account may (project members); everyone else waits for the timer
    run(["gh", "api", "-X", "POST", f"repos/{REPO}/actions/workflows/pool-check.yml/dispatches",
         "-f", "ref=main", "-f", "inputs[pr]="], check=False)
    if not quiet_ok:
        say("Within a few minutes GitHub runs every job again. The results that come out the same are published by themselves\n"
                "and appear on https://genesisslicer.com/results/#pool with your name. Thank you!")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    try:
        sys.exit(submit(args.dry_run))
    except RuntimeError as e:
        sys.exit(f"Could not send the results: {e}\nYou can always send them in the browser: https://github.com/{REPO}/upload/main/pool/results")


if __name__ == "__main__":
    main()
