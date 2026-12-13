# GenesisSlicer compute pool

Run simulation jobs on your own computer and help the project move faster. It is free: no account, no API key and no payment needed. A job takes from a few seconds to about a minute.

## Run jobs in three steps

1. Get the code: click **Code → Download ZIP** on the repository page and unzip it, or run `git clone https://github.com/vasmehan/genesisslicer`.
2. In that folder, install once. Any Python from 3.10 up works, including 3.14:
   ```
   python -m pip install -r pool/requirements.txt
   ```
   On Windows, if `python` is not found, use `py` instead.
3. Run jobs on every processor core and keep going until you press Ctrl+C:
   ```
   python pool/run.py --name YOUR_GITHUB_NAME --workers auto --forever
   ```
   Or try a single job first: `python pool/run.py --name YOUR_GITHUB_NAME`.

With `--forever` the runner moves on to the next batch when one runs out, then to checks of other people's results, and fetches new jobs by itself at start, whenever it runs out and every half hour (if you got the code with git clone). Results that finished are always saved, even when you stop it. `--workers 4` limits it to 4 jobs at a time if you want to keep the computer free for other work.

Each finished job leaves a file in `pool/results/`. Then send them to the project (see below). That's all.

## Sending your results

You need a free [GitHub account](https://github.com/signup). It is your name on the leaderboard, and it helps keep results honest. Pick one way:

- **Automatic (best):** install the [GitHub CLI](https://cli.github.com) and run `gh auth login` once. Then add `--submit`, and the results are sent 128 at a time, each 128 in its own pull request, and the rest when you stop:
  ```
  python pool/run.py --name YOUR_GITHUB_NAME --workers auto --forever --submit
  ```
  As soon as a pull request arrives, GitHub runs every job in it again, up to ten pull requests at a time. The results that come out the same are published by themselves; nobody has to press anything. Use `--batch 64` (or any number) for smaller pull requests. Results you already computed can be sent with `python pool/submit.py`. If you are not a project member, GitHub first makes your own copy of the project (a fork); this happens by itself.
- **In the browser:** open [pool/results on GitHub](https://github.com/vasmehan/genesisslicer/upload/main/pool/results), drag in your new `.json` files and press **Propose changes**, then **Create pull request**. GitHub makes the fork for you.

The automatic check then runs your new jobs again, with the project's own code, never with code from the pull request. When a pull request only adds new result files, every result that reproduces is published. If a few come out different, they are left out, the pull request is closed with a list of them, and their jobs stay open for anyone. Anything else (a changed or deleted file) stays open for a person to look at.

### Computers with lots of memory

Add `--heavy` to also take big-memory jobs (meshes split up to 1.4 million triangles, about 3 to 10 GB each). Each one starts only when enough memory is free, and normal jobs fill the other processor cores. With `--forever` on a computer with 32 GB or more this happens by itself; `--no-heavy` turns it off. Every big job is still small enough for GitHub's check computers to run again.

### Where new jobs come from

Nobody writes them by hand. [pool/plan.py](plan.py) holds the research plan for the simulation phase (7,807 jobs in all). When fewer than 1,500 jobs are left open, GitHub opens the next batch of the plan by itself, and running runners fetch it within half an hour. After the fixed batches, "explore" batches of 1,000 jobs cover every combination of part, density (8 to 60%), load direction, wall count, layout and mesh on a coarse grid (about 120,000 jobs). When that grid is done, the simulation phase ends and runners have nothing new to compute; the next step is real prints and breaking tests. The finer grid (about 7.6 million jobs) stays in the code but is not opened. Older runners keep working but only see the new jobs after a restart.

### Engine 2: the same numbers on every computer

On 12 December 2026 we found that about 1 in 5 results came out more than 0.5 points different on another computer, by up to 25 points. The stress lines are traced step by step and react to tiny rounding differences between computers (Windows and Linux, different maths libraries), so two computers could draw different, equally valid lines. Engine 2 rounds the stress field and the line points to fixed steps far below anything that matters physically, so every computer draws the same lines. The 855 results made before that are kept in [pool/unverified/](unverified/) and don't count; their jobs were opened again with engine 2. Batches sweep5, sweep6 and sweep7 also move the first stress line sideways, to measure how much the result depends on the layout.

This is what it looks like (a real run):

```
$ python pool/run.py --name genesisslicer-test --count 3
GenesisSlicer compute pool
Batch sweep1: 22 of 25 jobs done so far
Contributor: genesisslicer-test · running 3 job(s) on this computer

[1/3] cantilever  40% infill ...   1.9 s   grid 51.8% -> stress lines 67.0%   (+15.2 points, same plastic +1.9%)
[2/3] l_bracket   30% infill ...   1.3 s   grid 56.0% -> stress lines 71.9%   (+15.9 points, same plastic +0.6%)
[3/3] hook        20% infill ...   9.8 s   grid 49.0% -> stress lines 84.3%   (+35.3 points, same plastic -0.8%)

Done: 3 job(s) in 13 s. Results are in pool/results/.
Send them as a pull request. They are checked again automatically, then you appear on the results page.
Thank you for computing for GenesisSlicer!
```

### Show on the site that you are computing (optional)

Add `--announce`. If the [GitHub CLI](https://cli.github.com) is installed and you are logged in, the runner posts a short public note to [issue #1](https://github.com/vasmehan/genesisslicer/issues/1) when a job starts and when it ends, under your own GitHub name. The strip at the bottom of the project site reads those notes and shows "you are computing" live. Without `--announce`, or without `gh`, nothing is sent anywhere.

```
python pool/run.py --name YOUR_GITHUB_NAME --count 3 --announce
```

Two computers never have to repeat each other's work: with the GitHub CLI logged in, the runner skips jobs whose results someone already sent and that wait for the check (it looks again with every `git pull`, about every 30 minutes). Running two copies on one computer does not help, because one already uses every core.

## What happens to your results

- A GitHub check runs every job in your pull request again (`pool/validate.py`). The settings must be unchanged, the file's hash must match, and every number must come out the same within a small tolerance.
- Results that reproduce are published by themselves. Then your results appear on the [results page](https://genesisslicer.com/results/#pool), with your name in the list of contributors.
- Two people running the same job is fine: it is an extra check.

## If something goes wrong

- **"Could not find a version that satisfies the requirement triangle"**: you used the main `requirements.txt` with an older copy of the code. Download the code again and use `pool/requirements.txt`. The pool doesn't need `triangle`: the meshes of the test parts come ready-made in `genesis/meshes/`, so every computer uses exactly the same mesh.
- **"A few packages are missing"**: run the install line from step 2 in the same folder, with the same `python` you use to run the pool.
- Anything else: open an issue and paste what the terminal shows.

## The batches

`jobs.json` lists every batch and the order they open in. When one batch has no open jobs left, the runner moves on to the next by itself.

| Batch | Jobs | What it asks |
|---|---:|---|
| sweep1 | 25 | Does the gain hold from 10% to 40% infill? (finished) |
| **sweep2** (now) | 315 | Does it hold when the load turns −30° to +30°? 5 parts × 9 densities × 7 load directions, finer mesh |
| sweep3 | 405 | Does it hold with 1, 3 or 4 perimeter walls instead of 2? 3 wall counts × 3 load directions × 9 densities × 5 parts |
| sweep4 | 135 | Do the numbers settle on finer and finer meshes? 3 more mesh sizes × 9 densities × 5 parts (the beam failed the round 1 mesh test) |

That is 855 open jobs. Most take 1 to 20 seconds. More batches follow as results come in.

## Always something to do: checks

When every job of the batch is taken, the runner switches by itself to **checks**: it runs jobs that other people finished and compares the numbers. You can also ask for checks directly:

```
python pool/run.py --name YOUR_GITHUB_NAME --verify --count 5
```

Checks go to `pool/checks/` and count on the leaderboard too. A result that two different computers got is one we can trust.

## Bring your own AI

If you have your own Claude or other AI account, you can let your AI agent work on this code on your own computer, for example to try a new infill idea as a new kind of job. Send the code and its results as a pull request, and say how many tokens it used. It is checked the same way, and the tokens are credited to you in the compute log.

**Never share an API key**, not in a pull request, an issue, or anywhere on the site. Your key stays on your computer; only code and results come to the project. Nobody from the project will ever ask for your key.

## Files

| File | What it does |
|---|---|
| `jobs.json` | The jobs in the current batch |
| `run.py` | Runs open jobs on your computer, or checks with `--verify` |
| `validate.py` | Runs a result again and checks it matches |
| `collect.py` | Gathers all results for the results page |
| `results/` | One file per finished job |

Simulation only. Nothing in the pool is a measured strength.

## If your folder stops updating

Runners from before December 13 can get stuck when `git pull` says "untracked working tree files would be overwritten" and ends with "Aborting": results you computed are already in the project, sent from another folder or computer. Newer runners handle this by themselves. To fix an older folder once, stop the runner and run this in the project folder (it moves your copies of those files to `pool/aside/`; nothing is lost):

```
git fetch origin main
mkdir -p pool/aside
for f in $(git diff --name-only HEAD FETCH_HEAD -- pool/results pool/checks); do [ -f "$f" ] && mv "$f" pool/aside/; done
git merge --ff-only FETCH_HEAD
```

On Windows PowerShell:

```
git fetch origin main
New-Item -ItemType Directory -Force pool/aside | Out-Null
git diff --name-only HEAD FETCH_HEAD -- pool/results pool/checks | ForEach-Object { if (Test-Path $_) { Move-Item $_ pool/aside/ } }
git merge --ff-only FETCH_HEAD
```

Then start the runner again as usual.

