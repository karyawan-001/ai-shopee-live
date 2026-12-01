"""Client Shopee Affiliate Open API (GraphQL) — untuk akun affiliate.

Operasi yang didukung:
- generateShortLink : ubah URL produk menjadi link affiliate pendek
- productOfferV2     : cari penawaran produk (harga, komisi, rating)
- conversionReport   : laporan konversi / klik / komisi

Autentikasi memakai AppId + Secret dari pendaftaran Affiliate Open
Platform. Signature dihitung sebagai SHA256 dari gabungan secret,
appId, timestamp, dan body request.

PENTING — JUJUR:
- Skema signing persis dan endpoint GraphQL BERBEDA per region.
  Endpoint di sini configurable (.env AFFILIATE_API_ENDPOINT) dan
  default di bawah ini adalah CONTOH. Periksa endpoint Indonesia +
  format signature yang berlaku di dashboard Affiliate Open Platform
  kamu sebelum memakai modul ini untuk produksi.
- Tanpa AppId + Secret, modul NONAKTIF dan sistem memakai input manual.
"""
import hashlib
import json
import time

import requests

from config import config


class AffiliateAPIError(Exception):
    """Error dari Affiliate Open API (atau kredensial belum diisi)."""


def buat_sign(app_id, secret, timestamp, body):
    """Signature SHA256: secret + appId + timestamp + body (JSON compact)."""
    mentah = f"{secret}{app_id}{timestamp}{body}"
    return hashlib.sha256(mentah.encode("utf-8")).hexdigest()


class AffiliateClient:
    """Client GraphQL Affiliate Open API."""

    def __init__(self, cfg=None):
        self.cfg = cfg or config

    @property
    def aktif(self):
        return self.cfg.affiliate_api_tersedia

    def _cek_kredensial(self):
        if not self.aktif:
            raise AffiliateAPIError(
                "AppId/Secret Affiliate belum diisi (AFFILIATE_APP_ID / "
                "AFFILIATE_SECRET). Daftar di Affiliate Open Platform — "
                "lihat docs/CONFIG-AFFILIATE-API.md."
            )

    def graphql(self, query, variables=None):
        """Kirim satu operasi GraphQL. Kembalikan dict 'data'."""
        self._cek_kredensial()
        ts = str(int(time.time()))
        payload = {"query": query, "variables": variables or {}}
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        sign = buat_sign(self.cfg.affiliate_app_id, self.cfg.affiliate_secret, ts, body)
        headers = {
            "Content-Type": "application/json",
            "X-AppId": self.cfg.affiliate_app_id,
            "X-Timestamp": ts,
            "X-Sign": sign,
        }
        try:
            resp = requests.post(
                self.cfg.affiliate_endpoint, headers=headers,
                data=body.encode("utf-8"), timeout=30,
            )
        except requests.RequestException as e:
            raise AffiliateAPIError(f"Gagal menghubungi Affiliate API: {e}")
        try:
            data = resp.json()
        except ValueError:
            raise AffiliateAPIError(f"Respons Affiliate API bukan JSON (HTTP {resp.status_code}).")
        if data.get("errors"):
            raise AffiliateAPIError(f"Affiliate API error: {data['errors']}")
        return data.get("data", {})

    def generate_short_link(self, origin_url):
        """Ubah URL produk menjadi short link affiliate."""
        query = """
        mutation GenerateShortLink($originUrl: String!) {
          generateShortLink(originUrl: $originUrl) {
            shortLink
          }
        }
        """
        data = self.graphql(query, {"originUrl": origin_url})
        return data.get("generateShortLink", {}).get("shortLink")

    def cari_penawaran(self, keyword=None, shop_id=None, item_id=None, limit=10):
        """Cari penawaran produk (harga, komisi, rating bila tersedia)."""
        query = """
        query ProductOfferV2($keyword: String, $shopId: String, $itemId: String, $limit: Int) {
          productOfferV2(keyword: $keyword, shopId: $shopId, itemId: $itemId, limit: $limit) {
            nodes {
              itemId
              itemName
              price
              commissionRate
              ratingStar
              sales
              shopName
            }
          }
        }
        """
        data = self.graphql(query, {
            "keyword": keyword, "shopId": shop_id,
            "itemId": item_id, "limit": limit,
        })
        return data.get("productOfferV2", {}).get("nodes", [])

    def laporan_konversi(self, tanggal_mulai, tanggal_selesai, limit=50):
        """Laporan konversi (klik, pesanan, komisi) dalam rentang tanggal.

        Tanggal format 'YYYY-MM-DD'. Kembalikan list entri apa adanya
        dari API — tanpa diolah menjadi angka yang tidak ada.
        """
        query = """
        query ConversionReport($startDate: String!, $endDate: String!, $limit: Int) {
          conversionReport(startDate: $startDate, endDate: $endDate, limit: $limit) {
            nodes {
              orderId
              itemName
              clickTime
              orderTime
              commission
              status
            }
          }
        }
        """
        data = self.graphql(query, {
            "startDate": tanggal_mulai, "endDate": tanggal_selesai, "limit": limit,
        })
        return data.get("conversionReport", {}).get("nodes", [])


# Instance global.
affiliate_client = AffiliateClient()
