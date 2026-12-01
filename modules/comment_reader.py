"""Pembaca komentar live.

Dua sumber:
1. MANUAL BRIDGE (default aktif) — Nandita/moderator mengetik atau
   menempel komentar penonton lewat dashboard (POST /api/comment).
   Ini satu-satunya cara yang selalu tersedia tanpa API.
2. SHOPEE LIVESTREAM API — polling get_latest_comment_list tiap
   10 detik, hanya bila kredensial + session aktif.

Semua komentar masuk ke satu antrean (in-memory + SQLite) dan
diproses oleh ai_reply. Komentar TIDAK PERNAH ditulis ke log
dengan data pribadi lain — hanya username + teks.
"""
import hashlib
import threading
import time

from config import config
from modules import db as dbmod


def _hash_komentar(username, teks):
    return hashlib.sha256(f"{username}|{teks}".encode("utf-8")).hexdigest()[:16]


class CommentReader:
    """Antrean komentar dari semua sumber."""

    def __init__(self):
        self.antrean = []          # komentar yang belum dijawab
        self._kunci = threading.Lock()
        self._polling = False
        self._thread_polling = None
        self.session_id = None

    def tambah_komentar(self, username, teks, platform="manual"):
        """Masukkan satu komentar ke antrean + SQLite. Kembalikan True bila baru."""
        teks = (teks or "").strip()
        if not teks:
            return False
        h = _hash_komentar(username, teks)
        conn = dbmod.koneksi()
        ada = conn.execute(
            "SELECT id FROM comments WHERE hash=? AND sudah_dijawab=0", (h,)
        ).fetchone()
        if ada:
            conn.close()
            return False  # duplikat yang belum dijawab
        conn.execute(
            "INSERT INTO comments (platform, username, teks, waktu, hash) "
            "VALUES (?, ?, ?, ?, ?)",
            (platform, username, teks, dbmod.sekarang(), h),
        )
        conn.commit()
        conn.close()
        with self._kunci:
            self.antrean.append({
                "username": username, "teks": teks,
                "platform": platform, "hash": h,
                "waktu": dbmod.sekarang(),
            })
        return True

    def ambil_berikutnya(self):
        """Ambil komentar tertua yang belum dijawab (atau None)."""
        with self._kunci:
            if self.antrean:
                return self.antrean.pop(0)
        return None

    def jumlah_antrean(self):
        with self._kunci:
            return len(self.antrean)

    def tandai_dijawab(self, hash_komentar, jawaban):
        """Tandai komentar sudah dijawab + simpan jawabannya."""
        conn = dbmod.koneksi()
        conn.execute(
            "UPDATE comments SET sudah_dijawab=1, jawaban=? WHERE hash=?",
            (jawaban, hash_komentar),
        )
        conn.commit()
        conn.close()

    # ---- polling Shopee Livestream API ----
    def mulai_polling_shopee(self, session_id, interval=10):
        """Mulai polling komentar via Livestream API (butuh kredensial)."""
        from modules.shopee_client import ShopeeAPIError, shopee_client

        if not shopee_client.aktif:
            return False, (
                "Polling Shopee tidak aktif — kredensial Open Platform belum diisi. "
                "Pakai manual bridge lewat dashboard."
            )
        self.session_id = session_id
        self._polling = True
        self._thread_polling = threading.Thread(
            target=self._loop_polling, args=(interval,), daemon=True
        )
        self._thread_polling.start()
        return True, "Polling komentar Shopee dimulai."

    def _loop_polling(self, interval):
        from modules.shopee_client import shopee_client

        offset = 0
        while self._polling and self.session_id:
            try:
                hasil = shopee_client.get_latest_comment_list(
                    self.session_id, offset=offset, limit=20
                )
                daftar = hasil.get("comment_list") or hasil.get("comments") or []
                for k in daftar:
                    nama = k.get("user_name") or k.get("username") or "penonton"
                    teks = k.get("comment") or k.get("content") or ""
                    if self.tambah_komentar(nama, teks, platform="shopee"):
                        offset += 1
            except Exception as e:
                print(f"[comment_reader] polling gagal: {e}")
            time.sleep(interval)

    def berhenti_polling(self):
        """Hentikan polling Shopee."""
        self._polling = False
        self.session_id = None

    def riwayat(self, batas=50):
        """Komentar terakhir dari SQLite (untuk dashboard Riwayat)."""
        conn = dbmod.koneksi()
        baris = conn.execute(
            "SELECT * FROM comments ORDER BY id DESC LIMIT ?", (batas,)
        ).fetchall()
        conn.close()
        return [dict(b) for b in baris]


# Satu instance global.
comment_reader = CommentReader()
