# Konfigurasi Shopee — RTMP & Livestream API

## A. RTMP via Seller Centre (jalur streaming software)

Ini cara live dari encoder (ffmpeg/OBS) ke Shopee Live.

### Syarat jujur
- RTMP / "streaming software" HANYA tersedia untuk SEBAGIAN akun seller.
  Shopee membuka akses ini secara bertahap — bila opsinya tidak muncul
  di akunmu, akunmu belum memenuhi syarat.
- Stream key kemungkinan hanya berlaku untuk SATU sesi — ambil baru
  sebelum tiap live.

### Langkah-langkah
1. Buka **Seller Centre** Shopee (seller.shopee.co.id) di browser.
2. Masuk ke **Marketing Centre → Shopee Live**.
3. Klik **Buat Live / Create Live Session**.
4. Isi judul live, upload cover, dan tambah produk ke keranjang live.
5. Pada pilihan sumber video, pilih **Streaming Software** (bukan kamera HP).
6. Salin **RTMP URL** dan **Stream Key** yang ditampilkan.
7. Tempel keduanya ke file `.env`:
   ```
   SHOPEE_RTMP_URL=rtmp://contoh-dari-seller-centre/live
   SHOPEE_STREAM_KEY=contoh-key-dari-seller-centre
   ```
8. Jalankan live dari dashboard (menu Live Streaming → START LIVE)
   atau CLI: `python main.py --live --products 1,2`.

### Bila opsi "streaming software" tidak muncul
Akunmu belum mendapat akses RTMP. Alternatif legal:
- **Live manual dari aplikasi Shopee**: buka aplikasi Shopee → tab
  Live → mulai live dari kamera HP. Arahkan kamera ke visual produk
  (layar laptop/HP kedua yang memutar video promosi hasil render
  sistem ini: `python main.py --render --product 1`).
- Nandita adalah **affiliate** (mempromosikan produk seller lain).
  Akun affiliate saja belum tentu punya Seller Centre / toko — bila
  begitu, live manual dari aplikasi adalah jalurnya, dan link affiliate
  tetap bisa dibagikan ke penonton.

## B. Shopee Open Platform — Livestream API (untuk TOKO)

Endpoint v2.livestream.* (create_session, start_session, end_session,
add_item_list, get_latest_comment_list, post_comment, get_session_metric,
dll) tersedia lewat partner app.

### Langkah-langkah
1. Daftar di https://open.shopee.com — buat **partner app** (tipe app:
   pilih yang sesuai; review sekitar 24 jam).
2. Catat `partner_id` dan `partner_key` dari dashboard partner.
3. Otorisasi toko lewat OAuth (toko login dan menyetujui akses) untuk
   mendapat `access_token` + `shop_id`.
4. Isi ke `.env`:
   ```
   SHOPEE_PARTNER_ID=
   SHOPEE_PARTNER_KEY=
   SHOPEE_SHOP_ID=
   SHOPEE_ACCESS_TOKEN=
   SHOPEE_API_HOST=https://partner.shopeemobile.com
   ```
5. Cek dengan `python main.py --check` — baris "Shopee Open Platform"
   harus OK.

### Batasan jujur
- API ini untuk **toko seller** — bukan otomatis berlaku untuk akun
  affiliate saja.
- Akses dibuka ke seller secara **bertahap** (staged rollout).
- Beberapa permission butuh persetujuan tambahan dari Shopee.
- Shopee TIDAK punya API untuk pin komentar.
- Token bisa kedaluwarsa — perbarui lewat proses OAuth bila API
  mengembalikan error token.

## C. Keamanan stream key & token

- Stream key = password siaranmu. Siapa pun yang memilikinya bisa
  streaming ke livemu. JANGAN kirim lewat chat publik / screenshot.
- Token API disimpan HANYA di `.env` (tidak pernah di-commit).
- Bila stream key bocor / dicurigai dipakai orang lain, reset dari
  Seller Centre sebelum live berikutnya.
