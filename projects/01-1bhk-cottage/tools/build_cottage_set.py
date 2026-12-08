"""Master compositor building the editable 1 BHK Cottage A1 DXF, DWG, PDF drawing set and analysis report.

Usage:
    python projects/01-1bhk-cottage/tools/build_cottage_set.py --oda path/to/ODAFileConverter.exe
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
COTTAGE_ROOT = TOOLS_DIR.parent
sys.path.insert(0, str(TOOLS_DIR))

from details import (  # noqa: E402
    draw_detail_entrance_steps,
    draw_detail_eaves_plinth,
    draw_detail_green_roof_gutter,
    draw_detail_pivot_curtain,
    draw_detail_ridge,
    draw_detail_skylight,
    level_schedule_rows,
    missing_info_rows,
    opening_schedule_rows,
    space_schedule_rows,
)
from drafting import CTB_NAME, Pen, Table, new_document, ptext  # noqa: E402
from plans import draw_enlarged_bathroom_plan, draw_ground_floor_plan, draw_site_and_roof_plan  # noqa: E402
from sections_and_elevations import draw_elevation, draw_section  # noqa: E402

OUT_CAD = COTTAGE_ROOT / "cad"
OUT_DOCS = COTTAGE_ROOT / "docs"
MODEL_JSON = COTTAGE_ROOT / "out" / "model_extract.json"
BASENAME = "1bhk_cottage_drawing_set"

SHEET_W, SHEET_H = 841.0, 594.0
TB_W = 92.0
AREA = (22.0, 14.0, SHEET_W - 10.0 - TB_W - 4.0, SHEET_H - 14.0)  # 715 x 566 mm usable
TITLE_H = 14.0
GAP = 8.0
PROJECT_TITLE = "1 BHK COTTAGE"
SUBTITLE = "HERITAGE A-FRAME COTTAGE - WORKING DRAWINGS"
DATE_STR = "09.12.2026"
REV_STR = "R0"


@dataclass
class Drawing:
    key: str
    title: str
    scale: int
    fn: object
    args: tuple = ()
    north: bool = False
    ext: tuple = ()
    offset: tuple = (0.0, 0.0)


@dataclass
class Sheet:
    number: str
    title: str
    drawings: list = field(default_factory=list)
    mode: str = "drawings"


class Placer:
    """Places each drawing in ModelSpace at true 1:1 mm without overlap."""

    def __init__(self, doc: ezdxf.document.Drawing) -> None:
        self.doc = doc
        self.msp = doc.modelspace()
        self.scratch = new_document()
        self.x = 0.0
        self.y = 0.0
        self.row_h = 0.0
        self.row_max = 180000.0
        self.gap = 8000.0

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


def _draw_title_block(lay, doc, sheet: Sheet, scales_txt: str) -> None:
    x0, y0, x1, y1 = 20.0, 10.0, SHEET_W - 10.0, SHEET_H - 10.0
    bx0 = x1 - TB_W
    lay.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": "A-ANNO-TTLB"})
    lay.add_line((bx0, y0), (bx0, y1), dxfattribs={"layer": "A-ANNO-TTLB"})

    # Horizontal partitions inside right-hand 92mm sidebar
    splits = [y1 - 46, y1 - 115, y1 - 185, y1 - 245, y0 + 135, y0 + 82, y0 + 46, y0 + 22]
    for sy in splits:
        lay.add_line((bx0, sy), (x1, sy), dxfattribs={"layer": "A-ANNO-TTLB-THIN"})

    ptext(lay, PROJECT_TITLE, bx0 + 5, y1 - 16, 6.2, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "SINGLE-STOREY A-FRAME RESIDENCE", bx0 + 5, y1 - 26, 2.5, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "SOURCE: COTTAGEFINAL.SKP", bx0 + 5, y1 - 36, 2.2, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "GENERAL NOTES:", bx0 + 5, y1 - 56, 2.4, "BOTTOM_LEFT", "A-TEXT")
    notes = [
        "1. ALL DIMENSIONS IN MILLIMETRES.",
        "2. LEVELS IN METRES RELATIVE TO",
        "   GROUND DATUM +/-0.000.",
        "3. FFL +0.600 ABOVE DATUM.",
        "4. NORTH = +Y (NORTHANGLE 0.0).",
        "5. STRUCTURAL SPECS & MISSING",
        "   BATH FIXTURES NOT FABRICATED.",
        "6. REFER A-501 FOR SCHEDULES",
        "   AND FLAGGED CLARIFICATIONS.",
    ]
    for idx, line in enumerate(notes):
        ptext(lay, line, bx0 + 5, y1 - 65 - idx * 5.2, 2.0, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "KEY / MODEL INFO:", bx0 + 5, y1 - 126, 2.4, "BOTTOM_LEFT", "A-TEXT")
    meta = [
        "GEO: 30.3165 N, 78.0322 E",
        "PLINTH: 0.000..+0.540 m",
        "DECK BOARDS: +0.540..+0.600 m",
        "PAVILION ROOF: +3.800..+4.200 m",
        "A-FRAME PEAK: +6.250 m",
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
        ptext(lay, tline, bx0 + 5, y0 + 114 - idx * 8.0, 3.0, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "SCALE:", bx0 + 5, y0 + 72, 2.1, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, scales_txt, bx0 + 5, y0 + 60, 3.0, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "UNITS: MILLIMETRES / METRES", bx0 + 5, y0 + 51, 2.0, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, f"DATE: {DATE_STR}", bx0 + 5, y0 + 36, 2.3, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, f"REVISION: {REV_STR}", bx0 + 5, y0 + 27, 2.3, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "SHEET NO:", bx0 + 5, y0 + 14, 2.0, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, sheet.number, bx0 + 48, y0 + 6, 5.2, "BOTTOM_LEFT", "A-TEXT")

    # Configure Plot Page Setup for monochrome CTB plotting
    lay.page_setup(size=(SHEET_W, SHEET_H), margins=(0, 0, 0, 0), units="mm", name=CTB_NAME)


def _layout_drawings_sheet(doc, sheet: Sheet, problems: list[str], sheets_all: list[Sheet]):
    lay = doc.layouts.new(sheet.number)
    scales = sorted({d.scale for d in sheet.drawings}, reverse=True)
    scales_txt = ", ".join(f"1:{s}" for s in scales) if scales else "AS NOTED / NTS"
    _draw_title_block(lay, doc, sheet, scales_txt)

    ax0, ay0, ax1, ay1 = AREA
    avail_w = ax1 - ax0
    avail_h = ay1 - ay0

    if sheet.mode == "cover":
        _draw_cover_content(lay, sheets_all)
        return lay
    if sheet.mode == "schedules":
        _draw_schedules_content(lay)
        return lay

    def size_on_paper(d: Drawing):
        x0, y0, x1, y1 = d.ext
        pad = 5.0 * d.scale
        win = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
        return win, ((win[2] - win[0]) / d.scale, (win[3] - win[1]) / d.scale)

    # Row-based packing preserving order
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
            vp.dxf.flags = vp.dxf.flags | 16384  # locked scale

            ty = y - vh - 4.0
            n = sheet.drawings.index(d) + 1
            lay.add_circle((x + 6.0, ty - 3.0), 4.2, dxfattribs={"layer": "A-TEXT"})
            ptext(lay, str(n), x + 6.0, ty - 1.2, 2.8, "BOTTOM_CENTER", "A-TEXT")
            ptext(lay, sheet.number, x + 6.0, ty - 5.4, 1.7, "TOP_CENTER", "A-TEXT")
            ptext(lay, d.title, x + 13.5, ty - 2.0, 3.0, "BOTTOM_LEFT", "A-TEXT")
            ptext(lay, f"SCALE 1:{d.scale}", x + 13.5, ty - 4.2, 2.1, "TOP_LEFT", "A-TEXT")
            lay.add_line((x + 13.5, ty - 3.1), (x + min(vw, 13.5 + len(d.title) * 2.2), ty - 3.1), dxfattribs={"layer": "A-TEXT"})
            x += vw + GAP
        y -= rh + GAP
    return lay


def _draw_cover_content(lay, sheets_all: list[Sheet]) -> None:
    ax0, ay0, ax1, ay1 = AREA
    y = ay1 - 10.0
    ptext(lay, "1 BHK COTTAGE - ARCHITECTURAL DRAWING SET", ax0, y - 10, 10.0, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "DERIVED DIRECTLY FROM 3D SKETCHUP MODEL: COTTAGEFINAL.SKP", ax0, y - 22, 4.5, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, f"DATE: {DATE_STR}   |   REVISION: {REV_STR}   |   SHEET SIZE: A1 (841 x 594 mm)", ax0, y - 32, 3.2, "BOTTOM_LEFT", "A-TEXT")

    summary = [
        "1. MODEL OVERVIEW & ARCHITECTURAL CONFIGURATION",
        "   - Single-storey, ground-floor-only cottage ('Heritage_A_Frame_Cottage') raised on a 540 mm concrete",
        "     plinth plus 60 mm timber deck boards (Finished Floor Level FFL = +0.600 m above +/-0.000 Ground).",
        "   - Two intersecting volumes: (a) West A-Frame Wing (6600 x 9000 mm, ridge +6.250 m, 59.5 deg slope)",
        "     housing Outer Living Porch, Bedroom and Rear Bath Shell; (b) East Flat-Roofed Glass Pavilion",
        "     (6000 x 5500 mm, green roof top +4.200 m) housing Living/Gathering, Dining and Pantry.",
        "   - Cantilevered South Entrance Canopy (+3.800..+4.050 m) with 7 downlights and tempered glass",
        "     deck balustrade (+1.640 m). Geolocation: 30.3165 N, 78.0322 E (Dehradun), NorthAngle = 0.0 deg (+Y).",
        "2. PRIMARY DRAFTING & VERIFICATION PRINCIPLES",
        "   - Zero invented geometry: all plans, sections, elevations and details are generated by exact 3D B-rep",
        "     plane slicing and analytic hidden-line clipping from COTTAGEFINAL.skp.",
        "   - Missing architectural elements (bathroom door cut, sanitary fixtures, bedroom wardrobe,",
        "     door leaves/swings on D2, pantry appliances, foundation footings, MEP specs) are NOT fabricated",
        "     and are explicitly flagged in schedules and sheet notes for architectural verification.",
    ]
    for i, line in enumerate(summary):
        h = 3.0 if line[0].isdigit() else 2.4
        ptext(lay, line, ax0, y - 50 - i * 6.5, h, "BOTTOM_LEFT", "A-TEXT")

    dl_rows = [
        [s.number, s.title, ", ".join(f"1:{v}" for v in sorted({d.scale for d in s.drawings}, reverse=True)) or "NTS"]
        for s in sheets_all
    ]
    Table(lay, ax0, y - 165, [28, 300, 52], row_h=6.8, text_h=2.3).draw("DRAWING INDEX", ["SHEET", "SHEET TITLE", "SCALE"], dl_rows)

    layers_rows = [
        ["A-WALL-EXT / INT", "0.50 / 0.30", "Cut external shell walls and internal partitions"],
        ["A-DOOR / A-WINDOW", "0.25 / 0.25", "Doors, pivot rail, curtain glazing, mullions, skylight, balustrade"],
        ["A-COLUMN / A-ROOF", "0.50 / 0.35", "Structural posts/fins/slabs and roof profiles/ridge"],
        ["A-FURNITURE / A-SANITARY", "0.18 / 0.18", "Furniture, pantry, linear drains, gutter, downpipe, 2000L tank"],
        ["A-SECTION / A-ELEVATION", "0.35 / 0.25", "Section cutting planes and visible elevation geometry"],
        ["A-DIM / A-TEXT / A-LEVEL", "0.13 / 0.15", "Dimensions, annotations, room tags and level markers"],
        ["A-HATCH / A-GRID / A-SITE", "0.09..0.18", "Material hatches, structural grids, deck, paving and landscape"],
    ]
    Table(lay, ax0 + 395, y - 165, [85, 36, 185], row_h=6.8, text_h=2.1).draw("CAD LAYER STANDARD", ["LAYER", "WT (mm)", "USE"], layers_rows)


def _draw_schedules_content(lay) -> None:
    ax0, ay0, ax1, ay1 = AREA
    y = ay1 - 8.0
    y = Table(lay, ax0, y, [14, 72, 32, 34, 96], row_h=5.2, text_h=1.8).draw(
        "EXTRACTED LEVEL SCHEDULE (mm / m ABOVE GROUND DATUM +/-0.000)",
        ["ID", "DATUM DESCRIPTION", "ELEV (mm)", "LEVEL (m)", "MODEL SOURCE / NOTES"],
        level_schedule_rows(),
    )
    y -= 10.0
    Table(lay, ax0, y, [14, 78, 36, 26, 94], row_h=5.4, text_h=1.8).draw(
        "SPACE & FLOOR AREA SCHEDULE (*CLEAR AREA BOUNDED BY A-FRAME EAVES / PARTITION)",
        ["ID", "SPACE NAME", "CLEAR SIZE (mm)", "AREA", "NOTES"],
        space_schedule_rows(),
    )

    x_r = ax0 + 260.0
    y_r = ay1 - 8.0
    y_r = Table(lay, x_r, y_r, [16, 76, 24, 24, 24, 64, 140], row_h=5.2, text_h=1.8).draw(
        "DOOR, GLAZING & OPENING SCHEDULE (DIRECTLY FROM COTTAGEFINAL.SKP, mm)",
        ["MARK", "OPENING / ASSEMBLY", "WIDTH", "HEIGHT", "SILL", "LOCATION", "MODEL STATUS & NOTES"],
        opening_schedule_rows(),
    )
    y_r -= 10.0
    Table(lay, x_r, y_r, [18, 72, 278], row_h=6.2, text_h=1.9).draw(
        "FLAGGED MISSING INFORMATION & MODEL CLARIFICATIONS REQUIRED (DO NOT FABRICATE)",
        ["ID", "MISSING / AMBIGUOUS ELEMENT", "FINDING IN COTTAGEFINAL.SKP & ARCHITECTURAL CLARIFICATION NEEDED"],
        missing_info_rows(),
    )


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
        "title": "1 BHK Cottage - Architectural Drawing Set",
        "subject": "Ground floor plan, sections, elevations, details and schedules from COTTAGEFINAL.skp",
        "creator": "projects/01-1bhk-cottage/tools/build_cottage_set.py",
    })
    out.save(str(path), garbage=3, deflate=True)
    return out.page_count


def write_analysis_report(data: dict, pdf_pages: int, dxf_counts: dict, dwg_counts: dict | None, problems: list[str]) -> None:
    OUT_DOCS.mkdir(parents=True, exist_ok=True)
    report_path = OUT_DOCS / "cottage_model_analysis_and_report.md"

    def md_table(headers: list[str], rows: list[list[str]]) -> str:
        lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
        for r in rows:
            lines.append("| " + " | ".join(str(c) for c in r) + " |")
        return "\n".join(lines)

    botanical_rows = [
        [
            lb["key"],
            lb["name"],
            f"{lb['bbox_m'][0]:.2f}..{lb['bbox_m'][3]:.2f}",
            f"{lb['bbox_m'][1]:.2f}..{lb['bbox_m'][4]:.2f}",
            f"{lb['bbox_m'][2]:.2f}..{lb['bbox_m'][5]:.2f}",
        ]
        for lb in data.get("landscape_botanical", [])
    ]

    md = f"""# 1 BHK Cottage Architectural Analysis, Verification & Missing-Information Report

**Primary Source of Truth:** `{data['source_file']}` (extracted directly via `SketchUpAPI.dll`)  
**Display Units:** `{data['units']}` (documented at 1:1 in millimetres; levels in metres)  
**Geolocation & Orientation:** Latitude `{data['geolocation']['lat']} N`, Longitude `{data['geolocation']['lon']} E` (Dehradun, India), `NorthAngle = {data['geolocation']['north_angle_deg']} deg` (`+Y` axis = True North)  
**Deliverables Generated:**
- AutoCAD 2018 DWG: `projects/01-1bhk-cottage/cad/{BASENAME}.dwg`
- AutoCAD R2018 DXF: `projects/01-1bhk-cottage/cad/{BASENAME}.dxf`
- Monochrome Plot Style: `projects/01-1bhk-cottage/cad/{CTB_NAME}`
- Multi-Sheet A1 Vector PDF (`{pdf_pages}` pages): `projects/01-1bhk-cottage/cad/{BASENAME}.pdf`

---

## 1. Extracted Model Summary & Architectural Configuration

1. **Building Footprint & Plinth (`Plinth_and_Deck`):**
   - Concrete plinth spans `X = -0.45..11.00 m` × `Y = -2.00..7.45 m` plus North A-frame rear plinth extension `X = -0.45..7.05 m` × `Y = 7.45..9.45 m`, total height `540 mm` (`±0.000..+0.540 m`).
   - Timber `Deck_Boards` (`60 mm` thick, `+0.540..+0.600 m`) establish uniform interior and outdoor deck **FFL = +0.600 m**.
   - Two concrete entry step flights: South (`3000 mm` wide, 2 steps outside plinth `Y = -2.70..-2.00 m`, risers `200 mm`) and East (`2200 mm` wide, `X = 11.00..11.70 m`).
   - Three `300 mm` wide `Linear_Rain_Drain` metal grates run between deck boards along A-frame eaves lines.
   - South & East open deck perimeter guard uses `12` steel `50×50 mm` balustrade posts, `10` panels of `20 mm` `Double_Glazing` (`Z = +0.660..+1.600 m`), and continuous `70×40 mm` top rail to `+1.640 m`.
2. **West Wing — `Heritage A-Frame Wing` (`X = 0.00..6.60 m`, `Y = 0.00..9.00 m`):**
   - Terracotta-style (`168, 90, 60` default / blade geometry) symmetric A-frame envelope rising at `59.5°` from `+0.600 m` to outer apex `+6.200 m` (`Ridge_Cap` `+5.830..+6.250 m`, width `440 mm`). Structural roof blade horizontal base thickness = `348 mm` (`~300 mm` perpendicular to slope).
   - **Outer Living / Covered Porch (`Y = 0.00..2.92 m`, `X = 0.35..4.48 m`):** Fitted with porch sofa (`2050×710`), two lounge chairs (`700×650`), coffee table (`1000×500`), rug (`2400×1000`), two lanterns, and a central suspended pendant (`Ø440 mm` at `+3.20 m`).
   - **Bedroom (`Y = 3.00..6.50 m`, `X = 0.35..4.48 m` at FFL):** Separated from Porch by full-height triangular `Porch_Gable_Glass` curtain wall (`+0.660..+5.609 m`), connected eastwards into Living via a `900 × 2400 mm` clear doorway (`Y = 4.20..5.10 m`, head `+3.000 m`), lit from the West roof slope by an angled `Roof_Window` (`1300 mm` along Y × `700 mm` horizontal projection), furnished with Bed (`2000×1750` + headboard), two bedside tables and lamps. Because of the `59.5°` roof slope, `≥ 2.10 m` clear standing headroom starts `1586 mm` inward from `X = 0` (`X = 1.586 m`).
   - **Rear Compartment / Attached Bath Shell (`Y = 6.60..8.75 m`, `X = 0.35..6.25 m` at FFL):** Separated from Bedroom by `100 mm` `Bedroom_Bath_Partition` (`Y = 6.50..6.60 m`) and closed northwards by `200 mm` `Rear_Gable_Wall` (`+0.60..+3.00 m`) + triangular `Rear_Gable_Glass` clerestory (`+3.08..+5.609 m`) and high `Rear_Bath_Window` (`800 × 700 mm`, sill `+1.800 m`).
3. **East Wing — `Glass_Pavilion` (`X = 4.48..10.48 m`, `Y = 1.50..7.00 m`, flat roof `+3.800..+4.200 m`):**
   - Covered by `340 mm` concrete `Pavilion_Roof_Slab` (`+3.800..+4.140 m`) + `60 mm` `Pavilion_Green_Roof` (`+4.140..+4.200 m`), drained at North (`Y = 7.00..7.18 m`) by `Pavilion_Gutter` (`180×160 mm`) + `100 mm` `Downpipe` into a `2000L` octagonal `Rainwater_Tank_2000L` (`1100×1100×1600 mm`).
   - Full-height `Double_Glazing` curtain walls along South (`5500 mm`), East front (`2450 mm`), and West return (`900 mm`), anchored by `250×600 mm` frame fins and `250 mm` corner/east posts. Includes the `1794 × 2440 mm` South Pivot Entrance bay with `1300 mm` stainless `Door_Pull`.
   - North and NE insulated perimeter walls consist of `100 mm` interior lining + `100 mm` charred cladding (`200 mm` total), pierced by `2400 × 700 mm` `North_Clerestory` (`+2.800..+3.500 m`).
   - Interior accommodates open **Gathering / Living** (L-sofa `2600×900` + `850×1400`, coffee table `1000×700`, rug, 2 wall artworks), **Dining** (`1600×900` table + 4 chairs + `Ø520` pendant light), and **Pantry** (`2100×600` counter/worktop + 2 upper shelves + `850×700×2400` tall unit).
4. **`Cantilever_Canopy` & Site Landscaping:**
   - Cantilevered South canopy (`+3.800..+4.050 m`) projects `1.65 m` past the A-frame front blade (`X = 1.35..8.25 m`, `Y = -1.65..+1.50 m`) with `7` recessed `120×120 mm` downlights.
   - `Stone_Flag_Paving` approach path (`2400 mm` wide from South `Y = -12.0 m` plus `1400 mm` East branch), three gravel/rain garden zones, and `7` USDZ landscape objects:

{md_table(["KEY", "ASSET NAME", "X (m)", "Y (m)", "Z (m)"], botanical_rows)}

---

## 2. Dimension & Level Schedule

{md_table(["ID", "LEVEL DESCRIPTION", "ELEV (mm)", "LEVEL (m)", "NOTES"], level_schedule_rows())}

---

## 3. Space & Opening Schedules

{md_table(["ID", "SPACE", "CLEAR SIZE (mm)", "AREA", "NOTES"], space_schedule_rows())}

{md_table(["MARK", "ASSEMBLY", "WIDTH (mm)", "HEIGHT (mm)", "SILL (mm)", "LOCATION", "STATUS & NOTES"], opening_schedule_rows())}

---

## 4. Missing Information, Discrepancies & Items Requiring Clarification

Every item below was audited directly against `COTTAGEFINAL.skp`. No measurements or fixtures were invented:

{md_table(["ID", "ELEMENT", "FINDING & CLARIFICATION REQUIRED"], missing_info_rows())}

---

## 5. Automated Cross-Check Verification Summary

- **CAD Sheet Fit Check:** `{len(problems)}` layout overflow issues across 9 A1 sheets (`A-000`, `A-101`, `A-201`, `A-202`, `A-301`, `A-302`, `A-401`, `A-402`, `A-501`).
- **DXF R2018 Audit (`{BASENAME}.dxf`):** `{dxf_counts['audit_errors']}` errors, `{dxf_counts['msp']}` model-space entities, `{dxf_counts['layouts']}` paper-space sheets, `{dxf_counts['layers']}` user layers.
- **ODA R2018 DWG Round-Trip (`{BASENAME}.dwg`):** `{dwg_counts['audit_errors'] if dwg_counts else 'N/A'}` audit errors; entity parity DXF vs DWG = `{dwg_counts['match'] if dwg_counts else 'skipped'}`.
- **Vector PDF Render (`{BASENAME}.pdf`):** `{pdf_pages}` A1 sheets rendered with monochrome object lineweights via `PyMuPdfBackend`.
"""
    report_path.write_text(md, encoding="utf-8")
    print(f"Wrote report: {report_path}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build 1 BHK Cottage DWG, DXF, PDF working drawing set.")
    ap.add_argument("--model", default=str(MODEL_JSON))
    ap.add_argument("--oda", default=os.environ.get("ODA_FILE_CONVERTER"))
    args = ap.parse_args()

    t0 = time.time()
    data = json.loads(Path(args.model).read_text(encoding="utf-8"))
    OUT_CAD.mkdir(parents=True, exist_ok=True)
    doc = new_document()

    sheets = [
        Sheet("A-000", "COVER SHEET, DRAWING INDEX & MODEL OVERVIEW", mode="cover"),
        Sheet(
            "A-101",
            "GROUND FLOOR ARCHITECTURAL PLAN & SITE / ROOF PLAN",
            drawings=[
                Drawing("plan", "GROUND FLOOR ARCHITECTURAL PLAN (CUT +1.500m)", 50, draw_ground_floor_plan, (data,), north=True),
                Drawing("site", "SITE CONTEXT & ROOF PLAN", 100, draw_site_and_roof_plan, (data,), north=True),
            ],
        ),
        Sheet(
            "A-201",
            "EXTERNAL ELEVATIONS - SOUTH (FRONT) & NORTH (REAR)",
            drawings=[
                Drawing("elev_s", "SOUTH (FRONT) ELEVATION", 50, draw_elevation, (data, "S")),
                Drawing("elev_n", "NORTH (REAR) ELEVATION", 50, draw_elevation, (data, "N")),
            ],
        ),
        Sheet(
            "A-202",
            "EXTERNAL ELEVATIONS - EAST & WEST",
            drawings=[
                Drawing("elev_e", "EAST ELEVATION", 50, draw_elevation, (data, "E")),
                Drawing("elev_w", "WEST ELEVATION", 50, draw_elevation, (data, "W")),
            ],
        ),
        Sheet(
            "A-301",
            "BUILDING SECTIONS A-A (TRANSVERSE) & B-B (LONGITUDINAL)",
            drawings=[
                Drawing("sec_a", "SECTION A-A (THROUGH BEDROOM, LIVING & DINING @ Y=4.645m)", 50, draw_section, (data, "S", 4.645, "A-A")),
                Drawing("sec_b", "SECTION B-B (THROUGH PORCH, BEDROOM & BATH SHELL @ X=2.400m)", 50, draw_section, (data, "W", 2.400, "B-B")),
            ],
        ),
        Sheet(
            "A-302",
            "BUILDING SECTION C-C & ENLARGED BATHROOM SHELL PLAN",
            drawings=[
                Drawing("sec_c", "SECTION C-C (THROUGH DECK, DINING, PANTRY & RWT @ X=8.900m)", 50, draw_section, (data, "E", 8.900, "C-C")),
                Drawing("bath", "ENLARGED REAR BATHROOM SHELL PLAN (CLARIFICATION REQ'D)", 20, draw_enlarged_bathroom_plan, (data,)),
            ],
        ),
        Sheet(
            "A-401",
            "ENLARGED ROOF, EAVES, GUTTER & SKYLIGHT DETAILS",
            drawings=[
                Drawing("d1", "D1 - A-FRAME EAVES, RAIN DRAIN & PLINTH DETAIL", 10, draw_detail_eaves_plinth, (data,)),
                Drawing("d2", "D2 - GREEN ROOF, NORTH CLERESTORY & GUTTER DETAIL", 10, draw_detail_green_roof_gutter, (data,)),
                Drawing("d3", "D3 - SLOPED ROOF WINDOW SKYLIGHT DETAIL", 10, draw_detail_skylight, (data,)),
                Drawing("d4", "D4 - A-FRAME RIDGE APEX & CAP DETAIL", 10, draw_detail_ridge, (data,)),
            ],
        ),
        Sheet(
            "A-402",
            "ENTRANCE STEPS, BALUSTRADE & PIVOT GLAZING DETAILS",
            drawings=[
                Drawing("d5", "D5 - SOUTH STEPS, BALUSTRADE & CANOPY DETAIL", 20, draw_detail_entrance_steps, (data,)),
                Drawing("d6", "D6 - SOUTH PIVOT ENTRANCE & CURTAIN GLAZING ELEVATION", 25, draw_detail_pivot_curtain, (data,)),
            ],
        ),
        Sheet("A-501", "LEVEL, SPACE, OPENING & MISSING-INFORMATION SCHEDULES", mode="schedules"),
    ]

    placer = Placer(doc)
    for s in sheets:
        for d in s.drawings:
            placer.place(d)

    problems: list[str] = []
    for s in sheets:
        _layout_drawings_sheet(doc, s, problems, sheets)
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
    print(f"Finished complete 1 BHK Cottage build in {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
