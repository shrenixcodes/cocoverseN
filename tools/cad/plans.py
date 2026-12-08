"""Floor plans, site plan and roof plan."""

from __future__ import annotations

import math

from shapely.geometry import LineString, Point

from .common import LAYOUT, Pen, fmt_level, multipolygons, parapet_segments, rect_poly, rooms_of, union
from .symbols import block_name, layer_for

ENCLOSED = {"enclosed", "circulation", "addition"}
CUT_HEIGHT = 1.2
FASCIA = 0.25          # fascia depth at the eaves, as built by sketchup/lib/primitives.rb
M = 1000.0


def mmr(r):
    return [v * M for v in r]


# ---------------------------------------------------------------------------------
# Room naming


def guest_room_numbers():
    """C3-G01 ... for guest bedrooms, numbered along each bar from the core end."""
    numbers = {}
    for b in LAYOUT["buildings"]:
        if not b["id"].startswith("guest."):
            continue
        cid = b["id"].split(".")[1]
        for lvl, prefix in (("L0", "G"), ("L1", "F")):
            beds = [r for r in rooms_of(b["id"], lvl) if r["fit"] == "guest_bed"]
            beds.sort(key=lambda r: (-r["rect"][1], r["rect"][0]))
            for i, r in enumerate(beds, 1):
                numbers[r["id"].rsplit(".", 1)[0]] = f"{cid}-{prefix}{i:02d}"
    return numbers


ROOM_NO = guest_room_numbers()


def room_key(r):
    return r["id"].rsplit(".", 1)[0]


# ---------------------------------------------------------------------------------
# Opening classification shared with schedules


def opening_type_key(o):
    return (o["kind"], round(o["width"], 2), round(o["head"] - o["sill"], 2), round(o["sill"], 2))


class OpeningTypes:
    """Assigns schedule marks (D1, GD1, W1, RS1) to every distinct opening size."""

    PREFIX = {"door": "D", "glazed_door": "GD", "window": "W", "shutter": "RS"}

    def __init__(self):
        counts = {}
        for b in LAYOUT["buildings"]:
            for w in b["walls"]:
                for o in w["openings"]:
                    if o["kind"] == "pass":
                        continue
                    k = opening_type_key(o)
                    counts.setdefault(k, {"count": 0, "ext": 0, "int": 0, "buildings": set()})
                    counts[k]["count"] += 1
                    counts[k][w["kind"]] += 1
                    counts[k]["buildings"].add(b["name"])
        self.types = {}
        by_kind = {}
        for k in sorted(counts, key=lambda k: (list(self.PREFIX).index(k[0]), k[1], k[2], k[3])):
            n = by_kind.get(k[0], 0) + 1
            by_kind[k[0]] = n
            self.types[k] = {"mark": f"{self.PREFIX[k[0]]}{n}", **counts[k]}

    def mark(self, o):
        t = self.types.get(opening_type_key(o))
        return t["mark"] if t else ""


TYPES = OpeningTypes()


# ---------------------------------------------------------------------------------
# Plan drawing


class PlanDrawer:
    def __init__(self, pen: Pen, building, level, clip=None, tags=True, dims=True):
        self.p = pen
        self.b = building
        self.lvl = level
        self.clip = clip
        self.tags = tags
        self.dims = dims
        self.z = building["levels"][level]["z"]
        self.all_rooms = rooms_of(building["id"], level)
        self.rooms = [r for r in self.all_rooms if self.inside(r["rect"])]
        self.enclosed = [r for r in self.all_rooms if r["kind"] in ENCLOSED]
        self.walls = [w for w in building["walls"] if w["level"] == level and self.inside(self.wall_rect(w))]

    # -- clip window ------------------------------------------------------------------
    @staticmethod
    def wall_rect(w):
        if w["axis"] == "x":
            return (w["a"], w["c"] - w["t"], w["b"], w["c"] + w["t"])
        return (w["c"] - w["t"], w["a"], w["c"] + w["t"], w["b"])

    def inside(self, rect, full=False):
        if self.clip is None:
            return True
        x0, y0, x1, y1 = rect
        c0, d0, c1, d1 = self.clip
        if full:
            return x0 >= c0 - 1e-6 and y0 >= d0 - 1e-6 and x1 <= c1 + 1e-6 and y1 <= d1 + 1e-6
        return x0 < c1 and x1 > c0 and y0 < d1 and y1 > d0

    def pt_inside(self, x, y):
        return self.inside((x, y, x, y))

    def clamp(self, axis, a, b):
        if self.clip is None:
            return a, b
        lo, hi = (self.clip[0], self.clip[2]) if axis == "x" else (self.clip[1], self.clip[3])
        return max(a, lo), min(b, hi)

    def clip_poly(self):
        c0, d0, c1, d1 = self.clip
        return rect_poly(c0 * M, d0 * M, c1 * M, d1 * M)

    def clipped(self, geom):
        return geom if self.clip is None else geom.intersection(self.clip_poly())

    # -- helpers ----------------------------------------------------------------------
    def room_at(self, x, y):
        best = None
        for r in self.enclosed:
            x0, y0, x1, y1 = r["rect"]
            if x0 - 1e-6 <= x <= x1 + 1e-6 and y0 - 1e-6 <= y <= y1 + 1e-6:
                a = (x1 - x0) * (y1 - y0)
                if best is None or a < best[0]:
                    best = (a, r)
        return best[1] if best else None

    def wall_thickness_on(self, axis, c, a, b):
        """Thickness of the wall lying on a room edge (0 if the edge is open)."""
        t = 0.0
        for w in self.walls:
            if w["axis"] == axis and abs(w["c"] - c) < 1e-4 and w["a"] < b - 1e-4 and w["b"] > a + 1e-4:
                t = max(t, w["t"])
        return t

    # -- walls -----------------------------------------------------------------------
    def wall_polys(self):
        ext, inner = [], []
        for w in self.walls:
            t = w["t"]
            grow = t / 2 if w["kind"] == "ext" else 0.0
            a, b = w["a"] - grow, w["b"] + grow
            cuts = sorted((o["at"] - o["width"] / 2, o["at"] + o["width"] / 2) for o in w["openings"]
                          if o["sill"] < CUT_HEIGHT)
            pieces, cur = [], a
            for o0, o1 in cuts:
                if o0 > cur:
                    pieces.append((cur, o0))
                cur = max(cur, o1)
            if b > cur:
                pieces.append((cur, b))
            for s0, s1 in pieces:
                if w["axis"] == "x":
                    poly = rect_poly(s0 * M, (w["c"] - t / 2) * M, s1 * M, (w["c"] + t / 2) * M)
                else:
                    poly = rect_poly((w["c"] - t / 2) * M, s0 * M, (w["c"] + t / 2) * M, s1 * M)
                (ext if w["kind"] == "ext" else inner).append(poly)
        e = self.clipped(union(ext).buffer(0))
        i = self.clipped(union(inner).buffer(0)).difference(e)
        return e, i

    def draw_walls(self):
        e, i = self.wall_polys()
        p = self.p
        s = p.scale
        p.hatch(e, "A-WALL-HATCH", "ANSI31", scale=s * 0.25)
        p.hatch(i, "A-WALL-HATCH", "ANSI31", scale=s * 0.25, angle=90)
        for poly in multipolygons(e):
            p.outline(poly, "A-WALL-EXT")
        for poly in multipolygons(i):
            p.outline(poly, "A-WALL-INT")

    # -- openings --------------------------------------------------------------------
    def swing_side(self, w, o):
        if "swing" in o:
            return o["swing"]
        if w["kind"] == "ext":
            return {"N": -1, "S": 1, "E": -1, "W": 1}[w["face"]]
        c, at = w["c"], o["at"]
        probe = (lambda d: (at, c + d)) if w["axis"] == "x" else (lambda d: (c + d, at))
        lo = self.room_at(*probe(-0.3))
        hi = self.room_at(*probe(0.3))
        if lo is None or hi is None:
            return 1 if hi else -1
        area = lambda r: (r["rect"][2] - r["rect"][0]) * (r["rect"][3] - r["rect"][1])
        return 1 if area(hi) <= area(lo) else -1

    def draw_openings(self):
        p = self.p
        for w in self.walls:
            t = w["t"] * M
            c = w["c"] * M
            for o in w["openings"]:
                if not self.pt_inside(*((o["at"], w["c"]) if w["axis"] == "x" else (w["c"], o["at"]))):
                    continue
                o0 = (o["at"] - o["width"] / 2) * M
                o1 = (o["at"] + o["width"] / 2) * M
                width = o1 - o0
                X = (lambda u, v: (u, v)) if w["axis"] == "x" else (lambda u, v: (v, u))
                kind = o["kind"]
                if o["sill"] >= CUT_HEIGHT:
                    for off in (-t / 4, t / 4):
                        p.line(X(o0, c + off), X(o1, c + off), "A-HIDDEN")
                elif kind == "window":
                    for off in (-t / 2, t / 2):
                        p.line(X(o0, c + off), X(o1, c + off), "A-GLAZ")
                    for off in (-15, 15):
                        p.line(X(o0, c + off), X(o1, c + off), "A-GLAZ")
                elif kind == "glazed_door" and width >= 2000:
                    mid = (o0 + o1) / 2
                    p.pline([X(o0, c - 45), X(mid + 60, c - 45), X(mid + 60, c - 5), X(o0, c - 5)], "A-GLAZ", close=True)
                    p.pline([X(mid - 60, c + 5), X(o1, c + 5), X(o1, c + 45), X(mid - 60, c + 45)], "A-GLAZ", close=True)
                    p.line(X(o0, c - t / 2), X(o1, c - t / 2), "A-GLAZ")
                    p.line(X(o0, c + t / 2), X(o1, c + t / 2), "A-GLAZ")
                elif kind in ("door", "glazed_door"):
                    s = self.swing_side(w, o)
                    self.swing(X, w["axis"], o0, o1, c, t, s, double=width > 1250)
                elif kind == "shutter":
                    p.line(X(o0, c), X(o1, c), "A-HIDDEN")
                    p.text("ROLLER SHUTTER", X((o0 + o1) / 2, c - 350 * (1 if w["face"] in ("N", "E") else -1)),
                           1.6, "A-ANNO-TEXT", rot=0 if w["axis"] == "x" else 90)
                elif kind == "pass":
                    p.line(X(o0, c), X(o1, c), "A-KITCH")
                    p.text("SERVERY PASS", X((o0 + o1) / 2, c + 300), 1.6, "A-ANNO-TEXT",
                           rot=0 if w["axis"] == "x" else 90)
                if self.tags and kind != "pass":
                    mark = TYPES.mark(o)
                    if w["kind"] == "ext":
                        out = {"N": 1, "S": -1, "E": 1, "W": -1}[w["face"]]
                        pos = X((o0 + o1) / 2, c + out * (t / 2 + p.paper(2.4)))
                    else:
                        s = self.swing_side(w, o) if kind in ("door", "glazed_door") else 1
                        pos = X((o0 + o1) / 2, c - s * (t / 2 + p.paper(2.0)))
                    p.text(mark, pos, 1.6, "A-ANNO-SYMB", rot=0 if w["axis"] == "x" else 90)

    def swing(self, X, axis, o0, o1, c, t, s, double):
        p = self.p
        layer = "A-DOOR"
        face = c + s * t / 2

        def leaf(hinge_u, direction, length):
            hx = X(hinge_u, face)
            tip = X(hinge_u, face + s * length)
            p.line(hx, tip, layer)
            # arc from the closed position (along the wall) to the open position (perpendicular)
            if axis == "x":
                closed = 0 if direction > 0 else 180
                opened = 90 if s > 0 else 270
            else:
                closed = 90 if direction > 0 else 270
                opened = 0 if s > 0 else 180
            a0, a1 = sorted((closed, opened))
            if a1 - a0 > 180:
                a0, a1 = a1, a0 + 360
            p.arc(hx, length, a0, a1, layer)

        if double:
            leaf(o0, 1, (o1 - o0) / 2)
            leaf(o1, -1, (o1 - o0) / 2)
        else:
            leaf(o0, 1, o1 - o0)

    # -- other elements -------------------------------------------------------------------
    def draw_floor_edges(self):
        p = self.p
        if self.lvl == "L0":
            geom = union([rect_poly(*mmr(r)) for r in self.b["plinths"]])
        else:
            geom = union([rect_poly(*mmr(s["rect"])) for s in self.b["slabs"] if abs(s["z"] - self.z) < 0.01])
        for poly in multipolygons(self.clipped(geom)):
            p.outline(poly, "A-FLOR")

    def draw_overhead(self):
        p = self.p
        top = max(lv["z"] for lv in self.b["levels"].values())
        if self.z >= top - 0.01:
            above = [rect_poly(*mmr(r["rect"])) for r in self.b["roofs"]]
        else:
            above = [union([rect_poly(*mmr(s["rect"])) for s in self.b["slabs"] if s["z"] > self.z + 0.5])]
        for geom in above:
            g = self.clipped(geom)
            if self.clip is None:
                for poly in multipolygons(g):
                    p.outline(poly, "A-HIDDEN")
            else:
                p.lines(g.boundary.intersection(self.clip_poly()), "A-HIDDEN")

    def draw_columns(self):
        p = self.p
        for col in self.b["columns"]:
            if not (col["z"] <= self.z + CUT_HEIGHT <= col["z"] + col["h"]) or not self.pt_inside(col["x"], col["y"]):
                continue
            s = col["size"] * M / 2
            x, y = col["x"] * M, col["y"] * M
            poly = rect_poly(x - s, y - s, x + s, y + s)
            p.hatch(poly, "S-COLS", "SOLID")
            p.outline(poly, "S-COLS")

    def draw_railings(self):
        p = self.p
        for r in self.b["railings"]:
            if abs(r["z"] - self.z) > 0.01 or not self.inside(self.wall_rect({**r, "t": 0.1})):
                continue
            c = r["c"] * M
            a, b = self.clamp(r["axis"], r["a"], r["b"])
            for off in (-25, 25):
                if r["axis"] == "x":
                    p.line((a * M, c + off), (b * M, c + off), "A-RAIL")
                else:
                    p.line((c + off, a * M), (c + off, b * M), "A-RAIL")
        for s in self.b["screens"]:
            if abs(s["z"] - self.z) > 0.01 or not self.inside(self.wall_rect({**s, "t": 0.1})):
                continue
            c = s["c"] * M
            a, b = self.clamp(s["axis"], s["a"], s["b"])
            if s["axis"] == "x":
                p.rect(a * M, c - 50, b * M, c + 50, "A-RAIL")
            else:
                p.rect(c - 50, a * M, c + 50, b * M, "A-RAIL")

    def draw_stairs(self):
        p = self.p
        for st in self.b["stairs"]:
            if not self.inside(st["rect"], full=self.clip is not None):
                continue
            x0, y0, x1, y1 = mmr(st["rect"])
            rise = st["z1"] - st["z0"]
            risers = math.ceil(rise / 0.175)
            risers += risers % 2
            rh = rise / risers * M
            per = risers // 2
            landing = 1400.0
            tread = ((y1 - y0) - landing) / per
            xm = (x0 + x1) / 2
            lower = abs(st["z0"] - self.z) < 0.01
            upper = abs(st["z1"] - self.z) < 0.01
            if not (lower or upper):
                continue
            k_cut = math.ceil(CUT_HEIGHT * M / rh) if lower else per + 1
            # flight A (up from y0) and flight B (back down to y0 from the landing)
            for i in range(per + 1):
                y = y0 + i * tread
                lay = "A-STAIR" if (upper or i <= k_cut) else "A-HIDDEN"
                p.line((x0, y), (xm - 50, y), lay)
                layb = "A-STAIR" if upper else "A-HIDDEN"
                p.line((xm + 50, y), (x1, y), layb)
            p.rect(x0, y0, x1, y1, "A-STAIR")
            p.rect(xm - 50, y0, xm + 50, y1 - landing, "A-STAIR")
            p.line((x0, y1 - landing), (x1, y1 - landing), "A-STAIR" if upper else "A-HIDDEN")
            info = f"{risers} R @ {rh:.0f}, {risers - 2} T @ {tread:.0f}"
            if lower:
                yc = y0 + k_cut * tread
                p.line((x0, yc - 150), (xm - 50, yc + 150), "A-STAIR")
                ax = (x0 + xm) / 2
                p.pline([(ax, y0 + 200), (ax, yc - 200)], "A-STAIR")
                p.pline([(ax - 120, yc - 380), (ax, yc - 200), (ax + 120, yc - 380)], "A-STAIR")
                p.text("UP", (ax, y0 + 120), 1.8, "A-ANNO-TEXT", align="BOTTOM_CENTER")
            if upper:
                bx = (xm + x1) / 2
                p.pline([(bx, y1 - landing - 200), (bx, y0 + 300)], "A-STAIR")
                p.pline([(bx - 120, y0 + 480), (bx, y0 + 300), (bx + 120, y0 + 480)], "A-STAIR")
                p.text("DN", (bx, y1 - landing - 120), 1.8, "A-ANNO-TEXT", align="TOP_CENTER")
            p.text(info, ((x0 + x1) / 2, y0 - p.paper(2.5)), 1.5, "A-ANNO-TEXT", align="TOP_CENTER")

    def draw_lifts(self):
        p = self.p
        for l in self.b["lifts"]:
            if not (l["z0"] - 0.01 <= self.z < l["z1"] - 0.5) or not self.inside(l["rect"], full=self.clip is not None):
                continue
            x0, y0, x1, y1 = mmr(l["rect"])
            p.rect(x0, y0, x1, y1, "A-STAIR")
            p.rect(x0 + 100, y0 + 100, x1 - 100, y1 - 100, "A-STAIR")
            p.line((x0 + 100, y0 + 100), (x1 - 100, y1 - 100), "A-STAIR")
            p.line((x0 + 100, y1 - 100), (x1 - 100, y0 + 100), "A-STAIR")
            p.text("SERVICE LIFT" if l.get("service") else "LIFT", ((x0 + x1) / 2, (y0 + y1) / 2), 1.6,
                   "A-ANNO-TEXT")

    def draw_furniture(self):
        p = self.p
        for f in self.b["furniture"]:
            if f["level"] != self.lvl:
                continue
            for it in f["items"]:
                if not self.pt_inside(it["x"], it["y"]):
                    continue
                p.insert(block_name(it["name"]), (it["x"] * M, it["y"] * M), rot=it["rot"],
                         layer=layer_for(it["name"]))

    def draw_labels(self):
        p = self.p
        for r in self.rooms:
            x0, y0, x1, y1 = r["rect"]
            if not self.pt_inside((x0 + x1) / 2, (y0 + y1) / 2):
                continue
            name = r["name"].replace(" (addition)", "*").upper()
            key = room_key(r)
            if r["building"].startswith("guest."):
                if r["name"] in ("Guest bath", "Guest entry"):
                    p.text("BATH" if r["name"] == "Guest bath" else "ENTRY",
                           ((x0 + x1) / 2 * M, (y0 + y1) / 2 * M), 1.5, "A-ANNO-TEXT")
                    continue
                if r["fit"] == "guest_bed":
                    name = f"GUEST ROOM {ROOM_NO.get(key, '')}"
            area = (x1 - x0) * (y1 - y0)
            tl = self.wall_thickness_on("y", x0, y0, y1) / 2
            tr = self.wall_thickness_on("y", x1, y0, y1) / 2
            tb = self.wall_thickness_on("x", y0, x0, x1) / 2
            tt = self.wall_thickness_on("x", y1, x0, x1) / 2
            iw = (x1 - x0 - tl - tr) * M
            idp = (y1 - y0 - tb - tt) * M
            cx, cy = (x0 + x1) / 2 * M, (y0 + y1) / 2 * M
            room_w_paper = (x1 - x0) * M / p.scale
            size = 2.0 if room_w_paper > 30 else 1.6
            lines = [name]
            if r["kind"] in ENCLOSED:
                lines.append(f"{area:.2f} m²")
                lines.append(f"{iw:.0f} x {idp:.0f}")
                if r["fit"] == "guest_bed":
                    lines[1] = f"{area:.2f} m² (45.00 m² gross)"
            elif r["kind"] == "terrace":
                lines.append(f"{area:.2f} m²")
            lines.append(f"FFL {fmt_level(self.z)}")
            mt = p.msp.add_mtext("\\P".join(lines), dxfattribs={
                "layer": "A-ANNO-TEXT", "style": "ARCH", "char_height": p.paper(size),
                "attachment_point": 5, "width": max(p.paper(20), (x1 - x0) * M * 0.9)})
            mt.dxf.insert = p.P(cx, cy)
            mt.set_bg_color("canvas", scale=1.2)

    # -- dimensions ---------------------------------------------------------------------
    def draw_dims(self):
        p = self.p
        ext_walls = [w for w in self.walls if w["kind"] == "ext"]
        if not ext_walls:
            return
        geom = union([rect_poly(*mmr(r)) for r in self.b["plinths"]] +
                     [rect_poly(*mmr(r["rect"])) for r in self.rooms])
        bx0, by0, bx1, by1 = geom.bounds
        gap = p.paper(9)
        step = p.paper(7)
        for side in ("S", "N", "W", "E"):
            facing = [w for w in ext_walls if w["face"] == side]
            if not facing:
                continue
            horizontal = side in ("S", "N")
            sign = -1 if side in ("S", "W") else 1
            edge = (by0 if side == "S" else by1) if horizontal else (bx0 if side == "W" else bx1)
            # Merge the wall segments on each facade line into continuous runs.
            runs = {}
            openings = []
            for w in facing:
                t = w["t"]
                runs.setdefault(round(w["c"], 3), []).append(((w["a"] - t / 2) * M, (w["b"] + t / 2) * M))
                for o in w["openings"]:
                    openings += [(o["at"] - o["width"] / 2) * M, (o["at"] + o["width"] / 2) * M]
            corners = []
            for spans in runs.values():
                spans.sort()
                cur = list(spans[0])
                for s0, s1 in spans[1:]:
                    if s0 <= cur[1] + 1.0:
                        cur[1] = max(cur[1], s1)
                    else:
                        corners += cur
                        cur = [s0, s1]
                corners += cur
            openings += corners
            line1 = edge + sign * gap
            p.dim_chain(openings, line1, horizontal)
            p.dim_chain(corners, line1 + sign * step, horizontal)
            lo, hi = (bx0, bx1) if horizontal else (by0, by1)
            p.dim_chain([lo, hi], line1 + sign * 2 * step, horizontal)

    def draw_room_dims(self):
        """Internal width and depth of every room fully inside the clip window (enlarged plans)."""
        p = self.p
        for r in self.rooms:
            if r["kind"] not in ENCLOSED or not self.inside(r["rect"], full=True):
                continue
            x0, y0, x1, y1 = r["rect"]
            tl = self.wall_thickness_on("y", x0, y0, y1) / 2
            tr = self.wall_thickness_on("y", x1, y0, y1) / 2
            tb = self.wall_thickness_on("x", y0, x0, x1) / 2
            tt = self.wall_thickness_on("x", y1, x0, x1) / 2
            ix0, ix1 = (x0 + tl) * M, (x1 - tr) * M
            iy0, iy1 = (y0 + tb) * M, (y1 - tt) * M
            p.dim((ix0, iy0 + p.paper(6)), (ix1, iy0 + p.paper(6)), (ix0, iy0 + p.paper(6)), 0)
            p.dim((ix1 - p.paper(6), iy0), (ix1 - p.paper(6), iy1), (ix1 - p.paper(6), iy0), 90)

    def draw(self):
        if self.clip is not None:
            self.draw_room_dims()
        self.draw_floor_edges()
        self.draw_overhead()
        self.draw_furniture()
        self.draw_stairs()
        self.draw_lifts()
        self.draw_railings()
        self.draw_columns()
        self.draw_walls()
        self.draw_openings()
        self.draw_labels()
        if self.dims:
            self.draw_dims()


def draw_section_marks(pen: Pen, cuts, level_extent):
    """Section lines with reference bubbles on a plan. cuts: list of dicts."""
    x0, y0, x1, y1 = level_extent
    for c in cuts:
        r = pen.paper(6)
        if c["axis"] == "y":
            x = c["c"] * M
            a, b = (x, y0 - pen.paper(14)), (x, y1 + pen.paper(14))
        else:
            y = c["c"] * M
            a, b = (x0 - pen.paper(14), y), (x1 + pen.paper(14), y)
        for end, other in ((a, b), (b, a)):
            stub = pen.paper(14) / math.hypot(other[0] - end[0], other[1] - end[1])
            pen.line(end, (end[0] + (other[0] - end[0]) * stub, end[1] + (other[1] - end[1]) * stub), "A-SECT",
                     lineweight=50)
        for end in (a, b):
            pen.insert("ANNO-BUBBLE", end, scale=pen.scale, layer="A-SECT")
            pen.text(c["mark"], (end[0], end[1] + r * 0.45), 3.0, "A-ANNO-SYMB")
            pen.text(c["sheet"], (end[0], end[1] - r * 0.45), 2.0, "A-ANNO-SYMB")
            # arrow showing the viewing direction
            dx, dy = c["look"]
            tip = (end[0] + dx * r * 2.0, end[1] + dy * r * 2.0)
            pen.line(end, tip, "A-SECT")
            pen.pline([(tip[0] - dy * r * 0.5 - dx * r * 0.6, tip[1] + dx * r * 0.5 - dy * r * 0.6), tip,
                       (tip[0] + dy * r * 0.5 - dx * r * 0.6, tip[1] - dx * r * 0.5 - dy * r * 0.6)], "A-SECT")


def plan_extent(b, level):
    rects = [r["rect"] for r in rooms_of(b["id"], level)]
    if level == "L0":
        rects += b["plinths"]
    rects += [r["rect"] for r in b["roofs"]]
    xs = [v for r in rects for v in (r[0], r[2])]
    ys = [v for r in rects for v in (r[1], r[3])]
    return min(xs) * M, min(ys) * M, max(xs) * M, max(ys) * M


# ---------------------------------------------------------------------------------
# Site and roof plans (1:500)


def site_plan(pen: Pen, roof=False):
    p = pen
    L = LAYOUT["landscape"]
    W, D = LAYOUT["site"]["width"] * M, LAYOUT["site"]["depth"] * M
    p.rect(0, 0, W, D, "A-SITE", lineweight=50)
    for r in L["roads"]:
        p.rect(*mmr(r["rect"]), "A-SITE")
    for fl in L["fire_lanes"]:
        pts = [(x * M, y * M) for x, y in fl["points"]]
        p.pline(pts, "A-HIDDEN")
    for bay in L["parking_bays"]:
        p.rect(*mmr(bay["rect"]), "A-SITE")
    for path in L["paths"] + L["service_paths"]:
        half = path["w"] / 2 * M
        line = LineString([(x * M, y * M) for x, y in path["points"]])
        p.outline(line.buffer(half, cap_style=2, join_style=2), "A-SITE")
    for w in L["water"]:
        poly = rect_poly(*mmr(w["rect"]))
        p.hatch(poly, "A-HATCH", "ANSI37", scale=p.scale * 0.6)
        p.outline(poly, "A-SITE")
    for t in L["terraces"] + L["decks"]:
        p.rect(*mmr(t["rect"]), "A-SITE")
    for w in L["walls"]:
        p.pline([(x * M, y * M) for x, y in w["points"]], "A-SITE", lineweight=35)
    for t in L["trees"]:
        r = {"palm": 2.2, "orchard": 1.8, "amaltas": 2.4, "khejri": 3.0, "shrub": 0.7}.get(t["type"], 3.4) * M
        p.circle((t["x"] * M, t["y"] * M), r, "A-SITE")
    for res in L["reserves"]:
        p.rect(*mmr(res["rect"]), "A-HIDDEN")
        x0, y0, x1, y1 = mmr(res["rect"])
        p.text("SPA & WELLNESS RESERVE (NOT IN PROGRAMME)", ((x0 + x1) / 2, (y0 + y1) / 2), 2.0)
    for b in LAYOUT["buildings"]:
        foot = union([rect_poly(*mmr(r)) for r in b["plinths"]] + [rect_poly(*mmr(r["rect"])) for r in b["roofs"]])
        if roof:
            for r in b["roofs"]:
                draw_roof(p, r)
            for par in b["parapets"]:
                for axis, c, a, bb in parapet_segments(par):
                    pa, pb = ((a, c), (bb, c)) if axis == "x" else ((c, a), (c, bb))
                    p.line((pa[0] * M, pa[1] * M), (pb[0] * M, pb[1] * M), "A-ROOF")
        else:
            p.hatch(foot, "A-HATCH", "ANSI31", scale=p.scale * 0.5)
            p.outline(foot, "A-ELEV")
        x0, y0, x1, y1 = foot.bounds
        if b["id"] != "porte":
            p.text(b["name"].upper(), ((x0 + x1) / 2, (y0 + y1) / 2), 2.2, "A-ANNO-TEXT")
    if not roof:
        p.dim_chain([0, W], -p.paper(12), True)
        p.dim_chain([0, D], -p.paper(12), False)
        for label, pos in (("MAIN GATE", (130000, -3000)), ("SERVICE GATE", (26000, -3000)),
                           ("GUEST PARKING (80 BAYS)", (203000, 6500)), ("ARRIVAL COURT", (130000, 46000)),
                           ("POOL TERRACE +1.200", (135000, 175000)), ("WATER COURT", (130000, 112000)),
                           ("SERVICE YARD", (42000, 37500)), ("EVENT LAWN", (88000, 51000)),
                           ("LOTUS POND", (166000, 103000)), ("RECHARGE POND", (31000, 173500))):
            p.text(label, pos, 2.0, "A-ANNO-TEXT")


def draw_roof(p: Pen, r):
    x0, y0, x1, y1 = mmr(r["rect"])
    if r["type"] == "flat":
        p.rect(x0, y0, x1, y1, "A-ROOF")
        p.text("FLAT ROOF", ((x0 + x1) / 2, (y0 + y1) / 2), 1.6)
        return

    def hip(x0, y0, x1, y1, pitch, z):
        w, d = x1 - x0, y1 - y0
        if w >= d:
            a, b = (x0 + d / 2, (y0 + y1) / 2), (x1 - d / 2, (y0 + y1) / 2)
        else:
            a, b = ((x0 + x1) / 2, y0 + w / 2), ((x0 + x1) / 2, y1 - w / 2)
        p.rect(x0, y0, x1, y1, "A-ROOF")
        p.line(a, b, "A-ROOF")
        for c, e in (((x0, y0), a), ((x0, y1), a), ((x1, y0), b), ((x1, y1), b)):
            p.line(c, e, "A-ROOF")
        rise = min(w, d) / 2 * math.tan(math.radians(pitch))
        p.text(f"{pitch}° CLAY TILE  RIDGE {fmt_level(z + FASCIA + rise / M)}", ((x0 + x1) / 2, (y0 + y1) / 2 - p.paper(2.5)),
               1.6)
        # fall arrows
        for (ax, ay), (dx, dy) in ((((x0 + x1) / 2, y0 + d * 0.15), (0, -1)), (((x0 + x1) / 2, y1 - d * 0.15), (0, 1))):
            tip = (ax + dx * p.paper(5), ay + dy * p.paper(5))
            p.line((ax, ay), tip, "A-ANNO-SYMB")
            p.pline([(tip[0] - p.paper(1), tip[1] - dy * p.paper(1.5)), tip,
                     (tip[0] + p.paper(1), tip[1] - dy * p.paper(1.5))], "A-ANNO-SYMB")

    if r["type"] == "hip":
        hip(x0, y0, x1, y1, r["pitch"], r["z"])
    else:
        d = r["inset"] * M
        u = r["upper_overhang"] * M
        p.rect(x0, y0, x1, y1, "A-ROOF")
        for c, e in (((x0, y0), (x0 + d, y0 + d)), ((x1, y0), (x1 - d, y0 + d)), ((x1, y1), (x1 - d, y1 - d)),
                     ((x0, y1), (x0 + d, y1 - d))):
            p.line(c, e, "A-ROOF")
        p.rect(x0 + d, y0 + d, x1 - d, y1 - d, "A-HIDDEN")
        zc = r["z"] + FASCIA + r["inset"] * math.tan(math.radians(r["pitch"])) + r["clerestory"]
        hip(x0 + d - u, y0 + d - u, x1 - d + u, y1 - d + u, r["upper_pitch"], zc)
