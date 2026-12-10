"""3D-Ansicht fuer Minecraft-Skins (nur Pillow, keine OpenGL-Abhaengigkeit).

Der Skin wird als Quader-Modell (Kopf, Koerper, Arme, Beine + zweite Huelle) gezeichnet, drehbar um
Y- und X-Achse. Jedes Textur-Pixel wird als kleines Viereck gezeichnet (Painter-Algorithmus).
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

# (name, (w,h,d), (u,v) Basis, (u,v) Huelle, Mitte (x,y,z), Huelle-Aufblaehung)
# Koordinaten: y nach oben, Figur schaut nach +z, Einheit = 1 Skin-Pixel, Fuesse bei y=0.
def _parts(slim: bool):
    aw = 3 if slim else 4
    return [
        ("head", (8, 8, 8), (0, 0), (32, 0), (0, 28, 0), 0.5),
        ("body", (8, 12, 4), (16, 16), (16, 32), (0, 18, 0), 0.25),
        ("rarm", (aw, 12, 4), (40, 16), (40, 32), (-4 - aw / 2, 18, 0), 0.25),
        ("larm", (aw, 12, 4), (32, 48), (48, 48), (4 + aw / 2, 18, 0), 0.25),
        ("rleg", (4, 12, 4), (0, 16), (0, 32), (-2, 6, 0), 0.25),
        ("lleg", (4, 12, 4), (16, 48), (0, 48), (2, 6, 0), 0.25),
    ]


def normalize_skin(img: Image.Image) -> Image.Image:
    """Macht aus 64x32 (alt) ein 64x64-Skin (linke Gliedmassen gespiegelt kopiert)."""
    img = img.convert("RGBA")
    if img.size == (64, 64):
        return img
    if img.size != (64, 32):
        raise ValueError("Skin muss 64x64 oder 64x32 Pixel gross sein.")
    out = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    out.paste(img, (0, 0))

    def mirror(box, dest):
        out.paste(img.crop(box).transpose(Image.FLIP_LEFT_RIGHT), dest)

    # Arm/Bein: Seiten muessen beim Spiegeln neu angeordnet werden
    for (ux, uy), (dx, dy) in (((0, 16), (16, 48)), ((40, 16), (32, 48))):
        top = img.crop((ux + 4, uy, ux + 12, uy + 4)).transpose(Image.FLIP_LEFT_RIGHT)
        front = img.crop((ux + 4, uy + 4, ux + 8, uy + 16)).transpose(Image.FLIP_LEFT_RIGHT)
        back = img.crop((ux + 12, uy + 4, ux + 16, uy + 16)).transpose(Image.FLIP_LEFT_RIGHT)
        right = img.crop((ux, uy + 4, ux + 4, uy + 16)).transpose(Image.FLIP_LEFT_RIGHT)
        left = img.crop((ux + 8, uy + 4, ux + 12, uy + 16)).transpose(Image.FLIP_LEFT_RIGHT)
        out.paste(top, (dx + 4, dy))
        out.paste(front, (dx + 4, dy + 4))
        out.paste(left, (dx, dy + 4))     # gespiegelt: alte linke Seite wird neue rechte
        out.paste(right, (dx + 8, dy + 4))
        out.paste(back, (dx + 12, dy + 4))
    return out


def _faces(size, uv, center, grow):
    """Liefert Flaechen als (normal, [(texel_u, texel_v, Ecken(4x3))...])."""
    w, h, d = size
    cx, cy, cz = center
    x0, x1 = cx - w / 2 - grow, cx + w / 2 + grow
    y0, y1 = cy - h / 2 - grow, cy + h / 2 + grow
    z0, z1 = cz - d / 2 - grow, cz + d / 2 + grow
    u, v = uv
    out = []

    def grid(normal, region, origin, du, dv, nu, nv):
        ru, rv = region
        cells = []
        for j in range(nv):
            for i in range(nu):
                p = [tuple(origin[k] + du[k] * (i + a) / nu + dv[k] * (j + b) / nv for k in range(3))
                     for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
                cells.append((ru + i, rv + j, p))
        out.append((normal, cells))

    W, H, D = x1 - x0, y1 - y0, z1 - z0
    # front (+z): u nach +x, v nach unten
    grid((0, 0, 1), (u + d, v + d), (x0, y1, z1), (W, 0, 0), (0, -H, 0), w, h)
    # back (-z): u nach -x
    grid((0, 0, -1), (u + 2 * d + w, v + d), (x1, y1, z0), (-W, 0, 0), (0, -H, 0), w, h)
    # right (-x): u nach +z
    grid((-1, 0, 0), (u, v + d), (x0, y1, z0), (0, 0, D), (0, -H, 0), d, h)
    # left (+x): u nach -z
    grid((1, 0, 0), (u + d + w, v + d), (x1, y1, z1), (0, 0, -D), (0, -H, 0), d, h)
    # top (+y): u nach +x, v nach +z
    grid((0, 1, 0), (u + d, v), (x0, y1, z0), (W, 0, 0), (0, 0, D), w, d)
    # bottom (-y)
    grid((0, -1, 0), (u + d + w, v), (x0, y0, z1), (W, 0, 0), (0, 0, -D), w, d)
    return out


_SHADE = {(0, 0, 1): 1.0, (0, 0, -1): 0.72, (-1, 0, 0): 0.84, (1, 0, 0): 0.84, (0, 1, 0): 0.95, (0, -1, 0): 0.6}


def render(skin: Image.Image, yaw: float = 25.0, pitch: float = 10.0, slim: bool = False,
           size: tuple[int, int] = (300, 420), bg: tuple[int, int, int, int] = (0, 0, 0, 0),
           overlay: bool = True) -> Image.Image:
    """Zeichnet den Skin. yaw/pitch in Grad (yaw 0 = von vorn)."""
    skin = normalize_skin(skin)
    px = skin.load()
    W, H = size
    scale = min(W / 22.0, H / 36.0)
    cy, cx = H * 0.52, W / 2
    ya, pa = math.radians(yaw), math.radians(pitch)
    sy, cyw, sp, cp = math.sin(ya), math.cos(ya), math.sin(pa), math.cos(pa)

    def rot(p):
        x, y, z = p[0], p[1] - 16, p[2]          # um die Koerpermitte drehen
        x, z = x * cyw + z * sy, -x * sy + z * cyw
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z

    def rot_n(n):
        x, y, z = n
        x, z = x * cyw + z * sy, -x * sy + z * cyw
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z

    quads = []
    for name, dims, uv0, uv1, center, grow in _parts(slim):
        for layer, uv, g in ((0, uv0, 0.0), (1, uv1, grow)):
            if layer and not overlay:
                continue
            for normal, cells in _faces(dims, uv, center, g):
                nx, ny, nz = rot_n(normal)
                if nz <= 0.0:            # Rueckseite -> unsichtbar (Betrachter bei +z)
                    continue
                shade = _SHADE[normal] * (0.75 + 0.25 * nz)
                for tu, tv, pts in cells:
                    r, gg, b, a = px[tu, tv]
                    if a < 128:
                        continue
                    rp = [rot(p) for p in pts]
                    depth = sum(q[2] for q in rp) / 4 + layer * 0.01
                    quads.append((depth, rp, (int(r * shade), int(gg * shade), int(b * shade), 255)))
    quads.sort(key=lambda q: q[0])

    img = Image.new("RGBA", size, bg)
    dr = ImageDraw.Draw(img)
    for _d, rp, col in quads:
        poly = [(cx + q[0] * scale, cy - q[1] * scale) for q in rp]
        dr.polygon(poly, fill=col, outline=col)
    return img


def default_skin() -> Image.Image:
    """Eingebauter Insel-Held (damit die Vorschau nie leer ist)."""
    sk = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    px = sk.load()

    def fill(x0, y0, x1, y1, c):
        for x in range(x0, x1):
            for y in range(y0, y1):
                px[x, y] = c

    skin, hair, shirt, pants, shoe = (232, 184, 142, 255), (74, 46, 28, 255), (31, 143, 107, 255), \
        (26, 53, 87, 255), (60, 40, 30, 255)
    fill(0, 0, 32, 16, skin)
    fill(8, 0, 24, 8, hair)            # Haare oben/unten
    fill(0, 8, 32, 10, hair)           # Haaransatz
    fill(24, 8, 32, 16, hair)          # Hinterkopf
    for x in (10, 13):                 # Augen (Vorderseite 8..16 x 8..16)
        px[x, 12] = (255, 255, 255, 255)
        px[x + 1 if x == 13 else x - 1, 12] = (40, 90, 200, 255)
    fill(10, 14, 14, 15, (170, 90, 80, 255))
    fill(16, 16, 40, 32, shirt)
    fill(20, 20, 28, 21, (242, 184, 75, 255))   # goldener Guertel
    fill(40, 16, 56, 32, skin)
    fill(40, 16, 56, 20, shirt)
    fill(32, 48, 48, 64, skin)
    fill(32, 48, 48, 52, shirt)
    fill(0, 16, 16, 32, pants)
    fill(16, 48, 32, 64, pants)
    fill(0, 28, 16, 32, shoe)
    fill(16, 60, 32, 64, shoe)
    return sk
