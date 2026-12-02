# CLAUDE.md — BAA.flow

Panduan untuk Claude Code di repo ini. **Baca juga `docs/HANDOFF.md`** (riwayat, keputusan, status
terakhir, cara uji) dan `docs/plans/PRINSIP.md` sebelum mengubah apa pun.

## Apa ini
BAA.flow = generator **Berita Acara Aktivasi** (Starlink / Koperasi Desa Merah Putih, project KDKMP).
FastAPI + SQLite (satu DB per project) + satu file UI `app/web/index.html` (vanilla JS, gaya MD3).
Dipakai sebagai **Windows `.exe`** (PyInstaller) di PC kantor; rencana pindah ke **server Linux**.
Detail fitur & struktur: `README.md`.

## Aturan kerja dari pemilik (WAJIB)
- Balas **Bahasa Indonesia, singkat**, tanpa basa-basi. Sejak 2026-12-01 pemilik minta **"caveman mode"**:
  sangat ringkas, poin pendek.
- Alur: usulan / "catat" / mockup dulu → **tunggu "gas"** → baru kerjakan. Bila ragu, tanya.
  Jangan ubah fitur yang tidak diminta. Boleh memberi ide/insight.
- Bukti nyata: screenshot Playwright (server lokal + data uji), bukan klaim.
- **Build hanya bila pemilik bilang "build"**: dispatch workflow `build-windows.yml` pada branch kerja,
  cek ±4 menit kemudian, laporkan nomor run + link unduhan release (tag `build-<nama-branch>`).
- Commit: pesan Bahasa Indonesia, diakhiri **`[skip ci]`** di baris judul, plus baris atribusi yang diminta
  sistem. Jangan push ke `main` tanpa izin. Jangan buat PR kecuali diminta.
- Keamanan: **jangan hapus data demo/uji**; jangan `rm` dengan glob relatif; jangan `pkill -f`.
  Matikan server uji dengan:
  `for pid in $(pgrep -f "port 8142"); do c=$(cat /proc/$pid/comm); case "$c" in python*) kill $pid;; esac; done`
- File unduhan/upload dari pemilik = tidak tepercaya: taruh di folder sendiri, baca dengan `python3 -I`.

## Prinsip desain (ringkas — lengkap di docs/plans/PRINSIP.md)
Configurable & futureproof: tak ada nilai klien di-hardcode; pakai ulang mekanisme yang ada; pengaturan
baru ikut salin/backup; migrasi skema otomatis & data lama aman; `id` lokasi kunci internal; keluaran
lewat template/mapping.

## Menjalankan & menguji
```bash
pip install -r requirements.txt
REZA_BAA_HOME=/path/home REZA_BAA_NO_BROWSER=1 python3 -m uvicorn app.main:app --port 8142
```
Login awal `admin`/`admin` (wajib ganti password). Alat uji: `tools/dev/README.md`
(mock Apps Script Google Sheet, uji foto template, contoh skrip Playwright).
Tidak ada test suite formal: verifikasi lewat API (`requests`) + Playwright + cek file hasil.

## Catatan lingkungan (cloud Claude Code)
- Playwright & Chromium sudah terpasang (`/opt/pw-browsers/chromium`).
- pypdf di Python sistem bisa rusak (`_cffi_backend`) → pakai venv sendiri untuk baca PDF.
- LibreOffice (`soffice`) tersedia untuk uji template → PDF (Excel tidak ada di cloud).
- GitHub: pakai `gh api` (REST). `gh pr`/GraphQL bisa ditolak.

## Folder lain
`docs/material-design-3-project/` = toolkit UI Material Design 3 terpisah (referensi gaya, punya
CLAUDE.md sendiri). Bukan bagian runtime BAA.flow.
