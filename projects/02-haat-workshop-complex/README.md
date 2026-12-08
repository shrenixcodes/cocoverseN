# 02 · Haat / Workshop Complex

![Haat complex, aerial view from the south-west](docs/images/haat-3d.jpg)

AutoCAD working drawings converted from the SketchUp model
[`model/HAATFINAL.skp`](model/HAATFINAL.skp): 16 craft workshops in four
pavilion clusters. The clusters sit on two parallel timber boardwalks joined by
a central bridge across an open courtyard.

| | |
| --- | --- |
| Datum | Courtyard ground ±0.000 (model Z −0.500 normalised) |
| Decks | FFL +0.640 on 89 piers (140 × 140 mm); six five-step entry stairs |
| Shops | 16 × 3.50 × 4.00 m (14.00 m² gross, 11.98 m² clear), open to the boardwalk |
| Roof | 37.8° side wings, flat central canopies at +6.747, ridge +6.909 |
| Elevated deck area | 722.28 m² (boardwalks, bridge, shops, stairs) |

## Deliverables

| File | Contents |
| --- | --- |
| [`cad/haat_workshop_complex_drawing_set.pdf`](cad/haat_workshop_complex_drawing_set.pdf) | 11 A1 sheets, vector, ready to print |
| [`cad/haat_workshop_complex_drawing_set.dwg`](cad/haat_workshop_complex_drawing_set.dwg) | AutoCAD 2018: model space 1:1 in mm, one layout per sheet |
| [`cad/haat_workshop_complex_drawing_set.dxf`](cad/haat_workshop_complex_drawing_set.dxf) | Same drawing as DXF |
| [`cad/haat_complex-mono.ctb`](cad/haat_complex-mono.ctb) | Monochrome plot style |
| [`docs/haat_analysis_and_report.md`](docs/haat_analysis_and_report.md) | Model analysis, area statement, shop schedule and missing-information report |

## Sheets

| Sheet | Title | Scale |
| --- | --- | --- |
| A-001 | General notes, model summary and drawing index | — |
| A-002 | Overall site / layout plan | 1:200 |
| A-003 | Overall dimensioned floor plan, grids 1–8 / A–H, shops S-01–S-16 | 1:100 |
| A-004 | Detailed shop plans: SW cluster, standard bay, open-jali variant | 1:50, 1:25 |
| A-005 | Roof plan | 1:100 |
| A-006 | North and south elevations | 1:100 |
| A-007 | East and west elevations | 1:100 |
| A-008 | Longitudinal sections L1-L1 and L2-L2 | 1:100 |
| A-009 | Transverse sections T1-T1, T2-T2 and enlarged section | 1:100, 1:50 |
| A-010 | Construction details D1–D5 | 1:10, 1:20 |
| A-011 | Level schedule, area statement, shop schedule, missing information | — |

<table>
<tr>
<td><img src="docs/images/haat-sheet-a-003.png" alt="A-003"><br><sub>A-003 · Overall floor plan</sub></td>
<td><img src="docs/images/haat-sheet-a-006.png" alt="A-006"><br><sub>A-006 · North and south elevations</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/images/haat-sheet-a-009.png" alt="A-009"><br><sub>A-009 · Transverse sections</sub></td>
</tr>
</table>

## Information missing from the model

These items are flagged on the drawings and in the
[report](docs/haat_analysis_and_report.md); nothing was invented:

- Wall and roof panels are modelled with zero thickness.
- No shop doors or shutters, and no stair or walkway handrails.
- No foundations or base shoes below the piers.
- The flat canopies have no fall and no gutters.
- Four stray jali screens sit about 49 m north of the complex.
- Shops S-12 and S-16 omit the lower translucent backing behind the jalis.

## Rebuild

From this folder, with the root `requirements.txt` installed and SketchUp 2021+ on the machine:

```bash
python tools/extract_model.py                                # model/HAATFINAL.skp -> out/model_extract.json
python tools/build_haat_set.py --oda <ODAFileConverter.exe>  # cad/*.dxf, *.dwg, *.pdf, *.ctb
```
