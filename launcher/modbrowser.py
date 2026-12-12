"""Mod-Browser: durchsucht Modrinth (wie bei NoRisk & Co.) und merkt sich zusaetzliche Mods im Profil."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import requests

import backend as be

PAGE = 20
SORTS = [("Beliebteste", "downloads"), ("Relevanz", "relevance"), ("Neueste", "newest"),
         ("Zuletzt aktualisiert", "updated"), ("Meiste Follower", "follows")]
CATEGORIES = [("Alle", None), ("Optimierung", "optimization"), ("Hilfsmittel", "utility"),
              ("Technik", "technology"), ("Magie", "magic"), ("Abenteuer", "adventure"),
              ("Dekoration", "decoration"), ("Spielmechanik", "game-mechanics"), ("Monster & Tiere", "mobs"),
              ("Wirtschaft", "economy"), ("Essen", "food"), ("Ausruestung", "equipment"),
              ("Lager", "storage"), ("Transport", "transportation"), ("Weltgenerierung", "worldgen"),
              ("Bibliothek", "library"), ("Verwaltung", "management"), ("Minispiele", "minigame"),
              ("Gemeinschaft", "social"), ("Verflucht", "cursed")]
ICON_HOST = "https://cdn.modrinth.com/"


def build_facets(category: str | None, mc: str | None = None) -> list:
    facets = [["project_type:mod"], [f"versions:{mc or be.MC_VERSION}"], ["categories:fabric"]]
    if category:
        facets.append([f"categories:{category}"])
    return facets


def search(query: str = "", category: str | None = None, sort: str = "downloads", offset: int = 0,
           limit: int = PAGE) -> tuple[list[dict], int]:
    """Gibt (Treffer, Gesamtzahl) zurueck. Treffer: slug, title, desc, icon_url, downloads, author."""
    params = {"query": query.strip(), "facets": json.dumps(build_facets(category)), "index": sort,
              "offset": max(0, offset), "limit": limit}
    r = requests.get(be.MODRINTH + "/search", params=params, headers=be.HEADERS, timeout=20)
    r.raise_for_status()
    data = r.json()
    hits = [{"slug": h["slug"], "title": h.get("title", h["slug"]), "desc": h.get("description", ""),
             "icon_url": h.get("icon_url") or "", "downloads": int(h.get("downloads", 0)),
             "author": h.get("author", "")} for h in data.get("hits", [])]
    return hits, int(data.get("total_hits", len(hits)))


def human_count(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}".replace(".", ",") + " Mio."
    if n >= 1000:
        return f"{n / 1000:.0f} Tsd."
    return str(n)


def icon_file(url: str, size: int = 48) -> Path | None:
    """Mod-Bild laden und (verkleinert) zwischenspeichern. None, wenn es nicht klappt."""
    if not url.startswith(ICON_HOST):
        return None
    folder = be.data_dir() / "icons"
    folder.mkdir(exist_ok=True)
    target = folder / (hashlib.sha1(url.encode()).hexdigest()[:20] + ".png")
    if target.exists():
        return target
    try:
        import io

        from PIL import Image
        r = requests.get(url, headers=be.HEADERS, timeout=15)
        r.raise_for_status()
        if len(r.content) > 3_000_000:
            return None
        img = Image.open(io.BytesIO(r.content)).convert("RGBA").resize((size, size), Image.LANCZOS)
        img.save(target)
        return target
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ zusaetzliche Mods im Profil
def extras(cfg) -> list[dict]:
    return cfg.profile.setdefault("extra_mods", [])


def extra_slugs(cfg) -> list[str]:
    return [m["slug"] for m in cfg.profile.get("extra_mods", []) if m.get("slug")]


def is_added(cfg, slug: str) -> bool:
    return slug in extra_slugs(cfg)


def add_extra(cfg, hit: dict) -> None:
    if not is_added(cfg, hit["slug"]):
        extras(cfg).append({k: hit.get(k, "") for k in ("slug", "title", "desc", "icon_url")})
        cfg.save()


def remove_extra(cfg, slug: str) -> None:
    cfg.profile["extra_mods"] = [m for m in cfg.profile.get("extra_mods", []) if m.get("slug") != slug]
    cfg.save()
