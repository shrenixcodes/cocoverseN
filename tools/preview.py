"""Render shaded preview images of every scene from the recorded scene graph.

Reads sketchup/out/scene.json (written by sketchup/test/run_offline.rb) and
writes renders/<scene>.png. This is a small software rasteriser with a
z-buffer, sun shadows (shadow map), distance haze, edge lines and
supersampled anti-aliasing. It is for checking and presenting the model
without SketchUp; it is not a photoreal renderer.

    python tools/preview.py [--width 1600] [--ssaa 1.5] [--only "02 Main arrival"]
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
SUN = np.array([0.42, -0.58, 0.70])
SUN = SUN / np.linalg.norm(SUN)
AMBIENT, DIFFUSE = 0.52, 0.55
SKY_TOP, SKY_BOTTOM = np.array([0.58, 0.72, 0.86]), np.array([0.94, 0.92, 0.87])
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
            n = np.zeros(3)
            for i in range(len(p)):
                n += np.cross(p[i], p[(i + 1) % len(p)])
            nn = np.linalg.norm(n)
            n = n / nn if nn > 0 else np.array([0.0, 0.0, 1.0])
            polys.append((p, color, alpha, tags, eid, n))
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


class Raster:
    """Z-buffered triangle rasteriser over screen-space polygons."""

    def __init__(self, width, height, channels=True):
        self.w, self.h = width, height
        self.z = np.full((height, width), np.inf)
        if channels:
            self.col = np.zeros((height, width, 3))
            self.lam = np.zeros((height, width))
            self.nor = np.zeros((height, width, 3))
            self.ids = np.zeros((height, width), np.int64)

    def draw(self, sx, sy, depth, color=None, lam=0.0, eid=0, normal=None, blend=None, pad_px=0.0):
        w, h = self.w, self.h
        for k in range(1, len(sx) - 1):
            tx = np.array([sx[0], sx[k], sx[k + 1]])
            ty = np.array([sy[0], sy[k], sy[k + 1]])
            td = np.array([depth[0], depth[k], depth[k + 1]])
            x0, x1 = int(max(0, np.floor(tx.min() - pad_px))), int(min(w - 1, np.ceil(tx.max() + pad_px)))
            y0, y1 = int(max(0, np.floor(ty.min() - pad_px))), int(min(h - 1, np.ceil(ty.max() + pad_px)))
            if x0 > x1 or y0 > y1:
                continue
            den = (ty[1] - ty[2]) * (tx[0] - tx[2]) + (tx[2] - tx[1]) * (ty[0] - ty[2])
            if abs(den) < 1e-9:
                continue
            px, py = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((ty[1] - ty[2]) * (px - tx[2]) + (tx[2] - tx[1]) * (py - ty[2])) / den
            w1 = ((ty[2] - ty[0]) * (px - tx[2]) + (tx[0] - tx[2]) * (py - ty[2])) / den
            w2 = 1 - w0 - w1
            if pad_px > 0.0:
                ad = abs(den)
                t0 = pad_px * float(np.hypot(ty[1] - ty[2], tx[2] - tx[1])) / ad
                t1 = pad_px * float(np.hypot(ty[2] - ty[0], tx[0] - tx[2])) / ad
                t2 = pad_px * float(np.hypot(ty[0] - ty[1], tx[1] - tx[0])) / ad
                inside = (w0 >= -t0) & (w1 >= -t1) & (w2 >= -t2)
            else:
                inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any():
                continue
            d = w0 * td[0] + w1 * td[1] + w2 * td[2]
            zs = self.z[y0:y1 + 1, x0:x1 + 1]
            vis = inside & (d < zs - 1e-7)
            if not vis.any():
                continue
            if blend is not None:
                block = blend[y0:y1 + 1, x0:x1 + 1]
                block[vis] = block[vis] * (1 - color[1]) + color[0] * color[1]
                continue
            zs[vis] = d[vis]
            if color is not None:
                self.col[y0:y1 + 1, x0:x1 + 1][vis] = color
                self.lam[y0:y1 + 1, x0:x1 + 1][vis] = lam
                self.ids[y0:y1 + 1, x0:x1 + 1][vis] = eid
                if normal is not None:
                    self.nor[y0:y1 + 1, x0:x1 + 1][vis] = normal


class SunShadow:
    """Orthographic shadow map seen from the sun with normal-offset bias and 2x2 PCF."""

    def __init__(self, polys, size=3600, extent=(-25, -25, 285, 225)):
        f = -SUN
        r = np.cross(f, [0.0, 0.0, 1.0])
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        self.basis = np.stack([r, u, f])
        corners = np.array([[x, y, z] for x in extent[0::2] for y in extent[1::2] for z in (0.0, 25.0)])
        proj = corners @ self.basis.T
        self.lo = proj[:, :2].min(axis=0)
        self.hi = proj[:, :2].max(axis=0)
        self.size = size
        self.r = Raster(size, size, channels=False)
        ex0, ey0, ex1, ey1 = extent[0] - 25, extent[1] - 25, extent[2] + 25, extent[3] + 25
        for p, _, alpha, _, _, _ in polys:
            if alpha < 0.99 or p[:, 2].max() <= 0.02:
                continue
            if p[:, 0].max() < ex0 or p[:, 0].min() > ex1 or p[:, 1].max() < ey0 or p[:, 1].min() > ey1:
                continue
            q = p @ self.basis.T
            sx, sy = self._screen(q)
            if sx.max() < 0 or sx.min() > size or sy.max() < 0 or sy.min() > size:
                continue
            self.r.draw(sx, sy, q[:, 2], pad_px=0.45)

    def _screen(self, q):
        sx = (q[:, 0] - self.lo[0]) / (self.hi[0] - self.lo[0]) * self.size
        sy = (self.hi[1] - q[:, 1]) / (self.hi[1] - self.lo[1]) * self.size
        return sx, sy

    def lit(self, world, normals):
        slope = 1.0 - np.clip(np.abs(normals @ SUN), 0.0, 1.0)
        biased = world + normals * (0.04 + 0.14 * slope[:, None])
        q = biased @ self.basis.T
        sx, sy = self._screen(q)
        inside = (sx >= 0) & (sx < self.size) & (sy >= 0) & (sy < self.size)
        acc = np.zeros(len(q), float)
        for dx, dy in ((-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5)):
            ix = np.clip((sx + dx).astype(int), 0, self.size - 1)
            iy = np.clip((sy + dy).astype(int), 0, self.size - 1)
            acc += (~inside | (q[:, 2] <= self.r.z[iy, ix] + 0.06))
        return acc * 0.25


def look_at(eye, target, up):
    f = target - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, up)
    if np.linalg.norm(r) < 1e-9:
        r = np.cross(f, np.array([0.0, 1.0, 0.0]))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return np.stack([r, u, -f])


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


def render(polys, page, width, height, shadow):
    eye = np.array(page["eye"]) * IN2M
    target = np.array(page["target"]) * IN2M
    rot = look_at(eye, target, np.array(page["up"], float))
    persp = page["perspective"]
    aspect = width / height
    if persp:
        fy = 1.0 / np.tan(np.radians(page["fov"]) / 2)
        fx = fy / aspect
    else:
        half_h = page["height"] * IN2M / 2
        half_w = half_h * aspect
    view_axis = (target - eye) / np.linalg.norm(target - eye)

    def project(v):
        z = -v[:, 2]
        if persp:
            return (v[:, 0] / z * fx + 1) * 0.5 * width, (1 - v[:, 1] / z * fy) * 0.5 * height, -1.0 / z
        return (v[:, 0] / half_w + 1) * 0.5 * width, (1 - v[:, 1] / half_h) * 0.5 * height, z

    hidden = set(page["hidden"])
    ras = Raster(width, height)
    transparent = []
    for p, color, alpha, tags, eid, n in polys:
        if tags & hidden:
            continue
        v = (p - eye) @ rot.T
        if persp:
            if (v[:, 2] > -0.05).all():
                continue
            if (v[:, 2] > -0.05).any():
                v = clip_near(v, 0.05)
                if v is None:
                    continue
        to_eye = (eye - p.mean(axis=0)) if persp else -view_axis
        nf = n if np.dot(n, to_eye) >= 0 else -n
        lam = max(0.0, float(np.dot(nf, SUN)))
        sx, sy, depth = project(v)
        if sx.max() < 0 or sx.min() > width or sy.max() < 0 or sy.min() > height:
            continue
        if alpha < 0.99:
            transparent.append((float(np.mean(depth)), sx, sy, depth, color * (AMBIENT + DIFFUSE * lam), alpha))
        else:
            ras.draw(sx, sy, depth, color, lam, eid, nf)

    filled = np.isfinite(ras.z)
    ys, xs = np.nonzero(filled)
    d = ras.z[ys, xs]
    xn = (xs + 0.5) / width * 2 - 1
    yn = 1 - (ys + 0.5) / height * 2
    if persp:
        dist = -1.0 / d
        vv = np.stack([xn * dist / fx, yn * dist / fy, -dist], axis=1)
        dist2d = np.where(filled, -1.0 / np.where(filled, ras.z, -1.0), 1e6)
    else:
        dist = d
        vv = np.stack([xn * half_w, yn * half_h, -d], axis=1)
        dist2d = np.where(filled, ras.z, 1e6)
    world = vv @ rot + eye
    normals = ras.nor[ys, xs]
    lit = shadow.lit(world, normals)

    # Fast screen-space contact ambient occlusion.
    ao2d = np.ones((height, width), float)
    if persp:
        occ = np.zeros((height, width), float)
        r1 = max(2, int(width / 450))
        r2 = max(5, int(width / 180))
        samples = [(r1, 0), (-r1, 0), (0, r1), (0, -r1), (r2, r2), (-r2, r2), (r2, -r2), (-r2, -r2)]
        for dy, dx in samples:
            shifted = np.roll(dist2d, shift=(dy, dx), axis=(0, 1))
            diff = dist2d - shifted
            hit = (diff > 0.04) & (diff < 2.2)
            occ += hit * (1.0 - diff / 2.2)
        ao2d = 1.0 - 0.18 * (occ / len(samples))

    t = np.linspace(0, 1, height)[:, None, None]
    img = np.broadcast_to(SKY_TOP * (1 - t) + SKY_BOTTOM * t, (height, width, 3)).copy()
    hemi = 0.44 + 0.10 * normals[:, 2] + 0.04 * np.clip(-normals[:, 0] * 0.4 + normals[:, 1] * 0.4, -1.0, 1.0)
    shade = hemi * ao2d[ys, xs] + DIFFUSE * ras.lam[ys, xs] * lit
    col = ras.col[ys, xs] * shade[:, None]
    if persp:
        fog = (1 - np.exp(-dist / 650.0))[:, None] * 0.85
        col = col * (1 - fog) + SKY_BOTTOM * fog
    img[ys, xs] = col
    for _, sx, sy, depth, c, a in sorted(transparent, key=lambda item: item[0], reverse=True):
        ras.draw(sx, sy, depth, (np.clip(c, 0, 1), a), blend=img)

    ids = ras.ids
    edges = np.zeros((height, width), bool)
    edges[:, 1:] |= ids[:, 1:] != ids[:, :-1]
    edges[1:, :] |= ids[1:, :] != ids[:-1, :]
    edges &= filled
    img[edges] *= 0.6
    return np.clip(img, 0, 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--ssaa", type=float, default=1.5, help="supersampling factor")
    ap.add_argument("--only", default=None, help="render scenes whose name contains this text")
    args = ap.parse_args()
    scene = json.loads(SCENE.read_text(encoding="utf-8"))
    polys = flatten(scene)
    print(f"{len(polys)} polygons; rendering ...", flush=True)
    global_shadow = None
    OUT_DIR.mkdir(exist_ok=True)
    w = args.width
    h = w * 9 // 16
    W, H = int(w * args.ssaa), int(h * args.ssaa)
    for page in scene["pages"]:
        if args.only and args.only not in page["name"]:
            continue
        eye_m = np.array(page["eye"]) * IN2M
        tgt_m = np.array(page["target"]) * IN2M
        cam_dist = float(np.linalg.norm(eye_m - tgt_m))
        if page["perspective"] and cam_dist <= 85.0:
            margin = 30.0 if cam_dist <= 30.0 else 42.0
            x0 = min(eye_m[0], tgt_m[0]) - margin
            y0 = min(eye_m[1], tgt_m[1]) - margin
            x1 = max(eye_m[0], tgt_m[0]) + margin
            y1 = max(eye_m[1], tgt_m[1]) + margin
            shadow = SunShadow(polys, size=2200, extent=(x0, y0, x1, y1))
        else:
            if global_shadow is None:
                global_shadow = SunShadow(polys, size=3600, extent=(-25, -25, 285, 225))
            shadow = global_shadow
        img = render(polys, page, W, H, shadow)
        pil = Image.fromarray((img * 255).astype(np.uint8))
        if (W, H) != (w, h):
            pil = pil.resize((w, h), Image.LANCZOS)
        slug = re.sub(r"[^a-z0-9]+", "-", page["name"].lower()).strip("-")
        path = OUT_DIR / f"{slug}.png"
        pil.save(path, optimize=True)
        print("wrote", path.relative_to(ROOT), flush=True)


if __name__ == "__main__":
    main()
