"""Ressourcenpakete und Shader (Modrinth/CurseForge) in den Ordner des aktiven Profils laden."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable

import requests

import backend as be
from modpacks import PackError, safe_path

KINDS = {"resource": ("resourcepacks", "Ressourcenpaket"), "shader": ("shaderpacks", "Shader")}
Progress = Callable[[float, str], None]


def key_of(hit: dict) -> str:
    return f"cf:{hit['cf_id']}" if hit.get("source") == "curseforge" else f"mr:{hit['slug']}"


def records(cfg, kind: str | None = None) -> list[dict]:
    return [r for r in cfg.profile.get("files", []) if kind is None or r.get("kind") == kind]


def installed(cfg, hit: dict, kind: str) -> dict | None:
    k = key_of(hit)
    rec = next((r for r in records(cfg, kind) if r.get("key") == k), None)
    if rec is None:
        return None
    folder = be.profile_dir(cfg.profile) / KINDS[kind][0]
    return rec if (folder / rec["file"]).exists() else None


def _modrinth_file(slug: str, mc: str) -> tuple[str, str, str | None, bool]:
    def versions(**kw):
        r = be._get(f"/project/{slug}/version", **kw)
        r.raise_for_status()
        return r.json()

    exact = True
    vs = versions(game_versions=json.dumps([mc]))
    if not vs:
        exact, vs = False, versions()
    if not vs:
        raise PackError("Dazu gibt es keine Datei.")
    pool = [v for v in vs if v.get("version_type") == "release"] or vs
    files = pool[0]["files"]
    f = next((x for x in files if x.get("primary")), files[0])
    return f["url"], f["filename"], (f.get("hashes") or {}).get("sha1"), exact


def install(cfg, hit: dict, kind: str, progress: Progress) -> dict:
    """Laedt das Paket in resourcepacks/ bzw. shaderpacks/ des aktiven Profils. Gibt den Eintrag zurueck."""
    folder_name, label = KINDS[kind]
    mc = be.mc_of(cfg.profile)
    progress(0.05, "Datei suchen ...")
    try:
        if hit.get("source") == "curseforge":
            import curseforge as cf
            cf.KEY = cfg.eff_cf_key
            f, exact = cf.pick_plain_file(int(hit["cf_id"]), mc)
            entry = cf.file_entry(f) if f else None
            if entry is None:
                raise PackError("Der Autor erlaubt den Download nur auf curseforge.com." if f
                                else "Dazu gibt es keine Datei.")
            url, fname, sha1 = entry["url"], entry["filename"], entry["hashes"].get("sha1")
        else:
            url, fname, sha1, exact = _modrinth_file(hit["slug"], mc)
        fname = re.sub(r"[^\w.+() \-]", "_", Path(fname).name, flags=re.UNICODE)
        if not fname.lower().endswith(".zip"):
            raise PackError(f"Unbekanntes Dateiformat ({fname}) - nur .zip wird unterstuetzt.")
        folder = be.profile_dir(cfg.profile) / folder_name
        folder.mkdir(parents=True, exist_ok=True)
        dest = safe_path(folder, fname)
        if dest is None:
            raise PackError("Ungueltiger Dateiname.")
        progress(0.2, f"{label} herunterladen ...")
        be._download(url, dest, sha1)
    except requests.RequestException as e:
        raise PackError(f"Keine Verbindung ({e.__class__.__name__}).") from e
    rec = {"kind": kind, "key": key_of(hit), "title": hit.get("title", fname), "file": dest.name,
           "icon_url": hit.get("icon_url", ""), "exact": exact, "mc": mc}
    files = cfg.profile.setdefault("files", [])
    files[:] = [r for r in files if not (r.get("kind") == kind and r.get("key") == rec["key"])]
    files.append(rec)
    cfg.save()
    progress(1.0, "Fertig")
    return rec


def remove(cfg, rec: dict) -> None:
    folder = be.profile_dir(cfg.profile) / KINDS[rec["kind"]][0]
    p = safe_path(folder, rec["file"])
    if p is not None:
        p.unlink(missing_ok=True)
    cfg.profile["files"] = [r for r in cfg.profile.get("files", []) if r is not rec and r != rec]
    cfg.save()


def activate(cfg, rec: dict) -> bool:
    """Ressourcenpaket in options.txt einschalten (False, wenn es noch keine options.txt gibt)."""
    import texmix
    return texmix.activate_in_options(be.profile_dir(cfg.profile) / "options.txt", rec["file"])
