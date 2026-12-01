"""Dashboard Flask ai-shopee-live.

Login sederhana: password dari .env DASHBOARD_PASSWORD, session cookie.
Jalankan: python main.py --dashboard  (http://0.0.0.0:8000)

Menu (10): Dashboard, Produk, AI Copywriter, AI Voice, Auto Reply,
Live Streaming, Jadwal, Statistik, Pengaturan API, Riwayat.
Tombol: START/STOP/PAUSE/NEXT PRODUCT/REPEAT PROMOTION/TEST AI VOICE/
TEST AUTO REPLY.

Endpoint JSON /api/* dipakai halaman dashboard (fetch).
Upload foto/video produk: maks 20 MB, hanya jpg/png/webp/mp4.
"""
import os
from functools import wraps

from flask import (
    Flask, jsonify, redirect, render_template, request,
    send_from_directory, session, url_for,
)

from config import config
from modules import analytics
from modules.ai_reply import auto_reply, jawab_komentar
from modules.comment_reader import comment_reader
from modules.live_stream import streamer
from modules.product_manager import (
    ambil_produk, atur_urutan, daftar_produk, hapus_produk,
    simpan_file_upload, tambah_produk, ubah_produk,
)
from modules.sales_copywriter import buat_naskah, buat_naskah_variasi
from modules.scheduler import hapus_jadwal, jadwal_aktif, tambah_jadwal
from modules.voice_generator import GAYA_SUARA, sintesis

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "ai-shopee-live-secret-ubah-ini")
app.config["MAX_CONTENT_LENGTH"] = config.upload_maks_mb * 1024 * 1024


def login_diperlukan(f):
    """Dekorator: halaman membutuhkan login."""
    @wraps(f)
    def bungkus(*args, **kwargs):
        if not session.get("login"):
            return redirect(url_for("halaman_login"))
        return f(*args, **kwargs)
    return bungkus


# ---------- Halaman ----------

@app.route("/login", methods=["GET", "POST"])
def halaman_login():
    error = ""
    if request.method == "POST":
        if request.form.get("password") == config.dashboard_password:
            session["login"] = True
            return redirect(url_for("halaman_utama"))
        error = "Password salah."
    return render_template("login.html", error=error)


@app.route("/logout")
def halaman_logout():
    session.clear()
    return redirect(url_for("halaman_login"))


@app.route("/")
@login_diperlukan
def halaman_utama():
    produk = daftar_produk()
    return render_template(
        "index.html",
        produk=produk,
        live=streamer.status(),
        jadwal=jadwal_aktif(),
        sesi=analytics.ringkasan_sesi(),
        rtmp_tersedia=config.rtmp_tersedia,
        shopee_api=config.shopee_api_tersedia,
        affiliate_api=config.affiliate_api_tersedia,
    )


@app.route("/produk")
@login_diperlukan
def halaman_produk():
    return render_template("products.html", produk=daftar_produk())


@app.route("/copywriter")
@login_diperlukan
def halaman_copywriter():
    return render_template("copywriter.html", produk=daftar_produk())


@app.route("/voice")
@login_diperlukan
def halaman_voice():
    return render_template("voice.html", gaya=list(GAYA_SUARA.keys()))


@app.route("/autoreply")
@login_diperlukan
def halaman_autoreply():
    return render_template(
        "autoreply.html",
        antrean=comment_reader.antrean,
        riwayat=comment_reader.riwayat(20),
    )


@app.route("/live")
@login_diperlukan
def halaman_live():
    return render_template(
        "live.html", produk=daftar_produk(), live=streamer.status(),
        rtmp_tersedia=config.rtmp_tersedia,
    )


@app.route("/jadwal")
@login_diperlukan
def halaman_jadwal():
    return render_template("schedule.html", jadwal=jadwal_aktif())


@app.route("/statistik")
@login_diperlukan
def halaman_statistik():
    return render_template(
        "stats.html",
        sesi=analytics.ringkasan_sesi(),
        riwayat_sesi=analytics.riwayat_sesi(),
        per_produk=analytics.laporan_per_produk(),
    )


@app.route("/pengaturan")
@login_diperlukan
def halaman_pengaturan():
    return render_template(
        "settings.html",
        rtmp_tersedia=config.rtmp_tersedia,
        shopee_api=config.shopee_api_tersedia,
        affiliate_api=config.affiliate_api_tersedia,
        gemini=config.gemini_tersedia,
        nama_toko=config.nama_toko,
        suara=config.suara_tts,
    )


@app.route("/riwayat")
@login_diperlukan
def halaman_riwayat():
    return render_template(
        "index.html", produk=daftar_produk(), live=streamer.status(),
        jadwal=jadwal_aktif(), sesi=analytics.ringkasan_sesi(),
        rtmp_tersedia=config.rtmp_tersedia,
        shopee_api=config.shopee_api_tersedia,
        affiliate_api=config.affiliate_api_tersedia,
    )


@app.route("/assets/products/<path:nama>")
@login_diperlukan
def file_produk(nama):
    return send_from_directory(config.produk_dir, nama)


# ---------- API JSON ----------

@app.route("/api/status")
@login_diperlukan
def api_status():
    return jsonify({
        "ok": True,
        "live": streamer.status(),
        "antrean_komentar": comment_reader.jumlah_antrean(),
        "produk": len(daftar_produk()),
        "rtmp_tersedia": config.rtmp_tersedia,
        "shopee_api": config.shopee_api_tersedia,
        "affiliate_api": config.affiliate_api_tersedia,
    })


@app.route("/api/stats")
@login_diperlukan
def api_stats():
    return jsonify({"ok": True, "sesi": analytics.ringkasan_sesi()})


@app.route("/api/start", methods=["POST"])
@login_diperlukan
def api_start():
    """Mulai live: render loop dari produk lalu streaming."""
    from main import _render_loop

    data = request.get_json(silent=True) or {}
    ids = data.get("produk_ids") or [p["id"] for p in daftar_produk()]
    video = _render_loop([int(x) for x in ids])
    if not video:
        return jsonify({"ok": False, "pesan": "Gagal me-render video live."}), 500
    ok, pesan = streamer.start(video)
    return jsonify({"ok": ok, "pesan": pesan}), (200 if ok else 400)


@app.route("/api/stop", methods=["POST"])
@login_diperlukan
def api_stop():
    ok, pesan = streamer.stop()
    return jsonify({"ok": ok, "pesan": pesan})


@app.route("/api/pause", methods=["POST"])
@login_diperlukan
def api_pause():
    ok, pesan = streamer.pause()
    return jsonify({"ok": ok, "pesan": pesan})


@app.route("/api/resume", methods=["POST"])
@login_diperlukan
def api_resume():
    ok, pesan = streamer.resume()
    return jsonify({"ok": ok, "pesan": pesan})


@app.route("/api/next", methods=["POST"])
@login_diperlukan
def api_next():
    """NEXT PRODUCT: render video produk berikutnya lalu ganti stream."""
    from main import _render_loop

    data = request.get_json(silent=True) or {}
    pid = data.get("produk_id")
    if not pid:
        return jsonify({"ok": False, "pesan": "produk_id wajib diisi."}), 400
    video = _render_loop([int(pid)])
    if not video:
        return jsonify({"ok": False, "pesan": "Gagal me-render video produk."}), 500
    ok, pesan = streamer.next_product(video)
    return jsonify({"ok": ok, "pesan": pesan}), (200 if ok else 400)


@app.route("/api/comment", methods=["POST"])
@login_diperlukan
def api_comment():
    """Manual bridge: masukkan komentar penonton ke antrean."""
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "penonton").strip()
    teks = (data.get("teks") or "").strip()
    if not teks:
        return jsonify({"ok": False, "pesan": "Teks komentar kosong."}), 400
    baru = comment_reader.tambah_komentar(username, teks, platform="manual")
    return jsonify({"ok": True, "baru": baru})


@app.route("/api/reply", methods=["POST"])
@login_diperlukan
def api_reply():
    """Proses satu komentar dari antrean (TEST AUTO REPLY)."""
    hasil = auto_reply.proses_satu()
    if not hasil:
        return jsonify({"ok": True, "pesan": "Tidak ada komentar di antrean."})
    return jsonify({"ok": True, "hasil": hasil})


@app.route("/api/reply_preview", methods=["POST"])
@login_diperlukan
def api_reply_preview():
    """Pratinjau jawaban AI untuk satu komentar (tanpa menyimpan)."""
    data = request.get_json(silent=True) or {}
    jawaban, inten = jawab_komentar(
        data.get("username", "penonton"), data.get("teks", "")
    )
    return jsonify({"ok": True, "jawaban": jawaban, "inten": inten})


@app.route("/api/products", methods=["GET", "POST"])
@login_diperlukan
def api_products():
    if request.method == "GET":
        return jsonify({"ok": True, "produk": daftar_produk()})
    data = request.get_json(silent=True) or {}
    if not data.get("nama"):
        return jsonify({"ok": False, "pesan": "Nama produk wajib diisi."}), 400
    pid = tambah_produk(data)
    return jsonify({"ok": True, "id": pid})


@app.route("/api/products/<int:pid>", methods=["PUT", "DELETE"])
@login_diperlukan
def api_product_detail(pid):
    if request.method == "DELETE":
        hapus_produk(pid)
        return jsonify({"ok": True})
    data = request.get_json(silent=True) or {}
    ubah_produk(pid, data)
    return jsonify({"ok": True, "produk": ambil_produk(pid)})


@app.route("/api/products/<int:pid>/upload", methods=["POST"])
@login_diperlukan
def api_product_upload(pid):
    """Upload foto/video produk."""
    jenis = request.form.get("jenis", "foto")
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"ok": False, "pesan": "Tidak ada file."}), 400
    path = simpan_file_upload(file, jenis=jenis)
    if not path:
        return jsonify({"ok": False, "pesan": "File ditolak (ekstensi/ukuran)."}), 400
    ubah_produk(pid, {"foto_path" if jenis == "foto" else "video_path": path})
    return jsonify({"ok": True, "path": path})


@app.route("/api/order", methods=["POST"])
@login_diperlukan
def api_order():
    """Atur urutan promosi: {urutan: [id1, id2, ...]}."""
    data = request.get_json(silent=True) or {}
    atur_urutan([int(x) for x in data.get("urutan", [])])
    return jsonify({"ok": True})


@app.route("/api/copywriter", methods=["POST"])
@login_diperlukan
def api_copywriter():
    """Hasilkan naskah promosi untuk satu produk."""
    data = request.get_json(silent=True) or {}
    produk = ambil_produk(int(data.get("produk_id", 0)))
    if not produk:
        return jsonify({"ok": False, "pesan": "Produk tidak ditemukan."}), 404
    variasi = buat_naskah_variasi(produk)
    return jsonify({"ok": True, "naskah": variasi})


@app.route("/api/voice_test", methods=["POST"])
@login_diperlukan
def api_voice_test():
    """TEST AI VOICE: sintesis satu kalimat."""
    data = request.get_json(silent=True) or {}
    teks = data.get("teks") or "Halo semuanya! Selamat datang di live kami."
    gaya = data.get("gaya") or "perempuan_profesional"
    path, metode = sintesis(teks, "test_voice", gaya=gaya)
    if not path:
        return jsonify({"ok": False, "pesan": "Semua metode TTS gagal."}), 500
    return jsonify({"ok": True, "metode": metode, "file": os.path.basename(path)})


@app.route("/api/schedule", methods=["GET", "POST"])
@login_diperlukan
def api_schedule():
    if request.method == "GET":
        return jsonify({"ok": True, "jadwal": jadwal_aktif()})
    data = request.get_json(silent=True) or {}
    sid = tambah_jadwal(
        data.get("jam", ""), data.get("produk_ids", ""), data.get("hari", "setiap hari")
    )
    if not sid:
        return jsonify({"ok": False, "pesan": "Format jam tidak valid (HH:MM)."}), 400
    return jsonify({"ok": True, "id": sid})


@app.route("/api/schedule/<int:sid>", methods=["DELETE"])
@login_diperlukan
def api_schedule_hapus(sid):
    hapus_jadwal(sid)
    return jsonify({"ok": True})


@app.route("/api/logs")
@login_diperlukan
def api_logs():
    return jsonify({"ok": True, "log": streamer.log[-50:]})


@app.route("/api/worker_status")
@login_diperlukan
def api_worker_status():
    """Status worker VPS (bila dikonfigurasi)."""
    import requests as req

    if not config.vps_worker_url or not config.vps_worker_token:
        return jsonify({"ok": False, "pesan": "Worker VPS belum dikonfigurasi."})
    try:
        resp = req.get(
            config.vps_worker_url.rstrip("/") + "/worker/status",
            headers={"X-Worker-Token": config.vps_worker_token}, timeout=10,
        )
        return jsonify({"ok": True, "worker": resp.json()})
    except Exception as e:
        return jsonify({"ok": False, "pesan": f"Worker tidak terjangkau: {e}"})


def jalankan_dashboard():
    """Jalankan server dashboard Flask."""
    print(
        f"Dashboard berjalan di http://{config.dashboard_host}:{config.dashboard_port}\n"
        f"Password: lihat DASHBOARD_PASSWORD di .env"
    )
    app.run(host=config.dashboard_host, port=config.dashboard_port, threaded=True)
    return 0
