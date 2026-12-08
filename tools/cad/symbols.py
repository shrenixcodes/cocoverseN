"""Block definitions: plan symbols for furniture and fixtures (full size, mm) and
annotation symbols (paper mm, inserted at the drawing scale).

Furniture blocks use the catalogue footprints from tools/furniture.py, so plans
and the SketchUp model agree. Block origin is the item centre; the item's front
faces +y, matching the rotation convention of the layout data.
"""

from __future__ import annotations

import math

from .common import LAYOUT, TEXT_STYLE

SANITARY = {"wc", "vanity", "shower", "bathtub", "wc_cubicle", "basin_counter", "basin_pair", "urinal",
            "wc_accessible"}
KITCHEN = {"kitchen_counter", "kitchen_island", "kitchen_range", "kitchen_sink", "buffet_counter", "bar_counter"}


def layer_for(name):
    if name in SANITARY:
        return "P-SANR"
    if name in KITCHEN:
        return "A-KITCH"
    return "A-FURN"


def block_name(name):
    return f"FURN-{name.upper()}"


class Sym:
    def __init__(self, blk):
        self.b = blk

    def rect(self, x0, y0, x1, y1):
        self.b.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True)

    def line(self, a, b, **attrs):
        self.b.add_line(a, b, dxfattribs=attrs)

    def circle(self, c, r, **attrs):
        self.b.add_circle(c, r, dxfattribs=attrs)

    def arc(self, c, r, a0, a1):
        self.b.add_arc(c, r, a0, a1)

    def ellipse(self, c, rx, ry):
        self.b.add_ellipse(c, major_axis=(rx, 0) if rx >= ry else (0, ry), ratio=min(rx, ry) / max(rx, ry))

    def chair(self, x, y, facing):
        """Chair 450 square with its back away from `facing` (n/s/e/w is where the sitter looks)."""
        self.rect(x - 225, y - 225, x + 225, y + 225)
        if facing == "n":
            self.line((x - 225, y - 160), (x + 225, y - 160))
        elif facing == "s":
            self.line((x - 225, y + 160), (x + 225, y + 160))
        elif facing == "e":
            self.line((x - 160, y - 225), (x - 160, y + 225))
        else:
            self.line((x + 160, y - 225), (x + 160, y + 225))


def define_furniture(doc):
    cat = LAYOUT["catalogue"]
    for name, (w, d, _h) in cat.items():
        W, D = w * 1000, d * 1000
        blk = doc.blocks.new(block_name(name))
        s = Sym(blk)
        hw, hd = W / 2, D / 2
        if name == "bed_king":
            s.rect(-hw, -hd, hw, hd)
            s.rect(-hw, -hd, hw, -hd + 80)
            for x in (-450, 450):
                s.rect(x - 350, -hd + 130, x + 350, -hd + 530)
            s.line((-hw, -hd + 700), (hw, -hd + 700))
            s.line((-hw, -hd + 700), (-hw + 400, -hd + 1000))
        elif name in ("nightstand", "concierge_desk", "workbench", "stage", "bench", "daybed"):
            s.rect(-hw, -hd, hw, hd)
            if name == "daybed":
                s.rect(-hw + 60, -hd + 60, hw - 60, hd - 60)
        elif name == "wardrobe":
            s.rect(-hw, -hd, hw, hd)
            s.line((-hw + 50, 0), (hw - 50, 0))
            for x in (-hw / 2, 0, hw / 2):
                s.line((x, hd - 60), (x + 100, hd - 60))
        elif name in ("desk", "office_desk"):
            s.rect(-hw, -hd, hw, hd)
            s.chair(0, hd + 350, "s")
        elif name in ("lounge_chair", "armchair"):
            s.rect(-hw, -hd, hw, hd)
            s.line((-hw, -hd + 180), (hw, -hd + 180))
            s.line((-hw + 120, -hd + 180), (-hw + 120, hd))
            s.line((hw - 120, -hd + 180), (hw - 120, hd))
        elif name in ("side_table", "cocktail", "bar_stool", "bollard"):
            s.circle((0, 0), hw)
        elif name == "wc":
            s.rect(-hw, -hd, hw, -hd + 200)
            s.ellipse((0, -hd + 200 + 240), 180, 250)
        elif name == "vanity":
            s.rect(-hw, -hd, hw, hd)
            s.ellipse((0, 30), 250, 160)
        elif name == "shower":
            s.rect(-hw, -hd, hw, hd)
            s.line((-hw, -hd), (hw, hd))
            s.line((-hw, hd), (hw, -hd))
            s.circle((0, 0), 50)
        elif name == "bathtub":
            s.rect(-hw, -hd, hw, hd)
            s.rect(-hw + 80, -hd + 80, hw - 80, hd - 80)
            s.circle((0, -hd + 250), 35)
        elif name == "bistro_set":
            s.circle((0, 0), 350)
            s.chair(0, -650, "n")
            s.chair(0, 650, "s")
        elif name == "table4":
            s.rect(-500, -500, 500, 500)
            s.chair(0, -850, "n")
            s.chair(0, 850, "s")
            s.chair(-850, 0, "e")
            s.chair(850, 0, "w")
        elif name == "table2":
            s.rect(-400, -400, 400, 400)
            s.chair(0, -700, "n")
            s.chair(0, 700, "s")
        elif name == "round10":
            s.circle((0, 0), 900)
            for i in range(10):
                a = 2 * math.pi * i / 10
                s.circle((1250 * math.cos(a), 1250 * math.sin(a)), 220)
        elif name == "lounge_set":
            s.rect(-1100, -hd + 100, 1100, -hd + 1000)
            s.line((-1100, -hd + 300), (1100, -hd + 300))
            for sx in (-1, 1):
                x = sx * 1300
                s.rect(x - 420, 200, x + 420, 1050)
                bx = x + 250 if sx > 0 else x - 420
                s.rect(bx, 200, bx + 170, 1050)
            s.rect(-600, -350, 600, 350)
        elif name == "feature_table":
            s.circle((0, 0), hw)
            s.circle((0, 0), 500)
        elif name in ("reception_desk", "bar_counter", "kitchen_counter", "kitchen_island"):
            s.rect(-hw, -hd, hw, hd)
            s.line((-hw, hd - 60), (hw, hd - 60))
        elif name == "buffet_counter":
            s.rect(-hw, -hd, hw, hd)
            for i in range(4):
                x0 = -hw + 150 + i * (W - 300) / 4
                s.rect(x0 + 40, -hd + 150, x0 + (W - 300) / 4 - 40, hd - 150)
        elif name == "boardroom":
            s.rect(-2400, -700, 2400, 700)
            for i in range(6):
                x = -2000 + 800 * i
                s.circle((x, -1100), 240)
                s.circle((x, 1100), 240)
        elif name == "wc_cubicle":
            s.line((-hw, -hd), (-hw, hd))
            s.line((hw, -hd), (hw, hd))
            s.line((-hw, hd), (-hw + 150, hd))
            s.line((hw - 250, hd), (hw, hd))
            s.line((-hw + 150, hd), (-hw + 150, hd - 600))
            s.arc((-hw + 150, hd), 600, 270, 360)
            s.rect(-200, -hd, 200, -hd + 200)
            s.ellipse((0, -hd + 440), 180, 250)
        elif name in ("basin_counter", "basin_pair"):
            s.rect(-hw, -hd, hw, hd)
            n = 3 if name == "basin_counter" else 2
            for i in range(n):
                x = -hw + W * (i + 0.5) / n
                s.ellipse((x, 20), 220, 150)
        elif name == "urinal":
            s.rect(-hw, -hd, hw, -hd + 120)
            s.arc((0, -hd + 120), hw, 180, 360)
            s.line((-hw, -hd + 120), (-hw, -hd + 120))
        elif name == "wc_accessible":
            s.rect(-hw, -hd, hw, hd)
            s.rect(-hw + 150, -hd, -hw + 550, -hd + 200)
            s.ellipse((-hw + 350, -hd + 440), 180, 250)
            s.rect(hw - 700, -hd, hw - 150, -hd + 450)
            s.ellipse((hw - 425, -hd + 220), 200, 140)
            s.line((-hw + 30, -hd + 300), (-hw + 30, -hd + 1200))
            s.line((-hw + 600, -hd + 60), (-hw + 1400, -hd + 60))
            s.circle((150, 150), 750, linetype="DASHED", ltscale=20)
            s.line((hw - 1050, hd), (hw - 1050, hd - 900))
            s.arc((hw - 1050, hd), 900, 270, 360)
        elif name == "kitchen_range":
            s.rect(-hw, -hd, hw, hd)
            for x in (-600, -200, 200, 600):
                s.circle((x, 0), 150)
        elif name == "kitchen_sink":
            s.rect(-hw, -hd, hw, hd)
            s.rect(-hw + 60, -hd + 60, -60, hd - 60)
            s.rect(60, -hd + 60, hw - 60, hd - 60)
            s.circle((-hw / 2, 0), 30)
            s.circle((hw / 2, 0), 30)
        elif name in ("shelving", "equipment"):
            s.rect(-hw, -hd, hw, hd)
            s.line((-hw, -hd), (hw, hd))
            s.line((-hw, hd), (hw, -hd))
        elif name == "washer":
            s.rect(-hw, -hd, hw, hd)
            s.circle((0, 0), hw * 0.7)
        elif name == "sun_lounger":
            s.rect(-hw, -hd, hw, hd)
            s.line((-hw, -hd + 600), (hw, -hd + 600))
        elif name == "umbrella":
            s.circle((0, 0), hw)
            s.circle((0, 0), 40)
        elif name == "lantern_post":
            s.rect(-hw, -hd, hw, hd)
        elif name == "car":
            s.rect(-hw, -hd, hw, hd)
            s.rect(-hw + 120, -1100, hw - 120, 1000)
        else:
            s.rect(-hw, -hd, hw, hd)


def define_annotation(doc):
    # North arrow, 20 mm on paper.
    b = doc.blocks.new("ANNO-NORTH")
    b.add_circle((0, 0), 9)
    b.add_lwpolyline([(0, 11), (4, -7), (0, -4), (-4, -7)], close=True)
    h = b.add_hatch()
    h.set_solid_fill(color=7)
    h.paths.add_polyline_path([(0, 11), (0, -4), (-4, -7)], is_closed=True)
    t = b.add_text("N", height=4, dxfattribs={"style": TEXT_STYLE})
    t.set_placement((0, 15), align=_align("MIDDLE_CENTER"))
    # Level marker: triangle sitting on a line, text written separately.
    b = doc.blocks.new("ANNO-LEVEL")
    b.add_lwpolyline([(0, 0), (-1.8, 2.6), (1.8, 2.6)], close=True)
    h = b.add_hatch()
    h.set_solid_fill(color=7)
    h.paths.add_polyline_path([(0, 0), (-1.8, 2.6), (0, 2.6)], is_closed=True)
    b.add_line((-1.8, 2.6), (14, 2.6))
    # Section / drawing reference bubble (text written separately).
    b = doc.blocks.new("ANNO-BUBBLE")
    b.add_circle((0, 0), 6)
    b.add_line((-6, 0), (6, 0))


def _align(name):
    from ezdxf.enums import TextEntityAlignment
    return TextEntityAlignment[name]
