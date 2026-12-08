"""Model space placement of every drawing and the A1 sheet set."""

from __future__ import annotations

from dataclasses import dataclass, field

from ezdxf.enums import TextEntityAlignment

from .common import LAYOUT, TEXT_STYLE, Pen, buildings, new_document
from .details import Table, area_rows, opening_rows, stair_section
from .elevations import elevation, section
from .plans import ROOM_NO, PlanDrawer, draw_section_marks, plan_extent, room_key, site_plan
from .symbols import define_annotation, define_furniture

SHEET_W, SHEET_H = 841.0, 594.0
TB_W = 92.0
AREA = (24.0, 16.0, SHEET_W - 10 - TB_W - 4, SHEET_H - 14.0)   # drawable paper area
TITLE_H = 16.0
GAP = 8.0
PROJECT = "COCOVERSEN HILL HERITAGE RESORT"
DATE = "08.12.2026"
REVISION = "P1 - PRELIMINARY, FOR REVIEW"
CTB = "cocoversen-mono.ctb"

SIDE_NAMES = {"S": "SOUTH", "N": "NORTH", "E": "EAST", "W": "WEST"}
LOOK_VEC = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}

SECTIONS = [
    {"mark": "A", "sheet": "A-301", "bids": ["lobby", "porte"], "axis": "y", "c": 130.0, "look": "W",
     "title": "SECTION A-A - ARRIVAL PAVILION, TRANSVERSE"},
    {"mark": "B", "sheet": "A-301", "bids": ["lobby"], "axis": "x", "c": 83.0, "look": "N",
     "title": "SECTION B-B - ARRIVAL PAVILION, LONGITUDINAL"},
    {"mark": "C", "sheet": "A-302", "bids": ["dining"], "axis": "y", "c": 92.0, "look": "E",
     "title": "SECTION C-C - DINING PAVILION THROUGH STAIR"},
    {"mark": "D", "sheet": "A-302", "bids": ["dining"], "axis": "x", "c": 110.0, "look": "N",
     "title": "SECTION D-D - DINING PAVILION AND ROOFTOP"},
    {"mark": "E", "sheet": "A-303", "bids": ["guest.C3"], "axis": "y", "c": 189.5, "look": "E",
     "title": "SECTION E-E - GUEST COURT THROUGH ROOMS"},
    {"mark": "F", "sheet": "A-303", "bids": ["guest.C3"], "axis": "y", "c": 174.4, "look": "E",
     "title": "SECTION F-F - GUEST COURT THROUGH STAIR CORE"},
    {"mark": "G", "sheet": "A-304", "bids": ["events"], "axis": "y", "c": 84.0, "look": "W",
     "title": "SECTION G-G - EVENT HALL"},
    {"mark": "H", "sheet": "A-304", "bids": ["boh", "events"], "axis": "x", "c": 85.0, "look": "N",
     "title": "SECTION H-H - BACK-OF-HOUSE AND EVENT HALL"},
]


@dataclass
class Drawing:
    key: str
    title: str
    scale: int
    fn: object
    north: bool = False
    ext: tuple = None
    offset: tuple = (0.0, 0.0)
    window: tuple = None        # optional sub-window in world metres (plans only)


@dataclass
class Sheet:
    number: str
    title: str
    drawings: list = field(default_factory=list)
    tables: object = None


class Placer:
    """Places drawings side by side in model space, full size."""

    def __init__(self, doc):
        self.doc = doc
        self.msp = doc.modelspace()
        self.x = 0.0
        self.y = -250000.0
        self.row_h = 0.0
        self.row_max = 900000.0
        self.gap = 25000.0
        self.scratch = new_document()
        define_furniture(self.scratch)
        define_annotation(self.scratch)

    def place(self, d: Drawing):
        probe = Pen(self.scratch.modelspace(), d.scale)
        d.fn(probe)
        x0, y0, x1, y1 = probe.extents()
        w, h = x1 - x0, y1 - y0
        if self.x > 0 and self.x + w > self.row_max:
            self.x = 0.0
            self.y -= self.row_h + self.gap
            self.row_h = 0.0
        ox, oy = self.x - x0, self.y - y1
        pen = Pen(self.msp, d.scale, ox, oy)
        d.fn(pen)
        d.ext = pen.extents()
        d.offset = (ox, oy)
        pen.text(d.title, ((d.ext[0] + d.ext[2]) / 2 - ox, d.ext[1] - oy - pen.paper(8)), 4.0, "A-ANNO-TEXT")
        self.x += w + self.gap
        self.row_h = max(self.row_h, h + pen.paper(12))
        self.scratch.modelspace().delete_all_entities()
        return d


# ---------------------------------------------------------------------------------
# Drawing definitions


def room_number(bid, level, x, y):
    for r in LAYOUT["rooms"]:
        x0, y0, x1, y1 = r["rect"]
        if r["building"] == bid and r["level"] == level and r["fit"] == "guest_bed" and x0 <= x <= x1 and y0 <= y <= y1:
            return ROOM_NO[room_key(r)]
    raise ValueError(f"no guest room at {x}, {y}")


def plan_fn(bids, level, clip=None, marks=True):
    def fn(pen):
        for b in buildings(bids):
            if level not in b["levels"]:
                continue
            PlanDrawer(pen, b, level, clip=clip, dims=clip is None, tags=True).draw()
            if marks and clip is None:
                cuts = [{"axis": s["axis"], "c": s["c"], "mark": s["mark"], "sheet": s["sheet"],
                         "look": LOOK_VEC[s["look"]]} for s in SECTIONS if b["id"] in s["bids"][:1]]
                if cuts:
                    draw_section_marks(pen, cuts, plan_extent(b, level))
    return fn


def elevation_fn(bids, side):
    return lambda pen: elevation(pen, bids, side)


def section_fn(s):
    return lambda pen: section(pen, s["bids"], s["axis"], s["c"], s["look"])


def stair_detail_fn():
    st = next(b for b in LAYOUT["buildings"] if b["id"] == "guest.C3")["stairs"][0]
    return lambda pen: stair_section(pen, st)


def build_sheets():
    S = []
    S.append(Sheet("A-000", "COVER SHEET, DRAWING LIST AND GENERAL NOTES", tables="cover"))
    S.append(Sheet("A-001", "SITE PLAN", [Drawing("site", "SITE PLAN", 500, lambda p: site_plan(p), north=True)]))
    S.append(Sheet("A-002", "ROOF PLAN", [Drawing("roof", "ROOF PLAN", 500, lambda p: site_plan(p, roof=True),
                                                  north=True)]))
    plans = [
        ("A-101", "ARRIVAL PAVILION AND PORTE-COCHERE - GROUND FLOOR PLAN", ["lobby", "porte"], "L0"),
        ("A-102", "DINING PAVILION - GROUND FLOOR PLAN", ["dining"], "L0"),
        ("A-103", "DINING PAVILION - ROOFTOP (FIRST FLOOR) PLAN", ["dining"], "L1"),
        ("A-104", "DURBAR EVENT HALL - GROUND FLOOR PLAN", ["events"], "L0"),
    ]
    for num, title, bids, lvl in plans:
        S.append(Sheet(num, title, [Drawing(f"plan-{num}", title, 100, plan_fn(bids, lvl), north=True)]))
    boh = Drawing("plan-boh", "BACK-OF-HOUSE - GROUND FLOOR PLAN", 100, plan_fn(["boh"], "L0"), north=True)
    S.append(Sheet("A-105", "BACK-OF-HOUSE - GROUND FLOOR PLAN, PART 1 (SOUTH)",
                   [Drawing("plan-boh-1", "BACK-OF-HOUSE - GROUND FLOOR PLAN, PART 1 (MATCH LINE +79.000 N)", 100,
                            boh.fn, north=True, window=(36, 38, 95, 79))]))
    S.append(Sheet("A-106", "BACK-OF-HOUSE - GROUND FLOOR PLAN, PART 2 (NORTH)",
                   [Drawing("plan-boh-2", "BACK-OF-HOUSE - GROUND FLOOR PLAN, PART 2 (MATCH LINE +79.000 N)", 100,
                            boh.fn, north=True, window=(36, 79, 95, 116))]))
    S.append(Sheet("A-107", "GUEST COURT (TYPICAL, COURT C3) - GROUND FLOOR PLAN",
                   [Drawing("plan-c3-l0", "GUEST COURT C3 - GROUND FLOOR PLAN (C4 SIMILAR; C1, C2 MIRRORED)", 100,
                            plan_fn(["guest.C3"], "L0"), north=True)]))
    S.append(Sheet("A-108", "GUEST COURT (TYPICAL, COURT C3) - FIRST FLOOR PLAN",
                   [Drawing("plan-c3-l1", "GUEST COURT C3 - FIRST FLOOR PLAN (C4 SIMILAR; C1, C2 MIRRORED)", 100,
                            plan_fn(["guest.C3"], "L1"), north=True)]))
    gate = [Drawing("plan-gate", "GATEWAY PAVILION - PLAN", 100, plan_fn(["gate"], "L0"), north=True)]
    gate += [Drawing(f"elev-gate-{s}", f"GATEWAY PAVILION - {SIDE_NAMES[s]} ELEVATION", 100, elevation_fn(["gate"], s))
             for s in "SNEW"]
    S.append(Sheet("A-109", "GATEWAY PAVILION - PLAN AND ELEVATIONS", gate))
    elev_sets = [("A-201", "A-202", "ARRIVAL PAVILION", ["lobby", "porte"]),
                 ("A-203", "A-204", "DINING PAVILION", ["dining"]),
                 ("A-205", "A-206", "DURBAR EVENT HALL", ["events"]),
                 ("A-207", "A-208", "BACK-OF-HOUSE", ["boh"]),
                 ("A-209", "A-210", "GUEST COURT C3 (TYPICAL)", ["guest.C3"])]
    for n1, n2, name, bids in elev_sets:
        for num, sides in ((n1, "SN"), (n2, "EW")):
            ds = [Drawing(f"elev-{bids[0]}-{s}", f"{name} - {SIDE_NAMES[s]} ELEVATION", 100, elevation_fn(bids, s))
                  for s in sides]
            S.append(Sheet(num, f"{name} - {' AND '.join(SIDE_NAMES[s] for s in sides)} ELEVATIONS", ds))
    for num in ("A-301", "A-302", "A-303", "A-304"):
        secs = [s for s in SECTIONS if s["sheet"] == num]
        S.append(Sheet(num, "SECTIONS " + " AND ".join(f"{s['mark']}-{s['mark']}" for s in secs),
                       [Drawing(f"sec-{s['mark']}", s["title"], 100, section_fn(s)) for s in secs]))
    S.append(Sheet("A-501", "ENLARGED TOILET PLANS - ARRIVAL PAVILION AND DINING PAVILION", [
        Drawing("wc-lobby", "PUBLIC TOILETS - ARRIVAL PAVILION", 25,
                plan_fn(["lobby"], "L0", clip=(138.6, 75.6, 148.4, 81.9))),
        Drawing("wc-dining", "F&B TOILETS - DINING PAVILION", 25,
                plan_fn(["dining"], "L0", clip=(85.6, 93.6, 91.4, 104.4))),
    ]))
    S.append(Sheet("A-502", "ENLARGED TOILET PLANS - EVENT HALL AND BACK-OF-HOUSE", [
        Drawing("wc-events", "EVENT TOILETS - DURBAR EVENT HALL", 25,
                plan_fn(["events"], "L0", clip=(93.6, 63.6, 102.4, 70.65))),
        Drawing("wc-staff", "STAFF TOILETS - BACK-OF-HOUSE", 25,
                plan_fn(["boh"], "L0", clip=(39.6, 75.6, 50.4, 80.4))),
    ]))
    S.append(Sheet("A-503", "ENLARGED GUEST ROOM PLANS (TYPICAL BAY)", [
        Drawing("room-l0", f"TYPICAL GUEST ROOM - GROUND FLOOR ({room_number('guest.C3', 'L0', 189.5, 146.0)})", 25,
                plan_fn(["guest.C3"], "L0", clip=(186.6, 141.5, 192.4, 153.5)), north=True),
        Drawing("room-l1", f"TYPICAL GUEST ROOM - FIRST FLOOR ({room_number('guest.C3', 'L1', 189.5, 146.0)})", 25,
                plan_fn(["guest.C3"], "L1", clip=(186.6, 141.5, 192.4, 153.5)), north=True),
    ]))
    S.append(Sheet("A-504", "STAIRCASE DETAILS - GUEST COURT CORE", [
        Drawing("stair-l0", "STAIR CORE - GROUND FLOOR", 50, plan_fn(["guest.C3"], "L0", clip=(170.6, 157.0, 177.4, 167.8)),
                north=True),
        Drawing("stair-l1", "STAIR CORE - FIRST FLOOR", 50, plan_fn(["guest.C3"], "L1", clip=(170.6, 157.0, 177.4, 167.8)),
                north=True),
        Drawing("stair-sec", "STAIR SECTION THROUGH FLIGHT 1", 25, stair_detail_fn()),
    ]))
    S.append(Sheet("A-601", "DOOR AND WINDOW SCHEDULE", tables="openings"))
    S.append(Sheet("A-602", "AREA SCHEDULE", tables="areas"))
    return S


# ---------------------------------------------------------------------------------
# Paper space


def ptext(lay, s, x, y, h, align="BOTTOM_LEFT", layer="A-ANNO-TEXT", rot=0):
    t = lay.add_text(s, height=h, rotation=rot, dxfattribs={"layer": layer, "style": TEXT_STYLE})
    t.set_placement((x, y), align=TextEntityAlignment[align])
    return t


def title_block(lay, sheet: Sheet, scales):
    L = "A-ANNO-TTLB"
    T = "A-ANNO-TTLB-THIN"
    lay.add_lwpolyline([(20, 10), (SHEET_W - 10, 10), (SHEET_W - 10, SHEET_H - 10), (20, SHEET_H - 10)], close=True,
                       dxfattribs={"layer": L, "lineweight": 50})
    x0 = SHEET_W - 10 - TB_W
    x1 = SHEET_W - 10
    lay.add_line((x0, 10), (x0, SHEET_H - 10), dxfattribs={"layer": L})
    y = SHEET_H - 10

    def row(h, label, value, size=3.0, bold=False):
        nonlocal y
        y -= h
        lay.add_line((x0, y), (x1, y), dxfattribs={"layer": T})
        ptext(lay, label, x0 + 3, y + h - 4.5, 1.8, "BOTTOM_LEFT", T)
        lines = value if isinstance(value, list) else [value]
        for i, v in enumerate(lines):
            ptext(lay, v, x0 + 3, y + h - 7.5 - size - i * (size + 1.6), size, "BOTTOM_LEFT", "A-ANNO-TEXT")

    row(34, "PROJECT", ["COCOVERSEN", "HILL HERITAGE RESORT", "80-KEY LUXURY HOTEL"], 4.2)
    row(26, "SITE", ["ASSUMED: ARAVALLI FOOTHILLS,", "RAJASTHAN, INDIA", "260 x 200 m (SEE A-000)"], 2.6)
    row(18, "CLIENT", ["-"], 2.6)
    row(58, "GENERAL NOTES", ["ALL DIMENSIONS IN MILLIMETRES.", "LEVELS IN METRES; +/-0.000 =",
                              "FINISHED GROUND AT ARRIVAL.", "DO NOT SCALE. VERIFY ON SITE.",
                              "EXTERIOR AS PER APPROVED", "SKETCHUP MODEL (COCOVERSEN_", "HOTEL.SKP).",
                              "STRUCTURE AND MEP: BY OTHERS."], 2.2)
    row(20, "REVISION", [REVISION, DATE], 2.2)
    row(22, "STATUS", ["PRELIMINARY - NOT FOR", "CONSTRUCTION"], 2.6)
    row(14, "DRAWN / CHECKED / APPROVED", ["____ / ____ / ____"], 2.4)
    row(14, "DATE", [DATE], 2.6)
    row(14, "SCALE @ A1", [", ".join(f"1:{s}" for s in scales) if scales else "NTS"], 2.8)
    title_lines = wrap(sheet.title, 26)
    row(14 + 4.6 * len(title_lines), "DRAWING TITLE", title_lines, 3.0)
    y_num = 10
    lay.add_line((x0, y_num + 26), (x1, y_num + 26), dxfattribs={"layer": T})
    ptext(lay, "SHEET No.", x0 + 3, y_num + 21, 1.8, "BOTTOM_LEFT", T)
    ptext(lay, sheet.number, x0 + TB_W / 2, y_num + 8, 9.0, "BOTTOM_CENTER")
    ptext(lay, "A1 (841 x 594)", x0 + 3, y_num + 2.5, 1.8, "BOTTOM_LEFT", T)


def wrap(s, n):
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def size_on_paper(d: Drawing):
    if d.window:
        ox, oy = d.offset
        wx0, wy0, wx1, wy1 = d.window
        x0, x1 = max(d.ext[0], wx0 * 1000 + ox), min(d.ext[2], wx1 * 1000 + ox)
        y0, y1 = max(d.ext[1], wy0 * 1000 + oy), min(d.ext[3], wy1 * 1000 + oy)
    else:
        x0, y0, x1, y1 = d.ext
    pad = 2.5 * d.scale
    return (x0 - pad, y0 - pad, x1 + pad, y1 + pad), ((x1 - x0) / d.scale + 5, (y1 - y0) / d.scale + 5)


def layout_sheet(doc, sheet: Sheet, problems):
    lay = doc.layouts.new(sheet.number)
    lay.page_setup(size=(SHEET_W, SHEET_H), margins=(0, 0, 0, 0), units="mm")
    lay.dxf_layout.dxf.current_style_sheet = CTB
    scales = sorted({d.scale for d in sheet.drawings}, reverse=True)
    title_block(lay, sheet, scales)
    ax0, ay0, ax1, ay1 = AREA
    # greedy row packing, top to bottom
    rows, cur, cur_w = [], [], 0.0
    for d in sheet.drawings:
        _, (w, h) = size_on_paper(d)
        if cur and cur_w + GAP + w > ax1 - ax0:
            rows.append(cur)
            cur, cur_w = [], 0.0
        cur.append(d)
        cur_w += (GAP if len(cur) > 1 else 0) + w
    if cur:
        rows.append(cur)
    heights = [max(size_on_paper(d)[1][1] for d in r) + TITLE_H for r in rows]
    total_h = sum(heights) + GAP * (len(rows) - 1)
    if total_h > ay1 - ay0 + 0.5:
        problems.append(f"{sheet.number}: drawings need {total_h:.0f} mm of height, {ay1 - ay0:.0f} available")
    y = ay1 - max(0.0, ((ay1 - ay0) - total_h) / 2)
    for r, rh in zip(rows, heights):
        widths = [size_on_paper(d)[1][0] for d in r]
        total_w = sum(widths) + GAP * (len(r) - 1)
        if total_w > ax1 - ax0 + 0.5:
            problems.append(f"{sheet.number}: row needs {total_w:.0f} mm of width, {ax1 - ax0:.0f} available")
        x = ax0 + max(0.0, ((ax1 - ax0) - total_w) / 2)
        for d, w in zip(r, widths):
            win, (vw, vh) = size_on_paper(d)
            cx, cy = x + vw / 2, y - vh / 2
            vp = lay.add_viewport(center=(cx, cy), size=(vw, vh),
                                  view_center_point=((win[0] + win[2]) / 2, (win[1] + win[3]) / 2),
                                  view_height=vh * d.scale)
            vp.dxf.layer = "A-VPORT"
            vp.dxf.flags = vp.dxf.flags | 16384
            ty = y - vh - 4
            n = sheet.drawings.index(d) + 1
            lay.add_blockref("ANNO-BUBBLE", (x + 7, ty - 3.5), dxfattribs={"layer": "A-ANNO-SYMB", "xscale": 0.8,
                                                                           "yscale": 0.8})
            ptext(lay, str(n), x + 7, ty - 1.2, 3.0, "BOTTOM_CENTER", "A-ANNO-SYMB")
            ptext(lay, sheet.number, x + 7, ty - 5.8, 1.8, "TOP_CENTER", "A-ANNO-SYMB")
            ptext(lay, d.title, x + 15, ty - 2.2, 3.2, "BOTTOM_LEFT")
            ptext(lay, f"SCALE 1:{d.scale}", x + 15, ty - 4.2, 2.2, "TOP_LEFT")
            lay.add_line((x + 15, ty - 3.2), (x + min(vw, 15 + len(d.title) * 2.4), ty - 3.2),
                         dxfattribs={"layer": "A-ANNO-SYMB"})
            if d.north:
                lay.add_blockref("ANNO-NORTH", (x + vw - 10, ty - 4), dxfattribs={"layer": "A-ANNO-SYMB",
                                                                                  "xscale": 0.7, "yscale": 0.7})
            x += w + GAP
        y -= rh + GAP
    if sheet.tables:
        draw_tables(lay, sheet)
    return lay


def draw_tables(lay, sheet: Sheet):
    ax0, ay0, ax1, ay1 = AREA
    if sheet.tables == "openings":
        rows = opening_rows()
        widths = [16, 92, 18, 18, 14, 18, 110, 12]
        half = (len(rows) + 1) // 2
        Table(lay, ax0, ay1 - 8, widths, row_h=5.4, text_h=1.9).draw(
            "DOOR, WINDOW AND SHUTTER SCHEDULE (SIZES IN mm: CLEAR OPENING WIDTH x HEIGHT; SILL ABOVE FFL)",
            ["MARK", "DESCRIPTION", "WIDTH", "HEIGHT", "SILL", "LOCATION", "BUILDINGS", "QTY"], rows[:half])
        if rows[half:]:
            Table(lay, ax0, ay1 - 8 - 5.4 * (half + 1) - 16, widths, row_h=5.4, text_h=1.9).draw(
                "SCHEDULE CONTINUED", ["MARK", "DESCRIPTION", "WIDTH", "HEIGHT", "SILL", "LOCATION", "BUILDINGS",
                                       "QTY"], rows[half:])
    elif sheet.tables == "areas":
        rows = area_rows()
        Table(lay, ax0, ay1 - 8, [58, 96, 14, 30, 30, 22], row_h=5.0, text_h=1.9).draw(
            "AREA SCHEDULE - CLIENT PROGRAMME (CORRECTED) AGAINST DESIGNED AREAS (m2, WALL CENTRE LINES)",
            ["GROUP", "SPACE", "No.", "REQUIRED", "PROPOSED", "DELTA"], rows)
    elif sheet.tables == "cover":
        y = ay1 - 6
        ptext(lay, PROJECT, ax0, y - 14, 12.0)
        ptext(lay, "80-KEY LOW-RISE LUXURY HOTEL - ARCHITECTURAL DRAWING SET", ax0, y - 26, 6.0)
        ptext(lay, f"ISSUE {REVISION}   {DATE}", ax0, y - 36, 3.5)
        notes = [
            "GENERAL NOTES",
            "1. These drawings develop the interiors of the approved exterior SketchUp model (model/cocoversen_hotel.skp).",
            "   Building footprints, heights, roofs, openings and the exterior appearance are unchanged.",
            "2. All dimensions are in millimetres; levels in metres. +/-0.000 = finished ground level at the arrival court.",
            "3. Internal planning follows the client area programme (corrected totals, see A-602 and docs/01).",
            "4. Site, orientation, setbacks and soil data were not provided. The site is assumed to be 260 x 200 m",
            "   with road access from the south. Confirm before development.",
            "5. Foundations are shown schematically only. Structure, MEP, fire and accessibility to be designed by",
            "   specialists. Spa, pool plant and staff housing are not in the programme and are not drawn.",
            "6. Masonry walls: external 300, internal 150. RCC slabs 250 (guest courts), 300 (dining pavilion).",
            "7. Plot with cocoversen-mono.ctb (monochrome, object lineweights).",
        ]
        for i, t in enumerate(notes):
            ptext(lay, t, ax0, y - 54 - i * 6, 3.0 if i == 0 else 2.4)
    return lay


def cover_list(lay, sheets):
    ax0, ay0, ax1, ay1 = AREA
    rows = [[s.number, s.title,
             ", ".join(f"1:{v}" for v in sorted({d.scale for d in s.drawings}, reverse=True)) or "NTS"]
            for s in sheets]
    Table(lay, ax0 + 330, ay1 - 60, [22, 230, 40], row_h=5.6, text_h=2.0).draw("DRAWING LIST", ["SHEET", "TITLE", "SCALE"],
                                                                            rows)


def build(problems):
    doc = new_document()
    define_furniture(doc)
    define_annotation(doc)
    sheets = build_sheets()
    placer = Placer(doc)
    placed = {}
    for s in sheets:
        for d in s.drawings:
            if d.fn in placed:
                src = placed[d.fn]
                d.ext, d.offset = src.ext, src.offset
            else:
                placer.place(d)
                placed[d.fn] = d
    for s in sheets:
        lay = layout_sheet(doc, s, problems)
        if s.number == "A-000":
            cover_list(lay, sheets)
    # Remove the default empty layout.
    if "Layout1" in doc.layouts.names():
        doc.layouts.delete("Layout1")
    return doc, sheets
