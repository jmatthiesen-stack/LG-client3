"""Erzeugt die Pixel-Texturen der 3D-Kosmetik (64x64) nach mod/src/main/resources/.../textures/cosmetics."""
from pathlib import Path
from PIL import Image, ImageDraw
import random

OUT = Path(__file__).resolve().parent.parent / "mod/src/main/resources/assets/legendeninsel/textures/cosmetics"
OUT.mkdir(parents=True, exist_ok=True)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


def feathers(name, base, edge, seed):
    rnd = random.Random(seed)
    im = Image.new("RGBA", (64, 64), base)
    d = ImageDraw.Draw(im)
    for y in range(64):
        for x in range(64):
            f = 1.0 - (x / 64) * 0.18 + rnd.uniform(-0.05, 0.05)
            if (y % 4) == 3:
                f *= 0.82
            im.putpixel((x, y), shade(base, f))
    for x in range(0, 64, 8):
        d.line([(x, 0), (x, 63)], fill=shade(edge, 1.0))
    d.rectangle([0, 0, 63, 63], outline=edge)
    im.save(OUT / name)


def plain(name, base, accent, pattern="stripes", seed=1):
    rnd = random.Random(seed)
    im = Image.new("RGBA", (64, 64), base)
    d = ImageDraw.Draw(im)
    for y in range(64):
        for x in range(64):
            f = 1.0 + rnd.uniform(-0.06, 0.06)
            im.putpixel((x, y), shade(base, f))
    if pattern == "stripes":
        for y in range(0, 64, 6):
            d.line([(0, y), (63, y)], fill=accent)
    elif pattern == "gems":
        for x in range(2, 64, 8):
            for y in range(2, 64, 8):
                d.rectangle([x, y, x + 2, y + 2], fill=accent)
    elif pattern == "island":
        d.rectangle([0, 0, 63, 63], outline=accent)
        d.ellipse([18, 36, 46, 52], fill=accent)           # Insel
        d.polygon([(32, 20), (24, 36), (40, 36)], fill=shade(accent, 0.8))  # Berg
        d.ellipse([26, 8, 38, 20], fill=(242, 184, 75, 255))  # Sonne
    im.save(OUT / name)


feathers("wings_angel.png", (244, 241, 232, 255), (242, 184, 75, 255), 1)
feathers("wings_dragon.png", (110, 24, 60, 255), (255, 90, 95, 255), 2)
plain("crown.png", (242, 184, 75, 255), (255, 90, 95, 255), "gems", 3)
plain("ears.png", (30, 30, 40, 255), (255, 150, 180, 255), "stripes", 4)
plain("cape.png", (11, 26, 46, 255), (45, 226, 230, 255), "island", 5)
plain("glasses.png", (16, 16, 24, 255), (45, 226, 230, 255), "stripes", 6)
print("Texturen geschrieben nach", OUT)
