"""3D B-rep plane slicing and analytic hidden-line vector projection."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Iterable

from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union

MM = 1000.0

# Layer precedence when identical collinear segments coincide across layers
LAYER_PRIORITY = {
    "A-WALL-EXT": 100,
    "A-ROOF": 95,
    "A-COLUMN": 92,
    "A-WALL-INT": 90,
    "A-DOOR": 85,
    "A-WINDOW": 82,
    "A-STAIR": 80,
    "A-SANITARY": 78,
    "A-ELEVATION": 75,
    "A-FURNITURE": 65,
    "A-SITE": 60,
    "A-HIDDEN": 40,
}


def view_transform(view_side: str, pt_m: Iterable[float]) -> tuple[float, float, float]:
    """Map world (x, y, z) in metres to view (u, v, depth) in millimetres (+depth away from viewer)."""
    x, y, z = pt_m
    if view_side == "S":
        return (x * MM, z * MM, y * MM)
    if view_side == "N":
        return (-x * MM, z * MM, -y * MM)
    if view_side == "E":
        return (y * MM, z * MM, -x * MM)
    if view_side == "W":
        return (-y * MM, z * MM, x * MM)
    raise ValueError(f"Unknown view side: {view_side}")


def _newell_2d_area(pts: list[tuple[float, float]]) -> float:
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return 0.5 * s


def _ear_clip_3d_as_indices(pts: list[tuple[float, float, float]]) -> list[tuple[int, int, int]]:
    n = len(pts)
    if n < 3:
        return []
    if n == 3:
        return [(0, 1, 2)]
    # Newell normal
    nx = ny = nz = 0.0
    for i in range(n):
        x1, y1, z1 = pts[i]
        x2, y2, z2 = pts[(i + 1) % n]
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    nl = math.sqrt(nx * nx + ny * ny + nz * nz)
    if nl < 1e-9:
        return []
    nx /= nl
    ny /= nl
    nz /= nl

    def cross_dot_n(a, b, c) -> float:
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        return (uy * vz - uz * vy) * nx + (uz * vx - ux * vz) * ny + (ux * vy - uy * vx) * nz

    def in_tri(p, a, b, c) -> bool:
        return cross_dot_n(a, b, p) >= -1e-6 and cross_dot_n(b, c, p) >= -1e-6 and cross_dot_n(c, a, p) >= -1e-6

    rem = list(range(n))
    tris: list[tuple[int, int, int]] = []
    guard = n * n
    i = 0
    while len(rem) > 3 and guard > 0:
        guard -= 1
        m = len(rem)
        ia, ib, ic = rem[(i - 1) % m], rem[i % m], rem[(i + 1) % m]
        a, b, c = pts[ia], pts[ib], pts[ic]
        if cross_dot_n(a, b, c) > 1e-6:
            if not any(k not in (ia, ib, ic) and in_tri(pts[k], a, b, c) for k in rem):
                tris.append((ia, ib, ic))
                rem.pop(i % m)
                i %= len(rem)
                continue
        i = (i + 1) % m
    if len(rem) == 3:
        tris.append((rem[0], rem[1], rem[2]))
    return tris


def slice_faces_plane(
    faces: list[dict],
    signed_dist_fn,
    proj_2d_fn,
    eps: float = 2e-5,
) -> tuple[list[Polygon], list[LineString]]:
    """Intersect a list of B-rep face dicts with plane signed_dist_fn(p) == 0.

    Returns (closed_polygons_mm, open_segments_mm).
    Uses a tiny offset if any face lies directly coplanar with the cut plane.
    """
    segs: list[LineString] = []
    for f in faces:
        pts = f["pts"]
        ds = [signed_dist_fn(p) + eps for p in pts]
        hits: list[tuple[float, float]] = []
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            d1, d2 = ds[i], ds[j]
            if (d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0):
                t = d1 / (d1 - d2)
                p1, p2 = pts[i], pts[j]
                px = p1[0] + t * (p2[0] - p1[0])
                py = p1[1] + t * (p2[1] - p1[1])
                pz = p1[2] + t * (p2[2] - p1[2])
                u, v = proj_2d_fn((px, py, pz))
                hits.append((u * MM, v * MM))
        if len(hits) >= 2:
            # Sort hits along principal direction to pair cleanly on non-convex faces
            if len(hits) > 2:
                dx = max(h[0] for h in hits) - min(h[0] for h in hits)
                dy = max(h[1] for h in hits) - min(h[1] for h in hits)
                axis = 0 if dx >= dy else 1
                hits.sort(key=lambda h: h[axis])
            for k in range(0, len(hits) - 1, 2):
                a, b = hits[k], hits[k + 1]
                if math.hypot(a[0] - b[0], a[1] - b[1]) > 0.5:
                    segs.append(LineString([(round(a[0], 2), round(a[1], 2)), (round(b[0], 2), round(b[1], 2))]))

    if not segs:
        return [], []
    merged = unary_union(segs)
    polys = [p for p in polygonize(merged) if p.area > 5.0]
    poly_union = unary_union(polys) if polys else Polygon()
    open_segs: list[LineString] = []
    for g in (merged.geoms if hasattr(merged, "geoms") else [merged]):
        if isinstance(g, LineString) and g.length > 0.5:
            if poly_union.is_empty or g.difference(poly_union.boundary).length > 0.5:
                open_segs.append(g)
    return list(polys), open_segs


def slice_horizontal_mm(obj: dict, z_cut_m: float) -> tuple[list[Polygon], list[LineString]]:
    return slice_faces_plane(
        obj["faces"],
        lambda p: p[2] - z_cut_m,
        lambda p: (p[0], p[1]),
    )


def slice_vertical_mm(obj: dict, view_side: str, coord_m: float) -> tuple[list[Polygon], list[LineString]]:
    """Cut B-rep object with vertical plane parallel to picture plane."""
    if view_side in ("S", "N"):
        dist_fn = lambda p: p[1] - coord_m
    else:
        dist_fn = lambda p: p[0] - coord_m
    proj_fn = {
        "S": lambda p: (p[0], p[2]),
        "N": lambda p: (-p[0], p[2]),
        "E": lambda p: (p[1], p[2]),
        "W": lambda p: (-p[1], p[2]),
    }[view_side]
    return slice_faces_plane(obj["faces"], dist_fn, proj_fn)


def _clip_poly_min_depth(pts: list[tuple[float, float, float]], d_min: float) -> list[tuple[float, float, float]]:
    """Sutherland-Hodgman clip keeping depth >= d_min - 0.1."""
    thresh = d_min - 0.1
    if all(p[2] >= thresh for p in pts):
        return pts
    if all(p[2] < thresh for p in pts):
        return []
    out: list[tuple[float, float, float]] = []
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        da = a[2] - thresh
        db = b[2] - thresh
        if da >= 0:
            out.append(a)
            if db < 0:
                t = da / (da - db)
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), thresh))
        elif db >= 0:
            t = da / (da - db)
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), thresh))
    return out


def _subtract_intervals(base: list[tuple[float, float]], cut: tuple[float, float]) -> list[tuple[float, float]]:
    c0, c1 = cut
    if c1 - c0 <= 1e-6:
        return base
    out: list[tuple[float, float]] = []
    for s0, s1 in base:
        if c1 <= s0 + 1e-6 or c0 >= s1 - 1e-6:
            out.append((s0, s1))
        else:
            if c0 > s0 + 1e-6:
                out.append((s0, c0))
            if c1 < s1 - 1e-6:
                out.append((c1, s1))
    return out


def _clip_segment_against_triangle(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    tri: tuple[
        tuple[float, float, float],
        tuple[float, float, float],
        tuple[float, float, float],
        float, float, float, float,  # min_u, max_u, min_v, max_v
        float, float, float, float,  # min_d, nx, ny, nd, dd (plane normal in (u,v,d))
    ],
) -> tuple[float, float] | None:
    """Return occluded parameter sub-interval [t0, t1] in [0, 1] of segment a->b behind tri, or None."""
    p0, p1, p2, min_u, max_u, min_v, max_v, tri_min_d, tri_max_d, nx, ny, nd, dd = tri
    # Quick depth & 2D bounding rejection
    seg_max_d = max(a[2], b[2])
    if tri_min_d >= seg_max_d - 0.5:
        return None
    u0, v0, d0 = a
    u1, v1, d1 = b
    if max(u0, u1) <= min_u or min(u0, u1) >= max_u or max(v0, v1) <= min_v or min(v0, v1) >= max_v:
        return None

    # Clip 2D segment (u0,v0)->(u1,v1) to interior of triangle (p0,p1,p2)
    du, dv = u1 - u0, v1 - v0
    t_enter, t_exit = 0.0, 1.0
    area2 = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
    if abs(area2) < 1e-3:
        return None
    sign = 1.0 if area2 > 0 else -1.0

    verts = (p0, p1, p2)
    for k in range(3):
        ea = verts[k]
        eb = verts[(k + 1) % 3]
        ex, ey = eb[0] - ea[0], eb[1] - ea[1]
        elen = math.hypot(ex, ey)
        if elen < 1e-6:
            return None
        # Positive inside after *sign, inset by 0.2 mm so shared coplanar edges do not self-clip
        c0 = sign * ((u0 - ea[0]) * ey - (v0 - ea[1]) * ex) / elen + 0.2
        # Wait: positive cross(ea->eb, ea->p) is OUTSIDE clockwise/CCW depending on orientation.
        # Correct inside check for CCW triangle: cross(eb-ea, p-ea) = ex*(v-ea_y) - ey*(u-ea_x) >= 0.
    t_enter, t_exit = 0.0, 1.0
    for k in range(3):
        ea = verts[k]
        eb = verts[(k + 1) % 3]
        ex, ey = eb[0] - ea[0], eb[1] - ea[1]
        elen = math.hypot(ex, ey)
        # Signed distance inward from edge k (in mm), shrunk inward by 0.25 mm
        num0 = sign * (ex * (v0 - ea[1]) - ey * (u0 - ea[0])) / elen - 0.25
        denom = sign * (ex * dv - ey * du) / elen
        if abs(denom) < 1e-9:
            if num0 <= 0.0:
                return None
        else:
            t_hit = -num0 / denom
            if denom > 0:
                t_enter = max(t_enter, t_hit)
            else:
                t_exit = min(t_exit, t_hit)
            if t_enter >= t_exit:
                return None

    # Compare depths along [t_enter, t_exit]: plane depth d_tri(u,v) = (-dd - nx*u - ny*v)/nd
    if abs(nd) < 1e-6:
        return None
    dt_enter = (-dd - nx * (u0 + t_enter * du) - ny * (v0 + t_enter * dv)) / nd
    dt_exit = (-dd - nx * (u0 + t_exit * du) - ny * (v0 + t_exit * dv)) / nd
    de_enter = d0 + t_enter * (d1 - d0)
    de_exit = d0 + t_exit * (d1 - d0)

    # Gap f(t) = d_edge(t) - d_tri(t) > 0.5 mm => edge is BEHIND triangle (occluded)
    f0 = de_enter - dt_enter - 0.5
    f1 = de_exit - dt_exit - 0.5
    if f0 <= 0.0 and f1 <= 0.0:
        return None
    if f0 > 0.0 and f1 > 0.0:
        return (t_enter, t_exit)
    t_cross = t_enter + (-f0 / (f1 - f0)) * (t_exit - t_enter)
    if f0 > 0.0:
        return (t_enter, t_cross)
    return (t_cross, t_exit)


def _merge_collinear_segments(raw_edges: list[tuple[tuple[float, float], tuple[float, float], str]]) -> list[tuple[tuple[float, float], tuple[float, float], str]]:
    """Deduplicate coinciding collinear edges, preserving highest layer priority."""
    buckets: dict[tuple[int, int, int], list[tuple[float, float, str, tuple[float, float], tuple[float, float]]]] = defaultdict(list)

    for (x0, y0), (x1, y1), layer in raw_edges:
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if length < 1.5:
            continue
        ang = math.atan2(dy, dx) % math.pi
        if abs(ang - math.pi) < 1e-4:
            ang = 0.0
        ux, uy = math.cos(ang), math.sin(ang)
        perp = -uy * x0 + ux * y0
        t0 = ux * x0 + uy * y0
        t1 = ux * x1 + uy * y1
        if t1 < t0:
            t0, t1 = t1, t0
            pA, pB = (x1, y1), (x0, y0)
        else:
            pA, pB = (x0, y0), (x1, y1)
        key = (round(ang * 2000), round(perp * 2))  # ~0.03 deg & 0.5 mm tolerance
        buckets[(key[0], key[1], 0)].append((t0, t1, layer, pA, pB, ux, uy, perp))

    out: list[tuple[tuple[float, float], tuple[float, float], str]] = []
    for items in buckets.values():
        # Sort by layer priority DESC, then longest interval DESC
        items.sort(key=lambda it: (-LAYER_PRIORITY.get(it[2], 50), -(it[1] - it[0])))
        covered: list[tuple[float, float]] = []
        # Split each edge against higher-priority overlapping segments, union per layer
        per_layer: dict[str, list[tuple[float, float]]] = defaultdict(list)
        ux, uy, perp = items[0][5], items[0][6], items[0][7]
        for t0, t1, layer, _, _, _, _, _ in items:
            rem = [(t0, t1)]
            for c0, c1 in covered:
                rem = _subtract_intervals(rem, (c0, c1))
                if not rem:
                    break
            for r0, r1 in rem:
                if r1 - r0 >= 1.5:
                    per_layer[layer].append((r0, r1))
            # Add full span to covered so lower layers do not duplicate under higher layers
            covered.append((t0, t1))

        for layer, spans in per_layer.items():
            spans.sort()
            merged_spans: list[list[float]] = []
            for s0, s1 in spans:
                if merged_spans and s0 <= merged_spans[-1][1] + 1.5:
                    merged_spans[-1][1] = max(merged_spans[-1][1], s1)
                else:
                    merged_spans.append([s0, s1])
            for s0, s1 in merged_spans:
                if s1 - s0 >= 1.5:
                    ax = round(ux * s0 - uy * perp, 2)
                    ay = round(uy * s0 + ux * perp, 2)
                    bx = round(ux * s1 - uy * perp, 2)
                    by = round(uy * s1 + ux * perp, 2)
                    out.append(((ax, ay), (bx, by), layer))
    return out


def project_hidden_lines(
    objects_with_layers: list[tuple[dict, str, bool]],
    view_side: str,
    clip_depth_mm: float | None = None,
) -> list[tuple[tuple[float, float], tuple[float, float], str]]:
    """Compute exact hidden-line removed vector edges from 3D B-rep faces.

    Args:
        objects_with_layers: list of (obj_dict, target_dxf_layer, occludes_bool).
        view_side: "S", "N", "E", or "W".
        clip_depth_mm: optional section plane depth in mm; everything closer is clipped away.
    """
    occluders = []
    candidate_edges = []

    for obj, layer, is_occluder in objects_with_layers:
        for face in obj["faces"]:
            pts_v = [view_transform(view_side, p) for p in face["pts"]]
            if clip_depth_mm is not None:
                pts_v = _clip_poly_min_depth(pts_v, clip_depth_mm)
                if len(pts_v) < 3:
                    continue

            n = len(pts_v)
            # Collect boundary edges
            for i in range(n):
                a, b = pts_v[i], pts_v[(i + 1) % n]
                # If straddling clip plane, drop edge lying right ON clip plane (handled by section cut!)
                if clip_depth_mm is not None and abs(a[2] - clip_depth_mm) < 0.2 and abs(b[2] - clip_depth_mm) < 0.2:
                    continue
                if math.hypot(a[0] - b[0], a[1] - b[1]) >= 1.0:
                    candidate_edges.append((a, b, layer))

            # Collect opaque front-facing triangles (non-degenerate in (u,v))
            if is_occluder and face.get("mat") != "Double_Glazing":
                for ia, ib, ic in _ear_clip_3d_as_indices(pts_v):
                    p0, p1, p2 = pts_v[ia], pts_v[ib], pts_v[ic]
                    area2 = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
                    if abs(area2) < 2.0:
                        continue
                    ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
                    vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
                    nx = uy * vz - uz * vy
                    ny = uz * vx - ux * vz
                    nd = ux * vy - uy * vx
                    if abs(nd) < 1e-6:
                        continue
                    dd = -(nx * p0[0] + ny * p0[1] + nd * p0[2])
                    min_u = min(p0[0], p1[0], p2[0])
                    max_u = max(p0[0], p1[0], p2[0])
                    min_v = min(p0[1], p1[1], p2[1])
                    max_v = max(p0[1], p1[1], p2[1])
                    min_d = min(p0[2], p1[2], p2[2])
                    max_d = max(p0[2], p1[2], p2[2])
                    occluders.append((p0, p1, p2, min_u, max_u, min_v, max_v, min_d, max_d, nx, ny, nd, dd))

    raw_visible: list[tuple[tuple[float, float], tuple[float, float], str]] = []
    for a, b, layer in candidate_edges:
        rem = [(0.0, 1.0)]
        eu0, eu1 = min(a[0], b[0]), max(a[0], b[0])
        ev0, ev1 = min(a[1], b[1]), max(a[1], b[1])
        ed1 = max(a[2], b[2])
        for tri in occluders:
            if tri[7] >= ed1 - 0.5:
                continue
            if tri[4] <= eu0 or tri[3] >= eu1 or tri[6] <= ev0 or tri[5] >= ev1:
                continue
            occ = _clip_segment_against_triangle(a, b, tri)
            if occ is not None:
                rem = _subtract_intervals(rem, occ)
                if not rem:
                    break
        u0, v0, _ = a
        du, dv = b[0] - u0, b[1] - v0
        for t0, t1 in rem:
            pA = (u0 + t0 * du, v0 + t0 * dv)
            pB = (u0 + t1 * du, v0 + t1 * dv)
            if math.hypot(pA[0] - pB[0], pA[1] - pB[1]) >= 1.5:
                raw_visible.append((pA, pB, layer))

    return _merge_collinear_segments(raw_visible)
