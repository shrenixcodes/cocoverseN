"""Write a SketchUp .skp file from the scene graph recorded by the offline build.

The offline build (sketchup/test/run_offline.rb) runs the real SketchUp Ruby
builder against a recording stand-in for the SketchUp API and saves the result
to sketchup/out/scene.json. This script replays that scene graph through the
SketchUp C SDK (SketchUpAPI.dll, shipped with every SketchUp install), so a
.skp can be produced without opening SketchUp.

    python tools/skp_writer.py [--sdk "C:/Program Files/SketchUp/SketchUp 2027/SketchUp"]

Windows only.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import sys
from ctypes import POINTER, Structure, byref, c_bool, c_char_p, c_double, c_int32, c_int64, c_size_t, c_uint8, c_void_p
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENE = ROOT / "sketchup" / "out" / "scene.json"
OUT = ROOT / "model" / "cocoversen_hotel.skp"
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


class Ref(Structure):
    _fields_ = [("ptr", c_void_p)]


class Point3D(Structure):
    _fields_ = [("x", c_double), ("y", c_double), ("z", c_double)]


class Point2D(Structure):
    _fields_ = [("x", c_double), ("y", c_double)]


class Color(Structure):
    _fields_ = [("red", c_uint8), ("green", c_uint8), ("blue", c_uint8), ("alpha", c_uint8)]


class Transformation(Structure):
    _fields_ = [("values", c_double * 16)]


class MaterialInput(Structure):
    _fields_ = [("num_uv_coords", c_size_t), ("uv_coords", Point2D * 4),
                ("vertex_indices", c_size_t * 4), ("material", Ref)]


class SDK:
    def __init__(self, sdk_dir: Path):
        os.add_dll_directory(str(sdk_dir))
        self.api = ctypes.CDLL(str(sdk_dir / "SketchUpAPI.dll"))
        # Functions that return a reference struct by value.
        for name in ("SUGroupToDrawingElement", "SUComponentInstanceToDrawingElement",
                     "SUGroupToEntity", "SUComponentInstanceToEntity"):
            getattr(self.api, name).restype = Ref

    def __call__(self, name, *args):
        res = getattr(self.api, name)(*args)
        if res != 0:
            raise RuntimeError(f"{name} failed with SUResult {res}")


def utf8(s: str) -> bytes:
    return s.encode("utf-8")


class Writer:
    def __init__(self, sdk: SDK, scene: dict):
        self.sdk = sdk
        self.scene = scene
        self.model = Ref()
        self.materials = {}
        self.layers = {}
        self.definitions = []
        self.stats = {"faces": 0, "groups": 0, "instances": 0}

    def typed(self, kind, value):
        tv = Ref()
        self.sdk("SUTypedValueCreate", byref(tv))
        if kind == "double":
            self.sdk("SUTypedValueSetDouble", tv, c_double(value))
        elif kind == "bool":
            self.sdk("SUTypedValueSetBool", tv, c_bool(value))
        elif kind == "int32":
            self.sdk("SUTypedValueSetInt32", tv, c_int32(value))
        elif kind == "time":
            self.sdk("SUTypedValueSetTime", tv, c_int64(value))
        elif kind == "string":
            self.sdk("SUTypedValueSetString", tv, c_char_p(utf8(value)))
        return tv

    def release_typed(self, tv):
        self.sdk("SUTypedValueRelease", byref(tv))

    def write(self, path: Path):
        s = self.sdk
        s("SUModelCreate", byref(self.model))
        self._materials()
        self._layers()
        self._definitions()
        root = Ref()
        s("SUModelGetEntities", self.model, byref(root))
        self._fill(root, self.scene["root"])
        self._settings()
        self._scenes()
        path.parent.mkdir(parents=True, exist_ok=True)
        s("SUModelSaveToFile", self.model, c_char_p(utf8(str(path))))
        s("SUModelRelease", byref(self.model))

    def _materials(self):
        refs = []
        for m in self.scene["materials"]:
            ref = Ref()
            self.sdk("SUMaterialCreate", byref(ref))
            self.sdk("SUMaterialSetName", ref, c_char_p(utf8(m["name"])))
            r, g, b = m["color"]
            self.sdk("SUMaterialSetColor", ref, byref(Color(r, g, b, 255)))
            if m["alpha"] < 1.0:
                self.sdk("SUMaterialSetOpacity", ref, c_double(m["alpha"]))
                self.sdk("SUMaterialSetUseOpacity", ref, c_bool(True))
            refs.append(ref)
            self.materials[m["name"]] = ref
        arr = (Ref * len(refs))(*refs)
        self.sdk("SUModelAddMaterials", self.model, c_size_t(len(refs)), arr)

    def _layers(self):
        refs = []
        for name in self.scene["layers"]:
            if name == "Layer0":
                continue
            ref = Ref()
            self.sdk("SULayerCreate", byref(ref))
            self.sdk("SULayerSetName", ref, c_char_p(utf8(name)))
            refs.append(ref)
            self.layers[name] = ref
        arr = (Ref * len(refs))(*refs)
        self.sdk("SUModelAddLayers", self.model, c_size_t(len(refs)), arr)

    def _definitions(self):
        refs = []
        for d in self.scene["definitions"]:
            ref = Ref()
            self.sdk("SUComponentDefinitionCreate", byref(ref))
            self.sdk("SUComponentDefinitionSetName", ref, c_char_p(utf8(d["name"])))
            refs.append(ref)
        arr = (Ref * len(refs))(*refs)
        self.sdk("SUModelAddComponentDefinitions", self.model, c_size_t(len(refs)), arr)
        self.definitions = refs
        for ref, d in zip(refs, self.scene["definitions"]):
            ents = Ref()
            self.sdk("SUComponentDefinitionGetEntities", ref, byref(ents))
            self._fill(ents, d["entities"], count=False)

    def _set_layer(self, element, layer_name):
        if layer_name and layer_name in self.layers:
            self.sdk("SUDrawingElementSetLayer", element, self.layers[layer_name])

    def _fill(self, ents, data, count=True):
        s = self.sdk
        faces = data["faces"]
        if faces:
            geom = Ref()
            s("SUGeometryInputCreate", byref(geom))
            verts = []
            for _, pts in faces:
                verts.extend(pts)
            arr = (Point3D * len(verts))(*[Point3D(*v) for v in verts])
            s("SUGeometryInputSetVertices", geom, c_size_t(len(verts)), arr)
            idx = 0
            for mat_name, pts in faces:
                loop = Ref()
                s("SULoopInputCreate", byref(loop))
                for k in range(len(pts)):
                    s("SULoopInputAddVertexIndex", loop, c_size_t(idx + k))
                idx += len(pts)
                face_index = c_size_t()
                s("SUGeometryInputAddFace", geom, byref(loop), byref(face_index))
                if mat_name in self.materials:
                    mi = MaterialInput()
                    mi.num_uv_coords = 0
                    mi.material = self.materials[mat_name]
                    s("SUGeometryInputFaceSetFrontMaterial", geom, face_index, byref(mi))
                    s("SUGeometryInputFaceSetBackMaterial", geom, face_index, byref(mi))
            s("SUEntitiesFill", ents, geom, c_bool(True))
            s("SUGeometryInputRelease", byref(geom))
            if count:
                self.stats["faces"] += len(faces)
        for g in data["groups"]:
            grp = Ref()
            s("SUGroupCreate", byref(grp))
            s("SUEntitiesAddGroup", ents, grp)
            if g["name"]:
                s("SUGroupSetName", grp, c_char_p(utf8(g["name"])))
            self._set_layer(self.sdk.api.SUGroupToDrawingElement(grp), g["layer"])
            child = Ref()
            s("SUGroupGetEntities", grp, byref(child))
            self._fill(child, g["entities"], count)
            if count:
                self.stats["groups"] += 1
        for inst in data["instances"]:
            ref = Ref()
            s("SUComponentDefinitionCreateInstance", self.definitions[inst["definition"]], byref(ref))
            t = Transformation()
            for i, v in enumerate(inst["transform"]):
                t.values[i] = v
            s("SUComponentInstanceSetTransform", ref, byref(t))
            s("SUEntitiesAddInstance", ents, ref, None)
            self._set_layer(self.sdk.api.SUComponentInstanceToDrawingElement(ref), inst["layer"])
            if count:
                self.stats["instances"] += 1

    def _settings(self):
        s = self.sdk
        shadow = Ref()
        s("SUModelGetShadowInfo", self.model, byref(shadow))
        si = self.scene["shadow_info"]
        values = [("Latitude", "double"), ("Longitude", "double"), ("TZOffset", "double"),
                  ("DisplayShadows", "bool"), ("UseSunForAllShading", "bool"), ("Light", "int32"),
                  ("Dark", "int32"), ("ShadowTime", "time"), ("City", "string"), ("Country", "string")]
        for key, kind in values:
            if key in si:
                tv = self.typed(kind, si[key])
                s("SUShadowInfoSetValue", shadow, c_char_p(utf8(key)), tv)
                self.release_typed(tv)
        mgr = Ref()
        s("SUModelGetOptionsManager", self.model, byref(mgr))
        units = Ref()
        s("SUOptionsManagerGetOptionsProviderByName", mgr, c_char_p(b"UnitsOptions"), byref(units))
        for key, val in (("LengthUnit", 4), ("LengthPrecision", 2)):
            tv = self.typed("int32", val)
            s("SUOptionsProviderSetValue", units, c_char_p(utf8(key)), tv)
            self.release_typed(tv)

    def _scenes(self):
        s = self.sdk
        refs = []
        for p in self.scene["pages"]:
            scene = Ref()
            s("SUSceneCreate", byref(scene))
            s("SUSceneSetName", scene, c_char_p(utf8(p["name"])))
            cam = Ref()
            s("SUCameraCreate", byref(cam))
            s("SUCameraSetOrientation", cam, byref(Point3D(*p["eye"])), byref(Point3D(*p["target"])),
              byref(Point3D(*p["up"])))
            s("SUCameraSetPerspective", cam, c_bool(p["perspective"]))
            if p["perspective"]:
                s("SUCameraSetPerspectiveFrustumFOV", cam, c_double(p["fov"]))
            else:
                s("SUCameraSetOrthographicFrustumHeight", cam, c_double(p["height"]))
            s("SUSceneSetCamera", scene, cam)
            s("SUCameraRelease", byref(cam))
            s("SUSceneSetUseCamera", scene, c_bool(True))
            s("SUSceneSetUseHiddenLayers", scene, c_bool(True))
            refs.append((scene, p["hidden"]))
        arr = (Ref * len(refs))(*[r for r, _ in refs])
        s("SUModelAddScenes", self.model, c_size_t(len(refs)), arr)
        for scene, hidden in refs:
            s("SUSceneSetUseShadowInfo", scene, c_bool(True))
            for name in hidden:
                if name in self.layers:
                    s("SUSceneAddLayer", scene, self.layers[name])


def verify(sdk: SDK, path: Path):
    """Reopen the saved file and count what is inside."""
    s = sdk
    model = Ref()
    status = c_int32()
    s("SUModelCreateFromFileWithStatus", byref(model), c_char_p(utf8(str(path))), byref(status))
    counts = {}
    for key, fn in (("definitions", "SUModelGetNumComponentDefinitions"), ("layers", "SUModelGetNumLayers"),
                    ("scenes", "SUModelGetNumScenes"), ("materials", "SUModelGetNumMaterials")):
        n = c_size_t()
        s(fn, model, byref(n))
        counts[key] = n.value

    totals = {"faces": 0, "groups": 0, "instances": 0}

    def walk(ents):
        n = c_size_t()
        s("SUEntitiesGetNumFaces", ents, byref(n))
        totals["faces"] += n.value
        s("SUEntitiesGetNumInstances", ents, byref(n))
        totals["instances"] += n.value
        s("SUEntitiesGetNumGroups", ents, byref(n))
        k = n.value
        totals["groups"] += k
        if k:
            groups = (Ref * k)()
            got = c_size_t()
            s("SUEntitiesGetGroups", ents, c_size_t(k), groups, byref(got))
            for g in groups[: got.value]:
                child = Ref()
                s("SUGroupGetEntities", g, byref(child))
                walk(child)

    root = Ref()
    s("SUModelGetEntities", model, byref(root))
    walk(root)
    counts.update(totals)
    s("SUModelRelease", byref(model))
    return counts


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", type=Path, default=DEFAULT_SDK, help="folder containing SketchUpAPI.dll")
    ap.add_argument("--scene", type=Path, default=SCENE)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    if not (args.sdk / "SketchUpAPI.dll").exists():
        sys.exit(f"SketchUpAPI.dll not found in {args.sdk}")
    scene = json.loads(args.scene.read_text(encoding="utf-8"))
    sdk = SDK(args.sdk)
    sdk("SUInitialize")
    try:
        w = Writer(sdk, scene)
        w.write(args.out)
        print(f"wrote {args.out} ({args.out.stat().st_size / 1e6:.1f} MB): {w.stats}")
        print("reopened:", verify(sdk, args.out))
    finally:
        sdk.api.SUTerminate()


if __name__ == "__main__":
    main()
