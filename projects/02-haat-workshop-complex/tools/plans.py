"""Architect-grade 2D floor, site, cluster, shop-detail, and roof plan generators from model_extract.json."""

from __future__ import annotations

import math

from shapely.geometry import LineString, Polygon, box

from drafting import MM, Pen, multipolygons, rect_poly, union
from slicer3d import slice_horizontal_mm


GRID_X = [
    ("1", 4.101),
    ("2", 7.461),
    ("3", 12.164),
    ("4", 15.524),
    ("5", 23.348),
    ("6", 26.708),
    ("7", 31.411),
    ("8", 34.771),
]

GRID_Y = [
    ("A", 5.393),
    ("B", 9.253),
    ("C", 9.493),
    ("D", 13.353),
    ("E", 28.684),
    ("F", 32.544),
    ("G", 32.784),
    ("H", 36.644),
]


def _m2mm(v: float) -> float:
    return v * MM


def _draw_north_arrow(pen: Pen, cx: float, cy: float, radius_mm: float = 8.0) -> None:
    r = pen.paper(radius_mm)
    pen.circle((cx, cy), r, "A-TEXT")
    pen.line((cx, cy - r * 1.2), (cx, cy + r * 1.35), "A-TEXT")
    pen.pline([(cx - r * 0.45, cy + r * 0.25), (cx, cy + r * 1.35), (cx + r * 0.45, cy + r * 0.25)], "A-TEXT", close=True)
    pen.hatch(Polygon([(cx, cy + r * 1.35), (cx, cy + r * 0.25), (cx + r * 0.45, cy + r * 0.25)]), "A-TEXT", "SOLID", color=7)
    pen.text("N", (cx, cy + r * 1.7), 2.4, "A-TEXT", "BOTTOM_CENTER")


def _draw_stairs_plan(pen: Pen, objs: list[dict], show_labels: bool = True) -> None:
    treads = [o for o in objs if o["kind"] == "stair_tread"]
    stringers = [o for o in objs if o["kind"] == "stair_stringer"]
    for t in treads:
        b = t["bbox_m"]
        pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-STAIR")
    for s in stringers:
        b = s["bbox_m"]
        pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-STAIR")

    if not show_labels:
        return
    # Six stair flight directional arrows (5 steps: +/-0.000 -> +0.640 FFL)
    flights = [
        (9.812, -1.500, 0.000, +1, "UP 5T (0.000->+0.640)"),
        (9.812, 45.552, 44.052, -1, "UP 5T"),
        (29.060, -1.500, 0.000, +1, "UP 5T"),
        (29.060, 45.552, 44.052, -1, "UP 5T"),
        (19.436, 17.254, 18.754, +1, "UP 5T"),
        (19.436, 24.817, 23.317, -1, "UP 5T"),
    ]
    for cx_m, y0_m, y1_m, _sgn, lbl in flights:
        cx, y0, y1 = cx_m * MM, y0_m * MM, y1_m * MM
        ym = (y0 + y1) * 0.5
        d = pen.paper(1.5) * (1 if y1 > y0 else -1)
        pen.line((cx, y0), (cx, y1), "A-STAIR")
        pen.pline([(cx - pen.paper(1.2), y1 - d), (cx, y1), (cx + pen.paper(1.2), y1 - d)], "A-STAIR")
        dy = -pen.paper(1.5) if y1 > y0 else pen.paper(1.5)
        al = "MIDDLE_LEFT"
        pen.text(lbl, (cx + pen.paper(2.5), y0 + dy), 1.3, "A-STAIR", al)


def _draw_grids(pen: Pen, y_min_m: float, y_max_m: float, x_min_m: float, x_max_m: float,
                skip_x: set[str] = (), skip_y: set[str] = ()) -> None:
    r = pen.paper(2.2)
    y0, y1 = y_min_m * MM, y_max_m * MM
    x0, x1 = x_min_m * MM, x_max_m * MM
    for tag, xm in GRID_X:
        if tag in skip_x:
            continue
        x = xm * MM
        pen.line((x, y0), (x, y1), "A-GRID")
        pen.circle((x, y0 - r), r, "A-GRID")
        pen.text(tag, (x, y0 - r), 1.7, "A-TEXT", "MIDDLE_CENTER")
        pen.circle((x, y1 + r), r, "A-GRID")
        pen.text(tag, (x, y1 + r), 1.7, "A-TEXT", "MIDDLE_CENTER")

    stagger_y = {"B": -pen.paper(2.1), "C": pen.paper(2.1), "F": -pen.paper(2.1), "G": pen.paper(2.1)}
    for tag, ym in GRID_Y:
        if tag in skip_y:
            continue
        y = ym * MM
        sy = y + stagger_y.get(tag, 0.0)
        pen.line((x0, y), (x1, y), "A-GRID")
        pen.pline([(x0, y), (x0 - pen.paper(1.5), sy), (x0 - pen.paper(2.8), sy)], "A-GRID")
        pen.circle((x0 - pen.paper(2.8) - r, sy), r, "A-GRID")
        pen.text(tag, (x0 - pen.paper(2.8) - r, sy), 1.7, "A-TEXT", "MIDDLE_CENTER")
        pen.pline([(x1, y), (x1 + pen.paper(1.5), sy), (x1 + pen.paper(2.8), sy)], "A-GRID")
        pen.circle((x1 + pen.paper(2.8) + r, sy), r, "A-GRID")
        pen.text(tag, (x1 + pen.paper(2.8) + r, sy), 1.7, "A-TEXT", "MIDDLE_CENTER")


def _draw_plan_section_and_elev_markers(pen: Pen, xmin_m: float, xmax_m: float, ymin_m: float, ymax_m: float) -> None:
    """Place section cut lines (L1-L1, L2-L2, T1-T1, T2-T2) & elevation callout bubbles (N, S, E, W)."""
    cuts = [
        ("L1", (9.812, -2.1), (9.812, 46.2), "WEST WALKWAY"),
        ("L2", (5.800, -1.2), (5.800, 45.2), "WEST SHOPS"),
        ("T1", (xmin_m - 1.8, 7.300), (xmax_m + 1.8, 7.300), "SW/SE CLUSTERS"),
        ("T2", (xmin_m - 1.8, 21.035), (xmax_m + 1.8, 21.035), "CENTRAL BRIDGE"),
    ]
    r = pen.paper(2.8)
    for tag, (x0m, y0m), (x1m, y1m), _ in cuts:
        p0, p1 = (x0m * MM, y0m * MM), (x1m * MM, y1m * MM)
        pen.line(p0, p1, "A-SECTION")
        is_vert = abs(x1m - x0m) < 0.01
        for end_pt, sgn in ((p0, -1), (p1, +1)):
            cx = end_pt[0] + (0 if is_vert else sgn * r)
            cy = end_pt[1] + (sgn * r if is_vert else 0)
            pen.circle((cx, cy), r, "A-SECTION")
            pen.text(tag, (cx, cy), 1.65, "A-SECTION", "MIDDLE_CENTER")

    elevs = [
        ("S", (19.436 * MM, -4.3 * MM), (0, 1)),
        ("N", (19.436 * MM, 47.4 * MM), (0, -1)),
        ("W", (-2.2 * MM, 21.035 * MM), (1, 0)),
        ("E", (42.8 * MM, 21.035 * MM), (-1, 0)),
    ]
    er = pen.paper(3.8)
    for lbl, (cx, cy), (dx, dy) in elevs:
        pen.circle((cx, cy), er, "A-ELEVATION")
        tip = (cx + dx * er * 1.65, cy + dy * er * 1.65)
        px, py = -dy * er * 0.75, dx * er * 0.75
        pen.pline([(cx + dx * er * 0.7 + px, cy + dy * er * 0.7 + py), tip,
                   (cx + dx * er * 0.7 - px, cy + dy * er * 0.7 - py)], "A-ELEVATION", close=True)
        pen.text(lbl, (cx, cy), 2.2, "A-ELEVATION", "MIDDLE_CENTER")


def draw_site_plan(pen: Pen, data: dict) -> None:
    """A-002 Overall Site / Layout Plan (1:200)."""
    objs = data["objects"]
    shops = data["shops"]
    backdrops = data["landscape_and_figures"]

    # Walkways & Bridge Decks
    for o in objs:
        if o["kind"] == "walkway_deck":
            b = o["bbox_m"]
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-FLOOR")
            pen.hatch(rect_poly(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM), "A-HATCH", "ANSI31", scale=250.0)

    # All 16 Shop Decks & Overhead Roof Footprints
    for s in shops:
        b = s["deck_bbox_m"]
        pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-WALL")
        cx, cy = (b[0] + b[3]) * 500.0, (b[1] + b[4]) * 500.0
        pen.text(s["shop_id"], (cx, cy), 2.1, "A-TEXT", "MIDDLE_CENTER")

    # Roof footprints (dashed overall roof extents over each Pavilion Cluster)
    roof_clusters: dict[str, list[float]] = {}
    for o in objs:
        if o["kind"] == "roof_sheet":
            c = o["cluster"]
            b = o["bbox_m"]
            if c not in roof_clusters:
                roof_clusters[c] = list(b)
            else:
                rb = roof_clusters[c]
                roof_clusters[c] = [min(rb[0], b[0]), min(rb[1], b[1]), min(rb[2], b[2]),
                                    max(rb[3], b[3]), max(rb[4], b[4]), max(rb[5], b[5])]
    for cl, rb in roof_clusters.items():
        pen.rect(rb[0] * MM, rb[1] * MM, rb[3] * MM, rb[4] * MM, "A-HIDDEN")
        pen.text(f"{cl} PAVILION", ((rb[0] + rb[3]) * 500.0, rb[4] * MM + pen.paper(2.5)), 2.2, "A-TEXT", "BOTTOM_CENTER")

    # Stairs
    _draw_stairs_plan(pen, objs, show_labels=False)

    # Courtyard Site Benches
    for i, o in enumerate(o for o in objs if o["kind"] == "site_bench"):
        b = o["bbox_m"]
        pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-SITE")
        pen.text(f"BENCH {i+1}", ((b[0] + b[3]) * 500.0, b[1] * MM - pen.paper(1.8)), 1.5, "A-SITE", "TOP_CENTER")

    # Stray Floating North Jali Screens (Y ~ 49.39m)
    strays = [o for o in objs if o["kind"] == "jali_stray"]
    for o in strays:
        b = o["bbox_m"]
        pen.rect(b[0] * MM, b[1] * MM - 120, b[3] * MM, b[4] * MM + 120, "A-DETAIL")
    if strays:
        sx0 = min(o["bbox_m"][0] for o in strays) * MM
        sx1 = max(o["bbox_m"][3] for o in strays) * MM
        sy1 = max(o["bbox_m"][4] for o in strays) * MM
        pen.rect(sx0 - 500, sy1 - 700, sx1 + 500, sy1 + 700, "A-SECTION")
        pen.text("FLAGGED ANOMALY: 4 STRAY JALI SCREENS @ Y=+49.39m (DISCONNECTED IN SKP)",
                 ((sx0 + sx1) * 0.5, sy1 + pen.paper(5.2)), 1.8, "A-SECTION", "BOTTOM_CENTER")

    # Maple Tree & Sumele Backdrop
    for bd in backdrops:
        if bd["kind"] == "maple_tree" and bd.get("hull_xy"):
            pts = [(p[0] * MM, p[1] * MM) for p in bd["hull_xy"]]
            pen.pline(pts, "A-SITE", close=True)
            cx, cy = bd["center_m"][0] * MM, bd["center_m"][1] * MM
            pen.circle((cx, cy), 350.0, "A-SITE")
            pen.text("MAPLE TREE (+12.12m rel)", (cx, cy + 850), 1.65, "A-SITE", "BOTTOM_CENTER")
        elif bd["kind"] == "scale_figure":
            cx, cy = bd["center_m"][0] * MM, bd["center_m"][1] * MM
            pen.circle((cx, cy), 320.0, "A-SITE")

    # Open courtyard & Spine Labels
    pen.text("WEST BOARDWALK (W=4.56m, FFL=+0.640)", (9.812 * MM, 21.035 * MM), 1.9, "A-TEXT", "MIDDLE_CENTER", rot=90.0)
    pen.text("EAST BOARDWALK (W=4.56m, FFL=+0.640)", (29.060 * MM, 21.035 * MM), 1.9, "A-TEXT", "MIDDLE_CENTER", rot=90.0)
    pen.text("CENTRAL BRIDGE (14.68 x 4.56m)", (19.436 * MM, 21.035 * MM), 1.9, "A-TEXT", "MIDDLE_CENTER")
    pen.text("SOUTH COURTYARD", (19.436 * MM, 10.6 * MM), 2.1, "A-SITE", "MIDDLE_CENTER")
    pen.text("FGL = +/-0.000 (7.68 x 18.75m)", (19.436 * MM, 9.2 * MM), 1.7, "A-SITE", "MIDDLE_CENTER")
    pen.text("NORTH COURTYARD", (19.436 * MM, 34.6 * MM), 2.1, "A-SITE", "MIDDLE_CENTER")
    pen.text("FGL = +/-0.000 (7.68 x 20.74m)", (19.436 * MM, 33.2 * MM), 1.7, "A-SITE", "MIDDLE_CENTER")

    # Site Indicative Boundary Note (no property line in SKP)
    pen.rect(-5500, -2800, 36800, 50800, "A-HIDDEN")
    pen.text("MODEL ENVELOPE EXTENTS (PROPERTY BOUNDARIES / SETBACKS NOT IN SKP)", (-5400, -3400), 1.7, "A-SECTION", "TOP_LEFT")

    # Key Dimensions
    pen.dim((4.031 * MM, -1.500 * MM), (34.841 * MM, -1.500 * MM), (4.031 * MM, -4.2 * MM))
    pen.dim((4.031 * MM, 0.0), (15.594 * MM, 0.0), (4.031 * MM, -2.5 * MM))
    pen.dim((23.278 * MM, 0.0), (34.841 * MM, 0.0), (23.278 * MM, -2.5 * MM))
    pen.dim((35.592 * MM, -1.500 * MM), (35.592 * MM, 45.552 * MM), (38.0 * MM, -1.500 * MM), 90.0)
    pen.dim((35.592 * MM, -1.500 * MM), (35.592 * MM, 49.403 * MM), (40.5 * MM, -1.500 * MM), 90.0)
    _draw_north_arrow(pen, 39.2 * MM, 44.0 * MM, 7.0)


def draw_overall_floor_plan(pen: Pen, data: dict) -> None:
    """A-003 Overall Dimensioned Floor Plan (1:100), cut at +1.250m FGL (+0.75m raw)."""
    objs = data["objects"]
    shops = data["shops"]
    backdrops = data["landscape_and_figures"]
    z_cut = 1.250  # Slices through 140x140 columns, 0-mm wall panels, & 1.0m Jalis

    # 1. Floor Decks (Boardwalks + Bridge + 16 Shop Decks)
    for o in objs:
        if o["kind"] in ("walkway_deck", "shop_deck"):
            b = o["bbox_m"]
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-FLOOR")

    # 2. Entry Stairs + Arrows
    _draw_stairs_plan(pen, objs, show_labels=True)

    # 3. Structural 140x140 Columns (Exact B-rep slice + Solid structural poche)
    col_polys = []
    wall_lines = []
    for o in objs:
        if o["kind"] == "column":
            polys, _ = slice_horizontal_mm(o, z_cut)
            col_polys.extend(polys)
            if not polys:
                b = o["bbox_m"]
                col_polys.append(rect_poly(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM))
        elif o["kind"] == "wall_panel":
            b = o["bbox_m"]
            if b[2] <= z_cut <= b[5]:
                _, segs = slice_horizontal_mm(o, z_cut)
                wall_lines.extend(segs)
                if not segs:
                    wall_lines.append(LineString([(b[0] * MM, b[1] * MM), (b[3] * MM, b[4] * MM)]))
            else:
                # Upper panel above cut (e.g. S-12 / S-16 North Wall where panel starts @ +1.74m)
                pen.line((b[0] * MM, b[1] * MM), (b[3] * MM, b[4] * MM), "A-HIDDEN")

    cols_u = union(col_polys)
    pen.hatch(cols_u, "A-HATCH", "SOLID", color=7)
    pen.outline(cols_u, "A-COLUMN")
    for seg in wall_lines:
        pen.lines(seg, "A-WALL")

    # 4. Jali Lower Screens (sliced @ +1.25m -> 1610x20mm terracotta partition screens)
    for o in objs:
        if o["kind"] == "jali_screen":
            b = o["bbox_m"]
            # Offset slight clearance if thin 15mm, draw outer double-line on A-WALL-PARTITION
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-WALL-PARTITION")

    # 5. Overhead Roof & Canopy Overhangs (dashed A-HIDDEN)
    roof_clusters: dict[str, list[float]] = {}
    for o in objs:
        if o["kind"] == "roof_sheet":
            c = o["cluster"]
            b = o["bbox_m"]
            if c not in roof_clusters:
                roof_clusters[c] = list(b)
            else:
                rb = roof_clusters[c]
                roof_clusters[c] = [min(rb[0], b[0]), min(rb[1], b[1]), min(rb[2], b[2]),
                                    max(rb[3], b[3]), max(rb[4], b[4]), max(rb[5], b[5])]
    for rb in roof_clusters.values():
        pen.rect(rb[0] * MM, rb[1] * MM, rb[3] * MM, rb[4] * MM, "A-HIDDEN")

    # 6. Shop Open Frontage Lines (3.72m wide, dashed A-DOOR indicating no door leaf/shutter)
    # Also label each shop cleanly
    for s in shops:
        b = s["deck_bbox_m"]
        sid = s["shop_id"]
        cx, cy = (b[0] + b[3]) * 500.0, (b[1] + b[4]) * 500.0
        is_left_bay = int(sid.split("-")[1]) % 4 in (1, 2)
        fx = b[3] * MM if is_left_bay else b[0] * MM
        pen.line((fx, (b[1] + 0.14) * MM), (fx, (b[4] - 0.14) * MM), "A-DOOR")
        pen.text(sid, (cx, cy + pen.paper(1.4)), 1.9, "A-TEXT", "MIDDLE_CENTER")
        pen.text("3.22x3.72m", (cx, cy - pen.paper(0.2)), 1.25, "A-TEXT", "MIDDLE_CENTER")
        area_lbl = "11.98m2 OPEN" if s["north_wall_open_backing"] else "11.98m2"
        pen.text(area_lbl, (cx, cy - pen.paper(1.6)), 1.2, "A-TEXT", "MIDDLE_CENTER")

    # Spine & Courtyard labels
    pen.text("WEST BOARDWALK (+0.640)", (9.812 * MM, 21.035 * MM), 2.1, "A-TEXT", "MIDDLE_CENTER", rot=90.0)
    pen.text("EAST BOARDWALK (+0.640)", (29.060 * MM, 21.035 * MM), 2.1, "A-TEXT", "MIDDLE_CENTER", rot=90.0)
    pen.text("CENTRAL BRIDGE (+0.640) | 14.684 x 4.563m", (19.436 * MM, 21.035 * MM), 2.0, "A-TEXT", "MIDDLE_CENTER")
    pen.text("COURTYARD GROUND (FGL +/-0.000)", (19.436 * MM, 9.37 * MM), 2.0, "A-SITE", "MIDDLE_CENTER")
    pen.text("COURTYARD GROUND (FGL +/-0.000)", (19.436 * MM, 32.66 * MM), 2.0, "A-SITE", "MIDDLE_CENTER")

    # Maple tree trunk + dashed canopy & courtyard benches
    for o in objs:
        if o["kind"] == "site_bench":
            b = o["bbox_m"]
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-SITE")
            pen.text("BENCH", ((b[0] + b[3]) * 500.0, (b[1] + b[4]) * 500.0), 1.4, "A-SITE", "MIDDLE_CENTER")
    for bd in backdrops:
        if bd["kind"] == "maple_tree" and bd.get("hull_xy"):
            # Clip canopy outline slightly right of x = -1.5m so plan fits cleanly inside A1
            pts = [(max(-1.2, p[0]) * MM, p[1] * MM) for p in bd["hull_xy"]]
            pen.pline(pts, "A-HIDDEN", close=True)
            pen.text("MAPLE TREE CANOPY", (1.1 * MM, 21.8 * MM), 1.5, "A-SITE", "MIDDLE_CENTER")
            pen.text("(H=+12.12m rel)", (1.1 * MM, 20.9 * MM), 1.4, "A-SITE", "MIDDLE_CENTER")

    # 7. Grids, Section/Elevation Callouts & Compact 2-tier Dimensioning (fits 1:100 on A1!)
    _draw_grids(pen, y_min_m=3.8, y_max_m=38.2, x_min_m=2.5, x_max_m=36.3)
    _draw_plan_section_and_elev_markers(pen, xmin_m=3.3, xmax_m=35.6, ymin_m=0.0, ymax_m=44.1)

    # X-axis dimensions (South & North)
    x_grid_mm = [x * MM for _, x in GRID_X]
    pen.dim_chain(x_grid_mm, -2.0 * MM, horizontal=True, min_step=200.0)
    pen.dim((4.031 * MM, -1.5 * MM), (34.841 * MM, -1.5 * MM), (4.031 * MM, -3.5 * MM))
    pen.dim_chain([7.531 * MM, 12.094 * MM, 26.778 * MM, 31.341 * MM], 44.8 * MM, horizontal=True, min_step=200.0)

    # Y-axis dimensions (Left & Right side have plenty of horizontal room on A1!)
    y_grid_mm = [y * MM for _, y in GRID_Y]
    pen.dim_chain([-1.500 * MM, 0.0, 5.393 * MM, 9.253 * MM, 13.353 * MM, 18.754 * MM, 23.317 * MM, 28.684 * MM, 32.544 * MM, 36.644 * MM, 44.052 * MM, 45.552 * MM],
                  37.6 * MM, horizontal=False, min_step=500.0)
    pen.dim((34.841 * MM, -1.500 * MM), (34.841 * MM, 45.552 * MM), (39.5 * MM, -1.500 * MM), 90.0)
    pen.dim((34.841 * MM, 0.0), (34.841 * MM, 44.052 * MM), (41.3 * MM, 0.0), 90.0)


def _draw_detailed_bay(pen: Pen, data: dict, x_lim: tuple[float, float], y_lim: tuple[float, float],
                       shop_ids: set[str], title_note: str, show_roof_beams: bool = True) -> None:
    """Shared B-rep horizontal cutter helper for 1:50 Cluster Plan and 1:25 Shop Detail Plans."""
    objs = data["objects"]
    z_cut = 1.250
    x0m, x1m = x_lim
    y0m, y1m = y_lim

    def _in_box(o: dict) -> bool:
        b = o["bbox_m"]
        return not (b[3] < x0m or b[0] > x1m or b[4] < y0m or b[1] > y1m)

    # 1. Floor decks (boardwalk strip + shop decks)
    for o in objs:
        if o["kind"] in ("walkway_deck", "shop_deck") and _in_box(o):
            b = o["bbox_m"]
            cx0, cy0 = max(b[0], x0m) * MM, max(b[1], y0m) * MM
            cx1, cy1 = min(b[3], x1m) * MM, min(b[4], y1m) * MM
            if cx1 > cx0 and cy1 > cy0:
                pen.rect(cx0, cy0, cx1, cy1, "A-FLOOR")
                # Timber decking plank lines at 180mm pitch
                step = 180.0
                if o["kind"] == "walkway_deck":
                    yy = cy0 + step
                    while yy < cy1 - 20:
                        pen.line((cx0, yy), (cx1, yy), "A-HATCH")
                        yy += step
                else:
                    xx = cx0 + step
                    while xx < cx1 - 20:
                        pen.line((xx, cy0), (xx, cy1), "A-HATCH")
                        xx += step

    # 2. Structural columns + piers beneath (same XY)
    col_polys = []
    for o in objs:
        if o["kind"] == "column" and _in_box(o):
            polys, _ = slice_horizontal_mm(o, z_cut)
            col_polys.extend(polys)
    cu = union(col_polys)
    pen.hatch(cu, "A-HATCH", "SOLID", color=7)
    pen.outline(cu, "A-COLUMN")

    # 3. Translucent panels (full height vs upper-only open backing)
    for o in objs:
        if o["kind"] == "wall_panel" and _in_box(o):
            b = o["bbox_m"]
            # Draw 20mm schematic double line + label so 0-mm SKP surface reads crisply
            if abs(b[3] - b[0]) < 0.05:  # vertical in Y
                pts = ((b[0] * MM, b[1] * MM), (b[0] * MM, b[4] * MM))
                box_p = rect_poly(b[0] * MM - 12, b[1] * MM, b[0] * MM + 12, b[4] * MM)
            else:
                pts = ((b[0] * MM, b[1] * MM), (b[3] * MM, b[1] * MM))
                box_p = rect_poly(b[0] * MM, b[1] * MM - 12, b[3] * MM, b[1] * MM + 12)
            if b[2] <= z_cut:
                pen.outline(box_p, "A-WALL")
                pen.line(*pts, "A-WINDOW")
            else:
                pen.outline(box_p, "A-HIDDEN")

    # 4. Terracotta Jali screens (exact 1610x20mm boxes + cross hatch)
    for o in objs:
        if o["kind"] == "jali_screen" and _in_box(o):
            b = o["bbox_m"]
            jpoly = rect_poly(b[0] * MM, b[1] * MM - 10, b[3] * MM, b[4] * MM + 10)
            pen.outline(jpoly, "A-WALL-PARTITION")
            pen.hatch(jpoly, "A-HATCH", "ANSI37", scale=120.0)

    # 5. Overhead Roof Slopes, Flat Walkways & Beams/Purlins (A-HIDDEN)
    if show_roof_beams:
        for o in objs:
            if o["kind"] in ("roof_sheet", "beam_purlin") and _in_box(o):
                b = o["bbox_m"]
                cx0, cy0 = max(b[0], x0m) * MM, max(b[1], y0m) * MM
                cx1, cy1 = min(b[3], x1m) * MM, min(b[4], y1m) * MM
                if cx1 - cx0 > 10 and cy1 - cy0 > 10:
                    pen.rect(cx0, cy0, cx1, cy1, "A-HIDDEN")

    # 6. Shop labels & open front callout
    for s in data["shops"]:
        if s["shop_id"] not in shop_ids:
            continue
        b = s["deck_bbox_m"]
        cx, cy = (b[0] + b[3]) * 500.0, (b[1] + b[4]) * 500.0
        is_left_bay = int(s["shop_id"].split("-")[1]) % 4 in (1, 2)
        fx = b[3] * MM if is_left_bay else b[0] * MM
        pen.line((fx, (b[1] + 0.14) * MM), (fx, (b[4] - 0.14) * MM), "A-DOOR")
        pen.text(s["shop_id"], (cx, cy + pen.paper(2.5)), 2.5, "A-TEXT", "MIDDLE_CENTER")
        pen.text("FFL +0.640m | GROSS 14.00m2", (cx, cy), 1.6, "A-TEXT", "MIDDLE_CENTER")
        pen.text("CLEAR 3.22 x 3.72m (11.98m2)", (cx, cy - pen.paper(2.2)), 1.5, "A-TEXT", "MIDDLE_CENTER")
        if s["north_wall_open_backing"]:
            pen.text("OPEN JALI BACKING (+0.64..+1.74m)", (cx, b[4] * MM - pen.paper(2.2)), 1.45, "A-SECTION", "TOP_CENTER")
        pen.text("OPEN FRONTAGE (NO DOOR)", (fx + (-360.0 if is_left_bay else 360.0), cy),
                 1.35, "A-DOOR", "MIDDLE_CENTER", rot=90.0)


def draw_cluster_plan(pen: Pen, data: dict) -> None:
    """A-004 Left (1:50): SW Pavilion Cluster Plan (Shops S-01..S-04 + Central Boardwalk)."""
    _draw_detailed_bay(pen, data, x_lim=(3.28, 16.34), y_lim=(4.92, 13.82),
                       shop_ids={"S-01", "S-02", "S-03", "S-04"}, title_note="SW PAVILION CLUSTER")
    _draw_grids(pen, y_min_m=4.6, y_max_m=14.1, x_min_m=3.1, x_max_m=16.5,
                skip_x={"5", "6", "7", "8"}, skip_y={"E", "F", "G", "H"})
    pen.dim_chain([4.031 * MM, 4.171 * MM, 7.391 * MM, 7.531 * MM, 12.094 * MM, 12.234 * MM, 15.454 * MM, 15.594 * MM],
                  4.55 * MM, horizontal=True, min_step=120.0)
    pen.dim((4.031 * MM, 5.323 * MM), (15.594 * MM, 5.323 * MM), (4.031 * MM, 3.65 * MM))
    pen.dim((4.031 * MM, 5.323 * MM), (7.531 * MM, 5.323 * MM), (4.031 * MM, 14.35 * MM))
    pen.dim((7.531 * MM, 5.323 * MM), (12.094 * MM, 5.323 * MM), (7.531 * MM, 14.35 * MM))
    pen.dim((12.094 * MM, 5.323 * MM), (15.594 * MM, 5.323 * MM), (12.094 * MM, 14.35 * MM))
    pen.dim_chain([5.323 * MM, 5.463 * MM, 9.183 * MM, 9.323 * MM, 9.423 * MM, 9.563 * MM, 13.283 * MM, 13.423 * MM],
                  17.35 * MM, horizontal=False, min_step=90.0)
    pen.dim((15.594 * MM, 5.323 * MM), (15.594 * MM, 13.423 * MM), (18.30 * MM, 5.323 * MM), 90.0)
    pen.text("CENTRAL BOARDWALK", (9.45 * MM, 9.373 * MM), 1.9, "A-TEXT", "MIDDLE_CENTER", rot=90.0)
    pen.text("(W=4.56m, FFL=+0.640)", (10.15 * MM, 9.373 * MM), 1.7, "A-TEXT", "MIDDLE_CENTER", rot=90.0)
    pen.leader([(6.58 * MM, 9.373 * MM), (6.58 * MM, 14.8 * MM), (4.5 * MM, 14.8 * MM)],
               "100mm CLEAR GAP BETWEEN SHOP DECKS + DOUBLE JALI", "MIDDLE_RIGHT")


def draw_shop_detail_plan(pen: Pen, data: dict, shop_id: str) -> None:
    """A-004 Right (1:25): Enlarged Shop Bay Plan (S-01 typical OR S-12 open-jali variant)."""
    sm = next(s for s in data["shops"] if s["shop_id"] == shop_id)
    b = sm["deck_bbox_m"]
    _draw_detailed_bay(pen, data, x_lim=(b[0] - 0.15, b[3] + 0.15), y_lim=(b[1] - 0.15, b[4] + 0.15),
                       shop_ids={shop_id}, title_note=shop_id, show_roof_beams=False)
    pen.dim((b[0] * MM, b[1] * MM), ((b[0] + 0.14) * MM, b[1] * MM), (b[0] * MM, (b[1] - 0.45) * MM))
    pen.dim(((b[0] + 0.14) * MM, b[1] * MM), ((b[3] - 0.14) * MM, b[1] * MM), ((b[0] + 0.14) * MM, (b[1] - 0.45) * MM))
    pen.dim(((b[3] - 0.14) * MM, b[1] * MM), (b[3] * MM, b[1] * MM), ((b[3] - 0.14) * MM, (b[1] - 0.45) * MM))
    pen.dim((b[0] * MM, b[1] * MM), (b[3] * MM, b[1] * MM), (b[0] * MM, (b[1] - 0.90) * MM))
    pen.dim((b[0] * MM, b[1] * MM), (b[0] * MM, (b[1] + 0.14) * MM), ((b[0] - 0.45) * MM, b[1] * MM), 90.0)
    pen.dim((b[0] * MM, (b[1] + 0.14) * MM), (b[0] * MM, (b[4] - 0.14) * MM), ((b[0] - 0.45) * MM, (b[1] + 0.14) * MM), 90.0)
    pen.dim((b[0] * MM, b[1] * MM), (b[0] * MM, b[4] * MM), ((b[0] - 0.90) * MM, b[1] * MM), 90.0)
    pen.leader([((b[0] + 1.1) * MM, b[1] * MM), ((b[0] + 1.1) * MM, (b[4] + 0.35) * MM)],
               "2x JALI.USDZ (1608x20x1000mm) + RAIL + TRANSLUCENT PANEL", "MIDDLE_LEFT", 1.55)
    if sm["north_wall_open_backing"]:
        pen.leader([((b[0] + 2.5) * MM, b[4] * MM), ((b[0] + 2.5) * MM, (b[4] + 0.65) * MM)],
                   "NO LOWER PANEL (+0.64..+1.74m) ON NORTH JALI (S-12/S-16)", "MIDDLE_LEFT", 1.55)
    else:
        pen.leader([(b[0] * MM, (b[1] + 2.0) * MM), ((b[0] - 0.5) * MM, (b[1] + 2.8) * MM)],
                   "0mm TRANSLUCENT REAR PANEL + 100x100mm RAILS (SPEC MISSING)", "MIDDLE_RIGHT", 1.55)


def draw_roof_plan(pen: Pen, data: dict) -> None:
    """A-005 Roof Plan (1:100) showing pitched shop roofs (37.8 deg), flat walkway canopies, & purlins."""
    objs = data["objects"]
    # 1. Boardwalks, stairs & shop footprint faintly dashed for orientation
    for o in objs:
        if o["kind"] in ("walkway_deck", "stair_tread", "shop_deck"):
            b = o["bbox_m"]
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-HIDDEN")

    # 2. Structural purlins, cross beams & rafters dashed beneath roof translucent sheets
    for o in objs:
        if o["kind"] == "beam_purlin":
            b = o["bbox_m"]
            if b[5] > 3.5:
                pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-HIDDEN")

    # 3. Sloped roofs (Component#15) & Flat Walkway Canopies (Component#14) + Fascias
    for o in objs:
        if o["kind"] == "roof_sheet":
            b = o["bbox_m"]
            rpoly = rect_poly(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM)
            pen.outline(rpoly, "A-ROOF")
            is_flat = abs(b[5] - b[2]) < 0.05
            cx, cy = (b[0] + b[3]) * 500.0, (b[1] + b[4]) * 500.0
            if is_flat:
                pen.hatch(rpoly, "A-HATCH", "NET", scale=450.0)
                pen.text("CANOPY +6.75m", (cx, cy), 1.25, "A-ROOF", "MIDDLE_CENTER")
            else:
                pen.hatch(rpoly, "A-HATCH", "ANSI31", scale=350.0, angle=0.0 if (cx < 10000 or (20000 < cx < 29000)) else 90.0)
                # Slope direction arrow away from central spine
                is_west_slope = cx < 9812 or (20000 < cx < 29060)
                dx = -1 if is_west_slope else +1
                pen.line((cx - dx * 950, cy), (cx + dx * 950, cy), "A-ROOF")
                pen.pline([(cx + dx * 550, cy + 250), (cx + dx * 950, cy), (cx + dx * 550, cy - 250)], "A-ROOF")
                pen.text("37.8 deg", (cx, cy + pen.paper(2.0)), 1.4, "A-ROOF", "BOTTOM_CENTER")
        elif o["kind"] == "roof_fascia":
            b = o["bbox_m"]
            pen.rect(b[0] * MM, b[1] * MM, b[3] * MM, b[4] * MM, "A-ROOF")

    # 4. Ridge level labels & Pavilion titles
    for cl, (rx0, ry) in (("SW", (7.48, 4.92)), ("NW", (7.48, 28.21)), ("SE", (26.72, 4.92)), ("NE", (26.72, 28.21))):
        pen.text(f"{cl} PAVILION RIDGE +6.91m", ((rx0 + 2.3) * MM, (ry - 0.5) * MM), 1.7, "A-ROOF", "TOP_CENTER")

    _draw_grids(pen, y_min_m=3.8, y_max_m=38.2, x_min_m=2.5, x_max_m=36.3)
    pen.dim_chain([3.280 * MM, 4.031 * MM, 7.531 * MM, 12.094 * MM, 15.594 * MM, 16.340 * MM],
                  2.4 * MM, horizontal=True, min_step=150.0)
    pen.dim((3.280 * MM, 4.923 * MM), (16.340 * MM, 4.923 * MM), (3.280 * MM, 0.8 * MM))
    pen.dim((22.526 * MM, 4.923 * MM), (35.592 * MM, 4.923 * MM), (22.526 * MM, 0.8 * MM))
    pen.dim((35.592 * MM, 4.923 * MM), (35.592 * MM, 13.823 * MM), (37.8 * MM, 4.923 * MM), 90.0)
    pen.dim((35.592 * MM, 28.214 * MM), (35.592 * MM, 37.114 * MM), (37.8 * MM, 28.214 * MM), 90.0)
