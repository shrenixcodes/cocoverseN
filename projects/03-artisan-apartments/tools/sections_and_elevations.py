"""3D B-rep sliced longitudinal/transverse sections and N/S/E/W elevations for APARTSFINAL.skp."""

from __future__ import annotations

from shapely.geometry import Polygon

from drafting import MM, Pen, rect_poly, union
from slicer3d import project_hidden_lines, slice_vertical_mm, view_transform

_KIND_MAP = {
    "wall_ext": ("A-WALL", True),
    "wall_int": ("A-WALL-PARTITION", True),
    "column": ("A-COLUMN", True),
    "slab": ("A-FLOOR", True),
    "roof": ("A-ROOF", True),
    "door": ("A-DOOR", True),
    "window": ("A-WINDOW", False),
    "railing": ("A-DETAIL", False),
    "stair": ("A-STAIR", True),
    "site_wall": ("A-SITE", True),
}


def _collect_proj_objs(objs: list[dict], include_site_wall: bool = True) -> list[tuple[dict, str, bool]]:
    out = []
    for o in objs:
        k = o["kind"]
        if k in ("site_road", "ground_plane"):
            continue
        if k == "site_wall" and not include_site_wall:
            continue
        # Skip sub-80mm window mullions/strips in distant compound elevations to keep drawings crisp
        if k == "window" and "Frame" in o["name"] and max(
            o["bbox_m"][3] - o["bbox_m"][0], o["bbox_m"][4] - o["bbox_m"][1], o["bbox_m"][5] - o["bbox_m"][2]
        ) < 0.8:
            continue
        layer, occ = _KIND_MAP.get(k, ("A-ELEVATION", True))
        out.append((o, layer, occ))
    return out


def _draw_level_datums(pen: Pen, left_u: float, right_u: float, mode: str = "full") -> None:
    pen.line((left_u - pen.paper(8.0), 0.0), (right_u + pen.paper(8.0), 0.0), "A-SITE")
    pen.hatch(rect_poly(left_u - pen.paper(6.0), -350.0, right_u + pen.paper(6.0), 0.0), "A-HATCH", "ANSI31", scale=450.0)

    x_tag = right_u + pen.paper(3.0)
    if mode == "hub":
        levels = [
            (0.0, "NGL / FGL +/-0.000", -3.0),
            (450.0, "HUB PLINTH FFL +0.450", +1.5),
            (3450.0, "SECURITY / FL-1 +3.450", 0.0),
            (5000.0, "HUB ROOF SLAB +5.000", -1.5),
            (5770.0, "SOLAR PV TOP +5.770", +3.0),
            (16050.0, "APART. ROOF TOP +16.050", -2.0),
            (18750.0, "PERGOLA / CORE +18.750", +3.5),
        ]
    else:
        levels = [
            (0.0, "NGL / FGL +/-0.000", -3.0),
            (150.0, "STILT PLINTH FFL +0.150", +1.2),
            (2800.0, "STILT BEAM SOFFIT +2.800", -1.8),
            (3450.0, "FLOOR 1 FFL +3.450", +2.5),
            (6600.0, "FLOOR 2 FFL +6.600", 0.0),
            (9750.0, "FLOOR 3 FFL +9.750", 0.0),
            (12900.0, "FLOOR 4 FFL +12.900", 0.0),
            (16050.0, "MAIN ROOF TOP +16.050", -2.5),
            (17050.0, "PARAPET TOP +17.050", +0.8),
            (18750.0, "PERGOLA / CORE +18.750", +4.5),
        ]
    for z_mm, lbl, dy in levels:
        pen.level_tag(x_tag, z_mm, lbl, side="right", dy_paper_mm=dy)


def draw_elevation(pen: Pen, data: dict, view_side: str) -> None:
    """N/S (1:200) and E/W (1:150) hidden-line elevations of entire complex."""
    objs = data["objects"]
    # For N/S full elevations clip boundary walls if needed? Keep boundary wall on South, omit from blocking North/East/West slabs visually
    segs = project_hidden_lines(_collect_proj_objs(objs, include_site_wall=(view_side == "S")), view_side, clip_depth_mm=None)
    if not segs:
        return
    us = [p[0] for a, b, _ in segs for p in (a, b)]
    min_u, max_u = min(us), max(us)
    for a, b, layer in segs:
        pen.line(a, b, layer)

    # Lightly show tree canopies ONLY inside architectural envelope span + pad bounds away from level tags
    t_min_u, t_max_u = min_u, max_u
    for e in data["entourage"]:
        if e["kind"] == "tree":
            b = e["bbox_m"]
            cx = (-e["center_m"][0] if view_side == "N" else (e["center_m"][0] if view_side == "S" else (e["center_m"][1] if view_side == "E" else -e["center_m"][1]))) * MM
            h_top = b[5] * MM
            h_bot = (b[2] + (b[5] - b[2]) * 0.35) * MM
            r_tr = max(b[3] - b[0], b[4] - b[1]) * 340.0
            if min_u - 5000 <= cx <= max_u + 5000:
                pen.circle((cx, (h_top + h_bot) * 0.5), r_tr, "A-SITE")
                t_min_u = min(t_min_u, cx - r_tr)
                t_max_u = max(t_max_u, cx + r_tr)

    _draw_level_datums(pen, t_min_u, t_max_u, mode="full")

    # Left vertical dims safely clear of trees
    dx = t_min_u - pen.paper(10.0)
    pen.dim((dx + pen.paper(4.0), 0.0), (dx + pen.paper(4.0), 3450.0), (dx, 0.0), 90.0)
    pen.dim((dx + pen.paper(4.0), 3450.0), (dx + pen.paper(4.0), 6600.0), (dx, 3450.0), 90.0)
    pen.dim((dx + pen.paper(4.0), 6600.0), (dx + pen.paper(4.0), 9750.0), (dx, 6600.0), 90.0)
    pen.dim((dx + pen.paper(4.0), 9750.0), (dx + pen.paper(4.0), 12900.0), (dx, 9750.0), 90.0)
    pen.dim((dx + pen.paper(4.0), 12900.0), (dx + pen.paper(4.0), 16050.0), (dx, 12900.0), 90.0)
    pen.dim((dx + pen.paper(4.0), 16050.0), (dx + pen.paper(4.0), 18750.0), (dx, 16050.0), 90.0)
    pen.dim((dx + pen.paper(4.0), 0.0), (dx + pen.paper(4.0), 18750.0), (dx - pen.paper(8.0), 0.0), 90.0)

    if view_side == "S":
        pen.text("SOUTH FRONT: MAIN GATE, SECURITY CABIN, ELEC/STORE, COMMUNITY HUB & BLOCKS A-E BEYOND",
                 (0.0, 20200.0), 1.8, "A-TEXT", "BOTTOM_CENTER")
    elif view_side == "N":
        pen.text("NORTH REAR: BLOCK D, C, B STAIR SLOTS, KITCHEN & BEDROOM WINDOWS + BLOCK A/E",
                 (0.0, 20200.0), 1.8, "A-TEXT", "BOTTOM_CENTER")
    elif view_side == "E":
        pen.text("EAST ELEVATION: BLOCK E FRONT / BLOCK D SIDE / MULTIPURPOSE HALL & VISITOR ZONE",
                 (0.0, 20200.0), 1.8, "A-TEXT", "BOTTOM_CENTER")
    elif view_side == "W":
        pen.text("WEST ELEVATION: BLOCK A FRONT / BLOCK B SIDE / COMMUNITY ROOM & ELEC. ROOM",
                 (0.0, 20200.0), 1.8, "A-TEXT", "BOTTOM_CENTER")


def draw_section(pen: Pen, data: dict, view_side: str, coord_m: float, title_tag: str,
                 u_crop_mm: tuple[float, float] | None = None) -> None:
    """B-rep sliced section view with background hidden-line projection clipped cleanly behind plane."""
    objs = data["objects"]
    clip_mm = (-coord_m * MM) if view_side in ("N", "E") else (coord_m * MM)

    sub_objs = []
    for o in objs:
        if o["kind"] in ("site_road", "ground_plane", "site_wall"):
            continue
        if u_crop_mm is not None:
            b = o["bbox_m"]
            u0, _, _ = view_transform(view_side, (b[0], b[1], b[2]))
            u1, _, _ = view_transform(view_side, (b[3], b[4], b[5]))
            if max(u0, u1) < u_crop_mm[0] - 800 or min(u0, u1) > u_crop_mm[1] + 800:
                continue
        sub_objs.append(o)

    bg_segs = project_hidden_lines(_collect_proj_objs(sub_objs, include_site_wall=False), view_side, clip_depth_mm=clip_mm)
    for a, b, layer in bg_segs:
        if u_crop_mm is not None and (max(a[0], b[0]) < u_crop_mm[0] or min(a[0], b[0]) > u_crop_mm[1]):
            continue
        pen.line(a, b, layer)

    poche_wall, poche_int, poche_slab, poche_roof = [], [], [], []
    for o in sub_objs:
        polys, segs = slice_vertical_mm(o, view_side, coord_m)
        if u_crop_mm is not None:
            cb = rect_poly(u_crop_mm[0], -1000, u_crop_mm[1], 22000)
            polys = [p.intersection(cb) for p in polys if not p.intersection(cb).is_empty]
        k = o["kind"]
        if k in ("wall_ext", "column"):
            poche_wall.extend(polys)
        elif k == "wall_int":
            poche_int.extend(polys)
        elif k in ("slab", "stair"):
            poche_slab.extend(polys)
        elif k == "roof":
            poche_roof.extend(polys)
        elif k in ("door", "window", "railing"):
            for p in polys:
                pen.outline(p, "A-DOOR" if k == "door" else "A-WINDOW")
        for s in segs:
            pen.lines(s, "A-WALL")

    wu = union(poche_wall)
    pen.hatch(wu, "A-HATCH", "SOLID", color=7)
    pen.outline(wu, "A-WALL")
    wiu = union(poche_int)
    pen.hatch(wiu, "A-HATCH", "ANSI31", scale=120.0)
    pen.outline(wiu, "A-WALL-PARTITION")
    su = union(poche_slab)
    pen.hatch(su, "A-HATCH", "SOLID", color=8)
    pen.outline(su, "A-FLOOR")
    ru = union(poche_roof)
    pen.hatch(ru, "A-HATCH", "ANSI31", scale=180.0)
    pen.outline(ru, "A-ROOF")

    # Determine U bounds + indicative strip footing below ground
    all_u = [p[0] for a, b, _ in bg_segs for p in (a, b)]
    for p in list(poche_wall) + list(poche_slab):
        if hasattr(p, "bounds"):
            all_u.extend([p.bounds[0], p.bounds[2]])
    left_u, right_u = u_crop_mm if u_crop_mm is not None else (min(all_u), max(all_u))
    pen.rect(left_u, -450.0, right_u, 0.0, "A-HIDDEN")
    pen.text("INDICATIVE SUB-GRADE FOOTINGS (NOT MODELED IN SKP)", ((left_u + right_u) * 0.5, -620.0), 1.5, "A-SECTION", "TOP_CENTER")

    _draw_level_datums(pen, left_u, right_u, mode="hub" if title_tag == "L2-L2" else "full")

    # Left vertical dims
    dx = left_u - pen.paper(10.0)
    pen.dim((dx + pen.paper(4.0), 0.0), (dx + pen.paper(4.0), 3450.0), (dx, 0.0), 90.0)
    pen.dim((dx + pen.paper(4.0), 3450.0), (dx + pen.paper(4.0), 16050.0), (dx, 3450.0), 90.0)
    pen.dim((dx + pen.paper(4.0), 16050.0), (dx + pen.paper(4.0), 18750.0), (dx, 16050.0), 90.0)
    pen.dim((dx + pen.paper(4.0), 0.0), (dx + pen.paper(4.0), 18750.0), (dx - pen.paper(8.0), 0.0), 90.0)

    if title_tag == "L1-L1":
        pen.text("BLOCK B (8x2BHK)", (-27.0 * MM, 20000.0), 1.8, "A-TEXT", "BOTTOM_CENTER")
        pen.text("BLOCK C (CORE VOID: NO STAIRS IN SKP)", (0.0, 20000.0), 1.8, "A-SECTION", "BOTTOM_CENTER")
        pen.text("BLOCK D (8x2BHK)", (27.0 * MM, 20000.0), 1.8, "A-TEXT", "BOTTOM_CENTER")
    elif title_tag == "L2-L2":
        pen.text("COMMUNITY ROOM (-8.8m)", (-8.8 * MM, 7200.0), 1.65, "A-TEXT", "BOTTOM_CENTER")
        pen.text("GATEWAY", (0.0, 7200.0), 1.65, "A-TEXT", "BOTTOM_CENTER")
        pen.text("MULTIPURPOSE HALL (+8.8m)", (8.8 * MM, 7200.0), 1.65, "A-TEXT", "BOTTOM_CENTER")
        pen.text("BLOCK D & E BEYOND", (32.0 * MM, 19800.0), 1.65, "A-TEXT", "BOTTOM_CENTER")
    elif title_tag == "T1-T1":
        pen.text("MULTIPURPOSE HALL", (-23.5 * MM, 7200.0), 1.65, "A-TEXT", "BOTTOM_CENTER")
        pen.text("CENTRAL PLAZA", (0.0, 11800.0), 1.65, "A-SITE", "BOTTOM_CENTER")
        pen.text("BLOCK C APARTMENT WING", (20.5 * MM, 19800.0), 1.8, "A-TEXT", "BOTTOM_CENTER")
    elif title_tag == "T2-T2":
        pen.text("PLAY AREA / PLAZA", (-9.5 * MM, 4000.0), 1.65, "A-SITE", "BOTTOM_CENTER")
        pen.text("BLOCK B CORE SECTION", (20.2 * MM, 19800.0), 1.75, "A-TEXT", "BOTTOM_CENTER")
    elif title_tag == "BLOCK-C-100":
        pen.text("UNPARTITIONED FLOORS L1-L4 (H=3.15m F-F, CLEAR 2.95m)", (20.6 * MM, 19800.0), 1.75, "A-TEXT", "BOTTOM_CENTER")
        pen.dim((14.6 * MM, 0.0), (16.0 * MM, 0.0), (14.6 * MM, -1200.0))
        pen.dim((16.0 * MM, 0.0), (17.6 * MM, 0.0), (16.0 * MM, -1200.0))
        pen.dim((17.6 * MM, 0.0), (21.5 * MM, 0.0), (17.6 * MM, -1200.0))
        pen.dim((21.5 * MM, 0.0), (25.2 * MM, 0.0), (21.5 * MM, -1200.0))
