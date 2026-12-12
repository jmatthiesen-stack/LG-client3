"""Skin-Figur fuer das Maskottchen: laedt den Skin von Mojang und baut daraus eine kleine Pixelfigur."""
from __future__ import annotations

import base64
import json
import math
from pathlib import Path

import requests

try:
    from PIL import Image, ImageDraw
except Exception:  # noqa: BLE001
    Image = ImageDraw = None  # type: ignore[assignment]

API_ID = "https://api.mojang.com/users/profiles/minecraft/{name}"
API_PROFILE = "https://sessionserver.mojang.com/session/minecraft/profile/{uuid}"


def skin_url_from_profile(profile: dict) -> str | None:
    """Aus der Session-Antwort die Skin-URL holen."""
    for prop in profile.get("properties", []):
        if prop.get("name") == "textures":
            try:
                data = json.loads(base64.b64decode(prop["value"]).decode("utf-8"))
                url = data["textures"]["SKIN"]["url"]
                return url if url.startswith("https://") else None
            except Exception:  # noqa: BLE001
                return None
    return None


def fetch_skin(name: str, cache: Path, timeout: float = 8.0) -> Path | None:
    """Skin des Minecraft-Accounts <name> holen und unter <cache> ablegen. Gibt den Pfad oder None zurueck.
    Ein bereits vorhandener Cache wird bei Fehlern weiter benutzt."""
    try:
        r = requests.get(API_ID.format(name=name), timeout=timeout)
        r.raise_for_status()
        uuid = r.json()["id"]
        r = requests.get(API_PROFILE.format(uuid=uuid), timeout=timeout)
        r.raise_for_status()
        url = skin_url_from_profile(r.json())
        if not url:
            raise ValueError("kein Skin")
        png = requests.get(url, timeout=timeout)
        png.raise_for_status()
        if not png.content.startswith(b"\x89PNG"):
            raise ValueError("kein PNG")
        cache.write_bytes(png.content)
    except Exception:  # noqa: BLE001
        pass
    return cache if cache.exists() else None


def _part(skin, x, y, w, h, flip=False, overlay=None):
    img = skin.crop((x, y, x + w, y + h))
    if overlay is not None:
        ox, oy = overlay
        img = Image.alpha_composite(img, skin.crop((ox, oy, ox + w, oy + h)))
    return img.transpose(Image.FLIP_LEFT_RIGHT) if flip else img


def build_parts(skin) -> dict:
    """Zerlegt einen 64x64- oder 64x32-Skin in Kopf, Koerper, Arme und Beine (Vorderansicht)."""
    skin = skin.convert("RGBA")
    modern = skin.height >= 64
    slim = modern and skin.getpixel((55, 20))[3] == 0
    aw = 3 if slim else 4
    p = {"slim": slim}
    p["head"] = _part(skin, 8, 8, 8, 8, overlay=(40, 8))
    if modern:
        p["body"] = _part(skin, 20, 20, 8, 12, overlay=(20, 36))
        p["rarm"] = _part(skin, 44, 20, aw, 12, overlay=(44, 36))
        p["larm"] = _part(skin, 36, 52, aw, 12, overlay=(52, 52))
        p["rleg"] = _part(skin, 4, 20, 4, 12, overlay=(4, 36))
        p["lleg"] = _part(skin, 20, 52, 4, 12, overlay=(4, 52))
    else:
        p["body"] = _part(skin, 20, 20, 8, 12)
        p["rarm"] = _part(skin, 44, 20, 4, 12)
        p["larm"] = _part(skin, 44, 20, 4, 12, flip=True)
        p["rleg"] = _part(skin, 4, 20, 4, 12)
        p["lleg"] = _part(skin, 4, 20, 4, 12, flip=True)
    p["face"] = p["head"].getpixel((3, 3))
    return p


CANVAS_W, CANVAS_H = 24, 34   # in Skin-Pixeln


def render(parts: dict, state: str, t: float, scale: int = 3, blink: bool = False):
    """Zeichnet die Figur. state: idle / wave / binoculars. Rueckgabe: RGBA-Bild (CANVAS_W*scale breit)."""
    s = scale
    bob = int(round(math.sin(t * 2.0)))
    ox, oy = 4, 2 + bob
    size = (CANVAS_W * s, CANVAS_H * s)

    def put(layer, img, x, y):
        big = img.resize((img.width * s, img.height * s), Image.NEAREST)
        layer.alpha_composite(big, ((ox + x) * s, (oy + y) * s))

    base = Image.new("RGBA", size, (0, 0, 0, 0))
    aw = parts["rarm"].width
    put(base, parts["rleg"], 4, 20)
    put(base, parts["lleg"], 8, 20)
    put(base, parts["body"], 4, 8)
    put(base, parts["rarm"], 4 - aw, 8)
    put(base, parts["head"], 4, 0)

    arm_layer = Image.new("RGBA", size, (0, 0, 0, 0))
    if state == "wave":
        put(arm_layer, parts["larm"], 12, 8)
        ang = 145 + math.sin(t * 9.0) * 18
        center = ((ox + 12) * s + s, (oy + 8) * s + s)
        arm_layer = arm_layer.rotate(ang, resample=Image.NEAREST, center=center)
    elif state == "binoculars":
        put(arm_layer, parts["larm"], 12, 8)
    else:
        put(arm_layer, parts["larm"], 12, 8)
    base.alpha_composite(arm_layer)

    d = ImageDraw.Draw(base)
    hx, hy = (ox + 4) * s, oy * s
    if state == "binoculars":
        dark, lens = (36, 59, 90, 255), (124, 200, 255, 255)
        look = int(round(math.sin(t * 1.6) * s))
        for lx in (0, 4):
            x0 = hx + lx * s + look
            d.rectangle([x0, hy + 3 * s, x0 + 4 * s - 1, hy + 6 * s - 1], fill=dark)
            d.rectangle([x0 + 1, hy + 3 * s + 1, x0 + 4 * s - 2, hy + 6 * s - 2], fill=lens)
    elif blink:
        c = parts["face"]
        c = (c[0], c[1], c[2], 255)
        for lx in (1, 5):
            d.rectangle([hx + lx * s, hy + 4 * s, hx + (lx + 2) * s - 1, hy + 6 * s - 1], fill=c)
        for lx in (1, 5):
            d.rectangle([hx + lx * s, hy + 5 * s, hx + (lx + 2) * s - 1, hy + 5 * s + max(0, s - 2)],
                        fill=(30, 20, 20, 255))
    return base
