"""CAD drafting setup, layers matching APARTSFINAL specification, dimension styles, and 2D pen."""

from __future__ import annotations

import math

import ezdxf
from ezdxf.enums import TextEntityAlignment
from shapely.geometry import LineString, MultiPolygon, Polygon, box
from shapely.ops import unary_union

MM = 1000.0
TEXT_STYLE = "ARCH"
CTB_NAME = "aparts_complex-mono.ctb"

# All 17 requested layers from specification Section 4 + drafting support layers
LAYERS = {
    "A-WALL": (7, 50, "Continuous", 1, "External masonry/RC walls, core walls and community shell walls"),
    "A-WALL-PARTITION": (7, 30, "Continuous", 1, "Internal 150mm apartment partitions and parapet walls"),
    "A-DOOR": (3, 25, "Continuous", 1, "Sliding doors, service doors, rolling shutters and entrance doors"),
    "A-WINDOW": (4, 25, "Continuous", 1, "Windows, glazing panels, curtain frames, louvres and surrounds"),
    "A-COLUMN": (7, 50, "Continuous", 1, "Structural RC stilt columns, edge beams, posts and pergola beams"),
    "A-STAIR": (5, 25, "Continuous", 1, "Entrance steps, stairs and circulation landings"),
    "A-ROOF": (1, 35, "Continuous", 1, "Roof slabs, parapets, pergolas, canopies and solar PV arrays"),
    "A-FLOOR": (8, 18, "Continuous", 1, "Stilt plinths, typical floor slabs, balconies and verandah paving"),
    "A-DIM": (2, 13, "Continuous", 1, "Architectural dimensions"),
    "A-TEXT": (7, 15, "Continuous", 1, "Unit numbers, block/room labels, notes and schedules"),
    "A-LEVEL": (7, 15, "Continuous", 1, "NGL, FGL, plinth, FFL, sill, lintel, roof and peak datum markers"),
    "A-SECTION": (1, 35, "PHANTOM", 1, "Longitudinal & transverse section cutting planes"),
    "A-ELEVATION": (7, 25, "Continuous", 1, "Elevation visible building profiles and callout markers"),
    "A-HATCH": (8, 9, "Continuous", 1, "Section cut poche, concrete/masonry/glazing/earth hatches"),
    "A-GRID": (8, 13, "CENTER", 1, "Structural column & block grid lines"),
    "A-DETAIL": (3, 25, "Continuous", 1, "Enlarged construction junction details, railings and balconies"),
    "A-SITE": (94, 18, "Continuous", 1, "Site boundary wall, roads, parking bays, plaza, play area, garden, trees"),
    "A-HIDDEN": (8, 18, "DASHED", 1, "Overhead projections, beams, canopies and indicative foundations"),
    "A-ANNO-TTLB": (7, 35, "Continuous", 1, "A1 sheet border and title block"),
    "A-ANNO-TTLB-THIN": (7, 13, "Continuous", 1, "Title block inner partition lines"),
    "A-VPORT": (8, 13, "Continuous", 0, "Paper space viewports (non-plotted)"),
}

SCALES = (10, 15, 20, 25, 50, 75, 100, 125, 150, 200, 250, 300, 400, 500)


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
        ds.dxf.dimtxt = 2.0
        ds.dxf.dimblk = "ARCHTICK"
        ds.dxf.dimasz = 1.4
        ds.dxf.dimexe = 1.2
        ds.dxf.dimexo = 1.4
        ds.dxf.dimgap = 0.75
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


class Pen:
    """Model-space drafting pen in millimetres with an offset and text-aware extents."""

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

    def hatch(self, geom, layer: str = "A-HATCH", pattern: str = "SOLID", scale: float = 1.0, angle: float = 0.0, **attrs):
        def _split_holes(p: Polygon) -> list[Polygon]:
            if not p.interiors:
                return [p]
            minx, miny, maxx, maxy = p.bounds
            cx = p.interiors[0].centroid.x
            if not (minx + 1.0 < cx < maxx - 1.0):
                cx = (minx + maxx) * 0.5
            left = p.intersection(box(minx - 1.0, miny - 1.0, cx, maxy + 1.0))
            right = p.intersection(box(cx, miny - 1.0, maxx + 1.0, maxy + 1.0))
            out_p: list[Polygon] = []
            for sub in multipolygons(left) + multipolygons(right):
                out_p.extend(_split_holes(sub))
            return out_p

        polys: list[Polygon] = []
        for p in multipolygons(geom):
            if p.area > 10.0:
                polys.extend([sp for sp in _split_holes(p) if sp.area > 10.0])
        if not polys:
            return None
        h = self.msp.add_hatch(dxfattribs={"layer": layer, **attrs})
        if pattern == "SOLID":
            h.set_solid_fill(color=attrs.get("color", 8))
        else:
            h.set_pattern_fill(pattern, scale=scale, angle=angle)
        for poly in polys:
            h.paths.add_polyline_path([self.P(*c) for c in poly.exterior.coords[:-1]], is_closed=True, flags=1)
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

    def text(self, s: str, pos: tuple[float, float], size_mm: float, layer: str = "A-TEXT", align: str = "MIDDLE_CENTER", rot: float = 0.0, **attrs):
        t = self.msp.add_text(s, height=self.paper(size_mm), rotation=rot, dxfattribs={"layer": layer, "style": TEXT_STYLE, **attrs})
        t.set_placement(self.P(*pos), align=TextEntityAlignment[align])
        w, h = len(s) * self.paper(size_mm) * 0.85, self.paper(size_mm) * 1.15
        fx = {"LEFT": 0.0, "CENTER": -0.5, "RIGHT": -1.0}[align.split("_")[-1]]
        fy = {"BOTTOM": 0.0, "MIDDLE": -0.5, "TOP": -1.0}[align.split("_")[0]]
        r = math.radians(rot)
        for dx, dy in ((0, 0), (w, 0), (w, h), (0, h)):
            u, v = dx + fx * w, dy + fy * h
            self.P(pos[0] + u * math.cos(r) - v * math.sin(r), pos[1] + u * math.sin(r) + v * math.cos(r))
        return t

    def dim(self, p1: tuple[float, float], p2: tuple[float, float], base: tuple[float, float], angle: float = 0.0, text: str | None = None):
        d = self.msp.add_linear_dim(base=self.P(*base), p1=self.P(*p1), p2=self.P(*p2), angle=angle,
                                    dimstyle=f"A-{self.scale}", text=text or "<>", dxfattribs={"layer": "A-DIM"})
        d.render()
        return d

    def dim_chain(self, points: list[float], offset_pos: float, horizontal: bool = True, min_step: float = 30.0):
        pts = sorted(set(round(p, 1) for p in points))
        pts = [p for i, p in enumerate(pts) if i == 0 or p - pts[i - 1] >= min_step]
        for a, b in zip(pts, pts[1:]):
            if horizontal:
                self.dim((a, offset_pos), (b, offset_pos), (a, offset_pos), 0.0)
            else:
                self.dim((offset_pos, a), (offset_pos, b), (offset_pos, a), 90.0)

    def level_tag(self, x: float, z_mm: float, label: str, side: str = "right", dy_paper_mm: float = 0.0):
        s = self.paper(1.9)
        d = 1 if side == "right" else -1
        elbow = self.paper(4.0) * d
        tail = self.paper(34.0) * d
        z_lbl = z_mm + self.paper(dy_paper_mm)
        self.pline([(x, z_mm), (x + elbow, z_lbl), (x + tail, z_lbl)], "A-LEVEL")
        self.pline([(x, z_mm), (x + d * s * 0.7, z_mm + s), (x - d * s * 0.7, z_mm + s)], "A-LEVEL", close=True)
        align = "BOTTOM_RIGHT" if side == "right" else "BOTTOM_LEFT"
        self.text(label, (x + tail, z_lbl + self.paper(0.6)), 1.65, "A-LEVEL", align)

    def leader(self, pts: list[tuple[float, float]], label: str, align: str = "MIDDLE_LEFT", size_mm: float = 1.75):
        self.pline(pts, "A-TEXT")
        self.circle(pts[0], self.paper(0.5), "A-TEXT")
        dx = self.paper(1.4) * (1 if "LEFT" in align else -1)
        self.text(label, (pts[-1][0] + dx, pts[-1][1]), size_mm, "A-TEXT", align)


def ptext(lay, s: str, x: float, y: float, h: float, align: str = "BOTTOM_LEFT", layer: str = "A-TEXT", rot: float = 0.0):
    t = lay.add_text(s, height=h, rotation=rot, dxfattribs={"layer": layer, "style": TEXT_STYLE})
    t.set_placement((x, y), align=TextEntityAlignment[align])
    return t


class Table:
    """Paper-space architectural schedule table with auto word wrapping."""

    def __init__(self, lay, x: float, y: float, widths: list[float], row_h: float = 5.4, text_h: float = 1.85) -> None:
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
        y -= self._row(y, headers, bold=True)
        for r in rows:
            y -= self._row(y, r, bold=False, align_last=align_last)
        self.lay.add_lwpolyline([(self.x, self.y), (self.x + w, self.y), (self.x + w, y), (self.x, y)],
                                close=True, dxfattribs={"layer": "A-ANNO-TTLB"})
        return y

    def _row(self, y_top: float, cells: list[str], bold: bool = False, align_last: str = "LEFT") -> float:
        wrapped_cells: list[list[str]] = []
        max_lines = 1
        for cw, val in zip(self.widths, cells):
            max_chars = max(6, int((cw - 3.0) / (self.text_h * 0.54)))
            s = str(val)
            if len(s) <= max_chars or bold:
                wrapped_cells.append([s])
            else:
                words, lines, cur = s.split(), [], ""
                for w_tok in words:
                    if len(cur) + len(w_tok) + 1 <= max_chars:
                        cur = f"{cur} {w_tok}".strip()
                    else:
                        if cur:
                            lines.append(cur)
                        cur = w_tok
                if cur:
                    lines.append(cur)
                wrapped_cells.append(lines or [s])
                max_lines = max(max_lines, len(lines))

        rh = self.row_h + (max_lines - 1) * (self.text_h * 1.45)
        x = self.x
        y_bot = y_top - rh
        line_h = self.text_h * 1.45
        for idx, (cw, lines) in enumerate(zip(self.widths, wrapped_cells)):
            self.lay.add_line((x, y_top), (x + cw, y_top), dxfattribs={"layer": "A-ANNO-TTLB-THIN"})
            self.lay.add_line((x, y_top), (x, y_bot), dxfattribs={"layer": "A-ANNO-TTLB-THIN"})
            if bold:
                self.lay.add_line((x, y_bot), (x + cw, y_bot), dxfattribs={"layer": "A-ANNO-TTLB"})
            block_h = len(lines) * line_h
            y_start = y_top - (rh - block_h) * 0.5 - line_h * 0.5
            for li, ltxt in enumerate(lines):
                yl = y_start - li * line_h
                if idx == len(self.widths) - 1 and align_last == "RIGHT":
                    ptext(self.lay, ltxt, x + cw - 1.5, yl, self.text_h, "MIDDLE_RIGHT", "A-TEXT")
                else:
                    ptext(self.lay, ltxt, x + 1.5, yl, self.text_h, "MIDDLE_LEFT", "A-TEXT")
            x += cw
        self.lay.add_line((x, y_top), (x, y_bot), dxfattribs={"layer": "A-ANNO-TTLB-THIN"})
        return rh
