"""Kleine Animationen und Knopf-Stil fuer den Launcher."""
from __future__ import annotations

import customtkinter as ctk


def _rgb(c: str):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def lerp_color(a: str, b: str, k: float) -> str:
    try:
        ra, rb = _rgb(a), _rgb(b)
    except (ValueError, IndexError):
        return b
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * k) for x, y in zip(ra, rb))


class AnimButton(ctk.CTkButton):
    """Knopf mit rundem Stil und Klick-Effekt (kurzes Aufleuchten des Rahmens)."""

    def __init__(self, master, **kw):
        kw.setdefault("corner_radius", 12)
        self._base_border = kw.get("border_width", 0)
        self._base_border_color = kw.get("border_color")
        super().__init__(master, **kw)
        try:
            self.bind("<ButtonPress-1>", self._press, add="+")
        except Exception:  # noqa: BLE001
            pass

    def _press(self, _e=None):
        try:
            self.configure(border_width=3, border_color="#FFFFFF")
            self.after(130, self._unpress)
        except Exception:  # noqa: BLE001
            pass

    def _unpress(self):
        try:
            self.configure(border_width=self._base_border,
                           border_color=self._base_border_color or "transparent")
        except Exception:  # noqa: BLE001
            pass


def fade_border(widget, start: str, end: str, steps: int = 6, delay: int = 18):
    """Rahmenfarbe eines Rahmens sanft ueberblenden."""
    def step(i):
        try:
            widget.configure(border_color=lerp_color(start, end, i / steps))
        except Exception:  # noqa: BLE001
            return
        if i < steps:
            widget.after(delay, lambda: step(i + 1))
    step(1)


def slide_in(frame, steps: int = 5, delay: int = 16, distance: int = 40):
    """Seite von rechts hereingleiten lassen (ueber den linken Abstand)."""
    def step(i):
        try:
            off = int(distance * (1 - i / steps) ** 2)
            frame.grid_configure(padx=(off, 0))
        except Exception:  # noqa: BLE001
            return
        if i < steps:
            frame.after(delay, lambda: step(i + 1))
    step(0)
