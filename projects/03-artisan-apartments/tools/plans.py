"""Architect-grade 2D site, complex, stilt, typical floor, enlarged 2BHK, Community Hub & roof plans."""

from __future__ import annotations

from shapely.geometry import LineString, Polygon

from drafting import MM, Pen, rect_poly, union
from slicer3d import slice_horizontal_mm


def _draw_north_arrow(pen: Pen, cx: float, cy: float, radius_mm: float = 8.0) -> None:
    r = pen.paper(radius_mm)
    pen.circle((cx, cy), r, "A-TEXT")
    pen.line((cx, cy - r * 1.2), (cx, cy + r * 1.35), "A-TEXT")
    pen.pline([(cx - r * 0.45, cy + r * 0.25), (cx, cy + r * 1.35), (cx + r * 0.45, cy + r * 0.25)], "A-TEXT", close=True)
    pen.hatch(Polygon([(cx, cy + r * 1.35), (cx, cy + r * 0.25), (cx + r * 0.45, cy + r * 0.25)]), "A-TEXT", "SOLID", color=7)
    pen.text("N", (cx, cy + r * 1.7), 2.3, "A-TEXT", "BOTTOM_CENTER")


def _draw_entourage_plan(pen: Pen, data: dict, xlim: tuple[float, float] | None = None,
                         ylim: tuple[float, float] | None = None) -> None:
    for e in data["entourage"]:
        cx, cy = e["center_m"][0], e["center_m"][1]
        if xlim and not (xlim[0] <= cx <= xlim[1]):
            continue
        if ylim and not (ylim[0] <= cy <= ylim[1]):
            continue
        b = e["bbox_m"]
        k = e["kind"]
        if k in ("tree", "shrub"):
            pts = e.get("hull_xy") or []
            if len(pts) >= 3:
                pen.pline([(p[0] * MM, p[1] * MM) for p in pts], "A-SITE", close=True)
            if k == "tree":
                pen.circle((cx * MM, cy * MM), 260.0, "A-SITE")
        elif k in ("car", "bench"):
            pts = e.get("hull_xy") or []
            if len(pts) >= 3:
                pen.pline([(p[0] * MM, p[1] * MM) for p in pts], "A-SITE", close=True)
            else:
                pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-SITE")
        elif k == "lamp":
            pen.circle((cx * MM, cy * MM), 240.0, "A-SITE")


def draw_site_plan(pen: Pen, data: dict) -> None:
    """A-002 Left (1:500): Full 124.68 x 82.79m Compound Site Plan + Public Road Approach."""
    objs = data["objects"]
    # 1. Roads, perimeter drives, parking bays, walkways, plaza & boundary wall
    for o in objs:
        k = o["kind"]
        b = o["bbox_m"]
        if k == "site_road":
            # Clip outer 160m wide roads cleanly to +/-72m around compound
            x0, y0 = max(-70.0, b[0]) * MM, max(-56.0, b[1]) * MM
            x1, y1 = min(70.0, b[3]) * MM, min(42.0, b[4]) * MM
            if x1 > x0 and y1 > y0:
                pen.rect(x0, y0, x1, y1, "A-SITE")
        elif k in ("site_wall", "door") and o["block_id"] == "Boundary_Wall_and_Gate":
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-WALL")
        elif k == "column" and o["block_id"] == "Boundary_Wall_and_Gate":
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-COLUMN")
        elif k == "roof" and "Roof" in o["name"]:
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-ROOF")
        elif o["block_id"] in ("Childrens_Play_Area", "Community_Kitchen_Garden", "Central_Plaza"):
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-SITE")

    # Fill block roof outlines cleanly + bold label clearly outside roof lines
    for bm in data["blocks"]:
        b = bm["bbox_m"]
        pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-WALL")
        pen.hatch(rect_poly(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM), "A-HATCH", "ANSI31", scale=950.0)
        cx = (b[0] + b[3]) * 500.0
        lbl_y = (b[4] + 1.2) * MM if bm["block_id"] in ("Block_B", "Block_C", "Block_D") else (b[1] - 1.5) * MM
        pen.text(f"{bm['block_id'].upper()} G(S)+4", (cx, lbl_y), 1.65, "A-TEXT", "BOTTOM_CENTER" if bm["block_id"] in ("Block_B", "Block_C", "Block_D") else "TOP_CENTER")

    # Community Hub footprints
    hub_labels = [
        ("Security_Cabin_20sqm", (9.5, -41.4), "SECURITY (20m2)"),
        ("Electrical_Room_30sqm_and_Common_Storage_50sqm", (-12.7, -39.9), "ELEC / STORE (80m2)"),
        ("Community_Room_and_Childrens_Room", (-8.8, -23.5), "COMM. / CHILD ROOM"),
        ("Multipurpose_Hall_Laundry_Toilets", (8.8, -23.5), "HALL / LAUNDRY"),
    ]
    for bid, (lx, ly), txt in hub_labels:
        sub = [o for o in objs if o["block_id"] == bid and o["kind"] in ("wall_ext", "roof")]
        x0 = min(o["bbox_m"][0] for o in sub) * MM
        x1 = max(o["bbox_m"][3] for o in sub) * MM
        y0 = min(o["bbox_m"][1] for o in sub) * MM
        y1 = max(o["bbox_m"][4] for o in sub) * MM
        pen.rect(x0, y0, x1, y1, "A-WALL")
        pen.text(txt, (lx * MM, ly * MM), 1.6, "A-TEXT", "MIDDLE_CENTER")

    _draw_entourage_plan(pen, data, xlim=(-68, 68), ylim=(-54, 41))

    # Key site zone labels
    pen.text("PUBLIC ROAD (W=8.0m)", (0.0, -52.0 * MM), 2.2, "A-TEXT", "MIDDLE_CENTER")
    pen.text("MAIN GATE (10.6m) & ENTRY ROAD", (0.0, -45.5 * MM), 1.7, "A-DOOR", "MIDDLE_CENTER")
    pen.text("VISITOR PARKING (10 BAYS)", (32.5 * MM, -38.5 * MM), 1.6, "A-SITE", "MIDDLE_CENTER")
    pen.text("PERIMETER DRIVE (W=6.0-7.8m)", (0.0, 29.0 * MM), 1.9, "A-SITE", "MIDDLE_CENTER")
    pen.text("CENTRAL PLAZA (18x18m)", (0.0, -6.5 * MM), 1.7, "A-SITE", "MIDDLE_CENTER")
    pen.text("PLAY AREA", (-24.5 * MM, -14.8 * MM), 1.5, "A-SITE", "TOP_CENTER")
    pen.text("KITCHEN GARDEN", (33.1 * MM, -27.8 * MM), 1.5, "A-SITE", "TOP_CENTER")

    # Compound overall & setback dimensions
    pen.dim((-62.34 * MM, -44.45 * MM), (62.34 * MM, -44.45 * MM), (-62.34 * MM, -60.5 * MM))
    pen.dim((-62.34 * MM, 38.34 * MM), (-49.50 * MM, 38.34 * MM), (-62.34 * MM, 44.0 * MM))
    pen.dim((-49.50 * MM, 38.34 * MM), (49.50 * MM, 38.34 * MM), (-49.50 * MM, 44.0 * MM))
    pen.dim((49.50 * MM, 38.34 * MM), (62.34 * MM, 38.34 * MM), (49.50 * MM, 44.0 * MM))
    pen.dim((62.34 * MM, -44.45 * MM), (62.34 * MM, 38.34 * MM), (71.5 * MM, -44.45 * MM), 90.0)
    _draw_north_arrow(pen, 66.0 * MM, 44.0 * MM, 6.5)


def draw_courtyard_and_hub_plan(pen: Pen, data: dict) -> None:
    """A-002 Right (1:250): Enlarged Central Courtyard, Play Area, Garden & Community Hub Zone."""
    xlim, ylim = (-32.0, 41.0), (-45.5, 13.5)
    for o in data["objects"]:
        b = o["bbox_m"]
        if b[3] < xlim[0] or b[0] > xlim[1] or b[4] < ylim[0] or b[1] > ylim[1]:
            continue
        k = o["kind"]
        if k == "site_road":
            x0, y0 = max(xlim[0], b[0]) * MM, max(ylim[0], b[1]) * MM
            x1, y1 = min(xlim[1], b[3]) * MM, min(ylim[1], b[4]) * MM
            if x1 > x0 and y1 > y0:
                pen.rect(x0, y0, x1, y1, "A-SITE")
        elif k in ("wall_ext", "site_wall", "column") and o["block_id"] not in ("Block_A", "Block_B", "Block_C", "Block_D", "Block_E"):
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-WALL" if k == "wall_ext" else "A-COLUMN")
        elif k in ("door", "window", "stair", "roof") and o["block_id"] in (
            "Security_Cabin_20sqm", "Electrical_Room_30sqm_and_Common_Storage_50sqm",
            "Multipurpose_Hall_Laundry_Toilets", "Community_Room_and_Childrens_Room",
            "Gateway_and_Verandah_Pergola", "Childrens_Play_Area", "Community_Kitchen_Garden",
        ):
            layer = "A-DOOR" if k == "door" else ("A-WINDOW" if k == "window" else ("A-STAIR" if k == "stair" else "A-HIDDEN"))
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, layer)

    _draw_entourage_plan(pen, data, xlim=xlim, ylim=ylim)
    pen.text("CENTRAL PLAZA (18.0 x 18.0m)", (0.0, -7.8 * MM), 1.8, "A-TEXT", "MIDDLE_CENTER")
    pen.text("CHILDREN'S PLAY AREA (11 x 7m)", (-24.5 * MM, -14.2 * MM), 1.6, "A-SITE", "TOP_CENTER")
    pen.text("KITCHEN GARDEN (6 RAISED BEDS)", (33.1 * MM, -27.6 * MM), 1.6, "A-SITE", "TOP_CENTER")
    pen.text("GATEWAY PERGOLA VERANDAH", (0.0, -14.5 * MM), 1.6, "A-TEXT", "MIDDLE_CENTER")
    pen.text("COMMUNITY & CHILD. ROOM", (-8.7 * MM, -23.5 * MM), 1.7, "A-TEXT", "MIDDLE_CENTER")
    pen.text("MULTIPURPOSE HALL / TOILETS", (8.7 * MM, -23.5 * MM), 1.7, "A-TEXT", "MIDDLE_CENTER")
    pen.text("ELEC / STORAGE (80m2)", (-12.7 * MM, -39.9 * MM), 1.6, "A-TEXT", "MIDDLE_CENTER")
    pen.text("SECURITY (20m2)", (9.5 * MM, -41.4 * MM), 1.5, "A-TEXT", "MIDDLE_CENTER")
    pen.text("VISITOR PARKING (25 x 5m)", (31.0 * MM, -38.5 * MM), 1.6, "A-SITE", "MIDDLE_CENTER")
    pen.dim((-9.0 * MM, -9.0 * MM), (9.0 * MM, -9.0 * MM), (-9.0 * MM, -10.8 * MM))
    pen.dim((-15.0 * MM, -30.5 * MM), (15.0 * MM, -30.5 * MM), (-15.0 * MM, -33.0 * MM))


def draw_overall_complex_floor_plan(pen: Pen, data: dict) -> None:
    """A-003 (1:200): Complete Architectural Floor Plan (Blocks A-E @ L1 +4.65m + Community Hub @ +1.95m)."""
    objs = data["objects"]
    # Ground/Courtyard paved surfaces lightly drawn
    for o in objs:
        b = o["bbox_m"]
        if o["kind"] == "site_road" and -58 <= b[0] and b[3] <= 58 and -44 <= b[1] and b[4] <= 34:
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-SITE")
        elif o["kind"] == "slab":
            # Stilt canopy, Level 1 slab & balcony outlines, community plinths
            if (o["block_id"] and o["block_id"].startswith("Block_") and abs(b[2] - 3.25) < 0.2) or (
                o["block_id"] and not o["block_id"].startswith("Block_")
            ):
                pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-FLOOR")

    # Slice Apartment Blocks @ Z = +4.65m (Level 1 typical residential) & Community Hub @ Z = +1.95m
    wall_ext_polys, wall_int_polys = [], []
    for o in objs:
        bid = o["block_id"] or ""
        z_cut = 4.650 if bid.startswith("Block_") else 1.950
        b = o["bbox_m"]
        if not (b[2] - 0.01 <= z_cut <= b[5] + 0.01):
            continue
        k = o["kind"]
        if k in ("wall_ext", "wall_int", "column", "door", "window", "railing"):
            polys, _ = slice_horizontal_mm(o, z_cut)
            if k == "wall_ext":
                wall_ext_polys.extend(polys)
            elif k == "wall_int":
                wall_int_polys.extend(polys)
            elif k == "column":
                for p in polys:
                    pen.hatch(p, "A-HATCH", "SOLID", color=7)
                    pen.outline(p, "A-COLUMN")
            elif k == "door":
                for p in polys:
                    pen.outline(p, "A-DOOR")
            elif k in ("window", "railing"):
                for p in polys:
                    pen.outline(p, "A-WINDOW")

    we_u = union(wall_ext_polys)
    pen.hatch(we_u, "A-HATCH", "SOLID", color=7)
    pen.outline(we_u, "A-WALL")
    wi_u = union(wall_int_polys)
    pen.hatch(wi_u, "A-HATCH", "ANSI31", scale=120.0)
    pen.outline(wi_u, "A-WALL-PARTITION")

    # Unit Stack Labels across all 5 Blocks
    for bm in data["blocks"]:
        bid = bm["block_id"]
        letter = bid.split("_")[1]
        b = bm["bbox_m"]
        pen.text(f"{bid.upper()} (G+4)", ((b[0] + b[3]) * 500.0, b[4] * MM + pen.paper(2.5)), 2.0, "A-TEXT", "BOTTOM_CENTER")
        # Label 2 wings per block as stack (e.g. C-101..401 / C-102..402)
        ap_w1 = next(a for a in data["apartments"] if a["unit_id"] == f"{letter}-101")
        ap_w2 = next(a for a in data["apartments"] if a["unit_id"] == f"{letter}-102")
        pen.text(f"{letter}-101..401", (ap_w1["center_xy_m"][0] * MM, ap_w1["center_xy_m"][1] * MM), 1.5, "A-TEXT", "MIDDLE_CENTER")
        pen.text(f"{letter}-102..402", (ap_w2["center_xy_m"][0] * MM, ap_w2["center_xy_m"][1] * MM), 1.5, "A-TEXT", "MIDDLE_CENTER")
        pen.text("CORE", (bm["origin_m"][0] * MM, (b[1] + b[4]) * 500.0), 1.35, "A-STAIR", "MIDDLE_CENTER")

    pen.text("SECURITY CABIN", (9.5 * MM, -41.4 * MM), 1.4, "A-TEXT", "MIDDLE_CENTER")
    pen.text("ELEC & STORE (80m2)", (-12.7 * MM, -39.9 * MM), 1.4, "A-TEXT", "MIDDLE_CENTER")
    pen.text("COMM. / CHILD ROOM", (-8.8 * MM, -23.5 * MM), 1.6, "A-TEXT", "MIDDLE_CENTER")
    pen.text("HALL / LAUNDRY / TOILETS", (8.8 * MM, -23.5 * MM), 1.6, "A-TEXT", "MIDDLE_CENTER")
    pen.text("CENTRAL PLAZA (EL +0.10m)", (0.0, -5.0 * MM), 1.7, "A-SITE", "MIDDLE_CENTER")

    # Section cut planes (L1-L1, L2-L2, T1-T1, T2-T2) & Elevation bubbles (N, S, E, W)
    r = pen.paper(3.2)
    cuts = [
        ("L1", (-42.0, 20.0), (42.0, 20.0)),
        ("L2", (-32.0, -23.5), (42.0, -23.5)),
        ("T1", (6.0, -45.5), (6.0, 31.2)),
        ("T2", (-27.0, -45.5), (-27.0, 31.2)),
    ]
    for tag, (x0m, y0m), (x1m, y1m) in cuts:
        p0, p1 = (x0m * MM, y0m * MM), (x1m * MM, y1m * MM)
        pen.line(p0, p1, "A-SECTION")
        is_v = abs(x1m - x0m) < 0.01
        for ep, sgn in ((p0, -1), (p1, +1)):
            cx = ep[0] + (0 if is_v else sgn * r)
            cy = ep[1] + (sgn * r if is_v else 0)
            pen.circle((cx, cy), r, "A-SECTION")
            pen.text(tag, (cx, cy), 1.7, "A-SECTION", "MIDDLE_CENTER")

    er = pen.paper(4.0)
    for lbl, (cx, cy), (dx, dy) in (
        ("S", (0.0, -51.5 * MM), (0, 1)),
        ("N", (0.0, 34.8 * MM), (0, -1)),
        ("W", (-54.5 * MM, -5.0 * MM), (1, 0)),
        ("E", (54.5 * MM, -5.0 * MM), (-1, 0)),
    ):
        pen.circle((cx, cy), er, "A-ELEVATION")
        tip = (cx + dx * er * 1.65, cy + dy * er * 1.65)
        px, py = -dy * er * 0.75, dx * er * 0.75
        pen.pline([(cx + dx * er * 0.7 + px, cy + dy * er * 0.7 + py), tip,
                   (cx + dx * er * 0.7 - px, cy + dy * er * 0.7 - py)], "A-ELEVATION", close=True)
        pen.text(lbl, (cx, cy), 2.2, "A-ELEVATION", "MIDDLE_CENTER")

    # Overall dimension strings
    pen.dim((-49.50 * MM, -10.20 * MM), (49.50 * MM, -10.20 * MM), (-49.50 * MM, -47.5 * MM))
    pen.dim((-37.20 * MM, 25.50 * MM), (-16.80 * MM, 25.50 * MM), (-37.20 * MM, 28.5 * MM))
    pen.dim((-10.20 * MM, 25.50 * MM), (10.20 * MM, 25.50 * MM), (-10.20 * MM, 28.5 * MM))
    pen.dim((16.80 * MM, 25.50 * MM), (37.20 * MM, 25.50 * MM), (16.80 * MM, 28.5 * MM))
    pen.dim((49.50 * MM, -43.80 * MM), (49.50 * MM, 25.50 * MM), (59.0 * MM, -43.80 * MM), 90.0)


def _draw_block_grids(pen: Pen, skip_y: set[str] = ()) -> None:
    """Structural X/Y grids on Block C (center X=0, front face Y=16.0, rear Y=25.2)."""
    gx = [("1", -9.75), ("2", -6.25), ("3", -2.20), ("4", 2.20), ("5", 6.25), ("6", 9.75)]
    gy = [("A", 16.15), ("B", 17.71), ("C", 20.17), ("D", 21.52), ("E", 25.08)]
    r = pen.paper(2.2)
    for tag, xm in gx:
        x = xm * MM
        pen.line((x, 14.3 * MM), (x, 26.2 * MM), "A-GRID")
        pen.circle((x, 14.3 * MM - r), r, "A-GRID")
        pen.text(tag, (x, 14.3 * MM - r), 1.65, "A-TEXT", "MIDDLE_CENTER")
        pen.circle((x, 26.2 * MM + r), r, "A-GRID")
        pen.text(tag, (x, 26.2 * MM + r), 1.65, "A-TEXT", "MIDDLE_CENTER")
    for tag, ym in gy:
        if tag in skip_y:
            continue
        y = ym * MM
        pen.line((-11.2 * MM, y), (11.2 * MM, y), "A-GRID")
        pen.circle((-11.2 * MM - r, y), r, "A-GRID")
        pen.text(tag, (-11.2 * MM - r, y), 1.65, "A-TEXT", "MIDDLE_CENTER")
        pen.circle((11.2 * MM + r, y), r, "A-GRID")
        pen.text(tag, (11.2 * MM + r, y), 1.65, "A-TEXT", "MIDDLE_CENTER")


def _slice_block_c_level(pen: Pen, data: dict, z_cut: float, x_lim: tuple[float, float] = (-10.6, 10.6)) -> None:
    """Slice Block_C horizontal architectural features cleanly, clipped strictly to x_lim."""
    bc_objs = [o for o in data["objects"] if o["block_id"] == "Block_C" and not (o["bbox_m"][3] < x_lim[0] or o["bbox_m"][0] > x_lim[1])]
    clip_b = rect_poly(x_lim[0] * MM, 14000.0, x_lim[1] * MM, 26000.0)
    wall_e, wall_i, col_p = [], [], []

    for o in bc_objs:
        b = o["bbox_m"]
        k = o["kind"]
        if k == "slab":
            if z_cut < 3.0:
                if b[2] < 1.0:
                    pen.rect(max(x_lim[0], b[0]) * MM, b[1] * MM, min(x_lim[1], b[3]) * MM, b[4] * MM, "A-FLOOR")
                elif "Canopy" in o["name"] or "First_Floor" in o["name"]:
                    pen.rect(max(x_lim[0], b[0]) * MM, b[1] * MM, min(x_lim[1], b[3]) * MM, b[4] * MM, "A-HIDDEN")
            else:
                if abs(b[5] - 3.45) < 0.25 or "Balcony" in o["name"]:
                    pen.rect(max(x_lim[0], b[0]) * MM, b[1] * MM, min(x_lim[1], b[3]) * MM, b[4] * MM, "A-FLOOR")
        elif o["name"] == "Parking_Bay_Lines" and z_cut < 3.0:
            for f in o["faces"]:
                pts = f["pts"]
                if len(pts) >= 3:
                    pen.pline([(max(x_lim[0], min(x_lim[1], p[0])) * MM, p[1] * MM) for p in pts], "A-SITE", close=True)

        if not (b[2] - 0.01 <= z_cut <= b[5] + 0.01):
            continue
        polys, _ = slice_horizontal_mm(o, z_cut)
        # Strictly clip polygons to x_lim so 1:50 single-wing plan never bleeds into neighbor wing
        c_polys = [p.intersection(clip_b) for p in polys if not p.intersection(clip_b).is_empty]
        if k == "wall_ext":
            wall_e.extend(c_polys)
        elif k == "wall_int":
            wall_i.extend(c_polys)
        elif k == "column":
            col_p.extend(c_polys)
        elif k == "door":
            for p in c_polys:
                pen.outline(p, "A-DOOR")
        elif k in ("window", "railing"):
            for p in c_polys:
                pen.outline(p, "A-WINDOW" if k == "window" else "A-DETAIL")

    weu = union(wall_e)
    pen.hatch(weu, "A-HATCH", "SOLID", color=7)
    pen.outline(weu, "A-WALL")
    wiu = union(wall_i)
    pen.hatch(wiu, "A-HATCH", "ANSI31", scale=90.0)
    pen.outline(wiu, "A-WALL-PARTITION")
    cu = union(col_p)
    pen.hatch(cu, "A-HATCH", "SOLID", color=7)
    pen.outline(cu, "A-COLUMN")


def draw_block_upper_plan(pen: Pen, data: dict) -> None:
    """A-004 Left-Top (1:100): Typical Residential Floor Plan (Block C Levels 1-4 @ +4.65m)."""
    _slice_block_c_level(pen, data, z_cut=4.650)
    _draw_block_grids(pen)

    pen.text("2BHK UNIT (TYP LEFT WING)", (-6.1 * MM, 23.3 * MM), 1.8, "A-TEXT", "MIDDLE_CENTER")
    pen.text("69.92m2 GROSS (63.84+6.08)", (-6.1 * MM, 22.4 * MM), 1.4, "A-TEXT", "MIDDLE_CENTER")
    pen.text("UNPARTITIONED INTERIOR SHELL", (-6.1 * MM, 19.6 * MM), 1.35, "A-SECTION", "MIDDLE_CENTER")

    pen.text("2BHK UNIT (TYP RIGHT WING)", (6.1 * MM, 23.3 * MM), 1.8, "A-TEXT", "MIDDLE_CENTER")
    pen.text("69.92m2 GROSS (63.84+6.08)", (6.1 * MM, 22.4 * MM), 1.4, "A-TEXT", "MIDDLE_CENTER")
    pen.text("UNPARTITIONED INTERIOR SHELL", (6.1 * MM, 19.6 * MM), 1.35, "A-SECTION", "MIDDLE_CENTER")

    pen.text("STAIR / LIFT CORE", (0.0, 21.8 * MM), 1.6, "A-STAIR", "MIDDLE_CENTER")
    pen.text("NO STAIRS IN SKP", (0.0, 20.6 * MM), 1.35, "A-SECTION", "MIDDLE_CENTER")
    pen.text("BALCONY 6.08m2", (-4.2 * MM, 16.8 * MM), 1.3, "A-TEXT", "MIDDLE_CENTER")
    pen.text("BALCONY 6.08m2", (4.2 * MM, 16.8 * MM), 1.3, "A-TEXT", "MIDDLE_CENTER")

    pen.dim((-9.90 * MM, 16.0 * MM), (-2.30 * MM, 16.0 * MM), (-9.90 * MM, 27.6 * MM))
    pen.dim((-2.30 * MM, 16.0 * MM), (2.30 * MM, 16.0 * MM), (-2.30 * MM, 27.6 * MM))
    pen.dim((2.30 * MM, 16.0 * MM), (9.90 * MM, 16.0 * MM), (2.30 * MM, 27.6 * MM))
    pen.dim((-9.90 * MM, 25.2 * MM), (9.90 * MM, 25.2 * MM), (-9.90 * MM, 28.9 * MM))
    pen.dim((9.90 * MM, 16.0 * MM), (9.90 * MM, 25.2 * MM), (12.6 * MM, 16.0 * MM), 90.0)


def draw_block_stilt_plan(pen: Pen, data: dict) -> None:
    """A-004 Left-Bot (1:100): Typical Block Stilt Ground Parking & Entrance Lobby (+1.50m cut)."""
    _slice_block_c_level(pen, data, z_cut=1.500)
    _draw_block_grids(pen, skip_y={"B", "D"})

    pen.text("STILT PARKING WEST", (-8.0 * MM, 22.8 * MM), 1.5, "A-TEXT", "MIDDLE_CENTER")
    pen.text("FFL +0.15m (H=2.65m)", (-8.0 * MM, 21.7 * MM), 1.3, "A-TEXT", "MIDDLE_CENTER")
    pen.text("STILT PARKING EAST", (8.0 * MM, 22.8 * MM), 1.5, "A-TEXT", "MIDDLE_CENTER")
    pen.text("FFL +0.15m (H=2.65m)", (8.0 * MM, 21.7 * MM), 1.3, "A-TEXT", "MIDDLE_CENTER")
    pen.text("CORE ENTRANCE LOBBY", (0.0, 21.6 * MM), 1.5, "A-TEXT", "MIDDLE_CENTER")
    pen.text("CANOPY +3.15..+3.45m", (0.0, 15.2 * MM), 1.3, "A-HIDDEN", "MIDDLE_CENTER")

    pen.dim((-10.20 * MM, 15.70 * MM), (10.20 * MM, 15.70 * MM), (-10.20 * MM, 12.6 * MM))
    pen.dim((10.20 * MM, 15.70 * MM), (10.20 * MM, 25.50 * MM), (12.6 * MM, 15.70 * MM), 90.0)


def draw_unit_detail_plan(pen: Pen, data: dict) -> None:
    """A-004 Right-Top (1:50): Enlarged Typical 2BHK Apartment Unit Plan (East Wing C-102)."""
    _slice_block_c_level(pen, data, z_cut=4.650, x_lim=(2.05, 10.20))

    pen.text("UNIT C-102..C-402 (TYPICAL 2BHK BAY)", (6.1 * MM, 24.4 * MM), 2.0, "A-TEXT", "MIDDLE_CENTER")
    pen.text("REAR ZONE (BEDROOM 2 + KITCHEN SHELL)", (6.1 * MM, 23.1 * MM), 1.65, "A-TEXT", "MIDDLE_CENTER")
    pen.text("FRONT ZONE (LIVING + BEDROOM 1 SHELL)", (6.1 * MM, 19.8 * MM), 1.65, "A-TEXT", "MIDDLE_CENTER")
    pen.text("BALCONY 3.80 x 1.60m (6.08m2)", (4.2 * MM, 16.8 * MM), 1.45, "A-TEXT", "MIDDLE_CENTER")
    pen.text("NO INTERNAL BATH/BEDROOM PARTITIONS IN SKP", (6.1 * MM, 19.0 * MM), 1.35, "A-SECTION", "MIDDLE_CENTER")

    pen.leader([(4.2 * MM, 17.71 * MM), (3.1 * MM, 14.9 * MM)], "SLIDING DOOR 3200x2400mm", "MIDDLE_LEFT", 1.5)
    pen.leader([(9.9 * MM, 23.0 * MM), (10.7 * MM, 23.0 * MM)], "230mm EXT. WALL + W_1600x1500", "MIDDLE_LEFT", 1.45)
    pen.leader([(9.9 * MM, 20.6 * MM), (10.7 * MM, 20.6 * MM)], "W_700x650 (VENT/BATH)", "MIDDLE_LEFT", 1.45)
    pen.leader([(6.1 * MM, 21.52 * MM), (10.7 * MM, 21.52 * MM)], "150mm SINGLE INTERNAL WALL", "MIDDLE_LEFT", 1.45)

    # Fine architectural dims on Right Unit (2.10..9.90)
    pen.dim((2.10 * MM, 16.0 * MM), (2.30 * MM, 16.0 * MM), (2.10 * MM, 15.2 * MM))
    pen.dim((2.30 * MM, 16.0 * MM), (6.10 * MM, 16.0 * MM), (2.30 * MM, 15.2 * MM))
    pen.dim((6.10 * MM, 16.0 * MM), (9.67 * MM, 16.0 * MM), (6.10 * MM, 15.2 * MM))
    pen.dim((9.67 * MM, 16.0 * MM), (9.90 * MM, 16.0 * MM), (9.67 * MM, 15.2 * MM))
    pen.dim((2.10 * MM, 25.2 * MM), (9.90 * MM, 25.2 * MM), (2.10 * MM, 26.0 * MM))
    pen.dim((2.10 * MM, 16.0 * MM), (2.10 * MM, 17.60 * MM), (1.3 * MM, 16.0 * MM), 90.0)
    pen.dim((2.10 * MM, 17.83 * MM), (2.10 * MM, 21.45 * MM), (1.3 * MM, 17.83 * MM), 90.0)
    pen.dim((2.10 * MM, 21.60 * MM), (2.10 * MM, 24.97 * MM), (1.3 * MM, 21.60 * MM), 90.0)
    pen.dim((2.10 * MM, 16.0 * MM), (2.10 * MM, 25.20 * MM), (0.6 * MM, 16.0 * MM), 90.0)


def draw_community_hub_plan(pen: Pen, data: dict) -> None:
    """A-004 Right-Bot (1:150): Community Hub, Electrical/Storage & Security Cabin Floor Plan (@ +1.95m)."""
    hub_bids = {
        "Security_Cabin_20sqm",
        "Electrical_Room_30sqm_and_Common_Storage_50sqm",
        "Multipurpose_Hall_Laundry_Toilets",
        "Community_Room_and_Childrens_Room",
        "Gateway_and_Verandah_Pergola",
    }
    objs = [o for o in data["objects"] if o["block_id"] in hub_bids]
    wall_p = []
    for o in objs:
        b = o["bbox_m"]
        k = o["kind"]
        if k in ("slab", "stair", "site_road"):
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-FLOOR" if k == "slab" else ("A-STAIR" if k == "stair" else "A-SITE"))
        elif k == "roof":
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-HIDDEN")
        if b[2] - 0.01 <= 1.95 <= b[5] + 0.01 and k in ("wall_ext", "wall_int", "column", "door", "window"):
            polys, _ = slice_horizontal_mm(o, 1.95)
            if k in ("wall_ext", "wall_int"):
                wall_p.extend(polys)
            elif k == "column":
                for p in polys:
                    pen.hatch(p, "A-HATCH", "SOLID", color=7)
                    pen.outline(p, "A-COLUMN")
            else:
                for p in polys:
                    pen.outline(p, "A-DOOR" if k == "door" else "A-WINDOW")

    wu = union(wall_p)
    pen.hatch(wu, "A-HATCH", "SOLID", color=7)
    pen.outline(wu, "A-WALL")

    pen.text("COMMUNITY & CHILDREN'S ROOM", (-8.3 * MM, -23.5 * MM), 1.65, "A-TEXT", "MIDDLE_CENTER")
    pen.text("164.45m2 (UNPARTITIONED)", (-8.3 * MM, -24.7 * MM), 1.35, "A-SECTION", "MIDDLE_CENTER")
    pen.text("MULTIPURPOSE HALL / TOILETS", (8.3 * MM, -23.5 * MM), 1.65, "A-TEXT", "MIDDLE_CENTER")
    pen.text("164.45m2 (NO TOILETS IN SKP)", (8.3 * MM, -24.7 * MM), 1.35, "A-SECTION", "MIDDLE_CENTER")
    pen.text("GATEWAY (W=4.0m)", (0.0, -23.5 * MM), 1.4, "A-TEXT", "MIDDLE_CENTER", rot=90.0)
    pen.text("VERANDAH PERGOLA (+0.45m)", (0.0, -14.8 * MM), 1.45, "A-HIDDEN", "MIDDLE_CENTER")
    pen.text("ELEC & STORAGE (79.8m2)", (-12.7 * MM, -39.9 * MM), 1.5, "A-TEXT", "MIDDLE_CENTER")
    pen.text("3.6m SHUTTER", (-14.8 * MM, -35.6 * MM), 1.25, "A-DOOR", "BOTTOM_CENTER")
    pen.text("SECURITY (20.0m2)", (9.5 * MM, -41.4 * MM), 1.45, "A-TEXT", "MIDDLE_CENTER")

    pen.dim((-18.40 * MM, -43.40 * MM), (-7.00 * MM, -43.40 * MM), (-18.40 * MM, -45.2 * MM))
    pen.dim((7.00 * MM, -43.40 * MM), (12.00 * MM, -43.40 * MM), (7.00 * MM, -45.2 * MM))
    pen.dim((-15.50 * MM, -30.50 * MM), (15.50 * MM, -30.50 * MM), (-15.50 * MM, -33.2 * MM))
    pen.dim((15.50 * MM, -30.50 * MM), (15.50 * MM, -12.60 * MM), (17.8 * MM, -30.50 * MM), 90.0)


def draw_roof_plan(pen: Pen, data: dict) -> None:
    """A-005 Left (1:200): Overall Complex Roof Plan (5 Apartment Blocks + Community Hub + 38 Solar PVs)."""
    for o in data["objects"]:
        b = o["bbox_m"]
        k = o["kind"]
        if k == "site_wall":
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-SITE")
        elif k in ("roof", "wall_ext") and ("Roof" in o["name"] or "Parapet" in o["name"] or "Pergola" in o["name"] or "Solar_PV" in o["name"]):
            layer = "A-ROOF"
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, layer)
            if "Solar_PV" in o["name"]:
                pen.hatch(rect_poly(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM), "A-HATCH", "NET", scale=350.0)
            elif "Core_Roof" in o["name"] or "Gateway_Roof" in o["name"]:
                pen.hatch(rect_poly(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM), "A-HATCH", "ANSI31", scale=550.0)

    for bm in data["blocks"]:
        b = bm["bbox_m"]
        pen.text(f"{bm['block_id']} ROOF +16.05m", ((b[0] + b[3]) * 500.0, b[4] * MM + pen.paper(2.0)), 1.65, "A-ROOF", "BOTTOM_CENTER")
    pen.text("CORE ROOF +18.75m / 6x PV ARRAYS EA.", (0.0, 27.5 * MM), 1.65, "A-TEXT", "BOTTOM_CENTER")
    pen.text("COMM. HUB +5.00m + 8x PV ARRAYS", (0.0, -24.0 * MM), 1.65, "A-ROOF", "MIDDLE_CENTER")
    pen.text("NOTE: ALL ROOFS MODELED FLAT (0 DEG FALL - DRAINAGE/SCUPPERS MISSING IN SKP)",
             (0.0, -47.0 * MM), 1.75, "A-SECTION", "TOP_CENTER")
    pen.dim((-49.2 * MM, 25.2 * MM), (49.2 * MM, 25.2 * MM), (-49.2 * MM, 31.0 * MM))


def draw_block_roof_plan(pen: Pen, data: dict) -> None:
    """A-005 Right (1:100): Enlarged Block C Roof, Parapet (+17.05m), Pergola & 6x Solar PV Array Plan."""
    for o in data["objects"]:
        if o["block_id"] != "Block_C":
            continue
        b = o["bbox_m"]
        if any(t in o["name"] for t in ("Roof_Slab", "Core_Roof", "Terrace_Parapet", "Core_Overrun", "Pergola", "Frame_Post", "Top_Frame_Beam", "Solar_PV")):
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-ROOF")
            if "Solar_PV" in o["name"]:
                pen.hatch(rect_poly(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM), "A-HATCH", "NET", scale=220.0)
            elif "Core_Roof" in o["name"]:
                pen.hatch(rect_poly(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM), "A-HATCH", "ANSI31", scale=350.0)
    pen.text("MAIN TERRACE +16.05m", (-7.9 * MM, 23.0 * MM), 1.65, "A-ROOF", "MIDDLE_CENTER")
    pen.text("3x SOLAR PV ARRAYS", (-7.9 * MM, 22.0 * MM), 1.35, "A-TEXT", "MIDDLE_CENTER")
    pen.text("3x SOLAR PV ARRAYS", (7.9 * MM, 22.0 * MM), 1.35, "A-TEXT", "MIDDLE_CENTER")
    pen.text("PERGOLA +18.75m", (-4.2 * MM, 18.2 * MM), 1.45, "A-ROOF", "MIDDLE_CENTER")
    pen.text("PERGOLA +18.75m", (4.2 * MM, 18.2 * MM), 1.45, "A-ROOF", "MIDDLE_CENTER")
    pen.text("CORE ROOF +18.75m", (0.0, 21.5 * MM), 1.55, "A-ROOF", "MIDDLE_CENTER")
    pen.text("PARAPET +17.05m (1.0m H)", (-4.2 * MM, 15.6 * MM), 1.3, "A-TEXT", "TOP_CENTER")
    pen.dim((-9.90 * MM, 25.2 * MM), (9.90 * MM, 25.2 * MM), (-9.90 * MM, 26.8 * MM))
    pen.dim((9.90 * MM, 16.0 * MM), (9.90 * MM, 25.2 * MM), (11.5 * MM, 16.0 * MM), 90.0)
