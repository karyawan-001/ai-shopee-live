"""Analitik live: HANYA dari data nyata yang tersedia.

Sumber data (sesuai ketersediaan):
- Metrik sesi dari Livestream API Shopee (bila kredensial + session aktif)
- Laporan konversi Affiliate API (bila AppId/Secret tersedia)
- Entri penjualan manual (sales_log — dicatat sendiri oleh user)

Bila data tidak tersedia, laporkan "tidak tersedia".
JANGAN PERNAH mengarang angka penjualan, komisi, klik, atau pembeli.
"""
from modules import db as dbmod


def _angka_atau_tidak_tersedia(nilai):
    return nilai if nilai is not None else "tidak tersedia"


def ringkasan_sesi(session_id=None):
    """Ringkasan sesi live terakhir (atau session_id tertentu) dari database."""
    conn = dbmod.koneksi()
    if session_id:
        baris = conn.execute(
            "SELECT * FROM live_sessions WHERE id=?", (session_id,)
        ).fetchone()
    else:
        baris = conn.execute(
            "SELECT * FROM live_sessions ORDER BY id DESC LIMIT 1"
        ).fetchone()
    conn.close()
    if not baris:
        return {"ada_data": False, "pesan": "Belum ada sesi live yang tercatat."}
    s = dict(baris)
    return {
        "ada_data": True,
        "id": s["id"],
        "platform": s["platform"],
        "mulai": s["mulai"],
        "selesai": s["selesai"],
        "penonton_maks": _angka_atau_tidak_tersedia(s["penonton_maks"]),
        "komentar": s["komentar"],
        "klik_produk": _angka_atau_tidak_tersedia(s["klik_produk"]),
        "pesanan": _angka_atau_tidak_tersedia(s["pesanan"]),
        "komisi": _angka_atau_tidak_tersedia(s["komisi"]),
        "status": s["status"],
    }


def metrik_sesi_api(session_id):
    """Ambil metrik sesi dari Livestream API (bila tersedia).

    Kembalikan dict metrik atau {'tersedia': False, 'alasan': ...}.
    """
    from modules.shopee_client import ShopeeAPIError, shopee_client

    if not shopee_client.aktif:
        return {"tersedia": False,
                "alasan": "Kredensial Shopee Open Platform belum diisi."}
    try:
        data = shopee_client.get_session_metric(session_id)
        return {"tersedia": True, "data": data}
    except ShopeeAPIError as e:
        return {"tersedia": False, "alasan": str(e)}


def laporan_konversi_affiliate(tanggal_mulai, tanggal_selesai):
    """Laporan konversi dari Affiliate API (bila tersedia)."""
    from modules.affiliate_client import AffiliateAPIError, affiliate_client

    if not affiliate_client.aktif:
        return {"tersedia": False,
                "alasan": "AppId/Secret Affiliate belum diisi."}
    try:
        data = affiliate_client.laporan_konversi(tanggal_mulai, tanggal_selesai)
        return {"tersedia": True, "data": data}
    except AffiliateAPIError as e:
        return {"tersedia": False, "alasan": str(e)}


def catat_sesi(platform="shopee", mulai=None, selesai=None, **metrik):
    """Simpan sesi live ke database. Kembalikan id sesi."""
    conn = dbmod.koneksi()
    cur = conn.execute(
        "INSERT INTO live_sessions (platform, mulai, selesai, penonton_maks, "
        "komentar, klik_produk, pesanan, komisi, status) VALUES (?,?,?,?,?,?,?,?,?)",
        (
            platform, mulai or dbmod.sekarang(), selesai,
            metrik.get("penonton_maks"), metrik.get("komentar", 0),
            metrik.get("klik_produk"), metrik.get("pesanan"),
            metrik.get("komisi"), metrik.get("status", "selesai"),
        ),
    )
    conn.commit()
    sid = cur.lastrowid
    conn.close()
    return sid


def catat_penjualan_manual(produk_id, produk_nama, jumlah=1, komisi=None, catatan=""):
    """Catat penjualan secara manual (bukan data resmi Shopee).

    Gunakan bila penjualan diketahui dari Seller Centre / laporan affiliate
    dan ingin dicatat di sistem. Selalu beri label sumber 'manual'.
    """
    conn = dbmod.koneksi()
    cur = conn.execute(
        "INSERT INTO sales_log (tanggal, produk_id, produk_nama, jumlah, "
        "komisi, sumber, catatan) VALUES (?,?,?,?,?,?,?)",
        (dbmod.sekarang(), produk_id, produk_nama, jumlah, komisi,
         "manual", catatan),
    )
    conn.commit()
    sid = cur.lastrowid
    conn.close()
    return sid


def laporan_per_produk():
    """Penjualan manual per produk (dari sales_log saja)."""
    conn = dbmod.koneksi()
    baris = conn.execute(
        "SELECT produk_nama, SUM(jumlah) AS total_jual, "
        "SUM(komisi) AS total_komisi, COUNT(*) AS entri "
        "FROM sales_log GROUP BY produk_nama ORDER BY total_jual DESC"
    ).fetchall()
    conn.close()
    return [dict(b) for b in baris]


def riwayat_sesi(batas=20):
    """Daftar sesi live terakhir."""
    conn = dbmod.koneksi()
    baris = conn.execute(
        "SELECT * FROM live_sessions ORDER BY id DESC LIMIT ?", (batas,)
    ).fetchall()
    conn.close()
    return [dict(b) for b in baris]
