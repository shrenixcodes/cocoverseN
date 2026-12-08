"""Furniture catalogue and room fit-out rules.

Each catalogue entry gives the plan footprint (w along local x, d along local y)
and height in metres. The SketchUp builder has one component definition per
entry with the same footprint, so plans and the 3D model agree.

Local frame: the item's "front" faces local +y; rotation is degrees CCW.
"""

from __future__ import annotations

import math

CATALOGUE = {
    # Guest room
    "bed_king": (2.0, 2.2, 0.6),
    "nightstand": (0.5, 0.45, 0.55),
    "wardrobe": (1.8, 0.6, 2.4),
    "desk": (1.4, 0.6, 0.75),
    "lounge_chair": (0.8, 0.85, 0.8),
    "side_table": (0.5, 0.5, 0.5),
    "wc": (0.4, 0.7, 0.8),
    "vanity": (1.4, 0.55, 0.85),
    "shower": (1.0, 1.2, 2.1),
    "bathtub": (0.8, 1.7, 0.6),
    "daybed": (2.0, 1.0, 0.45),
    "bistro_set": (0.7, 1.8, 0.75),
    # Public
    "table4": (2.2, 2.2, 0.75),
    "table2": (0.8, 2.0, 0.75),
    "round10": (3.0, 3.0, 0.75),
    "cocktail": (0.7, 0.7, 1.1),
    "lounge_set": (3.4, 3.2, 0.8),
    "feature_table": (2.4, 2.4, 0.9),
    "reception_desk": (4.0, 0.9, 1.1),
    "concierge_desk": (1.8, 0.8, 1.05),
    "bar_counter": (5.0, 0.8, 1.1),
    "bar_stool": (0.45, 0.45, 0.75),
    "buffet_counter": (4.0, 0.9, 0.9),
    "boardroom": (6.0, 3.0, 0.75),
    "stage": (6.0, 3.0, 0.6),
    "wc_cubicle": (1.0, 1.6, 2.1),
    "basin_counter": (3.0, 0.6, 0.85),
    "basin_pair": (1.5, 0.55, 0.85),
    "urinal": (0.45, 0.4, 0.6),
    "wc_accessible": (2.0, 2.2, 2.1),
    "kitchen_sink": (1.8, 0.7, 0.9),
    # Back-of-house
    "kitchen_counter": (3.0, 0.75, 0.9),
    "kitchen_range": (1.8, 0.9, 0.9),
    "kitchen_island": (3.6, 1.2, 0.9),
    "shelving": (2.4, 0.6, 2.2),
    "washer": (1.0, 1.0, 1.4),
    "workbench": (2.4, 0.8, 0.9),
    "office_desk": (1.6, 0.8, 0.75),
    # Landscape
    "sun_lounger": (0.7, 2.0, 0.4),
    "umbrella": (2.7, 2.7, 2.6),
    "bench": (1.8, 0.5, 0.45),
    "bollard": (0.2, 0.2, 0.9),
    "lantern_post": (0.3, 0.3, 3.5),
    "car": (1.8, 4.5, 1.5),
    "equipment": (3.0, 2.0, 2.2),
}

FRONT_ROT = {"N": 0, "W": 90, "S": 180, "E": 270}


def place(items, rect, front, u, v, name, rot=0, z=0.0, **meta):
    """Place an item in a room frame.

    front: the direction the room "looks" (N/S/E/W). u runs along the back wall
    (to the right when facing front), v runs from the back wall toward the front.
    """
    x0, y0, x1, y1 = rect
    base = FRONT_ROT[front]
    if front in ("N", "S"):
        width, depth = x1 - x0, y1 - y0
    else:
        width, depth = y1 - y0, x1 - x0
    lu, lv = u - width / 2, v - depth / 2
    t = math.radians(base)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    x = cx + lu * math.cos(t) - lv * math.sin(t)
    y = cy + lu * math.sin(t) + lv * math.cos(t)
    items.append({"name": name, "x": round(x, 3), "y": round(y, 3), "z": z,
                  "rot": (base + rot) % 360, **meta})


def grid(rect, cell_w, cell_d, margin=1.0):
    """Centres of a regular grid of cells that fits inside rect with a margin."""
    x0, y0, x1, y1 = rect
    w, d = x1 - x0 - 2 * margin, y1 - y0 - 2 * margin
    nx, ny = max(1, int(w // cell_w)), max(1, int(d // cell_d))
    sx, sy = w / nx, d / ny
    return [(x0 + margin + sx * (i + 0.5), y0 + margin + sy * (j + 0.5))
            for i in range(nx) for j in range(ny)]


def along(rect, front, name, spacing, v, start=0.0, rot=0):
    """Repeat an item along the back wall of a room."""
    x0, y0, x1, y1 = rect
    width = (x1 - x0) if front in ("N", "S") else (y1 - y0)
    items = []
    n = max(1, int((width - start) // spacing))
    pad = (width - start - n * spacing) / 2
    for i in range(n):
        place(items, rect, front, start + pad + spacing * (i + 0.5), v, name, rot)
    return items


def fit_room(room):
    """Return furniture placements for a room according to its fit type."""
    fit = room.get("fit")
    rect = room["rect"]
    front = room.get("front", "N")
    items = []
    x0, y0, x1, y1 = rect
    width = (x1 - x0) if front in ("N", "S") else (y1 - y0)
    depth = (y1 - y0) if front in ("N", "S") else (x1 - x0)

    if fit == "guest_bed":
        mid = width / 2
        place(items, rect, front, mid, 1.1, "bed_king")
        place(items, rect, front, mid - 1.35, 0.25, "nightstand")
        place(items, rect, front, mid + 1.35, 0.25, "nightstand")
        place(items, rect, front, 0.9, depth - 1.1, "lounge_chair", rot=-25)
        place(items, rect, front, 1.75, depth - 0.75, "side_table")
        place(items, rect, front, width - 0.35, 3.0, "desk", rot=90)
    elif fit in ("guest_bath_l", "guest_bath_r"):
        # The door from the entry is on the u = width side (_r) or the u = 0 side (_l):
        # the shower goes to the far end, the WC on the back wall, the vanity on the bedroom wall.
        flip = (lambda u: width - u) if fit == "guest_bath_l" else (lambda u: u)
        place(items, rect, front, flip(0.6), depth / 2, "shower")
        place(items, rect, front, flip(1.4), 0.35, "wc")
        place(items, rect, front, flip(1.9), depth - 0.3, "vanity", rot=180)
    elif fit == "guest_entry_l":
        place(items, rect, front, 0.3, 1.3, "wardrobe", rot=-90)
    elif fit == "guest_entry_r":
        place(items, rect, front, width - 0.3, 1.3, "wardrobe", rot=90)
    elif fit == "balcony":
        place(items, rect, front, width / 2, depth / 2, "bistro_set", rot=90)
    elif fit == "garden":
        place(items, rect, front, width / 2, depth / 2, "daybed")
    elif fit in ("dining", "dining_fine", "staff_dining", "terrace_dining"):
        cell = {"dining": 2.9, "dining_fine": 3.3, "staff_dining": 2.6, "terrace_dining": 3.4}[fit]
        pts = grid(rect, cell, cell, margin=1.0)
        for cx, cy in pts:
            items.append({"name": "table4", "x": round(cx, 3), "y": round(cy, 3), "z": 0.0, "rot": 0})
        if fit == "terrace_dining":
            xs = sorted({p[0] for p in pts})
            ys = sorted({p[1] for p in pts})
            for i in range(0, len(xs) - 1, 2):
                for j in range(0, len(ys) - 1, 2):
                    items.append({"name": "umbrella", "x": round((xs[i] + xs[i + 1]) / 2, 3),
                                  "y": round((ys[j] + ys[j + 1]) / 2, 3), "z": 0.0, "rot": 0})
    elif fit == "cafe":
        for cx, cy in grid(rect, 2.2, 2.6, margin=0.9):
            items.append({"name": "table2", "x": round(cx, 3), "y": round(cy, 3), "z": 0.0, "rot": 90})
    elif fit in ("lounge", "lobby_lounge"):
        for cx, cy in grid(rect, 4.6, 4.4, margin=0.9):
            items.append({"name": "lounge_set", "x": round(cx, 3), "y": round(cy, 3), "z": 0.0, "rot": 0})
    elif fit == "lobby":
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        items.append({"name": "feature_table", "x": cx, "y": cy, "z": 0.0, "rot": 0})
        items.append({"name": "lounge_set", "x": cx - 5.5, "y": cy + 1.0, "z": 0.0, "rot": 270})
        items.append({"name": "lounge_set", "x": cx + 5.5, "y": cy + 1.0, "z": 0.0, "rot": 90})
    elif fit == "reception":
        place(items, rect, front, width / 2, depth - 1.4, "reception_desk")
        place(items, rect, front, width / 2, 0.3, "shelving")
    elif fit in ("concierge", "bell"):
        place(items, rect, front, width / 2, depth - 1.2, "concierge_desk")
    elif fit in ("luggage", "stores", "linen", "housekeeping"):
        for i, (cx, cy) in enumerate(grid(rect, 2.8, 2.2, margin=0.9)):
            items.append({"name": "shelving", "x": round(cx, 3), "y": round(cy, 3), "z": 0.0, "rot": 0})
    elif fit == "office":
        for cx, cy in grid(rect, 3.0, 3.0, margin=1.0):
            items.append({"name": "office_desk", "x": round(cx, 3), "y": round(cy, 3), "z": 0.0, "rot": 0})
    elif fit == "toilets":
        items += along(rect, front, "wc_cubicle", 1.1, 0.8)
        place(items, rect, front, width / 2, depth - 0.4, "basin_counter", rot=180)
    elif fit in ("wc_ladies", "wc_gents") and depth >= 2.2 * width:
        # Long, narrow WC: cubicles (and urinals) along one side wall, basins by the door.
        n = int((depth - 2.2) // 1.1)
        n_wc = n if fit == "wc_ladies" else max(1, (n + 1) // 2)
        for k in range(n_wc):
            place(items, rect, front, width - 0.8, depth - 0.55 - 1.1 * k, "wc_cubicle", rot=90)
        if fit == "wc_gents":
            v = depth - 1.1 * n_wc - 0.5
            while v > 2.4:
                place(items, rect, front, width - 0.2, v, "urinal", rot=90)
                v -= 0.8
        place(items, rect, front, 0.3, 1.8, "basin_pair", rot=-90)
    elif fit in ("wc_ladies", "wc_gents"):
        # Cubicles against the far wall, urinals beside them in the Gents, basins near the door.
        u = width
        if width >= 4.4:
            place(items, rect, front, u - 1.0, depth - 1.1, "wc_accessible", rot=180)
            u -= 2.0
        n = int((u - 0.2) // 1.1)
        n_wc = n if fit == "wc_ladies" else max(1, (n + 1) // 2)
        for k in range(n_wc):
            place(items, rect, front, u - 0.55 - 1.1 * k, depth - 0.8, "wc_cubicle", rot=180)
        if fit == "wc_gents":
            free = u - 1.1 * n_wc - 0.3
            for k in range(int(free // 0.8)):
                place(items, rect, front, 0.5 + 0.8 * k, depth - 0.2, "urinal", rot=180)
        place(items, rect, front, width - 0.9, 0.3, "basin_pair")
    elif fit == "kitchen":
        narrow = width < 6.0
        place(items, rect, front, width - (0.95 if narrow else 1.3), depth - 0.35, "kitchen_sink", rot=180)
        items += along(rect, front, "kitchen_counter", 3.2, 0.4)
        n_islands = max(1, int((width - 2) // 5))
        for i in range(n_islands):
            u = (width / n_islands) * (i + 0.5)
            place(items, rect, front, u, depth / 2, "kitchen_island")
        place(items, rect, front, 0.95 if narrow else width / 2, depth - 0.5, "kitchen_range", rot=180)
    elif fit == "buffet":
        place(items, rect, front, width / 2, depth / 2, "buffet_counter")
    elif fit == "bar":
        place(items, rect, front, width / 2, 1.0, "bar_counter")
        for k in range(7):
            place(items, rect, front, width / 2 - 2.1 + 0.7 * k, 1.9, "bar_stool")
    elif fit == "banquet":
        place(items, rect, front, width / 2, 1.6, "stage")
        for cx, cy in grid((x0, y0, x1, y1 - 3.5) if front == "S" else (x0, y0 + 3.5, x1, y1) if front == "N" else rect,
                           3.6, 3.6, margin=1.2):
            items.append({"name": "round10", "x": round(cx, 3), "y": round(cy, 3), "z": 0.0, "rot": 0})
    elif fit == "prefunction":
        for cx, cy in grid(rect, 3.0, 3.0, margin=1.2):
            items.append({"name": "cocktail", "x": round(cx, 3), "y": round(cy, 3), "z": 0.0, "rot": 0})
    elif fit == "meeting":
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rot = 90 if (y1 - y0) > (x1 - x0) else 0
        items.append({"name": "boardroom", "x": cx, "y": cy, "z": 0.0, "rot": rot})
    elif fit == "laundry":
        items += along(rect, front, "washer", 1.3, 0.6)
        place(items, rect, front, width / 2, depth / 2 + 0.5, "workbench")
    elif fit == "workshop":
        items += along(rect, front, "workbench", 2.8, 0.5)
    elif fit == "plant":
        for cx, cy in grid(rect, 3.6, 3.0, margin=1.0):
            items.append({"name": "equipment", "x": round(cx, 3), "y": round(cy, 3), "z": 0.0, "rot": 0})
    return items
