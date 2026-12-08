"""Floor Plan (1:50), Site & Roof Plan (1:100), and Enlarged Bathroom Plan (1:20)
computed directly from COTTAGEFINAL.skp 3D B-rep geometry.
"""

from __future__ import annotations

import math
from shapely.geometry import LineString, Polygon

from drafting import MM, Pen, rect_poly, union
from slicer3d import project_hidden_lines, slice_horizontal_mm


def classify_object(obj: dict) -> str:
    """Assign each COTTAGEFINAL.skp object strictly to the requested CAD layer."""
    n = obj["name"]
    if any(k in n for k in ("Sofa", "Chair", "Table", "Bed_", "Bedside", "Rug", "Pantry", "Art", "Planter", "Lantern", "Downlight", "Pendant")):
        return "A-FURNITURE"
    if any(k in n for k in ("Gutter", "Downpipe", "Rainwater_Tank", "Tank_Lid", "Linear_Rain_Drain")):
        return "A-SANITARY"
    if any(k in n for k in ("Pivot_Door", "Door_Pull")):
        return "A-DOOR"
    if any(k in n for k in ("Glazing", "Glass", "Mullion", "Transom", "Sill", "Window", "Clerestory", "Balustrade")):
        return "A-WINDOW"
    if any(k in n for k in ("Frame_Fin", "East_Post", "Corner_Post", "West_Post", "Canopy_Slab", "Canopy_Fascia", "Pavilion_Roof_Slab")):
        return "A-COLUMN"
    if n == "Step":
        return "A-STAIR"
    if any(k in n for k in ("Roof_Planes", "Roof_Edge_Trim", "Roof_Plane_Below", "Ridge_Cap", "Pavilion_Green_Roof")):
        return "A-ROOF"
    if n in ("Bedroom_Bath_Partition", "Bedroom_Wall", "East_Wall_Lining", "North_Wall_Lining"):
        return "A-WALL-INT"
    if n in ("Rear_Gable_Wall", "East_Wall_Charred", "North_Wall_Charred"):
        return "A-WALL-EXT"
    return "A-SITE"


def _obj_footprint_xy(obj: dict) -> Polygon:
    """Project all faces of an object to XY (mm) and return union Polygon."""
    polys = []
    for f in obj["faces"]:
        pts2 = [(p[0] * MM, p[1] * MM) for p in f["pts"]]
        if len(pts2) >= 3:
            poly = Polygon(pts2).buffer(0)
            if not poly.is_empty and poly.area > 1.0:
                polys.append(poly)
    return union(polys)


def _draw_grids(pen: Pen, xmin_mm: float, xmax_mm: float, ymin_mm: float, ymax_mm: float) -> None:
    """Draw structural reference grids 1..5 (X) and A..F (Y) from extracted SKP alignments."""
    x_grids = [("1", 0.0), ("2", 3300.0), ("3", 4479.0), ("4", 6600.0), ("5", 10479.0)]
    y_grids = [("A", -2000.0), ("B", 0.0), ("C", 2100.0), ("D", 2980.0), ("E", 6550.0), ("F", 8950.0)]
    r = pen.paper(3.0)
    ext = pen.paper(14.0)

    for label, x in x_grids:
        pen.line((x, ymin_mm - ext * 0.5), (x, ymax_mm + ext * 0.5), "A-GRID")
        pen.circle((x, ymin_mm - ext * 0.5 - r), r, "A-GRID")
        pen.text(label, (x, ymin_mm - ext * 0.5 - r), 2.2, "A-GRID")

    for label, y in y_grids:
        pen.line((xmin_mm - ext * 0.5, y), (xmax_mm + ext * 0.5, y), "A-GRID")
        pen.circle((xmin_mm - ext * 0.5 - r, y), r, "A-GRID")
        pen.text(label, (xmin_mm - ext * 0.5 - r, y), 2.2, "A-GRID")


def _draw_north_arrow(pen: Pen, pos: tuple[float, float]) -> None:
    """Draw North arrow pointing +Y (verified NorthAngle=0.0 in SKP)."""
    cx, cy = pos
    r = pen.paper(4.5)
    pen.circle((cx, cy), r, "A-SITE")
    pen.pline([(cx, cy + r), (cx - r * 0.45, cy - r * 0.6), (cx, cy - r * 0.25), (cx + r * 0.45, cy - r * 0.6)], "A-SITE", close=True)
    pen.text("N", (cx, cy + r + pen.paper(2.5)), 2.8, "A-TEXT")


def _draw_section_markers(pen: Pen, x_range: tuple[float, float], y_range: tuple[float, float]) -> None:
    """Place section lines A-A (Y=4.645 N), B-B (X=2.40 E), C-C (X=8.90 W)."""
    r = pen.paper(3.2)
    x0, x1 = x_range
    y0, y1 = y_range

    # Section A-A: Y = 4645 mm, looking North (+Y)
    ya = 4645.0
    pen.line((x0, ya), (x1, ya), "A-SECTION")
    for sx, flip in ((x0 - r * 1.4, 1), (x1 + r * 1.4, -1)):
        pen.circle((sx, ya), r, "A-SECTION")
        pen.text("A", (sx, ya), 2.3, "A-SECTION")
        pen.pline([(sx - r * 0.6, ya + r * 1.1), (sx, ya + r * 1.9), (sx + r * 0.6, ya + r * 1.1)], "A-SECTION", close=True)

    # Section B-B: X = 2400 mm, looking East (+X)
    xb = 2400.0
    pen.line((xb, y0), (xb, y1), "A-SECTION")
    for sy in (y0 - r * 1.4, y1 + r * 1.4):
        pen.circle((xb, sy), r, "A-SECTION")
        pen.text("B", (xb, sy), 2.3, "A-SECTION")
        pen.pline([(xb + r * 1.1, sy - r * 0.6), (xb + r * 1.9, sy), (xb + r * 1.1, sy + r * 0.6)], "A-SECTION", close=True)

    # Section C-C: X = 8900 mm, looking West (-X)
    xc = 8900.0
    pen.line((xc, y0), (xc, y1), "A-SECTION")
    for sy in (y0 - r * 1.4, y1 + r * 1.4):
        pen.circle((xc, sy), r, "A-SECTION")
        pen.text("C", (xc, sy), 2.3, "A-SECTION")
        pen.pline([(xc - r * 1.1, sy - r * 0.6), (xc - r * 1.9, sy), (xc - r * 1.1, sy + r * 0.6)], "A-SECTION", close=True)


def _draw_elevation_callouts(pen: Pen, cx: float, cy: float, r_dist_mm: float) -> None:
    """Draw directional elevation callout bubbles S/1, N/2, E/3, W/4."""
    r = pen.paper(3.6)
    items = [
        ("1", "S", (cx, cy - r_dist_mm), (0, 1)),
        ("2", "N", (cx, cy + r_dist_mm), (0, -1)),
        ("3", "E", (cx + r_dist_mm, cy), (-1, 0)),
        ("4", "W", (cx - r_dist_mm, cy), (1, 0)),
    ]
    for num, dir_lbl, (px, py), (dx, dy) in items:
        pen.circle((px, py), r, "A-ELEVATION")
        tx, ty = -dy, dx
        pen.pline([
            (px + tx * r, py + ty * r),
            (px + dx * r * 1.65, py + dy * r * 1.65),
            (px - tx * r, py - ty * r),
        ], "A-ELEVATION")
        pen.text(f"{num}/{dir_lbl}", (px, py), 1.9, "A-ELEVATION")


def _draw_plan_common(pen: Pen, data: dict, clip_window_m: tuple[float, float, float, float] | None = None) -> None:
    """Shared 3D-sliced plan drawer (used at 1:50 for Ground Plan and 1:20 for Bath detail)."""
    objs = data["objects"]
    z_cut = 1.500

    # Window filter in metres
    def in_win(o: dict) -> bool:
        if clip_window_m is None:
            return True
        wx0, wy0, wx1, wy1 = clip_window_m
        bx0, by0, _, bx1, by1, _ = o["bbox_m"]
        return bx1 >= wx0 and bx0 <= wx1 and by1 >= wy0 and by0 <= wy1

    # 1. Site base: gravel, approach paths, rain garden, plinth, deck boards, linear drains, steps
    for o in objs:
        if not in_win(o):
            continue
        name = o["name"]
        mn_z, mx_z = o["bbox_m"][2], o["bbox_m"][5]
        lyr = classify_object(o)

        if name in ("Approach_Path", "Gravel_Strip_North", "Gravel_Strip_Tank", "Rain_Garden_West", "ROOT_CURB"):
            poly = _obj_footprint_xy(o)
            if clip_window_m:
                poly = poly.intersection(rect_poly(*(v * MM for v in clip_window_m)))
            pen.outline(poly, "A-SITE")
            if "Gravel" in name or "Rain_Garden" in name:
                pen.hatch(poly, "A-HATCH", "AR-SAND", scale=25.0)
        elif name in ("Plinth", "Deck_Boards", "Linear_Rain_Drain"):
            poly = _obj_footprint_xy(o)
            if clip_window_m:
                poly = poly.intersection(rect_poly(*(v * MM for v in clip_window_m)))
            out_lyr = "A-SANITARY" if name == "Linear_Rain_Drain" else "A-SITE"
            pen.outline(poly, out_lyr)
            if name == "Linear_Rain_Drain":
                pen.hatch(poly, "A-HATCH", "ANSI37", scale=80.0)
        elif name == "Step":
            poly = _obj_footprint_xy(o)
            if clip_window_m:
                poly = poly.intersection(rect_poly(*(v * MM for v in clip_window_m)))
            pen.outline(poly, "A-STAIR")

    # Stair UP arrows from concrete steps onto +0.600 deck
    def in_pt(x_m: float, y_m: float) -> bool:
        if clip_window_m is None:
            return True
        return clip_window_m[0] <= x_m <= clip_window_m[2] and clip_window_m[1] <= y_m <= clip_window_m[3]

    if in_pt(1.8, -2.5):
        pen.line((1800.0, -2750.0), (1800.0, -1950.0), "A-STAIR")
        pen.pline([(1650.0, -2150.0), (1800.0, -1950.0), (1950.0, -2150.0)], "A-STAIR")
        pen.text("UP 3x200", (1800.0, -2950.0), 1.8, "A-TEXT")
    if in_pt(11.35, -0.5):
        pen.line((11750.0, -500.0), (10950.0, -500.0), "A-STAIR")
        pen.pline([(11150.0, -650.0), (10950.0, -500.0), (11150.0, -350.0)], "A-STAIR")
        pen.text("UP 3x200", (12350.0, -500.0), 1.8, "A-TEXT")

    # 2. Elements intersecting horizontal cut plane Z = +1.500 m
    wall_ext_polys = []
    wall_int_polys = []
    col_polys = []
    aframe_base_polys = []

    for o in objs:
        if not in_win(o):
            continue
        name = o["name"]
        mn_z, mx_z = o["bbox_m"][2], o["bbox_m"][5]

        # Record A-frame wall base at floor level FFL +0.600 m (for sloped wall envelope clarity)
        if any(k in name for k in ("Roof_Planes", "Roof_Edge_Trim", "Roof_Plane_Below")):
            base_polys, _ = slice_horizontal_mm(o, 0.620)
            aframe_base_polys.extend(base_polys)

        if mn_z > z_cut + 0.01 or mx_z < z_cut - 0.01:
            continue

        # Skip roof cut edge trims as separate thin sliver from structural wall blade
        if "Roof_Edge_Trim" in name or name in ("Deck_Boards", "Plinth", "Linear_Rain_Drain", "Step"):
            continue

        polys, open_segs = slice_horizontal_mm(o, z_cut)
        if not polys and not open_segs:
            continue

        lyr = classify_object(o)
        # In floor plan, sloping A-frame roof walls cut at +1.500 m represent external shell walls
        if lyr == "A-ROOF":
            lyr = "A-WALL-EXT"

        for p in polys:
            if clip_window_m:
                p = p.intersection(rect_poly(*(v * MM for v in clip_window_m)))
                if p.is_empty:
                    continue
            if lyr == "A-WALL-EXT":
                wall_ext_polys.append(p)
            elif lyr == "A-WALL-INT":
                wall_int_polys.append(p)
            elif lyr == "A-COLUMN":
                col_polys.append(p)
            else:
                pen.outline(p, lyr)
        for seg in open_segs:
            pen.lines(seg, lyr)

    # Cut walls & posts merged and hatched cleanly
    w_ext = union(wall_ext_polys)
    w_int = union(wall_int_polys)
    cols = union(col_polys)
    pen.hatch(w_ext, "A-HATCH", "SOLID", color=8)
    pen.outline(w_ext, "A-WALL-EXT")
    pen.hatch(w_int, "A-HATCH", "ANSI31", scale=120.0, angle=45.0)
    pen.outline(w_int, "A-WALL-INT")
    pen.hatch(cols, "A-HATCH", "SOLID", color=7)
    pen.outline(cols, "A-COLUMN")

    # Inner A-frame base floor perimeter at FFL +0.600 & 2100mm headroom line
    if aframe_base_polys:
        base_u = union(aframe_base_polys)
        if clip_window_m:
            base_u = base_u.intersection(rect_poly(*(v * MM for v in clip_window_m)))
        pen.outline(base_u, "A-SITE")

    # Compute exact 2100mm headroom line inside A-frame:
    # Inner soffit slope passes through (X=348, Z=600) and (X=3300, Z=5609). At Z = 600 + 2100 = 2700 mm:
    t_2100 = 2100.0 / (5609.0 - 600.0)
    x_hr_w = round(348.0 + t_2100 * (3300.0 - 348.0), 1)   # 1585.8 mm
    x_hr_e = round(6600.0 - x_hr_w, 1)                       # 5014.2 mm
    for x_hr in (x_hr_w, x_hr_e):
        y_a = 3000.0 if x_hr == x_hr_w else 7000.0
        y_b = 8750.0
        if clip_window_m:
            y_a = max(y_a, clip_window_m[1] * MM)
            y_b = min(y_b, clip_window_m[3] * MM)
        if y_b > y_a + 100.0:
            pen.line((x_hr, y_a), (x_hr, y_b), "A-HIDDEN")

    # 3. Low elements below cut plane (< 1.50m) such as furniture, sills, rainwater tank
    for o in objs:
        if not in_win(o):
            continue
        name = o["name"]
        lyr = classify_object(o)
        mn_z, mx_z = o["bbox_m"][2], o["bbox_m"][5]

        # Furniture (excluding overhead shelves/pendants/downlights drawn dashed below)
        if lyr == "A-FURNITURE":
            if any(k in name for k in ("Shelf", "Pendant", "Downlight", "Wall_Art")):
                poly = _obj_footprint_xy(o)
                if clip_window_m:
                    poly = poly.intersection(rect_poly(*(v * MM for v in clip_window_m)))
                pen.outline(poly, "A-HIDDEN")
                continue
            poly = _obj_footprint_xy(o)
            if clip_window_m:
                poly = poly.intersection(rect_poly(*(v * MM for v in clip_window_m)))
            pen.outline(poly, "A-FURNITURE")
        elif name in ("Rainwater_Tank_2000L", "Downpipe_Elbow"):
            poly = _obj_footprint_xy(o)
            if clip_window_m:
                poly = poly.intersection(rect_poly(*(v * MM for v in clip_window_m)))
            pen.outline(poly, "A-SANITARY")
            if name == "Rainwater_Tank_2000L":
                cx = (o["bbox_m"][0] + o["bbox_m"][3]) * 500.0
                cy = (o["bbox_m"][1] + o["bbox_m"][4]) * 500.0
                pen.text("2000L RWT", (cx, cy), 1.6, "A-SANITARY")
        elif name in ("Porch_Gable_Sill", "South_Sill", "East_Sill", "West_Sill"):
            poly = _obj_footprint_xy(o)
            if clip_window_m:
                poly = poly.intersection(rect_poly(*(v * MM for v in clip_window_m)))
            pen.outline(poly, "A-WINDOW")
        elif name == "Balustrade_Rail":
            poly = _obj_footprint_xy(o)
            if clip_window_m:
                poly = poly.intersection(rect_poly(*(v * MM for v in clip_window_m)))
            pen.outline(poly, "A-WINDOW")

    # 4. Overhead & high-level openings above Z=1.500 m cut plane (dashed on A-HIDDEN / A-ROOF)
    for o in objs:
        if not in_win(o):
            continue
        name = o["name"]
        if any(k in name for k in ("Rear_Bath_Window", "North_Clerestory", "Roof_Window_Glass",
                                   "Canopy_Slab", "Canopy_Fascia", "Pavilion_Roof_Slab",
                                   "Pavilion_Gutter", "Ridge_Cap", "Pivot_Door_Rail")):
            poly = _obj_footprint_xy(o)
            if clip_window_m:
                poly = poly.intersection(rect_poly(*(v * MM for v in clip_window_m)))
            pen.outline(poly, "A-HIDDEN" if "Roof_Slab" not in name else "A-ROOF")

    # 5. Door & pivot swing indications (strictly noted as architectural intent where unhung in SKP)
    # 5a. Pavilion South Pivot Door (X = 8435..10229, Y = 2080, width = 1794 mm under Pivot_Door_Rail)
    if in_pt(9.3, 2.08):
        hinge_x, hinge_y = 8435.0, 2080.0
        leaf_w = 1794.0
        pen.line((hinge_x, hinge_y), (hinge_x, hinge_y - leaf_w * 0.65), "A-DOOR")
        pen.arc((hinge_x, hinge_y), leaf_w * 0.65, 270.0, 360.0, "A-DOOR")
        pen.text("D1 PIVOT (1794x2440)", (9330.0, 1250.0), 1.6, "A-DOOR")

    # 5b. Bedroom to Pavilion Doorway Opening (X = 4479..4629, Y = 4200..5100 -> 900x2400 clear opening in SKP)
    if in_pt(4.55, 4.65):
        pen.line((4629.0, 4200.0), (5529.0, 4200.0), "A-DOOR")
        pen.arc((4629.0, 4200.0), 900.0, 0.0, 90.0, "A-DOOR")
        pen.leader([(4900.0, 4650.0), (5650.0, 3250.0)], "D2 900x2400 (NO LEAF IN SKP)", align="MIDDLE_LEFT", size_mm=1.4)


def draw_ground_floor_plan(pen: Pen, data: dict) -> None:
    """Draw 1:50 Ground Floor Architectural Plan cleanly annotated and dimensioned."""
    _draw_grids(pen, -1600.0, 11800.0, -3200.0, 10200.0)
    _draw_plan_common(pen, data, clip_window_m=(-3.2, -5.5, 13.5, 11.2))
    # Section cut lines & bubbles cleanly outside dimension chains (-5150..+11300 Y, -4900..+13400 X)
    _draw_section_markers(pen, (-4850.0, 13350.0), (-5150.0, 11250.0))
    # Elevation markers strictly clear of section bubbles and dims
    r_el = pen.paper(3.5)
    for num, dir_lbl, (px, py), (dx, dy) in [
        ("1", "S", (5200.0, -5850.0), (0, 1)),
        ("2", "N", (5200.0, 11900.0), (0, -1)),
        ("3", "E", (14350.0, 3500.0), (-1, 0)),
        ("4", "W", (-5650.0, 3500.0), (1, 0)),
    ]:
        pen.circle((px, py), r_el, "A-ELEVATION")
        tx, ty = -dy, dx
        pen.pline([(px + tx * r_el, py + ty * r_el), (px + dx * r_el * 1.65, py + dy * r_el * 1.65), (px - tx * r_el, py - ty * r_el)], "A-ELEVATION")
        pen.text(f"{num}/{dir_lbl}", (px, py), 1.9, "A-ELEVATION")
    _draw_north_arrow(pen, (-2300.0, 9600.0))

    # Room labels & clear internal sizes placed cleanly without intersecting furniture/dims
    labels = [
        ("OUTER LIVING / PORCH", "4131 x 2920 mm | FFL +0.600", (2450.0, 1920.0)),
        ("SOUTH & EAST TIMBER DECK", "DECK BOARDS | FFL +0.600", (7200.0, -850.0)),
        ("BEDROOM", "4131 x 3500 mm (AT FFL)", (2450.0, 3850.0)),
        ("REAR COMPARTMENT / BATH SHELL", "5904 x 2150 mm | SEE A-302", (3300.0, 7750.0)),
        ("GATHERING / LIVING ROOM", "5650 x 4660 mm PAVILION", (6850.0, 3900.0)),
        ("DINING AREA", "4P DINING + PENDANT", (9100.0, 3250.0)),
        ("PANTRY", "2100 COUNTER + TALL UNIT", (8250.0, 5750.0)),
    ]
    for title, sub, pos in labels:
        pen.text(title, (pos[0], pos[1] + 150.0), 2.0, "A-TEXT")
        pen.text(sub, (pos[0], pos[1] - 120.0), 1.5, "A-TEXT")

    # Missing model features & overhead annotations pushed outside walls cleanly
    pen.leader([(2450.0, 6550.0), (-600.0, 6950.0)],
               "MISSING IN SKP: BATH DOORWAY", align="MIDDLE_RIGHT", size_mm=1.5)
    pen.leader([(2450.0, 7950.0), (-600.0, 7950.0)],
               "MISSING IN SKP: WC / BASIN / SHOWER", align="MIDDLE_RIGHT", size_mm=1.5)
    pen.leader([(1250.0, 4650.0), (-600.0, 4650.0)], "SKYLIGHT 1300x700 (SLOPED)", align="MIDDLE_RIGHT", size_mm=1.5)
    pen.text("2100 HEADROOM", (1586.0, 5500.0), 1.4, "A-HIDDEN", rot=90.0)
    pen.text("W1 CLERESTORY 2400x700 (@ +2.800)", (8400.0, 7250.0), 1.5, "A-WINDOW")
    pen.text("W2 BATH WIN 800x700 (@ +1.800)", (4700.0, 9180.0), 1.5, "A-WINDOW")

    # Clear dimension chains on all 4 sides (kept clear of section/elevation markers)
    pen.dim_chain([-450.0, 300.0, 3300.0, 3450.0, 4479.0, 6600.0, 10970.0], -3500.0, horizontal=True)
    pen.dim_chain([0.0, 3300.0, 4479.0, 6600.0, 10479.0], -4150.0, horizontal=True)
    pen.dim((-450.0, -4750.0), (11700.0, -4750.0), (-450.0, -4750.0), 0.0)

    pen.dim_chain([-2700.0, -2000.0, 0.0, 1500.0, 2980.0, 4000.0, 5300.0, 6550.0, 8950.0, 9450.0], -2900.0, horizontal=False)
    pen.dim_chain([0.0, 2980.0, 6550.0, 8950.0], -3650.0, horizontal=False)
    pen.dim((-4350.0, -2700.0), (-4350.0, 9450.0), (-4350.0, -2700.0), 90.0)

    pen.dim_chain([0.0, 348.0, 1762.0, 4300.0, 5100.0, 6252.0, 6600.0, 7200.0, 9600.0, 10479.0], 10150.0, horizontal=True)
    pen.dim((0.0, 10750.0), (10479.0, 10750.0), (0.0, 10750.0), 0.0)

    pen.dim_chain([-2000.0, 1500.0, 2080.0, 4550.0, 7000.0, 7450.0], 12250.0, horizontal=False)
    pen.dim((12900.0, -2000.0), (12900.0, 9450.0), (12900.0, -2000.0), 90.0)

    # Clean internal clear dimensions placed away from room text
    pen.dim((348.0, 3250.0), (4479.0, 3250.0), (348.0, 3250.0), 0.0)
    pen.dim((4629.0, 2400.0), (10279.0, 2400.0), (4629.0, 2400.0), 0.0)
    pen.dim((4479.0, 2100.0), (4479.0, 6800.0), (5050.0, 2100.0), 90.0)


def draw_site_and_roof_plan(pen: Pen, data: dict) -> None:
    """Draw 1:100 Site Context, Approach Paths, Landscape Botany & Roof Plan."""
    objs = data["objects"]
    # Ground context box framing actual SKP landscape extents
    for o in objs:
        lyr = classify_object(o)
        poly = _obj_footprint_xy(o)
        if lyr in ("A-SITE", "A-STAIR", "A-SANITARY"):
            pen.outline(poly, lyr)
            if "Gravel" in o["name"] or "Rain_Garden" in o["name"]:
                pen.hatch(poly, "A-HATCH", "AR-SAND", scale=45.0)
        elif o["name"] in ("Pavilion_Green_Roof", "Roof_Planes_Front_Blade", "Roof_Planes_Rear",
                           "Roof_Planes_Over_Pavilion", "Roof_Plane_Below_Window", "Roof_Window_Glass",
                           "Ridge_Cap", "Canopy_Slab", "Canopy_Slab_Rear", "Pavilion_Roof_Slab"):
            pen.outline(poly, "A-ROOF")
            if o["name"] == "Pavilion_Green_Roof":
                pen.hatch(poly, "A-HATCH", "AR-SAND", scale=60.0)

    # Ridge arrow slopes
    pen.line((3300.0, 0.0), (3300.0, 9000.0), "A-ROOF")
    pen.text("A-FRAME RIDGE +6.250", (3300.0, 9350.0), 1.8, "A-ROOF")
    pen.text("GREEN ROOF +4.200", (7500.0, 4200.0), 1.8, "A-TEXT")
    pen.text("CANTILEVER CANOPY +4.050", (4800.0, -800.0), 1.6, "A-TEXT")
    pen.text("FLAGSTONE APPROACH PATH (2400W)", (1800.0, -8500.0), 1.7, "A-SITE", rot=90.0)

    # Exact USDZ botanical silhouettes (scaled strictly to extracted .skp hulls)
    for lb in data.get("landscape_botanical", []):
        hull = lb["hull_xy"]
        if len(hull) >= 3:
            pts = [(p[0] * MM, p[1] * MM) for p in hull]
            pen.pline(pts, "A-SITE", close=True)
            cx, cy, _ = lb["center_m"]
            r_sym = max(250.0, min((lb["bbox_m"][3] - lb["bbox_m"][0]), (lb["bbox_m"][4] - lb["bbox_m"][1])) * 320.0)
            pen.circle((cx * MM, cy * MM), r_sym, "A-SITE")
            short_name = lb["name"].replace(".usdz", "").replace("_", " ")
            if "Maple" in short_name:
                pen.text(f"MAPLE TREE (H={lb['bbox_m'][5]:.2f}m)", (cx * MM, cy * MM), 1.8, "A-SITE")
            elif "Real Bush" in short_name:
                pen.leader([(cx * MM, cy * MM), (14800.0, 6800.0)], "SHRUB MASS (EAST)", align="MIDDLE_LEFT", size_mm=1.6)
            elif "Small rocks" in short_name:
                pen.leader([(cx * MM, cy * MM), (14800.0, 2600.0)], "SMALL ROCKS", align="MIDDLE_LEFT", size_mm=1.5)

    _draw_north_arrow(pen, (-1800.0, 17500.0))
    # Overall site & cottage extents dimensions
    pen.dim((-2624.0, -13200.0), (15617.0, -13200.0), (-2624.0, -13200.0), 0.0)
    pen.dim((-3800.0, -12000.0), (-3800.0, 19820.0), (-3800.0, -12000.0), 90.0)


def draw_enlarged_bathroom_plan(pen: Pen, data: dict) -> None:
    """Draw 1:20 Enlarged Rear Bathroom Shell & Aperture Plan highlighting missing items."""
    _draw_plan_common(pen, data, clip_window_m=(0.0, 6.2, 6.8, 9.25))
    pen.text("REAR BATHROOM COMPARTMENT SHELL", (3300.0, 8100.0), 2.2, "A-TEXT")
    pen.text("NO FIXTURES OR DOORWAY MODELED IN SKP", (3300.0, 7700.0), 1.9, "A-TEXT")
    pen.text("CONFIRM SANITARY LAYOUT & DOOR LOCATION", (3300.0, 7350.0), 1.8, "A-TEXT")
    pen.text("SOLID BEDROOM-BATH PARTITION (100 MM)", (2450.0, 6360.0), 1.7, "A-TEXT")
    pen.text("REAR BATH WINDOW W2 (800x700 @ +1.800)", (4700.0, 9120.0), 1.7, "A-WINDOW")
    pen.text("2100 HEADROOM LIMIT", (1420.0, 7800.0), 1.5, "A-HIDDEN", rot=90.0)
    pen.text("2100 HEADROOM LIMIT", (5200.0, 7800.0), 1.5, "A-HIDDEN", rot=90.0)

    # Clear internal & overall dimensions at 1:20
    pen.dim_chain([348.0, 1586.0, 4479.0, 5014.0, 6252.0], 9480.0, horizontal=True)
    pen.dim((348.0, 9900.0), (6252.0, 9900.0), (348.0, 9900.0), 0.0)
    pen.dim_chain([6500.0, 6600.0, 8750.0, 8950.0], -350.0, horizontal=False)
