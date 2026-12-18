"""Update-Bildschirm beim Start (wie bei Discord): Logo, Fortschrittsbalken, dann geht es automatisch weiter.

run_startup_update() liefert True, wenn ein neuer Launcher installiert wird und das Programm sich beenden muss.
Fehler blockieren nie den Start: man kann es erneut versuchen oder ohne Update weitermachen.
"""
from __future__ import annotations

import math
import threading
import time
import webbrowser
import tkinter as tk

import customtkinter as ctk
from ui_anim import AnimButton

import backend as be
import buildinfo
import logo as logo_mod

BG = "#0B1A2E"
PANEL = "#12263F"
GOLD = "#F2B84B"
AQUA = "#2DE2E6"
CREAM = "#F4F1E8"
MUTED = "#8FA3BF"
CORAL = "#FF5A5F"

W, H = 500, 360


class UpdateSplash(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.client_name = ("Legenden Insel · ChatGPT"
                            if getattr(buildinfo, "CHANNEL", "official") == "chatgpt" else "Legenden Insel")
        self.title(self.client_name)
        self.configure(fg_color=BG)
        self.overrideredirect(True)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{W}x{H}+{(sw - W) // 2}+{(sh - H) // 2}")
        self.attributes("-topmost", True)
        self.restart = False          # True: Launcher wird ersetzt, Programm muss enden
        self.proceed = False          # True: normal weiter zum Launcher
        self._phase = 0.0
        self._info = None
        self.download_url = None

        # Eine kompakte, klar gegliederte Update-Seite im bestehenden Insel-Farbschema.
        self.shell = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=18, border_width=1,
                                  border_color="#213B56")
        self.shell.pack(fill="both", expand=True, padx=14, pady=14)
        ctk.CTkFrame(self.shell, height=3, fg_color=AQUA, corner_radius=2).pack(fill="x", padx=18)

        canvas_w = W - 56
        self.canvas = tk.Canvas(self.shell, width=canvas_w, height=118, bg=PANEL, highlightthickness=0)
        self.canvas.pack(pady=(8, 0))
        _b = logo_mod.badge(80)
        self._logo = ctk.CTkImage(light_image=_b, dark_image=_b, size=(84, 84))
        self._glow_center = (canvas_w // 2, 59)
        self.logo_label = ctk.CTkLabel(self.canvas, image=self._logo, text="", fg_color="transparent")
        self.logo_label.place(x=self._glow_center[0], y=self._glow_center[1], anchor="center")

        ctk.CTkLabel(self.shell, text="LEGENDEN INSEL", font=("Segoe UI", 19, "bold"),
                     text_color=CREAM).pack(pady=(0, 2))
        update_label = "CHATGPT-UPDATE" if getattr(buildinfo, "CHANNEL", "official") == "chatgpt" else "CLIENT-UPDATE"
        ctk.CTkLabel(self.shell, text=update_label, font=("Segoe UI", 9, "bold"),
                     text_color=GOLD).pack(pady=(0, 7))
        self.status = ctk.CTkLabel(self.shell, text="Suche nach Updates ...",
                                   font=("Segoe UI", 13, "bold"), text_color=CREAM)
        self.status.pack()
        self.bar = ctk.CTkProgressBar(self.shell, width=340, height=8, progress_color=AQUA,
                                      fg_color=BG, corner_radius=5)
        self.bar.pack(pady=(12, 5))
        self.bar.configure(mode="indeterminate")
        self.bar.start()
        self.detail = ctk.CTkLabel(self.shell, text=f"Build {be.current_build()}",
                                   font=("Segoe UI", 11), text_color=MUTED, wraplength=390)
        self.detail.pack()
        self.buttons = ctk.CTkFrame(self.shell, fg_color="transparent")
        self.buttons.pack(pady=(8, 0))
        self.download_link_frame = ctk.CTkFrame(self.shell, fg_color="transparent")
        self.download_link_frame.pack(pady=(5, 0))
        self.after(30, self._animate)
        self.after(250, self._start_check)

    # ------------------------------------------------------------------ Animation
    def _animate(self):
        self._phase += 0.07
        self.canvas.delete("glow")
        cx, cy = self._glow_center
        for i in range(3):
            r = 38 + i * 9 + math.sin(self._phase + i * 0.6) * 3
            alpha = max(0, 62 - i * 18)
            col = f"#{(0x2D * alpha) // 255 + 0x12 * (255 - alpha) // 255:02x}" \
                  f"{(0xE2 * alpha) // 255 + 0x26 * (255 - alpha) // 255:02x}" \
                  f"{(0xE6 * alpha) // 255 + 0x3F * (255 - alpha) // 255:02x}"
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col, width=2, tags="glow")
        self.after(40, self._animate)

    def ui(self, fn):
        try:
            self.after(0, fn)
        except Exception:  # noqa: BLE001
            pass

    def _say(self, text, color=CREAM, detail=None):
        self.status.configure(text=text, text_color=color)
        if detail is not None:
            self.detail.configure(text=detail)

    # ------------------------------------------------------------------ Ablauf
    def _clear_buttons(self):
        for w in self.buttons.winfo_children():
            w.destroy()

    def _show_exe_download(self):
        for w in self.download_link_frame.winfo_children():
            w.destroy()
        if not self.download_url:
            return
        AnimButton(self.download_link_frame, text="Client-EXE direkt herunterladen", width=230, height=28,
                   fg_color=BG, text_color=AQUA, hover_color=PANEL,
                   command=self._open_exe_download).pack()

    def _open_exe_download(self):
        if self.download_url:
            webbrowser.open(self.download_url)

    def _start_check(self):
        self._clear_buttons()
        self.bar.configure(mode="indeterminate")
        self.bar.start()
        self._say("Suche nach Updates ...", CREAM, f"Build {be.current_build()}")

        def work():
            try:
                info = be.check_update()
            except Exception as e:  # noqa: BLE001
                self.ui(lambda error=e: self._fail(error))
                return
            if info is None:
                self.ui(self._up_to_date)
            else:
                self.ui(lambda: self._download(info))
        threading.Thread(target=work, daemon=True).start()

    def _up_to_date(self):
        be.append_log("Update-Pruefung abgeschlossen: kein neuer Build.")
        self.bar.stop()
        self.bar.configure(mode="determinate")
        self.bar.set(1)
        self._say("Alles aktuell - los geht's!", AQUA)
        self.after(500, self._finish_ok)

    def _finish_ok(self):
        self.proceed = True
        self.destroy()

    def _download(self, info):
        self._info = info
        self.download_url = (info.get("assets") or {}).get(info.get("exe_name", "LegendenInsel.exe"))
        self._show_exe_download()
        self.bar.stop()
        self.bar.configure(mode="determinate")
        self.bar.set(0)
        self._say(f"Update gefunden (Build {info['build']})", GOLD, "Wird heruntergeladen ...")
        t0 = time.time()

        def on_progress(v):
            self.ui(lambda: self._progress(v, t0))

        def on_stage(text):
            self.ui(lambda: self.detail.configure(text=text))

        def work():
            try:
                restart = be.apply_update(info, on_progress, on_stage)
            except Exception as e:  # noqa: BLE001
                self.ui(lambda error=e: self._fail(error))
                return
            self.ui(lambda: self._done(restart))
        threading.Thread(target=work, daemon=True).start()

    def _progress(self, v, t0):
        self.bar.set(v)
        self._say(f"Lade Update ... {int(v * 100)} %", GOLD)

    def _done(self, restart):
        be.append_log(f"Update abgeschlossen; Neustart erforderlich={restart}")
        self.bar.set(1)
        if restart:
            self.restart = True
            self._say("Update installiert - starte neu ...", AQUA, "Einen Moment bitte")
            self.after(900, self.destroy)
        else:
            self._say("Neue Mod geladen - weiter geht's!", AQUA, "Sie gilt ab dem naechsten Spielstart.")
            self.after(900, self._finish_ok)

    def _fail(self, error):
        self.bar.stop()
        self.bar.configure(mode="determinate")
        self.bar.set(0)
        try:
            msg = be.explain_error(error)
        except Exception:  # noqa: BLE001
            msg = str(error)
        be.append_log(f"Update fehlgeschlagen: {msg}")
        self._say("Update nicht moeglich", CORAL, msg)
        self._clear_buttons()
        AnimButton(self.buttons, text="Nochmal versuchen", width=150, fg_color=GOLD, text_color=BG,
                      hover_color=CREAM, command=self._start_check).pack(side="left", padx=4)
        AnimButton(self.buttons, text="Ohne Update starten", width=150, fg_color=PANEL, text_color=CREAM,
                      hover_color="#1B3A5C", command=self._finish_ok).pack(side="left", padx=4)


def run_startup_update() -> bool:
    """Zeigt den Update-Bildschirm. True = Launcher wird ersetzt und muss sofort beenden."""
    be.append_log(f"Update-Fenster gestartet (Build {be.current_build()}, Kanal {getattr(buildinfo, 'CHANNEL', 'official')}).")
    try:
        splash = UpdateSplash()
    except Exception as e:  # noqa: BLE001 - kein Bildschirm o. ae.: einfach normal starten
        be.append_log(f"Update-Bildschirm nicht moeglich: {e}")
        return False
    try:
        splash.mainloop()
    except Exception as e:  # noqa: BLE001
        be.append_log(f"Update-Bildschirm Fehler: {e}")
        return False
    be.append_log(f"Update-Fenster beendet; Neustart erforderlich={splash.restart}")
    return splash.restart
