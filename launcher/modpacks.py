"""Modpacks von Modrinth (.mrpack) und CurseForge (manifest.json) als eigenes Profil installieren.

Der Launcher spielt eine feste Minecraft-Version mit Fabric. Ein Modpack laesst sich nur installieren, wenn es
genau dafuer gebaut ist - andere Packs kann man ansehen, aber nicht installieren."""
from __future__ import annotations

import json
import os
import re
import shutil
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

import requests

import backend as be

Progress = Callable[[float, str], None]
SKIP_SUFFIX = (".exe", ".bat", ".cmd", ".ps1", ".sh", ".dll", ".msi", ".com", ".scr", ".vbs")
SKIP_NAMES = {"options.txt", "servers.dat", "servers.dat_old"}      # eigene Einstellungen/Serverliste bleiben
MAX_ENTRIES, MAX_BYTES = 60_000, 3 * 1024 ** 3


class PackError(RuntimeError):
    """Verstaendliche Meldung fuer die Oberflaeche."""


def safe_path(base: Path, rel: str) -> Path | None:
    """Pfad innerhalb von base - None bei '..', absoluten Pfaden oder Laufwerksbuchstaben."""
    rel = rel.replace("\\", "/").lstrip("/")
    if not rel or re.match(r"^[A-Za-z]:", rel) or ".." in rel.split("/"):
        return None
    root = base.resolve()
    p = (root / rel).resolve()
    return p if root in p.parents else None


def extract_overrides(zf: zipfile.ZipFile, prefix: str, target: Path) -> int:
    """Entpackt 'overrides/' (o.ae.) ins Profil. Gibt die Zahl der Dateien zurueck."""
    n, total = 0, 0
    infos = [i for i in zf.infolist() if i.filename.startswith(prefix) and not i.is_dir()]
    if len(infos) > MAX_ENTRIES:
        raise PackError("Das Modpack enthaelt unglaublich viele Dateien - abgebrochen.")
    for info in infos:
        rel = info.filename[len(prefix):]
        low = rel.lower()
        if low.endswith(SKIP_SUFFIX) or rel.rsplit("/", 1)[-1] in SKIP_NAMES:
            continue
        dest = safe_path(target, rel)
        if dest is None:
            continue
        total += info.file_size
        if total > MAX_BYTES:
            raise PackError("Das Modpack ist entpackt zu gross - abgebrochen.")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(info) as src, dest.open("wb") as out:
            shutil.copyfileobj(src, out)
        n += 1
    return n


def _is_fabric_api(name: str) -> bool:
    return name.lower().replace("_", "-").startswith("fabric-api")


def _fetch_all(jobs: list[dict], mods_root: Path, progress: Progress) -> list[str]:
    """jobs: {path (relativ zum Profil), urls, sha1}. Laedt parallel. Gibt Fehlermeldungen zurueck."""
    errors: list[str] = []
    done = [0]

    def one(job: dict) -> None:
        dest = safe_path(mods_root, job["path"])
        if dest is None or dest.name.lower().endswith(SKIP_SUFFIX):
            return
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and (not job.get("sha1") or be._sha1(dest) == job["sha1"]):
            return
        last: Exception | None = None
        for url in job["urls"]:
            try:
                be._download(url, dest, job.get("sha1"))
                return
            except (requests.RequestException, RuntimeError, OSError) as e:
                last = e
        errors.append(f"{dest.name}: {last.__class__.__name__ if last else 'kein Link'}")

    with ThreadPoolExecutor(max_workers=6) as ex:
        futures = [ex.submit(one, j) for j in jobs]
        for fut in futures:
            fut.result()
            done[0] += 1
            progress(0.15 + 0.8 * done[0] / max(1, len(jobs)), f"Mods laden ({done[0]}/{len(jobs)})")
    return errors


# ------------------------------------------------------------------ Modrinth (.mrpack)
def mrpack_jobs(index: dict) -> list[dict]:
    jobs = []
    for f in index.get("files", []):
        env = f.get("env") or {}
        if env.get("client") == "unsupported":
            continue
        path = str(f.get("path", ""))
        if _is_fabric_api(path.rsplit("/", 1)[-1]):
            continue
        jobs.append({"path": path, "urls": [u for u in f.get("downloads", []) if u.startswith("https://")],
                     "sha1": (f.get("hashes") or {}).get("sha1")})
    return jobs


def _unsupported(mc: str | None, loaders: str) -> PackError:
    return PackError(f"Dieses Modpack ist fuer Minecraft {mc or '?'} ({loaders or '?'}). Der Launcher kann Fabric-Packs "
                     f"ab Minecraft {be.MIN_MC} starten.")


def check_mrpack(index: dict) -> str:
    """Gibt die Minecraft-Version des Packs zurueck oder wirft PackError."""
    deps = index.get("dependencies", {})
    mc = deps.get("minecraft")
    if not mc or not be.is_supported_version(mc) or "fabric-loader" not in deps:
        raise _unsupported(mc, ", ".join(k for k in deps if k != "minecraft"))
    return mc


def _modrinth_pack_file(slug: str) -> tuple[str, str, str | None]:
    r = be._get(f"/project/{slug}/version", loaders=json.dumps(["fabric"]))
    r.raise_for_status()
    versions = [v for v in r.json() if any(be.is_supported_version(g) for g in v.get("game_versions", []))]
    pool = [v for v in versions if v.get("version_type") == "release"] or versions
    if not pool:
        raise PackError(f"Dieses Modpack gibt es nicht fuer Fabric ab Minecraft {be.MIN_MC}.")
    files = pool[0]["files"]
    f = next((x for x in files if x["filename"].endswith(".mrpack")), files[0])
    return f["url"], f["filename"], (f.get("hashes") or {}).get("sha1")


# ------------------------------------------------------------------ CurseForge (manifest.json)
def check_cf_manifest(m: dict) -> str:
    mc = (m.get("minecraft") or {}).get("version")
    loaders = [str(x.get("id", "")) for x in (m.get("minecraft") or {}).get("modLoaders", [])]
    if not mc or not be.is_supported_version(mc) or not any(x.startswith("fabric") for x in loaders):
        raise _unsupported(mc, ", ".join(loaders))
    return mc


def cf_manifest_jobs(manifest: dict) -> tuple[list[dict], list[str]]:
    import curseforge as cf
    wanted = [int(f["fileID"]) for f in manifest.get("files", []) if f.get("required", True)]
    info = cf.files_by_id(wanted)
    jobs, skipped = [], []
    for fid in wanted:
        f = info.get(fid)
        if not f:
            skipped.append(f"Datei {fid}")
            continue
        if _is_fabric_api(f.get("fileName", "")):
            continue
        entry = cf.file_entry(f)
        if entry is None:
            skipped.append(f"{f.get('fileName', fid)} (Download vom Autor gesperrt)")
            continue
        jobs.append({"path": "mods/" + entry["filename"], "urls": [entry["url"]],
                     "sha1": entry["hashes"].get("sha1")})
    return jobs, skipped


# ------------------------------------------------------------------ Installation
def installed_profile(cfg, hit: dict) -> dict | None:
    key = pack_key(hit)
    return next((p for p in cfg.profiles if (p.get("pack") or {}).get("key") == key), None)


def pack_key(hit: dict) -> str:
    return f"cf:{hit['cf_id']}" if hit.get("source") == "curseforge" else f"mr:{hit['slug']}"


def install(cfg, hit: dict, progress: Progress) -> dict:
    """Laedt das Modpack, legt ein neues Profil an und aktiviert es. Gibt das Profil zurueck.
    Wirft PackError mit einer verstaendlichen Meldung."""
    tmp_dir = be.data_dir() / "packs"
    tmp_dir.mkdir(exist_ok=True)
    source = hit.get("source", "modrinth")
    pr: dict | None = None
    progress(0.02, "Modpack-Datei suchen ...")
    try:
        if source == "curseforge":
            import curseforge as cf
            cf.KEY = cfg.eff_cf_key
            f = cf.pick_pack_file(int(hit["cf_id"]))
            if not f:
                raise PackError(f"Dieses Modpack gibt es nicht fuer Fabric ab Minecraft {be.MIN_MC}.")
            entry = cf.file_entry(f)
            if entry is None:
                raise PackError("Der Autor erlaubt den Download dieses Modpacks nur auf curseforge.com.")
            url, fname, sha1 = entry["url"], entry["filename"], entry["hashes"].get("sha1")
        else:
            url, fname, sha1 = _modrinth_pack_file(hit["slug"])
        archive = tmp_dir / re.sub(r"[^A-Za-z0-9._-]", "_", fname)[:80]
        progress(0.05, "Modpack herunterladen ...")
        be._download(url, archive, sha1)
        with zipfile.ZipFile(archive) as zf:
            if source == "curseforge":
                manifest = json.loads(zf.read("manifest.json").decode("utf-8-sig"))
                mcv = check_cf_manifest(manifest)
                prefix = str(manifest.get("overrides") or "overrides").strip("/") + "/"
                progress(0.1, "Mod-Liste von CurseForge holen ...")
                jobs, skipped = cf_manifest_jobs(manifest)
                name = str(manifest.get("name") or hit["title"])
            else:
                index = json.loads(zf.read("modrinth.index.json").decode("utf-8-sig"))
                mcv = check_mrpack(index)
                prefix, jobs, skipped = "overrides/", mrpack_jobs(index), []
                name = str(index.get("name") or hit["title"])
            pr = _new_pack_profile(cfg, name or hit["title"], hit, mcv)
            root = be.profile_dir(pr)
            errors = _fetch_all(jobs, root, progress)
            progress(0.96, "Konfiguration entpacken ...")
            extract_overrides(zf, prefix, root)
            if source != "curseforge":
                extract_overrides(zf, "client-overrides/", root)
    except zipfile.BadZipFile as e:
        raise PackError("Die Modpack-Datei ist beschaedigt.") from e
    except KeyError as e:
        raise PackError("Die Modpack-Datei hat ein unbekanntes Format.") from e
    except requests.RequestException as e:
        raise PackError(f"Keine Verbindung ({e.__class__.__name__}). Internet pruefen und nochmal versuchen.") from e
    except Exception:
        if pr is not None:                      # halb installiertes Profil nicht stehen lassen
            be.delete_profile(cfg, pr["id"])
        raise
    notes = skipped + errors
    pr["pack"]["problems"] = notes[:30]
    cfg.save()
    be.dedupe_jars(root / "mods", set(), be.append_log)
    progress(1.0, "Fertig")
    if notes:
        be.append_log("[Modpack] Nicht geladen: " + "; ".join(notes[:30]))
    return pr


def _new_pack_profile(cfg, name: str, hit: dict, mcv: str) -> dict:
    name = re.sub(r"[^\w .+()\-]", "", name, flags=re.UNICODE).strip()[:26] or "Modpack"
    candidate, n = name, 2
    while any(p["name"].lower() == candidate.lower() for p in cfg.profiles):
        candidate, n = f"{name[:22]} {n}", n + 1
    pr = be.create_profile(cfg, candidate)
    pr["mc_version"] = mcv
    pr["mods"] = {m.slug: False for m in be.CATALOG}       # sonst doppelte Mods (z.B. Sodium zweimal)
    pr["pack"] = {"key": pack_key(hit), "title": hit.get("title", name), "source": hit.get("source", "modrinth"),
                  "problems": []}
    cfg.save()
    return pr
