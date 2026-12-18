"""Client-Analyse und Feedback: erzeugt einen Text, den der Nutzer einfach weitergeben kann."""
from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

import backend as be
import kits

# Meldungen im Protokoll, die bekannt und harmlos sind (kein Fehler des Clients)
HARMLESS = [
    ("Failed to fetch user properties", "Mojang-Konto-Abfrage fehlgeschlagen (normal im Offline-Test-Account)"),
    ("InvalidCredentialsException", "Mojang-Anmeldung abgelehnt (401) - normal im Offline-Test-Account"),
    ("authlib", "Mojang-Konto-Abfrage fehlgeschlagen (normal im Offline-Test-Account)"),
    ("/player/attributes", "Mojang-Konto-Abfrage fehlgeschlagen (normal im Offline-Test-Account)"),
    ("Invalid path in mod resource-pack", "Eine Mod hat Dateien mit ungueltigem Namen (Grossbuchstaben) - Minecraft ignoriert sie, harmlos"),
    ("Realms", "Realms nicht erreichbar (normal ohne echte Anmeldung)"),
    ("SignedJWT", "Realms-Anmeldung (normal ohne echte Anmeldung)"),
    ("cloth-config", "Eine Mod empfiehlt Cloth Config - nur eine Empfehlung"),
    ("Reference map", "Mod-Hinweis zur Entwicklungsumgebung"),
    ("jei", "JEI-Anbindung nicht vorhanden - nur ein Hinweis"),
    ("sun.misc.Unsafe", "Java-Warnung einer Grafik-Mod - harmlos"),
]


def _read(path: Path, limit: int = 400_000) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")[-limit:]
    except OSError:
        return ""


def scan_log(text: str) -> dict:
    """Sortiert Fehler/Warnungen aus dem Protokoll in echte Probleme und harmlose Hinweise."""
    problems: dict[str, int] = {}
    harmless: dict[str, int] = {}
    for line in text.splitlines():
        low = line.lower()
        if not ("/error]" in low or "exception" in low or "/fatal]" in low or "failed to" in low):
            continue
        if line.lstrip().startswith(("at ", "... ")):
            continue  # Zeilen eines Stack-Traces gehoeren zur Meldung darueber
        key = re.sub(r"^\[[\d:]+\]\s*", "", line.strip())[:140]
        note = next((n for needle, n in HARMLESS if needle.lower() in low), None)
        if note:
            harmless[note] = harmless.get(note, 0) + 1
        else:
            problems[key] = problems.get(key, 0) + 1
    return {"problems": problems, "harmless": harmless}


def hotkey_conflicts(profile: dict) -> list[str]:
    keys = {**kits.DEFAULT_HOTKEYS, **profile.get("hotkeys", {})}
    seen: dict[str, str] = {}
    out = []
    labels = dict(kits.HOTKEY_ACTIONS)
    for k, v in keys.items():
        v = (v or "").strip().lower()
        if not v:
            continue
        if v in seen:
            out.append(f"Taste '{v.upper()}' doppelt belegt: {labels.get(seen[v], seen[v])} und {labels.get(k, k)}")
        else:
            seen[v] = k
    return out


def analyze(cfg) -> dict:
    """Prueft den Client und liefert {'findings': [(stufe, titel, text)], 'info': [..]}. Stufe: fehler/warnung/ok."""
    f: list[tuple[str, str, str]] = []
    info: list[str] = []
    pr = cfg.profile
    d = be.profile_dir(pr)
    info.append(f"Build {be.current_build()} | Minecraft {be.MC_VERSION} | Profil '{pr['name']}' "
                f"({pr.get('kit') or 'ohne Kit'}) | {pr['ram_gb']} GB RAM von {be.total_ram_gb()} GB")

    # Mods
    mods_dir = d / "mods"
    jars = sorted(p.name for p in mods_dir.glob("*.jar")) if mods_dir.exists() else []
    own = [j for j in jars if j.startswith("legendeninsel-")]
    if not jars:
        f.append(("fehler", "Keine Mods installiert", "Der Mods-Ordner ist leer. Starte das Spiel einmal mit Internet."))
    else:
        info.append(f"{len(jars)} Mod-Dateien im Profil")
        if not own:
            f.append(("fehler", "Legenden-Insel-Mod fehlt", "Menues, Kosmetik und HUD gibt es dann nicht."))
        elif len(own) > 1:
            f.append(("fehler", "Legenden-Insel-Mod doppelt", f"{', '.join(own)} - Fabric startet so nicht."))
        if not any(j.startswith("fabric-api") for j in jars):
            f.append(("fehler", "Fabric API fehlt", "Ohne sie startet Fabric nicht."))
    extra = [m.get("slug") for m in pr.get("extra_mods", [])]
    if extra:
        info.append("Zusatz-Mods aus dem Mod-Browser: " + ", ".join(extra))

    # Protokoll
    log = _read(be.log_path())
    if not log:
        f.append(("warnung", "Noch kein Protokoll", "Das Spiel wurde noch nicht gestartet oder das Protokoll ist leer."))
    else:
        scan = scan_log(log)
        for line, n in sorted(scan["problems"].items(), key=lambda kv: -kv[1])[:12]:
            f.append(("fehler", "Fehler im Protokoll" + (f" (x{n})" if n > 1 else ""), be.sanitize_report(line)))
        if scan["harmless"]:
            f.append(("ok", "Bekannte, harmlose Meldungen", "; ".join(f"{k} (x{v})" for k, v in scan["harmless"].items())))
        clicks = re.findall(r"\[Legenden\] Klick .*", log)
        if clicks:
            info.append(f"Klicks im eigenen Menue erkannt: {len(clicks)} (letzter: {clicks[-1][:110]})")
        if "Legenden Insel geladen" in log:
            info.append("Legenden-Insel-Mod wurde im Spiel geladen")
        elif "Loading Minecraft" in log:
            f.append(("fehler", "Mod wurde im Spiel nicht geladen", "Im Protokoll fehlt 'Legenden Insel geladen'."))
        if "Mod menu" in log and "broken implementation" in log:
            f.append(("warnung", "Eine Mod hat eine kaputte Mod-Menue-Anbindung",
                      "Meist harmlos (fehlende Cloth Config)."))

    # Crash-Berichte
    crashes = sorted((d / "crash-reports").glob("*.txt"), key=lambda p: p.stat().st_mtime) \
        if (d / "crash-reports").exists() else []
    if crashes:
        newest = crashes[-1]
        age_h = (time.time() - newest.stat().st_mtime) / 3600
        found = be.analyze_crash(_read(newest, 200_000))
        f.append(("fehler" if age_h < 48 else "warnung", f"Letzter Absturz vor {age_h:.0f} h ({newest.name})",
                  "; ".join(x["title"] for x in found)))

    # Profil
    for c in hotkey_conflicts(pr):
        f.append(("warnung", "Tastenbelegung", c))
    try:
        conf = d / "config" / "legendeninsel.json"
        if conf.exists():
            json.loads(conf.read_text(encoding="utf-8"))
            info.append("HUD-Konfiguration ist gueltig")
    except ValueError:
        f.append(("fehler", "HUD-Konfiguration kaputt", "config/legendeninsel.json ist kein gueltiges JSON."))
    if not cfg.account:
        f.append(("warnung", "Kein Microsoft-Konto angemeldet", "Nur Offline-Test-Account moeglich."))
    free_gb = shutil.disk_usage(str(d)).free / 1e9
    if free_gb < 2:
        f.append(("fehler", "Fast kein Speicherplatz", f"Nur noch {free_gb:.1f} GB frei."))
    if pr["ram_gb"] > be.total_ram_gb() - 1:
        f.append(("warnung", "RAM zu hoch eingestellt", "Der Rechner hat kaum Reserve."))
    return {"findings": f, "info": info}


def report_text(result: dict, note: str = "") -> str:
    icons = {"fehler": "[FEHLER]", "warnung": "[WARNUNG]", "ok": "[OK]"}
    lines = ["=== Legenden-Insel-Client: Analyse ===", *result["info"], ""]
    errors = [x for x in result["findings"] if x[0] == "fehler"]
    lines.append(f"Ergebnis: {len(errors)} Fehler, "
                 f"{sum(1 for x in result['findings'] if x[0] == 'warnung')} Warnungen")
    for level in ("fehler", "warnung", "ok"):
        for lv, title, text in result["findings"]:
            if lv == level:
                lines.append(f"{icons[lv]} {title}: {text}")
    if not result["findings"]:
        lines.append("[OK] Nichts Auffaelliges gefunden.")
    if note:
        lines += ["", note]
    lines += ["", "(Bitte diesen Text an Claude schicken: 'behebe diese Fehler'.)"]
    return be.sanitize_report("\n".join(lines))


FEEDBACK_KINDS = {"Das ist doof / Fehler": "FEHLER", "Idee / Wunsch": "IDEE", "Das ist cool / Lob": "LOB"}


def feedback_text(kind: str, message: str, analysis: str = "") -> str:
    tag = FEEDBACK_KINDS.get(kind, "FEEDBACK")
    out = [f"=== Legenden-Insel-Feedback [{tag}] ===", f"Build {be.current_build()} | Minecraft {be.MC_VERSION}",
           "", message.strip() or "(kein Text)"]
    if analysis:
        out += ["", analysis]
    return be.sanitize_report("\n".join(out))
