"""3D B-rep slicing and analytic hidden-line removal for Artisan Apartments (APARTSFINAL.skp)."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Iterable

from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union

MM = 1000.0

LAYER_PRIORITY = {
    "A-WALL": 100,
    "A-COLUMN": 96,
    "A-ROOF": 94,
    "A-WALL-PARTITION": 90,
    "A-DOOR": 86,
    "A-WINDOW": 84,
    "A-STAIR": 80,
    "A-FLOOR": 76,
    "A-ELEVATION": 74,
    "A-DETAIL": 70,
    "A-SITE": 60,
    "A-HIDDEN": 40,
}


def view_transform(view_side: str, pt_m: Iterable[float]) -> tuple[float, float, float]:
    """Map world (x, y, z) metres to (u, v, depth) mm (+depth away from viewer)."""
    x, y, z = pt_m
    if view_side == "S":
        return (x * MM, z * MM, y * MM)
    if view_side == "N":
        return (-x * MM, z * MM, -y * MM)
    if view_side == "E":
        return (y * MM, z * MM, -x * MM)
    if view_side == "W":
        return (-y * MM, z * MM, x * MM)
    raise ValueError(f"Unknown view_side: {view_side}")


def _ear_clip_3d_as_indices(pts: list[tuple[float, float, float]]) -> list[tuple[int, int, int]]:
    n = len(pts)
    if n < 3:
        return []
    if n == 3:
        return [(0, 1, 2)]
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
        if cross_dot_n(a, b, c) > 1e-6 and not any(k not in (ia, ib, ic) and in_tri(pts[k], a, b, c) for k in rem):
            tris.append((ia, ib, ic))
            rem.pop(i % m)
            i %= len(rem)
            continue
        i = (i + 1) % m
    if len(rem) == 3:
        tris.append((rem[0], rem[1], rem[2]))
    return tris


def slice_faces_plane(faces: list[dict], signed_dist_fn, proj_2d_fn, eps: float = 2e-5) -> tuple[list[Polygon], list[LineString]]:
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
            if len(hits) > 2:
                dx = max(h[0] for h in hits) - min(h[0] for h in hits)
                dy = max(h[1] for h in hits) - min(h[1] for h in hits)
                hits.sort(key=lambda h: h[0 if dx >= dy else 1])
            for k in range(0, len(hits) - 1, 2):
                a, b = hits[k], hits[k + 1]
                if math.hypot(a[0] - b[0], a[1] - b[1]) > 0.5:
                    segs.append(LineString([(round(a[0], 2), round(a[1], 2)), (round(b[0], 2), round(b[1], 2))]))
    if not segs:
        return [], []
    merged = unary_union(segs)
    polys = [p for p in polygonize(merged) if p.area > 5.0]
    poly_union = unary_union(polys) if polys else Polygon()
    open_segs = [
        g for g in (merged.geoms if hasattr(merged, "geoms") else [merged])
        if isinstance(g, LineString) and g.length > 0.5 and (poly_union.is_empty or g.difference(poly_union.boundary).length > 0.5)
    ]
    return list(polys), open_segs


def slice_horizontal_mm(obj: dict, z_cut_m: float) -> tuple[list[Polygon], list[LineString]]:
    b = obj["bbox_m"]
    if not (b[2] - 1e-4 <= z_cut_m <= b[5] + 1e-4):
        return [], []
    return slice_faces_plane(obj["faces"], lambda p: p[2] - z_cut_m, lambda p: (p[0], p[1]))


def slice_vertical_mm(obj: dict, view_side: str, coord_m: float) -> tuple[list[Polygon], list[LineString]]:
    b = obj["bbox_m"]
    c0, c1 = (b[1], b[4]) if view_side in ("S", "N") else (b[0], b[3])
    if not (c0 - 1e-4 <= coord_m <= c1 + 1e-4):
        return [], []
    dist_fn = (lambda p: p[1] - coord_m) if view_side in ("S", "N") else (lambda p: p[0] - coord_m)
    proj_fn = {
        "S": lambda p: (p[0], p[2]),
        "N": lambda p: (-p[0], p[2]),
        "E": lambda p: (p[1], p[2]),
        "W": lambda p: (-p[1], p[2]),
    }[view_side]
    return slice_faces_plane(obj["faces"], dist_fn, proj_fn)


def _clip_poly_min_depth(pts: list[tuple[float, float, float]], d_min: float) -> list[tuple[float, float, float]]:
    thresh = d_min - 0.1
    if all(p[2] >= thresh for p in pts):
        return pts
    if all(p[2] < thresh for p in pts):
        return []
    out: list[tuple[float, float, float]] = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        da, db = a[2] - thresh, b[2] - thresh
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


def _clip_segment_against_triangle(a, b, tri) -> tuple[float, float] | None:
    p0, p1, p2, min_u, max_u, min_v, max_v, tri_min_d, _, nx, ny, nd, dd = tri
    seg_max_d = max(a[2], b[2])
    if tri_min_d >= seg_max_d - 0.5:
        return None
    u0, v0, d0 = a
    u1, v1, d1 = b
    if max(u0, u1) <= min_u or min(u0, u1) >= max_u or max(v0, v1) <= min_v or min(v0, v1) >= max_v:
        return None
    area2 = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
    if abs(area2) < 1e-3:
        return None
    sign = 1.0 if area2 > 0 else -1.0
    du, dv = u1 - u0, v1 - v0
    t_enter, t_exit = 0.0, 1.0
    verts = (p0, p1, p2)
    for k in range(3):
        ea, eb = verts[k], verts[(k + 1) % 3]
        ex, ey = eb[0] - ea[0], eb[1] - ea[1]
        elen = math.hypot(ex, ey)
        if elen < 1e-6:
            return None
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
    if abs(nd) < 1e-6:
        return None
    dt0 = (-dd - nx * (u0 + t_enter * du) - ny * (v0 + t_enter * dv)) / nd
    dt1 = (-dd - nx * (u0 + t_exit * du) - ny * (v0 + t_exit * dv)) / nd
    de0 = d0 + t_enter * (d1 - d0)
    de1 = d0 + t_exit * (d1 - d0)
    f0, f1 = de0 - dt0 - 0.5, de1 - dt1 - 0.5
    if f0 <= 0.0 and f1 <= 0.0:
        return None
    if f0 > 0.0 and f1 > 0.0:
        return (t_enter, t_exit)
    tc = t_enter + (-f0 / (f1 - f0)) * (t_exit - t_enter)
    return (t_enter, tc) if f0 > 0.0 else (tc, t_exit)


def _merge_collinear_segments(raw_edges: list[tuple[tuple[float, float], tuple[float, float], str]]):
    buckets: dict[tuple[int, int], list] = defaultdict(list)
    for (x0, y0), (x1, y1), layer in raw_edges:
        dx, dy = x1 - x0, y1 - y0
        if math.hypot(dx, dy) < 1.5:
            continue
        ang = math.atan2(dy, dx) % math.pi
        if abs(ang - math.pi) < 1e-4:
            ang = 0.0
        ux, uy = math.cos(ang), math.sin(ang)
        perp = -uy * x0 + ux * y0
        t0, t1 = ux * x0 + uy * y0, ux * x1 + uy * y1
        if t1 < t0:
            t0, t1 = t1, t0
        key = (round(ang * 2000), round(perp * 2))
        buckets[key].append((t0, t1, layer, ux, uy, perp))

    out = []
    for items in buckets.values():
        items.sort(key=lambda it: (-LAYER_PRIORITY.get(it[2], 50), -(it[1] - it[0])))
        covered: list[tuple[float, float]] = []
        per_layer: dict[str, list[tuple[float, float]]] = defaultdict(list)
        ux, uy, perp = items[0][3], items[0][4], items[0][5]
        for t0, t1, layer, _, _, _ in items:
            rem = [(t0, t1)]
            for c0, c1 in covered:
                rem = _subtract_intervals(rem, (c0, c1))
                if not rem:
                    break
            for r0, r1 in rem:
                if r1 - r0 >= 1.5:
                    per_layer[layer].append((r0, r1))
            covered.append((t0, t1))
        for layer, spans in per_layer.items():
            spans.sort()
            merged: list[list[float]] = []
            for s0, s1 in spans:
                if merged and s0 <= merged[-1][1] + 1.5:
                    merged[-1][1] = max(merged[-1][1], s1)
                else:
                    merged.append([s0, s1])
            for s0, s1 in merged:
                if s1 - s0 >= 1.5:
                    out.append((
                        (round(ux * s0 - uy * perp, 2), round(uy * s0 + ux * perp, 2)),
                        (round(ux * s1 - uy * perp, 2), round(uy * s1 + ux * perp, 2)),
                        layer,
                    ))
    return out


def project_hidden_lines(
    objects_with_layers: list[tuple[dict, str, bool]],
    view_side: str,
    clip_depth_mm: float | None = None,
) -> list[tuple[tuple[float, float], tuple[float, float], str]]:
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
            for i in range(n):
                a, b = pts_v[i], pts_v[(i + 1) % n]
                if clip_depth_mm is not None and abs(a[2] - clip_depth_mm) < 0.2 and abs(b[2] - clip_depth_mm) < 0.2:
                    continue
                if math.hypot(a[0] - b[0], a[1] - b[1]) >= 1.0:
                    candidate_edges.append((a, b, layer))

            if is_occluder and face.get("mat") != "Clear_Glazing":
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
                    occluders.append((
                        p0, p1, p2,
                        min(p0[0], p1[0], p2[0]), max(p0[0], p1[0], p2[0]),
                        min(p0[1], p1[1], p2[1]), max(p0[1], p1[1], p2[1]),
                        min(p0[2], p1[2], p2[2]), max(p0[2], p1[2], p2[2]),
                        nx, ny, nd, dd,
                    ))

    # Coarse spatial bucketing in U (buckets of 2000mm) makes 40-flat projection run in < 1s
    buckets_occ: dict[int, list] = defaultdict(list)
    for tri in occluders:
        b0, b1 = int(math.floor(tri[3] / 2000.0)), int(math.floor(tri[4] / 2000.0))
        for bk in range(b0, b1 + 1):
            buckets_occ[bk].append(tri)

    raw_visible = []
    for a, b, layer in candidate_edges:
        rem = [(0.0, 1.0)]
        eu0, eu1 = min(a[0], b[0]), max(a[0], b[0])
        ev0, ev1 = min(a[1], b[1]), max(a[1], b[1])
        ed1 = max(a[2], b[2])
        b0, b1 = int(math.floor(eu0 / 2000.0)), int(math.floor(eu1 / 2000.0))
        seen = set()
        for bk in range(b0, b1 + 1):
            for tri in buckets_occ.get(bk, ()):
                tid = id(tri)
                if tid in seen:
                    continue
                seen.add(tid)
                if tri[7] >= ed1 - 0.5:
                    continue
                if tri[4] <= eu0 or tri[3] >= eu1 or tri[6] <= ev0 or tri[5] >= ev1:
                    continue
                occ = _clip_segment_against_triangle(a, b, tri)
                if occ is not None:
                    rem = _subtract_intervals(rem, occ)
                    if not rem:
                        break
            if not rem:
                break
        u0, v0, _ = a
        du, dv = b[0] - u0, b[1] - v0
        for t0, t1 in rem:
            pA, pB = (u0 + t0 * du, v0 + t0 * dv), (u0 + t1 * du, v0 + t1 * dv)
            if math.hypot(pA[0] - pB[0], pA[1] - pB[1]) >= 1.5:
                raw_visible.append((pA, pB, layer))
    return _merge_collinear_segments(raw_visible)
