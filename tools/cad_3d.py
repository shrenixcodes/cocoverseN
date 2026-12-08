"""Export the 3D SketchUp scene (sketchup/out/scene.json) as 3D DXF and DWG.

Usage:
    python tools/cad_3d.py [--oda path/to/ODAFileConverter.exe]

Creates ``cad/cocoversen_3d.dxf`` and (when ODA File Converter is available or
passed via ``--oda`` / ``ODA_FILE_CONVERTER``) ``cad/cocoversen_3d.dwg`` with:
  * 1:1 millimetre units matching ``cad/cocoversen_drawing_set.dwg`` ($INSUNITS=4).
  * The same 15 layers as the SketchUp model (``0`` for ``Layer0`` + 14 tags),
    preserving wrapper inserts for levels and service zones so categories and
    floors can be toggled independently.
  * DXF ``BLOCK`` definitions for all SketchUp components + ``INSERT``s with
    exact 3D placement, Z-rotation, and scale, plus ``3DFACE`` surfaces carrying
    true RGB material colors, nearest ACI fallback, and material transparency.
  * Active 3D aerial viewport plus named ``VIEW``s matching the SketchUp scenes.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import ezdxf
from ezdxf import colors
from ezdxf.addons import odafc

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCENE = ROOT / "sketchup" / "out" / "scene.json"
DEFAULT_OUT = ROOT / "cad"
BASENAME = "cocoversen_3d"
IN2MM = 25.4
INVALID_SYMBOL_RE = re.compile(r'[<>/\\":;?*|,=`]+')

# Layer visual properties: (ACI color, (R, G, B))
LAYER_STYLES: dict[str, tuple[int, tuple[int, int, int]]] = {
    "Site": (43, (180, 155, 120)),
    "Level 0 - Ground floor": (7, (230, 230, 230)),
    "Level 1 - First floor": (7, (230, 230, 230)),
    "Structure": (44, (165, 138, 104)),
    "External walls": (41, (210, 180, 140)),
    "Internal walls": (254, (230, 220, 210)),
    "Doors & windows": (141, (100, 150, 200)),
    "Roofs": (24, (190, 85, 55)),
    "Furniture": (36, (139, 90, 43)),
    "Landscape": (94, (70, 130, 50)),
    "Water features": (140, (50, 150, 200)),
    "Lighting": (50, (255, 215, 80)),
    "Circulation": (253, (190, 185, 175)),
    "Service areas": (243, (150, 130, 120)),
}

WRAPPER_LAYERS = {
    "Level 0 - Ground floor",
    "Level 1 - First floor",
    "Service areas",
}


def sanitize_symbol(name: str, used: set[str] | None = None) -> str:
    """Return a valid unique DXF symbol-table name (BLOCK / VIEW / LAYER)."""
    clean = INVALID_SYMBOL_RE.sub("_", (name or "Unnamed")).strip() or "Unnamed"
    if used is None:
        return clean
    candidate = clean
    idx = 2
    while candidate.lower() in used:
        candidate = f"{clean}_{idx}"
        idx += 1
    used.add(candidate.lower())
    return candidate


def nearest_aci(rgb: tuple[int, int, int]) -> int:
    """Map an (R, G, B) tuple to the closest non-black standard ACI index (1..255)."""
    r, g, b = rgb
    best_aci = 7
    best_d2 = float("inf")
    for aci in range(1, 256):
        cr, cg, cb = colors.aci2rgb(aci)
        d2 = (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best_aci = aci
    return best_aci


def build_material_table(raw_mats: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Precompute DXF true_color, ACI fallback, and transparency for each material."""
    table: dict[str, dict[str, Any]] = {}
    for mat in raw_mats:
        rgb = tuple(int(c) for c in mat["color"][:3])
        alpha = float(mat.get("alpha", 1.0))
        entry: dict[str, Any] = {
            "true_color": colors.rgb2int(rgb),
            "color": nearest_aci(rgb),
            "transparency": max(0.0, min(1.0, 1.0 - alpha)) if alpha < 0.999 else 0.0,
        }
        table[mat["name"]] = entry
    return table


def dxf_layer_name(skp_layer: str | None) -> str:
    """Convert SketchUp layer names to DXF layer names."""
    if not skp_layer or skp_layer == "Layer0":
        return "0"
    return skp_layer


def newell_normal(pts: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    """Compute unit Newell polygon normal in 3D."""
    nx = ny = nz = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1, z1 = pts[i]
        x2, y2, z2 = pts[(i + 1) % n]
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    length = math.sqrt(nx * nx + ny * ny + nz * nz)
    if length < 1e-9:
        return (0.0, 0.0, 1.0)
    return (nx / length, ny / length, nz / length)


def ear_clip_indices(pts: list[tuple[float, float, float]]) -> list[tuple[int, int, int]]:
    """Triangulate any simple planar 3D polygon by ear clipping."""
    n = len(pts)
    if n < 3:
        return []
    if n == 3:
        return [(0, 1, 2)]

    nx, ny, nz = newell_normal(pts)

    def cross_dot_n(a: tuple[float, float, float], b: tuple[float, float, float], c: tuple[float, float, float]) -> float:
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        cx, cy, cz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        return cx * nx + cy * ny + cz * nz

    def pt_in_tri(p: tuple[float, float, float], a: tuple[float, float, float], b: tuple[float, float, float], c: tuple[float, float, float]) -> bool:
        return (
            cross_dot_n(a, b, p) >= -1e-6
            and cross_dot_n(b, c, p) >= -1e-6
            and cross_dot_n(c, a, p) >= -1e-6
        )

    remaining = list(range(n))
    tris: list[tuple[int, int, int]] = []
    guard = n * n
    i = 0
    while len(remaining) > 3 and guard > 0:
        guard -= 1
        m = len(remaining)
        ia = remaining[(i - 1) % m]
        ib = remaining[i % m]
        ic = remaining[(i + 1) % m]
        a, b, c = pts[ia], pts[ib], pts[ic]
        if cross_dot_n(a, b, c) > 1e-6:
            if not any(
                k not in (ia, ib, ic) and pt_in_tri(pts[k], a, b, c)
                for k in remaining
            ):
                tris.append((ia, ib, ic))
                remaining.pop(i % m)
                i = i % len(remaining)
                continue
        i = (i + 1) % m

    if len(remaining) == 3:
        tris.append((remaining[0], remaining[1], remaining[2]))
    return tris


def is_convex_quad(pts: list[tuple[float, float, float]]) -> bool:
    """Return True if a 4-vertex polygon is planar and convex."""
    nx, ny, nz = newell_normal(pts)
    signs = []
    for i in range(4):
        a = pts[i]
        b = pts[(i + 1) % 4]
        c = pts[(i + 2) % 4]
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - b[0], c[1] - b[1], c[2] - b[2]
        d = (uy * vz - uz * vy) * nx + (uz * vx - ux * vz) * ny + (ux * vy - uy * vx) * nz
        signs.append(d)
    return all(s > -1e-6 for s in signs) and any(s > 1e-6 for s in signs)


def to_mm_point(pt: list[float]) -> tuple[float, float, float]:
    return (round(pt[0] * IN2MM, 3), round(pt[1] * IN2MM, 3), round(pt[2] * IN2MM, 3))


def transform_point(m: list[float], pt: tuple[float, float, float]) -> tuple[float, float, float]:
    """Apply a column-major 4x4 matrix (translation in inches) to a point in inches, returning mm."""
    x, y, z = pt
    wx = m[0] * x + m[4] * y + m[8] * z + m[12]
    wy = m[1] * x + m[5] * y + m[9] * z + m[13]
    wz = m[2] * x + m[6] * y + m[10] * z + m[14]
    return (round(wx * IN2MM, 3), round(wy * IN2MM, 3), round(wz * IN2MM, 3))


def decompose_z_rigid(m: list[float]) -> tuple[tuple[float, float, float], float, float, float, float] | None:
    """Decompose column-major 4x4 transform into (tx,ty,tz mm, deg, sx, sy, sz) if Z-rotation + scale."""
    bx = (m[0], m[1], m[2])
    by = (m[4], m[5], m[6])
    bz = (m[8], m[9], m[10])
    # Require Z-axis strictly vertical and X/Y axes horizontal & orthogonal
    if abs(bx[2]) > 1e-5 or abs(by[2]) > 1e-5 or abs(bz[0]) > 1e-5 or abs(bz[1]) > 1e-5:
        return None
    sx = math.sqrt(bx[0] * bx[0] + bx[1] * bx[1])
    sy = math.sqrt(by[0] * by[0] + by[1] * by[1])
    sz = bz[2]
    if sx < 1e-9 or sy < 1e-9 or sz <= 1e-9:
        return None
    dot_xy = (bx[0] * by[0] + bx[1] * by[1]) / (sx * sy)
    det_xy = (bx[0] * by[1] - bx[1] * by[0]) / (sx * sy)
    if abs(dot_xy) > 1e-4 or det_xy <= 0.0:
        return None
    deg = math.degrees(math.atan2(bx[1], bx[0]))
    insert_pt = (round(m[12] * IN2MM, 3), round(m[13] * IN2MM, 3), round(m[14] * IN2MM, 3))
    return (insert_pt, round(deg, 6), round(sx, 6), round(sy, 6), round(sz, 6))


class Scene3DExporter:
    """Translate scene.json entities into an ezdxf R2018 3D CAD document."""

    def __init__(self, scene: dict[str, Any]) -> None:
        self.scene = scene
        self.doc = ezdxf.new("R2018", units=4)
        self.doc.header["$MEASUREMENT"] = 1
        self.doc.header["$LUNITS"] = 2
        self.doc.header["$INSUNITS"] = 4
        self.doc.header["$LWDISPLAY"] = 1

        self.materials = build_material_table(scene.get("materials", []))
        self.used_block_names: set[str] = {b.name.lower() for b in self.doc.blocks}
        self.def_block_names: list[str] = []
        self.stats: Counter[str] = Counter()
        self.layer_counts: Counter[str] = Counter()
        self.min_pt = [float("inf"), float("inf"), float("inf")]
        self.max_pt = [float("-inf"), float("-inf"), float("-inf")]

        self._setup_layers()
        self._build_component_blocks()
        self._build_root()
        self._setup_views()

        if self.min_pt[0] < self.max_pt[0]:
            extmin = tuple(round(v, 3) for v in self.min_pt)
            extmax = tuple(round(v, 3) for v in self.max_pt)
            msp = self.doc.modelspace()
            msp.dxf.extmin = extmin
            msp.dxf.extmax = extmax
            self.doc.header["$EXTMIN"] = extmin
            self.doc.header["$EXTMAX"] = extmax

    def _setup_layers(self) -> None:
        for lname in self.scene.get("layers", []):
            if lname == "Layer0":
                continue
            aci, rgb = LAYER_STYLES.get(lname, (7, (220, 220, 220)))
            layer = self.doc.layers.add(lname, color=aci)
            layer.rgb = rgb

    def _track_bounds(self, pts: list[tuple[float, float, float]]) -> None:
        for x, y, z in pts:
            if x < self.min_pt[0]:
                self.min_pt[0] = x
            if y < self.min_pt[1]:
                self.min_pt[1] = y
            if z < self.min_pt[2]:
                self.min_pt[2] = z
            if x > self.max_pt[0]:
                self.max_pt[0] = x
            if y > self.max_pt[1]:
                self.max_pt[1] = y
            if z > self.max_pt[2]:
                self.max_pt[2] = z

    def _add_polygon_3dfaces(
        self,
        layout: Any,
        pts_mm: list[tuple[float, float, float]],
        layer: str,
        mat_name: str,
        track_bounds: bool = True,
    ) -> None:
        n = len(pts_mm)
        if n < 3:
            return
        if track_bounds:
            self._track_bounds(pts_mm)

        mat = self.materials.get(mat_name)
        attribs: dict[str, Any] = {"layer": layer}
        if mat:
            attribs["color"] = mat["color"]
            attribs["true_color"] = mat["true_color"]
        transp = mat["transparency"] if mat else 0.0

        def emit(verts: list[tuple[float, float, float]], hidden_edges: tuple[int, ...] = ()) -> None:
            face = layout.add_3dface(verts, dxfattribs=attribs)
            if transp > 0.0:
                face.transparency = transp
            for edge_idx in hidden_edges:
                face.set_edge_visibility(edge_idx, False)
            self.stats["3dfaces"] += 1
            self.layer_counts[layer] += 1

        if n == 3:
            emit(pts_mm)
        elif n == 4 and is_convex_quad(pts_mm):
            emit(pts_mm)
        else:
            tris = ear_clip_indices(pts_mm)
            boundary = {(i, (i + 1) % n) for i in range(n)}
            boundary |= {((i + 1) % n, i) for i in range(n)}
            for ia, ib, ic in tris:
                hidden = []
                if (ia, ib) not in boundary:
                    hidden.append(0)
                if (ib, ic) not in boundary:
                    hidden.append(1)
                if (ic, ia) not in boundary:
                    hidden.append(3)
                emit([pts_mm[ia], pts_mm[ib], pts_mm[ic]], tuple(hidden))

    def _emit_transformed_definition(
        self, layout: Any, def_idx: int, matrix: list[float], layer: str
    ) -> None:
        """Fallback: flatten a non-rigid component instance directly to 3DFACEs."""
        defn = self.scene["definitions"][def_idx]
        for face in defn["entities"].get("faces", []):
            mat_name, raw_pts = face[0], face[1]
            pts_mm = [transform_point(matrix, tuple(p)) for p in raw_pts]
            self._add_polygon_3dfaces(layout, pts_mm, layer, mat_name, track_bounds=True)

    def _build_component_blocks(self) -> None:
        for defn in self.scene.get("definitions", []):
            bname = sanitize_symbol(defn["name"], self.used_block_names)
            self.def_block_names.append(bname)
            blk = self.doc.blocks.new(name=bname)
            self._emit_raw_entities(blk, defn["entities"], layer="0", track_bounds=False)
            self.stats["component_blocks"] += 1

    def _emit_raw_entities(
        self, layout: Any, ents: dict[str, Any], layer: str, track_bounds: bool = True
    ) -> None:
        for face in ents.get("faces", []):
            mat_name, raw_pts = face[0], face[1]
            pts_mm = [to_mm_point(p) for p in raw_pts]
            self._add_polygon_3dfaces(layout, pts_mm, layer, mat_name, track_bounds=track_bounds)

        for inst in ents.get("instances", []):
            inst_layer = dxf_layer_name(inst.get("layer")) if inst.get("layer") else layer
            decomp = decompose_z_rigid(inst["transform"])
            if decomp is None:
                self._emit_transformed_definition(layout, inst["definition"], inst["transform"], inst_layer)
                self.stats["flattened_instances"] += 1
            else:
                pt_mm, deg, sx, sy, sz = decomp
                bname = self.def_block_names[inst["definition"]]
                layout.add_blockref(
                    bname,
                    pt_mm,
                    dxfattribs={
                        "layer": inst_layer,
                        "rotation": deg,
                        "xscale": sx,
                        "yscale": sy,
                        "zscale": sz,
                    },
                )
                self._track_bounds([pt_mm])
                self.stats["inserts"] += 1
                self.layer_counts[inst_layer] += 1

    def _emit_scene_tree(
        self,
        layout: Any,
        ents: dict[str, Any],
        current_layer: str,
        scope_prefix: str = "",
    ) -> None:
        self._emit_raw_entities(layout, ents, current_layer, track_bounds=True)

        for grp in ents.get("groups", []):
            g_name = grp.get("name") or ""
            g_layer = grp.get("layer")
            next_layer = dxf_layer_name(g_layer) if g_layer else current_layer

            if g_layer in WRAPPER_LAYERS and grp["entities"].get("groups"):
                raw_blk = f"{scope_prefix} - {g_name}" if scope_prefix else g_name
                bname = sanitize_symbol(raw_blk, self.used_block_names)
                blk = self.doc.blocks.new(name=bname)
                next_scope = f"{scope_prefix} - {g_name}" if scope_prefix else g_name
                self._emit_scene_tree(blk, grp["entities"], current_layer="0", scope_prefix=next_scope)
                layout.add_blockref(bname, (0.0, 0.0, 0.0), dxfattribs={"layer": g_layer})
                self.stats["wrapper_blocks"] += 1
                self.stats["inserts"] += 1
                self.layer_counts[g_layer] += 1
            else:
                next_scope = g_name if (not scope_prefix and g_name not in ("Buildings", "Site & landscape")) else scope_prefix
                self._emit_scene_tree(layout, grp["entities"], current_layer=next_layer, scope_prefix=next_scope)

    def _build_root(self) -> None:
        self._emit_scene_tree(self.doc.modelspace(), self.scene["root"], current_layer="0")

    def _setup_views(self) -> None:
        pages = self.scene.get("pages", [])
        used_views: set[str] = set()
        default_page: dict[str, Any] | None = None

        for page in pages:
            vname = sanitize_symbol(page["name"], used_views)
            eye = [v * IN2MM for v in page["eye"]]
            tgt = [v * IN2MM for v in page["target"]]
            dx, dy, dz = eye[0] - tgt[0], eye[1] - tgt[1], eye[2] - tgt[2]
            dist = math.sqrt(dx * dx + dy * dy + dz * dz) or 1000.0
            is_persp = bool(page.get("perspective", False))
            fov = float(page.get("fov") or 50.0)
            if is_persp:
                height = 2.0 * dist * math.tan(math.radians(fov) * 0.5)
                focal = 18.0 / max(math.tan(math.radians(fov) * 0.5), 0.1)
            else:
                height = float(page.get("height") or 1200.0) * IN2MM
                focal = 50.0

            view = self.doc.views.add(vname)
            view.dxf.target = tuple(round(v, 2) for v in tgt)
            view.dxf.direction = tuple(round(v, 2) for v in (dx, dy, dz))
            view.dxf.height = round(height, 2)
            view.dxf.width = round(height * 1.5, 2)
            view.dxf.focal_length = round(focal, 2)
            view.dxf.view_mode = 1 if is_persp else 0
            self.stats["views"] += 1

            if page["name"].startswith("16 "):
                default_page = page

        if default_page is None and pages:
            default_page = pages[-1]
        if default_page:
            eye = [v * IN2MM for v in default_page["eye"]]
            tgt = [v * IN2MM for v in default_page["target"]]
            dx, dy, dz = eye[0] - tgt[0], eye[1] - tgt[1], eye[2] - tgt[2]
            vp = self.doc.viewports.get("*Active")[0]
            vp.dxf.target = tuple(round(v, 2) for v in tgt)
            vp.dxf.direction = tuple(round(v, 2) for v in (dx, dy, dz))
            vp.dxf.height = 175000.0
            vp.dxf.aspect_ratio = 1.6


def verify_document(doc: ezdxf.document.Drawing, label: str) -> None:
    """Run ezdxf audit on doc and raise if any errors are present."""
    auditor = doc.audit()
    if auditor.errors:
        sample = "; ".join(str(e) for e in auditor.errors[:5])
        raise RuntimeError(f"{label} audit failed with {len(auditor.errors)} errors: {sample}")


def count_entities(doc: ezdxf.document.Drawing) -> tuple[int, int, int, int, int]:
    """Return (layers, user_blocks, views, total_3dfaces, total_inserts) for parity verification."""
    user_layers = [l.dxf.name for l in doc.layers if l.dxf.name != "Defpoints"]
    user_blocks = [b for b in doc.blocks if not b.name.startswith("*")]
    total_faces = 0
    total_inserts = 0
    for space in [doc.modelspace(), *user_blocks]:
        for ent in space:
            kind = ent.dxftype()
            if kind == "3DFACE":
                total_faces += 1
            elif kind == "INSERT":
                total_inserts += 1
    return len(user_layers), len(user_blocks), len(doc.views), total_faces, total_inserts


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 3D DXF and DWG from SketchUp scene.json.")
    parser.add_argument("--scene", default=str(DEFAULT_SCENE), help="Path to sketchup/out/scene.json.")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Output directory (default: cad/).")
    parser.add_argument("--oda", default=os.environ.get("ODA_FILE_CONVERTER"), help="Path to ODAFileConverter.exe.")
    args = parser.parse_args()

    scene_path = Path(args.scene)
    if not scene_path.is_file():
        print(f"Scene JSON not found: {scene_path}", file=sys.stderr)
        print("Run `ruby sketchup/test/run_offline.rb` first to build scene.json.", file=sys.stderr)
        return 1

    with scene_path.open("r", encoding="utf-8") as fh:
        scene = json.load(fh)

    exporter = Scene3DExporter(scene)
    verify_document(exporter.doc, "3D DXF")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    dxf_path = out_dir / f"{BASENAME}.dxf"
    exporter.doc.saveas(dxf_path)

    print(
        f"DXF built: {dxf_path} "
        f"(3dfaces={exporter.stats['3dfaces']}, inserts={exporter.stats['inserts']}, "
        f"component_blocks={exporter.stats['component_blocks']}, "
        f"wrapper_blocks={exporter.stats['wrapper_blocks']}, "
        f"views={exporter.stats['views']}, flattened={exporter.stats['flattened_instances']})"
    )
    print("Layer distribution:")
    for lname in [*(l for l in scene.get("layers", []) if l != "Layer0"), "0"]:
        print(f"  {lname:26s}: {exporter.layer_counts.get(lname, 0)}")

    if args.oda:
        ezdxf.options.set("odafc-addon", "win_exec_path", args.oda)
        dwg_path = out_dir / f"{BASENAME}.dwg"
        odafc.export_dwg(exporter.doc, str(dwg_path), version="R2018", replace=True)
        back = odafc.readfile(str(dwg_path))
        verify_document(back, "DWG round-trip")
        src_counts = count_entities(exporter.doc)
        dwg_counts = count_entities(back)
        if dwg_counts != src_counts:
            raise RuntimeError(f"DWG round-trip entity mismatch: DXF={src_counts} DWG={dwg_counts}")
        print(
            f"DWG round-trip OK: {dwg_path} "
            f"(layers={dwg_counts[0]}, blocks={dwg_counts[1]}, "
            f"views={dwg_counts[2]}, 3dfaces={dwg_counts[3]}, "
            f"inserts={dwg_counts[4]}, msp_entities={len(list(back.modelspace()))}, audit_errors=0)"
        )
    else:
        print("Note: --oda not specified; skipped DWG export.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
