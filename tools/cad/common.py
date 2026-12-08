"""Document setup, layer standard and the drawing pen used by every drawing.

Model space is drawn full size in millimetres. Plan coordinates are the site
coordinates of design/layout.json (metres) multiplied by 1000, so the ground
floor plans of every building sit in their true positions.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
LAYOUT = json.loads((ROOT / "design" / "layout.json").read_text(encoding="utf-8"))
PROGRAMME = json.loads((ROOT / "design" / "programme.json").read_text(encoding="utf-8"))
MM = 1000.0
TEXT_STYLE = "ARCH"

# name: (ACI colour, lineweight in 1/100 mm, linetype, description)
LAYERS = {
    "A-WALL-EXT": (7, 50, "Continuous", "External walls (cut)"),
    "A-WALL-INT": (7, 30, "Continuous", "Internal walls and partitions (cut)"),
    "A-WALL-HATCH": (8, 9, "Continuous", "Wall poche hatch"),
    "S-COLS": (7, 50, "Continuous", "Structural columns"),
    "S-STRC": (7, 40, "Continuous", "Slabs, beams, footings, plinths"),
    "S-STRC-HATCH": (8, 9, "Continuous", "Structure hatch"),
    "A-DOOR": (3, 25, "Continuous", "Doors and swings"),
    "A-GLAZ": (4, 25, "Continuous", "Windows and glazing"),
    "A-STAIR": (5, 25, "Continuous", "Staircases, ramps, steps, lifts"),
    "A-RAIL": (5, 25, "Continuous", "Railings and balustrades"),
    "A-FURN": (6, 18, "Continuous", "Loose and fixed furniture"),
    "P-SANR": (6, 18, "Continuous", "Sanitary fixtures"),
    "A-KITCH": (6, 18, "Continuous", "Kitchen fixtures and equipment"),
    "A-FLOR": (8, 18, "Continuous", "Floor edges, plinth edges, paving"),
    "A-ROOF": (1, 35, "Continuous", "Roof outlines and ridges"),
    "A-ELEV": (7, 35, "Continuous", "Elevation outlines"),
    "A-ELEV-DETL": (8, 18, "Continuous", "Elevation secondary lines"),
    "A-ELEV-GRND": (7, 70, "Continuous", "Ground line"),
    "A-HATCH": (8, 9, "Continuous", "Material hatches"),
    "A-SECT": (1, 35, "PHANTOM", "Section cut lines and markers"),
    "A-GRID": (8, 13, "CENTER", "Centre lines and grids"),
    "A-HIDDEN": (8, 18, "DASHED", "Hidden and overhead elements"),
    "A-ANNO-DIMS": (2, 13, "Continuous", "Dimensions"),
    "A-ANNO-TEXT": (7, 15, "Continuous", "Room labels and notes"),
    "A-ANNO-SYMB": (7, 15, "Continuous", "Level markers, tags, north arrow"),
    "A-ANNO-TTLB": (7, 35, "Continuous", "Sheet border and title block"),
    "A-ANNO-TTLB-THIN": (7, 13, "Continuous", "Title block secondary lines"),
    "A-SITE": (8, 18, "Continuous", "Site and landscape"),
    "A-VPORT": (8, 13, "Continuous", "Viewports (not plotted)"),
}

SCALES = (25, 50, 100, 200, 500)


def new_document():
    doc = ezdxf.new("R2018", setup=True, units=4)
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LUNITS"] = 2
    doc.header["$INSUNITS"] = 4
    doc.header["$PSLTSCALE"] = 0
    doc.header["$LWDISPLAY"] = 1
    doc.header["$PSTYLEMODE"] = 1
    for name, (color, lw, lt, desc) in LAYERS.items():
        layer = doc.layers.add(name, color=color, linetype=lt, lineweight=lw)
        layer.description = desc
    doc.layers.get("A-VPORT").dxf.plot = 0
    doc.styles.add(TEXT_STYLE, font="arial.ttf")
    for s in SCALES:
        ds = doc.dimstyles.new(f"A-{s}")
        ds.dxf.dimtxsty = TEXT_STYLE
        ds.dxf.dimscale = s
        ds.dxf.dimtxt = 2.0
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


def mm(v):
    return v * MM


class Pen:
    """Draws into model space with an offset; sizes for annotation are paper millimetres."""

    def __init__(self, msp, scale, ox=0.0, oy=0.0):
        self.msp = msp
        self.scale = scale
        self.ox = ox
        self.oy = oy
        self.ext = [math.inf, math.inf, -math.inf, -math.inf]

    # -- coordinates --------------------------------------------------------------
    def P(self, x, y):
        X, Y = x + self.ox, y + self.oy
        e = self.ext
        e[0], e[1], e[2], e[3] = min(e[0], X), min(e[1], Y), max(e[2], X), max(e[3], Y)
        return (X, Y)

    def paper(self, size_mm):
        return size_mm * self.scale

    def extents(self):
        return tuple(self.ext)

    # -- primitives -----------------------------------------------------------------
    def lt(self, layer, attrs):
        """Scale dashed linetypes so dashes read at the drawing's plot scale."""
        if LAYERS.get(layer, (0, 0, "Continuous"))[2] != "Continuous" and "ltscale" not in attrs:
            attrs = {**attrs, "ltscale": self.scale * 2.4}
        return attrs

    def line(self, a, b, layer, **attrs):
        return self.msp.add_line(self.P(*a), self.P(*b), dxfattribs={"layer": layer, **self.lt(layer, attrs)})

    def pline(self, pts, layer, close=False, **attrs):
        return self.msp.add_lwpolyline([self.P(*p) for p in pts], close=close,
                                       dxfattribs={"layer": layer, **self.lt(layer, attrs)})

    def rect(self, x0, y0, x1, y1, layer, **attrs):
        return self.pline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer, close=True, **attrs)

    def circle(self, c, r, layer, **attrs):
        return self.msp.add_circle(self.P(*c), r, dxfattribs={"layer": layer, **self.lt(layer, attrs)})

    def arc(self, c, r, a0, a1, layer, **attrs):
        return self.msp.add_arc(self.P(*c), r, a0, a1, dxfattribs={"layer": layer, **self.lt(layer, attrs)})

    def hatch(self, geom, layer, pattern="SOLID", scale=1.0, angle=0.0, **attrs):
        """Hatch a shapely (Multi)Polygon, holes included."""
        polys = [geom] if isinstance(geom, Polygon) else list(getattr(geom, "geoms", []))
        polys = [p for p in polys if isinstance(p, Polygon) and not p.is_empty and p.area > 1.0]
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

    def outline(self, geom, layer, **attrs):
        polys = [geom] if isinstance(geom, Polygon) else list(getattr(geom, "geoms", []))
        for poly in polys:
            if not isinstance(poly, Polygon) or poly.is_empty:
                continue
            self.pline(list(poly.exterior.coords[:-1]), layer, close=True, **attrs)
            for ring in poly.interiors:
                self.pline(list(ring.coords[:-1]), layer, close=True, **attrs)

    def lines(self, geom, layer, **attrs):
        """Draw a shapely line geometry (result of clipping)."""
        if geom.is_empty:
            return
        parts = [geom] if isinstance(geom, LineString) else list(getattr(geom, "geoms", []))
        for g in parts:
            if isinstance(g, LineString) and g.length > 0.5:
                pts = list(g.coords)
                if len(pts) == 2:
                    self.line(pts[0], pts[1], layer, **attrs)
                else:
                    self.pline(pts, layer, **attrs)

    def text(self, s, pos, size_mm, layer="A-ANNO-TEXT", align="MIDDLE_CENTER", rot=0.0, **attrs):
        t = self.msp.add_text(s, height=self.paper(size_mm), rotation=rot,
                              dxfattribs={"layer": layer, "style": TEXT_STYLE, **attrs})
        t.set_placement(self.P(*pos), align=TextEntityAlignment[align])
        # include the approximate text box in the drawing extents
        w, h = len(s) * self.paper(size_mm) * 0.74, self.paper(size_mm)
        fx = {"LEFT": 0.0, "CENTER": -0.5, "RIGHT": -1.0}[align.split("_")[-1]]
        fy = {"BOTTOM": 0.0, "MIDDLE": -0.5, "TOP": -1.0}[align.split("_")[0]]
        r = math.radians(rot)
        for dx, dy in ((0, 0), (w, 0), (w, h), (0, h)):
            u, v = dx + fx * w, dy + fy * h
            self.P(pos[0] + u * math.cos(r) - v * math.sin(r), pos[1] + u * math.sin(r) + v * math.cos(r))
        return t

    def dim(self, p1, p2, base, angle=0.0, text=None, layer="A-ANNO-DIMS"):
        d = self.msp.add_linear_dim(base=self.P(*base), p1=self.P(*p1), p2=self.P(*p2), angle=angle,
                                    dimstyle=f"A-{self.scale}", text=text or "<>",
                                    dxfattribs={"layer": layer})
        d.render()
        return d

    def dim_chain(self, points, offset_pos, horizontal=True, layer="A-ANNO-DIMS"):
        """Chain of linear dimensions between sorted points along x (horizontal) or y."""
        pts = sorted(set(round(p, 1) for p in points))
        pts = [p for i, p in enumerate(pts) if i == 0 or p - pts[i - 1] >= 20]
        for a, b in zip(pts, pts[1:]):
            if horizontal:
                self.dim((a, offset_pos), (b, offset_pos), (a, offset_pos), 0)
            else:
                self.dim((offset_pos, a), (offset_pos, b), (offset_pos, a), 90)

    def insert(self, block, pos, rot=0.0, scale=1.0, layer="0", attribs=None):
        ref = self.msp.add_blockref(block, self.P(*pos), dxfattribs={
            "rotation": rot, "xscale": scale, "yscale": scale, "zscale": scale, "layer": layer})
        if attribs:
            ref.add_auto_attribs(attribs)
        return ref


def rect_poly(x0, y0, x1, y1):
    return box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def union(polys):
    polys = [p for p in polys if p is not None and not p.is_empty]
    return unary_union(polys) if polys else Polygon()


def as_lines(segments):
    return MultiLineString([LineString(s) for s in segments if s[0] != s[1]])


def buildings(ids=None):
    return [b for b in LAYOUT["buildings"] if ids is None or b["id"] in ids]


def rooms_of(bid, level=None):
    return [r for r in LAYOUT["rooms"] if r["building"] == bid and (level is None or r["level"] == level)]


def fmt_level(z_m):
    v = round(z_m * MM)
    return "±0.000" if v == 0 else f"{'+' if v > 0 else '-'}{abs(v) / 1000:.3f}"


def multipolygons(geom):
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]


def parapet_segments(p):
    """Axis-aligned segments (axis, c, a, b) of a parapet given as a rect or an open polyline."""
    if "rect" in p:
        x0, y0, x1, y1 = p["rect"]
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    else:
        pts = [tuple(q) for q in p["points"]]
    segs = []
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if abs(ya - yb) < 1e-9:
            segs.append(("x", ya, min(xa, xb), max(xa, xb)))
        else:
            segs.append(("y", xa, min(ya, yb), max(ya, yb)))
    return segs
