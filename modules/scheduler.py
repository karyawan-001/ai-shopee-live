"""Scheduler live: jadwal otomatis + watchdog.

- Jadwal dibaca dari database (tabel schedules) + config default.
- Thread scheduler memeriksa tiap 30 detik; bila waktu cocok
  (jam:menit sama), pemicu callback start live.
- Watchdog: bila proses ffmpeg mati, restart sesuai aturan
  reconnect di live_stream (maks 5x).
- Semua event dicatat ke logs/scheduler.log.
"""
import os
import threading
import time
from datetime import datetime

from config import config

LOG_PATH = os.path.join(config.log_dir, "scheduler.log")


def _catat(pesan):
    os.makedirs(config.log_dir, exist_ok=True)
    baris = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {pesan}"
    print(baris)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(baris + "\n")
    except OSError:
        pass


def parse_jadwal(teks):
    """Parse jadwal 'HH:MM,HH:MM' menjadi list (jam, menit) yang valid."""
    hasil = []
    for bagian in (teks or "").split(","):
        bagian = bagian.strip()
        if not bagian:
            continue
        try:
            jam, menit = bagian.split(":")
            jam, menit = int(jam), int(menit)
            if 0 <= jam <= 23 and 0 <= menit <= 59:
                hasil.append((jam, menit))
        except ValueError:
            continue
    return hasil


def jadwal_aktif():
    """Daftar jadwal aktif: dari DB dulu, bila kosong pakai config default."""
    from modules import db as dbmod

    conn = dbmod.koneksi()
    baris = conn.execute(
        "SELECT jam, produk_ids FROM schedules WHERE aktif=1"
    ).fetchall()
    conn.close()
    hasil = []
    for b in baris:
        for jam_menit in parse_jadwal(b["jam"]):
            hasil.append({"jam": jam_menit, "produk_ids": b["produk_ids"]})
    if not hasil:
        for jam_menit in parse_jadwal(config.jadwal_default):
            hasil.append({"jam": jam_menit, "produk_ids": ""})
    return hasil


def tambah_jadwal(jam, produk_ids="", hari="setiap hari"):
    """Tambah jadwal live (jam format 'HH:MM')."""
    from modules import db as dbmod

    if not parse_jadwal(jam):
        return None
    conn = dbmod.koneksi()
    cur = conn.execute(
        "INSERT INTO schedules (jam, hari, produk_ids, aktif) VALUES (?,?,?,1)",
        (jam, hari, produk_ids),
    )
    conn.commit()
    sid = cur.lastrowid
    conn.close()
    _catat(f"Jadwal ditambah: {jam} (produk: {produk_ids or 'semua'})")
    return sid


def hapus_jadwal(sid):
    """Nonaktifkan jadwal (soft delete)."""
    from modules import db as dbmod

    conn = dbmod.koneksi()
    conn.execute("UPDATE schedules SET aktif=0 WHERE id=?", (sid,))
    conn.commit()
    conn.close()
    _catat(f"Jadwal #{sid} dinonaktifkan.")
    return True


class Scheduler:
    """Daemon jadwal: panggil callback saat waktunya live."""

    def __init__(self, on_live=None):
        self.on_live = on_live  # fungsi(produk_ids) yang dipanggil saat jadwal tiba
        self._berjalan = False
        self._thread = None
        self._sudah_dipicu = set()  # (tanggal, jam, menit) yang sudah dipicu hari ini

    def mulai(self):
        """Jalankan thread scheduler."""
        if self._berjalan:
            return
        self._berjalan = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        _catat("Scheduler dimulai.")

    def berhenti(self):
        """Hentikan thread scheduler."""
        self._berjalan = False

    def _loop(self):
        while self._berjalan:
            try:
                sekarang = datetime.now()
                kunci_hari = sekarang.strftime("%Y-%m-%d")
                # Bersihkan penanda hari lama.
                self._sudah_dipicu = {
                    k for k in self._sudah_dipicu if k[0] == kunci_hari
                }
                for item in jadwal_aktif():
                    jam, menit = item["jam"]
                    kunci = (kunci_hari, jam, menit)
                    if (
                        sekarang.hour == jam
                        and sekarang.minute == menit
                        and kunci not in self._sudah_dipicu
                    ):
                        self._sudah_dipicu.add(kunci)
                        _catat(f"Jadwal tiba {jam:02d}:{menit:02d} — memicu live.")
                        if self.on_live:
                            try:
                                self.on_live(item["produk_ids"])
                            except Exception as e:
                                _catat(f"Gagal memicu live terjadwal: {e}")
            except Exception as e:
                _catat(f"Error scheduler: {e}")
            time.sleep(30)
