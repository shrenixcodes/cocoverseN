"""Generate the documentation images from the real deliverables.

    python tools/doc_media.py [--only hotel,cottage,haat,apartments] [--no-3d]

- 3D hero views of each project, rendered with tools/preview.py from the model
  geometry (sketchup/out/scene.json for the hotel, out/model_extract.json for the
  other projects).
- Key sheets of every PDF drawing set, rasterised from the PDF itself.
- Animated GIFs: the hotel's 3D scenes and its drawing set.

Needs the packages in requirements.txt.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IN = 1 / 0.0254

PROJECTS = {
    "hotel": {
        "pdf": ROOT / "cad" / "cocoversen_drawing_set.pdf",
        "out": ROOT / "docs" / "images",
        "sheets": {"A-101": 3, "A-201": 12, "A-303": 24, "A-503": 28},
        "detail": (28, (0.14, 0.05, 0.50, 0.62)),
    },
    "cottage": {
        "pdf": ROOT / "projects/01-1bhk-cottage/cad/1bhk_cottage_drawing_set.pdf",
        "extract": ROOT / "projects/01-1bhk-cottage/out/model_extract.json",
        "out": ROOT / "projects/01-1bhk-cottage/docs/images",
        "sheets": {"A-101": 1, "A-201": 2, "A-301": 4},
        "camera": {"eye": (-5.5, -12.5, 3.6), "target": (4.6, 2.6, 2.4), "fov": 44},
    },
    "haat": {
        "pdf": ROOT / "projects/02-haat-workshop-complex/cad/haat_workshop_complex_drawing_set.pdf",
        "extract": ROOT / "projects/02-haat-workshop-complex/out/model_extract.json",
        "out": ROOT / "projects/02-haat-workshop-complex/docs/images",
        "sheets": {"A-003": 2, "A-006": 5, "A-009": 8},
        "camera": {"eye": (-12.0, -18.0, 19.0), "target": (19.0, 20.0, 0.0), "fov": 40},
    },
    "apartments": {
        "pdf": ROOT / "projects/03-artisan-apartments/cad/artisan_apartments_drawing_set.pdf",
        "extract": ROOT / "projects/03-artisan-apartments/out/model_extract.json",
        "out": ROOT / "projects/03-artisan-apartments/docs/images",
        "sheets": {"A-002": 1, "A-004": 3, "A-006": 5},
        "camera": {"eye": (-95.0, -110.0, 70.0), "target": (0.0, -5.0, 0.0), "fov": 44},
    },
}

PALETTE = {
    "glass": ((0.62, 0.76, 0.82), 0.4), "roof": ((0.66, 0.34, 0.22), 1.0), "wood": ((0.52, 0.36, 0.22), 1.0),
    "concrete": ((0.76, 0.75, 0.72), 1.0), "plaster": ((0.93, 0.90, 0.83), 1.0), "stone": ((0.72, 0.64, 0.52), 1.0),
    "paving": ((0.70, 0.69, 0.62), 1.0), "road": ((0.33, 0.33, 0.34), 1.0), "green": ((0.42, 0.56, 0.30), 1.0),
    "metal": ((0.35, 0.35, 0.37), 1.0), "soil": ((0.47, 0.37, 0.27), 1.0), "pv": ((0.17, 0.22, 0.33), 1.0),
}
KEYWORDS = [
    (("glass", "glaz"), "glass"), (("pv",), "pv"), (("soil", "bed_"), "soil"),
    (("leaf", "tree", "bush", "plant", "green", "lawn", "grass"), "green"),
    (("roof", "ridge", "canopy"), "roof"), (("road", "parking", "drive"), "road"),
    (("path", "paving", "plaza", "court"), "paving"),
    (("deck", "board", "timber", "beam", "purlin", "fascia", "pergola", "stair", "tread", "stringer", "door",
      "frame", "mullion", "table", "chair", "bench", "jali", "shelf"), "wood"),
    (("stone", "cladding", "plinth"), "stone"),
    (("slab", "step", "pier", "column", "post", "concrete", "curb"), "concrete"),
    (("drain", "gutter", "metal", "rail", "downpipe", "tank"), "metal"),
    (("wall", "spandrel", "parapet", "planter", "surround", "partition", "panel"), "plaster"),
]


def colour_for(obj, materials):
    mat = obj.get("mat") or obj.get("material") or "default"
    m = materials.get(mat)
    text = " ".join(str(obj.get(k, "")) for k in ("kind", "name", "comp", "wing", "def_name")).lower() + " " + mat.lower()
    if m and mat != "default" and "translucent" not in mat.lower() and "sumele" not in mat.lower():
        r, g, b, a = m["rgba"]
        return np.array([r, g, b]) / 255.0, (a / 255.0 if a < 250 else 1.0)
    for words, key in KEYWORDS:
        if any(w in text for w in words):
            col, alpha = PALETTE[key]
            if key == "roof" and "translucent" in mat.lower():
                return np.array([0.78, 0.74, 0.66]), 1.0
            return np.array(col), alpha
    return np.array(PALETTE["plaster"][0]), 1.0


def polygons_from_extract(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    materials = {m["name"]: m for m in data.get("materials", []) if "rgba" in m}
    polys = []
    eid = 0
    xs, ys = [], []
    for obj in data["objects"]:
        if obj.get("kind") == "jali_stray":
            continue
        colour, alpha = colour_for(obj, materials)
        for f in obj["faces"]:
            p = np.array(f["pts"], float)
            if len(p) < 3:
                continue
            n = np.zeros(3)
            for i in range(len(p)):
                n += np.cross(p[i], p[(i + 1) % len(p)])
            nn = np.linalg.norm(n)
            if nn < 1e-9:
                continue
            eid += 1
            polys.append((p, colour, alpha, frozenset(), eid, n / nn))
            xs += list(p[:, 0])
            ys += list(p[:, 1])
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    pad = max(x1 - x0, y1 - y0) * 0.6
    g = np.array([[x0 - pad, y0 - pad, -0.02], [x1 + pad, y0 - pad, -0.02], [x1 + pad, y1 + pad, -0.02],
                  [x0 - pad, y1 + pad, -0.02]])
    polys.append((g, np.array([0.80, 0.76, 0.66]), 1.0, frozenset(), 0, np.array([0.0, 0.0, 1.0])))
    return polys, (x0 - 10, y0 - 10, x1 + 10, y1 + 10)


def hero(name, cfg, width=1600, ssaa=1.5):
    polys, extent = polygons_from_extract(cfg["extract"])
    shadow = preview.SunShadow(polys, size=3000, extent=extent)
    cam = cfg["camera"]
    page = {"eye": [v * IN for v in cam["eye"]], "target": [v * IN for v in cam["target"]], "up": [0, 0, 1],
            "perspective": True, "fov": cam["fov"], "height": 0, "hidden": []}
    w, h = int(width * ssaa), int(width * 9 / 16 * ssaa)
    img = preview.render(polys, page, w, h, shadow)
    pil = Image.fromarray((img * 255).astype(np.uint8)).resize((width, width * 9 // 16), Image.LANCZOS)
    out = cfg["out"] / f"{name}-3d.jpg"
    pil.save(out, quality=88, optimize=True)
    print("wrote", out.relative_to(ROOT))


def sheet_png(doc, index, width=1800, crop=None):
    page = doc[index]
    zoom = width / page.rect.width
    clip = None
    if crop:
        r = page.rect
        clip = pymupdf.Rect(r.x0 + r.width * crop[0], r.y0 + r.height * crop[1],
                            r.x0 + r.width * crop[2], r.y0 + r.height * crop[3])
        zoom = width / clip.width
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip, colorspace=pymupdf.csGRAY)
    return Image.frombytes("L", (pix.width, pix.height), pix.samples)


def save_line_art(img, path):
    img.quantize(colors=16).save(path, optimize=True)
    print("wrote", path.relative_to(ROOT))


def sheets(name, cfg):
    doc = pymupdf.open(cfg["pdf"])
    for number, index in cfg["sheets"].items():
        save_line_art(sheet_png(doc, index), cfg["out"] / f"{name}-sheet-{number.lower()}.png")
    if "detail" in cfg:
        index, crop = cfg["detail"]
        save_line_art(sheet_png(doc, index, width=1600, crop=crop), cfg["out"] / f"{name}-detail.png")
    return doc


def gif(frames, path, duration):
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=duration, loop=0, optimize=True)
    print("wrote", path.relative_to(ROOT), f"{path.stat().st_size / 1e6:.1f} MB")


def hotel_gifs(cfg, doc):
    renders = sorted((ROOT / "renders").glob("*.png"))
    frames = [Image.open(p).convert("RGB").resize((800, 450), Image.LANCZOS)
              .quantize(colors=128, method=Image.Quantize.MEDIANCUT) for p in renders]
    gif(frames, cfg["out"] / "hotel-tour.gif", 1600)
    frames = []
    for i in range(doc.page_count):
        img = sheet_png(doc, i, width=900).convert("P", palette=Image.Palette.ADAPTIVE, colors=8)
        frames.append(img)
    gif(frames, cfg["out"] / "hotel-drawing-set.gif", 900)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", default=",".join(PROJECTS))
    ap.add_argument("--no-3d", action="store_true")
    args = ap.parse_args()
    for name in args.only.split(","):
        cfg = PROJECTS[name]
        cfg["out"].mkdir(parents=True, exist_ok=True)
        doc = sheets(name, cfg)
        if name == "hotel":
            hero_src = ROOT / "renders" / "16-aerial-from-the-south-west.png"
            Image.open(hero_src).convert("RGB").save(cfg["out"] / "hotel-3d.jpg", quality=88, optimize=True)
            print("wrote", (cfg["out"] / "hotel-3d.jpg").relative_to(ROOT))
            hotel_gifs(cfg, doc)
        elif not args.no_3d:
            hero(name, cfg)


if __name__ == "__main__":
    main()
