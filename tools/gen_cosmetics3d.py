"""Erzeugt launcher/cosmetics3d.py aus dem Mod-Code (Katalog + Quader der 3D-Modelle + Durchschnittsfarben)."""
import re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
J = ROOT / "mod26/src/client/java/de/legendeninsel"
TEX = ROOT / "mod26/src/main/resources/assets/legendeninsel/textures/cosmetics"
mod = (J / "modules/CosmeticsModule.java").read_text(encoding="utf-8")
models = (J / "render/CosmeticModels.java").read_text(encoding="utf-8")

# ---- Katalog
items = []
for m in re.finditer(r'(?:model\(|new Item\()"(\w+)",\s*"([^"]+)",\s*"([^"]*)",\s*(?:Type\.(\w+),\s*)?0x([0-9A-Fa-f]{8})(?:,\s*"(\w+)")?', mod, re.S):
    i, name, desc, typ, col, slot = m.groups()
    items.append({"id": i, "name": re.sub(r"\s*\((3D|animiert)\)", "", name), "desc": desc,
                  "type": (typ or "MODEL").lower(), "slot": slot or "", "animated": "animiert" in name,
                  "color": tuple(int(col[k:k + 2], 16) for k in (2, 4, 6))})


def avg_color(i, fallback):
    for n in (f"{i}.png", f"{i}_f0.png"):
        p = TEX / n
        if p.exists():
            im = Image.open(p).convert("RGBA")
            px = [q for q in im.getdata() if q[3] > 200]
            if px:
                k = len(px)
                return tuple(sum(q[c] for q in px) // k for c in range(3))
    return fallback


def rows(txt):
    out = []
    for r in re.finditer(r"\{\s*(-?[\d.]+f?(?:,\s*-?[\d.]+f?){5})\s*\}", txt):
        out.append([float(v.rstrip("f")) for v in r.group(1).split(",")])
    return out


def conv(b, dx=0.0, dy=0.0, dz=0.0):
    """Java-Quader (x,y,z,w,h,d) -> Skin3D-Koordinaten (x0,y0,z0,x1,y1,z1); Ursprung = Halsansatz y=24."""
    x, y, z, w, h, d = b
    return (round(x + dx, 3), round(24 - (y + dy) - h, 3), round(-(z + dz) - d, 3),
            round(x + dx + w, 3), round(24 - (y + dy), 3), round(-(z + dz), 3))


data = {}
for m in re.finditer(r'MODELS\.put\("(\w+)",(.*?)(?=\n        MODELS\.put|\n        for \(String|\n        //|\n    \}\n)', models, re.S):
    i, body = m.groups()
    if i.startswith("wings_") or i.startswith("pet_") or "capeModel" in body or i.startswith("cape"):
        continue
    bx = rows(body)
    if not bx:
        continue
    data[i] = {"parent": "head" if ("headModel" in body or 'Model("%s", true' % i in body) else "body",
               "boxes": [conv(b) for b in bx]}
# Baender (band(...)-Hilfe)
band = [(-4.5, -6.8, -4.5, 9, 1.8, 1), (-4.5, -6.8, 3.5, 9, 1.8, 1), (-4.5, -6.8, -3.5, 1, 1.8, 7), (3.5, -6.8, -3.5, 1, 1.8, 7)]
for i in ("band_red", "band_blue", "band_gold", "band_pink", "band_rainbow"):
    data[i] = {"parent": "head", "boxes": [conv(b) for b in band]}
data["band_ninja"] = {"parent": "head", "boxes": [conv(b) for b in band + [(-2, -6.3, 4.5, 1.5, 5, 0.6), (0.6, -6.3, 4.5, 1.5, 6.5, 0.6)]]}
data["band_flame"] = {"parent": "head", "boxes": [conv(b) for b in band + [(-1, -8.8, -4.6, 2, 2, 0.8), (-3, -8.2, -4.6, 1.6, 1.4, 0.8), (1.4, -8.2, -4.6, 1.6, 1.4, 0.8)]]}
# Capes
for i in [it["id"] for it in items if it["id"].startswith("cape")]:
    data[i] = {"parent": "cape", "boxes": [conv((-5, 0, 2.2, 10, 16, 1))]}
# Fluegel
WINGS = {"wings_angel": ([15, 14, 12, 9, 6], 2.8, 0.6, 24), "wings_dragon": ([20, 18, 15, 11, 7], 3.2, 0.6, 29),
         "wings_butterfly": ([10, 13, 11, 7], 3.4, 0.5, 20), "wings_bat": ([16, 14, 11, 8, 5], 2.6, 0.4, 31),
         "wings_fairy": ([9, 12, 10, 6], 2.8, 0.3, 17), "wings_aurora": ([14, 15, 13, 10, 7], 3.0, 0.5, 26)}
for i, (lens, h, th, spread) in WINGS.items():
    sides = {}
    for side in (-1, 1):
        px, py, pz = side * 1.2, 2.0, 2.4
        bl = []
        for k, ln in enumerate(lens):
            y = -3 + k * (h - 0.2)
            x = -ln if side < 0 else 0
            bl.append(conv((x, y, 0, ln, h, th), px, py, pz))
        sides["r" if side < 0 else "l"] = {"pivot": (px, 24 - py, -pz), "boxes": bl}
    data[i] = {"parent": "wings", "sides": sides, "spread": spread}
# Begleiter
PETS = {"pet_slime": [(-2, -2, -2, 4, 4, 4)], "pet_ghost": [(-2, -3, -1.5, 4, 5, 3), (-1.5, 2, -1, 3, 1.5, 2)],
        "pet_chick": [(-2, -2, -2, 4, 4, 4), (-1.5, -5, -1.5, 3, 3, 3), (-0.6, -4, -2.4, 1.2, 0.8, 0.9)],
        "pet_crystal": [(-1.5, -4, -1.5, 3, 8, 3), (-2.5, -1, -2.5, 5, 2, 5)]}
for i, bl in PETS.items():
    data[i] = {"parent": "pet", "boxes": [conv(b, -9, -4, 0) for b in bl]}

by_id = {it["id"]: it for it in items}
for i, d in data.items():
    base = by_id.get(i, {}).get("color", (200, 200, 200))
    d["color"] = avg_color(i, base)
    if i.startswith("cape"):   # Muster der Aussenseite (10 x 16) fuer die Vorschau im Launcher
        frames = []
        for f in (0, 2, 4, 6):
            fp = TEX / (f"{i}_f{f}.png" if (TEX / f"{i}_f0.png").exists() else f"{i}.png")
            if not fp.exists():
                continue
            im = Image.open(fp).convert("RGB")
            frames.append("".join("%02x%02x%02x" % im.getpixel((12 + x, 1 + y)) for y in range(16) for x in range(10)))
            if not (TEX / f"{i}_f0.png").exists():
                break
        if frames:
            d["frames"] = frames

out = ["\"\"\"AUTOMATISCH ERZEUGT von tools/gen_cosmetics3d.py - nicht von Hand aendern.\"\"\"", "", "CATALOG = ["]
for it in items:
    out.append("    %r," % (it,))
out.append("]\n\nMODELS = {")
for i, d in data.items():
    out.append("    %r: %r," % (i, d))
out.append("}\n")
(ROOT / "launcher/cosmetics3d.py").write_text("\n".join(out), encoding="utf-8")
print(len(items), "Eintraege,", len(data), "Modelle")
