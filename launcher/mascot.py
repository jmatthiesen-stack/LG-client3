"""NormalGlue48817 - das kleine Maskottchen unten rechts.

Es steht meistens ruhig da und blinzelt, winkt manchmal und schaut ab und zu durch ein Fernglas.
Ein Klick auf ihn zeigt einen Tipp."""
from __future__ import annotations

import math
import random
import time

NAME = "NormalGlue48817"

TIPS = [
    "Mit Rechte Shift oeffnest du im Spiel das Legenden-Menue.",
    "Taste C halten = Zoom. Das Sichtfeld stellst du im Legenden-Menue ein.",
    "Mit B setzt du einen Wegpunkt. Das HUD zeigt dir Entfernung und Richtung.",
    "Taste V oeffnet die Emotes, Taste J die Kosmetik - alles kostenlos!",
    "Mit K oeffnest du deine Freundesliste und siehst, wer online ist.",
    "Wer eine Minute stillsteht, schlaeft ein: Alle sehen dann ein Zzz ueber seinem Kopf.",
    "Schwacher PC? Stelle unter Einstellungen die Stufe 'sparsam' ein.",
    "Im HUD-Editor ziehst du Anzeigen wie FPS und Koordinaten genau dorthin, wo du sie willst.",
    "Der Nametag-Stil faerbt Namen mit Verlauf. Freunde leuchten gruen.",
    "Abstuerze erklaert dir der Launcher jetzt selbst - achte auf das Hinweisfenster.",
    "Bedrock-Spieler finden im Reiter Bedrock die Adresse zum Mitspielen.",
    "Der Launcher aktualisiert sich selbst. Neue Funktionen kommen von allein.",
    "Mehrere Effekte gleichzeitig? Ja! Kombiniere zum Beispiel Heiligenschein und Herzchen.",
    "Eigene Skins probierst du im Kosmetik-Reiter in 3D aus, bevor du sie anziehst.",
]


class Mascot:
    """Zeichnet die Figur auf ein tk.Canvas (wird von aussen angelegt) und animiert sie."""

    W, H = 150, 150
    SKIN_SCALE = 3
    SKIN_W, SKIN_H = 24 * 3, 34 * 3 + 14

    def __init__(self, canvas, on_click=None, bg="#0B1A2E", body="#2DE2E6", accent="#F2B84B",
                 on_drag=None, on_hide=None, k: float = 1.0):
        self.c = canvas
        self.on_drag, self.on_hide, self.k = on_drag, on_hide, k
        self.parts = None          # Skin-Teile (mascot_skin.build_parts) - sonst wird die Notfall-Figur gezeichnet
        self._photo = None
        self._press = None
        self._moved = False
        self.bg, self.body, self.accent = bg, body, accent
        self.on_click = on_click
        self.state = "idle"
        self.until = 0.0
        self.next_event = time.time() + random.uniform(6, 12)
        self.last_tip = -1
        self.t0 = time.time()
        try:
            self.c.bind("<ButtonPress-1>", self._on_press)
            self.c.bind("<B1-Motion>", self._on_motion)
            self.c.bind("<ButtonRelease-1>", self._on_release)
            self.c.bind("<Button-3>", self._on_hide)
        except Exception:  # noqa: BLE001
            pass

    # ----------------------------------------------------------------- Maus
    def _on_press(self, e):
        self._press, self._moved = (e.x_root, e.y_root), False

    def _on_motion(self, e):
        if not self._press:
            return
        dx, dy = e.x_root - self._press[0], e.y_root - self._press[1]
        if self._moved or abs(dx) + abs(dy) > 5:
            self._moved = True
            self._press = (e.x_root, e.y_root)
            if self.on_drag:
                self.on_drag(dx, dy)

    def _on_release(self, _e):
        if self._press and not self._moved:
            self._clicked()
        self._press = None

    def _on_hide(self, _e=None):
        if self.on_hide:
            self.on_hide()

    def set_skin(self, img) -> bool:
        """Skin-Bild (PIL) setzen. False, wenn es nicht benutzbar ist."""
        try:
            import mascot_skin
            self.parts = mascot_skin.build_parts(img)
            return True
        except Exception:  # noqa: BLE001
            self.parts = None
            return False

    def _draw_skin(self, t: float):
        import mascot_skin
        from PIL import ImageTk
        blink = int(t * 10) % 50 == 0
        img = mascot_skin.render(self.parts, self.state, t, self.SKIN_SCALE, blink)
        self._photo = ImageTk.PhotoImage(img)
        self.c.create_image(self.SKIN_W // 2, 0, image=self._photo, anchor="n")
        self.c.create_text(self.SKIN_W // 2, self.SKIN_H - 6, text=NAME, fill=self.accent,
                           font=("Segoe UI", 7, "bold"))

    # ----------------------------------------------------------------- Verhalten
    def tip(self) -> str:
        i = random.randrange(len(TIPS))
        if i == self.last_tip:
            i = (i + 1) % len(TIPS)
        self.last_tip = i
        return TIPS[i]

    def _clicked(self, _event=None):
        self.state, self.until = "wave", time.time() + 1.4
        if self.on_click:
            self.on_click(self.tip())

    def _update_state(self, now: float):
        if self.state != "idle" and now >= self.until:
            self.state = "idle"
            self.next_event = now + random.uniform(7, 15)
        elif self.state == "idle" and now >= self.next_event:
            self.state = random.choice(["wave", "binoculars"])
            self.until = now + (2.4 if self.state == "wave" else 3.4)

    # ----------------------------------------------------------------- Zeichnen
    def draw(self):
        now = time.time()
        self._update_state(now)
        t = now - self.t0
        c = self.c
        c.delete("all")
        if self.parts is not None:
            try:
                self._draw_skin(t)
                return
            except Exception:  # noqa: BLE001
                self.parts = None
                c.delete("all")
        cx = self.W / 2
        bob = math.sin(t * 2.0) * 2.0
        base = self.H - 18

        # Schatten und Koerper (rundlicher Tropfen)
        c.create_oval(cx - 30, base - 2, cx + 30, base + 8, fill="#08111E", outline="")
        top = base - 92 + bob
        c.create_oval(cx - 34, top, cx + 34, base, fill=self.body, outline="#0B1A2E", width=3)
        c.create_oval(cx - 22, top + 12, cx - 8, top + 28, fill="#9AF4F6", outline="")  # Glanz
        c.create_polygon(cx - 12, base - 2, cx - 20, base + 8, cx - 4, base + 5, fill="#1BB5BA", outline="")
        c.create_polygon(cx + 12, base - 2, cx + 20, base + 8, cx + 4, base + 5, fill="#1BB5BA", outline="")

        # Gesicht
        ey = top + 40
        blink = int(t * 10) % 50 == 0
        if self.state == "binoculars":
            self._binoculars(cx, ey)
        else:
            for dx in (-12, 12):
                if blink:
                    c.create_line(cx + dx - 6, ey, cx + dx + 6, ey, fill="#0B1A2E", width=3)
                else:
                    c.create_oval(cx + dx - 6, ey - 8, cx + dx + 6, ey + 8, fill="white", outline="#0B1A2E")
                    c.create_oval(cx + dx - 3, ey - 3, cx + dx + 4, ey + 4, fill="#0B1A2E", outline="")
            c.create_arc(cx - 11, ey + 8, cx + 11, ey + 26, start=200, extent=140, style="arc",
                         outline="#0B1A2E", width=3)

        # Arme
        c.create_line(cx - 33, top + 55, cx - 46, top + 74, fill="#0B1A2E", width=5, capstyle="round")
        if self.state == "wave":
            ang = math.sin(t * 9.0) * 0.45
            hx = cx + 33 + 28 * math.sin(0.9 + ang)
            hy = top + 55 - 28 * math.cos(0.9 + ang)
            c.create_line(cx + 33, top + 55, hx, hy, fill="#0B1A2E", width=5, capstyle="round")
            c.create_oval(hx - 5, hy - 5, hx + 5, hy + 5, fill=self.body, outline="#0B1A2E", width=2)
        elif self.state == "binoculars":
            c.create_line(cx + 33, top + 55, cx + 20, ey + 8, fill="#0B1A2E", width=5, capstyle="round")
            c.create_line(cx - 33, top + 55, cx - 20, ey + 8, fill="#0B1A2E", width=5, capstyle="round")
        else:
            c.create_line(cx + 33, top + 55, cx + 46, top + 74, fill="#0B1A2E", width=5, capstyle="round")

        # Namensschild
        c.create_text(cx, self.H - 4, text=NAME, fill=self.accent, font=("Segoe UI", 8, "bold"))
        if self.k != 1.0:
            c.scale("all", 0, 0, self.k, self.k)

    def _binoculars(self, cx, ey):
        c = self.c
        look = math.sin(time.time() * 1.6) * 5   # schaut langsam hin und her
        c.create_rectangle(cx - 6 + look, ey - 4, cx + 6 + look, ey + 4, fill="#243b5a", outline="#0B1A2E")
        for dx in (-15, 15):
            x = cx + dx + look
            c.create_rectangle(x - 10, ey - 12, x + 10, ey + 10, fill="#243b5a", outline="#0B1A2E", width=2)
            c.create_oval(x - 8, ey - 8, x + 8, ey + 8, fill="#7CC8FF", outline="#0B1A2E", width=2)
            c.create_oval(x - 5, ey - 6, x - 1, ey - 2, fill="white", outline="")
