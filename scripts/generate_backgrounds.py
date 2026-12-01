"""Hasilkan background studio virtual prosedural (PIL, tanpa aset berhak cipta).

Membuat:
- studio_vertikal.png   (720x1280)  — Shopee Live portrait
- studio_horizontal.png (1280x720)
- studio_gelap_*.png    — varian gelap untuk suasana malam

Gambar: gradient oranye Shopee + rak produk (kotak-kotak) + lampu studio
(lingkaran terang) + lantai. Bukan foto asli — sepenuhnya prosedural.

Jalankan:  python scripts/generate_backgrounds.py
Hasil: assets/backgrounds/*.png (dibuat ulang per perangkat, gitignored).
"""
import os
import random

from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "assets", "backgrounds")


def _gradient(lebar, tinggi, atas, bawah):
    img = Image.new("RGB", (lebar, tinggi))
    px = img.load()
    for y in range(tinggi):
        t = y / max(1, tinggi - 1)
        r = int(atas[0] + (bawah[0] - atas[0]) * t)
        g = int(atas[1] + (bawah[1] - atas[1]) * t)
        b = int(atas[2] + (bawah[2] - atas[2]) * t)
        for x in range(lebar):
            px[x, y] = (r, g, b)
    return img


def buat_studio(lebar, tinggi, gelap=False):
    """Background studio live shopping prosedural."""
    atas = (60, 20, 10) if gelap else (238, 77, 45)   # oranye Shopee / gelap
    bawah = (20, 10, 15) if gelap else (255, 180, 120)
    img = _gradient(lebar, tinggi, atas, bawah)
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(13)

    # Lampu studio (lingkaran terang di atas).
    for cx in (lebar * 0.2, lebar * 0.8):
        r = int(lebar * 0.16)
        d.ellipse([cx - r, 30, cx + r, 30 + 2 * r], fill=(255, 240, 200, 90))
        d.ellipse([cx - r // 2, 30 + r // 2, cx + r // 2, 30 + 3 * r // 2],
                  fill=(255, 250, 220, 160))

    # Rak produk: 3 baris kotak warna-warni.
    y_rak = int(tinggi * 0.45)
    for baris in range(3):
        y = y_rak + baris * int(tinggi * 0.13)
        d.rectangle([0, y, lebar, y + 8], fill=(40, 20, 10, 220))
        x = 20
        while x < lebar - 60:
            w = rnd.randint(50, 110)
            h = rnd.randint(60, 100)
            warna = rnd.choice([
                (255, 120, 120), (120, 200, 255), (150, 255, 150),
                (255, 220, 120), (200, 150, 255), (255, 255, 255),
            ])
            d.rectangle([x, y - h, x + w, y], fill=warna + (230,))
            d.rectangle([x, y - h, x + w, y], outline=(0, 0, 0, 120))
            x += w + 14

    # Lantai.
    d.rectangle([0, int(tinggi * 0.88), lebar, tinggi], fill=(15, 10, 10, 255))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    for nama, (lebar, tinggi) in {
        "studio_vertikal": (720, 1280),
        "studio_horizontal": (1280, 720),
    }.items():
        for varian, gelap in (("", False), ("_gelap", True)):
            img = buat_studio(lebar, tinggi, gelap=gelap)
            path = os.path.join(OUT, f"{nama}{varian}.png")
            img.save(path)
            print(f"Dibuat: {path} ({lebar}x{tinggi})")
    print("Selesai.")


if __name__ == "__main__":
    main()
