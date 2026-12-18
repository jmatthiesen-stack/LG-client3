"""Backend des Legenden-Insel-Launchers.

Aufgaben: Microsoft-Login, Fabric/Minecraft-Installation, Mod-Sync ueber Modrinth,
Spielstart. Keine UI-Abhaengigkeiten, alles laeuft ueber Callbacks.
"""
from __future__ import annotations

import hashlib
import http.server
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, urlparse

import minecraft_launcher_lib as mll
import requests

APP_NAME = "LegendenInsel"
MC_VERSION = "26.3"        # Standard-Version (nur dafuer gibt es die Legenden-Insel-Mod)
MIN_MC = "1.21.11"         # aelteste Version, die der Launcher anbietet
FALLBACK_VERSIONS = ["26.3", "1.21.11"]
REDIRECT_PORT = 8765
REDIRECT_URI = f"http://localhost:{REDIRECT_PORT}"
MODRINTH = "https://api.modrinth.com/v2"
HEADERS = {"User-Agent": "LegendenInsel-Launcher/0.1 (private use)"}

Log = Callable[[str], None]
Progress = Callable[[float], None]


# --------------------------------------------------------------------------- Pfade
def app_root() -> Path:
    """Ordner des Projekts bzw. der .exe (fuer mod/build/libs und local_mods)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", str(Path.home())))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path.home() / ".local" / "share"
    p = base / APP_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


def game_dir() -> Path:
    p = data_dir() / "game"
    p.mkdir(parents=True, exist_ok=True)
    return p


def open_path(path: str) -> None:
    """Oeffnet einen Ordner/eine Datei im Dateimanager des Systems."""
    if os.name == "nt":
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def total_ram_gb() -> int:
    """Gesamter Arbeitsspeicher in GB (Fallback 8)."""
    try:
        if os.name == "nt":
            import ctypes

            class _Mem(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            m = _Mem()
            m.dwLength = ctypes.sizeof(_Mem)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))  # type: ignore[attr-defined]
            return max(2, int(m.ullTotalPhys / 2**30))
        if sys.platform == "darwin":
            out = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=5)
            return max(2, int(int(out.stdout.strip()) / 2**30))
        return max(2, int(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30))
    except Exception:  # noqa: BLE001
        return 8


# --------------------------------------------------------------------------- Protokoll
_log_lock = threading.Lock()


def log_path() -> Path:
    return data_dir() / "latest.log"


def reset_log() -> None:
    with _log_lock:
        log_path().write_text("", encoding="utf-8")


def append_log(line: str) -> None:
    """Haengt eine Zeile an latest.log (Spiel- und Launcher-Ausgabe) - hilft bei der Fehlersuche."""
    try:
        with _log_lock, log_path().open("a", encoding="utf-8", errors="replace") as f:
            f.write(line.rstrip("\n") + "\n")
    except OSError:
        pass


def explain_error(e: BaseException) -> str:
    """Uebersetzt typische Fehler in verstaendliches Deutsch."""
    name = e.__class__.__name__
    text = f"{name}: {e}"
    if isinstance(e, FileNotFoundError) and getattr(e, "filename", None):
        text += f" (fehlende Datei: {e.filename})"
    low = text.lower().replace("_", "").replace(" ", "")
    if "azureappnotpermitted" in low or "invalidappregistration" in low:
        return ("Microsoft/Mojang lehnt die Client-ID ab (Invalid app registration). Neue Azure-Apps muessen "
                "erst freigeschaltet werden: https://aka.ms/AppRegInfo - das dauert einige Tage (README, Schritt 1).")
    if "accountnotownminecraft" in low or "doesnotownminecraft" in low:
        return "Dieses Microsoft-Konto besitzt kein Minecraft: Java Edition."
    if "invalidrefreshtoken" in low or "aadsts70000" in low or "aadsts700082" in low:
        return "Die Anmeldung ist abgelaufen - bitte neu anmelden."
    if "aadsts700016" in low or "aadsts900144" in low or "unauthorizedclient" in low:
        return "Die Azure Client-ID ist ungueltig (README, Schritt 1). Pruefe sie unter Einstellungen."
    if "aadsts50011" in low or ("redirect" in low and "mismatch" in low):
        return f"Die Weiterleitungs-URI in Azure muss genau {REDIRECT_URI} lauten (Plattform: Mobil/Desktop)."
    if isinstance(e, requests.ConnectionError) or "connectionerror" in low or "nameresolution" in low:
        return "Keine Internetverbindung."
    if isinstance(e, requests.Timeout):
        return "Zeitueberschreitung bei der Verbindung - bitte spaeter erneut versuchen."
    return str(e) or name


# --------------------------------------------------------------------------- Voreinstellungen / Profile
PRESETS = {
    "normal": {"name": "Normal", "ram_gb": None, "options": {}, "disable_mods": []},
    "sparsam": {
        "name": "Sparsam (schwache PCs)",
        "ram_gb": 3,
        # Minecraft-1.20.1-options.txt: kleine Sichtweite, schnelle Grafik, wenig Effekte
        "options": {"renderDistance": "6", "simulationDistance": "5", "graphicsMode": "0", "particles": "2",
                    "maxFps": "60", "entityDistanceScaling": "0.5", "biomeBlendRadius": "0",
                    "mipmapLevels": "0", "cloudStatus": '"off"', "ao": "false", "entityShadows": "false"},
        # rechenintensive Zusatz-Mods aus
        "disable_mods": ["xaeros-minimap", "skin-layers-3d", "zoomify", "appleskin", "not-enough-animations",
                         "inventory-profiles-next", "iris"],
    },
}


def new_profile(pid: str = "default", name: str = "Standard") -> dict:
    return {"id": pid, "name": name, "ram_gb": 4, "mods": {}, "preset": "normal", "preset_applied": "normal",
            "mc_version": MC_VERSION}


def mc_of(profile: dict) -> str:
    """Minecraft-Version des Profils."""
    return str(profile.get("mc_version") or MC_VERSION)


def version_key(v: str) -> tuple:
    """'1.21.11' -> (1, 21, 11)."""
    return tuple(int(x) for x in re.findall(r"\d+", v.split("-")[0]))


def is_supported_version(v: str) -> bool:
    """Releases ab MIN_MC (keine Snapshots wie 26w10a)."""
    return bool(re.fullmatch(r"\d+(\.\d+){1,2}", v)) and version_key(v) >= version_key(MIN_MC)


_versions_cache: list[str] = []


def cached_versions() -> list[str]:
    """Wie supported_versions, aber nie mit Netzwerk (fuer die Oberflaeche)."""
    return list(_versions_cache) or sorted(FALLBACK_VERSIONS, key=version_key, reverse=True)


def supported_versions(refresh: bool = False) -> list[str]:
    """Alle stabilen Minecraft-Versionen mit Fabric ab MIN_MC, neueste zuerst (live von Fabric, sonst Notliste)."""
    global _versions_cache
    if _versions_cache and not refresh:
        return list(_versions_cache)
    try:
        r = requests.get("https://meta.fabricmc.net/v2/versions/game", headers=HEADERS, timeout=15)
        r.raise_for_status()
        vs = [x["version"] for x in r.json() if x.get("stable") and is_supported_version(x["version"])]
    except (requests.RequestException, ValueError, KeyError):
        vs = []
    if vs:
        _versions_cache = sorted(set(vs), key=version_key, reverse=True)
        return list(_versions_cache)
    return sorted(FALLBACK_VERSIONS, key=version_key, reverse=True)


def profile_dir(profile: dict) -> Path:
    """Spielordner des Profils (eigene Mods, Welten, Optionen). 'default' nutzt den Hauptordner."""
    if profile["id"] == "default":
        return game_dir()
    d = game_dir() / "instances" / profile["id"]
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_options(directory: Path, values: dict) -> None:
    """Setzt Schluessel in options.txt (andere Einstellungen bleiben unveraendert)."""
    f = directory / "options.txt"
    lines = f.read_text(encoding="utf-8", errors="replace").splitlines() if f.exists() else []
    seen = set()
    for i, line in enumerate(lines):
        key = line.split(":", 1)[0]
        if key in values:
            lines[i] = f"{key}:{values[key]}"
            seen.add(key)
    lines += [f"{k}:{v}" for k, v in values.items() if k not in seen]
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")


def apply_preset(cfg: "Config", key: str) -> None:
    """Waehlt eine Voreinstellung fuer das aktive Profil (RAM, Mods; Optionen beim naechsten Start)."""
    if key not in PRESETS:
        raise ValueError("Unbekannte Voreinstellung.")
    pr, preset = cfg.profile, PRESETS[key]
    pr["preset"], pr["preset_applied"] = key, ""
    if preset["ram_gb"] is not None:
        pr["ram_gb"] = min(int(pr["ram_gb"]), preset["ram_gb"])
    for slug in preset["disable_mods"]:
        pr["mods"][slug] = False
    cfg.save()


def apply_pending_preset(cfg: "Config") -> bool:
    """Schreibt die options.txt-Werte der Voreinstellung einmalig (nicht bei jedem Start)."""
    pr = cfg.profile
    if pr.get("preset_applied") == pr.get("preset"):
        return False
    options = PRESETS.get(pr.get("preset", "normal"), PRESETS["normal"])["options"]
    if options:
        write_options(profile_dir(pr), options)
    pr["preset_applied"] = pr.get("preset", "normal")
    cfg.save()
    return bool(options)


def create_profile(cfg: "Config", name: str, copy_from: dict | None = None) -> dict:
    name = name.strip()[:30]
    if not name:
        raise ValueError("Bitte einen Namen eingeben.")
    if any(p["name"].lower() == name.lower() for p in cfg.profiles):
        raise ValueError(f"Ein Profil '{name}' gibt es schon.")
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "profil"
    pid, n = base, 2
    while any(p["id"] == pid for p in cfg.profiles) or pid == "default":
        pid, n = f"{base}-{n}", n + 1
    pr = new_profile(pid, name)
    if copy_from:  # Einstellungen kopieren (Welten bleiben im Original-Profil)
        pr.update(ram_gb=copy_from["ram_gb"], mods=dict(copy_from["mods"]), preset=copy_from["preset"],
                  preset_applied=copy_from["preset"])
    cfg.profiles.append(pr)
    cfg.active_profile = pid
    cfg.save()
    return pr


def delete_profile(cfg: "Config", pid: str) -> None:
    """Entfernt das Profil aus der Liste. Der Ordner mit Welten bleibt aus Sicherheit erhalten."""
    if pid == "default":
        raise ValueError("Das Standard-Profil kann nicht geloescht werden.")
    cfg.profiles = [p for p in cfg.profiles if p["id"] != pid]
    if cfg.active_profile == pid:
        cfg.active_profile = "default"
    cfg.save()


def rename_profile(cfg: "Config", pid: str, name: str) -> None:
    name = name.strip()[:30]
    if not name:
        raise ValueError("Bitte einen Namen eingeben.")
    if any(p["name"].lower() == name.lower() and p["id"] != pid for p in cfg.profiles):
        raise ValueError(f"Ein Profil '{name}' gibt es schon.")
    next(p for p in cfg.profiles if p["id"] == pid)["name"] = name
    cfg.save()


# --------------------------------------------------------------------------- Config
@dataclass
class Config:
    client_id: str = ""
    account: dict = field(default_factory=dict)   # name, uuid, refresh_token
    friends: list = field(default_factory=list)   # {"mc": Minecraft-Name, "discord_id": "...", "note": "..."}
    discord_app_id: str = ""                      # Anwendungs-ID aus dem Discord Developer Portal
    discord_invite: str = ""                      # Einladungslink zum eigenen Discord-Server
    skins: list = field(default_factory=list)     # {"name", "file", "slim"}
    theme: str = "modern"                         # Farbschema (wirkt nach Neustart)
    design: int = 2                               # Design-Version (1 = altes Inseldesign)
    discord_presence: bool = True                 # Status "Spielt Legenden Insel" anzeigen
    profiles: list = field(default_factory=list)  # siehe new_profile()
    active_profile: str = "default"
    animations: bool = True                       # animierte Startszene / Skin-Drehung (aus = spart CPU)
    accent: str = ""                              # eigene Hauptfarbe (#RRGGBB) - leer = Farbschema
    accent2: str = ""                             # eigene Zweitfarbe (Titel, Hervorhebung)
    servers: list = field(default_factory=list)   # eigene Server: {"name", "ip", "banner"(bool)}
    mascot_visible: bool = True                   # kleiner Buddy im Launcher
    buddy_unlocked: bool = False                  # Achievement: Schatz-Buddy gefunden
    buddy_skin: str = ""                          # Skin-Datei; leer = aktueller Minecraft-Skin
    buddy_visible: bool = True                    # Schatz-Buddy an der Menuefigur zeigen
    mod_check_hours: int = 24                     # Mod-Updates nur alle N Stunden pruefen (0 = immer) - spart Daten
    minimize_on_launch: bool = False              # Launcher beim Spielstart verkleinern
    auto_update: bool = True                      # Updates im Hintergrund suchen und selbst installieren
    java_args: str = ""                           # zusaetzliche JVM-Argumente (Fortgeschrittene)
    cf_key: str = ""                              # eigener CurseForge-API-Schluessel (kostenlos)
    browse_source: str = "modrinth"               # Mod-Browser: "modrinth" oder "curseforge"

    def __post_init__(self):
        self.ensure_profiles()

    def ensure_profiles(self) -> None:
        if not self.profiles:
            self.profiles = [new_profile()]
        for p in self.profiles:
            for k, v in new_profile(p.get("id", "default")).items():
                p.setdefault(k, v)
        if not any(p["id"] == self.active_profile for p in self.profiles):
            self.active_profile = self.profiles[0]["id"]

    # Wirksame Werte: eigene Eingabe in den Einstellungen gewinnt, sonst der eingebaute Wert
    @property
    def eff_client_id(self) -> str:
        return (self.client_id or DEFAULT_CLIENT_ID).strip()

    @property
    def eff_cf_key(self) -> str:
        return (self.cf_key or "").strip()

    @property
    def eff_discord_app_id(self) -> str:
        return (self.discord_app_id or DEFAULT_DISCORD_APP_ID).strip()

    @property
    def eff_discord_invite(self) -> str:
        return (self.discord_invite or DEFAULT_DISCORD_INVITE).strip()

    @property
    def profile(self) -> dict:
        return next(p for p in self.profiles if p["id"] == self.active_profile)

    # Kurzformen fuer das aktive Profil
    @property
    def ram_gb(self) -> int:
        return self.profile["ram_gb"]

    @ram_gb.setter
    def ram_gb(self, v: int) -> None:
        self.profile["ram_gb"] = int(v)

    @property
    def mods(self) -> dict:
        return self.profile["mods"]

    @mods.setter
    def mods(self, v: dict) -> None:
        self.profile["mods"] = dict(v)

    _KEYS = ("client_id", "account", "friends", "discord_app_id", "discord_invite", "discord_presence",
             "skins", "theme", "profiles", "active_profile", "animations", "mod_check_hours",
             "minimize_on_launch", "auto_update", "java_args", "cf_key", "browse_source", "mascot_visible", "buddy_unlocked", "buddy_skin", "buddy_visible", "accent", "accent2", "design", "servers")

    @classmethod
    def load(cls) -> "Config":
        f = data_dir() / "config.json"
        cfg = cls()
        if f.exists():
            try:
                raw = json.loads(f.read_text(encoding="utf-8"))
                for k in cls._KEYS:
                    if k in raw:
                        setattr(cfg, k, raw[k])
                if raw.get("design", 1) < 2:           # einmalige Umstellung auf das neue Design
                    cfg.design = 2
                    if raw.get("theme", "insel") == "insel":
                        cfg.theme = "modern"
                cfg.ensure_profiles()
                if "profiles" not in raw:  # alte Konfiguration: RAM/Mods ins Standard-Profil uebernehmen
                    cfg.profiles[0]["ram_gb"] = int(raw.get("ram_gb", 4))
                    cfg.profiles[0]["mods"] = dict(raw.get("mods", {}))
            except (OSError, ValueError, TypeError):
                pass
        if not cfg.client_id:
            cfg.client_id = os.environ.get("LEGENDENINSEL_CLIENT_ID", "")
        return cfg

    def save(self) -> None:
        data = {k: getattr(self, k) for k in self._KEYS}
        target = data_dir() / "config.json"
        tmp = target.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(target)


# --------------------------------------------------------------------------- Fest eingebaute Zugangsdaten
# Diese drei Werte traegt der ENTWICKLER einmal ein (siehe README). Spieler muessen nichts einstellen.
# Es sind oeffentliche Kennungen, keine Geheimnisse.
DEFAULT_CLIENT_ID = ""      # Azure-Anwendungs-ID (Microsoft-Login), von Mojang freigeschaltet
DEFAULT_DISCORD_APP_ID = "1580551551582474374"  # Discord Application ID (Status "Spielt Legenden Insel")
# Bild im Discord-Status (Discord holt es von dieser Adresse; kein Hochladen im Developer Portal noetig)
DISCORD_IMAGE = "https://raw.githubusercontent.com/jmatthiesen-stack/LG-client3/main/dist_banners/discord-icon-512.png"
DEFAULT_DISCORD_INVITE = "https://discord.gg/cGymzd9NJ"
# Ansprechpartner, der im Freunde-Tab immer oben steht (Discord-Benutzer-ID)
TEAM_CONTACT = {"name": "Legenden Insel Team", "discord_id": "1208141684844793966"}


# --------------------------------------------------------------------------- Offizieller Server
# Dieser Server steht bei jedem Spieler ganz oben in der Serverliste (mit goldenem Haken).
# Zum Aktivieren die Adresse eintragen, z. B. "play.beispiel.de" oder "beispiel.de:25565".
OFFICIAL_SERVER = {"name": "Legenden Insel", "ip": "legendeninsel.net"}
# Bedrock-Spieler verbinden sich ueber Geyser (Server-Plugin), Standard-Port 19132 (UDP)
BEDROCK_SERVER = {"host": "legendeninsel.net", "port": 19132}
VERIFIED_PREFIX = "\u00a76\u2714 \u00a7f"   # goldener Haken + weisser Name


def pin_official_server(mc_dir: Path | None = None, server: dict | None = None, verified: bool = True) -> bool:
    """Schreibt den offiziellen Server als ersten Eintrag in servers.dat (andere Eintraege bleiben).

    True, wenn die Datei geaendert wurde. Ohne Adresse passiert nichts.
    """
    import nbt
    server = server or OFFICIAL_SERVER
    ip = server["ip"].strip()
    if not ip:
        return False
    path = (mc_dir or game_dir()) / "servers.dat"
    servers: list = []
    if path.exists():
        try:
            _name, root = nbt.loads(path.read_bytes())
            lst = root.value.get("servers")
            servers = list(lst.value) if lst is not None else []
        except (ValueError, OSError, IndexError):
            servers = []  # kaputte Datei: neu anlegen
    ours = [x for x in servers if x.value.get("ip", nbt.string("")).value.lower() == ip.lower()]
    rest = [x for x in servers if x not in ours]
    entry = ours[0] if ours else nbt.Tag(nbt.COMPOUND, {})
    entry.value["name"] = nbt.string((VERIFIED_PREFIX if verified else "") + server["name"])
    entry.value["ip"] = nbt.string(ip)
    new = [entry] + rest
    root = nbt.Tag(nbt.COMPOUND, {"servers": nbt.Tag(nbt.LIST, new, nbt.COMPOUND)})
    data = nbt.dumps(root)
    if path.exists() and path.read_bytes() == data:
        return False
    path.write_bytes(data)
    return True


# --------------------------------------------------------------------------- Freunde & Discord
_MC_NAME = re.compile(r"^[A-Za-z0-9_]{3,16}$")
_DISCORD_ID = re.compile(r"^\d{17,20}$")
_INVITE = re.compile(r"^https://(discord\.gg/|discord\.com/invite/)[A-Za-z0-9-]+/?$")


def add_friend(cfg: Config, mc: str, discord_id: str = "", note: str = "") -> None:
    mc, discord_id, note = mc.strip(), discord_id.strip(), note.strip()[:60]
    if not _MC_NAME.match(mc):
        raise ValueError("Minecraft-Name: 3-16 Zeichen, nur Buchstaben, Zahlen und _.")
    if discord_id and not _DISCORD_ID.match(discord_id):
        raise ValueError("Discord-ID: 17-20 Ziffern (Discord: Entwicklermodus an, Rechtsklick > ID kopieren).")
    if any(f["mc"].lower() == mc.lower() for f in cfg.friends):
        raise ValueError(f"{mc} ist schon in der Liste.")
    cfg.friends.append({"mc": mc, "discord_id": discord_id, "note": note})
    cfg.friends.sort(key=lambda f: f["mc"].lower())
    cfg.save()


def remove_friend(cfg: Config, mc: str) -> None:
    cfg.friends = [f for f in cfg.friends if f["mc"] != mc]
    cfg.save()


def discord_profile_url(discord_id: str) -> str:
    """Deep-Link: oeffnet das Discord-Profil (bzw. die Direktnachricht) im Desktop-Programm."""
    if not _DISCORD_ID.match(discord_id):
        raise ValueError("Ungueltige Discord-ID.")
    return f"discord://-/users/{discord_id}"


def valid_invite(url: str) -> bool:
    return bool(_INVITE.match(url.strip()))


# --------------------------------------------------------------------------- Mod-Katalog
@dataclass(frozen=True)
class CatalogMod:
    slug: str
    name: str
    category: str
    desc: str
    default: bool = True


CATEGORIES = ["Performance", "PvP & HUD", "Utility", "Kosmetik"]

CATALOG = [
    CatalogMod("sodium", "Sodium", "Performance", "Moderne Render-Engine, deutlich mehr FPS"),
    CatalogMod("lithium", "Lithium", "Performance", "Optimiert Spiellogik und Ticks"),
    CatalogMod("ferrite-core", "FerriteCore", "Performance", "Weniger RAM-Verbrauch"),
    CatalogMod("entityculling", "Entity Culling", "Performance", "Rendert nur sichtbare Entities"),
    CatalogMod("immediatelyfast", "ImmediatelyFast", "Performance", "Schnelleres HUD- und GUI-Rendering"),
    CatalogMod("sodium-extra", "Sodium Extra", "Performance", "Mehr Grafikoptionen (Partikel, Feuer, ...)"),
    CatalogMod("dynamic-fps", "Dynamic FPS", "Performance", "Spart Leistung, wenn das Fenster im Hintergrund ist"),
    CatalogMod("zoomify", "Zoomify", "PvP & HUD", "Zoom-Taste (Standard: C)"),
    CatalogMod("appleskin", "AppleSkin", "PvP & HUD", "Hunger- und Saettigungs-Vorschau"),
    CatalogMod("xaeros-minimap", "Xaero's Minimap", "PvP & HUD", "Mini-Map mit Wegpunkten"),
    CatalogMod("modmenu", "Mod Menu", "Utility", "Liste und Konfiguration aller Mods"),
    CatalogMod("mouse-tweaks", "Mouse Tweaks", "Utility", "Komfortables Inventar-Handling"),
    CatalogMod("no-chat-reports", "No Chat Reports", "Utility", "Keine signierten Chat-Nachrichten"),
    CatalogMod("inventory-profiles-next", "Inventory Profiles Next", "Utility", "Inventar sortieren", False),
    CatalogMod("skin-layers-3d", "3D Skin Layers", "Kosmetik", "Skin-Layer in 3D"),
    CatalogMod("not-enough-animations", "Not Enough Animations", "Kosmetik", "Fluessigere Spieler-Animationen", False),
    CatalogMod("iris", "Iris Shaders", "Kosmetik", "Shader-Unterstuetzung", False),
]


# --------------------------------------------------------------------------- Login
def _call(fn, **values):
    """Ruft fn nur mit den Parametern auf, die es wirklich kennt (versionsfest)."""
    params = inspect.signature(fn).parameters
    return fn(**{k: v for k, v in values.items() if k in params})


def begin_login(client_id: str):
    return mll.microsoft_account.get_secure_login_data(client_id, REDIRECT_URI)


_PAGE = ("<html><body style='background:#0B1A2E;color:#F4F1E8;font-family:Georgia;"
         "text-align:center;padding-top:20vh'><h1 style='color:#F2B84B'>Legenden Insel</h1>"
         "<p>Login abgeschlossen. Du kannst dieses Fenster schliessen.</p></body></html>")


class _Handler(http.server.BaseHTTPRequestHandler):
    result: str | None = None

    def do_GET(self):  # noqa: N802
        if "code=" in self.path or "error=" in self.path:
            _Handler.result = f"{REDIRECT_URI}{self.path}"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(_PAGE.encode("utf-8"))

    def log_message(self, *args):  # still sein
        pass


_cancel = threading.Event()
_login_lock = threading.Lock()


def cancel_login() -> None:
    """Bricht einen laufenden Login ab und gibt den Port wieder frei."""
    _cancel.set()


def wait_for_redirect(timeout: int = 240) -> str:
    if not _login_lock.acquire(blocking=False):
        raise RuntimeError("Es laeuft bereits ein Login.")
    try:
        _cancel.clear()
        _Handler.result = None
        try:
            server = http.server.HTTPServer(("127.0.0.1", REDIRECT_PORT), _Handler)
        except OSError as e:
            raise RuntimeError(f"Port {REDIRECT_PORT} ist belegt (anderes Programm?): {e}") from e
        server.timeout = 0.5
        end = time.time() + timeout
        try:
            while _Handler.result is None and not _cancel.is_set() and time.time() < end:
                server.handle_request()
        finally:
            server.server_close()
        if _cancel.is_set():
            raise RuntimeError("Login abgebrochen.")
        if _Handler.result is None:
            raise RuntimeError("Zeitueberschreitung beim Microsoft-Login.")
        return _Handler.result
    finally:
        _login_lock.release()


def finish_login(client_id: str, redirected_url: str, state: str, verifier: str) -> dict:
    if "error=" in redirected_url:
        qs = parse_qs(urlparse(redirected_url).query)
        desc = (qs.get("error_description") or qs.get("error") or ["unbekannt"])[0]
        raise RuntimeError(explain_error(RuntimeError(desc)) if "AADSTS" in desc.upper()
                           else f"Microsoft hat den Login abgelehnt: {desc}")
    code = mll.microsoft_account.parse_auth_code_url(redirected_url, state)
    return _call(mll.microsoft_account.complete_login, client_id=client_id, client_secret=None,
                 redirect_uri=REDIRECT_URI, auth_code=code, code_verifier=verifier)


def store_account(cfg: Config, data: dict) -> None:
    cfg.account = {"name": data["name"], "uuid": data["id"], "refresh_token": data["refresh_token"]}
    cfg.save()


def valid_offline_name(name: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_]{3,16}", name or ""))


def offline_uuid(name: str) -> str:
    """Gleiche UUID wie Minecraft sie fuer Offline-Spieler bildet."""
    import hashlib
    h = bytearray(hashlib.md5(("OfflinePlayer:" + name).encode("utf-8")).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return h.hex()


def store_offline_account(cfg: Config, name: str) -> None:
    if not valid_offline_name(name):
        raise ValueError("Name: 3-16 Zeichen, nur Buchstaben, Zahlen und _")
    cfg.account = {"name": name, "uuid": offline_uuid(name), "offline": True}
    cfg.save()


def has_account(cfg: Config) -> bool:
    return bool(cfg.account.get("refresh_token") or cfg.account.get("offline"))


def refresh_account(cfg: Config) -> dict:
    if cfg.account.get("offline"):
        return {"name": cfg.account["name"], "id": cfg.account["uuid"], "access_token": "0"}
    token = cfg.account.get("refresh_token")
    if not token:
        raise RuntimeError("Nicht angemeldet.")
    try:
        data = _call(mll.microsoft_account.complete_refresh, client_id=cfg.client_id,
                     client_secret=None, redirect_uri=REDIRECT_URI, refresh_token=token)
    except Exception as e:  # abgelaufen, kein Minecraft-Konto, ...
        raise RuntimeError(f"Anmeldung fehlgeschlagen: {explain_error(e)}") from e
    store_account(cfg, data)
    return data


# --------------------------------------------------------------------------- Installation
def make_callback(on_status: Log, on_progress: Progress) -> dict:
    state = {"max": 1}
    return {
        "setStatus": lambda t: on_status(str(t)),
        "setMax": lambda m: state.__setitem__("max", max(1, int(m))),
        "setProgress": lambda v: on_progress(min(1.0, int(v) / state["max"])),
    }


def _ver_key(version_id: str) -> tuple:
    """fabric-loader-0.15.11-1.20.1 -> (0, 15, 11) zum Sortieren."""
    m = re.match(r"fabric-loader-([\d.]+)-", version_id)
    return tuple(int(x) for x in m.group(1).split(".") if x.isdigit()) if m else ()


def find_fabric_id(mcv: str | None = None) -> str | None:
    """Neueste installierte Fabric-Version fuer die Minecraft-Version (oder None)."""
    mcv = mcv or MC_VERSION
    mc = str(game_dir())
    ids = [v["id"] for v in mll.utils.get_installed_versions(mc)
           if v["id"].startswith("fabric-loader-") and v["id"].endswith("-" + mcv)]
    return max(ids, key=_ver_key) if ids else None


def ensure_installed(cb: dict, log: Log = lambda _t: None, mcv: str | None = None) -> str:
    mcv = mcv or MC_VERSION
    mc = str(game_dir())
    try:
        mll.install.install_minecraft_version(mcv, mc, callback=cb)
        if find_fabric_id(mcv) is None:
            kwargs = {"callback": cb}
            # Der Fabric-Installer ist ein Java-Programm: ohne System-Java Mojangs Java dafuer nutzen
            if "java" in inspect.signature(mll.fabric.install_fabric).parameters:
                kwargs["java"] = java_executable(cb, log, mcv)
            mll.fabric.install_fabric(mcv, mc, **kwargs)
    except requests.RequestException as e:
        # Offline: eine bereits fertige Installation reicht zum Spielen.
        if find_fabric_id(mcv) is None:
            raise RuntimeError("Minecraft/Fabric sind noch nicht installiert und es gibt keine "
                               f"Internetverbindung ({e.__class__.__name__}).") from e
        log("  Offline - nutze die bereits installierte Version.")
    fid = find_fabric_id(mcv)
    if fid is None:
        raise RuntimeError("Fabric konnte nicht installiert werden.")
    return fid


def _java_major(exe: str) -> int | None:
    try:
        out = subprocess.run([exe, "-version"], capture_output=True, text=True, timeout=20,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r'version "(\d+)(?:\.(\d+))?', out.stderr + out.stdout)
    if not m:
        return None
    major = int(m.group(1))
    return int(m.group(2) or 0) if major == 1 else major  # "1.8.0" -> 8


def java_executable(cb: dict, log: Log = lambda _t: None, mcv: str | None = None) -> str:
    """Mojangs mitgeliefertes Java (wird bei Bedarf geladen), sonst ein System-Java >= 17."""
    mc = str(game_dir())
    try:
        info = mll.runtime.get_version_runtime_information(mcv or MC_VERSION, mc)
    except Exception:  # noqa: BLE001
        info = None
    if info:
        name = info["name"]
        exe = mll.runtime.get_executable_path(name, mc)
        if not exe:
            try:
                mll.runtime.install_jvm_runtime(name, mc, callback=cb)
            except Exception as e:  # noqa: BLE001
                log(f"  Java-Runtime konnte nicht geladen werden ({e.__class__.__name__}) - suche System-Java.")
            exe = mll.runtime.get_executable_path(name, mc)
        if exe and Path(exe).exists():
            return exe
        # Runtime unvollstaendig (z.B. Download unterbrochen): Ordner loeschen und neu laden
        shutil.rmtree(Path(mc) / "runtime" / name, ignore_errors=True)
        try:
            mll.runtime.install_jvm_runtime(name, mc, callback=cb)
        except Exception as e:  # noqa: BLE001
            log(f"  Java-Neuinstallation fehlgeschlagen ({e.__class__.__name__}).")
        exe = mll.runtime.get_executable_path(name, mc)
        if exe and Path(exe).exists():
            return exe
    system_java = shutil.which("java")
    if system_java:
        major = _java_major(system_java)
        if major is not None and major >= 17:
            return system_java
        raise RuntimeError(f"Das gefundene Java ist Version {major or '?'}, benoetigt wird Java 17 oder neuer "
                           "(https://adoptium.net).")
    raise RuntimeError("Java 17 wurde nicht gefunden und konnte nicht geladen werden "
                       "(Internet? sonst https://adoptium.net installieren).")


# --------------------------------------------------------------------------- Mods
def _get(path: str, **params):
    return requests.get(MODRINTH + path, params=params, headers=HEADERS, timeout=25)


def latest_version(project: str, mcv: str | None = None) -> dict | None:
    r = _get(f"/project/{project}/version", loaders=json.dumps(["fabric"]),
             game_versions=json.dumps([mcv or MC_VERSION]))
    if r.status_code == 404:
        return None
    r.raise_for_status()
    versions = r.json()
    releases = [v for v in versions if v.get("version_type") == "release"]
    pool = releases or versions
    return pool[0] if pool else None


def _resolve(project: str, found: dict, log: Log, mcv: str | None = None) -> None:
    ver = latest_version(project, mcv)
    if ver is None:
        log(f"  ! '{project}' gibt es nicht fuer {mcv or MC_VERSION}/Fabric - uebersprungen")
        return
    pid = ver["project_id"]
    if pid in found:
        return
    found[pid] = ver
    for dep in ver.get("dependencies", []):
        dpid = dep.get("project_id")
        if dep.get("dependency_type") == "required" and dpid and dpid not in found:
            _resolve(dpid, found, log, mcv)


def _sha1(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _download(url: str, target: Path, sha1: str | None) -> None:
    tmp = target.with_suffix(target.suffix + ".part")
    with requests.get(url, headers=HEADERS, stream=True, timeout=60) as r:
        r.raise_for_status()
        with tmp.open("wb") as f:
            for chunk in r.iter_content(1 << 16):
                f.write(chunk)
    if sha1 and _sha1(tmp) != sha1:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"Pruefsumme stimmt nicht: {target.name}")
    tmp.replace(target)


def bundled_dir() -> Path:
    """Ordner mit der in die exe eingebauten Mod (PyInstaller entpackt sie nach _MEIPASS)."""
    base = getattr(sys, "_MEIPASS", None)
    return (Path(base) if base else app_root() / "launcher") / "bundled"


def _own_mod_jar() -> Path | None:
    """Die passende Legenden-Insel-Mod. Es darf nur EINE Version geladen werden, sonst bricht Fabric
    wegen doppelter Mod-ID ab. Als fertige exe zaehlt nur die eingebaute Mod (plus local_mods), damit
    alte Dateien aus dem Downloads-Ordner nie dazwischenfunken."""
    root = app_root()
    if getattr(sys, "frozen", False):
        folders = [bundled_dir(), root / "local_mods"]
    else:
        folders = [root / "mod26" / "build" / "libs", root / "local_mods", root, update_dir()]
    found: list[Path] = []
    for folder in folders:
        found += [p for p in folder.glob("legendeninsel-*.jar")
                  if not p.name.endswith(("-sources.jar", "-dev.jar"))]
    return max(found, key=lambda p: p.stat().st_mtime) if found else None


def _copy_local_mods(state: dict, mods_dir: Path, log: Log, mcv: str | None = None) -> None:
    for name in state.get("_local", []):
        (mods_dir / name).unlink(missing_ok=True)
    for stale in mods_dir.glob("legendeninsel-*.jar"):  # Altlasten aus frueheren Versionen
        stale.unlink(missing_ok=True)
    own = _own_mod_jar() if (mcv or MC_VERSION) == MC_VERSION else None
    if (mcv or MC_VERSION) != MC_VERSION:
        log(f"  Hinweis: Die Legenden-Insel-Mod gibt es nur fuer Minecraft {MC_VERSION} - "
            f"in {mcv} laeuft Minecraft mit Fabric und deinen Mods, aber ohne unsere HUD/Kosmetik.")
    sources = [own] if own else []
    for p in (app_root() / "local_mods").glob("*.jar"):
        if not p.name.startswith("legendeninsel-"):
            sources.append(p)
    copied = []
    for p in sources:
        shutil.copy2(p, mods_dir / p.name)
        copied.append(p.name)
        log(f"  + lokale Mod: {p.name}")
    state["_local"] = copied
    if own is None and (mcv or MC_VERSION) == MC_VERSION:
        log("  Hinweis: Die Legenden-Insel-HUD-Mod ist noch nicht gebaut (siehe README, Schritt 3).")


def _write_state(state_file: Path, state: dict) -> None:
    state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")


def _resolve_curseforge(cfg: "Config", slug: str, found: dict, log: Log, mcv: str | None = None) -> None:
    """Mods aus dem CurseForge-Reiter (Eintrag 'cf:<id>'). Ohne Schluessel wird nur uebersprungen."""
    import curseforge
    curseforge.KEY = cfg.eff_cf_key
    if not curseforge.has_key():
        log(f"  ! CurseForge-Mod {slug[3:]} uebersprungen - kein CurseForge-Schluessel (Einstellungen).")
        return
    try:
        curseforge.resolve(int(slug[3:]), found, log, mcv)
    except curseforge.NoKey:
        log("  ! CurseForge hat den Schluessel abgelehnt - CurseForge-Mods uebersprungen.")
    except (ValueError, KeyError) as e:
        log(f"  ! CurseForge-Mod {slug} nicht lesbar ({e.__class__.__name__})")


def jar_mod_id(jar: Path) -> str | None:
    """Mod-ID aus fabric.mod.json einer Jar-Datei (None, wenn keine Fabric-Mod)."""
    import zipfile
    try:
        with zipfile.ZipFile(jar) as z:
            return str(json.loads(z.read("fabric.mod.json").decode("utf-8-sig")).get("id") or "") or None
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return None


def dedupe_jars(mods_dir: Path, prefer_remove: set[str], log: Log) -> None:
    """Dieselbe Mod darf nur einmal im Ordner liegen (sonst bricht Fabric ab). Bei Doppelten fliegt zuerst die
    CurseForge-Kopie raus (prefer_remove), sonst bleibt die neueste Datei."""
    by_id: dict[str, list[Path]] = {}
    for jar in mods_dir.glob("*.jar"):
        mid = jar_mod_id(jar)
        if mid:
            by_id.setdefault(mid, []).append(jar)
    for mid, jars in by_id.items():
        if len(jars) < 2:
            continue
        keep = [j for j in jars if j.name not in prefer_remove] or jars
        keep = [max(keep, key=lambda j: j.stat().st_mtime)]
        for j in jars:
            if j not in keep:
                log(f"  - doppelte Mod '{mid}': {j.name} entfernt")
                j.unlink(missing_ok=True)


def sync_mods(cfg: Config, log: Log, progress: Progress) -> None:
    pr = cfg.profile
    mcv = mc_of(pr)
    mods_dir = profile_dir(pr) / "mods"
    mods_dir.mkdir(exist_ok=True)
    state_file = data_dir() / ("mods_state.json" if pr["id"] == "default" else f"mods_state_{pr['id']}.json")
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}

    wanted = ["fabric-api"] + [m.slug for m in CATALOG if cfg.mods.get(m.slug, m.default)]
    for slug in [m.get("slug") for m in pr.get("extra_mods", [])]:   # im Mod-Browser hinzugefuegt
        if slug and slug not in wanted:
            wanted.append(slug)
    hours = int(cfg.mod_check_hours)
    installed = [fn for k, fn in state.items() if not k.startswith("_")]
    if (hours > 0 and installed and state.get("_wanted") == wanted and state.get("_mc", MC_VERSION) == mcv
            and time.time() - state.get("_checked", 0) < hours * 3600
            and all((mods_dir / fn).exists() for fn in installed)):
        log(f"  Mods sind aktuell (Pruefung nur alle {hours} h, spart Daten).")
        _copy_local_mods(state, mods_dir, log, mcv)
        _write_state(state_file, state)
        _require_fabric_api(mods_dir)
        return

    found: dict[str, dict] = {}
    try:
        for i, slug in enumerate(wanted):
            progress(0.3 * i / len(wanted))
            if slug.startswith("cf:"):
                _resolve_curseforge(cfg, slug, found, log, mcv)
            else:
                _resolve(slug, found, log, mcv)
    except requests.RequestException as e:
        log(f"  Modrinth nicht erreichbar ({e.__class__.__name__}) - nutze bereits installierte Mods.")
        _copy_local_mods(state, mods_dir, log, mcv)
        _write_state(state_file, state)
        _require_fabric_api(mods_dir)
        return

    new_state: dict = {"_local": state.get("_local", []), "_wanted": wanted, "_mc": mcv, "_checked": time.time()}
    items = list(found.items())
    for i, (pid, ver) in enumerate(items):
        f = next((x for x in ver["files"] if x.get("primary")), ver["files"][0])
        target = mods_dir / f["filename"]
        sha1 = f.get("hashes", {}).get("sha1")
        try:
            if not (target.exists() and (sha1 is None or _sha1(target) == sha1)):
                log(f"  v {f['filename']}")
                _download(f["url"], target, sha1)
            new_state[pid] = f["filename"]
        except (requests.RequestException, RuntimeError, OSError) as e:
            # Eine fehlgeschlagene Mod soll den Start nicht verhindern; alte Version bleibt erhalten.
            log(f"  ! {f['filename']} konnte nicht geladen werden ({e.__class__.__name__}: {e})")
            new_state["_checked"] = 0  # naechstes Mal erneut versuchen
            old = state.get(pid)
            if old and (mods_dir / old).exists():
                new_state[pid] = old
        progress(0.3 + 0.7 * (i + 1) / len(items))

    for pid, fn in state.items():
        if not pid.startswith("_") and new_state.get(pid) != fn:
            (mods_dir / fn).unlink(missing_ok=True)

    _copy_local_mods(new_state, mods_dir, log, mcv)
    dedupe_jars(mods_dir, {fn for k, fn in new_state.items() if k.startswith("cf:")}, log)
    _write_state(state_file, new_state)
    _require_fabric_api(mods_dir)


def _require_fabric_api(mods_dir: Path) -> None:
    if not list(mods_dir.glob("fabric-api-*.jar")):
        raise RuntimeError("Fabric API fehlt (Download fehlgeschlagen?). Ohne sie startet Fabric nicht - "
                           "bitte Internetverbindung pruefen und erneut starten.")


# --------------------------------------------------------------------------- Start
def launch(cfg: Config, account: dict, version_id: str, java_exe: str, join: str | None = None) -> subprocess.Popen:
    mc = str(game_dir())
    instance = str(profile_dir(cfg.profile))
    ram = max(2, int(cfg.ram_gb))
    extra = cfg.java_args.split() if cfg.java_args.strip() else []
    options = {
        "username": account["name"],
        "uuid": account["id"],
        "token": account["access_token"],
        "executablePath": java_exe,
        "launcherName": "LegendenInsel",
        "launcherVersion": "0.1",
        "gameDirectory": instance,
        "jvmArguments": [f"-Xmx{ram}G", f"-Xms{min(ram, 2)}G", "-XX:+UseG1GC",
                         "-XX:MaxGCPauseMillis=50", *extra],
    }
    if not Path(java_exe).exists() and not shutil.which(java_exe):
        raise RuntimeError(f"Java-Programm fehlt: {java_exe} - bitte erneut auf Spielen klicken "
                           "(es wird dann neu geladen).")
    Path(instance).mkdir(parents=True, exist_ok=True)
    cmd = mll.command.get_minecraft_command(version_id, mc, options)
    if join and re.fullmatch(r"[A-Za-z0-9.\-]{1,100}(:\d{1,5})?", join):   # direkt auf einen Server verbinden
        cmd += ["--quickPlayMultiplayer", join]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.Popen(cmd, cwd=instance, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", creationflags=flags)


# --------------------------------------------------------------------------- Bedrock (Geyser)
_RAKNET_MAGIC = bytes.fromhex("00ffff00fefefefefdfdfdfd12345678")


def bedrock_status(host: str | None = None, port: int | None = None, timeout: float = 3.0) -> dict:
    """Fragt per RakNet-Ping (UDP), ob ein Bedrock-Server (Geyser) erreichbar ist.

    Liefert {"online": bool, "motd": str, "version": str, "players": int, "max": int}."""
    import socket
    import struct
    host = host or BEDROCK_SERVER["host"]
    port = port or BEDROCK_SERVER["port"]
    ping = b"\x01" + struct.pack(">q", int(time.time() * 1000) & 0x7FFFFFFF) + _RAKNET_MAGIC + os.urandom(8)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.sendto(ping, (host, int(port)))
        data, _ = s.recvfrom(2048)
    except (OSError, socket.timeout):
        return {"online": False, "motd": "", "version": "", "players": 0, "max": 0}
    finally:
        s.close()
    if len(data) < 35 or data[0] != 0x1C:
        return {"online": False, "motd": "", "version": "", "players": 0, "max": 0}
    n = struct.unpack(">H", data[33:35])[0]
    parts = data[35:35 + n].decode("utf-8", "replace").split(";")
    def part(i, default=""):
        return parts[i] if i < len(parts) else default
    def num(i):
        try:
            return int(part(i, "0"))
        except ValueError:
            return 0
    return {"online": True, "motd": part(1), "version": part(3), "players": num(4), "max": num(5)}


# --------------------------------------------------------------------------- Absturz-Analyse
CRASH_RULES = [
    ("outofmemoryerror", "Minecraft hat nicht genug Arbeitsspeicher",
     "Erhoehe den Arbeitsspeicher in den Einstellungen (Regler 'RAM') oder schliesse andere Programme."),
    ("could not reserve enough space", "Zu viel Arbeitsspeicher eingestellt",
     "Der eingestellte RAM ist groesser als dein PC frei hat. Senke ihn in den Einstellungen."),
    ("unsupportedclassversionerror", "Falsche Java-Version",
     "Das Spiel braucht eine neuere Java-Version. Loesche im Launcher-Ordner 'runtime' und starte neu, "
     "der Launcher laedt das passende Java dann selbst."),
    ("invalidinjectionexception", "Eine Mod passt nicht zu dieser Minecraft-Version",
     "Mod-Konflikt: Schalte im Reiter Mods eigene Zusatz-Mods aus und starte erneut."),
    ("mixin apply failed", "Eine Mod passt nicht zu dieser Minecraft-Version",
     "Mod-Konflikt: Schalte im Reiter Mods eigene Zusatz-Mods aus und starte erneut."),
    ("mixintransformererror", "Eine Mod passt nicht zu dieser Minecraft-Version",
     "Mod-Konflikt: Schalte im Reiter Mods eigene Zusatz-Mods aus und starte erneut."),
    ("incompatible mod set", "Mods passen nicht zusammen oder es fehlt eine Mod",
     "Pruefe im Reiter Mods, ob Fabric API aktiv ist, und lass den Launcher die Mods neu synchronisieren."),
    ("missing or unsupported mandatory dependencies", "Es fehlt eine benoetigte Mod",
     "Meist fehlt die Fabric API. Starte den Launcher mit Internet, damit er sie laden kann."),
    ("pixel format not supported", "Grafikproblem (OpenGL)",
     "Aktualisiere den Grafiktreiber deiner Grafikkarte (NVIDIA, AMD oder Intel)."),
    ("glfw error", "Grafikproblem (OpenGL)",
     "Aktualisiere den Grafiktreiber deiner Grafikkarte. Bei Notebooks: Spiel mit der starken Grafikkarte starten."),
    ("opengl", "Grafikproblem (OpenGL)",
     "Aktualisiere den Grafiktreiber deiner Grafikkarte (NVIDIA, AMD oder Intel)."),
    ("failed to download", "Download fehlgeschlagen", "Pruefe deine Internetverbindung und starte erneut."),
    ("unknownhostexception", "Keine Verbindung zum Server",
     "Pruefe deine Internetverbindung und die Server-Adresse."),
    ("bad packet id", "Server und Client passen nicht zusammen",
     "Du spielst mit einer anderen Minecraft-Version als der Server. Aktualisiere den Launcher."),
    ("outdated server", "Server ist aelter als dein Client",
     "Der Server muss auf die gleiche Minecraft-Version aktualisiert werden."),
    ("outdated client", "Dein Client ist aelter als der Server", "Aktualisiere den Launcher auf die neueste Version."),
    ("access violation", "Absturz im Treiber oder in Java",
     "Aktualisiere den Grafiktreiber. Hilft das nicht, setze in den Einstellungen die Stufe 'sparsam'."),
    ("exception in thread \"main\"", "Minecraft konnte nicht starten",
     "Sieh dir die letzten Zeilen des Protokolls an oder schick sie dem Team."),
]


def find_crash_report(instance: Path, since: float) -> Path | None:
    """Neuester Absturzbericht (crash-reports/*.txt oder hs_err_pid*.log), der nach 'since' entstand."""
    cands = list((instance / "crash-reports").glob("*.txt")) + list(instance.glob("hs_err_pid*.log"))
    cands = [p for p in cands if p.stat().st_mtime >= since - 5]
    return max(cands, key=lambda p: p.stat().st_mtime) if cands else None


def analyze_crash(text: str, exit_code: int | None = None) -> list[dict]:
    """Erkennt typische Absturzursachen in Protokoll/Absturzbericht. Liefert [{title, advice}]."""
    low = text.lower()
    out: list[dict] = []
    seen = set()
    for needle, title, advice in CRASH_RULES:
        if needle in low and title not in seen:
            seen.add(title)
            out.append({"title": title, "advice": advice})
    if not out:
        out.append({"title": "Ursache nicht eindeutig erkannt" + (f" (Code {exit_code})" if exit_code else ""),
                    "advice": "Starte den Launcher neu. Bleibt das Problem, schick das Protokoll dem Team "
                              "(Einstellungen > Protokoll oeffnen)."})
    return out[:3]


# Welche Rueckmeldung zu welchem automatischen Fix gehoert (Schluessel = Titel aus CRASH_RULES)
CRASH_FIXES = {
    "Minecraft hat nicht genug Arbeitsspeicher": "ram_up",
    "Zu viel Arbeitsspeicher eingestellt": "ram_down",
    "Falsche Java-Version": "java_reset",
    "Eine Mod passt nicht zu dieser Minecraft-Version": "extras_off",
    "Mods passen nicht zusammen oder es fehlt eine Mod": "mods_resync",
    "Es fehlt eine benoetigte Mod": "mods_resync",
}
_CORE_MODS = {"legendeninsel", "fabric-api", "fabricloader", "minecraft", "java", "fabric"}
_IGNORE_PKG = ("net.minecraft", "java.", "javax.", "jdk.", "sun.", "com.mojang", "net.fabricmc", "org.spongepowered",
               "io.netty", "org.lwjgl", "com.google", "org.apache", "it.unimi", "org.slf4j", "org.objectweb", "com.sun",
               "net.neoforged", "org.quiltmc", "com.llamalad7")


def mod_index(mods_dir: Path) -> list[dict]:
    """Alle Mod-Jars im Ordner: {id, name, file, pkgs} (aus fabric.mod.json und den Klassenpfaden)."""
    import zipfile
    out = []
    for jar in sorted(mods_dir.glob("*.jar")):
        try:
            with zipfile.ZipFile(jar) as z:
                meta = json.loads(z.read("fabric.mod.json").decode("utf-8-sig"))
                pkgs = {"/".join(n.split("/")[:3]).replace("/", ".") for n in z.namelist()
                        if n.endswith(".class") and n.count("/") >= 2}
            out.append({"id": str(meta.get("id", "")), "name": str(meta.get("name") or meta.get("id", "")),
                        "file": jar.name, "pkgs": pkgs})
        except (OSError, KeyError, ValueError, zipfile.BadZipFile):
            continue
    return out


def find_suspects(text: str, mods_dir: Path) -> list[dict]:
    """Sucht die Mods, die am Absturz schuld sein koennten. Liefert [{id, name, file, reason}] (wahrscheinlichste zuerst)."""
    idx = mod_index(mods_dir) if mods_dir.is_dir() else []
    by_id = {m["id"].lower(): m for m in idx}
    found: dict[str, dict] = {}

    def add(mid: str, reason: str, name: str = ""):
        key = (mid or "").lower()
        if not key or key in ("minecraft", "java", "unknown"):
            return
        m = by_id.get(key)
        if key not in found:
            found[key] = {"id": m["id"] if m else mid, "name": (m["name"] if m else name) or mid,
                          "file": m["file"] if m else "", "reason": reason}

    for m in re.finditer(r"Suspected Mods?:\s*([^\n]+)", text):
        if m.group(1).strip().lower().startswith("none"):
            continue
        for part in re.finditer(r"([^,()]+?)\s*\(([\w.-]+)\)", m.group(1)):
            add(part.group(2), "Der Absturzbericht nennt sie als Verdaechtige.", part.group(1).strip())
    for m in re.finditer(r"Mod '([^']+)' \(([\w.-]+)\)[^\n]*?(requires|conflicts|breaks|is incompatible|"
                         r"depends|failed|could not)", text, re.I):
        add(m.group(2), "Der Mod-Lader meldet ein Problem mit dieser Mod (fehlende oder unpassende Abhaengigkeit).",
            m.group(1))
    for m in re.finditer(r"([\w.-]+)\.mixins?\.json", text):
        if re.search(r"(apply failed|InvalidInjection|Mixin transformation|MixinTransformerError)", text):
            add(m.group(1).split(".")[0], "Eine ihrer Mixin-Aenderungen passt nicht zu dieser Minecraft-Version.")
    pkg_hits: list[str] = []
    for m in re.finditer(r"^\s+at ([\w.$]+)\.[\w$<>]+\(", text, re.M):
        cls = m.group(1)
        if cls.startswith(_IGNORE_PKG):
            continue
        pkg_hits.append(cls)
    for cls in pkg_hits[:40]:
        key3 = ".".join(cls.split(".")[:3])
        for mod in idx:
            if key3 in mod["pkgs"] and mod["id"]:
                add(mod["id"], "Sie kommt im Fehlerprotokoll direkt vor dem Absturz vor.")
                break
        if len(found) >= 3:
            break
    return list(found.values())[:3]


def apply_fixes(cfg: Config, fixes: list[str], suspects: list[dict]) -> list[str]:
    """Behebt, was sich automatisch beheben laesst. Gibt verstaendliche Meldungen zurueck."""
    msgs: list[str] = []
    pr = cfg.profile
    slugs = {m.slug for m in CATALOG}
    for sus in suspects:
        mid = sus["id"].lower()
        if mid in _CORE_MODS:
            msgs.append(f"'{sus['name']}' gehoert zum Client und wird nicht ausgeschaltet - bitte dem Team melden.")
            continue
        cand = {mid, sus["name"].lower().replace(" ", "-")}
        hit = next((sl for sl in slugs if sl.lower() in cand), None)
        if hit:
            pr["mods"][hit] = False
            msgs.append(f"Mod '{sus['name']}' ausgeschaltet.")
            continue
        extra = [m for m in pr.get("extra_mods", []) if str(m.get("slug", "")).lower() in cand]
        if extra:
            pr["extra_mods"] = [m for m in pr["extra_mods"] if m not in extra]
            msgs.append(f"Zusatz-Mod '{sus['name']}' entfernt.")
            continue
        msgs.append(f"'{sus['name']}' kann ich nicht automatisch ausschalten (Datei: {sus['file'] or 'unbekannt'}).")
    for fx in dict.fromkeys(fixes):
        if fx == "ram_up":
            new = min(max(2, int(pr["ram_gb"]) + 2), max(2, total_ram_gb() - 2))
            if new > int(pr["ram_gb"]):
                pr["ram_gb"] = new
                msgs.append(f"Arbeitsspeicher auf {new} GB erhoeht.")
            else:
                msgs.append("Mehr Arbeitsspeicher geht nicht - dein PC hat nicht mehr frei. Schliesse andere Programme.")
        elif fx == "ram_down":
            new = max(2, min(int(pr["ram_gb"]), total_ram_gb() - 2))
            pr["ram_gb"] = new
            msgs.append(f"Arbeitsspeicher auf {new} GB gesenkt.")
        elif fx == "java_reset":
            try:
                mc = str(game_dir())
                info = mll.runtime.get_version_runtime_information(mc_of(pr), mc)
                if info:
                    shutil.rmtree(Path(mc) / "runtime" / info["name"], ignore_errors=True)
                    msgs.append("Java wird beim naechsten Start neu geladen.")
            except Exception:  # noqa: BLE001
                msgs.append("Java konnte nicht zurueckgesetzt werden.")
        elif fx == "extras_off" and pr.get("extra_mods"):
            pr["extra_mods"] = []
            msgs.append("Alle selbst hinzugefuegten Zusatz-Mods entfernt.")
        elif fx == "mods_resync":
            try:
                (data_dir() / ("mods_state.json" if pr["id"] == "default" else f"mods_state_{pr['id']}.json")).unlink()
            except OSError:
                pass
            msgs.append("Mods werden beim naechsten Start neu geprueft und geladen.")
    cfg.save()
    return msgs or ["Es gab nichts, was ich automatisch aendern konnte."]


def crash_summary(instance: Path, since: float, exit_code: int | None, log_text: str) -> dict:
    """Fasst Analyse, Verdaechtige und moegliche Fixes zusammen (fuer die Anzeige im Launcher)."""
    report = None
    try:
        report = find_crash_report(instance, since)
    except OSError:
        pass
    text = log_text
    if report is not None:
        try:
            text += "\n" + report.read_text(encoding="utf-8", errors="replace")[:200_000]
        except OSError:
            pass
    findings = analyze_crash(text, exit_code)
    try:
        suspects = find_suspects(text, instance / "mods")
    except Exception:  # noqa: BLE001
        suspects = []
    fixes = [CRASH_FIXES[f["title"]] for f in findings if f["title"] in CRASH_FIXES]
    return {"findings": findings, "suspects": suspects, "fixes": fixes, "report": str(report) if report else ""}


# --------------------------------------------------------------------------- Auto-Update
UPDATE_REPO = "jmatthiesen-stack/LG-client3"


def update_dir() -> Path:
    p = data_dir() / "updates"
    p.mkdir(parents=True, exist_ok=True)
    return p


def current_build() -> int:
    try:
        import buildinfo
        return int(buildinfo.BUILD)
    except Exception:  # noqa: BLE001
        return 0


def _update_identity() -> tuple[str, str]:
    """Build-Kanal und passender EXE-Assetname; die ChatGPT-Variante bleibt vom Hauptkanal getrennt."""
    try:
        import buildinfo
        channel = str(getattr(buildinfo, "CHANNEL", "official"))
        exe_name = str(getattr(buildinfo, "EXE_NAME", "LegendenInsel.exe"))
    except Exception:  # noqa: BLE001
        channel, exe_name = "official", "LegendenInsel.exe"
    if channel != "chatgpt":
        return "official", "LegendenInsel.exe"
    return "chatgpt", "LegendenInsel-ChatGPT.exe"


def check_update(timeout: float = 6.0) -> dict | None:
    """Findet nur Releases des eigenen Kanals, damit getrennte Builds einander nicht ersetzen."""
    channel, exe_name = _update_identity()
    try:
        if channel == "chatgpt":
            r = requests.get(f"https://api.github.com/repos/{UPDATE_REPO}/releases?per_page=100",
                             headers=HEADERS, timeout=timeout)
            r.raise_for_status()
            releases = r.json()
            matches = []
            for item in releases if isinstance(releases, list) else []:
                tag = str(item.get("tag_name", ""))
                match = re.fullmatch(r"chatgpt-build-(\d+)", tag)
                if match:
                    matches.append((int(match.group(1)), item))
            if not matches:
                return None
            num, rel = max(matches, key=lambda pair: pair[0])
        else:
            r = requests.get(f"https://api.github.com/repos/{UPDATE_REPO}/releases/latest", headers=HEADERS,
                             timeout=timeout)
            r.raise_for_status()
            rel = r.json()
            tag = str(rel.get("tag_name", ""))
            match = re.fullmatch(r"build-(\d+)", tag)
            if not match:
                return None
            num = int(match.group(1))
    except (requests.RequestException, ValueError, TypeError, KeyError) as e:
        append_log(f"[Updater] Update-Pruefung fehlgeschlagen: {type(e).__name__}: {e}")
        return None
    if num <= current_build():
        return None
    assets = {a["name"]: a["browser_download_url"] for a in rel.get("assets", [])
              if "name" in a and "browser_download_url" in a}
    if exe_name not in assets:
        return None
    return {"build": num, "tag": str(rel.get("tag_name", "")),
            "notes": str(rel.get("body") or "")[:400], "assets": assets, "exe_name": exe_name}


def _download_update(url: str, dest: Path, on_progress: Callable[[float], None] | None = None) -> None:
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, stream=True, timeout=30, headers=HEADERS) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length") or 0)
        done = 0
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(65536):
                f.write(chunk)
                done += len(chunk)
                if on_progress and total:
                    on_progress(done / total)
    tmp.replace(dest)


def _clean_env() -> dict:
    """Umgebung fuer den Neustart: ohne PyInstaller-Reste, sonst sucht die neue exe den alten Temp-Ordner
    ('Failed to load Python DLL') und der Neustart bricht mit einer Fehlermeldung ab."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("_PYI") and k != "_MEIPASS2"}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return env


def update_script(new: Path, cur: Path, log: Path | None = None) -> str:
    """Windows-Skript: protokolliert Ersetzen und Neustart des Launchers."""
    log_file = log or cur.parent / "legendeninsel-update.log"
    return (
        "@echo off\r\n"
        "setlocal\r\n"
        "set PYINSTALLER_RESET_ENVIRONMENT=1\r\n"
        "set _MEIPASS2=\r\n"
        f'set "LI_UPDATE_LOG={log_file}"\r\n'
        'echo [%date% %time%] Updateprozess gestartet.>>"%LI_UPDATE_LOG%"\r\n'
        "set /a n=0\r\n"
        ":wait\r\n"
        "ping 127.0.0.1 -n 2 >nul\r\n"
        f'move /y "{new}" "{cur}" >>"%LI_UPDATE_LOG%" 2>&1\r\n'
        "if not errorlevel 1 goto moved\r\n"
        "set /a n+=1\r\n"
        'echo [%date% %time%] EXE-Ersetzen fehlgeschlagen (Versuch %n%/60).>>"%LI_UPDATE_LOG%"\r\n'
        "if %n% lss 60 goto wait\r\n"
        'echo [%date% %time%] Update abgebrochen; alte EXE bleibt erhalten.>>"%LI_UPDATE_LOG%"\r\n'
        "exit /b 1\r\n"
        ":moved\r\n"
        f'echo [%date% %time%] Neue EXE installiert: "{cur}".>>"%LI_UPDATE_LOG%"\r\n'
        f'start "" /D "{cur.parent}" "{cur}"\r\n'
        "if errorlevel 1 goto start_failed\r\n"
        'echo [%date% %time%] Neustart angefordert.>>"%LI_UPDATE_LOG%"\r\n'
        'del "%~f0"\r\n'
        "exit /b 0\r\n"
        ":start_failed\r\n"
        'echo [%date% %time%] Neustart konnte nicht angefordert werden (Fehler %errorlevel%).>>"%LI_UPDATE_LOG%"\r\n'
        "exit /b 1\r\n")


def _looks_like_exe(path: Path) -> bool:
    try:
        with open(path, "rb") as f:
            return path.stat().st_size > 1_000_000 and f.read(2) == b"MZ"
    except OSError:
        return False


def apply_update(info: dict, on_progress: Callable[[float], None] | None = None,
                 on_stage: Callable[[str], None] | None = None) -> bool:
    """Laedt die neue Mod (sofort wirksam beim naechsten Spielstart) und - als Windows-Programm - den neuen
    Launcher. Liefert True, wenn der Launcher sich ersetzen und neu starten soll."""
    d = update_dir()
    bundled = getattr(sys, "frozen", False) and os.name == "nt"   # die exe bringt ihre Mod selbst mit
    for name, url in ([] if bundled else info["assets"].items()):
        if name.startswith("legendeninsel-") and name.endswith(".jar") and not name.endswith(("-sources.jar", "-dev.jar")):
            if on_stage:
                on_stage("Lade Mod ...")
            for old in d.glob("legendeninsel-*.jar"):
                old.unlink(missing_ok=True)
            _download_update(url, d / name)
    exe_name = info.get("exe_name", "LegendenInsel.exe")
    exe_url = info["assets"].get(exe_name)
    if exe_url and getattr(sys, "frozen", False) and os.name == "nt":
        append_log(f"[Updater] Build {info.get('build')} gefunden; lade {exe_name}.")
        if on_stage:
            on_stage("Lade Launcher ...")
        new = d / (Path(exe_name).stem + ".new.exe")
        _download_update(exe_url, new, on_progress)
        if not _looks_like_exe(new):
            new.unlink(missing_ok=True)
            raise RuntimeError("Die heruntergeladene Datei ist unvollstaendig - bitte spaeter erneut versuchen.")
        append_log(f"[Updater] Neue EXE geladen ({new.stat().st_size} Bytes).")
        if on_stage:
            on_stage("Installiere ...")
        cur = Path(sys.executable)
        bat = d / "update.bat"
        bat.write_text(update_script(new, cur, log_path()), encoding="utf-8")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
        worker = subprocess.Popen(["cmd", "/c", str(bat)], creationflags=flags, close_fds=True, env=_clean_env())
        append_log(f"[Updater] Neustartskript gestartet (Prozess {worker.pid}); EXE-Pfad: {cur}.")
        return True
    return False


# --------------------------------------------------------------------------- Fehlerbericht
REPORT_MAX = 6000


def sanitize_report(text: str) -> str:
    """Entfernt persoenliche Angaben (Benutzername im Pfad, Zugangstoken) aus einem Fehlerbericht."""
    text = re.sub(r"(?i)([A-Z]:[\\/]+Users[\\/]+)[^\\/\s\"']+", r"\1<benutzer>", text)
    text = re.sub(r"(/home/|/Users/)[^/\s]+", r"\1<benutzer>", text)
    text = re.sub(r"(?i)(--accessToken|--uuid|--username)\s+\S+", r"\1 <entfernt>", text)
    text = re.sub(r"(?i)(access_token|token)[\"']?\s*[:=]\s*[\"']?[\w.\-]{12,}", r"\1=<entfernt>", text)
    return text


def report_url(kind: str, detail: str, log_text: str = "") -> str:
    """Link, der auf GitHub ein fertig ausgefuelltes Fehler-Ticket oeffnet (ein Klick auf 'Submit')."""
    from urllib.parse import quote
    head = f"Build {current_build()} | Minecraft {MC_VERSION} | {sys.platform}"
    body = f"{head}\n\n**{kind}**\n```\n{sanitize_report(detail)[-1500:]}\n```\n"
    tail = sanitize_report(log_text)[-(REPORT_MAX - len(body) - 200):] if log_text else ""
    if tail:
        body += f"\n<details><summary>Protokoll</summary>\n\n```\n{tail}\n```\n</details>\n"
    title = f"Fehler: {sanitize_report(detail).strip().splitlines()[-1][:80] if detail.strip() else kind}"
    return (f"https://github.com/{UPDATE_REPO}/issues/new?labels=client-fehler"
            f"&title={quote(title)}&body={quote(body)}")


def open_report(kind: str, detail: str, log_text: str = "") -> str:
    """Oeffnet den Browser mit dem vorbereiteten Bericht; liefert den Link (falls der Browser nicht aufgeht)."""
    import webbrowser
    url = report_url(kind, detail, log_text)
    try:
        webbrowser.open(url)
    except Exception:  # noqa: BLE001
        pass
    return url


# --------------------------------------------------------------------------- Kopfbilder / Neustart
def head_file(name: str, size: int = 40) -> Path | None:
    """Minecraft-Kopf eines Spielers (zwischengespeichert). None, wenn nicht ladbar."""
    if not re.fullmatch(r"[A-Za-z0-9_]{1,16}", name or ""):
        return None
    folder = data_dir() / "heads"
    folder.mkdir(exist_ok=True)
    target = folder / f"{name.lower()}.png"
    if target.exists() and time.time() - target.stat().st_mtime < 7 * 86400:
        return target
    try:
        r = requests.get(f"https://mc-heads.net/avatar/{name}/{size}", headers=HEADERS, timeout=10)
        r.raise_for_status()
        if r.content.startswith(b"\x89PNG"):
            target.write_bytes(r.content)
    except requests.RequestException:
        pass
    return target if target.exists() else None


def restart_launcher() -> None:
    """Startet den Launcher neu (fuer Farbaenderungen). Der Aufrufer beendet danach das alte Fenster."""
    env = _clean_env()
    if getattr(sys, "frozen", False):
        cmd = [sys.executable]
    else:
        cmd = [sys.executable, str(Path(__file__).resolve().parent / "main.py")]
    subprocess.Popen(cmd, env=env, close_fds=True,
                     creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))


# --------------------------------------------------------------------------- Server-Status (Java)
def _varint(n: int) -> bytes:
    out = b""
    while True:
        b = n & 0x7F
        n >>= 7
        out += bytes([b | (0x80 if n else 0)])
        if not n:
            return out


def server_status(host: str | None = None, port: int = 25565, timeout: float = 4.0) -> dict:
    """Fragt den Java-Server per Server-List-Ping. {'online', 'players', 'max', 'motd', 'version'}."""
    import socket
    host = host or OFFICIAL_SERVER["ip"]
    try:
        with socket.create_connection((host, port), timeout=timeout) as s:
            s.settimeout(timeout)
            hb = host.encode()
            body = b"\x00" + _varint(767) + _varint(len(hb)) + hb + port.to_bytes(2, "big") + _varint(1)
            s.sendall(_varint(len(body)) + body + b"\x01\x00")

            def read_varint() -> int:
                n = shift = 0
                while True:
                    byte = s.recv(1)
                    if not byte:
                        raise OSError("zu frueh beendet")
                    n |= (byte[0] & 0x7F) << shift
                    shift += 7
                    if not byte[0] & 0x80:
                        return n

            read_varint()
            if read_varint() != 0:
                raise OSError("unerwartete Antwort")
            size = read_varint()
            data = b""
            while len(data) < size and len(data) < 1_000_000:
                chunk = s.recv(min(65536, size - len(data)))
                if not chunk:
                    break
                data += chunk
        info = json.loads(data.decode("utf-8", errors="replace"))
        motd = info.get("description", "")
        if isinstance(motd, dict):
            motd = motd.get("text", "") or "".join(e.get("text", "") for e in motd.get("extra", []))
        return {"online": True, "players": info.get("players", {}).get("online", 0),
                "max": info.get("players", {}).get("max", 0), "motd": re.sub(r"\u00a7.", "", str(motd)),
                "version": info.get("version", {}).get("name", "")}
    except (OSError, ValueError):
        return {"online": False, "players": 0, "max": 0, "motd": "", "version": ""}


# --------------------------------------------------------------------------- Profil teilen
def export_profile_code(profile: dict) -> str:
    """Teilbarer Text-Code eines Profils (ohne Welten und persoenliche Daten)."""
    import base64
    keep = {k: profile.get(k) for k in ("name", "ram_gb", "mods", "preset", "kit", "icon", "color", "extra_mods",
                                        "hud", "hotkeys", "mc_version") if profile.get(k) is not None}
    raw = json.dumps(keep, separators=(",", ":")).encode()
    return "LI1:" + base64.urlsafe_b64encode(raw).decode()


def import_profile_code(cfg: "Config", code: str) -> dict:
    """Legt aus einem Code ein neues Profil an und waehlt es aus."""
    import base64
    code = code.strip()
    if not code.startswith("LI1:") or len(code) > 20000:
        raise ValueError("Das ist kein gueltiger Profil-Code (er beginnt mit LI1:).")
    try:
        data = json.loads(base64.urlsafe_b64decode(code[4:].encode()))
    except (ValueError, TypeError) as e:
        raise ValueError("Der Profil-Code ist beschaedigt.") from e
    if not isinstance(data, dict):
        raise ValueError("Der Profil-Code ist beschaedigt.")
    base_name = str(data.get("name") or "Importiert")[:24]
    name, n = base_name, 2
    while any(p["name"].lower() == name.lower() for p in cfg.profiles):
        name, n = f"{base_name} {n}", n + 1
    pr = create_profile(cfg, name)
    pr["ram_gb"] = max(2, min(32, int(data.get("ram_gb") or 4)))
    if isinstance(data.get("mods"), dict):
        pr["mods"] = {str(k): bool(v) for k, v in data["mods"].items()}
    for k in ("preset", "kit", "icon", "color"):
        if isinstance(data.get(k), str):
            pr[k] = data[k][:24]
    pr["preset_applied"] = ""
    if isinstance(data.get("mc_version"), str) and is_supported_version(data["mc_version"]):
        pr["mc_version"] = data["mc_version"]
    if isinstance(data.get("extra_mods"), list):
        pr["extra_mods"] = [{"slug": str(m.get("slug", ""))[:64], "title": str(m.get("title", ""))[:64],
                             "desc": "", "icon_url": ""} for m in data["extra_mods"]
                            if isinstance(m, dict) and re.fullmatch(r"[A-Za-z0-9_\-]{1,64}|cf:\d{1,10}", str(m.get("slug", "")))]
    if isinstance(data.get("hud"), dict):
        pr["hud"] = {str(k): bool(v) for k, v in data["hud"].items()}
        pr["hud_applied"] = ""
    if isinstance(data.get("hotkeys"), dict):
        pr["hotkeys"] = {str(k): str(v)[:20] for k, v in data["hotkeys"].items()}
    cfg.save()
    return pr


# --------------------------------------------------------------------------- Server & Banner
BANNER_SIZE = (610, 72)
_BANNER_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}


def server_slug(ip: str) -> str:
    """Dateiname-tauglicher Schluessel fuer eine Server-Adresse (gleiche Regel wie im Mod)."""
    s = ip.strip().lower()
    if s.endswith(":25565"):
        s = s[:-6]
    return re.sub(r"[^a-z0-9.\-]+", "_", s)[:80]


def list_screenshots(cfg: Config, limit: int = 60) -> list[Path]:
    """Screenshots des aktiven Profils, neueste zuerst."""
    d = profile_dir(cfg.profile) / "screenshots"
    if not d.is_dir():
        return []
    files = [p for p in d.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg")]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files[:limit]


def banners_dir() -> Path:
    p = data_dir() / "banners"
    p.mkdir(exist_ok=True)
    return p


def all_servers(cfg: Config) -> list[dict]:
    """Offizieller Server zuerst, dann die eigenen."""
    off = {"name": OFFICIAL_SERVER["name"], "ip": OFFICIAL_SERVER["ip"], "official": True}
    return [off] + [dict(s, official=False) for s in cfg.servers]


def add_server(cfg: Config, name: str, ip: str) -> dict:
    name, ip = name.strip(), ip.strip().lower()
    if not (1 <= len(name) <= 32):
        raise ValueError("Bitte einen Namen (bis 32 Zeichen) eingeben.")
    if not re.fullmatch(r"[a-z0-9.\-]{1,100}(:\d{1,5})?", ip):
        raise ValueError("Die Server-Adresse ist ungueltig (z. B. play.beispiel.net oder beispiel.net:25566).")
    if any(server_slug(s["ip"]) == server_slug(ip) for s in all_servers(cfg)):
        raise ValueError("Diesen Server gibt es schon in deiner Liste.")
    s = {"name": name, "ip": ip}
    cfg.servers.append(s)
    cfg.save()
    return s


_INVITE_ADDR = re.compile(r"(?<![\w.-])((?:\d{1,3}\.){3}\d{1,3}:\d{2,5}|[a-z0-9][a-z0-9.-]*\.[a-z]{2,}(?::\d{2,5})?)(?![\w.-])", re.I)


def parse_invite(text: str) -> str | None:
    """Zieht die Server-Adresse aus einem eingefuegten Einladungstext (IP:Port oder Domain[:Port])."""
    for m in _INVITE_ADDR.finditer(text or ""):
        addr = m.group(1).lower()
        host, _, port = addr.partition(":")
        if port and not (1 <= int(port) <= 65535):
            continue
        if re.fullmatch(r"(\d{1,3}\.){3}\d{1,3}", host) and not port:
            continue
        if host.endswith((".exe", ".txt", ".png", ".jpg")):
            continue
        return addr
    return None


def remove_server(cfg: Config, ip: str) -> None:
    if server_slug(ip) == server_slug(OFFICIAL_SERVER["ip"]):
        return  # der verifizierte Server bleibt immer in der Liste
    cfg.servers = [s for s in cfg.servers if server_slug(s["ip"]) != server_slug(ip)]
    remove_banner(ip)
    cfg.save()


def set_banner(ip: str, source: Path) -> Path:
    """Eigenes Bild als Server-Banner: wird auf 610x72 zugeschnitten (ausfuellend) und gespeichert."""
    from PIL import Image
    source = Path(source)
    if source.suffix.lower() not in _BANNER_EXT:
        raise ValueError("Bitte ein Bild waehlen (PNG, JPG, GIF, WEBP).")
    if source.stat().st_size > 15_000_000:
        raise ValueError("Das Bild ist zu gross (mehr als 15 MB).")
    try:
        img = Image.open(source)
        img.load()
    except Exception as e:  # noqa: BLE001
        raise ValueError("Das Bild konnte nicht gelesen werden.") from e
    img = img.convert("RGB")
    w, h = BANNER_SIZE
    scale = max(w / img.width, h / img.height)
    img = img.resize((max(w, round(img.width * scale)), max(h, round(img.height * scale))), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    img = img.crop((left, top, left + w, top + h))
    target = banners_dir() / f"{server_slug(ip)}.png"
    img.save(target)
    return target


def _bundled_banner(ip: str) -> Path | None:
    """Mitgeliefertes Banner (z. B. fuer den offiziellen Server), falls vorhanden."""
    for base in (Path(getattr(sys, "_MEIPASS", "")) / "server_banners", Path(__file__).parent / "server_banners"):
        p = base / f"{server_slug(ip)}.png"
        if p.exists():
            return p
    return None


def banner_path(ip: str) -> Path | None:
    p = banners_dir() / f"{server_slug(ip)}.png"
    return p if p.exists() else _bundled_banner(ip)


def remove_banner(ip: str) -> None:
    p = banners_dir() / f"{server_slug(ip)}.png"
    try:
        p.unlink()
    except OSError:
        pass


# --------------------------------------------------------------------------- Eigene Capes
CAPE_PREFIX = "custom_"


def custom_capes_dir() -> Path:
    p = data_dir() / "capes"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _cape_slug(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_")[:32] or "cape"
    if re.search(r"_f\d+$", slug):
        slug += "_c"        # _f<Zahl> ist fuer Animationsbilder reserviert
    return slug


_FRAME_RE = re.compile(r"_f\d+$")


def normalize_cape(img):
    """Beliebige Cape-PNG (64x32, 22x17 oder HD-Vielfache davon) -> 64x64-Bild fuer das Spiel."""
    from PIL import Image
    img = img.convert("RGBA")
    w, h = img.size
    if (w, h) == (64, 64):                           # schon im Spielformat (z. B. aus dem Cape-Editor)
        return img
    if w < 22 or h < 17 or w > 4096 or h > 4096:
        raise ValueError("Das Bild hat keine Cape-Groesse (erwartet z. B. 64x32 oder 22x17).")
    if abs(w * 17 - h * 22) <= max(w, h):          # 22:17 (OptiFine-Format)
        part = img.resize((22, 17), Image.NEAREST)
    elif w == h * 2:                                # 64:32 (Mojang-Format, auch HD)
        part = img.resize((64, 32), Image.NEAREST)
    else:
        raise ValueError("Das Bild hat keine Cape-Groesse (erwartet z. B. 64x32 oder 22x17).")
    out = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    out.paste(part, (0, 0))
    return out


def _clear_cape_files(slug: str) -> None:
    d = custom_capes_dir()
    for f in list(d.glob(f"{slug}.*")) + list(d.glob(f"{slug}_f*.png")):
        if f.stem == slug or _FRAME_RE.search(f.stem) and f.stem.rsplit("_f", 1)[0] == slug:
            try:
                f.unlink()
            except OSError:
                pass


def save_cape_frames(slug: str, frames: list, ticks: int = 3, project: dict | None = None) -> str:
    """Fertige 64x64-Bilder (Liste) als Cape ablegen: <slug>.png, <slug>_f1.png ... plus Tempo und Editor-Projekt."""
    import json
    slug = _cape_slug(slug)
    d = custom_capes_dir()
    _clear_cape_files(slug)
    for i, im in enumerate(frames):
        im.save(d / (f"{slug}.png" if i == 0 else f"{slug}_f{i}.png"))
    if len(frames) > 1:
        (d / f"{slug}.txt").write_text(str(max(1, min(40, int(ticks)))), encoding="utf-8")
    if project is not None:
        (d / f"{slug}.json").write_text(json.dumps(project), encoding="utf-8")
    register_custom_capes()
    return CAPE_PREFIX + slug


def import_cape(src: Path, name: str = "") -> str:
    """Cape-PNG uebernehmen. Gibt die Kosmetik-ID zurueck (custom_<name>)."""
    from PIL import Image
    src = Path(src)
    if src.suffix.lower() != ".png":
        raise ValueError("Bitte eine PNG-Datei waehlen.")
    if src.stat().st_size > 5_000_000:
        raise ValueError("Die Datei ist zu gross.")
    with Image.open(src) as im:
        im.load()
        out = normalize_cape(im)
    return save_cape_frames(name or src.stem, [out])


def list_custom_capes() -> list[str]:
    return sorted(p.stem for p in custom_capes_dir().glob("*.png") if not _FRAME_RE.search(p.stem))


def load_cape_project(slug: str) -> dict | None:
    import json
    try:
        return json.loads((custom_capes_dir() / f"{_cape_slug(slug)}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def delete_custom_cape(slug: str) -> None:
    _clear_cape_files(_cape_slug(slug))
    register_custom_capes()


def builtin_capes_dir() -> Path:
    base = getattr(sys, "_MEIPASS", None)
    return (Path(base) if base else app_root() / "launcher") / "capes_builtin"


def install_builtin_capes() -> None:
    """Mitgelieferte Capes (Sammlung) einmalig in die Cape-Liste legen. Geloeschte kommen nicht zurueck."""
    d = custom_capes_dir()
    marker = d / ".builtin"
    try:
        done = set(marker.read_text(encoding="utf-8").split()) if marker.exists() else set()
    except OSError:
        done = set()
    src = builtin_capes_dir()
    if not src.is_dir():
        return
    from PIL import Image
    for f in sorted(src.glob("*.png")):
        if f.stem in done:
            continue
        try:
            with Image.open(f) as im:
                im.load()
                out = normalize_cape(im)
            out.save(d / f"{_cape_slug(f.stem)}.png")
            done.add(f.stem)
        except (OSError, ValueError):
            continue
    try:
        marker.write_text("\n".join(sorted(done)), encoding="utf-8")
    except OSError:
        pass


def export_cape(slug: str, dest: Path) -> None:
    """Cape (alle Bilder, Tempo, Editor-Projekt) als .licape-Datei zum Weitergeben packen."""
    import zipfile
    slug = _cape_slug(slug)
    d = custom_capes_dir()
    files = [f for f in d.iterdir() if f.stem == slug or (_FRAME_RE.search(f.stem)
             and f.stem.rsplit("_f", 1)[0] == slug)]
    files = [f for f in files if f.suffix in (".png", ".txt", ".json")]
    if not any(f.suffix == ".png" for f in files):
        raise ValueError("Cape nicht gefunden.")
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)


def export_cape_png(slug: str, dest: Path) -> int:
    """Cape als normales Bild (Mojang-Format 64x32) speichern. Animierte Capes: weitere Bilder als _2, _3 ...
    Gibt die Anzahl gespeicherter Dateien zurueck."""
    from PIL import Image
    slug = _cape_slug(slug)
    d = custom_capes_dir()
    files = [d / f"{slug}.png"] + sorted((f for f in d.glob(f"{slug}_f*.png") if f.stem.rsplit("_f", 1)[0] == slug
                                           and f.stem.rsplit("_f", 1)[1].isdigit()),
                                          key=lambda f: int(f.stem.rsplit("_f", 1)[1]))
    if not files[0].exists():
        raise ValueError("Cape nicht gefunden.")
    dest = Path(dest)
    n = 0
    for i, f in enumerate(files):
        with Image.open(f) as im:
            out = im.convert("RGBA").crop((0, 0, 64, 32))
        out.save(dest if i == 0 else dest.with_name(f"{dest.stem}_{i + 1}{dest.suffix}"))
        n += 1
    return n


def import_licape(src: Path) -> str:
    """Eine .licape-Datei (von einem Freund) einlesen. Gibt die Kosmetik-ID zurueck."""
    import io
    import zipfile
    from PIL import Image
    src = Path(src)
    if src.stat().st_size > 20_000_000:
        raise ValueError("Die Datei ist zu gross.")
    with zipfile.ZipFile(src) as z:
        names = [n for n in z.namelist() if "/" not in n and "\\" not in n]
        pngs = [n for n in names if n.endswith(".png")]
        if not pngs:
            raise ValueError("In der Datei ist kein Cape.")
        base = min((n[:-4] for n in pngs if not _FRAME_RE.search(n[:-4])), default=None)
        if base is None or sum(z.getinfo(n).file_size for n in names) > 30_000_000:
            raise ValueError("Das ist keine gueltige Cape-Datei.")
        slug = _cape_slug(base)
        _clear_cape_files(slug)
        d = custom_capes_dir()
        for n in names:
            stem, ext = n.rsplit(".", 1) if "." in n else (n, "")
            if ext not in ("png", "txt", "json"):
                continue
            if not (stem == base or (_FRAME_RE.search(stem) and stem.rsplit("_f", 1)[0] == base)):
                continue
            target = _cape_slug(stem.rsplit("_f", 1)[0]) + (("_f" + stem.rsplit("_f", 1)[1]) if _FRAME_RE.search(stem) else "")
            data = z.read(n)
            if ext == "png":
                with Image.open(io.BytesIO(data)) as im:
                    im.load()
                    if im.size != (64, 64):
                        raise ValueError("Ein Bild in der Datei hat die falsche Groesse.")
            (d / f"{target}.{ext}").write_bytes(data)
    register_custom_capes()
    return CAPE_PREFIX + slug


def _cape_ticks(slug: str) -> int:
    try:
        return max(1, min(40, int((custom_capes_dir() / f"{slug}.txt").read_text(encoding="utf-8").strip())))
    except (OSError, ValueError):
        return 3


def register_custom_capes() -> None:
    """Eigene Capes in Katalog und 3D-Modelle (Vorschau im Launcher) eintragen."""
    import cosmetics3d
    from PIL import Image
    install_builtin_capes()
    cosmetics3d.CATALOG[:] = [c for c in cosmetics3d.CATALOG if not c["id"].startswith(CAPE_PREFIX)]
    for k in [k for k in cosmetics3d.MODELS if k.startswith(CAPE_PREFIX)]:
        del cosmetics3d.MODELS[k]
    d = custom_capes_dir()
    for slug in list_custom_capes():
        files = [d / f"{slug}.png"] + sorted(d.glob(f"{slug}_f*.png"),
                                             key=lambda p: int(p.stem.rsplit("_f", 1)[1])
                                             if p.stem.rsplit("_f", 1)[1].isdigit() else 0)
        frames = []
        for f in files:
            if f.stem != slug and f.stem.rsplit("_f", 1)[0] != slug:
                continue
            try:
                with Image.open(f) as im:
                    face = im.convert("RGBA").crop((1, 1, 11, 17))
            except (OSError, ValueError):
                continue
            hexes = []
            for y in range(16):
                for x in range(10):
                    r, g, b, a = face.getpixel((x, y))
                    hexes.append("%02x%02x%02x" % ((r, g, b) if a > 40 else (70, 74, 90)))
            frames.append("".join(hexes))
        if not frames:
            continue
        cid = CAPE_PREFIX + slug
        cosmetics3d.MODELS[cid] = {"parent": "cape", "boxes": [(-5.0, 8.0, -3.2, 5.0, 24.0, -2.2)],
                                   "color": (250, 204, 40), "frames": frames, "fps": 20.0 / _cape_ticks(slug)}
        cosmetics3d.CATALOG.append({"id": cid, "name": "Eigenes Cape: " + slug, "desc": "Eigenes Cape",
                                    "type": "model", "slot": "cape", "animated": len(frames) > 1,
                                    "color": (250, 204, 40)})


def sync_servers(cfg: Config, instance: Path) -> None:
    """Vor dem Start: eigene Server in die Serverliste und Banner in den Ordner fuer den Mod kopieren."""
    for s in reversed(cfg.servers):
        try:
            pin_official_server(instance, {"name": s["name"], "ip": s["ip"]}, verified=False)
        except Exception as e:  # noqa: BLE001
            append_log(f"[Server] {s.get('ip')}: {e!r}")
    pin_official_server(instance)
    try:   # Launcher-Freunde fuer den Freunde-Tab im Spiel
        (instance / "legendeninsel").mkdir(parents=True, exist_ok=True)
        names = [f["mc"] for f in cfg.friends if _MC_NAME.match(f.get("mc", ""))]
        (instance / "legendeninsel" / "friends.txt").write_text("\n".join(names), encoding="utf-8")
    except OSError as e:
        append_log(f"[Freunde] {e!r}")
    cdst = instance / "legendeninsel" / "capes"     # eigene Capes fuer den Mod
    cdst.mkdir(parents=True, exist_ok=True)
    mine = {f.name for f in custom_capes_dir().iterdir() if f.suffix in (".png", ".txt")}
    for n in mine:
        shutil.copyfile(custom_capes_dir() / n, cdst / n)
    for f in cdst.iterdir():
        if f.name not in mine:
            f.unlink()
    target = instance / "legendeninsel" / "banners"
    target.mkdir(parents=True, exist_ok=True)
    wanted = set()
    for s in all_servers(cfg):
        src = banner_path(s["ip"])
        if src:
            dst = target / f"{server_slug(s['ip'])}.png"
            wanted.add(dst.name)
            shutil.copyfile(src, dst)
    for f in target.glob("*.png"):          # entfernte Banner auch im Spiel loeschen
        if f.name not in wanted:
            f.unlink()
