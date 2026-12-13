"""Startseiten-Szene: Strand der Totenkopf-Insel mit der Spielerfigur, die Emotes macht, Kosmetik anzieht
und Melone isst. Alles wird mit Pillow gezeichnet (Hintergrund einmal pro Groesse, Figur pro Bild)."""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw

import avatar

CYCLE = 36.0
OUTFITS = [["crown", "cape_royal"], ["hat_wizard", "cape_galaxy"], ["wings_angel", "band_gold"],
           ["antlers", "backpack", "glasses"], ["hat_santa", "pet_slime"]]


def _lerp(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def script(t: float) -> dict:
    """Was die Figur zum Zeitpunkt t (Sekunden) tut: Emote/Haltung, getragene Kosmetik, Melone."""
    p = t % CYCLE
    out = {"emote": None, "equipped": [], "pose": None, "melon": 0.0, "act": "idle"}
    if p < 4:
        out.update(emote="wave", act="wave")
    elif p < 9:
        k = (p - 4) / 5
        arm = -150 + 10 * math.sin(p * 5)
        out.update(act="hat", pose={"rarm": (arm if k < 0.6 else -150 + (1 - k) * 240, 0, -28),
                                    "head": (0, 0, 0)}, equipped=["hat_pirate"] if p > 6 else [])
    elif p < 12:
        out.update(act="idle", equipped=["hat_pirate"])
    elif p < 20:
        k = (p - 12) / 8
        bites = min(3, int(k * 4))
        eat = abs(math.sin((k * 4) * math.pi))
        out.update(act="melon", equipped=["hat_pirate"], melon=1.0 - bites * 0.28,
                   pose={"rarm": (-92 - 12 * eat, 20, -6), "larm": (0, 0, 4), "head": (10 * eat, 0, 0)})
    elif p < 29:
        i = int((p - 20) / 1.8)
        out.update(act="outfit", emote="party" if (p - 20) % 1.8 < 0.7 else None,
                   equipped=OUTFITS[i % len(OUTFITS)])
    elif p < 34:
        out.update(emote="dance", act="dance", equipped=["band_rainbow", "cape_aurora"])
    else:
        out.update(act="idle")
    return out


def _melon_extra(size: float) -> list:
    # Melonenstueck in der Hand (Koordinaten des haengenden rechten Arms, dreht mit dem Arm mit)
    if size <= 0.05:
        return []
    L = 5.0 * size
    return [{"boxes": [(-9.4, 9.5, -2.5, -3.8, 11.0, 2.5)], "color": (58, 142, 62), "parent": "rarm"},
            {"boxes": [(-9.2, 11.0, -2.3, -4.0, 11.0 + L * 0.5 + 0.4, 2.3)], "color": (230, 62, 80), "parent": "rarm"}]


def _cloud(d, x, y, s, col):
    for dx, dy, r in ((0, 0, 1.0), (0.9, 0.2, 0.8), (-0.9, 0.25, 0.75), (0.3, -0.45, 0.8)):
        d.ellipse((x + dx * s - r * s * 0.7, y + dy * s - r * s * 0.45, x + dx * s + r * s * 0.7,
                   y + dy * s + r * s * 0.45), fill=col)


def _palm(d, x, base_y, height, lean, size, rnd):
    """Palme: leicht gekruemmter Stamm und Wedel."""
    pts = []
    for i in range(9):
        k = i / 8
        pts.append((x + lean * k * k * height, base_y - k * height))
    w0 = size * 0.07
    left = [(px - w0 * (1 - 0.5 * i / 8), py) for i, (px, py) in enumerate(pts)]
    right = [(px + w0 * (1 - 0.5 * i / 8), py) for i, (px, py) in enumerate(pts)]
    d.polygon(left + right[::-1], fill=(104, 78, 52))
    tx, ty = pts[-1]
    for ang in (-170, -140, -105, -75, -40, -10, 20, 165):
        a = math.radians(ang)
        ln = size * (0.55 + 0.2 * rnd.random())
        mx, my = tx + math.cos(a) * ln * 0.55, ty + math.sin(a) * ln * 0.45 - ln * 0.18
        ex, ey = tx + math.cos(a) * ln, ty + math.sin(a) * ln * 0.55 + ln * 0.18
        perp = (-math.sin(a), math.cos(a))
        wd = size * 0.13
        d.polygon([(tx, ty), (mx + perp[0] * wd, my + perp[1] * wd), (ex, ey), (mx - perp[0] * wd, my - perp[1] * wd)],
                  fill=(46, 128, 52) if ang % 2 == 0 else (60, 150, 60))


_BG_CACHE: dict = {}


def background(w: int, h: int) -> Image.Image:
    key = (w, h)
    if key in _BG_CACHE:
        return _BG_CACHE[key]
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    hor = int(h * 0.50)
    for y in range(hor + 1):
        d.line([(0, y), (w, y)], fill=_lerp((58, 140, 224), (176, 222, 246), y / hor))
    for y in range(hor, h):
        d.line([(0, y), (w, y)], fill=_lerp((70, 178, 214), (30, 120, 190), (y - hor) / (h - hor)))
    rnd = random.Random(5)
    for cx, cy, s in ((0.18, 0.12, 70), (0.45, 0.07, 55), (0.82, 0.14, 80), (0.62, 0.22, 50)):
        _cloud(d, cx * w, cy * h, s * h / 700, (240, 247, 252))
    # ferne Insel am Horizont
    d.polygon([(0, hor), (w * 0.08, hor - h * 0.025), (w * 0.2, hor - h * 0.02), (w * 0.3, hor)], fill=(60, 120, 110))
    # Totenkopf-Berg (rechts, gross)
    bx, by, bw = w * 0.74, hor + h * 0.02, w * 0.52
    pts = [(bx - bw * 0.50, by), (bx - bw * 0.40, by - h * 0.12), (bx - bw * 0.30, by - h * 0.26),
           (bx - bw * 0.20, by - h * 0.42), (bx - bw * 0.10, by - h * 0.50), (bx - bw * 0.04, by - h * 0.62),
           (bx + bw * 0.02, by - h * 0.66), (bx + bw * 0.08, by - h * 0.52), (bx + bw * 0.16, by - h * 0.58),
           (bx + bw * 0.24, by - h * 0.40), (bx + bw * 0.36, by - h * 0.22), (bx + bw * 0.50, by)]
    d.polygon(pts, fill=(58, 58, 66))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    rock = Image.new("RGB", (w, h), (0, 0, 0))
    rd = ImageDraw.Draw(rock)
    rd.rectangle((0, 0, w, h), fill=(58, 58, 66))
    for k in range(160):  # Felsstruktur
        x = bx + (rnd.random() - 0.5) * bw
        y = by - rnd.random() * h * 0.66
        v = 44 + rnd.randint(0, 26)
        rd.polygon([(x, y), (x + 16, y + 7), (x + 3, y + 26)], fill=(v, v, v + 10))
    img.paste(rock, (0, 0), mask)
    d = ImageDraw.Draw(img)
    sx, sy, sr = bx - bw * 0.08, by - h * 0.36, h * 0.085  # Totenkopf
    d.ellipse((sx - sr * 1.1, sy - sr, sx + sr * 1.1, sy + sr * 0.9), fill=(120, 120, 126))
    d.rectangle((sx - sr * 0.55, sy + sr * 0.5, sx + sr * 0.55, sy + sr * 1.25), fill=(112, 112, 118))
    for ex in (-0.5, 0.5):
        d.ellipse((sx + ex * sr - sr * 0.34, sy - sr * 0.25, sx + ex * sr + sr * 0.34, sy + sr * 0.42), fill=(18, 18, 24))
    d.polygon([(sx, sy + sr * 0.2), (sx - sr * 0.12, sy + sr * 0.55), (sx + sr * 0.12, sy + sr * 0.55)], fill=(24, 24, 30))
    for i in range(5):
        tx = sx - sr * 0.4 + i * sr * 0.2
        d.rectangle((tx, sy + sr * 0.82, tx + sr * 0.09, sy + sr * 1.12), fill=(30, 30, 36))
    # Palmen am Berghang
    for k in range(26):
        px = bx + (rnd.random() - 0.62) * bw * 0.95
        py = by - rnd.random() * h * 0.2
        _palm(d, px, py + 14, 24 + rnd.random() * 18, rnd.choice((-0.2, 0.15, 0.3)), 32 + rnd.random() * 14, rnd)
    # Meer-Streifen (Schaum am Berg)
    d.rectangle((0, by, w, by + 6), fill=(190, 230, 244))
    # Strand
    sand = [(0, h), (0, h * 0.78), (w * 0.15, h * 0.7), (w * 0.4, h * 0.66), (w * 0.65, h * 0.68), (w * 0.85, h * 0.62),
            (w, h * 0.58), (w, h)]
    d.polygon(sand, fill=(236, 220, 178))
    d.line(sand[1:-1], fill=(250, 244, 228), width=6)
    for k in range(120):
        x, y = rnd.random() * w, h * 0.72 + rnd.random() * h * 0.28
        d.point((x, y), fill=(214, 196, 150))
    # Palmen am Strand
    _palm(d, w * 0.08, h * 0.93, h * 0.72, 0.28, h * 0.30, rnd)
    _palm(d, w * 0.93, h * 0.90, h * 0.62, -0.25, h * 0.26, rnd)
    _palm(d, w * 0.60, h * 0.72, h * 0.30, 0.2, h * 0.14, rnd)
    # Kiste
    cx, cy = w * 0.70, h * 0.84
    d.rectangle((cx, cy, cx + 54, cy + 36), fill=(120, 76, 40), outline=(60, 38, 20), width=3)
    d.rectangle((cx, cy + 10, cx + 54, cy + 16), fill=(222, 178, 60))
    _BG_CACHE.clear()
    _BG_CACHE[key] = img
    return img


def render_scene(w: int, h: int, t: float, skin, slim: bool = False) -> Image.Image:
    img = background(w, h).copy()
    d = ImageDraw.Draw(img)
    hor = int(h * 0.50)
    for k in range(5):  # Wellen
        y = hor + 8 + k * h * 0.035
        pts = [(x, y + math.sin(t * 1.6 + x * 0.02 + k) * 3) for x in range(0, w + 24, 24)]
        d.line(pts, fill=(200, 236, 248), width=2)
    # Schaumkante am Strand
    for x in range(0, int(w * 0.5), 18):
        yy = h * 0.74 - x * 0.05 + math.sin(t * 1.4 + x * 0.05) * 3
        d.ellipse((x, yy, x + 14, yy + 4), fill=(236, 248, 252))
    if skin is not None:
        st = script(t)
        fig_h = int(h * 0.92)
        fw = int(fig_h * 0.62)
        extras_ids = list(st["equipped"])
        pose_over = st["pose"]
        base_emote = st["emote"]
        pose = avatar.emote_pose(base_emote, t)
        if pose_over:
            pose = {**pose, **pose_over}
        extras = []
        for i in extras_ids:
            extras += avatar._extras(i, t, pose)
        extras += _melon_extra(st["melon"])
        yaw = 14 + 10 * math.sin(t * 0.5)
        fig = skin3d_render(skin, yaw, slim, (fw, fig_h), pose, extras)
        fx = int(w * 0.36 - fw / 2)
        fy = int(h * 0.955 - fig_h)
        # Schatten
        d.ellipse((fx + fw * 0.15, h * 0.93, fx + fw * 0.85, h * 0.975), fill=(190, 172, 130))
        img.paste(fig, (fx, fy), fig)
    return img


def skin3d_render(skin, yaw, slim, size, pose, extras):
    import skin3d
    return skin3d.render(skin, yaw, 4, slim=slim, size=size, pose=pose, extras=extras, span=(26.0, 44.0), mid=22.0)
