"""Erzeugt Pixel-Texturen der neuen 3D-Kosmetik (Capes, Stirnbaender, Huete, Fluegel, Begleiter ...).

Animierte Teile bekommen 8 Bilder (<id>_f0.png ... <id>_f7.png), die der Mod der Reihe nach zeigt.
Aufruf: python3 tools/make_cosmetics2.py"""
import colorsys
import math
import random
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "mod26/src/main/resources/assets/legendeninsel/textures/cosmetics"
OUT.mkdir(parents=True, exist_ok=True)
FRAMES = 8


def clamp(v):
    return max(0, min(255, int(v)))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def hsv(h, s=1.0, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (clamp(r * 255), clamp(g * 255), clamp(b * 255), 255)


# ---------------------------------------------------------------- Cape: Muster 10 x 16 (x, y, Bild 0..7)
def cape_galaxy(x, y, f):
    base = mix((18, 8, 48), (60, 20, 110), y / 15)
    rnd = random.Random(x * 31 + y * 17)
    if rnd.random() < 0.09:
        tw = 0.5 + 0.5 * math.sin(f / FRAMES * 2 * math.pi + rnd.random() * 6)
        return mix(base, (255, 255, 255), tw)
    return base


def cape_flame(x, y, f):
    t = (y + f * 2) % 16 / 15
    wob = math.sin((x + f) * 1.3) * 0.15
    v = max(0.0, min(1.0, 1 - t + wob))
    return mix((120, 10, 10), (255, 214, 80), v ** 1.4)


def cape_aurora(x, y, f):
    w = math.sin((y + f * 2) * 0.55 + x * 0.5) * 0.5 + 0.5
    return mix((10, 40, 60), (80, 255, 170), w) if (x + y) % 5 else mix((60, 40, 140), (180, 120, 255), w)


def cape_ocean(x, y, f):
    w = math.sin((x * 0.8) + (y * 0.5) - f / FRAMES * 2 * math.pi) * 0.5 + 0.5
    base = mix((10, 50, 120), (40, 150, 220), w)
    return mix(base, (230, 250, 255), 0.8) if w > 0.93 else base


def cape_matrix(x, y, f):
    col = (x * 7 + 3) % 5
    head = (f * 2 + col * 3) % 16
    d = (head - y) % 16
    if d == 0:
        return (200, 255, 210, 255)
    if d < 6:
        return mix((10, 40, 10), (30, 220, 70), 1 - d / 6)
    return (4, 14, 6, 255)


def cape_rainbow(x, y, f):
    return hsv((x + y) / 26 + f / FRAMES, 0.75, 1.0)


def cape_lava(x, y, f):
    n = math.sin(x * 0.9 + f / FRAMES * 6.28) + math.sin(y * 0.7 - f / FRAMES * 6.28) + math.sin((x + y) * 0.5)
    t = (n + 3) / 6
    return mix((60, 8, 6), (255, 120, 20), t)


def cape_sakura(x, y, f):
    base = mix((255, 200, 220), (240, 150, 190), y / 15)
    px = (x * 5 + 2) % 10
    py = (y + f * 2 + px) % 16
    return (255, 255, 255, 255) if py == 3 and px % 2 == 0 else base


def cape_ice(x, y, f):
    base = mix((150, 210, 255), (60, 120, 200), y / 15)
    if (x * 3 + y * 5 + f) % 11 == 0:
        return (255, 255, 255, 255)
    return base


def cape_royal(x, y, f):
    if x in (0, 9) or y in (0, 15):
        return (242, 184, 75, 255)
    if abs(x - 4.5) + abs(y - 7.5) < 3.5:
        return (242, 184, 75, 255)
    return mix((90, 10, 40), (140, 20, 60), y / 15)


CAPES = {  # id -> (Muster, animiert?)
    "cape_galaxy": (cape_galaxy, True), "cape_flame": (cape_flame, True), "cape_aurora": (cape_aurora, True),
    "cape_ocean": (cape_ocean, True), "cape_matrix": (cape_matrix, True), "cape_rainbow": (cape_rainbow, True),
    "cape_lava": (cape_lava, True), "cape_sakura": (cape_sakura, True), "cape_ice": (cape_ice, True),
    "cape_royal": (cape_royal, False),
}


def save_cape(name, fn, frame):
    pat = Image.new("RGBA", (10, 16))
    r = g = b = 0
    for y in range(16):
        for x in range(10):
            c = fn(x, y, frame)
            pat.putpixel((x, y), c)
            r, g, b = r + c[0], g + c[1], b + c[2]
    avg = (r // 160, g // 160, b // 160, 255)
    im = Image.new("RGBA", (64, 64), avg)
    im.paste(pat, (1, 1))     # Innenseite
    im.paste(pat, (12, 1))    # Aussenseite (Blick von hinten)
    return im


# ---------------------------------------------------------------- einfarbige / gemusterte Teile
def solid(base, accent=None, pattern=None, f=0, seed=1):
    rnd = random.Random(seed)
    im = Image.new("RGBA", (64, 64), base)
    for y in range(64):
        for x in range(64):
            k = 1.0 + rnd.uniform(-0.05, 0.05)
            c = tuple(clamp(base[i] * k) for i in range(3)) + (255,)
            if accent and pattern == "stripe" and y % 4 == 0:
                c = accent
            elif accent and pattern == "dots" and x % 6 == 0 and y % 6 == 0:
                c = accent
            elif accent and pattern == "check" and ((x // 4) + (y // 4)) % 2:
                c = mix(base, accent, 0.35)
            im.putpixel((x, y), c)
    return im


def animated_glow(c1, c2):
    def make(f):
        im = Image.new("RGBA", (64, 64))
        for y in range(64):
            for x in range(64):
                t = math.sin((x + y) * 0.2 - f / FRAMES * 2 * math.pi) * 0.5 + 0.5
                im.putpixel((x, y), mix(c1, c2, t))
        return im
    return make


def rainbow_band(f):
    im = Image.new("RGBA", (64, 64))
    for y in range(64):
        for x in range(64):
            im.putpixel((x, y), hsv((x + y) / 40 + f / FRAMES, 0.8, 1))
    return im


def flame_band(f):
    im = Image.new("RGBA", (64, 64))
    for y in range(64):
        for x in range(64):
            t = (math.sin(x * 0.5 + f / FRAMES * 6.28) + 1) / 2
            im.putpixel((x, y), mix((200, 30, 10), (255, 200, 60), t))
    return im


def wing_tex(base, accent, f=None):
    im = Image.new("RGBA", (64, 64), base)
    rnd = random.Random(7)
    for y in range(64):
        for x in range(64):
            k = 1 - (x / 64) * 0.2 + rnd.uniform(-0.04, 0.04)
            if y % 4 == 3:
                k *= 0.85
            c = tuple(clamp(base[i] * k) for i in range(3)) + (255,)
            if f is not None:
                t = math.sin((x - y) * 0.25 + f / FRAMES * 6.28) * 0.5 + 0.5
                c = mix(c, accent, t * 0.6)
            elif (x // 6 + y // 6) % 5 == 0:
                c = mix(c, accent, 0.6)
            im.putpixel((x, y), c)
    return im


def slime_tex():
    im = solid((90, 210, 90, 255), (60, 170, 60, 255), "dots", seed=11)
    for p in ((5, 5), (6, 5), (7, 5), (5, 6), (7, 6)):   # Vorderseite eines 4x4x4-Quaders liegt bei (4,4)-(8,8)
        pass
    for (x, y) in ((4, 5), (4, 6), (7, 5), (7, 6)):
        im.putpixel((x, y), (20, 40, 20, 255))
    for (x, y) in ((5, 7), (6, 7)):
        im.putpixel((x, y), (20, 40, 20, 255))
    return im


def ghost_tex():
    im = solid((240, 244, 255, 255), (220, 228, 250, 255), "dots", seed=12)
    for (x, y) in ((4, 5), (4, 6), (7, 5), (7, 6), (5, 7), (6, 7)):
        im.putpixel((x, y), (30, 30, 50, 255))
    return im


def chick_tex():
    im = solid((255, 224, 90, 255), (240, 190, 60, 255), "dots", seed=13)
    for (x, y) in ((4, 4), (7, 4)):
        im.putpixel((x, y), (20, 20, 20, 255))
    return im


def crystal(f):
    im = Image.new("RGBA", (64, 64))
    for y in range(64):
        for x in range(64):
            t = (math.sin((x * 0.4 + y * 0.3) - f / FRAMES * 6.28) + 1) / 2
            im.putpixel((x, y), mix((40, 160, 230), (200, 255, 255), t))
    return im


def write(name, im):
    im.save(OUT / f"{name}.png")


def write_frames(name, make):
    for f in range(FRAMES):
        write(f"{name}_f{f}", make(f))


def main():
    for name, (fn, anim) in CAPES.items():
        if anim:
            write_frames(name, lambda f, fn=fn, name=name: save_cape(name, fn, f))
        else:
            write(name, save_cape(name, fn, 0))
    # Stirnbaender
    write("band_red", solid((210, 40, 50, 255), (255, 120, 120, 255), "stripe", seed=21))
    write("band_blue", solid((40, 90, 210, 255), (130, 180, 255, 255), "stripe", seed=22))
    write("band_gold", solid((242, 184, 75, 255), (255, 235, 150, 255), "stripe", seed=23))
    write("band_ninja", solid((24, 24, 32, 255), (200, 40, 50, 255), "stripe", seed=24))
    write("band_pink", solid((255, 120, 180, 255), (255, 200, 225, 255), "dots", seed=25))
    write_frames("band_rainbow", rainbow_band)
    write_frames("band_flame", flame_band)
    # Huete & Kopfschmuck
    write("hat_top", solid((20, 20, 26, 255), (200, 40, 50, 255), "stripe", seed=31))
    write("hat_wizard", solid((70, 40, 150, 255), (255, 220, 90, 255), "dots", seed=32))
    write("hat_santa", solid((210, 30, 40, 255), (255, 255, 255, 255), "stripe", seed=33))
    write("hat_straw", solid((232, 200, 120, 255), (200, 60, 50, 255), "stripe", seed=34))
    write("hat_viking", solid((150, 150, 160, 255), (240, 230, 200, 255), "dots", seed=35))
    write("hat_cowboy", solid((140, 90, 50, 255), (90, 55, 30, 255), "stripe", seed=36))
    write("hat_pirate", solid((28, 28, 36, 255), (235, 235, 225, 255), "dots", seed=43))
    write("horns_devil", solid((200, 30, 40, 255), (255, 90, 90, 255), "stripe", seed=37))
    write("bunny_ears", solid((250, 245, 245, 255), (255, 170, 190, 255), "dots", seed=38))
    write("antlers", solid((150, 100, 60, 255), (110, 70, 40, 255), "stripe", seed=39))
    # Gesicht
    write("eyepatch", solid((18, 18, 22, 255), (60, 60, 70, 255), "stripe", seed=41))
    write("mustache", solid((70, 40, 25, 255), (100, 60, 35, 255), "stripe", seed=42))
    write("mask_ninja", solid((22, 22, 30, 255), (200, 40, 50, 255), "stripe", seed=43))
    write_frames("visor", animated_glow((10, 60, 90), (45, 226, 230)))
    # Ruecken
    write("backpack", solid((150, 90, 50, 255), (242, 184, 75, 255), "stripe", seed=51))
    write("jetpack", solid((140, 148, 160, 255), (255, 120, 40, 255), "stripe", seed=52))
    write_frames("wings_butterfly", lambda f: wing_tex((255, 150, 40, 255), (255, 240, 120, 255), f))
    write("wings_bat", wing_tex((40, 30, 55, 255), (110, 70, 140, 255)))
    write_frames("wings_fairy", lambda f: wing_tex((150, 230, 255, 255), (255, 255, 255, 255), f))
    write_frames("wings_aurora", lambda f: wing_tex((40, 200, 150, 255), (170, 110, 255, 255), f))
    # Begleiter
    write("pet_slime", slime_tex())
    write("pet_ghost", ghost_tex())
    write("pet_chick", chick_tex())
    write_frames("pet_crystal", crystal)
    print("fertig:", len(list(OUT.glob("*.png"))), "Dateien")


main()
