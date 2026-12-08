# 01 — 1 BHK Heritage A-Frame Cottage

Architectural working drawing set converted from [`model/COTTAGEFINAL.skp`](model/COTTAGEFINAL.skp).

## Deliverables

- **AutoCAD R2018 DWG:** [`cad/1bhk_cottage_drawing_set.dwg`](cad/1bhk_cottage_drawing_set.dwg)
- **AutoCAD R2018 DXF:** [`cad/1bhk_cottage_drawing_set.dxf`](cad/1bhk_cottage_drawing_set.dxf)
- **Plot Style Table:** [`cad/1bhk_cottage-mono.ctb`](cad/1bhk_cottage-mono.ctb)
- **9-Sheet A1 PDF Set (`A-000` to `A-501`):** [`cad/1bhk_cottage_drawing_set.pdf`](cad/1bhk_cottage_drawing_set.pdf)
- **Technical Report & Audit:** [`docs/cottage_model_analysis_and_report.md`](docs/cottage_model_analysis_and_report.md)

## Rebuild

```bash
python tools/extract_model.py
python tools/build_cottage_set.py --oda <path/to/ODAFileConverter.exe>
```
