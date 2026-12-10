"""Programm-Symbol (Fenster, Taskleiste, exe) - wird mit Pillow gezeichnet, keine Bilddatei noetig."""
from __future__ import annotations

from PIL import Image, ImageDraw


def make_icon(size: int = 256) -> Image.Image:
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # runder Hintergrund mit Nachthimmel-Verlauf
    bg = Image.new("RGBA", (s, s))
    bd = ImageDraw.Draw(bg)
    for y in range(s):
        f = y / (s - 1)
        bd.line([(0, y), (s, y)], fill=(int(6 + 8 * f), int(14 + 44 * f), int(28 + 54 * f), 255))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=255)
    img.paste(bg, (0, 0), mask)
    d = ImageDraw.Draw(img)
    # Sterne
    for fx, fy, r in ((0.2, 0.2, 0.012), (0.78, 0.16, 0.016), (0.62, 0.3, 0.01), (0.3, 0.34, 0.01)):
        d.ellipse([s * (fx - r), s * (fy - r), s * (fx + r), s * (fy + r)], fill=(244, 241, 232, 255))
    # Mond
    d.ellipse([s * 0.64, s * 0.1, s * 0.84, s * 0.3], fill=(233, 241, 247, 255))
    d.ellipse([s * 0.70, s * 0.07, s * 0.90, s * 0.27], fill=(9, 38, 66, 255))
    # Insel: Fels (Dreieck nach unten) + Gras
    d.polygon([(s * 0.18, s * 0.58), (s * 0.82, s * 0.58), (s * 0.62, s * 0.80), (s * 0.5, s * 0.9),
               (s * 0.38, s * 0.8)], fill=(58, 74, 99, 255))
    d.polygon([(s * 0.16, s * 0.58), (s * 0.3, s * 0.52), (s * 0.5, s * 0.5), (s * 0.7, s * 0.52),
               (s * 0.84, s * 0.58), (s * 0.5, s * 0.63)], fill=(31, 143, 107, 255))
    # Baum
    d.rectangle([s * 0.47, s * 0.4, s * 0.5, s * 0.52], fill=(91, 58, 41, 255))
    d.polygon([(s * 0.485, s * 0.2), (s * 0.4, s * 0.44), (s * 0.57, s * 0.44)], fill=(15, 107, 79, 255))
    # goldener Funke
    d.polygon([(s * 0.485, s * 0.12), (s * 0.505, s * 0.18), (s * 0.565, s * 0.2), (s * 0.505, s * 0.22),
               (s * 0.485, s * 0.28), (s * 0.465, s * 0.22), (s * 0.405, s * 0.2), (s * 0.465, s * 0.18)],
              fill=(242, 184, 75, 255))
    return img


if __name__ == "__main__":  # python appicon.py  -> erzeugt icon.ico fuer die exe
    make_icon(256).save("icon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
