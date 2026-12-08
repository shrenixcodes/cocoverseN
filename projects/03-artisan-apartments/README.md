# 03 · Artisan Apartments & Community Hub

![Artisan Apartments, aerial view from the south-west](docs/images/apartments-3d.jpg)

AutoCAD working drawings converted from the SketchUp model
[`model/APARTSFINAL.skp`](model/APARTSFINAL.skp). Five residential blocks
around a central plaza hold 40 two-bedroom flats, with community and service
buildings along the south edge. The model is geolocated at 30.3165° N,
78.0322° E, with +Y as true north.

| | |
| --- | --- |
| Site | 124.68 × 82.79 m inside the boundary wall (10,322 m²) |
| Blocks | Five blocks, A–E: stilt parking + 4 residential floors, 8 flats per block |
| Levels | Stilt +0.150; floors +3.450 / +6.600 / +9.750 / +12.900; roof +16.050; core roof +18.750 |
| Flats | 40 × 2BHK: 63.84 m² enclosed + 6.08 m² balcony = 69.92 m² each |
| Community | Security cabin, electrical / storage, community room, multipurpose hall (428.7 m²) |

## Deliverables

| File | Contents |
| --- | --- |
| [`cad/artisan_apartments_drawing_set.pdf`](cad/artisan_apartments_drawing_set.pdf) | 11 A1 sheets, vector, ready to print |
| [`cad/artisan_apartments_drawing_set.dwg`](cad/artisan_apartments_drawing_set.dwg) | AutoCAD 2018: model space 1:1 in mm, one layout per sheet |
| [`cad/artisan_apartments_drawing_set.dxf`](cad/artisan_apartments_drawing_set.dxf) | Same drawing as DXF |
| [`cad/aparts_complex-mono.ctb`](cad/aparts_complex-mono.ctb) | Monochrome plot style |
| [`docs/aparts_analysis_and_report.md`](docs/aparts_analysis_and_report.md) | Model analysis, area statement, unit and opening schedules, missing-information report |

## Sheets

| Sheet | Title | Scale |
| --- | --- | --- |
| A-001 | General notes, model summary, layer standard and drawing index | — |
| A-002 | Overall site plan and enlarged courtyard plan | 1:500, 1:250 |
| A-003 | Overall dimensioned floor plan | 1:200 |
| A-004 | Typical block floors, stilt level, enlarged 2BHK unit, community hub plans | 1:150, 1:100, 1:50 |
| A-005 | Complex and typical block roof plans | 1:250, 1:100 |
| A-006 | North and south elevations | 1:250 |
| A-007 | East and west elevations | 1:200 |
| A-008 | Longitudinal sections L1-L1 and L2-L2 | 1:200 |
| A-009 | Transverse sections and enlarged block section | 1:250, 1:100 |
| A-010 | Construction details D1–D5 | 1:15, 1:25 |
| A-011 | Level schedule, area statement, unit and opening schedules, missing information | — |

<table>
<tr>
<td><img src="docs/images/apartments-sheet-a-002.png" alt="A-002"><br><sub>A-002 · Site plan</sub></td>
<td><img src="docs/images/apartments-sheet-a-004.png" alt="A-004"><br><sub>A-004 · Block, unit and community hub plans</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/images/apartments-sheet-a-006.png" alt="A-006"><br><sub>A-006 · North and south elevations</sub></td>
</tr>
</table>

## Information missing from the model

These items are flagged on the drawings and in the
[report](docs/aparts_analysis_and_report.md); nothing was invented:

- Flat interiors are unpartitioned shells, with one internal wall per flat.
- No stair flights or lift shafts inside the cores.
- Community hub interiors are unpartitioned: no WCs, laundry fit-out or switchgear.
- No foundations, roof falls, scuppers or tanks.
- No accessibility ramps or handrails.

## Rebuild

From this folder, with the root `requirements.txt` installed and SketchUp 2021+ on the machine:

```bash
python tools/extract_model.py                                 # model/APARTSFINAL.skp -> out/model_extract.json
python tools/build_aparts_set.py --oda <ODAFileConverter.exe> # cad/*.dxf, *.dwg, *.pdf, *.ctb
```
