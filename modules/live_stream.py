"""Engine live streaming: dorong video ke RTMP Shopee via ffmpeg.

- start/stop/pause, ganti produk (NEXT PRODUCT)
- auto-reconnect maks 5x (backoff 10/20/40/60/120 detik)
- cek koneksi internet sebelum start
- stream key TIDAK PERNAH ditulis ke log (masking ****)

Bila akun belum punya opsi RTMP Shopee, modul tetap berguna untuk
render video + mode "manual live" (video siap diputar dari HP) —
lihat docs/CONFIG-SHOPEE.md.
"""
import os
import socket
import subprocess
import threading
import time

from config import config

BACKOFF = [10, 20, 40, 60, 120]
MAKS_RECONNECT = 5


def mask_key(teks):
    """Sembunyikan stream key dari teks log."""
    key = config.shopee_stream_key
    if key and key in str(teks):
        return str(teks).replace(key, "****")
    return str(teks)


def cek_internet(host="8.8.8.8", port=53, timeout=5):
    """Cek koneksi internet (TCP connect). Kembalikan True bila terhubung."""
    try:
        socket.create_connection((host, port), timeout=timeout).close()
        return True
    except OSError:
        return False


class LiveStreamer:
    """Satu sesi streaming ffmpeg ke RTMP."""

    def __init__(self):
        self.proses = None
        self.berjalan = False
        self.video_saat_ini = None
        self.rtmp_tujuan = None
        self.reconnect_ke = 0
        self._stop = threading.Event()
        self._watchdog = None
        self.log = []

    def _catat(self, pesan):
        baris = f"[{time.strftime('%H:%M:%S')}] {mask_key(pesan)}"
        self.log.append(baris)
        print(baris)

    def _rtmp_url_lengkap(self):
        url = config.shopee_rtmp_url.rstrip("/")
        return f"{url}/{config.shopee_stream_key}"

    def _jalankan_ffmpeg(self, video_path):
        cmd = [
            "ffmpeg", "-re", "-i", video_path,
            "-c:v", "libx264", "-preset", "veryfast", "-b:v", "2500k",
            "-maxrate", "2500k", "-bufsize", "5000k",
            "-pix_fmt", "yuv420p", "-g", "50",
            "-c:a", "aac", "-b:a", "128k",
            "-f", "flv", self._rtmp_url_lengkap(),
        ]
        self._catat(f"Memulai ffmpeg ke RTMP ({mask_key(config.shopee_rtmp_url)})")
        self.proses = subprocess.Popen(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True
        )
        return self.proses

    def start(self, video_path, rtmp_url=None, stream_key=None):
        """Mulai streaming. Kembalikan (ok, pesan)."""
        if self.berjalan:
            return False, "Live sudah berjalan."
        if rtmp_url:
            config.shopee_rtmp_url = rtmp_url
        if stream_key:
            config.shopee_stream_key = stream_key
        error = config.validasi_live()
        if error:
            return False, error[0]
        if not os.path.exists(video_path):
            return False, f"File video tidak ditemukan: {video_path}"
        if not cek_internet():
            return False, "Tidak ada koneksi internet — periksa WiFi/data seluler."
        self.video_saat_ini = video_path
        self.rtmp_tujuan = self._rtmp_url_lengkap()
        self._stop.clear()
        self.reconnect_ke = 0
        self._jalankan_ffmpeg(video_path)
        self.berjalan = True
        self._watchdog = threading.Thread(target=self._awasi, daemon=True)
        self._watchdog.start()
        self._catat("Live dimulai.")
        return True, "Live dimulai."

    def _awasi(self):
        """Watchdog: bila ffmpeg mati tiba-tiba, reconnect sesuai aturan."""
        while not self._stop.is_set() and self.berjalan:
            if self.proses is None:
                time.sleep(2)
                continue
            kode = self.proses.poll()
            if kode is None:
                time.sleep(2)
                continue
            # ffmpeg berhenti.
            if self._stop.is_set() or not self.berjalan:
                break
            if self.reconnect_ke >= MAKS_RECONNECT:
                self._catat("Reconnect gagal 5x — live dihentikan.")
                self.berjalan = False
                break
            jeda = BACKOFF[min(self.reconnect_ke, len(BACKOFF) - 1)]
            self.reconnect_ke += 1
            self._catat(f"Koneksi putus (kode {kode}) — reconnect #{self.reconnect_ke} dalam {jeda} detik.")
            time.sleep(jeda)
            if self._stop.is_set():
                break
            if not cek_internet():
                self._catat("Internet masih putus — mencoba lagi.")
                continue
            self._jalankan_ffmpeg(self.video_saat_ini)

    def pause(self):
        """Jeda live (hentikan ffmpeg, simpan video saat ini)."""
        if not self.berjalan:
            return False, "Live tidak berjalan."
        self._stop.set()
        self._hentikan_proses()
        self.berjalan = False
        self._catat("Live dijeda.")
        return True, "Live dijeda."

    def resume(self):
        """Lanjutkan live yang dijeda."""
        if self.berjalan:
            return False, "Live sudah berjalan."
        if not self.video_saat_ini:
            return False, "Tidak ada video untuk dilanjutkan."
        return self.start(self.video_saat_ini)

    def next_product(self, video_path):
        """Ganti video yang di-stream (NEXT PRODUCT)."""
        if not os.path.exists(video_path):
            return False, f"File video tidak ditemukan: {video_path}"
        self._hentikan_proses()
        self.video_saat_ini = video_path
        if self.berjalan:
            self._jalankan_ffmpeg(video_path)
            self._catat("Produk diganti — video berikutnya sedang tayang.")
        return True, "Produk diganti."

    def stop(self):
        """Hentikan live sepenuhnya."""
        self._stop.set()
        self._hentikan_proses()
        self.berjalan = False
        self._catat("Live dihentikan.")
        return True, "Live dihentikan."

    def _hentikan_proses(self):
        if self.proses and self.proses.poll() is None:
            try:
                self.proses.terminate()
                self.proses.wait(timeout=10)
            except Exception:
                try:
                    self.proses.kill()
                except Exception:
                    pass
        self.proses = None

    def status(self):
        """Status sesi live saat ini."""
        return {
            "berjalan": self.berjalan,
            "video": self.video_saat_ini,
            "reconnect_ke": self.reconnect_ke,
            "rtmp": mask_key(config.shopee_rtmp_url),
            "log_terakhir": self.log[-10:],
        }


# Satu instance global dipakai dashboard + main.py.
streamer = LiveStreamer()
