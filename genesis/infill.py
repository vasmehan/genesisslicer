"""Infill path prototypes in 2D, for one layer.

- grid_infill: the usual baseline, straight lines at +45 and -45 degrees.
- stress_line_infill: two families of lines that follow the principal stress directions
  (the directions in which the part is pulled or pushed the most), traced as evenly spaced
  streamlines (after Jobard and Lefer, 1997).

Both are clipped to the infill region, which is the part outline minus the perimeters.
The comparison is made at equal total line length, which means equal infill mass.
"""
import numpy as np
import shapely
from shapely.geometry import LineString, MultiLineString
from matplotlib.tri import Triangulation, LinearTriInterpolator


class StressField:
    """Stress at any point, interpolated from the mesh nodes.

    stable=True (engine 2) rounds the stresses and directions to fixed steps far below anything
    that matters physically (0.0001 MPa, 1e-9). Different computers solve the same equations with
    rounding differences around 1e-12; the stress lines are traced step by step and react to such
    tiny differences, so without this two computers can draw quite different (equally valid) lines.
    With the rounding, they get the same numbers.
    """

    def __init__(self, sim, stable=False):
        self.stable = stable
        mesh = sim["mesh"]
        p, t = mesh.p.T, mesh.t.T
        self.tri = Triangulation(p[:, 0], p[:, 1], t)
        n = len(p)
        x, y = p[t, 0], p[t, 1]
        area = 0.5 * np.abs((x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0]))
        w = np.zeros(n)
        np.add.at(w, t.ravel(), np.repeat(area, 3))

        def nodal(v):
            acc = np.zeros(n)
            np.add.at(acc, t.ravel(), np.repeat(v * area, 3))
            return acc / w

        q = (lambda a: np.round(a, 4)) if stable else (lambda a: a)
        self.f = {k: LinearTriInterpolator(self.tri, q(nodal(sim[k]))) for k in ("sxx", "syy", "sxy", "vm")}

    def tensor(self, xy):
        xy = np.atleast_2d(xy)
        sxx = np.asarray(self.f["sxx"](xy[:, 0], xy[:, 1]).filled(np.nan))
        syy = np.asarray(self.f["syy"](xy[:, 0], xy[:, 1]).filled(np.nan))
        sxy = np.asarray(self.f["sxy"](xy[:, 0], xy[:, 1]).filled(np.nan))
        if self.stable:
            return np.round(sxx, 7), np.round(syy, 7), np.round(sxy, 7)
        return sxx, syy, sxy

    def direction(self, xy, family):
        sxx, syy, sxy = self.tensor(xy)
        th = 0.5 * np.arctan2(2 * sxy, sxx - syy)
        if family == 2:
            th = th + np.pi / 2
        d = np.stack([np.cos(th), np.sin(th)], -1)
        return np.round(d, 9) if self.stable else d

    def vm(self, xy):
        xy = np.atleast_2d(xy)
        v = np.asarray(self.f["vm"](xy[:, 0], xy[:, 1]).filled(np.nan))
        return np.round(v, 6) if self.stable else v


def infill_region(profile, perimeters=2, line_width=0.45):
    return profile.buffer(-perimeters * line_width, join_style=2)


def grid_infill(region, spacing):
    """Lines at +45 and -45 degrees, each family `spacing` apart."""
    minx, miny, maxx, maxy = region.bounds
    span = (maxx - minx) + (maxy - miny)
    lines = []
    for sgn in (1, -1):
        c0 = -span if sgn == 1 else miny + minx - 1
        cs = np.arange(-span * 2, span * 2, spacing * np.sqrt(2))
        for c in cs:
            # y = sgn * x + c
            x0, x1 = minx - 1, maxx + 1
            seg = LineString([(x0, sgn * x0 + c), (x1, sgn * x1 + c)])
            cut = seg.intersection(region)
            if not cut.is_empty:
                lines += [g for g in getattr(cut, "geoms", [cut]) if g.length > 0.5]
    return lines


class _Hash:
    def __init__(self, cell):
        self.cell = cell
        self.d = {}

    def add(self, pts, line_id):
        for i, (x, y) in enumerate(pts):
            self.d.setdefault((int(x // self.cell), int(y // self.cell)), []).append((x, y, line_id, i))

    def near(self, x, y, r, own=None, own_idx=None, skip=0):
        cx, cy = int(x // self.cell), int(y // self.cell)
        k = int(np.ceil(r / self.cell))
        r2 = r * r
        for i in range(cx - k, cx + k + 1):
            for j in range(cy - k, cy + k + 1):
                for (px, py, lid, idx) in self.d.get((i, j), ()):
                    if lid == own and own_idx is not None and abs(idx - own_idx) <= skip:
                        continue
                    if (px - x) ** 2 + (py - y) ** 2 < r2:
                        return True
        return False


def _trace(field, region_prep_xy, seed, family, d_test, h, hashes, line_id, max_len=2000.0):
    out = []
    for sgn in (1, -1):
        p = np.array(seed, float)
        prev = None
        pts = []
        L = 0.0
        while L < max_len:
            d = field.direction(p, family)[0]
            if not np.all(np.isfinite(d)):
                break
            if prev is None:
                d = d * sgn
            elif np.dot(d, prev) < 0:
                d = -d
            mid = p + 0.5 * h * d
            d2 = field.direction(mid, family)[0]
            if not np.all(np.isfinite(d2)):
                break
            if np.dot(d2, d) < 0:
                d2 = -d2
            q = p + h * d2
            if field.stable:
                q = np.round(q, 6)
            if not region_prep_xy(q[0], q[1]):
                break
            if hashes.near(q[0], q[1], d_test):
                break
            # stop a line from running back onto itself; skip the points just behind,
            # which are always closer than d_test when the spacing is wide
            back = 6 if 6 * h >= d_test else int(np.ceil(d_test / h)) + 2
            if len(pts) > back + 2:
                arr = np.array(pts[:-back])
                if np.min(np.sum((arr - q) ** 2, 1)) < d_test ** 2:
                    break
            pts.append(q.copy())
            prev = d2
            p = q
            L += h
        out.append(pts)
    back, fwd = out[1], out[0]
    line = list(reversed(back)) + [np.array(seed, float)] + fwd
    return np.array(line)


def stress_line_infill(field, region, d_sep, families=(1, 2), h=0.3, min_len=3.0, shift=0.0, by_family=False):
    """shift (0 to 1): move the first line sideways by that part of the spacing, for another, equally valid layout.
    by_family=True returns one list per family, each in the order the lines were laid."""
    prep_xy = lambda x, y: bool(shapely.contains_xy(region, x, y))
    lines = []
    for fam in families:
        hashes = _Hash(d_sep)
        fam_lines = []
        # first seed: the point of highest stress inside the region
        pts = np.array(region.representative_point().coords)
        grid = _sample_region(region, d_sep)
        if not len(grid):
            # the spacing is wider than the part is thick: no sample point falls inside,
            # so start from a point that is surely inside (this used to stop the job with an IndexError)
            grid = np.round(pts[:1], 6) if field.stable else pts[:1]
        vm = field.vm(grid)
        order = np.argsort(-np.nan_to_num(vm), kind="stable" if field.stable else None)
        first = grid[order[0]]
        if shift:
            d = field.direction(first, fam)[0]
            if np.all(np.isfinite(d)):
                first = first + np.array([-d[1], d[0]]) * d_sep * shift
                if field.stable:
                    first = np.round(first, 6)
        queue = [first]
        fallback = list(grid[order])
        lid = 0
        while queue or fallback:
            seed = queue.pop(0) if queue else fallback.pop(0)
            if not prep_xy(*seed) or hashes.near(seed[0], seed[1], d_sep * 0.98):
                continue
            ln = _trace(field, prep_xy, seed, fam, 0.5 * d_sep, h, hashes, lid)
            if len(ln) < 2 or _length(ln) < min_len:
                continue
            hashes.add(ln, lid)
            fam_lines.append(ln)
            lid += 1
            # new seeds beside this line, on both sides
            for i in range(0, len(ln), max(1, int(d_sep / h))):
                d = field.direction(ln[i], fam)[0]
                if not np.all(np.isfinite(d)):
                    continue
                nrm = np.array([-d[1], d[0]])
                queue.append(ln[i] + nrm * d_sep)
                queue.append(ln[i] - nrm * d_sep)
        lines.append([LineString(l) for l in fam_lines])
    return lines if by_family else [l for fam in lines for l in fam]


def _sample_region(region, step):
    minx, miny, maxx, maxy = region.bounds
    xs = np.arange(minx + step / 2, maxx, step / 2)
    ys = np.arange(miny + step / 2, maxy, step / 2)
    X, Y = np.meshgrid(xs, ys)
    P = np.stack([X.ravel(), Y.ravel()], 1)
    return P[shapely.contains_xy(region, P[:, 0], P[:, 1])]


def _length(arr):
    return float(np.sum(np.linalg.norm(np.diff(arr, axis=0), axis=1)))


def total_length(lines):
    return float(sum(l.length for l in lines))


def load_alignment(field, lines, step=0.5):
    """How much of the line length runs along the load, weighted by how hard that spot is loaded.

    For each short piece of line with direction t, |t.S.t| is the stress along the line and
    max(|s1|, |s2|) the largest stress there. 1.0 means every piece runs exactly along the
    main load; a grid that ignores the load scores lower. This is a geometric indicator only,
    not a strength prediction.
    """
    num = den = 0.0
    for l in lines:
        n = max(2, int(l.length / step))
        pts = np.array([l.interpolate(s).coords[0] for s in np.linspace(0, l.length, n)])
        seg = np.diff(pts, axis=0)
        ln = np.linalg.norm(seg, axis=1)
        ok = ln > 1e-9
        t = seg[ok] / ln[ok, None]
        mid = (pts[:-1] + pts[1:])[ok] / 2
        sxx, syy, sxy = field.tensor(mid)
        along = np.abs(t[:, 0] ** 2 * sxx + 2 * t[:, 0] * t[:, 1] * sxy + t[:, 1] ** 2 * syy)
        avg = (sxx + syy) / 2
        rad = np.sqrt(((sxx - syy) / 2) ** 2 + sxy ** 2)
        smax = np.maximum(np.abs(avg + rad), np.abs(avg - rad))
        good = np.isfinite(along) & np.isfinite(smax)
        num += float(np.sum(along[good] * ln[ok][good]))
        den += float(np.sum(smax[good] * ln[ok][good]))
    return num / den if den else float("nan")


def matched_stress_lines(field, region, target_length, d0, tol=0.02, iters=8, shift=0.0):
    """Find the line spacing that gives the same total length (mass) as the baseline.

    Total length falls roughly as 1/spacing, so each step rescales the spacing by
    length/target. Length can jump in steps (lines appear or vanish), so we keep the
    closest result seen and, if needed, scan finely around it. Callers should still
    report the remaining difference.
    """
    tried = {}

    def run(d):
        d = round(float(d), 3)
        if d not in tried:
            lines = stress_line_infill(field, region, d, min_len=max(3.0, 2.0 * d), shift=shift)
            tried[d] = (d, lines, total_length(lines))
        return tried[d]

    def err(r):
        return abs(r[2] - target_length) / target_length

    d = d0
    for _ in range(iters):
        r = run(d)
        if err(r) <= tol:
            return r
        ratio = r[2] / target_length if r[2] > 0 else 0.5
        d = min(max(d * ratio ** 0.8, d0 * 0.4), d0 * 2.5)
        if round(d, 3) in tried:
            break
    best = min(tried.values(), key=err)
    if err(best) > tol:
        for k in range(-6, 7):
            r = run(best[0] + k * 0.02)
            if err(r) <= tol:
                return r
        best = min(tried.values(), key=err)
    return best


# ---------------------------------------------------------------------------------------------
# Engine 3: exact same plastic.
#
# Engine 2 (matched_stress_lines above) only changes the spacing between the stress lines. At low
# densities the lines are so far apart (about 11 mm at 8%) that one line more or less changes the
# total length by more than the 2% allowed, so often no spacing matches. Engine 3 takes the
# closest spacing that gives at least as much line as the grid, then takes the extra length off
# the lines that were laid last (they fill the least loaded spots), so both infills use the same
# plastic. Engine 2 is left exactly as it was, so every engine 2 result stays valid.

def _cut(line, keep, stable):
    """The first `keep` mm of a line."""
    from shapely.ops import substring
    part = substring(line, 0.0, keep)
    if stable:
        part = LineString(np.round(np.asarray(part.coords), 6))
    return part


def trim_to_length(families, target_length, stable=False, min_piece=0.5):
    """Take the extra length off the last laid lines of each family, in proportion to each family's
    length, so the total comes to target_length. Returns (lines, trimmed_mm)."""
    lens = [sum(l.length for l in fam) for fam in families]
    total = sum(lens)
    extra = total - target_length
    if extra <= 0 or total <= 0:
        return [l for fam in families for l in fam], 0.0
    out = []
    for fam, flen in zip(families, lens):
        left = extra * flen / total
        keep = list(fam)
        while keep and left > 0:
            last = keep[-1]
            if last.length <= left + min_piece:
                left -= last.length
                keep.pop()
            else:
                keep[-1] = _cut(last, last.length - left, stable)
                left = 0.0
        out += keep
    return out, round(total - total_length(out), 1)


def matched_stress_lines_exact(field, region, target_length, d0, shift=0.0, tol=0.02, iters=8, scan=24, fine=8):
    """Engine 3: the same plastic as the grid, every time.

    The spacing search is the same as engine 2's. If a spacing comes within tol of the grid's
    length, the closest one is used; if it is a little longer than the grid, the extra is trimmed.
    If none comes within tol, the spacing with the least extra length (above the grid's) is used
    and the extra is trimmed off the lines laid last.
    Returns (spacing, lines, length, trimmed_mm)."""
    tried = {}

    def run(d):
        d = round(float(d), 3)
        if d not in tried:
            fams = stress_line_infill(field, region, d, min_len=max(3.0, 2.0 * d), shift=shift, by_family=True)
            tried[d] = (d, fams, sum(l.length for fam in fams for l in fam))
        return tried[d]

    def err(r):
        return abs(r[2] - target_length) / target_length

    def done(r):
        lines, trimmed = trim_to_length(r[1], target_length, stable=field.stable)
        return r[0], lines, total_length(lines), trimmed

    def closest():
        return min(tried.values(), key=lambda r: (err(r), -r[0]))

    d = d0
    for _ in range(iters):                # the same steps as engine 2
        r = run(d)
        if err(r) <= tol:
            break
        ratio = r[2] / target_length if r[2] > 0 else 0.5
        d = min(max(d * ratio ** 0.8, d0 * 0.4), d0 * 2.5)
        if round(d, 3) in tried:
            break
    if err(closest()) > tol:              # no spacing close enough: look for the least extra length
        over = [r for r in tried.values() if r[2] >= target_length]
        if not over:                      # nothing long enough yet: make the lines denser step by step
            d = min(tried)
            for _ in range(scan):
                d = round(d * 0.95, 3)
                if d < d0 * 0.2:
                    break
                if run(d)[2] >= target_length:
                    break
            over = [r for r in tried.values() if r[2] >= target_length]
        if not over:                      # cannot reach the grid's length at all; report the longest
            best = max(tried.values(), key=lambda r: r[2])
            return best[0], [l for fam in best[1] for l in fam], best[2], 0.0
        lo = min(over, key=lambda r: (r[2], -r[0]))[0]
        under = [r[0] for r in tried.values() if r[2] < target_length and r[0] > lo]
        hi = min(under) if under else lo * 1.15
        for k in range(1, fine + 1):      # between the nearest spacings, for a closer or shorter one
            run(lo + (hi - lo) * k / (fine + 1))
        if err(closest()) > tol:
            return done(min((r for r in tried.values() if r[2] >= target_length), key=lambda r: (r[2], -r[0])))
    return done(closest())
