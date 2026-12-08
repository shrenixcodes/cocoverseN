# 02 — Haat / Workshop Complex (16 Pavilions)

Architectural working drawing set converted from [`model/HAATFINAL.skp`](model/HAATFINAL.skp).

## Deliverables

- **AutoCAD R2018 DWG:** [`cad/haat_workshop_complex_drawing_set.dwg`](cad/haat_workshop_complex_drawing_set.dwg)
- **AutoCAD R2018 DXF:** [`cad/haat_workshop_complex_drawing_set.dxf`](cad/haat_workshop_complex_drawing_set.dxf)
- **Plot Style Table:** [`cad/haat_complex-mono.ctb`](cad/haat_complex-mono.ctb)
- **11-Sheet A1 PDF Set (`A-001` to `A-011`):** [`cad/haat_workshop_complex_drawing_set.pdf`](cad/haat_workshop_complex_drawing_set.pdf)
- **Analysis, Area Statement & Audit Report:** [`docs/haat_analysis_and_report.md`](docs/haat_analysis_and_report.md)

## Rebuild

```bash
python tools/extract_model.py
python tools/build_haat_set.py --oda <path/to/ODAFileConverter.exe>
```
