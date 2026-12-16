"""Draw a small picture for every accepted pool result: the grid infill and the stress-line
infill of the same part side by side, each line colored by how hard that spot is loaded.

Runs in GitHub Actions after results are merged, with the project's own code, so every
picture comes from the same calculation that was checked. Pictures go to results/thumbs/.

  python scripts/thumbs.py              draw up to 200 missing or outdated pictures, newest results first
  python scripts/thumbs.py --limit 20
  python scripts/thumbs.py --job sweep2-hook-20-t0     draw one (to look at it)
"""
import zlib
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
# Same numbers on every computer: OpenBLAS (under numpy) picks its maths kernel by processor, and the
# AVX-512 kernels add up in a different order, which moves the stress lines on curved edges (hook).
# Haswell kernels run on every processor with AVX2 and give what ryzen9 (Zen 2) gives anyway.
os.environ.setdefault("OPENBLAS_CORETYPE", "Haswell")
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


VERSION = 2       # bump to redraw every picture after a change to how they are drawn
CARD = 2.3        # width / height of the picture box on the results page


def render(job):
    """Grid and stress lines of the same part, laid out to fill a card: side by side for tall parts,
    one above the other for long ones, and for very long ones (the tensile bar) only the middle,
    where it is pulled hardest."""
    import math
    from genesis.parts import all_parts
    from scripts.run_all import analyze
    from shapely import affinity
    part = {p.key: p for p in all_parts()}[job["part"]]
    a = analyze(part, job["max_triangle_area_mm2"], job["grid_spacing_mm"], job.get("load_angle_deg", 0),
                job.get("walls", 2), job.get("refine", 0), job.get("engine", 1), job.get("shift", 0.0))
    minx, miny, maxx, maxy = part.profile.bounds
    w, h = maxx - minx, maxy - miny
    gap = max(min(w, h) * 0.12, 3)
    fs = max(min(w, h) * 0.11, 3.2)              # label size, in mm like the drawing
    lab = fs * 1.4
    side = (2 * w + gap) / (h + lab)
    stack = w / (2 * (h + lab) + gap)
    stacked = abs(math.log(stack / CARD)) < abs(math.log(side / CARD))
    vmax = a["sim"]["p99_vm"]
    if stacked:
        offs = [(0, lab), (0, 2 * lab + h + gap)]
        tw, th = w, 2 * (h + lab) + gap
    else:
        offs = [(0, lab), (w + gap, lab)]
        tw, th = 2 * w + gap, h + lab
    x0, vw = 0.0, tw
    if stacked and tw / th > CARD * 1.35:          # very long: show the middle part
        vw = CARD * 1.35 * th
        x0 = (tw - vw) / 2
    body, outl, labels = [], [], []
    for (ox, oy), lines, name in zip(offs, (a["grid"], a["lines"]), ("grid", "stress lines")):
        moved = [affinity.translate(l, ox - minx, 0) for l in lines]
        top = oy + maxy                          # svg y = top - y
        body.append(_paths(moved, _Shifted(a["field"], minx - ox), vmax, top))
        outl.append(_outline(part.profile, ox - minx, top))
        labels.append(f'<text x="{max(ox, x0) + 0.5:.1f}" y="{oy - fs * 0.35:.1f}">{name}</text>')
    pad = 2
    vb = f"{x0 - pad:.1f} {-pad:.1f} {vw + 2 * pad:.1f} {th + 2 * pad:.1f}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" data-v="{VERSION}" viewBox="{vb}">'
            f'<g font-family="system-ui,sans-serif" font-size="{fs:.1f}" fill="#94a3b8">{"".join(labels)}</g>'
            f'{"".join(outl)}'
            f'<g fill="none" stroke-width=".55" stroke-linecap="round" stroke-linejoin="round">{"".join(body)}</g></svg>')


class _Shifted:
    """The stress field, read at points that were moved sideways for drawing."""
    def __init__(self, field, dx):
        self.field, self.dx = field, dx

    def vm(self, xy):
        import numpy as np
        xy = np.atleast_2d(xy).copy()
        xy[:, 0] += self.dx
        return self.field.vm(xy)


def _current(path):
    try:
        return f'data-v="{VERSION}"' in path.read_text()[:200]
    except OSError:
        return False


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
    ap.add_argument("--shard", default="0/1", help="K/N: draw only results whose id falls in share K of N, "
                    "so several computers can draw at once without doing the same pictures")
    args = ap.parse_args()
    from pooljob import all_jobs
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = all_jobs()
    if args.job:
        todo = [jobs[args.job]]
    else:
        k, n = (int(x) for x in args.shard.split("/"))
        recs = []
        for f in (ROOT / "pool" / "results").glob("*.json"):
            r = json.loads(f.read_text())
            j = jobs.get(r["job"]["id"])
            if j and j.get("ram_gb", 0) <= 1 and zlib.crc32(j["id"].encode()) % n == k and not _current(OUT / f"{j['id']}.svg"):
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
