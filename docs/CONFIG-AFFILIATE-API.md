# Konfigurasi Affiliate Open API

Shopee Affiliate Open API (GraphQL) dipakai untuk:
- **generateShortLink** — ubah URL produk menjadi short link affiliate
- **productOfferV2** — cari penawaran produk (harga, komisi, rating)
- **conversionReport** — laporan konversi / klik / komisi

## 1. Pendaftaran

1. Buka dashboard **Shopee Affiliate** kamu.
2. Cari menu **Affiliate Open Platform** / **Open API** (nama menu bisa
   berbeda-beda — periksa bagian Developer / API di dashboard).
3. Daftarkan aplikasi: isi nama aplikasi + deskripsi + URL callback bila diminta.
4. Setelah disetujui, kamu mendapat **AppId** dan **Secret**.

## 2. Isi kredensial

```bash
# di .env
AFFILIATE_APP_ID=
AFFILIATE_SECRET=
AFFILIATE_API_ENDPOINT=https://open-api.affiliate.shopee.com/graphql
```

## 3. Endpoint GraphQL per region — PERHATIAN

Endpoint GraphQL **berbeda per region**. Nilai default di `.env.example`
adalah CONTOH. Periksa endpoint Indonesia yang berlaku di dashboard
Affiliate Open Platform kamu dan sesuaikan `AFFILIATE_API_ENDPOINT`
bila berbeda. Hal yang sama berlaku untuk format signature — bila
dashboard menyebutkan skema signing yang berbeda dari yang dipakai
modul `affiliate_client.py`, sesuaikan fungsi `buat_sign()` di sana.

## 4. Cara pakai dari kode

```python
from modules.affiliate_client import affiliate_client

# Cari penawaran produk
penawaran = affiliate_client.cari_penawaran(keyword="tumbler", limit=5)

# Buat short link affiliate
link = affiliate_client.generate_short_link("https://shopee.co.id/...")

# Laporan konversi 1-7 Desember 2026
laporan = affiliate_client.laporan_konversi("2026-12-01", "2026-12-07")
```

## 5. Bila belum punya AppId/Secret

Sistem tetap jalan penuh dengan **input manual**:
- Tambah produk lewat dashboard (menu Produk) atau `seed_products.py`.
- Isi `link_affiliate` secara manual dari dashboard Shopee Affiliate
  (salin link produk → tempel).
- Komisi dan laporan konversi dicek manual di dashboard affiliate
  Shopee — jangan mengarang angkanya di sistem ini.

## 6. Keamanan

- Secret affiliate = kredensial. Simpan HANYA di `.env`.
- Jangan pernah commit `.env` atau menampilkan Secret di screenshot.
