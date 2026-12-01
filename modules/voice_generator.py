"""Text-to-Speech Bahasa Indonesia untuk presenter AI.

Urutan percobaan:
1. edge-tts (suara neural Microsoft Edge, gratis, tanpa API key).
   Catatan: memakai endpoint publik Microsoft yang tidak resmi —
   bisa berubah sewaktu-waktu. Bila gagal, lanjut ke fallback.
2. gTTS (Google Text-to-Speech, gratis, butuh internet).
3. espeak (offline, suara robot — cadangan terakhir).

Lima gaya suara dari spesifikasi diwujudkan sebagai pilihan voice + rate:
- perempuan_profesional : id-ID-GadisNeural, rate normal
- laki_laki_profesional  : id-ID-ArdiNeural, rate normal
- ramah_persuasif        : id-ID-GadisNeural, rate sedikit lambat
- energik                : id-ID-ArdiNeural, rate cepat
- santai                 : id-ID-GadisNeural, rate lambat

Hasil audio disimpan di assets/audio_tmp/ (gitignored).
"""
import os
import re
import subprocess

from config import config

GAYA_SUARA = {
    "perempuan_profesional": {"voice": "id-ID-GadisNeural", "rate": "+0%"},
    "laki_laki_profesional": {"voice": "id-ID-ArdiNeural", "rate": "+0%"},
    "ramah_persuasif": {"voice": "id-ID-GadisNeural", "rate": "-5%"},
    "energik": {"voice": "id-ID-ArdiNeural", "rate": "+15%"},
    "santai": {"voice": "id-ID-GadisNeural", "rate": "-10%"},
}


def pecah_kalimat(teks):
    """Pecah teks panjang menjadi chunk per kalimat (maks ~250 karakter)."""
    kalimat = re.split(r"(?<=[.!?])\s+", teks.strip())
    chunk = []
    sekarang = ""
    for kal in kalimat:
        kal = kal.strip()
        if not kal:
            continue
        if len(sekarang) + len(kal) + 1 <= 250:
            sekarang = (sekarang + " " + kal).strip()
        else:
            if sekarang:
                chunk.append(sekarang)
            sekarang = kal
    if sekarang:
        chunk.append(sekarang)
    return chunk or [teks]


def _sintesis_edge(teks, voice, rate, tujuan):
    """Sintesis via edge-tts CLI. Kembalikan True bila berhasil."""
    hasil = subprocess.run(
        [
            "edge-tts",
            "--voice", voice,
            f"--rate={rate}",
            "--text", teks,
            "--write-media", tujuan,
        ],
        capture_output=True, text=True, timeout=120,
    )
    return hasil.returncode == 0 and os.path.exists(tujuan) and os.path.getsize(tujuan) > 0


def _sintesis_gtts(teks, tujuan):
    """Sintesis via gTTS. Kembalikan True bila berhasil."""
    try:
        from gtts import gTTS

        gTTS(text=teks, lang="id").save(tujuan)
        return os.path.exists(tujuan) and os.path.getsize(tujuan) > 0
    except Exception:
        return False


def _sintesis_espeak(teks, tujuan):
    """Sintesis via espeak (offline). Kembalikan True bila berhasil."""
    wav = tujuan.rsplit(".", 1)[0] + ".wav"
    hasil = subprocess.run(
        ["espeak", "-v", "id", "-s", "150", "-w", wav, teks],
        capture_output=True, text=True, timeout=120,
    )
    if hasil.returncode == 0 and os.path.exists(wav):
        # Konversi ke mp3 bila ffmpeg tersedia; bila tidak, pakai wav.
        conv = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", wav, tujuan],
            capture_output=True, timeout=60,
        )
        if conv.returncode == 0 and os.path.exists(tujuan):
            return True
        os.rename(wav, tujuan)
        return True
    return False


def sintesis(teks, nama_file, gaya="perempuan_profesional"):
    """Ubah teks menjadi file audio. Kembalikan (path_file, metode).

    metode: 'edge-tts' | 'gtts' | 'espeak'. Bila semua gagal,
    kembalikan (None, 'gagal').
    """
    os.makedirs(config.audio_tmp_dir, exist_ok=True)
    gaya_info = GAYA_SUARA.get(gaya, GAYA_SUARA["perempuan_profesional"])
    if gaya != config.suara_tts and config.suara_tts in GAYA_SUARA:
        gaya_info = GAYA_SUARA[config.suara_tts]
    tujuan = os.path.join(config.audio_tmp_dir, nama_file)
    if not tujuan.endswith(".mp3"):
        tujuan += ".mp3"

    if _sintesis_edge(teks, gaya_info["voice"], gaya_info["rate"], tujuan):
        return tujuan, "edge-tts"
    if _sintesis_gtts(teks, tujuan):
        return tujuan, "gtts"
    if _sintesis_espeak(teks, tujuan):
        return tujuan, "espeak"
    return None, "gagal"


def sintesis_naskah(naskah, prefix, gaya="perempuan_profesional"):
    """Sintesis naskah panjang per chunk kalimat.

    Kembalikan (daftar_path_audio, metode_yang_dipakai).
    """
    daftar = []
    metode = None
    for i, chunk in enumerate(pecah_kalimat(naskah)):
        path, m = sintesis(chunk, f"{prefix}_bagian{i+1}", gaya=gaya)
        if path:
            daftar.append(path)
            metode = m
    return daftar, (metode or "gagal")


def durasi_audio(path):
    """Durasi file audio dalam detik (via ffprobe); -1 bila gagal."""
    try:
        hasil = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=30,
        )
        return float(hasil.stdout.strip())
    except Exception:
        return -1.0
