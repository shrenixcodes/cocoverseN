# 05 · Architectural Drawing Set (DWG / DXF / PDF)

The working drawings develop the interiors of the approved exterior model
([`model/cocoversen_hotel.skp`](../model/cocoversen_hotel.skp)). Footprints,
heights, roofs, openings and the exterior appearance are unchanged. Both the
drawings and the SketchUp model are generated from the same data
([`design/layout.json`](../design/layout.json)), so plans, elevations,
sections and the 3D model agree by construction.

| File | Contents |
| --- | --- |
| [`cad/cocoversen_drawing_set.dwg`](../cad/cocoversen_drawing_set.dwg) | AutoCAD 2018 DWG: model space at 1:1 in mm and 32 A1 sheet layouts with scaled viewports |
| [`cad/cocoversen_drawing_set.dxf`](../cad/cocoversen_drawing_set.dxf) | The same drawing as DXF R2018, with layers, dimensions, hatches and lineweights |
| [`cad/cocoversen_drawing_set.pdf`](../cad/cocoversen_drawing_set.pdf) | 32-page vector PDF at A1 (841 × 594 mm), plotted monochrome with true lineweights |
| [`cad/cocoversen-mono.ctb`](../cad/cocoversen-mono.ctb) | Monochrome plot style (all colours black, object lineweights), assigned to every layout |
| [`cad/cocoversen_3d.dwg`](../cad/cocoversen_3d.dwg) | AutoCAD 2018 3D DWG of the entire resort: buildings, interiors, furniture and site at 1:1 in mm |
| [`cad/cocoversen_3d.dxf`](../cad/cocoversen_3d.dxf) | The same 3D CAD model as DXF R2018 with 15 SketchUp layers, component blocks and 16 named views |

## Sheet list

| Sheet | Title | Scale |
| --- | --- | --- |
| A-000 | Cover sheet, drawing list and general notes | — |
| A-001 / A-002 | Site plan / roof plan | 1:500 |
| A-101 | Arrival pavilion and porte-cochère, ground floor plan | 1:100 |
| A-102 / A-103 | Dining pavilion, ground floor and rooftop plans | 1:100 |
| A-104 | Durbar event hall, ground floor plan | 1:100 |
| A-105 / A-106 | Back-of-house, ground floor plan in two parts (match line at +79.000 N) | 1:100 |
| A-107 / A-108 | Guest court C3 (typical), ground and first floor plans | 1:100 |
| A-109 | Gateway pavilion, plan and four elevations | 1:100 |
| A-201 – A-210 | Four elevations of each building, two per sheet | 1:100 |
| A-301 – A-304 | Sections A-A to H-H (transverse and longitudinal, through stairs and key spaces) | 1:100 |
| A-501 / A-502 | Enlarged toilet plans (arrival, dining, event hall, staff) | 1:25 |
| A-503 | Enlarged typical guest room, ground and first floor | 1:25 |
| A-504 | Staircase details: core plans 1:50, stair section 1:25 | 1:50, 1:25 |
| A-601 | Door, window and shutter schedule | — |
| A-602 | Area schedule (programme vs designed) | — |

C4 is identical to C3. C1 and C2 are mirror images, as noted on the plans.

## What the drawings contain

- **Plans:**
  - Cut walls with poche, merged into continuous outlines: external 300, internal 150.
  - Doors with leaf and swing (single, double, sliding glazed, roller shutter).
  - Windows with sills. High-level ventilators are dashed above the cut plane.
  - Columns, stairs with UP/DN arrows and riser/tread data, lifts.
  - Furniture, sanitary and kitchen fixtures.
  - Room labels with room numbers, area, internal clear size and floor level.
  - Three dimension chains on every facade: openings, walls, overall.
  - Opening marks keyed to the schedule, section markers and a north arrow.
  - Overhead eaves and slab edges dashed.
- **Elevations:**
  - Projected from the 3D geometry with true hidden-line removal.
  - Tiled two-tier roofs, clerestories, columns, jaali screens, railings and parapets.
  - Level markers (ground, floor, eave, ridge, parapet).
  - Vertical dimension chains including typical sill and head heights.
  - Material notes.
- **Sections:**
  - Cut walls, slabs, plinths, roofs (tile build-up and timber ceiling) and stairs with waist slabs.
  - Intersected furniture.
  - Elevation of the building beyond.
  - Schematic strip footings, room names, levels and floor-to-floor dimensions.
- **Details and schedules:**
  - Enlarged toilet and guest-room plans with internal dimensions.
  - Stair section with riser, tread, landing and handrail data.
  - Door, window and shutter schedule.
  - Area schedule.

## Layers and lineweights

| Layer | Lineweight | Use |
| --- | --- | --- |
| A-WALL-EXT | 0.50 | External walls (cut) |
| A-WALL-INT | 0.30 | Internal walls and partitions (cut) |
| S-COLS / S-STRC | 0.50 / 0.40 | Columns; slabs, beams, footings, plinths |
| A-ELEV / A-ROOF | 0.35 | Elevation outlines, roof outlines |
| A-DOOR / A-GLAZ / A-STAIR / A-RAIL | 0.25 | Doors, windows, stairs, railings |
| A-FURN / P-SANR / A-KITCH | 0.18 | Furniture, sanitary fixtures, kitchen equipment |
| A-ELEV-DETL / A-FLOR / A-SITE | 0.18 | Secondary elevation lines, floor edges, site |
| A-HIDDEN | 0.18 dashed | Hidden and overhead elements |
| A-SECT | 0.35 phantom | Section cut lines and markers |
| A-GRID | 0.13 centre | Centre lines |
| A-ANNO-DIMS / A-ANNO-TEXT / A-ANNO-SYMB | 0.13 / 0.15 / 0.15 | Dimensions, labels, symbols |
| A-WALL-HATCH / S-STRC-HATCH / A-HATCH | 0.09 | Hatches |
| A-ANNO-TTLB | 0.35 | Sheet border and title block |
| A-VPORT | not plotted | Viewports |

Dimension styles A-25, A-50, A-100, A-200 and A-500 use architectural ticks
with 2 mm text at the plotted scale. Text uses the `ARCH` style (Arial).

## Quality control

Every build of `tools/drawing_set.py` runs these checks and fails if any of them fail:

- **Door swings:** no door leaf sweeps over furniture or a fixture.
- **Room access:** every enclosed room has a door or an opening.
- **Stairs:** every stair connects two floor levels.
- **Schedule marks:** marks are unique.
- **Sheet fit:** every drawing fits its A1 sheet at the stated scale.
- **DXF audit:** the DXF is re-read and audited, and must have no errors.
- **DWG round trip:** the DWG is converted back and must have the same entity count as the DXF.

Areas are checked against the programme by `tools/area_statement.py`.

## 3D CAD model (`cocoversen_3d.dwg` / `.dxf`)

`tools/cad_3d.py` exports the full SketchUp scene to 3D DXF and DWG. It reads `sketchup/out/scene.json`, which `ruby sketchup/test/run_offline.rb` writes and git does not track. The export is in millimetres (`$INSUNITS = 4`, `1:1`), so it aligns with [`cad/cocoversen_drawing_set.dwg`](../cad/cocoversen_drawing_set.dwg).

- **Geometry & blocks:** 85 component `BLOCK` definitions placed via 2,313 `INSERT` references, 15 building level/service wrapper blocks, and 25,960 `3DFACE` polygons carrying SketchUp true RGB colours, nearest ACI colours and glazing/water transparency.
- **15 layers (matching SketchUp):** `0` plus `Site`, `Level 0 - Ground floor`, `Level 1 - First floor`, `Structure`, `External walls`, `Internal walls`, `Doors & windows`, `Roofs`, `Furniture`, `Landscape`, `Water features`, `Lighting`, `Circulation` and `Service areas`. Turn off or freeze element layers (`Roofs`, `Furniture`, `Landscape`, etc.) to hide categories across the model; freeze `Level 0 - Ground floor`, `Level 1 - First floor` or `Service areas` to hide whole floors or the back-of-house zone.
- **Views & verification:** includes 16 named `VIEW`s matching the SketchUp scenes, an aerial 3D opening `*Active` viewport, a 0-error `ezdxf` audit and strict entity-count parity after ODA DWG conversion.

## Rebuilding

```bash
pip install -r requirements.txt
python tools/drawing_set.py --oda "C:/Program Files/ODA/ODAFileConverter 26.x/ODAFileConverter.exe"
python tools/cad_3d.py --oda "C:/Program Files/ODA/ODAFileConverter 26.x/ODAFileConverter.exe"
```

The full build, including the 32-page PDF, takes about 8 minutes. Use
`--no-pdf`, `--no-dwg` or `--only A-101,A-301` for faster iterations.

## Information not available from the model or programme

These items were not invented. They are shown schematically or left for confirmation:

- **Foundations:** soil data and structural design were not provided. Strip
  footings are schematic only and are noted as such on every section.
- **Structure:** the frame is assumed to be load-bearing masonry with RCC
  slabs and sandstone verandah columns. No structural grid was given.
- **MEP, fire and accessibility:** shafts, services and fire strategy are not
  drawn. One accessible WC is provided in each toilet block wide enough to
  take one (arrival pavilion and staff toilets).
- **Site, setbacks and orientation:** these remain assumptions (see A-000 and
  [01-programme-analysis.md](01-programme-analysis.md)).
- **Client name and authorship:** left blank in the title block.
