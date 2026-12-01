# LIMITATIONS — Batasan Jujur ai-shopee-live

Dokumen ini WAJIB dibaca sebelum live pertama. Semua batasan di bawah
ini adalah fakta dari riset integrasi resmi Shopee, bukan kekurangan
sementara yang bisa "diakali" dengan trik.

## 1. RTMP Shopee hanya untuk sebagian akun seller

- Live via software streaming (RTMP/ffmpeg/OBS) HANYA tersedia untuk
  SEBAGIAN akun seller, lewat Seller Centre → Shopee Live → streaming
  software. Akses dibuka bertahap oleh Shopee.
- Stream key kemungkinan hanya berlaku SATU sesi — ambil baru tiap live.
- **Nandita adalah affiliate** (mempromosikan produk seller lain).
  Akun affiliate saja belum tentu punya Seller Centre/toko — bila
  begitu, jalur RTMP mungkin tidak tersedia dan alternatif legalnya
  adalah **live manual dari aplikasi Shopee** (kamera HP diarahkan ke
  visual produk hasil render sistem ini).
- Sistem ini TIDAK melewati keamanan aplikasi Shopee dengan cara apa pun.

## 2. Livestream API (Open Platform) — untuk toko, bertahap

- Endpoint v2.livestream.* membutuhkan partner app (review ~24 jam),
  otorisasi toko (OAuth), dan akses yang dibuka Shopee secara bertahap.
- API ini untuk **toko seller**, bukan otomatis berlaku untuk akun
  affiliate saja.
- Shopee TIDAK punya API untuk pin komentar.
- Tanpa kredensial, modul `shopee_client` NONAKTIF dan sistem memakai
  mode manual — tetap jalan penuh.

## 3. Affiliate Open API — butuh pendaftaran, endpoint per region

- Butuh AppId + Secret dari pendaftaran Affiliate Open Platform.
- Endpoint GraphQL BERBEDA per region — nilai default di `.env.example`
  adalah contoh; periksa endpoint Indonesia di dashboard affiliate.
- Format signature persis harus diverifikasi di dashboard affiliate
  (modul memakai pola SHA256 appId+secret+timestamp+body — sesuaikan
  bila dashboard menyebutkan skema berbeda).
- Tanpa kredensial, modul affiliate NONAKTIF; produk diisi manual.

## 4. Komentar — tanpa API, jawabannya dibacakan (bukan diketik)

- Bila Livestream API aktif: komentar dibaca via
  `get_latest_comment_list` dan dibalas via `post_comment` (resmi).
- Bila tidak ada API: komentar masuk lewat **manual bridge**
  (dashboard → Auto Reply → ketik komentar penonton), dan jawaban AI
  **dibacakan lewat TTS ke dalam audio live** — penonton mendengar
  jawabannya, bukan dalam bentuk komentar tertulis.
- Sistem ini TIDAK memakai scraping atau library tidak resmi untuk Shopee.

## 5. Harga, stok, voucher — tidak pernah dikarang

- Harga yang terakhir diperbarui >24 jam dianggap STALE.
- Naskah promosi dan jawaban AI TIDAK PERNAH menyebut harga/stok/
  voucher spesifik kecuali datanya segar dan tercatat di produk.
- Bila data STALE/tidak ada, jawaban selalu mengarahkan ke
  "cek keranjang / halaman produk".
- Harga seed (5 produk Nandita) berasal dari screenshot 29 Nov 2026
  dan berstatus STALE — wajib diverifikasi ulang sebelum live.

## 6. TTS gratis — endpoint tidak resmi

- edge-tts memakai endpoint publik Microsoft Edge yang tidak resmi;
  bisa berubah atau diblokir jaringan sewaktu-waktu. Bila gagal,
  sistem memakai gTTS lalu espeak (offline, suara robot).
- Uji suara dulu di dashboard (menu AI Voice → TEST AI VOICE).

## 7. Video — ffmpeg saja, tanpa OpenCV

- OpenCV sengaja TIDAK dipakai: terlalu berat untuk Termux
  (ukuran besar, RAM tinggi, kompilasi lama). Semua efek visual
  memakai filter ffmpeg + gambar latar prosedural PIL.
- Efek "produk berputar" diwujudkan sebagai zoompan + transisi,
  bukan render 3D.

## 8. Android — HP harus menyala

- Termux + wake-lock + Termux:Boot membantu, tapi Android dapat
  mematikan proses latar bila RAM penuh atau optimasi baterai aktif.
- Auto-reconnect menangani putusnya jaringan, BUKAN HP yang mati.
- Selama live: colok charger, tutup aplikasi berat lain.

## 9. Penghasilan tidak dijamin

- Komisi affiliate mengikuti data resmi Shopee (conversionReport /
  dashboard affiliate). Sistem ini tidak menjanjikan penghasilan
  tertentu dan tidak membuat angka penjualan/komisi.
- Live yang sukses butuh konsistensi, produk yang tepat, dan interaksi
  — tidak ada jalan pintas otomatis.

## 10. VPS — opsional, dan harus aman

- Worker VPS HANYA boleh diakses lewat SSH tunnel atau Tailscale.
  Jangan expose port 8001 ke internet publik tanpa HTTPS + auth.
- VPS berbayar tetap butuh biaya sendiri; periksa ToS penyedia VPS.
