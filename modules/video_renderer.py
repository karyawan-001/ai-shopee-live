"""Render video promosi produk dengan ffmpeg (tanpa OpenCV).

Kenapa tanpa OpenCV: library OpenCV terlalu berat untuk Termux
(ukuran besar, kompilasi lama, RAM tinggi). Semua efek visual di sini
dikerjakan dengan filter ffmpeg + gambar latar prosedural PIL:
- foto produk dengan zoompan (efek zoom halus)
- overlay harga / nama produk / diskon / ajakan "Cek Keranjang"
- background studio virtual (gradient + rak + lampu, dibuat PIL)
- subtitle SRT dibakar ke video
- logo toko sebagai teks overlay

Preset:
- vertikal 720x1280 (Shopee Live portrait) — default
- horizontal 1280x720
"""
import os
import subprocess

from config import config

PRESET = {
    "vertikal": (720, 1280),
    "horizontal": (1280, 720),
}


def _ffprobe_durasi(path):
    try:
        hasil = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=30,
        )
        return float(hasil.stdout.strip())
    except Exception:
        return 0.0


def _escape_drawtext(teks):
    """Escape karakter khusus untuk filter drawtext ffmpeg."""
    return (
        teks.replace("\\", "\\\\")
        .replace("'", "\\'")
        .replace(":", "\\:")
        .replace("%", "\\%")
    )


def buat_srt(naskah, path_srt, durasi_total):
    """Buat file subtitle SRT sederhana: naskah dibagi rata per kalimat."""
    import re

    kalimat = [k.strip() for k in re.split(r"(?<=[.!?])\s+", naskah.strip()) if k.strip()]
    if not kalimat:
        kalimat = [naskah]
    per_kalimat = max(2.0, durasi_total / len(kalimat))
    with open(path_srt, "w", encoding="utf-8") as f:
        for i, kal in enumerate(kalimat):
            mulai = i * per_kalimat
            selesai = min(durasi_total, (i + 1) * per_kalimat)
            f.write(f"{i+1}\n")
            f.write(f"{_fmt_srt(mulai)} --> {_fmt_srt(selesai)}\n")
            f.write(kal + "\n\n")
    return path_srt


def _fmt_srt(detik):
    jam = int(detik // 3600)
    menit = int((detik % 3600) // 60)
    dtk = int(detik % 60)
    ms = int((detik % 1) * 1000)
    return f"{jam:02d}:{menit:02d}:{dtk:02d},{ms:03d}"


def _filter_subtitle(path_srt):
    """Filter subtitles dengan path yang aman untuk ffmpeg."""
    aman = path_srt.replace("\\", "/").replace(":", "\\:")
    return f"subtitles='{aman}'"


def render_product_video(produk, audio_paths, durasi=None, preset="vertikal",
                         latar=None, backsound=None, nama_file=None):
    """Render satu video promosi produk.

    produk: dict produk. audio_paths: list file audio narasi (boleh kosong —
    bila kosong, video dibuat tanpa suara narasi, hanya backsound).
    durasi: detik (default: durasi produk atau 60).
    Kembalikan path file mp4, atau None bila gagal.
    """
    lebar, tinggi = PRESET.get(preset, PRESET["vertikal"])
    durasi = durasi or int(produk.get("durasi_detik", 60) or 60)
    os.makedirs(config.audio_tmp_dir, exist_ok=True)
    nama = nama_file or f"produk_{produk.get('id', 'x')}_{preset}.mp4"
    tujuan = os.path.join(config.audio_tmp_dir, nama)

    foto = produk.get("foto_path") or ""
    if foto and not os.path.isabs(foto):
        foto = os.path.join(os.path.dirname(config.produk_dir), foto)
    if not foto or not os.path.exists(foto):
        # Background studio prosedural (dibuat scripts/generate_backgrounds.py).
        latar_default = os.path.join(
            os.path.dirname(config.produk_dir), "backgrounds",
            f"studio_{preset}.png",
        )
        foto = latar_default if os.path.exists(latar_default) else None

    # --- filter video ---
    if foto:
        vf = (
            f"[0:v]scale={lebar}:{tinggi}:force_original_aspect_ratio=increase,"
            f"crop={lebar}:{tinggi},zoompan=z='min(zoom+0.0005,1.15)':"
            f"d={durasi * 25}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={lebar}x{tinggi}:fps=25,"
            "format=yuv420p[v]"
        )
        input_video = ["-loop", "1", "-i", foto]
    else:
        vf = (
            f"color=c=0x1a1a2e:s={lebar}x{tinggi}:d={durasi},format=yuv420p[v]"
        )
        input_video = []

    # Overlay teks: nama produk, harga, ajakan, logo toko.
    from modules.product_manager import format_rupiah, produk_stale

    teks_nama = _escape_drawtext(str(produk.get("nama", "Produk"))[:60])
    if produk_stale(produk):
        teks_harga = _escape_drawtext("Cek harga terbaru di keranjang")
    else:
        harga = produk.get("harga_diskon") or produk.get("harga")
        teks_harga = _escape_drawtext(
            f"Harga {format_rupiah(harga)}" if harga else "Cek harga di keranjang"
        )
    teks_cta = _escape_drawtext("Cek Keranjang - Shopee")
    teks_logo = _escape_drawtext(config.nama_toko)

    overlay = (
        f"[v]drawtext=text='{teks_nama}':fontsize=34:fontcolor=white:"
        f"x=(w-text_w)/2:y=h-220:box=1:boxcolor=black@0.6:boxborderw=12,"
        f"drawtext=text='{teks_harga}':fontsize=40:fontcolor=yellow:"
        f"x=(w-text_w)/2:y=h-170:box=1:boxcolor=black@0.6:boxborderw=12,"
        f"drawtext=text='{teks_cta}':fontsize=30:fontcolor=white:"
        f"x=(w-text_w)/2:y=h-110:box=1:boxcolor=0xEE4D2D@0.9:boxborderw=12,"
        f"drawtext=text='{teks_logo}':fontsize=26:fontcolor=white:"
        f"x=20:y=20:box=1:boxcolor=black@0.5:boxborderw=10[vout]"
    )
    # --- satu filter_complex untuk video + audio (ffmpeg hanya terima satu) ---
    filter_parts = [vf + ";" + overlay]
    idx_audio = None
    idx_backsound = None
    if audio_paths:
        idx_audio = 1
    if backsound and os.path.exists(backsound):
        idx_backsound = 2 if audio_paths else 1
    if idx_audio is not None and idx_backsound is not None:
        filter_parts.append(
            f"[{idx_audio}:a]apad,volume=1.0[a1];"
            f"[{idx_backsound}:a]volume=0.12[a2];"
            "[a1][a2]amix=inputs=2:duration=first,apad[aout]"
        )
        map_audio = ["-map", "[aout]"]
    elif idx_audio is not None:
        filter_parts.append(f"[{idx_audio}:a]apad[aout]")
        map_audio = ["-map", "[aout]"]
    elif idx_backsound is not None:
        filter_parts.append(f"[{idx_backsound}:a]volume=0.12,apad[aout]")
        map_audio = ["-map", "[aout]"]
    else:
        map_audio = []
    filter_complex = ";".join(filter_parts)

    # --- audio: gabung narasi + backsound (volume 0.12) ---
    cmd = ["ffmpeg", "-y", "-v", "error"] + input_video
    input_audio = []
    if audio_paths:
        daftar = "|".join(audio_paths)
        input_audio = ["-i", f"concat:{daftar}"] if len(audio_paths) > 1 else ["-i", audio_paths[0]]
    if backsound and os.path.exists(backsound):
        input_audio += ["-stream_loop", "-1", "-i", backsound]

    cmd += input_audio
    cmd += [
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-t", str(durasi),
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-r", "25",
    ]
    if map_audio:
        cmd += map_audio + ["-c:a", "aac", "-b:a", "128k"]
    else:
        cmd += ["-an"]
    cmd.append(tujuan)

    hasil = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if hasil.returncode != 0 or not os.path.exists(tujuan):
        # Simpan error ffmpeg untuk troubleshooting (jangan diam-diam gagal).
        try:
            os.makedirs(config.log_dir, exist_ok=True)
            with open(os.path.join(config.log_dir, "render_error.log"),
                      "a", encoding="utf-8") as f:
                f.write(f"--- {nama} ---\n{hasil.stderr}\n")
        except OSError:
            pass
        print(f"[video_renderer] ffmpeg gagal (kode {hasil.returncode}):")
        print((hasil.stderr or "").strip()[-800:])
        return None
    return tujuan


def render_live_loop(produk_list, audio_per_produk, preset="vertikal",
                     backsound=None, nama_file="live_loop.mp4"):
    """Gabung video tiap produk menjadi satu video live sesuai urutan + durasi.

    audio_per_produk: dict {produk_id: [audio_paths]}.
    Kembalikan path mp4 gabungan atau None.
    """
    potongan = []
    for produk in produk_list:
        audio = audio_per_produk.get(produk.get("id"), [])
        path = render_product_video(
            produk, audio, preset=preset, backsound=backsound,
            nama_file=f"loop_{produk.get('id', 'x')}_{preset}.mp4",
        )
        if path:
            potongan.append(path)
    if not potongan:
        return None
    tujuan = os.path.join(config.audio_tmp_dir, nama_file)
    daftar_txt = os.path.join(config.audio_tmp_dir, "concat_list.txt")
    with open(daftar_txt, "w", encoding="utf-8") as f:
        for p in potongan:
            f.write(f"file '{p}'\n")
    hasil = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", daftar_txt, "-c", "copy", tujuan],
        capture_output=True, text=True, timeout=600,
    )
    if hasil.returncode != 0 or not os.path.exists(tujuan):
        # Fallback: re-encode bila codec potongan tidak cocok untuk concat copy.
        hasil = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", daftar_txt, "-c:v", "libx264", "-c:a", "aac", tujuan],
            capture_output=True, text=True, timeout=900,
        )
        if hasil.returncode != 0:
            return None
    return tujuan
