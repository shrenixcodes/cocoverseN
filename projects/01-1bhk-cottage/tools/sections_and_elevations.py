"""Four External Elevations (1:50) and Three Building Sections A-A, B-B, C-C (1:50)
generated via exact 3D B-rep slicing and hidden-line clipping from COTTAGEFINAL.skp.
"""

from __future__ import annotations

from shapely.geometry import Polygon

from drafting import MM, Pen, fmt_level, union
from plans import classify_object
from slicer3d import project_hidden_lines, slice_vertical_mm, view_transform


def _view_u_bounds_m(view_side: str) -> tuple[float, float]:
    if view_side == "S":
        return (-1.5, 13.5)
    if view_side == "N":
        return (-13.5, 1.5)
    if view_side == "E":
        return (-3.8, 10.6)
    return (-10.6, 3.8)


def _draw_elev_grids(pen: Pen, view_side: str, v_bot: float, v_top: float) -> None:
    if view_side in ("S", "N"):
        sign = 1.0 if view_side == "S" else -1.0
        grids = [("1", 0.0 * sign), ("2", 3300.0 * sign), ("3", 4479.0 * sign), ("4", 6600.0 * sign), ("5", 10479.0 * sign)]
    elif view_side == "E":
        grids = [("A", -2000.0), ("B", 0.0), ("C", 2100.0), ("D", 2980.0), ("E", 6550.0), ("F", 8950.0)]
    else:
        grids = [("A", 2000.0), ("B", 0.0), ("C", -2100.0), ("D", -2980.0), ("E", -6550.0), ("F", -8950.0)]

    r = pen.paper(2.8)
    for label, u in grids:
        pen.line((u, v_bot), (u, v_top), "A-GRID")
        pen.circle((u, v_top + r + pen.paper(1.0)), r, "A-GRID")
        pen.text(label, (u, v_top + r + pen.paper(1.0)), 2.1, "A-GRID")


def _draw_level_column(pen: Pen, u_right: float, include_sub: bool = False) -> None:
    levels = [
        (0.000, "G.L. ±0.000"),
        (0.600, "FFL +0.600"),
        (1.640, "BALUSTRADE +1.640"),
        (3.000, "LINTEL +3.000"),
        (3.800, "SOFFIT +3.800"),
        (4.200, "GREEN ROOF +4.200"),
        (6.250, "RIDGE +6.250"),
    ]
    if include_sub:
        levels.insert(0, (-0.600, "INDIC. FOOTING -0.600"))
    for z_m, lbl in levels:
        pen.level_tag(u_right, z_m * MM, lbl, side="right")


def _draw_landscape_backdrop(pen: Pen, data: dict, view_side: str) -> None:
    """Draw trimmed botanical canopies strictly within architectural height limits on A-SITE."""
    u0, u1 = [v * MM for v in _view_u_bounds_m(view_side)]
    for lb in data.get("landscape_botanical", []):
        name = lb["name"]
        hull = lb["hull_xz"] if view_side in ("S", "N") else lb["hull_yz"]
        if len(hull) < 3:
            continue
        pts = []
        for a, z in hull:
            u = (-a if view_side in ("N", "W") else a) * MM
            v = min(z, 6.8) * MM
            if u0 - 1500.0 <= u <= u1 + 1500.0:
                pts.append((max(u0 - 800.0, min(u1 + 800.0, u)), max(0.0, v)))
        if len(pts) >= 3:
            pen.pline(pts, "A-SITE", close=True)
            if "Maple" in name:
                cx = sum(p[0] for p in pts) / len(pts)
                pen.text("MAPLE TREE BEYOND (TOP +10.61m)", (cx, 6650.0), 1.5, "A-SITE")


def draw_elevation(pen: Pen, data: dict, view_side: str) -> None:
    """Draw true 3D hidden-line external elevation for N, S, E, or W."""
    objs = data["objects"]
    u0, u1 = [v * MM for v in _view_u_bounds_m(view_side)]

    # Include porch exterior furniture on South elevation (visible inside open porch), exclude sealed indoor furniture
    elev_objs = []
    for o in objs:
        wing = o["wing"]
        if wing == "Furniture_Hints":
            is_porch = any(k in o["name"] for k in ("Porch_", "Lounge_", "Lantern"))
            if not (view_side == "S" and is_porch):
                continue
        if o["name"] in ("Approach_Path", "Gravel_Strip_North", "Gravel_Strip_Tank", "Rain_Garden_West", "ROOT_CURB"):
            # Show ground paving edges cleanly via ground datum line
            continue
        lyr = classify_object(o)
        if lyr in ("A-WALL-EXT", "A-WALL-INT"):
            lyr = "A-ELEVATION"
        elev_objs.append((o, lyr, True))

    lines = project_hidden_lines(elev_objs, view_side)
    for pA, pB, lyr in lines:
        if max(pA[0], pB[0]) < u0 - 400.0 or min(pA[0], pB[0]) > u1 + 400.0:
            continue
        pen.line(pA, pB, lyr)

    # Extend ground plane line prominently
    # Extend ground plane line prominently
    pen.line((u0 - 600.0, 0.0), (u1 + 600.0, 0.0), "A-ELEVATION", lineweight=70)
    _draw_landscape_backdrop(pen, data, view_side)
    _draw_elev_grids(pen, view_side, -300.0, 6950.0)
    _draw_level_column(pen, u1 + 1400.0, include_sub=False)

    # Vertical elevation dimension chains on West/Left side (clean >= 10mm paper spacing)
    v_dim_u = u0 - 500.0
    pen.dim_chain([0.0, 600.0, 1640.0, 3800.0, 4200.0, 6250.0], v_dim_u, horizontal=False)
    pen.dim((v_dim_u - 700.0, 0.0), (v_dim_u - 700.0, 6250.0), (v_dim_u - 700.0, 0.0), 90.0)

    # Horizontal overall & wing dimensions along bottom below GL
    if view_side == "S":
        pen.dim_chain([-450.0, 300.0, 3300.0, 4479.0, 6600.0, 10479.0, 11700.0], -700.0, horizontal=True)
        pen.dim((-450.0, -1350.0), (11700.0, -1350.0), (-450.0, -1350.0), 0.0)
        pen.leader([(1800.0, 3500.0), (450.0, 5600.0), (800.0, 5600.0)], "TERRACOTTA A-FRAME ROOF (59.5°)", align="MIDDLE_LEFT", size_mm=1.6)
        pen.leader([(6000.0, 3920.0), (6600.0, 4950.0)], "CANTILEVER CANOPY +4.050", align="MIDDLE_LEFT", size_mm=1.6)
        pen.leader([(9830.0, 2000.0), (11300.0, 2250.0)], "1794W PIVOT DOOR BAY + PULL", align="MIDDLE_LEFT", size_mm=1.6)
        pen.leader([(7000.0, 1200.0), (11300.0, 1150.0)], "GLASS BALUSTRADE (+1.640)", align="MIDDLE_LEFT", size_mm=1.6)
    elif view_side == "N":
        pen.dim_chain([-10860.0, -10479.0, -9600.0, -7200.0, -6600.0, -5100.0, -4300.0, -3300.0, 450.0], -700.0, horizontal=True)
        pen.dim((-11000.0, -1350.0), (450.0, -1350.0), (-11000.0, -1350.0), 0.0)
        pen.leader([(-8400.0, 3150.0), (-8400.0, 5000.0), (-7900.0, 5000.0)], "NORTH CLERESTORY 2400x700", align="MIDDLE_LEFT", size_mm=1.6)
        pen.leader([(-4700.0, 2150.0), (-5800.0, 1450.0)], "REAR BATH WINDOW W2 800x700", align="MIDDLE_RIGHT", size_mm=1.6)
        pen.leader([(-10300.0, 900.0), (-11500.0, 950.0)], "2000L RAINWATER TANK + PIPE", align="MIDDLE_RIGHT", size_mm=1.6)
    elif view_side == "E":
        pen.dim_chain([-2000.0, 0.0, 1500.0, 2100.0, 4550.0, 7000.0, 8950.0], -700.0, horizontal=True)
        pen.dim((-2700.0, -1350.0), (9450.0, -1350.0), (-2700.0, -1350.0), 0.0)
        pen.leader([(5700.0, 2200.0), (9600.0, 2600.0)], "CHARRED TIMBER CLADDING (100+100)", align="MIDDLE_LEFT", size_mm=1.6)
        pen.leader([(7090.0, 4020.0), (9600.0, 4600.0)], "GUTTER + DOWNPIPE TO 2000L TANK", align="MIDDLE_LEFT", size_mm=1.6)
    else:
        pen.dim_chain([-8950.0, -7000.0, -5300.0, -4000.0, -1500.0, 0.0, 2000.0], -700.0, horizontal=True)
        pen.dim((-9450.0, -1350.0), (2700.0, -1350.0), (-9450.0, -1350.0), 0.0)
        pen.leader([(-4650.0, 2600.0), (-2900.0, 5200.0)], "ROOF WINDOW SKYLIGHT (1300x1210)", align="MIDDLE_LEFT", size_mm=1.6)


def draw_section(pen: Pen, data: dict, view_side: str, cut_coord_m: float, sec_label: str) -> None:
    """Draw 1:50 Building Section sliced directly from 3D B-rep faces + beyond HLR + indicative footings."""
    objs = data["objects"]
    clip_depth = {"S": cut_coord_m * MM, "N": -cut_coord_m * MM, "E": -cut_coord_m * MM, "W": cut_coord_m * MM}[view_side]
    u0, u1 = [v * MM for v in _view_u_bounds_m(view_side)]

    # 1. Cut solids intersecting the exact section plane
    wall_ext_cuts, wall_int_cuts, strc_cuts, roof_cuts, other_cuts = [], [], [], [], []
    for o in objs:
        polys, segs = slice_vertical_mm(o, view_side, cut_coord_m)
        if not polys and not segs:
            continue
        lyr = classify_object(o)
        for seg in segs:
            pen.lines(seg, lyr)
        for p in polys:
            if o["name"] in ("Plinth", "Pavilion_Roof_Slab", "Canopy_Slab", "Canopy_Slab_Rear", "Frame_Fin_West", "Frame_Fin_East", "East_Post", "West_Post", "Corner_Post_NE", "Step"):
                strc_cuts.append(p)
            elif lyr == "A-ROOF" or "Roof_" in o["name"]:
                roof_cuts.append(p)
            elif lyr == "A-WALL-EXT":
                wall_ext_cuts.append(p)
            elif lyr == "A-WALL-INT":
                wall_int_cuts.append(p)
            else:
                other_cuts.append((p, lyr))

    # Hatch and outline all section-cut elements cleanly
    for p_list, layer, pat, sc, col in (
        (wall_ext_cuts, "A-WALL-EXT", "ANSI31", 110.0, 8),
        (wall_int_cuts, "A-WALL-INT", "ANSI31", 130.0, 8),
        (strc_cuts, "A-COLUMN", "AR-CONC", 32.0, 8),
        (roof_cuts, "A-ROOF", "ANSI32", 140.0, 1),
    ):
        u_poly = union(p_list)
        pen.hatch(u_poly, "A-HATCH", pat, scale=sc, color=col)
        pen.outline(u_poly, layer)

    for p, lyr in other_cuts:
        pen.hatch(p, "A-HATCH", "SOLID", color=9)
        pen.outline(p, lyr)

    # 2. Beyond-cut hidden-line geometry clipped against the exact cut plane
    beyond_objs = [(o, "A-ELEVATION" if classify_object(o) in ("A-WALL-EXT", "A-WALL-INT") else classify_object(o), True) for o in objs]
    beyond_lines = project_hidden_lines(beyond_objs, view_side, clip_depth_mm=clip_depth)
    for pA, pB, lyr in beyond_lines:
        if max(pA[0], pB[0]) < u0 - 400.0 or min(pA[0], pB[0]) > u1 + 400.0:
            continue
        pen.line(pA, pB, lyr)

    # 3. Ground datum & STRICTLY LABELED indicative footings (missing structural spec in SKP!)
    pen.line((u0 - 600.0, 0.0), (u1 + 600.0, 0.0), "A-ELEVATION", lineweight=70)
    # Place indicative strip footings under plinth boundary extents from SKP
    if view_side == "S":
        fx_pairs = [(-450.0, 150.0), (4300.0, 4800.0), (10400.0, 11000.0)]
    elif view_side == "W":
        fx_pairs = [(2000.0, 1400.0), (-3000.0, -3400.0), (-6700.0, -6400.0), (-9450.0, -8750.0)]
    else:
        fx_pairs = [(-2000.0, -1400.0), (1800.0, 2250.0), (6750.0, 7250.0)]
    for fa, fb in fx_pairs:
        a0, a1 = min(fa, fb), max(fa, fb)
        foot = Polygon([(a0, 0.0), (a1, 0.0), (a1, -600.0), (a0, -600.0)])
        pen.outline(foot, "A-HIDDEN")
        pen.hatch(foot, "A-HATCH", "AR-CONC", scale=35.0)
    pen.text("INDICATIVE STRIP FOOTINGS ONLY — SOIL & FOUNDATION SPECS NOT IN SKP MODEL", ((u0 + u1) * 0.5, -820.0), 1.6, "A-TEXT")

    _draw_elev_grids(pen, view_side, -300.0, 6950.0)
    _draw_level_column(pen, u1 + 1400.0, include_sub=True)

    # Vertical dimension chains (clean >= 10mm paper spacing; plinth 540mm detailed in D1/D5)
    pen.dim_chain([-600.0, 0.0, 600.0, 3000.0, 3800.0, 4200.0, 5609.0, 6250.0], u0 - 550.0, horizontal=False)
    pen.dim((u0 - 1250.0, 0.0), (u0 - 1250.0, 6250.0), (u0 - 1250.0, 0.0), 90.0)

    # Section-specific space callouts & missing item flags placed clear of geometry lines
    if sec_label == "A-A":
        pen.text("BEDROOM", (2450.0, 2300.0), 2.1, "A-TEXT")
        pen.leader([(3300.0, 5609.0), (4900.0, 5400.0)], "MAX RIDGE +5.609 (5009 CLEAR)", align="MIDDLE_LEFT", size_mm=1.6)
        pen.text("GATHERING / LIVING", (6700.0, 2300.0), 2.1, "A-TEXT")
        pen.leader([(9100.0, 2600.0), (9100.0, 4650.0), (9300.0, 4650.0)], "DINING + PENDANT", align="MIDDLE_LEFT", size_mm=1.6)
        pen.leader([(4550.0, 3450.0), (4900.0, 4650.0)], "D2 DOORWAY 900x2400 (NO LEAF IN SKP)", align="MIDDLE_LEFT", size_mm=1.6)
        pen.leader([(1250.0, 2600.0), (-300.0, 2800.0)], "ROOF WINDOW SLOPED", align="MIDDLE_RIGHT", size_mm=1.6)
        pen.dim((4629.0, 600.0), (4629.0, 3800.0), (5400.0, 600.0), 90.0)  # 3200 clear pavilion height
        pen.dim((3300.0, 600.0), (3300.0, 5609.0), (3700.0, 600.0), 90.0)  # 5009 clear ridge height
        pen.dim_chain([-450.0, 348.0, 3300.0, 4479.0, 10279.0, 11000.0], -1250.0, horizontal=True)
    elif sec_label == "B-B":
        pen.text("PORCH / OUTER LIVING", (-1500.0, 2200.0), 2.0, "A-TEXT")
        pen.leader([(-4800.0, 2000.0), (-4800.0, 4700.0)], "BEDROOM (MAX +5.609)", align="MIDDLE_CENTER", size_mm=1.8)
        pen.text("BATH SHELL (NO FIXTURES)", (-7700.0, 1800.0), 1.8, "A-TEXT")
        pen.leader([(-6550.0, 3500.0), (-6550.0, 6500.0), (-6300.0, 6500.0)], "SOLID PARTITION — BATH DOOR MISSING IN SKP", align="MIDDLE_LEFT", size_mm=1.6)
        pen.dim_chain([-8950.0, -6600.0, -6500.0, -3000.0, 0.0, 2000.0, 2700.0], -1250.0, horizontal=True)
    elif sec_label == "C-C":
        pen.text("SOUTH DECK", (-300.0, 1900.0), 1.9, "A-TEXT")
        pen.text("LIVING / DINING AREA", (4000.0, 2100.0), 2.0, "A-TEXT")
        pen.text("PANTRY", (6450.0, 2100.0), 1.9, "A-TEXT")
        pen.leader([(6900.0, 3150.0), (7600.0, 3250.0)], "NORTH CLERESTORY 2400x700", align="MIDDLE_LEFT", size_mm=1.6)
        pen.text("2000L RWT BEYOND", (8050.0, 1000.0), 1.5, "A-SANITARY")
        pen.dim_chain([-2000.0, 1500.0, 2080.0, 6800.0, 7000.0, 8600.0], -1250.0, horizontal=True)
