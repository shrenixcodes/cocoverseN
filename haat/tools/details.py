"""Enlarged 1:10 / 1:20 architectural construction details and data-driven schedule builders."""

from __future__ import annotations

from drafting import MM, Pen, rect_poly


def draw_detail_frontage_pier(pen: Pen, data: dict) -> None:
    """D1 (1:10): Typical Column-to-Pier & Boardwalk-to-Shop Deck Junction (rel FGL +/-0.000)."""
    # All coordinates in relative detail mm around inner pier centerline X=0, FGL Z=0
    # 1. Ground + Indicative Footing (NOT IN SKP)
    pen.line((-800, 0), (1100, 0), "A-SITE")
    pen.hatch(rect_poly(-800, -350, 1100, 0), "A-HATCH", "ANSI31", scale=45.0)
    pen.rect(-225, -450, 225, 0, "A-HIDDEN")
    pen.line((-225, 0), (225, 0), "A-HIDDEN")
    pen.text("INDICATIVE PAD FOOTING (NOT IN SKP)", (0, -520), 1.6, "A-SECTION", "TOP_CENTER")

    # 2. Structural Pier (140x140 x 500mm) + Deck Slab (140mm thk @ +500..+640mm) + Tall Column (+640..+)
    pen.rect(-70, 0, 70, 500, "A-COLUMN")
    pen.hatch(rect_poly(-70, 0, 70, 500), "A-HATCH", "ANSI37", scale=35.0)

    # Left Shop Deck (X: -700..-70), Right Walkways Deck (X: +70..+1000)
    pen.rect(-700, 500, 70, 640, "A-FLOOR")
    pen.hatch(rect_poly(-700, 500, 70, 640), "A-HATCH", "ANSI31", scale=40.0)
    pen.rect(70, 500, 1000, 640, "A-FLOOR")
    pen.hatch(rect_poly(70, 500, 1000, 640), "A-HATCH", "ANSI31", scale=40.0)

    # Tall Inner Column (140x140mm rising from +640 up to cut breakline +1250)
    pen.rect(-70, 640, 70, 1250, "A-COLUMN")
    pen.hatch(rect_poly(-70, 640, 70, 1250), "A-HATCH", "SOLID", color=8)
    pen.pline([(-110, 1250), (-20, 1250), (0, 1285), (20, 1215), (40, 1250), (110, 1250)], "A-TEXT")

    pen.circle((0, 640), 40, "A-DETAIL")
    pen.leader([(40, 640), (260, 790)], "COLUMN SHOE / BOLT PLATE MISSING", "MIDDLE_LEFT", 1.45)
    pen.leader([(-420, 570), (-150, 960)], "SHOP DECK 140mm (COMP#4) - NO JOISTS", "MIDDLE_RIGHT", 1.45)
    pen.leader([(450, 570), (220, 1060)], "BOARDWALK DECK +0.640m (140mm)", "MIDDLE_LEFT", 1.45)
    pen.leader([(-70, 260), (-230, 260)], "140x140 PIER (COMP#3)", "MIDDLE_RIGHT", 1.45)

    pen.dim((-70, 0), (-70, 500), (-740, 0), 90.0)
    pen.dim((-70, 500), (-70, 640), (-740, 500), 90.0)
    pen.dim((-70, 0), (70, 0), (-70, 1140))
    pen.level_tag(880, 0, "FGL +/-0.000", "right", dy_paper_mm=-2.0)
    pen.level_tag(880, 500, "SOFFIT +0.500", "right", dy_paper_mm=-0.5)
    pen.level_tag(880, 640, "FFL +0.640", "right", dy_paper_mm=+3.0)


def draw_detail_jali_partition(pen: Pen, data: dict) -> None:
    """D2 (1:10): Typical Inter-Shop Gable Partition, 100mm Air Gap, Dual Jali Screens & Translucent Panels."""
    # Y (horizontal) = gap center at X_u = 0 (-50..+50mm open gap between S-01 North @ -120 and S-02 South @ +120)
    # Z (vertical) from +500..+2050mm
    for sgn, sid_lbl in ((-1, "SOUTH SHOP BAY (e.g. S-01)"), (+1, "NORTH SHOP BAY (e.g. S-02 / S-12)")):
        deck_x0 = -850 if sgn == -1 else 50
        deck_x1 = -50 if sgn == -1 else 850
        pen.rect(deck_x0, 500, deck_x1, 640, "A-FLOOR")
        pen.hatch(rect_poly(deck_x0, 500, deck_x1, 640), "A-HATCH", "ANSI31", scale=40.0)

        # Jali screen (centerline @ sgn*120, thk 20mm -> +/-10mm, height +640..+1640)
        jx = sgn * 120.0
        pen.rect(jx - 10, 640, jx + 10, 1640, "A-WALL-PARTITION")
        pen.hatch(rect_poly(jx - 10, 640, jx + 10, 1640), "A-HATCH", "ANSI37", scale=35.0)

        # Horizontal timber rail (100x100 @ +1640..+1740mm, Component#7)
        pen.rect(jx - 50, 1640, jx + 50, 1740, "A-COLUMN")
        pen.hatch(rect_poly(jx - 50, 1640, jx + 50, 1740), "A-HATCH", "SOLID", color=8)

        # 0-mm Translucent panel on outer/inner face: full height +640..+2050 vs S-12/S-16 upper +1740..+2050
        pen.line((jx, 1740), (jx, 2050), "A-WINDOW")
        if sgn == -1:
            pen.line((jx - 14, 640), (jx - 14, 1740), "A-WINDOW")
            pen.text("STD: PANEL +0.64..+6.55m", (jx - 40, 1180), 1.45, "A-TEXT", "MIDDLE_RIGHT")
        else:
            pen.line((jx + 14, 640), (jx + 14, 1740), "A-HIDDEN")
            pen.text("STD: PANEL FULL | S-12/16: OPEN BEHIND JALI", (jx + 60, 1180), 1.4, "A-SECTION", "MIDDLE_LEFT")

        pen.text(sid_lbl, ((deck_x0 + deck_x1) * 0.5, 420), 1.45, "A-TEXT", "TOP_CENTER")

    pen.leader([(0, 950), (0, 2080)], "100mm OPEN GAP BETWEEN SHOPS", "MIDDLE_LEFT", 1.45)
    pen.leader([(-120, 1690), (-260, 1910)], "100x100 RAIL (COMP#7)", "MIDDLE_RIGHT", 1.45)
    pen.dim((-50, 500), (50, 500), (-50, 310))
    pen.dim((-120, 640), (120, 640), (-120, 180))
    pen.dim((-120, 640), (-120, 1640), (-920, 640), 90.0)
    pen.dim((-120, 1640), (-120, 1740), (-920, 1640), 90.0)


def draw_detail_staircase(pen: Pen, data: dict) -> None:
    """D3 (1:20): Typical 5-Step Entry Staircase & Timber Stringer Assembly (FGL +/-0.000 -> +0.640m)."""
    # Y from -1800 to +700, Z from -300 to +900 (treads at -1500..-1200 @ Z=0..40 up to -300..0 @ Z=600..640)
    pen.line((-1900, 0), (800, 0), "A-SITE")
    pen.hatch(rect_poly(-1900, -220, 800, 0), "A-HATCH", "ANSI31", scale=60.0)

    # Walkway deck & end pier
    pen.rect(0, 500, 700, 640, "A-FLOOR")
    pen.hatch(rect_poly(0, 500, 700, 640), "A-HATCH", "ANSI31", scale=55.0)
    pen.rect(0, 0, 140, 500, "A-COLUMN")
    pen.hatch(rect_poly(0, 0, 140, 500), "A-HATCH", "ANSI37", scale=50.0)

    # 5 timber treads (300mm going x 150mm vertical step, 40mm plank thk)
    for k in range(5):
        x0 = -1500 + k * 300
        z_top = 40 + k * 150
        pen.rect(x0, z_top - 40, x0 + 300, z_top, "A-STAIR")
        pen.hatch(rect_poly(x0, z_top - 40, x0 + 300, z_top), "A-HATCH", "SOLID", color=5)

    # Inclined timber stringer profile beneath treads (Component#2)
    pen.pline([(-1500, 0), (-1200, 0), (0, 600), (0, 480), (-1320, -40), (-1500, -40)], "A-STAIR", close=True)

    pen.leader([(-900, 340), (-1350, 760)], "5x TIMBER TREADS: 300mm GOING x 150mm RISE x 40mm THK", "MIDDLE_RIGHT", 1.55)
    pen.leader([(-750, 140), (-400, -260)], "TIMBER STRINGER (COMPONENT#2) | NO HANDRAIL IN SKP", "MIDDLE_LEFT", 1.55)

    pen.dim((-1500, 0), (0, 0), (-1500, -450))
    pen.dim((-1500, 40), (-1200, 40), (-1500, 850))
    pen.dim((0, 0), (0, 640), (860, 0), 90.0)
    pen.level_tag(760, 0, "FGL +/-0.000", "right")
    pen.level_tag(760, 640, "FFL +0.640", "right")


def draw_detail_roof_eave_canopy(pen: Pen, data: dict) -> None:
    """D4 (1:10): Central Spine Tall Column (+6.769m), Ridge Fascia, Pitched Roof (37.8 deg) & Flat Canopy."""
    pen.rect(-70, 6020, 70, 6769, "A-COLUMN")
    pen.hatch(rect_poly(-70, 6020, 70, 6769), "A-HATCH", "SOLID", color=8)
    pen.pline([(-105, 6020), (-20, 6020), (0, 6055), (20, 5985), (40, 6020), (105, 6020)], "A-TEXT")

    slope = 0.7758
    pen.pline([(-780, 6661 - 780 * slope), (-70, 6661), (-70, 6521), (-780, 6521 - 780 * slope)], "A-COLUMN", close=True)
    pen.line((-780, 6841 - 780 * slope), (-6, 6841), "A-ROOF")
    pen.rect(-80, 6770, 80, 6909, "A-ROOF")
    pen.hatch(rect_poly(-80, 6770, 80, 6909), "A-HATCH", "ANSI31", scale=35.0)

    pen.rect(70, 6635, 820, 6775, "A-COLUMN")
    pen.hatch(rect_poly(70, 6635, 820, 6775), "A-HATCH", "ANSI31", scale=45.0)
    pen.rect(360, 6775, 430, 6855, "A-ROOF")
    pen.line((120, 6747), (820, 6747), "A-ROOF")
    pen.rect(120, 6775, 160, 6875, "A-ROOF")

    pen.leader([(-450, 6490), (-580, 6980)], "0mm ROOF SHEET 37.8 deg (NO SPEC)", "MIDDLE_RIGHT", 1.45)
    pen.leader([(450, 6747), (450, 7040)], "FLAT CANOPY +6.747m (0% FALL)", "MIDDLE_LEFT", 1.45)
    pen.leader([(-70, 6160), (-250, 6020)], "140x140 POST +6.769m", "MIDDLE_RIGHT", 1.45)

    pen.level_tag(860, 6635, "TIE BEAM SOFFIT +6.635", "right", dy_paper_mm=-5.5)
    pen.level_tag(860, 6769, "COLUMN TOP +6.769", "right", dy_paper_mm=-0.5)
    pen.level_tag(860, 6909, "RIDGE PEAK +6.909", "right", dy_paper_mm=+4.5)


def draw_detail_rear_wall_junction(pen: Pen, data: dict) -> None:
    """D5 (1:10): Rear Outer Eave Wall (+4.181m), 100x100mm Rails, 750mm Eave Overhang & Base Pier."""
    pen.rect(-70, 3450, 70, 4181, "A-COLUMN")
    pen.hatch(rect_poly(-70, 3450, 70, 4181), "A-HATCH", "SOLID", color=8)
    pen.pline([(-105, 3450), (-20, 3450), (0, 3485), (20, 3415), (40, 3450), (105, 3450)], "A-TEXT")

    pen.rect(-70, 3838, 30, 3938, "A-COLUMN")
    pen.line((0, 3450), (0, 4127), "A-WINDOW")

    slope = 0.7758
    pen.pline([(-750, 3542), (380, 3542 + 1130 * slope), (380, 3402 + 1130 * slope), (-750, 3402)], "A-ROOF", close=True)
    pen.rect(-755, 3542, -725, 3665, "A-ROOF")
    pen.rect(105, 4242, 211, 4346, "A-COLUMN")
    pen.line((-655, 3661), (380, 3661 + 1035 * slope), "A-ROOF")

    pen.leader([(158, 4294), (380, 4480)], "ROOF PURLIN 106x104mm (COMP#13)", "MIDDLE_LEFT", 1.45)
    pen.leader([(-730, 3542), (-860, 3880)], "750mm EAVES OVERHANG (NO GUTTER)", "MIDDLE_RIGHT", 1.45)
    pen.leader([(-70, 3888), (-240, 3720)], "100x100 RAIL (COMP#12)", "MIDDLE_RIGHT", 1.45)
    pen.dim((-750, 3542), (0, 3542), (-750, 3260))
    pen.level_tag(430, 3542, "LOW EAVES TIP +3.542", "right", dy_paper_mm=-2.0)
    pen.level_tag(430, 4181, "EAVE COLUMN TOP +4.181", "right", dy_paper_mm=+2.0)


# ---------- Data-driven Schedules (A-001, A-011 & Report) ----------

def level_schedule_rows(data: dict) -> list[list[str]]:
    return [
        ["FGL / COURTYARD GROUND & PIER BASE", "+/-0.000 m", "-0.500 m", "Pier bases Component#3 & stair bases", "VERIFIED (B-Rep)"],
        ["BOARDWALK & SHOP DECK SOFFIT", "+0.500 m", "0.000 m", "140mm deck underside (+500mm piers)", "VERIFIED (B-Rep)"],
        ["BOARDWALK, BRIDGE & 16 SHOPS FFL", "+0.640 m", "+0.140 m", "All walking surfaces +16 shop floors", "VERIFIED (B-Rep)"],
        ["JALI SCREEN TOP & LOWER RAIL BASE", "+1.640 m", "+1.140 m", "64 shop jalis + 4 stray north jalis", "VERIFIED (B-Rep)"],
        ["REAR RAIL / LOWER RAIL TOP", "+1.740 m", "+1.240 m", "S-12 & S-16 North translucent panel base", "VERIFIED (B-Rep)"],
        ["LOWEST ROOF BARGEBOARD / EAVES TIP", "+3.542 m", "+3.042 m", "Outer shop eaves overhang (+750mm)", "VERIFIED (B-Rep)"],
        ["REAR UPPER HORIZ. RAIL (100x100mm)", "+3.938 m", "+3.438 m", "Top of upper rear wall framing rail", "VERIFIED (B-Rep)"],
        ["BACK TRANSLUCENT WALL PANEL TOP", "+4.127 m", "+3.627 m", "Outer rear wall glazing line (0mm thk)", "VERIFIED (B-Rep)"],
        ["OUTER EAVES COLUMN TOP (COMP#5)", "+4.181 m", "+3.681 m", "32x outer 140x140x3541mm columns", "VERIFIED (B-Rep)"],
        ["ROOF PURLIN RANGE (COMP#13)", "+4.242 / +6.855", "+3.742 / +6.355", "Longitudinal purlins under pitched/flat roofs", "VERIFIED (B-Rep)"],
        ["GABLE TRANSLUCENT WALL PEAK", "+6.547 m", "+6.047 m", "Gable triangle upper glazing tip", "VERIFIED (B-Rep)"],
        ["FLAT WALKWAY CANOPY SHEET (COMP#14)", "+6.747 m", "+6.247 m", "8 flat arcade roof panels over boardwalks", "VERIFIED (B-Rep)"],
        ["INNER BOARDWALK COLUMN TOP (COMP#6)", "+6.769 m", "+6.269 m", "32x inner 140x140x6129mm tall posts", "VERIFIED (B-Rep)"],
        ["ROOF RIDGE PEAK / HIGHEST STRUCT.", "+6.909 m", "+6.409 m", "Timber ridge fascia apex along spines", "VERIFIED (B-Rep)"],
        ["MAPLE TREE CANOPY APEX", "+12.118 m", "+11.618 m", "Maple_tree.usdz#1 West Courtyard backdrop", "VERIFIED (Proxy)"],
        ["SUB-GRADE PIER PAD FOOTINGS", "-0.450 m (EST)", "-0.950 m (EST)", "Structural footing depth omitted from SKP", "ASSUMED / MISSING"],
    ]


def shop_area_rows(data: dict) -> list[list[str]]:
    rows = []
    for s in data["shops"]:
        sid = s["shop_id"]
        cl = s["cluster"]
        wing = "West" if int(sid.split("-")[1]) % 4 in (1, 2) else "East"
        jcfg = "OPEN lower +0.64..+1.74m behind N. Jali" if s["north_wall_open_backing"] else "Full translucent panel behind N/S Jalis"
        rows.append([
            sid,
            f"{cl} Cluster ({wing})",
            "3.50 x 4.00 m",
            f"{s['area_m2']:.2f} m2",
            "3.22 x 3.72 m",
            "11.98 m2",
            "+0.640 m",
            "3.72m Open (No Door)",
            jcfg,
        ])
    return rows


def complex_area_summary_rows(data: dict) -> list[list[str]]:
    return [
        ["16 Shop Units (S-01..S-16) Gross Deck Footprint", "224.00 m2", "16 x 14.00 m2 (3.500 x 4.000m Component#4)", "VERIFIED (B-Rep)"],
        ["16 Shop Units Clear Internal Floor Area", "191.68 m2", "16 x 11.98 m2 (3.220 x 3.720m between 140 posts)", "VERIFIED (B-Rep)"],
        ["West & East Spine Boardwalks (FFL +0.640m)", "402.02 m2", "2 x (4.563m x 44.052m = 201.01 m2)", "VERIFIED (B-Rep)"],
        ["Central Cross-Bridge Connector (FFL +0.640m)", "67.00 m2", "14.684m span x 4.563m width", "VERIFIED (B-Rep)"],
        ["6x Timber Entry Stair Flights (Projected Plan)", "29.26 m2", "4x Spine (3.42x1.50m) + 2x Bridge (2.91x1.50m)", "VERIFIED (B-Rep)"],
        ["TOTAL BUILT ELEVATED DECK AREA (ALL LEVELS)", "722.28 m2", "Shops Gross + Boardwalks + Bridge + Stairs", "VERIFIED (B-Rep)"],
        ["TOTAL PROJECTED ROOF PLAN AREA (4 CLUSTERS)", "~465.2 m2", "4x (13.06 x 8.90m) Triple Pitched/Flat Pavilions", "VERIFIED (B-Rep)"],
        ["Open Courtyard Ground Pockets (South & North)", "~303.4 m2", "South 7.68x18.75m + North 7.68x20.74m (excl. bridge)", "MEASURED ENVELOPE"],
        ["Indicative Model Envelope (excl. Tree & Strays)", "~1,520 m2", "32.31m E-W roof x 47.05m N-S stair-to-stair", "NO SITE BOUNDARY IN SKP"],
    ]


def missing_info_rows(data: dict) -> list[list[str]]:
    return [
        ["M-01", "Zero-Thickness Cladding & Roofing", "Critical", "Wall panels & Component#14/#15 roof sheets have 0mm modeled thickness ([Translucent Glass Gray]). Material grade, gauge, & fixings unverified."],
        ["M-02", "No Shop Doors, Shutters or Lockup Security", "Critical", "All 16 shops have 3.72m open boardwalk frontages; no doors, collapsible shutters, security grilles, or signage modeled."],
        ["M-03", "No Foundations or Sub-Grade Works", "Critical", "89 piers stop flush at -0.500m SKP (FGL +/-0.000). Soil bearing, concrete footings, damp-proofing, & base shoes missing."],
        ["M-04", "4 Stray Disconnected Jali Screens (Y=+49.39m)", "Anomaly", "Four Jali.usdz#3 panels sit floating 3.84m north of West walkway stairs in open space. Confirm intended relocation or deletion."],
        ["M-05", "No Roof Drainage, Gutters or Flat Canopy Fall", "High", "Flat boardwalk canopies (+6.747m) are dead level (0 deg fall); 37.8 deg outer eaves (+3.54m) lack gutters & downpipes."],
        ["M-06", "No Guardrails, Balustrades or Accessibility", "High", "Elevated walkways (+0.640m) & 6 stair flights have no handrails/ramps; inter-shop 100mm gaps need flashing/trim."],
        ["M-07", "No Structural Joist Grid or Timber Species", "High", "Walkway & shop decks modeled as monolithic 140mm solids without sub-joists, bearers, bolt sizes, or timber grades."],
        ["M-08", "Unverified Site Boundaries, Levels & MEP", "Medium", "No property lines, setbacks, stormwater drains, exterior paving, electrical lighting/power, water supply, or toilets modeled."],
        ["M-09", "Bench Elevation & Open-Jali Shop Variant", "Minor", "Courtyard benches sit slightly off FGL; Shops S-12 & S-16 omit lower North translucent panel (+0.64..+1.74m) behind Jalis."],
    ]
