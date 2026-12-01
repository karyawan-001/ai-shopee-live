# Setup VPS (Worker Opsional)

VPS dipakai sebagai worker tambahan: render video, TTS, streaming,
dan jadwal — supaya HP Android tidak bekerja sendirian.

> VPS di sini OPSIONAL. Tanpa VPS, semua proses jalan di Termux
> (mode "worker lokal"). VPS hanya membantu bila HP kewalahan
> atau kamu ingin proses tetap jalan saat HP dipakai hal lain.

## 1. Siapkan VPS

- VPS Linux Ubuntu 22.04 / Debian 12, RAM minimal 2 GB.
- Penyedia bebas (yang penting: kamu yang mengelola, dan
  **baca ToS penyedia** — sebagian penyedia melarang aktivitas
  tertentu; streaming RTMP biasa umumnya diizinkan, tapi periksa
  sendiri sebelum membayar).
- Catat IP VPS + user SSH (root / ubuntu).

## 2. Instalasi worker

SSH ke VPS, lalu:

```bash
sudo bash scripts/vps-install.sh
```

Script ini menginstal python3, ffmpeg, git, lalu clone repo ke
`/opt/ai-shopee-live`, membuat virtualenv, dan memasang systemd
service `ai-shopee-live-worker.service`.

Atau manual:

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip ffmpeg git fonts-dejavu-core
git clone https://github.com/karyawan-001/ai-shopee-live /opt/ai-shopee-live
cd /opt/ai-shopee-live
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
cp .env.example .env
nano .env
```

## 3. Isi .env di VPS

Minimal:
```
VPS_WORKER_TOKEN=<token-rahasia-yang-sama-dengan-di-HP>
SHOPEE_RTMP_URL=
SHOPEE_STREAM_KEY=
```
Token HARUS sama di `.env` Android dan `.env` VPS.

## 4. Jalankan service

```bash
sudo systemctl enable ai-shopee-live-worker.service
sudo systemctl start ai-shopee-live-worker.service
sudo systemctl status ai-shopee-live-worker.service
```

Update berikutnya:

```bash
cd /opt/ai-shopee-live && sudo bash scripts/vps-deploy.sh
```

## 5. Koneksi aman Android ↔ VPS — WAJIB

**JANGAN expose port worker (8001) ke internet publik tanpa HTTPS.**

Pilih salah satu:

### Opsi A — SSH tunnel (paling mudah, tanpa layanan tambahan)
Dari Termux (HP), teruskan port lokal ke VPS:

```bash
ssh -N -L 8001:localhost:8001 root@<IP-VPS>
```

Lalu di `.env` HP:
```
VPS_WORKER_URL=http://localhost:8001
```

Selama tunnel jalan, dashboard HP bisa memanggil worker lewat
localhost — aman karena tidak ada port yang terbuka ke publik.

### Opsi B — Tailscale (jaringan privat antar perangkat)
1. Instal Tailscale di HP (aplikasi) dan di VPS
   (`curl -fsSL https://tailscale.com/install.sh | sh`).
2. Login dengan akun yang sama di kedua perangkat.
3. Di `.env` HP: `VPS_WORKER_URL=http://<IP-tailscale-VPS>:8001`
4. Worker hanya mendengarkan di IP Tailscale (ubah `WORKER_PORT`
   bila perlu; jangan bind 0.0.0.0 bila tidak perlu).

## 6. Uji worker

Dari HP (dengan tunnel/Tailscale aktif):

```bash
curl -H "X-Worker-Token: <token>" http://localhost:8001/worker/status
```

Harus mengembalikan JSON `{"ok": true, "live": {...}}`.
Bila 401: token di HP dan VPS tidak sama.
Bila tidak terhubung: tunnel/Tailscale belum jalan.

## 7. Mode worker lokal (tanpa VPS)

Bila VPS tidak dipakai, jalankan worker di Termux yang sama:

```bash
python main.py --worker
```

Lalu di `.env`: `VPS_WORKER_URL=http://localhost:8001`.
