"""Enlarged 1:10 / 1:20 construction details and data-driven schedules for APARTSFINAL.skp."""

from __future__ import annotations

from drafting import Pen, rect_poly


def draw_detail_stilt_canopy(pen: Pen, data: dict) -> None:
    """D1 (1:10): Stilt Ground Plinth (+0.15m), Column (450x300), Edge Beam (300x450) & Entrance Canopy."""
    pen.line((-600, 0), (1150, 0), "A-SITE")
    pen.hatch(rect_poly(-600, -220, 1150, 0), "A-HATCH", "ANSI31", scale=50.0)
    pen.rect(-260, -320, 260, 0, "A-HIDDEN")
    pen.text("INDICATIVE FOOTING (NOT IN SKP)", (0, -380), 1.45, "A-SECTION", "TOP_CENTER")

    pen.rect(-480, 0, 280, 150, "A-FLOOR")
    pen.hatch(rect_poly(-480, 0, 280, 150), "A-HATCH", "ANSI31", scale=40.0)
    pen.rect(-150, 150, 150, 580, "A-COLUMN")
    pen.hatch(rect_poly(-150, 150, 150, 580), "A-HATCH", "SOLID", color=8)
    pen.pline([(-190, 580), (-30, 580), (0, 615), (30, 545), (60, 580), (190, 580)], "A-TEXT")

    dz = -1900
    pen.pline([(-190, 740), (-30, 740), (0, 775), (30, 705), (60, 740), (190, 740)], "A-TEXT")
    pen.rect(-150, 740, 150, 2800 + dz, "A-COLUMN")
    pen.hatch(rect_poly(-150, 740, 150, 2800 + dz), "A-HATCH", "SOLID", color=8)

    pen.rect(-150, 2800 + dz, 150, 3250 + dz, "A-COLUMN")
    pen.hatch(rect_poly(-150, 2800 + dz, 150, 3250 + dz), "A-HATCH", "ANSI37", scale=35.0)
    pen.rect(-520, 3250 + dz, 150, 3450 + dz, "A-FLOOR")
    pen.hatch(rect_poly(-520, 3250 + dz, 150, 3450 + dz), "A-HATCH", "ANSI31", scale=40.0)

    pen.rect(150, 3150 + dz, 980, 3450 + dz, "A-FLOOR")
    pen.hatch(rect_poly(150, 3150 + dz, 980, 3450 + dz), "A-HATCH", "ANSI31", scale=40.0)
    pen.rect(400, 3450 + dz, 940, 3920 + dz, "A-WALL")

    pen.leader([(550, 3300 + dz), (550, 2900 + dz)], "CANOPY +3.15..+3.45m", "MIDDLE_LEFT", 1.4)
    pen.leader([(680, 3800 + dz), (680, 4120 + dz)], "CANOPY PLANTER +4.00m", "MIDDLE_LEFT", 1.4)
    pen.leader([(-150, 3025 + dz), (-280, 2900 + dz)], "BEAM 300x450", "MIDDLE_RIGHT", 1.4)
    pen.leader([(-150, 360), (-260, 360)], "COLUMN 450x300", "MIDDLE_RIGHT", 1.4)

    pen.level_tag(1040, 0, "FGL +/-0.000", "right", dy_paper_mm=-2.0)
    pen.level_tag(1040, 150, "STILT FFL +0.150", "right", dy_paper_mm=+2.0)
    pen.level_tag(1040, 2800 + dz, "BEAM SOF +2.800", "right", dy_paper_mm=-1.5)
    pen.level_tag(1040, 3450 + dz, "L1 FFL +3.450", "right", dy_paper_mm=+2.0)


def draw_detail_balcony_door(pen: Pen, data: dict) -> None:
    """D2 (1:10): Typical 200mm Floor Slab (L2 +6.60m), Sliding Door (3200x2400), Balcony & Railing."""
    # Y: Living interior (-600..0), Living_Front_Wall (0..230), Balcony (230..1830)
    pen.rect(-450, -200, 230, 0, "A-FLOOR")
    pen.hatch(rect_poly(-450, -200, 230, 0), "A-HATCH", "ANSI31", scale=40.0)
    pen.rect(230, -200, 1830, 0, "A-FLOOR")
    pen.hatch(rect_poly(230, -200, 1830, 0), "A-HATCH", "ANSI31", scale=40.0)

    pen.rect(0, 0, 230, 50, "A-WALL")
    pen.rect(60, 50, 170, 780, "A-DOOR")
    pen.pline([(-30, 780), (60, 780), (95, 815), (135, 745), (170, 780), (260, 780)], "A-TEXT")
    pen.rect(60, 960, 170, 1260, "A-DOOR")
    pen.rect(0, 1260, 230, 1550, "A-WALL")
    pen.hatch(rect_poly(0, 1260, 230, 1550), "A-HATCH", "SOLID", color=8)

    pen.rect(1380, 0, 1810, 450, "A-WALL")
    pen.hatch(rect_poly(1380, 0, 1810, 450), "A-HATCH", "ANSI37", scale=35.0)
    pen.rect(1770, 80, 1830, 1100, "A-DETAIL")
    pen.circle((1800, 1100), 28, "A-DETAIL")

    pen.leader([(115, 550), (360, 620)], "SLIDING DOOR 3200x2400", "MIDDLE_LEFT", 1.4)
    pen.leader([(1800, 1100), (1480, 1340)], "MS RAILING (H=1.02m)", "MIDDLE_RIGHT", 1.4)
    pen.leader([(1600, 320), (1600, -400)], "PLANTER (430x450)", "MIDDLE_LEFT", 1.4)

    pen.dim((230, -200), (1830, -200), (230, -340))
    pen.dim((1830, 0), (1830, 1100), (2000, 0), 90.0)
    pen.level_tag(1890, -200, "SOFFIT -0.200", "right", dy_paper_mm=-2.0)
    pen.level_tag(1890, 0, "FFL +/-0.000", "right", dy_paper_mm=+2.0)


def draw_detail_window_wall(pen: Pen, data: dict) -> None:
    """D3 (1:10): External 230mm Wall, W_1400x1500 Window Frame, Stone Surround & Thermal/Flush Flag."""
    # Exterior Wall (0..230mm thick) with window opening +900..+2400 (compressed Z -> break mid-glazing!)
    pen.rect(0, 0, 230, 900, "A-WALL")
    pen.hatch(rect_poly(0, 0, 230, 900), "A-HATCH", "SOLID", color=8)
    pen.rect(100, 900, 200, 1200, "A-WINDOW")  # Window bottom frame + glass
    pen.line((150, 960), (150, 1200), "A-WINDOW")
    pen.pline([(-40, 1200), (70, 1200), (110, 1235), (150, 1165), (190, 1200), (280, 1200)], "A-TEXT")
    pen.rect(100, 1380, 200, 1680, "A-WINDOW")  # Top frame + glass
    pen.line((150, 1380), (150, 1620), "A-WINDOW")
    pen.rect(0, 1680, 230, 2050, "A-WALL")
    pen.hatch(rect_poly(0, 1680, 230, 2050), "A-HATCH", "SOLID", color=8)

    # Architectural Window Surround projecting outside to X = -140 (X: -140..0)
    pen.rect(-140, 800, 0, 900, "A-WINDOW")
    pen.rect(-140, 1680, 0, 1780, "A-WINDOW")
    pen.line((-140, 900), (-140, 1680), "A-WINDOW")

    pen.leader([(-70, 850), (-320, 620)], "140x100 SURROUND (NO DRIP GROOVE)", "MIDDLE_RIGHT", 1.45)
    pen.leader([(200, 1080), (420, 1100)], "100x60 FRAME + GLAZING (NO SPEC)", "MIDDLE_LEFT", 1.45)
    pen.leader([(230, 450), (420, 450)], "230mm EXT. WALL (SPEC MISSING)", "MIDDLE_LEFT", 1.45)

    pen.dim((0, 0), (230, 0), (0, -240))
    pen.level_tag(420, 900, "WINDOW SILL +0.900", "right", dy_paper_mm=-1.0)
    pen.level_tag(420, 1680, "WINDOW LINTEL +2.400", "right", dy_paper_mm=+1.0)


def draw_detail_roof_pergola_pv(pen: Pen, data: dict) -> None:
    """D4 (1:10): Roof Slab (+16.05m), Parapet (+17.05m), Pergola Frame (+18.75m) & Solar PV Array."""
    # Datum at Main Roof Slab Top = 16050 -> normalize relative Z = z_abs - 15600 so slab bottom=+250, top=+450, parapet=+1450
    dz = -15600
    # Roof Slab (+15850..+16050) + Parapet (+16050..+17050, X=0..200)
    pen.rect(-1200, 15850 + dz, 200, 16050 + dz, "A-FLOOR")
    pen.hatch(rect_poly(-1200, 15850 + dz, 200, 16050 + dz), "A-HATCH", "ANSI31", scale=40.0)
    pen.rect(0, 16050 + dz, 200, 17050 + dz, "A-WALL")
    pen.hatch(rect_poly(0, 16050 + dz, 200, 17050 + dz), "A-HATCH", "SOLID", color=8)

    # Pergola Frame Post (-100..200 @ front? X=0..250 -> +16050..+18350 shown via compact vertical break!)
    # Compress 17050..18350 slightly by 500mm -> z_draw(z > 17150) = z - 600
    pen.rect(-60, 16050 + dz, 190, 17200 + dz, "A-COLUMN")
    pen.pline([(-100, 17200 + dz), (20, 17200 + dz), (55, 17235 + dz), (95, 17165 + dz), (130, 17200 + dz), (230, 17200 + dz)], "A-TEXT")
    pen.pline([(-100, 17400 + dz), (20, 17400 + dz), (55, 17435 + dz), (95, 17365 + dz), (130, 17400 + dz), (230, 17400 + dz)], "A-TEXT")
    pen.rect(-60, 17400 + dz, 190, 18350 - 600 + dz, "A-COLUMN")
    pen.rect(-100, 18350 - 600 + dz, 200, 18750 - 600 + dz, "A-COLUMN")  # Top beam 300x400
    pen.rect(-1100, 18450 - 600 + dz, -100, 18650 - 600 + dz, "A-ROOF")  # Pergola slats

    # Solar PV Array + Supports on slab left (-1150..-350)
    pen.rect(-450, 16050 + dz, -350, 16380 + dz, "A-COLUMN")
    pen.rect(-1100, 16050 + dz, -1000, 16770 + dz, "A-COLUMN")
    pen.pline([(-1150, 16820 + dz), (-300, 16400 + dz), (-300, 16330 + dz), (-1150, 16750 + dz)], "A-ROOF", close=True)

    pen.leader([(-750, 16620 + dz), (-850, 17150 + dz)], "SOLAR PV ARRAY +16.35..+16.87m", "MIDDLE_RIGHT", 1.45)
    pen.leader([(-650, 18550 - 600 + dz), (-950, 18200 - 600 + dz)], "PERGOLA SLATS +18.45..+18.65m", "MIDDLE_RIGHT", 1.45)
    pen.leader([(0, 16050 + dz), (-450, 15550 + dz)], "FLAT ROOF - WATERPROOFING & SCUPPERS MISSING", "MIDDLE_RIGHT", 1.45)

    pen.level_tag(250, 16050 + dz, "MAIN ROOF +16.050", "right", dy_paper_mm=-1.5)
    pen.level_tag(250, 17050 + dz, "PARAPET +17.050", "right", dy_paper_mm=+1.5)
    pen.level_tag(250, 18750 - 600 + dz, "PERGOLA TOP +18.750", "right", dy_paper_mm=+2.0)


def draw_detail_hub_verandah(pen: Pen, data: dict) -> None:
    """D5 (1:20): Community Hub Verandah, Stone Plinth (+0.45m), Glazing Curtain Wall & Pergola."""
    # Y: Exterior right (+2000..-4200 inside building? Let Y: Building interior -1500..0, Front Wall 0..230, Verandah 230..4050)
    pen.line((-1600, 0), (5000, 0), "A-SITE")
    pen.hatch(rect_poly(-1600, -250, 5000, 0), "A-HATCH", "ANSI31", scale=80.0)

    # Stone Plinth (0..450mm @ -1400..+4200) + 2 Entry Steps (+4200..+5000)
    pen.rect(-1400, 0, 4200, 450, "A-FLOOR")
    pen.hatch(rect_poly(-1400, 0, 4200, 450), "A-HATCH", "ANSI31", scale=70.0)
    pen.rect(4200, 0, 4600, 300, "A-STAIR")
    pen.rect(4600, 0, 5000, 150, "A-STAIR")

    # Curtain Glazing Wall (X=0..230) -> Plinth +450 to Sill +500 wall, Curtain +500..+4300, Lintel Wall +4300..+5400
    pen.rect(0, 450, 230, 500, "A-WALL")
    pen.rect(80, 500, 180, 4300, "A-WINDOW")
    pen.rect(0, 4300, 230, 5400, "A-WALL")
    pen.hatch(rect_poly(0, 4300, 230, 5400), "A-HATCH", "SOLID", color=8)

    # Hub Roof Slab (-1400..0, +4800..+5000) + Solar PV array above (+5250..+5770)
    pen.rect(-1400, 4800, 0, 5000, "A-FLOOR")
    pen.pline([(-1300, 5250), (-300, 5770), (-300, 5670), (-1300, 5150)], "A-ROOF", close=True)

    # Verandah Pergola Post (3750..4000, +450..+4600) + Front Beam (+4600..+5000) + Slats (230..3750, +4700..+4900)
    pen.rect(3750, 450, 4000, 4600, "A-COLUMN")
    pen.hatch(rect_poly(3750, 450, 4000, 4600), "A-HATCH", "SOLID", color=8)
    pen.rect(3700, 4600, 4050, 5000, "A-COLUMN")
    pen.rect(230, 4700, 3750, 4900, "A-ROOF")

    pen.leader([(2000, 4800), (2000, 5450)], "VERANDAH PERGOLA SLATS +4.70..+4.90m", "MIDDLE_LEFT", 1.5)
    pen.leader([(130, 2400), (1400, 2400)], "CURTAIN GLAZING +0.50..+4.30m (NO MULLION SPEC)", "MIDDLE_LEFT", 1.5)
    pen.leader([(4400, 300), (4400, 1100)], "2 STEPS @ 150x400mm (NO HANDRAIL / RAMP)", "MIDDLE_LEFT", 1.5)

    pen.dim((0, 0), (4050, 0), (0, -450))
    pen.level_tag(4200, 0, "FGL +/-0.000", "right", dy_paper_mm=-1.5)
    pen.level_tag(4200, 450, "HUB PLINTH +0.450", "right", dy_paper_mm=+2.5)
    pen.level_tag(4200, 5000, "HUB ROOF +5.000", "right", dy_paper_mm=0.0)


# ---------- Data-driven Schedules (A-001, A-011 & Report) ----------

def level_schedule_rows(data: dict) -> list[list[str]]:
    return [
        ["NGL / COURTYARD GROUND DATUM", "+/-0.000 m", "Base datum for entire APARTSFINAL.skp compound", "VERIFIED (B-Rep)"],
        ["ROADS & INTERNAL PERIMETER DRIVES", "+0.040 m", "Public Road, Entry Road, Parking & Perimeter Drives", "VERIFIED (B-Rep)"],
        ["COURTYARD WALKS & FORECOURTS", "+0.060 m", "Pedestrian Spine Walks (NS/EW) & Block Forecourts", "VERIFIED (B-Rep)"],
        ["CENTRAL PLAZA PAVING / FOOTPATHS", "+0.100 / +0.140", "18x18m Plaza Paving (+0.10m) & Street Footpaths (+0.14m)", "VERIFIED (B-Rep)"],
        ["APARTMENT BLOCKS STILT FFL", "+0.150 m", "Stilt_Plinth top across Blocks A-E (covered parking)", "VERIFIED (B-Rep)"],
        ["SECURITY & ELEC/STORAGE PLINTH FFL", "+0.300 m", "Security Cabin & Electrical/Storage ground slabs", "VERIFIED (B-Rep)"],
        ["COMMUNITY HUB STONE PLINTH FFL", "+0.450 m", "Community Room, Multipurpose Hall & Verandah", "VERIFIED (B-Rep)"],
        ["STILT EDGE BEAM SOFFIT", "+2.800 m", "Underside of 300x450mm stilt perimeter beams (2.65m clear)", "VERIFIED (B-Rep)"],
        ["FLOOR 1 FFL / ENTRANCE CANOPY", "+3.450 m", "First_Floor_Slab (+3.25..+3.45m) & Security Roof", "VERIFIED (B-Rep)"],
        ["FLOOR 2 FFL (+1 FLOOR HEIGHT 3.15m)", "+6.600 m", "Floor_Slab Level 2 (+6.40..+6.60m), clear 2.95m", "VERIFIED (B-Rep)"],
        ["FLOOR 3 FFL (+1 FLOOR HEIGHT 3.15m)", "+9.750 m", "Floor_Slab Level 3 (+9.55..+9.75m), clear 2.95m", "VERIFIED (B-Rep)"],
        ["FLOOR 4 FFL (+1 FLOOR HEIGHT 3.15m)", "+12.900 m", "Floor_Slab Level 4 (+12.70..+12.90m), clear 2.95m", "VERIFIED (B-Rep)"],
        ["COMMUNITY HUB / GATEWAY / PV PEAKS", "+5.00 / +5.40 / +5.77", "Hub Roof +5.00m, Gateway +5.40m, Solar PV +5.77m", "VERIFIED (B-Rep)"],
        ["APARTMENT MAIN ROOF SLAB TOP", "+16.050 m", "Roof_Slab top across all 5 apartment blocks", "VERIFIED (B-Rep)"],
        ["APARTMENT TERRACE PARAPET TOP", "+17.050 m", "1.00m perimeter masonry parapet above roof slab", "VERIFIED (B-Rep)"],
        ["ROOF PERGOLA & CORE OVERRUN PEAK", "+18.750 m", "Highest structural apex on Blocks A-E", "VERIFIED (B-Rep)"],
        ["SUB-GRADE FOUNDATIONS & PLINTH FOOTINGS", "-0.450m+ (EST)", "Sub-grade foundations omitted from SKP model", "ASSUMED / MISSING"],
    ]


def area_summary_rows(data: dict) -> list[list[str]]:
    return [
        ["TOTAL SITE AREA (WITHIN BOUNDARY WALL)", "10,322.26 m2", "124.68m E-W (62.34) x 82.79m N-S (Stone Wall C/L)", "VERIFIED (B-Rep)"],
        ["STILT GROUND PLINTH AREA (5 BLOCKS A-E)", "999.60 m2", "5 x 199.92 m2 (20.40 x 9.80m Stilt_Plinth)", "VERIFIED (B-Rep)"],
        ["TYPICAL APARTMENT FLOOR PLATE (PER BLOCK)", "173.44 m2/flr", "2x (63.84m2 Unit + 6.08m2 Balc) + 33.60m2 Core", "VERIFIED (B-Rep)"],
        ["RESIDENTIAL BUILT-UP AREA (40 x 2BHK UNITS)", "2,796.80 m2", "40 Units x 69.92 m2/unit (excl. shared cores)", "VERIFIED (B-Rep)"],
        ["SHARED STAIR / CIRCULATION CORE (20 FLRS)", "672.00 m2", "5 Blocks x 4 Floors x 33.60 m2 (unmodeled stairs)", "VERIFIED (SHELL)"],
        ["TOTAL 5 BLOCKS BUILT-UP (STILT + L1-L4)", "4,468.40 m2", "999.60m2 Stilt + 3,468.80m2 L1-L4 Gross", "VERIFIED (B-Rep)"],
        ["COMMUNITY HUB BUILDINGS FOOTPRINT (WALLS)", "428.70 m2", "Sec 20.0 + Elec/Store 79.8 + Comm 164.45 + Hall 164.45", "VERIFIED (B-Rep)"],
        ["GATEWAY PASSAGE & VERANDAH COVERED AREA", "173.50 m2", "Gateway 52.00 m2 + Verandah Pergola 121.50 m2", "VERIFIED (B-Rep)"],
        ["TOTAL BUILT-UP COMPLEX AREA (APTS + HUB)", "4,897.10 m2", "Blocks A-E Stilt..L4 + Community Buildings", "VERIFIED (B-Rep)"],
        ["ROADS, DRIVES, VISITOR PARKING & PATHS", "~3,120 m2", "Perimeter Drive ring + Visitor Parking + Walks + Plaza", "MEASURED (B-Rep)"],
        ["OPEN LANDSCAPE, PLAY AREA & KITCHEN GARDEN", "~5,750 m2", "Remaining landscaped site inside boundary wall", "ESTIMATED NET"],
    ]


def block_unit_schedule_rows(data: dict) -> list[list[str]]:
    # Group cleanly by Block x Floor (20 rows covering all 40 units!) so it fits super legibly on A-011!
    rows = []
    for bm in data["blocks"]:
        bid = bm["block_id"]
        letter = bid.split("_")[1]
        ori = "East (Central Plaza)" if letter == "A" else ("West (Central Plaza)" if letter == "E" else "South (Central Plaza)")
        for lvl, ffl in ((1, 3.450), (2, 6.600), (3, 9.750), (4, 12.900)):
            rows.append([
                f"{letter}-{lvl}01 & {letter}-{lvl}02",
                f"{bid} ({ori})",
                f"Level {lvl}",
                f"+{ffl:.3f} m",
                "63.84 m2 ea",
                "6.08 m2 ea",
                "69.92 m2 ea",
                "2 x 69.92 = 139.84 m2",
            ])
    return rows


def opening_schedule_rows(data: dict) -> list[list[str]]:
    return [
        ["D1", "Living_Sliding_Door (Door_Sliding_3200x2400)", "3200", "2400", "40x Units", "Living Front Wall -> Balcony (+50mm sill)"],
        ["D2", "Core_Entrance_Glass & Double Frame", "2600", "2550", "5x Blocks", "Ground Stilt Core Entrance Lobby"],
        ["D3", "Service_Door (Apartments & Comm. Hub)", "1200/1600", "2150/2400", "7x Total", "Rear Stilt Cores + Community Hub Rear"],
        ["D4", "Rolling_Shutter & Electrical_Door", "3600 / 1800", "2550 / 2250", "1x + 1x", "Electrical/Storage Front (+350mm sill)"],
        ["D5", "Security Cabin & Hub Side Doors", "1000 / 1900", "2050 / 2500", "3x Total", "Security Cabin North + Hub Gateway Walls"],
        ["W1", "W_1400x1500 (+ Architectural Surround)", "1400", "1500", "40x Units", "Apartment Front Bedroom End Wall"],
        ["W2", "W_1600x1500 (Bedroom End & Rear)", "1600", "1500", "80x Units", "Apartment Rear Corners (2 per 2BHK)"],
        ["W3", "W_1800x1200 (W_Kitchen)", "1800", "1200", "40x Units", "Apartment Rear Kitchen Wall"],
        ["W4", "W_700x650 (Ventilator / Bath Window)", "700", "650", "40x Units", "Apartment Mid End Wall (+1.70m sill)"],
        ["W5", "Front_Strip_Module + Upper/Lower Spandrel", "1090", "2100", "40x Units", "Apartment Front Bedroom (+0.60m sill)"],
        ["W6", "Stair_Hall_Glass & Rear Stair_Slot_Glass", "3790 / 1490", "14500 / 11600", "5x + 5x", "Full-height Core Curtain Walls (+ Core Louvres)"],
        ["W7", "Hub Front Curtain Glazing & High Windows", "11390 / 2000", "3800 / 1600", "2x + 4x", "Community Room & Multipurpose Hall"],
    ]


def missing_info_rows(data: dict) -> list[list[str]]:
    return [
        ["M-01", "Unpartitioned 2BHK Apartment Interiors", "Critical", "Only 1 single 150mm Internal_Wall is modeled per 2BHK wing; no bedroom, kitchen or bathroom partitions, interior room doors, sanitary fixtures or wardrobes exist in SKP."],
        ["M-02", "Unmodeled Stair Flights & Lift Shaft in Cores", "Critical", "All 5 Blocks show exterior Stair_Hall_Glass & Core_Overrun, yet interior stairs, landings & elevator shafts are absent (Floor_Slabs run solid across core)."],
        ["M-03", "Unpartitioned Community Hub & Services Shells", "Critical", "Multipurpose_Hall_Laundry_Toilets, Community_Room & Electrical_Storage have no interior partitions, WC cubicles, laundry equipment or switchgear modeled."],
        ["M-04", "No Sub-Grade Foundations, Ties or Soil Bearing", "Critical", "Stilt columns stop flush at +0.15m Stilt_Plinth; pile caps, isolated footings, tie beams & plinth beams below +/-0.000m are omitted."],
        ["M-05", "Prompt vs Model Program Reconciliation", "Note", "Template prompt referenced Haat shops, whereas uploaded APARTSFINAL.skp is Artisan_Apartments_40x2BHK + Community Hub (represented faithfully without altering SKP)."],
        ["M-06", "No Roof Slopes, Scuppers, Downpipes or Tanks", "High", "All roofs (+16.05m & +5.00m) are 0 deg flat slabs without waterproofing buildup, rainwater outlets or rooftop OHT water tanks."],
        ["M-07", "Accessible Ramps & Stair Handrails Missing", "High", "Residential lobby (+0.15m) & Community plinth (+0.45m, 2 steps) lack wheelchair ramps, tactile paving & stair handrails."],
        ["M-08", "Detailed Window Mullion / MEP / Fire Specs", "Medium", "Clear_Glazing U-value, timber/MS specs, fire fighting risers, earthing pits, STP/WTP & external drainage lines not modeled in SKP."],
    ]
