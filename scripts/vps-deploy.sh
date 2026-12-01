#!/usr/bin/env bash
# ============================================================
# ai-shopee-live — deploy update ke VPS (tarik git + restart)
# Jalankan DI VPS, di dalam folder repo:
#   cd /opt/ai-shopee-live && sudo bash scripts/vps-deploy.sh
# ============================================================
set -e
cd "$(dirname "$0")/.."

echo "== Tarik update dari GitHub =="
git pull

echo "== Perbarui dependensi =="
if [ -x venv/bin/pip ]; then
  ./venv/bin/pip install -r requirements.txt
else
  pip install -r requirements.txt
fi

echo "== Restart worker =="
if systemctl is-active --quiet ai-shopee-live-worker.service; then
  systemctl restart ai-shopee-live-worker.service
  echo "Worker di-restart."
else
  echo "Service belum berjalan — jalankan: systemctl start ai-shopee-live-worker.service"
fi
systemctl status ai-shopee-live-worker.service --no-pager | head -15
echo "== Deploy selesai =="
