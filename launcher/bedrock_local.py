"""Minecraft Bedrock (Windows): Add-on installieren, in Welten aktivieren, Spiel starten."""
from __future__ import annotations

import json
import os
import shutil
import sys
import zipfile
from pathlib import Path

import backend as be

PACK_NAME = "LegendenInsel_BP"
MCADDON = "LegendenInsel-Bedrock.mcaddon"


def com_mojang_dirs() -> list[Path]:
    """Moegliche Datenordner von Bedrock (Store-Version und neue GDK-Version)."""
    out: list[Path] = []
    local = os.environ.get("LOCALAPPDATA")
    if local:
        out.append(Path(local) / "Packages" / "Microsoft.MinecraftUWP_8wekyb3d8bbwe" / "LocalState" / "games" / "com.mojang")
    roaming = os.environ.get("APPDATA")
    if roaming:
        base = Path(roaming) / "Minecraft Bedrock" / "Users"
        if base.exists():
            out += [u / "games" / "com.mojang" for u in base.iterdir() if (u / "games" / "com.mojang").exists()]
        out.append(base / "Shared" / "games" / "com.mojang")
    return out


def find_com_mojang() -> Path | None:
    for p in com_mojang_dirs():
        if p.exists():
            return p
    return None


def addon_zip() -> Path | None:
    cands = [be.bundled_dir() / MCADDON, be.app_root() / MCADDON, be.app_root() / "out" / MCADDON]
    return next((c for c in cands if c.exists()), None)


def pack_ids(manifest: dict) -> tuple[str, list[int]]:
    h = manifest["header"]
    return h["uuid"], list(h["version"])


def install_addon(com_mojang: Path) -> tuple[str, list[int]]:
    """Entpackt das Add-on in behavior_packs (ersetzt eine alte Version). Gibt (uuid, version) zurueck."""
    src = addon_zip()
    if src is None:
        raise RuntimeError("Das Bedrock-Add-on ist in dieser Version nicht eingebaut.")
    target = com_mojang / "behavior_packs" / PACK_NAME
    if target.exists():
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src) as z:
        for member in z.namelist():
            rel = Path(member)
            if rel.is_absolute() or ".." in rel.parts or not rel.parts or rel.parts[0] != PACK_NAME:
                continue
            dest = com_mojang / "behavior_packs" / rel
            if member.endswith("/"):
                dest.mkdir(parents=True, exist_ok=True)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(member))
    return pack_ids(json.loads((target / "manifest.json").read_text(encoding="utf-8")))


def activate_in_worlds(com_mojang: Path, uuid: str, version: list[int]) -> int:
    """Traegt das Add-on in alle lokalen Welten ein (world_behavior_packs.json). Gibt die Anzahl zurueck."""
    worlds = com_mojang / "minecraftWorlds"
    n = 0
    if not worlds.exists():
        return 0
    for w in worlds.iterdir():
        if not w.is_dir():
            continue
        f = w / "world_behavior_packs.json"
        try:
            data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
            if not isinstance(data, list):
                continue
        except (OSError, ValueError):
            continue
        entry = {"pack_id": uuid, "version": version}
        data = [e for e in data if not (isinstance(e, dict) and e.get("pack_id") == uuid)] + [entry]
        try:
            f.write_text(json.dumps(data, indent=2), encoding="utf-8")
            n += 1
        except OSError:
            pass
    return n


def start_url(join: bool) -> str:
    srv = be.BEDROCK_SERVER
    if join:
        return f"minecraft://connect/?serverUrl={srv['host']}&serverPort={srv['port']}"
    return "minecraft:"


def prepare_and_start(join: bool = False) -> dict:
    """Add-on installieren, aktivieren und Bedrock starten. Rueckgabe: {'installed','worlds','started','message'}."""
    if not sys.platform.startswith("win"):
        return {"installed": False, "worlds": 0, "started": False,
                "message": "Bedrock starten geht nur unter Windows. Auf Handy/Konsole: Adresse im Spiel eintragen."}
    com = find_com_mojang()
    if com is None:
        return {"installed": False, "worlds": 0, "started": False,
                "message": "Minecraft Bedrock wurde nicht gefunden. Installiere es aus dem Microsoft Store "
                           "und starte es einmal."}
    uuid, version = install_addon(com)
    worlds = activate_in_worlds(com, uuid, version)
    os.startfile(start_url(join))  # type: ignore[attr-defined]  # nur Windows
    return {"installed": True, "worlds": worlds, "started": True,
            "message": f"Add-on installiert und in {worlds} Welt(en) aktiviert. Bedrock startet."}
