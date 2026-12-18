"""3D-Ansicht fuer Minecraft-Skins (nur Pillow, keine OpenGL-Abhaengigkeit).

Der Skin wird als Quader-Modell (Kopf, Koerper, Arme, Beine + zweite Huelle) gezeichnet, drehbar um
Y- und X-Achse. Jedes Textur-Pixel wird als kleines Viereck gezeichnet (Painter-Algorithmus).
"""
from __future__ import annotations

import math
from functools import lru_cache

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
    if img.size == (64, 64) and img.mode == "RGBA":
        return img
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


@lru_cache(maxsize=128)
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


_PIVOT = {"head": (0, 24, 0), "body": (0, 18, 0), "rleg": (-2, 12, 0), "lleg": (2, 12, 0)}


def _pivot(name: str, slim: bool):
    if name in _PIVOT:
        return _PIVOT[name]
    aw = 3 if slim else 4
    if name == "rarm":
        return (-4 - aw / 2, 24, 0)
    if name == "larm":
        return (4 + aw / 2, 24, 0)
    return (0, 0, 0)


def _rot3(p, pivot, ang):
    """Drehung (Grad) um die Achsen x, y, z (in dieser Reihenfolge) um einen Drehpunkt."""
    x, y, z = p[0] - pivot[0], p[1] - pivot[1], p[2] - pivot[2]
    rx, ry, rz = (math.radians(a) for a in ang)
    if rx:
        c, s_ = math.cos(rx), math.sin(rx)
        y, z = y * c - z * s_, y * s_ + z * c
    if ry:
        c, s_ = math.cos(ry), math.sin(ry)
        x, z = x * c + z * s_, -x * s_ + z * c
    if rz:
        c, s_ = math.cos(rz), math.sin(rz)
        x, y = x * c - y * s_, x * s_ + y * c
    return x + pivot[0], y + pivot[1], z + pivot[2]


def _rotator(pivot, ang):
    """Erzeugt eine feste Rotationsfunktion; Sinus und Cosinus nur einmal statt pro Texel berechnen."""
    if not ang:
        return None
    rx, ry, rz = (math.radians(a) for a in ang)
    sx, cx = math.sin(rx), math.cos(rx)
    sy, cy = math.sin(ry), math.cos(ry)
    sz, cz = math.sin(rz), math.cos(rz)
    px, py, pz = pivot

    def rotate(p):
        x, y, z = p[0] - px, p[1] - py, p[2] - pz
        if rx:
            y, z = y * cx - z * sx, y * sx + z * cx
        if ry:
            x, z = x * cy + z * sy, -x * sy + z * cy
        if rz:
            x, y = x * cz - y * sz, x * sz + y * cz
        return x + px, y + py, z + pz

    return rotate


_BOX_FACES = (  # (Normale, 4 Ecken als Index in (x0|x1, y0|y1, z0|z1))
    ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
    ((0, 0, -1), ((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0))),
    ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
    ((1, 0, 0), ((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1))),
    ((0, 1, 0), ((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0))),
    ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
)


def _box_quads(box, step: float = 2.0):
    """Quader (x0,y0,z0,x1,y1,z1) -> [(Normale, 4 Ecken)] mit Unterteilung grosser Flaechen."""
    x0, y0, z0, x1, y1, z1 = box
    lo = (x0, y0, z0)
    hi = (x1, y1, z1)
    out = []
    for normal, idx in _BOX_FACES:
        pts = [tuple(hi[k] if c[k] else lo[k] for k in range(3)) for c in idx]
        # Unterteilung entlang der beiden Kanten
        e1 = tuple(pts[1][k] - pts[0][k] for k in range(3))
        e2 = tuple(pts[3][k] - pts[0][k] for k in range(3))
        n1 = max(1, int(math.ceil(math.sqrt(sum(v * v for v in e1)) / step)))
        n2 = max(1, int(math.ceil(math.sqrt(sum(v * v for v in e2)) / step)))
        for j in range(n2):
            for i in range(n1):
                cell = [tuple(pts[0][k] + e1[k] * (i + a) / n1 + e2[k] * (j + b) / n2 for k in range(3))
                        for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
                out.append((normal, cell))
    return out


def render(skin: Image.Image, yaw: float = 25.0, pitch: float = 10.0, slim: bool = False,
           size: tuple[int, int] = (300, 420), bg: tuple[int, int, int, int] = (0, 0, 0, 0),
           overlay: bool = True, pose: dict | None = None, extras: list | None = None,
           span: tuple[float, float] = (22.0, 36.0), mid: float = 16.0) -> Image.Image:
    """Zeichnet den Skin. yaw/pitch in Grad (yaw 0 = von vorn).

    pose:   {"head"|"body"|"rarm"|"larm"|"rleg"|"lleg": (rx, ry, rz) in Grad, "dy": Hoehe, "root_yaw": Grad}
    extras: [{"boxes": [(x0,y0,z0,x1,y1,z1)], "color": (r,g,b), "parent": "head"|"body"|None,
              "rot": (rx, ry, rz) optional, "pivot": (x, y, z) optional}]
    """
    skin = normalize_skin(skin)
    px = skin.load()
    pose = pose or {}
    W, H = size
    scale = min(W / span[0], H / span[1])
    cy, cx = H * 0.52, W / 2
    yaw = yaw + float(pose.get("root_yaw", 0.0))
    dy = float(pose.get("dy", 0.0))
    ya, pa = math.radians(yaw), math.radians(pitch)
    sy, cyw, sp, cp = math.sin(ya), math.cos(ya), math.sin(pa), math.cos(pa)

    def glob(p):
        x, y, z = p[0], p[1] + dy - mid, p[2]          # um die Koerpermitte drehen
        x, z = x * cyw + z * sy, -x * sy + z * cyw
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z

    def glob_n(n):
        x, y, z = n
        x, z = x * cyw + z * sy, -x * sy + z * cyw
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z

    quads = []
    for name, dims, uv0, uv1, center, grow in _parts(slim):
        ang = pose.get(name)
        rotate = _rotator(_pivot(name, slim), ang) if ang else None
        rotate_normal = _rotator((0, 0, 0), ang) if ang else None
        for layer, uv, g in ((0, uv0, 0.0), (1, uv1, grow)):
            if layer and not overlay:
                continue
            for normal, cells in _faces(dims, uv, center, g):
                n = rotate_normal(normal) if rotate_normal else normal
                nx, ny, nz = glob_n(n)
                if nz <= 0.0:            # Rueckseite -> unsichtbar (Betrachter bei +z)
                    continue
                shade = _SHADE[normal] * (0.75 + 0.25 * nz)
                for tu, tv, pts in cells:
                    r, gg, b, a = px[tu, tv]
                    if a < 128:
                        continue
                    if rotate:
                        pts = [rotate(p) for p in pts]
                    rp = [glob(p) for p in pts]
                    depth = sum(q[2] for q in rp) / 4 + layer * 0.01
                    quads.append((depth, rp, (int(r * shade), int(gg * shade), int(b * shade), 255)))

    for ex in extras or []:
        parent = ex.get("parent")
        pang = pose.get(parent) if parent else None
        ppv = _pivot(parent, slim) if parent else (0, 0, 0)
        own = ex.get("rot")
        opv = ex.get("pivot", (0, 0, 0))
        own_rotate = _rotator(opv, own) if own else None
        own_normal_rotate = _rotator((0, 0, 0), own) if own else None
        parent_rotate = _rotator(ppv, pang) if pang else None
        parent_normal_rotate = _rotator((0, 0, 0), pang) if pang else None
        r0, g0, b0 = ex.get("color", (200, 200, 200))
        for box in ex["boxes"]:
            for normal, cell in _box_quads(box):
                n = own_normal_rotate(normal) if own_normal_rotate else normal
                if parent_normal_rotate:
                    n = parent_normal_rotate(n)
                nx, ny, nz = glob_n(n)
                if nz <= -0.05:
                    continue
                shade = _SHADE.get(normal, 0.85) * (0.75 + 0.25 * max(nz, 0))
                pts = cell
                if own_rotate:
                    pts = [own_rotate(p) for p in pts]
                if parent_rotate:
                    pts = [parent_rotate(p) for p in pts]
                rp = [glob(p) for p in pts]
                depth = sum(q[2] for q in rp) / 4 + 0.02
                quads.append((depth, rp, (int(r0 * shade), int(g0 * shade), int(b0 * shade), 255)))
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
