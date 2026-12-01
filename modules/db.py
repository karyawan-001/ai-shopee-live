"""Database SQLite ai-shopee-live (stdlib sqlite3 saja).

Tabel:
- products      : katalog produk yang dipromosikan
- live_sessions : riwayat sesi live
- comments      : komentar penonton + status jawaban
- schedules     : jadwal live
- sales_log     : entri penjualan manual (bukan data resmi Shopee)

File .db TIDAK boleh di-commit (lihat .gitignore).
"""
import os
import sqlite3
from datetime import datetime

from config import config

SKEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL,
    harga INTEGER NOT NULL DEFAULT 0,
    harga_diskon INTEGER DEFAULT NULL,
    kategori TEXT DEFAULT '',
    deskripsi TEXT DEFAULT '',
    manfaat TEXT DEFAULT '',
    spesifikasi TEXT DEFAULT '',
    varian TEXT DEFAULT '',
    ukuran TEXT DEFAULT '',
    bahan TEXT DEFAULT '',
    kelebihan TEXT DEFAULT '',
    kekurangan TEXT DEFAULT '',
    link_affiliate TEXT DEFAULT '',
    foto_path TEXT DEFAULT '',
    video_path TEXT DEFAULT '',
    rating REAL DEFAULT NULL,
    terjual INTEGER DEFAULT NULL,
    komisi_persen REAL DEFAULT NULL,
    unggulan INTEGER DEFAULT 0,
    urutan INTEGER DEFAULT 0,
    durasi_detik INTEGER DEFAULT 60,
    harga_updated_at TEXT DEFAULT NULL,
    dibuat_at TEXT DEFAULT NULL
);
CREATE TABLE IF NOT EXISTS live_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT DEFAULT 'shopee',
    mulai TEXT,
    selesai TEXT,
    penonton_maks INTEGER DEFAULT NULL,
    komentar INTEGER DEFAULT 0,
    klik_produk INTEGER DEFAULT NULL,
    pesanan INTEGER DEFAULT NULL,
    komisi REAL DEFAULT NULL,
    status TEXT DEFAULT 'selesai'
);
CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT DEFAULT 'manual',
    username TEXT DEFAULT 'penonton',
    teks TEXT NOT NULL,
    waktu TEXT,
    sudah_dijawab INTEGER DEFAULT 0,
    jawaban TEXT DEFAULT '',
    hash TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jam TEXT NOT NULL,
    hari TEXT DEFAULT 'setiap hari',
    produk_ids TEXT DEFAULT '',
    aktif INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS sales_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tanggal TEXT,
    produk_id INTEGER DEFAULT NULL,
    produk_nama TEXT DEFAULT '',
    jumlah INTEGER DEFAULT 1,
    komisi REAL DEFAULT NULL,
    sumber TEXT DEFAULT 'manual',
    catatan TEXT DEFAULT ''
);
"""


def koneksi(db_path=None):
    """Buka koneksi SQLite (buat file + skema bila belum ada)."""
    path = db_path or config.db_path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SKEMA)
    conn.commit()
    return conn


def sekarang():
    """Waktu sekarang sebagai string ISO (WIB tidak dikonversi — jam sistem)."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
