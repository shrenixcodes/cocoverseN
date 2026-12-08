# 03 — Artisan Apartments (`40 × 2BHK`) & Community Hub

Architectural working drawing set converted from [`model/APARTSFINAL.skp`](model/APARTSFINAL.skp).

## Deliverables

- **AutoCAD R2018 DWG:** [`cad/artisan_apartments_drawing_set.dwg`](cad/artisan_apartments_drawing_set.dwg)
- **AutoCAD R2018 DXF:** [`cad/artisan_apartments_drawing_set.dxf`](cad/artisan_apartments_drawing_set.dxf)
- **Plot Style Table:** [`cad/aparts_complex-mono.ctb`](cad/aparts_complex-mono.ctb)
- **11-Sheet A1 PDF Set (`A-001` to `A-011`):** [`cad/artisan_apartments_drawing_set.pdf`](cad/artisan_apartments_drawing_set.pdf)
- **Analysis, Area Statement & Audit Report:** [`docs/aparts_analysis_and_report.md`](docs/aparts_analysis_and_report.md)

## Rebuild

```bash
python tools/extract_model.py
python tools/build_aparts_set.py --oda <path/to/ODAFileConverter.exe>
```
