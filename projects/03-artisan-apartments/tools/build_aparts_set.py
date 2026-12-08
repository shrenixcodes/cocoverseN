"""Master compositor building editable Artisan Apartments (40x2BHK) A1 DXF, DWG, PDF & Report.

Usage:
    python projects/03-artisan-apartments/tools/build_aparts_set.py --oda path/to/ODAFileConverter.exe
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
APARTS_ROOT = TOOLS_DIR.parent
sys.path.insert(0, str(TOOLS_DIR))

from details import (  # noqa: E402
    area_summary_rows,
    block_unit_schedule_rows,
    draw_detail_balcony_door,
    draw_detail_hub_verandah,
    draw_detail_roof_pergola_pv,
    draw_detail_stilt_canopy,
    draw_detail_window_wall,
    level_schedule_rows,
    missing_info_rows,
    opening_schedule_rows,
)
from drafting import CTB_NAME, Pen, Table, new_document, ptext  # noqa: E402
from plans import (  # noqa: E402
    draw_block_roof_plan,
    draw_block_stilt_plan,
    draw_block_upper_plan,
    draw_community_hub_plan,
    draw_courtyard_and_hub_plan,
    draw_overall_complex_floor_plan,
    draw_roof_plan,
    draw_site_plan,
    draw_unit_detail_plan,
)
from sections_and_elevations import draw_elevation, draw_section  # noqa: E402

OUT_CAD = APARTS_ROOT / "cad"
OUT_DOCS = APARTS_ROOT / "docs"
MODEL_JSON = APARTS_ROOT / "out" / "model_extract.json"
BASENAME = "artisan_apartments_drawing_set"

SHEET_W, SHEET_H = 841.0, 594.0
TB_W = 92.0
AREA = (22.0, 14.0, SHEET_W - 10.0 - TB_W - 4.0, SHEET_H - 14.0)  # 713 x 566 mm usable
TITLE_H = 13.0
GAP = 7.0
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
    mode: str = "drawings"
    stack_vertical: bool = False


class Placer:
    """Places each drawing in ModelSpace at true 1:1 mm without overlap."""

    def __init__(self, doc: ezdxf.document.Drawing) -> None:
        self.doc = doc
        self.msp = doc.modelspace()
        self.scratch = new_document()
        self.x = 0.0
        self.y = 0.0
        self.row_h = 0.0
        self.row_max = 650000.0
        self.gap = 20000.0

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

    ptext(lay, "ARTISAN APARTMENTS", bx0 + 5, y1 - 15, 4.9, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "& COMMUNITY HUB", bx0 + 5, y1 - 23, 4.9, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "5x BLOCKS (40x2BHK) + COMM. FACILITIES", bx0 + 5, y1 - 31, 2.0, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "SOURCE: APARTSFINAL.SKP", bx0 + 5, y1 - 39, 2.1, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "GENERAL NOTES:", bx0 + 5, y1 - 56, 2.4, "BOTTOM_LEFT", "A-TEXT")
    notes = [
        "1. ALL DIMENSIONS IN MILLIMETRES.",
        "2. LEVELS IN METRES RELATIVE TO",
        "   NGL / GROUND DATUM +/-0.000.",
        "3. STILT +0.15m | L1..L4 @ +3.15m",
        "4. NORTH = +Y (NORTHANGLE 0.0).",
        "5. INTERIOR PARTITIONS, STAIRS,",
        "   & FOOTINGS NOT FABRICATED.",
        "6. REFER A-011 FOR SCHEDULES",
        "   AND FLAGGED CLARIFICATIONS.",
    ]
    for idx, line in enumerate(notes):
        ptext(lay, line, bx0 + 5, y1 - 65 - idx * 5.2, 2.0, "BOTTOM_LEFT", "A-TEXT")

    ptext(lay, "KEY / MODEL INFO:", bx0 + 5, y1 - 126, 2.4, "BOTTOM_LEFT", "A-TEXT")
    meta = [
        "GEO: 30.3165 N, 78.0322 E",
        "SITE: 124.68 x 82.79 m (10,322 m2)",
        "40 UNITS (69.92 m2 EA.) + CORE",
        "MAIN ROOF +16.05 / PEAK +18.75 m",
        "38x SOLAR PV ARRAYS ROOFTOP",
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
        ptext(lay, tline, bx0 + 5, y0 + 114 - idx * 8.0, 2.8, "BOTTOM_LEFT", "A-TEXT")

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
    ptext(lay, "ARTISAN APARTMENTS (40x2BHK) & COMMUNITY HUB - WORKING DRAWINGS", ax0, y - 10, 8.6, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, "DERIVED DIRECTLY FROM 3D SKETCHUP MODEL: APARTSFINAL.SKP", ax0, y - 22, 4.2, "BOTTOM_LEFT", "A-TEXT")
    ptext(lay, f"DATE: {DATE_STR}   |   REVISION: {REV_STR}   |   GEO: 30.3165 N, 78.0322 E   |   SHEET SIZE: A1", ax0, y - 31, 2.9, "BOTTOM_LEFT", "A-TEXT")

    summary = [
        "1. MODEL OVERVIEW, GEOMETRY & PROGRAMMATIC RECONCILIATION",
        "   - Compound Envelope: 124.68 x 82.79 m Stone Boundary Wall (10,322.26 m2) with South Public Road, Entry Gate & Perimeter Drive.",
        "   - Five Identical Residential Blocks (Block A-E): Stilt Ground Parking (+0.15m FFL) + 4 Upper Storeys (L1 +3.45, L2 +6.60, L3 +9.75, L4 +12.90m).",
        "   - Total Residential Inventory: 40x 2BHK Units (8 flats per block, 63.84m2 unit + 6.08m2 balcony = 69.92m2 ea) + 30x Solar PV Arrays (+16.87m).",
        "   - South Community Hub & Utilities: Security Cabin (20m2), Elec/Storage (79.8m2), Community Room & Multipurpose Hall (2x164.45m2), Gateway.",
        "   - Landscape Amenities: Central Plaza (18x18m + Broadleaf Sal Tree), Children's Play Area (11x7m), Kitchen Garden (6 beds), 205 Shrubs, 44 Trees.",
        "2. DRAFTING FIDELITY & NON-FABRICATED OMISSIONS AUDIT",
        "   - Prompt Reconciliation: Template prompt referenced Haat shops; APARTSFINAL.skp documents Artisan Apartments 40x2BHK & Community Hub.",
        "   - Zero invented partitions/fixtures: Apartment interiors have 1 single 150mm Internal_Wall & no stairs inside cores (flagged on all sheets).",
    ]
    for i, line in enumerate(summary):
        h = 2.8 if line[0].isdigit() else 2.2
        ptext(lay, line, ax0, y - 46 - i * 5.8, h, "BOTTOM_LEFT", "A-TEXT")

    dl_rows = [
        [s.number, s.title, ", ".join(f"1:{v}" for v in sorted({d.scale for d in s.drawings}, reverse=True)) or "NTS"]
        for s in sheets_all
    ]
    Table(lay, ax0, y - 116, [22, 304, 52], row_h=6.0, text_h=2.05).draw(
        "DRAWING INDEX (A-001 TO A-011)", ["SHEET", "SHEET TITLE", "SCALE"], dl_rows
    )

    layers_rows = [
        ["A-WALL / A-WALL-PARTITION", "0.50 / 0.30", "230mm External walls, core walls, parapets & 150mm partitions"],
        ["A-DOOR / A-WINDOW", "0.25 / 0.25", "Sliding doors, service doors, shutters, windows, frames & louvres"],
        ["A-COLUMN / A-ROOF", "0.50 / 0.35", "Stilt RC columns/beams, roof slabs, pergolas & solar PV arrays"],
        ["A-FLOOR / A-STAIR", "0.18 / 0.25", "Plinths, slabs, balconies, steps & play structures"],
        ["A-SECTION / A-ELEVATION", "0.35 / 0.25", "Section cut planes & visible elevation profiles"],
        ["A-DIM / A-TEXT / A-LEVEL", "0.13 / 0.15", "Dimensions, unit IDs, notes & elevation markers"],
        ["A-HATCH / A-GRID / A-SITE", "0.09..0.18", "Material hatches, structural grids, roads, plaza & planting"],
        ["A-DETAIL / A-HIDDEN", "0.25 / 0.18", "1:10/1:20 detail joints, railings & indicative footings"],
    ]
    Table(lay, ax0 + 388, y - 116, [92, 34, 198], row_h=6.2, text_h=1.95).draw(
        "CAD LAYER & PLOT STYLE STANDARD", ["LAYER", "WT (mm)", "ARCHITECTURAL USE"], layers_rows
    )

    Table(lay, ax0, y - 220, [16, 130, 32, 534], row_h=5.8, text_h=1.9).draw(
        "CRITICAL MISSING INFORMATION & AUDIT FLAGS (FULL SCHEDULES ON SHEET A-011)",
        ["ID", "AUDIT TOPIC", "PRIORITY", "FINDING IN APARTSFINAL.SKP (NOT FABRICATED)"],
        missing_info_rows({}),
    )


def _draw_schedules_content(lay, data: dict) -> None:
    ax0, _, _, ay1 = AREA
    y = ay1 - 5.0
    y_left = Table(lay, ax0, y, [88, 38, 152, 56], row_h=4.9, text_h=1.7).draw(
        "DATUM & VERTICAL LEVEL SCHEDULE (METRES ABOVE +/-0.000 GROUND)",
        ["LEVEL / BUILDING ELEMENT", "ELEV (m)", "GEOMETRY SOURCE", "STATUS"],
        level_schedule_rows(data),
    )
    y_left -= 8.0
    Table(lay, ax0, y_left, [104, 38, 136, 56], row_h=4.9, text_h=1.7).draw(
        "COMPLEX AREA SUMMARY STATEMENT",
        ["ZONE / BUILDING", "AREA", "BASIS OF MEASUREMENT", "VERIFICATION"],
        area_summary_rows(data),
    )

    x_r = ax0 + 344.0
    y_r = Table(lay, x_r, y, [44, 62, 24, 30, 34, 34, 34, 106], row_h=4.6, text_h=1.65).draw(
        "40-UNIT RESIDENTIAL SCHEDULE BY BLOCK & STOREY (40 x 2BHK SHELLS)",
        ["UNIT IDs", "BLOCK (FACING)", "FLOOR", "FFL", "ENCLOSED", "BALCONY", "PER UNIT", "FLOOR TOTAL"],
        block_unit_schedule_rows(data),
    )
    y_r -= 8.0
    y_r = Table(lay, x_r, y_r, [16, 98, 28, 30, 30, 166], row_h=4.8, text_h=1.65).draw(
        "DOOR, GLAZING & OPENING SCHEDULE",
        ["MARK", "ASSEMBLY", "W(mm)", "H(mm)", "COUNT", "LOCATION"],
        opening_schedule_rows(data),
    )
    y_r -= 8.0
    Table(lay, x_r, y_r, [16, 94, 24, 234], row_h=4.8, text_h=1.6).draw(
        "MISSING INFORMATION & ASSUMPTIONS AUDIT",
        ["ID", "TOPIC", "RISK", "FINDING IN APARTSFINAL.SKP"],
        missing_info_rows(data),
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
    avail_w = ax1 - ax0
    avail_h = ay1 - ay0

    def size_on_paper(d: Drawing):
        x0, y0, x1, y1 = d.ext
        pad = 3.5 * d.scale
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
            vp.dxf.flags = vp.dxf.flags | 16384

            ty = y - vh - 3.5
            n = sheet.drawings.index(d) + 1
            lay.add_circle((x + 6.0, ty - 3.0), 4.0, dxfattribs={"layer": "A-TEXT"})
            ptext(lay, str(n), x + 6.0, ty - 1.2, 2.6, "BOTTOM_CENTER", "A-TEXT")
            ptext(lay, sheet.number, x + 6.0, ty - 5.2, 1.6, "TOP_CENTER", "A-TEXT")
            ptext(lay, d.title, x + 13.0, ty - 2.0, 2.8, "BOTTOM_LEFT", "A-TEXT")
            ptext(lay, f"SCALE 1:{d.scale}", x + 13.0, ty - 4.0, 1.95, "TOP_LEFT", "A-TEXT")
            lay.add_line((x + 13.0, ty - 3.0), (x + min(vw, 13.0 + len(d.title) * 2.1), ty - 3.0), dxfattribs={"layer": "A-TEXT"})
            x += vw + GAP
        y -= rh + GAP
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
        "title": "Artisan Apartments (40x2BHK) & Community Hub - Architectural Drawing Set",
        "subject": "11-sheet A1 architectural drawing set generated from APARTSFINAL.skp",
        "creator": "projects/03-artisan-apartments/tools/build_aparts_set.py",
    })
    out.save(str(path), garbage=3, deflate=True)
    return out.page_count


def write_analysis_report(data: dict, pdf_pages: int, dxf_counts: dict, dwg_counts: dict | None, problems: list[str]) -> None:
    OUT_DOCS.mkdir(parents=True, exist_ok=True)
    report_path = OUT_DOCS / "aparts_analysis_and_report.md"

    def md_table(headers: list[str], rows: list[list[str]]) -> str:
        lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
        for r in rows:
            lines.append("| " + " | ".join(str(c) for c in r) + " |")
        return "\n".join(lines)

    md = f"""# Artisan Apartments (`40 x 2BHK`) & Community Hub - Architectural Verification & Audit Report

**Primary Source of Truth:** `{data['source_file']}` (`SketchUpAPI.dll` B-rep extraction -> `projects/03-artisan-apartments/out/model_extract.json`)  
**Display Units:** `{data['units']}` (CAD plans/details drafted 1:1 in `mm`; elevations in `m` relative to Ground `±0.000 m`)  
**Geolocation & Orientation:** `lat={data['geolocation']['lat']} N, lon={data['geolocation']['lon']} E`, `NorthAngle={data['geolocation']['north_angle_deg']} deg` (`+Y` = True North)  
**Deliverables (`projects/03-artisan-apartments/cad/` & `docs/`):**
- Native AutoCAD R2018 DWG: [`{BASENAME}.dwg`](../cad/{BASENAME}.dwg)
- AutoCAD R2018 DXF Backup: [`{BASENAME}.dxf`](../cad/{BASENAME}.dxf)
- Monochrome Plot Style Table: [`{CTB_NAME}`](../cad/{CTB_NAME})
- 11-Sheet Vector A1 PDF (`{pdf_pages}` pages): [`{BASENAME}.pdf`](../cad/{BASENAME}.pdf)

---

## 1. Extracted Site & Building Architecture (`APARTSFINAL.skp`)

1. **Compound Site & Access (`124.68 x 82.79 m = 10,322.26 m2`):**
   - Bounded by a perimeter stone boundary wall (`1.50 m` high + `80 mm` coping) with a `10.60 m` South Main Gate (`9.22 m` sliding gate leaf), `8.0 m` Public Road, `9.0 m` Entry Road, full `Perimeter_Drive` ring (`6.0–7.8 m`), and `10` Visitor Parking bays (`25 × 5 m`).
   - Centered around an `18.0 × 18.0 m` `Central_Plaza` (`+0.10 m`), flanked West by `Childrens_Play_Area` (`11 × 7 m`), SE by `Community_Kitchen_Garden` (`6` raised beds `1.2 × 10 m`), `44` trees (`Deodar, Jacaranda, Broadleaf_Sal`), `205` shrubs, `27` vehicles, `30` timber/stone benches, and `9` lamp posts.
2. **Five Uniform Residential Blocks (`Block_A`..`Block_E`, `40 x 2BHK` Flats Total):**
   - `Block_A` (West facing East), `Block_B/C/D` (North row facing South), `Block_E` (East facing West), all facing the Central Plaza.
   - Each block comprises a **Stilt Ground Parking Level (`+0.150 m` FFL, `20.40 × 9.80 m = 199.92 m²` plinth, `8` `450×300 mm` RC columns + `300×450 mm` edge beams + central glass lobby & `4.20 × 1.40 m` canopy)** and **4 Upper Residential Storeys (`Floor 1 +3.45m, Floor 2 +6.60m, Floor 3 +9.75m, Floor 4 +12.90m`, floor-to-floor `3.15 m` / `200 mm` slabs / `2.95 m` clear height)** topped by Main Roof Slab (`+16.05 m`), `1.00 m` Terrace Parapet (`+17.05 m`), `6` Rooftop `Solar_PV_Array` arrays (`+16.87 m`), Pergola Frames, & Core Roof (`+18.75 m`).
   - Each 2BHK flat measures **`63.84 m²` enclosed + `6.08 m²` recessed balcony = `69.92 m²` total** (excluding shared `33.60 m²` central core per floor).
3. **South Community Hub & Utilities (`Community_Hub_and_Services`):**
   - **`Security_Cabin_20sqm`**: `5.00 × 4.00 m = 20.00 m²` (`+0.30..+3.45 m`) east of Main Gate.
   - **`Electrical_Room_30sqm_and_Common_Storage_50sqm`**: `11.40 × 7.00 m = 79.80 m²` (`+0.30..+4.15 m`) with `3.60 m` rolling shutter, `1.80 m` door, and upper louvres west of Gate.
   - **`Community_Room_and_Childrens_Room`** & **`Multipurpose_Hall_Laundry_Toilets`**: Two `12.65 × 13.00 m` (`164.45 m²` each) glazed community wings on `+0.45 m` stone plinths joined by a `4.00 m` covered `Gateway_Roof` (`+5.40 m`) & `30.0 × 4.05 m` North `Verandah_Pergola`, carrying `8` rooftop `Solar_PV_Array` arrays (`+5.77 m`).

---

## 2. Level Schedule & Complex Area Statement

{md_table(["LEVEL / ELEMENT", "ELEVATION", "GEOMETRY SOURCE", "STATUS"], level_schedule_rows(data))}

{md_table(["ZONE / BUILDING", "AREA", "BASIS OF MEASUREMENT", "STATUS"], area_summary_rows(data))}

---

## 3. Residential Block/Unit & Opening Schedules

{md_table(["UNIT IDs", "BLOCK (FACING)", "FLOOR", "FFL", "ENCLOSED", "BALCONY", "PER UNIT", "FLOOR TOTAL"], block_unit_schedule_rows(data))}

{md_table(["MARK", "ASSEMBLY", "WIDTH (mm)", "HEIGHT (mm)", "COUNT", "LOCATION"], opening_schedule_rows(data))}

---

## 4. Missing Information, Discrepancies & Assumptions Audit (Non-Fabricated)

{md_table(["ID", "AUDIT TOPIC", "RISK", "FINDING IN APARTSFINAL.SKP & CLARIFICATION REQUIRED"], missing_info_rows(data))}

---

## 5. Automated QA & Verification Summary

- **Sheet Fit Check (`11` A1 Sheets `A-001`..`A-011`):** `{len(problems)}` overflow warnings ({problems if problems else 'All views fit inside printable A1 margins'}).
- **DXF R2018 Audit (`{BASENAME}.dxf`):** `{dxf_counts['audit_errors']}` errors, `{dxf_counts['msp']}` model-space entities, `{dxf_counts['layouts']}` paper-space sheets, `{dxf_counts['layers']}` user layers (`CTB = {CTB_NAME}`).
- **ODA R2018 DWG Round-Trip (`{BASENAME}.dwg`):** `{dwg_counts['audit_errors'] if dwg_counts else 'N/A'}` audit errors; DXF vs DWG parity = `{dwg_counts['match'] if dwg_counts else 'skipped'}`.
- **Vector PDF (`{BASENAME}.pdf`):** `{pdf_pages}` A1 sheets rendered cleanly in monochrome via `PyMuPdfBackend`.
"""
    report_path.write_text(md, encoding="utf-8")
    print(f"Wrote report: {report_path}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Artisan Apartments DWG, DXF, PDF & Report.")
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
            "OVERALL SITE / LAYOUT PLAN & ENLARGED COURTYARD",
            drawings=[
                Drawing("site", "OVERALL SITE / LAYOUT PLAN (124.68 x 82.79m COMPOUND)", 500, draw_site_plan, (data,)),
                Drawing("hub_site", "ENLARGED COURTYARD, PLAZA & COMMUNITY HUB PLAN", 250, draw_courtyard_and_hub_plan, (data,)),
            ],
        ),
        Sheet(
            "A-003",
            "OVERALL DIMENSIONED FLOOR PLAN (BLOCKS A-E L1 & COMM. HUB)",
            drawings=[Drawing("ovr_plan", "OVERALL ARCHITECTURAL FLOOR PLAN (BLOCKS L1 +4.65m & HUB +1.95m)", 200, draw_overall_complex_floor_plan, (data,))],
        ),
        Sheet(
            "A-004",
            "DETAILED BLOCK, STILT, 2BHK UNIT & COMMUNITY HUB PLANS",
            drawings=[
                Drawing("blk_up", "TYPICAL BLOCK UPPER FLOOR PLAN (L1-L4 @ +4.65m)", 100, draw_block_upper_plan, (data,)),
                Drawing("unit_50", "ENLARGED TYPICAL 2BHK UNIT PLAN (WING C-102)", 50, draw_unit_detail_plan, (data,)),
                Drawing("blk_st", "TYPICAL BLOCK STILT GROUND PLAN (@ +1.50m)", 100, draw_block_stilt_plan, (data,)),
                Drawing("hub_pl", "COMMUNITY HUB, ELEC/STORAGE & SECURITY PLANS", 150, draw_community_hub_plan, (data,)),
            ],
        ),
        Sheet(
            "A-005",
            "COMPLEX & TYPICAL BLOCK ROOF PLAN (SOLAR PV & PERGOLAS)",
            drawings=[
                Drawing("roof_all", "OVERALL COMPLEX ROOF PLAN (5 BLOCKS + HUB + 38x SOLAR PV)", 250, draw_roof_plan, (data,)),
                Drawing("roof_blk", "ENLARGED BLOCK C ROOF, PARAPET & PERGOLA PLAN", 100, draw_block_roof_plan, (data,)),
            ],
            stack_vertical=True,
        ),
        Sheet(
            "A-006",
            "PRINCIPAL ELEVATIONS - NORTH & SOUTH",
            drawings=[
                Drawing("elev_n", "NORTH ELEVATION (REAR BLOCKS D, C, B & CORES)", 250, draw_elevation, (data, "N")),
                Drawing("elev_s", "SOUTH ELEVATION (MAIN GATE, COMMUNITY HUB & BLOCKS A-E)", 250, draw_elevation, (data, "S")),
            ],
            stack_vertical=True,
        ),
        Sheet(
            "A-007",
            "PRINCIPAL ELEVATIONS - EAST & WEST",
            drawings=[
                Drawing("elev_e", "EAST ELEVATION (BLOCK E, MULTIPURPOSE HALL & PARKING)", 200, draw_elevation, (data, "E")),
                Drawing("elev_w", "WEST ELEVATION (BLOCK A, COMMUNITY ROOM & ELEC. ROOM)", 200, draw_elevation, (data, "W")),
            ],
            stack_vertical=True,
        ),
        Sheet(
            "A-008",
            "LONGITUDINAL SECTIONS - L1-L1 & L2-L2",
            drawings=[
                Drawing("sec_l1", "SECTION L1-L1 (THROUGH NORTH BLOCKS B, C, D @ Y=+20.0m)", 200, draw_section, (data, "S", 20.0, "L1-L1")),
                Drawing("sec_l2", "SECTION L2-L2 (THROUGH COMMUNITY HUB & GATEWAY @ Y=-23.5m)", 200, draw_section, (data, "S", -23.5, "L2-L2")),
            ],
            stack_vertical=True,
        ),
        Sheet(
            "A-009",
            "TRANSVERSE SECTIONS - T1-T1, T2-T2 & BLOCK SECTION 1:100",
            drawings=[
                Drawing("sec_t1", "SECTION T1-T1 (THROUGH BLOCK C UNIT, PLAZA & HALL @ X=+6.0m)", 250, draw_section, (data, "E", 6.0, "T1-T1")),
                Drawing("sec_t2", "SECTION T2-T2 (THROUGH BLOCK B CORE & PLAY AREA @ X=-27.0m)", 250, draw_section, (data, "E", -27.0, "T2-T2")),
                Drawing("sec_blk", "ENLARGED BLOCK C TRANSVERSE SECTION (G(S)+4 @ X=+6.0m)", 100, draw_section,
                        (data, "E", 6.0, "BLOCK-C-100", (14000.0, 26000.0))),
            ],
            stack_vertical=True,
        ),
        Sheet(
            "A-010",
            "ARCHITECTURAL CONSTRUCTION DETAILS (1:15 & 1:25)",
            drawings=[
                Drawing("d1", "D1 - STILT COLUMN, EDGE BEAM & ENTRANCE CANOPY", 15, draw_detail_stilt_canopy, (data,)),
                Drawing("d2", "D2 - TYP. SLAB, SLIDING DOOR, BALCONY & MS RAILING", 15, draw_detail_balcony_door, (data,)),
                Drawing("d3", "D3 - 230mm WALL, WINDOW FRAME & SURROUND JUNCTION", 15, draw_detail_window_wall, (data,)),
                Drawing("d4", "D4 - ROOF SLAB, PARAPET, PERGOLA & SOLAR PV MOUNT", 15, draw_detail_roof_pergola_pv, (data,)),
                Drawing("d5", "D5 - COMMUNITY HUB PLINTH, STEPS, GLAZING & PERGOLA", 25, draw_detail_hub_verandah, (data,)),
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
    print(f"Finished complete Artisan Apartments build in {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
