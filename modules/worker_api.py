"""Worker API untuk VPS (opsional).

Worker menjalankan proses berat (render video, TTS, streaming) di VPS
Linux, sementara Android (Termux) menjadi pengendali via dashboard.

Autentikasi: header X-Worker-Token (token dari .env VPS_WORKER_TOKEN,
HARUS sama di Android dan VPS).

Endpoint:
- POST /worker/start  {produk_ids, rtmp_url, stream_key} -> mulai live
- POST /worker/stop   -> hentikan live
- GET  /worker/status -> status live + daftar produk
- GET  /worker/logs   -> log terakhir

KEAMANAN — BACA DULU:
- JANGAN expose port worker (8001) ke internet publik tanpa HTTPS.
- Koneksi Android <-> VPS HARUS lewat SSH tunnel atau Tailscale.
  Lihat docs/VPS-SETUP.md.
- Stream key TIDAK PERNAH ditulis ke log (masking ****).
"""
import os
import threading

from flask import Flask, jsonify, request

from config import config
from modules.live_stream import mask_key, streamer

app = Flask(__name__)


def _cek_token():
    """Periksa header X-Worker-Token. Kembalikan True bila cocok."""
    token = request.headers.get("X-Worker-Token", "")
    diharapkan = config.vps_worker_token
    if not diharapkan:
        return False
    return token == diharapkan


@app.before_request
def _auth():
    if request.path.startswith("/worker/"):
        if not _cek_token():
            return jsonify({"ok": False, "error": "Token worker tidak valid."}), 401


@app.route("/worker/status", methods=["GET"])
def status():
    """Status worker + live."""
    return jsonify({
        "ok": True,
        "live": streamer.status(),
        "rtmp_tersedia": config.rtmp_tersedia,
    })


@app.route("/worker/start", methods=["POST"])
def start():
    """Mulai live di worker.

    Body JSON: {produk_ids: [1,2], video_path: "..."}.
    Bila video_path tidak diberikan, worker me-render dari produk_ids.
    rtmp_url/stream_key boleh dikirim di body (dipakai sekali jalan);
    stream key tidak pernah dicatat ke log.
    """
    data = request.get_json(silent=True) or {}
    video_path = data.get("video_path", "")
    rtmp_url = data.get("rtmp_url") or None
    stream_key = data.get("stream_key") or None

    if not video_path:
        produk_ids = data.get("produk_ids") or []
        if not produk_ids:
            return jsonify({"ok": False, "error": "produk_ids atau video_path wajib diisi."}), 400
        video_path = _render_dari_produk(produk_ids)
        if not video_path:
            return jsonify({"ok": False, "error": "Gagal me-render video produk."}), 500

    ok, pesan = streamer.start(video_path, rtmp_url=rtmp_url, stream_key=stream_key)
    return jsonify({"ok": ok, "pesan": mask_key(pesan)}), (200 if ok else 400)


def _render_dari_produk(produk_ids):
    """Render video gabungan dari daftar id produk. Kembalikan path mp4."""
    from modules.product_manager import ambil_produk
    from modules.sales_copywriter import buat_naskah
    from modules.video_renderer import render_live_loop
    from modules.voice_generator import sintesis_naskah

    produk_list = []
    audio_per_produk = {}
    for pid in produk_ids:
        produk = ambil_produk(int(pid))
        if not produk:
            continue
        naskah = buat_naskah(produk, "ramah")
        audio, _ = sintesis_naskah(naskah, f"worker_p{pid}")
        produk_list.append(produk)
        audio_per_produk[produk["id"]] = audio
    if not produk_list:
        return None
    return render_live_loop(produk_list, audio_per_produk)


@app.route("/worker/stop", methods=["POST"])
def stop():
    """Hentikan live di worker."""
    ok, pesan = streamer.stop()
    return jsonify({"ok": ok, "pesan": pesan})


@app.route("/worker/logs", methods=["GET"])
def logs():
    """Log terakhir worker (tanpa stream key)."""
    return jsonify({"ok": True, "log": streamer.log[-50:]})


def jalankan_worker(host="0.0.0.0", port=None):
    """Jalankan server worker (dipanggil main.py --worker)."""
    port = port or config.worker_port
    print(
        f"Worker API berjalan di http://{host}:{port} "
        "(akses HANYA via SSH tunnel / Tailscale!)"
    )
    app.run(host=host, port=port, threaded=True)


if __name__ == "__main__":
    jalankan_worker()
