"""Send your new pool results to the project as a pull request, in one step.

  python pool/submit.py              send everything new in pool/results/ and pool/checks/
  python pool/submit.py --dry-run    show what would be sent, send nothing
  (pool/run.py --submit does this for you, right after each job)

Each person has one pull request at a time: sending again updates it with everything new.

You need a free GitHub account and the GitHub CLI (https://cli.github.com), logged in once:
  gh auth login
Your GitHub account is your name on the leaderboard; it also helps keep results honest.
If you are not a member of the project, a copy of the repository (a fork) is made in your
account first; that is how GitHub lets anyone propose changes. Your working folder is not
changed: the results are committed on top of the project's latest version, straight from disk.
"""
import argparse, json, os, pathlib, shutil, subprocess, sys, tempfile

POOL = pathlib.Path(__file__).resolve().parent
ROOT = POOL.parent
REPO = "vasmehan/genesisslicer"


def run(cmd, env=None, check=True):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, env=env)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:3])}: {(r.stderr or r.stdout).strip()}")
    return r.stdout.strip()


def stop(msg):
    print(msg)
    return 1


def submit(dry_run=False, quiet=False, quiet_ok=False):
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
    run(["git", "fetch", "-q", f"https://github.com/{REPO}.git", "+main:refs/pool/upstream"])
    base = run(["git", "rev-parse", "refs/pool/upstream"])
    on_main = set(run(["git", "ls-tree", "-r", "--name-only", base, "--", "pool/results", "pool/checks"]).splitlines())
    files = []
    for folder in ("results", "checks"):
        for f in sorted((POOL / folder).glob("*.json")) if (POOL / folder).exists() else []:
            rel = f.relative_to(ROOT).as_posix()
            if rel in on_main:
                continue
            try:
                json.loads(f.read_text())
            except ValueError:
                say(f"Skipping {rel}: not a complete result file")
                continue
            files.append(rel)
    if not files:
        if not quiet_ok:
            say("Nothing new to send: every result here is already in the project.")
        return 0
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

    branch = f"pool-{login}"            # one branch per person; it is updated with every send
    can_push = run(["gh", "api", f"repos/{REPO}", "--jq", ".permissions.push"], check=False) == "true"
    target = REPO if can_push else f"{login}/{REPO.split('/')[1]}"
    if dry_run:
        say(f"Dry run: would push {len(files)} file(s) to {target} branch {branch} and open a pull request. Nothing sent.")
        return 0
    if not can_push:
        say("Making your copy (fork) of the project on GitHub, if you don't have one yet ...")
        run(["gh", "repo", "fork", REPO, "--clone=false"], check=False)
    run(["gh", "auth", "setup-git"], check=False)      # lets git use your gh login to push
    run(["git", "push", "-q", f"https://github.com/{target}.git", f"+{commit}:refs/heads/{branch}"])
    head = branch if can_push else f"{login}:{branch}"
    owner = REPO.split("/")[0] if can_push else login
    existing = run(["gh", "api", f"repos/{REPO}/pulls?head={owner}:{branch}&state=open", "--jq", ".[0] | \"\\(.number) \\(.html_url)\""], check=False)
    if existing and existing != "null null" and " " in existing:
        number, existing = existing.split(" ", 1)
        run(["gh", "api", "-X", "PATCH", f"repos/{REPO}/pulls/{number}", "-f", f"title={msg}"], check=False)
        say(f"Sent: your pull request now has {len(files)} new file(s): {existing}")
        if not quiet_ok:
            say("GitHub runs the new jobs again. When the check passes and it is merged, you appear on the results page. Thank you!")
        return 0
    body = (f"{n_res} pool result(s) and {n_chk} check(s), computed on my own computer with `pool/run.py`.\n\n"
            "The automatic check runs every job again before this can be merged.")
    url = run(["gh", "pr", "create", "--repo", REPO, "--base", "main", "--head", head, "--title", msg, "--body", body])
    say(f"Done. Your pull request: {url}")
    say("GitHub now runs your jobs again. When the check passes and it is merged, you appear on the results page. Thank you!")
    return 0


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
