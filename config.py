"""Konfigurasi ai-shopee-live.

Membaca file .env (parser manual, tanpa dependensi tambahan) dan
menyediakan semua pengaturan dalam satu objek Config.

Semua kredensial HANYA dibaca dari .env — jangan pernah menulis
API key / token / password langsung di file kode.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _muat_dotenv(path=None):
    """Muat variabel dari file .env ke os.environ (tanpa menimpa yang sudah ada)."""
    path = path or os.path.join(BASE_DIR, ".env")
    if not os.path.exists(path):
        return False
    with open(path, "r", encoding="utf-8") as f:
        for baris in f:
            baris = baris.strip()
            if not baris or baris.startswith("#") or "=" not in baris:
                continue
            kunci, nilai = baris.split("=", 1)
            kunci = kunci.strip()
            nilai = nilai.strip().strip('"').strip("'")
            if kunci and kunci not in os.environ:
                os.environ[kunci] = nilai
    return True


class Config:
    """Semua pengaturan sistem. Nilai default aman (fitur API nonaktif)."""

    def __init__(self, env_path=None):
        _muat_dotenv(env_path)
        env = os.environ.get

        # --- Streaming Shopee (RTMP, per sesi — isi baru sebelum tiap live) ---
        self.shopee_rtmp_url = env("SHOPEE_RTMP_URL", "")
        self.shopee_stream_key = env("SHOPEE_STREAM_KEY", "")

        # --- Shopee Open Platform (Livestream API, untuk toko seller) ---
        self.shopee_partner_id = env("SHOPEE_PARTNER_ID", "")
        self.shopee_partner_key = env("SHOPEE_PARTNER_KEY", "")
        self.shopee_shop_id = env("SHOPEE_SHOP_ID", "")
        self.shopee_access_token = env("SHOPEE_ACCESS_TOKEN", "")
        self.shopee_api_host = env(
            "SHOPEE_API_HOST", "https://partner.shopeemobile.com"
        )

        # --- Shopee Affiliate Open API (GraphQL) ---
        self.affiliate_app_id = env("AFFILIATE_APP_ID", "")
        self.affiliate_secret = env("AFFILIATE_SECRET", "")
        self.affiliate_endpoint = env(
            "AFFILIATE_API_ENDPOINT", "https://open-api.affiliate.shopee.com/graphql"
        )

        # --- AI opsional ---
        self.gemini_api_key = env("GEMINI_API_KEY", "")

        # --- Dashboard ---
        self.dashboard_password = env("DASHBOARD_PASSWORD", "shopee-live-123")
        self.dashboard_port = int(env("DASHBOARD_PORT", "8000"))
        self.dashboard_host = env("DASHBOARD_HOST", "0.0.0.0")

        # --- Worker VPS (opsional) ---
        self.vps_worker_url = env("VPS_WORKER_URL", "")
        self.vps_worker_token = env("VPS_WORKER_TOKEN", "")
        self.worker_port = int(env("WORKER_PORT", "8001"))

        # --- Toko / live ---
        self.nama_toko = env("NAMA_TOKO", "Toko Nandita")
        self.jadwal_default = env("JADWAL_DEFAULT", "12:00,19:00,21:00")
        self.durasi_default_menit = int(env("DURASI_DEFAULT_MENIT", "60"))
        self.suara_tts = env("SUARA_TTS", "id-ID-GadisNeural")
        self.visual_default = env("VISUAL_DEFAULT", "studio")

        # --- Batas balasan komentar ---
        self.balas_interval_detik = int(env("BALAS_INTERVAL_DETIK", "10"))
        self.balas_maks_beruntun = int(env("BALAS_MAKS_BERUNTUN", "3"))

        # --- Path data ---
        self.db_path = env("DB_PATH", os.path.join(BASE_DIR, "database", "shopee_live.db"))
        self.log_dir = env("LOG_DIR", os.path.join(BASE_DIR, "logs"))
        self.audio_tmp_dir = os.path.join(BASE_DIR, "assets", "audio_tmp")
        self.produk_dir = os.path.join(BASE_DIR, "assets", "products")

        # --- Batas file upload ---
        self.upload_maks_mb = int(env("UPLOAD_MAKS_MB", "20"))

    # -- pemeriksaan ketersediaan fitur --
    @property
    def rtmp_tersedia(self):
        """True bila RTMP URL + stream key sudah diisi."""
        return bool(self.shopee_rtmp_url and self.shopee_stream_key)

    @property
    def shopee_api_tersedia(self):
        """True bila kredensial Open Platform lengkap."""
        return bool(
            self.shopee_partner_id
            and self.shopee_partner_key
            and self.shopee_shop_id
            and self.shopee_access_token
        )

    @property
    def affiliate_api_tersedia(self):
        """True bila AppId + Secret affiliate sudah diisi."""
        return bool(self.affiliate_app_id and self.affiliate_secret)

    @property
    def gemini_tersedia(self):
        return bool(self.gemini_api_key)

    def validasi_live(self):
        """Periksa syarat sebelum live. Kembalikan list pesan error (kosong = OK)."""
        error = []
        if not self.rtmp_tersedia:
            error.append(
                "SHOPEE_RTMP_URL / SHOPEE_STREAM_KEY kosong — isi dulu di .env atau "
                "dashboard (ambil dari Seller Centre → Shopee Live → streaming software). "
                "Lihat docs/CONFIG-SHOPEE.md."
            )
        return error


# Objek global yang dipakai modul lain.
config = Config()
