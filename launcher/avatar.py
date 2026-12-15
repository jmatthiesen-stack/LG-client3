"""Animierte Vorschau-Figur: Emotes (Posen) und Kosmetik als Quader, gezeichnet mit skin3d."""
from __future__ import annotations

import math

import cosmetics3d
import skin3d

EMOTES = [i for i in cosmetics3d.CATALOG if i["type"] == "emote"]
SLOT_ORDER = ["cape", "back", "pack", "head", "band", "face", "pet"]
SLOT_LABEL = {"cape": "Capes", "back": "Fluegel", "pack": "Ruecken", "head": "Huete", "band": "Stirnbaender",
              "face": "Gesicht", "pet": "Begleiter"}


def idle_pose(t: float) -> dict:
    b = math.sin(t * 2.0)
    return {"rarm": (0, 0, -4 - 2 * b), "larm": (0, 0, 4 + 2 * b), "head": (2 * b, 0, 0)}


def emote_pose(name: str | None, t: float) -> dict:
    """Haltung der Figur zum Zeitpunkt t (Sekunden). Ohne Emote: ruhiges Atmen."""
    s, s2 = math.sin(t * 12), math.sin(t * 6)
    if name == "walk":
        w = math.sin(t * 7) * 32
        return {"rarm": (w, 0, -3), "larm": (-w, 0, 3), "rleg": (-w, 0, 0), "lleg": (w, 0, 0)}
    if name == "wave":
        return {"rarm": (-165, 0, -20 + 22 * s), "larm": (0, 0, 5), "head": (0, 0, 4)}
    if name == "applause":
        k = (s + 1) / 2
        return {"rarm": (-78, 8 + 22 * k, 0), "larm": (-78, -8 - 22 * k, 0), "head": (8, 0, 0)}
    if name in ("party", "cheer"):
        return {"rarm": (-165, 0, -15 - 12 * s), "larm": (-165, 0, 15 + 12 * s), "head": (-12, 0, 0),
                "dy": abs(math.sin(t * 6)) * 1.2}
    if name == "love":
        return {"rarm": (-62, 38, 0), "larm": (-62, -38, 0), "head": (0, 0, 8 * s2)}
    if name == "dance":
        return {"root_yaw": 28 * s2, "rarm": (-120 + 45 * s, 0, -18), "larm": (-120 - 45 * s, 0, 18),
                "rleg": (28 * s, 0, 0), "lleg": (-28 * s, 0, 0), "head": (0, -14 * s2, 0),
                "dy": abs(math.sin(t * 6)) * 0.9}
    if name == "spark":
        return {"rarm": (0, 0, -80 - 4 * s), "larm": (0, 0, 80 + 4 * s), "head": (-10, 0, 0)}
    if name == "gg":
        return {"rarm": (-88, 14, 0), "larm": (0, 0, 5), "head": (10 + 3 * s2, 0, 0)}
    if name == "sleep":
        return {"head": (42, 0, 0), "body": (8, 0, 0), "rarm": (6, 0, -3), "larm": (6, 0, 3)}
    if name == "sit":
        return {"dy": -3, "rleg": (-86, -7, 0), "lleg": (-86, 7, 0), "rarm": (-52, 0, -9), "larm": (-52, 0, 9),
                "head": (0, 14 * math.sin(t * 0.8), 0)}
    if name == "meditate":
        return {"dy": -10.5 + math.sin(t * 1.4), "rleg": (-86, 43, 0), "lleg": (-86, -43, 0),
                "rarm": (-34, 0, -20), "larm": (-34, 0, 20), "head": (7, 0, 0)}
    if name == "island":
        return {"dy": 18 - 1.2 * math.sin(t * 1.6), "rleg": (-86, -14, 0), "lleg": (-86, 14, 0),
                "rarm": (-28, 0, -20), "larm": (-28, 0, 20), "head": (-6, 20 * math.sin(t * 0.7), 0)}
    if name == "flex":
        k = abs(math.sin(t * 5))
        return {"rarm": (-28, 0, -58 - 6 * k), "larm": (-28, 0, 58 + 6 * k), "head": (-11, 0, 0), "dy": k * 0.8}
    if name == "salute":
        return {"rarm": (-146, 31, 0), "head": (-6, 0, 0)}
    if name == "bow":
        a = math.sin(math.pi * min(1.0, (t % 3.2) / 2.5)) * 54
        return {"body": (a, 0, 0), "head": (a * 0.5, 0, 0), "rarm": (-46, 0, 0), "larm": (-46, 0, 0)} if a > 0 else idle_pose(t)
    if name == "shrug":
        w = (math.sin(t * 5) + 1) / 2
        return {"rarm": (-20, 0, -32 - 11 * w), "larm": (-20, 0, 32 + 11 * w), "head": (0, 17 * math.sin(t * 2.5), 7 * math.sin(t * 3))}
    if name == "thumbs":
        return {"rarm": (-83, 14, -6), "larm": (0, 0, 5), "head": (-3, 0, 0)}
    if name == "highfive":
        w = min(1.0, (t % 2.6) / 0.5)
        return {"rarm": (-155 * w, 0, -7), "larm": (0, 0, 5), "head": (-6, 0, 0)}
    if name == "fistbump":
        w = min(1.0, (t % 2.0) / 0.4)
        return {"rarm": (-86 * w - 7 * max(0.0, math.sin(t * 7)), 0, -3), "larm": (0, 0, 5)}
    if name == "hug":
        w = min(1.0, (t % 4.0) / 0.6)
        return {"rarm": (-66 * w, 54 * w, 0), "larm": (-66 * w, -54 * w, 0), "head": (0, 0, 11 * w), "body": (7 * w, 0, 0)}
    if name == "duodance":
        return {"root_yaw": 28 * s2, "rarm": (-115 + 35 * s, 0, -17), "larm": (-115 - 35 * s, 0, 17),
                "rleg": (28 * s, 0, 0), "lleg": (-28 * s, 0, 0), "head": (0, -14 * s2, 0), "dy": abs(math.sin(t * 6)) * 0.9}
    if name == "floss":
        sw = math.sin(t * 11)
        return {"rarm": (-20, 0, -54 * sw), "larm": (-20, 0, -54 * sw), "root_yaw": 26 * sw, "head": (9, 0, 0),
                "rleg": (14 * sw, 0, 0), "lleg": (-14 * sw, 0, 0), "dy": -1.2}
    if name == "robot":
        ph = int(t * 3) % 4
        return {"rarm": (-90 if ph in (0, 3) else 0, 0, -69 if ph == 2 else 0),
                "larm": (-90 if ph in (1, 2) else 0, 0, 69 if ph == 3 else 0),
                "head": (0, 34 if ph % 2 == 0 else -34, 0), "body": (0, 14 if ph < 2 else -14, 0),
                "rleg": (20 if ph % 2 == 0 else -20, 0, 0), "lleg": (-20 if ph % 2 == 0 else 20, 0, 0)}
    if name == "lpose":
        return {"rarm": (-172, 0, 0), "larm": (-90, 0, 6), "head": (-9, 0, 5 * math.sin(t * 4))}
    if name == "windmill":
        a = t * 7 * 57.3
        return {"rarm": (-a, 0, -6), "larm": (-a + 180, 0, 6), "body": (0, 14 * math.sin(t * 3.5), 0),
                "rleg": (23 * math.sin(t * 7), 0, 0), "lleg": (-23 * math.sin(t * 7), 0, 0)}
    if name == "hype":
        j = abs(math.sin(t * 6))
        return {"dy": j * 5, "rarm": (-166 + 20 * math.sin(t * 12), 0, -17), "larm": (-166 - 20 * math.sin(t * 12), 0, 17),
                "head": (-14, 0, 0), "rleg": (-29 * j, 0, 0), "lleg": (-29 * j, 0, 0)}
    return idle_pose(t)


def _mbox(x, y, z, w, h, d):
    """Quader aus Mod-Koordinaten (y nach unten, Blick -z) in Skin3D-Koordinaten (y nach oben, Blick +z)."""
    return (x, 24 - (y + h), -(z + d), x + w, 24 - y, -z)


def _tiles(boxes, step=9.0):
    """Grosse Quader in kleine Stuecke teilen, damit die Tiefensortierung der Vorschau stimmt."""
    out = []
    for b in boxes:
        nx = max(1, int(round((b[3] - b[0]) / step)))
        nz = max(1, int(round((b[5] - b[2]) / step)))
        for i in range(nx):
            for k in range(nz):
                out.append((b[0] + (b[3] - b[0]) * i / nx, b[1], b[2] + (b[5] - b[2]) * k / nz,
                            b[0] + (b[3] - b[0]) * (i + 1) / nx, b[4], b[2] + (b[5] - b[2]) * (k + 1) / nz))
    return out


def _props(emote: str | None, t: float) -> list:
    """Stuhl bzw. schwebende Legenden-Insel (wie im Spiel)."""
    if emote == "sit":
        return [
            {"boxes": [_mbox(-5.5, 17, -9, 11, 2, 13.5), _mbox(-5.5, 3, 2.5, 11, 14, 2)], "color": (150, 104, 58), "parent": None},
            {"boxes": [_mbox(-4.5, 16, -8, 9, 1, 10)], "color": (190, 48, 52), "parent": None},
            {"boxes": [_mbox(-5.5, 19, -9, 2, 5, 2), _mbox(3.5, 19, -9, 2, 5, 2),
                       _mbox(-5.5, 19, 2.5, 2, 5, 2), _mbox(3.5, 19, 2.5, 2, 5, 2)], "color": (70, 48, 30), "parent": None},
        ]
    if emote == "island":
        top = -4.0
        bob = 0.0
        def mb(*a):
            b = _mbox(*a)
            return (b[0], b[1] + bob, b[2], b[3], b[4] + bob, b[5])
        fall = 24 - (top + 1)
        return [
            {"boxes": _tiles([mb(-23, top, -23, 46, 3, 46)]), "color": (92, 168, 64), "parent": None},
            {"boxes": _tiles([mb(-20, top + 3, -20, 40, 4, 40), mb(-15, top + 7, -15, 30, 4, 30), mb(-9, top + 11, -9, 18, 3, 18),
                       mb(-4, top + 14, -4, 8, 3, 8), mb(-10, top - 4, 10, 20, 4, 13), mb(-7, top - 8, 12, 14, 4, 9),
                       mb(-4, top - 12, 13.5, 8, 4, 6), mb(-2, top - 15, 14.5, 4, 3, 4)]), "color": (126, 130, 140), "parent": None},
            {"boxes": [mb(-12, top + 1, -24.5, 4, fall, 1.5), mb(10, top + 1, 23, 4, fall, 1.5),
                       mb(23, top + 1, -6, 1.5, fall, 4), mb(-24.5, top + 1, 8, 1.5, fall, 4)], "color": (64, 150, 235), "parent": None},
            {"boxes": [mb(2, top - 31, 15.5, 4, 16, 2.5), mb(-5, top - 19, 15.5, 11, 4, 2.5)], "color": (250, 204, 40), "parent": None},
        ]
    return []


def _extras(item_id: str, t: float, pose: dict) -> list:
    d = cosmetics3d.MODELS.get(item_id)
    if not d:
        return []
    col = tuple(d["color"])
    par = d["parent"]
    if par in ("head", "body"):
        return [{"boxes": d["boxes"], "color": col, "parent": par}]
    if par == "cape" and d.get("frames"):
        sway = 7 + 4 * math.sin(t * 2.0)
        fr = d["frames"][int(t * d.get("fps", 5)) % len(d["frames"])]
        groups: dict = {}
        for y in range(16):
            for x in range(10):
                c = fr[(y * 10 + x) * 6:(y * 10 + x) * 6 + 6]
                groups.setdefault(c, []).append((5.0 - (x + 1), 24.0 - y - 1, -3.2, 5.0 - x, 24.0 - y, -2.2))
        return [{"boxes": bx, "color": tuple(int(c[k:k + 2], 16) for k in (0, 2, 4)), "parent": "body",
                 "rot": (sway, 0, 0), "pivot": (0, 24, -2.2)} for c, bx in groups.items()]
    if par == "cape":
        sway = 7 + 4 * math.sin(t * 2.0)
        return [{"boxes": d["boxes"], "color": col, "parent": "body", "rot": (sway, 0, 0), "pivot": (0, 24, -2.2)}]
    if par == "wings":
        flap = 5 * math.sin(t * 4)
        out = []
        for side, sd in d["sides"].items():
            ang = d["spread"] + flap
            out.append({"boxes": sd["boxes"], "color": col, "parent": "body",
                        "rot": (0, -ang if side == "r" else ang, 0), "pivot": tuple(sd["pivot"])})
        return out
    if par == "pet":
        oy = math.sin(t * 2.5) * 1.6
        ox = math.sin(t * 1.2) * 1.2
        return [{"boxes": [(b[0] + ox, b[1] + oy, b[2], b[3] + ox, b[4] + oy, b[5]) for b in d["boxes"]],
                 "color": col, "parent": None}]
    return []


def elytra_extras(item_id: str, t: float) -> list:
    """Elytra (zwei Fluegel) mit dem Muster eines Capes; Fluegel schlagen leicht."""
    d = cosmetics3d.MODELS.get(item_id)
    if not d or not d.get("frames"):
        return []
    fr = d["frames"][int(t * d.get("fps", 5)) % len(d["frames"])]
    flap = 8 + 6 * math.sin(t * 2.2)
    out = []
    for side in (1, -1):
        groups: dict = {}
        for j in range(16):
            for i in range(8):
                sx = min(9, i * 10 // 8)
                c = fr[(j * 10 + sx) * 6:(j * 10 + sx) * 6 + 6]
                x0 = side * (0.8 + i)
                x1 = side * (1.8 + i)
                groups.setdefault(c, []).append((min(x0, x1), 25.0 - j - 1.5, -3.6, max(x0, x1), 25.0 - j - 0.5, -2.6))
        out += [{"boxes": bx, "color": tuple(int(c[k:k + 2], 16) for k in (0, 2, 4)), "parent": "body",
                 "rot": (10, side * (flap + 12), side * -6), "pivot": (side * 0.8, 22, -2.8)}
                for c, bx in groups.items()]
    return out


def render_avatar(skin, yaw=20.0, pitch=6.0, slim=False, size=(340, 460), bg=(0, 0, 0, 0), overlay=True,
                  emote: str | None = None, t: float = 0.0, equipped=(), elytra: str | None = None):
    pose = emote_pose(emote, t)
    extras = _props(emote, t)
    comp = -18.0 if emote == "island" else -float(pose.get("dy", 0.0))   # "dy" verschiebt auch die Requisiten
    for ex in extras:
        ex["boxes"] = [(b[0], b[1] + comp, b[2], b[3], b[4] + comp, b[5]) for b in ex["boxes"]]
    for i in equipped:
        extras += _extras(i, t, pose)
    if elytra:
        extras += elytra_extras(elytra, t)
    return skin3d.render(skin, yaw, pitch, slim=slim, size=size, bg=bg, overlay=overlay, pose=pose, extras=extras,
                          span=(60.0, 84.0) if emote == "island" else (30.0, 46.0),
                          mid=31.0 if emote == "island" else 22.0)


def toggle(equipped: list, item_id: str) -> list:
    """Ausruesten/Ablegen mit einem Gegenstand pro Platz (wie im Spiel)."""
    cur = list(equipped)
    if item_id in cur:
        cur.remove(item_id)
        return cur
    slot = next((i["slot"] for i in cosmetics3d.CATALOG if i["id"] == item_id), "")
    if slot:
        cur = [e for e in cur if next((i["slot"] for i in cosmetics3d.CATALOG if i["id"] == e), "") != slot]
    cur.append(item_id)
    return cur
