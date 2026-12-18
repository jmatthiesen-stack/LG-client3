"""Erzeugt einfarbige Texturen (leicht gemustert) fuer die Emote-Requisiten (Stuhl, schwebende Insel).
Aufruf: python3 tools/make_props.py"""
import random
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "mod26/src/main/resources/assets/legendeninsel/textures/props"
OUT.mkdir(parents=True, exist_ok=True)

COLORS = {
    "wood": (150, 104, 58),
    "dark": (70, 48, 30),
    "red": (190, 48, 52),
    "grass": (92, 168, 64),
    "stone": (126, 130, 140),
    "water": (64, 150, 235),
    "yellow": (250, 204, 40),
    "leaf": (44, 138, 62),
    "trunk": (122, 82, 46),
    "sand": (236, 212, 150),
    "pink": (250, 140, 182),
    "white": (250, 250, 255),
    "gold": (255, 214, 80),
    "foam": (226, 244, 250),
    "crystal": (92, 226, 255),
}

for name, base in COLORS.items():
    rnd = random.Random(sum(map(ord, name)))
    img = Image.new("RGBA", (64, 64))
    px = img.load()
    for y in range(64):
        for x in range(64):
            d = rnd.randint(-9, 9) if name != "yellow" else rnd.randint(-4, 4)
            px[x, y] = tuple(max(0, min(255, c + d)) for c in base) + (255,)
    img.save(OUT / f"prop_{name}.png")
print("ok", len(COLORS))
