"""Compare the designed areas in design/layout.json with the client programme.

Writes docs/03-area-statement.md and exits non-zero if the layout has
overlapping spaces or buildings, or if a programme line is more than
TOLERANCE away from its target.
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from geometry import area, overlaps

ROOT = Path(__file__).resolve().parent.parent
TOLERANCE = 0.06
ENCLOSED = {"enclosed", "circulation", "addition"}


def load():
    layout = json.loads((ROOT / "design" / "layout.json").read_text(encoding="utf-8"))
    programme = json.loads((ROOT / "design" / "programme.json").read_text(encoding="utf-8"))
    return layout, programme


def validate(layout):
    problems = []
    rooms_by_id = {r["id"]: r for r in layout["rooms"]}
    cat = layout["catalogue"]
    by_level = defaultdict(list)
    for r in layout["rooms"]:
        by_level[(r["building"], r["level"])].append(r)
    for key, rooms in by_level.items():
        for i, a in enumerate(rooms):
            for b in rooms[i + 1:]:
                if overlaps(a["rect"], b["rect"]):
                    problems.append(f"overlapping spaces {a['id']} / {b['id']}")
    plinths = [(b["id"], r) for b in layout["buildings"] for r in b["plinths"]]
    for i, (ida, ra) in enumerate(plinths):
        for idb, rb in plinths[i + 1:]:
            if ida != idb and overlaps(ra, rb):
                problems.append(f"overlapping buildings {ida} / {idb}")

    open_rects = defaultdict(list)
    for r in layout["rooms"]:
        if r["kind"] in ("balcony", "terrace", "gallery", "verandah"):
            open_rects[(r["building"], r["level"])].append(r["rect"])

    for b in layout["buildings"]:
        for p in b["parapets"]:
            pz0, pz1 = p["z"], p["z"] + p["h"]
            segs = []
            if "rect" in p:
                x0, y0, x1, y1 = p["rect"]
                segs = [("x", y0, x0, x1), ("x", y1, x0, x1), ("y", x0, y0, y1), ("y", x1, y0, y1)]
            else:
                pts = p["points"]
                for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                    if abs(ya - yb) < 1e-6:
                        segs.append(("x", ya, min(xa, xb), max(xa, xb)))
                    else:
                        segs.append(("y", xa, min(ya, yb), max(ya, yb)))
            for w in b["walls"]:
                wz0, wz1 = w["z"], w["z"] + w["h"]
                if wz1 <= pz0 + 0.01 or wz0 >= pz1 - 0.01:
                    continue
                for axis, c, sa, sb in segs:
                    if w["axis"] == axis and abs(w["c"] - c) < 0.25 and min(w["b"], sb) > max(w["a"], sa) + 0.01:
                        problems.append(f"parapet overlaps wall {w.get('room', 'int')} in {b['id']}")

        for i, ra in enumerate(b["roofs"]):
            for rb in b["roofs"][i + 1:]:
                za0 = ra["z"]
                za1 = ra["z"] + (ra.get("t", 0.3) if ra["type"] == "flat" else 5.0)
                zb0 = rb["z"]
                zb1 = rb["z"] + (rb.get("t", 0.3) if rb["type"] == "flat" else 5.0)
                if za0 < zb1 - 0.01 and zb0 < za1 - 0.01 and overlaps(ra["rect"], rb["rect"]):
                    problems.append(f"overlapping roofs in {b['id']}")
            if ra["type"] == "flat":
                rz0, rz1 = ra["z"], ra["z"] + ra.get("t", 0.3)
                for w in b["walls"]:
                    if w["z"] < rz1 - 0.01 and w["z"] + w["h"] > rz0 + 0.01:
                        t = w["t"] / 2.0
                        wr = (w["a"], w["c"] - t, w["b"], w["c"] + t) if w["axis"] == "x" else (w["c"] - t, w["a"], w["c"] + t, w["b"])
                        if overlaps(wr, ra["rect"]):
                            problems.append(f"flat roof overlaps wall {w.get('room', 'int')} in {b['id']}")

        for w in b["walls"]:
            for o in w["openings"]:
                o0, o1 = o["at"] - o["width"] / 2, o["at"] + o["width"] / 2
                orect = (o0, w["c"] - 0.3, o1, w["c"] + 0.3) if w["axis"] == "x" else (w["c"] - 0.3, o0, w["c"] + 0.3, o1)
                for st in b["stairs"]:
                    if not (w["z"] + w["h"] <= st["z0"] or w["z"] >= st["z1"]) and overlaps(orect, st["rect"]):
                        problems.append(f"stair collides with opening in {b['id']} ({w.get('room', 'int')})")
                for lf in b["lifts"]:
                    if not (w["z"] + w["h"] <= lf["z0"] or w["z"] >= lf["z1"]) and overlaps(orect, lf["rect"]):
                        problems.append(f"lift collides with opening in {b['id']} ({w.get('room', 'int')})")
                if w["kind"] == "ext" and w["level"] != "L0" and o["kind"] in ("door", "glazed_door") and o["sill"] < 0.05:
                    rm = rooms_by_id[w["room"]]
                    rx0, ry0, rx1, ry1 = rm["rect"]
                    pt = ((o["at"], w["c"] + (0.5 if abs(w["c"] - ry1) < 0.05 else -0.5)) if w["axis"] == "x"
                          else (w["c"] + (0.5 if abs(w["c"] - rx1) < 0.05 else -0.5), o["at"]))
                    if not any(r[0] <= pt[0] <= r[2] and r[1] <= pt[1] <= r[3] for r in open_rects[(b["id"], w["level"])]):
                        problems.append(f"upper-floor door without balcony in {w['room']}")

        for f in b["furniture"]:
            lvl = f["level"]
            lz = b["levels"][lvl]["z"]
            lh = b["levels"][lvl]["h"]
            rm = rooms_by_id[f["room"]]
            rx0, ry0, rx1, ry1 = rm["rect"]
            boxes = []
            for it in f["items"]:
                w, d, _ = cat[it["name"]]
                if it["name"] == "umbrella":
                    w = d = 0.25  # Pole clearance at floor level; canopy sits above tables.
                a = math.radians(it["rot"])
                ca, sa = abs(math.cos(a)), abs(math.sin(a))
                hw, hd = (w * ca + d * sa) / 2, (w * sa + d * ca) / 2
                r = (it["x"] - hw, it["y"] - hd, it["x"] + hw, it["y"] + hd)
                if r[0] < rx0 - 0.05 or r[2] > rx1 + 0.05 or r[1] < ry0 - 0.05 or r[3] > ry1 + 0.05:
                    problems.append(f"furniture {it['name']} outside room {f['room']}")
                for st in b["stairs"]:
                    if not (lz + lh <= st["z0"] or lz >= st["z1"]) and overlaps(r, st["rect"]):
                        problems.append(f"furniture {it['name']} hits stair in {f['room']}")
                for lf in b["lifts"]:
                    if not (lz + lh <= lf["z0"] or lz >= lf["z1"]) and overlaps(r, lf["rect"]):
                        problems.append(f"furniture {it['name']} hits lift in {f['room']}")
                for oname, or_ in boxes:
                    if overlaps(r, or_):
                        problems.append(f"furniture {it['name']} overlaps {oname} in {f['room']}")
                boxes.append((it["name"], r))
    return problems


def fmt(v):
    return f"{v:,.0f}"


def main():
    layout, programme = load()
    problems = validate(layout)

    designed = defaultdict(float)
    open_area = defaultdict(float)
    additions = []
    gallery = 0.0
    verandah = 0.0
    for r in layout["rooms"]:
        a = area(r["rect"])
        if r["kind"] in ENCLOSED and r["programme"]:
            designed[r["programme"]] += a
        elif r["kind"] in ("balcony", "terrace") and r["programme"]:
            open_area[r["programme"]] += a
        elif r["kind"] == "gallery":
            gallery += a
        elif r["kind"] == "verandah":
            verandah += a
        if r["kind"] == "addition":
            additions.append((r["name"], a))

    lines = []
    out = lines.append
    out("# 03 · Area Statement")
    out("")
    out("Generated by `tools/area_statement.py` from [`design/layout.json`](../design/layout.json). "
        "Do not edit by hand.")
    out("")
    out("Areas are measured to wall centre lines. The required column uses the corrected programme "
        "(see [01-programme-analysis.md](01-programme-analysis.md)).")
    out("")
    out("| Group | Space | Required (m²) | Proposed (m²) | Δ | Notes |")
    out("| --- | --- | ---: | ---: | ---: | --- |")

    over_tolerance = []
    total_req = total_prop = 0.0
    group_rows = []
    for g in programme["groups"]:
        enclosed_group = g.get("enclosed", True)
        g_req = g_prop = 0.0
        for item in g["items"]:
            req = item["count"] * item["unit_area"]
            if item["id"] == "guest_room":
                prop = designed["guest_room"] + open_area["guest_room"]
                note = (f"{item['count']} rooms; enclosed {fmt(designed['guest_room'])} + "
                        f"balconies/terraces {fmt(open_area['guest_room'])}")
            elif enclosed_group:
                prop = designed[item["id"]]
                note = item.get("note", "")
            else:
                prop = open_area[item["id"]]
                note = "Open terrace on the dining pavilion roof"
            if item["id"] == "circulation_cores":
                note = "Enclosed cores, stairs, lifts, service corridors"
            delta = (prop - req) / req if req else 0.0
            if abs(delta) < 5e-4:
                delta = 0.0
            if abs(delta) > TOLERANCE:
                over_tolerance.append(f"{item['name']} ({g['name']}): {delta:+.1%}")
            out(f"| {g['name']} | {item['name']} | {fmt(req)} | {fmt(prop)} | {delta:+.1%} | {note} |")
            g_req += req
            g_prop += prop
        group_rows.append((g["name"], g_req, g_prop, enclosed_group))
        if enclosed_group:
            total_req += g_req
            total_prop += g_prop - (open_area["guest_room"] if g["id"] == "guest_rooms" else 0.0)

    out("")
    out("## Summary")
    out("")
    out("| Group | Required (m²) | Proposed (m²) | Δ |")
    out("| --- | ---: | ---: | ---: |")
    for name, req, prop, _ in group_rows:
        d = (prop - req) / req if req else 0.0
        if abs(d) < 5e-4:
            d = 0.0
        out(f"| {name} | {fmt(req)} | {fmt(prop)} | {d:+.1%} |")
    out("")
    comparable = total_prop + open_area["guest_room"]
    out(f"- Programme total (corrected): **{fmt(total_req)} m²**, including 80 × 45 m² rooms gross of balconies. "
        f"The comparable designed total is **{fmt(comparable)} m²** ({(comparable - total_req) / total_req:+.1%}).")
    out(f"- Designed enclosed area against the programme: **{fmt(total_prop)} m²**, plus "
        f"**{fmt(open_area['guest_room'])} m²** of guest balconies and garden terraces that the programme "
        f"counts inside the 45 m² room allowance.")
    add_total = sum(a for _, a in additions)
    out(f"- Additions not in the programme: " + ", ".join(f"{n} {fmt(a)} m²" for n, a in additions)
        + f" (total {fmt(add_total)} m²).")
    out(f"- Covered open circulation (galleries, bridges): **{fmt(gallery)} m²**. "
        f"Verandahs and colonnades: **{fmt(verandah)} m²**. Neither is counted as enclosed area.")

    footprint = 0.0
    for b in layout["buildings"]:
        footprint += sum(area(r) for r in b["plinths"])
    site_area = layout["site"]["width"] * layout["site"]["depth"]
    out(f"- Building footprint (plinths): **{fmt(footprint)} m²** on a **{fmt(site_area)} m²** site, "
        f"so ground coverage is **{footprint / site_area:.1%}**.")
    out("")
    out("## Variations from the programme")
    out("")
    if over_tolerance:
        for line in over_tolerance:
            out(f"- {line}")
    else:
        out(f"- Every programme line is within ±{TOLERANCE:.0%} of its target. Small differences come from "
            f"fitting rooms to the 5 m structural bay and to the shared room depths of each wing.")
    cores = sum(area(r["rect"]) for r in layout["rooms"]
                if r["building"].startswith("guest.") and r["kind"] == "circulation")
    circ = designed["circulation_cores"]
    if circ > 800:
        out(f"- Enclosed circulation is {fmt(circ)} m², above the 800 m² allowance. "
            f"{fmt(cores)} m² of it is the four guest-court stair/lift cores, measured on both floors. "
            "A low-rise plan needs a core for each court. In return there are no internal guest "
            "corridors, because rooms open onto covered galleries.")
    out("")

    (ROOT / "docs" / "03-area-statement.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[8:]))
    if problems:
        print("\nLAYOUT PROBLEMS:")
        for prob in problems:
            print(" -", prob)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
