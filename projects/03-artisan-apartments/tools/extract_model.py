"""Extract complete architectural B-rep geometry, 40x2BHK unit catalog & site facilities from APARTSFINAL.skp."""

from __future__ import annotations

import argparse
import ctypes
import json
import os
from ctypes import Structure, byref, c_double, c_int32, c_size_t, c_uint8, c_void_p
from pathlib import Path

import numpy as np
from shapely.geometry import MultiPoint

APARTS_ROOT = Path(__file__).resolve().parent.parent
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
DEFAULT_SKP = APARTS_ROOT / "model" / "APARTSFINAL.skp"
DEFAULT_OUT = APARTS_ROOT / "out" / "model_extract.json"
IN2M = 0.0254


class Ref(Structure):
    _fields_ = [("ptr", c_void_p)]


class Point3D(Structure):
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


_ENTOURAGE_PREFIXES = ("Tree_", "Shrub", "Car_", "Lamp_Post", "Bench_")


def classify_semantic(grp_name: str, inst_name: str, def_name: str, mat_name: str) -> str:
    nm = f"{def_name} {inst_name} {grp_name}"
    if grp_name in ("Ground",):
        return "ground_plane"
    if grp_name in ("Stone_Boundary_Wall", "Coping"):
        return "site_wall"
    if grp_name in (
        "Public_Road", "Entry_Road", "Perimeter_Drive_S", "Perimeter_Drive_N",
        "Perimeter_Drive_W", "Perimeter_Drive_E", "Visitor_Parking", "Visitor_Bay_Lines",
        "Footpath", "Forecourt_North", "Forecourt_A", "Forecourt_E",
        "Walk_NS", "Walk_EW", "Walk_Block_B", "Walk_Block_D", "Gateway_Passage",
        "Plaza_Paving", "Soft_Play_Surface", "Parking_Bay_Lines", "Tree_Bed", "Bed_Soil",
    ):
        return "site_road"
    if grp_name in ("Internal_Wall",):
        return "wall_int"
    if "Spandrel" in grp_name:
        return "wall_ext"
    if any(k in grp_name for k in (
        "Front_Wall", "Rear_Wall", "End_Wall", "Living_Front_Wall", "Balcony_Side_Wall",
        "Core_Wall", "Core_Entrance_Wall", "Core_Stair_Hall_Wall", "Core_Rear_Wall_Ground",
        "Core_Overrun_Rear", "Wall_", "Side_Wall", "Gateway_Wall", "Stone_End_Wall",
        "Stone_Cladding", "Planter_Wall", "Balcony_Planter", "Canopy_Planter",
        "Terrace_Parapet", "Raised_Bed", "Tree_Seat_Wall",
    )):
        return "wall_ext"
    if any(k in nm for k in ("Door_Sliding", "Service_Door", "Rolling_Shutter", "Electrical_Door", "Side_Door", "Sliding_Gate")) or grp_name == "Door":
        return "door"
    if any(k in nm for k in ("Railing",)):
        return "railing"
    if any(k in nm for k in (
        "Window_", "Glazing_", "Surround", "Slot_Glass", "Slot_Frame",
        "Stair_Hall_Glass", "Stair_Hall_Frame", "Core_Entrance_Glass", "Core_Entrance_Frame",
        "Louvre", "W_1", "W_7", "W_Kitchen", "W_Bedroom", "Front_Strip_Module",
    )):
        return "window"
    if any(k in grp_name for k in (
        "Column", "Edge_Beam", "Frame_Post", "Pergola_Rear_Beam", "Top_Frame_Beam",
        "Post", "Front_Beam", "Gate_Pillar", "Pillar_Lamp", "Play_Tower_Posts", "Swing_Frame",
    )):
        return "column"
    if any(k in grp_name for k in (
        "Plinth", "Floor_Slab", "Balcony_Slab", "Entrance_Canopy", "Play_Deck", "Swing_Seat",
    )):
        return "slab"
    if any(k in grp_name for k in (
        "Roof_Slab", "Core_Roof", "Gateway_Roof", "Pergola_Slats", "Solar_PV", "PV_Support", "Play_Roof",
    )) or grp_name == "Roof":
        return "roof"
    if grp_name in ("Step", "Slide"):
        return "stair"
    if mat_name == "Clear_Glazing":
        return "window"
    return "structure_misc"


def extract(skp_path: Path, sdk_dir: Path) -> dict:
    os.add_dll_directory(str(sdk_dir))
    api = ctypes.CDLL(str(sdk_dir / "SketchUpAPI.dll"))
    for fn in ("SUGroupToDrawingElement", "SUComponentInstanceToDrawingElement"):
        getattr(api, fn).restype = Ref

    api.SUInitialize()
    try:
        model = Ref()
        status = c_int32()
        if api.SUModelCreateFromFileWithStatus(byref(model), str(skp_path).encode("utf-8"), byref(status)) != 0:
            raise RuntimeError(f"Failed to open {skp_path}")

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
        nl = c_size_t()
        api.SUModelGetNumLayers(model, byref(nl))
        la = (Ref * max(1, nl.value))()
        layers_list = []
        if nl.value > 0:
            api.SUModelGetLayers(model, nl.value, la, byref(out_n))
            layers_list = [read_str(api, api.SULayerGetName, l) for l in la[: out_n.value]]

        ns = c_size_t()
        api.SUModelGetNumScenes(model, byref(ns))
        sa = (Ref * max(1, ns.value))()
        scenes_list = []
        if ns.value > 0:
            api.SUModelGetScenes(model, ns.value, sa, byref(out_n))
            scenes_list = [read_str(api, api.SUSceneGetName, s) for s in sa[: out_n.value]]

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
        entourage: list[dict] = []
        blocks_meta: list[dict] = []
        def_local_cache: dict[int, np.ndarray] = {}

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
                    x, y, z = p.x, p.y, p.z
                    wx = (M[0, 0] * x + M[0, 1] * y + M[0, 2] * z + M[0, 3]) * IN2M
                    wy = (M[1, 0] * x + M[1, 1] * y + M[1, 2] * z + M[1, 3]) * IN2M
                    wz = (M[2, 0] * x + M[2, 1] * y + M[2, 2] * z + M[2, 3]) * IN2M
                    pts.append([round(wx, 4), round(wy, 4), round(wz, 4)])
                fm, bm = Ref(), Ref()
                api.SUFaceGetFrontMaterial(f, byref(fm))
                api.SUFaceGetBackMaterial(f, byref(bm))
                fmat = mat_map.get(fm.ptr) or mat_map.get(bm.ptr) or inherited_mat
                out.append({"pts": pts, "mat": fmat})
            return out

        def collect_def_local_sample(cd: Ref) -> np.ndarray:
            de = Ref()
            api.SUComponentDefinitionGetEntities(cd, byref(de))
            pts_l: list[tuple[float, float, float]] = []

            def _wl(e: Ref, loc_M: np.ndarray) -> None:
                nf = c_size_t()
                api.SUEntitiesGetNumFaces(e, byref(nf))
                if nf.value > 0:
                    fa = (Ref * nf.value)()
                    fn = c_size_t()
                    api.SUEntitiesGetFaces(e, nf.value, fa, byref(fn))
                    step = max(1, fn.value // 1500)
                    for f in fa[: fn.value : step]:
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
                            pts_l.append((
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
                        _wl(ge, loc_M @ xf_to_mat(xf))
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
                        _wl(ide, loc_M @ xf_to_mat(xf))

            _wl(de, np.eye(4, dtype=np.float64))
            arr = np.asarray(pts_l, dtype=np.float64)
            step = max(1, len(arr) // 300)
            samp = arr[::step]
            ext = np.vstack([
                samp,
                arr[[int(np.argmin(arr[:, 0])), int(np.argmax(arr[:, 0])),
                     int(np.argmin(arr[:, 1])), int(np.argmax(arr[:, 1])),
                     int(np.argmin(arr[:, 2])), int(np.argmax(arr[:, 2]))]]
            ])
            return np.column_stack([ext, np.ones(len(ext), dtype=np.float64)])

        def walk(ents: Ref, M: np.ndarray, zone: str, block_id: str | None, cur_mat: str,
                 grp_name: str = "", inst_name: str = "", def_name: str = "") -> None:
            # Skip infinite terrain box (-160..+160) in architectural faces
            if grp_name != "Ground":
                faces = extract_solid_faces(ents, M, cur_mat)
                if faces:
                    arr = np.array([p for f in faces for p in f["pts"]], dtype=np.float64)
                    mn = [round(float(v), 4) for v in arr.min(axis=0)]
                    mx = [round(float(v), 4) for v in arr.max(axis=0)]
                    mat = faces[0]["mat"]
                    kind = classify_semantic(grp_name, inst_name, def_name, mat)
                    objects.append({
                        "id": len(objects),
                        "kind": kind,
                        "name": grp_name or inst_name or def_name,
                        "def_name": def_name,
                        "zone": zone,
                        "block_id": block_id,
                        "mat": mat,
                        "bbox_m": [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]],
                        "faces": faces,
                    })

            ng2 = c_size_t()
            api.SUEntitiesGetNumGroups(ents, byref(ng2))
            if ng2.value > 0:
                ga2 = (Ref * ng2.value)()
                gn2 = c_size_t()
                api.SUEntitiesGetGroups(ents, ng2.value, ga2, byref(gn2))
                for g in ga2[: gn2.value]:
                    gname = read_str(api, api.SUGroupGetName, g)
                    de = api.SUGroupToDrawingElement(g)
                    mr = Ref()
                    api.SUDrawingElementGetMaterial(de, byref(mr))
                    nx_mat = mat_map.get(mr.ptr, cur_mat)
                    xf = Transformation()
                    api.SUGroupGetTransform(g, byref(xf))
                    ge = Ref()
                    api.SUGroupGetEntities(g, byref(ge))
                    nz = zone
                    nb = block_id
                    if gname in ("Artisan_Apartments_40x2BHK", "Site_and_Landscape", "Community_Hub_and_Services", "Vehicles"):
                        nz = gname
                    elif gname in ("Security_Cabin_20sqm", "Electrical_Room_30sqm_and_Common_Storage_50sqm",
                                   "Multipurpose_Hall_Laundry_Toilets", "Gateway_and_Verandah_Pergola",
                                   "Community_Room_and_Childrens_Room", "Boundary_Wall_and_Gate",
                                   "Central_Plaza", "Childrens_Play_Area", "Community_Kitchen_Garden"):
                        nb = gname
                    walk(ge, M @ xf_to_mat(xf), nz, nb, nx_mat, gname, inst_name, def_name)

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
                    inm = read_str(api, api.SUComponentInstanceGetName, inst)
                    de = api.SUComponentInstanceToDrawingElement(inst)
                    mr = Ref()
                    api.SUDrawingElementGetMaterial(de, byref(mr))
                    nx_mat = mat_map.get(mr.ptr, cur_mat)
                    xf = Transformation()
                    api.SUComponentInstanceGetTransform(inst, byref(xf))
                    Mi = M @ xf_to_mat(xf)

                    if cdn.startswith(_ENTOURAGE_PREFIXES):
                        if cd.ptr not in def_local_cache:
                            def_local_cache[cd.ptr] = collect_def_local_sample(cd)
                        w = (Mi @ def_local_cache[cd.ptr].T).T
                        arr = np.column_stack([w[:, 0] * IN2M, w[:, 1] * IN2M, w[:, 2] * IN2M])
                        mn = [round(float(v), 3) for v in arr.min(axis=0)]
                        mx = [round(float(v), 3) for v in arr.max(axis=0)]
                        ekind = "tree" if cdn.startswith("Tree_") else (
                            "shrub" if cdn.startswith("Shrub") else (
                                "car" if cdn.startswith("Car_") else (
                                    "bench" if cdn.startswith("Bench_") else "lamp"
                                )
                            )
                        )
                        hull_xy = []
                        if ekind in ("tree", "shrub", "car") and len(arr) >= 4:
                            h2 = MultiPoint([(float(p[0]), float(p[1])) for p in arr[::max(1, len(arr) // 60)]]).convex_hull
                            if hasattr(h2, "exterior"):
                                hull_xy = [[round(x, 3), round(y, 3)] for x, y in h2.exterior.coords[:-1]]
                        entourage.append({
                            "def_name": cdn,
                            "inst_name": inm,
                            "kind": ekind,
                            "block_id": block_id,
                            "bbox_m": [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]],
                            "center_m": [round((mn[i] + mx[i]) * 0.5, 3) for i in range(3)],
                            "hull_xy": hull_xy,
                        })
                    else:
                        nb = inm if inm.startswith("Block_") else block_id
                        if cdn == "Apartment_Block_8x2BHK":
                            blocks_meta.append({
                                "block_id": nb,
                                "origin_m": [round(float(Mi[0, 3] * IN2M), 3), round(float(Mi[1, 3] * IN2M), 3), round(float(Mi[2, 3] * IN2M), 3)],
                                "rot2x2": [[round(float(Mi[0, 0]), 4), round(float(Mi[0, 1]), 4)],
                                           [round(float(Mi[1, 0]), 4), round(float(Mi[1, 1]), 4)]],
                            })
                        ce = Ref()
                        api.SUComponentDefinitionGetEntities(cd, byref(ce))
                        walk(ce, Mi, zone, nb, nx_mat, "", inm, cdn)

        root = Ref()
        api.SUModelGetEntities(model, byref(root))
        walk(root, np.eye(4, dtype=np.float64), "ROOT", None, "default")
        api.SUModelRelease(byref(model))

        # Build exact 40-unit Apartment Catalog (5 Blocks x 4 Floors x 2 Wings) from B-rep block transforms
        apartments: list[dict] = []
        floor_levels = [(1, 3.450), (2, 6.600), (3, 9.750), (4, 12.900)]
        for bm in sorted(blocks_meta, key=lambda b: b["block_id"]):
            bid = bm["block_id"]
            letter = bid.split("_")[1]
            ox, oy, _ = bm["origin_m"]
            r = bm["rot2x2"]
            # Also store aggregate block bbox from its extracted parts
            b_objs = [o for o in objects if o["block_id"] == bid]
            bm["bbox_m"] = [
                min(o["bbox_m"][0] for o in b_objs),
                min(o["bbox_m"][1] for o in b_objs),
                min(o["bbox_m"][2] for o in b_objs),
                max(o["bbox_m"][3] for o in b_objs),
                max(o["bbox_m"][4] for o in b_objs),
                max(o["bbox_m"][5] for o in b_objs),
            ]
            # Local wing extents of each 2BHK unit in Apartment_Block_8x2BHK:
            # Wing 1: local X = -9.90..-2.30 (7.60m), Y = +0.00..+9.20 (9.20m) + proj [-6.1..-9.9]x[-1.6..0] + balcony [-6.1..-2.3]x[-1.6..0]
            # Wing 2: local X = +2.30..+9.90 (7.60m)
            for lvl, ffl in floor_levels:
                for w_idx, (lx0, lx1) in enumerate(((-9.80, -2.30), (2.30, 9.80)), 1):
                    # World transform of local center (lcx, lcy=4.60)
                    lcx, lcy = (lx0 + lx1) * 0.5, 4.60
                    wcx = ox + r[0][0] * lcx + r[0][1] * lcy
                    wcy = oy + r[1][0] * lcx + r[1][1] * lcy
                    apartments.append({
                        "unit_id": f"{letter}-{lvl}0{w_idx}",
                        "block_id": bid,
                        "floor": lvl,
                        "wing": "Left/South" if w_idx == 1 else "Right/North",
                        "type": "2BHK (Shell in SKP)",
                        "ffl_m": ffl,
                        "floor_height_m": 3.150,
                        "center_xy_m": [round(wcx, 3), round(wcy, 3)],
                        "gross_slab_area_m2": 63.84,
                        "balcony_area_m2": 6.08,
                        "total_unit_area_m2": 69.92,
                        "interior_partitions": "Single mid-partition (no bedroom/bath rooms in SKP)",
                    })

        return {
            "source_file": skp_path.name,
            "units": unit_names.get(units.value, "Meters"),
            "geolocation": geo,
            "layers": layers_list,
            "scenes": scenes_list,
            "materials": materials,
            "blocks": sorted(blocks_meta, key=lambda b: b["block_id"]),
            "apartments": apartments,
            "objects": objects,
            "entourage": entourage,
        }
    finally:
        api.SUTerminate()


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract APARTSFINAL.skp B-rep geometry and 40x2BHK catalog.")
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
    ec = Counter(e["kind"] for e in data["entourage"])
    print(f"Extracted {len(data['blocks'])} blocks, {len(data['apartments'])} 2BHK units, "
          f"{len(data['objects'])} arch solids, {len(data['entourage'])} entourage -> {out_path} ({out_path.stat().st_size/1024:.1f} KB)")
    print("  Objects:", dict(sorted(kc.items())))
    print("  Entourage:", dict(sorted(ec.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
