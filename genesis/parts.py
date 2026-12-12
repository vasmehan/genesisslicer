"""Benchmark parts, defined as 2D profiles in the print plane (XY, mm) plus a print height (Z).

Each part also carries its in-plane load case: where it is held and where the force acts.
The load lies in the print plane, which is the case where infill direction matters most.
Dimensions are a first proposal and will be checked against the papers and standards they cite.
"""
from dataclasses import dataclass, field
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity


@dataclass
class Region:
    """A small region of the part: nodes inside it are held or loaded."""
    shape: object          # shapely geometry
    kind: str              # "fixed", "roller_y" (y held, x free) or "load"
    force: tuple = (0.0, 0.0)  # total force in N for kind == "load"


@dataclass
class Part:
    key: str
    name: str
    description: str
    profile: Polygon
    height: float          # print height along Z, mm
    regions: list = field(default_factory=list)
    load_note: str = ""

    @property
    def area(self):
        return self.profile.area

    @property
    def volume(self):
        return self.profile.area * self.height


def cantilever():
    L, H = 80.0, 20.0
    prof = box(0, 0, L, H)
    return Part(
        "cantilever", "Cantilever",
        "Held at the left end, pushed down at the free end. Follows the case in the principal stress line paper (dimensions to be matched).",
        prof, 6.0,
        [Region(box(-1, -1, 4, H + 1), "fixed"),
         Region(box(L - 4, H - 1.5, L + 1, H + 1), "load", (0.0, -100.0))],
        "100 N down at the free end")


def bending_beam():
    L, H = 80.0, 10.0
    span = 64.0
    x0 = (L - span) / 2
    prof = box(0, 0, L, H)
    return Part(
        "beam", "Three-point bending beam",
        "Sized after ISO 178 (80 x 10 x 4 mm), printed on edge so the bending load lies in the layer plane. Supports 64 mm apart, load in the middle.",
        prof, 4.0,
        [Region(Point(x0, 0).buffer(1.2), "fixed"),
         Region(Point(x0 + span, 0).buffer(1.2), "roller_y"),
         Region(box(L / 2 - 2, H - 1.2, L / 2 + 2, H + 1), "load", (0.0, -100.0))],
        "100 N down at mid-span")


def l_bracket():
    w = 15.0
    leg_v, leg_h = 60.0, 45.0
    prof = unary_union([box(0, 0, w, leg_v), box(0, 0, leg_h, w)])
    holes = [Point(w / 2, leg_v - 10).buffer(2.6, 32), Point(w / 2, leg_v - 30).buffer(2.6, 32)]
    for h in holes:
        prof = prof.difference(h)
    # add an inner fillet so the corner is not a perfect stress singularity
    fillet = box(w, w, w + 4, w + 4).difference(Point(w + 4, w + 4).buffer(4, 32))
    prof = unary_union([prof, fillet])
    return Part(
        "l_bracket", "L-bracket",
        "A wall bracket held by two screws in the vertical leg, with a load hanging from the end of the horizontal leg.",
        prof, 10.0,
        [Region(h.buffer(0.4).difference(h.buffer(-0.01)), "fixed") for h in holes]
        + [Region(box(leg_h - 3, -1, leg_h + 1, w + 1), "load", (0.0, -100.0))],
        "100 N down at the end of the horizontal leg, screws held")


def hook():
    # centreline: straight shank, then a half-circle bend, then a short tip
    t = 8.0
    r = 14.0
    shank = [(0, 60), (0, 0)]
    arc = [(r - r * np.cos(a), -r * np.sin(a)) for a in np.linspace(0, np.pi, 40)]
    tip = [(2 * r, 0), (2 * r, 10)]
    line = LineString(shank + arc[1:] + tip[1:])
    prof = line.buffer(t / 2, cap_style=2, join_style=1, resolution=24)
    return Part(
        "hook", "Hook",
        "A J-hook held at the top of its shank, with a load pulling down inside the bend.",
        prof, 8.0,
        [Region(box(-t, 54, t, 61), "fixed"),
         Region(Point(r, -r + t / 2).buffer(3.0).intersection(prof), "load", (0.0, -100.0))],
        "100 N down on the inside of the bend")


def tensile_1a():
    # ISO 527-2 type 1A, approximate: 170 long, 20 wide grips, 10 wide narrow part of 80 mm, radius 24
    L, W, w, l1, R = 170.0, 20.0, 10.0, 80.0, 24.0
    dx = float(np.sqrt(R ** 2 - (R - (W - w) / 2) ** 2))  # length of each transition
    xs = np.linspace(0, L / 2, 600)

    def half_width(x):
        if x <= l1 / 2:
            return w / 2
        if x <= l1 / 2 + dx:
            d = x - l1 / 2
            return w / 2 + R - np.sqrt(R ** 2 - d ** 2)
        return W / 2

    top = [(x, half_width(x)) for x in xs]
    right = top + [(x, -y) for x, y in reversed(top)]
    left = [(-x, -y) for x, y in right]
    pts = right + left
    prof = Polygon(pts).buffer(0)
    prof = affinity.translate(prof, L / 2, W / 2)
    return Part(
        "tensile", "Tensile specimen (ISO 527 type 1A)",
        "Only for calibrating the material in the physical model. Pulled apart along its length.",
        prof, 4.0,
        [Region(box(-1, -1, 25, W + 1), "fixed"),
         Region(box(L - 25, -1, L + 1, W + 1), "load", (500.0, 0.0))],
        "500 N tension, one grip held")


ALL = [cantilever, bending_beam, l_bracket, hook, tensile_1a]


def all_parts():
    return [f() for f in ALL]
