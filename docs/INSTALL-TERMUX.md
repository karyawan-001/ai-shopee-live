# Instalasi Termux (Android) — dari Nol

Panduan ini memakai Termux di HP Android. Semua perintah siap copy-paste.
Waktu yang dibutuhkan: sekitar 15–30 menit (tergantung internet).

## 0. Yang dibutuhkan

- HP Android + aplikasi Termux (dari F-Droid — JANGAN dari Play Store yang lama)
- Internet (WiFi disarankan)
- Akun Shopee (affiliate dan/atau seller)
- Opsional: Termux:Boot (untuk auto-start) — instal dari F-Droid

## 1. Update Termux

```bash
pkg update && pkg upgrade -y
```

## 2. Instal Python, FFmpeg, Git

```bash
pkg install python ffmpeg git ttf-dejavu -y
```

Cek versi:

```bash
python --version
ffmpeg -version | head -1
```

## 3. Clone repository

```bash
cd ~
git clone https://github.com/karyawan-001/ai-shopee-live
cd ai-shopee-live
```

> Repo GitHub dibuat setelah kode ini selesai — ganti URL di atas bila
> nama repo berubah.

## 4. Virtual environment + dependensi

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 5. Konfigurasi (.env)

```bash
cp .env.example .env
nano .env
```

Isi minimal sebelum live pertama:
- `SHOPEE_RTMP_URL` + `SHOPEE_STREAM_KEY` — ambil baru sebelum tiap live
  (Seller Centre → Shopee Live → streaming software). Lihat docs/CONFIG-SHOPEE.md.
- `DASHBOARD_PASSWORD` — GANTI dari nilai default!
- `NAMA_TOKO` — nama tokomu.

Opsional (tanpa ini sistem tetap jalan mode manual):
- `SHOPEE_PARTNER_ID`, `SHOPEE_PARTNER_KEY`, `SHOPEE_SHOP_ID`,
  `SHOPEE_ACCESS_TOKEN` — Livestream API toko.
- `AFFILIATE_APP_ID`, `AFFILIATE_SECRET` — Affiliate Open API.
- `GEMINI_API_KEY` — naskah/jawaban AI variatif (free tier).

## 6. Isi produk awal (seed)

```bash
python scripts/seed_products.py
```

Mengisi 5 produk affiliate Nandita. PERINGATAN: semua harga seed
berstatus STALE (observasi 29 Nov 2026) — verifikasi ulang harga dan
isi link affiliate produk 2–5 sebelum live pertama.

## 7. Jalankan dashboard

```bash
python main.py --dashboard
```

Buka di browser HP: http://localhost:8000 — login dengan password
dari .env.

## 8. Uji AI Voice

Di dashboard: menu **AI Voice** → pilih gaya suara → TEST AI VOICE.
Bila suara edge-tts gagal (jaringan memblokir endpoint Microsoft),
sistem otomatis memakai gTTS lalu espeak.

## 9. Uji komentar (manual bridge)

Di dashboard: menu **Auto Reply** → ketik komentar penonton →
"Kirim ke Antrean" → "TEST AUTO REPLY". Jawaban AI tampil di layar
(dan saat live, dibacakan lewat TTS ke dalam stream).

## 10. Hubungkan Shopee Live

1. Di Seller Centre, buat sesi live (judul, cover, tambah produk).
2. Pilih **streaming software** → salin RTMP URL + Stream Key.
3. Tempel keduanya di .env (atau menu Pengaturan API → isi ulang .env),
   lalu jalankan ulang dashboard.
4. Di dashboard menu **Live Streaming** → START LIVE.

Bila opsi "streaming software" tidak muncul di akunmu, pakai mode
live manual dari aplikasi Shopee (lihat docs/CONFIG-SHOPEE.md).

## 11. Jalankan live dari CLI (tanpa dashboard)

```bash
# Render + streaming produk 1 dan 2:
python main.py --live --products 1,2

# Daemon jadwal otomatis:
python main.py --schedule
```

## 12. Auto-start + jaga HP tetap hidup

```bash
# Cegah Android mematikan Termux:
termux-wake-lock

# Auto-start saat HP reboot (butuh aplikasi Termux:Boot):
mkdir -p ~/.termux/boot
cat > ~/.termux/boot/ai-shopee-live.sh <<'EOF'
#!/data/data/com.termux/files/usr/bin/sh
termux-wake-lock
cd ~/ai-shopee-live
source venv/bin/activate
python main.py --schedule
EOF
chmod +x ~/.termux/boot/ai-shopee-live.sh
```

CATATAN JUJUR: Android dapat mematikan proses latar bila RAM penuh
atau baterai dioptimasi. Selama live, colok charger dan jangan buka
aplikasi berat lain. Auto-reconnect di sistem ini menangani putusnya
jaringan, BUKAN HP yang mati.

## 13. Periksa kesehatan sistem

```bash
python main.py --check
```

Perintah ini memeriksa ffmpeg, dependensi, database, produk, dan
konfigurasi — laporkan hasilnya bila ada yang GAGAL.
