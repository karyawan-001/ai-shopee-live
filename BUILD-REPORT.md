# BUILD REPORT — ai-shopee-live

Tanggal: 2 Desember 2026 (WIB)
Lokasi: `~/workspace/ai-shopee-live/` (lokal saja — repo GitHub BELUM dibuat, tidak ada push)
Status: Tahap 2–10 selesai dibangun dan diuji di VM. Belum diuji di HP Android asli / akun Shopee asli.

## 1. Daftar file (58 file di folder kerja; 54 file untuk GitHub)

File untuk GitHub (tidak termasuk 4 PNG background prosedural yang
dibuat ulang per perangkat dan masuk .gitignore):

```
ai-shopee-live/
├── main.py                      # CLI (--check/--dashboard/--render/--live/--schedule/--worker)
├── config.py                    # Parser .env manual + validasi
├── requirements.txt             # flask, requests, edge-tts, Pillow
├── README.md
├── LIMITATIONS.md               # Batasan jujur (wajib dibaca)
├── BUILD-REPORT.md              # File ini
├── .env.example                 # Semua variabel, nilai contoh kosong
├── .gitignore                   # .env, *.db, logs, *.mp4, audio_tmp, foto produk
├── modules/ (16 file)
│   ├── __init__.py
│   ├── db.py                    # SQLite stdlib (products, live_sessions, comments, schedules, sales_log)
│   ├── product_manager.py       # CRUD + upload + urutan + flag STALE (>24 jam)
│   ├── product_analyzer.py      # Skor produk dari data yang ada
│   ├── sales_copywriter.py      # 3 pola naskah, anti klaim palsu, Gemini opsional
│   ├── voice_generator.py       # edge-tts -> gTTS -> espeak; 5 gaya suara
│   ├── video_renderer.py        # PIL background + ffmpeg (zoompan, overlay, subtitle, logo)
│   ├── live_stream.py           # RTMP ffmpeg + auto-reconnect 5x + masking key
│   ├── shopee_client.py         # Open Platform v2, signing HMAC-SHA256 resmi
│   ├── affiliate_client.py      # GraphQL Affiliate (generateShortLink, productOfferV2, conversionReport)
│   ├── comment_reader.py        # Manual bridge (default) + polling Livestream API
│   ├── ai_reply.py              # Pola harga/varian/ukuran/stok/pengiriman/cara-beli + aturan STALE
│   ├── analytics.py             # Hanya data nyata; "tidak tersedia" bila tidak ada
│   ├── scheduler.py             # Jadwal WIB + watchdog + logs/scheduler.log
│   └── worker_api.py            # Worker VPS bertoken (X-Worker-Token)
├── dashboard/
│   ├── app.py                   # Flask + login session + 10 menu + /api/*
│   ├── templates/ (11 file)     # base, login, index, products, copywriter, voice,
│   │                           # autoreply, live, schedule, stats, settings
│   └── static/ (2 file)         # style.css, app.js
├── scripts/
│   ├── seed_products.py         # 5 produk affiliate Nandita (data nyata)
│   ├── generate_backgrounds.py  # 4 background studio prosedural
│   ├── vps-install.sh           # Instalasi VPS Ubuntu/Debian + systemd
│   └── vps-deploy.sh            # Tarik git + restart worker
├── assets/
│   ├── products/README.md + .gitkeep
│   ├── backgrounds/README.md (+ 4 PNG hasil generate, gitignored)
│   ├── music/README.md          # Sumber musik bebas lisensi
│   └── fonts/README.md          # ttf-dejavu
├── database/.gitkeep
├── docs/ (6 file)
│   ├── INSTALL-TERMUX.md
│   ├── CONFIG-SHOPEE.md
│   ├── CONFIG-AFFILIATE-API.md
│   ├── VPS-SETUP.md
│   ├── MONETISASI.md
│   └── TROUBLESHOOTING.md
├── logs/.gitkeep
└── tests/
    └── test_smoke.py            # 19 unit test (tanpa internet/API key)
```

Total: ±3.500 baris kode Python, ±745 baris dokumentasi (di luar file ini).

## 2. Arsitektur (alur live)

```
Produk (DB / seed / input manual / Affiliate API bila ada)
  -> Analisis skor + naskah promosi (template / Gemini bila ada) ... sales_copywriter
  -> TTS 5 gaya suara (edge-tts -> gTTS -> espeak) ................ voice_generator
  -> Render video produk (foto zoompan + overlay + subtitle) ....... video_renderer
  -> Dorong ke RTMP Shopee (ffmpeg -re, auto-reconnect 5x) ........ live_stream
  -> Komentar masuk (manual bridge / Livestream API) ............... comment_reader
  -> AI jawab (pola + aturan STALE, tanpa klaim palsu) ............. ai_reply
  -> Jawaban dibacakan TTS ke dalam stream ......................... voice_generator
  -> Statistik + laporan (hanya data nyata) ........................ analytics
  -> Jadwal otomatis + watchdog .................................... scheduler
  -> Kontrol lewat browser HP (Flask :8000, login password) ........ dashboard
  -> Worker VPS opsional (token, SSH tunnel / Tailscale) ........... worker_api
```

## 3. Hasil pengujian di VM (2 Des 2026)

| # | Pengujian | Hasil | Bukti |
|---|---|---|---|
| 1 | `py_compile` semua file .py (21 file) | ✅ LOLOS | `PY_COMPILE ALL OK` |
| 2 | `python -m unittest tests.test_smoke` — 19 test | ✅ LOLOS 19/19 | `Ran 19 tests ... OK` |
| 3 | `python main.py --check` | ⚠️ 9/13 | OK: Python 3.12.3, ffmpeg 8.1.2, Flask 3.1.3, requests, Pillow, edge-tts, SQLite, 5 produk. GAGAL (sesuai harapan, tanpa kredensial): RTMP kosong, Shopee Open Platform nonaktif, Affiliate API nonaktif, Gemini nonaktif |
| 4 | Dashboard Flask: login + halaman + API | ✅ LOLOS | GET /login 200; POST /login 302; GET / 200; /api/status 200 (5 produk, rtmp false); POST /api/comment → `{"baru":true}`; POST /api/reply → jawaban harga benar (arahkan ke keranjang, tanpa menyebut harga — produk STALE) |
| 5 | Seed 5 produk | ✅ LOLOS | 5 produk masuk; idempotent (seed kedua: 0 ditambah); Tumbler komisi 11,5% + link affiliate asli; produk 2–5 link kosong; semua harga STALE |
| 6 | TTS 1 kalimat promosi | ✅ LOLOS via fallback | edge-tts GAGAL di VM (lihat bawah), gTTS BERHASIL: 8,71 detik |
| 7 | Render video sampel 10 detik (Tumbler, vertikal) | ✅ LOLOS | `tes_tumbler_tiktok.mp4`: 720x1280, h264+aac, 10,000 dtk, 498.858 byte; frame tengah diperiksa visual: background studio + logo "Toko Nandita" + nama produk + "Cek harga terbaru di keranjang" (benar: STALE) + CTA "Cek Keranjang - Shopee" |
| 8 | `generate_backgrounds.py` | ✅ LOLOS | 4 PNG studio (2 preset x 2 varian) |
| 9 | Worker token auth (dalam smoke test) | ✅ LOLOS | Token salah → 401; token benar → 200 |
| 10 | Shopee/Affiliate client tanpa kredensial | ✅ LOLOS | Error jelas menyebut nama variabel .env yang harus diisi |

### Bug yang ditemukan & diperbaiki saat pengujian
1. `modules/ai_reply.py` — `kenali_inten()`: "Ukuran berapa?" dikenali
   sebagai inten harga karena kata "berapa" dicek lebih dulu. Diperbaiki:
   varian/ukuran dicek SEBELUM harga. Test 19/19 lolos setelah perbaikan.
2. `modules/video_renderer.py` — path background default salah
   (`assets/assets/backgrounds/...` karena `dirname()` dipakai dua kali).
   Diperbaiki ke path yang benar.
3. `modules/video_renderer.py` — dua argumen `-filter_complex` terpisah
   bila narasi + backsound sama-sama ada (ffmpeg hanya menerima satu).
   Diperbaiki: satu filter_complex gabungan (video + audio amix + apad).
   Sekarang render gagal pun mencatat error ffmpeg ke
   `logs/render_error.log` + mencetaknya (sebelumnya gagal diam-diam).
4. `main.py` — `flask.__version__` deprecated di Flask 3.1 → diganti
   `importlib.metadata.version("flask")`.
5. Test: ResourceWarning file SRT tidak ditutup → diperbaiki dengan
   `with open(...)`.

### Yang GAGAL di VM dan penyebabnya (bukan bug kode)
- **edge-tts**: `SSL: WRONG_VERSION_NUMBER` saat konek ke
  `speech.platform.bing.com:443` — jaringan VM ini memblokir/proxy TLS
  ke endpoint Microsoft tersebut (SAMA seperti pada proyek horror-live-ai).
  Library terpasang (7.4.2) dan jalur kode benar; sintesis edge-tts HARUS
  diuji ulang di HP/network asli. Fallback gTTS terbukti jalan.
- **espeak**: tidak terpasang di VM (cadangan offline terakhir belum teruji
  di sini). Instal di Termux dengan `pkg install espeak`.
- **Flask**: awalnya tidak terpasang di VM; dipasang saat pengujian
  (`pip install flask` → 3.1.3). Di Termux dipasang via requirements.txt.
- **`main.py --check` mengembalikan exit code 1** bila ada pemeriksaan
  yang gagal — ini disengaja (4 gagal yang diharapkan: tanpa kredensial).

## 4. Yang HANYA bisa diuji di HP Android asli / akun Shopee asli

- Compile & jalan di ARM Termux (VM ini x86_64): `pip install` di Termux,
  `pkg install python ffmpeg git ttf-dejavu`, virtualenv di Termux.
- RTMP Shopee asli (Seller Centre → streaming software) + dorong RTMP
  nyata (di VM hanya diuji render lokal, TIDAK ada streaming sungguhan).
- Livestream API asli (partner app + OAuth + shop_id + session live aktif;
  staged rollout Shopee).
- Affiliate API asli (AppId/Secret + endpoint region Indonesia +
  format signature persis — HARUS diverifikasi di dashboard affiliate).
- edge-tts di network HP (di VM diblokir proxy).
- Termux:Boot auto-start, wake-lock, daya tahan HP selama live 60 menit.
- Tampilan dashboard di browser HP + performa RAM saat ffmpeg jalan.
- Worker VPS: instalasi systemd + SSH tunnel/Tailscale + token auth
  antar perangkat (di VM hanya diuji auth token-nya saja).
- Foto produk asli Nandita (belum ada di repo — sengaja tidak di-commit).

## 5. Yang masih dibutuhkan dari Nandita (sebelum live pertama)

1. Buat repo GitHub `ai-shopee-live` dan push folder ini (URL repo
   placeholder di docs: https://github.com/karyawan-001/ai-shopee-live).
2. Instal di Termux per docs/INSTALL-TERMUX.md; isi `.env` (terutama
   `DASHBOARD_PASSWORD` — ganti dari default!).
3. Ambil RTMP URL + Stream Key Shopee yang baru sebelum tiap live
   (Seller Centre → Shopee Live → streaming software). Bila opsi itu
   tidak muncul di akunnya, pakai live manual dari aplikasi Shopee
   (video render sistem ini diputar dari HP/laptop kedua).
4. Verifikasi ulang HARGA ke-5 produk seed + isi link affiliate
   produk 2–5 (Kaos Distro, Kipas Mini, Minyak Goreng, Celana Kulot).
   Foto produk asli juga belum ada — upload lewat dashboard.
5. (Opsional) Partner app Shopee Open Platform + OAuth token untuk
   Livestream API; AppId/Secret Affiliate Open Platform; GEMINI_API_KEY;
   file `assets/music/backsound.mp3` bebas lisensi; VPS bila mau worker.
