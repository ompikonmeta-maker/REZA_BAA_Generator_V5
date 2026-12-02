# HANDOFF — melanjutkan BAA.flow di sesi / akun baru

Ditulis 2026-12-02 di akhir sesi panjang. Tujuan: sesi Claude Code baru bisa langsung melanjutkan
tanpa kehilangan konteks. Baca bersama `CLAUDE.md` (aturan kerja) dan `README.md` (fitur & struktur).

## 1. Posisi kode
- Semua pekerjaan ada di branch **`claude/amazing-babbage-ehaaz3`** (±330 commit di depan `main`).
  `main` tertinggal jauh — **mulai dari branch ini**, bukan dari `main`.
- Commit terakhir: `3b1491d` (perapian foto di Excel tidak lagi membesarkan foto).
- Build terakhir: workflow *Build Windows EXE* run #39 → release prerelease
  `build-claude-amazing-babbage-ehaaz3` (`BAA_Generator.exe`, `BAA_Generator-windows.zip`).
  Tag release = `build-<nama-branch>` (rolling, ditimpa tiap build). Di repo/branch baru tag-nya ikut berubah.
- Workflow: `.github/workflows/build-windows.yml` (manual `workflow_dispatch` atau push tag `v*`).

## 2. Lingkungan pemakaian saat ini
- Produksi: **app.exe di PC kantor Windows** (Excel terpasang → template→PDF via Excel COM).
  Data di folder `data\` di samping exe. Diakses user via LAN (`http://<ip-pc>:8000`, LAN 10.99.x.x).
  Pernah diakses via Tailscale (100.82.x.x).
- Pemilik sedang mencoba **SSH tunnel** ke PC kantor (PuTTY, port 22, `-L 8000:localhost:8000`).
  Terakhir terhambat: PowerShell belum *Run as administrator* / akun bukan admin → OpenSSH Server belum terpasang.
- Project aktif: **KDKMP** (prefix kode KDK_/KOP_), SO 11803/11804, Google Sheet tab `Master`.

## 3. Riwayat fitur (urut, nomor = item rencana)
Nomor awal (1–26) mencakup: multi-project, BAA Entry + autosave, foto per kategori, inventory, scan PDF,
lampiran, export Excel/PDF dari template, import lokasi, wilayah Kemendagri + peta, dashboard/progress,
reports, roles admin/operator/viewer, intro, panduan. Lihat `git log` & `docs/plans/*.md`.

Pekerjaan sesi terakhir (paling relevan):
| Item | Isi | Commit |
|---|---|---|
| 27 OCR SN | barcode zxing-cpp diutamakan, Tesseract multi-pass, aturan SN per kategori, ROI | 4077947 · `docs/plans/ocr-sn.md` |
| Fix exe | PyInstaller `runtime_tmpdir=%LOCALAPPDATA%\BAA_Generator` (Temp dibersihkan Windows) | ac67f83 |
| 28 SO | SO per project & lokasi, filter SO, kolom SO di import | 93d4951 |
| 28 GSheet | Apps Script Web App: Check (rekonsiliasi + alarm), ambil SID/SO, Update STATUS/TANGGAL/LINK BAPB, PDF ke Drive (timpa, link tetap), log, buat lokasi dari sheet, aturan status berurutan | 87dfbf0…33bee7e · `docs/plans/gsheet-sync.md` |
| Fix | simpan draft hasil import: data lokasi (tanggal aktivasi) dikirim sebelum inventory | 7f43581 |
| Reset BAA | kosongkan isian lokasi; satu (admin / operator pemilik belum Done) & bulk (admin); permanen + konfirmasi ketik kode | 46929d6 |
| Viewer | menu Progress (pembuka) / Reports / Location Log saja; chip role di Team; pin peta jadi titik | b9bd151 |
| README | dokumentasi project | 55f2ad0 |
| Online flag | kolom sheet "Tanggal Terpasang/ Integrasi" (format 10-Nov-2026) → isi tanggal aktivasi yang kosong (tanpa persetujuan; tanggal BAA Flow tidak ditimpa), LED berpendar + naik ke atas, filter Online | fa60c10 |
| Flag Done | Finish BAA: Clean / With notes (+ pilihan cepat per project), Mark as clean, filter Notes, kolom Reports. GSheet tetap: 100% = Done | fa60c10 |
| Auto-check | jadwal Check GSheet per project (jam tetap / interval, Sen–Jum / tiap hari) di Settings › Project & status; lonceng notifikasi (tabel `notices`) untuk operator & admin; LED di menu Location Log | 232a263 |
| Foto template | foto selalu di dalam border merge; page break template ikut tersalin; mapping template baru mulai kosong (`fresh`); mode **Fit** (utuh, proporsi asli, sebesar area, di tengah); Excel hanya mengecilkan + memusatkan | 3c8a83d…3b1491d |
| Alarm → operator | *Name differs* dari Check GSheet dikirim ke lonceng operator pemilik, hanya bila tanggal online dari sheet sudah masuk BAA Flow; sekali per nama sheet (`gsheet_sync.name_diff_sent`); setting per project `gsheet_notify` (Settings GSheet, default mati, ikut salin project); daftar alarm admin menampilkan PIC + tanda *notified* | (sesi 2026-12-02) |

## 4. Pelajaran teknis penting (jangan diulang)
- **OpenMP**: `OMP_THREAD_LIMIT=1` wajib untuk Tesseract (tanpa itu hang ±30 dtk).
- **Template → PDF** (`app/services/xlsx2pdf.py`): Excel COM di Windows, LibreOffice fallback, reportlab terakhir.
  - Lebar kolom Excel bergantung font **gaya Normal workbook** (template KDKMP: *Aptos Narrow*). Bila font tak
    terpasang di PC server, Excel mengganti (Arial/Calibri) → kolom melebar, lembar diperkecil (fit-to-width).
    Saran ke pemilik: pasang font Aptos di PC server.
  - `openpyxl.copy_worksheet()` tidak menyalin print area/page setup/**page break** → `_copy_print_settings`.
  - Foto: `area_px()` konservatif (tinggi baris tanpa pembulatan ke atas, MDW font Normal; file font ada →
    hasil ukur dibulatkan ke bawah). `fit_box()` = Fit. `_recenter_shapes` (Excel) hanya mengecilkan
    (margin 6pt + 3%) & memusatkan — **jangan** membesarkan (Range.Height Excel > hasil cetak).
  - Template KDKMP: blok 47 baris/halaman; template asli hanya punya page break setelah baris 47.
    File perbaikan (break 47/94/141/188/235/282) pernah dikirim ke pemilik (belum dikonfirmasi di-upload).
- **GSheet**: Apps Script (`app/data/gsheet_apps_script.gs`) dipasang pemilik sheet; perlu Services › Drive API;
  akun yang deploy (Execute as: Me) harus **Editor** di folder Drive (error "Akses ditolak: DriveApp" = izin folder).
  Judul kolom dicocokkan toleran spasi/huruf (`read_sheet`). Apps Script tidak perlu ditempel ulang untuk
  fitur online/auto-check.
- **PDF ganda** (kasus Ragatunjung): halaman lampiran berulang = PDF lampiran BAA yang diunggah ulang sebagai
  *Additional attachment*. Usulan pencegahan (deteksi lampiran identik) **belum dikerjakan**.
- Aktivasi: server menolak simpan inventory/foto/scan sebelum tanggal aktivasi tersimpan (`require_activation`).

## 5. Pekerjaan terbuka / menunggu
1. **Verifikasi pemilik** build #39: PDF Bosar Nauli — foto tidak lagi tembus garis? (Excel path belum bisa diuji di cloud.)
2. **Server Linux** (Ubuntu, Docker, nginx + domain + HTTPS, satu-satunya instance; exe tidak dipakai lagi):
   rencana sudah disepakati, **menunggu jawaban IT** atas daftar pertanyaan (IP publik, port 80/443, DNS/subdomain,
   spesifikasi, akses GitHub dari server, backup, jadwal pindah). Belum ada kode Dockerfile/nginx.
   Kebutuhan: tesseract-ocr, LibreOffice + font (Carlito, **Aptos**), TZ Asia/Jakarta, uvicorn 1 worker,
   cookie `secure` di belakang HTTPS, `X-Forwarded-For`, `client_max_body_size` & timeout panjang di nginx,
   backup harian, volume `/srv/baaflow/data`.
3. Usulan belum di-"gas": deteksi lampiran identik dengan halaman BAA; peringatan font template tak terpasang;
   pin peta tie-break.
4. `docs/plans/gsheet-sync.md` berisi detail keputusan GSheet (baca sebelum menyentuh fitur itu).

## 6. Data uji (tidak ada di repo)
Sesi lama memakai folder scratchpad sementara (hilang). Buat ulang:
- Jalankan server dengan `REZA_BAA_HOME` kosong → login admin/admin → ganti password → buat project →
  import lokasi (template di menu Import) atau buat beberapa lokasi.
- Google Sheet tiruan: `tools/dev/mock_apps_script.py` (lihat `tools/dev/README.md`).
- Uji foto template: `tools/dev/photo_fit_test.py` dengan template xlsx milik pemilik (minta file-nya;
  template KDKMP tidak disimpan di repo).
