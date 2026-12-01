"""Smoke test ai-shopee-live — tanpa internet / API key / kredensial.

Jalankan:  python -m unittest tests.test_smoke -v
atau:      python tests/test_smoke.py

Menguji: config load, product CRUD + seed 5 produk, copywriter tanpa
klaim palsu, ai_reply pola harga/warna/stok/cara-beli + aturan STALE,
scheduler parsing, worker token auth, shopee/affiliate client tanpa
kredensial, dan pembuatan SRT.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("DASHBOARD_PASSWORD", "test-123")

from config import Config  # noqa: E402
from modules import db as dbmod  # noqa: E402


def _db_temp():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.remove(path)
    return path


class TestConfig(unittest.TestCase):
    def test_default_tidak_ada_kredensial(self):
        cfg = Config()
        self.assertFalse(cfg.rtmp_tersedia)
        self.assertFalse(cfg.shopee_api_tersedia)
        self.assertFalse(cfg.affiliate_api_tersedia)

    def test_validasi_live_tanpa_key(self):
        cfg = Config()
        error = cfg.validasi_live()
        self.assertTrue(len(error) >= 1)
        self.assertIn("SHOPEE", error[0])


class TestProduk(unittest.TestCase):
    def setUp(self):
        self.db = _db_temp()
        self._db_asli = dbmod.koneksi
        dbmod.koneksi = lambda db_path=None: self._db_asli(self.db)

    def tearDown(self):
        dbmod.koneksi = self._db_asli
        if os.path.exists(self.db):
            os.remove(self.db)

    def test_crud_dan_seed(self):
        from modules.product_manager import (
            ambil_produk, daftar_produk, hapus_produk, tambah_produk, ubah_produk,
        )
        pid = tambah_produk({
            "nama": "Tumbler Tes", "harga": 7500, "komisi_persen": 11.5,
            "link_affiliate": "https://s.shopee.co.id/contoh",
            "manfaat": "Praktis dibawa.",
        })
        self.assertGreater(pid, 0)
        produk = ambil_produk(pid)
        self.assertEqual(produk["nama"], "Tumbler Tes")
        # Baru ditambah -> harga segar (harga_updated_at = sekarang).
        self.assertFalse(produk["stale"])
        ubah_produk(pid, {"harga": 8000})
        self.assertEqual(ambil_produk(pid)["harga"], 8000)
        self.assertEqual(len(daftar_produk()), 1)
        hapus_produk(pid)
        self.assertIsNone(ambil_produk(pid))

    def test_produk_stale_lama(self):
        from modules.product_manager import ambil_produk, tambah_produk
        pid = tambah_produk({
            "nama": "Produk Lama", "harga": 10000,
            "harga_updated_at": "2026-11-29 17:00:00",
        })
        produk = ambil_produk(pid)
        self.assertTrue(produk["stale"])

    def test_seed_lima_produk(self):
        import scripts.seed_products as seed

        # Seed memakai db default config; arahkan ke db temp via monkeypatch.
        db_asli = dbmod.koneksi
        dbmod.koneksi = lambda db_path=None: db_asli(self.db)
        try:
            seed.main()
            from modules.product_manager import daftar_produk

            produk = daftar_produk()
            self.assertEqual(len(produk), 5)
            nama = [p["nama"] for p in produk]
            self.assertIn("Tumbler Macaroon Kaca 500ml", nama)
            self.assertIn("Celana Kulot Salur Pita", nama)
            tumbler = [p for p in produk if "Tumbler" in p["nama"]][0]
            self.assertEqual(tumbler["komisi_persen"], 11.5)
            self.assertTrue(tumbler["link_affiliate"].startswith("https://s.shopee.co.id/"))
            # Produk 2-5 link kosong (tidak dikarang).
            lain = [p for p in produk if "Tumbler" not in p["nama"]]
            self.assertTrue(all(not p["link_affiliate"] for p in lain))
            # Semua harga seed STALE (observasi 29 Nov 2026).
            self.assertTrue(all(p["stale"] for p in produk))
            # Seed kedua: idempotent, tetap 5.
            seed.main()
            self.assertEqual(len(daftar_produk()), 5)
        finally:
            dbmod.koneksi = db_asli


class TestCopywriter(unittest.TestCase):
    def test_tidak_sebut_harga_bila_stale(self):
        from modules.sales_copywriter import buat_naskah

        produk_stale = {
            "nama": "Tumbler Tes", "harga": 7500,
            "manfaat": "Praktis.", "harga_updated_at": "2026-11-29 17:00:00",
        }
        # produk_stale() butuh dict dengan harga_updated_at lama -> STALE.
        naskah = buat_naskah(produk_stale, "ramah")
        self.assertNotIn("7.500", naskah)
        self.assertNotIn("Rp7.500", naskah)
        self.assertIn("keranjang", naskah)

    def test_tidak_sebut_voucher_bila_tidak_ada(self):
        from modules.sales_copywriter import buat_naskah

        produk = {"nama": "Produk X", "harga": 10000,
                  "harga_updated_at": "2099-01-01 00:00:00"}
        # harga segar (tanggal masa depan) tapi tanpa voucher.
        naskah = buat_naskah(produk, "checkout")
        self.assertNotIn("voucher", naskah.lower().replace("voucher yang tersedia", ""))
        self.assertIn("Rp10.000", naskah)

    def test_tiga_pola_berbeda(self):
        from modules.sales_copywriter import buat_naskah_variasi

        produk = {"nama": "Produk X", "harga": 10000,
                  "harga_updated_at": "2099-01-01 00:00:00"}
        variasi = buat_naskah_variasi(produk)
        self.assertEqual(set(variasi.keys()), {"ramah", "manfaat", "checkout"})
        self.assertEqual(len(set(variasi.values())), 3)


class TestAIReply(unittest.TestCase):
    def setUp(self):
        self.db = _db_temp()
        self._db_asli = dbmod.koneksi
        dbmod.koneksi = lambda db_path=None: self._db_asli(self.db)

    def tearDown(self):
        dbmod.koneksi = self._db_asli
        if os.path.exists(self.db):
            os.remove(self.db)

    def test_pola_harga_tanpa_produk(self):
        from modules.ai_reply import jawab_komentar

        jawaban, inten = jawab_komentar("budi", "Berapa harganya?")
        self.assertEqual(inten, "harga")
        self.assertIn("keranjang", jawaban)
        self.assertNotIn("Rp", jawaban)

    def test_pola_warna_ukuran_stok_cara_beli(self):
        from modules.ai_reply import jawab_komentar

        for teks, inten_harap in [
            ("Apakah tersedia warna hitam?", "varian"),
            ("Ukuran berapa?", "ukuran"),
            ("Stok masih ada?", "stok"),
            ("Bagaimana cara membeli?", "cara_beli"),
            ("Apakah barang original?", "kualitas"),
            ("Halo kak!", "sapa"),
        ]:
            _, inten = jawab_komentar("ani", teks)
            self.assertEqual(inten, inten_harap, f"teks: {teks}")

    def test_harga_spesifik_hanya_bila_segar(self):
        from modules.ai_reply import jawab_komentar
        from modules.product_manager import tambah_produk

        pid = tambah_produk({
            "nama": "Tumbler Segar", "harga": 7500,
            "harga_updated_at": "2099-01-01 00:00:00",
        })
        jawaban, inten = jawab_komentar("budi", "Berapa harganya?")
        # Produk unggulan tidak ada; produk pertama = yang segar -> harga disebut.
        self.assertEqual(inten, "harga")
        self.assertIn("Rp7.500", jawaban)

    def test_filter_spam_url(self):
        from modules.ai_reply import _layak_dijawab

        layak, _ = _layak_dijawab("cek https://contoh.com gratis")
        self.assertFalse(layak)
        layak, _ = _layak_dijawab("Lanjut kak!")
        self.assertTrue(layak)


class TestScheduler(unittest.TestCase):
    def test_parse_jadwal(self):
        from modules.scheduler import parse_jadwal

        self.assertEqual(parse_jadwal("12:00,19:00,21:00"),
                         [(12, 0), (19, 0), (21, 0)])
        self.assertEqual(parse_jadwal("25:99,abc,08:30"), [(8, 30)])
        self.assertEqual(parse_jadwal(""), [])


class TestWorkerAuth(unittest.TestCase):
    def test_token_salah_ditolak(self):
        os.environ["VPS_WORKER_TOKEN"] = "token-rahasia-test"
        import importlib

        import config as cfgmod
        importlib.reload(cfgmod)
        from modules import worker_api

        worker_api.config = cfgmod.Config()
        client = worker_api.app.test_client()
        resp = client.get("/worker/status",
                          headers={"X-Worker-Token": "salah"})
        self.assertEqual(resp.status_code, 401)
        resp = client.get("/worker/status",
                          headers={"X-Worker-Token": "token-rahasia-test"})
        self.assertEqual(resp.status_code, 200)


class TestClientTanpaKredensial(unittest.TestCase):
    def test_shopee_client_error_jelas(self):
        from modules.shopee_client import ShopeeAPIError, ShopeeClient

        klien = ShopeeClient(Config())
        with self.assertRaises(ShopeeAPIError) as ctx:
            klien.create_session("Tes")
        self.assertIn("SHOPEE_PARTNER_ID", str(ctx.exception))

    def test_affiliate_client_error_jelas(self):
        from modules.affiliate_client import AffiliateAPIError, AffiliateClient

        klien = AffiliateClient(Config())
        with self.assertRaises(AffiliateAPIError) as ctx:
            klien.generate_short_link("https://shopee.co.id/x")
        self.assertIn("AFFILIATE_APP_ID", str(ctx.exception))


class TestVideoHelper(unittest.TestCase):
    def test_buat_srt(self):
        from modules.video_renderer import buat_srt

        with tempfile.NamedTemporaryFile(suffix=".srt", delete=False) as f:
            path = f.name
        try:
            buat_srt("Halo semua. Selamat datang di live kami.", path, 10.0)
            with open(path, encoding="utf-8") as fh:
                isi = fh.read()
            self.assertIn("00:00:00,000 -->", isi)
            self.assertIn("Halo semua.", isi)
        finally:
            os.remove(path)

    def test_pecah_kalimat(self):
        from modules.voice_generator import pecah_kalimat

        chunk = pecah_kalimat("Halo. Selamat datang. Ini live kami.")
        self.assertEqual(len(chunk), 1)
        self.assertIn("Halo.", chunk[0])


class TestAnalyticsTanpaData(unittest.TestCase):
    def test_ringkasan_tanpa_sesi(self):
        db = _db_temp()
        _asli = dbmod.koneksi
        dbmod.koneksi = lambda db_path=None: _asli(db)
        try:
            from modules import analytics

            hasil = analytics.ringkasan_sesi()
            self.assertFalse(hasil["ada_data"])
        finally:
            dbmod.koneksi = _asli
            if os.path.exists(db):
                os.remove(db)


if __name__ == "__main__":
    unittest.main(verbosity=2)
