"""Tulis data ke SALINAN template Excel (format asli dipertahankan).

Pendekatan config-driven: mapping kolom LOG, anchor tabel inventory, dan anchor
foto per-kategori diambil dari ``template.config_json`` (fallback ke DEFAULT yang
diturunkan dari Template_BAA.xlsx). Anchor foto bisa dikalibrasi lewat Pengaturan
tanpa mengubah kode.
"""
from __future__ import annotations

import copy
from pathlib import Path

# Default mapping untuk Template_BAA.xlsx — dipakai HANYA bila template belum
# pernah di-mapping (config tanpa flag "mapped"). Setelah admin menyimpan mapping,
# config dipakai apa adanya (lihat resolve_config) tanpa digabung default ini.
DEFAULT_CONFIG = {
    "log": {
        "header_row": 2,
        "start_row": 3,
        "columns": {
            "no": "A", "lokasi": "B", "nama_barang": "C", "merk_type": "D",
            "jumlah": "E", "sn_tagging": "F", "keterangan": "G", "foto_lengkap": "H",
        },
        "sources": {},
        "value": {},
        # "first" = No/Lokasi/Kode hanya di baris pertama lokasi,
        # "repeat" = No/Lokasi/Kode diulang di setiap baris item
        "identity": "first",
        # kolom status foto per kategori: "X" bila belum ada foto, kosong bila ada
        "photo_status": {
            "dashboard": "I", "tampak_depan": "J", "teknisi": "K", "outdoor": "L",
            "indoor": "M", "sn_kit": "N", "sn_router": "O", "sn_ap": "P",
            "ping": "Q", "speed": "R", "simkopdes": "S",
        },
    },
    "detail": {
        # sel judul lokasi (opsional) — diisi nilai field data lokasi {cell: field}
        "location_cells": {},
        # sel teks statis (opsional) — diisi teks tetap {cell: text}
        "static_cells": {},
        "inventory": {
            "start_row": 32, "max_rows": 5,
            "cols": {"nama_barang": "B", "merk_type": "C", "jumlah": "E",
                     "sn_tagging": "F", "keterangan": "H"},
        },
        # anchor foto per kategori: satu sel (bila sel itu bagian dari merge) atau
        # range "B12:H26" (bila area foto tidak di-merge). Foto di-center di area.
        "photos": {
            "dashboard": "B12:H26", "tampak_depan": "B59:H73", "teknisi": "B76:H90",
            "outdoor": "K11:Q25", "indoor": "K28:Q42", "sn_kit": "K59:Q73",
            "sn_router": "K76:Q90", "sn_ap": "T9:Z23", "ping": "T28:Z42",
            "speed": "T59:Z73", "simkopdes": "T76:Z90",
        },
        # lebar foto (px); tinggi selalu 4:3 dari lebar
        "photo_w": 600,
    },
}

# Kerangka kosong untuk template yang sudah di-mapping (tanpa nilai default)
_EMPTY_CONFIG = {
    "log": {"header_row": 2, "start_row": 3, "columns": {}, "sources": {}, "value": {},
            "photo_status": {}, "identity": "first"},
    "detail": {"location_cells": {}, "static_cells": {},
               "inventory": {"start_row": 32, "max_rows": 5, "cols": {}},
               "photos": {}, "photo_w": 600},
}


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def resolve_config(template_config: dict | None) -> dict:
    """Config efektif. Template yang sudah di-mapping ("mapped": true) dipakai apa
    adanya — kolom/sel yang tidak dipetakan benar-benar kosong. Template lama
    (belum pernah di-mapping) memakai DEFAULT_CONFIG; template yang didaftarkan sesudah
    2026-11-27 ("fresh") selalu mulai dari mapping kosong."""
    tc = template_config or {}
    body = {k: v for k, v in tc.items() if k in ("log", "detail")}
    return _merge(_EMPTY_CONFIG if tc.get("mapped") or tc.get("fresh") else DEFAULT_CONFIG, body)


def photo_size(cfg: dict) -> tuple[int, int]:
    """(lebar, tinggi) foto — tinggi = 3/4 lebar (rasio 4:3)."""
    try:
        w = int(cfg["detail"].get("photo_w") or 600)
    except Exception:
        w = 600
    w = max(80, min(w, 4000))
    return w, round(w * 3 / 4)


def _fit(img_w: int, img_h: int, max_w: int, max_h: int) -> tuple[int, int]:
    if img_w <= 0 or img_h <= 0:
        return max_w, max_h
    r = min(max_w / img_w, max_h / img_h, 1.0)
    return int(img_w * r), int(img_h * r)


# Karakter yang dilarang Excel untuk nama worksheet
_BAD_SHEET = set(r':\/?*[]')


def _safe_sheet_title(code: str, name: str, used: set) -> str:
    """Nama worksheet = 'Kode Nama Lokasi', dibersihkan & dipotong <=31 char,
    dan dijamin unik dalam workbook."""
    raw = f"{code} {name}".strip() if name else (code or "Lokasi")
    clean = "".join(" " if ch in _BAD_SHEET else ch for ch in raw)
    clean = " ".join(clean.split()).strip("'").strip() or (code or "Lokasi")
    base = clean[:31]
    title = base
    n = 2
    while title in used or title == "":
        suffix = f" ({n})"
        title = base[:31 - len(suffix)].rstrip() + suffix
        n += 1
    used.add(title)
    return title


HIRES_MAX = 3          # gambar disisipkan hingga 3x ukuran tampil -> tetap tajam di PDF / saat diperbesar


def _letterbox(path: str, box_w: int, box_h: int):
    """Kembalikan BytesIO berasio persis box_w : box_h: foto di-fit
    (tanpa distorsi & tanpa dipotong) lalu ditaruh di tengah kanvas putih.
    Membuat semua foto hasil export punya ukuran yang seragam.
    - ukuran TAMPIL tetap box_w x box_h (diatur pemanggil); resolusi kanvas hingga
      HIRES_MAX kali lipat, tetapi tidak melebihi resolusi foto asli (tidak diperbesar
      percuma) -> tulisan pada capture tetap terbaca di PDF
    - capture/screenshot PNG tetap PNG (tulisan tajam); foto kamera JPEG kualitas tinggi
    - orientasi EXIF diterapkan dulu (foto HP tegak tidak tampil miring)
    - foto kecil ikut diperbesar sampai pas kotak (frame putih seminimal mungkin)
    - area transparan (PNG) diisi putih, bukan hitam"""
    import io
    from PIL import Image as PILImage, ImageOps
    im = PILImage.open(path)
    is_png = (im.format or "").upper() == "PNG"
    try:
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = PILImage.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.getchannel("A"))
        im = bg
    elif im.mode != "RGB":
        im = im.convert("RGB")
    fit = min(box_w / im.width, box_h / im.height)            # skala agar pas di kotak tampil
    k = max(1.0, min(float(HIRES_MAX), 1.0 / fit))            # kelipatan resolusi: <= HIRES_MAX & <= resolusi asli
    cw, ch = round(box_w * k), round(box_h * k)
    scale = min(cw / im.width, ch / im.height)                # fit: perkecil atau perbesar, jaga rasio
    nw, nh = max(1, round(im.width * scale)), max(1, round(im.height * scale))
    if (nw, nh) != im.size:
        im = im.resize((nw, nh), PILImage.LANCZOS)
    canvas = PILImage.new("RGB", (cw, ch), (255, 255, 255))
    canvas.paste(im, ((cw - nw) // 2, (ch - nh) // 2))
    bio = io.BytesIO()
    if is_png:
        canvas.save(bio, format="PNG", optimize=True)
    else:
        canvas.save(bio, format="JPEG", quality=92, optimize=True)
    bio.seek(0)
    return bio


def _no_autocompress(xlsx_path: str) -> None:
    """Matikan kompresi gambar otomatis workbook (workbookPr autoCompressPictures="0") agar
    Excel tidak menurunkan resolusi foto saat menyimpan / ekspor PDF. Gagal = diam (file tetap valid)."""
    import os
    import re
    import zipfile
    tmp = xlsx_path + ".tmp"
    try:
        with zipfile.ZipFile(xlsx_path) as zin:
            xml = zin.read("xl/workbook.xml").decode("utf-8")
            if "autoCompressPictures" in xml:
                return
            if re.search(r"<workbookPr\b", xml):
                xml = re.sub(r"<workbookPr\b", '<workbookPr autoCompressPictures="0"', xml, count=1)
            else:
                xml = re.sub(r"(<workbook\b[^>]*>)", r'\1<workbookPr autoCompressPictures="0"/>', xml, count=1)
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
                for it in zin.infolist():
                    data = xml.encode("utf-8") if it.filename == "xl/workbook.xml" else zin.read(it.filename)
                    zout.writestr(it, data)
        os.replace(tmp, xlsx_path)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass


def _copy_print_settings(src, dst) -> None:
    """openpyxl copy_worksheet() tidak menyalin print area & pengaturan cetak.
    Salin manual agar sheet hasil tetap punya Print Area seperti template."""
    import copy
    try:
        if src.print_area:
            dst.print_area = src.print_area
    except Exception:
        pass
    # page break manual (baris & kolom) — copy_worksheet() tidak menyalinnya; tanpa ini Excel memotong
    # halaman sendiri dan foto bisa terbelah di batas halaman
    for attr in ("row_breaks", "col_breaks"):
        try:
            setattr(dst, attr, copy.deepcopy(getattr(src, attr)))
        except Exception:
            pass
    for attr in ("page_setup", "page_margins", "print_options",
                 "sheet_properties", "print_title_rows", "print_title_cols"):
        try:
            val = getattr(src, attr)
            if val is None:
                continue
            setattr(dst, attr, copy.copy(val) if not isinstance(val, str) else val)
        except Exception:
            pass


# Perkiraan standar Excel bila lebar kolom / tinggi baris tidak diset eksplisit
_DEF_COL_CHARS = 8.43
_DEF_ROW_PT = 15.0


_MDW_CACHE: dict = {}
# Maximum Digit Width (px) perkiraan bila font tak bisa diukur langsung.
_MDW_LOOKUP = {
    "calibri": 7.0, "aptos": 7.0, "aptos narrow": 6.0, "arial": 7.0,
    "arial narrow": 6.0, "times new roman": 7.0, "verdana": 8.0,
    "tahoma": 7.0, "segoe ui": 7.0,
}


def _mdw_measure(font_name: str | None, size) -> float | None:
    """MDW hasil ukur PIL bila file font ada di mesin ini, selain itu None."""
    v = _mdw_px(font_name, size)
    return None if _MDW_SRC.get(((font_name or "Calibri").strip().lower(), round(float(size or 11.0), 1))) != "font" else v


_MDW_SRC: dict = {}


def _mdw_px(font_name: str | None, size) -> float:
    """Lebar digit maksimum (px @96dpi) untuk font+ukuran tertentu.
    Diukur langsung via PIL (akurat di mesin yang punya fontnya), fallback tabel."""
    name = (font_name or "Calibri").strip()
    try:
        size = float(size or 11.0)
    except Exception:
        size = 11.0
    key = (name.lower(), round(size, 1))
    if key in _MDW_CACHE:
        return _MDW_CACHE[key]
    val = None
    try:
        from PIL import ImageFont
        px = int(round(size * 96.0 / 72.0))
        nl = name.lower()
        for cand in (name, name + " Regular", name.replace(" ", ""), name.replace(" ", "") + "-Regular",
                     nl.replace(" ", "-"), nl.replace(" ", "-") + "-regular", nl.replace(" ", "")):
            for ext in ("", ".ttf", ".ttc", ".otf"):
                try:
                    fnt = ImageFont.truetype(cand + ext, px)
                    val = max(fnt.getlength(str(d)) for d in range(10))
                    break
                except Exception:
                    continue
            if val:
                break
    except Exception:
        val = None
    _MDW_SRC[key] = "font" if val else "table"
    if not val:
        val = _MDW_LOOKUP.get(key[0], 7.0)
    _MDW_CACHE[key] = val
    return val


def _col_px(ws, col_idx: int, mdw: float = 7.0) -> int:
    """Lebar kolom (1-based) dalam piksel — rumus Excel: trunc(((256*w + trunc(128/mdw))/256) * mdw)."""
    from openpyxl.utils import get_column_letter
    dim = ws.column_dimensions.get(get_column_letter(col_idx))
    if dim is not None and dim.hidden:
        return 0
    w = dim.width if (dim is not None and dim.width) else None
    if not w:
        w = ws.sheet_format.defaultColWidth
        if not w:
            w = (ws.sheet_format.baseColWidth or 8) + 0.43   # perkiraan default Excel
    return int(((256 * w + int(128 / mdw)) / 256) * mdw)


def _row_pt(ws, row_idx: int) -> float:
    """Tinggi baris (1-based) dalam point, tanpa pembulatan."""
    dim = ws.row_dimensions.get(row_idx)
    if dim is not None and dim.hidden:
        return 0.0
    h = dim.height if (dim is not None and dim.height) else None
    return float(h or ws.sheet_format.defaultRowHeight or _DEF_ROW_PT)


def _row_px(ws, row_idx: int) -> int:
    """Tinggi baris (1-based) dalam piksel @96dpi (dibulatkan ke bawah, bukan ke atas)."""
    return int(_row_pt(ws, row_idx) * 96.0 / 72.0)


def _base_mdw(ws) -> float:
    """MDW yang dipakai Excel untuk lebar kolom = font gaya Normal workbook (bukan font sel).
    File font ada -> hasil ukur persis. Tidak ada -> perkiraan TERKECIL (area tidak pernah dikira
    lebih besar; Excel lalu memusatkan & menyesuaikan ukuran foto dengan ukuran sel sebenarnya)."""
    name, size = "Calibri", 11.0
    try:
        f = ws.parent._fonts[0]           # font default workbook (gaya Normal)
        name, size = f.name or name, float(f.sz or size)
    except Exception:
        pass
    m = _mdw_measure(name, size)
    if m:                                  # file font ada -> ukuran persis (foto pas & tepat di tengah)
        return max(4.0, float(int(m)))     # Excel/LibreOffice memakai MDW piksel bulat (dibulatkan ke bawah = aman)
    vals = [_mdw_px(name, size)]
    key = name.strip().lower()
    if key in _MDW_LOOKUP:
        vals.append(_MDW_LOOKUP[key] * (size / 11.0))
    return max(4.0, min(vals))


# Jarak aman foto ke garis border area merge (px @96dpi, per sisi ≈ 4,5 pt)
PHOTO_PAD_PX = 6


def photo_dims(path: str) -> tuple[int, int] | None:
    """Ukuran foto sesudah orientasi EXIF (foto HP tegak dihitung tegak)."""
    try:
        from PIL import Image as PILImage, ImageOps
        with PILImage.open(path) as im:
            w, h = im.size
            o = (im.getexif() or {}).get(0x0112, 1)
        return (h, w) if o in (5, 6, 7, 8) else (w, h)
    except Exception:
        return None


def fit_box(ws, rng, path: str) -> tuple[int, int] | None:
    """Fit: kotak terbesar berproporsi foto yang muat di area (dikurangi jarak aman)."""
    d = photo_dims(path)
    if not d or not d[0] or not d[1]:
        return None
    aw, ah = area_px(ws, rng)
    avail_w, avail_h = max(1, aw - 2 * PHOTO_PAD_PX), max(1, ah - 2 * PHOTO_PAD_PX)
    s = min(avail_w / d[0], avail_h / d[1])
    return max(1, int(d[0] * s)), max(1, int(d[1] * s))


def area_px(ws, rng) -> tuple[int, int]:
    """(lebar, tinggi) area foto dalam piksel @96dpi, perkiraan konservatif."""
    mdw = _base_mdw(ws)
    w = sum(_col_px(ws, c, mdw) for c in range(rng.min_col, rng.max_col + 1))
    h = int(sum(_row_pt(ws, r) for r in range(rng.min_row, rng.max_row + 1)) * 96.0 / 72.0)
    return w, h


def photo_area(ws, anchor: str):
    """Area tempat foto: range eksplisit "B12:H26", atau area merge yang memuat
    sel anchor tunggal. None bila anchor satu sel yang tidak di-merge."""
    from openpyxl.worksheet.cell_range import CellRange
    anchor = (anchor or "").strip().upper()
    if not anchor:
        return None
    try:
        if ":" in anchor:
            return CellRange(anchor)
        from openpyxl.utils.cell import coordinate_to_tuple
        row, col = coordinate_to_tuple(anchor)
    except Exception:
        return None
    for m in ws.merged_cells.ranges:
        if m.min_row <= row <= m.max_row and m.min_col <= col <= m.max_col:
            return m
    return None


def _place_photo(ws, xi, anchor: str) -> None:
    """Tempel gambar di TENGAH (horizontal + vertikal) area foto: area merge yang
    memuat sel anchor, atau range eksplisit. Gambar diskalakan turun bila lebih
    besar dari area. Anchor satu sel tanpa merge -> pojok kiri-atas sel."""
    from openpyxl.utils.units import pixels_to_EMU
    from openpyxl.drawing.spreadsheet_drawing import OneCellAnchor, AnchorMarker
    from openpyxl.drawing.xdr import XDRPositiveSize2D

    rng = photo_area(ws, anchor)
    if rng is None:                        # sel tunggal tanpa merge -> biasa
        ws.add_image(xi, anchor.split(":")[0])
        return

    area_w, area_h = area_px(ws, rng)
    img_w, img_h = int(xi.width), int(xi.height)
    # kotak foto (termasuk latar putihnya) wajib di dalam border merge, dengan jarak aman tiap sisi
    avail_w, avail_h = max(1, area_w - 2 * PHOTO_PAD_PX), max(1, area_h - 2 * PHOTO_PAD_PX)
    if img_w > avail_w or img_h > avail_h:
        scale = min(avail_w / img_w, avail_h / img_h)
        img_w = max(1, int(img_w * scale))
        img_h = max(1, int(img_h * scale))
        xi.width, xi.height = img_w, img_h
    off_x = max(0, (area_w - img_w) // 2)
    off_y = max(0, (area_h - img_h) // 2)
    marker = AnchorMarker(col=rng.min_col - 1, colOff=pixels_to_EMU(off_x),
                          row=rng.min_row - 1, rowOff=pixels_to_EMU(off_y))
    xi.anchor = OneCellAnchor(
        _from=marker,
        ext=XDRPositiveSize2D(pixels_to_EMU(int(xi.width)), pixels_to_EMU(int(xi.height))),
    )
    ws.add_image(xi)


def _copy_row_style(ws, src_row: int, dst_row: int, max_col: int) -> None:
    """Salin format (border, font, fill, alignment, number format) & tinggi baris
    dari baris contoh template ke baris data baru — output tetap mengikuti template."""
    if dst_row == src_row:
        return
    for c in range(1, max_col + 1):
        s = ws.cell(src_row, c)
        if s.has_style:
            ws.cell(dst_row, c)._style = copy.copy(s._style)
    h = ws.row_dimensions[src_row].height
    if h:
        ws.row_dimensions[dst_row].height = h


def _has_photo(plist: list) -> bool:
    return any(p.get("path") and Path(p["path"]).exists() for p in plist or [])


def build_workbook(template_path: str, template_config: dict, locations: list[dict],
                   out_path: str, categories: list[dict] | None = None, progress=None,
                   log_only: bool = False) -> dict:
    """locations: list of dict {code,name,data,inventory:[...],photos:[{category,path,...}]}
    categories: kategori foto dari Pengaturan (untuk kolom "Foto Lengkap?").
    progress: opsional, dipanggil progress(i, n) sebelum tiap lokasi diisi (boleh raise untuk batal).
    log_only: hanya isi sheet LOG (untuk pratinjau mapping) — lewati salinan sheet detail & foto."""
    import openpyxl
    from openpyxl.drawing.image import Image as XLImage

    cfg = resolve_config(template_config)
    wb = openpyxl.load_workbook(template_path)

    # Nama sheet log & detail dari config_json (disimpan saat registrasi)
    sheet_log = template_config.get("sheet_log") if template_config else None
    sheet_detail = template_config.get("sheet_detail") if template_config else None
    sheet_log = sheet_log or ("LOG" if "LOG" in wb.sheetnames else wb.sheetnames[0])
    sheet_detail = sheet_detail or (wb.sheetnames[1] if len(wb.sheetnames) > 1 else wb.sheetnames[0])

    log_ws = wb[sheet_log]
    detail_tpl = wb[sheet_detail]
    # Ganti nama sheet template detail agar salinan tak bentrok namanya
    _tpl_title = "__tpl_detail__"
    detail_tpl.title = _tpl_title

    warnings = []
    logc = cfg["log"]
    start_row = int(logc.get("start_row") or 3)
    log_row = start_row
    log_cols = logc.get("columns", {}) or {}
    log_sources = logc.get("sources", {}) or {}
    log_value = logc.get("value", {}) or {}
    log_photo = logc.get("photo_status", {}) or {}
    log_maxc = log_ws.max_column or 1
    cat_keys = [c["key"] for c in (categories or []) if c.get("key")] or list(log_photo.keys())
    pw, ph = photo_size(cfg)
    used_titles: set = set()
    _img_keep: list = []          # tahan buffer gambar sampai workbook disimpan

    def _setc(row, col, value):
        if col:
            log_ws[f"{col}{row}"] = value

    repeat_ident = (logc.get("identity") or "first") == "repeat"

    for i, loc in enumerate(locations, start=1):
        if progress:
            progress(i, len(locations))
        data = loc.get("data", {})
        inv = loc.get("inventory", [])
        photos = loc.get("photos", [])
        nama = data.get("nama_lokasi") or loc.get("name") or loc.get("code")
        by_cat: dict[str, list] = {}
        for p in photos:
            by_cat.setdefault(p.get("category", "uncategorized"), []).append(p)
        complete = bool(cat_keys) and all(_has_photo(by_cat.get(k)) for k in cat_keys)

        # --- baris LOG: satu baris per item inventory (list semua) ---
        rows_inv = inv if inv else [{}]          # lokasi tanpa inventory tetap 1 baris
        for j, item in enumerate(rows_inv):
            _copy_row_style(log_ws, start_row, log_row, log_maxc)
            if j == 0 or repeat_ident:           # No/Lokasi/Kode: baris pertama (atau diulang)
                _setc(log_row, log_cols.get("no"), i)
                _setc(log_row, log_cols.get("lokasi"), nama)
                _setc(log_row, log_cols.get("kode"), loc.get("code", ""))
            if j == 0:                           # kolom identitas lain hanya di baris pertama
                _setc(log_row, log_cols.get("foto_lengkap"), "SUDAH" if complete else "BELUM")
                _setc(log_row, log_cols.get("scan_pdf"), "SUDAH" if loc.get("scan") else "BELUM")
                # status foto per kategori: "X" bila belum ada, kosong bila ada
                for cat, col in log_photo.items():
                    _setc(log_row, col, "" if _has_photo(by_cat.get(cat)) else "X")
            for f in ("nama_barang", "merk_type", "jumlah", "sn_tagging", "keterangan"):
                if log_sources.get(f) != "data":
                    _setc(log_row, log_cols.get(f), item.get(f, ""))
            # kolom LOG bersumber field data lokasi — diisi di baris pertama saja
            for _f, _src in log_sources.items():
                if _src == "data" and j == 0:
                    _setc(log_row, log_cols.get(_f), data.get(log_value.get(_f, _f), ""))
            log_row += 1

        # --- sheet detail per lokasi (duplikasi template) ---
        if log_only:
            continue
        ws = wb.copy_worksheet(detail_tpl)
        nama_only = data.get("nama_lokasi") or loc.get("name") or ""   # tanpa fallback kode
        ws.title = _safe_sheet_title(loc.get("code", f"Lokasi_{i:04d}"), nama_only, used_titles)
        _copy_print_settings(detail_tpl, ws)   # copy_worksheet tak menyalin print area/page setup

        for cell, field in cfg["detail"].get("location_cells", {}).items():
            try:
                ws[cell] = loc.get("code", "") if field == "kode" else data.get(field, "")
            except Exception:
                pass

        for cell, text in cfg["detail"].get("static_cells", {}).items():
            try:
                ws[cell] = text
            except Exception:
                pass

        invc = cfg["detail"]["inventory"]
        r0 = int(invc.get("start_row") or 1)
        max_rows = int(invc.get("max_rows") or 999)
        if len(inv) > max_rows:
            warnings.append(f"{ws.title}: {len(inv)} item inventory, hanya {max_rows} yang muat")
        for r_off, item in enumerate(inv[:max_rows]):
            r = r0 + r_off
            for field, col in (invc.get("cols") or {}).items():
                try:
                    ws[f"{col}{r}"] = item.get(field, "")
                except Exception:
                    pass

        # --- foto per kategori: tempel & center di area anchor ---
        for cat, anchor in (cfg["detail"].get("photos") or {}).items():
            plist = [p for p in by_cat.get(cat, []) if p.get("path") and Path(p["path"]).exists()]
            if not anchor or not plist:
                continue
            path = plist[0]["path"]
            try:
                # area merge/range -> Fit: foto utuh (geotag di tepi tetap terlihat), proporsi asli,
                # dibesarkan/dikecilkan sampai pas di dalam border. Sel tunggal -> ukuran Photo size.
                bw, bh = pw, ph
                rng = photo_area(ws, anchor)
                if rng is not None:
                    bw, bh = fit_box(ws, rng, path) or (pw, ph)
                try:
                    src = _letterbox(path, bw, bh)   # kanvas berproporsi foto -> tanpa pita putih
                    xi = XLImage(src)
                    _img_keep.append(src)            # jaga buffer sampai wb.save()
                except Exception:
                    xi = XLImage(path)               # fallback: foto asli
                xi.width, xi.height = bw, bh
                _place_photo(ws, xi, anchor)
            except Exception as e:
                warnings.append(f"{ws.title}: gagal sisip foto '{cat}': {e}")

    # Hapus sheet template detail (yang sudah diganti nama) bila sudah ada salinan
    if locations and not log_only and _tpl_title in wb.sheetnames and len(wb.sheetnames) > 1:
        try:
            del wb[_tpl_title]
        except Exception:
            pass
    else:
        # tak ada lokasi -> kembalikan nama sheet detail seperti semula
        wb[_tpl_title].title = sheet_detail

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    if not log_only:
        _no_autocompress(out_path)
    return {"path": out_path, "warnings": warnings}
