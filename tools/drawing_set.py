"""Build the architectural working drawing set: DXF, DWG and PDF.

    python tools/drawing_set.py [--oda "C:/Program Files/ODA/ODAFileConverter/ODAFileConverter.exe"]
                                [--only A-101,A-201] [--no-pdf] [--no-dwg]

Needs the packages in tools/requirements-cad.txt. The DWG is written by the
free ODA File Converter (https://www.opendesign.com/guestfiles/oda_file_converter);
pass its path with --oda or set ODA_FILE_CONVERTER. Writes to cad/.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import ezdxf
import pymupdf
from ezdxf.addons import acadctb, odafc
from ezdxf.addons.drawing import Frontend, RenderContext, config, layout as dlayout
from ezdxf.addons.drawing import pymupdf as pdf_backend

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cad import qc  # noqa: E402
from cad.sheets import CTB, SHEET_H, SHEET_W, build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cad"
NAME = "cocoversen_drawing_set"


def write_ctb(path: Path):
    ctb = acadctb.new_ctb()
    for i in range(1, 256):
        style = ctb[i]
        style.color = (0, 0, 0)
        style.lineweight = acadctb.OBJECT_LINEWEIGHT
        style.screen = 100
    ctb.save(str(path))


def render_pdf(doc, names, path: Path):
    ctx = RenderContext(doc)
    cfg = config.Configuration(color_policy=config.ColorPolicy.BLACK,
                               lineweight_policy=config.LineweightPolicy.ABSOLUTE,
                               background_policy=config.BackgroundPolicy.WHITE)
    page = dlayout.Page(SHEET_W, SHEET_H, dlayout.Units.mm)
    out = pymupdf.open()
    for name in names:
        lay = doc.layouts.get(name)
        backend = pdf_backend.PyMuPdfBackend()
        ctx.set_current_layout(lay)
        Frontend(ctx, backend, config=cfg).draw_layout(lay)
        out.insert_pdf(pymupdf.open("pdf", backend.get_pdf_bytes(page)))
        print(f"  pdf page {name}", flush=True)
    out.set_metadata({"title": "cocoverseN Hill Heritage Resort - Architectural Drawing Set",
                      "subject": "Plans, elevations, sections, details and schedules", "creator": "tools/drawing_set.py"})
    out.save(str(path), garbage=3, deflate=True)
    return out.page_count


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--oda", default=os.environ.get("ODA_FILE_CONVERTER"))
    ap.add_argument("--only", default=None, help="comma-separated sheet numbers for the PDF")
    ap.add_argument("--no-pdf", action="store_true")
    ap.add_argument("--no-dwg", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    t0 = time.time()
    problems = qc.run()
    print(f"Planning QC: {len(problems)} problems (door swings, room access, stair continuity, schedule marks)")
    doc, sheets = build(problems)
    write_ctb(OUT / CTB)
    dxf_path = OUT / f"{NAME}.dxf"
    doc.saveas(dxf_path)
    print(f"DXF: {dxf_path.relative_to(ROOT)} ({dxf_path.stat().st_size / 1e6:.1f} MB), "
          f"{len(doc.modelspace())} model space entities, {len(sheets)} sheets, {time.time() - t0:.0f}s")

    # Re-open and audit the DXF.
    re = ezdxf.readfile(dxf_path)
    auditor = re.audit()
    print(f"DXF audit: {len(auditor.errors)} errors, {len(auditor.fixes)} fixes")
    if auditor.errors:
        problems += [f"DXF audit: {e.message}" for e in auditor.errors[:10]]

    if not args.no_pdf:
        names = [s.number for s in sheets if not args.only or s.number in args.only.split(",")]
        pages = render_pdf(doc, names, OUT / f"{NAME}.pdf")
        print(f"PDF: {pages} pages")

    if not args.no_dwg:
        if not args.oda:
            problems.append("DWG not written: pass --oda or set ODA_FILE_CONVERTER")
        else:
            ezdxf.options.set("odafc-addon", "win_exec_path", args.oda)
            dwg_path = OUT / f"{NAME}.dwg"
            odafc.export_dwg(doc, str(dwg_path), version="R2018", replace=True)
            back = odafc.readfile(str(dwg_path))
            print(f"DWG: {dwg_path.relative_to(ROOT)} ({dwg_path.stat().st_size / 1e6:.1f} MB); reopened with "
                  f"{len(back.modelspace())} model space entities, {len(back.layouts) - 1} sheet layouts, "
                  f"{len(back.layers)} layers")
            if len(back.modelspace()) != len(doc.modelspace()):
                problems.append(f"DWG round trip changed the entity count: {len(doc.modelspace())} -> "
                                f"{len(back.modelspace())}")

    if problems:
        print("PROBLEMS:")
        for p in problems:
            print(" -", p)
        return 1
    print(f"OK in {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
