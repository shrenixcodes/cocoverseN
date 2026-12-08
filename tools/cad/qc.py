"""Quality checks on the planning data behind the drawings."""

from __future__ import annotations

import math

from shapely.geometry import Polygon, box

from .common import LAYOUT
from .plans import ENCLOSED, TYPES, PlanDrawer


def footprint(it):
    w, d, _ = LAYOUT["catalogue"][it["name"]]
    a = math.radians(it["rot"])
    ca, sa = math.cos(a), math.sin(a)
    return Polygon([(it["x"] + u * ca - v * sa, it["y"] + u * sa + v * ca)
                    for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])


def run():
    problems = []
    for b in LAYOUT["buildings"]:
        for lvl in b["levels"]:
            drawer = PlanDrawer(None, b, lvl)
            items = [(f["room"], it, footprint(it)) for f in b["furniture"] if f["level"] == lvl for it in f["items"]]
            for w in drawer.walls:
                for o in w["openings"]:
                    if o["kind"] not in ("door", "glazed_door") or o["width"] >= 2.0:
                        continue
                    s = drawer.swing_side(w, o)
                    a0, a1 = o["at"] - o["width"] / 2, o["at"] + o["width"] / 2
                    near = w["c"] + s * w["t"] / 2
                    far = near + s * (o["width"] if o["width"] <= 1.25 else o["width"] / 2)
                    lo, hi = sorted((near, far))
                    swing = box(a0, lo, a1, hi) if w["axis"] == "x" else box(lo, a0, hi, a1)
                    swing = swing.buffer(-0.05)
                    for room, it, fp in items:
                        if fp.intersects(swing) and fp.intersection(swing).area > 0.02:
                            line = f"y={w['c']:.2f}" if w["axis"] == "x" else f"x={w['c']:.2f}"
                            problems.append(f"{b['id']} {lvl}: door at {o['at']:.2f} on wall {line} "
                                            f"swings into {it['name']} ({room})")
            # every enclosed room needs a way in
            rooms = [r for r in drawer.all_rooms if r["kind"] in ENCLOSED]
            for r in rooms:
                x0, y0, x1, y1 = r["rect"]
                edges = (("x", y0, x0, x1), ("x", y1, x0, x1), ("y", x0, y0, y1), ("y", x1, y0, y1))
                access = False
                for axis, c, a, bb in edges:
                    covered = 0.0
                    for w in drawer.walls:
                        if w["axis"] != axis or abs(w["c"] - c) > 1e-4:
                            continue
                        ov = min(bb, w["b"]) - max(a, w["a"])
                        if ov <= 1e-4:
                            continue
                        covered += ov
                        for o in w["openings"]:
                            if o["kind"] in ("door", "glazed_door", "shutter") and a < o["at"] < bb:
                                access = True
                    if covered < (bb - a) - 0.05:
                        access = True       # part of this edge is open to a neighbouring space
                if not access:
                    problems.append(f"{b['id']} {lvl}: {r['name']} ({r['id']}) has no door or opening")
        for st in b["stairs"]:
            zs = [lv["z"] for lv in b["levels"].values()]
            if not any(abs(st["z0"] - z) < 0.01 for z in zs) or not any(abs(st["z1"] - z) < 0.01 for z in zs):
                problems.append(f"{b['id']}: stair from {st['z0']} to {st['z1']} does not connect two floor levels")
    marks = {t["mark"] for t in TYPES.types.values()}
    if len(marks) != len(TYPES.types):
        problems.append("duplicate schedule marks")
    return problems
