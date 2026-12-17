"""Mod-Browser: durchsucht Modrinth und CurseForge (Mods und Modpacks) und merkt sich zusaetzliche Mods im Profil."""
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
ICON_HOSTS = ("https://cdn.modrinth.com/", "https://media.forgecdn.net/")
SOURCES = [("Modrinth", "modrinth"), ("CurseForge", "curseforge")]


PROJECT_TYPES = {"mod": "mod", "pack": "modpack", "resource": "resourcepack", "shader": "shader"}
WHAT = {"mod": "Mods", "pack": "Modpacks", "resource": "Ressourcenpakete", "shader": "Shader"}
LOADER_TAGS = {"fabric", "forge", "neoforge", "quilt"}
CATEGORIES_RESOURCE = [("Alle", None), ("Vanilla-Stil", "vanilla-like"), ("Realistisch", "realistic"),
                       ("Schlicht", "simplistic"), ("Thema", "themed"), ("PvP", "combat"), ("Dekoration", "decoration"),
                       ("Verbesserungen", "tweaks"), ("Hilfsmittel", "utility"), ("Oberflaeche", "gui"),
                       ("Gegenstaende", "items"), ("Bloecke", "blocks"), ("Schriften", "fonts"), ("Audio", "audio"),
                       ("Verflucht", "cursed")]
CATEGORIES_SHADER = [("Alle", None), ("Vanilla-Stil", "vanilla-like"), ("Realistisch", "realistic"),
                     ("Halb-realistisch", "semi-realistic"), ("Cartoon", "cartoon"), ("Fantasy", "fantasy"),
                     ("Atmosphaere", "atmosphere"), ("Bloom", "bloom"), ("Schatten", "shadows"),
                     ("Reflexionen", "reflections"), ("PBR", "pbr"), ("Verflucht", "cursed")]


def build_facets(category: str | None, mc: str | None = None, kind: str = "mod",
                 compatible_only: bool = True) -> list:
    facets = [["project_type:" + PROJECT_TYPES.get(kind, "mod")]]
    if compatible_only and kind == "pack":     # Packs: gewaehlte Version, sonst jede unterstuetzte
        facets += [[f"versions:{v}" for v in ([mc] if mc else be.supported_versions())], ["categories:fabric"]]
    elif compatible_only:
        facets.append([f"versions:{mc or be.MC_VERSION}"])
        if kind == "mod":
            facets.append(["categories:fabric"])
    if category:
        facets.append([f"categories:{category}"])
    return facets


def search(query: str = "", category: str | None = None, sort: str = "downloads", offset: int = 0,
           limit: int = PAGE, source: str = "modrinth", kind: str = "mod",
           compatible_only: bool = True, mc: str | None = None) -> tuple[list[dict], int]:
    """Gibt (Treffer, Gesamtzahl) zurueck. Treffer: slug, title, desc, icon_url, downloads, author, source."""
    if source == "curseforge":
        import curseforge as cf
        cat = int(category) if category else None
        return cf.search(query, cat, sort, offset, limit, cf.CLASSES.get(kind, cf.CLASS_MODS),
                         compatible_only, mc)
    params = {"query": query.strip(), "facets": json.dumps(build_facets(category, mc, kind, compatible_only)),
              "index": sort, "offset": max(0, offset), "limit": limit}
    r = requests.get(be.MODRINTH + "/search", params=params, headers=be.HEADERS, timeout=20)
    r.raise_for_status()
    data = r.json()
    hits = [{"slug": h["slug"], "title": h.get("title", h["slug"]), "desc": h.get("description", ""),
             "icon_url": h.get("icon_url") or "", "downloads": int(h.get("downloads", 0)),
             "author": h.get("author", ""), "source": "modrinth",
             "tags": [t for t in (h.get("display_categories") or h.get("categories") or [])][:3],
             "compatible": _compatible(h, kind, mc)}
            for h in data.get("hits", [])]
    return hits, int(data.get("total_hits", len(hits)))


def _compatible(h: dict, kind: str, mc: str | None) -> bool:
    versions = h.get("versions") or []
    if kind == "pack":
        return any(be.is_supported_version(v) for v in versions) and "fabric" in (h.get("categories") or [])
    if kind == "mod":
        return (mc or be.MC_VERSION) in versions and "fabric" in (h.get("categories") or [])
    return (mc or be.MC_VERSION) in versions


def categories_for(source: str, kind: str = "mod") -> list[tuple[str, str | None]]:
    """Kategorie-Auswahl fuer die Quelle: [(Anzeigename, Wert)]. CurseForge wird live geholt."""
    if source == "curseforge":
        import curseforge as cf
        return [("Alle", None)] + [(n, str(i)) for n, i in cf.categories(cf.CLASSES.get(kind, cf.CLASS_MODS))]
    return {"resource": CATEGORIES_RESOURCE, "shader": CATEGORIES_SHADER}.get(kind, CATEGORIES)


def human_count(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}".replace(".", ",") + " Mio."
    if n >= 1000:
        return f"{n / 1000:.0f} Tsd."
    return str(n)


def icon_file(url: str, size: int = 48) -> Path | None:
    """Mod-Bild laden und (verkleinert) zwischenspeichern. None, wenn es nicht klappt."""
    if not url.startswith(ICON_HOSTS):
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
        entry = {k: hit.get(k, "") for k in ("slug", "title", "desc", "icon_url")}
        if hit.get("source") == "curseforge":
            entry.update(source="curseforge", cf_id=int(hit["cf_id"]))
        extras(cfg).append(entry)
        cfg.save()


def remove_extra(cfg, slug: str) -> None:
    cfg.profile["extra_mods"] = [m for m in cfg.profile.get("extra_mods", []) if m.get("slug") != slug]
    cfg.save()
