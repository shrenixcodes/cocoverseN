"""Render flat-shaded preview images of every scene from the recorded scene graph.

Reads sketchup/out/scene.json (written by sketchup/test/run_offline.rb) and
writes renders/<scene>.png. This is a small software rasteriser (z-buffer,
sun shading, edge lines) for checking the model without SketchUp. It is not
a substitute for proper renders.

    python tools/preview.py [--width 1600] [--only "02 Main arrival"]
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SCENE = ROOT / "sketchup" / "out" / "scene.json"
OUT_DIR = ROOT / "renders"
IN2M = 0.0254
SUN = np.array([0.45, -0.55, 0.70])
SUN = SUN / np.linalg.norm(SUN)
MERGE_EDGES = {"foliage", "foliage_dark", "foliage_olive", "foliage_yellow", "hedge", "water", "water_pool"}


def flatten(scene):
    """Return polygons in world metres with colour, alpha, tag set and edge id."""
    mats = {m["name"]: (np.array(m["color"], float) / 255.0, m["alpha"]) for m in scene["materials"]}
    defs = scene["definitions"]
    polys = []
    counter = [0]

    def walk(ents, xf, tags, obj_id):
        for mat, pts in ents["faces"]:
            p = np.array(pts, float) * IN2M
            p = p @ xf[:3, :3].T + xf[:3, 3]
            color, alpha = mats.get(mat, (np.array([0.8, 0.8, 0.8]), 1.0))
            counter[0] += 1
            eid = obj_id if mat in MERGE_EDGES else counter[0]
            polys.append((p, color, alpha, tags, eid))
        for g in ents["groups"]:
            walk(g["entities"], xf, tags | ({g["layer"]} if g["layer"] else set()), obj_id)
        for inst in ents["instances"]:
            m = np.array(inst["transform"], float).reshape(4, 4).T
            m[:3, 3] *= IN2M
            counter[0] += 1
            child_tags = tags | ({inst["layer"]} if inst["layer"] else set())
            walk(defs[inst["definition"]]["entities"], xf @ m, child_tags, -counter[0])

    walk(scene["root"], np.eye(4), frozenset(), 0)
    return polys


def look_at(eye, target, up):
    f = target - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, up)
    if np.linalg.norm(r) < 1e-9:
        r = np.cross(f, np.array([0.0, 1.0, 0.0]))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    rot = np.stack([r, u, -f])
    return rot, eye


def clip_near(v, near):
    """Sutherland-Hodgman clip of a view-space polygon against z <= -near."""
    out = []
    n = len(v)
    for i in range(n):
        a, b = v[i], v[(i + 1) % n]
        ina, inb = a[2] <= -near, b[2] <= -near
        if ina:
            out.append(a)
        if ina != inb:
            t = (-near - a[2]) / (b[2] - a[2])
            out.append(a + (b - a) * t)
    return np.array(out) if len(out) >= 3 else None


def render(polys, page, width, height):
    eye = np.array(page["eye"]) * IN2M
    target = np.array(page["target"]) * IN2M
    up = np.array(page["up"], float)
    rot, origin = look_at(eye, target, up)
    persp = page["perspective"]
    aspect = width / height
    if persp:
        fy = 1.0 / np.tan(np.radians(page["fov"]) / 2)
        fx = fy / aspect
    else:
        half_h = page["height"] * IN2M / 2
        half_w = half_h * aspect

    hidden = set(page["hidden"])
    zbuf = np.full((height, width), np.inf)
    rgb = np.zeros((height, width, 3))
    ids = np.zeros((height, width), np.int64)
    sky_top, sky_bottom = np.array([0.62, 0.74, 0.86]), np.array([0.93, 0.91, 0.86])
    t = np.linspace(0, 1, height)[:, None, None]
    rgb[:] = sky_top * (1 - t) + sky_bottom * t
    transparent = []

    def project(v):
        z = -v[:, 2]
        if persp:
            x = v[:, 0] / z * fx
            y = v[:, 1] / z * fy
            depth = 1.0 / z
            depth = -depth
        else:
            x = v[:, 0] / half_w
            y = v[:, 1] / half_h
            depth = z
        sx = (x + 1) * 0.5 * width
        sy = (1 - y) * 0.5 * height
        return sx, sy, depth

    def raster(sx, sy, depth, color, alpha, eid, write):
        for k in range(1, len(sx) - 1):
            tri_x = np.array([sx[0], sx[k], sx[k + 1]])
            tri_y = np.array([sy[0], sy[k], sy[k + 1]])
            tri_d = np.array([depth[0], depth[k], depth[k + 1]])
            x0, x1 = int(max(0, np.floor(tri_x.min()))), int(min(width - 1, np.ceil(tri_x.max())))
            y0, y1 = int(max(0, np.floor(tri_y.min()))), int(min(height - 1, np.ceil(tri_y.max())))
            if x0 > x1 or y0 > y1:
                continue
            den = (tri_y[1] - tri_y[2]) * (tri_x[0] - tri_x[2]) + (tri_x[2] - tri_x[1]) * (tri_y[0] - tri_y[2])
            if abs(den) < 1e-9:
                continue
            px, py = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((tri_y[1] - tri_y[2]) * (px - tri_x[2]) + (tri_x[2] - tri_x[1]) * (py - tri_y[2])) / den
            w1 = ((tri_y[2] - tri_y[0]) * (px - tri_x[2]) + (tri_x[0] - tri_x[2]) * (py - tri_y[2])) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any():
                continue
            d = w0 * tri_d[0] + w1 * tri_d[1] + w2 * tri_d[2]
            zs = zbuf[y0:y1 + 1, x0:x1 + 1]
            vis = inside & (d < zs - 1e-7)
            if not vis.any():
                continue
            if write:
                zs[vis] = d[vis]
                rgb[y0:y1 + 1, x0:x1 + 1][vis] = color
                ids[y0:y1 + 1, x0:x1 + 1][vis] = eid
            else:
                block = rgb[y0:y1 + 1, x0:x1 + 1]
                block[vis] = block[vis] * (1 - alpha) + color * alpha

    for p, color, alpha, tags, eid in polys:
        if tags & hidden:
            continue
        v = (p - origin) @ rot.T
        if persp:
            if (v[:, 2] > -0.05).all():
                continue
            if (v[:, 2] > -0.05).any():
                v = clip_near(v, 0.05)
                if v is None:
                    continue
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(n) < 1e-12 and len(p) > 3:
            n = np.cross(p[2] - p[0], p[3] - p[0])
        nn = np.linalg.norm(n)
        n = n / nn if nn > 0 else np.array([0, 0, 1.0])
        view_dir = (eye - p.mean(axis=0)) if persp else -(target - eye)
        if np.dot(n, view_dir) < 0:
            n = -n
        shade = 0.58 + 0.42 * max(0.0, float(np.dot(n, SUN)))
        if n[2] > 0.9:
            shade = max(shade, 0.92)
        shaded = np.clip(color * shade, 0, 1)
        sx, sy, depth = project(v)
        if sx.max() < 0 or sx.min() > width or sy.max() < 0 or sy.min() > height:
            continue
        if alpha < 0.99:
            transparent.append((sx, sy, depth, shaded, alpha))
        else:
            raster(sx, sy, depth, shaded, alpha, eid, True)
    for sx, sy, depth, shaded, alpha in transparent:
        raster(sx, sy, depth, shaded, alpha, 0, False)

    edges = np.zeros((height, width), bool)
    edges[:, 1:] |= ids[:, 1:] != ids[:, :-1]
    edges[1:, :] |= ids[1:, :] != ids[:-1, :]
    edges &= np.isfinite(zbuf)
    rgb[edges] *= 0.55
    return Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--only", default=None, help="render a single scene by name")
    args = ap.parse_args()
    scene = json.loads(SCENE.read_text(encoding="utf-8"))
    polys = flatten(scene)
    print(f"{len(polys)} polygons")
    OUT_DIR.mkdir(exist_ok=True)
    height = args.width * 9 // 16
    for page in scene["pages"]:
        if args.only and page["name"] != args.only:
            continue
        img = render(polys, page, args.width, height)
        slug = re.sub(r"[^a-z0-9]+", "-", page["name"].lower()).strip("-")
        path = OUT_DIR / f"{slug}.png"
        img.save(path, optimize=True)
        print("wrote", path.relative_to(ROOT))


if __name__ == "__main__":
    main()
