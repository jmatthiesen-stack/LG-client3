"""Erzeugt die Nametag-Icons: gelbes L (Standard) und L mit gelb-blauem Verlauf (Legenden Insel Plus).
Ergebnis: mod26/.../textures/font/badge.png (2 Zeichen nebeneinander, je 32x32) + dist_banners/badge-*.png."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"]
S = 32
YELLOW, MID, BLUE = (255, 214, 64), (225, 236, 255), (30, 140, 255)


def font(size):
    for f in FONTS:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def glyph_mask():
    m = Image.new("L", (S * 4, S * 4), 0)
    d = ImageDraw.Draw(m)
    f = font(S * 4 - 18)
    box = d.textbbox((0, 0), "L", font=f)
    w, h = box[2] - box[0], box[3] - box[1]
    d.text(((S * 4 - w) / 2 - box[0], (S * 4 - h) / 2 - box[1]), "L", font=f, fill=255, stroke_width=7)
    return m.resize((S, S), Image.LANCZOS)


def badge(plus):
    mask = glyph_mask()
    grad = Image.new("RGBA", (S, S))
    px = grad.load()
    for y in range(S):
        for x in range(S):
            t = (x + y) / (2 * (S - 1)) if plus else y / (S - 1) * 0.25
            if plus:   # oben links gelb, unten rechts blau, dazwischen ein heller Uebergang
                u = min(1.0, max(0.0, (t - 0.28) / 0.44))
                u = u * u * (3 - 2 * u)
                c = tuple(round(YELLOW[i] + (BLUE[i] - YELLOW[i]) * u + (255 - 40 - (YELLOW[i] + BLUE[i]) / 2) * 0.0) for i in range(3))
            else:
                c = tuple(round(YELLOW[i] * (1 - 0.18 * t * 4)) for i in range(3))
            px[x, y] = (*c, 255)
    outline = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(0.6))
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dark = Image.new("RGBA", (S, S), (8, 14, 30, 255))
    out.paste(dark, (0, 0), outline)
    out.paste(grad, (0, 0), mask)
    return out


if __name__ == "__main__":
    std, plus = badge(False), badge(True)
    sheet = Image.new("RGBA", (S * 2, S), (0, 0, 0, 0))
    sheet.paste(std, (0, 0))
    sheet.paste(plus, (S, 0))
    tex = ROOT / "mod26/src/main/resources/assets/legendeninsel/textures/font"
    tex.mkdir(parents=True, exist_ok=True)
    sheet.save(tex / "badge.png")
    d = ROOT / "dist_banners"
    std.resize((128, 128), Image.LANCZOS).save(d / "badge-standard.png")
    plus.resize((128, 128), Image.LANCZOS).save(d / "badge-plus.png")
    # Vorschau auf dunklem Grund
    prev = Image.new("RGBA", (300, 120), (20, 40, 70, 255))
    prev.alpha_composite(std.resize((96, 96), Image.LANCZOS), (20, 12))
    prev.alpha_composite(plus.resize((96, 96), Image.LANCZOS), (170, 12))
    prev.save("/tmp/badge_preview.png")
    print("ok")
