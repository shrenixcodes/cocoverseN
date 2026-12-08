"""Parametric master plan for the cocoverseN hill heritage resort.

This module is the single source of truth for the design. Running it writes
design/layout.json, which is read by the SketchUp builder, the drawing
generator and the area statement.

Coordinates are metres. x runs east, y runs north, z is up. The origin is the
south-west corner of the assumed 260 m x 200 m site.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from furniture import CATALOGUE, fit_room
from geometry import area, classify_edges, grow, mirror_x, offset, overlaps, rects_from_polyline

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "design" / "layout.json"

SITE_W, SITE_D = 260.0, 200.0
PLINTH = 0.6
ENCLOSED = {"enclosed", "circulation", "addition"}
OPEN = {"verandah", "gallery", "balcony", "terrace"}

WALL_EXT = 0.3
WALL_INT = 0.15


class Plan:
    def __init__(self):
        self.buildings = {}
        self.rooms = []
        self.links = []
        self.doors = []
        self.landscape = {k: [] for k in (
            "roads", "paving", "lawns", "water", "fire_lanes", "parking_bays", "paths",
            "service_paths", "trees", "hedges", "walls", "pergolas", "chhatris", "terraces", "decks", "gazebos",
            "lights", "furniture", "steps", "ramps", "reserves", "fountains")}

    # -- buildings -----------------------------------------------------------------

    def building(self, bid, name, zone, levels, eave, plinths, **extra):
        b = {"id": bid, "name": name, "zone": zone, "levels": levels, "eave": eave,
             "plinths": [list(r) for r in plinths], "slabs": [], "roofs": [], "parapets": [],
             "stairs": [], "lifts": [], "screens": [], "beams": [], "columns": [],
             "walls": [], "railings": [], "furniture": []}
        b.update(extra)
        self.buildings[bid] = b
        return b

    def room(self, bid, level, rid, name, rect, kind="enclosed", programme=None,
             fit=None, front="N", facade=None):
        self.rooms.append({"id": rid, "name": name, "building": bid, "level": level,
                           "rect": [round(v, 3) for v in rect], "kind": kind,
                           "programme": programme, "fit": fit, "front": front,
                           "facade": facade or {}})

    def link(self, a, b, kind="door", at=None, width=None, into=None):
        self.links.append({"a": a, "b": b, "kind": kind, "at": at, "width": width, "into": into})

    def door(self, rid, side, at, width=1.2, kind="door", sill=0.0, head=None):
        self.doors.append({"room": rid, "side": side, "at": at, "width": width, "kind": kind,
                           "sill": sill, "head": head})


# ---------------------------------------------------------------------------------
# Facade rules
# ---------------------------------------------------------------------------------

def rhythm(a, b, bay, width, sill, head, kind, edge_clear=0.6):
    length = b - a - 2 * edge_clear
    if length < width + 0.2:
        return []
    n = max(1, round(length / bay))
    step = length / n
    width = min(width, step - 0.6)
    if width < 0.8:
        return []
    return [{"at": a + edge_clear + step * (i + 0.5), "width": round(width, 3),
             "sill": sill, "head": head, "kind": kind} for i in range(n)]


def facade_openings(style, a, b, h):
    mid = (a + b) / 2
    length = b - a
    if style == "solid" or length < 1.2:
        return []
    if style == "glazed":
        return rhythm(a, b, 3.6, 2.4, 0.0, min(3.0, h - 0.6), "glazed_door")
    if style == "tall_glazed":
        return rhythm(a, b, 4.0, 3.0, 0.0, h - 0.8, "glazed_door")
    if style == "punched":
        return rhythm(a, b, 4.0, 1.4, 0.9, min(2.7, h - 0.5), "window")
    if style == "high":
        return rhythm(a, b, 4.0, 1.2, max(2.1, h - 1.4), h - 0.6, "window")
    if style == "picture_window":
        return rhythm(a, b, 3.6, 2.4, 0.75, min(3.1, h - 0.5), "window")
    if style == "view":
        return [{"at": mid, "width": min(3.4, length - 1.2), "sill": 0.0, "head": 2.7, "kind": "glazed_door"}]
    if style == "window1":
        return [{"at": mid, "width": min(1.5, length - 1.0), "sill": 0.9, "head": 2.4, "kind": "window"}]
    if style == "entry":
        return [{"at": mid, "width": 1.0, "sill": 0.0, "head": 2.4, "kind": "door"}]
    if style == "bath":
        return [{"at": mid, "width": 1.0, "sill": 2.0, "head": 2.6, "kind": "window"}]
    if style == "door_c":
        return [{"at": mid, "width": 1.8, "sill": 0.0, "head": 2.7, "kind": "glazed_door"}]
    if style == "service":
        out = [{"at": mid, "width": 1.2, "sill": 0.0, "head": 2.4, "kind": "door"}]
        for o in rhythm(a, b, 4.0, 1.2, max(2.1, h - 1.4), h - 0.6, "window"):
            if abs(o["at"] - mid) > 1.6:
                out.append(o)
        return out
    if style == "shutter":
        return rhythm(a, b, 4.5, 3.0, 0.0, 3.6, "shutter")
    raise ValueError(f"unknown facade style {style}")


def compute_walls(plan):
    rooms_by_id = {r["id"]: r for r in plan.rooms}
    links = {}
    for l in plan.links:
        links[frozenset((l["a"], l["b"]))] = l
    doors = {}
    for d in plan.doors:
        doors.setdefault((d["room"], d["side"]), []).append(d)

    for b in plan.buildings.values():
        for lvl, spec in b["levels"].items():
            z, h = spec["z"], spec["h"]
            enclosed = {r["id"]: tuple(r["rect"]) for r in plan.rooms
                        if r["building"] == b["id"] and r["level"] == lvl and r["kind"] in ENCLOSED}
            for e in classify_edges(enclosed):
                lo, hi = e.side_lo, e.side_hi
                wall = {"level": lvl, "axis": e.axis, "c": round(e.c, 3), "a": round(e.a, 3),
                        "b": round(e.b, 3), "z": z, "h": h, "openings": []}
                if lo and hi:
                    link = links.get(frozenset((lo, hi)))
                    if link and link["kind"] == "open":
                        continue
                    wall.update(kind="int", t=WALL_INT)
                    if link:
                        ats = link["at"] if isinstance(link["at"], list) else [link["at"]]
                        for at in ats:
                            at = (e.a + e.b) / 2 if at is None else at
                            if not (e.a + 0.4 < at < e.b - 0.4):
                                continue
                            if link["kind"] == "counter":
                                wall["openings"].append({"at": at, "width": link["width"] or 3.0,
                                                         "sill": 1.05, "head": 2.4, "kind": "pass"})
                            else:
                                if link.get("into"):
                                    swing = -1 if link["into"] == lo else 1
                                else:
                                    swing = -1 if area(enclosed[lo]) <= area(enclosed[hi]) else 1
                                wall["openings"].append({"at": at, "width": link["width"] or 1.0,
                                                         "sill": 0.0, "head": 2.4 if h < 4 else 2.7,
                                                         "kind": "door", "swing": swing})
                else:
                    rid = lo or hi
                    room = rooms_by_id[rid]
                    if e.axis == "x":
                        face = "N" if hi is None else "S"
                    else:
                        face = "E" if hi is None else "W"
                    style = room["facade"].get(face, b.get("facade", "punched"))
                    openings = facade_openings(style, e.a, e.b, h)
                    for d in doors.get((rid, face), []):
                        if e.a + 0.3 < d["at"] < e.b - 0.3:
                            openings = [o for o in openings
                                        if abs(o["at"] - d["at"]) > (o["width"] + d["width"]) / 2 + 0.3]
                            openings.append({"at": d["at"], "width": d["width"], "sill": d.get("sill", 0.0),
                                             "head": d.get("head") or (2.7 if d["kind"] != "shutter" else 3.6),
                                             "kind": d["kind"]})
                    inward = {"N": -1, "S": 1, "E": -1, "W": 1}[face]
                    for o in openings:
                        if o["kind"] in ("door", "glazed_door"):
                            o["swing"] = inward
                    wall.update(kind="ext", t=WALL_EXT, face=face, room=rid, openings=openings)
                wall["openings"].sort(key=lambda o: o["at"])
                b["walls"].append(wall)


def compute_open_edges(plan):
    """Columns along free edges of ground-floor verandahs/galleries, railings upstairs."""
    for b in plan.buildings.values():
        parapet_segs = []
        for p in b["parapets"]:
            if "rect" in p:
                x0, y0, x1, y1 = p["rect"]
                parapet_segs += [("x", y0, x0, x1), ("x", y1, x0, x1), ("y", x0, y0, y1), ("y", x1, y0, y1)]
            else:
                pts = p["points"]
                for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                    if abs(ya - yb) < 1e-6:
                        parapet_segs.append(("x", ya, min(xa, xb), max(xa, xb)))
                    else:
                        parapet_segs.append(("y", xa, min(ya, yb), max(ya, yb)))
        for lvl, spec in b["levels"].items():
            level_rooms = {r["id"]: tuple(r["rect"]) for r in plan.rooms
                           if r["building"] == b["id"] and r["level"] == lvl}
            kinds = {r["id"]: r["kind"] for r in plan.rooms
                     if r["building"] == b["id"] and r["level"] == lvl}
            for e in classify_edges(level_rooms):
                if e.side_lo and e.side_hi:
                    continue
                rid = e.side_lo or e.side_hi
                kind = kinds[rid]
                if kind not in OPEN:
                    continue
                if lvl == "L0" and kind in ("verandah", "gallery") and b.get("columns_from_open", True):
                    n = max(1, round(e.length / b.get("column_bay", 4.0)))
                    for i in range(n + 1):
                        t = e.a + e.length * i / n
                        pt = (t, e.c) if e.axis == "x" else (e.c, t)
                        b["columns"].append({"x": round(pt[0], 3), "y": round(pt[1], 3),
                                             "z": PLINTH, "h": round(b["eave"] - PLINTH, 3),
                                             "size": b.get("column_size", 0.45)})
                elif lvl != "L0":
                    mid = (e.a + e.b) / 2
                    if any(ax == e.axis and abs(c - e.c) < 0.05 and sa - 0.05 <= mid <= sb + 0.05
                           for ax, c, sa, sb in parapet_segs):
                        continue
                    b["railings"].append({"axis": e.axis, "c": round(e.c, 3), "a": round(e.a, 3),
                                          "b": round(e.b, 3), "z": spec["z"], "h": 1.1})
        # De-duplicate columns that land on shared corners.
        seen, unique = set(), []
        for c in b["columns"]:
            key = (round(c["x"], 1), round(c["y"], 1))
            if key not in seen:
                seen.add(key)
                unique.append(c)
        b["columns"] = unique


# ---------------------------------------------------------------------------------
# The design
# ---------------------------------------------------------------------------------

def door_near_start(rect, front):
    """Coordinate along the door wall 0.75 m from the start of the room's local u axis.

    Fixtures are laid out from the far end of that axis, so the door never lands on a basin.
    """
    x0, y0, x1, y1 = rect
    return {"N": x0 + 0.75, "S": x1 - 0.75, "E": y1 - 0.75, "W": y0 + 0.75}[front]


def toilet_block(p, bid, lvl, prefix, rect, access, access_room, programme, facade=None, vest=None):
    """Split a toilet room into Ladies and Gents WCs, with a shared lobby if needed.

    access: the edge (N/S/E/W) shared with access_room, which the doors open from.
    vest: "low" or "high" puts a 1.4 m toilet lobby at that end of the access edge;
    None places both WCs directly on the access edge.
    """
    x0, y0, x1, y1 = rect
    vertical = access in ("W", "E")
    depth = (x1 - x0) if vertical else (y1 - y0)
    length = (y1 - y0) if vertical else (x1 - x0)

    def world(a0, a1, b0, b1):
        if access == "W":
            return (x0 + a0, y0 + b0, x0 + a1, y0 + b1)
        if access == "E":
            return (x1 - a1, y0 + b0, x1 - a0, y0 + b1)
        if access == "S":
            return (x0 + b0, y0 + a0, x0 + b1, y0 + a1)
        return (x0 + b0, y1 - a1, x0 + b1, y1 - a0)

    def along(b):
        return (y0 + b) if vertical else (x0 + b)

    def across(a):
        if access == "W":
            return x0 + a
        if access == "E":
            return x1 - a
        if access == "S":
            return y0 + a
        return y1 - a

    facade = facade or {}
    ids = {k: f"{prefix}.{k}" for k in ("lobby", "ladies", "gents")}
    if vest:
        b0, b1 = (0.0, 1.4) if vest == "low" else (length - 1.4, length)
        r0, r1 = (1.4, length) if vest == "low" else (0.0, length - 1.4)
        away = {"W": "N", "E": "N", "S": "E", "N": "E"}[access] if vest == "low" else             {"W": "S", "E": "S", "S": "W", "N": "W"}[access]
        p.room(bid, lvl, ids["lobby"], "Toilet lobby", world(0, depth, b0, b1), programme=programme,
               facade=facade)
        p.room(bid, lvl, ids["ladies"], "Ladies WC", world(0, depth / 2, r0, r1), programme=programme,
               fit="wc_ladies", front=away, facade=facade)
        p.room(bid, lvl, ids["gents"], "Gents WC", world(depth / 2, depth, r0, r1), programme=programme,
               fit="wc_gents", front=away, facade=facade)
        p.link(access_room, ids["lobby"], "door", at=along((b0 + b1) / 2), width=1.0)
        for key in ("ladies", "gents"):
            room = next(r for r in p.rooms if r["id"] == ids[key])
            p.link(ids["lobby"], ids[key], "door", at=door_near_start(room["rect"], away), width=0.9)
    else:
        away = {"W": "E", "E": "W", "S": "N", "N": "S"}[access]
        p.room(bid, lvl, ids["ladies"], "Ladies WC", world(0, depth, 0, length / 2), programme=programme,
               fit="wc_ladies", front=away, facade=facade)
        p.room(bid, lvl, ids["gents"], "Gents WC", world(0, depth, length / 2, length), programme=programme,
               fit="wc_gents", front=away, facade=facade)
        for key in ("ladies", "gents"):
            room = next(r for r in p.rooms if r["id"] == ids[key])
            p.link(access_room, ids[key], "door", at=door_near_start(room["rect"], away), width=0.9)


def arrival_pavilion(p):
    z0 = PLINTH
    b = p.building("lobby", "Arrival pavilion", "public",
                   {"L0": {"z": z0, "h": 6.0}}, eave=z0 + 6.0,
                   plinths=[(109.5, 73.5, 150.5, 95.0)], facade="punched", column_bay=4.1)
    b["slabs"] = []
    b["roofs"].append({"type": "tiered", "rect": [108.9, 72.9, 151.1, 95.6], "z": z0 + 6.0, "pitch": 25,
                       "inset": 4.5, "clerestory": 0.9, "upper_pitch": 30, "upper_overhang": 1.2,
                       "material": "terracotta"})
    R = p.room
    R("lobby", "L0", "lobby.luggage", "Luggage", (112, 76, 121, 80.5), programme="luggage", fit="luggage",
      facade={"W": "high", "S": "high"})
    R("lobby", "L0", "lobby.bell", "Bell desk", (112, 80.5, 121, 82.75), programme="bell_desk", fit="bell",
      front="E", facade={"W": "solid"})
    R("lobby", "L0", "lobby.concierge", "Concierge", (112, 82.75, 121, 85), programme="concierge",
      fit="concierge", front="E", facade={"W": "solid"})
    R("lobby", "L0", "lobby.reception", "Reception", (112, 85, 121, 90.5), programme="reception",
      fit="reception", front="E", facade={"W": "punched"})
    R("lobby", "L0", "lobby.staff", "Staff passage", (112, 90.5, 121, 92.5), kind="circulation",
      programme="circulation_cores", facade={"W": "door_c", "N": "solid"})
    R("lobby", "L0", "lobby.entrance", "Entrance lobby", (121, 76, 139, 86), programme="entrance_lobby",
      fit="lobby", facade={"S": "tall_glazed"})
    R("lobby", "L0", "lobby.lounge", "Waiting lounge", (121, 86, 139, 92.5), programme="waiting_lounge",
      fit="lobby_lounge", facade={"N": "tall_glazed"})
    toilet_block(p, "lobby", "L0", "lobby.wc", (139, 76, 148, 81.5), "W", "lobby.entrance", "public_toilets",
                 facade={"E": "high", "S": "high"}, vest="low")
    R("lobby", "L0", "lobby.office", "Front office (addition)", (139, 81.5, 148, 92.5), kind="addition",
      fit="office", facade={"E": "punched", "N": "punched"})
    for rid, rect in (("lobby.ver_s", (109.5, 73.5, 150.5, 76)), ("lobby.ver_n", (109.5, 92.5, 150.5, 95)),
                      ("lobby.ver_w", (109.5, 76, 112, 92.5)), ("lobby.ver_e", (148, 76, 150.5, 92.5))):
        R("lobby", "L0", rid, "Verandah", rect, kind="verandah")
    for a in ("lobby.lounge", "lobby.reception", "lobby.concierge", "lobby.bell"):
        p.link("lobby.entrance", a, "open")
    p.link("lobby.reception", "lobby.lounge", "open")
    p.link("lobby.bell", "lobby.luggage", "door", width=1.2)
    p.link("lobby.entrance", "lobby.office", "door", at=84.0)
    p.link("lobby.reception", "lobby.staff", "door")

    # Porte-cochere over the drop-off lane.
    pc = p.building("porte", "Porte-cochere", "public", {"L0": {"z": 0.0, "h": 5.4}}, eave=5.4,
                    plinths=[], columns_from_open=False)
    pc["roofs"].append({"type": "flat", "rect": [117, 57, 143, 73.5], "z": 5.4, "t": 0.45, "material": "teak"})
    pc["parapets"].append({"rect": [117, 57, 143, 73.5], "z": 5.4, "h": 0.55, "material": "sandstone"})
    for x in (118.5, 124.5, 135.5, 141.5):
        for y in (57.6, 72.9):
            pc["columns"].append({"x": x, "y": y, "z": 0.0, "h": 5.4, "size": 0.55})
    for x in (118.5, 124.5, 135.5, 141.5):
        pc["beams"].append({"rect": [x - 0.15, 57.3, x + 0.15, 73.2], "z": 5.05, "h": 0.35, "material": "teak"})
    for y in (57.6, 65.25, 72.9):
        pc["beams"].append({"rect": [118.2, y - 0.15, 141.8, y + 0.15], "z": 5.05, "h": 0.35, "material": "teak"})
    p.landscape["steps"].append({"rect": [122, 72.3, 138, 73.5], "z0": 0.0, "z1": PLINTH, "dir": "N"})
    p.landscape["ramps"].append({"rect": [141.2, 66.3, 142.8, 73.5], "z0": 0.0, "z1": PLINTH, "dir": "N"})


def dining_pavilion(p):
    z0, z1 = PLINTH, PLINTH + 4.2
    b = p.building("dining", "Dining pavilion", "public",
                   {"L0": {"z": z0, "h": 4.2}, "L1": {"z": z1, "h": 3.6}}, eave=z1,
                   plinths=[(74, 94, 108, 129), (108, 95.2, 111.5, 114)], facade="punched", column_bay=4.0, column_size=0.4)
    top = z1 + 3.6
    b["slabs"] = [{"rect": r, "z": z1, "t": 0.3} for r in
                  ((74, 94, 81.2, 129), (83.4, 94, 91, 129), (81.2, 96.7, 83.4, 129),
                   (91, 94, 94.5, 95.8), (91, 100.7, 94.5, 129),
                   (94.5, 94, 95.4, 101), (95.4, 94, 97.4, 97.2), (95.4, 99.4, 97.4, 101),
                   (97.4, 94, 108, 101), (94.5, 101, 108, 129))]
    for pts in (
        [[74, 94], [74, 129], [108, 129], [108, 122]],
        [[108, 107], [108, 94], [98, 94]],
        [[74, 94], [81, 94]],
        [[86, 94], [91, 94]],
        [[74, 118], [83, 118]],
    ):
        b["parapets"].append({"points": pts, "z": z1, "h": 1.1})
    b["roofs"].append({"type": "flat", "rect": [108.15, 95.2, 111.5, 114], "z": z1 - 0.3, "t": 0.3, "material": "teak"})
    b["roofs"].append({"type": "hip", "rect": [90.0, 106.2, 109.2, 123.4], "z": top + 0.35, "pitch": 25,
                       "material": "terracotta"})
    for r in ((91, 107, 108, 107.3), (91, 121.7, 108, 122), (91, 107.3, 91.3, 121.7), (107.7, 107.3, 108, 121.7)):
        b["beams"].append({"rect": list(r), "z": top, "h": 0.35, "material": "plaster"})
    for r in ((81, 94, 86, 103), (80, 103, 86, 108), (83, 108, 91, 118), (91, 94, 98, 101),
              (91, 101, 98, 107), (98, 100, 105, 107)):
        b["roofs"].append({"type": "flat", "rect": list(r), "z": top, "t": 0.25, "material": "plaster"})
    b["stairs"].append({"rect": [91.2, 95.8, 94.3, 100.7], "z0": z0, "z1": z1, "type": "dogleg", "dir": "S"})
    b["lifts"].append({"rect": [95.4, 97.2, 97.4, 99.4], "z0": z0, "z1": top})
    b["lifts"].append({"rect": [81.3, 94.4, 83.3, 96.6], "z0": z0, "z1": top, "service": True})
    b["pergolas"] = [{"rect": [75, 119, 90, 128], "z": z1, "h": 2.8}]

    R = p.room
    R("dining", "L0", "dining.cafe", "Cafe", (98, 94, 108, 104), programme="cafe", fit="cafe",
      facade={"E": "glazed", "S": "glazed"})
    R("dining", "L0", "dining.lounge", "Lounge", (98, 104, 108, 114), programme="lounge", fit="lounge",
      facade={"E": "glazed"})
    R("dining", "L0", "dining.buffet", "Buffet / service", (91, 104, 98, 114), programme="buffet_service",
      fit="buffet")
    R("dining", "L0", "dining.add", "All-day dining", (91, 114, 108, 129), programme="all_day_dining",
      fit="dining", facade={"N": "tall_glazed", "E": "glazed"})
    R("dining", "L0", "dining.specialty", "Specialty restaurant", (74, 115, 87, 129),
      programme="specialty_restaurant", fit="dining_fine", facade={"N": "glazed", "W": "glazed"})
    R("dining", "L0", "dining.servery", "Servery", (87, 115, 91, 129), kind="circulation",
      programme="circulation_cores", facade={"N": "solid"})
    R("dining", "L0", "dining.kitchen", "F&B kitchen", (74, 104, 91, 115), programme="fnb_kitchen",
      fit="kitchen", facade={"W": "high"})
    R("dining", "L0", "dining.stores", "F&B stores", (74, 94, 81, 104), programme="fnb_stores", fit="stores",
      facade={"W": "high", "S": "high"})
    R("dining", "L0", "dining.svc", "Service corridor + service lift", (81, 94, 86, 104), kind="circulation",
      programme="circulation_cores", facade={"S": "solid"})
    toilet_block(p, "dining", "L0", "dining.wc", (86, 94, 91, 104), "E", "dining.foyer", "fnb_toilets",
                 facade={"S": "high"}, vest="high")
    R("dining", "L0", "dining.foyer", "Foyer, stair + lift", (91, 94, 98, 104), kind="circulation",
      programme="circulation_cores", facade={"S": "door_c"})
    R("dining", "L0", "dining.verandah", "Water-court verandah", (108, 95.2, 111.5, 114), kind="verandah")
    p.door("dining.svc", "S", 84.5, 1.5)
    p.link("dining.add", "dining.buffet", "open")
    p.link("dining.add", "dining.lounge", "door", width=2.4)
    p.link("dining.cafe", "dining.lounge", "open")
    p.link("dining.cafe", "dining.foyer", "open")
    p.link("dining.foyer", "dining.buffet", "door", width=1.8)
    p.link("dining.buffet", "dining.kitchen", "counter", width=3.0)
    p.link("dining.kitchen", "dining.servery", "door", width=1.5)
    p.link("dining.servery", "dining.specialty", "door", width=1.2)
    p.link("dining.servery", "dining.add", "door", width=1.2)
    p.link("dining.kitchen", "dining.svc", "door", width=1.5)
    p.link("dining.kitchen", "dining.stores", "door", width=1.5)
    p.link("dining.svc", "dining.stores", "door")

    # Rooftop pavilion (level 1).
    R("dining", "L1", "roof.stair", "Rooftop stair", (91, 94, 94.5, 101), kind="circulation",
      programme="rooftop_circulation")
    R("dining", "L1", "roof.lobby", "Rooftop lift lobby", (94.5, 94, 98, 101), kind="circulation",
      programme="rooftop_circulation")
    R("dining", "L1", "roof.bar", "Rooftop bar", (91, 101, 98, 107), programme="rooftop_bar", fit="bar",
      front="S")
    toilet_block(p, "dining", "L1", "roof.wc", (98, 100, 105, 107), "W", "roof.bar", "rooftop_toilets",
                 vest="high")
    R("dining", "L1", "roof.restaurant", "Rooftop restaurant", (91, 107, 108, 122),
      programme="rooftop_restaurant", fit="dining", facade={"N": "glazed", "W": "glazed", "E": "picture_window"})
    R("dining", "L1", "roof.kitchen", "Rooftop kitchen", (83, 108, 91, 118), programme="rooftop_kitchen",
      fit="kitchen", front="N", facade={"W": "high", "N": "high"})
    R("dining", "L1", "roof.store", "Rooftop store", (80, 103, 86, 108), programme="rooftop_store",
      fit="stores", facade={"W": "high"})
    R("dining", "L1", "roof.service", "Service lift lobby", (81, 94, 86, 103), kind="circulation",
      programme="circulation_cores", facade={"W": "high"})
    R("dining", "L1", "roof.terrace_w", "Sunset terrace", (74, 118, 91, 129), kind="terrace",
      programme="rooftop_terrace", fit="terrace_dining")
    R("dining", "L1", "roof.terrace_n", "Hill terrace", (91, 122, 108, 129), kind="terrace",
      programme="rooftop_terrace", fit="terrace_dining")
    p.link("roof.stair", "roof.lobby", "open")
    p.link("roof.stair", "roof.bar", "open")
    p.link("roof.lobby", "roof.bar", "open")
    p.link("roof.bar", "roof.restaurant", "open")
    p.link("roof.kitchen", "roof.restaurant", "door", at=110.0, width=1.5)
    p.link("roof.store", "roof.kitchen", "door")
    p.link("roof.service", "roof.store", "door")


def event_hall(p):
    z0 = PLINTH
    b = p.building("events", "Durbar event hall", "semi-public", {"L0": {"z": z0, "h": 6.0}},
                   eave=z0 + 6.0, plinths=[(74, 64, 105.2, 86.5)], facade="punched", column_bay=3.75)
    b["roofs"].append({"type": "tiered", "rect": [72.5, 62.5, 105.7, 88], "z": z0 + 6.0, "pitch": 25,
                       "inset": 4.0, "clerestory": 0.8, "upper_pitch": 25, "upper_overhang": 1.0,
                       "material": "terracotta"})
    b["screens"] = [{"axis": "x", "c": 62.8, "a": 74.5 + 4.0 * i, "b": 76.5 + 4.0 * i, "z": 0.0, "h": 6.6}
                    for i in range(8)]
    R = p.room
    R("events", "L0", "events.prefunction", "Pre-function", (74, 64, 94, 70), programme="prefunction",
      fit="prefunction", facade={"S": "glazed", "W": "glazed"})
    R("events", "L0", "events.hall", "Multipurpose hall", (74, 70, 94, 82.5), programme="multipurpose_hall",
      fit="banquet", front="S", facade={"W": "high"})
    R("events", "L0", "events.pantry", "Banquet pantry / service passage", (74, 82.5, 94, 86.5),
      kind="circulation", programme="circulation_cores", facade={"N": "high", "W": "solid"})
    toilet_block(p, "events", "L0", "events.wc", (94, 64, 102, 70.25), "W", "events.prefunction",
                 "banquet_toilets", facade={"S": "high", "E": "high"}, vest="low")
    R("events", "L0", "events.conference", "Conference room", (94, 70.25, 102, 76.5),
      programme="conference", fit="meeting", facade={"E": "door_c"})
    R("events", "L0", "events.meeting", "Small meeting room", (94, 76.5, 102, 82.75),
      programme="small_meeting", fit="meeting", facade={"E": "door_c"})
    R("events", "L0", "events.store", "Banquet store", (94, 82.75, 102, 86.5), programme="banquet_store",
      fit="stores", facade={"E": "solid", "N": "solid"})
    R("events", "L0", "events.colonnade", "East colonnade", (102, 64, 105.2, 86.5), kind="verandah")
    p.door("events.pantry", "W", 84.5, 1.8)
    p.link("events.prefunction", "events.hall", "door", at=[78.0, 84.0, 90.0], width=2.4)
    p.link("events.hall", "events.pantry", "door", at=[80.0, 88.0], width=1.8)
    p.link("events.hall", "events.conference", "door", width=0.9)
    p.link("events.hall", "events.meeting", "door", width=0.9)
    p.link("events.pantry", "events.store", "door", width=1.5)


def back_of_house(p):
    z0 = PLINTH
    b = p.building("boh", "Back-of-house", "service", {"L0": {"z": z0, "h": 4.5}}, eave=z0 + 4.5,
                   plinths=[(60, 50, 70, 93), (40, 56, 50, 110), (50, 45, 60, 55), (70, 75, 73.7, 93.7),
                            (73.7, 90.3, 91, 93.7)], facade="high")
    for r in ((60, 50, 70, 93), (40, 56, 50, 110), (50, 45, 60, 55), (70, 75, 73.7, 90.3), (70, 90.3, 91, 93.7)):
        b["roofs"].append({"type": "flat", "rect": list(r), "z": z0 + 4.5, "t": 0.3, "material": "plaster"})
        b["parapets"].append({"rect": list(r), "z": z0 + 4.8, "h": 0.6})
    R = p.room
    bar_a = [("receiving", "Receiving", 50, 55), ("dry_storage", "Dry storage", 55, 61),
             ("cold_storage", "Cold storage", 61, 66), ("cold_kitchen", "Cold kitchen", 66, 70),
             ("bakery", "Bakery", 70, 75), ("main_kitchen", "Main kitchen", 75, 93)]
    fits = {"receiving": "stores", "dry_storage": "stores", "cold_storage": "stores",
            "cold_kitchen": "kitchen", "bakery": "kitchen", "main_kitchen": "kitchen"}
    prev = None
    for key, name, y0, y1 in bar_a:
        rid = f"boh.{key}"
        R("boh", "L0", rid, name, (60, y0, 70, y1), programme=key, fit=fits[key], front="E",
          facade={"W": "service" if key in ("receiving", "main_kitchen") else "high"})
        if prev:
            p.link(prev, rid, "door", width=1.5)
        prev = rid
    bar_b = [("waste_room", "Waste room", 56, 59, "stores"), ("engineering", "Engineering", 59, 65, "workshop"),
             ("electrical", "Electrical", 65, 68, "plant"), ("staff_changing", "Staff changing", 68, 76, "stores"),
             ("staff_toilets", "Staff toilets", 76, 80, "toilets"), ("staff_dining", "Staff dining", 80, 88, "staff_dining"),
             ("laundry", "Laundry", 88, 98, "laundry"), ("linen", "Linen", 98, 103, "linen"),
             ("housekeeping", "Housekeeping", 103, 110, "housekeeping")]
    for key, name, y0, y1, fit in bar_b:
        if key == "staff_toilets":
            toilet_block(p, "boh", "L0", "boh.wc", (40, y0, 50, y1), "S", "boh.staff_changing", key,
                         facade={"E": "high", "W": "high"})
            continue
        R("boh", "L0", f"boh.{key}", name, (40, y0, 50, y1), programme=key, fit=fit, front="W",
          facade={"E": "service", "W": "high"})
    p.link("boh.laundry", "boh.linen", "door", width=1.5)
    p.link("boh.linen", "boh.housekeeping", "door", width=1.5)
    R("boh", "L0", "boh.loading", "Loading dock", (50, 45, 60, 55), programme="loading", fit=None,
      facade={"S": "shutter", "W": "shutter"})
    p.link("boh.loading", "boh.receiving", "door", width=2.4)
    R("boh", "L0", "boh.corr_v", "Service corridor", (70, 75, 73.7, 90.3), kind="circulation",
      programme="circulation_cores", facade={"E": "solid", "S": "door_c"})
    R("boh", "L0", "boh.corr_h", "Service corridor", (70, 90.3, 91, 93.7), kind="circulation",
      programme="circulation_cores", facade={"N": "solid", "S": "solid"})
    p.link("boh.corr_v", "boh.corr_h", "open")
    p.link("boh.main_kitchen", "boh.corr_v", "door", at=[79.0, 87.0], width=1.8)
    p.link("boh.main_kitchen", "boh.corr_h", "door", at=91.5, width=1.5)
    p.door("boh.corr_v", "E", 84.5, 1.8)
    p.door("boh.corr_h", "N", 84.5, 1.5)


def gateway(p):
    b = p.building("gate", "Gateway pavilion", "arrival", {"L0": {"z": 0.3, "h": 3.6}}, eave=3.9,
                   plinths=[(117, 3, 125, 9), (135, 3, 143, 9)], facade="punched", plinth_h=0.3)
    for r in ((116.2, 2.2, 125.8, 9.8), (134.2, 2.2, 143.8, 9.8)):
        b["roofs"].append({"type": "hip", "rect": list(r), "z": 3.9, "pitch": 32, "material": "terracotta"})
    b["beams"].append({"rect": [124.8, 4.6, 135.2, 7.4], "z": 5.6, "h": 1.0, "material": "sandstone"})
    for x in (125.3, 134.7):
        b["columns"].append({"x": x, "y": 6.0, "z": 0.0, "h": 5.6, "size": 1.0})
    p.room("gate", "L0", "gate.security", "Gatehouse / security (addition)", (117, 3, 125, 9), kind="addition",
           fit="office", facade={"N": "door_c", "E": "solid", "S": "window1"})
    p.room("gate", "L0", "gate.welcome", "Welcome kiosk (addition)", (135, 3, 143, 9), kind="addition",
           fit="office", facade={"N": "door_c", "W": "solid", "S": "window1"})
    p.landscape["steps"].append({"rect": [120.0, 9.0, 122.0, 9.6], "z0": 0.0, "z1": 0.3, "dir": "S"})
    p.landscape["steps"].append({"rect": [138.0, 9.0, 140.0, 9.6], "z0": 0.0, "z1": 0.3, "dir": "S"})
    p.landscape["chhatris"].append({"x": 130, "y": 6.0, "z": 6.6, "size": 3.0})


def guest_court(p, cid, ox, oy, core_side):
    """Two G+1 bars of five 45 m2 rooms per floor around a garden court, closed by a core."""
    W = 31.0
    z0, z1 = PLINTH, PLINTH + 3.6
    eave = z1 + 3.6

    def T(rect):
        r = mirror_x(rect, W / 2) if core_side == "west" else rect
        return offset(r, ox, oy)

    def side(s):
        if core_side == "west" and s in ("E", "W"):
            return {"E": "W", "W": "E"}[s]
        return s

    bid = f"guest.{cid}"
    b = p.building(bid, f"Guest court {cid}", "private",
                   {"L0": {"z": z0, "h": 3.6}, "L1": {"z": z1, "h": 3.6}}, eave=eave,
                   plinths=[T((0, 0, 25, 11.4)), T((0, 29.4, 25, 40.8)), T((25, 9, 31, 31.8))],
                   facade="solid", column_bay=5.0, column_size=0.35)
    b["slabs"] = [{"rect": list(T(r)), "z": z1, "t": 0.25} for r in
                  ((0, 0, 25, 11.4), (0, 29.4, 25, 40.8), (25, 9, 31, 15.4), (25, 15.4, 31, 17.2),
                   (28.3, 17.2, 31, 22.0), (27.3, 22.0, 31, 25.4), (25, 22.0, 27.3, 22.4),
                   (25, 24.6, 27.3, 25.4), (25, 25.4, 31, 31.8))]
    for r in ((-1.2, -1.2, 25.0, 12.6), (-1.2, 28.2, 25.0, 42.0)):
        b["roofs"].append({"type": "hip", "rect": list(T(r)), "z": eave, "pitch": 28, "material": "terracotta"})
    b["roofs"].append({"type": "flat", "rect": list(T((25, 9, 31, 31.8))), "z": eave, "t": 0.3,
                       "material": "plaster"})
    b["parapets"].append({"rect": list(T((25, 9, 31, 31.8))), "z": eave + 0.3, "h": 0.9})
    b["stairs"].append({"rect": list(T((25.3, 17.2, 28.3, 22.0))), "z0": z0, "z1": z1, "type": "dogleg", "dir": "N"})
    b["lifts"].append({"rect": list(T((25.3, 22.4, 27.3, 24.6))), "z0": z0, "z1": eave})
    cx = ox + (28.0 if core_side == "east" else 3.0)
    p.landscape["chhatris"].append({"x": cx, "y": oy + 20.4, "z": eave + 0.3, "size": 3.6})

    R = p.room
    for lvl in ("L0", "L1"):
        for bar, view in (("S", "S"), ("N", "N")):
            if bar == "S":
                g = (0, 9, 25, 11.4)
                bal_y, bed_y, svc_y = (0, 1.5), (1.5, 6.6), (6.6, 9.0)
            else:
                g = (0, 29.4, 25, 31.8)
                bal_y, bed_y, svc_y = (39.3, 40.8), (34.2, 39.3), (31.8, 34.2)
            gallery_face = "N" if bar == "S" else "S"
            R(bid, lvl, f"{bid}.{lvl}.{bar}.gallery", "Open gallery", T(g), kind="gallery")
            for i in range(5):
                x0 = 5.0 * i
                key = f"{bid}.{lvl}.{bar}{i + 1}"
                bed_facade = {view: "view"}
                if i == 0:
                    bed_facade[side("W")] = "window1"
                bath_x = (x0, x0 + 3.0)
                entry_x = (x0 + 3.0, x0 + 5.0)
                R(bid, lvl, f"{key}.bed", "Guest room", T((x0, bed_y[0], x0 + 5, bed_y[1])),
                  programme="guest_room", fit="guest_bed", front=view, facade=bed_facade)
                bath_rect = T((bath_x[0], svc_y[0], bath_x[1], svc_y[1]))
                partition_x = T((x0 + 3, 0, x0 + 3, 0))[0]
                door_hi = abs(partition_x - bath_rect[2]) < 1e-6
                R(bid, lvl, f"{key}.bath", "Guest bath", bath_rect, programme="guest_room",
                  fit="guest_bath_r" if door_hi == (view == "N") else "guest_bath_l", front=view,
                  facade={gallery_face: "bath"})
                entry_rect = T((entry_x[0], svc_y[0], entry_x[1], svc_y[1]))
                party_x = T((x0 + 5, 0, x0 + 5, 0))[0]
                party_hi = abs(party_x - entry_rect[2]) < 1e-6
                left = party_hi != (view == "N")
                R(bid, lvl, f"{key}.entry", "Guest entry", entry_rect, programme="guest_room",
                  fit="guest_entry_l" if left else "guest_entry_r", front=view, facade={gallery_face: "solid"})
                p.door(f"{key}.entry", gallery_face, round(T((x0 + 3.65, 0, x0 + 3.65, 0))[0], 3), 1.0)
                R(bid, lvl, f"{key}.balcony", "Balcony" if lvl == "L1" else "Garden terrace",
                  T((x0, bal_y[0], x0 + 5, bal_y[1])), kind="balcony", programme="guest_room",
                  fit="balcony" if lvl == "L1" else "garden", front=view)
                p.link(f"{key}.entry", f"{key}.bed", "open")
                p.link(f"{key}.entry", f"{key}.bath", "door", width=0.8, into=f"{key}.bath")
                # Jaali privacy screens between upper balconies.
                if lvl == "L1":
                    for xs in (x0 + 0.08, x0 + 4.92):
                        sx = T((xs, bal_y[0], xs, bal_y[1]))
                        b["screens"].append({"axis": "y", "c": round(sx[0], 3), "a": sx[1], "b": sx[3],
                                             "z": z1, "h": 3.6})
                else:
                    gy = (-3.0, 0.0) if bar == "S" else (40.8, 43.8)
                    gr = T((x0, gy[0], x0 + 5, gy[1]))
                    p.landscape["lawns"].append({"rect": list(gr), "kind": "private_garden"})
                    st_y = (-0.8, 0.0) if bar == "S" else (40.8, 41.6)
                    p.landscape["steps"].append({"rect": list(T((x0 + 1.9, st_y[0], x0 + 3.1, st_y[1]))),
                                                 "z0": 0.0, "z1": PLINTH, "dir": "N" if bar == "S" else "S"})
                    outer_y = gr[1] if bar == "S" else gr[3]
                    p.landscape["walls"].append({"points": [[gr[0], outer_y], [gr[2], outer_y]], "h": 1.5, "t": 0.25,
                                                 "material": "plaster"})
                    for xw in (gr[0], gr[2]):
                        p.landscape["walls"].append({"points": [[xw, gr[1]], [xw, gr[3]]], "h": 1.5, "t": 0.25,
                                                     "material": "plaster"})
        # Core and bridges
        R(bid, lvl, f"{bid}.{lvl}.bridge_s", "Open bridge", T((25, 9, 31, 15.4)), kind="gallery")
        R(bid, lvl, f"{bid}.{lvl}.bridge_n", "Open bridge", T((25, 25.4, 31, 31.8)), kind="gallery")
        if lvl == "L0":
            R(bid, lvl, f"{bid}.L0.core", "Stair, lift + pantry", T((25, 15.4, 31, 25.4)), kind="circulation",
              programme="circulation_cores",
              facade={side("W"): "solid", side("E"): "door_c", "N": "solid", "S": "solid"})
            core_door_x = round((T((29.65, 0, 29.65, 0))[0]), 3)
            p.door(f"{bid}.L0.core", "S", core_door_x, 1.8, "glazed_door")
            p.door(f"{bid}.L0.core", "N", core_door_x, 1.8, "glazed_door")
            p.door(f"{bid}.L0.core", side("W"), round(oy + 16.3, 3), 1.5, "glazed_door")
            p.door(f"{bid}.L0.core", side("W"), round(oy + 19.6, 3), 1.4, "window", sill=0.9, head=2.4)
        else:
            R(bid, lvl, f"{bid}.L1.stair", "Stair", T((25, 15.4, 28.3, 22.0)), kind="circulation",
              programme="circulation_cores", facade={side("W"): "window1", "S": "solid"})
            R(bid, lvl, f"{bid}.L1.landing", "Lift lobby + pantry", T((28.3, 15.4, 31, 25.4)), kind="circulation",
              programme="circulation_cores", facade={side("E"): "window1", "N": "door_c", "S": "door_c"})
            R(bid, lvl, f"{bid}.L1.pantry", "Housekeeping alcove", T((25, 22.0, 28.3, 25.4)), kind="circulation",
              programme="circulation_cores", facade={side("W"): "solid", "N": "window1"})
            p.link(f"{bid}.L1.stair", f"{bid}.L1.landing", "open")
            p.link(f"{bid}.L1.stair", f"{bid}.L1.pantry", "open")
            p.link(f"{bid}.L1.landing", f"{bid}.L1.pantry", "open")
            sx, sy = T((30.65, 17.5, 30.65, 17.5))[:2]
            b["furniture"].append({"room": f"{bid}.L1.landing", "level": "L1",
                                   "items": [{"name": "shelving", "x": round(sx, 3), "y": round(sy, 3),
                                              "z": z1, "rot": 90}]})

    # Char bagh court garden
    court = T((0, 11.4, 25, 29.4))
    L = p.landscape
    L["paving"].append({"rect": list(court), "material": "kota"})
    for r in ((0.8, 12.2, 12.0, 19.9), (13.0, 12.2, 24.2, 19.9), (0.8, 20.9, 12.0, 28.6), (13.0, 20.9, 24.2, 28.6)):
        L["lawns"].append({"rect": list(T(r)), "kind": "court"})
    for r, open_sides, kind in (
        ((0.8, 20.05, 11.5, 20.75), [side("E")], "channel"),
        ((13.5, 20.05, 24.2, 20.75), [side("W")], "channel"),
        ((12.15, 12.2, 12.85, 19.4), ["N"], "channel"),
        ((12.15, 21.4, 12.85, 28.6), ["S"], "channel"),
        ((11.5, 19.4, 13.5, 21.4), [], "channel_basin"),
    ):
        L["water"].append({"rect": list(T(r)), "depth": 0.3, "kind": kind, "open": open_sides})
    for (u, v) in ((6.4, 16.0), (18.6, 16.0), (6.4, 24.8), (18.6, 24.8)):
        x, y, _, _ = T((u, v, u, v))
        L["trees"].append({"x": x, "y": y, "type": "amaltas"})


def landscape(p):
    L = p.landscape
    # Boundary wall with main and service gates.
    L["walls"] += [
        {"points": [[0, 0], [23, 0]], "h": 2.4, "t": 0.45, "material": "sandstone"},
        {"points": [[29, 0], [117, 0], [117, 3]], "h": 2.4, "t": 0.45, "material": "sandstone"},
        {"points": [[143, 3], [143, 0], [260, 0], [260, 200], [0, 200], [0, 0]], "h": 2.4, "t": 0.45,
         "material": "sandstone"},
    ]
    # Vehicular
    L["roads"] += [
        {"rect": [126.25, 0, 133.75, 42], "name": "Entry avenue"},
        {"rect": [108, 42, 152, 50], "name": "Arrival loop"},
        {"rect": [108, 58, 152, 66], "name": "Drop-off lane"},
        {"rect": [108, 50, 118, 58], "name": "Arrival loop"},
        {"rect": [142, 50, 152, 58], "name": "Arrival loop"},
        {"rect": [133.75, 19, 175, 25], "name": "Parking access"},
        {"rect": [175, 19, 231, 25], "name": "Parking aisle"},
        {"rect": [175, 38, 231, 44], "name": "Parking aisle"},
        {"rect": [225, 25, 231, 38], "name": "Parking aisle"},
        {"rect": [23, 0, 29, 30], "name": "Service road"},
        {"rect": [23, 30, 60, 45], "name": "Service yard", "service": True},
    ]
    L["fire_lanes"] += [
        {"points": [[29, 22], [6, 22], [6, 188.2], [254, 188.2], [254, 22], [231, 22]], "w": 4.5},
    ]
    for row_y, facing in ((14, "N"), (25, "S"), (33, "N"), (44, "S")):
        for i in range(20):
            x = 175 + 2.5 * i
            L["parking_bays"].append({"rect": [x, row_y, x + 2.5, row_y + 5]})
            if (i * 7 + row_y) % 5 in (0, 2):
                L["furniture"].append({"name": "car", "x": x + 1.25, "y": row_y + 2.5, "z": 0.0,
                                       "rot": 0 if facing == "N" else 180})
    L["lawns"].append({"rect": [175, 30, 225, 33], "kind": "verge"})
    # Arrival
    L["lawns"].append({"rect": [118, 50, 142, 58], "kind": "island"})
    L["fountains"].append({"x": 130, "y": 54, "r": 3.2})
    L["paving"] += [
        {"rect": [117, 66, 143, 72.3], "material": "sandstone"},
        {"rect": [74, 56, 104, 64], "material": "sandstone", "name": "Event forecourt"},
        {"rect": [104, 56, 108, 66], "material": "sandstone"},
        {"rect": [112, 95.6, 148, 133.4], "material": "kota", "name": "Water court"},
        {"rect": [74, 129, 108, 131], "material": "kota"},
        {"rect": [14, 46, 38, 56], "material": "concrete", "name": "Utility yard"},
        {"rect": [50, 55, 60, 110], "material": "concrete", "name": "Service court"},
    ]
    L["walls"].append({"points": [[14, 46], [14, 56], [38, 56], [38, 46]], "h": 2.4, "t": 0.3,
                       "material": "plaster"})
    for x in (17, 22, 27, 32):
        L["furniture"].append({"name": "equipment", "x": x + 1.5, "y": 51, "z": 0.0, "rot": 0})
    L["lawns"].append({"rect": [72, 46, 104, 56], "kind": "event_lawn"})
    L["hedges"].append({"points": [[71.5, 46], [71.5, 93]], "h": 1.6, "w": 1.0})
    # Water
    L["water"] += [
        {"rect": [122, 98, 138, 125.6], "depth": 0.4, "kind": "reflecting_pool"},
        {"rect": [117, 148, 153, 160], "depth": 1.4, "kind": "pool", "z": 1.2},
        {"rect": [117, 160.3, 153, 161.5], "depth": 0.3, "kind": "infinity_trough", "z": 1.2},
        {"rect": [155, 77, 177, 99], "depth": 0.9, "kind": "lotus_pond"},
        {"rect": [16, 166, 46, 181], "depth": 0.8, "kind": "recharge_pond"},
    ]
    L["chhatris"].append({"x": 130, "y": 128.5, "z": 0.0, "size": 4.0, "plinth": 0.45})
    # Raised pool terrace reached by broad steps from the water court (the plaza in the reference image)
    L["terraces"].append({"rect": [108, 133.4, 162, 172], "h": 1.2, "material": "teak_deck",
                          "name": "Pool terrace"})
    L["steps"] += [
        {"rect": [112, 131.0, 148, 133.4], "z0": 0.0, "z1": 1.2, "dir": "N"},
        {"rect": [105.6, 160.2, 108, 164.6], "z0": 0.0, "z1": 1.2, "dir": "E"},
        {"rect": [162, 160.2, 164.4, 164.6], "z0": 0.0, "z1": 1.2, "dir": "W"},
    ]
    # Lotus pond east of the lobby with a boardwalk and a gazebo over the water
    L["decks"] += [{"rect": [150.5, 85.0, 160.0, 87.4], "z": 0.45}, {"rect": [160, 82, 168, 90], "z": 0.45}]
    L["gazebos"].append({"rect": [160.6, 82.6, 167.4, 89.4], "z": 0.45, "h": 2.7, "pitch": 35})
    L["furniture"].append({"name": "daybed", "x": 164.0, "y": 86.0, "z": 0.45, "rot": 0})
    for i in range(13):
        x = 118.7 + 2.6 * i
        L["furniture"].append({"name": "sun_lounger", "x": x, "y": 144.2, "z": 1.2, "rot": 0})
    for x in (122, 130.5, 139, 147.5):
        L["furniture"].append({"name": "umbrella", "x": x, "y": 141.0, "z": 1.2, "rot": 0})
    for r in ((110, 135, 114, 139), (156, 135, 160, 139), (110, 165, 114, 169), (156, 165, 160, 169)):
        L["gazebos"].append({"rect": list(r), "z": 1.2, "h": 2.6, "pitch": 35})
        L["furniture"].append({"name": "daybed", "x": (r[0] + r[2]) / 2, "y": (r[1] + r[3]) / 2, "z": 1.2,
                               "rot": 90})
    for y in (100.5, 106.5):
        for x in (113.8, 116.4):
            L["furniture"].append({"name": "table2", "x": x, "y": y, "z": 0.0, "rot": 90})
        L["furniture"].append({"name": "umbrella", "x": 115.1, "y": y, "z": 0.0, "rot": 0})
    for y in (103, 113, 123):
        for x in (120.2, 139.8):
            L["furniture"].append({"name": "bench", "x": x, "y": y, "z": 0.0, "rot": 90 if x < 130 else 270})
    # Reserve for the unprogrammed spa
    L["reserves"].append({"rect": [180, 72, 235, 108], "name": "Reserved: spa & wellness pavilion (not in programme)"})
    # Guest paths (2.4 m) and service track (3 m)
    guest = [
        [(108, 162.4), (89, 162.4)],
        [(162, 162.4), (171, 162.4)],
        [(45, 138.4), (56, 138.4), (56, 162.4), (58, 162.4)],
        [(74, 132.2), (56, 132.2), (56, 138.4)],
        [(202, 162.4), (205, 162.4), (205, 138.4), (215, 138.4)],
        [(148, 113), (205, 113), (205, 138.4)],
    ]
    for pts in guest:
        L["paths"].append({"points": [list(q) for q in pts], "w": 2.4})
    service = [
        [(45, 110), (45, 113), (49, 113), (49, 188.2)],
        [(49, 130.2), (45, 130.2)],
        [(86, 188.2), (86, 173.8)],
        [(174, 188.2), (174, 173.8)],
        [(218, 188.2), (218, 149.8)],
    ]
    for pts in service:
        L["service_paths"].append({"points": [list(q) for q in pts], "w": 3.0})


def trees_and_lights(p):
    L = p.landscape
    T = L["trees"]
    for y in (14, 20, 26, 32, 38):
        T += [{"x": 123.6, "y": y, "type": "neem"}, {"x": 136.4, "y": y, "type": "neem"}]
    T += [{"x": 121, "y": 51.6, "type": "palm"}, {"x": 139, "y": 51.6, "type": "palm"}]
    T += [{"x": 178 + 7.5 * i, "y": 31.5, "type": "khejri"} for i in range(7)]
    T += [{"x": 178 + 9 * i, "y": 10.5, "type": "neem"} for i in range(6)]
    T += [{"x": 178 + 9 * i, "y": 52.5, "type": "neem"} for i in range(6)]
    for y in (102, 110, 118):
        T += [{"x": 119.3, "y": y, "type": "amaltas"}, {"x": 140.7, "y": y, "type": "amaltas"}]
    for x, y in ((110, 146), (110, 156), (160, 146), (160, 156), (112, 170), (158, 170)):
        T.append({"x": x, "y": y, "type": "palm", "z": 1.2})
    T += [{"x": x, "y": y, "type": "palm"} for x, y in ((153.6, 75.4), (178.6, 76.0), (153.4, 100.6),
                                                       (178.4, 100.2), (166.0, 101.0))]
    for x in range(186, 232, 8):
        for y in range(78, 106, 8):
            T.append({"x": x, "y": y, "type": "orchard"})
    # Perimeter woodland belt
    belt = [(x, 5.5) for x in range(8, 116, 11)] + [(x, 5.5) for x in range(150, 256, 11)]
    belt += [(x, 194.5) for x in range(8, 256, 11)]
    belt += [(11.0, y) for y in range(30, 186, 11)] + [(249.0, y) for y in range(30, 186, 11)]
    kinds = ("neem", "khejri", "peepal")
    for i, (x, y) in enumerate(belt):
        T.append({"x": x, "y": y, "type": kinds[i % 3]})
    for y in range(60, 112, 10):
        T.append({"x": 34.5, "y": y, "type": "neem"})
    T += [{"x": x, "y": 49, "type": "khejri"} for x in (78, 88, 98)]
    T += [{"x": 64, "y": y, "type": "neem"} for y in (135, 147, 159)]
    T += [{"x": 196, "y": y, "type": "peepal"} for y in (122, 132)]

    # Shrub planting: building edges, arrival island, court gardens, event lawn and pond.
    def edge_points(rect, step, sides="NSEW"):
        x0, y0, x1, y1 = rect
        pts = []
        if "S" in sides or "N" in sides:
            n = max(1, int((x1 - x0) // step))
            for i in range(n + 1):
                x = x0 + (x1 - x0) * i / n
                if "S" in sides:
                    pts.append((x, y0))
                if "N" in sides:
                    pts.append((x, y1))
        if "W" in sides or "E" in sides:
            n = max(1, int((y1 - y0) // step))
            for i in range(1, n):
                y = y0 + (y1 - y0) * i / n
                if "W" in sides:
                    pts.append((x0, y))
                if "E" in sides:
                    pts.append((x1, y))
        return pts

    shrubs = [pt for pt in edge_points((118.8, 50.8, 141.2, 57.2), 2.4) if not 127.5 <= pt[0] <= 132.5]
    shrubs += [pt for pt in edge_points((107.5, 71.5, 152.5, 97.0), 3.0, "SWE") if not 115 < pt[0] < 145]
    shrubs += edge_points((72.5, 46.6, 103.5, 55.4), 2.6, "S")
    shrubs += edge_points((153.6, 75.6, 178.4, 100.4), 2.8)
    for lw in L["lawns"]:
        if lw["kind"] == "court":
            x0, y0, x1, y1 = lw["rect"]
            shrubs += edge_points((x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 0.5), 2.2, "NS")
    for x, y in shrubs:
        T.append({"x": round(x, 2), "y": round(y, 2), "type": "shrub"})

    blocked = []
    for b in p.buildings.values():
        blocked += [grow(tuple(r), 1.5) for r in b["plinths"]]
        blocked += [grow(tuple(r["rect"]), 0.5) for r in b["roofs"]]
    blocked += [tuple(r["rect"]) for r in L["roads"]]
    blocked += [grow(tuple(w["rect"]), 0.8) for w in L["water"]]
    for fl in L["fire_lanes"]:
        blocked += rects_from_polyline(fl["points"], fl["w"])
    for path in L["paths"] + L["service_paths"]:
        blocked += rects_from_polyline(path["points"], path["w"])
    blocked += [tuple(t["rect"]) for t in L["terraces"]] + [grow(tuple(d["rect"]), 0.6) for d in L["decks"]]
    blocked += [grow(tuple(s["rect"]), 0.4) for s in L["steps"]]
    kept = []
    for t in T:
        pt = (t["x"] - 0.01, t["y"] - 0.01, t["x"] + 0.01, t["y"] + 0.01)
        if "z" in t or not any(overlaps(pt, r) for r in blocked):
            kept.append(t)
    L["trees"] = kept

    lights = L["lights"]
    for y in range(12, 42, 6):
        lights += [{"x": 125.6, "y": y + 3, "type": "lantern_post"}, {"x": 134.4, "y": y + 3, "type": "lantern_post"}]
    for x in range(110, 152, 8):
        lights.append({"x": x, "y": 41.2, "type": "lantern_post"})
    for path in L["paths"]:
        pts = path["points"]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            length = math.hypot(xb - xa, yb - ya)
            n = int(length // 9)
            for i in range(1, n + 1):
                t = i / (n + 1)
                x, y = xa + (xb - xa) * t, ya + (yb - ya) * t
                dx, dy = (0, 1.6) if abs(ya - yb) < 1e-6 else (1.6, 0)
                lights.append({"x": round(x + dx, 2), "y": round(y + dy, 2), "type": "bollard"})
    for x in (113, 147):
        for y in range(98, 132, 6):
            lights.append({"x": x, "y": y, "type": "bollard"})


# ---------------------------------------------------------------------------------
# Scenes
# ---------------------------------------------------------------------------------

SCENES = [
    {"name": "01 Aerial master plan", "eye": [130, 100, 600], "target": [130, 100, 0], "up": [0, 1, 0],
     "ortho": True, "height": 215, "hide": []},
    {"name": "02 Main arrival", "eye": [130.0, 20.0, 1.7], "target": [130.0, 80.0, 6.0], "fov": 55, "hide": []},
    {"name": "03 Ground floor axonometric", "eye": [20, -15, 150], "target": [112, 108, 0], "ortho": True,
     "height": 105, "hide": ["Roofs", "Level 1 - First floor", "Lighting"]},
    {"name": "04 First floor axonometric", "eye": [20, -15, 150], "target": [112, 108, 0], "ortho": True,
     "height": 105, "hide": ["Roofs", "Lighting"]},
    {"name": "05 Guestroom wing", "eye": [236.0, 104.0, 6.5], "target": [222.0, 124.0, 4.5], "fov": 60, "hide": []},
    {"name": "06 Lobby and reception", "eye": [137.5, 77.2, 2.3], "target": [117.0, 90.0, 3.8], "fov": 72,
     "hide": []},
    {"name": "07 Restaurant", "eye": [107.0, 114.8, 2.3], "target": [92.0, 127.0, 1.9], "fov": 70, "hide": []},
    {"name": "08 Swimming pool and landscape", "eye": [97.0, 138.0, 10.0], "target": [138.0, 157.0, 0.0],
     "fov": 60, "hide": []},
    {"name": "09 Water court", "eye": [130.0, 96.2, 2.3], "target": [130.0, 135.0, 2.6], "fov": 62, "hide": []},
    {"name": "10 Overall exterior perspective", "eye": [300, -70, 120], "target": [130, 105, 0], "fov": 45,
     "hide": []},
    {"name": "11 Guest court garden", "eye": [199.5, 162.4, 1.75], "target": [174.0, 162.4, 3.2], "fov": 65,
     "hide": []},
    {"name": "12 Guestroom interior", "eye": [191.6, 176.7, 5.75], "target": [188.0, 181.3, 5.0], "fov": 75,
     "hide": []},
    {"name": "13 Rooftop restaurant", "eye": [107.0, 108.0, 6.45], "target": [92.0, 121.0, 5.6], "fov": 72,
     "hide": []},
    {"name": "14 Event forecourt", "eye": [105.5, 56.5, 1.75], "target": [84.0, 66.0, 4.5], "fov": 62, "hide": []},
    {"name": "15 Lotus pond and gazebo", "eye": [172.0, 70.5, 2.2], "target": [158.0, 89.0, 2.8], "fov": 62,
     "hide": []},
    {"name": "16 Aerial from the south-west", "eye": [62.0, 22.0, 62.0], "target": [128.0, 102.0, 0.0], "fov": 52,
     "hide": []},
]


# ---------------------------------------------------------------------------------

def build():
    p = Plan()
    arrival_pavilion(p)
    dining_pavilion(p)
    event_hall(p)
    back_of_house(p)
    gateway(p)
    for cid, ox, oy, side in (("C1", 14, 118, "east"), ("C2", 58, 142, "east"),
                              ("C3", 171, 142, "west"), ("C4", 215, 118, "west")):
        guest_court(p, cid, ox, oy, side)
    landscape(p)
    compute_walls(p)
    compute_open_edges(p)
    trees_and_lights(p)
    swings = door_swings(p)
    dropped = 0
    for r in p.rooms:
        items = fit_room(r)
        if not (r["fit"] or "").startswith(("guest_", "wc_")):
            keep = [it for it in items if not blocks_door(it, swings.get((r["building"], r["level"]), []))]
            dropped += len(items) - len(keep)
            items = keep
        z = p.buildings[r["building"]]["levels"][r["level"]]["z"]
        for it in items:
            it["z"] = round(z + it.get("z", 0.0), 3)
        p.buildings[r["building"]]["furniture"].append({"room": r["id"], "level": r["level"], "items": items})
    if dropped:
        print(f"kept {dropped} fixtures out of door swings")
    return p


def door_swings(p):
    """Rectangles swept by every hinged door leaf, per building level."""
    out = {}
    for b in p.buildings.values():
        for w in b["walls"]:
            for o in w["openings"]:
                if "swing" not in o or o["width"] >= 2.0:
                    continue
                s = o["swing"]
                leaf = o["width"] if o["width"] <= 1.25 else o["width"] / 2
                near = w["c"] + s * w["t"] / 2
                lo, hi = sorted((near, near + s * leaf))
                a0, a1 = o["at"] - o["width"] / 2, o["at"] + o["width"] / 2
                rect = (a0, lo, a1, hi) if w["axis"] == "x" else (lo, a0, hi, a1)
                out.setdefault((b["id"], w["level"]), []).append(rect)
    return out


def blocks_door(item, rects):
    w, d, _ = CATALOGUE[item["name"]]
    rad = math.radians(item["rot"])
    hw = (abs(w * math.cos(rad)) + abs(d * math.sin(rad))) / 2
    hd = (abs(w * math.sin(rad)) + abs(d * math.cos(rad))) / 2
    box_ = (item["x"] - hw, item["y"] - hd, item["x"] + hw, item["y"] + hd)
    for r in rects:
        ox = min(box_[2], r[2]) - max(box_[0], r[0])
        oy = min(box_[3], r[3]) - max(box_[1], r[1])
        if ox > 0.05 and oy > 0.05:
            return True
    return False


def main():
    p = build()
    data = {
        "project": "cocoverseN hill heritage resort",
        "units": "m",
        "site": {"width": SITE_W, "depth": SITE_D, "setback": 12.0, "plinth": PLINTH,
                 "location": {"name": "Aravalli foothills, Rajasthan (assumed)", "lat": 24.58, "lon": 73.71,
                              "tz": 5.5}},
        "catalogue": {k: list(v) for k, v in CATALOGUE.items()},
        "buildings": list(p.buildings.values()),
        "rooms": p.rooms,
        "landscape": p.landscape,
        "scenes": SCENES,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1), encoding="utf-8")
    n_rooms = sum(1 for r in p.rooms if r["fit"] == "guest_bed")
    n_walls = sum(len(b["walls"]) for b in p.buildings.values())
    print(f"wrote {OUT.relative_to(ROOT)}: {len(p.buildings)} buildings, {len(p.rooms)} spaces, "
          f"{n_rooms} guest rooms, {n_walls} wall segments, {len(p.landscape['trees'])} trees")


if __name__ == "__main__":
    main()
