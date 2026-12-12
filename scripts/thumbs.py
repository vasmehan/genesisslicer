"""Draw a small picture for every accepted pool result: the grid infill and the stress-line
infill of the same part side by side, each line colored by how hard that spot is loaded.

Runs in GitHub Actions after results are merged, with the project's own code, so every
picture comes from the same calculation that was checked. Pictures go to results/thumbs/.

  python scripts/thumbs.py              draw up to 200 missing pictures, newest results first
  python scripts/thumbs.py --limit 20
  python scripts/thumbs.py --job sweep2-hook-20-t0     draw one (to look at it)
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import argparse, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pool"))
OUT = ROOT / "results" / "thumbs"
# plasma-like ramp, low stress to high; reads well on the dark cards of the results page
RAMP = ["#3b2a98", "#6a1fa8", "#9c2a9a", "#c8417f", "#e8655e", "#f8913f", "#fbc12e", "#f4f12f"]


def _paths(lines, field, vmax, dy):
    import numpy as np
    from shapely.geometry import LineString
    bins = {i: [] for i in range(len(RAMP))}
    for l in lines:
        n = max(2, int(l.length / 1.5) + 1)
        pts = np.array([l.interpolate(s).coords[0] for s in np.linspace(0, l.length, n)])
        mid = (pts[:-1] + pts[1:]) / 2
        v = np.nan_to_num(field.vm(mid)) / vmax if vmax else np.zeros(len(mid))
        b = np.clip((np.clip(v, 0, 1) ** 0.6 * len(RAMP)).astype(int), 0, len(RAMP) - 1)
        i = 0
        while i < len(b):                       # merge neighbouring pieces of the same color
            j = i
            while j + 1 < len(b) and b[j + 1] == b[i]:
                j += 1
            seg = LineString(pts[i:j + 2]).simplify(0.12).coords
            bins[int(b[i])].append("M" + "L".join(f"{x:.1f} {dy - y:.1f}" for x, y in seg))
            i = j + 1
    return "".join(f'<path stroke="{RAMP[k]}" d="{"".join(d)}"/>' for k, d in bins.items() if d)


def _outline(profile, dx, dy):
    polys = getattr(profile, "geoms", [profile])
    d = []
    for p in polys:
        for ring in [p.exterior, *p.interiors]:
            d.append("M" + "L".join(f"{x + dx:.1f} {dy - y:.1f}" for x, y in ring.coords) + "Z")
    return f'<path d="{"".join(d)}" fill="rgba(255,255,255,.05)" stroke="#94a3b8" stroke-width=".5" fill-rule="evenodd"/>'


def render(job):
    from genesis.parts import all_parts
    from scripts.run_all import analyze
    from shapely import affinity
    part = {p.key: p for p in all_parts()}[job["part"]]
    a = analyze(part, job["max_triangle_area_mm2"], job["grid_spacing_mm"], job.get("load_angle_deg", 0),
                job.get("walls", 2), job.get("refine", 0), job.get("engine", 1), job.get("shift", 0.0))
    minx, miny, maxx, maxy = part.profile.bounds
    w, h = maxx - minx, maxy - miny
    gap, pad = max(w * 0.08, 3), 2
    vmax = a["sim"]["p99_vm"]
    shift = lambda ls, dx: [affinity.translate(l, dx - minx, 0) for l in ls]
    dy = maxy
    left = _paths(shift(a["grid"], 0), _Shifted(a["field"], -(0 - minx)), vmax, dy)
    right = _paths(shift(a["lines"], w + gap), _Shifted(a["field"], -(w + gap - minx)), vmax, dy)
    vb = f"{-pad:.1f} {-pad:.1f} {2 * w + gap + 2 * pad:.1f} {h + 2 * pad:.1f}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">'
            f'{_outline(part.profile, -minx, dy)}{_outline(part.profile, w + gap - minx, dy)}'
            f'<g fill="none" stroke-width=".55" stroke-linecap="round" stroke-linejoin="round">{left}{right}</g></svg>')


class _Shifted:
    """The stress field, read at points that were moved sideways for drawing."""
    def __init__(self, field, dx):
        self.field, self.dx = field, dx

    def vm(self, xy):
        import numpy as np
        xy = np.atleast_2d(xy).copy()
        xy[:, 0] += self.dx
        return self.field.vm(xy)


def _one(job):
    try:
        svg = render(job)
    except Exception as e:                      # one picture never stops the others
        return job["id"], None, str(e)
    (OUT / f"{job['id']}.svg").write_text(svg)
    return job["id"], len(svg), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--job")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    args = ap.parse_args()
    from pooljob import all_jobs
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = all_jobs()
    if args.job:
        todo = [jobs[args.job]]
    else:
        recs = []
        for f in (ROOT / "pool" / "results").glob("*.json"):
            r = json.loads(f.read_text())
            j = jobs.get(r["job"]["id"])
            if j and j.get("ram_gb", 0) <= 1 and not (OUT / f"{j['id']}.svg").exists():
                recs.append((r.get("finished_utc") or "", j))
        recs.sort(key=lambda x: x[0], reverse=True)
        todo = [j for _, j in recs[:args.limit]]
    if not todo:
        print("Every result already has its picture.")
        return
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(args.workers) as ex:
        for jid, size, err in ex.map(_one, todo):
            print(f"{jid}: " + (f"{size / 1000:.0f} kB" if size else f"failed ({err})"))


if __name__ == "__main__":
    main()
