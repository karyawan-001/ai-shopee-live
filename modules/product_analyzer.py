"""Analisis produk: memberi skor kelayakan promosi dari data yang ADA.

Skor 0–100 dihitung dari komisi, rating, jumlah terjual, dan kelengkapan
data. Bila data kosong, skor 0 dengan penjelasan "data belum lengkap".
TIDAK PERNAH mengarang rating, komisi, atau angka penjualan.
"""
from modules.product_manager import produk_stale


def analisis_produk(produk):
    """Kembalikan dict {skor, alasan[], peringatan[]}.

    produk: dict dari product_manager.ambil_produk / daftar_produk.
    """
    skor = 0
    alasan = []
    peringatan = []

    komisi = produk.get("komisi_persen")
    if komisi is not None:
        try:
            komisi = float(komisi)
            skor += min(40, komisi * 3)  # komisi 11,5% -> ~34 poin
            alasan.append(f"Komisi {komisi}% — menarik untuk affiliate.")
        except (TypeError, ValueError):
            peringatan.append("Komisi tidak valid.")
    else:
        peringatan.append("Komisi belum diketahui — isi dulu agar skor akurat.")

    rating = produk.get("rating")
    if rating is not None:
        try:
            rating = float(rating)
            skor += max(0, (rating - 3.0) * 10)  # rating 4,8 -> 18 poin
            alasan.append(f"Rating {rating}/5.")
        except (TypeError, ValueError):
            peringatan.append("Rating tidak valid.")
    else:
        peringatan.append("Rating belum diketahui.")

    terjual = produk.get("terjual")
    if terjual is not None:
        try:
            terjual = int(terjual)
            if terjual >= 1000:
                skor += 20
                alasan.append(f"Sudah terjual {terjual} — terbukti laku.")
            elif terjual >= 100:
                skor += 12
                alasan.append(f"Sudah terjual {terjual}.")
            elif terjual > 0:
                skor += 5
                alasan.append(f"Sudah terjual {terjual} (masih sedikit).")
        except (TypeError, ValueError):
            peringatan.append("Jumlah terjual tidak valid.")
    else:
        peringatan.append("Jumlah terjual belum diketahui.")

    # Kelengkapan data (maks 22 poin).
    lengkap = 0
    for field in ("deskripsi", "manfaat", "kelebihan", "foto_path"):
        if produk.get(field):
            lengkap += 1
    skor += lengkap * 5
    if lengkap < 4:
        peringatan.append("Data produk belum lengkap (deskripsi/manfaat/foto).")

    if not produk.get("link_affiliate"):
        peringatan.append("Link affiliate belum diisi — produk belum bisa menghasilkan komisi.")

    if produk_stale(produk):
        peringatan.append(
            "Harga STALE (terakhir diperbarui >24 jam lalu) — verifikasi ulang "
            "harga sebelum live; naskah tidak akan menyebut harga spesifik."
        )

    skor = max(0, min(100, int(skor)))
    if skor == 0 and not alasan:
        alasan.append("Data belum lengkap — skor 0.")

    return {"skor": skor, "alasan": alasan, "peringatan": peringatan}


def rekomendasi_urutan(produk_list):
    """Urutkan produk berdasarkan skor tertinggi (untuk susunan promosi)."""
    dinilai = [(analisis_produk(p)["skor"], p) for p in produk_list]
    dinilai.sort(key=lambda x: x[0], reverse=True)
    return [{"skor": s, "produk": p} for s, p in dinilai]
