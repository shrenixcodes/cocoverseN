"""Enlarged details: staircase section, and the tables drawn on paper space sheets."""

from __future__ import annotations

import math

from shapely.geometry import Polygon

from .common import LAYOUT, PROGRAMME, TEXT_STYLE, Pen, fmt_level, rect_poly
from .plans import ENCLOSED, TYPES

M = 1000.0


def stair_geometry(st):
    x0, y0, x1, y1 = st["rect"]
    rise = st["z1"] - st["z0"]
    risers = math.ceil(rise / 0.175)
    risers += risers % 2
    rh = rise / risers
    per = risers // 2
    landing = 1.4
    tread = ((y1 - y0) - landing) / per
    return {"risers": risers, "rh": rh, "per": per, "landing": landing, "tread": tread,
            "x0": x0, "y0": y0, "x1": x1, "y1": y1, "z0": st["z0"], "z1": st["z1"]}


def stair_section(pen: Pen, st, slab_t=0.25):
    """Section through flight A of a dog-leg stair (1:25), u = y, v = z, in mm."""
    g = stair_geometry(st)
    rh, tr, per = g["rh"] * M, g["tread"] * M, g["per"]
    y0, y1 = g["y0"] * M, g["y1"] * M
    z0, z1 = g["z0"] * M, g["z1"] * M
    landing = g["landing"] * M
    zl = z0 + per * rh
    # flight A (cut) rising toward +y
    pts = [(y0, z0)]
    y, z = y0, z0
    for _ in range(per):
        z += rh
        pts.append((y, z))
        y += tr
        pts.append((y, z))
    slope = math.atan2(per * rh, per * tr)
    k = 150 / math.cos(slope)
    waist = [(pts[-1][0], pts[-1][1] - k), (y0, z0 - k)]
    poly = Polygon(pts + waist).buffer(0)
    pen.hatch(poly, "S-STRC-HATCH", "ANSI31", scale=pen.scale * 0.4)
    pen.pline(pts + waist + [pts[0]], "A-STAIR", lineweight=50)
    # nosings
    for i in range(per):
        yy, zz = y0 + i * tr, z0 + (i + 1) * rh
        pen.line((yy - 25, zz), (yy + 25, zz), "A-STAIR")
    # landing slab (cut)
    land = rect_poly(y1 - landing, zl - 200, y1, zl)
    pen.hatch(land, "S-STRC-HATCH", "SOLID")
    pen.outline(land, "S-STRC")
    # flight B (beyond) descending back toward y0
    ptsb = [(y1 - landing, zl)]
    y, z = y1 - landing, zl
    for _ in range(per):
        z += rh
        ptsb.append((y, z))
        y -= tr
        ptsb.append((y, z))
    pen.pline(ptsb, "A-STAIR")
    # floor slabs
    pen.rect(y0 - 1500, z0 - 150, y0, z0, "S-STRC")
    pen.hatch(rect_poly(y0 - 1500, z0 - 150, y0, z0), "S-STRC-HATCH", "SOLID")
    upper = rect_poly(y0 - 1500, z1 - slab_t * M, y0 + 0.0, z1)
    pen.hatch(upper, "S-STRC-HATCH", "SOLID")
    pen.outline(upper, "S-STRC")
    pen.line((y0 - 2000, z0 - 150), (y1 + 800, z0 - 150), "A-ELEV")
    # handrail 900 above pitch line
    hr = [(y0 + tr * 0.5, z0 + rh + 900), (y0 + tr * (per - 0.5), z0 + per * rh + 900)]
    pen.line(*hr, "A-RAIL")
    pen.line((y1 - landing, zl + 1100), (y1, zl + 1100), "A-RAIL")
    # dimensions
    pen.dim((y0, z0 - 600), (y0 + per * tr, z0 - 600), (y0, z0 - 600))
    pen.dim((y1 - landing, z0 - 600), (y1, z0 - 600), (y1 - landing, z0 - 600))
    pen.dim((y1 + 600, z0), (y1 + 600, zl), (y1 + 600, z0), 90)
    pen.dim((y1 + 600, zl), (y1 + 600, z1), (y1 + 600, zl), 90)
    pen.dim((y0 + tr, z0 + 2 * rh + 200), (y0 + 2 * tr, z0 + 2 * rh + 200), (y0 + tr, z0 + 2 * rh + 200))
    pen.dim((y0 + 2 * tr + 250, z0 + 2 * rh), (y0 + 2 * tr + 250, z0 + 3 * rh), (y0 + 2 * tr + 250, z0 + 2 * rh), 90)
    notes = [
        f"{g['risers']} RISERS @ {rh:.1f} = {(z1 - z0):.0f}; {g['risers'] - 2} TREADS @ {tr:.0f} (2 FLIGHTS OF {per} RISERS)",
        "150 RCC WAIST SLAB, 25 HONED SANDSTONE TREADS AND RISERS, ANTI-SLIP NOSING",
        "BRONZE HANDRAIL 900 ABOVE PITCH LINE, 1100 AT LANDING; BALUSTERS AT 100 MAX GAP",
        f"LANDING {landing:.0f} DEEP AT {fmt_level(zl / M)}",
    ]
    for i, t in enumerate(notes):
        pen.text(t, (y0 - 1500, z1 + pen.paper(6 + 4 * i)), 2.0, "A-ANNO-TEXT", align="BOTTOM_LEFT")
    for z, lab in ((z0, "FFL"), (zl, "LANDING"), (z1, "FFL L1")):
        pen.insert("ANNO-LEVEL", (y1 + 1800, z), scale=pen.scale, layer="A-ANNO-SYMB")
        pen.text(f"{lab} {fmt_level(z / M)}", (y1 + 1800 + pen.paper(2.5), z + pen.paper(3.6)), 2.0,
                 "A-ANNO-SYMB", align="BOTTOM_LEFT")


# ---------------------------------------------------------------------------------
# Paper space tables


class Table:
    def __init__(self, layout, x, y, widths, row_h=6.0, text_h=2.2):
        self.lay = layout
        self.x = x
        self.y = y
        self.widths = widths
        self.row_h = row_h
        self.text_h = text_h

    def text(self, s, x, y, h, align="MIDDLE_LEFT", layer="A-ANNO-TEXT"):
        from ezdxf.enums import TextEntityAlignment
        t = self.lay.add_text(str(s), height=h, dxfattribs={"layer": layer, "style": TEXT_STYLE})
        t.set_placement((x, y), align=TextEntityAlignment[align])

    def draw(self, title, header, rows):
        x0, y = self.x, self.y
        total = sum(self.widths)
        self.text(title, x0, y + 4, 4.0, "BOTTOM_LEFT")
        allrows = [header] + rows
        for i, row in enumerate(allrows):
            y1 = y - self.row_h
            lw = 35 if i == 0 else 13
            self.lay.add_line((x0, y1), (x0 + total, y1), dxfattribs={"layer": "A-ANNO-TTLB-THIN", "lineweight": lw})
            cx = x0
            for w, cell in zip(self.widths, row):
                self.text(cell, cx + 1.5, y - self.row_h / 2, self.text_h if i else self.text_h * 1.05)
                cx += w
            y = y1
        top = self.y
        self.lay.add_lwpolyline([(x0, top), (x0 + total, top), (x0 + total, y), (x0, y)], close=True,
                                dxfattribs={"layer": "A-ANNO-TTLB"})
        cx = x0
        for w in self.widths[:-1]:
            cx += w
            self.lay.add_line((cx, top), (cx, y), dxfattribs={"layer": "A-ANNO-TTLB-THIN"})
        return y


def opening_rows():
    desc = {
        "door": "Teak flush door, hardwood frame, SS hardware",
        "window": "Bronze aluminium window, DGU, fixed + casement",
        "shutter": "Motorised rolling steel shutter",
    }
    rows = []
    for (kind, w, h, sill), t in TYPES.types.items():
        if kind == "glazed_door":
            d = "Sliding glazed door, bronze aluminium, DGU" if w >= 2.0 else "Double swing glazed door, bronze aluminium"
        elif kind == "window" and sill >= 1.2:
            d = "High-level ventilator window, bronze aluminium"
        else:
            d = desc[kind]
        where = ", ".join(sorted(t["buildings"]))
        if len(where) > 48:
            where = where[:45] + "..."
        rows.append([t["mark"], d, f"{w * 1000:.0f}", f"{h * 1000:.0f}", f"{sill * 1000:.0f}",
                     "EXT" if t["ext"] and not t["int"] else ("INT" if not t["ext"] else "EXT/INT"), where,
                     str(t["count"])])
    return rows


def area_rows():
    designed, open_area = {}, {}
    for r in LAYOUT["rooms"]:
        a = (r["rect"][2] - r["rect"][0]) * (r["rect"][3] - r["rect"][1])
        if r["programme"] and r["kind"] in ENCLOSED:
            designed[r["programme"]] = designed.get(r["programme"], 0) + a
        elif r["programme"] and r["kind"] in ("balcony", "terrace"):
            open_area[r["programme"]] = open_area.get(r["programme"], 0) + a
    rows = []
    tot_req = tot_prop = 0.0
    for g in PROGRAMME["groups"]:
        for it in g["items"]:
            req = it["count"] * it["unit_area"]
            prop = designed.get(it["id"], 0) + open_area.get(it["id"], 0)
            if g.get("enclosed", True):
                tot_req += req
                tot_prop += prop
            rows.append([g["name"], it["name"][:44], f"{it['count']}", f"{req:,.0f}", f"{prop:,.1f}",
                         f"{(prop - req) / req:+.1%}"])
    rows.append(["TOTAL (ENCLOSED + ROOM BALCONIES)", "", "", f"{tot_req:,.0f}", f"{tot_prop:,.1f}",
                 f"{(tot_prop - tot_req) / tot_req:+.1%}"])
    return rows
