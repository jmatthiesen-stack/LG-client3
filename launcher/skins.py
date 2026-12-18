"""Skin-Verwaltung: aktuellen Skin laden, Skin-Bibliothek, Skin bei Mojang hochladen."""
from __future__ import annotations

import base64
import io
import json
import re

import requests
from PIL import Image

import backend as be

SESSION_URL = "https://sessionserver.mojang.com/session/minecraft/profile/{}"
NAME_URL = "https://api.mojang.com/users/profiles/minecraft/{}"
UPLOAD_URL = "https://api.minecraftservices.com/minecraft/profile/skins"
MAX_BYTES = 24 * 1024


def skins_dir():
    p = be.data_dir() / "skins"
    p.mkdir(parents=True, exist_ok=True)
    return p


def validate_png(data: bytes) -> Image.Image:
    """Prueft Groesse/Format. Gibt das Bild zurueck oder wirft ValueError."""
    if len(data) > MAX_BYTES:
        raise ValueError("Die Datei ist zu gross (max. 24 KB).")
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception as e:  # noqa: BLE001
        raise ValueError("Das ist keine gueltige PNG-Datei.") from e
    if img.format != "PNG":
        raise ValueError("Nur PNG-Dateien sind erlaubt.")
    if img.size not in ((64, 64), (64, 32)):
        raise ValueError(f"Ein Skin muss 64x64 Pixel gross sein (diese Datei: {img.size[0]}x{img.size[1]}).")
    return img


def parse_textures(profile: dict) -> tuple[str | None, bool]:
    """Liest aus dem Sessionserver-Profil die Skin-URL und ob es das schmale (Alex-)Modell ist."""
    for prop in profile.get("properties", []):
        if prop.get("name") == "textures":
            tex = json.loads(base64.b64decode(prop["value"]).decode("utf-8")).get("textures", {})
            skin = tex.get("SKIN")
            if skin:
                return skin.get("url"), (skin.get("metadata", {}) or {}).get("model") == "slim"
    return None, False


def fetch_by_uuid(uuid: str) -> tuple[bytes, bool]:
    r = requests.get(SESSION_URL.format(uuid.replace("-", "")), headers=be.HEADERS, timeout=20)
    if r.status_code == 429:
        raise RuntimeError("Mojang erlaubt nur wenige Abfragen pro Minute - bitte kurz warten.")
    r.raise_for_status()
    url, slim = parse_textures(r.json())
    if not url or not url.startswith("https://textures.minecraft.net/"):
        raise RuntimeError("Dieses Konto hat keinen eigenen Skin.")
    png = requests.get(url, headers=be.HEADERS, timeout=20)
    png.raise_for_status()
    return png.content, slim


def fetch_by_name(name: str) -> tuple[bytes, bool]:
    if not re.match(r"^[A-Za-z0-9_]{3,16}$", name.strip()):
        raise ValueError("Ungueltiger Minecraft-Name.")
    r = requests.get(NAME_URL.format(name.strip()), headers=be.HEADERS, timeout=20)
    if r.status_code in (204, 404):
        raise RuntimeError(f"Spieler '{name}' gibt es nicht.")
    r.raise_for_status()
    return fetch_by_uuid(r.json()["id"])


# ------------------------------------------------------------------ Bibliothek
def add_skin(cfg: be.Config, name: str, data: bytes, slim: bool) -> dict:
    validate_png(data)
    name = name.strip()[:24] or "Skin"
    base = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_") or "skin"
    file, n = f"{base}.png", 2
    existing = {s["file"] for s in cfg.skins}
    while file in existing or (skins_dir() / file).exists() and not any(
            s["file"] == file for s in cfg.skins):
        file, n = f"{base}_{n}.png", n + 1
    (skins_dir() / file).write_bytes(data)
    entry = {"name": name, "file": file, "slim": bool(slim)}
    cfg.skins.append(entry)
    cfg.save()
    return entry


def remove_skin(cfg: be.Config, file: str) -> None:
    cfg.skins = [s for s in cfg.skins if s["file"] != file]
    (skins_dir() / file).unlink(missing_ok=True)
    cfg.save()


def read_skin(entry: dict) -> bytes:
    return (skins_dir() / entry["file"]).read_bytes()


# ------------------------------------------------------------------ Hochladen
def upload(access_token: str, data: bytes, slim: bool) -> None:
    validate_png(data)
    r = requests.post(UPLOAD_URL, headers={**be.HEADERS, "Authorization": f"Bearer {access_token}"},
                      data={"variant": "slim" if slim else "classic"},
                      files={"file": ("skin.png", data, "image/png")}, timeout=40)
    if r.status_code in (200, 204):
        return
    if r.status_code == 401:
        raise RuntimeError("Anmeldung ungueltig - bitte neu anmelden.")
    if r.status_code == 429:
        raise RuntimeError("Zu viele Skin-Wechsel - bitte ein paar Minuten warten.")
    if r.status_code == 400:
        raise RuntimeError("Mojang hat den Skin abgelehnt (Format?).")
    raise RuntimeError(f"Skin-Upload fehlgeschlagen (HTTP {r.status_code}).")


# ------------------------------------------------------------------ Offizielle Capes (Mojang-Konto)
PROFILE_URL = "https://api.minecraftservices.com/minecraft/profile"
CAPE_URL = "https://api.minecraftservices.com/minecraft/profile/capes/active"


def list_capes(access_token: str) -> list[dict]:
    """Capes, die dem Konto gehoeren: [{id, alias, active}]."""
    r = requests.get(PROFILE_URL, headers={**be.HEADERS, "Authorization": f"Bearer {access_token}"}, timeout=20)
    if r.status_code == 401:
        raise RuntimeError("Anmeldung ungueltig - bitte neu anmelden.")
    r.raise_for_status()
    return [{"id": c.get("id", ""), "alias": c.get("alias") or "Cape", "active": c.get("state") == "ACTIVE"}
            for c in r.json().get("capes", []) if c.get("id")]


def set_cape(access_token: str, cape_id: str | None) -> None:
    """Zieht ein Cape an (cape_id) oder versteckt es (None)."""
    h = {**be.HEADERS, "Authorization": f"Bearer {access_token}"}
    if cape_id:
        r = requests.put(CAPE_URL, headers=h, json={"capeId": cape_id}, timeout=20)
    else:
        r = requests.delete(CAPE_URL, headers=h, timeout=20)
    if r.status_code in (200, 204):
        return
    if r.status_code == 401:
        raise RuntimeError("Anmeldung ungueltig - bitte neu anmelden.")
    if r.status_code == 429:
        raise RuntimeError("Zu viele Wechsel - bitte kurz warten.")
    raise RuntimeError(f"Cape-Wechsel fehlgeschlagen (HTTP {r.status_code}).")


def save_worn(data: bytes, slim: bool) -> None:
    """Der Skin, den der Spieler im Launcher 'traegt' - die Startseiten-Figur zeigt ihn (auch ohne Microsoft-Konto)."""
    (skins_dir() / "worn.png").write_bytes(data)
    (skins_dir() / "worn.json").write_text(json.dumps({"slim": bool(slim)}), encoding="utf-8")


def load_worn():
    """(Bild, slim) des getragenen Skins oder None."""
    try:
        img = Image.open(io.BytesIO((skins_dir() / "worn.png").read_bytes())).convert("RGBA")
        slim = bool(json.loads((skins_dir() / "worn.json").read_text(encoding="utf-8")).get("slim", False))
        return img, slim
    except (OSError, ValueError):
        return None
