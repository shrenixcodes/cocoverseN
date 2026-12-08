# cocoverseN

Architectural design, 3D models and AutoCAD working drawings for four projects:

- **An 80-key luxury resort**, designed from a client brief and area programme.
- **Three existing SketchUp models** converted into complete drawing sets.

![cocoverseN hill heritage resort, aerial view](docs/images/hotel-3d.jpg)

## Projects

| | Project | What it is | Drawing set |
| --- | --- | --- | --- |
| <img src="docs/images/hotel-3d.jpg" width="240" alt="Resort"> | **[00 · cocoverseN Hill Heritage Resort](#00--cocoversen-hill-heritage-resort)** | 80-key low-rise resort: pavilions, four guest courts, water court, pool terrace. Designed in this repository. | 32 A1 sheets + 3D CAD model |
| <img src="projects/01-1bhk-cottage/docs/images/cottage-3d.jpg" width="240" alt="Cottage"> | **[01 · 1 BHK A-Frame Cottage](projects/01-1bhk-cottage)** | A-frame bedroom wing with a flat-roofed glass living pavilion on a raised deck. | 9 A1 sheets |
| <img src="projects/02-haat-workshop-complex/docs/images/haat-3d.jpg" width="240" alt="Haat"> | **[02 · Haat / Workshop Complex](projects/02-haat-workshop-complex)** | 16 craft shops in four pitched-roof pavilions on timber boardwalks, linked by a central bridge. | 11 A1 sheets |
| <img src="projects/03-artisan-apartments/docs/images/apartments-3d.jpg" width="240" alt="Apartments"> | **[03 · Artisan Apartments & Community Hub](projects/03-artisan-apartments)** | Five stilt + 4 storey blocks with 40 two-bedroom flats, plus community and service buildings. | 11 A1 sheets |

## Which file do I need?

Every drawing set comes in the same formats.

| I want to… | Use | Notes |
| --- | --- | --- |
| View or print the drawings | `cad/*.pdf` | A1 sheets, vector, monochrome with true lineweights |
| Edit in AutoCAD, BricsCAD or DraftSight | `cad/*.dwg` and `cad/*.ctb` | AutoCAD 2018 format. Model space at 1:1 in mm, one layout tab per sheet. Keep the `.ctb` beside the DWG for plotting. |
| Open in any other CAD program | `cad/*.dxf` | Same drawing as the DWG |
| Work with the 3D model | `model/*.skp` | SketchUp 2021 or newer, or the free SketchUp Viewer |
| See the resort in 3D inside AutoCAD | [`cad/cocoversen_3d.dwg`](cad/cocoversen_3d.dwg) | Whole resort as 3D geometry with the 15 SketchUp layers and 16 named views |

---

## 00 · cocoverseN Hill Heritage Resort

An 80-key resort planned as a *village of courts*. Single-storey and G+1
pavilions sit around gardens and water instead of a hotel block.

- **Arrival:** the gateway pavilion and avenue lead to a porte-cochère. From
  there, a two-tier, clerestory-lit lobby looks straight down the water court
  to the pool terrace.
- **Guest rooms:** four guest courts of 20 rooms each. Every room faces the
  landscape and is reached by an open gallery.
- **Back-of-house:** screened to the west, with its own gate and service routes.

<p align="center"><img src="docs/images/hotel-tour.gif" width="800" alt="Tour of the 16 model scenes"></p>

| Figure | Value |
| --- | --- |
| Programme (corrected) | 8,000 m² enclosed. The client sheet's subtotals omit 1,340 m². |
| Designed | 8,143 m² against the programme (+1.8 %), ground coverage 13.4 % |
| Height | No building above G+1. Highest ridge +14.75 m (lobby). |
| Model | 15 tags, 85 component definitions, 16 scenes |
| Drawings | 32 A1 sheets: plans, elevations, sections, enlarged details, schedules |

### Drawing set

<table>
<tr>
<td><img src="docs/images/hotel-sheet-a-101.png" alt="A-101 plan"><br><sub>A-101 · Arrival pavilion ground floor plan, 1:100</sub></td>
<td><img src="docs/images/hotel-sheet-a-201.png" alt="A-201 elevations"><br><sub>A-201 · South and north elevations, 1:100</sub></td>
</tr>
<tr>
<td><img src="docs/images/hotel-sheet-a-303.png" alt="A-303 sections"><br><sub>A-303 · Sections through the guest rooms and stair core, 1:100</sub></td>
<td><img src="docs/images/hotel-sheet-a-503.png" alt="A-503 guest room"><br><sub>A-503 · Enlarged typical guest room, 1:25</sub></td>
</tr>
</table>

<p align="center"><img src="docs/images/hotel-detail.png" width="560" alt="Detail of the enlarged guest room plan"><br>
<sub>Detail from A-503: cut walls, door swings, fixtures, room tag and internal dimensions</sub></p>

<details>
<summary>All 32 sheets (animated)</summary>
<p align="center"><img src="docs/images/hotel-drawing-set.gif" width="800" alt="All 32 sheets"></p>
</details>

| Deliverable | File |
| --- | --- |
| Drawing set | [`cad/cocoversen_drawing_set.pdf`](cad/cocoversen_drawing_set.pdf) · [`.dwg`](cad/cocoversen_drawing_set.dwg) · [`.dxf`](cad/cocoversen_drawing_set.dxf) · [`cocoversen-mono.ctb`](cad/cocoversen-mono.ctb) |
| 3D CAD model | [`cad/cocoversen_3d.dwg`](cad/cocoversen_3d.dwg) · [`.dxf`](cad/cocoversen_3d.dxf) |
| SketchUp model | [`model/cocoversen_hotel.skp`](model/cocoversen_hotel.skp) |
| Preview renders | [`renders/`](renders) (16 scenes) |
| Concept drawings | [`drawings/`](drawings) (master plan, zoning, circulation, sections, SVG) |

| Document | Contents |
| --- | --- |
| [01 · Programme analysis](docs/01-programme-analysis.md) | Brief review, corrected totals, missing information, assumptions |
| [02 · Design concept](docs/02-design-concept.md) | Zoning, buildings, materials, landscape, climate, circulation |
| [03 · Area statement](docs/03-area-statement.md) | Every programme line, required vs designed |
| [04 · SketchUp model](docs/04-sketchup-model.md) | Opening and rebuilding the model; tags, components, scenes |
| [05 · Drawing set](docs/05-drawing-set.md) | Sheet list, layers and lineweights, QC checks, 3D CAD model |

---

## 01 · 1 BHK A-Frame Cottage

<img src="projects/01-1bhk-cottage/docs/images/cottage-3d.jpg" width="100%" alt="Cottage">

Converted from [`COTTAGEFINAL.skp`](projects/01-1bhk-cottage/model/COTTAGEFINAL.skp):
9 A1 sheets covering plans, all elevations, three sections, roof and step
details, and schedules. Gaps in the model, such as the bathroom door and
sanitary fixtures, are flagged on the drawings, not invented.
**[Project page →](projects/01-1bhk-cottage)**

## 02 · Haat / Workshop Complex

<img src="projects/02-haat-workshop-complex/docs/images/haat-3d.jpg" width="100%" alt="Haat complex">

Converted from [`HAATFINAL.skp`](projects/02-haat-workshop-complex/model/HAATFINAL.skp):
11 A1 sheets for 16 shops on raised timber decks. The set includes grids,
shop schedules, roof plan, sections and construction details.
**[Project page →](projects/02-haat-workshop-complex)**

## 03 · Artisan Apartments & Community Hub

<img src="projects/03-artisan-apartments/docs/images/apartments-3d.jpg" width="100%" alt="Artisan apartments">

Converted from [`APARTSFINAL.skp`](projects/03-artisan-apartments/model/APARTSFINAL.skp):
11 A1 sheets covering the site, the five blocks, a typical 2BHK unit and the
community hub, with a 40-unit schedule.
**[Project page →](projects/03-artisan-apartments)**

---

## Repository layout

```text
cad/          Resort drawing set (DWG, DXF, PDF, CTB) and 3D CAD model
design/       Client programme and the generated layout data (single source of truth)
docs/         Resort documentation and README images
drawings/     Resort concept drawings (SVG)
model/        Resort SketchUp model
renders/      Resort preview renders (16 scenes)
sketchup/     SketchUp Ruby builder and offline test harness
tools/        Resort pipeline: master plan, areas, drawings, .skp writer, previews, CAD, doc images
projects/     The three converted projects, each with model/, cad/, docs/, out/ and tools/
```

## Rebuilding

The committed files are complete; nothing needs rebuilding to use them. To
regenerate them, you need:

- Python 3.11+ with `pip install -r requirements.txt`
- Ruby 3.4, for the resort's SketchUp builder test harness
- SketchUp 2021+ installed, for `SketchUpAPI.dll`. Set `SKETCHUP_SDK` if it is not in the default folder.
- The free [ODA File Converter](https://www.opendesign.com/guestfiles/oda_file_converter), for DWG output

```bash
# Resort
python tools/masterplan.py && python tools/area_statement.py && python tools/drawings.py
ruby   sketchup/test/run_offline.rb && python tools/skp_writer.py && python tools/preview.py
python tools/drawing_set.py --oda <ODAFileConverter.exe>
python tools/cad_3d.py      --oda <ODAFileConverter.exe>

# Converted projects (run inside each projects/<name>/ folder)
python tools/extract_model.py
python tools/build_<cottage|haat|aparts>_set.py --oda <ODAFileConverter.exe>

# README images
python tools/doc_media.py
```

## Quality checks

Every generator checks its own output:

- **Areas:** checked against the programme (`tools/area_statement.py`).
- **Model build:** the SketchUp builder runs against an API test double that
  rejects invalid geometry (`sketchup/test/run_offline.rb`).
- **Resort plans:** door swings, room access and stair continuity are checked.
- **CAD files:** each DXF is audited, and each DWG is converted back and
  compared entity for entity.
- **Sheets:** every sheet is checked to fit A1 at its stated scale.

## Assumptions and limits

- **Resort site:** the brief gives no site. A 260 × 200 m site in the Aravalli
  foothills, Rajasthan, is assumed, and every assumption is listed in
  [docs/01](docs/01-programme-analysis.md).
- **Converted projects:** the drawings show those models as they are. Missing
  or ambiguous items are listed in each project's report and flagged on the
  sheets, not invented.
- **Foundations, structure and services** are schematic or by others in every
  set. The PDFs and previews are not photoreal renders.
