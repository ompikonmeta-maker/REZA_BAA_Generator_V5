# Alat uji pengembangan (bukan bagian aplikasi)

## Server lokal
```bash
REZA_BAA_HOME=$HOME/baa-test REZA_BAA_NO_BROWSER=1 python3 -m uvicorn app.main:app --port 8142
# matikan (jangan pkill -f):
for pid in $(pgrep -f "port 8142"); do c=$(cat /proc/$pid/comm); case "$c" in python*) kill $pid;; esac; done
```

## Google Sheet tiruan — `mock_apps_script.py`
Meniru Apps Script (`app/data/gsheet_apps_script.gs`): action ping / read / update / upload.
```bash
python3 tools/dev/mock_apps_script.py sheet.json 8199 ./drive_out
```
- Secret tiruan: `rahasia123`. Di BAA Flow › Google Sheet › Settings: URL `http://127.0.0.1:8199/exec`,
  secret `rahasia123` (router mengizinkan localhost untuk uji).
- `sheet.json` = `{"headers": [...judul baris 1...], "rows": [{"<judul>": "<nilai>", ...}, ...]}`, contoh header:
  `NO, ID Node Link, Nama Lokasi, Desa, Kecamatan, Kabupaten, Provinsi, SO, STATUS BAPB,
  Tanggal Terpasang/ Integrasi, TANGGAL BAPB, LINK BAPB`. Update ditulis balik ke file ini;
  upload PDF disimpan di folder argumen ke-3.

## Uji foto template — `photo_fit_test.py` + `make_test_photos.py`
```bash
python3 tools/dev/make_test_photos.py ./img          # 12 foto berbagai bentuk, tulisan di 4 pojok
python3 tools/dev/photo_fit_test.py . Template.xlsx ./out ./img
soffice --headless --convert-to pdf --outdir ./out ./out/t.xlsx && pdftoppm -r 80 -png ./out/t.pdf ./out/pg
```
`photo_fit_test.py` memakai anchor area foto template KDKMP (A11, A56, …, A292) — sesuaikan untuk template lain.
Mencetak jarak kotak foto ke tepi area (harus positif = di dalam border).

## Playwright (screenshot bukti)
```js
const {chromium}=require('/opt/node22/lib/node_modules/playwright');   // path di cloud Claude Code
const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium'});
const p=await (await b.newContext({viewport:{width:1500,height:950},deviceScaleFactor:2,colorScheme:'dark'})).newPage();
await p.goto('http://localhost:8142');await p.fill('#lg-user','admin');await p.fill('#lg-pass','<pw>');await p.click('#lg-btn');
await p.waitForTimeout(5000);
await p.evaluate(()=>{const x=document.getElementById('bfi');if(x)x.style.display='none';});  // tutup intro
// navigasi: navTo('locations'|'gsheet'|'progress'), gotoEntry(); openLoc(id); openSettings('pjstatus'|'templates'|'team')
```
Hindari `element.remove()` di skrip bash heredoc (pemeriksa keamanan salah baca sebagai `rm`) — tulis skrip ke file.
