"""CurseForge-Anbindung (Mods und Modpacks). Braucht einen kostenlosen API-Schluessel von console.curseforge.com."""
from __future__ import annotations

import requests

import backend as be

API = "https://api.curseforge.com/v1"
GAME_ID = 432            # Minecraft
CLASS_MODS = 6
CLASS_PACKS = 4471
CLASS_RESOURCE = 12
CLASS_SHADER = 6552
CLASSES = {"mod": CLASS_MODS, "pack": CLASS_PACKS, "resource": CLASS_RESOURCE, "shader": CLASS_SHADER}
LOADER_FABRIC = 4
FABRIC_API_ID = 306612   # kommt immer vom Launcher selbst (Modrinth) - nie doppelt laden
SORTS = {"downloads": 6, "relevance": 1, "newest": 11, "updated": 3, "follows": 2}

KEY = ""                 # vom Launcher aus den Einstellungen gesetzt
try:                     # beim Bauen der exe optional eingebaut (siehe build.yml)
    from cf_key import KEY as BUILT_IN_KEY  # type: ignore
except Exception:  # noqa: BLE001
    BUILT_IN_KEY = ""


class NoKey(RuntimeError):
    """Es ist kein (gueltiger) CurseForge-Schluessel hinterlegt."""


def key() -> str:
    return (KEY or BUILT_IN_KEY or "").strip()


def has_key() -> bool:
    return bool(key())


def _headers() -> dict:
    return {**be.HEADERS, "x-api-key": key(), "Accept": "application/json"}


def _check(r: requests.Response) -> requests.Response:
    if r.status_code in (401, 403):
        raise NoKey("CurseForge hat den Schluessel abgelehnt.")
    r.raise_for_status()
    return r


def _get(path: str, **params) -> dict:
    if not has_key():
        raise NoKey("Kein CurseForge-Schluessel.")
    return _check(requests.get(API + path, params=params, headers=_headers(), timeout=25)).json()


def _post(path: str, body: dict) -> dict:
    if not has_key():
        raise NoKey("Kein CurseForge-Schluessel.")
    return _check(requests.post(API + path, json=body, headers=_headers(), timeout=30)).json()


def _hit(m: dict, ok=lambda v: False) -> dict:
    authors = m.get("authors") or []
    logo = m.get("logo") or {}
    idx = m.get("latestFilesIndexes") or []
    return {"slug": f"cf:{m['id']}", "cf_id": int(m["id"]), "source": "curseforge",
            "title": m.get("name", str(m["id"])), "desc": m.get("summary", ""),
            "icon_url": logo.get("thumbnailUrl") or logo.get("url") or "",
            "downloads": int(m.get("downloadCount", 0)),
            "tags": [c.get("name", "") for c in (m.get("categories") or []) if c.get("name")][:3],
            "author": authors[0].get("name", "") if authors else "",
            "compatible": any(ok(i.get("gameVersion", "")) for i in idx) if idx else True}


def search(query: str = "", category_id: int | None = None, sort: str = "downloads", offset: int = 0,
           limit: int = 20, class_id: int = CLASS_MODS, compatible_only: bool = True,
           mc: str | None = None) -> tuple[list[dict], int]:
    """Mods: nur fuer Version mc (Standard MC_VERSION). Modpacks: alle Fabric-Packs, 'compatible' zeigt, ob sie
    zu einer vom Launcher unterstuetzten Version gehoeren (die Oberflaeche blendet den Rest aus)."""
    pack = class_id == CLASS_PACKS
    mc_given = mc
    mc = mc or be.MC_VERSION
    params = {"gameId": GAME_ID, "classId": class_id, "searchFilter": query.strip(),
              "sortField": SORTS.get(sort, 6), "sortOrder": "desc", "index": max(0, offset), "pageSize": limit}
    if pack:
        params["modLoaderType"] = LOADER_FABRIC
        if mc_given:
            params["gameVersion"] = mc_given
    elif compatible_only:
        params["gameVersion"] = mc
        if class_id == CLASS_MODS:
            params["modLoaderType"] = LOADER_FABRIC
    if category_id:
        params["categoryId"] = category_id
    data = _get("/mods/search", **params)
    ok = be.is_supported_version if pack else (lambda v: v == mc)
    hits = [_hit(m, ok) for m in data.get("data", [])]
    total = int((data.get("pagination") or {}).get("totalCount", len(hits)))
    return hits, min(total, 10000)    # CurseForge laesst nur die ersten 10000 Treffer abrufen


_cat_cache: dict[int, list] = {}


def categories(class_id: int = CLASS_MODS) -> list[tuple[str, int]]:
    if class_id not in _cat_cache:
        data = _get("/categories", gameId=GAME_ID, classId=class_id).get("data", [])
        _cat_cache[class_id] = sorted(((c["name"], int(c["id"])) for c in data
                                       if int(c.get("parentCategoryId") or 0) == class_id),
                                      key=lambda x: x[0].lower())
    return _cat_cache[class_id]


def _release_rank(f: dict) -> tuple:
    return (1 if f.get("releaseType") == 1 else 0, f.get("fileDate", ""))


def pick_file(mod_id: int, mc: str | None = None) -> dict | None:
    """Neueste passende Datei (bevorzugt Release) fuer Minecraft + Fabric."""
    data = _get(f"/mods/{mod_id}/files", gameVersion=mc or be.MC_VERSION, modLoaderType=LOADER_FABRIC,
                pageSize=50).get("data", [])
    return max(data, key=_release_rank) if data else None


def pick_plain_file(mod_id: int, mc: str) -> tuple[dict | None, bool]:
    """Datei fuer Ressourcenpakete/Shader (kein Loader noetig). (Datei, passt_genau_zur_Version)."""
    data = _get(f"/mods/{mod_id}/files", gameVersion=mc, pageSize=50).get("data", [])
    if data:
        return max(data, key=_release_rank), True
    data = _get(f"/mods/{mod_id}/files", pageSize=50).get("data", [])
    return (max(data, key=_release_rank), False) if data else (None, False)


def pick_pack_file(mod_id: int) -> dict | None:
    """Neueste Modpack-Datei (Fabric) fuer irgendeine vom Launcher unterstuetzte Minecraft-Version."""
    data = _get(f"/mods/{mod_id}/files", modLoaderType=LOADER_FABRIC, pageSize=50).get("data", [])
    data = [f for f in data if any(be.is_supported_version(v) for v in f.get("gameVersions", []))]
    return max(data, key=_release_rank) if data else None


def file_entry(f: dict) -> dict | None:
    """Download-Eintrag im gleichen Format wie bei Modrinth. None, wenn der Autor Downloads ausserhalb sperrt."""
    url = f.get("downloadUrl")
    if not url:
        return None
    sha1 = next((h.get("value") for h in f.get("hashes", []) if h.get("algo") == 1), None)
    return {"filename": f["fileName"], "url": url, "hashes": {"sha1": sha1} if sha1 else {}, "primary": True}


def resolve(mod_id: int, found: dict, log, mc: str | None = None) -> None:
    """Wie backend._resolve, nur fuer CurseForge: Mod + benoetigte Abhaengigkeiten in 'found' eintragen."""
    pid = f"cf:{mod_id}"
    if pid in found or mod_id == FABRIC_API_ID:
        return
    f = pick_file(mod_id, mc)
    if f is None:
        log(f"  ! CurseForge-Mod {mod_id} gibt es nicht fuer {mc or be.MC_VERSION}/Fabric - uebersprungen")
        return
    if f.get("fileName", "").lower().startswith("fabric-api"):
        return
    entry = file_entry(f)
    if entry is None:
        log(f"  ! {f.get('fileName', mod_id)}: Der Autor erlaubt den Download nur auf curseforge.com - uebersprungen")
        return
    found[pid] = {"project_id": pid, "files": [entry]}
    for dep in f.get("dependencies", []):
        if dep.get("relationType") == 3 and dep.get("modId"):    # 3 = benoetigt
            resolve(int(dep["modId"]), found, log, mc)


def files_by_id(file_ids: list[int]) -> dict[int, dict]:
    out: dict[int, dict] = {}
    for i in range(0, len(file_ids), 100):
        for f in _post("/mods/files", {"fileIds": file_ids[i:i + 100]}).get("data", []):
            out[int(f["id"])] = f
    return out
