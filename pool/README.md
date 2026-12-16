# GenesisSlicer simulation pool

The simulation jobs of GenesisSlicer run on the project's own computer (a Ryzen 9 machine). This folder holds the job list, the runner that computes them, and the check that runs every result again on GitHub before it is published. The pool only takes results sent by the project's own GitHub account (`vasmehan`) from a branch of this repository; pull requests from anyone else are never checked or merged.

## Running it

1. Get the code with `git clone https://github.com/vasmehan/genesisslicer`. Any Python from 3.10 up works, including 3.14.
2. In that folder, install once:
   ```
   python -m pip install -r pool/requirements.txt
   ```
   On Windows, if `python` is not found, use `py` instead.
3. Log in to the [GitHub CLI](https://cli.github.com) once with `gh auth login`, as `vasmehan`.
4. Run on every processor core, send results 128 at a time, and keep going until Ctrl+C:
   ```
   python pool/run.py --name vasmehan --workers auto --forever --submit
   ```

With `--forever` the runner moves on to the next batch when one runs out, then to checks of finished results, and fetches new jobs by itself at start, whenever it runs out and every half hour. Results that finished are always saved, even when you stop it. `--workers 4` limits it to 4 jobs at a time to keep the computer free for other work. Results already computed can be sent with `python pool/submit.py`; `--batch 64` (or any number) makes smaller pull requests.

### Big-memory jobs

`--heavy` also takes big-memory jobs (meshes split up to 1.4 million triangles, about 3 to 10 GB each). Each one starts only when enough memory is free, and normal jobs fill the other cores. With `--forever` on a computer with 32 GB or more this happens by itself; `--no-heavy` turns it off. Every big job is still small enough for GitHub's check computers to run again.

Each big job runs in a process of its own that ends with the job, so its memory comes back at once. A job that runs out of memory is tried once more on its own, when no other big job runs; only if it runs out again is it left for a computer with more memory. `scripts/export_vectors.py --all-jobs` works the same way; both use `pool/memory.py`. A big job that runs in a process of its own also records how much memory it really took (`peak_ram_gb` in its result file, outside the part that is checked), so the estimates in the plan can be corrected.

### Saved simulations

The simulation (the stress field) depends only on the part, its load angle and the mesh, not on the infill, so many jobs share one. The runner and the vector export save each simulation once, compressed, in `cache/fea/` (not in git) and load it for every other job that needs it. The numbers are exactly the same either way; a big job then needs about a sixth of the memory (5.9 GB down to 0.9 GB in a test) and less time. Set `GENESIS_FEA_CACHE` to another folder, or to nothing to turn it off. The check on GitHub never uses it: it always solves from scratch. Delete the folder whenever you like; it is filled again as needed.

## What happens to the results

- Each send is its own pull request. A GitHub check (`.github/workflows/pool-check.yml`) runs every job in it again with the project's own code from main, never with code from the pull request (`pool/validate.py`). The settings must be unchanged, the file's hash must match, and every number must come out the same within a small tolerance.
- When a pull request only adds new result files, every result that reproduces is published by itself. If a few come out different, they are left out, the pull request is closed with a list of them, and their jobs stay open. Anything else (a changed or deleted file) stays open for a person to look at.
- The results then appear on the [results page](https://genesisslicer.com/results/#pool) and in the [gallery](https://genesisslicer.com/gallery/).

## Where new jobs come from

Nobody writes them by hand. [pool/plan.py](plan.py) holds the research plan for the simulation phase (7,807 jobs in all). When fewer than 1,500 jobs are left open, GitHub opens the next batch of the plan by itself, and a running runner fetches it within half an hour. After the fixed batches, "explore" batches of 1,000 jobs cover every combination of part, density (8 to 60%), load direction, wall count, layout and mesh on a coarse grid (about 120,000 jobs). When that grid is done, the simulation phase ends and the runner has nothing new to compute; the next step is real prints and breaking tests. The finer grid (about 7.6 million jobs) stays in the code but is not opened. A runner that is already running sees code changes only after a restart.

When every open job is taken, the runner switches by itself to **checks**: it runs finished jobs again and compares the numbers. Checks go to `pool/checks/`. They can also be asked for directly with `python pool/run.py --name vasmehan --verify --count 5`.

## Engine 2: the same numbers on every computer

On 12 December 2026 we found that about 1 in 5 results came out more than 0.5 points different on another computer, by up to 25 points. The stress lines are traced step by step and react to tiny rounding differences between computers (Windows and Linux, different maths libraries), so two computers could draw different, equally valid lines. Engine 2 rounds the stress field and the line points to fixed steps far below anything that matters physically, so every computer draws the same lines. The 855 results made before that are kept in [pool/unverified/](unverified/) and don't count; their jobs were opened again with engine 2. Batches sweep5, sweep6 and sweep7 also move the first stress line sideways, to measure how much the result depends on the layout.

On 16 December 2026 we found what engine 2's rounding could not cover: OpenBLAS, the maths library under numpy, picks its kernels by processor, and on processors with AVX-512 the stress field comes out different enough that some values round to the other side, mostly on the hook's curved edges. Every computer now uses OpenBLAS's Haswell kernels (`OPENBLAS_CORETYPE=Haswell`, set by the runner, the check and the scripts). Rerunning every saved result found 155 that still count and no longer reproduce. They were made and checked on 12 and 13 December, most likely on AVX-512 processors (the results don't record the processor). 154 of them are hook results. The batch redoblas runs each of them once more with the same settings and engine, and each result replaces the one it names. On those 155 the gain moves by between -21 and +14 points, but by +0.01 on average, so the averages hardly change.

## Engine 3: the same plastic at 8%

On 14 December 2026 we found that at 8% infill the stress lines often did not get the same plastic as the grid (within 2%): the lines are about 11 mm apart, so one line more or less changes their total length by more than that, and no spacing fits (the hook matched in 672 of 1,397 runs). Engine 3 ([genesis/infill.py](../genesis/infill.py), `matched_stress_lines_exact`) searches the spacing as before; when nothing comes within 2%, it takes the spacing with the least extra line and cuts the extra off the lines laid last, and it records the cut length as `trimmed_mm`. Engine 2 is unchanged, so every engine 2 result stays valid. When every other job of the plan is done, plan.py opens the batch redo8: all 8,640 jobs of the coarse grid at 8% again, with engine 3. Each names the explore result it `replaces`; once the new result is in, the old one stays in the files but no longer counts in the averages and statistics. After redo8 come redo10 and redo12 (8,645 jobs each), each opened when everything before it is done: every combination at 10% and 12% of the fixed and explore batches again with engine 3, where engine 2 missed about 1 run in 10 and 1 in 20. Their jobs list every earlier result with the same settings under `replaces`.

## If something goes wrong

- **"Could not find a version that satisfies the requirement triangle"**: the main `requirements.txt` was used with an older copy of the code. Use `pool/requirements.txt`. The pool doesn't need `triangle`: the meshes of the test parts come ready-made in `genesis/meshes/`, so every computer uses exactly the same mesh.
- **"A few packages are missing"**: run the install line from step 2 in the same folder, with the same `python` used to run the pool.
- **The folder stops updating** (runners from before December 13): `git pull` says "untracked working tree files would be overwritten" and ends with "Aborting", because results were already sent from another folder. Newer runners handle this by themselves. To fix an older folder once, stop the runner and run this in the project folder (it moves those copies to `pool/aside/`; nothing is lost):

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

## Files

| File | What it does |
|---|---|
| `jobs.json` | Every batch and its jobs, in the order they open |
| `plan.py` | Opens the next batch of the research plan when jobs run low |
| `run.py` | Runs open jobs on this computer, or checks with `--verify` |
| `submit.py` | Sends new results as a pull request |
| `validate.py` | Runs a result again and checks it matches |
| `automerge.py` | The GitHub check: reruns a pull request's results and publishes the ones that match |
| `collect.py` | Gathers all results for the results page and the gallery |
| `results/` | One file per finished job |

Simulation only. Nothing in the pool is a measured strength.
