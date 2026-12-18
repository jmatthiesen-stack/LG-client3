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
        kw.setdefault("font", ("Segoe UI", 12, "bold"))
        self._base_border = kw.get("border_width", 0)
        self._base_border_color = kw.get("border_color")
        self._press_color = (self._base_border_color if isinstance(self._base_border_color, str)
                             and self._base_border_color.startswith("#") else "#9AEAF0")
        super().__init__(master, **kw)
        try:
            self.bind("<ButtonPress-1>", self._press, add="+")
        except Exception:  # noqa: BLE001
            pass

    def _press(self, _e=None):
        try:
            self.configure(border_width=max(2, self._base_border), border_color=self._press_color)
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


# ---------------------------------------------------------------- Seitenkopf-Banner
def render_banner(width: int, height: int, accent: str, panel: str, bg: str):
    """Farbverlauf-Banner mit weichen Kreisen und abgerundeten Ecken (PIL-Bild)."""
    from PIL import Image, ImageDraw, ImageFilter
    ra, rp, rb = _rgb(accent), _rgb(panel), _rgb(bg)
    width = max(200, int(width))
    grad = Image.linear_gradient("L").rotate(90).resize((width, height))     # links hell -> rechts dunkel
    left = Image.new("RGB", (width, height), tuple(int(p + (a - p) * 0.62) for a, p in zip(ra, rp)))
    right = Image.new("RGB", (width, height), rp)
    img = Image.composite(left, right, grad.point(lambda v: min(255, int(v * 1.15))))
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    for cx, cy, r, al in ((width - 90, 8, 120, 46), (width - 230, height + 30, 90, 34), (width - 20, height - 4, 60, 40)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ra + (al,))
    for i in range(6):                                                         # feine Diagonalen
        x = int(width * 0.52) + i * 46
        d.line((x, height, x + 36, 0), fill=(255, 255, 255, 14), width=10)
    # Pixelkristalle geben dem rechten Teil des Kopfes eine dezente Insel-Signatur.
    for i, (x, y, r) in enumerate(((width - 82, 19, 7), (width - 116, 44, 5),
                                   (width - 54, 57, 4), (width - 148, 14, 3))):
        d.polygon(((x, y - r), (x + r, y), (x, y + r), (x - r, y)),
                  fill=ra + ((34 if i % 2 == 0 else 22),))
    # Weicher Ring statt weiterer harter Linien.
    for cx, cy, radius in ((width - 112, height * 0.52, 48), (width - 112, height * 0.52, 64)):
        d.arc((cx - radius, cy - radius, cx + radius, cy + radius), 208, 328,
              fill=ra + (26,), width=2)
    glow = glow.filter(ImageFilter.GaussianBlur(2))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    edge = ImageDraw.Draw(img)
    edge.line((18, height - 2, width - 18, height - 2), fill=ra + (66,), width=2)
    mask = Image.new("L", (width * 2, height * 2), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width * 2 - 1, height * 2 - 1), radius=36, fill=255)
    mask = mask.resize((width, height), Image.LANCZOS)
    out = Image.new("RGB", (width, height), rb)
    out.paste(img.convert("RGB"), (0, 0), mask)
    return out


def tint_cards(PANEL: str, PANEL_HI: str, accent: str):
    """Karten bekommen einen dezent farbigen Rahmen statt des fast unsichtbaren grauen."""
    tinted = lerp_color(PANEL_HI, accent, 0.28)
    orig = ctk.CTkFrame.__init__
    if getattr(orig, "_li_tinted", False):
        return

    def init(self, master, *a, **kw):
        if kw.get("border_color") == PANEL_HI and kw.get("border_width"):
            kw["border_color"] = tinted
        orig(self, master, *a, **kw)
    init._li_tinted = True  # type: ignore[attr-defined]
    ctk.CTkFrame.__init__ = init


class NavItem(ctk.CTkFrame):
    """Eintrag der schmalen Seitenleiste: grosses Symbol, darunter kleiner Text; ausgewaehlt = leuchtender Rahmen."""

    def __init__(self, master, icon: str, label: str, command, fg="#14161E", hi="#1E212D", glow="#8B7CFF",
                 text="#F1F2F8", muted="#8A8FA6", gold="#FFB84D"):
        super().__init__(master, fg_color="transparent", corner_radius=16, width=98, height=66, border_width=1,
                         border_color=fg)
        self._c = dict(fg=fg, hi=hi, glow=glow, text=text, muted=muted, gold=gold)
        self._sel = False
        self.pack_propagate(False)
        self._rail = ctk.CTkFrame(self, width=3, corner_radius=2, fg_color="transparent")
        self._rail.place(x=4, rely=0.2, relheight=0.6)
        self._badge = ctk.CTkFrame(self, width=36, height=30, corner_radius=10, fg_color="transparent")
        self._badge.pack_propagate(False)
        self._badge.pack(pady=(5, 0))
        self._icon = ctk.CTkLabel(self._badge, text=icon, font=("Segoe UI Symbol", 20), text_color=muted,
                                  width=36, height=30)
        self._icon.pack(fill="both", expand=True)
        self._label = ctk.CTkLabel(self, text=label.upper(), font=("Segoe UI", 9, "bold"), text_color=muted,
                                   height=14)
        self._label.pack()
        for w in (self, self._badge, self._icon, self._label, self._rail):
            try:
                w.bind("<Button-1>", lambda _e: command(), add="+")
                w.bind("<Enter>", lambda _e: self._hover(True), add="+")
                w.bind("<Leave>", lambda _e: self._hover(False), add="+")
            except Exception:  # noqa: BLE001
                pass

    def _hover(self, on: bool):
        if not self._sel:
            self.configure(fg_color=self._c["hi"] if on else "transparent",
                           border_color=self._c["hi"] if on else self._c["fg"])
            badge = lerp_color(self._c["hi"], self._c["glow"], 0.18) if on else "transparent"
            self._badge.configure(fg_color=badge)
            self._icon.configure(text_color=self._c["glow"] if on else self._c["muted"])
            self._label.configure(text_color=self._c["text"] if on else self._c["muted"])

    def set_selected(self, sel: bool):
        self._sel = sel
        c = self._c
        self.configure(fg_color=c["hi"] if sel else "transparent", border_color=c["glow"] if sel else c["fg"])
        badge = lerp_color(c["hi"], c["glow"], 0.22) if sel else "transparent"
        self._badge.configure(fg_color=badge)
        self._icon.configure(text_color=c["gold"] if sel else c["muted"])
        self._label.configure(text_color=c["text"] if sel else c["muted"])
        self._rail.configure(fg_color=c["glow"] if sel else "transparent")
