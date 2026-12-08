"""Enlarged 1:10 and 1:20 architectural construction details sliced directly from COTTAGEFINAL.skp,
plus data-driven level, room area, opening, and missing-information schedules.
"""

from __future__ import annotations

from shapely.geometry import LineString, Polygon

from drafting import MM, Pen, rect_poly, union
from plans import classify_object
from slicer3d import project_hidden_lines, slice_vertical_mm


def _draw_clipped_detail(
    pen: Pen,
    data: dict,
    view_side: str,
    cut_coord_m: float,
    u_win: tuple[float, float],
    v_win: tuple[float, float],
) -> None:
    """Slice 3D model vertically and clip cut polygons + beyond edges to detail window (mm)."""
    objs = data["objects"]
    clip_box = rect_poly(u_win[0], v_win[0], u_win[1], v_win[1])
    clip_depth = {"S": cut_coord_m * MM, "N": -cut_coord_m * MM, "E": -cut_coord_m * MM, "W": cut_coord_m * MM}[view_side]

    for o in objs:
        polys, segs = slice_vertical_mm(o, view_side, cut_coord_m)
        if not polys and not segs:
            continue
        lyr = classify_object(o)
        for seg in segs:
            cs = seg.intersection(clip_box)
            if not cs.is_empty:
                pen.lines(cs, lyr)
        for p in polys:
            cp = p.intersection(clip_box)
            if cp.is_empty:
                continue
            if o["name"] in ("Plinth", "Pavilion_Roof_Slab", "Canopy_Slab", "Step"):
                pen.hatch(cp, "A-HATCH", "AR-CONC", scale=12.0)
                pen.outline(cp, "A-COLUMN")
            elif lyr == "A-ROOF" or "Roof_" in o["name"]:
                pen.hatch(cp, "A-HATCH", "ANSI32", scale=45.0, color=1)
                pen.outline(cp, "A-ROOF")
            elif "Green_Roof" in o["name"]:
                pen.hatch(cp, "A-HATCH", "AR-SAND", scale=20.0)
                pen.outline(cp, "A-ROOF")
            elif lyr in ("A-WALL-EXT", "A-WALL-INT"):
                pen.hatch(cp, "A-HATCH", "ANSI31", scale=40.0)
                pen.outline(cp, lyr)
            else:
                pen.hatch(cp, "A-HATCH", "SOLID", color=8)
                pen.outline(cp, lyr)

    beyond = [(o, "A-ELEVATION" if classify_object(o) in ("A-WALL-EXT", "A-WALL-INT") else classify_object(o), True) for o in objs]
    for pA, pB, lyr in project_hidden_lines(beyond, view_side, clip_depth_mm=clip_depth):
        ls = LineString([pA, pB]).intersection(clip_box)
        if not ls.is_empty:
            pen.lines(ls, lyr)

    # Neat dashed detail crop border
    pen.rect(u_win[0], v_win[0], u_win[1], v_win[1], "A-HIDDEN")


def draw_detail_eaves_plinth(pen: Pen, data: dict) -> None:
    """D1 (1:10): A-Frame Eaves, Linear Rain Drain, Deck Boards & Plinth (cut Y=4.645m)."""
    _draw_clipped_detail(pen, data, "S", 4.645, (-650.0, 1050.0), (-450.0, 1450.0))
    pen.line((-650.0, 0.0), (1050.0, 0.0), "A-ELEVATION", lineweight=50)
    foot = Polygon([(-450.0, 0.0), (150.0, 0.0), (150.0, -420.0), (-450.0, -420.0)])
    pen.outline(foot, "A-HIDDEN")
    pen.hatch(foot, "A-HATCH", "AR-CONC", scale=15.0)

    pen.leader([(-150.0, -240.0), (-580.0, -240.0)], "INDICATIVE FOOTING (NOT IN SKP)", align="MIDDLE_RIGHT", size_mm=1.7)
    pen.leader([(-150.0, 570.0), (-580.0, 880.0)], "300x60 METAL RAIN DRAIN", align="MIDDLE_RIGHT", size_mm=1.7)
    pen.leader([(300.0, 950.0), (-520.0, 1300.0)], "59.5° A-FRAME BLADE (300 PERP)", align="MIDDLE_RIGHT", size_mm=1.7)
    pen.leader([(650.0, 570.0), (1120.0, 570.0)], "60 DECK BOARDS ON 540 PLINTH", align="MIDDLE_LEFT", size_mm=1.7)
    pen.dim_chain([0.0, 540.0, 600.0], -800.0, horizontal=False)
    pen.dim_chain([-450.0, -300.0, 0.0, 348.0], -620.0, horizontal=True)


def draw_detail_green_roof_gutter(pen: Pen, data: dict) -> None:
    """D2 (1:10): Pavilion Green Roof, Slab, North Clerestory, Charred Cladding & Gutter (cut X=8.90m)."""
    _draw_clipped_detail(pen, data, "E", 8.900, (6150.0, 7400.0), (2550.0, 4400.0))
    pen.leader([(6950.0, 4170.0), (5420.0, 4320.0)], "60 GREEN ROOF (+4.200)", align="MIDDLE_RIGHT", size_mm=1.6)
    pen.leader([(6550.0, 3970.0), (5420.0, 3920.0)], "340 PAVILION ROOF SLAB (+3.800)", align="MIDDLE_RIGHT", size_mm=1.6)
    pen.leader([(7090.0, 4020.0), (7480.0, 4020.0)], "180x160 RAINWATER GUTTER", align="MIDDLE_LEFT", size_mm=1.7)
    pen.leader([(6900.0, 3150.0), (7480.0, 3150.0)], "700H NORTH CLERESTORY", align="MIDDLE_LEFT", size_mm=1.7)
    pen.leader([(6850.0, 2700.0), (7480.0, 2700.0)], "100 LINING + 100 CHARRED WALL", align="MIDDLE_LEFT", size_mm=1.7)
    pen.dim_chain([2800.0, 3500.0, 3800.0, 4140.0, 4200.0], 5620.0, horizontal=False)
    pen.dim_chain([6800.0, 6900.0, 7000.0, 7180.0], 2350.0, horizontal=True)


def draw_detail_skylight(pen: Pen, data: dict) -> None:
    """D3 (1:10): Roof Window Skylight on Sloping A-Frame Blade (cut Y=4.645m)."""
    _draw_clipped_detail(pen, data, "S", 4.645, (450.0, 1950.0), (1400.0, 3450.0))
    pen.leader([(1250.0, 2615.0), (2020.0, 2615.0)], "SLOPED SKYLIGHT GLAZING", align="MIDDLE_LEFT", size_mm=1.7)
    pen.leader([(1250.0, 3100.0), (2020.0, 3150.0)], "FRAME (X=900..1600, Y=4.0..5.3m)", align="MIDDLE_LEFT", size_mm=1.7)
    pen.dim_chain([900.0, 1600.0], 1250.0, horizontal=True)
    pen.dim_chain([1540.0, 2127.0, 2720.0, 3320.0], 300.0, horizontal=False)


def draw_detail_ridge(pen: Pen, data: dict) -> None:
    """D4 (1:10): A-Frame Structural Ridge Apex & 440mm Ridge Cap (cut Y=4.645m)."""
    _draw_clipped_detail(pen, data, "S", 4.645, (2550.0, 4050.0), (5200.0, 6450.0))
    pen.leader([(3300.0, 6250.0), (4100.0, 6280.0)], "440W RIDGE CAP APEX +6.250", align="MIDDLE_LEFT", size_mm=1.7)
    pen.leader([(3300.0, 5609.0), (4100.0, 5550.0)], "CEILING SOFFIT PEAK +5.609", align="MIDDLE_LEFT", size_mm=1.7)
    pen.dim_chain([3080.0, 3300.0, 3520.0], 5020.0, horizontal=True)
    pen.dim_chain([5609.0, 5830.0, 6200.0, 6250.0], 2400.0, horizontal=False)


def draw_detail_entrance_steps(pen: Pen, data: dict) -> None:
    """D5 (1:20): South Entry Steps, Glass Balustrade, Pivot Door Pull & Canopy Edge (cut X=2.40m)."""
    _draw_clipped_detail(pen, data, "W", 2.400, (-300.0, 2900.0), (-250.0, 4400.0))
    pen.line((-300.0, 0.0), (2900.0, 0.0), "A-ELEVATION", lineweight=50)
    pen.leader([(1550.0, 3925.0), (-380.0, 4150.0)], "250 CANOPY SLAB + FASCIA (+3.800..+4.050)", align="MIDDLE_RIGHT", size_mm=1.7)
    pen.leader([(1950.0, 1600.0), (-380.0, 1600.0)], "50x50 BALUSTRADE POST + 20 GLASS (+1.640)", align="MIDDLE_RIGHT", size_mm=1.7)
    pen.leader([(2350.0, 300.0), (3300.0, 350.0)], "2x 350W CONCRETE STEPS (+0.200 / +0.400)", align="MIDDLE_LEFT", size_mm=1.7)
    pen.dim_chain([0.0, 200.0, 400.0, 600.0, 1640.0, 3800.0, 4050.0], 3050.0, horizontal=False)
    pen.dim_chain([0.0, 1650.0, 2000.0, 2350.0, 2700.0], -550.0, horizontal=True)


def draw_detail_pivot_curtain(pen: Pen, data: dict) -> None:
    """D6 (1:25): Enlarged South Pivot Entrance, Curtain Glazing Bays & Clerestory Elevation."""
    clip_box = rect_poly(4450.0, 400.0, 10550.0, 4300.0)
    objs = [(o, classify_object(o), True) for o in data["objects"] if o["wing"] == "Glass_Pavilion"]
    for pA, pB, lyr in project_hidden_lines(objs, "S"):
        ls = LineString([pA, pB]).intersection(clip_box)
        if not ls.is_empty:
            pen.lines(ls, lyr)
    pen.rect(4450.0, 400.0, 10550.0, 4300.0, "A-HIDDEN")
    pen.leader([(9200.0, 3130.0), (9200.0, 4550.0), (9450.0, 4550.0)], "PIVOT DOOR RAIL (+3.100)", align="MIDDLE_LEFT", size_mm=1.7)
    pen.leader([(9830.0, 2000.0), (10750.0, 2000.0)], "1300 STAINLESS DOOR PULL", align="MIDDLE_LEFT", size_mm=1.7)
    pen.leader([(5600.0, 2200.0), (4250.0, 2200.0)], "DOUBLE GLAZING BAY (3140H)", align="MIDDLE_RIGHT", size_mm=1.7)
    pen.dim_chain([4479.0, 4729.0, 6522.0, 8355.0, 10229.0, 10479.0], 150.0, horizontal=True)
    pen.dim((4479.0, -250.0), (10479.0, -250.0), (4479.0, -250.0), 0.0)
    pen.dim_chain([600.0, 660.0, 3100.0, 3800.0, 4200.0], 4150.0, horizontal=False)


def level_schedule_rows() -> list[list[str]]:
    return [
        ["L-01", "External Ground Datum / Site Reference", "0", "±0.000", "From Plinth_and_Deck base & Approach_Path"],
        ["L-02", "Approach Flagstone Paving Top", "40", "+0.040", "Stone_Flag_Paving thickness 40 mm"],
        ["L-03", "Concrete Plinth Top / Underside Deck", "540", "+0.540", "Plinth slab height 540 mm"],
        ["L-04", "Timber Deck / Interior Finished Floor (FFL)", "600", "+0.600", "60 mm Deck_Boards above Plinth"],
        ["L-05", "Balustrade Top Handrail", "1640", "+1.640", "1040 mm guard above FFL (60mm glass offset)"],
        ["L-06", "Rear Bath Window Sill / Head", "1800 / 2500", "+1.800 / +2.500", "800W x 700H Rear_Bath_Window (Y=8.95m)"],
        ["L-07", "North Clerestory Window Sill / Head", "2800 / 3500", "+2.800 / +3.500", "2400W x 700H North_Clerestory glazing"],
        ["L-08", "Bedroom Doorway Lintel / Canopy Lighting", "3000 / 3780", "+3.000 / +3.780", "Bedroom 900x2400 open doorway; recessed downlights"],
        ["L-09", "Pavilion Pivot Door Rail Bottom", "3100", "+3.100", "2440 mm clear door leaf height above sill"],
        ["L-10", "Pavilion Ceiling & Canopy Soffit", "3800", "+3.800", "3200 mm internal floor-to-soffit clear height"],
        ["L-11", "Canopy Slab & Fascia Top", "4050", "+4.050", "250 mm thick cantilever canopy slab"],
        ["L-12", "Pavilion Roof Slab Top / Green Roof Top", "4140 / 4200", "+4.140 / +4.200", "340 mm structural slab + 60 mm green roof layer"],
        ["L-13", "A-Frame Interior Ceiling Ridge Peak", "5609", "+5.609", "5009 mm max clear ceiling height at X=3.30m"],
        ["L-14", "A-Frame Roof Ridge Cap Top", "6250", "+6.250", "Outer roof apex +6.200; Ridge_Cap 5.83..6.25m"],
    ]


def space_schedule_rows() -> list[list[str]]:
    return [
        ["S-01", "Outer Living / Covered Porch (under A-Frame)", "4131 x 2920", "12.06 m2*", "Includes Porch Sofa, 2 Lounge Chairs, Table, Rug, Pendant"],
        ["S-02", "South & East Open Timber Deck", "L-Shaped Deck", "47.62 m2", "South 11.45x2.0m + East 3.95x7.45m - linear drains"],
        ["S-03", "Bedroom (inside A-Frame)", "4131 x 3500*", "14.46 m2*", "Net >=2.1m headroom width ~2890mm due to 59.5° slope"],
        ["S-04", "Rear Compartment / Attached Bath Shell", "5904 x 2150*", "12.69 m2*", "Solid partition in SKP; no door opening or fixtures"],
        ["S-05", "Glass Pavilion (Gathering / Dining / Pantry)", "5650 x 4660", "26.33 m2", "Open plan living (Sofa, Table) + Dining + Pantry counters"],
    ]


def opening_schedule_rows() -> list[list[str]]:
    return [
        ["D1", "Pivot Entrance Glazed Bay (South Pavilion)", "1794", "2440", "660 (+60 FFL)", "Pavilion South (X=8.44..10.23)", "Leaf/swing not rotated; 1300mm steel pull modeled"],
        ["D2", "Bedroom Entryway Opening (Bedroom-Living)", "900", "2400", "600 (FFL)", "Bedroom East Wall (Y=4.20..5.10)", "Clear framed opening only; NO door leaf modeled in SKP"],
        ["D-B", "Bathroom Entry Door", "MISSING", "MISSING", "N/A", "Bedroom_Bath_Partition (Y=6.55)", "FLAGGED: Solid wall in SKP; doorway clarification req'd"],
        ["CW-1", "South Curtain Glazing Bays (excl. D1)", "3706 net", "3140", "660", "Pavilion South (X=4.73..8.44)", "Double_Glazing 20mm + 2 mullions (80x80)"],
        ["CW-2", "East Curtain Glazing Bays", "2450", "3140", "660", "Pavilion East (Y=2.10..4.55)", "Double_Glazing + 80x80 mullion"],
        ["CW-3", "West Return Curtain Glazing", "900", "3140", "660", "Pavilion West (Y=2.10..3.00)", "Double_Glazing strip"],
        ["PG-1", "Porch South Glazed Gable Curtain Wall", "4095 max", "4949 peak", "660", "A-Frame Porch (Y=2.98m)", "Triangular glazing + 7 mullions + transom; no door cut"],
        ["RG-1", "Rear North Gable Clerestory Glazing", "2980 base", "2529 peak", "3080", "A-Frame North (Y=8.85m)", "Triangular gable glazing above transom + 3 mullions"],
        ["W1", "North Pavilion High Clerestory Window", "2400", "700", "2800", "Pavilion North Wall (Y=6.89m)", "Clear glass strip over Pantry/Living"],
        ["W2", "Rear Bathroom High Window", "800", "700", "1800", "North Rear Wall (X=4.30..5.10)", "Identifies rear compartment as Bathroom"],
        ["SK-1", "Sloped A-Frame Roof Window / Skylight", "1300 (Y)", "1210 (dZ)", "1540..3320", "Bedroom West Roof (Y=4.00..5.30)", "Angled frame (700 horiz span) beside bed"],
    ]


def missing_info_rows() -> list[list[str]]:
    return [
        ["M-01", "Bathroom Doorway Opening", "Bedroom_Bath_Partition (Y=6.50..6.60) is completely solid in COTTAGEFINAL.skp with no cut opening."],
        ["M-02", "Bathroom Sanitary Fixtures", "No WC, washbasin, vanity, or shower fixtures are modeled inside Y=6.60..8.75 (only Rear_Bath_Window)."],
        ["M-03", "Door Leaves & Swings (D2 / Porch)", "Bedroom 900x2400 opening (D2) has no door leaf/swing; Porch_Gable_Glass is continuous with no operable door."],
        ["M-04", "Wardrobe & Pantry Appliances", "No bedroom wardrobe, kitchen sink, hob, or refrigerator fixtures modeled; Pantry consists of cabinet boxes only."],
        ["M-05", "Foundations & Structural Specs", "No footings, soil bearing capacity, steel beam/post grades, slab reinforcement, or A-frame truss buildup exist."],
        ["M-06", "Waterproofing, MEP & Drainage Pipe", "No plumbing waste/supply lines, septic/sewer, electrical circuits, or green-roof membrane layers in SKP."],
        ["M-07", "Stray Root Curb & Overlapping Roof", "Ungrouped 86mm concrete/paving border in ROOT (X=3.0..11.7, Y=-3.6..-1.6); overlapping Roof_Planes_Over_Pavilion groups."],
        ["M-08", "Site Boundaries & Property Setbacks", "No plot boundary lines, setback distances, municipal road name, or topographic contour data provided."],
    ]
