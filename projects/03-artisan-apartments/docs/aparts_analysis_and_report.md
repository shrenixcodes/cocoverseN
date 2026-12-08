# Artisan Apartments (`40 x 2BHK`) & Community Hub - Architectural Verification & Audit Report

**Primary Source of Truth:** [`APARTSFINAL.skp`](../model/APARTSFINAL.skp) (`SketchUpAPI.dll` B-rep extraction -> `projects/03-artisan-apartments/out/model_extract.json`)  
**Display Units:** `Meters` (CAD plans/details drafted 1:1 in `mm`; elevations in `m` relative to Ground `±0.000 m`)  
**Geolocation & Orientation:** `lat=30.3165 N, lon=78.0322 E`, `NorthAngle=0.0 deg` (`+Y` = True North)  
**Deliverables (`projects/03-artisan-apartments/cad/` & `docs/`):**
- Native AutoCAD R2018 DWG: [`artisan_apartments_drawing_set.dwg`](../cad/artisan_apartments_drawing_set.dwg)
- AutoCAD R2018 DXF Backup: [`artisan_apartments_drawing_set.dxf`](../cad/artisan_apartments_drawing_set.dxf)
- Monochrome Plot Style Table: [`aparts_complex-mono.ctb`](../cad/aparts_complex-mono.ctb)
- 11-Sheet Vector A1 PDF (`11` pages): [`artisan_apartments_drawing_set.pdf`](../cad/artisan_apartments_drawing_set.pdf)

---

## 1. Extracted Site & Building Architecture (`APARTSFINAL.skp`)

1. **Compound Site & Access (`124.68 x 82.79 m = 10,322.26 m2`):**
   - Bounded by a perimeter stone boundary wall (`1.50 m` high + `80 mm` coping) with a `10.60 m` South Main Gate (`9.22 m` sliding gate leaf), `8.0 m` Public Road, `9.0 m` Entry Road, full `Perimeter_Drive` ring (`6.0–7.8 m`), and `10` Visitor Parking bays (`25 × 5 m`).
   - Centered around an `18.0 × 18.0 m` `Central_Plaza` (`+0.10 m`), flanked West by `Childrens_Play_Area` (`11 × 7 m`), SE by `Community_Kitchen_Garden` (`6` raised beds `1.2 × 10 m`), `44` trees (`Deodar, Jacaranda, Broadleaf_Sal`), `205` shrubs, `27` vehicles, `30` timber/stone benches, and `9` lamp posts.
2. **Five Uniform Residential Blocks (`Block_A`..`Block_E`, `40 x 2BHK` Flats Total):**
   - `Block_A` (West facing East), `Block_B/C/D` (North row facing South), `Block_E` (East facing West), all facing the Central Plaza.
   - Each block comprises a **Stilt Ground Parking Level (`+0.150 m` FFL, `20.40 × 9.80 m = 199.92 m²` plinth, `8` `450×300 mm` RC columns + `300×450 mm` edge beams + central glass lobby & `4.20 × 1.40 m` canopy)** and **4 Upper Residential Storeys (`Floor 1 +3.45m, Floor 2 +6.60m, Floor 3 +9.75m, Floor 4 +12.90m`, floor-to-floor `3.15 m` / `200 mm` slabs / `2.95 m` clear height)** topped by Main Roof Slab (`+16.05 m`), `1.00 m` Terrace Parapet (`+17.05 m`), `6` Rooftop `Solar_PV_Array` arrays (`+16.87 m`), Pergola Frames, & Core Roof (`+18.75 m`).
   - Each 2BHK flat measures **`63.84 m²` enclosed + `6.08 m²` recessed balcony = `69.92 m²` total** (excluding shared `33.60 m²` central core per floor).
3. **South Community Hub & Utilities (`Community_Hub_and_Services`):**
   - **`Security_Cabin_20sqm`**: `5.00 × 4.00 m = 20.00 m²` (`+0.30..+3.45 m`) east of Main Gate.
   - **`Electrical_Room_30sqm_and_Common_Storage_50sqm`**: `11.40 × 7.00 m = 79.80 m²` (`+0.30..+4.15 m`) with `3.60 m` rolling shutter, `1.80 m` door, and upper louvres west of Gate.
   - **`Community_Room_and_Childrens_Room`** & **`Multipurpose_Hall_Laundry_Toilets`**: Two `12.65 × 13.00 m` (`164.45 m²` each) glazed community wings on `+0.45 m` stone plinths joined by a `4.00 m` covered `Gateway_Roof` (`+5.40 m`) & `30.0 × 4.05 m` North `Verandah_Pergola`, carrying `8` rooftop `Solar_PV_Array` arrays (`+5.77 m`).

---

## 2. Level Schedule & Complex Area Statement

| LEVEL / ELEMENT | ELEVATION | GEOMETRY SOURCE | STATUS |
| --- | --- | --- | --- |
| NGL / COURTYARD GROUND DATUM | +/-0.000 m | Base datum for entire APARTSFINAL.skp compound | VERIFIED (B-Rep) |
| ROADS & INTERNAL PERIMETER DRIVES | +0.040 m | Public Road, Entry Road, Parking & Perimeter Drives | VERIFIED (B-Rep) |
| COURTYARD WALKS & FORECOURTS | +0.060 m | Pedestrian Spine Walks (NS/EW) & Block Forecourts | VERIFIED (B-Rep) |
| CENTRAL PLAZA PAVING / FOOTPATHS | +0.100 / +0.140 | 18x18m Plaza Paving (+0.10m) & Street Footpaths (+0.14m) | VERIFIED (B-Rep) |
| APARTMENT BLOCKS STILT FFL | +0.150 m | Stilt_Plinth top across Blocks A-E (covered parking) | VERIFIED (B-Rep) |
| SECURITY & ELEC/STORAGE PLINTH FFL | +0.300 m | Security Cabin & Electrical/Storage ground slabs | VERIFIED (B-Rep) |
| COMMUNITY HUB STONE PLINTH FFL | +0.450 m | Community Room, Multipurpose Hall & Verandah | VERIFIED (B-Rep) |
| STILT EDGE BEAM SOFFIT | +2.800 m | Underside of 300x450mm stilt perimeter beams (2.65m clear) | VERIFIED (B-Rep) |
| FLOOR 1 FFL / ENTRANCE CANOPY | +3.450 m | First_Floor_Slab (+3.25..+3.45m) & Security Roof | VERIFIED (B-Rep) |
| FLOOR 2 FFL (+1 FLOOR HEIGHT 3.15m) | +6.600 m | Floor_Slab Level 2 (+6.40..+6.60m), clear 2.95m | VERIFIED (B-Rep) |
| FLOOR 3 FFL (+1 FLOOR HEIGHT 3.15m) | +9.750 m | Floor_Slab Level 3 (+9.55..+9.75m), clear 2.95m | VERIFIED (B-Rep) |
| FLOOR 4 FFL (+1 FLOOR HEIGHT 3.15m) | +12.900 m | Floor_Slab Level 4 (+12.70..+12.90m), clear 2.95m | VERIFIED (B-Rep) |
| COMMUNITY HUB / GATEWAY / PV PEAKS | +5.00 / +5.40 / +5.77 | Hub Roof +5.00m, Gateway +5.40m, Solar PV +5.77m | VERIFIED (B-Rep) |
| APARTMENT MAIN ROOF SLAB TOP | +16.050 m | Roof_Slab top across all 5 apartment blocks | VERIFIED (B-Rep) |
| APARTMENT TERRACE PARAPET TOP | +17.050 m | 1.00m perimeter masonry parapet above roof slab | VERIFIED (B-Rep) |
| ROOF PERGOLA & CORE OVERRUN PEAK | +18.750 m | Highest structural apex on Blocks A-E | VERIFIED (B-Rep) |
| SUB-GRADE FOUNDATIONS & PLINTH FOOTINGS | -0.450m+ (EST) | Sub-grade foundations omitted from SKP model | ASSUMED / MISSING |

| ZONE / BUILDING | AREA | BASIS OF MEASUREMENT | STATUS |
| --- | --- | --- | --- |
| TOTAL SITE AREA (WITHIN BOUNDARY WALL) | 10,322.26 m2 | 124.68m E-W (62.34) x 82.79m N-S (Stone Wall C/L) | VERIFIED (B-Rep) |
| STILT GROUND PLINTH AREA (5 BLOCKS A-E) | 999.60 m2 | 5 x 199.92 m2 (20.40 x 9.80m Stilt_Plinth) | VERIFIED (B-Rep) |
| TYPICAL APARTMENT FLOOR PLATE (PER BLOCK) | 173.44 m2/flr | 2x (63.84m2 Unit + 6.08m2 Balc) + 33.60m2 Core | VERIFIED (B-Rep) |
| RESIDENTIAL BUILT-UP AREA (40 x 2BHK UNITS) | 2,796.80 m2 | 40 Units x 69.92 m2/unit (excl. shared cores) | VERIFIED (B-Rep) |
| SHARED STAIR / CIRCULATION CORE (20 FLRS) | 672.00 m2 | 5 Blocks x 4 Floors x 33.60 m2 (unmodeled stairs) | VERIFIED (SHELL) |
| TOTAL 5 BLOCKS BUILT-UP (STILT + L1-L4) | 4,468.40 m2 | 999.60m2 Stilt + 3,468.80m2 L1-L4 Gross | VERIFIED (B-Rep) |
| COMMUNITY HUB BUILDINGS FOOTPRINT (WALLS) | 428.70 m2 | Sec 20.0 + Elec/Store 79.8 + Comm 164.45 + Hall 164.45 | VERIFIED (B-Rep) |
| GATEWAY PASSAGE & VERANDAH COVERED AREA | 173.50 m2 | Gateway 52.00 m2 + Verandah Pergola 121.50 m2 | VERIFIED (B-Rep) |
| TOTAL BUILT-UP COMPLEX AREA (APTS + HUB) | 4,897.10 m2 | Blocks A-E Stilt..L4 + Community Buildings | VERIFIED (B-Rep) |
| ROADS, DRIVES, VISITOR PARKING & PATHS | ~3,120 m2 | Perimeter Drive ring + Visitor Parking + Walks + Plaza | MEASURED (B-Rep) |
| OPEN LANDSCAPE, PLAY AREA & KITCHEN GARDEN | ~5,750 m2 | Remaining landscaped site inside boundary wall | ESTIMATED NET |

---

## 3. Residential Block/Unit & Opening Schedules

| UNIT IDs | BLOCK (FACING) | FLOOR | FFL | ENCLOSED | BALCONY | PER UNIT | FLOOR TOTAL |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A-101 & A-102 | Block_A (East (Central Plaza)) | Level 1 | +3.450 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| A-201 & A-202 | Block_A (East (Central Plaza)) | Level 2 | +6.600 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| A-301 & A-302 | Block_A (East (Central Plaza)) | Level 3 | +9.750 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| A-401 & A-402 | Block_A (East (Central Plaza)) | Level 4 | +12.900 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| B-101 & B-102 | Block_B (South (Central Plaza)) | Level 1 | +3.450 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| B-201 & B-202 | Block_B (South (Central Plaza)) | Level 2 | +6.600 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| B-301 & B-302 | Block_B (South (Central Plaza)) | Level 3 | +9.750 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| B-401 & B-402 | Block_B (South (Central Plaza)) | Level 4 | +12.900 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| C-101 & C-102 | Block_C (South (Central Plaza)) | Level 1 | +3.450 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| C-201 & C-202 | Block_C (South (Central Plaza)) | Level 2 | +6.600 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| C-301 & C-302 | Block_C (South (Central Plaza)) | Level 3 | +9.750 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| C-401 & C-402 | Block_C (South (Central Plaza)) | Level 4 | +12.900 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| D-101 & D-102 | Block_D (South (Central Plaza)) | Level 1 | +3.450 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| D-201 & D-202 | Block_D (South (Central Plaza)) | Level 2 | +6.600 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| D-301 & D-302 | Block_D (South (Central Plaza)) | Level 3 | +9.750 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| D-401 & D-402 | Block_D (South (Central Plaza)) | Level 4 | +12.900 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| E-101 & E-102 | Block_E (West (Central Plaza)) | Level 1 | +3.450 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| E-201 & E-202 | Block_E (West (Central Plaza)) | Level 2 | +6.600 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| E-301 & E-302 | Block_E (West (Central Plaza)) | Level 3 | +9.750 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |
| E-401 & E-402 | Block_E (West (Central Plaza)) | Level 4 | +12.900 m | 63.84 m2 ea | 6.08 m2 ea | 69.92 m2 ea | 2 x 69.92 = 139.84 m2 |

| MARK | ASSEMBLY | WIDTH (mm) | HEIGHT (mm) | COUNT | LOCATION |
| --- | --- | --- | --- | --- | --- |
| D1 | Living_Sliding_Door (Door_Sliding_3200x2400) | 3200 | 2400 | 40x Units | Living Front Wall -> Balcony (+50mm sill) |
| D2 | Core_Entrance_Glass & Double Frame | 2600 | 2550 | 5x Blocks | Ground Stilt Core Entrance Lobby |
| D3 | Service_Door (Apartments & Comm. Hub) | 1200/1600 | 2150/2400 | 7x Total | Rear Stilt Cores + Community Hub Rear |
| D4 | Rolling_Shutter & Electrical_Door | 3600 / 1800 | 2550 / 2250 | 1x + 1x | Electrical/Storage Front (+350mm sill) |
| D5 | Security Cabin & Hub Side Doors | 1000 / 1900 | 2050 / 2500 | 3x Total | Security Cabin North + Hub Gateway Walls |
| W1 | W_1400x1500 (+ Architectural Surround) | 1400 | 1500 | 40x Units | Apartment Front Bedroom End Wall |
| W2 | W_1600x1500 (Bedroom End & Rear) | 1600 | 1500 | 80x Units | Apartment Rear Corners (2 per 2BHK) |
| W3 | W_1800x1200 (W_Kitchen) | 1800 | 1200 | 40x Units | Apartment Rear Kitchen Wall |
| W4 | W_700x650 (Ventilator / Bath Window) | 700 | 650 | 40x Units | Apartment Mid End Wall (+1.70m sill) |
| W5 | Front_Strip_Module + Upper/Lower Spandrel | 1090 | 2100 | 40x Units | Apartment Front Bedroom (+0.60m sill) |
| W6 | Stair_Hall_Glass & Rear Stair_Slot_Glass | 3790 / 1490 | 14500 / 11600 | 5x + 5x | Full-height Core Curtain Walls (+ Core Louvres) |
| W7 | Hub Front Curtain Glazing & High Windows | 11390 / 2000 | 3800 / 1600 | 2x + 4x | Community Room & Multipurpose Hall |

---

## 4. Missing Information, Discrepancies & Assumptions Audit (Non-Fabricated)

| ID | AUDIT TOPIC | RISK | FINDING IN APARTSFINAL.SKP & CLARIFICATION REQUIRED |
| --- | --- | --- | --- |
| M-01 | Unpartitioned 2BHK Apartment Interiors | Critical | Only 1 single 150mm Internal_Wall is modeled per 2BHK wing; no bedroom, kitchen or bathroom partitions, interior room doors, sanitary fixtures or wardrobes exist in SKP. |
| M-02 | Unmodeled Stair Flights & Lift Shaft in Cores | Critical | All 5 Blocks show exterior Stair_Hall_Glass & Core_Overrun, yet interior stairs, landings & elevator shafts are absent (Floor_Slabs run solid across core). |
| M-03 | Unpartitioned Community Hub & Services Shells | Critical | Multipurpose_Hall_Laundry_Toilets, Community_Room & Electrical_Storage have no interior partitions, WC cubicles, laundry equipment or switchgear modeled. |
| M-04 | No Sub-Grade Foundations, Ties or Soil Bearing | Critical | Stilt columns stop flush at +0.15m Stilt_Plinth; pile caps, isolated footings, tie beams & plinth beams below +/-0.000m are omitted. |
| M-05 | Prompt vs Model Program Reconciliation | Note | Template prompt referenced Haat shops, whereas uploaded APARTSFINAL.skp is Artisan_Apartments_40x2BHK + Community Hub (represented faithfully without altering SKP). |
| M-06 | No Roof Slopes, Scuppers, Downpipes or Tanks | High | All roofs (+16.05m & +5.00m) are 0 deg flat slabs without waterproofing buildup, rainwater outlets or rooftop OHT water tanks. |
| M-07 | Accessible Ramps & Stair Handrails Missing | High | Residential lobby (+0.15m) & Community plinth (+0.45m, 2 steps) lack wheelchair ramps, tactile paving & stair handrails. |
| M-08 | Detailed Window Mullion / MEP / Fire Specs | Medium | Clear_Glazing U-value, timber/MS specs, fire fighting risers, earthing pits, STP/WTP & external drainage lines not modeled in SKP. |

---

## 5. Automated QA & Verification Summary

- **Sheet Fit Check (`11` A1 Sheets `A-001`..`A-011`):** `0` overflow warnings (All views fit inside printable A1 margins).
- **DXF R2018 Audit (`artisan_apartments_drawing_set.dxf`):** `0` errors, `19302` model-space entities, `11` paper-space sheets, `22` user layers (`CTB = aparts_complex-mono.ctb`).
- **ODA R2018 DWG Round-Trip (`artisan_apartments_drawing_set.dwg`):** `0` audit errors; DXF vs DWG parity = `True`.
- **Vector PDF (`artisan_apartments_drawing_set.pdf`):** `11` A1 sheets rendered cleanly in monochrome via `PyMuPdfBackend`.
