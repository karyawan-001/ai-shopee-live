"""AI Auto Reply komentar pembeli.

ATURAN KERAS (anti klaim palsu — paling penting di modul ini):
- JANGAN PERNAH menyebut harga / stok / voucher / diskon SPESIFIK
  dari ingatan. Hanya dari data produk yang masih SEGAR (<24 jam).
- Bila data produk STALE atau tidak ada, jawab dengan arahan
  "cek keranjang / halaman produk" — tanpa angka.
- Bila pertanyaan di luar data produk (mis. garansi toko), arahkan
  ke halaman produk / penjual.
- Dedup berdasarkan hash komentar, filter spam/URL/kata kasar,
  rate limit dari config (default 1 balasan/10 detik).

Jawaban dikembalikan sebagai TEKS untuk dibacakan TTS ke dalam
audio stream + ditampilkan di dashboard. Bila GEMINI_API_KEY ada,
jawaban bisa dibuat lebih variatif; bila tidak, template penuh.
"""
import re
import time

from config import config
from modules import db as dbmod
from modules.comment_reader import comment_reader
from modules.product_manager import daftar_produk, produk_stale

KATA_KASAR = {"anjing", "bangsat", "tolol", "goblok", "bajingan", "kampret"}
POLA_SPAM_URL = re.compile(r"(https?://|www\.|\.com|\.id|\.co\.id)", re.IGNORECASE)


def _bersihkan(teks):
    return re.sub(r"\s+", " ", (teks or "").strip().lower())


def _ada_kata(teks, kata_list):
    return any(k in teks for k in kata_list)


def kenali_inten(teks):
    """Kenali maksud komentar. Kembalikan salah satu inten."""
    t = _bersihkan(teks)
    if _ada_kata(t, ["halo", "hai", "hi ", "selamat", "pagi", "siang", "sore", "malam", "hadir", "absen"]):
        return "sapa"
    # Urutan penting: varian/ukuran dicek SEBELUM harga, karena "berapa"
    # muncul di pertanyaan ukuran juga ("Ukuran berapa?").
    if _ada_kata(t, ["warna", "hitam", "putih", "merah", "biru", "pink", "varian", "variasi", "pilihan"]):
        return "varian"
    if _ada_kata(t, ["ukuran", "size", "kecil", "besar", "ml", "liter", "cm"]):
        return "ukuran"
    if _ada_kata(t, ["harga", "berapa", "brp", "rp", "harganya"]):
        return "harga"
    if _ada_kata(t, ["stok", "stock", "ready", "tersedia", "habis", "sisa"]):
        return "stok"
    if _ada_kata(t, ["ongkir", "pengiriman", "kirim", "ekspedisi", "sampai", "lama"]):
        return "pengiriman"
    if _ada_kata(t, ["original", "ori", "asli", "kw", "palsu", "kualitas", "bagus", "awet", "bahan"]):
        return "kualitas"
    if _ada_kata(t, ["beli", "checkout", "check out", "co ", "order", "pesan", "mau", "ambil"]):
        return "cara_beli"
    if _ada_kata(t, ["voucher", "diskon", "promo", "gratis", "cashback"]):
        return "voucher"
    if _ada_kata(t, ["terima kasih", "makasih", "thanks", "mantap", "keren", "bagus banget"]):
        return "apresiasi"
    return "umum"


def _produk_saat_ini():
    """Produk yang sedang dipromosikan (unggulan pertama, atau pertama)."""
    produk = daftar_produk(hanya_unggulan=True)
    if produk:
        return produk[0]
    semua = daftar_produk()
    return semua[0] if semua else None


def jawab_komentar(username, teks, produk=None):
    """Buat jawaban untuk satu komentar.

    Kembalikan (jawaban_teks, inten). Jawaban TIDAK PERNAH berisi
    harga/stok/voucher spesifik kecuali datanya segar.
    """
    inten = kenali_inten(teks)
    produk = produk or _produk_saat_ini()
    segar = bool(produk) and not produk_stale(produk)

    if inten == "sapa":
        return (f"Halo {username}! Selamat datang di live kami. "
                "Silakan lihat-lihat produk di keranjang ya."), inten
    if inten == "harga":
        if segar and produk.get("harga"):
            from modules.product_manager import format_rupiah

            harga = produk.get("harga_diskon") or produk.get("harga")
            return (f"Halo {username}! Harganya {format_rupiah(harga)} ya. "
                    "Tapi harga dan voucher bisa berubah — cek keranjang "
                    "untuk harga terbaru sebelum checkout."), inten
        return (f"Halo {username}! Untuk harga terbaru silakan cek keranjang "
                "produk ya, karena harga dan voucher bisa berubah."), inten
    if inten == "varian":
        varian = (produk.get("varian") or "").strip() if produk else ""
        if varian:
            return (f"Silakan periksa pilihan variasi produk ya {username} — "
                    f"tersedia: {varian}. Kalau warna yang kamu cari ada, "
                    "bisa langsung dipilih sebelum checkout."), inten
        return (f"Silakan periksa pilihan variasi produk ya {username}. "
                "Jika warna yang kamu cari tersedia, kamu bisa langsung "
                "memilihnya sebelum checkout."), inten
    if inten == "ukuran":
        ukuran = (produk.get("ukuran") or "").strip() if produk else ""
        if ukuran:
            return f"Ukuran yang tersedia: {ukuran}. Cek detailnya di halaman produk ya {username}.", inten
        return (f"Silakan cek ukuran di deskripsi produk ya {username} — "
                "semua detail ukuran ada di sana."), inten
    if inten == "stok":
        return (f"Untuk stok terbaru silakan cek halaman produk ya {username}, "
                "karena stok bisa berubah sewaktu-waktu."), inten
    if inten == "pengiriman":
        return (f"Untuk ongkir dan estimasi pengiriman, silakan cek di halaman "
                f"checkout ya {username} — ongkir dihitung dari alamatmu."), inten
    if inten == "kualitas":
        return (f"Silakan cek informasi penjual, deskripsi produk, dan jaminan "
                f"keaslian yang tercantum di halaman produk ya {username}. "
                "Baca juga ulasan pembeli sebelumnya."), inten
    if inten == "cara_beli":
        return (f"Caranya gampang {username}! Klik produk di keranjang Shopee Live, "
                "pilih variasi yang kamu inginkan, lalu lanjutkan checkout."), inten
    if inten == "voucher":
        return (f"Voucher yang tersedia bisa dicek di halaman produk dan keranjang "
                f"ya {username} — voucher bisa berubah, jadi pastikan sebelum checkout."), inten
    if inten == "apresiasi":
        return f"Makasih banyak {username}! Jangan lupa follow biar tidak ketinggalan live berikutnya.", inten
    return (f"Halo {username}! Makasih sudah mampir. Kalau ada pertanyaan soal "
            "produk, tulis saja di komentar ya."), inten


def _layak_dijawab(teks):
    """Filter spam/URL/kata kasar. Kembalikan (layak, alasan)."""
    t = _bersihkan(teks)
    if POLA_SPAM_URL.search(teks):
        return False, "mengandung link"
    if any(k in t for k in KATA_KASAR):
        return False, "kata kasar"
    if len(t) < 2:
        return False, "terlalu pendek"
    if len(t) > 300:
        return False, "terlalu panjang"
    return True, ""


class AutoReply:
    """Pemroses antrean komentar: jawab satu per satu sesuai rate limit."""

    def __init__(self):
        self.terakhir_balas = 0.0
        self.beruntun_per_user = {}

    def proses_satu(self):
        """Proses satu komentar dari antrean. Kembalikan dict hasil / None."""
        komentar = comment_reader.ambil_berikutnya()
        if not komentar:
            return None
        username = komentar["username"]
        teks = komentar["teks"]

        layak, alasan = _layak_dijawab(teks)
        if not layak:
            comment_reader.tandai_dijawab(komentar["hash"], f"[dilewati: {alasan}]")
            return {"username": username, "teks": teks, "dilewati": alasan}

        # Rate limit global.
        sekarang = time.time()
        jeda = config.balas_interval_detik - (sekarang - self.terakhir_balas)
        if jeda > 0:
            time.sleep(jeda)
        self.terakhir_balas = time.time()

        # Cooldown per user (maks 3 balasan beruntun).
        hitung = self.beruntun_per_user.get(username, 0)
        if hitung >= config.balas_maks_beruntun:
            comment_reader.tandai_dijawab(
                komentar["hash"], "[dilewati: terlalu sering]"
            )
            return {"username": username, "teks": teks, "dilewati": "terlalu sering"}
        self.beruntun_per_user[username] = hitung + 1

        jawaban, inten = jawab_komentar(username, teks)
        comment_reader.tandai_dijawab(komentar["hash"], jawaban)
        return {
            "username": username, "teks": teks, "jawaban": jawaban,
            "inten": inten, "waktu": dbmod.sekarang(),
        }

    def jawab_dengan_gemini(self, username, teks):
        """Jawaban variatif via Gemini bila key ada; bila tidak, template."""
        if not config.gemini_tersedia:
            jawaban, inten = jawab_komentar(username, teks)
            return jawaban, inten, "template"
        try:
            import requests

            jawaban, inten = jawab_komentar(username, teks)
            prompt = (
                "Kamu asisten live shopping Shopee. Jawab komentar pembeli ini "
                f"dengan ramah dan singkat (maks 30 kata), dalam Bahasa Indonesia: "
                f"'{teks}'. Jangan mengarang harga, stok, atau voucher. "
                "Bila tidak tahu, arahkan ke keranjang/halaman produk."
            )
            resp = requests.post(
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-1.5-flash:generateContent?key={config.gemini_api_key}",
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=30,
            )
            data = resp.json()
            teks_jawaban = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return teks_jawaban, inten, "gemini"
        except Exception:
            jawaban, inten = jawab_komentar(username, teks)
            return jawaban, inten, "template"


# Instance global.
auto_reply = AutoReply()
