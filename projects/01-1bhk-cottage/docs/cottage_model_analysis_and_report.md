# 1 BHK Cottage Architectural Analysis, Verification & Missing-Information Report

**Primary Source of Truth:** [`COTTAGEFINAL.skp`](../model/COTTAGEFINAL.skp) (extracted directly via `SketchUpAPI.dll`)  
**Display Units:** `Meters` (documented at 1:1 in millimetres; levels in metres)  
**Geolocation & Orientation:** Latitude `30.3165 N`, Longitude `78.0322 E` (Dehradun, India), `NorthAngle = 0.0 deg` (`+Y` axis = True North)  
**Deliverables Generated (`projects/01-1bhk-cottage/cad/`):**
- AutoCAD 2018 DWG: [`1bhk_cottage_drawing_set.dwg`](../cad/1bhk_cottage_drawing_set.dwg)
- AutoCAD R2018 DXF: [`1bhk_cottage_drawing_set.dxf`](../cad/1bhk_cottage_drawing_set.dxf)
- Monochrome Plot Style: [`1bhk_cottage-mono.ctb`](../cad/1bhk_cottage-mono.ctb)
- Multi-Sheet A1 Vector PDF (`9` pages): [`1bhk_cottage_drawing_set.pdf`](../cad/1bhk_cottage_drawing_set.pdf)

---

## 1. Extracted Model Summary & Architectural Configuration

1. **Building Footprint & Plinth (`Plinth_and_Deck`):**
   - Concrete plinth spans `X = -0.45..11.00 m` × `Y = -2.00..7.45 m` plus North A-frame rear plinth extension `X = -0.45..7.05 m` × `Y = 7.45..9.45 m`, total height `540 mm` (`±0.000..+0.540 m`).
   - Timber `Deck_Boards` (`60 mm` thick, `+0.540..+0.600 m`) establish uniform interior and outdoor deck **FFL = +0.600 m**.
   - Two concrete entry step flights: South (`3000 mm` wide, 2 steps outside plinth `Y = -2.70..-2.00 m`, risers `200 mm`) and East (`2200 mm` wide, `X = 11.00..11.70 m`).
   - Three `300 mm` wide `Linear_Rain_Drain` metal grates run between deck boards along A-frame eaves lines.
   - South & East open deck perimeter guard uses `12` steel `50×50 mm` balustrade posts, `10` panels of `20 mm` `Double_Glazing` (`Z = +0.660..+1.600 m`), and continuous `70×40 mm` top rail to `+1.640 m`.
2. **West Wing — `Heritage A-Frame Wing` (`X = 0.00..6.60 m`, `Y = 0.00..9.00 m`):**
   - Terracotta-style (`168, 90, 60` default / blade geometry) symmetric A-frame envelope rising at `59.5°` from `+0.600 m` to outer apex `+6.200 m` (`Ridge_Cap` `+5.830..+6.250 m`, width `440 mm`). Structural roof blade horizontal base thickness = `348 mm` (`~300 mm` perpendicular to slope).
   - **Outer Living / Covered Porch (`Y = 0.00..2.92 m`, `X = 0.35..4.48 m`):** Fitted with porch sofa (`2050×710`), two lounge chairs (`700×650`), coffee table (`1000×500`), rug (`2400×1000`), two lanterns, and a central suspended pendant (`Ø440 mm` at `+3.20 m`).
   - **Bedroom (`Y = 3.00..6.50 m`, `X = 0.35..4.48 m` at FFL):** Separated from Porch by full-height triangular `Porch_Gable_Glass` curtain wall (`+0.660..+5.609 m`), connected eastwards into Living via a `900 × 2400 mm` clear doorway (`Y = 4.20..5.10 m`, head `+3.000 m`), lit from the West roof slope by an angled `Roof_Window` (`1300 mm` along Y × `700 mm` horizontal projection), furnished with Bed (`2000×1750` + headboard), two bedside tables and lamps. Because of the `59.5°` roof slope, `≥ 2.10 m` clear standing headroom starts `1586 mm` inward from `X = 0` (`X = 1.586 m`).
   - **Rear Compartment / Attached Bath Shell (`Y = 6.60..8.75 m`, `X = 0.35..6.25 m` at FFL):** Separated from Bedroom by `100 mm` `Bedroom_Bath_Partition` (`Y = 6.50..6.60 m`) and closed northwards by `200 mm` `Rear_Gable_Wall` (`+0.60..+3.00 m`) + triangular `Rear_Gable_Glass` clerestory (`+3.08..+5.609 m`) and high `Rear_Bath_Window` (`800 × 700 mm`, sill `+1.800 m`).
3. **East Wing — `Glass_Pavilion` (`X = 4.48..10.48 m`, `Y = 1.50..7.00 m`, flat roof `+3.800..+4.200 m`):**
   - Covered by `340 mm` concrete `Pavilion_Roof_Slab` (`+3.800..+4.140 m`) + `60 mm` `Pavilion_Green_Roof` (`+4.140..+4.200 m`), drained at North (`Y = 7.00..7.18 m`) by `Pavilion_Gutter` (`180×160 mm`) + `100 mm` `Downpipe` into a `2000L` octagonal `Rainwater_Tank_2000L` (`1100×1100×1600 mm`).
   - Full-height `Double_Glazing` curtain walls along South (`5500 mm`), East front (`2450 mm`), and West return (`900 mm`), anchored by `250×600 mm` frame fins and `250 mm` corner/east posts. Includes the `1794 × 2440 mm` South Pivot Entrance bay with `1300 mm` stainless `Door_Pull`.
   - North and NE insulated perimeter walls consist of `100 mm` interior lining + `100 mm` charred cladding (`200 mm` total), pierced by `2400 × 700 mm` `North_Clerestory` (`+2.800..+3.500 m`).
   - Interior accommodates open **Gathering / Living** (L-sofa `2600×900` + `850×1400`, coffee table `1000×700`, rug, 2 wall artworks), **Dining** (`1600×900` table + 4 chairs + `Ø520` pendant light), and **Pantry** (`2100×600` counter/worktop + 2 upper shelves + `850×700×2400` tall unit).
4. **`Cantilever_Canopy` & Site Landscaping:**
   - Cantilevered South canopy (`+3.800..+4.050 m`) projects `1.65 m` past the A-frame front blade (`X = 1.35..8.25 m`, `Y = -1.65..+1.50 m`) with `7` recessed `120×120 mm` downlights.
   - `Stone_Flag_Paving` approach path (`2400 mm` wide from South `Y = -12.0 m` plus `1400 mm` East branch), three gravel/rain garden zones, and `7` USDZ landscape objects:

| KEY | ASSET NAME | X (m) | Y (m) | Z (m) |
| --- | --- | --- | --- | --- |
| Small_rocks.usdz#1#0 | Small_rocks.usdz#1 | 11.55..14.08 | 2.31..5.47 | 0.01..0.81 |
| Maple_tree.usdz#1#1 | Maple_tree.usdz#1 | 2.33..10.13 | 11.91..19.82 | -0.01..10.61 |
| Real_Bush.usdz#1#2 | Real_Bush.usdz#1 | 10.99..15.62 | 1.92..7.20 | -0.08..2.92 |
| Photorealistic_Bush.usdz#3_0 | Photorealistic_Bush.usdz | 7.59..9.07 | -3.84..-2.27 | -0.20..1.30 |
| Photorealistic_Bush.usdz#3_1 | Photorealistic_Bush.usdz | 8.99..10.21 | -3.56..-2.36 | -0.23..0.98 |
| Photorealistic_Bush.usdz#3_2 | Photorealistic_Bush.usdz | 5.37..6.68 | -3.70..-2.38 | -0.37..1.01 |
| Photorealistic_Bush.usdz#3_3 | Photorealistic_Bush.usdz | 3.71..4.84 | -3.53..-2.40 | -0.11..0.94 |

---

## 2. Dimension & Level Schedule

| ID | LEVEL DESCRIPTION | ELEV (mm) | LEVEL (m) | NOTES |
| --- | --- | --- | --- | --- |
| L-01 | External Ground Datum / Site Reference | 0 | ±0.000 | From Plinth_and_Deck base & Approach_Path |
| L-02 | Approach Flagstone Paving Top | 40 | +0.040 | Stone_Flag_Paving thickness 40 mm |
| L-03 | Concrete Plinth Top / Underside Deck | 540 | +0.540 | Plinth slab height 540 mm |
| L-04 | Timber Deck / Interior Finished Floor (FFL) | 600 | +0.600 | 60 mm Deck_Boards above Plinth |
| L-05 | Balustrade Top Handrail | 1640 | +1.640 | 1040 mm guard above FFL (60mm glass offset) |
| L-06 | Rear Bath Window Sill / Head | 1800 / 2500 | +1.800 / +2.500 | 800W x 700H Rear_Bath_Window (Y=8.95m) |
| L-07 | North Clerestory Window Sill / Head | 2800 / 3500 | +2.800 / +3.500 | 2400W x 700H North_Clerestory glazing |
| L-08 | Bedroom Doorway Lintel / Canopy Lighting | 3000 / 3780 | +3.000 / +3.780 | Bedroom 900x2400 open doorway; recessed downlights |
| L-09 | Pavilion Pivot Door Rail Bottom | 3100 | +3.100 | 2440 mm clear door leaf height above sill |
| L-10 | Pavilion Ceiling & Canopy Soffit | 3800 | +3.800 | 3200 mm internal floor-to-soffit clear height |
| L-11 | Canopy Slab & Fascia Top | 4050 | +4.050 | 250 mm thick cantilever canopy slab |
| L-12 | Pavilion Roof Slab Top / Green Roof Top | 4140 / 4200 | +4.140 / +4.200 | 340 mm structural slab + 60 mm green roof layer |
| L-13 | A-Frame Interior Ceiling Ridge Peak | 5609 | +5.609 | 5009 mm max clear ceiling height at X=3.30m |
| L-14 | A-Frame Roof Ridge Cap Top | 6250 | +6.250 | Outer roof apex +6.200; Ridge_Cap 5.83..6.25m |

---

## 3. Space & Opening Schedules

| ID | SPACE | CLEAR SIZE (mm) | AREA | NOTES |
| --- | --- | --- | --- | --- |
| S-01 | Outer Living / Covered Porch (under A-Frame) | 4131 x 2920 | 12.06 m2* | Includes Porch Sofa, 2 Lounge Chairs, Table, Rug, Pendant |
| S-02 | South & East Open Timber Deck | L-Shaped Deck | 47.62 m2 | South 11.45x2.0m + East 3.95x7.45m - linear drains |
| S-03 | Bedroom (inside A-Frame) | 4131 x 3500* | 14.46 m2* | Net >=2.1m headroom width ~2890mm due to 59.5° slope |
| S-04 | Rear Compartment / Attached Bath Shell | 5904 x 2150* | 12.69 m2* | Solid partition in SKP; no door opening or fixtures |
| S-05 | Glass Pavilion (Gathering / Dining / Pantry) | 5650 x 4660 | 26.33 m2 | Open plan living (Sofa, Table) + Dining + Pantry counters |

| MARK | ASSEMBLY | WIDTH (mm) | HEIGHT (mm) | SILL (mm) | LOCATION | STATUS & NOTES |
| --- | --- | --- | --- | --- | --- | --- |
| D1 | Pivot Entrance Glazed Bay (South Pavilion) | 1794 | 2440 | 660 (+60 FFL) | Pavilion South (X=8.44..10.23) | Leaf/swing not rotated; 1300mm steel pull modeled |
| D2 | Bedroom Entryway Opening (Bedroom-Living) | 900 | 2400 | 600 (FFL) | Bedroom East Wall (Y=4.20..5.10) | Clear framed opening only; NO door leaf modeled in SKP |
| D-B | Bathroom Entry Door | MISSING | MISSING | N/A | Bedroom_Bath_Partition (Y=6.55) | FLAGGED: Solid wall in SKP; doorway clarification req'd |
| CW-1 | South Curtain Glazing Bays (excl. D1) | 3706 net | 3140 | 660 | Pavilion South (X=4.73..8.44) | Double_Glazing 20mm + 2 mullions (80x80) |
| CW-2 | East Curtain Glazing Bays | 2450 | 3140 | 660 | Pavilion East (Y=2.10..4.55) | Double_Glazing + 80x80 mullion |
| CW-3 | West Return Curtain Glazing | 900 | 3140 | 660 | Pavilion West (Y=2.10..3.00) | Double_Glazing strip |
| PG-1 | Porch South Glazed Gable Curtain Wall | 4095 max | 4949 peak | 660 | A-Frame Porch (Y=2.98m) | Triangular glazing + 7 mullions + transom; no door cut |
| RG-1 | Rear North Gable Clerestory Glazing | 2980 base | 2529 peak | 3080 | A-Frame North (Y=8.85m) | Triangular gable glazing above transom + 3 mullions |
| W1 | North Pavilion High Clerestory Window | 2400 | 700 | 2800 | Pavilion North Wall (Y=6.89m) | Clear glass strip over Pantry/Living |
| W2 | Rear Bathroom High Window | 800 | 700 | 1800 | North Rear Wall (X=4.30..5.10) | Identifies rear compartment as Bathroom |
| SK-1 | Sloped A-Frame Roof Window / Skylight | 1300 (Y) | 1210 (dZ) | 1540..3320 | Bedroom West Roof (Y=4.00..5.30) | Angled frame (700 horiz span) beside bed |

---

## 4. Missing Information, Discrepancies & Items Requiring Clarification

Every item below was audited directly against `COTTAGEFINAL.skp`. No measurements or fixtures were invented:

| ID | ELEMENT | FINDING & CLARIFICATION REQUIRED |
| --- | --- | --- |
| M-01 | Bathroom Doorway Opening | Bedroom_Bath_Partition (Y=6.50..6.60) is completely solid in COTTAGEFINAL.skp with no cut opening. |
| M-02 | Bathroom Sanitary Fixtures | No WC, washbasin, vanity, or shower fixtures are modeled inside Y=6.60..8.75 (only Rear_Bath_Window). |
| M-03 | Door Leaves & Swings (D2 / Porch) | Bedroom 900x2400 opening (D2) has no door leaf/swing; Porch_Gable_Glass is continuous with no operable door. |
| M-04 | Wardrobe & Pantry Appliances | No bedroom wardrobe, kitchen sink, hob, or refrigerator fixtures modeled; Pantry consists of cabinet boxes only. |
| M-05 | Foundations & Structural Specs | No footings, soil bearing capacity, steel beam/post grades, slab reinforcement, or A-frame truss buildup exist. |
| M-06 | Waterproofing, MEP & Drainage Pipe | No plumbing waste/supply lines, septic/sewer, electrical circuits, or green-roof membrane layers in SKP. |
| M-07 | Stray Root Curb & Overlapping Roof | Ungrouped 86mm concrete/paving border in ROOT (X=3.0..11.7, Y=-3.6..-1.6); overlapping Roof_Planes_Over_Pavilion groups. |
| M-08 | Site Boundaries & Property Setbacks | No plot boundary lines, setback distances, municipal road name, or topographic contour data provided. |

---

## 5. Automated Cross-Check Verification Summary

- **CAD Sheet Fit Check:** `0` layout overflow issues across 9 A1 sheets (`A-000`, `A-101`, `A-201`, `A-202`, `A-301`, `A-302`, `A-401`, `A-402`, `A-501`).
- **DXF R2018 Audit (`1bhk_cottage_drawing_set.dxf`):** `0` errors, `2517` model-space entities, `9` paper-space sheets, `22` user layers.
- **ODA R2018 DWG Round-Trip (`1bhk_cottage_drawing_set.dwg`):** `0` audit errors; entity parity DXF vs DWG = `True`.
- **Vector PDF Render (`1bhk_cottage_drawing_set.pdf`):** `9` A1 sheets rendered with monochrome object lineweights via `PyMuPdfBackend`.
