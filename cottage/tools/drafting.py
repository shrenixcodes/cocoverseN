"""CAD drafting setup, AutoCAD layers, dimension styles, and 2D drawing primitives."""

from __future__ import annotations

import math
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Polygon, box
from shapely.ops import unary_union

MM = 1000.0
TEXT_STYLE = "ARCH"
CTB_NAME = "1bhk_cottage-mono.ctb"

# Complete layer table matching message.txt Section 7 + standard CAD presentation layers
# name: (ACI colour, lineweight 1/100 mm, linetype, plot, description)
LAYERS = {
    "A-WALL-EXT": (7, 50, "Continuous", 1, "External cut walls and sloping A-frame blade cuts"),
    "A-WALL-INT": (7, 30, "Continuous", 1, "Internal partitions and linings"),
    "A-DOOR": (3, 25, "Continuous", 1, "Doors, pivot rail, hardware and swing markings"),
    "A-WINDOW": (4, 25, "Continuous", 1, "Windows, glazing curtain walls, mullions, sills, roof skylight, balustrades"),
    "A-COLUMN": (7, 50, "Continuous", 1, "Structural fins, posts, canopy slab and structural cuts"),
    "A-STAIR": (5, 25, "Continuous", 1, "External steps and UP/DN indicators"),
    "A-FURNITURE": (6, 18, "Continuous", 1, "Interior and porch furniture, cabinetry, carpets and fittings"),
    "A-SANITARY": (140, 18, "Continuous", 1, "Rainwater gutter, downpipe, rain tank, linear drains and missing-fixture zones"),
    "A-ROOF": (1, 35, "Continuous", 1, "Roof profiles, ridge cap, green roof and eaves"),
    "A-DIM": (2, 13, "Continuous", 1, "Architectural dimensions"),
    "A-TEXT": (7, 15, "Continuous", 1, "Room labels, schedules, notes and callouts"),
    "A-HATCH": (8, 9, "Continuous", 1, "Cut poche hatches and material fills"),
    "A-SECTION": (1, 35, "PHANTOM", 1, "Section cutting lines and markers"),
    "A-ELEVATION": (7, 25, "Continuous", 1, "Elevation visible building edges and callouts"),
    "A-LEVEL": (7, 15, "Continuous", 1, "Level markers and datum reference lines"),
    "A-GRID": (8, 13, "CENTER", 1, "Structural reference grid lines and bubbles"),
    "A-SITE": (94, 18, "Continuous", 1, "Plinth, deck boards, stone paths, gravel, rain garden and landscape"),
    "A-HIDDEN": (8, 18, "DASHED", 1, "Overhead projections, hidden elements and indicative footings"),
    "A-ANNO-TTLB": (7, 35, "Continuous", 1, "Sheet border and title block outer frames"),
    "A-ANNO-TTLB-THIN": (7, 13, "Continuous", 1, "Title block inner grid lines"),
    "A-VPORT": (8, 13, "Continuous", 0, "Paper space viewports (not plotted)"),
}

SCALES = (10, 20, 25, 50, 100)


def new_document() -> ezdxf.document.Drawing:
    """Create R2018 DXF document in millimetres with architectural layers and dimstyles."""
    doc = ezdxf.new("R2018", setup=True, units=4)
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LUNITS"] = 2
    doc.header["$INSUNITS"] = 4
    doc.header["$PSLTSCALE"] = 0
    doc.header["$LWDISPLAY"] = 1
    doc.header["$PSTYLEMODE"] = 1

    for name, (color, lw, lt, plot, desc) in LAYERS.items():
        layer = doc.layers.add(name, color=color, linetype=lt, lineweight=lw)
        layer.description = desc
        layer.dxf.plot = plot

    doc.styles.add(TEXT_STYLE, font="arial.ttf")
    for s in SCALES:
        ds = doc.dimstyles.new(f"A-{s}")
        ds.dxf.dimtxsty = TEXT_STYLE
        ds.dxf.dimscale = s
        ds.dxf.dimtxt = 2.1
        ds.dxf.dimblk = "ARCHTICK"
        ds.dxf.dimasz = 1.4
        ds.dxf.dimexe = 1.25
        ds.dxf.dimexo = 1.5
        ds.dxf.dimgap = 0.8
        ds.dxf.dimtad = 1
        ds.dxf.dimtih = 0
        ds.dxf.dimtoh = 0
        ds.dxf.dimdec = 0
        ds.dxf.dimlunit = 2
        ds.dxf.dimzin = 8
        ds.dxf.dimtix = 0
        ds.dxf.dimatfit = 3
        ds.dxf.dimtmove = 2
        ds.dxf.dimlwd = 13
        ds.dxf.dimlwe = 13
        ds.dxf.dimclrd = 2
        ds.dxf.dimclre = 2
        ds.dxf.dimclrt = 2
    return doc


class Pen:
    """Model-space drafting pen using real-world mm coordinates plus an offset."""

    def __init__(self, msp, scale: int, ox: float = 0.0, oy: float = 0.0) -> None:
        self.msp = msp
        self.scale = scale
        self.ox = ox
        self.oy = oy
        self.ext = [math.inf, math.inf, -math.inf, -math.inf]

    def P(self, x: float, y: float) -> tuple[float, float]:
        X, Y = x + self.ox, y + self.oy
        e = self.ext
        e[0], e[1], e[2], e[3] = min(e[0], X), min(e[1], Y), max(e[2], X), max(e[3], Y)
        return (X, Y)

    def paper(self, size_mm: float) -> float:
        return size_mm * self.scale

    def extents(self) -> tuple[float, float, float, float]:
        return tuple(self.ext)

    def lt(self, layer: str, attrs: dict) -> dict:
        if LAYERS.get(layer, (0, 0, "Continuous", 1, ""))[2] != "Continuous" and "ltscale" not in attrs:
            return {**attrs, "ltscale": self.scale * 2.5}
        return attrs

    def line(self, a: tuple[float, float], b: tuple[float, float], layer: str, **attrs):
        if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.5:
            return None
        return self.msp.add_line(self.P(*a), self.P(*b), dxfattribs={"layer": layer, **self.lt(layer, attrs)})

    def pline(self, pts: list[tuple[float, float]], layer: str, close: bool = False, **attrs):
        if len(pts) < 2:
            return None
        return self.msp.add_lwpolyline(
            [self.P(*p) for p in pts], close=close, dxfattribs={"layer": layer, **self.lt(layer, attrs)}
        )

    def rect(self, x0: float, y0: float, x1: float, y1: float, layer: str, **attrs):
        return self.pline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer, close=True, **attrs)

    def circle(self, c: tuple[float, float], r: float, layer: str, **attrs):
        return self.msp.add_circle(self.P(*c), r, dxfattribs={"layer": layer, **self.lt(layer, attrs)})

    def arc(self, c: tuple[float, float], r: float, a0: float, a1: float, layer: str, **attrs):
        return self.msp.add_arc(self.P(*c), r, a0, a1, dxfattribs={"layer": layer, **self.lt(layer, attrs)})

    def hatch(self, geom, layer: str = "A-HATCH", pattern: str = "SOLID", scale: float = 1.0, angle: float = 0.0, **attrs):
        polys = multipolygons(geom)
        polys = [p for p in polys if p.area > 10.0]
        if not polys:
            return None
        h = self.msp.add_hatch(dxfattribs={"layer": layer, **attrs})
        if pattern == "SOLID":
            h.set_solid_fill(color=attrs.get("color", 8))
        else:
            h.set_pattern_fill(pattern, scale=scale, angle=angle)
        for poly in polys:
            h.paths.add_polyline_path([self.P(*c) for c in poly.exterior.coords[:-1]], is_closed=True, flags=1)
            for ring in poly.interiors:
                h.paths.add_polyline_path([self.P(*c) for c in ring.coords[:-1]], is_closed=True, flags=0)
        return h

    def outline(self, geom, layer: str, **attrs):
        for poly in multipolygons(geom):
            self.pline(list(poly.exterior.coords[:-1]), layer, close=True, **attrs)
            for ring in poly.interiors:
                self.pline(list(ring.coords[:-1]), layer, close=True, **attrs)

    def lines(self, geom, layer: str, **attrs):
        if geom is None or geom.is_empty:
            return
        parts = [geom] if isinstance(geom, LineString) else list(getattr(geom, "geoms", []))
        for g in parts:
            if isinstance(g, LineString) and g.length > 0.5:
                pts = list(g.coords)
                if len(pts) == 2:
                    self.line(pts[0], pts[1], layer, **attrs)
                else:
                    self.pline(pts, layer, **attrs)

    def text(
        self,
        s: str,
        pos: tuple[float, float],
        size_mm: float,
        layer: str = "A-TEXT",
        align: str = "MIDDLE_CENTER",
        rot: float = 0.0,
        track_extents: bool = True,
        **attrs,
    ):
        t = self.msp.add_text(
            s,
            height=self.paper(size_mm),
            rotation=rot,
            dxfattribs={"layer": layer, "style": TEXT_STYLE, **attrs},
        )
        t.set_placement(self.P(*pos), align=TextEntityAlignment[align])
        if track_extents:
            w, h = len(s) * self.paper(size_mm) * 0.90, self.paper(size_mm) * 1.15
            fx = {"LEFT": 0.0, "CENTER": -0.5, "RIGHT": -1.0}[align.split("_")[-1]]
            fy = {"BOTTOM": 0.0, "MIDDLE": -0.5, "TOP": -1.0}[align.split("_")[0]]
            r = math.radians(rot)
            for dx, dy in ((0, 0), (w, 0), (w, h), (0, h)):
                u, v = dx + fx * w, dy + fy * h
                self.P(pos[0] + u * math.cos(r) - v * math.sin(r), pos[1] + u * math.sin(r) + v * math.cos(r))
        return t

    def dim(self, p1: tuple[float, float], p2: tuple[float, float], base: tuple[float, float], angle: float = 0.0, text: str | None = None):
        d = self.msp.add_linear_dim(
            base=self.P(*base),
            p1=self.P(*p1),
            p2=self.P(*p2),
            angle=angle,
            dimstyle=f"A-{self.scale}",
            text=text or "<>",
            dxfattribs={"layer": "A-DIM"},
        )
        d.render()
        return d

    def dim_chain(self, points: list[float], offset_pos: float, horizontal: bool = True, min_step: float = 25.0):
        pts = sorted(set(round(p, 1) for p in points))
        pts = [p for i, p in enumerate(pts) if i == 0 or p - pts[i - 1] >= min_step]
        for a, b in zip(pts, pts[1:]):
            if horizontal:
                self.dim((a, offset_pos), (b, offset_pos), (a, offset_pos), 0.0)
            else:
                self.dim((offset_pos, a), (offset_pos, b), (offset_pos, a), 90.0)

    def level_tag(self, x: float, z_mm: float, label: str, side: str = "right"):
        """Draw elevation/section level triangle tag and datum extension line."""
        s = self.paper(2.0)
        d = 1 if side == "right" else -1
        tail = self.paper(26.0) * d
        self.line((x, z_mm), (x + tail, z_mm), "A-LEVEL")
        self.pline([(x, z_mm), (x + d * s * 0.7, z_mm + s), (x - d * s * 0.7, z_mm + s)], "A-LEVEL", close=True)
        align = "BOTTOM_RIGHT" if side == "right" else "BOTTOM_LEFT"
        self.text(label, (x + tail, z_mm + self.paper(0.9)), 1.9, "A-LEVEL", align)

    def leader(self, pts: list[tuple[float, float]], label: str, align: str = "MIDDLE_LEFT", size_mm: float = 1.9):
        self.pline(pts, "A-TEXT")
        self.circle(pts[0], self.paper(0.55), "A-TEXT")
        dx = self.paper(1.5) * (1 if "LEFT" in align else -1)
        self.text(label, (pts[-1][0] + dx, pts[-1][1]), size_mm, "A-TEXT", align)


def multipolygons(geom) -> list[Polygon]:
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]


def rect_poly(x0: float, y0: float, x1: float, y1: float) -> Polygon:
    return box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def union(polys) -> Polygon | MultiPolygon:
    valid = [p for p in polys if p is not None and not p.is_empty]
    return unary_union(valid) if valid else Polygon()


def fmt_level(z_m: float) -> str:
    v = round(z_m * MM)
    return "±0.000" if v == 0 else f"{'+' if v > 0 else '-'}{abs(v) / 1000:.3f}"


def ptext(lay, s: str, x: float, y: float, h: float, align: str = "BOTTOM_LEFT", layer: str = "A-TEXT", rot: float = 0.0):
    t = lay.add_text(s, height=h, rotation=rot, dxfattribs={"layer": layer, "style": TEXT_STYLE})
    t.set_placement((x, y), align=TextEntityAlignment[align])
    return t


class Table:
    """Clean CAD schedule table drawn in Paper Space millimetres."""

    def __init__(self, lay, x: float, y: float, widths: list[float], row_h: float = 5.4, text_h: float = 2.0) -> None:
        self.lay = lay
        self.x = x
        self.y = y
        self.widths = widths
        self.row_h = row_h
        self.text_h = text_h

    def draw(self, title: str, headers: list[str], rows: list[list[str]], align_last: str = "LEFT") -> float:
        w = sum(self.widths)
        y = self.y
        ptext(self.lay, title, self.x, y + 2.0, self.text_h + 0.5, "BOTTOM_LEFT", "A-TEXT")
        # Header background + border
        self._row(y, headers, bold=True)
        y -= self.row_h
        for r in rows:
            self._row(y, r, bold=False, align_last=align_last)
            y -= self.row_h
        # Outer frame
        self.lay.add_lwpolyline(
            [(self.x, self.y), (self.x + w, self.y), (self.x + w, y), (self.x, y)],
            close=True,
            dxfattribs={"layer": "A-ANNO-TTLB"},
        )
        return y

    def _row(self, y_top: float, cells: list[str], bold: bool = False, align_last: str = "LEFT") -> None:
        x = self.x
        y_bot = y_top - self.row_h
        ym = (y_top + y_bot) * 0.5
        for idx, (cw, val) in enumerate(zip(self.widths, cells)):
            self.lay.add_line((x, y_top), (x + cw, y_top), dxfattribs={"layer": "A-ANNO-TTLB-THIN"})
            self.lay.add_line((x, y_top), (x, y_bot), dxfattribs={"layer": "A-ANNO-TTLB-THIN"})
            if bold:
                self.lay.add_line((x, y_bot), (x + cw, y_bot), dxfattribs={"layer": "A-ANNO-TTLB"})
            if idx == len(self.widths) - 1 and align_last == "RIGHT":
                ptext(self.lay, str(val), x + cw - 1.5, ym, self.text_h, "MIDDLE_RIGHT", "A-TEXT")
            else:
                ptext(self.lay, str(val), x + 1.5, ym, self.text_h, "MIDDLE_LEFT", "A-TEXT")
            x += cw
        self.lay.add_line((x, y_top), (x, y_bot), dxfattribs={"layer": "A-ANNO-TTLB-THIN"})
