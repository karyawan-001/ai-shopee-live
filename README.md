# AI Shopee Live Seller — Tanpa Wajah (Android Termux + GitHub + VPS)

Sistem live streaming berjualan di **Shopee Live** tanpa menampilkan
wajah manusia: presenter AI virtual membacakan promosi produk, menjawab
komentar penonton, dan mengganti produk secara otomatis — dari HP Android
(Termux) dengan opsi worker VPS.

## Fitur

- 🎙️ **AI Presenter tanpa wajah** — 5 gaya suara Bahasa Indonesia
  (perempuan/laki-laki profesional, ramah, energik, santai)
- ✍️ **AI Copywriter** — naskah promosi dari data produk, tanpa klaim palsu
- 💬 **AI Auto Reply** — jawab pertanyaan harga, varian, ukuran, stok,
  pengiriman, cara beli (aturan keras: tidak pernah mengarang harga/stok)
- 🎬 **Video promosi otomatis** — foto produk zoom, overlay harga/nama/
  diskon, subtitle, logo toko (ffmpeg, tanpa OpenCV)
- 📺 **Live streaming RTMP** — ffmpeg + auto-reconnect, START/STOP/PAUSE/
  NEXT PRODUCT
- 🛒 **Manajemen produk** — CRUD, upload foto/video, urutan promosi,
  peringatan harga STALE (>24 jam)
- 📅 **Jadwal live otomatis** + watchdog
- 📊 **Analitik jujur** — hanya data nyata (API / entri manual)
- 🖥️ **Dashboard Flask** di browser HP (10 menu, login password)
- 🔌 **Worker VPS opsional** — API bertoken, via SSH tunnel / Tailscale

## Mulai Cepat (Termux)

```bash
pkg update && pkg upgrade -y
pkg install python ffmpeg git ttf-dejavu -y
git clone https://github.com/karyawan-001/ai-shopee-live
cd ai-shopee-live
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env   # isi SHOPEE_RTMP_URL + SHOPEE_STREAM_KEY + DASHBOARD_PASSWORD
python scripts/seed_products.py
python main.py --check
python main.py --dashboard   # buka http://localhost:8000
```

Panduan lengkap: [docs/INSTALL-TERMUX.md](docs/INSTALL-TERMUX.md)

## Perintah CLI

```bash
python main.py --check                              # periksa lingkungan
python main.py --dashboard                          # dashboard Flask :8000
python main.py --render --product 1                 # render video 1 produk
python main.py --live --products 1,2,3              # render + streaming RTMP
python main.py --schedule                           # daemon jadwal otomatis
python main.py --worker                             # Worker API VPS :8001
```

## Struktur

```
ai-shopee-live/
├── main.py, config.py, requirements.txt
├── modules/        # 15 modul (produk, copywriter, voice, video,
│                   # live_stream, shopee_client, affiliate_client,
│                   # comment_reader, ai_reply, analytics, scheduler, worker_api, db)
├── dashboard/      # Flask app + 11 template + static
├── scripts/        # seed_products, generate_backgrounds, vps-install, vps-deploy
├── assets/         # products/, backgrounds/ (prosedural), music/, fonts/
├── docs/           # INSTALL-TERMUX, CONFIG-SHOPEE, CONFIG-AFFILIATE-API,
│                   # VPS-SETUP, MONETISASI, TROUBLESHOOTING
└── tests/          # test_smoke.py
```

## Produk Seed (data nyata Nandita)

`python scripts/seed_products.py` mengisi 5 produk affiliate:
Tumbler Macaroon Kaca 500ml (Rp7.500, komisi 11,5%, link affiliate asli),
Kaos Distro Paket 3 (Rp37.500), Kipas Mini LED Turbo (Rp27.900),
Minyak Goreng Rose Brand 1L (Rp1.100 — harga promo, perlu verifikasi),
Celana Kulot Salur Pita (Rp17.999).

**PERINGATAN:** harga seed berstatus STALE (observasi 29 Nov 2026).
Verifikasi ulang harga dan isi link affiliate produk 2–5 sebelum live.

## Batasan — baca dulu: [LIMITATIONS.md](LIMITATIONS.md)

Ringkasnya:
- RTMP Shopee hanya untuk SEBAGIAN akun seller; tanpa itu, pakai live
  manual dari aplikasi Shopee.
- Livestream API & Affiliate API butuh pendaftaran + kredensial; tanpa
  itu sistem memakai input manual (tetap jalan penuh).
- Tanpa API, komentar dibaca lewat manual bridge dan jawaban AI
  dibacakan lewat TTS ke dalam live.
- Harga/stok/voucher tidak pernah dikarang — bila data tidak segar,
  sistem mengarahkan penonton ke keranjang/halaman produk.
- Penghasilan tidak dijamin; Android bisa mematikan proses latar.

## Keamanan

- Semua kredensial di `.env` (tidak pernah di-commit).
- Dashboard berpassword; worker VPS bertoken + wajib SSH tunnel/Tailscale.
- Tidak ada scraping, tidak ada bot penonton/pesanan palsu.
