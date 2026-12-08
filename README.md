# cocoverseN

Architectural design and SketchUp model for an **80-key, low-rise luxury hotel**:
the *cocoverseN hill heritage resort*. It is planned as a "village of courts"
of single-storey and G+1 pavilions, garden courts and water, not as a hotel
block.

![Bird's-eye view](renders/16-aerial-from-the-south-west.png)

## What is here

| Path | Contents |
| --- | --- |
| [`docs/01-programme-analysis.md`](docs/01-programme-analysis.md) | Programme review, corrected totals, missing information and assumptions |
| [`docs/02-design-concept.md`](docs/02-design-concept.md) | Concept, zoning, building configuration, materials, landscape, climate, circulation |
| [`docs/03-area-statement.md`](docs/03-area-statement.md) | Required vs proposed areas (generated) |
| [`docs/04-sketchup-model.md`](docs/04-sketchup-model.md) | How to open or rebuild the model, tags, components, scenes |
| [`docs/05-drawing-set.md`](docs/05-drawing-set.md) | The architectural drawing set: sheet list, layers, QC, rebuild steps |
| [`cad/`](cad) | 32-sheet A1 working drawing set (DWG/DXF/PDF, CTB) and 3D CAD model (`cocoversen_3d.dwg` / `.dxf`) |
| [`model/cocoversen_hotel.skp`](model/cocoversen_hotel.skp) | Editable SketchUp model with 15 tags, 85 component definitions and 16 scenes |
| [`sketchup/`](sketchup) | SketchUp Ruby builder that creates the whole model, plus an offline test harness |
| [`drawings/`](drawings) | Master plan, floor plans, roof plan, zoning and circulation diagrams, sections, elevation (SVG) |
| [`renders/`](renders) | Preview images of every scene, generated from the model geometry |
| [`design/`](design) | Client programme (`programme.json`) and the generated layout data (`layout.json`) |
| [`tools/`](tools) | Python tools: master plan, area statement, drawings, `.skp` writer, previews, 2D and 3D CAD |

## Design in brief

- **Arrival sequence**: gateway pavilion → neem avenue → arrival court with
  fountain → porte-cochère → a tall, open lobby looking straight down the water
  court to the pool and the hills.
- **Public heart**: arrival pavilion, dining pavilion with a rooftop restaurant
  and terraces, and the Durbar event hall with its own forecourt.
- **Guest courts**: four G+1 courts of 20 rooms. Each court has two bars around
  a *char bagh* garden. Every room faces the landscape and is reached by an
  open gallery, not an internal corridor.
- **Service**: back-of-house is screened to the west with its own gate and
  yard. A covered service corridor links it to the event hall and the dining
  kitchen, and a perimeter buggy track serves housekeeping.
- **Architectural language**: sandstone plinths and columns, lime plaster,
  terracotta roofs with deep timber eaves, two-tier clerestory roofs on the
  public pavilions, jaali screens, chhatris, gazebos and water.

The client programme's printed subtotals leave out 1,340 m² of line items. This
design works to the corrected 8,000 m² enclosed total; see the
[programme analysis](docs/01-programme-analysis.md).

## Rebuilding everything

Requirements: Python 3.11+ with `numpy` and `Pillow`, Ruby 3.4, and SketchUp
(for `SketchUpAPI.dll`). `skp_writer.py` is Windows-only. The CAD set also needs
the packages in `tools/requirements-cad.txt` and the free ODA File Converter.

```bash
python tools/masterplan.py          # design/layout.json
python tools/area_statement.py      # docs/03-area-statement.md and layout checks
python tools/drawings.py            # drawings/*.svg
ruby   sketchup/test/run_offline.rb # run the SketchUp builder offline and check it
python tools/skp_writer.py          # model/cocoversen_hotel.skp
python tools/preview.py             # renders/*.png
python tools/drawing_set.py --oda <ODAFileConverter.exe>   # cad/*.dwg, *.dxf, *.pdf
python tools/cad_3d.py      --oda <ODAFileConverter.exe>   # cad/cocoversen_3d.dwg, .dxf
```

You can also build inside SketchUp from the Ruby Console. See
[docs/04-sketchup-model.md](docs/04-sketchup-model.md).

## Assumptions

The brief gives no site. The design assumes a 260 m × 200 m site in the
Aravalli foothills of Rajasthan, with road access from the south and views to
the north. Every assumption, and every space the programme leaves out (spa,
pool plant, front office, staff housing), is listed in the
[programme analysis](docs/01-programme-analysis.md).

---

## Standalone Typology Packages (`projects/`)

Each typology below has its own self-contained SketchUp model, CAD exports (`DWG`, `DXF`, `CTB`, `PDF`), technical verification report, and Python extraction/drafting scripts:

| Project Folder | Model | CAD Outputs | Verification Report |
| --- | --- | --- | --- |
| [`projects/01-1bhk-cottage/`](projects/01-1bhk-cottage) | `COTTAGEFINAL.skp` | [9-sheet A1 DWG/DXF/PDF](projects/01-1bhk-cottage/cad/1bhk_cottage_drawing_set.pdf) | [Analysis & Audit Report](projects/01-1bhk-cottage/docs/cottage_model_analysis_and_report.md) |
| [`projects/02-haat-workshop-complex/`](projects/02-haat-workshop-complex) | `HAATFINAL.skp` | [11-sheet A1 DWG/DXF/PDF](projects/02-haat-workshop-complex/cad/haat_workshop_complex_drawing_set.pdf) | [Analysis & Audit Report](projects/02-haat-workshop-complex/docs/haat_analysis_and_report.md) |
| [`projects/03-artisan-apartments/`](projects/03-artisan-apartments) | `APARTSFINAL.skp` | [11-sheet A1 DWG/DXF/PDF](projects/03-artisan-apartments/cad/artisan_apartments_drawing_set.pdf) | [Analysis & Audit Report](projects/03-artisan-apartments/docs/aparts_analysis_and_report.md) |
