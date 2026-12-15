"""Texture-Pack-Mischer: Resource Packs analysieren und aus einzelnen Items ein eigenes Pack zusammenbauen."""
from __future__ import annotations

import io
import json
import re
import zipfile
from pathlib import Path

MATS_TOOL = [("wooden", "Holz"), ("stone", "Stein"), ("copper", "Kupfer"), ("iron", "Eisen"), ("golden", "Gold"),
             ("diamond", "Diamant"), ("netherite", "Netherit")]
MATS_ARMOR = [("leather", "Leder"), ("chainmail", "Kette"), ("copper", "Kupfer"), ("iron", "Eisen"),
              ("golden", "Gold"), ("diamond", "Diamant"), ("netherite", "Netherit"), ("turtle", "Schildkroete")]
ARMOR_WORN = [("leather", "Leder"), ("chainmail", "Kette"), ("copper", "Kupfer"), ("iron", "Eisen"),
              ("gold", "Gold"), ("diamond", "Diamant"), ("netherite", "Netherit"), ("turtle_scute", "Schildkroete")]
T = "textures/"


def _item(iid, cat, label, *files):
    return {"id": iid, "cat": cat, "label": label, "files": [T + f for f in files], "main": T + files[0]}


def build_items() -> list[dict]:
    out: list[dict] = []
    for tool, cat, de in (("sword", "Schwerter", "Schwert"), ("axe", "Aexte", "Axt"),
                          ("pickaxe", "Spitzhacken", "Spitzhacke"), ("shovel", "Schaufeln", "Schaufel"),
                          ("hoe", "Hacken", "Hacke")):
        for m, mde in MATS_TOOL:
            out.append(_item(f"{m}_{tool}", cat, f"{mde}-{de}", f"item/{m}_{tool}.png"))
    for piece, pde in (("helmet", "Helm"), ("chestplate", "Brustplatte"), ("leggings", "Hose"), ("boots", "Schuhe")):
        for m, mde in MATS_ARMOR:
            if m == "turtle" and piece != "helmet":
                continue
            out.append(_item(f"{m}_{piece}", "Ruestung", f"{mde}-{pde}", f"item/{m}_{piece}.png"))
    for m, mde in ARMOR_WORN:
        out.append(_item(f"worn_{m}", "Ruestung (getragen)", f"{mde}-Ruestung am Koerper",
                         f"entity/equipment/humanoid/{m}.png", f"entity/equipment/humanoid_leggings/{m}.png",
                         f"models/armor/{m}_layer_1.png", f"models/armor/{m}_layer_2.png"))
    out.append(_item("shield", "Ruestung (getragen)", "Schild", "entity/shield/shield_base.png",
                     "entity/shield_base_nopattern.png", "item/shield.png"))
    out.append(_item("elytra", "Ruestung (getragen)", "Elytra", "entity/equipment/wings/elytra.png",
                     "entity/elytra.png", "item/elytra.png"))
    out.append(_item("bow", "Bogen & Armbrust", "Bogen", "item/bow.png", "item/bow_pulling_0.png",
                     "item/bow_pulling_1.png", "item/bow_pulling_2.png"))
    out.append(_item("crossbow", "Bogen & Armbrust", "Armbrust", "item/crossbow_standard.png",
                     "item/crossbow_pulling_0.png", "item/crossbow_pulling_1.png", "item/crossbow_pulling_2.png",
                     "item/crossbow_arrow.png", "item/crossbow_firework.png"))
    out.append(_item("arrow", "Bogen & Armbrust", "Pfeil", "item/arrow.png"))
    out.append(_item("spectral_arrow", "Bogen & Armbrust", "Leuchtpfeil", "item/spectral_arrow.png"))
    out.append(_item("trident", "Bogen & Armbrust", "Dreizack", "item/trident.png"))
    out.append(_item("mace", "Schwerter", "Streitkolben", "item/mace.png"))
    out.append(_item("fishing_rod", "Werkzeug", "Angel", "item/fishing_rod.png", "item/fishing_rod_cast.png"))
    out.append(_item("flint_and_steel", "Werkzeug", "Feuerzeug", "item/flint_and_steel.png"))
    out.append(_item("shears", "Werkzeug", "Schere", "item/shears.png"))
    out.append(_item("water_bucket", "Werkzeug", "Wassereimer", "item/water_bucket.png"))
    out.append(_item("lava_bucket", "Werkzeug", "Lavaeimer", "item/lava_bucket.png"))
    out.append(_item("totem", "Werkzeug", "Totem der Unsterblichkeit", "item/totem_of_undying.png"))
    out.append(_item("ender_pearl", "Werkzeug", "Enderperle", "item/ender_pearl.png"))
    out.append(_item("xp_bottle", "Werkzeug", "Erfahrungsfläschchen", "item/experience_bottle.png"))
    out.append(_item("tnt", "TNT & Minecart", "TNT", "block/tnt_side.png", "block/tnt_top.png", "block/tnt_bottom.png"))
    for iid, de in (("minecart", "Lore"), ("chest_minecart", "Truhenlore"), ("tnt_minecart", "TNT-Lore"),
                    ("hopper_minecart", "Trichterlore"), ("furnace_minecart", "Ofenlore")):
        out.append(_item(iid, "TNT & Minecart", de, f"item/{iid}.png"))
    out.append(_item("rail", "TNT & Minecart", "Schiene", "block/rail.png", "block/rail_corner.png"))
    out.append(_item("powered_rail", "TNT & Minecart", "Antriebsschiene", "block/powered_rail.png",
                     "block/powered_rail_on.png"))
    out.append(_item("end_crystal", "Kristalle & Bloecke", "Enderkristall", "entity/end_crystal/end_crystal.png",
                     "entity/end_crystal/end_crystal_beam.png", "item/end_crystal.png"))
    out.append(_item("obsidian", "Kristalle & Bloecke", "Obsidian", "block/obsidian.png"))
    out.append(_item("crying_obsidian", "Kristalle & Bloecke", "Weinender Obsidian", "block/crying_obsidian.png"))
    out.append(_item("respawn_anchor", "Kristalle & Bloecke", "Wiederbelebungsanker", "block/respawn_anchor_top.png",
                     "block/respawn_anchor_top_off.png", "block/respawn_anchor_bottom.png",
                     *[f"block/respawn_anchor_side{i}.png" for i in range(5)]))
    out.append(_item("glowstone", "Kristalle & Bloecke", "Leuchtstein", "block/glowstone.png"))
    out.append(_item("amethyst", "Kristalle & Bloecke", "Amethystblock", "block/amethyst_block.png"))
    out.append(_item("ancient_debris", "Kristalle & Bloecke", "Antiker Schutt", "block/ancient_debris_top.png",
                     "block/ancient_debris_side.png"))
    out.append(_item("netherite_block", "Kristalle & Bloecke", "Netherit-Block", "block/netherite_block.png"))
    out.append(_item("diamond_block", "Kristalle & Bloecke", "Diamantblock", "block/diamond_block.png"))
    out.append(_item("diamond", "Kristalle & Bloecke", "Diamant", "item/diamond.png"))
    out.append(_item("netherite_ingot", "Kristalle & Bloecke", "Netherit-Barren", "item/netherite_ingot.png"))
    for iid, de in (("golden_apple", "Goldener Apfel"), ("enchanted_golden_apple", "Verzauberter goldener Apfel"),
                    ("apple", "Apfel"), ("golden_carrot", "Goldene Karotte"), ("cooked_beef", "Steak"),
                    ("cooked_porkchop", "Gebratenes Schweinefleisch"), ("bread", "Brot"),
                    ("glistering_melon_slice", "Glitzernde Melone"), ("carrot", "Karotte"),
                    ("baked_potato", "Ofenkartoffel"), ("cooked_chicken", "Gebratenes Haehnchen"),
                    ("chorus_fruit", "Chorusfrucht"), ("potion", "Trank"), ("splash_potion", "Wurftrank")):
        out.append(_item(iid, "Essen & Traenke", de, f"item/{iid}.png"))
    return out


ITEMS = build_items()
CATEGORIES = list(dict.fromkeys(i["cat"] for i in ITEMS))
BY_ID = {i["id"]: i for i in ITEMS}


# ------------------------------------------------------------------ Packs lesen
class Pack:
    """Ein Resource Pack als .zip oder Ordner."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.name = self.path.stem if self.path.is_file() else self.path.name
        self._zip = None
        self._names: set[str] = set()
        self._prefix = ""
        if self.path.is_file():
            self._zip = zipfile.ZipFile(self.path)
            names = [n for n in self._zip.namelist() if not n.endswith("/")]
        else:
            names = [str(p.relative_to(self.path)).replace("\\", "/") for p in self.path.rglob("*") if p.is_file()]
        # Manche Packs haben noch einen Ordner um alles herum
        for n in names:
            if n.endswith("pack.mcmeta") and n.count("/") <= 1:
                self._prefix = n[:-len("pack.mcmeta")]
                break
        self._names = {n[len(self._prefix):] for n in names if n.startswith(self._prefix)}

    def has(self, rel: str) -> bool:
        return "assets/minecraft/" + rel in self._names

    def read(self, rel: str) -> bytes:
        full = "assets/minecraft/" + rel
        if self._zip is not None:
            return self._zip.read(self._prefix + full)
        return (self.path / (self._prefix + full)).read_bytes()

    def read_root(self, name: str) -> bytes | None:
        if name not in self._names:
            return None
        if self._zip is not None:
            return self._zip.read(self._prefix + name)
        return (self.path / (self._prefix + name)).read_bytes()

    def close(self):
        if self._zip is not None:
            self._zip.close()

    def provides(self, item: dict) -> bool:
        return self.has(item["main"]) or any(self.has(f) for f in item["files"][:1])

    def provided_items(self) -> list[str]:
        return [i["id"] for i in ITEMS if any(self.has(f) for f in i["files"])]


def scan_folder(folder: Path) -> list[Path]:
    """Alle Resource Packs (.zip oder Ordner mit pack.mcmeta) in einem Ordner."""
    out = []
    if not folder.is_dir():
        return out
    for p in sorted(folder.iterdir(), key=lambda x: x.name.lower()):
        if p.name.startswith("LegendenInsel-Mix"):
            continue
        if p.is_file() and p.suffix.lower() == ".zip":
            out.append(p)
        elif p.is_dir() and ((p / "pack.mcmeta").exists() or (p / "assets").is_dir()):
            out.append(p)
    return out


def coverage(packs: list[Pack]) -> dict[str, list[str]]:
    """item_id -> Namen der Packs, die dieses Item haben."""
    return {i["id"]: [p.name for p in packs if any(p.has(f) for f in i["files"])] for i in ITEMS}


# ------------------------------------------------------------------ Pack bauen
MIX_NAME = "LegendenInsel-Mix.zip"


def _pack_meta(packs_by_name: dict[str, Pack], used: list[str]) -> bytes:
    pack_section = None
    for n in used:
        raw = packs_by_name[n].read_root("pack.mcmeta")
        if raw:
            try:
                pack_section = dict(json.loads(raw.decode("utf-8-sig"))["pack"])
                break
            except (ValueError, KeyError, TypeError):
                continue
    if pack_section is None:
        pack_section = {"pack_format": 75}
    pack_section["description"] = "Legenden Insel - dein Texture-Mix"
    return json.dumps({"pack": pack_section}, indent=1).encode("utf-8")


def build_mix(selection: dict[str, str], packs: list[Pack], dest: Path) -> dict:
    """selection: item_id -> Pack-Name. Schreibt das Mix-Pack. Gibt {'items': n, 'files': n} zurueck."""
    by_name = {p.name: p for p in packs}
    used: list[str] = []
    files = 0
    items = 0
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for iid, pname in selection.items():
            item, pack = BY_ID.get(iid), by_name.get(pname)
            if not item or not pack:
                continue
            got = 0
            for rel in item["files"]:
                for suffix in ("", ".mcmeta"):
                    if pack.has(rel + suffix):
                        z.writestr("assets/minecraft/" + rel + suffix, pack.read(rel + suffix))
                        got += 1
            if got:
                files += got
                items += 1
                if pname not in used:
                    used.append(pname)
        z.writestr("pack.mcmeta", _pack_meta(by_name, used))
    return {"items": items, "files": files}


def activate_in_options(options_file: Path, pack_file: str = MIX_NAME) -> bool:
    """Mix-Pack in options.txt ganz oben (hoechste Prioritaet) einschalten. False, wenn es keine options.txt gibt."""
    if not options_file.exists():
        return False
    entry = f"file/{pack_file}"
    lines = options_file.read_text(encoding="utf-8").splitlines()
    done = False
    for i, line in enumerate(lines):
        if line.startswith("resourcePacks:"):
            try:
                cur = json.loads(line.split(":", 1)[1])
            except ValueError:
                cur = ["vanilla"]
            cur = [c for c in cur if c != entry] + [entry]
            lines[i] = "resourcePacks:" + json.dumps(cur)
            done = True
    if not done:
        lines.append("resourcePacks:" + json.dumps(["vanilla", entry]))
    options_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True


def thumbnail_bytes(pack: Pack, item: dict) -> bytes | None:
    """PNG-Bytes der Vorschau (erste vorhandene Datei des Items)."""
    for rel in item["files"]:
        if rel.startswith(T + "item/") or rel.startswith(T + "block/") or rel.startswith(T + "entity/"):
            if pack.has(rel):
                return pack.read(rel)
    return None
