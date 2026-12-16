"""Export the stress-line infill as coordinates (CSV) and a drawing (SVG): the lines only.

The stress lines in results/*_lines.png are drawn from data that is never saved. This script runs
the same analysis again (scripts/run_all.analyze, with the settings of the saved result), checks
that it gives the same numbers as the saved result, and writes the lines to results/vectors/.
No part outline, no grid, nothing else. An existing output file is left alone unless --force.

Usage:
  python scripts/export_vectors.py                      # the five parts of results/results.json
  python scripts/export_vectors.py --part hook          # one of them
  python scripts/export_vectors.py --job explore30-beam-15-tm80-w3-s500-m30   # a pool result
  python scripts/export_vectors.py --job pool/results/<id>.json
  python scripts/export_vectors.py --all-jobs --workers 12   # every pool/results/*.json, in parallel;
                                                             # a job whose two files exist is skipped

With --all-jobs, memory is managed as in the compute pool (pool/memory.py): big-memory jobs (the job's
"ram_gb") each run in a process of their own and start only while they fit in the free memory, and a job
that runs out of memory is tried once more on its own before it counts as failed.

Files (<name> is the part key or the pool job id):
  <name>_lines.csv   line, family, vertex, x_mm, y_mm   (one row per vertex)
  <name>_lines.svg   the same lines, in millimetres
Coordinates are millimetres in the part's own frame (x right, y up), as in genesis/parts.py.
Family 1 and 2 are the two principal stress directions the lines follow.
"""
import argparse, csv, json, os, pathlib, sys
# Same numbers on every computer (see pool/run.py): OpenBLAS's Haswell kernels everywhere.
os.environ.setdefault("OPENBLAS_CORETYPE", "Haswell")
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
# Saved simulations (genesis/fea.py): shared with the compute pool, same numbers, much less memory.
os.environ.setdefault("GENESIS_FEA_CACHE", str(pathlib.Path(__file__).resolve().parents[1] / "cache" / "fea"))
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np

OUT = ROOT / "results" / "vectors"
COLOR = {1: "#e0561b", 2: "#a3360f"}


def line_family(field, coords):
    """1 or 2: which principal direction a traced stress line follows (length-weighted)."""
    seg = np.diff(coords, axis=0)
    ln = np.hypot(seg[:, 0], seg[:, 1])
    keep = ln > 0
    if not keep.any():
        return 0
    mid = (coords[:-1] + coords[1:])[keep] / 2
    t = seg[keep] / ln[keep, None]
    a1 = np.nansum(np.abs((t * field.direction(mid, 1)).sum(1)) * ln[keep])
    return 1 if a1 >= 0.5 * ln[keep].sum() else 2


def write_csv(path, lines, fams):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["line", "family", "vertex", "x_mm", "y_mm"])
        for i, (ln, fam) in enumerate(zip(lines, fams)):
            for k, (x, y) in enumerate(np.asarray(ln.coords)):
                w.writerow([i, fam, k, f"{x:.4f}", f"{y:.4f}"])


def write_svg(path, lines, fams, name):
    allc = np.vstack([np.asarray(l.coords) for l in lines])
    minx, miny = allc.min(0)
    maxx, maxy = allc.max(0)
    w, h = maxx - minx, maxy - miny
    pad = 0.03 * max(w, h)
    W, H = w + 2 * pad, h + 2 * pad
    lw = max(W, H) / 900 * 1.4
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{900 * W / max(W, H):.0f}" height="{900 * H / max(W, H):.0f}" '
           f'viewBox="0 0 {W:.3f} {H:.3f}">',
           f"<title>{name}: stress-line infill</title>",
           f'<g transform="translate({pad - minx:.3f} {pad + maxy:.3f}) scale(1 -1)" fill="none" '
           f'stroke-width="{lw:.3f}" stroke-linecap="round" stroke-linejoin="round">']
    for l, fam in zip(lines, fams):
        pts = " ".join(f"{x:.3f},{y:.3f}" for x, y in np.asarray(l.coords))
        out.append(f'<polyline points="{pts}" stroke="{COLOR.get(fam, COLOR[1])}"/>')
    out += ["</g>", "</svg>", ""]
    path.write_text("\n".join(out), encoding="utf-8")


def export(name, part, args_analyze, saved, force):
    from scripts.run_all import analyze
    a = analyze(part, *args_analyze)
    got = {"stress_length_mm": round(a["Ls"], 1), "stress_line_spacing_mm": round(a["d"], 2),
           "stress_alignment_pct": round(a["stress_alignment"] * 100, 1), "stress_lines": len(a["lines"])}
    tol = {"stress_length_mm": 1.5, "stress_line_spacing_mm": 0.05, "stress_alignment_pct": 0.15, "stress_lines": 0}
    diff = [f"{k} {saved[k]} -> {got[k]}" for k in got if saved.get(k) is not None and abs(got[k] - saved[k]) > tol[k]]

    lines = a["lines"]
    fams = [line_family(a["field"], np.asarray(l.coords)) for l in lines]
    written = []
    for path, fn in ((OUT / f"{name}_lines.csv", lambda p: write_csv(p, lines, fams)),
                     (OUT / f"{name}_lines.svg", lambda p: write_svg(p, lines, fams, name))):
        if path.exists() and not force:
            print(f"  {path.name} already there, left alone (use --force)")
            continue
        fn(path)
        written.append(path)
    flag = "same as saved" if not diff else "differs from saved: " + ", ".join(diff)
    print(f"{name:40s} {len(lines):3d} lines, {a['Ls']:7.1f} mm  [{flag}]")
    return written, not diff


def _pool_args(path):
    d = json.loads(pathlib.Path(path).read_text())
    job = d["job"]
    a = (job["max_triangle_area_mm2"], job["grid_spacing_mm"], job.get("load_angle_deg", 0), job.get("walls", 2),
         job.get("refine", 0), job.get("engine", 1), job.get("shift", 0.0))
    return job, a, d["metrics"]


def _one_job(task):
    path, force = task
    import contextlib, io
    try:
        from genesis.parts import all_parts
        job, a, metrics = _pool_args(path)
        part = {p.key: p for p in all_parts()}[job["part"]]
        with contextlib.redirect_stdout(io.StringIO()):
            w, same = export(job["id"], part, a, metrics, force)
        return job["id"], len(w), same, None
    except MemoryError:                         # not the job's fault: pool/memory.py tries it again on its own
        raise
    except Exception as e:                      # one bad job must not stop the rest
        return pathlib.Path(path).stem, 0, False, repr(e)


def all_jobs(workers, force, pattern="*.json"):
    import time
    sys.path.insert(0, str(ROOT / "pool"))
    from memory import run_tasks
    paths = sorted(str(p) for p in (ROOT / "pool" / "results").glob(pattern))
    todo = [p for p in paths if force or not all((OUT / f"{pathlib.Path(p).stem}_lines.{e}").exists() for e in ("csv", "svg"))]
    est = {}
    for p in todo:                              # memory each job needs, from its job settings
        try:
            est[p] = float(json.loads(pathlib.Path(p).read_text())["job"].get("ram_gb", 0) or 0)
        except (OSError, ValueError, KeyError, TypeError):
            est[p] = 0.0
    big = sum(1 for v in est.values() if v > 1)
    print(f"{len(paths)} pool results, {len(paths) - len(todo)} already exported, {len(todo)} to do "
          f"({big} big-memory), {workers} workers")
    log = OUT / "_export_log.csv"
    new = not log.exists()
    t0, count = time.time(), {"done": 0, "differ": 0, "failed": 0}
    with open(log, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["job", "files_written", "same_as_saved", "error"])

        def on_done(task, res, err):
            jid, n, same, e = res if err is None else (pathlib.Path(task[0]).stem, 0, False, repr(err))
            count["done"] += 1; count["differ"] += (not same and not e); count["failed"] += bool(e)
            w.writerow([jid, n, int(same), e or ""])
            d = count["done"]
            if d % 200 == 0 or d == len(todo):
                f.flush()
                el = time.time() - t0
                print(f"{d}/{len(todo)}  {el / 60:.0f} min, about {el / d * (len(todo) - d) / 60:.0f} min left, "
                      f"{count['differ']} differ from saved, {count['failed']} failed", flush=True)

        run_tasks([(p, force) for p in todo], _one_job, workers, est_gb=lambda t: est[t[0]], on_done=on_done, recycle=20)
    print(f"done; log in {log.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--part", action="append", help="part key from results/results.json (default: all)")
    ap.add_argument("--job", action="append", help="pool job id or path to a pool/results/*.json file")
    ap.add_argument("--all-jobs", action="store_true", help="every pool/results/*.json, in parallel")
    ap.add_argument("--pattern", default="*.json", help="with --all-jobs: only pool results matching this glob")
    ap.add_argument("--workers", type=int, default=max(1, (__import__("os").cpu_count() or 2) - 2))
    ap.add_argument("--force", action="store_true", help="overwrite files this script wrote before")
    args = ap.parse_args()
    if args.all_jobs:
        OUT.mkdir(parents=True, exist_ok=True)
        return all_jobs(args.workers, args.force, args.pattern)
    from genesis.parts import all_parts
    parts = {p.key: p for p in all_parts()}
    OUT.mkdir(parents=True, exist_ok=True)
    written, all_same = [], True

    if args.job:
        for j in args.job:
            p = pathlib.Path(j)
            if not p.exists():
                p = ROOT / "pool" / "results" / f"{j}.json"
            d = json.loads(p.read_text())
            job = d["job"]
            a = (job["max_triangle_area_mm2"], job["grid_spacing_mm"], job.get("load_angle_deg", 0), job.get("walls", 2),
                 job.get("refine", 0), job.get("engine", 1), job.get("shift", 0.0))
            w, same = export(job["id"], parts[job["part"]], a, d["metrics"], args.force)
            written += w; all_same &= same
    else:
        meta = json.loads((ROOT / "results" / "results.json").read_text())
        for row in meta["parts"]:
            if args.part and row["key"] not in args.part:
                continue
            a = (0.8, meta["infill"]["grid_spacing_mm"], 0, meta["infill"]["perimeters"], 0, 1, 0.0)
            w, same = export(row["key"], parts[row["key"]], a, row, args.force)
            written += w; all_same &= same

    print(f"\n{len(written)} file(s) written to {OUT.relative_to(ROOT)}")
    if not all_same:
        print("Note: some lines differ from the saved result. Engine 1 results can trace different, equally valid "
              "lines on another computer; engine 2 results reproduce exactly.")


if __name__ == "__main__":
    main()
