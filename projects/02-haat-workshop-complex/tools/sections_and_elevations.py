"""3D B-rep sliced longitudinal/transverse sections and hidden-line N/S/E/W elevations."""

from __future__ import annotations

from shapely.geometry import Polygon

from drafting import MM, Pen, rect_poly, union
from slicer3d import project_hidden_lines, slice_vertical_mm, view_transform

_KIND_MAP = {
    "wall_panel": ("A-WALL", True),
    "jali_screen": ("A-WALL-PARTITION", False),
    "jali_stray": ("A-DETAIL", False),
    "column": ("A-COLUMN", True),
    "beam_purlin": ("A-COLUMN", True),
    "pier": ("A-COLUMN", True),
    "stair_tread": ("A-STAIR", True),
    "stair_stringer": ("A-STAIR", True),
    "walkway_deck": ("A-FLOOR", True),
    "shop_deck": ("A-FLOOR", True),
    "roof_sheet": ("A-ROOF", True),
    "roof_fascia": ("A-ROOF", True),
    "site_bench": ("A-SITE", True),
}


def _collect_proj_objs(objs: list[dict], include_stray: bool = True) -> list[tuple[dict, str, bool]]:
    out = []
    for o in objs:
        k = o["kind"]
        if k == "jali_stray" and not include_stray:
            continue
        layer, is_occ = _KIND_MAP.get(k, ("A-ELEVATION", True))
        out.append((o, layer, is_occ))
    return out


def _draw_backdrop_2d(pen: Pen, data: dict, view_side: str, u_limit: tuple[float, float] | None = None) -> float:
    """Draw convex hull outlines for Maple_tree and Sumele backdrop figure, returning max u reached."""
    hull_key = "hull_xz" if view_side in ("S", "N") else "hull_yz"
    max_u = -1e9
    for bd in data["landscape_and_figures"]:
        pts_raw = bd.get(hull_key) or []
        if not pts_raw:
            continue
        pts_uv = []
        for a, z in pts_raw:
            u = (-a if view_side in ("N", "W") else a) * MM
            if u_limit is not None and not (u_limit[0] <= u <= u_limit[1]):
                continue
            pts_uv.append((u, z * MM))
        if len(pts_uv) >= 3:
            max_u = max(max_u, max(p[0] for p in pts_uv))
            pen.pline(pts_uv, "A-SITE", close=True)
            cx = sum(p[0] for p in pts_uv) / len(pts_uv)
            top_z = max(p[1] for p in pts_uv)
            if bd["kind"] == "maple_tree":
                pen.text("MAPLE TREE (+12.12m rel)", (cx, top_z + pen.paper(1.5)), 1.5, "A-SITE", "BOTTOM_CENTER")
    return max_u


def _draw_level_datum_stack(pen: Pen, left_u: float, right_u: float, include_opening_base: bool = False) -> None:
    """Draw horizontal FGL datum bar and non-overlapping staggered right-side level tags."""
    pen.line((left_u - pen.paper(8.0), 0.0), (right_u + pen.paper(8.0), 0.0), "A-SITE")
    pen.hatch(rect_poly(left_u - pen.paper(6.0), -220.0, right_u + pen.paper(6.0), 0.0), "A-HATCH", "ANSI31", scale=220.0)

    x_tag = right_u + pen.paper(3.0)
    levels = [
        (0.0, "FGL / PIER BASE +/-0.000 (-0.500 SKP)", -3.5),
        (500.0, "DECK SOFFIT +0.500", +0.5),
        (640.0, "WALKWAY & SHOP FFL +0.640", +4.5),
        (1640.0, "JALI SCREEN TOP +1.640", +1.5 if not include_opening_base else -1.5),
        (3542.0, "EAVE BARGE TIP +3.542", -3.5),
        (4181.0, "OUTER EAVE POST TOP +4.181", +1.5),
        (6747.0, "WALKWAY CANOPY +6.747", -5.5),
        (6909.0, "ROOF RIDGE PEAK +6.909", +4.5),
    ]
    if include_opening_base:
        levels.append((1740.0, "S-12/16 PANEL BASE +1.740", +4.5))
    for z_mm, lbl, dy_mm in levels:
        pen.level_tag(x_tag, z_mm, lbl, side="right", dy_paper_mm=dy_mm)


def draw_elevation(pen: Pen, data: dict, view_side: str) -> None:
    """Project hidden-line 3D view for North (N), South (S), East (E), or West (W) at 1:100."""
    objs = data["objects"]
    segs = project_hidden_lines(_collect_proj_objs(objs, include_stray=True), view_side, clip_depth_mm=None)
    if not segs:
        return
    us = [p[0] for a, b, _ in segs for p in (a, b)]
    min_u, max_u = min(us), max(us)

    # Render Jali rectangles lightly hatched behind linework
    for o in objs:
        if o["kind"] in ("jali_screen", "jali_stray"):
            b = o["bbox_m"]
            # Check visibility when parallel to viewing projection plane (dx small for E/W, dy small for N/S)
            is_ew = view_side in ("E", "W")
            span = (b[3] - b[0]) if is_ew else (b[4] - b[1])
            if span < 0.08:
                u0, z0, _ = view_transform(view_side, (b[0], b[1], b[2]))
                u1, z1, _ = view_transform(view_side, (b[3], b[4], b[5]))
                if abs(u1 - u0) > 100 and abs(z1 - z0) > 100:
                    pen.hatch(rect_poly(min(u0, u1), min(z0, z1), max(u0, u1), max(z0, z1)),
                              "A-HATCH", "ANSI37", scale=260.0)

    for a, b, layer in segs:
        pen.line(a, b, layer)

    bd_max_u = _draw_backdrop_2d(pen, data, view_side)
    _draw_level_datum_stack(pen, min_u, max(max_u, bd_max_u), include_opening_base=(view_side == "N"))

    # Height dimension chain on far left (cleanly clear of level tags)
    dx_dim = min_u - pen.paper(10.0)
    pen.dim((dx_dim + pen.paper(4.0), 0.0), (dx_dim + pen.paper(4.0), 640.0), (dx_dim, 0.0), 90.0)
    pen.dim((dx_dim + pen.paper(4.0), 640.0), (dx_dim + pen.paper(4.0), 4181.0), (dx_dim, 640.0), 90.0)
    pen.dim((dx_dim + pen.paper(4.0), 4181.0), (dx_dim + pen.paper(4.0), 6909.0), (dx_dim, 4181.0), 90.0)
    pen.dim((dx_dim + pen.paper(4.0), 0.0), (dx_dim + pen.paper(4.0), 6909.0), (dx_dim - pen.paper(7.5), 0.0), 90.0)

    # View-specific annotations
    if view_side == "N":
        for x_s12_16, lbl in ((-33.09 * MM, "S-12 OPEN JALI"), (-25.0 * MM, "S-16 OPEN JALI")):
            # Approximate North view X = -world_X
            pass
        # Exact callouts in North view (u = -world_x)
        pen.leader([(-33.1 * MM, 1150.0), (-33.1 * MM, 8200.0)],
                   "S-12 & S-16 NORTH GABLES: OPEN BEHIND JALI (+0.64..+1.74m)", "MIDDLE_LEFT", 1.65)
        pen.leader([(-7.5 * MM, 1150.0), (-7.5 * MM, 8200.0)],
                   "4x STRAY JALI SCREENS @ Y=+49.39m (DISCONNECTED)", "MIDDLE_RIGHT", 1.65)
    elif view_side in ("E", "W"):
        pen.leader([(49.39 * MM * (1 if view_side == "E" else -1), 1150.0),
                    (49.39 * MM * (1 if view_side == "E" else -1), 5200.0)],
                   "STRAY JALI @ Y=+49.39m (DISCONNECTED)", "MIDDLE_LEFT" if view_side == "W" else "MIDDLE_RIGHT", 1.6)
    elif view_side == "S":
        pen.text("SOUTH COURTYARD ENTRY STAIRS (WEST + EAST SPINES)", (19.44 * MM, -1100.0), 1.8, "A-TEXT", "TOP_CENTER")


def draw_section(pen: Pen, data: dict, view_side: str, coord_m: float, title_tag: str,
                 x_crop_mm: tuple[float, float] | None = None, include_footings: bool = True) -> None:
    """B-rep sliced section view with background hidden-line projection clipped cleanly behind plane."""
    objs = data["objects"]
    clip_mm = (-coord_m * MM) if view_side in ("N", "E") else (coord_m * MM)

    # 1. Background visible geometry strictly behind cutting plane
    # Optionally pre-filter objects outside horizontal crop to accelerate enlarged 1:50 slices
    sub_objs = []
    for o in objs:
        if x_crop_mm is not None:
            b = o["bbox_m"]
            u0, _, _ = view_transform(view_side, (b[0], b[1], b[2]))
            u1, _, _ = view_transform(view_side, (b[3], b[4], b[5]))
            if max(u0, u1) < x_crop_mm[0] - 500 or min(u0, u1) > x_crop_mm[1] + 500:
                continue
        sub_objs.append(o)

    bg_segs = project_hidden_lines(_collect_proj_objs(sub_objs, include_stray=False), view_side, clip_depth_mm=clip_mm)
    for a, b, layer in bg_segs:
        if x_crop_mm is not None:
            if max(a[0], b[0]) < x_crop_mm[0] or min(a[0], b[0]) > x_crop_mm[1]:
                continue
        pen.line(a, b, layer)

    # 2. Exact analytic section slices through the cutting plane
    poche_struct: list[Polygon] = []
    poche_roof: list[Polygon] = []
    poche_jali: list[Polygon] = []
    wall_lines = []

    for o in sub_objs:
        polys, segs = slice_vertical_mm(o, view_side, coord_m)
        if x_crop_mm is not None:
            cb = rect_poly(x_crop_mm[0], -2000, x_crop_mm[1], 14000)
            polys = [p.intersection(cb) for p in polys if not p.intersection(cb).is_empty]
        k = o["kind"]
        if k in ("column", "pier", "beam_purlin", "walkway_deck", "shop_deck", "stair_tread", "stair_stringer"):
            poche_struct.extend(polys)
            for s in segs:
                pen.lines(s, "A-WALL")
        elif k in ("roof_sheet", "roof_fascia"):
            poche_roof.extend(polys)
            for s in segs:
                pen.lines(s, "A-ROOF")
        elif k == "jali_screen":
            poche_jali.extend(polys)
            for s in segs:
                pen.lines(s, "A-WALL-PARTITION")
        elif k == "wall_panel":
            wall_lines.extend(segs)
            for p in polys:
                pen.outline(p, "A-WALL")

    su = union(poche_struct)
    pen.hatch(su, "A-HATCH", "SOLID", color=7)
    pen.outline(su, "A-WALL")

    ru = union(poche_roof)
    pen.hatch(ru, "A-HATCH", "ANSI31", scale=120.0)
    pen.outline(ru, "A-ROOF")

    ju = union(poche_jali)
    pen.hatch(ju, "A-HATCH", "ANSI37", scale=100.0)
    pen.outline(ju, "A-WALL-PARTITION")

    for s in wall_lines:
        pen.lines(s, "A-WALL")

    # 3. Indicative Footings (dotted beneath piers in cut plane, explicitly flagged NOT IN SKP)
    if include_footings:
        pier_xs: list[float] = []
        for o in sub_objs:
            if o["kind"] == "pier":
                b = o["bbox_m"]
                c_ok = (b[1] <= coord_m <= b[4]) if view_side in ("S", "N") else (b[0] <= coord_m <= b[3])
                if c_ok:
                    u0, _, _ = view_transform(view_side, ((b[0] + b[3]) * 0.5, (b[1] + b[4]) * 0.5, 0.0))
                    if x_crop_mm is None or (x_crop_mm[0] <= u0 <= x_crop_mm[1]):
                        pier_xs.append(u0)
        pier_xs = sorted(set(round(x, 1) for x in pier_xs))
        for px in pier_xs:
            pen.rect(px - 225, -450, px + 225, 0, "A-HIDDEN")
        if pier_xs:
            pen.leader([(pier_xs[0], -350), (pier_xs[0] - pen.paper(12.0), -1100)],
                       "INDICATIVE PAD FOOTING (NO FOUNDATION IN SKP)", "MIDDLE_RIGHT", 1.55)

    # Determine U bounds for datums & dims
    all_u = [p[0] for a, b, _ in bg_segs for p in (a, b)]
    for p in list(poche_struct) + list(poche_roof):
        if hasattr(p, "bounds"):
            all_u.extend([p.bounds[0], p.bounds[2]])
    if x_crop_mm is not None:
        left_u, right_u = x_crop_mm
    else:
        left_u = min(all_u) if all_u else 0.0
        right_u = max(all_u) if all_u else 35000.0

    bd_max_u = _draw_backdrop_2d(pen, data, view_side) if x_crop_mm is None else right_u
    _draw_level_datum_stack(pen, left_u, max(right_u, bd_max_u), include_opening_base=False)

    dx_dim = left_u - pen.paper(10.0)
    pen.dim((dx_dim + pen.paper(4.0), 0.0), (dx_dim + pen.paper(4.0), 640.0), (dx_dim, 0.0), 90.0)
    pen.dim((dx_dim + pen.paper(4.0), 640.0), (dx_dim + pen.paper(4.0), 4181.0), (dx_dim, 640.0), 90.0)
    pen.dim((dx_dim + pen.paper(4.0), 4181.0), (dx_dim + pen.paper(4.0), 6909.0), (dx_dim, 4181.0), 90.0)
    pen.dim((dx_dim + pen.paper(4.0), 0.0), (dx_dim + pen.paper(4.0), 6909.0), (dx_dim - pen.paper(7.5), 0.0), 90.0)

    # Vertical/horizontal structural callouts specific to each cut (cleanly clear of cut lines!)
    if title_tag == "L1-L1":
        pen.text("WEST BOARDWALK +0.640m FFL (LOOKING WEST PAST OPEN FRONTAGES)", (21.0 * MM, 7600.0), 1.65, "A-TEXT", "BOTTOM_CENTER")
        pen.dim((-1.5 * MM, 0.0), (0.0, 0.0), (-1.5 * MM, -900.0))
        pen.dim((0.0, 640.0), (44.052 * MM, 640.0), (0.0, -900.0))
    elif title_tag == "L2-L2":
        pen.text("CUT THROUGH WEST SHOP BAYS S-01..S-06 (X=5.800m)", (21.0 * MM, 7600.0), 1.65, "A-TEXT", "BOTTOM_CENTER")
        pen.leader([(9.25 * MM, 1250.0), (14.5 * MM, 2800.0)],
                   "DOUBLE JALI PARTITIONS + 100mm GAP", "MIDDLE_LEFT", 1.55)
        pen.leader([(5.4 * MM, 5540.0), (2.2 * MM, 7600.0)],
                   "LONGITUDINAL PURLINS + 0mm ROOF SHEET BEYOND", "MIDDLE_RIGHT", 1.55)
    elif title_tag == "T1-T1":
        pen.text("SW PAVILION (S-01 / BOARDWALK / S-03)", (9.812 * MM, 7400.0), 1.8, "A-TEXT", "BOTTOM_CENTER")
        pen.text("SOUTH COURTYARD", (19.436 * MM, 1600.0), 1.8, "A-SITE", "BOTTOM_CENTER")
        pen.text("SE PAVILION (S-09 / BOARDWALK / S-11)", (29.060 * MM, 7400.0), 1.8, "A-TEXT", "BOTTOM_CENTER")
        pen.dim((4.031 * MM, 0.0), (7.531 * MM, 0.0), (4.031 * MM, -1000.0))
        pen.dim((7.531 * MM, 0.0), (12.094 * MM, 0.0), (7.531 * MM, -1000.0))
        pen.dim((12.094 * MM, 0.0), (15.594 * MM, 0.0), (12.094 * MM, -1000.0))
        pen.dim((15.594 * MM, 0.0), (23.278 * MM, 0.0), (15.594 * MM, -1000.0))
        pen.dim((23.278 * MM, 0.0), (34.841 * MM, 0.0), (23.278 * MM, -1000.0))
    elif title_tag == "T2-T2":
        pen.text("CENTRAL CROSS-BRIDGE (+0.640m FFL, 14.684m CLEAR SPAN)", (19.436 * MM, 1200.0), 1.8, "A-TEXT", "BOTTOM_CENTER")
        pen.text("COURTYARD STAIR FLIGHT BEYOND (5T x 300/150)", (19.436 * MM, 2800.0), 1.65, "A-STAIR", "BOTTOM_CENTER")
    elif title_tag == "SW-SECTION-150":
        pen.text("TYPICAL TRIPLE-ROOF PAVILION BAY (PITCHED WINGS 37.8 deg + FLAT ARCADE CANOPY +6.75m)",
                 (9.812 * MM, 7550.0), 1.8, "A-ROOF", "BOTTOM_CENTER")
        pen.dim((3.280 * MM, 0.0), (4.031 * MM, 0.0), (3.280 * MM, -850.0))
        pen.dim((4.031 * MM, 0.0), (7.531 * MM, 0.0), (4.031 * MM, -850.0))
        pen.dim((7.531 * MM, 0.0), (12.094 * MM, 0.0), (7.531 * MM, -850.0))
        pen.dim((12.094 * MM, 0.0), (15.594 * MM, 0.0), (12.094 * MM, -850.0))
        pen.dim((15.594 * MM, 0.0), (16.340 * MM, 0.0), (15.594 * MM, -850.0))
