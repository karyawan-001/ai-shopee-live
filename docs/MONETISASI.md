# Monetisasi — Shopee Live & Affiliate

## Cara sistem ini menghasilkan uang (jujur)

1. **Penjualan produk toko sendiri** — bila kamu punya toko Shopee,
   live mempromosikan produkmu dan penonton checkout di keranjang live.
2. **Komisi Shopee Affiliate** — bila kamu affiliate (seperti Nandita),
   penonton membeli lewat link affiliate kamu dan kamu mendapat komisi
   sesuai persen komisi produk.
3. **Peningkatan interaksi** — sapaan, pertanyaan interaktif, dan
   balasan cepat membuat penonton betah → lebih besar kemungkinan
   mereka membeli.

## Syarat yang harus dipenuhi

- Akun Shopee Affiliate aktif dan memenuhi syarat program affiliate
  (cek di dashboard Shopee Affiliate).
- Produk yang dipromosikan harus produk yang memang terdaftar di
  program affiliate / toko yang sah.
- Live harus mematuhi **Ketentuan Shopee Live** dan **Ketentuan
  Program Affiliate** (tidak ada klaim palsu, tidak ada manipulasi).
- Komisi HANYA dihitung dari data resmi: laporan konversi Affiliate
  API (`conversionReport`) atau dashboard affiliate Shopee.

## Rumus komisi (jujur)

```
komisi = harga produk terjual × komisi_persen
```

Contoh nyata (produk seed): Tumbler Macaroon Rp7.500 dengan komisi
11,5% → komisi per penjualan ≈ Rp862,50 (sebelum potongan/ketentuan
lain dari Shopee — cek ketentuan komisi yang berlaku).

> Angka di atas adalah CONTOH HITUNG dari data produk yang ada,
> bukan janji penghasilan. Komisi aktual mengikuti data resmi Shopee.

## Yang TIDAK dilakukan sistem ini

- TIDAK mengarang angka penjualan, komisi, klik, atau jumlah pembeli.
- TIDAK menjanjikan penghasilan tertentu.
- TIDAK membuat pesanan palsu, akun pembeli palsu, atau manipulasi
  penjualan — itu melanggar ketentuan Shopee dan bisa membuat akun
  diblokir.
- TIDAK menampilkan harga/stok/voucher yang sudah kedaluwarsa tanpa
  peringatan (produk STALE diberi label dan naskah tidak menyebut
  harga spesifik).

## Cara melihat penghasilanmu

- **Affiliate**: dashboard Shopee Affiliate → laporan konversi/komisi.
  Bila Affiliate API aktif, modul `analytics.laporan_konversi_affiliate()`
  mengambil data yang sama.
- **Toko sendiri**: Seller Centre → laporan penjualan.
- **Di sistem ini**: menu Statistik dashboard menampilkan sesi live
  dan penjualan manual yang kamu catat sendiri (beri label "manual").
