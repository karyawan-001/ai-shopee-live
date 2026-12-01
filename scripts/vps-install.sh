#!/usr/bin/env bash
# ============================================================
# ai-shopee-live — instalasi worker di VPS Ubuntu/Debian
# Jalankan sebagai root / sudo di VPS:
#   curl -sL <URL-REPO>/raw/main/scripts/vps-install.sh | sudo bash
# ATAU salin file ini ke VPS lalu:  sudo bash vps-install.sh
#
# Yang diinstal: python3, ffmpeg, git, pip, virtualenv,
# repo ai-shopee-live, systemd service (Restart=always).
#
# SETELAH instalasi, isi file .env di /opt/ai-shopee-live/.env
# (salin dari .env.example) — terutama VPS_WORKER_TOKEN.
# ============================================================
set -e
REPO_URL="${REPO_URL:-https://github.com/karyawan-001/ai-shopee-live}"
TARGET_DIR="/opt/ai-shopee-live"

echo "== Update sistem =="
apt-get update -y
apt-get upgrade -y

echo "== Instal dependensi sistem =="
apt-get install -y python3 python3-venv python3-pip ffmpeg git curl fonts-dejavu-core

echo "== Clone / update repo =="
if [ -d "$TARGET_DIR/.git" ]; then
  cd "$TARGET_DIR" && git pull
else
  git clone "$REPO_URL" "$TARGET_DIR"
  cd "$TARGET_DIR"
fi

echo "== Virtual environment + requirements =="
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

echo "== File .env =="
if [ ! -f .env ]; then
  cp .env.example .env
  echo "PERHATIAN: isi .env di $TARGET_DIR/.env (terutama VPS_WORKER_TOKEN)."
fi
mkdir -p database logs assets/audio_tmp assets/products

echo "== Systemd service =="
cat > /etc/systemd/system/ai-shopee-live-worker.service <<'EOF'
[Unit]
Description=AI Shopee Live Worker
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=/opt/ai-shopee-live
ExecStart=/opt/ai-shopee-live/venv/bin/python main.py --worker
Restart=always
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable ai-shopee-live-worker.service
echo "== Selesai =="
echo "1) Isi .env: nano $TARGET_DIR/.env"
echo "2) Jalankan worker: systemctl start ai-shopee-live-worker.service"
echo "3) Cek status: systemctl status ai-shopee-live-worker.service"
echo "4) JANGAN expose port 8001 ke publik — pakai SSH tunnel / Tailscale (lihat docs/VPS-SETUP.md)."
