"""Seed 5 produk affiliate Nandita ke database.

DATA NYATA dari catatan (screenshot 29 Nov 2026):
1. Tumbler Macaroon Kaca 500ml — Rp7.500, komisi 11,5%,
   link affiliate ASLI: https://s.shopee.co.id/2gD5n9HLjV?share_channel_code=1
2. Kaos Distro Paket 3 — Rp37.500 (link affiliate BELUM diketahui)
3. Kipas Mini LED Turbo — Rp27.900 (link affiliate BELUM diketahui)
4. Minyak Goreng Rose Brand 1L — Rp1.100 (HARGA PROMO di screenshot,
   perlu verifikasi; link affiliate BELUM diketahui)
5. Celana Kulot Salur Pita — Rp17.999 (link affiliate BELUM diketahui)

KEJUJURAN HARGA:
- harga_updated_at diisi tanggal observasi (29 Nov 2026), BUKAN hari ini.
  Artinya kelima produk langsung berstatus STALE (>24 jam) sampai
  harganya diverifikasi ulang — naskah dan jawaban AI tidak akan
  menyebut harga spesifik sebelum verifikasi. Ini disengaja demi
  keamanan (jangan sampai menyebut harga kedaluwarsa saat live).
- Untuk produk 2–5, link_affiliate dikosongkan + ditandai di deskripsi.
  JANGAN mengarang link Shopee.

Jalankan:  python scripts/seed_products.py
Jalankan ulang aman (idempotent): produk dengan nama sama dilewati.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules import db as dbmod
from modules.product_manager import daftar_produk, tambah_produk

TANGGAL_OBSERVASI = "2026-11-29 17:00:00"

PRODUK = [
    {
        "nama": "Tumbler Macaroon Kaca 500ml",
        "harga": 7500,
        "kategori": "Peralatan Minum",
        "deskripsi": "Tumbler kaca 500ml warna macaroon, praktis dibawa sehari-hari.",
        "manfaat": "Minum tetap stylish, mudah dibawa, kapasitas 500ml pas untuk sehari-hari.",
        "kelebihan": "Kaca tebal, warna macaroon lucu, tutup rapat anti tumpah.",
        "link_affiliate": "https://s.shopee.co.id/2gD5n9HLjV?share_channel_code=1",
        "komisi_persen": 11.5,
        "unggulan": 1,
        "urutan": 0,
        "durasi_detik": 60,
    },
    {
        "nama": "Kaos Distro Paket 3",
        "harga": 37500,
        "kategori": "Fashion Pria",
        "deskripsi": "Kaos distro paket 3 pcs, bahan adem, cocok dipakai harian.",
        "manfaat": "Satu paket isi 3 kaos — hemat dan bisa ganti-ganti tiap hari.",
        "kelebihan": "Bahan adem, jahitan rapi, harga paket lebih murah.",
        "link_affiliate": "",
        "komisi_persen": None,
        "unggulan": 0,
        "urutan": 1,
        "durasi_detik": 60,
    },
    {
        "nama": "Kipas Mini LED Turbo",
        "harga": 27900,
        "kategori": "Elektronik",
        "deskripsi": "Kipas mini portable dengan LED dan angin turbo, bisa dibawa ke mana saja.",
        "manfaat": "Sejuk di mana saja — di kamar, di perjalanan, atau saat mati lampu.",
        "kelebihan": "Angin kencang, ada lampu LED, baterai tahan lama, ringan.",
        "link_affiliate": "",
        "komisi_persen": None,
        "unggulan": 0,
        "urutan": 2,
        "durasi_detik": 60,
    },
    {
        "nama": "Minyak Goreng Rose Brand 1L",
        "harga": 1100,
        "kategori": "Kebutuhan Dapur",
        "deskripsi": "Minyak goreng Rose Brand 1 liter. HARGA DI ATAS ADALAH HARGA PROMO "
                     "di screenshot — WAJIB diverifikasi ulang sebelum live.",
        "manfaat": "Kebutuhan dapur sehari-hari, cocok untuk menggoreng.",
        "kelebihan": "Merek terkenal, kemasan 1 liter praktis.",
        "link_affiliate": "",
        "komisi_persen": None,
        "unggulan": 0,
        "urutan": 3,
        "durasi_detik": 60,
    },
    {
        "nama": "Celana Kulot Salur Pita",
        "harga": 17999,
        "kategori": "Fashion Wanita",
        "deskripsi": "Celana kulot motif salur dengan aksen pita, nyaman dipakai harian.",
        "manfaat": "Nyaman dan modis — cocok untuk santai maupun jalan-jalan.",
        "kelebihan": "Bahan adem, motif salur, ada aksen pita manis.",
        "link_affiliate": "",
        "komisi_persen": None,
        "unggulan": 0,
        "urutan": 4,
        "durasi_detik": 60,
    },
]


def main():
    dbmod.koneksi().close()
    sudah = {p["nama"] for p in daftar_produk()}
    ditambah = 0
    for data in PRODUK:
        if data["nama"] in sudah:
            print(f"Dilewati (sudah ada): {data['nama']}")
            continue
        data = dict(data)
        data["harga_updated_at"] = TANGGAL_OBSERVASI
        if not data.get("link_affiliate"):
            data["deskripsi"] = (data.get("deskripsi", "") + " [Link affiliate belum diisi.]").strip()
        pid = tambah_produk(data)
        print(f"Ditambah #{pid}: {data['nama']} (Rp{data['harga']:,})")
        ditambah += 1
    print(f"\nSelesai: {ditambah} produk baru ditambahkan.")
    print("PERINGATAN: semua harga berstatus STALE (observasi 29 Nov 2026).")
    print("Verifikasi ulang harga + isi link affiliate sebelum live pertama.")


if __name__ == "__main__":
    main()
