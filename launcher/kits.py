"""Profil-Vorlagen (Kits): Mods, Anzeigen (HUD) und Tastenbelegung als Paket - wie bei NoRisk & Co."""
from __future__ import annotations

import json
import re
from pathlib import Path

import backend as be

# (options.txt-Schluessel, Anzeigename)
HOTKEY_ACTIONS = [(f"key_key.hotbar.{i}", f"Hotbar-Platz {i}") for i in range(1, 10)] + [
    ("key_key.swapOffhand", "Item in die Zweithand tauschen"),
    ("key_key.drop", "Item fallen lassen"),
    ("key_key.inventory", "Inventar"),
    ("key_key.sprint", "Sprinten"),
    ("key_key.sneak", "Schleichen"),
    ("key_key.jump", "Springen"),
    ("key_key.chat", "Chat"),
    ("key_key.playerlist", "Spielerliste"),
    ("key_key.legendeninsel.open_menu", "Legenden-Menue"),
]
DEFAULT_HOTKEYS = {
    **{f"key_key.hotbar.{i}": str(i) for i in range(1, 10)},
    "key_key.swapOffhand": "f", "key_key.drop": "q", "key_key.inventory": "e", "key_key.sprint": "ctrl",
    "key_key.sneak": "shift", "key_key.jump": "space", "key_key.chat": "t", "key_key.playerlist": "tab",
    "key_key.legendeninsel.open_menu": "right shift",
}

HUD_LABELS = [("fps", "FPS"), ("cps", "CPS"), ("keystrokes", "Tasten"), ("coords", "Koordinaten"),
              ("armor", "Ruestung"), ("potions", "Traenke"), ("ping", "Ping"), ("durability", "Haltbarkeit"),
              ("compass", "Kompass"), ("clock", "Uhrzeit"), ("memory", "Speicher"), ("speed", "Tempo"),
              ("biome", "Biom"), ("worldtime", "Weltzeit"), ("waypoints", "Wegpunkte"),
              ("togglesprint", "Toggle Sprint"), ("hunger", "Hunger"), ("itemcount", "Item-Zaehler"),
              ("combat", "Combo & Reichweite")]

# Modrinth-Projekte: (slug, Titel) fuer 'extra_mods'
KITS = {
    "survival": {
        "name": "Ueberleben", "icon": "⚒", "color": "#4FB36B",
        "desc": "Entspannt spielen: Karte, Ruestungs- und Hungeranzeige, kaum Ablenkung.",
        "ram_gb": 4, "preset": "normal",
        "extra": [],
        "mods_off": [],
        "hud": {"fps": True, "coords": True, "armor": True, "durability": True, "compass": True, "clock": True, "hunger": True,
                "waypoints": True, "cps": False, "keystrokes": False, "potions": True},
        "hotkeys": {},
    },
    "pvp": {
        "name": "PvP", "icon": "⚔", "color": "#E2574C",
        "desc": "Schneller Kampf: CPS, Tasten, Ruestung, Traenke und Ping im Blick. Wenig Effekte.",
        "ram_gb": 4, "preset": "normal",
        "extra": [],
        "mods_off": ["xaeros-minimap", "skin-layers-3d"],
        "hud": {"fps": True, "cps": True, "keystrokes": True, "armor": True, "potions": True, "ping": True,
                "coords": False, "clock": False, "compass": False, "durability": True, "togglesprint": True,
                "combat": True, "itemcount": True},
        "hotkeys": {"key_key.swapOffhand": "f"},
    },
    "crystal": {
        "name": "Crystal-PvP", "icon": "◆", "color": "#9B6BFF",
        "desc": "Crystal-Kampf: Hotbar auf H / Y / X / R, Zweithand auf F, alles Wichtige im HUD.",
        "ram_gb": 4, "preset": "normal",
        "extra": [],
        "mods_off": ["xaeros-minimap", "skin-layers-3d", "not-enough-animations"],
        "hud": {"fps": True, "cps": True, "keystrokes": True, "armor": True, "potions": True, "ping": True,
                "durability": True, "togglesprint": True, "coords": False, "clock": False, "combat": True,
                "itemcount": True},
        "hotkeys": {"key_key.hotbar.1": "h", "key_key.hotbar.2": "y", "key_key.hotbar.3": "x",
                    "key_key.hotbar.4": "r", "key_key.hotbar.5": "5", "key_key.swapOffhand": "f"},
    },
    "kitpvp": {
        "name": "Kit-PvP", "icon": "✦", "color": "#F2B84B",
        "desc": "Kits & Arenen: Hotbar auf 1-9, Zweithand auf G, grosse Tasten- und Traenkeanzeige.",
        "ram_gb": 4, "preset": "normal",
        "extra": [],
        "mods_off": ["xaeros-minimap"],
        "hud": {"fps": True, "cps": True, "keystrokes": True, "armor": True, "potions": True, "ping": True,
                "durability": True, "togglesprint": True, "coords": False, "combat": True, "itemcount": True},
        "hotkeys": {"key_key.swapOffhand": "g", "key_key.drop": "z", "key_key.sprint": "ctrl"},
    },
    "bauen": {
        "name": "Bauen", "icon": "▦", "color": "#4FC3F7",
        "desc": "Kreativ bauen: Koordinaten, Haltbarkeit, Kompass und Zoom; keine Kampfanzeigen.",
        "ram_gb": 4, "preset": "normal",
        "extra": [],
        "mods_off": [],
        "hud": {"fps": True, "coords": True, "compass": True, "durability": True, "clock": True,
                "cps": False, "keystrokes": False, "potions": False, "ping": False, "armor": False},
        "hotkeys": {},
    },
    "performance": {
        "name": "Performance", "icon": "⚡", "color": "#2DE2E6",
        "desc": "Maximale FPS fuer schwache PCs: weniger RAM, kurze Sichtweite, Zusatz-Mods aus.",
        "ram_gb": 3, "preset": "sparsam",
        "extra": [],
        "mods_off": ["xaeros-minimap", "skin-layers-3d", "zoomify", "appleskin", "not-enough-animations",
                     "inventory-profiles-next", "iris"],
        "hud": {"fps": True, "cps": False, "keystrokes": False, "armor": False, "potions": False,
                "coords": False, "memory": True},
        "hotkeys": {},
    },
}


# ------------------------------------------------------------------ Tasten
_NAMES = {"ctrl": "left.control", "strg": "left.control", "control": "left.control", "shift": "left.shift",
          "alt": "left.alt", "space": "space", "leertaste": "space", "tab": "tab", "enter": "enter",
          "right shift": "right.shift", "rechte shift": "right.shift", "right ctrl": "right.control",
          "caps": "caps.lock", "caps lock": "caps.lock", "esc": "escape", "backspace": "backspace",
          "up": "up", "down": "down", "left": "left", "right": "right"}
_BACK = {"left.control": "Ctrl", "left.shift": "Shift", "left.alt": "Alt", "space": "Space", "tab": "Tab",
         "enter": "Enter", "right.shift": "Right Shift", "right.control": "Right Ctrl", "caps.lock": "Caps Lock",
         "escape": "Esc", "backspace": "Backspace", "up": "Up", "down": "Down", "left": "Left", "right": "Right"}


def key_to_option(text: str) -> str | None:
    """Benutzereingabe ('h', 'F5', 'Shift') -> options.txt-Wert ('key.keyboard.h'). None = ungueltig."""
    t = (text or "").strip().lower()
    if not t:
        return None
    if t in _NAMES:
        return "key.keyboard." + _NAMES[t]
    if re.fullmatch(r"[a-z0-9]", t) or re.fullmatch(r"f([1-9]|1[0-2])", t):
        return "key.keyboard." + t
    return None


def option_to_key(value: str) -> str:
    """options.txt-Wert -> lesbarer Name."""
    v = (value or "").strip()
    if v.startswith("key.keyboard."):
        name = v[len("key.keyboard."):]
        return _BACK.get(name, name.upper() if len(name) <= 3 else name)
    if v.startswith("key.mouse."):
        return "Maus " + v.split(".")[-1]
    return v


def read_hotkeys(directory: Path) -> dict[str, str]:
    """Liest die aktuelle Belegung aus options.txt (nur Tasten aus HOTKEY_ACTIONS)."""
    f = directory / "options.txt"
    if not f.exists():
        return {}
    wanted = {k for k, _ in HOTKEY_ACTIONS}
    out = {}
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        k, _, v = line.partition(":")
        if k in wanted and v.startswith("key.keyboard."):
            out[k] = option_to_key(v)
    return out


# ------------------------------------------------------------------ Anwenden
def kit_of(profile: dict) -> dict | None:
    return KITS.get(profile.get("kit", ""))


def apply_kit(cfg, key: str) -> None:
    """Uebernimmt Mods, RAM, Voreinstellung, HUD und Tasten des Kits ins AKTIVE Profil."""
    kit = KITS[key]
    pr = cfg.profile
    pr["kit"] = key
    pr["icon"], pr["color"] = kit["icon"], kit["color"]
    pr["ram_gb"] = kit["ram_gb"]
    pr["preset"], pr["preset_applied"] = kit["preset"], ""
    pr["mods"] = {m.slug: (m.slug not in kit["mods_off"]) and m.default for m in be.CATALOG}
    pr["extra_mods"] = [{"slug": s, "title": t, "desc": "", "icon_url": ""} for s, t in kit["extra"]]
    pr["hud"] = dict(kit["hud"])
    pr["hud_applied"] = ""
    pr["hotkeys"] = {k: v for k, v in kit["hotkeys"].items()}
    cfg.save()


def hotkey_values(profile: dict) -> dict[str, str]:
    out = {}
    for k, v in profile.get("hotkeys", {}).items():
        opt = key_to_option(v)
        if opt:
            out[k] = opt
    return out


def write_hud(directory: Path, hud: dict[str, bool]) -> None:
    """Schaltet HUD-Module in config/legendeninsel.json an/aus (Positionen bleiben)."""
    cfgdir = directory / "config"
    cfgdir.mkdir(exist_ok=True)
    f = cfgdir / "legendeninsel.json"
    try:
        data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    for mid, on in hud.items():
        entry = data.get(mid)
        if not isinstance(entry, dict):
            entry = {}
        entry["enabled"] = bool(on)
        data[mid] = entry
    f.write_text(json.dumps(data, indent=2), encoding="utf-8")


def write_cosmetics(directory: Path, ids: list[str]) -> None:
    """Traegt die im Launcher gewaehlte Kosmetik in die Mod-Konfiguration ein."""
    cfgdir = directory / "config"
    cfgdir.mkdir(exist_ok=True)
    f = cfgdir / "legendeninsel.json"
    try:
        data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    entry = data.get("cosmetics")
    if not isinstance(entry, dict):
        entry = {}
    entry["data"] = ",".join(i for i in ids if i.replace("_", "").isalnum())
    data["cosmetics"] = entry
    f.write_text(json.dumps(data, indent=2), encoding="utf-8")


def apply_profile_files(cfg) -> None:
    """Vor jedem Start: Tasten des Profils in options.txt schreiben, HUD-Auswahl einmalig anwenden."""
    pr = cfg.profile
    d = be.profile_dir(pr)
    keys = hotkey_values(pr)
    if keys:
        be.write_options(d, keys)
    if isinstance(pr.get("cosmetics"), list):
        write_cosmetics(d, pr["cosmetics"])
    if pr.get("hud") and pr.get("hud_applied") != pr.get("kit", "x"):
        write_hud(d, pr["hud"])
        pr["hud_applied"] = pr.get("kit", "x")
        cfg.save()
