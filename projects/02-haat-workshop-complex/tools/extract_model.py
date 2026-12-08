"""Extract complete architectural B-rep geometry and shop taxonomy from HAATFINAL.skp.

Produces lightweight exact B-rep cache at projects/02-haat-workshop-complex/out/model_extract.json
with Datum normalized to FGL / Pier Base = +-0.000 m (also storing raw SKP Z offset +0.500 m),
all 16 shops systematically numbered S-01..S-16 across 4 Pavilion Clusters (SW, NW, SE, NE),
exact structural members, stair flights, piers, walkway decks, and USDZ proxies/hulls.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
from ctypes import Structure, byref, c_bool, c_double, c_int32, c_size_t, c_uint8, c_void_p
from pathlib import Path

import numpy as np
from shapely.geometry import MultiPoint

HAAT_ROOT = Path(__file__).resolve().parent.parent
def _find_sdk():
    """Folder holding SketchUpAPI.dll: $SKETCHUP_SDK, a standard install, or D:\\sketchup\\SketchUp."""
    env = os.environ.get("SKETCHUP_SDK")
    if env:
        return Path(env)
    for base in (Path(r"C:\Program Files\SketchUp"), Path(r"C:\Program Files (x86)\SketchUp")):
        for cand in sorted(base.glob("SketchUp 20*/SketchUp"), reverse=True):
            if (cand / "SketchUpAPI.dll").exists():
                return cand
    return Path(r"D:\sketchup\SketchUp")


DEFAULT_SDK = _find_sdk()
DEFAULT_SKP = HAAT_ROOT / "model" / "HAATFINAL.skp"
DEFAULT_OUT = HAAT_ROOT / "out" / "model_extract.json"
IN2M = 0.0254
# Shift Z by +0.500 m so Pier Base / Courtyard FGL = +-0.000 m and Walkway/Shop FFL = +0.640 m
Z_DATUM_SHIFT = 0.500


class Ref(Structure):
    _fields_ = [("ptr", c_void_p)]


class Point3D(Structure):
    _fields_ = [("x", c_double), ("y", c_double), ("z", c_double)]


class Vector3D(Structure):
    _fields_ = [("x", c_double), ("y", c_double), ("z", c_double)]


class BoundingBox3D(Structure):
    _fields_ = [("min_point", Point3D), ("max_point", Point3D)]


class Color(Structure):
    _fields_ = [("red", c_uint8), ("green", c_uint8), ("blue", c_uint8), ("alpha", c_uint8)]


class Transformation(Structure):
    _fields_ = [("values", c_double * 16)]


def xf_to_mat(xf: Transformation) -> np.ndarray:
    return np.array(list(xf.values), dtype=np.float64).reshape(4, 4).T


def read_str(api, getter, *args) -> str:
    s = Ref()
    api.SUStringCreate(byref(s))
    try:
        if getter(*args, byref(s)) != 0:
            return ""
        n = c_size_t()
        api.SUStringGetUTF8Length(s, byref(n))
        buf = ctypes.create_string_buffer(n.value + 1)
        api.SUStringGetUTF8(s, n.value + 1, buf, byref(c_size_t()))
        return buf.value.decode("utf-8", errors="replace")
    finally:
        api.SUStringRelease(byref(s))


def box_faces_from_bbox(mn: list[float], mx: list[float], mat: str) -> list[dict]:
    """Create 6 clean quad faces representing an exact world-aligned 3D bounding box."""
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    if abs(x1 - x0) < 0.005:
        x0 -= 0.01
        x1 += 0.01
    if abs(y1 - y0) < 0.005:
        y0 -= 0.01
        y1 += 0.01
    pts_list = [
        [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0]],
        [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]],
        [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]],
        [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]],
        [[x0, y0, z0], [x0, y1, z0], [x0, y1, z1], [x0, y0, z1]],
        [[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]],
    ]
    return [{"pts": pts, "mat": mat} for pts in pts_list]


def identify_shop(cx: float, cy: float) -> tuple[str, str]:
    """Assign shop ID (S-01..S-16) and Pavilion Cluster (SW, NW, SE, NE) from deck centroid."""
    is_east_walkway = cx > 20.0
    is_north_cluster = cy > 21.0
    cluster = ("N" if is_north_cluster else "S") + ("E" if is_east_walkway else "W")

    if cluster == "SW":
        base = 1
    elif cluster == "NW":
        base = 5
    elif cluster == "SE":
        base = 9
    else:
        base = 13

    # Within each 4-shop cluster: West-South=0, West-North=1, East-South=2, East-North=3
    is_right_side = (cx > 9.8) if not is_east_walkway else (cx > 29.0)
    mid_y = 32.66 if is_north_cluster else 9.37
    is_top_bay = cy > mid_y
    offset = (2 if is_right_side else 0) + (1 if is_top_bay else 0)
    return f"S-{base + offset:02d}", cluster


def extract(skp_path: Path, sdk_dir: Path) -> dict:
    os.add_dll_directory(str(sdk_dir))
    api = ctypes.CDLL(str(sdk_dir / "SketchUpAPI.dll"))
    for fn in ("SUGroupToDrawingElement", "SUComponentInstanceToDrawingElement"):
        getattr(api, fn).restype = Ref

    api.SUInitialize()
    try:
        model = Ref()
        status = c_int32()
        res = api.SUModelCreateFromFileWithStatus(byref(model), str(skp_path).encode("utf-8"), byref(status))
        if res != 0:
            raise RuntimeError(f"Failed to open {skp_path}: SUResult={res}")

        units = c_int32()
        api.SUModelGetUnits(model, byref(units))
        unit_names = {0: "Inches", 1: "Feet", 2: "Millimeters", 3: "Centimeters", 4: "Meters", 5: "Yards"}

        loc = Ref()
        geo = {"lat": None, "lon": None, "north_angle_deg": 0.0}
        if api.SUModelGetLocation(model, byref(loc)) == 0:
            lat, lon, na = c_double(), c_double(), c_double()
            if api.SULocationGetLatLong(loc, byref(lat), byref(lon)) == 0:
                geo["lat"] = round(float(lat.value), 6)
                geo["lon"] = round(float(lon.value), 6)
            if api.SULocationGetNorthAngle(loc, byref(na)) == 0:
                geo["north_angle_deg"] = round(float(na.value), 4)

        out_n = c_size_t()
        nm = c_size_t()
        api.SUModelGetNumMaterials(model, byref(nm))
        marr = (Ref * max(1, nm.value))()
        mat_map: dict[int, str] = {}
        materials: list[dict] = []
        if nm.value > 0:
            api.SUModelGetMaterials(model, nm.value, marr, byref(out_n))
            for m in marr[: out_n.value]:
                mname = read_str(api, api.SUMaterialGetName, m)
                col = Color()
                has_col = api.SUMaterialGetColor(m, byref(col)) == 0
                alpha = c_double(1.0)
                api.SUMaterialGetOpacity(m, byref(alpha))
                mat_map[m.ptr] = mname
                materials.append({
                    "name": mname,
                    "rgba": [col.red, col.green, col.blue, col.alpha] if has_col else [180, 180, 180, 255],
                    "opacity": round(float(alpha.value), 3),
                })

        objects: list[dict] = []
        shops_meta: dict[str, dict] = {}
        botanical_hulls: list[dict] = []

        def extract_solid_faces(ents: Ref, M: np.ndarray, inherited_mat: str) -> list[dict]:
            nf = c_size_t()
            api.SUEntitiesGetNumFaces(ents, byref(nf))
            if nf.value == 0:
                return []
            farr = (Ref * nf.value)()
            fn = c_size_t()
            api.SUEntitiesGetFaces(ents, nf.value, farr, byref(fn))
            out = []
            for f in farr[: fn.value]:
                ol = Ref()
                api.SUFaceGetOuterLoop(f, byref(ol))
                nv = c_size_t()
                api.SULoopGetNumVertices(ol, byref(nv))
                va = (Ref * nv.value)()
                nvo = c_size_t()
                api.SULoopGetVertices(ol, nv.value, va, byref(nvo))
                pts = []
                for v in va[: nvo.value]:
                    p = Point3D()
                    api.SUVertexGetPosition(v, byref(p))
                    wp = M @ np.array([p.x, p.y, p.z, 1.0])
                    pts.append([
                        round(float(wp[0] * IN2M), 4),
                        round(float(wp[1] * IN2M), 4),
                        round(float(wp[2] * IN2M + Z_DATUM_SHIFT), 4),
                    ])
                fm, bm = Ref(), Ref()
                api.SUFaceGetFrontMaterial(f, byref(fm))
                api.SUFaceGetBackMaterial(f, byref(bm))
                fmat = (
                    mat_map.get(fm.ptr)
                    or mat_map.get(bm.ptr)
                    or inherited_mat
                )
                out.append({"pts": pts, "mat": fmat})
            return out

        def collect_pts(ents: Ref, M: np.ndarray, pts_out: list[tuple[float, float, float]]) -> None:
            # Fast vectorized vertex collector (avoids per-vertex 4x4 numpy matmul overhead)
            raw_pts: list[tuple[float, float, float]] = []

            def _walk(e: Ref, loc_M: np.ndarray) -> None:
                nf = c_size_t()
                api.SUEntitiesGetNumFaces(e, byref(nf))
                if nf.value > 0:
                    fa = (Ref * nf.value)()
                    fn = c_size_t()
                    api.SUEntitiesGetFaces(e, nf.value, fa, byref(fn))
                    step_f = max(1, fn.value // 3000)
                    for f in fa[: fn.value : step_f]:
                        ol = Ref()
                        api.SUFaceGetOuterLoop(f, byref(ol))
                        nv = c_size_t()
                        api.SULoopGetNumVertices(ol, byref(nv))
                        va = (Ref * nv.value)()
                        nvo = c_size_t()
                        api.SULoopGetVertices(ol, nv.value, va, byref(nvo))
                        for v in va[: nvo.value]:
                            p = Point3D()
                            api.SUVertexGetPosition(v, byref(p))
                            x, y, z = p.x, p.y, p.z
                            wx = loc_M[0, 0] * x + loc_M[0, 1] * y + loc_M[0, 2] * z + loc_M[0, 3]
                            wy = loc_M[1, 0] * x + loc_M[1, 1] * y + loc_M[1, 2] * z + loc_M[1, 3]
                            wz = loc_M[2, 0] * x + loc_M[2, 1] * y + loc_M[2, 2] * z + loc_M[2, 3]
                            raw_pts.append((wx * IN2M, wy * IN2M, wz * IN2M))
                ng2 = c_size_t()
                api.SUEntitiesGetNumGroups(e, byref(ng2))
                if ng2.value > 0:
                    ga2 = (Ref * ng2.value)()
                    gn2 = c_size_t()
                    api.SUEntitiesGetGroups(e, ng2.value, ga2, byref(gn2))
                    for g in ga2[: gn2.value]:
                        xf = Transformation()
                        api.SUGroupGetTransform(g, byref(xf))
                        ge = Ref()
                        api.SUGroupGetEntities(g, byref(ge))
                        _walk(ge, loc_M @ xf_to_mat(xf))
                ni2 = c_size_t()
                api.SUEntitiesGetNumInstances(e, byref(ni2))
                if ni2.value > 0:
                    ia2 = (Ref * ni2.value)()
                    inn2 = c_size_t()
                    api.SUEntitiesGetInstances(e, ni2.value, ia2, byref(inn2))
                    for inst in ia2[: inn2.value]:
                        cd = Ref()
                        api.SUComponentInstanceGetDefinition(inst, byref(cd))
                        xf = Transformation()
                        api.SUComponentInstanceGetTransform(inst, byref(xf))
                        de = Ref()
                        api.SUComponentDefinitionGetEntities(cd, byref(de))
                        _walk(de, loc_M @ xf_to_mat(xf))

            _walk(ents, np.eye(4, dtype=np.float64))
            if not raw_pts:
                return
            arr_l = np.asarray(raw_pts, dtype=np.float64)
            hom = np.column_stack([arr_l / IN2M, np.ones(len(arr_l), dtype=np.float64)])
            w = (M @ hom.T).T
            pts_out.extend(zip((w[:, 0] * IN2M).tolist(), (w[:, 1] * IN2M).tolist(), (w[:, 2] * IN2M + Z_DATUM_SHIFT).tolist()))

        def collect_def_local_sample(cd: Ref) -> np.ndarray:
            """Collect exact local extrema + organic silhouette sample (in inches, hom 4D) ONCE per ComponentDefinition."""
            de = Ref()
            api.SUComponentDefinitionGetEntities(cd, byref(de))
            local_pts: list[tuple[float, float, float]] = []

            def _walk_local(e: Ref, loc_M: np.ndarray) -> None:
                nf = c_size_t()
                api.SUEntitiesGetNumFaces(e, byref(nf))
                if nf.value > 0:
                    fa = (Ref * nf.value)()
                    fn = c_size_t()
                    api.SUEntitiesGetFaces(e, nf.value, fa, byref(fn))
                    # Stride only huge meshes (>20k faces) safely so runtime is < 1s
                    step_f = max(1, fn.value // 8000)
                    for f in fa[: fn.value : step_f]:
                        ol = Ref()
                        api.SUFaceGetOuterLoop(f, byref(ol))
                        nv = c_size_t()
                        api.SULoopGetNumVertices(ol, byref(nv))
                        va = (Ref * nv.value)()
                        nvo = c_size_t()
                        api.SULoopGetVertices(ol, nv.value, va, byref(nvo))
                        for v in va[: nvo.value]:
                            p = Point3D()
                            api.SUVertexGetPosition(v, byref(p))
                            x, y, z = p.x, p.y, p.z
                            local_pts.append((
                                loc_M[0, 0] * x + loc_M[0, 1] * y + loc_M[0, 2] * z + loc_M[0, 3],
                                loc_M[1, 0] * x + loc_M[1, 1] * y + loc_M[1, 2] * z + loc_M[1, 3],
                                loc_M[2, 0] * x + loc_M[2, 1] * y + loc_M[2, 2] * z + loc_M[2, 3],
                            ))
                ng2 = c_size_t()
                api.SUEntitiesGetNumGroups(e, byref(ng2))
                if ng2.value > 0:
                    ga2 = (Ref * ng2.value)()
                    gn2 = c_size_t()
                    api.SUEntitiesGetGroups(e, ng2.value, ga2, byref(gn2))
                    for g in ga2[: gn2.value]:
                        xf = Transformation()
                        api.SUGroupGetTransform(g, byref(xf))
                        ge = Ref()
                        api.SUGroupGetEntities(g, byref(ge))
                        _walk_local(ge, loc_M @ xf_to_mat(xf))
                ni2 = c_size_t()
                api.SUEntitiesGetNumInstances(e, byref(ni2))
                if ni2.value > 0:
                    ia2 = (Ref * ni2.value)()
                    inn2 = c_size_t()
                    api.SUEntitiesGetInstances(e, ni2.value, ia2, byref(inn2))
                    for inst in ia2[: inn2.value]:
                        icd = Ref()
                        api.SUComponentInstanceGetDefinition(inst, byref(icd))
                        xf = Transformation()
                        api.SUComponentInstanceGetTransform(inst, byref(xf))
                        ide = Ref()
                        api.SUComponentDefinitionGetEntities(icd, byref(ide))
                        _walk_local(ide, loc_M @ xf_to_mat(xf))

            _walk_local(de, np.eye(4, dtype=np.float64))
            arr_u = np.asarray(local_pts, dtype=np.float64)
            step = max(1, len(arr_u) // 1200)
            sampled = arr_u[::step]
            extrema_idx = [
                int(np.argmin(arr_u[:, 0])), int(np.argmax(arr_u[:, 0])),
                int(np.argmin(arr_u[:, 1])), int(np.argmax(arr_u[:, 1])),
                int(np.argmin(arr_u[:, 2])), int(np.argmax(arr_u[:, 2])),
            ]
            combined = np.vstack([sampled, arr_u[extrema_idx]])
            return np.column_stack([combined, np.ones(len(combined), dtype=np.float64)])

        def_local_cache: dict[int, np.ndarray] = {}

        def classify_part(role_hint: str, shop_id: str | None, cluster: str | None, faces: list[dict]) -> str:
            arr = np.array([p for f in faces for p in f["pts"]], dtype=np.float64)
            mn, mx = arr.min(axis=0), arr.max(axis=0)
            dx, dy, dz = mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]
            mat = faces[0]["mat"]

            if role_hint == "walkway":
                return "walkway_deck"
            if role_hint == "Component#1":
                return "stair_tread"
            if role_hint == "Component#2":
                return "stair_stringer"
            if role_hint == "Component#3":
                return "pier"
            if role_hint == "Component#4":
                return "shop_deck"
            if role_hint in ("Component#5", "Component#6"):
                return "column"
            if role_hint in ("Component#7", "Component#8", "Component#11", "Component#12", "Component#13"):
                return "beam_purlin"
            if role_hint in ("Component#14", "Component#15"):
                return "roof_sheet"
            if "Roof" in role_hint or mn[2] > 2.8:
                return "roof_fascia"
            if mat == "[Translucent Glass Gray]" or min(dx, dy) < 0.02:
                return "wall_panel"
            return "structure_misc"

        def walk_shop(ents: Ref, M: np.ndarray, shop_id: str, cluster: str, cur_mat: str, comp_tag: str = "") -> None:
            faces = extract_solid_faces(ents, M, cur_mat)
            if faces:
                arr = np.array([p for f in faces for p in f["pts"]], dtype=np.float64)
                mn = [round(float(v), 4) for v in arr.min(axis=0)]
                mx = [round(float(v), 4) for v in arr.max(axis=0)]
                kind = classify_part(comp_tag, shop_id, cluster, faces)
                objects.append({
                    "id": len(objects),
                    "kind": kind,
                    "comp": comp_tag or "group",
                    "shop_id": shop_id,
                    "cluster": cluster,
                    "mat": faces[0]["mat"],
                    "bbox_m": [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]],
                    "faces": faces,
                })

            ng2 = c_size_t()
            api.SUEntitiesGetNumGroups(ents, byref(ng2))
            if ng2.value > 0:
                ga2 = (Ref * ng2.value)()
                gn2 = c_size_t()
                api.SUEntitiesGetGroups(ents, ng2.value, ga2, byref(gn2))
                for k, g in enumerate(ga2[: gn2.value]):
                    de = api.SUGroupToDrawingElement(g)
                    mr = Ref()
                    api.SUDrawingElementGetMaterial(de, byref(mr))
                    nx_mat = mat_map.get(mr.ptr, cur_mat)
                    xf = Transformation()
                    api.SUGroupGetTransform(g, byref(xf))
                    ge = Ref()
                    api.SUGroupGetEntities(g, byref(ge))
                    walk_shop(ge, M @ xf_to_mat(xf), shop_id, cluster, nx_mat, f"{comp_tag}/g{k}")

            ni2 = c_size_t()
            api.SUEntitiesGetNumInstances(ents, byref(ni2))
            if ni2.value > 0:
                ia2 = (Ref * ni2.value)()
                inn2 = c_size_t()
                api.SUEntitiesGetInstances(ents, ni2.value, ia2, byref(inn2))
                for inst in ia2[: inn2.value]:
                    cd = Ref()
                    api.SUComponentInstanceGetDefinition(inst, byref(cd))
                    cdn = read_str(api, api.SUComponentDefinitionGetName, cd)
                    de = api.SUComponentInstanceToDrawingElement(inst)
                    mr = Ref()
                    api.SUDrawingElementGetMaterial(de, byref(mr))
                    nx_mat = mat_map.get(mr.ptr, cur_mat)
                    xf = Transformation()
                    api.SUComponentInstanceGetTransform(inst, byref(xf))
                    ce = Ref()
                    api.SUComponentDefinitionGetEntities(cd, byref(ce))
                    walk_shop(ce, M @ xf_to_mat(xf), shop_id, cluster, nx_mat, cdn)

        root = Ref()
        api.SUModelGetEntities(model, byref(root))

        # 1. Traverse all 19 root groups
        ng = c_size_t()
        api.SUEntitiesGetNumGroups(root, byref(ng))
        ga = (Ref * ng.value)()
        gn = c_size_t()
        api.SUEntitiesGetGroups(root, ng.value, ga, byref(gn))
        for idx, g in enumerate(ga[: gn.value]):
            xf = Transformation()
            api.SUGroupGetTransform(g, byref(xf))
            Mg = xf_to_mat(xf)
            ge = Ref()
            api.SUGroupGetEntities(g, byref(ge))
            nf = c_size_t()
            api.SUEntitiesGetNumFaces(ge, byref(nf))
            if nf.value > 0:
                # Walkway or bridge slab
                faces = extract_solid_faces(ge, Mg, "default")
                arr = np.array([p for f in faces for p in f["pts"]], dtype=np.float64)
                mn = [round(float(v), 4) for v in arr.min(axis=0)]
                mx = [round(float(v), 4) for v in arr.max(axis=0)]
                objects.append({
                    "id": len(objects),
                    "kind": "walkway_deck",
                    "comp": f"walkway_{idx}",
                    "shop_id": None,
                    "cluster": "COMMON",
                    "mat": "default",
                    "bbox_m": [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]],
                    "faces": faces,
                })
            else:
                # Shop bay: determine shop ID from deck (Component#4) centroid
                ni_s = c_size_t()
                api.SUEntitiesGetNumInstances(ge, byref(ni_s))
                ia_s = (Ref * ni_s.value)()
                inn_s = c_size_t()
                api.SUEntitiesGetInstances(ge, ni_s.value, ia_s, byref(inn_s))
                deck_pts = []
                for inst in ia_s[: inn_s.value]:
                    cd = Ref()
                    api.SUComponentInstanceGetDefinition(inst, byref(cd))
                    if read_str(api, api.SUComponentDefinitionGetName, cd) == "Component#4":
                        ixf = Transformation()
                        api.SUComponentInstanceGetTransform(inst, byref(ixf))
                        ce = Ref()
                        api.SUComponentDefinitionGetEntities(cd, byref(ce))
                        collect_pts(ce, Mg @ xf_to_mat(ixf), deck_pts)
                darr = np.array(deck_pts, dtype=np.float64)
                dmn, dmx = darr.min(axis=0), darr.max(axis=0)
                cx, cy = float((dmn[0] + dmx[0]) * 0.5), float((dmn[1] + dmx[1]) * 0.5)
                shop_id, cluster = identify_shop(cx, cy)
                shops_meta[shop_id] = {
                    "shop_id": shop_id,
                    "cluster": cluster,
                    "deck_bbox_m": [round(float(v), 4) for v in (*dmn[:3], *dmx[:3])],
                    "clear_x_m": round(float(dmx[0] - dmn[0]), 4),
                    "clear_y_m": round(float(dmx[1] - dmn[1]), 4),
                    "area_m2": round(float((dmx[0] - dmn[0]) * (dmx[1] - dmn[1])), 3),
                    "has_walkway_canopy": float(dmx[0] - dmn[0]) < 4.0 and (
                        any(k in ("SW", "NW") for k in (cluster,)) and cx < 8.0
                        or any(k in ("SE", "NE") for k in (cluster,)) and cx < 27.0
                    ),
                    "north_wall_open_backing": False,
                }
                walk_shop(ge, Mg, shop_id, cluster, "default", "")

        # Detect north-wall backing variation across the 16 shops
        for o in objects:
            if o["kind"] == "wall_panel" and o["shop_id"]:
                sm = shops_meta[o["shop_id"]]
                mn_z = o["bbox_m"][2]
                # North Gable panel starts at Z ~ 1.74m (raw 1.24m) vs 0.64m (raw 0.14m)
                if mn_z > 1.50 and o["bbox_m"][5] > 6.0:
                    sm["north_wall_open_backing"] = True

        # 2. Traverse all 139 root component instances (stairs, walkway piers, Jalis, Bench, Maple_tree, Sumele)
        ni = c_size_t()
        api.SUEntitiesGetNumInstances(root, byref(ni))
        ia = (Ref * ni.value)()
        inn = c_size_t()
        api.SUEntitiesGetInstances(root, ni.value, ia, byref(inn))
        for ridx, inst in enumerate(ia[: inn.value]):
            cd = Ref()
            api.SUComponentInstanceGetDefinition(inst, byref(cd))
            cdn = read_str(api, api.SUComponentDefinitionGetName, cd)
            xf = Transformation()
            api.SUComponentInstanceGetTransform(inst, byref(xf))
            Mi = xf_to_mat(xf)
            de = Ref()
            api.SUComponentDefinitionGetEntities(cd, byref(de))

            if cdn in ("Component#1", "Component#2", "Component#3"):
                faces = extract_solid_faces(de, Mi, "default")
                arr = np.array([p for f in faces for p in f["pts"]], dtype=np.float64)
                mn = [round(float(v), 4) for v in arr.min(axis=0)]
                mx = [round(float(v), 4) for v in arr.max(axis=0)]
                kind = {"Component#1": "stair_tread", "Component#2": "stair_stringer", "Component#3": "pier"}[cdn]
                objects.append({
                    "id": len(objects),
                    "kind": kind,
                    "comp": cdn,
                    "shop_id": None,
                    "cluster": "COMMON",
                    "mat": "default",
                    "bbox_m": [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]],
                    "faces": faces,
                })
            elif any(k in cdn for k in ("Jali", "Bench", "Maple_tree", "Sumele")):
                if cd.ptr not in def_local_cache:
                    def_local_cache[cd.ptr] = collect_def_local_sample(cd)
                local_hom = def_local_cache[cd.ptr]
                w = (Mi @ local_hom.T).T
                arr = np.column_stack([w[:, 0] * IN2M, w[:, 1] * IN2M, w[:, 2] * IN2M + Z_DATUM_SHIFT])
                mn = [round(float(v), 4) for v in arr.min(axis=0)]
                mx = [round(float(v), 4) for v in arr.max(axis=0)]
                if "Jali" in cdn:
                    cx, cy = (mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5
                    # Check if inside any shop XY box (0.2m tol) or stray (Y > 40)
                    sid, cl = None, "STRAY"
                    if cy < 40.0:
                        for s_k, s_m in shops_meta.items():
                            db = s_m["deck_bbox_m"]
                            if db[0] - 0.25 <= cx <= db[3] + 0.25 and db[1] - 0.25 <= cy <= db[4] + 0.25:
                                sid, cl = s_k, s_m["cluster"]
                                break
                    kind = "jali_stray" if cy > 40.0 else "jali_screen"
                    objects.append({
                        "id": len(objects),
                        "kind": kind,
                        "comp": cdn,
                        "shop_id": sid,
                        "cluster": cl,
                        "mat": "Jali",
                        "bbox_m": [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]],
                        "faces": box_faces_from_bbox(mn, mx, "Jali"),
                    })
                elif "Bench" in cdn:
                    objects.append({
                        "id": len(objects),
                        "kind": "site_bench",
                        "comp": cdn,
                        "shop_id": None,
                        "cluster": "COURTYARD",
                        "mat": "Bench",
                        "bbox_m": [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]],
                        "faces": box_faces_from_bbox(mn, mx, "Bench"),
                    })
                else:
                    step = max(1, len(arr) // 500)
                    hull_xy = MultiPoint([(float(p[0]), float(p[1])) for p in arr[::step]]).convex_hull
                    hull_xz = MultiPoint([(float(p[0]), float(p[2])) for p in arr[::step]]).convex_hull
                    hull_yz = MultiPoint([(float(p[1]), float(p[2])) for p in arr[::step]]).convex_hull
                    botanical_hulls.append({
                        "name": cdn,
                        "kind": "maple_tree" if "Maple" in cdn else "scale_figure",
                        "bbox_m": [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]],
                        "center_m": [round((mn[i] + mx[i]) * 0.5, 4) for i in range(3)],
                        "hull_xy": [[round(x, 3), round(y, 3)] for x, y in hull_xy.exterior.coords[:-1]] if hasattr(hull_xy, "exterior") else [],
                        "hull_xz": [[round(x, 3), round(z, 3)] for x, z in hull_xz.exterior.coords[:-1]] if hasattr(hull_xz, "exterior") else [],
                        "hull_yz": [[round(y, 3), round(z, 3)] for y, z in hull_yz.exterior.coords[:-1]] if hasattr(hull_yz, "exterior") else [],
                    })

        api.SUModelRelease(byref(model))
        shops_sorted = [shops_meta[k] for k in sorted(shops_meta)]
        return {
            "source_file": skp_path.name,
            "units": unit_names.get(units.value, "Millimeters"),
            "z_datum_shift_m": Z_DATUM_SHIFT,
            "geolocation": geo,
            "materials": materials,
            "shops": shops_sorted,
            "objects": objects,
            "landscape_and_figures": botanical_hulls,
        }
    finally:
        api.SUTerminate()


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract HAATFINAL.skp B-rep geometry and shop catalog.")
    ap.add_argument("--skp", default=str(DEFAULT_SKP))
    ap.add_argument("--sdk", default=str(DEFAULT_SDK))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()

    data = extract(Path(args.skp), Path(args.sdk))
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    from collections import Counter
    kc = Counter(o["kind"] for o in data["objects"])
    open_back = [s["shop_id"] for s in data["shops"] if s["north_wall_open_backing"]]
    print(f"Extracted {len(data['shops'])} shops, {len(data['objects'])} solids, {len(data['landscape_and_figures'])} backdrop items -> {out_path} ({out_path.stat().st_size/1024:.1f} KB)")
    print("  Object breakdown:", dict(sorted(kc.items())))
    print("  Shops with open jali lower backing (+0.14..+1.24 raw / +0.64..+1.74 FGL):", open_back)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
