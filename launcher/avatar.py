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
    return idle_pose(t)


def _extras(item_id: str, t: float, pose: dict) -> list:
    d = cosmetics3d.MODELS.get(item_id)
    if not d:
        return []
    col = tuple(d["color"])
    par = d["parent"]
    if par in ("head", "body"):
        return [{"boxes": d["boxes"], "color": col, "parent": par}]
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


def render_avatar(skin, yaw=20.0, pitch=6.0, slim=False, size=(340, 460), bg=(0, 0, 0, 0), overlay=True,
                  emote: str | None = None, t: float = 0.0, equipped=()):
    pose = emote_pose(emote, t)
    extras = []
    for i in equipped:
        extras += _extras(i, t, pose)
    return skin3d.render(skin, yaw, pitch, slim=slim, size=size, bg=bg, overlay=overlay, pose=pose, extras=extras,
                          span=(30.0, 46.0), mid=22.0)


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
