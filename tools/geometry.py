"""Axis-aligned plan geometry helpers shared by the master plan tools.

Rectangles are (x0, y0, x1, y1) tuples in metres with x0 < x1 and y0 < y1.
"""

from __future__ import annotations

from dataclasses import dataclass, field

EPS = 1e-6


def area(rect):
    x0, y0, x1, y1 = rect
    return (x1 - x0) * (y1 - y0)


def mirror_x(rect, axis_x):
    """Mirror a rectangle about the vertical line x = axis_x."""
    x0, y0, x1, y1 = rect
    return (2 * axis_x - x1, y0, 2 * axis_x - x0, y1)


def offset(rect, dx, dy):
    x0, y0, x1, y1 = rect
    return (x0 + dx, y0 + dy, x1 + dx, y1 + dy)


def grow(rect, d):
    x0, y0, x1, y1 = rect
    return (x0 - d, y0 - d, x1 + d, y1 + d)


def overlaps(a, b):
    return a[0] < b[2] - EPS and b[0] < a[2] - EPS and a[1] < b[3] - EPS and b[1] < a[3] - EPS


def rects_from_polyline(points, width):
    """Turn an orthogonal polyline into rectangles of the given width."""
    half = width / 2
    out = []
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        if abs(ya - yb) < EPS:
            out.append((min(xa, xb) - half, ya - half, max(xa, xb) + half, ya + half))
        elif abs(xa - xb) < EPS:
            out.append((xa - half, min(ya, yb) - half, xa + half, max(ya, yb) + half))
        else:
            raise ValueError(f"polyline segment is not orthogonal: {(xa, ya)} -> {(xb, yb)}")
    return out


@dataclass
class Edge:
    """A wall line between two plan regions.

    axis "x" means the edge runs along x (a horizontal line at y = c);
    axis "y" means it runs along y (a vertical line at x = c).
    side_lo / side_hi are the room ids on the low / high coordinate side.
    """

    axis: str
    c: float
    a: float
    b: float
    side_lo: str | None = None
    side_hi: str | None = None
    openings: list = field(default_factory=list)

    @property
    def length(self):
        return self.b - self.a


def classify_edges(rooms):
    """Split all room boundaries into maximal segments with the rooms on each side.

    rooms: mapping of id -> rect. Returns a list of Edge objects where each
    segment has a constant pair of neighbouring rooms (either may be None).
    """
    lines = {}
    for rid, (x0, y0, x1, y1) in rooms.items():
        # Horizontal edges: the room is above (hi side) its bottom edge.
        lines.setdefault(("x", round(y0, 4)), []).append((x0, x1, rid, "hi"))
        lines.setdefault(("x", round(y1, 4)), []).append((x0, x1, rid, "lo"))
        lines.setdefault(("y", round(x0, 4)), []).append((y0, y1, rid, "hi"))
        lines.setdefault(("y", round(x1, 4)), []).append((y0, y1, rid, "lo"))

    edges = []
    for (axis, c), spans in lines.items():
        cuts = sorted({round(v, 4) for s in spans for v in (s[0], s[1])})
        current = None
        for a, b in zip(cuts, cuts[1:]):
            mid = (a + b) / 2
            lo = hi = None
            for s0, s1, rid, side in spans:
                if s0 - EPS <= mid <= s1 + EPS:
                    if side == "lo":
                        lo = rid
                    else:
                        hi = rid
            if lo is None and hi is None:
                current = None
                continue
            if current and current.side_lo == lo and current.side_hi == hi and abs(current.b - a) < EPS:
                current.b = b
            else:
                current = Edge(axis, c, a, b, lo, hi)
                edges.append(current)
    return edges
