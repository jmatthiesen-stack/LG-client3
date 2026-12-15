"""Logik des Cape-Editors: 10x16-Pixelflaeche, Werkzeuge und Animations-Effekte (ohne Oberflaeche)."""
from __future__ import annotations

import colorsys
import math
import random

W, H = 10, 16
EFFECTS = {
    "none": "Keine Animation",
    "manual": "Eigene Bilder (selbst zeichnen)",
    "scroll_down": "Nach unten scrollen",
    "scroll_side": "Zur Seite scrollen",
    "wave": "Wellen",
    "pulse": "Pulsieren",
    "sparkle": "Glitzern",
    "hue": "Farbwechsel",
}
TRANSPARENT_PREVIEW = (70, 74, 90)


def new_grid():
    return [[(0, 0, 0, 0) for _ in range(W)] for _ in range(H)]


def copy_grid(g):
    return [list(r) for r in g]


def _blend(dst, src, k):
    """src ueber dst mit Staerke k (0..1); Alpha wird mitgemischt."""
    sa = src[3] / 255 * k
    da = dst[3] / 255
    oa = sa + da * (1 - sa)
    if oa <= 0:
        return (0, 0, 0, 0)
    ch = [int((src[i] * sa + dst[i] * da * (1 - sa)) / oa) for i in range(3)]
    return (ch[0], ch[1], ch[2], int(oa * 255))


def _cells(cx, cy, size):
    """Quadratischer Pinsel der Groesse size um (cx, cy) mit Abstand zur Mitte (0..1)."""
    r = (size - 1) / 2
    for dy in range(size):
        for dx in range(size):
            x, y = cx + dx - int(r), cy + dy - int(r)
            if 0 <= x < W and 0 <= y < H:
                d = math.hypot(dx - r, dy - r) / (r + 1) if size > 1 else 0.0
                yield x, y, d


def paint(g, cx, cy, size, color, strength=1.0):
    for x, y, _d in _cells(cx, cy, size):
        g[y][x] = _blend(g[y][x], (color[0], color[1], color[2], 255), max(0.0, min(1.0, strength)))


def erase(g, cx, cy, size, soft=False, strength=1.0):
    """Hart: Pixel komplett weg. Weich: Deckkraft sinkt um 'strength' (zur Pinselmitte staerker)."""
    for x, y, d in _cells(cx, cy, size):
        r, gg, b, a = g[y][x]
        if not soft:
            g[y][x] = (0, 0, 0, 0)
        else:
            k = max(0.0, min(1.0, strength)) * (1.0 - 0.5 * d)
            na = int(a * (1 - k))
            g[y][x] = (r, gg, b, na) if na > 6 else (0, 0, 0, 0)


def fill(g, x, y, color):
    if not (0 <= x < W and 0 <= y < H):
        return
    target = g[y][x]
    new = (color[0], color[1], color[2], 255)
    if target == new:
        return
    stack = [(x, y)]
    while stack:
        px, py = stack.pop()
        if not (0 <= px < W and 0 <= py < H) or g[py][px] != target:
            continue
        g[py][px] = new
        stack += [(px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)]


def pick(g, x, y):
    if 0 <= x < W and 0 <= y < H and g[y][x][3] > 0:
        return g[y][x][:3]
    return None


# ------------------------------------------------------------------ Animationen
def _shift(g, dx, dy):
    return [[g[(y - dy) % H][(x - dx) % W] for x in range(W)] for y in range(H)]


def _bright(c, k):
    return (min(255, int(c[0] * k)), min(255, int(c[1] * k)), min(255, int(c[2] * k)), c[3])


def effect_frames(g, effect: str, n: int):
    """Aus dem Bild n Einzelbilder fuer die gewaehlte Animation erzeugen (n=1 ohne Animation)."""
    if effect in ("none", "manual") or n <= 1:
        return [copy_grid(g)]
    out = []
    for f in range(n):
        t = f / n
        if effect == "scroll_down":
            out.append(_shift(g, 0, (f * H) // n))
        elif effect == "scroll_side":
            out.append(_shift(g, (f * W) // n, 0))
        elif effect == "wave":
            fr = [[(0, 0, 0, 0)] * W for _ in range(H)]
            for x in range(W):
                off = int(round(math.sin(t * 2 * math.pi + x * 0.8) * 1.6))
                for y in range(H):
                    fr[y][x] = g[(y - off) % H][x]
            out.append(fr)
        elif effect == "pulse":
            k = 0.65 + 0.5 * (0.5 + 0.5 * math.sin(t * 2 * math.pi))
            out.append([[_bright(c, k) for c in row] for row in g])
        elif effect == "sparkle":
            rnd = random.Random(1000 + f)
            fr = copy_grid(g)
            for _ in range(7):
                x, y = rnd.randrange(W), rnd.randrange(H)
                if fr[y][x][3] > 0:
                    fr[y][x] = (255, 255, 255, 255)
            out.append(fr)
        elif effect == "hue":
            fr = []
            for row in g:
                nr = []
                for r, gg, b, a in row:
                    h, s, v = colorsys.rgb_to_hsv(r / 255, gg / 255, b / 255)
                    r2, g2, b2 = colorsys.hsv_to_rgb((h + t) % 1.0, s, v)
                    nr.append((int(r2 * 255), int(g2 * 255), int(b2 * 255), a))
                fr.append(nr)
            out.append(fr)
        else:
            out.append(copy_grid(g))
    return out


# ------------------------------------------------------------------ Ausgabe
def to_hex_frame(g) -> str:
    """960 Zeichen (10x16 mal RRGGBB) fuer die Vorschau; Durchsichtiges wird grau."""
    parts = []
    for row in g:
        for r, gg, b, a in row:
            c = (r, gg, b) if a > 40 else TRANSPARENT_PREVIEW
            parts.append("%02x%02x%02x" % c)
    return "".join(parts)


def to_texture(g):
    """64x64-PNG fuer das Spiel: Aussen- und Innenseite plus Kanten aus den Randpixeln."""
    from PIL import Image
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    face = Image.new("RGBA", (W, H))
    face.putdata([c for row in g for c in row])
    im.paste(face, (1, 1))     # Aussenseite
    im.paste(face, (12, 1))    # Innenseite
    top = face.crop((0, 0, W, 1))
    bot = face.crop((0, H - 1, W, H))
    left = face.crop((0, 0, 1, H))
    right = face.crop((W - 1, 0, W, H))
    im.paste(top.resize((W, 1)), (1, 0))
    im.paste(bot.resize((W, 1)), (11, 0))
    im.paste(left, (0, 1))
    im.paste(right, (11, 1))
    return im


def from_texture(im):
    """Umkehrung: 10x16-Bild aus der Aussenseite einer Cape-PNG (64x64 oder 64x32)."""
    face = im.convert("RGBA").crop((1, 1, 11, 17))
    px = list(face.getdata())
    return [[tuple(px[y * W + x]) for x in range(W)] for y in range(H)]


def grid_to_str(g) -> str:
    return "".join("%02x%02x%02x%02x" % c for row in g for c in row)


def grid_from_str(s: str):
    if len(s) != W * H * 8:
        return new_grid()
    cells = [tuple(int(s[i + k:i + k + 2], 16) for k in (0, 2, 4, 6)) for i in range(0, len(s), 8)]
    return [cells[y * W:(y + 1) * W] for y in range(H)]
