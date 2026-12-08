"""Generate the 2D presentation drawings as SVG from design/layout.json.

    python tools/drawings.py

Writes to drawings/: master plan, ground and first floor plans, typical guest
court plan, roof plan, zoning and circulation diagrams, two sections and the
south elevation.
"""

from __future__ import annotations

import json
import math
from html import escape
from pathlib import Path

from geometry import area, rects_from_polyline

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "drawings"
LAYOUT = json.loads((ROOT / "design" / "layout.json").read_text(encoding="utf-8"))
ENCLOSED = {"enclosed", "circulation", "addition"}

INK = "#3b3127"
PAPER = "#fbf8f1"
COL = {
    "ground": "#efe7d6", "road": "#8a8580", "paving": "#e2dccd", "deck": "#c8a27a", "lawn": "#c9d9a6",
    "court": "#b5cf8f", "water": "#8cc3d6", "pool": "#6ec1dc", "roof": "#c46a46", "flat": "#d9d2c4",
    "wall": "#2f2720", "room": "#fffdf8", "open": "#efe6d2", "tree": "#7d9a5c", "fire": "#d9dcc4",
    "service": "#cfcac0",
}
ZONE_COL = {"public": "#e3a857", "semi-public": "#d9c27a", "private": "#8fb58a", "service": "#b39ddb",
            "arrival": "#9ec3d9"}


class Sheet:
    """An SVG sheet showing a plan window (x0, y0, x1, y1) in metres at a given scale."""

    def __init__(self, title, window, scale=4.0, margin=40, subtitle=""):
        self.title = title
        self.subtitle = subtitle
        self.x0, self.y0, self.x1, self.y1 = window
        self.s = scale
        self.margin = margin
        self.w = (self.x1 - self.x0) * scale + 2 * margin
        self.h = (self.y1 - self.y0) * scale + 2 * margin + 70
        self.items = []
        self.overlays = []

    def X(self, x):
        return self.margin + (x - self.x0) * self.s

    def Y(self, y):
        return self.margin + 50 + (self.y1 - y) * self.s

    def rect(self, r, fill="none", stroke="none", sw=0.6, extra=""):
        x0, y0, x1, y1 = r
        self.items.append(
            f'<rect x="{self.X(x0):.1f}" y="{self.Y(y1):.1f}" width="{(x1 - x0) * self.s:.1f}" '
            f'height="{(y1 - y0) * self.s:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def line(self, a, b, stroke=INK, sw=0.8, extra=""):
        self.items.append(f'<line x1="{self.X(a[0]):.1f}" y1="{self.Y(a[1]):.1f}" x2="{self.X(b[0]):.1f}" '
                          f'y2="{self.Y(b[1]):.1f}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def polyline(self, pts, stroke=INK, sw=1.0, fill="none", extra=""):
        p = " ".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in pts)
        self.items.append(f'<polyline points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
                          f'stroke-linejoin="round" stroke-linecap="round" {extra}/>')

    def polygon(self, pts, fill, stroke="none", sw=0.6, extra=""):
        p = " ".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in pts)
        self.items.append(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def circle(self, c, r, fill, stroke="none", sw=0.6, extra=""):
        self.items.append(f'<circle cx="{self.X(c[0]):.1f}" cy="{self.Y(c[1]):.1f}" r="{r * self.s:.1f}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def text(self, p, s, size=9, anchor="middle", weight="normal", fill=INK, rotate=0):
        rot = f' transform="rotate({rotate} {self.X(p[0]):.1f} {self.Y(p[1]):.1f})"' if rotate else ""
        self.items.append(f'<text x="{self.X(p[0]):.1f}" y="{self.Y(p[1]):.1f}" font-size="{size}" '
                          f'text-anchor="{anchor}" font-weight="{weight}" fill="{fill}"{rot}>{escape(s)}</text>')

    def raw(self, s):
        self.items.append(s)

    def north_and_scale(self):
        nx, ny = self.w - self.margin - 20, self.margin + 80
        self.overlays.append(
            f'<g transform="translate({nx},{ny})"><polygon points="0,-22 8,8 0,2 -8,8" fill="{INK}"/>'
            f'<text y="24" font-size="11" text-anchor="middle" fill="{INK}">N</text></g>')
        bar = 10 ** math.floor(math.log10(max(1.0, (self.x1 - self.x0) / 4)))
        n = 5 if bar * 5 * self.s < self.w / 3 else 2
        bx, by = self.margin, self.h - 22
        for i in range(n):
            fill = INK if i % 2 == 0 else PAPER
            self.overlays.append(
                f'<rect x="{bx + i * bar * self.s:.1f}" y="{by}" width="{bar * self.s:.1f}" height="6" '
                f'fill="{fill}" stroke="{INK}" stroke-width="0.6"/>')
        self.overlays.append(f'<text x="{bx}" y="{by - 4}" font-size="9" fill="{INK}">0</text>')
        self.overlays.append(
            f'<text x="{bx + n * bar * self.s:.1f}" y="{by - 4}" font-size="9" text-anchor="middle" '
            f'fill="{INK}">{n * bar:g} m</text>')

    def save(self, name, legend=None):
        fx, fy = self.margin, self.margin + 50
        fw, fh = self.w - 2 * self.margin, (self.y1 - self.y0) * self.s
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w:.0f}" height="{self.h:.0f}" '
                f'viewBox="0 0 {self.w:.0f} {self.h:.0f}" font-family="Helvetica, Arial, sans-serif">'
                f'<defs><clipPath id="sheet-clip"><rect x="{fx:.1f}" y="{fy:.1f}" width="{fw:.1f}" '
                f'height="{fh:.1f}"/></clipPath></defs>'
                f'<rect width="100%" height="100%" fill="{PAPER}"/>'
                f'<text x="{self.margin}" y="{self.margin + 6}" font-size="20" font-weight="bold" fill="{INK}">'
                f'{escape(self.title)}</text>'
                f'<text x="{self.margin}" y="{self.margin + 26}" font-size="11" fill="{INK}">'
                f'{escape(self.subtitle)}</text>')
        body = f'<g clip-path="url(#sheet-clip)">' + "\n".join(self.items) + "</g>"
        frame = f'<rect x="{fx:.1f}" y="{fy:.1f}" width="{fw:.1f}" height="{fh:.1f}" fill="none" stroke="{INK}" stroke-width="0.8"/>'
        overlays = "\n".join(self.overlays)
        leg = ""
        if legend:
            lx, ly = self.w - self.margin - 210, self.h - 30 - 18 * len(legend)
            leg = f'<rect x="{lx - 10}" y="{ly - 20}" width="220" height="{18 * len(legend) + 26}" fill="{PAPER}" ' \
                  f'stroke="{INK}" stroke-width="0.6"/>'
            for i, (label, style) in enumerate(legend):
                y = ly + i * 18
                leg += f'<line x1="{lx}" y1="{y}" x2="{lx + 26}" y2="{y}" {style}/>' \
                       f'<text x="{lx + 34}" y="{y + 4}" font-size="10" fill="{INK}">{escape(label)}</text>'
        OUT.mkdir(exist_ok=True)
        (OUT / name).write_text(head + body + frame + overlays + leg + "</svg>", encoding="utf-8")
        print("wrote", (OUT / name).relative_to(ROOT))


# ---------------------------------------------------------------------------------

def site_base(sh, detail=True):
    L = LAYOUT["landscape"]
    site = LAYOUT["site"]
    sh.rect((0, 0, site["width"], site["depth"]), fill=COL["ground"], stroke=INK, sw=1.2)
    for fl in L["fire_lanes"]:
        for r in rects_from_polyline(fl["points"], fl["w"]):
            sh.rect(r, fill=COL["fire"])
    for r in L["roads"]:
        sh.rect(r["rect"], fill=COL["service"] if r.get("service") else COL["road"])
    for b in L["parking_bays"]:
        sh.rect(b["rect"], fill="#b9b4a8", stroke="#ffffff", sw=0.4)
    for p in L["paving"]:
        fill = COL["deck"] if p["material"] == "teak_deck" else COL["service"] if p["material"] == "concrete" \
            else COL["paving"]
        sh.rect(p["rect"], fill=fill)
    for lw in L["lawns"]:
        sh.rect(lw["rect"], fill=COL["court"] if lw["kind"] == "court" else COL["lawn"])
    for path in L["paths"]:
        for r in rects_from_polyline(path["points"], path["w"]):
            sh.rect(r, fill="#e8d3a8")
    for path in L["service_paths"]:
        for r in rects_from_polyline(path["points"], path["w"]):
            sh.rect(r, fill=COL["service"])
    for t in L["terraces"]:
        sh.rect(t["rect"], fill=COL["deck"], stroke=INK, sw=0.8)
    for d in L["decks"]:
        sh.rect(d["rect"], fill=COL["deck"], stroke=INK, sw=0.5)
    for st in L["steps"]:
        x0, y0, x1, y1 = st["rect"]
        sh.rect(st["rect"], fill=COL["paving"], stroke=INK, sw=0.4)
        for i in range(1, 8):
            if st["dir"] in ("N", "S"):
                y = y0 + (y1 - y0) * i / 8
                sh.line((x0, y), (x1, y), INK, 0.3)
            else:
                x = x0 + (x1 - x0) * i / 8
                sh.line((x, y0), (x, y1), INK, 0.3)
    for w in L["water"]:
        sh.rect(w["rect"], fill=COL["pool"] if w["kind"] in ("pool", "infinity_trough") else COL["water"],
                stroke="#5a8fa3", sw=0.5)
    for f in L["fountains"]:
        sh.circle((f["x"], f["y"]), f["r"], COL["water"], stroke="#5a8fa3")
    for g in L["gazebos"]:
        x0, y0, x1, y1 = g["rect"]
        gr = (x0 - 0.8, y0 - 0.8, x1 + 0.8, y1 + 0.8)
        sh.rect(gr, fill=COL["roof"], stroke=INK, sw=0.6)
        hip_lines(sh, gr, "#7a3a22", 0.5)
    for r in L["reserves"]:
        sh.rect(r["rect"], stroke=INK, sw=0.8, extra='stroke-dasharray="6 4"')
        x0, y0, x1, y1 = r["rect"]
        if not detail:
            continue
        sh.text(((x0 + x1) / 2, (y0 + y1) / 2), "SPA & WELLNESS RESERVE", 9, weight="bold")
        sh.text(((x0 + x1) / 2, (y0 + y1) / 2 - 4), "(not in programme)", 8)
    for w in L["walls"]:
        sh.polyline(w["points"], stroke=INK, sw=max(0.8, w["t"] * sh.s))
    if detail:
        for t in L["trees"]:
            r = {"palm": 2.2, "orchard": 1.8, "amaltas": 2.4, "khejri": 3.0, "shrub": 0.7}.get(t["type"], 3.4)
            sh.circle((t["x"], t["y"]), r, "#7d9a5c", stroke="#56703c", sw=0.5, extra='fill-opacity="0.55"')


def hip_lines(sh, r, stroke=INK, sw=0.6):
    x0, y0, x1, y1 = r
    w, d = x1 - x0, y1 - y0
    if w >= d:
        a, b = (x0 + d / 2, (y0 + y1) / 2), (x1 - d / 2, (y0 + y1) / 2)
    else:
        a, b = ((x0 + x1) / 2, y0 + w / 2), ((x0 + x1) / 2, y1 - w / 2)
    sh.line(a, b, stroke, sw)
    sh.line((x0, y0), a, stroke, sw)
    sh.line((x0, y1), a, stroke, sw)
    sh.line((x1, y0), b, stroke, sw)
    sh.line((x1, y1), b, stroke, sw)


def roofs(sh, labels=True):
    for b in LAYOUT["buildings"]:
        for r in b["roofs"]:
            if r["type"] == "hip":
                sh.rect(r["rect"], fill=COL["roof"], stroke=INK, sw=0.8)
                hip_lines(sh, r["rect"], "#7a3a22", 0.6)
            elif r["type"] == "tiered":
                x0, y0, x1, y1 = r["rect"]
                d = r["inset"]
                sh.rect(r["rect"], fill=COL["roof"], stroke=INK, sw=0.8)
                for a, bb in (((x0, y0), (x0 + d, y0 + d)), ((x1, y0), (x1 - d, y0 + d)),
                              ((x1, y1), (x1 - d, y1 - d)), ((x0, y1), (x0 + d, y1 - d))):
                    sh.line(a, bb, "#7a3a22", 0.6)
                sh.rect(upper_rect(r), fill="#b85c3a", stroke=INK, sw=0.8)
                hip_lines(sh, upper_rect(r), "#7a3a22", 0.6)
            else:
                sh.rect(r["rect"], fill=COL["flat"], stroke=INK, sw=0.6)
        if labels:
            xs = [v for p in b["plinths"] for v in (p[0], p[2])] or [r["rect"][0] for r in b["roofs"]]
            ys = [v for p in b["plinths"] for v in (p[1], p[3])] or [r["rect"][1] for r in b["roofs"]]
            if b["id"] in ("porte",):
                continue
            has_pitched = any(r["type"] in ("hip", "tiered") for r in b["roofs"])
            sh.text(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2), b["name"].upper(), 8, weight="bold",
                    fill="#ffffff" if has_pitched else INK)


def master_plan():
    sh = Sheet("Master plan", (-5, -5, 265, 205), 4.2,
               subtitle="cocoverseN hill heritage resort · 80 keys · assumed 260 × 200 m site, road to the south")
    site_base(sh)
    roofs(sh)
    for c in LAYOUT["landscape"]["chhatris"]:
        sh.rect((c["x"] - c["size"] / 2, c["y"] - c["size"] / 2, c["x"] + c["size"] / 2, c["y"] + c["size"] / 2),
                fill="#d9b57e", stroke=INK, sw=0.5)
    labels = [((130, -3), "MAIN GATE"), ((26, -3), "SERVICE GATE"), ((200, 8), "GUEST PARKING (80)"),
              ((130, 150), "POOL TERRACE"), ((130, 112), "WATER COURT"), ((90, 50), "EVENT LAWN"),
              ((31, 164), "RECHARGE POND"), ((40, 36), "SERVICE YARD"), ((130, 46), "ARRIVAL COURT")]
    for p, s in labels:
        sh.text(p, s, 8, weight="bold")
    sh.north_and_scale()
    sh.save("01-master-plan.svg")


def plan(name, title, window, level, scale, buildings=None, subtitle=""):
    sh = Sheet(title, window, scale, subtitle=subtitle)
    site_base(sh, detail=level == "L0")
    rooms = [r for r in LAYOUT["rooms"] if r["level"] == level and (buildings is None or r["building"] in buildings)]
    blds = [b for b in LAYOUT["buildings"] if buildings is None or b["id"] in buildings]
    if level == "L0":
        for b in blds:
            for p in b["plinths"]:
                sh.rect(p, fill="#e6dcc6", stroke=INK, sw=0.4)
    else:
        for b in blds:
            if level in b["levels"]:
                for s in b["slabs"]:
                    sh.rect(s["rect"], fill="#e6dcc6", stroke=INK, sw=0.4)
                for r in b["roofs"]:
                    if r["type"] == "flat" and r["z"] < b["levels"][level]["z"] + 0.5:
                        sh.rect(r["rect"], fill=COL["flat"], stroke=INK, sw=0.4)
            else:
                for r in b["roofs"]:
                    sh.rect(r["rect"], fill=COL["roof"] if r["type"] in ("hip", "tiered") else COL["flat"], stroke=INK,
                            sw=0.5, extra='fill-opacity="0.45"')
    for r in rooms:
        fill = COL["room"] if r["kind"] in ENCLOSED else COL["open"]
        sh.rect(r["rect"], fill=fill)
    for b in blds:
        cat = LAYOUT["catalogue"]
        for f in b["furniture"]:
            if f["level"] != level:
                continue
            for it in f["items"]:
                w, d, _ = cat[it["name"]]
                a = math.radians(it["rot"])
                ca, sa = math.cos(a), math.sin(a)
                pts = [(it["x"] + u * ca - v * sa, it["y"] + u * sa + v * ca)
                       for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
                sh.polygon(pts, "none", stroke="#8c7b66", sw=0.4)
        for s in b["stairs"]:
            if level == "L0" or s["z1"] >= b["levels"].get(level, {"z": 99})["z"] - 0.01:
                x0, y0, x1, y1 = s["rect"]
                sh.rect(s["rect"], fill="#f3ecdf", stroke=INK, sw=0.5)
                n = 11
                down = s.get("dir", "N") == "S"
                t0, t1 = (y0 + 1.4, y1) if down else (y0, y1 - 1.4)
                for i in range(1, n):
                    y = t0 + (t1 - t0) * i / n
                    sh.line((x0, y), (x1, y), "#8c7b66", 0.4)
                sh.line(((x0 + x1) / 2, t0), ((x0 + x1) / 2, t1), INK, 0.5)
        for l in b["lifts"]:
            sh.rect(l["rect"], fill="#cfd3d6", stroke=INK, sw=0.5)
            x0, y0, x1, y1 = l["rect"]
            sh.line((x0, y0), (x1, y1), INK, 0.4)
            sh.line((x0, y1), (x1, y0), INK, 0.4)
        if level == "L0":
            for c in b["columns"]:
                s = c["size"] / 2
                sh.rect((c["x"] - s, c["y"] - s, c["x"] + s, c["y"] + s), fill=INK)
        for rl in b["railings"]:
            if level in b["levels"] and abs(rl["z"] - b["levels"][level]["z"]) < 0.01:
                a = (rl["a"], rl["c"]) if rl["axis"] == "x" else (rl["c"], rl["a"])
                bb = (rl["b"], rl["c"]) if rl["axis"] == "x" else (rl["c"], rl["b"])
                sh.line(a, bb, "#5a8fa3", 1.2)
        for w in b["walls"]:
            if w["level"] != level:
                continue
            t = w["t"]
            cursor = w["a"] - (t / 2 if w["kind"] == "ext" else 0)
            end = w["b"] + (t / 2 if w["kind"] == "ext" else 0)
            spans = []
            for o in w["openings"]:
                o0, o1 = o["at"] - o["width"] / 2, o["at"] + o["width"] / 2
                if o["sill"] > 0.05 and o["kind"] != "pass":
                    spans.append((o0, o1, "window"))
                else:
                    spans.append((o0, o1, "gap"))
            pieces = []
            for o0, o1, kind in spans:
                pieces.append((cursor, o0, "solid"))
                pieces.append((o0, o1, kind))
                cursor = o1
            pieces.append((cursor, end, "solid"))
            for a, bb, kind in pieces:
                if bb - a < 0.01:
                    continue
                if w["axis"] == "x":
                    r = (a, w["c"] - t / 2, bb, w["c"] + t / 2)
                else:
                    r = (w["c"] - t / 2, a, w["c"] + t / 2, bb)
                if kind == "solid":
                    sh.rect(r, fill=COL["wall"])
                elif kind == "window":
                    sh.rect(r, fill="#ffffff", stroke=INK, sw=0.4)
    for r in rooms:
        x0, y0, x1, y1 = r["rect"]
        a = area(r["rect"])
        if r["building"].startswith("guest.") and r["name"] in ("Guest bath", "Guest entry"):
            continue
        if a * sh.s ** 2 < 900:
            continue
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        label = r["name"].replace(" (addition)", "*")
        size = 8 if sh.s < 6 else 9
        room_px = (x1 - x0) * sh.s
        while size > 5.5 and len(label) * size * 0.56 > room_px - 4:
            size -= 0.5
        if len(label) * size * 0.56 > room_px - 4:
            continue
        sh.text((cx, cy + 0.6), label, size, weight="bold")
        if r["fit"] == "guest_bed":
            sh.text((cx, cy - 2.2 * 6 / sh.s), "45 m² gross", size - 1)
        elif r["kind"] in ENCLOSED or r["kind"] == "terrace":
            sh.text((cx, cy - 2.2 * 6 / sh.s), f"{a:.0f} m²", size - 1)
    sh.north_and_scale()
    sh.save(name)


def roof_plan():
    sh = Sheet("Roof plan", (-5, -5, 265, 205), 4.2,
               subtitle="Two-tier clay-tile roofs with clerestories on the lobby and event hall; 25–32° hips elsewhere; flat roofs over BOH and cores")
    site_base(sh)
    roofs(sh, labels=False)
    for b in LAYOUT["buildings"]:
        for p in b["parapets"]:
            if "rect" in p:
                sh.rect(p["rect"], stroke=INK, sw=1.4)
            else:
                sh.polyline(p["points"], stroke=INK, sw=1.4)
        for r in b["roofs"]:
            if r["type"] in ("hip", "tiered"):
                x0, y0, x1, y1 = r["rect"]
                ridge = ridge_height(r)
                sh.text(((x0 + x1) / 2, (y0 + y1) / 2 - 1.5), f"ridge +{ridge:.1f}", 7, fill="#ffffff")
    for c in LAYOUT["landscape"]["chhatris"]:
        sh.circle((c["x"], c["y"]), c["size"] * 0.4, "#d9b57e", stroke=INK)
    sh.north_and_scale()
    sh.save("05-roof-plan.svg")


def zoning():
    sh = Sheet("Site zoning diagram", (-5, -5, 265, 205), 4.2,
               subtitle="Public heart on the north–south axis, private courts on the flanks, service screened to the west")
    site_base(sh, detail=False)
    zones = [
        ("ARRIVAL", "arrival", (100, 0, 160, 72)),
        ("GUEST PARKING", "arrival", (170, 10, 232, 54)),
        ("PUBLIC HEART", "public", (109, 72, 163, 174)),
        ("EVENTS", "semi-public", (70, 44, 104, 90)),
        ("F&B + ROOFTOP", "public", (72, 92, 109, 131)),
        ("SERVICE / BOH", "service", (12, 28, 70, 112)),
        ("PRIVATE · COURT C1", "private", (10, 112, 49, 164)),
        ("PRIVATE · COURT C2", "private", (54, 136, 93, 188)),
        ("PRIVATE · COURT C3", "private", (167, 136, 206, 188)),
        ("PRIVATE · COURT C4", "private", (211, 112, 250, 164)),
        ("WELLNESS RESERVE", "semi-public", (178, 70, 237, 110)),
    ]
    for label, z, r in zones:
        sh.rect(r, fill=ZONE_COL[z], stroke=INK, sw=0.8, extra='fill-opacity="0.55" rx="6"')
        x0, y0, x1, y1 = r
        sh.text(((x0 + x1) / 2, (y0 + y1) / 2), label, 10, weight="bold")
    sh.line((130, 0), (130, 172), "#7a3a22", 2.0, 'stroke-dasharray="10 6"')
    sh.text((133, 176), "ARRIVAL → WATER → POOL → HILLS AXIS", 9, anchor="start", weight="bold", fill="#7a3a22")
    sh.north_and_scale()
    legend = [(k.title(), f'stroke="{v}" stroke-width="10" stroke-opacity="0.8"') for k, v in ZONE_COL.items()]
    sh.save("06-zoning-diagram.svg", legend)


def circulation():
    sh = Sheet("Circulation diagram", (-5, -5, 265, 205), 4.2,
               subtitle="Guest, service and vehicle routes are kept apart")
    site_base(sh, detail=False)
    roofs(sh, labels=False)
    L = LAYOUT["landscape"]
    veh = [[(130, 0), (130, 54)], [(130, 22), (228, 22), (228, 41), (175, 41)], [(110, 46), (150, 46), (150, 62),
           (110, 62), (110, 46)], [(26, 0), (26, 37), (55, 37), (55, 50)]]
    for pts in veh:
        sh.polyline(pts, "#2f6ea5", 3.0, extra='stroke-opacity="0.85"')
    for fl in L["fire_lanes"]:
        sh.polyline(fl["points"], "#7d7d7d", 2.0, extra='stroke-dasharray="8 5"')
    guest = [[(130, 66), (130, 92), (130, 132), (130, 145)]] + [p["points"] for p in L["paths"]]
    guest += [[(108, 100), (112, 100)], [(130, 132), (108, 132)], [(130, 132), (162, 132)], [(108, 132), (108, 162)],
              [(162, 132), (162, 162)]]
    for pts in guest:
        sh.polyline(pts, "#d38b1c", 3.0)
    service = [p["points"] for p in L["service_paths"]]
    service += [[(65, 50), (65, 93)], [(72, 84.5), (78, 84.5)], [(72, 92), (88, 92), (88, 96)]]
    for pts in service:
        sh.polyline(pts, "#b03a2e", 2.4, extra='stroke-dasharray="6 3"')
    sh.north_and_scale()
    sh.save("07-circulation-diagram.svg", [
        ("Guest routes", 'stroke="#d38b1c" stroke-width="3"'),
        ("Service routes (staff, housekeeping, F&B)", 'stroke="#b03a2e" stroke-width="2.4" stroke-dasharray="6 3"'),
        ("Vehicles (guests, service)", 'stroke="#2f6ea5" stroke-width="3"'),
        ("Fire tender loop", 'stroke="#7d7d7d" stroke-width="2" stroke-dasharray="8 5"'),
    ])


# ---------------------------------------------------------------------------------
# Sections and elevation

def upper_rect(r):
    x0, y0, x1, y1 = r["rect"]
    d, u = r["inset"], r["upper_overhang"]
    return (x0 + d - u, y0 + d - u, x1 - d + u, y1 - d + u)


def roof_height(r, x, y):
    """Height of a hip or two-tier roof surface at plan point (x, y)."""
    x0, y0, x1, y1 = r["rect"]
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return None
    m = min(x - x0, x1 - x, y - y0, y1 - y)
    t = math.tan(math.radians(r["pitch"]))
    fascia = 0.25
    if r["type"] != "tiered":
        return r["z"] + fascia + m * t
    h = r["z"] + fascia + min(m, r["inset"]) * t
    ux0, uy0, ux1, uy1 = upper_rect(r)
    if ux0 <= x <= ux1 and uy0 <= y <= uy1:
        zc = r["z"] + fascia + r["inset"] * t + r["clerestory"]
        m2 = min(x - ux0, ux1 - x, y - uy0, uy1 - y)
        h = max(h, zc + fascia + m2 * math.tan(math.radians(r["upper_pitch"])))
    return h


def ridge_height(r):
    x0, y0, x1, y1 = r["rect"] if r["type"] != "tiered" else upper_rect(r)
    return roof_height(r, (x0 + x1) / 2, (y0 + y1) / 2)


def section(name, title, axis, c, span, zmax=16, levels=(0.6, 4.2, 7.8), labels=()):
    """axis 'y': cut along the line x = c, looking west (horizontal = y)."""
    a0, a1 = span
    sc = 9.0
    sh = Sheet(title, (a0, -4, a1, zmax), sc,
               subtitle=f"Cut along {'x' if axis == 'y' else 'y'} = {c:g} m · ground at ±0.00, plinths +0.60")
    to_plan = (lambda u: (c, u)) if axis == "y" else (lambda u: (u, c))
    sh.rect((a0, -4, a1, 0), fill="#d8ccb2")
    sh.line((a0, 0), (a1, 0), INK, 1.4)
    for z in levels:
        sh.line((a0, z), (a1, z), "#b9ab94", 0.4, 'stroke-dasharray="4 4"')

    def span_of(r):
        return (r[1], r[3]) if axis == "y" else (r[0], r[2])

    def hits(r):
        x0, y0, x1, y1 = r
        return (x0 <= c <= x1) if axis == "y" else (y0 <= c <= y1)

    for w in LAYOUT["landscape"]["water"]:
        if hits(w["rect"]):
            s0, s1 = span_of(w["rect"])
            z = w.get("z", 0.0)
            sh.rect((s0, z - w["depth"], s1, z + 0.1), fill=COL["water"], stroke=INK, sw=0.6)
    for t in LAYOUT["landscape"]["terraces"]:
        if hits(t["rect"]):
            s0, s1 = span_of(t["rect"])
            sh.rect((s0, 0, s1, t["h"]), fill="#c8a27a", stroke=INK, sw=0.8)
    for st in LAYOUT["landscape"]["steps"]:
        if hits(st["rect"]):
            s0, s1 = span_of(st["rect"])
            n = 8
            z0, z1 = st.get("z0", 0.0), st["z1"]
            rising_right = st["dir"] in ("N", "E")
            pts = [(s0, z0) if rising_right else (s1, z0)]
            for i in range(n):
                u_a = s0 + (s1 - s0) * i / n if rising_right else s1 - (s1 - s0) * i / n
                u_b = s0 + (s1 - s0) * (i + 1) / n if rising_right else s1 - (s1 - s0) * (i + 1) / n
                zt = z0 + (z1 - z0) * (i + 1) / n
                pts += [(u_a, zt), (u_b, zt)]
            pts.append((s1, z0) if rising_right else (s0, z0))
            sh.polygon(pts, "#d6c3a0", stroke=INK, sw=0.6)
    for lw in LAYOUT["landscape"]["walls"]:
        pts = lw["points"]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if axis == "y" and abs(ya - yb) < 1e-4 and min(xa, xb) <= c <= max(xa, xb):
                sh.rect((ya - lw["t"] / 2, 0, ya + lw["t"] / 2, lw["h"]), fill="#c9b48e", stroke=INK, sw=0.5)
            elif axis == "x" and abs(xa - xb) < 1e-4 and min(ya, yb) <= c <= max(ya, yb):
                sh.rect((xa - lw["t"] / 2, 0, xa + lw["t"] / 2, lw["h"]), fill="#c9b48e", stroke=INK, sw=0.5)
    for t in LAYOUT["landscape"]["trees"]:
        x, y = t["x"], t["y"]
        dist = abs((x if axis == "y" else y) - c)
        u = y if axis == "y" else x
        if dist < 6 and a0 <= u <= a1:
            tz = t.get("z", 0.0)
            h = {"palm": 9.5, "orchard": 3.5, "shrub": 1.2}.get(t["type"], 7.0)
            if t["type"] != "shrub":
                sh.line((u, tz), (u, tz + h - 2.5), "#6b5844", 1.2)
            sh.circle((u, tz + h - (1.5 if t["type"] != "shrub" else 0.7)),
                      2.6 if t["type"] not in ("palm", "shrub") else (1.6 if t["type"] == "palm" else 0.7),
                      "#9db57c", stroke="#56703c", extra='fill-opacity="0.6"')
    for b in LAYOUT["buildings"]:
        for p in b["plinths"]:
            if hits(p):
                s0, s1 = span_of(p)
                sh.rect((s0, 0, s1, b.get("plinth_h", 0.6)), fill="#b9a27c", stroke=INK, sw=0.8)
        for s in b["slabs"]:
            if hits(s["rect"]):
                s0, s1 = span_of(s["rect"])
                sh.rect((s0, s["z"] - s["t"], s1, s["z"]), fill=INK)
        for rl in b["railings"]:
            if rl["axis"] == ("x" if axis == "y" else "y") and rl["a"] <= c <= rl["b"]:
                u = rl["c"]
                sh.rect((u - 0.03, rl["z"], u + 0.03, rl["z"] + rl["h"]), fill="#5a8fa3", stroke=INK, sw=0.4)
        for w in b["walls"]:
            if w["axis"] != ("x" if axis == "y" else "y"):
                continue
            if not (w["a"] <= c <= w["b"]):
                continue
            z0, z1 = w["z"], w["z"] + w["h"]
            cut_open = [o for o in w["openings"] if o["at"] - o["width"] / 2 <= c <= o["at"] + o["width"] / 2]
            t = w["t"]
            u = w["c"]
            if cut_open:
                o = cut_open[0]
                if o["sill"] > 0:
                    sh.rect((u - t / 2, z0, u + t / 2, z0 + o["sill"]), fill=INK)
                sh.rect((u - t / 2, z0 + o["head"], u + t / 2, z1), fill=INK)
                sh.rect((u - 0.03, z0 + o["sill"], u + 0.03, z0 + o["head"]), fill="#5a8fa3")
            else:
                sh.rect((u - t / 2, z0, u + t / 2, z1), fill=INK)
        for r in b["roofs"]:
            if not hits(r["rect"]):
                continue
            s0, s1 = span_of(r["rect"])
            if r["type"] == "hip":
                us = [s0 + (s1 - s0) * i / 80 for i in range(81)]
                pts = [(u, roof_height(r, *to_plan(u)) or r["z"]) for u in us]
                sh.polygon([(s0, r["z"])] + pts + [(s1, r["z"])], COL["roof"], stroke=INK, sw=0.8)
            elif r["type"] == "tiered":
                d = r["inset"]
                t1 = math.tan(math.radians(r["pitch"]))
                zi = r["z"] + 0.25 + d * t1
                zc = zi + r["clerestory"]
                # Lower skirt left and right
                sh.polygon([(s0, r["z"]), (s0, r["z"] + 0.25), (s0 + d, zi), (s0 + d, r["z"])],
                           COL["roof"], stroke=INK, sw=0.7)
                sh.polygon([(s1 - d, r["z"]), (s1 - d, zi), (s1, r["z"] + 0.25), (s1, r["z"])],
                           COL["roof"], stroke=INK, sw=0.7)
                # Clerestory glazing band
                sh.rect((s0 + d - 0.04, zi, s0 + d + 0.04, zc), fill="#8cc3d6", stroke=INK, sw=0.5)
                sh.rect((s1 - d - 0.04, zi, s1 - d + 0.04, zc), fill="#8cc3d6", stroke=INK, sw=0.5)
                # Upper vaulted hip roof
                ur = upper_rect(r)
                us0, us1 = span_of(ur)
                us = [us0 + (us1 - us0) * i / 60 for i in range(61)]
                t2 = math.tan(math.radians(r["upper_pitch"]))
                outer = [(u, zc + 0.25 + min(u - us0, us1 - u,
                                             (c - ur[0]) if axis == "y" else (c - ur[1]),
                                             (ur[2] - c) if axis == "y" else (ur[3] - c)) * t2) for u in us]
                inner_r = (s0 + d, ur[1], s1 - d, ur[3]) if axis == "y" else (ur[0], s0 + d, ur[2], s1 - d)
                is0, is1 = s0 + d, s1 - d
                imid = (is0 + is1) / 2
                inner_ridge = zc + ((is1 - is0) / 2) * t2
                sh.polygon([(us0, zc)] + outer + [(us1, zc), (is1, zc), (imid, inner_ridge), (is0, zc)],
                           COL["roof"], stroke=INK, sw=0.8)
            else:
                sh.rect((s0, r["z"], s1, r["z"] + r.get("t", 0.3)), fill="#9c9283", stroke=INK, sw=0.6)
        for bm in b["beams"]:
            if hits(bm["rect"]):
                s0, s1 = span_of(bm["rect"])
                sh.rect((s0, bm["z"], s1, bm["z"] + bm["h"]), fill="#b9a27c", stroke=INK, sw=0.6)
        for p in b["parapets"]:
            if "rect" in p and hits(p["rect"]):
                s0, s1 = span_of(p["rect"])
                for u in (s0, s1):
                    sh.rect((u - 0.15, p["z"], u + 0.15, p["z"] + p["h"]), fill=INK)
            elif "points" in p:
                pts = p["points"]
                for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                    if axis == "y" and abs(ya - yb) < 1e-4 and min(xa, xb) <= c <= max(xa, xb):
                        sh.rect((ya - 0.125, p["z"], ya + 0.125, p["z"] + p["h"]), fill=INK)
                    elif axis == "x" and abs(xa - xb) < 1e-4 and min(ya, yb) <= c <= max(ya, yb):
                        sh.rect((xa - 0.125, p["z"], xa + 0.125, p["z"] + p["h"]), fill=INK)
        for col in b["columns"]:
            u = col["y"] if axis == "y" else col["x"]
            dist = abs((col["x"] if axis == "y" else col["y"]) - c)
            if dist < 3 and a0 <= u <= a1:
                sh.rect((u - col["size"] / 2, col["z"], u + col["size"] / 2, col["z"] + col["h"]), fill="#d6c3a0",
                        stroke=INK, sw=0.4)
    for ch in LAYOUT["landscape"]["chhatris"]:
        d = abs((ch["x"] if axis == "y" else ch["y"]) - c)
        if d < ch["size"]:
            u = ch["y"] if axis == "y" else ch["x"]
            s = ch["size"] / 2
            z = ch["z"] + ch.get("plinth", 0)
            sh.rect((u - s, z, u - s + 0.3, z + 2.6), fill="#d6c3a0", stroke=INK, sw=0.4)
            sh.rect((u + s - 0.3, z, u + s, z + 2.6), fill="#d6c3a0", stroke=INK, sw=0.4)
            sh.rect((u - s - 0.3, z + 2.6, u + s + 0.3, z + 3.0), fill="#b9a27c", stroke=INK, sw=0.4)
            r = ch["size"] * 0.36
            pts = [(u + r * math.cos(a), z + 3.35 + r * 1.1 * math.sin(a)) for a in
                   [math.pi * i / 16 for i in range(17)]]
            sh.polygon(pts, "#d9b57e", stroke=INK, sw=0.6)
    for u_lbl, txt in labels:
        sh.text((u_lbl, -1.6), txt, 8, weight="bold")
    sh.overlays.append(f'<text x="{sh.X(a1) + 4:.1f}" y="{sh.Y(0):.1f}" font-size="8" fill="{INK}">±0.00</text>')
    for z in levels:
        sh.overlays.append(f'<text x="{sh.X(a1) + 4:.1f}" y="{sh.Y(z):.1f}" font-size="8" fill="{INK}">+{z:.2f}</text>')
    sh.save(name)


def elevation():
    sc = 4.2
    sh = Sheet("South elevation (arrival front)", (-5, -2, 265, 16), sc,
               subtitle="Buildings drawn back to front; nearer volumes darker. Vertical scale = horizontal.")
    sh.line((-5, 0), (265, 0), INK, 1.4)
    ys_all = [min([p[1] for p in b["plinths"]] or [r["rect"][1] for r in b["roofs"]]) for b in LAYOUT["buildings"]]
    ymin, ymax = min(ys_all), max(ys_all)

    def tone(y):
        k = (y - ymin) / (ymax - ymin + 1e-9)
        return (f"rgb({int(232 - 40 * (1 - k))},{int(222 - 40 * (1 - k))},{int(200 - 40 * (1 - k))})",
                f"rgb({int(196 - 50 * (1 - k))},{int(106 - 40 * (1 - k))},{int(70 - 30 * (1 - k))})")

    drawables = []
    for b in LAYOUT["buildings"]:
        for p in b["plinths"]:
            drawables.append((-p[1], 0, lambda p=p, b=b: sh.rect((p[0], 0, p[2], b.get("plinth_h", 0.6)),
                                                                 fill="#b9a27c", stroke=INK, sw=0.5)))
        for w in b["walls"]:
            if w["axis"] != "x" or w["kind"] != "ext":
                continue
            wall_col, _ = tone(w["c"])
            def draw_w(w=w, wall_col=wall_col):
                sh.rect((w["a"], w["z"], w["b"], w["z"] + w["h"]), fill=wall_col, stroke=INK, sw=0.3)
                for o in w["openings"]:
                    sh.rect((o["at"] - o["width"] / 2, w["z"] + o["sill"], o["at"] + o["width"] / 2, w["z"] + o["head"]),
                            fill="#8fb3c2" if o["kind"] != "door" else "#7a5134", stroke=INK, sw=0.2)
            drawables.append((-w["c"], 1, draw_w))
        for c in b["columns"]:
            drawables.append((-c["y"], 2, lambda c=c: sh.rect(
                (c["x"] - c["size"] / 2, c["z"], c["x"] + c["size"] / 2, c["z"] + c["h"]),
                fill="#d6c3a0", stroke=INK, sw=0.3)))
        for s in b["screens"]:
            if s["axis"] == "x":
                drawables.append((-s["c"], 2, lambda s=s: sh.rect(
                    (s["a"], s["z"], s["b"], s["z"] + s["h"]), fill="#d9c39b", stroke="#7a5d34", sw=0.4)))
        for bm in b["beams"]:
            drawables.append((-bm["rect"][1], 3, lambda bm=bm: sh.rect(
                (bm["rect"][0], bm["z"], bm["rect"][2], bm["z"] + bm["h"]),
                fill="#b9a27c", stroke=INK, sw=0.4)))
        for r in b["roofs"]:
            x0, y0, x1, y1 = r["rect"]
            _, roof_col = tone(y0)
            if r["type"] == "hip":
                ym = (y0 + y1) / 2
                pts = [(x, roof_height(r, x, ym)) for x in [x0 + (x1 - x0) * i / 80 for i in range(81)]]
                drawables.append((-y0, 4, lambda x0=x0, x1=x1, r=r, pts=pts, roof_col=roof_col: sh.polygon(
                    [(x0, r["z"])] + pts + [(x1, r["z"])], roof_col, stroke=INK, sw=0.6)))
            elif r["type"] == "tiered":
                def draw_tiered(r=r, x0=x0, x1=x1, roof_col=roof_col):
                    d = r["inset"]
                    t1 = math.tan(math.radians(r["pitch"]))
                    zi = r["z"] + 0.25 + d * t1
                    zc = zi + r["clerestory"]
                    sh.polygon([(x0, r["z"]), (x0, r["z"] + 0.25), (x0 + d, zi),
                                (x1 - d, zi), (x1, r["z"] + 0.25), (x1, r["z"])],
                               roof_col, stroke=INK, sw=0.6)
                    sh.rect((x0 + d, zi, x1 - d, zc), fill="#8cc3d6", stroke=INK, sw=0.4)
                    ux0, uy0, ux1, uy1 = upper_rect(r)
                    ym = (uy0 + uy1) / 2
                    pts = [(x, roof_height(r, x, ym)) for x in [ux0 + (ux1 - ux0) * i / 40 for i in range(41)]]
                    sh.polygon([(ux0, zc)] + pts + [(ux1, zc)], roof_col, stroke=INK, sw=0.6)
                drawables.append((-y0, 4, draw_tiered))
            else:
                drawables.append((-y0, 4, lambda x0=x0, x1=x1, r=r: sh.rect(
                    (x0, r["z"], x1, r["z"] + r.get("t", 0.3)), fill="#9c9283", stroke=INK, sw=0.4)))
    for ch in LAYOUT["landscape"]["chhatris"]:
        def draw_ch(ch=ch):
            s = ch["size"] / 2
            z = ch["z"] + ch.get("plinth", 0)
            sh.rect((ch["x"] - s, z, ch["x"] + s, z + 3.0), fill="#d6c3a0", stroke=INK, sw=0.4)
            r = ch["size"] * 0.36
            pts = [(ch["x"] + r * math.cos(a), z + 3.35 + r * 1.1 * math.sin(a)) for a in
                   [math.pi * i / 16 for i in range(17)]]
            sh.polygon(pts, "#d9b57e", stroke=INK, sw=0.5)
        drawables.append((-ch["y"], 5, draw_ch))

    for _, _, fn in sorted(drawables, key=lambda item: (item[0], item[1])):
        fn()
    sh.rect((0, 0, 23, 2.4), fill="#c9b48e", stroke=INK, sw=0.6)
    sh.rect((29, 0, 117, 2.4), fill="#c9b48e", stroke=INK, sw=0.6)
    sh.rect((143, 0, 260, 2.4), fill="#c9b48e", stroke=INK, sw=0.6)
    sh.text((73, 1.0), "BOUNDARY WALL", 8, weight="bold")
    sh.save("10-south-elevation.svg")


def main():
    master_plan()
    plan("02-ground-floor-plan.svg", "Ground floor plan — public core", (36, 40, 156, 136), "L0", 6.5,
         ["lobby", "dining", "events", "boh", "porte"],
         subtitle="Arrival pavilion, dining pavilion, Durbar event hall and back-of-house · * = addition to programme")
    plan("03-first-floor-plan.svg", "First floor plan — rooftop pavilion", (68, 88, 116, 135), "L1", 12.0,
         ["dining"], subtitle="Rooftop restaurant, bar and terraces on the dining pavilion roof")
    plan("04a-guest-court-ground.svg", "Typical guest court — ground floor", (164, 136, 210, 190), "L0", 11.0,
         ["guest.C3"], subtitle="Court C3: 10 rooms per floor, open galleries, stair/lift core with pantry")
    plan("04b-guest-court-first.svg", "Typical guest court — first floor", (164, 136, 210, 190), "L1", 11.0,
         ["guest.C3"], subtitle="Court C3: balconies with jaali privacy screens, bridges to the core")
    roof_plan()
    zoning()
    circulation()
    section("08-section-a-a.svg", "Section A–A · main axis", "y", 130.0, (-2, 178), levels=(0.6, 6.6),
            labels=((6, "GATEWAY"), (65, "PORTE-COCHÈRE"), (84, "ARRIVAL PAVILION"),
                    (112, "WATER COURT"), (154, "POOL TERRACE")))
    section("09-section-b-b.svg", "Section B–B · guest court C3", "y", 190.0, (134, 192),
            labels=((147.7, "SOUTH WING"), (162.4, "CHAR BAGH COURT"), (177.1, "NORTH WING")))
    elevation()


if __name__ == "__main__":
    main()
