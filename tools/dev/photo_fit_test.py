import sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import openpyxl
from app.services import excel as X
T, OUT, IMG = sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
anchors = ["A11", "A56", "A76", "A103", "A123", "A150", "A170", "A197", "A217", "A244", "A264", "A292"]
cats, photos, mp = [], [], {}
for i, a in enumerate(anchors):
    k = f"c{i}"
    cats.append({"key": k, "label": k}); mp[k] = a
    photos.append({"category": k, "path": str(IMG / f"{k}.jpg"), "ocr_serial": ""})
cfg = {"mapped": True, "sheet_log": "LOG", "sheet_detail": "Lokasi_0001", "log": {"start_row": 3, "columns": {}},
       "detail": {"location_cells": {"B9": "nama_lokasi"}, "static_cells": {}, "inventory": {"start_row": 32, "max_rows": 5, "cols": {}},
                  "photos": mp, "photo_w": 600}}
loc = {"id": 1, "code": "KDK_00099", "name": "Koperasi Desa Salino", "data": {"nama_lokasi": "Koperasi Desa Salino"}, "inventory": [], "photos": photos}
out = OUT / "t.xlsx"
X.build_workbook(T, cfg, [loc], str(out), cats)
wb = openpyxl.load_workbook(out); del wb["LOG"]; wb.save(out)
ws = wb.worksheets[0]
print('breaks', [b.id for b in ws.row_breaks.brk])
for img in ws._images:
    m = img.anchor._from; ext = img.anchor.ext
    a = next(a for a in anchors if X.photo_area(ws, a).min_row == m.row + 1)
    rng = X.photo_area(ws, a)
    ah = sum(X._row_pt(ws, r) for r in range(rng.min_row, rng.max_row + 1))
    top = m.rowOff / 12700; h = ext.height / 12700
    aw6 = sum(X._col_px(ws, c, 6) for c in range(rng.min_col, rng.max_col + 1))
    left = m.colOff / 9525; w = ext.width / 9525
    print(f"{a:5} img {w:4.0f}x{h*96/72:4.0f}px | top {top:4.1f}pt bottom {ah-top-h:4.1f}pt | left {left:4.0f}px right {aw6-left-w:4.0f}px (Aptos)")
