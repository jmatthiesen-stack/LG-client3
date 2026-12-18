"""Startseiten-Szene: Strand der Totenkopf-Insel mit der Spielerfigur, die Emotes macht, Kosmetik anzieht
und Melone isst. Alles wird mit Pillow gezeichnet (Hintergrund einmal pro Groesse, Figur pro Bild)."""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw, ImageFilter

import avatar

CYCLE = 36.0
TREASURE_X, TREASURE_Y = 0.56, 0.84
TREASURE_W, TREASURE_H = 54, 36


def treasure_hitbox(w: int, h: int, scale: float = 1.0) -> tuple[float, float, float, float]:
    """Klickbereich der Truhe in der auf die Szene hochskalierten Ansicht."""
    scale = max(0.01, float(scale))
    x0, y0 = w * TREASURE_X, h * TREASURE_Y
    return x0, y0, x0 + TREASURE_W / scale, y0 + TREASURE_H / scale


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
    for dx_, dy_ in ((-0.05, 0.05), (0.05, 0.07), (0.0, 0.1)):
        r_ = max(2.0, size * 0.045)
        d.ellipse((tx + dx_ * size - r_, ty + dy_ * size - r_, tx + dx_ * size + r_, ty + dy_ * size + r_), fill=(92, 64, 38))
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
        k = y / hor
        col = _lerp((38, 112, 214), (150, 214, 246), k) if k < 0.7 else _lerp((150, 214, 246), (255, 226, 176), (k - 0.7) / 0.3)
        d.line([(0, y), (w, y)], fill=col)
    for y in range(hor, h):
        d.line([(0, y), (w, y)], fill=_lerp((76, 190, 216), (24, 112, 186), (y - hor) / (h - hor)))
    rnd = random.Random(5)
    # Sonne mit Schein und Strahlen
    sun_x, sun_y, sr0 = w * 0.30, h * 0.17, h * 0.07
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(16, 0, -1):
        r = sr0 * (1 + i * 0.55)
        gd.ellipse((sun_x - r, sun_y - r, sun_x + r, sun_y + r), fill=(255, 238, 190, int(10 + (16 - i) * 1.2)))
    for k in range(9):
        a = math.radians(k * 40 + 10)
        gd.polygon([(sun_x, sun_y), (sun_x + math.cos(a - 0.05) * w, sun_y + math.sin(a - 0.05) * w),
                    (sun_x + math.cos(a + 0.05) * w, sun_y + math.sin(a + 0.05) * w)], fill=(255, 245, 210, 14))
    gd.ellipse((sun_x - sr0, sun_y - sr0, sun_x + sr0, sun_y + sr0), fill=(255, 250, 225, 255))
    img.paste(glow, (0, 0), glow)
    d = ImageDraw.Draw(img)
    for cx, cy, s_ in ((0.18, 0.12, 70), (0.45, 0.07, 55), (0.82, 0.14, 80), (0.62, 0.22, 50), (0.05, 0.28, 45), (0.93, 0.30, 40)):
        _cloud(d, cx * w + 5, cy * h + 7, s_ * h / 700, (196, 214, 236))   # Schatten
        _cloud(d, cx * w, cy * h, s_ * h / 700, (250, 252, 255))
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
    lit = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(lit).polygon([pts[0], pts[1], pts[2], pts[3], pts[4], pts[5], pts[6], (bx - bw * 0.02, by - h * 0.30),
                                 (bx - bw * 0.2, by - h * 0.1), (bx - bw * 0.30, by)], fill=(255, 224, 170, 46))
    lit.putalpha(Image.composite(lit.getchannel("A"), Image.new("L", (w, h), 0), mask))
    img.paste(lit, (0, 0), lit)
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
    # Details am Strand: Muscheln, Seestern, Treibholz, Fussspuren
    for k in range(7):
        x, y = w * (0.12 + rnd.random() * 0.8), h * (0.80 + rnd.random() * 0.17)
        d.ellipse((x, y, x + 9, y + 6), fill=(250, 214, 200), outline=(214, 170, 160))
        d.arc((x + 1, y, x + 8, y + 5), 200, 340, fill=(214, 170, 160))
    sx0, sy0 = w * 0.50, h * 0.90
    for a in range(5):
        ang = math.radians(a * 72 - 90)
        d.polygon([(sx0, sy0), (sx0 + math.cos(ang - 0.35) * 8, sy0 + math.sin(ang - 0.35) * 8),
                   (sx0 + math.cos(ang) * 17, sy0 + math.sin(ang) * 17),
                   (sx0 + math.cos(ang + 0.35) * 8, sy0 + math.sin(ang + 0.35) * 8)], fill=(238, 120, 80))
    d.rounded_rectangle((w * 0.80, h * 0.93, w * 0.80 + 84, h * 0.93 + 9), 4, fill=(150, 118, 84))
    # Kiste mit Goldschimmer
    cx, cy = w * TREASURE_X, h * TREASURE_Y
    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdr = ImageDraw.Draw(gl)
    for i in range(10, 0, -1):
        gdr.ellipse((cx + TREASURE_W / 2 - i * 8, cy + 10 - i * 5,
                     cx + TREASURE_W / 2 + i * 8, cy + 10 + i * 5), fill=(255, 214, 90, 9))
    img.paste(gl, (0, 0), gl)
    d = ImageDraw.Draw(img)
    d.rectangle((cx, cy, cx + TREASURE_W, cy + TREASURE_H), fill=(120, 76, 40), outline=(60, 38, 20), width=3)
    d.rectangle((cx, cy + 10, cx + TREASURE_W, cy + 16), fill=(222, 178, 60))
    d.rectangle((cx + 23, cy + 8, cx + 31, cy + 20), fill=(250, 214, 90), outline=(120, 90, 30))
    # Dunst am Berg
    haze = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(haze)
    for i in range(14):
        hd.rectangle((0, hor - i * 3, w, hor - i * 3 + 3), fill=(255, 236, 200, 22 - i))
    img.paste(haze, (0, 0), haze)
    # Weicher Rand (Vignette) und warmer Farbton
    vig = Image.new("L", (w, h), 0)
    vd = ImageDraw.Draw(vig)
    for i in range(24):
        vd.rectangle((i, i, w - i, h - i), outline=int(70 * (1 - i / 24) ** 2))
    img.paste(Image.new("RGB", (w, h), (10, 24, 44)), (0, 0), vig)
    _BG_CACHE.clear()
    _BG_CACHE[key] = img
    return img


FIG_H, FIG_W = 0.84, 0.62      # Figurhoehe inkl. sichtbarem Namensschild und Luft zum Szenenrand
FIG_CX = 0.36                  # Mitte der Figur (Anteil der Szenenbreite)


def figure_box(w: int, h: int) -> tuple[int, int, int, int]:
    """(x, y, Breite, Hoehe) der Figur in der Szene."""
    fig_h = int(h * FIG_H)
    fw = int(fig_h * FIG_W)
    return int(w * FIG_CX - fw / 2), int(h * 0.955 - fig_h), fw, fig_h


def render_decor(w: int, h: int, t: float) -> Image.Image:
    """Himmel, Meer, Insel, Wellen, Schiff, Moewen, Glitzern, Schatten - alles ausser der Figur."""
    img = background(w, h).copy()
    d = ImageDraw.Draw(img)
    hor = int(h * 0.50)
    for k in range(5):  # Wellen
        y = hor + 8 + k * h * 0.035
        pts = [(x, y + math.sin(t * 1.6 + x * 0.02 + k) * 3) for x in range(0, w + 24, 24)]
        d.line(pts, fill=(200, 236, 248), width=2)
    # Segelschiff am Horizont
    sx = (t * 6) % (w + 200) - 100
    sy = hor + 2 + math.sin(t * 1.2) * 2
    d.polygon([(sx - 22, sy), (sx + 22, sy), (sx + 14, sy + 8), (sx - 14, sy + 8)], fill=(70, 46, 32))
    d.line([(sx, sy), (sx, sy - 30)], fill=(60, 40, 28), width=2)
    d.polygon([(sx + 2, sy - 28), (sx + 20, sy - 8), (sx + 2, sy - 8)], fill=(246, 240, 226))
    d.polygon([(sx - 2, sy - 24), (sx - 16, sy - 8), (sx - 2, sy - 8)], fill=(226, 218, 200))
    # Moewen
    for i in range(3):
        bx_ = (w * (0.15 + 0.28 * i) + t * (18 + 6 * i)) % (w + 60) - 30
        by_ = h * (0.12 + 0.07 * i) + math.sin(t * 0.9 + i) * 8
        fl = math.sin(t * 5 + i * 2) * 5
        d.line([(bx_ - 12, by_ - fl), (bx_, by_), (bx_ + 12, by_ - fl)], fill=(250, 250, 250), width=2)
    # Glitzern auf dem Wasser
    for k in range(26):
        gx = (k * 97 + 31) % w
        gy = hor + 6 + (k * 53) % int(h * 0.14)
        if math.sin(t * 3 + k * 1.7) > 0.55:
            d.line([(gx - 5, gy), (gx + 5, gy)], fill=(255, 252, 235), width=2)
    # Schaumkante am Strand
    for x in range(0, int(w * 0.5), 18):
        yy = h * 0.74 - x * 0.05 + math.sin(t * 1.4 + x * 0.05) * 3
        d.ellipse((x, yy, x + 14, yy + 4), fill=(236, 248, 252))
    fx, _fy, fw, _fh = figure_box(w, h)       # Weicher Kontaktschatten verankert die Figur im Strand
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    cx, cy = fx + fw * 0.5, h * 0.958
    for i in range(10, 0, -1):
        spread = i / 10
        rx = fw * (0.32 + 0.10 * spread)
        ry = max(2, h * (0.008 + 0.005 * spread))
        alpha = int(4 + (10 - i) * 2.2)
        sd.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(18, 30, 50, alpha))
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(1, int(h * 0.008))))
    img = Image.alpha_composite(img.convert("RGBA"), shadow).convert("RGB")
    return img


def sprite_pad(h: int) -> int:
    """Platz ueber dem Kopf fuer das Namensschild (im Figurenbild)."""
    return max(30, int(h * 0.1))


_BUDDY_CACHE: dict = {}


def _buddy_sprite(skin, yaw: float, slim: bool, size: tuple[int, int]) -> Image.Image:
    # Die kleine Figur bewegt sich mit dem Skin mit, braucht aber keine 30 neuen Renderbilder pro Sekunde.
    yaw = round(yaw / 5.0) * 5.0
    key = (id(skin), bool(slim), yaw, int(size[0]), int(size[1]))
    cached = _BUDDY_CACHE.get(key)
    if cached is not None and cached[0] is skin:
        return cached[1]
    img = skin3d_render(skin, yaw, slim, size, None, [])
    if len(_BUDDY_CACHE) >= 96:
        _BUDDY_CACHE.clear()
    _BUDDY_CACHE[key] = (skin, img)
    return img


def render_figure(w: int, h: int, t: float, skin, slim: bool = False, look=None, yaw=None,
                  name: str = "", buddy_skin=None, buddy_slim: bool = False) -> tuple[Image.Image, int, int]:
    """3D-Figur samt Namensschild und optionalem Schatz-Buddy als transparentes Szenen-Sprite."""
    st = script(t)
    if look is not None:                      # echte Ausruestung des Spielers statt Vorfuehr-Show
        p = t % CYCLE
        st = {"emote": "wave" if p < 3.5 else None, "equipped": list(look), "pose": None, "melon": 0.0,
              "act": "idle"}
    fx, fy, fw, fig_h = figure_box(w, h)
    pose = avatar.emote_pose(st["emote"], t)
    if st["pose"]:
        pose = {**pose, **st["pose"]}
    extras = []
    for i in st["equipped"]:
        extras += avatar._extras(i, t, pose)
    extras += _melon_extra(st["melon"])
    if yaw is None:
        yaw = 14 + 10 * math.sin(t * 0.5)
    fig = skin3d_render(skin, yaw, slim, (fw, fig_h), pose, extras)
    if buddy_skin is not None:
        bw, bh = max(18, int(fw * 0.23)), max(28, int(fig_h * 0.23))
        buddy = _buddy_sprite(buddy_skin, yaw, buddy_slim, (bw, bh))
        angle = math.radians(yaw)
        unit = min(fw / 26.0, fig_h / 44.0)
        shoulder_x = (8.0 * math.cos(angle) + 4.0 * math.sin(angle)) * unit
        bx = int(round(fw * 0.5 + shoulder_x - bw * 0.5))
        by = int(round(fig_h * 0.30 + math.sin(t * 2.7) * max(1, fig_h * 0.006)))
        bx = max(0, min(fw - bw, bx))
        by = max(0, min(fig_h - bh, by))
        fig.alpha_composite(buddy, dest=(bx, by))
    pad = sprite_pad(h)
    sprite = Image.new("RGBA", (fw, fig_h + pad), (0, 0, 0, 0))
    sprite.paste(fig, (0, pad), fig)
    if name:
        _nametag(sprite, name, 0, pad, fig, ref_h=h)
    return sprite, fx, fy - pad


def render_scene(w: int, h: int, t: float, skin, slim: bool = False, look=None, yaw=None, name: str = "",
                 buddy_skin=None, buddy_slim: bool = False) -> Image.Image:
    """look: getragene Kosmetik; buddy_skin: eigener Skin des Schatz-Buddys."""
    img = render_decor(w, h, t)
    if skin is not None:
        sprite, x, y = render_figure(w, h, t, skin, slim, look, yaw, name,
                                     buddy_skin=buddy_skin, buddy_slim=buddy_slim)
        img.paste(sprite, (x, y), sprite)
    return img


def _nametag(img, name: str, fx: int, fy: int, fig, ref_h: int | None = None) -> None:
    """Namensschild ueber dem Kopf (Position aus dem tatsaechlichen Umriss der Figur)."""
    from PIL import ImageFont
    bb = fig.getchannel("A").getbbox()
    if not bb:
        return
    try:
        font = ImageFont.load_default(size=max(12, (ref_h or img.height) // 34))
    except TypeError:
        font = ImageFont.load_default()
    d = ImageDraw.Draw(img, "RGBA")
    tw = d.textlength(name, font=font)
    th = font.size if hasattr(font, "size") else 12
    cx = fx + (bb[0] + bb[2]) / 2
    ty = fy + bb[1] - th - 14
    pad = 7
    d.rounded_rectangle((cx - tw / 2 - pad, ty - 3, cx + tw / 2 + pad, ty + th + 5), radius=6, fill=(8, 14, 26, 150))
    # Farbverlauf-Schrift cyan -> gold wie das Standard-Namensschild im Spiel
    x = cx - tw / 2
    n = max(1, len(name) - 1)
    for i, ch in enumerate(name):
        k = i / n
        col = (int(94 + (250 - 94) * k), int(224 + (204 - 224) * k), int(255 + (60 - 255) * k), 255)
        d.text((x, ty), ch, font=font, fill=col)
        x += d.textlength(ch, font=font)


def skin3d_render(skin, yaw, slim, size, pose, extras):
    import skin3d
    return skin3d.render(skin, yaw, 4, slim=slim, size=size, pose=pose, extras=extras, span=(26.0, 44.0), mid=22.0)


_ART_CACHE: dict = {}


def profile_art(w: int, h: int, color: str, seed: int = 0) -> Image.Image:
    """Kleines Inselbild fuer Profil-Karten in der Farbe des Profils."""
    key = (w, h, color, seed)
    if key in _ART_CACHE:
        return _ART_CACHE[key]
    c = tuple(int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    rnd = random.Random(seed * 7 + sum(c))
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    hor = int(h * 0.62)
    top = _lerp(c, (10, 20, 44), 0.55)
    low = _lerp(c, (255, 236, 200), 0.55)
    for y in range(hor):
        d.line([(0, y), (w, y)], fill=_lerp(top, low, y / hor))
    for y in range(hor, h):
        d.line([(0, y), (w, y)], fill=_lerp(_lerp(c, (20, 80, 130), 0.5), (14, 40, 90), (y - hor) / max(1, h - hor)))
    sx = w * (0.2 + 0.6 * rnd.random())
    r = h * 0.14
    d.ellipse((sx - r * 2, hor - r * 2.6, sx + r * 2, hor + r * 1.4), fill=_lerp(low, (255, 255, 255), 0.2))
    d.ellipse((sx - r, hor - r * 1.6, sx + r, hor + r * 0.4), fill=(255, 248, 224))
    # Insel
    ix = w * (0.25 + 0.5 * (1 - (sx / w)))
    d.polygon([(ix - w * 0.3, hor + 2), (ix - w * 0.1, hor - h * 0.16), (ix, hor - h * 0.28), (ix + w * 0.12, hor - h * 0.14),
               (ix + w * 0.3, hor + 2)], fill=_lerp(c, (10, 12, 24), 0.72))
    _palm(d, ix + w * 0.12, hor, h * 0.34, -0.2, h * 0.3, rnd)
    for k in range(4):
        y = hor + 6 + k * (h - hor) / 4.5
        d.line([(x, y + math.sin(x * 0.07 + k) * 2) for x in range(0, w + 8, 8)], fill=_lerp(low, (255, 255, 255), 0.4), width=1)
    _ART_CACHE[key] = img
    return img
