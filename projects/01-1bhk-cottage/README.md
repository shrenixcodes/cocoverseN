# 01 · 1 BHK A-Frame Cottage

![Cottage, south-west three-quarter view](docs/images/cottage-3d.jpg)

AutoCAD working drawings converted from the SketchUp model
[`model/COTTAGEFINAL.skp`](model/COTTAGEFINAL.skp): an A-frame bedroom wing
joined to a flat-roofed glass living pavilion on a raised timber deck. The
model is geolocated at Dehradun (30.3165° N, 78.0322° E), with +Y as true north.

| | |
| --- | --- |
| Floor level | FFL +0.600 (540 concrete plinth + 60 timber deck) |
| A-frame wing | 6.6 × 9.0 m, 59.5° roof, ridge +6.250 |
| Glass pavilion | 6.0 × 5.5 m, flat green roof at +4.200, clear height 3.2 m |
| Spaces | Covered porch, bedroom, rear bath compartment, living / dining / pantry |

## Deliverables

| File | Contents |
| --- | --- |
| [`cad/1bhk_cottage_drawing_set.pdf`](cad/1bhk_cottage_drawing_set.pdf) | 9 A1 sheets, vector, ready to print |
| [`cad/1bhk_cottage_drawing_set.dwg`](cad/1bhk_cottage_drawing_set.dwg) | AutoCAD 2018: model space 1:1 in mm, one layout per sheet |
| [`cad/1bhk_cottage_drawing_set.dxf`](cad/1bhk_cottage_drawing_set.dxf) | Same drawing as DXF |
| [`cad/1bhk_cottage-mono.ctb`](cad/1bhk_cottage-mono.ctb) | Monochrome plot style |
| [`docs/cottage_model_analysis_and_report.md`](docs/cottage_model_analysis_and_report.md) | Model analysis, schedules and missing-information report |

## Sheets

| Sheet | Title | Scale |
| --- | --- | --- |
| A-000 | Cover sheet, drawing index and model overview | — |
| A-101 | Ground floor plan (cut at +1.500) and site / roof plan | 1:50, 1:100 |
| A-201 | South and north elevations | 1:50 |
| A-202 | East and west elevations | 1:50 |
| A-301 | Sections A-A (transverse) and B-B (longitudinal) | 1:50 |
| A-302 | Section C-C and enlarged rear bathroom plan | 1:50, 1:20 |
| A-401 | Roof, eaves, gutter and skylight details D1–D4 | 1:10 |
| A-402 | Entrance steps, balustrade and pivot glazing details D5–D6 | 1:20, 1:25 |
| A-501 | Level, space, opening and missing-information schedules | — |

<table>
<tr>
<td><img src="docs/images/cottage-sheet-a-101.png" alt="A-101"><br><sub>A-101 · Ground floor plan</sub></td>
<td><img src="docs/images/cottage-sheet-a-201.png" alt="A-201"><br><sub>A-201 · South and north elevations</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/images/cottage-sheet-a-301.png" alt="A-301"><br><sub>A-301 · Sections A-A and B-B</sub></td>
</tr>
</table>

## Information missing from the model

These items are flagged on the drawings and in the
[report](docs/cottage_model_analysis_and_report.md); nothing was invented:

- No doorway is cut in the bedroom / bathroom partition, and no sanitary fixtures are modelled.
- No door leaves on the bedroom opening, and no operable porch door.
- No wardrobe or pantry appliances.
- No foundations or structural build-ups. Footings are drawn as indicative only.
- Small model anomalies: an ungrouped curb strip, and two overlapping roof groups.
- No site boundary, setbacks or contours.

## Rebuild

From this folder, with the root `requirements.txt` installed and SketchUp 2021+ on the machine:

```bash
python tools/extract_model.py                                   # model/COTTAGEFINAL.skp -> out/model_extract.json
python tools/build_cottage_set.py --oda <ODAFileConverter.exe>  # cad/*.dxf, *.dwg, *.pdf, *.ctb
```
