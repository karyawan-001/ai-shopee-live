"""Manajemen produk ai-shopee-live (CRUD + upload foto/video + urutan promosi).

Aturan kesegaran harga (PENTING):
- Harga yang terakhir diperbarui lebih dari 24 jam dianggap STALE.
- Produk STALE tetap bisa dipromosikan, tapi naskah dan jawaban AI
  TIDAK BOLEH menyebut harga spesifik — harus mengarahkan ke keranjang.
- Dashboard menampilkan peringatan untuk produk STALE.
"""
import os
import shutil
from datetime import datetime, timedelta

from config import config
from modules import db as dbmod

BATAS_SEGAR_JAM = 24
EKSTENSI_FOTO = {".jpg", ".jpeg", ".png", ".webp"}
EKSTENSI_VIDEO = {".mp4", ".mov"}


def produk_stale(produk):
    """True bila harga terakhir diperbarui >24 jam lalu atau tidak tercatat."""
    tgl = produk.get("harga_updated_at") if isinstance(produk, dict) else None
    if not tgl:
        return True
    try:
        waktu = datetime.strptime(tgl, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        try:
            waktu = datetime.strptime(tgl, "%Y-%m-%d")
        except ValueError:
            return True
    return datetime.now() - waktu > timedelta(hours=BATAS_SEGAR_JAM)


def tambah_produk(data):
    """Tambah produk baru. Kembalikan id produk."""
    conn = dbmod.koneksi()
    kolom = (
        "nama,harga,harga_diskon,kategori,deskripsi,manfaat,spesifikasi,"
        "varian,ukuran,bahan,kelebihan,kekurangan,link_affiliate,foto_path,"
        "video_path,rating,terjual,komisi_persen,unggulan,urutan,durasi_detik,"
        "harga_updated_at,dibuat_at"
    )
    nilai = (
        data.get("nama", ""),
        int(data.get("harga", 0) or 0),
        data.get("harga_diskon"),
        data.get("kategori", ""),
        data.get("deskripsi", ""),
        data.get("manfaat", ""),
        data.get("spesifikasi", ""),
        data.get("varian", ""),
        data.get("ukuran", ""),
        data.get("bahan", ""),
        data.get("kelebihan", ""),
        data.get("kekurangan", ""),
        data.get("link_affiliate", ""),
        data.get("foto_path", ""),
        data.get("video_path", ""),
        data.get("rating"),
        data.get("terjual"),
        data.get("komisi_persen"),
        int(data.get("unggulan", 0) or 0),
        int(data.get("urutan", 0) or 0),
        int(data.get("durasi_detik", 60) or 60),
        data.get("harga_updated_at") or dbmod.sekarang(),
        dbmod.sekarang(),
    )
    cur = conn.execute(
        f"INSERT INTO products ({kolom}) VALUES ({','.join('?' * len(nilai))})", nilai
    )
    conn.commit()
    pid = cur.lastrowid
    conn.close()
    return pid


def ubah_produk(pid, data):
    """Ubah field produk. Bila harga diubah, harga_updated_at ikut diperbarui."""
    boleh = {
        "nama", "harga", "harga_diskon", "kategori", "deskripsi", "manfaat",
        "spesifikasi", "varian", "ukuran", "bahan", "kelebihan", "kekurangan",
        "link_affiliate", "foto_path", "video_path", "rating", "terjual",
        "komisi_persen", "unggulan", "urutan", "durasi_detik",
    }
    set_clause = []
    nilai = []
    for kunci, val in data.items():
        if kunci in boleh:
            set_clause.append(f"{kunci}=?")
            nilai.append(val)
    if "harga" in data or "harga_diskon" in data:
        set_clause.append("harga_updated_at=?")
        nilai.append(dbmod.sekarang())
    if not set_clause:
        return False
    nilai.append(pid)
    conn = dbmod.koneksi()
    conn.execute(f"UPDATE products SET {', '.join(set_clause)} WHERE id=?", nilai)
    conn.commit()
    conn.close()
    return True


def hapus_produk(pid):
    """Hapus produk berdasarkan id."""
    conn = dbmod.koneksi()
    conn.execute("DELETE FROM products WHERE id=?", (pid,))
    conn.commit()
    conn.close()
    return True


def ambil_produk(pid):
    """Ambil satu produk sebagai dict (atau None)."""
    conn = dbmod.koneksi()
    baris = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    conn.close()
    if not baris:
        return None
    produk = dict(baris)
    produk["stale"] = produk_stale(produk)
    return produk


def daftar_produk(hanya_unggulan=False):
    """Daftar semua produk terurut (unggulan dulu, lalu urutan)."""
    conn = dbmod.koneksi()
    sql = "SELECT * FROM products"
    if hanya_unggulan:
        sql += " WHERE unggulan=1"
    sql += " ORDER BY unggulan DESC, urutan ASC, id ASC"
    baris = conn.execute(sql).fetchall()
    conn.close()
    hasil = []
    for b in baris:
        produk = dict(b)
        produk["stale"] = produk_stale(produk)
        hasil.append(produk)
    return hasil


def simpan_file_upload(file_storage, jenis="foto"):
    """Simpan file upload (foto/video) ke assets/products/.

    file_storage: objek file Flask (punya .filename dan .save) atau
    path file lokal (string). Kembalikan path relatif atau None bila
    ekstensi tidak diizinkan / ukuran melebihi batas.
    """
    os.makedirs(config.produk_dir, exist_ok=True)
    batas_byte = config.upload_maks_mb * 1024 * 1024

    if isinstance(file_storage, str):
        asal = file_storage
        nama = os.path.basename(asal)
        ukuran = os.path.getsize(asal)
        if ukuran > batas_byte:
            return None
        tujuan = os.path.join(config.produk_dir, nama)
        shutil.copyfile(asal, tujuan)
        return os.path.relpath(tujuan, os.path.dirname(config.produk_dir))
    # Objek file Flask.
    nama = os.path.basename(file_storage.filename or "")
    ekst = os.path.splitext(nama)[1].lower()
    diizinkan = EKSTENSI_FOTO if jenis == "foto" else EKSTENSI_VIDEO
    if ekst not in diizinkan:
        return None
    tujuan = os.path.join(config.produk_dir, nama)
    file_storage.save(tujuan)
    if os.path.getsize(tujuan) > batas_byte:
        os.remove(tujuan)
        return None
    return os.path.relpath(tujuan, os.path.dirname(config.produk_dir))


def atur_urutan(urutan_ids):
    """Atur urutan promosi: urutan_ids = list id produk sesuai urutan tampil."""
    conn = dbmod.koneksi()
    for posisi, pid in enumerate(urutan_ids):
        conn.execute("UPDATE products SET urutan=? WHERE id=?", (posisi, pid))
    conn.commit()
    conn.close()
    return True


def produk_stale_semua():
    """Kembalikan produk-produk yang harganya sudah STALE."""
    return [p for p in daftar_produk() if p["stale"]]


def format_rupiah(nilai):
    """Format angka menjadi 'Rp7.500'."""
    try:
        return "Rp{:,.0f}".format(float(nilai)).replace(",", ".")
    except (TypeError, ValueError):
        return "Rp0"
