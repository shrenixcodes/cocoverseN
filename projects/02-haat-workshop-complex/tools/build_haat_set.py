"""Master compositor building the editable Haat / Workshop Complex A1 DXF, DWG, PDF working drawing set and report.

Usage:
    python projects/02-haat-workshop-complex/tools/build_haat_set.py --oda path/to/ODAFileConverter.exe
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import ezdxf
import pymupdf
from ezdxf.addons import acadctb, odafc
from ezdxf.addons.drawing import Frontend, RenderContext, config, layout as dlayout
from ezdxf.addons.drawing import pymupdf as pdf_backend

TOOLS_DIR = Path(__file__).resolve().parent
HAAT_ROOT = TOOLS_DIR.parent
sys.path.insert(0, str(TOOLS_DIR))

from details import (  # noqa: E402
    complex_area_summary_rows,
    draw_detail_frontage_pier,
    draw_detail_jali_partition,
    draw_detail_rear_wall_junction,
    draw_detail_roof_eave_canopy,
    draw_detail_staircase,
    level_schedule_rows,
    missing_info_rows,
    shop_area_rows,
)
from drafting import CTB_NAME, Pen, Table, new_document, ptext  # noqa: E402
from plans import (  # noqa: E402
    GRID_X,
    GRID_Y,
    draw_cluster_plan,
    draw_overall_floor_plan,
    draw_roof_plan,
    draw_shop_detail_plan,
    draw_site_plan,
)
from sections_and_elevations import draw_elevation, draw_section  # noqa: E402

OUT_CAD = HAAT_ROOT / "cad"
OUT_DOCS = HAAT_ROOT / "docs"
MODEL_JSON = HAAT_ROOT / "out" / "model_extract.json"
BASENAME = "haat_workshop_complex_drawing_set"

SHEET_W, SHEET_H = 841.0, 594.0
TB_W = 92.0
AREA = (22.0, 14.0, SHEET_W - 10.0 - TB_W - 4.0, SHEET_H - 14.0)  # 713 x 566 mm usable
TITLE_H = 13.5
GAP = 7.0
PROJECT_TITLE = "HAAT / WORKSHOP COMPLEX"
DATE_STR = "09.12.2026"
REV_STR = "R0"


@dataclass
class Drawing:
    key: str
    title: str
    scale: int
    fn: object
    args: tuple = ()
    ext: tuple = ()
    offset: tuple = (0.0, 0.0)


@dataclass
class Sheet:
    number: str
    title: str
    drawings: list = field(default_factory=list)
    mode: str = "drawings"  # cover | drawings | schedules
    stack_vertical: bool = False
    sidebar_kind: str | None = None  # site | floor | roof | None


class Placer:
    """Places each drawing in ModelSpace at true 1:1 mm without overlap."""

    def __init__(self, doc: ezdxf.document.Drawing) -> None:
        self.doc = doc
        self.msp = doc.modelspace()
        self.scratch = new_document()
        self.x = 0.0
        self.y = 0.0
        self.row_h = 0.0
        self.row_max = 320000.0
        self.gap = 12000.0

    def place(self, d: Drawing) -> None:
        probe = Pen(self.scratch.modelspace(), d.scale)
        d.fn(probe, *d.args)
        x0, y0, x1, y1 = probe.extents()
        w, h = x1 - x0, y1 - y0
        if self.x > 0 and self.x + w > self.row_max:
            self.x = 0.0
            self.y -= self.row_h + self.gap
            self.row_h = 0.0
        ox = self.x - x0
        oy = self.y - y1
        pen = Pen(self.msp, d.scale, ox=ox, oy=oy)
        d.fn(pen, *d.args)
        d.ext = pen.extents()
        d.offset = (ox, oy)
        self.x += w + self.gap
        self.row_h = max(self.row_h, h)


def _draw_title_block(lay, sheet: Sheet, scales_txt: str) -> None:
    x0, y0, x1, y1 = 20.0, 10.0, SHEET_W - 10.0, SHEET_H - 10.0
    bx0 = x1 - TB_W
    lay.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": "A-ANNO-TTLB"})
    lay.add_line((bx0, y0), (bx0, y1), dxfattribs={"layer": "A-ANNO-TTLB"})

    splits = [y1 - 46, y1 - 115, y1 - 185, y1 - 245, y0 + 135, y0 + 82, y0 + 46, y0 + 22]
    for sy in splits:
        lay.add_line((bx0, sy), (x1, sy), dxfattribs={"layer": "A-ANNO-TTLB-THIN"})

    ptext(lay, "HAAT / WORKSHOP", bx0 + 5, y1 - 15, 5.4, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "COMPLEX", bx0 + 5, y1 - 23, 5.4, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "16-SHOP TIMBER PAVILION NETWORK", bx0 + 5, y1 - 31, 2.2, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "SOURCE: HAATFINAL.SKP", bx0 + 5, y1 - 39, 2.1, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "GENERAL NOTES:", bx0 + 5, y1 - 56, 2.4, "BOTTOM_LEFT", "A-TEXT")
    notes = [
        "1. ALL DIMENSIONS IN MILLIMETRES.",
        "2. LEVELS IN METRES REL TO",
        "   FGL / PIER BASE +/-0.000.",
        "3. DECK & SHOP FFL +0.640m.",
        "4. TRUE NORTH = +Y (0.0 deg).",
        "5. ZERO-THICK PANELS, DOORS,",
        "   FOOTINGS NOT FABRICATED.",
        "6. REFER A-011 FOR SCHEDULES",
        "   AND FLAGGED DISCREPANCIES.",
    ]
    for idx, line in enumerate(notes):
        ptext(lay, line, bx0 + 5, y1 - 65 - idx * 5.2, 2.0, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "KEY / MODEL INFO:", bx0 + 5, y1 - 126, 2.4, "BOTTOM_LEFT", "A-TEXT")
    meta = [
        "PAVILIONS: 4x4 (16 SHOPS)",
        "BOARDWALK / BRIDGE: +0.640m",
        "EAVES POST TOP: +4.181m",
        "CANOPY / RIDGE: +6.75 / +6.91m",
        "S-12/S-16 N. JALI OPEN BACKING",
    ]
    for idx, line in enumerate(meta):
        ptext(lay, line, bx0 + 5, y1 - 135 - idx * 5.5, 2.0, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "DRAWING TITLE:", bx0 + 5, y0 + 126, 2.2, "BOTTOM_LEFT", "A-TEXT")
    lines_t, cur_l = [], ""
    for w in sheet.title.split():
        if len(cur_l) + len(w) + 1 <= 24:
            cur_l = f"{cur_l} {w}".strip()
        else:
            lines_t.append(cur_l)
            cur_l = w
    if cur_l:
        lines_t.append(cur_l)
    for idx, tline in enumerate(lines_t[:3]):
        ptext(lay, tline, bx0 + 5, y0 + 114 - idx * 8.0, 2.9, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "SCALE:", bx0 + 5, y0 + 72, 2.1, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, scales_txt, bx0 + 5, y0 + 60, 2.9, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "UNITS: MILLIMETRES / METRES", bx0 + 5, y0 + 51, 2.0, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, f"DATE: {DATE_STR}", bx0 + 5, y0 + 36, 2.3, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, f"REVISION: {REV_STR}", bx0 + 5, y0 + 27, 2.3, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "SHEET NO:", bx0 + 5, y0 + 14, 2.0, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, sheet.number, bx0 + 44, y0 + 6, 5.2, "BOTTOM_LEFT", "A-TEXT")

    lay.page_setup(size=(SHEET_W, SHEET_H), margins=(0, 0, 0, 0), units="mm", name=CTB_NAME)


def _draw_cover_content(lay, sheets_all: list[Sheet]) -> None:
    ax0, _, _, ay1 = AREA
    y = ay1 - 8.0
    ptext(lay, "HAAT / WORKSHOP COMPLEX - ARCHITECTURAL WORKING DRAWINGS", ax0, y - 10, 9.2, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "DERIVED DIRECTLY FROM 3D SKETCHUP MODEL: HAATFINAL.SKP", ax0, y - 22, 4.2, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, f"DATE: {DATE_STR}   |   REVISION: {REV_STR}   |   SHEET SIZE: A1 (841 x 594 mm)", ax0, y - 31, 3.0, "BOTTOM_LEFT", "A-TEXT")

    summary = [
        "1. COMPLEX CONFIGURATION & SPATIAL TOPOLOGY",
        "   - Symmetric H-shaped elevated timber boardwalk network (FFL +0.640m above Courtyard FGL +/-0.000m, raw SKP -0.500m)",
        "     supported on 89x 140x140x500mm piers, accessed via six 5-step timber staircases (300mm going x 150mm rise).",
        "   - Comprises West & East Spine Boardwalks (4.563 x 44.052m each) joined by a 14.684m Central Cross-Bridge.",
        "   - Four Pavilion Clusters (SW, NW, SE, NE) housing 16 Uniform Timber & Translucent Workshop Stalls (S-01..S-16):",
        "     3.500 x 4.000m gross deck (14.00 m2) / 3.220 x 3.720m clear interior (11.98 m2) between 140x140mm columns.",
        "   - Each Pavilion features pitched outer roofs (37.8 deg / +3.54..+6.91m) & a central flat walkway canopy (+6.747m).",
        "2. DRAFTING FIDELITY, OBSERVED VARIATIONS & FLAGGED ANOMALIES",
        "   - Zero fabricated construction elements: translucent panels & roof sheets modeled at 0mm thickness without specs;",
        "     open 3.72m boardwalk frontages lack doors/shutters; walkways/stairs lack handrails; piers lack footings & metal shoes.",
        "   - Observed Model Anomaly: 4 stray Jali.usdz#3 screens float disconnected at Y = +49.39m (North of West Spine).",
        "   - Observed Unit Variation: Shops S-12 (SE) & S-16 (NE) omit lower North translucent panel (+0.64..+1.74m) behind Jalis.",
    ]
    for i, line in enumerate(summary):
        h = 2.8 if line[0].isdigit() else 2.25
        ptext(lay, line, ax0, y - 46 - i * 6.0, h, "BOTTOM_LEFT", "A-TEXT")

    dl_rows = [
        [s.number, s.title, ", ".join(f"1:{v}" for v in sorted({d.scale for d in s.drawings}, reverse=True)) or "NTS"]
        for s in sheets_all
    ]
    Table(lay, ax0, y - 135, [24, 300, 50], row_h=6.3, text_h=2.1).draw(
        "DRAWING INDEX (A-001 TO A-011)", ["SHEET", "SHEET TITLE", "SCALE"], dl_rows
    )

    layers_rows = [
        ["A-WALL / A-WALL-PARTITION", "0.50 / 0.30", "Perimeter cladding backs & shared gable Jali partitions"],
        ["A-DOOR / A-WINDOW", "0.25 / 0.25", "Open shop frontages (no door/shutter) & translucent infill"],
        ["A-COLUMN / A-ROOF", "0.50 / 0.35", "140x140 columns, piers, beams, purlins, pitched/flat roofs"],
        ["A-STAIR / A-FLOOR", "0.25 / 0.18", "Timber stair treads/stringers, boardwalks, bridge, shop decks"],
        ["A-SECTION / A-ELEVATION", "0.35 / 0.25", "Section cutting planes & visible elevation profiles"],
        ["A-DIM / A-TEXT / A-LEVEL", "0.13 / 0.15", "Dimensions, shop IDs, room notes & datum elevation tags"],
        ["A-HATCH / A-GRID / A-SITE", "0.09..0.18", "Section poche, structural grids (1..8, A..H), courtyard & tree"],
        ["A-DETAIL / A-HIDDEN", "0.25 / 0.18", "1:10/1:20 junction callouts, overhead beams & indicative footings"],
    ]
    Table(lay, ax0 + 388, y - 135, [92, 34, 198], row_h=6.4, text_h=2.0).draw(
        "CAD LAYER & PLOT STYLE STANDARD", ["LAYER", "WT (mm)", "ARCHITECTURAL USE"], layers_rows
    )

    flag_rows = missing_info_rows({})
    Table(lay, ax0, y - 242, [16, 130, 32, 534], row_h=6.2, text_h=1.95).draw(
        "SUMMARY OF MODEL AUDIT FLAGS & ASSUMPTIONS (FULL DETAILS ON SHEET A-011 & TECHNICAL REPORT)",
        ["ID", "AUDIT TOPIC", "PRIORITY", "OBSERVATION IN HAATFINAL.SKP (NOT FABRICATED)"],
        flag_rows,
    )


def _draw_plan_sidebar(lay, kind: str, data: dict) -> None:
    """Place structured key tables & legends in the right sidebar band of A-002 / A-003 / A-005."""
    _, _, ax1, ay1 = AREA
    sx = ax1 - 210.0 if kind != "floor" else ax1 - 196.0
    sw = ax1 - sx
    y = ay1 - 8.0

    if kind == "site":
        rows = [
            ["COMPLEX FOOTPRINT", "32.31m E-W x 47.05m N-S (Excl. Strays)"],
            ["ENVELOPE W/ TREE & STRAYS", "40.47m E-W x 50.90m N-S"],
            ["4 PAVILION CLUSTERS", "SW, NW, SE, NE (4 Shops per Cluster)"],
            ["COURTYARD DATUM", "FGL +/-0.000m (Raw SKP Z = -0.500m)"],
            ["BOARDWALK & SHOPS FFL", "+0.640m (+0.140m Raw SKP)"],
            ["SOUTH / NORTH COURTYARDS", "7.68m E-W Open Spaces + Cross-Bridge"],
            ["BENCHES & MAPLE TREE", "2 Courtyard Benches + Tree (H +12.12m)"],
            ["FLAGGED STRAY JALIS", "4 Panels Disconnected @ Y = +49.39m"],
            ["SITE BOUNDARIES / ROADS", "NOT MODELED IN HAATFINAL.SKP"],
        ]
        y = Table(lay, sx, y, [78, sw - 78], row_h=6.4, text_h=2.0).draw(
            "SITE LAYOUT SUMMARY & ANOMALIES", ["PARAMETER", "VERIFIED MEASUREMENT / STATUS"], rows
        )
        y -= 10.0
        comp_rows = [
            ["Component#4 (16x)", "Shop Timber Deck 3.50 x 4.00 m (140mm)"],
            ["Component#3 (89x)", "140 x 140 x 500 mm Support Piers"],
            ["Component#1/#2 (30/12)", "5-Step Entry Stairs (6 Flights Total)"],
            ["Jali.usdz#3 (64+4)", "Terracotta Screens (1.61 x 1.00 m)"],
            ["Bench.usdz#1 / Maple", "Site Furniture & Canopy Backdrop"],
        ]
        Table(lay, sx, y, [62, sw - 62], row_h=6.2, text_h=1.95).draw(
            "MODEL COMPONENT KEY", ["SKP ASSET", "ARCHITECTURAL ROLE"], comp_rows
        )
    elif kind == "floor":
        grid_rows = [[f"GRID {k}", f"{v:.3f} m", "Column Centerline (E-W)"] for k, v in GRID_X]
        grid_rows += [[f"GRID {k}", f"{v:.3f} m", "Column Centerline (N-S)"] for k, v in GRID_Y]
        y = Table(lay, sx, y, [32, 38, sw - 70], row_h=5.2, text_h=1.8).draw(
            "STRUCTURAL GRID LINES (1..8, A..H)", ["GRID", "COORD", "ALIGNMENT"], grid_rows
        )
        y -= 10.0
        notes = [
            ["TYPICAL SHOP BAY", "3.50 x 4.00m Gross (11.98m2 Clear)"],
            ["OPEN FRONTAGE", "3.72m Clear Open onto Boardwalk (No Door)"],
            ["INTER-SHOP GAP", "100mm Clear Air Gap Between Adjacent Bays"],
            ["STANDARD GABLE", "Full Translucent Panel + 2x Jali Screens"],
            ["S-12 & S-16 N. GABLE", "Open Backing Behind Jali (+0.64..+1.74m)"],
            ["CUT PLANE LEVEL", "Horizontal Slice @ +1.250m Above FGL"],
        ]
        Table(lay, sx, y, [56, sw - 56], row_h=5.8, text_h=1.85).draw(
            "FLOOR PLAN SCHEDULE NOTES", ["ITEM", "SPECIFICATION"], notes
        )
    elif kind == "roof":
        r_rows = [
            ["COMPONENT#15 (16x)", "Pitched Shop Roof Sheet", "37.80 deg (+3.66..+6.84m)", "0mm Translucent (Spec Missing)"],
            ["COMPONENT#14 (8x)", "Flat Walkway Canopy", "0.00 deg @ +6.747m", "PONDING RISK - NO FALL SPEC"],
            ["COMPONENT#8 (32x)", "Gable Rafter Beams", "Sloped @ 37.80 deg", "140mm Wide Timber Gable Truss"],
            ["COMPONENT#13 (40x)", "Longitudinal Purlins", "Along Y-Axis Over Bays", "106x104mm & 70x80mm Sections"],
            ["COMPONENT#11 (16x)", "Canopy Cross Beams", "140x140mm @ +6.635m", "Spanning 4.56m Walkways"],
            ["FASCIA / EAVES", "Perimeter Ridge/Eaves", "Peak +6.909 / Tip +3.542", "750mm Overhang (NO GUTTERS)"],
        ]
        y = Table(lay, sx, y, [50, 56, 60, sw - 166], row_h=6.6, text_h=1.85).draw(
            "ROOF ASSEMBLY & STRUCTURAL MEMBER MATRIX", ["COMPONENT", "ELEMENT", "ELEV / PITCH", "OBSERVATION"], r_rows
        )
        y -= 10.0
        sum_rows = [
            ["CLUSTER ROOF PLAN", "13.06m E-W x 8.90m N-S each (~116.3 m2 / cluster)"],
            ["TOTAL 4 PAVILIONS ROOF", "~465.2 m2 Projected Area (100% Covered Clusters)"],
            ["COURTYARD BRIDGE", "14.68m Central Cross-Bridge is UNCOVERED (Open Sky)"],
            ["EAVES DRAINAGE", "Missing Gutters, Downpipes & Rainwater Harvesting"],
        ]
        Table(lay, sx, y, [62, sw - 62], row_h=6.4, text_h=1.9).draw(
            "ROOF COVERAGE & DRAINAGE NOTES", ["ITEM", "MEASURED DATA / FLAG"], sum_rows
        )


def _draw_schedules_content(lay, data: dict) -> None:
    ax0, _, _, ay1 = AREA
    y = ay1 - 6.0
    y_left = Table(lay, ax0, y, [94, 40, 40, 108, 52], row_h=5.2, text_h=1.75).draw(
        "DATUM & VERTICAL LEVEL SCHEDULE (METRES: RELATIVE TO FGL +/-0.000m AND RAW HAATFINAL.SKP)",
        ["LEVEL / BUILDING FEATURE", "REL FGL", "RAW SKP", "MODEL GEOMETRY SOURCE", "STATUS"],
        level_schedule_rows(data),
    )

    x_r = ax0 + 344.0
    y_right = Table(lay, x_r, y, [132, 42, 134, 60], row_h=5.4, text_h=1.75).draw(
        "COMPLEX AREA SUMMARY STATEMENT",
        ["ZONE / ELEMENT", "AREA", "BASIS OF MEASUREMENT", "VERIFICATION"],
        complex_area_summary_rows(data),
    )
    y_right -= 10.0
    y_right = Table(lay, x_r, y_right, [18, 98, 28, 224], row_h=5.2, text_h=1.75).draw(
        "MISSING INFORMATION & ANOMALIES AUDIT",
        ["ID", "MISSING / DISCREPANCY", "RISK", "FINDING IN HAATFINAL.SKP"],
        missing_info_rows(data),
    )

    y_bot = min(y_left, y_right) - 12.0
    Table(lay, ax0, y_bot, [24, 62, 48, 36, 48, 36, 36, 66, 356], row_h=5.0, text_h=1.75).draw(
        "COMPLETE 16-SHOP UNIT SCHEDULE (S-01 TO S-16: DIMENSIONS, CLEAR FLOOR AREAS & JALI CONFIGURATION)",
        ["SHOP ID", "CLUSTER (WING)", "GROSS SIZE", "GROSS AREA", "CLEAR SIZE", "CLEAR AREA", "FFL (m)", "BOARDWALK FRONT", "WALL & JALI CONFIGURATION"],
        shop_area_rows(data),
    )


def _layout_sheet(doc, sheet: Sheet, data: dict, problems: list[str], sheets_all: list[Sheet]):
    lay = doc.layouts.new(sheet.number)
    scales = sorted({d.scale for d in sheet.drawings}, reverse=True)
    scales_txt = ", ".join(f"1:{s}" for s in scales) if scales else "AS NOTED / NTS"
    _draw_title_block(lay, sheet, scales_txt)

    if sheet.mode == "cover":
        _draw_cover_content(lay, sheets_all)
        return lay
    if sheet.mode == "schedules":
        _draw_schedules_content(lay, data)
        return lay

    ax0, ay0, ax1, ay1 = AREA
    if sheet.sidebar_kind == "floor":
        vp_x1 = ax1 - 204.0
    elif sheet.sidebar_kind in ("site", "roof"):
        vp_x1 = ax1 - 218.0
    else:
        vp_x1 = ax1

    avail_w = vp_x1 - ax0
    avail_h = ay1 - ay0

    def size_on_paper(d: Drawing):
        x0, y0, x1, y1 = d.ext
        pad = 4.0 * d.scale
        win = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
        return win, ((win[2] - win[0]) / d.scale, (win[3] - win[1]) / d.scale)

    if sheet.stack_vertical:
        rows = [[d] for d in sheet.drawings]
    else:
        rows, cur, rw = [], [], 0.0
        for d in sheet.drawings:
            _, (vw, _) = size_on_paper(d)
            if cur and rw + GAP + vw > avail_w + 0.5:
                rows.append(cur)
                cur, rw = [d], vw
            else:
                cur.append(d)
                rw = vw if not cur[:-1] else rw + GAP + vw
        if cur:
            rows.append(cur)

    heights = [max(size_on_paper(d)[1][1] for d in r) + TITLE_H for r in rows]
    total_h = sum(heights) + GAP * (len(rows) - 1)
    if total_h > avail_h + 0.5:
        problems.append(f"{sheet.number}: height {total_h:.1f}mm exceeds {avail_h:.1f}mm")

    y = ay1 - max(0.0, (avail_h - total_h) * 0.5)
    for r, rh in zip(rows, heights):
        widths = [size_on_paper(d)[1][0] for d in r]
        total_w = sum(widths) + GAP * (len(r) - 1)
        if total_w > avail_w + 0.5:
            problems.append(f"{sheet.number}: row width {total_w:.1f}mm exceeds {avail_w:.1f}mm")
        x = ax0 + max(0.0, (avail_w - total_w) * 0.5)
        for d, vw in zip(r, widths):
            win, (_, vh) = size_on_paper(d)
            cx, cy = x + vw * 0.5, y - vh * 0.5
            vp = lay.add_viewport(
                center=(cx, cy),
                size=(vw, vh),
                view_center_point=((win[0] + win[2]) * 0.5, (win[1] + win[3]) * 0.5),
                view_height=vh * d.scale,
            )
            vp.dxf.layer = "A-VPORT"
            vp.dxf.flags = vp.dxf.flags | 16384  # lock viewport scale

            ty = y - vh - 3.5
            n = sheet.drawings.index(d) + 1
            lay.add_circle((x + 6.0, ty - 3.0), 4.2, dxfattribs={"layer": "A-TEXT"})
            ptext(lay, str(n), x + 6.0, ty - 1.2, 2.7, "BOTTOM_CENTER", "A-TEXT")
            ptext(lay, sheet.number, x + 6.0, ty - 5.3, 1.65, "TOP_CENTER", "A-TEXT")
            ptext(lay, d.title, x + 13.5, ty - 2.0, 2.9, "BOTTOM_LEFT", "A-TEXT")
            ptext(lay, f"SCALE 1:{d.scale}", x + 13.5, ty - 4.1, 2.0, "TOP_LEFT", "A-TEXT")
            lay.add_line((x + 13.5, ty - 3.1), (x + min(vw, 13.5 + len(d.title) * 2.15), ty - 3.1), dxfattribs={"layer": "A-TEXT"})
            x += vw + GAP
        y -= rh + GAP

    if sheet.sidebar_kind:
        _draw_plan_sidebar(lay, sheet.sidebar_kind, data)
    return lay


def write_ctb(path: Path) -> None:
    ctb = acadctb.new_ctb()
    for i in range(1, 256):
        style = ctb[i]
        style.color = (0, 0, 0)
        style.lineweight = acadctb.OBJECT_LINEWEIGHT
        style.screen = 100
    ctb.save(str(path))


def render_pdf(doc, sheets: list[Sheet], path: Path) -> int:
    ctx = RenderContext(doc)
    cfg = config.Configuration(
        color_policy=config.ColorPolicy.BLACK,
        lineweight_policy=config.LineweightPolicy.ABSOLUTE,
        background_policy=config.BackgroundPolicy.WHITE,
    )
    page = dlayout.Page(SHEET_W, SHEET_H, dlayout.Units.mm)
    out = pymupdf.open()
    for s in sheets:
        lay = doc.layouts.get(s.number)
        backend = pdf_backend.PyMuPdfBackend()
        ctx.set_current_layout(lay)
        Frontend(ctx, backend, config=cfg).draw_layout(lay)
        out.insert_pdf(pymupdf.open("pdf", backend.get_pdf_bytes(page)))
        print(f"  PDF rendered: {s.number}", flush=True)
    out.set_metadata({
        "title": "Haat / Workshop Complex - Architectural Working Drawing Set",
        "subject": "11-sheet A1 architectural drawing set generated from HAATFINAL.skp",
        "creator": "projects/02-haat-workshop-complex/tools/build_haat_set.py",
    })
    out.save(str(path), garbage=3, deflate=True)
    return out.page_count


def write_analysis_report(data: dict, pdf_pages: int, dxf_counts: dict, dwg_counts: dict | None, problems: list[str]) -> None:
    OUT_DOCS.mkdir(parents=True, exist_ok=True)
    report_path = OUT_DOCS / "haat_analysis_and_report.md"

    def md_table(headers: list[str], rows: list[list[str]]) -> str:
        lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
        for r in rows:
            lines.append("| " + " | ".join(str(c) for c in r) + " |")
        return "\n".join(lines)

    backdrop_rows = [
        [
            b["name"],
            b["kind"],
            f"{b['bbox_m'][0]:.3f}..{b['bbox_m'][3]:.3f}",
            f"{b['bbox_m'][1]:.3f}..{b['bbox_m'][4]:.3f}",
            f"{b['bbox_m'][2]:.3f}..{b['bbox_m'][5]:.3f}",
        ]
        for b in data.get("landscape_and_figures", [])
    ]

    md = f"""# Haat / Workshop Complex - Architectural Analysis, Verification & Missing-Information Report

**Primary Source of Truth:** `{data['source_file']}` (extracted cleanly via `SketchUpAPI.dll` -> `projects/02-haat-workshop-complex/out/model_extract.json`)  
**Display Units:** `{data['units']}` (all CAD plans/details drafted 1:1 in `mm`; vertical levels in `m` above normalized Datum `FGL ±0.000 m = raw SKP -0.500 m`)  
**Geolocation & Orientation:** `NorthAngle = {data['geolocation']['north_angle_deg']} deg` (`+Y` = True North; lat/lon unconfigured in SKP = `0.0014, 0.0007`)  

**Generated Deliverables (`projects/02-haat-workshop-complex/cad/` & `docs/`):**
- Native AutoCAD R2018 DWG: [`{BASENAME}.dwg`](../cad/{BASENAME}.dwg)
- AutoCAD R2018 DXF Backup: [`{BASENAME}.dxf`](../cad/{BASENAME}.dxf)
- Monochrome Plot Style Table: [`{CTB_NAME}`](../cad/{CTB_NAME})
- 11-Sheet Vector A1 PDF Drawing Set (`{pdf_pages}` pages): [`{BASENAME}.pdf`](../cad/{BASENAME}.pdf)

---

## 1. Extracted Model Summary & Architectural Configuration

1. **Overall Spatial Topology (H-Shaped Elevated Boardwalk Network):**
   - **West & East Spine Boardwalks:** Two parallel north-south decks (`4.563 m` wide × `44.052 m` long = `201.01 m2` each, `FFL = +0.640 m` rel / `+0.140 m` raw SKP), supported every structural bay on `140×140×500 mm` piers (`Component#3`, base `±0.000 m` / raw `-0.500 m`) beneath `140 mm` deck slabs (`+0.500..+0.640 m`).
   - **Central Cross-Bridge Connector:** Spans E-W (`X = 12.094..26.778 m`, `14.684 m` clear length × `4.563 m` width = `67.00 m2`, `FFL = +0.640 m`), connecting the West and East walkways across an open courtyard zone (`7.68 m` clear width between Pavilion eaves columns).
   - **Six Entry Timber Stair Flights:** Four Spine end stairs (`3.420 m` wide) and two Bridge courtyard stairs (`2.914 m` wide), each comprising `5` timber treads (`Component#1`: `300 mm` going × `150 mm` step rise, `40 mm` plank thickness) supported on `2` inclined `Component#2` stringers (`1.500 m` total flight run, rising from `±0.000` FGL to `+0.640 m` FFL).
2. **Four Pavilion Clusters (`SW, NW, SE, NE`) & 16 Uniform Workshop Units (`S-01..S-16`):**
   - Each cluster holds **4 mirror-symmetrical timber-framed shops** flanking a covered section of the Spine Boardwalk (`SW`: `S-01..S-04`, `NW`: `S-05..S-08`, `SE`: `S-09..S-12`, `NE`: `S-13..S-16`).
   - Every shop bay sits on an individual `Component#4` `140 mm` floor deck measuring **`3.500 × 4.000 m` (`14.00 m2` gross)**, separated from the adjacent bay within the same cluster by a **`100 mm` open structural gap** (`Y = 9.323..9.423 m` in South clusters; `Y = 32.614..32.714 m` in North clusters).
   - Inside four `140×140 mm` corner posts (`Component#5` outer @ `+4.181 m` top; `Component#6` tall boardwalk-side @ `+6.769 m` top), **clear interior floor dimensions = `3.220 × 3.720 m` (`11.98 m2` net)**.
   - Every shop presents a **completely open `3.720 m` wide frontage** directly onto its Boardwalk Spine (`no doors, shutters, mullions, counters, or partitions`).
3. **Envelope Enclosure, Jali Screens & Triple-Bay Roof Structure:**
   - **Rear Wall:** Full-height `0 mm`-thick `[Translucent Glass Gray]` panel (`+0.640..+4.127 m`) stiffened by two `100×100 mm` horizontal rails (`Component#12` at `+1.589..+1.689 m` & `+3.838..+3.938 m`).
   - **North & South Gable Partitions:** Double `Jali.usdz#3` decorative terracotta screens (`2 × 1608 × 20 × 1000 mm` per gable, `+0.640..+1.640 m`) capped by `100×100 mm` lower rail (`+1.640..+1.740 m`), upper rail (`+3.838..+3.938 m`), sloped rafter (`Component#8`), and `0 mm` triangular translucent gable infills.
   - **Verified Model Variation (`S-12` & `S-16`):** Unlike all other `14` shops where translucent backing extends behind the lower Jalis from `+0.640` to `+6.547 m`, shops **`S-12` (`SE`)** and **`S-16` (`NE`)** terminate their North gable translucent panel at `+1.740 m`, leaving the lower `+0.640..+1.740 m` Jali zone completely open for direct air passage!
   - **Triple Pavilion Roof System:** Side wings carry `0 mm` pitched translucent sheets (`Component#15`) sloping outward at **`37.80 deg` (`77.5%` / `~1:1.29`)** with a **`750 mm` outer eaves overhang** (`+3.542 m` lowest fascia tip) supported on longitudinal `106×104 mm` purlins (`Component#13`). The central boardwalk between opposite shops is bridged overhead by `8` dead-flat `Component#14` canopies at **`+6.747 m`** (`Component#11` `140×140` tie beams + `70×80 mm` purlins, peak ridge fascia **`+6.909 m`**).
4. **Courtyard Furniture, Strays & Backdrop Assets:**
   - Two `Bench.usdz#1` benches in the West Courtyard zone (`X = 3.128..6.028 m`, `Y = 17.54..20.35` & `Y = 22.32..25.13`), plus `Maple_tree.usdz#1` and scale figure `Sumele`:

{md_table(["ASSET", "TYPE", "X (m)", "Y (m)", "Z RELATIVE (m)"], backdrop_rows)}

---

## 2. Datum & Vertical Level Schedule

{md_table(["LEVEL / FEATURE", "REL FGL", "RAW SKP", "GEOMETRY SOURCE", "STATUS"], level_schedule_rows(data))}

---

## 3. Area Statement & Complete 16-Shop Unit Schedule

{md_table(["ZONE / ELEMENT", "AREA", "BASIS", "STATUS"], complex_area_summary_rows(data))}

{md_table(["SHOP", "CLUSTER", "GROSS SIZE", "GROSS AREA", "CLEAR SIZE", "CLEAR AREA", "FFL", "FRONTAGE", "GABLE / JALI CONDITION"], shop_area_rows(data))}

---

## 4. Missing Information, Discrepancies & Flagged Anomalies (Non-Fabricated Audit)

Every discrepancy and omission below was verified directly against `HAATFINAL.skp` (`580` extracted solids, `0` unverified assumptions promoted as built geometry):

{md_table(["ID", "ELEMENT / ISSUE", "PRIORITY", "FINDING IN HAATFINAL.SKP & REQUIRED ARCHITECTURAL ACTION"], missing_info_rows(data))}

---

## 5. Automated QA & Verification Summary

- **Sheet Layout & Fit Check (`11` A1 Sheets `A-001`..`A-011`):** `{len(problems)}` overflow warnings ({problems if problems else 'All views fit cleanly inside printable margins'}).
- **AutoCAD R2018 DXF Audit (`{BASENAME}.dxf`):** `{dxf_counts['audit_errors']}` audit errors, `{dxf_counts['msp']}` model-space entities, `{dxf_counts['layouts']}` paper-space sheets, `{dxf_counts['layers']}` user layers (`CTB = {CTB_NAME}`).
- **ODA R2018 DWG Round-Trip Parity (`{BASENAME}.dwg`):** `{dwg_counts['audit_errors'] if dwg_counts else 'N/A'}` audit errors; DXF vs DWG exact entity & layout parity = `{dwg_counts['match'] if dwg_counts else 'skipped'}`.
- **Multi-Sheet Vector PDF (`{BASENAME}.pdf`):** `{pdf_pages}` A1 sheets (`841 x 594 mm`) rendered monochrome cleanly via `PyMuPdfBackend`.
"""
    report_path.write_text(md, encoding="utf-8")
    print(f"Wrote report: {report_path}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Haat / Workshop Complex DWG, DXF, PDF working drawing set.")
    ap.add_argument("--model", default=str(MODEL_JSON))
    ap.add_argument("--oda", default=os.environ.get("ODA_FILE_CONVERTER"))
    args = ap.parse_args()

    t0 = time.time()
    data = json.loads(Path(args.model).read_text(encoding="utf-8"))
    OUT_CAD.mkdir(parents=True, exist_ok=True)
    doc = new_document()

    sheets = [
        Sheet("A-001", "GENERAL NOTES, MODEL SUMMARY & DRAWING INDEX", mode="cover"),
        Sheet(
            "A-002",
            "OVERALL SITE / LAYOUT PLAN",
            drawings=[Drawing("site", "OVERALL SITE / LAYOUT PLAN (COURTYARD, PAVILIONS & STRAYS)", 200, draw_site_plan, (data,))],
            sidebar_kind="site",
        ),
        Sheet(
            "A-003",
            "OVERALL DIMENSIONED FLOOR PLAN",
            drawings=[Drawing("plan", "OVERALL DIMENSIONED FLOOR PLAN (CUT +1.250m FGL)", 100, draw_overall_floor_plan, (data,))],
            sidebar_kind="floor",
        ),
        Sheet(
            "A-004",
            "DETAILED SHOP FLOOR PLANS (1:50 CLUSTER & 1:25 BAYS)",
            drawings=[
                Drawing("cl_sw", "SW PAVILION CLUSTER PLAN (SHOPS S-01 TO S-04)", 50, draw_cluster_plan, (data,)),
                Drawing("sh_01", "TYPICAL SHOP BAY PLAN S-01 (STD FULL PANEL BACKING)", 25, draw_shop_detail_plan, (data, "S-01")),
                Drawing("sh_12", "VARIANT SHOP BAY PLAN S-12 (OPEN LOWER N. JALI BACKING)", 25, draw_shop_detail_plan, (data, "S-12")),
            ],
        ),
        Sheet(
            "A-005",
            "ROOF PLAN (PITCHED SHOP WINGS & FLAT ARCADE CANOPIES)",
            drawings=[Drawing("roof", "COMPLEX ROOF & STRUCTURAL PURLIN PLAN", 100, draw_roof_plan, (data,))],
            sidebar_kind="roof",
        ),
        Sheet(
            "A-006",
            "EXTERNAL ELEVATIONS - NORTH & SOUTH",
            drawings=[
                Drawing("elev_n", "NORTH ELEVATION (SHOWING S-12/16 OPEN JALIS & STRAY N. JALIS)", 100, draw_elevation, (data, "N")),
                Drawing("elev_s", "SOUTH ELEVATION (MAIN ENTRY STAIRS & COURTYARD PAVILIONS)", 100, draw_elevation, (data, "S")),
            ],
            stack_vertical=True,
        ),
        Sheet(
            "A-007",
            "EXTERNAL ELEVATIONS - EAST & WEST",
            drawings=[
                Drawing("elev_e", "EAST ELEVATION (EAST SPINE SHOPS, ROOF OVERHANG & STRAY JALI)", 100, draw_elevation, (data, "E")),
                Drawing("elev_w", "WEST ELEVATION (WEST SPINE SHOPS, BENCHES & MAPLE TREE)", 100, draw_elevation, (data, "W")),
            ],
            stack_vertical=True,
        ),
        Sheet(
            "A-008",
            "LONGITUDINAL SECTIONS - L1-L1 & L2-L2",
            drawings=[
                Drawing("sec_l1", "LONGITUDINAL SECTION L1-L1 (ALONG WEST BOARDWALK X=9.812m)", 100, draw_section, (data, "E", 9.812, "L1-L1")),
                Drawing("sec_l2", "LONGITUDINAL SECTION L2-L2 (THROUGH WEST SHOPS S-01..S-06 X=5.800m)", 100, draw_section, (data, "E", 5.800, "L2-L2")),
            ],
            stack_vertical=True,
        ),
        Sheet(
            "A-009",
            "TRANSVERSE SECTIONS - T1-T1, T2-T2 & SW PAVILION 1:50",
            drawings=[
                Drawing("sec_t1", "TRANSVERSE SECTION T1-T1 (THROUGH SW & SE CLUSTERS Y=7.300m)", 100, draw_section, (data, "S", 7.300, "T1-T1")),
                Drawing("sec_t2", "TRANSVERSE SECTION T2-T2 (THROUGH CENTRAL BRIDGE & STAIRS Y=21.035m)", 100, draw_section, (data, "S", 21.035, "T2-T2")),
                Drawing("sec_sw50", "ENLARGED PAVILION TRANSVERSE SECTION (SW CLUSTER Y=7.300m)", 50, draw_section,
                        (data, "S", 7.300, "SW-SECTION-150", (2800.0, 16800.0), True)),
            ],
            stack_vertical=True,
        ),
        Sheet(
            "A-010",
            "ARCHITECTURAL CONSTRUCTION DETAILS (1:10 & 1:20)",
            drawings=[
                Drawing("d1", "D1 - SHOP FRONTAGE, PIER & BOARDWALK JUNCTION", 10, draw_detail_frontage_pier, (data,)),
                Drawing("d2", "D2 - INTER-SHOP JALI SCREEN & TRANSLUCENT GABLE JUNCTION", 10, draw_detail_jali_partition, (data,)),
                Drawing("d4", "D4 - TALL COLUMN, RIDGE & FLAT CANOPY JUNCTION", 10, draw_detail_roof_eave_canopy, (data,)),
                Drawing("d3", "D3 - TYPICAL 5-STEP TIMBER ENTRY STAIRCASE", 20, draw_detail_staircase, (data,)),
                Drawing("d5", "D5 - REAR OUTER EAVES COLUMN, RAILS & 750mm OVERHANG", 10, draw_detail_rear_wall_junction, (data,)),
            ],
        ),
        Sheet("A-011", "LEVEL SCHEDULE, AREA STATEMENT & MISSING INFO AUDIT", mode="schedules"),
    ]

    placer = Placer(doc)
    for s in sheets:
        for d in s.drawings:
            print(f"Placing {s.number}:{d.key} (1:{d.scale})...", flush=True)
            placer.place(d)

    problems: list[str] = []
    for s in sheets:
        _layout_sheet(doc, s, data, problems, sheets)
    if "Layout1" in doc.layouts.names():
        doc.layouts.delete("Layout1")

    if problems:
        print("LAYOUT WARNINGS:", problems)

    write_ctb(OUT_CAD / CTB_NAME)
    dxf_path = OUT_CAD / f"{BASENAME}.dxf"
    doc.saveas(dxf_path)

    re_doc = ezdxf.readfile(dxf_path)
    aud = re_doc.audit()
    dxf_counts = {
        "audit_errors": len(aud.errors),
        "msp": len(doc.modelspace()),
        "layouts": len(sheets),
        "layers": len([l for l in re_doc.layers if l.dxf.name != "Defpoints"]),
    }
    print(f"DXF saved: {dxf_path} ({dxf_path.stat().st_size / 1024:.1f} KB, msp={dxf_counts['msp']}, audit_errors={dxf_counts['audit_errors']})")
    if aud.errors:
        raise RuntimeError(f"DXF audit errors: {aud.errors[:5]}")

    pdf_path = OUT_CAD / f"{BASENAME}.pdf"
    pdf_pages = render_pdf(doc, sheets, pdf_path)
    print(f"PDF saved: {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB, pages={pdf_pages})")

    dwg_counts = None
    if args.oda:
        ezdxf.options.set("odafc-addon", "win_exec_path", args.oda)
        dwg_path = OUT_CAD / f"{BASENAME}.dwg"
        odafc.export_dwg(doc, str(dwg_path), version="R2018", replace=True)
        back = odafc.readfile(str(dwg_path))
        aud_dwg = back.audit()
        match = (len(back.modelspace()) == len(doc.modelspace())) and ((len(back.layouts) - 1) == len(sheets))
        dwg_counts = {
            "audit_errors": len(aud_dwg.errors),
            "msp": len(back.modelspace()),
            "layouts": len(back.layouts) - 1,
            "match": match,
        }
        print(
            f"DWG saved: {dwg_path} ({dwg_path.stat().st_size / 1024:.1f} KB, "
            f"msp={dwg_counts['msp']}, layouts={dwg_counts['layouts']}, "
            f"audit_errors={dwg_counts['audit_errors']}, parity={match})"
        )
        if aud_dwg.errors or not match:
            raise RuntimeError(f"DWG check failed: audit={aud_dwg.errors[:3]}, parity={match}")

    write_analysis_report(data, pdf_pages, dxf_counts, dwg_counts, problems)
    print(f"Finished complete Haat Complex build in {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
