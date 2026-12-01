"""AI Copywriter penjualan: naskah promosi dari data produk.

ATURAN KERAS (anti klaim palsu):
- Harga, diskon, dan voucher HANYA disebut bila benar-benar tercatat
  di data produk DAN harganya masih segar (<24 jam).
- Bila harga STALE atau voucher tidak tercatat, naskah mengarahkan
  penonton untuk "cek keranjang" — tanpa menyebut angka.
- Rating/terjual hanya disebut bila ada di data produk.
- Tanpa GEMINI_API_KEY, naskah dibuat dari template (tetap penuh).
"""
import hashlib

from config import config
from modules.product_manager import format_rupiah, produk_stale

# Tiga pola naskah agar tidak monoton.
POLA = ["ramah", "manfaat", "checkout"]


def _voucher_teks(produk):
    """Kembalikan kalimat voucher hanya bila voucher tercatat di produk."""
    voucher = (produk.get("voucher") or "").strip() if isinstance(produk, dict) else ""
    if voucher:
        return f" Ada {voucher} — cek syaratnya di halaman produk ya."
    return ""


def _harga_teks(produk):
    """Kembalikan (teks_harga, boleh_sebut_harga).

    Harga hanya boleh disebut bila masih segar. Bila STALE, kembalikan
    arahan cek keranjang.
    """
    if produk_stale(produk):
        return ("Untuk harga terbaru, silakan cek keranjang produk ya, "
                "karena harga dan voucher bisa berubah."), False
    harga = produk.get("harga_diskon") or produk.get("harga")
    if harga:
        return f"Harganya {format_rupiah(harga)}.", True
    return "Untuk harga terbaru, silakan cek keranjang produk ya.", False


def buat_naskah(produk, pola="ramah"):
    """Buat satu naskah promosi untuk satu produk.

    produk: dict produk. pola: 'ramah' | 'manfaat' | 'checkout'.
    Kembalikan teks naskah siap dibacakan TTS.
    """
    nama = produk.get("nama", "produk ini")
    manfaat = (produk.get("manfaat") or "").strip()
    kelebihan = (produk.get("kelebihan") or "").strip()
    harga_teks, _ = _harga_teks(produk)
    voucher_teks = _voucher_teks(produk)

    rating_teks = ""
    rating = produk.get("rating")
    terjual = produk.get("terjual")
    if rating is not None:
        rating_teks = f" Ratingnya {rating} dari 5."
        if terjual:
            rating_teks += f" Sudah terjual {terjual}."
    elif terjual:
        rating_teks = f" Sudah terjual {terjual}."

    if pola == "manfaat":
        isi = (
            f"Produk ini punya keunggulan yang wajib kalian tahu. "
            f"{manfaat or 'Desainnya praktis, cocok digunakan sehari-hari.'} "
            f"{kelebihan} "
            f"{harga_teks}{voucher_teks}{rating_teks}"
        )
    elif pola == "checkout":
        isi = (
            f"Yang sudah lihat dari tadi, jangan sampai kehabisan ya. "
            f"{nama} sudah tersedia di keranjang Shopee. {harga_teks} "
            f"Silakan periksa harga, variasi, dan voucher yang tersedia "
            f"sebelum checkout.{voucher_teks}"
        )
    else:  # ramah (default)
        isi = (
            f"Halo semuanya! Selamat datang di live kami. Hari ini ada produk "
            f"menarik yang wajib kalian lihat: {nama}. "
            f"{manfaat or 'Produk ini memiliki desain praktis, cocok digunakan sehari-hari.'} "
            f"{harga_teks}{voucher_teks}{rating_teks} "
            f"Silakan cek produk yang sudah tersedia di keranjang Shopee."
        )
    return " ".join(isi.split())


def buat_naskah_variasi(produk):
    """Kembalikan 3 naskah (satu per pola) untuk satu produk."""
    return {pola: buat_naskah(produk, pola) for pola in POLA}


def naskah_sesi(produk_list):
    """Susun naskah satu sesi live: sapaan + naskah tiap produk + penutup."""
    bagian = [
        "Halo semuanya! Selamat datang di live kami. "
        "Hari ini ada beberapa produk menarik yang wajib kalian lihat. "
        "Silakan cek produk yang sudah tersedia di keranjang Shopee. "
        "Jangan lupa periksa harga, variasi, dan voucher yang tersedia sebelum checkout."
    ]
    for i, produk in enumerate(produk_list, 1):
        pola = POLA[(i - 1) % len(POLA)]
        bagian.append(buat_naskah(produk, pola))
    bagian.append(
        "Terima kasih sudah menonton live hari ini! "
        "Jangan lupa follow akun ini supaya tidak ketinggalan live berikutnya. "
        "Sampai jumpa!"
    )
    return "\n\n".join(bagian)


def buat_naskah_gemini(produk, pola="ramah"):
    """Buat naskah via Gemini bila API key tersedia; bila tidak, pakai template.

    Mengembalikan (naskah, sumber) dengan sumber 'gemini' atau 'template'.
    """
    if not config.gemini_tersedia:
        return buat_naskah(produk, pola), "template"
    try:
        import requests

        prompt = (
            "Buatkan naskah promosi live shopping Bahasa Indonesia (maks 80 kata) "
            f"untuk produk: {produk.get('nama')}. Manfaat: {produk.get('manfaat')}. "
            "Jangan mengarang harga, diskon, atau voucher. "
            "Akhiri dengan ajakan cek keranjang Shopee."
        )
        resp = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-1.5-flash:generateContent?key={config.gemini_api_key}",
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=30,
        )
        data = resp.json()
        teks = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        return teks, "gemini"
    except Exception:
        return buat_naskah(produk, pola), "template"


def hash_naskah(teks):
    """Hash naskah (untuk dedup)."""
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()[:16]
