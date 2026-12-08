"""Extract complete architectural geometry and metadata from COTTAGEFINAL.skp.

Uses SketchUp C SDK (SketchUpAPI.dll) to extract exact 3D B-rep faces, holes,
inherited group materials, scenes, shadow/north angle, and simplified botanical
hulls for photorealistic USDZ landscape instances into projects/01-1bhk-cottage/out/model_extract.json.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
from collections import defaultdict
from ctypes import Structure, byref, c_bool, c_double, c_int32, c_size_t, c_uint8, c_void_p
from pathlib import Path

import numpy as np
from shapely.geometry import MultiPoint

COTTAGE_ROOT = Path(__file__).resolve().parent.parent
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
DEFAULT_SKP = COTTAGE_ROOT / "model" / "COTTAGEFINAL.skp"
DEFAULT_OUT = COTTAGE_ROOT / "out" / "model_extract.json"
IN2M = 0.0254


class Ref(Structure):
    _fields_ = [("ptr", c_void_p)]


class Point3D(Structure):
    _fields_ = [("x", c_double), ("y", c_double), ("z", c_double)]


class Vector3D(Structure):
    _fields_ = [("x", c_double), ("y", c_double), ("z", c_double)]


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


def read_shadow_info(api, model: Ref) -> dict:
    si = Ref()
    api.SUModelGetShadowInfo(model, byref(si))
    nk = c_size_t()
    api.SUShadowInfoGetNumKeys(si, byref(nk))
    out: dict = {}
    if nk.value == 0:
        return out
    karr = (Ref * nk.value)()
    for i in range(nk.value):
        api.SUStringCreate(byref(karr[i]))
    got = c_size_t()
    api.SUShadowInfoGetKeys(si, nk.value, karr, byref(got))
    for k in karr[: got.value]:
        kl = c_size_t()
        api.SUStringGetUTF8Length(k, byref(kl))
        buf = ctypes.create_string_buffer(kl.value + 1)
        api.SUStringGetUTF8(k, kl.value + 1, buf, byref(c_size_t()))
        kname = buf.value.decode("utf-8", errors="replace")
        tv = Ref()
        api.SUTypedValueCreate(byref(tv))
        if api.SUShadowInfoGetValue(si, kname.encode("utf-8"), byref(tv)) == 0:
            t = c_int32()
            api.SUTypedValueGetType(tv, byref(t))
            if t.value == 5:
                d = c_double()
                api.SUTypedValueGetDouble(tv, byref(d))
                out[kname] = round(float(d.value), 6)
            elif t.value == 6:
                b = c_bool()
                api.SUTypedValueGetBool(tv, byref(b))
                out[kname] = bool(b.value)
            elif t.value in (2, 3):
                v = c_int32()
                api.SUTypedValueGetInt32(tv, byref(v))
                out[kname] = int(v.value)
            elif t.value == 9:
                out[kname] = read_str(api, api.SUTypedValueGetString, tv)
        api.SUTypedValueRelease(byref(tv))
        api.SUStringRelease(byref(k))
    return out


def extract(skp_path: Path, sdk_dir: Path) -> dict:
    os.add_dll_directory(str(sdk_dir))
    api = ctypes.CDLL(str(sdk_dir / "SketchUpAPI.dll"))
    for fn in ("SUGroupToDrawingElement", "SUComponentInstanceToDrawingElement", "SUFaceToDrawingElement"):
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

        # Location & NorthAngle
        loc = Ref()
        geo = {"lat": None, "lon": None, "north_angle_deg": 0.0}
        if api.SUModelGetLocation(model, byref(loc)) == 0:
            lat, lon, na = c_double(), c_double(), c_double()
            if api.SULocationGetLatLong(loc, byref(lat), byref(lon)) == 0:
                geo["lat"] = round(float(lat.value), 6)
                geo["lon"] = round(float(lon.value), 6)
            if api.SULocationGetNorthAngle(loc, byref(na)) == 0:
                geo["north_angle_deg"] = round(float(na.value), 4)

        shadow = read_shadow_info(api, model)

        # Materials
        out_n = c_size_t()
        nm = c_size_t()
        api.SUModelGetNumMaterials(model, byref(nm))
        marr = (Ref * nm.value)()
        api.SUModelGetMaterials(model, nm.value, marr, byref(out_n))
        mat_map: dict[int, dict] = {}
        materials: list[dict] = []
        for m in marr[: out_n.value]:
            mname = read_str(api, api.SUMaterialGetName, m)
            col = Color()
            has_col = api.SUMaterialGetColor(m, byref(col)) == 0
            alpha = c_double(1.0)
            api.SUMaterialGetOpacity(m, byref(alpha))
            tex = Ref()
            has_tex = api.SUMaterialGetTexture(m, byref(tex)) == 0 and tex.ptr
            tname = read_str(api, api.SUTextureGetFileName, tex) if has_tex else None
            info = {
                "name": mname,
                "rgba": [col.red, col.green, col.blue, col.alpha] if has_col else [180, 180, 180, 255],
                "opacity": round(float(alpha.value), 3),
                "texture": tname,
            }
            mat_map[m.ptr] = info
            materials.append(info)

        # Layers
        nl = c_size_t()
        api.SUModelGetNumLayers(model, byref(nl))
        larr = (Ref * nl.value)()
        api.SUModelGetLayers(model, nl.value, larr, byref(out_n))
        layers = {}
        skp_layers = []
        for lyr in larr[: out_n.value]:
            lname = read_str(api, api.SULayerGetName, lyr)
            vis = c_bool()
            api.SULayerGetVisibility(lyr, byref(vis))
            layers[lyr.ptr] = lname
            skp_layers.append({"name": lname, "visible": bool(vis.value)})

        # Scenes
        ns = c_size_t()
        api.SUModelGetNumScenes(model, byref(ns))
        sarr = (Ref * max(1, ns.value))()
        scenes = []
        if ns.value > 0:
            api.SUModelGetScenes(model, ns.value, sarr, byref(out_n))
            for sc in sarr[: out_n.value]:
                sname = read_str(api, api.SUSceneGetName, sc)
                cam = Ref()
                api.SUSceneGetCamera(sc, byref(cam))
                pos, tgt, up = Point3D(), Point3D(), Vector3D()
                persp = c_bool()
                api.SUCameraGetOrientation(cam, byref(pos), byref(tgt), byref(up))
                api.SUCameraGetPerspective(cam, byref(persp))
                scenes.append({
                    "name": sname,
                    "perspective": bool(persp.value),
                    "eye_m": [round(pos.x * IN2M, 3), round(pos.y * IN2M, 3), round(pos.z * IN2M, 3)],
                    "target_m": [round(tgt.x * IN2M, 3), round(tgt.y * IN2M, 3), round(tgt.z * IN2M, 3)],
                })

        objects: list[dict] = []
        usdz_points: dict[str, list[tuple[float, float, float]]] = defaultdict(list)
        usdz_meta: dict[str, dict] = {}
        hole_count = 0

        def loop_pts(loop: Ref, M: np.ndarray) -> list[list[float]]:
            nv = c_size_t()
            api.SULoopGetNumVertices(loop, byref(nv))
            varr = (Ref * nv.value)()
            got_v = c_size_t()
            api.SULoopGetVertices(loop, nv.value, varr, byref(got_v))
            pts = []
            for v in varr[: got_v.value]:
                p = Point3D()
                api.SUVertexGetPosition(v, byref(p))
                wp = M @ np.array([p.x, p.y, p.z, 1.0])
                pts.append([round(float(wp[0] * IN2M), 4), round(float(wp[1] * IN2M), 4), round(float(wp[2] * IN2M), 4)])
            return pts

        def extract_faces(ents: Ref, M: np.ndarray, inherited_mat: str) -> list[dict]:
            nonlocal hole_count
            nf = c_size_t()
            api.SUEntitiesGetNumFaces(ents, byref(nf))
            if nf.value == 0:
                return []
            farr = (Ref * nf.value)()
            fn = c_size_t()
            api.SUEntitiesGetFaces(ents, nf.value, farr, byref(fn))
            out_faces = []
            for face in farr[: fn.value]:
                oloop = Ref()
                api.SUFaceGetOuterLoop(face, byref(oloop))
                outer = loop_pts(oloop, M)
                nil = c_size_t()
                api.SUFaceGetNumInnerLoops(face, byref(nil))
                holes = []
                if nil.value > 0:
                    hole_count += nil.value
                    iloops = (Ref * nil.value)()
                    ni_out = c_size_t()
                    api.SUFaceGetInnerLoops(face, nil.value, iloops, byref(ni_out))
                    for il in iloops[: ni_out.value]:
                        holes.append(loop_pts(il, M))
                fm, bm = Ref(), Ref()
                api.SUFaceGetFrontMaterial(face, byref(fm))
                api.SUFaceGetBackMaterial(face, byref(bm))
                fmat = (
                    mat_map[fm.ptr]["name"]
                    if fm.ptr in mat_map
                    else (mat_map[bm.ptr]["name"] if bm.ptr in mat_map else inherited_mat)
                )
                out_faces.append({"pts": outer, "holes": holes, "mat": fmat})
            return out_faces

        def collect_usdz_pts(ents: Ref, M: np.ndarray, key: str) -> None:
            nf = c_size_t()
            api.SUEntitiesGetNumFaces(ents, byref(nf))
            if nf.value > 0:
                farr = (Ref * nf.value)()
                fn = c_size_t()
                api.SUEntitiesGetFaces(ents, nf.value, farr, byref(fn))
                for face in farr[: fn.value]:
                    ol = Ref()
                    api.SUFaceGetOuterLoop(face, byref(ol))
                    nv = c_size_t()
                    api.SULoopGetNumVertices(ol, byref(nv))
                    va = (Ref * nv.value)()
                    nv_o = c_size_t()
                    api.SULoopGetVertices(ol, nv.value, va, byref(nv_o))
                    for v in va[: nv_o.value]:
                        p = Point3D()
                        api.SUVertexGetPosition(v, byref(p))
                        wp = M @ np.array([p.x, p.y, p.z, 1.0])
                        usdz_points[key].append((float(wp[0] * IN2M), float(wp[1] * IN2M), float(wp[2] * IN2M)))
            ng = c_size_t()
            api.SUEntitiesGetNumGroups(ents, byref(ng))
            if ng.value > 0:
                ga = (Ref * ng.value)()
                gn = c_size_t()
                api.SUEntitiesGetGroups(ents, ng.value, ga, byref(gn))
                for g in ga[: gn.value]:
                    xf = Transformation()
                    api.SUGroupGetTransform(g, byref(xf))
                    ge = Ref()
                    api.SUGroupGetEntities(g, byref(ge))
                    collect_usdz_pts(ge, M @ xf_to_mat(xf), key)
            ni = c_size_t()
            api.SUEntitiesGetNumInstances(ents, byref(ni))
            if ni.value > 0:
                ia = (Ref * ni.value)()
                inn = c_size_t()
                api.SUEntitiesGetInstances(ents, ni.value, ia, byref(inn))
                for inst in ia[: inn.value]:
                    d = Ref()
                    api.SUComponentInstanceGetDefinition(inst, byref(d))
                    xf = Transformation()
                    api.SUComponentInstanceGetTransform(inst, byref(xf))
                    de = Ref()
                    api.SUComponentDefinitionGetEntities(d, byref(de))
                    collect_usdz_pts(de, M @ xf_to_mat(xf), key)

        def walk(ents: Ref, M: np.ndarray, path: list[str], cur_layer: str, cur_mat: str) -> None:
            faces = extract_faces(ents, M, cur_mat)
            if faces:
                all_p = np.array([pt for f in faces for pt in f["pts"]], dtype=np.float64)
                mn = [round(float(v), 4) for v in all_p.min(axis=0)]
                mx = [round(float(v), 4) for v in all_p.max(axis=0)]
                wing = path[1] if len(path) >= 2 and path[0] == "Heritage_A_Frame_Cottage" else (path[0] if path else "ROOT")
                name = path[-1] if path else "ROOT_CURB"
                objects.append({
                    "id": len(objects),
                    "name": name,
                    "wing": wing,
                    "path": "/".join(path) if path else "ROOT",
                    "skp_layer": cur_layer,
                    "material": cur_mat,
                    "bbox_m": [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]],
                    "faces": faces,
                })

            ng = c_size_t()
            api.SUEntitiesGetNumGroups(ents, byref(ng))
            if ng.value > 0:
                ga = (Ref * ng.value)()
                gn = c_size_t()
                api.SUEntitiesGetGroups(ents, ng.value, ga, byref(gn))
                for g in ga[: gn.value]:
                    gname = read_str(api, api.SUGroupGetName, g) or "Group"
                    de = api.SUGroupToDrawingElement(g)
                    lr = Ref()
                    api.SUDrawingElementGetLayer(de, byref(lr))
                    glayer = layers.get(lr.ptr, "Layer0")
                    next_layer = glayer if glayer != "Layer0" else cur_layer
                    mr = Ref()
                    api.SUDrawingElementGetMaterial(de, byref(mr))
                    next_mat = mat_map[mr.ptr]["name"] if mr.ptr in mat_map else cur_mat
                    xf = Transformation()
                    api.SUGroupGetTransform(g, byref(xf))
                    ge = Ref()
                    api.SUGroupGetEntities(g, byref(ge))
                    walk(ge, M @ xf_to_mat(xf), path + [gname], next_layer, next_mat)

            ni = c_size_t()
            api.SUEntitiesGetNumInstances(ents, byref(ni))
            if ni.value > 0:
                ia = (Ref * ni.value)()
                inn = c_size_t()
                api.SUEntitiesGetInstances(ents, ni.value, ia, byref(inn))
                for idx, inst in enumerate(ia[: inn.value]):
                    d = Ref()
                    api.SUComponentInstanceGetDefinition(inst, byref(d))
                    dname = read_str(api, api.SUComponentDefinitionGetName, d)
                    de = api.SUComponentInstanceToDrawingElement(inst)
                    lr = Ref()
                    api.SUDrawingElementGetLayer(de, byref(lr))
                    ilyr = layers.get(lr.ptr, "Layer0")
                    next_layer = ilyr if ilyr != "Layer0" else cur_layer
                    xf = Transformation()
                    api.SUComponentInstanceGetTransform(inst, byref(xf))
                    Mi = M @ xf_to_mat(xf)
                    dents = Ref()
                    api.SUComponentDefinitionGetEntities(d, byref(dents))
                    if ".usdz" in dname or "Material2" in dname:
                        # Unwrap outer wrapper definitions (e.g. Photorealistic_Bush.usdz#1 containing 4 instances)
                        sub_ni = c_size_t()
                        api.SUEntitiesGetNumInstances(dents, byref(sub_ni))
                        sub_nf = c_size_t()
                        api.SUEntitiesGetNumFaces(dents, byref(sub_nf))
                        sub_ng = c_size_t()
                        api.SUEntitiesGetNumGroups(dents, byref(sub_ng))
                        if sub_ni.value > 1 and sub_nf.value == 0 and sub_ng.value == 0:
                            sia = (Ref * sub_ni.value)()
                            snn = c_size_t()
                            api.SUEntitiesGetInstances(dents, sub_ni.value, sia, byref(snn))
                            for sidx, sinst in enumerate(sia[: snn.value]):
                                sd = Ref()
                                api.SUComponentInstanceGetDefinition(sinst, byref(sd))
                                sdname = read_str(api, api.SUComponentDefinitionGetName, sd)
                                sxf = Transformation()
                                api.SUComponentInstanceGetTransform(sinst, byref(sxf))
                                sdents = Ref()
                                api.SUComponentDefinitionGetEntities(sd, byref(sdents))
                                key = f"{sdname}#{idx}_{sidx}"
                                usdz_meta[key] = {"name": sdname, "skp_layer": next_layer}
                                collect_usdz_pts(sdents, Mi @ xf_to_mat(sxf), key)
                        else:
                            key = f"{dname}#{idx}"
                            usdz_meta[key] = {"name": dname, "skp_layer": next_layer}
                            collect_usdz_pts(dents, Mi, key)
                    else:
                        walk(dents, Mi, path + [dname], next_layer, cur_mat)

        root = Ref()
        api.SUModelGetEntities(model, byref(root))
        walk(root, np.eye(4), [], "Layer0", "default")

        landscape_botanical = []
        for key, pts in usdz_points.items():
            arr = np.array(pts, dtype=np.float64)
            mn = [round(float(v), 4) for v in arr.min(axis=0)]
            mx = [round(float(v), 4) for v in arr.max(axis=0)]
            hull_xy = MultiPoint([(float(p[0]), float(p[1])) for p in arr[:: max(1, len(arr) // 500)]]).convex_hull
            hull_xz = MultiPoint([(float(p[0]), float(p[2])) for p in arr[:: max(1, len(arr) // 500)]]).convex_hull
            hull_yz = MultiPoint([(float(p[1]), float(p[2])) for p in arr[:: max(1, len(arr) // 500)]]).convex_hull
            landscape_botanical.append({
                "key": key,
                "name": usdz_meta[key]["name"],
                "skp_layer": usdz_meta[key]["skp_layer"],
                "bbox_m": [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]],
                "center_m": [round((mn[i] + mx[i]) * 0.5, 4) for i in range(3)],
                "hull_xy": [[round(x, 3), round(y, 3)] for x, y in hull_xy.exterior.coords[:-1]] if hasattr(hull_xy, "exterior") else [],
                "hull_xz": [[round(x, 3), round(z, 3)] for x, z in hull_xz.exterior.coords[:-1]] if hasattr(hull_xz, "exterior") else [],
                "hull_yz": [[round(y, 3), round(z, 3)] for y, z in hull_yz.exterior.coords[:-1]] if hasattr(hull_yz, "exterior") else [],
                "vertex_count": len(pts),
            })

        api.SUModelRelease(byref(model))
        return {
            "source_file": skp_path.name,
            "units": unit_names.get(units.value, "Unknown"),
            "geolocation": geo,
            "shadow_info": shadow,
            "layers": skp_layers,
            "materials": materials,
            "scenes": scenes,
            "inner_loop_holes_count": hole_count,
            "objects": objects,
            "landscape_botanical": landscape_botanical,
        }
    finally:
        api.SUTerminate()


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract 3D B-rep geometry from COTTAGEFINAL.skp")
    ap.add_argument("--skp", default=str(DEFAULT_SKP))
    ap.add_argument("--sdk", default=str(DEFAULT_SDK))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()

    data = extract(Path(args.skp), Path(args.sdk))
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(
        f"Extracted {len(data['objects'])} architectural objects, "
        f"{len(data['landscape_botanical'])} botanical USDZ objects, "
        f"inner_holes={data['inner_loop_holes_count']}, "
        f"size={out_path.stat().st_size / 1024:.1f} KB -> {out_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
