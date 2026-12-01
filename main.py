"""ai-shopee-live — CLI utama.

Penggunaan:
    python main.py --check
        Periksa ffmpeg, dependensi, database, dan konfigurasi.

    python main.py --dashboard
        Jalankan dashboard Flask (http://0.0.0.0:8000).

    python main.py --render --product <id> [--preset vertikal|horizontal]
        Render video promosi satu produk.

    python main.py --live --products <id1,id2,...>
        Render loop live lalu streaming ke RTMP Shopee.

    python main.py --schedule
        Jalankan daemon jadwal otomatis (live terjadwal + watchdog).

    python main.py --worker
        Jalankan Worker API VPS (port 8001, butuh token).
"""
import argparse
import os
import shutil
import sys
import time

from config import config


def cmd_check():
    """Periksa lingkungan dan konfigurasi. Kembalikan True bila semua OK."""
    print("== ai-shopee-live --check ==\n")
    hasil = []

    def baris(nama, ok, keterangan=""):
        hasil.append(ok)
        tanda = "OK  " if ok else "GAGAL"
        print(f"[{tanda}] {nama} {keterangan}")

    baris("Python 3", sys.version_info >= (3, 8), f"({sys.version.split()[0]})")
    baris("ffmpeg", shutil.which("ffmpeg") is not None)
    baris("ffprobe", shutil.which("ffprobe") is not None)
    try:
        import importlib.metadata

        baris("Flask", True, f"({importlib.metadata.version('flask')})")
    except ImportError:
        baris("Flask", False, "(pip install -r requirements.txt)")
    try:
        import requests
        baris("requests", True, f"({requests.__version__})")
    except ImportError:
        baris("requests", False)
    try:
        import PIL
        baris("Pillow", True, f"({PIL.__version__})")
    except ImportError:
        baris("Pillow", False)
    try:
        import edge_tts
        baris("edge-tts", True)
    except ImportError:
        baris("edge-tts", False, "(opsional — fallback gTTS/espeak)")

    # Database.
    try:
        from modules import db as dbmod

        dbmod.koneksi().close()
        baris("SQLite", True, f"({config.db_path})")
    except Exception as e:
        baris("SQLite", False, f"({e})")

    # Produk.
    try:
        from modules.product_manager import daftar_produk

        jumlah = len(daftar_produk())
        baris("Produk di database", jumlah > 0, f"({jumlah} produk)")
    except Exception as e:
        baris("Produk di database", False, f"({e})")

    # Konfigurasi.
    baris("RTMP Shopee terisi", config.rtmp_tersedia,
          "" if config.rtmp_tersedia else "(isi SHOPEE_RTMP_URL + SHOPEE_STREAM_KEY di .env)")
    baris("Shopee Open Platform", config.shopee_api_tersedia,
          "" if config.shopee_api_tersedia else "(nonaktif — mode manual)")
    baris("Affiliate API", config.affiliate_api_tersedia,
          "" if config.affiliate_api_tersedia else "(nonaktif — mode manual)")
    baris("Gemini (opsional)", config.gemini_tersedia,
          "" if config.gemini_tersedia else "(nonaktif — template)")

    print(f"\n{sum(hasil)}/{len(hasil)} pemeriksaan lolos.")
    return all(hasil)


def cmd_render(product_id, preset="vertikal"):
    """Render video satu produk."""
    from modules.product_manager import ambil_produk
    from modules.sales_copywriter import buat_naskah
    from modules.video_renderer import render_product_video
    from modules.voice_generator import sintesis_naskah

    produk = ambil_produk(product_id)
    if not produk:
        print(f"Produk #{product_id} tidak ditemukan.")
        return 1
    print(f"Merender video produk: {produk['nama']} ...")
    naskah = buat_naskah(produk, "ramah")
    audio, metode = sintesis_naskah(naskah, f"produk_{product_id}")
    print(f"Audio narasi: {len(audio)} bagian (metode: {metode})")
    path = render_product_video(produk, audio, preset=preset)
    if not path:
        print("GAGAL me-render video. Periksa ffmpeg dan file foto produk.")
        return 1
    print(f"Video tersimpan: {path}")
    return 0


def _render_loop(produk_ids, preset="vertikal"):
    """Render video gabungan untuk live. Kembalikan path mp4."""
    from modules.product_manager import ambil_produk
    from modules.sales_copywriter import buat_naskah
    from modules.video_renderer import render_live_loop
    from modules.voice_generator import sintesis_naskah

    produk_list = []
    audio_per_produk = {}
    for pid in produk_ids:
        produk = ambil_produk(int(pid))
        if not produk:
            print(f"Peringatan: produk #{pid} tidak ditemukan — dilewati.")
            continue
        naskah = buat_naskah(produk, "ramah")
        audio, _ = sintesis_naskah(naskah, f"live_p{pid}")
        produk_list.append(produk)
        audio_per_produk[produk["id"]] = audio
    if not produk_list:
        print("Tidak ada produk valid untuk live.")
        return None
    print(f"Merender loop live ({len(produk_list)} produk) ...")
    return render_live_loop(produk_list, audio_per_produk, preset=preset)


def cmd_live(produk_ids, preset="vertikal"):
    """Render loop lalu streaming ke RTMP Shopee."""
    from modules import analytics
    from modules.live_stream import streamer

    video = _render_loop(produk_ids, preset)
    if not video:
        return 1
    print(f"Video loop: {video}")
    mulai = time.strftime("%Y-%m-%d %H:%M:%S")
    ok, pesan = streamer.start(video)
    print(pesan)
    if not ok:
        return 1
    print("Live berjalan. Tekan Ctrl+C untuk berhenti.")
    try:
        while streamer.berjalan:
            time.sleep(5)
    except KeyboardInterrupt:
        print("\nMenghentikan live ...")
    streamer.stop()
    analytics.catat_sesi(
        mulai=mulai, selesai=time.strftime("%Y-%m-%d %H:%M:%S"),
        komentar=0, status="selesai",
    )
    return 0


def cmd_schedule():
    """Daemon jadwal otomatis."""
    from modules.scheduler import Scheduler

    def pemicu_live(produk_ids):
        from modules.product_manager import daftar_produk

        if produk_ids:
            ids = [int(x) for x in str(produk_ids).split(",") if x.strip().isdigit()]
        else:
            ids = [p["id"] for p in daftar_produk()]
        if not ids:
            print("Jadwal tiba, tapi tidak ada produk untuk live.")
            return
        cmd_live(ids)

    print("Daemon jadwal berjalan (Ctrl+C untuk berhenti).")
    print(f"Jadwal default: {config.jadwal_default}")
    sched = Scheduler(on_live=pemicu_live)
    sched.mulai()
    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        print("\nScheduler dihentikan.")
        sched.berhenti()
    return 0


def main():
    parser = argparse.ArgumentParser(description="ai-shopee-live")
    parser.add_argument("--check", action="store_true", help="Periksa lingkungan")
    parser.add_argument("--dashboard", action="store_true", help="Jalankan dashboard Flask")
    parser.add_argument("--render", action="store_true", help="Render video produk")
    parser.add_argument("--live", action="store_true", help="Live streaming RTMP")
    parser.add_argument("--schedule", action="store_true", help="Daemon jadwal otomatis")
    parser.add_argument("--worker", action="store_true", help="Jalankan Worker API VPS")
    parser.add_argument("--product", type=int, default=None, help="ID produk (untuk --render)")
    parser.add_argument("--products", default="", help="ID produk dipisah koma (untuk --live)")
    parser.add_argument("--preset", default="vertikal", choices=["vertikal", "horizontal"])
    args = parser.parse_args()

    if args.check:
        return 0 if cmd_check() else 1
    if args.dashboard:
        from dashboard.app import jalankan_dashboard

        return jalankan_dashboard()
    if args.render:
        if not args.product:
            print("Gunakan: python main.py --render --product <id>")
            return 1
        return cmd_render(args.product, args.preset)
    if args.live:
        ids = [int(x) for x in args.products.split(",") if x.strip().isdigit()]
        if not ids:
            print("Gunakan: python main.py --live --products <id1,id2>")
            return 1
        return cmd_live(ids, args.preset)
    if args.schedule:
        return cmd_schedule()
    if args.worker:
        from modules.worker_api import jalankan_worker

        jalankan_worker()
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
