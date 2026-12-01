"""Client Shopee Open Platform v2 (Livestream API) — untuk TOKO seller.

Signing resmi HMAC-SHA256 Shopee:
    base_string = partner_id + api_path + timestamp + access_token + shop_id
    sign = HMAC-SHA256(base_string, partner_key)
    (hex digest, huruf kecil)

Endpoint livestream yang dipakai:
- POST /api/v2/livestream/create_session
- POST /api/v2/livestream/upload_image
- GET  /api/v2/livestream/get_session_detail
- POST /api/v2/livestream/start_session
- POST /api/v2/livestream/end_session
- POST /api/v2/livestream/add_item_list
- GET  /api/v2/livestream/get_latest_comment_list
- POST /api/v2/livestream/post_comment
- GET  /api/v2/livestream/get_session_metric
- GET  /api/v2/livestream/get_session_item_metric

PENTING:
- Modul ini NONAKTIF bila kredensial kosong — semua fungsi mengembalikan
  error yang jelas dengan petunjuk ke docs/CONFIG-SHOPEE.md.
- Akses Livestream API dibuka ke seller secara bertahap (staged rollout)
  dan butuh partner app + otorisasi toko (OAuth).
- Shopee TIDAK punya API untuk pin komentar.
"""
import hashlib
import hmac
import time

import requests

from config import config


class ShopeeAPIError(Exception):
    """Error dari Shopee API (atau karena kredensial belum diisi)."""


def _timestamp():
    return int(time.time())


def buat_sign(partner_id, path, timestamp, access_token, shop_id):
    """Buat signature HMAC-SHA256 resmi Shopee Open Platform."""
    base = f"{partner_id}{path}{timestamp}{access_token}{shop_id}"
    return hmac.new(
        config.shopee_partner_key.encode("utf-8"),
        base.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


class ShopeeClient:
    """Client umum Shopee Open Platform v2."""

    def __init__(self, cfg=None):
        self.cfg = cfg or config

    @property
    def aktif(self):
        return self.cfg.shopee_api_tersedia

    def _cek_kredensial(self):
        if not self.aktif:
            raise ShopeeAPIError(
                "Kredensial Shopee Open Platform belum diisi "
                "(SHOPEE_PARTNER_ID / SHOPEE_PARTNER_KEY / SHOPEE_SHOP_ID / "
                "SHOPEE_ACCESS_TOKEN). Lihat docs/CONFIG-SHOPEE.md."
            )

    def api_call(self, path, params=None, method="POST"):
        """Panggil endpoint Shopee v2. Kembalikan dict JSON respons.

        path: mis. '/api/v2/livestream/create_session'
        """
        self._cek_kredensial()
        ts = _timestamp()
        sign = buat_sign(
            self.cfg.shopee_partner_id, path, ts,
            self.cfg.shopee_access_token, self.cfg.shopee_shop_id,
        )
        url = self.cfg.shopee_api_host.rstrip("/") + path
        query = {
            "partner_id": self.cfg.shopee_partner_id,
            "timestamp": ts,
            "access_token": self.cfg.shopee_access_token,
            "shop_id": self.cfg.shopee_shop_id,
            "sign": sign,
        }
        try:
            if method.upper() == "GET":
                resp = requests.get(url, params={**query, **(params or {})}, timeout=30)
            else:
                resp = requests.post(url, params=query, json=params or {}, timeout=30)
        except requests.RequestException as e:
            raise ShopeeAPIError(f"Gagal menghubungi Shopee API: {e}")
        try:
            data = resp.json()
        except ValueError:
            raise ShopeeAPIError(f"Respons Shopee bukan JSON (HTTP {resp.status_code}).")
        if data.get("error"):
            raise ShopeeAPIError(
                f"Shopee API error {data.get('error')}: {data.get('message', '')}"
            )
        return data.get("response", data)

    # ---- Livestream ----
    def create_session(self, title, description="", cover_image_url=""):
        """Buat sesi live baru. Kembalikan detail sesi (termasuk session_id)."""
        return self.api_call("/api/v2/livestream/create_session", {
            "title": title,
            "description": description,
            "cover_image_url": cover_image_url,
        })

    def upload_image(self, image_url):
        """Upload gambar (cover) untuk sesi live."""
        return self.api_call("/api/v2/livestream/upload_image", {
            "image_url": image_url,
        })

    def get_session_detail(self, session_id):
        """Detail sesi live (status, judul, produk, dll)."""
        return self.api_call(
            "/api/v2/livestream/get_session_detail",
            {"session_id": session_id}, method="GET",
        )

    def start_session(self, session_id):
        """Mulai sesi live."""
        return self.api_call("/api/v2/livestream/start_session", {
            "session_id": session_id,
        })

    def end_session(self, session_id):
        """Akhiri sesi live."""
        return self.api_call("/api/v2/livestream/end_session", {
            "session_id": session_id,
        })

    def add_item_list(self, session_id, item_ids):
        """Tambah produk ke sesi live (item_ids = list id produk Shopee)."""
        return self.api_call("/api/v2/livestream/add_item_list", {
            "session_id": session_id,
            "item_id_list": item_ids,
        })

    def get_latest_comment_list(self, session_id, offset=0, limit=20):
        """Ambil komentar terbaru sesi live."""
        return self.api_call(
            "/api/v2/livestream/get_latest_comment_list",
            {"session_id": session_id, "offset": offset, "limit": limit},
            method="GET",
        )

    def post_comment(self, session_id, comment):
        """Kirim komentar sebagai host ke sesi live."""
        return self.api_call("/api/v2/livestream/post_comment", {
            "session_id": session_id,
            "comment": comment,
        })

    def get_session_metric(self, session_id):
        """Metrik sesi live (penonton, like, komentar, dll bila tersedia)."""
        return self.api_call(
            "/api/v2/livestream/get_session_metric",
            {"session_id": session_id}, method="GET",
        )

    def get_session_item_metric(self, session_id, item_id):
        """Metrik per produk di sesi live (klik, add-to-cart bila tersedia)."""
        return self.api_call(
            "/api/v2/livestream/get_session_item_metric",
            {"session_id": session_id, "item_id": item_id}, method="GET",
        )


# Instance global.
shopee_client = ShopeeClient()
