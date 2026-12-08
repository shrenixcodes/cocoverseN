"""Elevations and sections projected from the 3D layout data.

Everything is projected onto a vertical plane (u along the plane, v = height)
and drawn nearest-first; each element's lines are clipped by the union of the
elements already drawn in front of it, which gives true hidden-line removal.
Geometry follows the SketchUp builder exactly (fascias, hollow roof shells,
two-tier roofs with an open clerestory lantern).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

from shapely.geometry import LineString, MultiLineString, Polygon
from shapely.ops import unary_union

from .common import LAYOUT, Pen, fmt_level, parapet_segments, rect_poly, rooms_of
from .plans import ENCLOSED, ROOM_NO, room_key

M = 1000.0
FASCIA = 0.25
TILE_BUILDUP = 0.2


class View:
    """Projection for a viewer standing on side `side` (N/S/E/W) looking at the building."""

    def __init__(self, side):
        self.side = side

    def u(self, x, y):
        return {"S": x, "N": -x, "E": y, "W": -y}[self.side] * M

    def depth(self, x, y):
        return {"S": y, "N": -y, "E": -x, "W": x}[self.side] * M

    def urange(self, rect):
        x0, y0, x1, y1 = rect
        us = [self.u(x, y) for x in (x0, x1) for y in (y0, y1)]
        return min(us), max(us)

    def drange(self, rect):
        x0, y0, x1, y1 = rect
        ds = [self.depth(x, y) for x in (x0, x1) for y in (y0, y1)]
        return min(ds), max(ds)

    @property
    def parallel_axis(self):
        """Wall axis that lies parallel to the picture plane."""
        return "x" if self.side in ("S", "N") else "y"


@dataclass
class Panel:
    depth: float
    poly: object
    lines: list = field(default_factory=list)      # (geometry, layer)
    hatches: list = field(default_factory=list)    # (polygon, pattern, scale, angle, layer)
    cut: bool = False


def box_lines(u0, v0, u1, v1):
    return [LineString([(u0, v0), (u1, v0), (u1, v1), (u0, v1), (u0, v0)])]


def rp(u0, v0, u1, v1):
    return rect_poly(u0, v0, u1, v1)


# ---------------------------------------------------------------------------------
# Roof geometry (matches sketchup/lib/primitives.rb)


def hip_top(rect, z_edge, pitch, x, y):
    x0, y0, x1, y1 = rect
    if not (x0 - 1e-9 <= x <= x1 + 1e-9 and y0 - 1e-9 <= y <= y1 + 1e-9):
        return None
    m = min(x - x0, x1 - x, y - y0, y1 - y)
    return z_edge + m * math.tan(math.radians(pitch))


def tiered_parts(r):
    x0, y0, x1, y1 = r["rect"]
    d = r["inset"]
    zf = r["z"] + FASCIA
    zi = zf + d * math.tan(math.radians(r["pitch"]))
    zc = zi + r["clerestory"]
    inner = (x0 + d, y0 + d, x1 - d, y1 - d)
    u = r["upper_overhang"]
    upper = (inner[0] - u, inner[1] - u, inner[2] + u, inner[3] + u)
    return zf, zi, zc, inner, upper


def roof_ridge(r):
    x0, y0, x1, y1 = r["rect"]
    if r["type"] == "hip":
        return r["z"] + FASCIA + min(x1 - x0, y1 - y0) / 2 * math.tan(math.radians(r["pitch"]))
    if r["type"] == "tiered":
        zf, zi, zc, inner, upper = tiered_parts(r)
        return zc + FASCIA + min(upper[2] - upper[0], upper[3] - upper[1]) / 2 * math.tan(
            math.radians(r["upper_pitch"]))
    return r["z"] + r.get("t", 0.3)


def hip_elev_poly(view, rect, z_base, z_edge, pitch):
    """Fascia band plus the sloped silhouette of a hip roof seen in `view`."""
    u0, u1 = view.urange(rect)
    d0, d1 = view.drange(rect)
    span_u, span_d = u1 - u0, d1 - d0
    rise = min(span_u, span_d) / 2 * math.tan(math.radians(pitch))
    ze = z_edge * M
    if span_u >= span_d:
        top = [(u1 - span_d / 2, ze + rise), (u0 + span_d / 2, ze + rise)]
    else:
        top = [((u0 + u1) / 2, ze + rise)]
    pts = [(u0, z_base * M), (u1, z_base * M), (u1, ze)] + top + [(u0, ze)]
    poly = Polygon(pts)
    lines = [LineString(pts + [pts[0]]), LineString([(u0, ze), (u1, ze)])]
    if len(top) == 2:
        lines.append(LineString(top))
    slope = Polygon([(u0, ze), (u1, ze)] + top)
    return poly, lines, slope, d0


def roof_panels(view, r):
    panels = []
    if r["type"] == "hip":
        poly, lines, slope, d0 = hip_elev_poly(view, r["rect"], r["z"], r["z"] + FASCIA, r["pitch"])
        panels.append(Panel(d0, poly, [(l, "A-ELEV") for l in lines],
                            [(slope, "AR-RROOF", 25.0, 0.0, "A-HATCH")]))
    elif r["type"] == "tiered":
        zf, zi, zc, inner, upper = tiered_parts(r)
        u0, u1 = view.urange(r["rect"])
        d0, _ = view.drange(r["rect"])
        d = r["inset"] * M
        pts = [(u0, r["z"] * M), (u1, r["z"] * M), (u1, zf * M), (u1 - d, zi * M), (u0 + d, zi * M), (u0, zf * M)]
        lower = Polygon(pts)
        slope = Polygon([(u0, zf * M), (u1, zf * M), (u1 - d, zi * M), (u0 + d, zi * M)])
        panels.append(Panel(d0, lower, [(LineString(pts + [pts[0]]), "A-ELEV"),
                                        (LineString([(u0, zf * M), (u1, zf * M)]), "A-ELEV")],
                            [(slope, "AR-RROOF", 25.0, 0.0, "A-HATCH")]))
        iu0, iu1 = view.urange(inner)
        band = rp(iu0, zi * M, iu1, zc * M)
        lines = box_lines(iu0, zi * M, iu1, zc * M)
        lines += [LineString([(iu0, zi * M + 60), (iu1, zi * M + 60)]), LineString([(iu0, zc * M - 60), (iu1, zc * M - 60)])]
        n = max(1, round((iu1 - iu0) / 3200))
        for k in range(1, n):
            uu = iu0 + (iu1 - iu0) * k / n
            lines.append(LineString([(uu, zi * M), (uu, zc * M)]))
        panels.append(Panel(d0 + d, band, [(g, "A-GLAZ") for g in lines]))
        poly, lines, slope, du = hip_elev_poly(view, upper, zc, zc + FASCIA, r["upper_pitch"])
        panels.append(Panel(du, poly, [(l, "A-ELEV") for l in lines], [(slope, "AR-RROOF", 25.0, 0.0, "A-HATCH")]))
    else:
        u0, u1 = view.urange(r["rect"])
        d0, _ = view.drange(r["rect"])
        z0, z1 = r["z"] * M, (r["z"] + r.get("t", 0.3)) * M
        panels.append(Panel(d0, rp(u0, z0, u1, z1), [(l, "A-ELEV") for l in box_lines(u0, z0, u1, z1)]))
    return panels


# ---------------------------------------------------------------------------------
# Building element panels


def opening_lines(u0, u1, v0, v1, kind):
    """Elevation symbol for a door or window filling the opening (u0..u1, v0..v1)."""
    f = 70.0
    out = []
    out += box_lines(u0, v0, u1, v1)
    if kind == "shutter":
        v = v0 + 150
        while v < v1 - 50:
            out.append(LineString([(u0, v), (u1, v)]))
            v += 150
        return out, "A-DOOR"
    if kind == "door":
        out += box_lines(u0 + f, v0, u1 - f, v1 - f)
        if u1 - u0 > 1300:
            out.append(LineString([((u0 + u1) / 2, v0), ((u0 + u1) / 2, v1 - f)]))
        return out, "A-DOOR"
    bottom = v0 + (f if kind == "window" else 0)
    out += box_lines(u0 + f, bottom, u1 - f, v1 - f)
    n = int(((u1 - u0) - 2 * f) // 1300)
    for i in range(n):
        x = u0 + f + ((u1 - u0) - 2 * f) * (i + 1) / (n + 1)
        out.append(LineString([(x, bottom), (x, v1 - f)]))
    if kind == "glazed_door" and v1 - v0 > 2800:
        out.append(LineString([(u0 + f, v0 + 2100), (u1 - f, v0 + 2100)]))
    if kind == "window":
        out += box_lines(u0 - 50, v0 - 50, u1 + 50, v0)
    return out, ("A-GLAZ" if kind != "door" else "A-DOOR")


def wall_panels(view, walls, select):
    """Merge coplanar wall faces into runs and return one panel per run."""
    runs = {}
    for w in walls:
        if not select(w):
            continue
        t = w["t"]
        grow = t / 2 if w["kind"] == "ext" else 0.0
        if w["axis"] == "x":
            pa, pb = (w["a"] - grow, w["c"]), (w["b"] + grow, w["c"])
        else:
            pa, pb = (w["c"], w["a"] - grow), (w["c"], w["b"] + grow)
        depth = view.depth(*pa) - t / 2 * M
        ua, ub = sorted((view.u(*pa), view.u(*pb)))
        key = (round(depth), round(w["z"] * M), round(w["h"] * M))
        runs.setdefault(key, []).append((ua, ub, w))
    panels = []
    for (depth, z0, h), spans in runs.items():
        spans.sort(key=lambda s: s[0])
        merged = []
        for ua, ub, w in spans:
            if merged and ua <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], ub)
                merged[-1][2].append(w)
            else:
                merged.append([ua, ub, [w]])
        for ua, ub, ws in merged:
            v0, v1 = z0, z0 + h
            poly = rp(ua, v0, ub, v1)
            lines = [(g, "A-ELEV") for g in box_lines(ua, v0, ub, v1)]
            for w in ws:
                for o in w["openings"]:
                    if o["kind"] == "pass":
                        continue
                    a, b = o["at"] - o["width"] / 2, o["at"] + o["width"] / 2
                    pa = (a, w["c"]) if w["axis"] == "x" else (w["c"], a)
                    pb = (b, w["c"]) if w["axis"] == "x" else (w["c"], b)
                    ou0, ou1 = sorted((view.u(*pa), view.u(*pb)))
                    geoms, layer = opening_lines(ou0, ou1, v0 + o["sill"] * M, v0 + o["head"] * M, o["kind"])
                    lines += [(g, layer) for g in geoms]
            panels.append(Panel(depth, poly, lines))
    return panels


def segment_panel(view, axis, c, a, b, z0, z1, thick, layer, grid=None):
    pa = (a, c) if axis == "x" else (c, a)
    pb = (b, c) if axis == "x" else (c, b)
    ua, ub = sorted((view.u(*pa), view.u(*pb)))
    depth = min(view.depth(*pa), view.depth(*pb)) - thick / 2 * M
    if ub - ua < 1:
        ua, ub = ua - thick / 2 * M, ub + thick / 2 * M
    v0, v1 = z0 * M, z1 * M
    lines = [(g, layer) for g in box_lines(ua, v0, ub, v1)]
    if grid:
        gu, gv = grid
        u = ua + gu
        while u < ub - 1:
            lines.append((LineString([(u, v0), (u, v1)]), "A-ELEV-DETL"))
            u += gu
        v = v0 + gv
        while v < v1 - 1:
            lines.append((LineString([(ua, v), (ub, v)]), "A-ELEV-DETL"))
            v += gv
    return Panel(depth, rp(ua, v0, ub, v1), lines)


def building_panels(view, b, walls_select, min_depth=-math.inf, skip_roofs=()):
    panels = wall_panels(view, b["walls"], walls_select)
    ph = b.get("plinth_h", 0.6)
    for r in b["plinths"]:
        u0, u1 = view.urange(r)
        d0, _ = view.drange(r)
        panels.append(Panel(d0, rp(u0, 0, u1, ph * M),
                            [(g, "A-ELEV") for g in box_lines(u0, 0, u1, ph * M)] +
                            [(LineString([(u0, ph * M - 80), (u1, ph * M - 80)]), "A-ELEV-DETL")]))
    for s in b["slabs"]:
        u0, u1 = view.urange(s["rect"])
        d0, _ = view.drange(s["rect"])
        v0, v1 = (s["z"] - s["t"]) * M, s["z"] * M
        panels.append(Panel(d0, rp(u0, v0, u1, v1), [(g, "A-ELEV") for g in box_lines(u0, v0, u1, v1)]))
    for c in b["columns"]:
        s = c["size"]
        u = view.u(c["x"], c["y"])
        d = view.depth(c["x"], c["y"]) - s / 2 * M
        z0, z1 = c["z"] * M, (c["z"] + c["h"]) * M
        hs = s / 2 * M
        lines = box_lines(u - hs, z0 + 300, u + hs, z1 - 250)
        lines += box_lines(u - hs - 80, z0, u + hs + 80, z0 + 300)
        lines += box_lines(u - hs - 100, z1 - 250, u + hs + 100, z1)
        poly = unary_union([rp(u - hs, z0, u + hs, z1), rp(u - hs - 80, z0, u + hs + 80, z0 + 300),
                            rp(u - hs - 100, z1 - 250, u + hs + 100, z1)])
        panels.append(Panel(d, poly, [(g, "A-ELEV") for g in lines]))
    for r in b["railings"]:
        p = segment_panel(view, r["axis"], r["c"], r["a"], r["b"], r["z"], r["z"] + r["h"], 0.08, "A-RAIL")
        u0, v0, u1, v1 = p.poly.bounds
        p.lines.append((LineString([(u0, v1 - 100), (u1, v1 - 100)]), "A-RAIL"))
        panels.append(p)
    for s in b["screens"]:
        panels.append(segment_panel(view, s["axis"], s["c"], s["a"], s["b"], s["z"], s["z"] + s["h"], 0.1,
                                    "A-ELEV", grid=(160, 320)))
    for p_ in b["parapets"]:
        for axis, c, a, bb in parapet_segments(p_):
            panels.append(segment_panel(view, axis, c, a, bb, p_["z"], p_["z"] + p_["h"], 0.25, "A-ELEV"))
    for bm in b["beams"]:
        u0, u1 = view.urange(bm["rect"])
        d0, _ = view.drange(bm["rect"])
        v0, v1 = bm["z"] * M, (bm["z"] + bm["h"]) * M
        panels.append(Panel(d0, rp(u0, v0, u1, v1), [(g, "A-ELEV") for g in box_lines(u0, v0, u1, v1)]))
    for i, r in enumerate(b["roofs"]):
        if i in skip_roofs:
            continue
        panels += roof_panels(view, r)
    for ch in chhatris_of(b):
        panels += chhatri_panels(view, ch)
    return [p for p in panels if p.depth > min_depth]


def chhatris_of(b):
    rects = b["plinths"] + [r["rect"] for r in b["roofs"]]
    out = []
    for ch in LAYOUT["landscape"]["chhatris"]:
        if ch["z"] <= 0.5:
            continue
        if any(r[0] <= ch["x"] <= r[2] and r[1] <= ch["y"] <= r[3] for r in rects):
            out.append(ch)
    return out


def chhatri_panels(view, ch):
    s = ch["size"] / 2
    z = (ch["z"] + ch.get("plinth", 0)) * M
    u = view.u(ch["x"], ch["y"])
    d = view.depth(ch["x"], ch["y"]) - s * M
    S = s * M
    lines = []
    polys = []
    for du in (-S + 250, S - 250):
        polys.append(rp(u + du - 150, z, u + du + 150, z + 2600))
        lines += box_lines(u + du - 150, z, u + du + 150, z + 2600)
    polys.append(rp(u - S - 300, z + 2600, u + S + 300, z + 2720))
    lines += box_lines(u - S - 300, z + 2600, u + S + 300, z + 2720)
    polys.append(rp(u - S, z + 2720, u + S, z + 3000))
    lines += box_lines(u - S, z + 2720, u + S, z + 3000)
    r = ch["size"] * 0.34 * M
    polys.append(rp(u - r, z + 3000, u + r, z + 3350))
    lines += box_lines(u - r, z + 3000, u + r, z + 3350)
    dome = [(u + r * 1.05 * math.cos(a), z + 3350 + r * 1.1 * math.sin(a)) for a in
            [math.pi * i / 24 for i in range(25)]]
    polys.append(Polygon(dome))
    lines.append(LineString(dome))
    top = z + 3350 + r * 1.1
    lines.append(LineString([(u, top), (u, top + 600)]))
    return [Panel(d, unary_union(polys), [(g, "A-ELEV") for g in lines])]


# ---------------------------------------------------------------------------------
# Hidden-line renderer


def render_panels(pen: Pen, panels, ox=0.0):
    occluder = Polygon()
    for p in sorted(panels, key=lambda p: (not p.cut, p.depth)):
        occ = occluder.buffer(-0.5) if not occluder.is_empty else occluder
        for poly, pattern, scale, angle, layer in p.hatches:
            vis = poly.difference(occluder) if not occluder.is_empty else poly
            if not vis.is_empty and vis.area > 100:
                pen.hatch(vis, layer, pattern, scale=pen.scale * scale / 100.0 if pattern != "SOLID" else 1.0,
                          angle=angle)
        for geom, layer in p.lines:
            vis = geom.difference(occ) if not occ.is_empty else geom
            pen.lines(vis, layer)
        occluder = unary_union([occluder, p.poly]) if not occluder.is_empty else p.poly
    return occluder


def level_marks(pen: Pen, levels, u_at, left=False):
    seen = []
    for z, label in sorted(levels):
        if any(abs(z - s) < 200 for s in seen):
            continue
        seen.append(z)
        pen.insert("ANNO-LEVEL", (u_at, z), scale=pen.scale * (-1 if left else 1), layer="A-ANNO-SYMB")
        x = u_at + (-1 if left else 1) * pen.paper(2.5)
        pen.text(f"{label} {fmt_level(z / M)}", (x, z + pen.paper(3.4)), 1.6, "A-ANNO-SYMB",
                 align="BOTTOM_RIGHT" if left else "BOTTOM_LEFT")


def ground(pen: Pen, u0, u1):
    pen.line((u0, 0), (u1, 0), "A-ELEV-GRND")
    pen.hatch(rp(u0, -pen.paper(2.0), u1, 0), "A-HATCH", "EARTH", scale=pen.scale * 0.08)


# ---------------------------------------------------------------------------------
# Elevations


def elevation(pen: Pen, bids, side):
    view = View(side)
    bs = [b for b in LAYOUT["buildings"] if b["id"] in bids]
    panels = []
    for b in bs:
        panels += building_panels(view, b, lambda w: w["kind"] == "ext" and w["face"] == side)
    occ = render_panels(pen, panels)
    u0, v0, u1, v1 = occ.bounds
    ground(pen, u0 - 800, u1 + 800)
    levels = [(0, "GL")]
    main = bs[0]
    for lvl, spec in main["levels"].items():
        levels.append((spec["z"] * M, "FFL" if lvl == "L0" else "FFL L1"))
    for r in main["roofs"]:
        levels.append((r["z"] * M, "EAVE"))
        if r["type"] != "flat":
            levels.append((roof_ridge(r) * M, "RIDGE"))
    for p_ in main["parapets"]:
        levels.append(((p_["z"] + p_["h"]) * M, "PARAPET"))
    level_marks(pen, levels, u1 + 1200)
    # Vertical dimension chain: ground, floor levels, typical sill and head, eave, ridge.
    sills = Counter()
    for b in bs[:1]:
        for w in b["walls"]:
            if w["kind"] == "ext" and w["face"] == side:
                for o in w["openings"]:
                    if o["kind"] == "window":
                        sills[(round((w["z"] + o["sill"]) * M), round((w["z"] + o["head"]) * M))] += 1
    vs = [0] + [z for z, _ in levels]
    if sills:
        s, h = sills.most_common(1)[0][0]
        vs += [s, h]
    pen.dim_chain(vs, u0 - 1000, horizontal=False)
    pen.dim_chain([u0, u1], -pen.paper(8), horizontal=True)
    notes(pen, bs, side, occ)
    return occ.bounds


def notes(pen: Pen, bs, side, occ):
    u0, v0, u1, v1 = occ.bounds
    items = []
    if any(r["type"] in ("hip", "tiered") for b in bs for r in b["roofs"]):
        items.append("HANDMADE CLAY TILES ON BATTENS, TIMBER RAFTERS, TEAK FASCIA")
    if any(r["type"] == "tiered" for b in bs for r in b["roofs"]):
        items.append("CLERESTORY: DOUBLE-GLAZED, TEAK MULLIONS @ 3200 MAX")
    items.append("LIME PLASTER ON 300 MASONRY, WARM IVORY")
    if any(b["plinths"] for b in bs):
        items.append("HONED SANDSTONE PLINTH, 600 HIGH")
    if any(b["columns"] for b in bs):
        items.append("SANDSTONE COLUMNS WITH BASE AND CAPITAL")
    if any(b["screens"] for b in bs):
        items.append("SANDSTONE JAALI SCREENS")
    if any(b["railings"] for b in bs):
        items.append("TOUGHENED GLASS BALUSTRADE, BRONZE HANDRAIL 1100 HIGH")
    items.append("BRONZE-FINISH ALUMINIUM WINDOWS AND GLAZED DOORS")
    y = v1 + pen.paper(14)
    x = u0
    for t in items:
        pen.text(t, (x, y), 1.8, "A-ANNO-TEXT", align="BOTTOM_LEFT")
        y += pen.paper(3.2)


# ---------------------------------------------------------------------------------
# Sections


def section(pen: Pen, bids, axis, c, look):
    """Section through the plane x = c (axis 'y') or y = c (axis 'x'), looking `look` (N/S/E/W)."""
    side = {"N": "S", "S": "N", "E": "W", "W": "E"}[look]
    view = View(side)
    cut_pt = (c, 0) if axis == "y" else (0, c)
    cut_depth = view.depth(*cut_pt)
    bs = [b for b in LAYOUT["buildings"] if b["id"] in bids]
    plane_axis = view.parallel_axis
    cut_panels = []
    beyond = []
    foot = []

    def along(s):
        """Plan point on the cut line at parameter s (y if axis 'y', x otherwise)."""
        return (c, s) if axis == "y" else (s, c)

    def hits(rect):
        x0, y0, x1, y1 = rect
        return (x0 <= c <= x1) if axis == "y" else (y0 <= c <= y1)

    def cut_rect(u0, v0, u1, v1, layer, pattern="ANSI31", scale=0.5):
        poly = rp(u0, v0, u1, v1)
        return Panel(cut_depth - 1, poly, [(g, layer) for g in box_lines(u0, v0, u1, v1)],
                     [(poly, pattern, scale * 100, 0.0, "A-WALL-HATCH")], cut=True)

    for b in bs:
        skip_roofs = set()
        for w in b["walls"]:
            if w["axis"] == plane_axis or not (w["a"] <= c <= w["b"]):
                continue
            t = w["t"]
            u = view.u(*((c, w["c"]) if axis == "y" else (w["c"], c)))
            u0, u1 = u - t / 2 * M, u + t / 2 * M
            z0, z1 = w["z"] * M, (w["z"] + w["h"]) * M
            layer = "A-WALL-EXT" if w["kind"] == "ext" else "A-WALL-INT"
            op = next((o for o in w["openings"] if o["at"] - o["width"] / 2 <= c <= o["at"] + o["width"] / 2), None)
            if op:
                if op["sill"] > 0.01:
                    cut_panels.append(cut_rect(u0, z0, u1, z0 + op["sill"] * M, layer))
                cut_panels.append(cut_rect(u0, z0 + op["head"] * M, u1, z1, layer))
                gl = "A-GLAZ" if op["kind"] in ("window", "glazed_door") else "A-DOOR"
                for du in (-20, 20):
                    cut_panels.append(Panel(cut_depth - 1, rp(u - 1, z0 + op["sill"] * M, u + 1, z0 + op["head"] * M),
                                            [(LineString([(u + du, z0 + op["sill"] * M), (u + du, z0 + op["head"] * M)]),
                                              gl)], cut=True))
            else:
                cut_panels.append(cut_rect(u0, z0, u1, z1, layer))
            if abs(w["z"] - b["levels"]["L0"]["z"]) < 0.01:
                foot.append((u, t))
        for s in b["slabs"]:
            if hits(s["rect"]):
                x0, y0, x1, y1 = s["rect"]
                a, bb = (y0, y1) if axis == "y" else (x0, x1)
                ua, ub = sorted((view.u(*along(a)), view.u(*along(bb))))
                cut_panels.append(cut_rect(ua, (s["z"] - s["t"]) * M, ub, s["z"] * M, "S-STRC", "SOLID"))
        ph = b.get("plinth_h", 0.6)
        for r in b["plinths"]:
            if hits(r):
                x0, y0, x1, y1 = r
                a, bb = (y0, y1) if axis == "y" else (x0, x1)
                ua, ub = sorted((view.u(*along(a)), view.u(*along(bb))))
                cut_panels.append(cut_rect(ua, 0, ub, ph * M, "S-STRC", "AR-CONC", 0.05))
        for i, r in enumerate(b["roofs"]):
            if hits(r["rect"]):
                skip_roofs.add(i)
                cut_panels += roof_cut(view, r, axis, c, cut_depth)
        for p_ in b["parapets"]:
            for seg_axis, sc, sa, sb in parapet_segments(p_):
                if seg_axis == plane_axis or not (sa <= c <= sb):
                    continue
                u = view.u(*along(sc))
                cut_panels.append(cut_rect(u - 125, p_["z"] * M, u + 125, (p_["z"] + p_["h"]) * M, "S-STRC"))
        for col in b["columns"]:
            off = (col["x"] if axis == "y" else col["y"]) - c
            if abs(off) <= col["size"] / 2:
                u = view.u(col["x"], col["y"])
                hs = col["size"] / 2 * M
                cut_panels.append(cut_rect(u - hs, col["z"] * M, u + hs, (col["z"] + col["h"]) * M, "S-COLS"))
                foot.append((u, col["size"]))
        for st in b["stairs"]:
            if hits(st["rect"]):
                cut_panels += stair_cut(view, st, axis, c, cut_depth)
        for l in b["lifts"]:
            if hits(l["rect"]):
                x0, y0, x1, y1 = l["rect"]
                a, bb = (y0, y1) if axis == "y" else (x0, x1)
                ua, ub = sorted((view.u(*along(a)), view.u(*along(bb))))
                poly = rp(ua, l["z0"] * M, ub, l["z1"] * M)
                cut_panels.append(Panel(cut_depth - 1, poly, [(g, "A-STAIR") for g in box_lines(*poly.bounds)] +
                                        [(LineString([(ua, l["z0"] * M), (ub, l["z1"] * M)]), "A-STAIR")], cut=True))
        cut_panels += furniture_cut(view, b, axis, c, cut_depth)
        beyond += building_panels(view, b, lambda w: w["axis"] == plane_axis, min_depth=cut_depth + 1,
                                  skip_roofs=skip_roofs)
    occ = render_panels(pen, cut_panels + beyond)
    u0, v0, u1, v1 = occ.bounds
    ground(pen, u0 - 800, u1 + 800)
    # Schematic foundations under every cut wall and column.
    for u, t in foot:
        T = t * M
        pen.rect(u - T / 2 - 75, -900, u + T / 2 + 75, 0, "S-STRC")
        pen.hatch(rp(u - T / 2 - 75, -900, u + T / 2 + 75, 0), "S-STRC-HATCH", "ANSI31", scale=pen.scale * 0.15)
        pen.rect(u - 600, -1200, u + 600, -900, "S-STRC")
        pen.hatch(rp(u - 600, -1200, u + 600, -900), "S-STRC-HATCH", "AR-CONC", scale=pen.scale * 0.005)
        pen.rect(u - 675, -1275, u + 675, -1200, "S-STRC")
    # Room names on every level crossed by the cut.
    for b in bs:
        for r in rooms_of(b["id"]):
            if not hits(r["rect"]) or r["name"] in ("Guest bath", "Guest entry"):
                continue
            x0, y0, x1, y1 = r["rect"]
            a, bb = (y0, y1) if axis == "y" else (x0, x1)
            ua, ub = sorted((view.u(*along(a)), view.u(*along(bb))))
            if ub - ua < pen.paper(12):
                continue
            z = b["levels"][r["level"]]["z"]
            name = r["name"].replace(" (addition)", "").upper()
            if r["fit"] == "guest_bed":
                name = f"GUEST ROOM {ROOM_NO.get(room_key(r), '')}"
            pen.text(name, ((ua + ub) / 2, z * M + 1500), 1.8, "A-ANNO-TEXT")
    levels = [(0, "GL")]
    vs = [0]
    for b in bs:
        for lvl, spec in b["levels"].items():
            levels.append((spec["z"] * M, "FFL" if lvl == "L0" else "FFL L1"))
            vs += [spec["z"] * M, (spec["z"] + spec["h"]) * M]
        for r in b["roofs"]:
            if hits(r["rect"]):
                levels.append((r["z"] * M, "EAVE / CLG"))
                vs.append(r["z"] * M)
                if r["type"] != "flat":
                    levels.append((roof_ridge(r) * M, "RIDGE"))
                    vs.append(roof_ridge(r) * M)
    level_marks(pen, levels, u1 + 1400)
    pen.dim_chain(vs, u1 + 700, horizontal=False)
    pen.text("FOUNDATIONS SCHEMATIC ONLY: STRIP FOOTINGS 1200 WIDE ON 75 PCC AT -1.200, SUBJECT TO SOIL "
             "INVESTIGATION AND STRUCTURAL DESIGN", (u0, -1500 - pen.paper(4)), 1.6, "A-ANNO-TEXT", align="TOP_LEFT")
    pen.text("ROOF: CLAY TILES ON BATTENS AND COUNTER-BATTENS, BREATHER MEMBRANE, 50 INSULATION, 150 TIMBER "
             "RAFTERS @ 600 C/C, TEAK BOARDED CEILING AT EAVE LEVEL", (u0, -1500 - pen.paper(7)), 1.6, "A-ANNO-TEXT",
             align="TOP_LEFT")
    return occ.bounds


def roof_cut(view, r, axis, c, cut_depth):
    """Cut profile of a roof along the section line."""
    x0, y0, x1, y1 = r["rect"]
    a, b = (y0, y1) if axis == "y" else (x0, x1)
    pt = (lambda s: (c, s)) if axis == "y" else (lambda s: (s, c))
    n = max(40, int((b - a) / 0.05))
    ss = [a + (b - a) * i / n for i in range(n + 1)]
    panels = []

    def band(samples, layer="S-STRC"):
        """samples: list of (s, top, bottom) -> polygon(s) where defined."""
        groups, cur = [], []
        for s, top, bot in samples:
            if top is None:
                if cur:
                    groups.append(cur)
                cur = []
            else:
                cur.append((view.u(*pt(s)), top * M, bot * M))
        if cur:
            groups.append(cur)
        for g in groups:
            if len(g) < 2:
                continue
            g.sort()
            poly = Polygon([(u, t) for u, t, _ in g] + [(u, bt) for u, _, bt in reversed(g)])
            if not poly.is_valid:
                poly = poly.buffer(0)
            lines = [(LineString([(u, t) for u, t, _ in g]), layer), (LineString([(u, bt) for u, _, bt in g]), layer),
                     (LineString([(g[0][0], g[0][1]), (g[0][0], g[0][2])]), layer),
                     (LineString([(g[-1][0], g[-1][1]), (g[-1][0], g[-1][2])]), layer)]
            panels.append(Panel(cut_depth - 1, poly, lines, [(poly, "ANSI31", 15, 0.0, "S-STRC-HATCH")], cut=True))

    if r["type"] == "flat":
        band([(s, r["z"] + r.get("t", 0.3), r["z"]) for s in ss])
        return panels
    if r["type"] == "hip":
        tops = [(s, hip_top(r["rect"], r["z"] + FASCIA, r["pitch"], *pt(s))) for s in ss]
        band([(s, t, (t - TILE_BUILDUP) if t is not None else None) for s, t in tops])
        band([(s, r["z"] + 0.05, r["z"]) for s in ss])
        # fascia at the eaves
        for s in (a, b):
            u = view.u(*pt(s))
            poly = rp(u - 40, r["z"] * M, u + 40, (r["z"] + FASCIA) * M)
            panels.append(Panel(cut_depth - 1, poly, [(g, "S-STRC") for g in box_lines(*poly.bounds)], cut=True))
        return panels
    zf, zi, zc, inner, upper = tiered_parts(r)
    d = r["inset"]
    lower = []
    for s in ss:
        x, y = pt(s)
        m = min(x - x0, x1 - x, y - y0, y1 - y)
        if m <= d + 1e-9:
            top = zf + m * math.tan(math.radians(r["pitch"]))
            lower.append((s, top, top - TILE_BUILDUP))
        else:
            lower.append((s, None, None))
    band(lower)
    band([(s, r["z"] + 0.05, r["z"]) if t is not None else (s, None, None) for s, t, _ in lower])
    up = []
    for s in ss:
        x, y = pt(s)
        top = hip_top(upper, zc + FASCIA, r["upper_pitch"], x, y)
        up.append((s, top, (top - TILE_BUILDUP) if top is not None else None))
    band(up)
    ceil = []
    for s in ss:
        x, y = pt(s)
        cz = hip_top(inner, zc, r["upper_pitch"], x, y)
        ceil.append((s, cz + 0.05, cz) if cz is not None else (s, None, None))
    band(ceil)
    # clerestory glazing where the cut crosses the lantern
    ia, ib = (inner[1], inner[3]) if axis == "y" else (inner[0], inner[2])
    for s in (ia, ib):
        u = view.u(*pt(s))
        poly = rp(u - 40, zi * M, u + 40, zc * M)
        panels.append(Panel(cut_depth - 1, poly, [(LineString([(u - 20, zi * M), (u - 20, zc * M)]), "A-GLAZ"),
                                                  (LineString([(u + 20, zi * M), (u + 20, zc * M)]), "A-GLAZ")],
                            cut=True))
    return panels


def stair_cut(view, st, axis, c, cut_depth):
    """Dog-leg stair: the flight crossed by the cut in section, the other flight beyond."""
    x0, y0, x1, y1 = st["rect"]
    rise = st["z1"] - st["z0"]
    risers = math.ceil(rise / 0.175)
    risers += risers % 2
    rh = rise / risers
    per = risers // 2
    landing = 1.4
    tread = ((y1 - y0) - landing) / per
    xm = (x0 + x1) / 2
    panels = []
    if axis != "y":
        return panels
    in_a = x0 <= c <= xm
    z0 = st["z0"]

    def flight(start_y, direction, z_start):
        pts = []
        y = start_y
        z = z_start
        pts.append((y, z))
        for _ in range(per):
            z += rh
            pts.append((y, z))
            y += direction * tread
            pts.append((y, z))
        return pts

    fa = flight(y0, 1, z0)
    zl = z0 + per * rh
    fb = flight(y1 - landing, -1, zl)
    for pts, cut in ((fa, in_a), (fb, not in_a)):
        uv = [(view.u(c, y), z * M) for y, z in pts]
        # waist slab 150 below the pitch line
        (ya, za), (yb, zb) = pts[0], pts[-1]
        k = 0.15 / math.cos(math.atan2(rise / 2, abs(yb - ya)))
        waist = [(view.u(c, yb), (zb - k) * M), (view.u(c, ya), (za - k) * M)]
        poly = Polygon(uv + waist).buffer(0)
        lines = [(LineString(uv), "A-STAIR"), (LineString(waist), "A-STAIR")]
        hatches = [(poly, "ANSI31", 10, 0.0, "S-STRC-HATCH")] if cut else []
        panels.append(Panel(cut_depth - 1 if cut else cut_depth + 1, poly, lines, hatches, cut=cut))
    ul0, ul1 = sorted((view.u(c, y1 - landing), view.u(c, y1)))
    poly = rp(ul0, (zl - 0.2) * M, ul1, zl * M)
    panels.append(Panel(cut_depth - 1, poly, [(g, "A-STAIR") for g in box_lines(*poly.bounds)],
                        [(poly, "SOLID", 1, 0.0, "S-STRC-HATCH")], cut=True))
    # handrail 900 above pitch line on the cut flight
    hr = [(view.u(c, y), (z + 0.9) * M) for y, z in (fa if in_a else fb)[1::2]]
    if len(hr) > 1:
        panels.append(Panel(cut_depth - 1, Polygon(), [(LineString(hr), "A-RAIL")], cut=True))
    return panels


def furniture_cut(view, b, axis, c, cut_depth):
    cat = LAYOUT["catalogue"]
    panels = []
    cutline = LineString([(c, -1e4), (c, 1e4)]) if axis == "y" else LineString([(-1e4, c), (1e4, c)])
    for f in b["furniture"]:
        for it in f["items"]:
            w, d, h = cat[it["name"]]
            a = math.radians(it["rot"])
            ca, sa = math.cos(a), math.sin(a)
            pts = [(it["x"] + u * ca - v * sa, it["y"] + u * sa + v * ca)
                   for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
            seg = Polygon(pts).intersection(cutline)
            if seg.is_empty or seg.length < 0.05:
                continue
            us = [view.u(x, y) for x, y in seg.coords]
            z = it["z"] * M
            poly = rp(min(us), z, max(us), z + h * M)
            layer = "P-SANR" if it["name"] in ("wc", "vanity", "shower", "wc_cubicle", "basin_pair") else "A-FURN"
            panels.append(Panel(cut_depth - 0.5, poly, [(g, layer) for g in box_lines(*poly.bounds)], cut=True))
    return panels
