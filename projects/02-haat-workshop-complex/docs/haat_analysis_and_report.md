# Haat / Workshop Complex - Architectural Analysis, Verification & Missing-Information Report

**Primary Source of Truth:** [`HAATFINAL.skp`](../model/HAATFINAL.skp) (extracted cleanly via `SketchUpAPI.dll` -> `projects/02-haat-workshop-complex/out/model_extract.json`)  
**Display Units:** `Millimeters` (all CAD plans/details drafted 1:1 in `mm`; vertical levels in `m` above normalized Datum `FGL ±0.000 m = raw SKP -0.500 m`)  
**Geolocation & Orientation:** `NorthAngle = 0.0 deg` (`+Y` = True North; lat/lon unconfigured in SKP = `0.0014, 0.0007`)  

**Generated Deliverables (`projects/02-haat-workshop-complex/cad/` & `docs/`):**
- Native AutoCAD R2018 DWG: [`haat_workshop_complex_drawing_set.dwg`](../cad/haat_workshop_complex_drawing_set.dwg)
- AutoCAD R2018 DXF Backup: [`haat_workshop_complex_drawing_set.dxf`](../cad/haat_workshop_complex_drawing_set.dxf)
- Monochrome Plot Style Table: [`haat_complex-mono.ctb`](../cad/haat_complex-mono.ctb)
- 11-Sheet Vector A1 PDF Drawing Set (`11` pages): [`haat_workshop_complex_drawing_set.pdf`](../cad/haat_workshop_complex_drawing_set.pdf)

---

## 1. Extracted Model Summary & Architectural Configuration

1. **Overall Spatial Topology (H-Shaped Elevated Boardwalk Network):**
   - **West & East Spine Boardwalks:** Two parallel north-south decks (`4.563 m` wide × `44.052 m` long = `201.01 m2` each, `FFL = +0.640 m` rel / `+0.140 m` raw SKP), supported every structural bay on `140×140×500 mm` piers (`Component#3`, base `±0.000 m` / raw `-0.500 m`) beneath `140 mm` deck slabs (`+0.500..+0.640 m`).
   - **Central Cross-Bridge Connector:** Spans E-W (`X = 12.094..26.778 m`, `14.684 m` clear length × `4.563 m` width = `67.00 m2`, `FFL = +0.640 m`), connecting the West and East walkways across an open courtyard zone (`7.68 m` clear width between Pavilion eaves columns).
   - **Six Entry Timber Stair Flights:** Four Spine end stairs (`3.420 m` wide) and two Bridge courtyard stairs (`2.914 m` wide), each comprising `5` timber treads (`Component#1`: `300 mm` going × `150 mm` step rise, `40 mm` plank thickness) supported on `2` inclined `Component#2` stringers (`1.500 m` total flight run, rising from `±0.000` FGL to `+0.640 m` FFL).
2. **Four Pavilion Clusters (`SW, NW, SE, NE`) & 16 Uniform Workshop Units (`S-01..S-16`):**
   - Each cluster holds **4 mirror-symmetrical timber-framed shops** flanking a covered section of the Spine Boardwalk (`SW`: `S-01..S-04`, `NW`: `S-05..S-08`, `SE`: `S-09..S-12`, `NE`: `S-13..S-16`).
   - Every shop bay sits on an individual `Component#4` `140 mm` floor deck measuring **`3.500 × 4.000 m` (`14.00 m2` gross)**, separated from the adjacent bay within the same cluster by a **`100 mm` open structural gap** (`Y = 9.323..9.423 m` in South clusters; `Y = 32.614..32.714 m` in North clusters).
   - Inside four `140×140 mm` corner posts (`Component#5` outer @ `+4.181 m` top; `Component#6` tall boardwalk-side @ `+6.769 m` top), **clear interior floor dimensions = `3.220 × 3.720 m` (`11.98 m2` net)**.
   - Every shop presents a **completely open `3.720 m` wide frontage** directly onto its Boardwalk Spine (`no doors, shutters, mullions, counters, or partitions`).
3. **Envelope Enclosure, Jali Screens & Triple-Bay Roof Structure:**
   - **Rear Wall:** Full-height `0 mm`-thick `[Translucent Glass Gray]` panel (`+0.640..+4.127 m`) stiffened by two `100×100 mm` horizontal rails (`Component#12` at `+1.589..+1.689 m` & `+3.838..+3.938 m`).
   - **North & South Gable Partitions:** Double `Jali.usdz#3` decorative terracotta screens (`2 × 1608 × 20 × 1000 mm` per gable, `+0.640..+1.640 m`) capped by `100×100 mm` lower rail (`+1.640..+1.740 m`), upper rail (`+3.838..+3.938 m`), sloped rafter (`Component#8`), and `0 mm` triangular translucent gable infills.
   - **Verified Model Variation (`S-12` & `S-16`):** Unlike all other `14` shops where translucent backing extends behind the lower Jalis from `+0.640` to `+6.547 m`, shops **`S-12` (`SE`)** and **`S-16` (`NE`)** terminate their North gable translucent panel at `+1.740 m`, leaving the lower `+0.640..+1.740 m` Jali zone completely open for direct air passage!
   - **Triple Pavilion Roof System:** Side wings carry `0 mm` pitched translucent sheets (`Component#15`) sloping outward at **`37.80 deg` (`77.5%` / `~1:1.29`)** with a **`750 mm` outer eaves overhang** (`+3.542 m` lowest fascia tip) supported on longitudinal `106×104 mm` purlins (`Component#13`). The central boardwalk between opposite shops is bridged overhead by `8` dead-flat `Component#14` canopies at **`+6.747 m`** (`Component#11` `140×140` tie beams + `70×80 mm` purlins, peak ridge fascia **`+6.909 m`**).
4. **Courtyard Furniture, Strays & Backdrop Assets:**
   - Two `Bench.usdz#1` benches in the West Courtyard zone (`X = 3.128..6.028 m`, `Y = 17.54..20.35` & `Y = 22.32..25.13`), plus `Maple_tree.usdz#1` and scale figure `Sumele`:

| ASSET | TYPE | X (m) | Y (m) | Z RELATIVE (m) |
| --- | --- | --- | --- | --- |
| Sumele | scale_figure | 7.761..8.511 | 6.853..7.603 | 0.640..3.586 |
| Maple_tree.usdz#1 | maple_tree | -4.880..4.125 | 16.914..26.038 | -0.137..12.118 |

---

## 2. Datum & Vertical Level Schedule

| LEVEL / FEATURE | REL FGL | RAW SKP | GEOMETRY SOURCE | STATUS |
| --- | --- | --- | --- | --- |
| FGL / COURTYARD GROUND & PIER BASE | +/-0.000 m | -0.500 m | Pier bases Component#3 & stair bases | VERIFIED (B-Rep) |
| BOARDWALK & SHOP DECK SOFFIT | +0.500 m | 0.000 m | 140mm deck underside (+500mm piers) | VERIFIED (B-Rep) |
| BOARDWALK, BRIDGE & 16 SHOPS FFL | +0.640 m | +0.140 m | All walking surfaces +16 shop floors | VERIFIED (B-Rep) |
| JALI SCREEN TOP & LOWER RAIL BASE | +1.640 m | +1.140 m | 64 shop jalis + 4 stray north jalis | VERIFIED (B-Rep) |
| REAR RAIL / LOWER RAIL TOP | +1.740 m | +1.240 m | S-12 & S-16 North translucent panel base | VERIFIED (B-Rep) |
| LOWEST ROOF BARGEBOARD / EAVES TIP | +3.542 m | +3.042 m | Outer shop eaves overhang (+750mm) | VERIFIED (B-Rep) |
| REAR UPPER HORIZ. RAIL (100x100mm) | +3.938 m | +3.438 m | Top of upper rear wall framing rail | VERIFIED (B-Rep) |
| BACK TRANSLUCENT WALL PANEL TOP | +4.127 m | +3.627 m | Outer rear wall glazing line (0mm thk) | VERIFIED (B-Rep) |
| OUTER EAVES COLUMN TOP (COMP#5) | +4.181 m | +3.681 m | 32x outer 140x140x3541mm columns | VERIFIED (B-Rep) |
| ROOF PURLIN RANGE (COMP#13) | +4.242 / +6.855 | +3.742 / +6.355 | Longitudinal purlins under pitched/flat roofs | VERIFIED (B-Rep) |
| GABLE TRANSLUCENT WALL PEAK | +6.547 m | +6.047 m | Gable triangle upper glazing tip | VERIFIED (B-Rep) |
| FLAT WALKWAY CANOPY SHEET (COMP#14) | +6.747 m | +6.247 m | 8 flat arcade roof panels over boardwalks | VERIFIED (B-Rep) |
| INNER BOARDWALK COLUMN TOP (COMP#6) | +6.769 m | +6.269 m | 32x inner 140x140x6129mm tall posts | VERIFIED (B-Rep) |
| ROOF RIDGE PEAK / HIGHEST STRUCT. | +6.909 m | +6.409 m | Timber ridge fascia apex along spines | VERIFIED (B-Rep) |
| MAPLE TREE CANOPY APEX | +12.118 m | +11.618 m | Maple_tree.usdz#1 West Courtyard backdrop | VERIFIED (Proxy) |
| SUB-GRADE PIER PAD FOOTINGS | -0.450 m (EST) | -0.950 m (EST) | Structural footing depth omitted from SKP | ASSUMED / MISSING |

---

## 3. Area Statement & Complete 16-Shop Unit Schedule

| ZONE / ELEMENT | AREA | BASIS | STATUS |
| --- | --- | --- | --- |
| 16 Shop Units (S-01..S-16) Gross Deck Footprint | 224.00 m2 | 16 x 14.00 m2 (3.500 x 4.000m Component#4) | VERIFIED (B-Rep) |
| 16 Shop Units Clear Internal Floor Area | 191.68 m2 | 16 x 11.98 m2 (3.220 x 3.720m between 140 posts) | VERIFIED (B-Rep) |
| West & East Spine Boardwalks (FFL +0.640m) | 402.02 m2 | 2 x (4.563m x 44.052m = 201.01 m2) | VERIFIED (B-Rep) |
| Central Cross-Bridge Connector (FFL +0.640m) | 67.00 m2 | 14.684m span x 4.563m width | VERIFIED (B-Rep) |
| 6x Timber Entry Stair Flights (Projected Plan) | 29.26 m2 | 4x Spine (3.42x1.50m) + 2x Bridge (2.91x1.50m) | VERIFIED (B-Rep) |
| TOTAL BUILT ELEVATED DECK AREA (ALL LEVELS) | 722.28 m2 | Shops Gross + Boardwalks + Bridge + Stairs | VERIFIED (B-Rep) |
| TOTAL PROJECTED ROOF PLAN AREA (4 CLUSTERS) | ~465.2 m2 | 4x (13.06 x 8.90m) Triple Pitched/Flat Pavilions | VERIFIED (B-Rep) |
| Open Courtyard Ground Pockets (South & North) | ~303.4 m2 | South 7.68x18.75m + North 7.68x20.74m (excl. bridge) | MEASURED ENVELOPE |
| Indicative Model Envelope (excl. Tree & Strays) | ~1,520 m2 | 32.31m E-W roof x 47.05m N-S stair-to-stair | NO SITE BOUNDARY IN SKP |

| SHOP | CLUSTER | GROSS SIZE | GROSS AREA | CLEAR SIZE | CLEAR AREA | FFL | FRONTAGE | GABLE / JALI CONDITION |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S-01 | SW Cluster (West) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-02 | SW Cluster (West) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-03 | SW Cluster (East) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-04 | SW Cluster (East) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-05 | NW Cluster (West) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-06 | NW Cluster (West) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-07 | NW Cluster (East) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-08 | NW Cluster (East) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-09 | SE Cluster (West) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-10 | SE Cluster (West) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-11 | SE Cluster (East) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-12 | SE Cluster (East) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | OPEN lower +0.64..+1.74m behind N. Jali |
| S-13 | NE Cluster (West) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-14 | NE Cluster (West) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-15 | NE Cluster (East) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | Full translucent panel behind N/S Jalis |
| S-16 | NE Cluster (East) | 3.50 x 4.00 m | 14.00 m2 | 3.22 x 3.72 m | 11.98 m2 | +0.640 m | 3.72m Open (No Door) | OPEN lower +0.64..+1.74m behind N. Jali |

---

## 4. Missing Information, Discrepancies & Flagged Anomalies (Non-Fabricated Audit)

Every discrepancy and omission below was verified directly against `HAATFINAL.skp` (`580` extracted solids, `0` unverified assumptions promoted as built geometry):

| ID | ELEMENT / ISSUE | PRIORITY | FINDING IN HAATFINAL.SKP & REQUIRED ARCHITECTURAL ACTION |
| --- | --- | --- | --- |
| M-01 | Zero-Thickness Cladding & Roofing | Critical | Wall panels & Component#14/#15 roof sheets have 0mm modeled thickness ([Translucent Glass Gray]). Material grade, gauge, & fixings unverified. |
| M-02 | No Shop Doors, Shutters or Lockup Security | Critical | All 16 shops have 3.72m open boardwalk frontages; no doors, collapsible shutters, security grilles, or signage modeled. |
| M-03 | No Foundations or Sub-Grade Works | Critical | 89 piers stop flush at -0.500m SKP (FGL +/-0.000). Soil bearing, concrete footings, damp-proofing, & base shoes missing. |
| M-04 | 4 Stray Disconnected Jali Screens (Y=+49.39m) | Anomaly | Four Jali.usdz#3 panels sit floating 3.84m north of West walkway stairs in open space. Confirm intended relocation or deletion. |
| M-05 | No Roof Drainage, Gutters or Flat Canopy Fall | High | Flat boardwalk canopies (+6.747m) are dead level (0 deg fall); 37.8 deg outer eaves (+3.54m) lack gutters & downpipes. |
| M-06 | No Guardrails, Balustrades or Accessibility | High | Elevated walkways (+0.640m) & 6 stair flights have no handrails/ramps; inter-shop 100mm gaps need flashing/trim. |
| M-07 | No Structural Joist Grid or Timber Species | High | Walkway & shop decks modeled as monolithic 140mm solids without sub-joists, bearers, bolt sizes, or timber grades. |
| M-08 | Unverified Site Boundaries, Levels & MEP | Medium | No property lines, setbacks, stormwater drains, exterior paving, electrical lighting/power, water supply, or toilets modeled. |
| M-09 | Bench Elevation & Open-Jali Shop Variant | Minor | Courtyard benches sit slightly off FGL; Shops S-12 & S-16 omit lower North translucent panel (+0.64..+1.74m) behind Jalis. |

---

## 5. Automated QA & Verification Summary

- **Sheet Layout & Fit Check (`11` A1 Sheets `A-001`..`A-011`):** `0` overflow warnings (All views fit cleanly inside printable margins).
- **AutoCAD R2018 DXF Audit (`haat_workshop_complex_drawing_set.dxf`):** `0` audit errors, `4845` model-space entities, `11` paper-space sheets, `22` user layers (`CTB = haat_complex-mono.ctb`).
- **ODA R2018 DWG Round-Trip Parity (`haat_workshop_complex_drawing_set.dwg`):** `0` audit errors; DXF vs DWG exact entity & layout parity = `True`.
- **Multi-Sheet Vector PDF (`haat_workshop_complex_drawing_set.pdf`):** `11` A1 sheets (`841 x 594 mm`) rendered monochrome cleanly via `PyMuPdfBackend`.
