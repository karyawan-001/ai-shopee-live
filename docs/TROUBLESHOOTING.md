# Troubleshooting

## 1. `python main.py --check` menunjukkan ffmpeg GAGAL

- Termux: `pkg install ffmpeg -y` lalu cek `ffmpeg -version`.
- VPS: `sudo apt install ffmpeg -y`.
- Bila tetap gagal, pastikan PATH benar: `which ffmpeg`.

## 2. TTS gagal semua (edge-tts, gTTS, espeak)

- Periksa internet: `ping -c 2 8.8.8.8` (di Termux, ping kadang
  diblokir — coba `curl -sI https://www.google.com`).
- edge-tts memakai endpoint Microsoft yang tidak resmi; bila jaringan
  memblokirnya (error SSL), sistem otomatis memakai gTTS.
- gTTS butuh internet ke Google. Bila keduanya gagal dan espeak belum
  terinstal: `pkg install espeak` (Termux) / `sudo apt install espeak`.
- Uji manual: `python -c "from modules.voice_generator import sintesis; print(sintesis('Halo semua', 'tes'))"`.

## 3. RTMP ditolak / live tidak jalan

- Pastikan `SHOPEE_RTMP_URL` + `SHOPEE_STREAM_KEY` diisi di `.env`
  dan stream key BARU (diambil sebelum live — key lama kedaluwarsa).
- Cek pesan error ffmpeg: jalankan `python main.py --live --products 1`
  dan baca log-nya.
- Periksa URL RTMP: tidak boleh ada spasi; format umum
  `rtmp://host/app` + key terpisah (sistem menggabungkan keduanya).
- Bila Seller Centre tidak menampilkan opsi "streaming software",
  akunmu belum mendapat akses RTMP — pakai live manual dari aplikasi
  (lihat docs/CONFIG-SHOPEE.md).

## 4. Komentar tidak masuk

- Mode manual: pastikan komentar dikirim lewat dashboard
  (menu Auto Reply) — antrean terlihat di halaman yang sama.
- Mode API: pastikan kredensial Open Platform terisi dan session
  live aktif. Cek `python main.py --check` (baris Shopee Open Platform).
- Bila komentar mengandung link/URL atau kata kasar, sistem sengaja
  melewatinya (filter anti-spam) — lihat log/riwayat komentar.

## 5. Dashboard tidak bisa dibuka

- Pastikan server jalan: `python main.py --dashboard` (tunggu sampai
  muncul "Dashboard berjalan di http://...").
- Buka http://localhost:8000 di browser HP yang sama.
- Bila memakai IP lain (mis. dari laptop), pastikan `DASHBOARD_HOST`
  = 0.0.0.0 dan firewall/HP tidak memblokir port 8000.
- Password salah? Cek `DASHBOARD_PASSWORD` di `.env` (default
  `shopee-live-123` — segera ganti).

## 6. VPS worker tidak terhubung

- Pastikan service jalan: `sudo systemctl status ai-shopee-live-worker.service`.
- Pastikan SSH tunnel / Tailscale aktif (lihat docs/VPS-SETUP.md).
- Uji: `curl -H "X-Worker-Token: <token>" http://localhost:8001/worker/status`
- 401 = token di HP dan VPS tidak sama. Samakan `VPS_WORKER_TOKEN`.
- Connection refused = tunnel belum jalan / worker belum start.

## 7. Video render gagal / hitam

- Pastikan foto produk ada di `assets/products/` dan path-nya benar
  di database (menu Produk).
- Bila tidak ada foto, sistem memakai background studio prosedural —
  jalankan dulu `python scripts/generate_backgrounds.py`.
- Cek error ffmpeg dengan menjalankan render manual:
  `python main.py --render --product 1`.

## 8. Live mati tiba-tiba / HP panas

- Colok charger, tutup aplikasi berat lain.
- Jalankan `termux-wake-lock` sebelum live.
- Android dapat mematikan Termux bila RAM penuh — kurangi produk
  per sesi atau render video di VPS worker.
- Auto-reconnect sistem menangani putus jaringan (maks 5x), bukan
  HP yang mati total.

## 9. Harga produk tampil salah / kedaluwarsa

- Produk dengan harga terakhir diperbarui >24 jam berstatus STALE.
  Perbarui harga di menu Produk (mengubah harga otomatis memperbarui
  `harga_updated_at`).
- Naskah dan jawaban AI sengaja TIDAK menyebut harga spesifik untuk
  produk STALE — ini fitur keamanan, bukan bug.

## 10. Error lain

- Jalankan `python main.py --check` dan catat baris yang GAGAL.
- Periksa log: `logs/scheduler.log` dan log live di dashboard.
- Bila error Python, salin pesan error lengkap (traceback) dan
  periksa file yang disebut di baris terakhir traceback.
