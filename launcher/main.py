"""Legenden Insel - Desktop-Launcher (customtkinter)."""
from __future__ import annotations

import json
import math
import os
import queue
import random
import sys
import threading
import time
import tkinter as tk
import webbrowser

import io
import re
import zipfile
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image, ImageTk

import appicon
import buildinfo
import ui_anim
from ui_anim import AnimButton, NavItem, fade_border, slide_in
import avatar
import capeedit
import legal
import shutil
import texmix
import cosmetics3d
import shop
import mascot
import news
import scene
import bedrock_local
import diagnose
import kits
import modbrowser
import modbrowser_ui
import packfiles
import backend as be
import skin3d
import skins
from discord_rpc import DiscordPresence
from theme import (AQUA, BG, ON_AQUA, CORAL, CREAM, GOLD, GRASS, HOVER, MUTED, PANEL, PANEL_HI, ROCK,
                   SEA_BOTTOM, SEA_TOP, SKY_BOTTOM, SKY_TOP, THEMES, TREE, lerp)

ctk.set_appearance_mode("dark")
ui_anim.tint_cards(PANEL, PANEL_HI, AQUA)


class Renderer:
    """Berechnet Bilder in einem Hintergrund-Thread (immer nur der neueste Auftrag), damit die Oberflaeche nicht ruckelt."""

    def __init__(self, fps: float = 24.0):
        self._job = None
        self._result = None
        self._lock = threading.Lock()
        self._ev = threading.Event()
        self._min = 1.0 / fps
        threading.Thread(target=self._run, daemon=True).start()

    def submit(self, fn):
        with self._lock:
            self._job = fn
        self._ev.set()

    def take(self):
        with self._lock:
            r, self._result = self._result, None
        return r

    def _run(self):
        while True:
            self._ev.wait()
            self._ev.clear()
            with self._lock:
                fn, self._job = self._job, None
            if fn is None:
                continue
            t0 = time.monotonic()
            try:
                img = fn()
            except Exception:  # noqa: BLE001 - ein Fehler beim Zeichnen darf den Thread nicht beenden
                img = None
            if img is not None:
                with self._lock:
                    self._result = img
            dt = time.monotonic() - t0
            if dt < self._min:
                time.sleep(self._min - dt)


class Hero(tk.Canvas):
    """Animierte Szene: Nachthimmel, schwebende Insel, Wasserfall, Glueehwuermchen."""

    def __init__(self, master, animated: bool = True):
        super().__init__(master, highlightthickness=0, bd=0, bg=BG)
        self.animated = animated
        self.skin = None           # PIL-Bild des Spieler-Skins (oder None)
        self.skin_slim = False
        self.player_name = ""
        self.look = None           # getragene Kosmetik (None = Vorfuehr-Show)
        self.yaw = 14.0            # per Maus einstellbarer Drehwinkel
        self.turned_at = 0.0       # wann zuletzt gedreht wurde
        self._drag_x = None
        self._press_xy = None
        self._drag_moved = False
        self.on_treasure = None
        self.buddy_unlocked = False
        self.buddy_visible = True
        self.buddy_skin = None
        self.buddy_slim = False
        self._bg_photo = None
        self._bg_size = None
        self._fig_photo = None
        self._fig_size = None
        self._treasure_photo = None
        self._treasure_size = None
        self._bg_item = None
        self._treasure_item = None
        self._fig_item = None
        self._treasure_opened = False
        self._treasure_started_at = None
        self._treasure_timer = None
        self._rend = None
        self._rend_fig = None
        self._t0 = time.monotonic()
        rnd = random.Random(7)
        self.t = 0.0
        self.stars = [(rnd.random(), rnd.random() * 0.55, rnd.random() * 6.28, rnd.choice((1, 1, 2)))
                      for _ in range(80)]
        self.flies = [(rnd.random(), rnd.random(), rnd.random() * 6.28) for _ in range(14)]
        # Schneeflocken (x, Starthoehe, Tempo, Groesse, Schwingung)
        self.snow = [(rnd.random(), rnd.random(), 0.04 + rnd.random() * 0.07, rnd.choice((2, 2, 3, 4)),
                      rnd.random() * 6.28) for _ in range(70)]
        self.bind("<ButtonPress-1>", self._turn_start)
        self.bind("<B1-Motion>", self._turn_move)
        self.bind("<ButtonRelease-1>", self._turn_end)
        self.configure(cursor="hand2")
        if animated:
            self.after(20, self._tick)
        else:  # Sparmodus: Szene nur bei Groessenaenderung einmal zeichnen
            self.bind("<Configure>", lambda e: self._draw())
            self.bind("<Map>", lambda e: self._draw())

    def _turn_start(self, e):
        self._drag_x = e.x
        self._press_xy = (e.x, e.y)
        self._drag_moved = False
        self.configure(cursor="fleur")

    def _turn_move(self, e):
        if self._drag_x is None:
            return
        if self._press_xy and abs(e.x - self._press_xy[0]) + abs(e.y - self._press_xy[1]) > 5:
            self._drag_moved = True
        self.yaw = (self.yaw + (e.x - self._drag_x) * 0.9) % 360
        self._drag_x = e.x
        self.turned_at = time.monotonic()
        if not self.animated:
            self._draw()

    def _turn_end(self, e):
        if self._press_xy and not self._drag_moved:
            w, h = self.winfo_width(), self.winfo_height()
            k = 0.62 if w > 640 else 1.0
            x0, y0, x1, y1 = scene.treasure_hitbox(w, h, k)
            if x0 <= e.x <= x1 and y0 <= e.y <= y1:
                self._treasure_opened = True
                self._treasure_started_at = time.monotonic()
                if not self.animated and self._treasure_timer is None:
                    self._animate_treasure()
                if self.on_treasure:
                    self.on_treasure()
        self._press_xy = None
        self._drag_x = None
        self._drag_moved = False
        self.configure(cursor="hand2")

    def set_look(self, equipped):
        """Getragene Kosmetik der Figur (Liste von IDs) setzen; None = Vorfuehr-Show."""
        self.look = None if equipped is None else list(equipped)

    def set_buddy(self, unlocked: bool, visible: bool = True, skin=None, slim: bool = False):
        """Schatz-Buddy als kleine 3D-Kosmetik an der Schulter zeigen."""
        self.buddy_unlocked = bool(unlocked)
        self.buddy_visible = bool(visible)
        self.buddy_skin = skin
        self.buddy_slim = bool(slim)
        self._treasure_opened = bool(unlocked)
        if not self.animated:
            self._draw()

    def set_skin(self, img, slim: bool, name: str = ""):
        """Zeigt die Figur des Spielers auf der Insel (aufzurufen im UI-Thread)."""
        self.skin, self.skin_slim, self.player_name = img, slim, name
        if not self.animated:
            self._draw()

    def _tick(self):
        try:
            self._draw()
        finally:  # ein Zeichenfehler darf die Animation nicht dauerhaft stoppen
            self.after(20, self._tick)

    def _draw(self):
        """Hintergrund mit niedriger Rate, Skin-Figur mit bis zu 40 Bildern/s als transparente Ebene."""
        if not self.winfo_ismapped():  # Seite nicht sichtbar: keine CPU verschwenden
            return
        w, h = self.winfo_width(), self.winfo_height()
        if w < 80 or h < 80:
            return
        W, H = int(w), int(h)
        skin = self.skin if self.skin is not None else skin3d.default_skin()
        slim, look, name = self.skin_slim, self.look, self.player_name
        buddy_skin = None
        buddy_slim = False
        if self.buddy_unlocked and self.buddy_visible:
            buddy_skin = self.buddy_skin if self.buddy_skin is not None else skin
            buddy_slim = self.buddy_slim if self.buddy_skin is not None else slim
        if not self.animated:       # Sparmodus: Szene einmal komplett zeichnen
            self._show_bg(scene.render_scene(W, H, 0.0, skin, slim, look, self.yaw, name,
                                             buddy_skin=buddy_skin, buddy_slim=buddy_slim), W, H)
            self._update_treasure(W, H)
            return
        if self._rend is None:
            self._rend = Renderer(10.0)       # Hintergrund
            self._rend_fig = Renderer(40.0)   # Figur
            self._bg_item = self.create_image(0, 0, anchor="nw")
            self._treasure_item = self.create_image(0, 0, anchor="nw")
            self._fig_item = self.create_image(0, 0, anchor="nw")
        now = time.monotonic()
        t = now - self._t0
        # Nach dem Drehen bleibt die Figur 4 Sekunden stehen, dann schwenkt sie sanft weiter
        yaw = self.yaw if now - self.turned_at < 4 else self.yaw + 10 * math.sin(t * 0.5)

        def bg_job():
            k = 0.62 if W > 640 else 1.0   # kleiner rechnen, dann hochskalieren: viel schneller
            small = scene.render_decor(max(80, int(W * k)), max(80, int(H * k)), t)
            return small.resize((W, H), Image.BILINEAR) if k < 1.0 else small

        def fig_job():
            try:
                sprite, x, y = scene.render_figure(W, H, t, skin, slim, look, yaw, name,
                                                     buddy_skin=buddy_skin, buddy_slim=buddy_slim)
            except ValueError:   # kaputter Skin: Standardfigur zeigen
                sprite, x, y = scene.render_figure(W, H, t, skin3d.default_skin(), False, look, yaw, name,
                                                     buddy_skin=buddy_skin, buddy_slim=buddy_slim)
            return sprite, x, y, W, H

        if self._bg_photo is None:      # allererstes Bild sofort, damit nie ein leerer Kasten erscheint
            self._show_bg(bg_job(), W, H)
        self._rend.submit(bg_job)
        self._rend_fig.submit(fig_job)
        img = self._rend.take()
        if img is not None and img.size == (W, H):
            self._show_bg(img, W, H)
        res = self._rend_fig.take()
        if res is not None and (res[3], res[4]) == (W, H):
            self._show_fig(*res[:3])
        self._update_treasure(W, H)

    def _update_treasure(self, W, H):
        elapsed = 0.0
        if self._treasure_started_at is not None:
            elapsed = max(0.0, time.monotonic() - self._treasure_started_at)
            amount = scene.treasure_spring(elapsed)
            if elapsed >= 1.15:
                amount, elapsed, self._treasure_started_at = 1.0, 0.0, None
        else:
            amount = 1.0 if self._treasure_opened else 0.0
        image, x, y = scene.render_treasure(W, H, amount, elapsed)
        self._show_treasure(image, x, y)

    def _animate_treasure(self):
        if not self.winfo_exists():
            self._treasure_timer = None
            return
        w, h = self.winfo_width(), self.winfo_height()
        if w >= 80 and h >= 80:
            self._update_treasure(int(w), int(h))
        self._treasure_timer = None
        if self._treasure_started_at is not None:
            self._treasure_timer = self.after(16, self._animate_treasure)

    def _show_treasure(self, img, x, y):
        if self._treasure_item is None:
            self._treasure_item = self.create_image(0, 0, anchor="nw")
        if self._treasure_photo is not None and self._treasure_size == img.size and hasattr(self._treasure_photo, "paste"):
            self._treasure_photo.paste(img)
        else:
            self._treasure_photo = ImageTk.PhotoImage(img)
            self._treasure_size = img.size
            self.itemconfigure(self._treasure_item, image=self._treasure_photo)
        self.coords(self._treasure_item, x, y)

    def _show_bg(self, img, W, H):
        if self._bg_photo is not None and self._bg_size == (W, H) and hasattr(self._bg_photo, "paste"):
            self._bg_photo.paste(img.convert("RGB"))
        else:
            self._bg_photo = ImageTk.PhotoImage(img.convert("RGB"))
            self._bg_size = (W, H)
            if getattr(self, "_bg_item", None) is None:
                self._bg_item = self.create_image(0, 0, anchor="nw")
            self.itemconfigure(self._bg_item, image=self._bg_photo)

    def _show_fig(self, sprite, x, y):
        if self._fig_photo is not None and self._fig_size == sprite.size and hasattr(self._fig_photo, "paste"):
            self._fig_photo.paste(sprite)
        else:
            self._fig_photo = ImageTk.PhotoImage(sprite)
            self._fig_size = sprite.size
            self.itemconfigure(self._fig_item, image=self._fig_photo)
        self.coords(self._fig_item, x, y)
        self.tag_raise(self._fig_item)


class App(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BG)
        self.client_name = ("Legenden Insel · ChatGPT" if getattr(buildinfo, "CHANNEL", "official") == "chatgpt"
                            else "Legenden Insel")
        self.title(self.client_name)
        self.geometry("1060x680")
        self.minsize(920, 620)
        try:  # eigenes Fenstersymbol (CTk setzt kurz nach dem Start sein eigenes - daher verzoegert)
            self._icon = ImageTk.PhotoImage(appicon.make_icon(64))
            self.after(300, lambda: self.iconphoto(False, self._icon))
        except Exception:  # noqa: BLE001
            pass
        self.cfg = be.Config.load()
        self.q: queue.Queue = queue.Queue()
        self.busy = False
        self.logging_in = False
        self.page = "play"
        self.pages: dict[str, ctk.CTkFrame] = {}
        self.nav: dict[str, NavItem] = {}
        self.mod_vars: dict[str, ctk.BooleanVar] = {}

        be.append_log("[Start] App-Init: Grid wird eingerichtet.")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self._init_step("Sidebar", self._build_sidebar)
        self._init_step("Spielen-Seite", self._build_play)
        self._init_step("Profile", self._build_profiles)
        self._init_step("Server", self._build_servers)
        self._init_step("Screenshots", self._build_shots)
        self._init_step("Mods", self._build_mods)
        self._init_step("Freunde", self._build_friends)
        self._init_step("Capes registrieren", be.register_custom_capes)
        self._init_step("Kosmetik", self._build_cosmetics)
        self._init_step("Buddy", self._apply_buddy)
        self._init_step("Shop", self._build_shop)
        self._init_step("Cape-Editor", self._build_capeedit)
        self._init_step("Skin-Ansicht", lambda: self.hero.set_look(self.av_equipped))
        self._init_step("Skins", self._build_skins)
        self._init_step("Capes", self._build_capes)
        self._init_step("Bedrock", self._build_bedrock)
        self._init_step("Einstellungen", self._build_settings)
        self._init_step("Impressum", self._build_legal)
        self._init_step("Texturen", self._build_tex)
        self._init_step("Hauptseite anzeigen", lambda: self.show("play"))
        self._init_step("Maskottchen", self._build_mascot)
        self.after(4000, self._check_update)
        self._init_step("Konto aktualisieren", self._refresh_account)
        self.after(50, self._pump)
        self.after(100, self._spin)
        self._init_step("Skin aktualisieren", self._refresh_hero_skin)
        be.append_log("[Start] App-Init abgeschlossen.")

    def _init_step(self, label, callback):
        be.append_log(f"[Start] App-Init beginnt: {label}")
        result = callback()
        try:
            root_exists = bool(self.winfo_exists())
        except Exception as e:  # noqa: BLE001
            root_exists = f"{type(e).__name__}: {e}"
        be.append_log(f"[Start] App-Init abgeschlossen: {label}; root_exists={root_exists}")
        return result

    def destroy(self):
        be.append_log("[Start] App.destroy() aufgerufen.")
        return super().destroy()

    def report_callback_exception(self, exc, value, tb):
        be.append_log(f"[Tk] UI-Callback-Fehler: {value!r}")
        sys.excepthook(exc, value, tb)

    # ------------------------------------------------------------- Thread -> UI
    def ui(self, fn):
        self.q.put(fn)

    def _pump(self):
        # Ein Fehler in einem Callback darf die Schleife nie beenden, sonst friert die Anzeige ein.
        try:
            while True:
                try:
                    fn = self.q.get_nowait()
                except queue.Empty:
                    break
                try:
                    fn()
                except Exception as e:  # noqa: BLE001
                    be.append_log(f"[UI] Callback-Fehler: {e!r}")
        finally:
            self.after(50, self._pump)

    # ------------------------------------------------------------- Aufbau
    def _build_sidebar(self):
        bar = ctk.CTkFrame(self, width=130, corner_radius=0, fg_color=BG, border_width=0)
        bar.grid(row=0, column=0, rowspan=2, sticky="ns")
        bar.grid_propagate(False)
        ctk.CTkFrame(bar, width=1, fg_color=PANEL_HI, corner_radius=0).place(relx=1.0, x=-1, rely=0, relheight=1)
        try:
            import logo as logo_mod
            _b = logo_mod.badge(40)
            self._side_logo = ctk.CTkImage(light_image=_b, dark_image=_b, size=(52, 52))
            ctk.CTkLabel(bar, text="", image=self._side_logo, width=52, height=52).pack(pady=(14, 8))
        except Exception:  # noqa: BLE001
            ctk.CTkLabel(bar, text="LI", font=("Segoe UI", 20, "bold"), text_color=GOLD).pack(pady=(18, 10))
        ctk.CTkLabel(bar, text="LEGENDEN INSEL", font=("Segoe UI", 8, "bold"),
                     text_color=CREAM).pack(pady=(0, 12))
        groups = (
            ("SPIELEN", (("play", "Spielen", "\u25b6"), ("servers", "Server", "\u25a3"),
                         ("profiles", "Profile", "\u25c6"), ("mods", "Mods", "\u25a6"),
                         ("shots", "Screenshots", "\u25a4"))),
            ("AUSSTATTUNG", (("friends", "Freunde", "\u2665"), ("skins", "Skins", "\u263a"),
                             ("capes", "Capes", "\u25ac"), ("cosmetics", "Kosmetik", "\u2605"),
                             ("shop", "Shop", "\u2756"), ("tex", "Texturen", "\u25a9"),
                             ("bedrock", "Bedrock", "\u25c8"))),
            ("CLIENT", (("settings", "Optionen", "\u2699"), ("legal", "Impressum", "\u00a7"))),
        )
        self.nav_titles = {k: lbl for _, group in groups for k, lbl, _ in group}
        navf = ctk.CTkScrollableFrame(bar, fg_color="transparent", corner_radius=0, width=102)
        navf.pack(side="top", fill="both", expand=True, padx=(4, 2), pady=(0, 6))
        footer = ctk.CTkFrame(bar, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=14, pady=(0, 10))
        ctk.CTkFrame(footer, height=1, fg_color=PANEL_HI).pack(fill="x")
        ctk.CTkLabel(footer, text="LEGENDEN INSEL", font=("Segoe UI", 7, "bold"),
                     text_color=MUTED).pack(pady=(7, 0))
        for gi, (group_title, items) in enumerate(groups):
            if gi:
                ctk.CTkFrame(navf, height=1, fg_color=PANEL_HI).pack(fill="x", padx=12, pady=(7, 4))
            ctk.CTkLabel(navf, text=group_title, font=("Segoe UI", 8, "bold"), text_color=MUTED,
                         anchor="w").pack(fill="x", padx=12, pady=(5, 2))
            for key, label, icon in items:
                it = NavItem(navf, icon, label, lambda k=key: self.show(k), fg=BG, hi=PANEL_HI, glow=AQUA,
                             text=CREAM, muted=MUTED, gold=GOLD)
                it.pack(pady=2)
                self.nav[key] = it
        # ---- Kopfleiste ueber den Seiten: Titel links, Profil und Konto rechts
        top = ctk.CTkFrame(self, height=62, corner_radius=0, fg_color=PANEL)
        top.grid(row=0, column=1, sticky="ew")
        top.pack_propagate(False)
        left = ctk.CTkFrame(top, fg_color="transparent")
        left.pack(side="left", padx=(22, 0))
        self.top_title = ctk.CTkLabel(left, text="SPIELEN", font=("Segoe UI", 17, "bold"), text_color=CREAM,
                                      anchor="w")
        self.top_title.pack(fill="x", pady=(10, 0))
        ctk.CTkLabel(left, text=f"{self.client_name}  \u00b7  Build {be.current_build()}", font=("Segoe UI", 10),
                     text_color=MUTED, anchor="w").pack(fill="x")
        self.acc_btn = AnimButton(top, text="", width=110, height=34, corner_radius=10, fg_color=BG,
                                  hover_color=HOVER, command=self.on_account)
        self.acc_btn.pack(side="right", padx=(8, 18))
        chip = ctk.CTkFrame(top, fg_color=BG, corner_radius=12, border_width=1, border_color=PANEL_HI)
        chip.pack(side="right", padx=6, pady=9)
        self.acc_head = ctk.CTkLabel(chip, text="\u263a", width=34, height=34, corner_radius=8, fg_color=HOVER,
                                     text_color=CREAM, font=("Segoe UI", 16))
        self.acc_head.pack(side="left", padx=(6, 8), pady=5)
        col = ctk.CTkFrame(chip, fg_color="transparent")
        col.pack(side="left", padx=(0, 12))
        self.acc_label = ctk.CTkLabel(col, text="", font=("Segoe UI", 13, "bold"), text_color=CREAM, anchor="w")
        self.acc_label.pack(fill="x")
        self.acc_sub = ctk.CTkLabel(col, text="", font=("Segoe UI", 10), text_color=MUTED, anchor="w")
        self.acc_sub.pack(fill="x")
        self.prof_menu = ctk.CTkOptionMenu(top, values=["Standard"], fg_color=BG, button_color=HOVER,
                                           button_hover_color=HOVER, corner_radius=10, width=150,
                                           command=self._pick_profile_name)
        self.prof_menu.pack(side="right", padx=6)
        ctk.CTkLabel(top, text="PROFIL", text_color=MUTED, font=("Segoe UI", 10, "bold")).pack(side="right")
        ctk.CTkFrame(top, height=1, fg_color=PANEL_HI).place(relx=0, rely=1.0, relwidth=1.0, anchor="sw")

    def _page(self, key: str) -> ctk.CTkFrame:
        f = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        f.grid(row=1, column=1, sticky="nsew")
        self.pages[key] = f
        return f

    def _build_play(self):
        p = self._page("play")
        p.grid_rowconfigure(0, weight=1)
        p.grid_columnconfigure(0, weight=1)
        self.hero = Hero(p, self.cfg.animations)
        self.hero.grid(row=0, column=0, sticky="nsew")
        self.hero.on_treasure = self._unlock_treasure_buddy

        # Serverliste und Neuigkeiten teilen sich ein kompaktes Panel mit zwei klaren Ansichten.
        self.qj = ctk.CTkFrame(p, fg_color=PANEL, corner_radius=16, border_width=1, border_color=PANEL_HI,
                               width=250)
        self.qj.place(relx=1.0, x=-14, y=14, anchor="ne")
        ctk.CTkLabel(self.qj, text="INSEL-ÜBERSICHT", font=("Segoe UI", 10, "bold"),
                     text_color=AQUA).pack(anchor="w", padx=14, pady=(10, 4))
        self.qj_tabs = ctk.CTkSegmentedButton(
            self.qj, values=["Server", "Neuigkeiten"], selected_color=PANEL_HI,
            selected_hover_color=HOVER, unselected_color=BG, unselected_hover_color=PANEL_HI,
            text_color=CREAM, command=self._home_panel)
        self.qj_tabs.pack(fill="x", padx=10, pady=(0, 6))
        self.qj_tabs.set("Server")
        self.qj_content = ctk.CTkFrame(self.qj, fg_color="transparent")
        self.qj_content.pack(fill="x", padx=6, pady=(0, 8))
        self.qj_rows = ctk.CTkFrame(self.qj_content, fg_color="transparent")
        self.qj_imgs = []
        self.qj_news = ctk.CTkFrame(self.qj_content, fg_color="transparent")
        for n in news.NEWS[:3]:
            card = ctk.CTkFrame(self.qj_news, fg_color=PANEL_HI, corner_radius=10)
            card.pack(fill="x", padx=4, pady=3)
            ctk.CTkFrame(card, width=4, height=1, fg_color=n["color"], corner_radius=2).pack(
                side="left", fill="y", padx=(6, 6), pady=6)
            col = ctk.CTkFrame(card, fg_color="transparent")
            col.pack(side="left", fill="x", expand=True, pady=6)
            ctk.CTkLabel(col, text=n["title"], font=("Segoe UI", 12, "bold"), text_color=CREAM,
                         anchor="w").pack(fill="x")
            ctk.CTkLabel(col, text=n["text"], font=("Segoe UI", 10), text_color=MUTED, anchor="w",
                         justify="left", wraplength=190).pack(fill="x")
        self._home_panel("Server")

        # Gemeinsamer Start-Dock: Skin-Hinweis, Startaktion und Status sind als eine Flaeche gestaltet.
        low = ctk.CTkFrame(p, fg_color=PANEL, corner_radius=18, border_width=1, border_color=PANEL_HI)
        low.grid(row=1, column=0, sticky="ew", padx=16, pady=(8, 12))
        low.grid_columnconfigure(0, weight=3)
        low.grid_columnconfigure(1, weight=0, minsize=292)
        low.grid_columnconfigure(2, weight=7)
        low.grid_rowconfigure(0, weight=1)

        skin_info = ctk.CTkFrame(low, fg_color="transparent")
        skin_info.grid(row=0, column=0, sticky="nsew", padx=(18, 8), pady=12)
        ctk.CTkLabel(skin_info, text="3D-SKIN", font=("Segoe UI", 10, "bold"),
                     text_color=AQUA, anchor="w").pack(anchor="w", pady=(3, 3))
        ctk.CTkLabel(skin_info, text="Dein Charakter\nist drehbar", font=("Segoe UI", 14, "bold"),
                     text_color=CREAM, anchor="w", justify="left").pack(anchor="w")
        ctk.CTkLabel(skin_info, text="Zieh ihn mit der Maus\nlinks oder rechts.", font=("Segoe UI", 10),
                     text_color=MUTED, anchor="w", justify="left").pack(anchor="w", pady=(4, 0))
        self.treasure_hint = ctk.CTkLabel(skin_info, text="Finde die goldene Truhe im Hintergrund.",
                                          font=("Segoe UI", 9, "bold"), text_color=MUTED,
                                          anchor="w", justify="left", wraplength=170)
        self.treasure_hint.pack(anchor="w", pady=(5, 0))

        launch = ctk.CTkFrame(low, fg_color="transparent")
        launch.grid(row=0, column=1, sticky="nsew", padx=8, pady=10)
        self.play_meta = ctk.CTkLabel(
            launch, text=f"{self.cfg.profile['name']}  ·  Minecraft {be.mc_of(self.cfg.profile)}",
            font=("Segoe UI", 10), text_color=MUTED, wraplength=272)
        self.play_meta.pack(pady=(0, 5))
        self.play_btn = AnimButton(launch, text="INSEL BETRETEN", width=260, height=52, corner_radius=14,
                                   fg_color=AQUA, hover_color=HOVER, text_color=ON_AQUA,
                                   font=("Segoe UI", 16, "bold"), command=self.on_play)
        self.play_btn.pack()
        self.join_btn = AnimButton(launch, text="Direkt auf legendeninsel.net", width=260, height=29,
                                   corner_radius=9, fg_color=PANEL_HI, hover_color=HOVER, text_color=CREAM,
                                   font=("Segoe UI", 10), command=lambda: self.on_play(join=True))
        self.join_btn.pack(pady=(6, 0))

        status_area = ctk.CTkFrame(low, fg_color="transparent")
        status_area.grid(row=0, column=2, sticky="nsew", padx=(8, 18), pady=10)
        status_area.grid_columnconfigure(0, weight=1)
        status_head = ctk.CTkFrame(status_area, fg_color="transparent")
        status_head.grid(row=0, column=0, sticky="ew")
        status_head.grid_columnconfigure(0, weight=1)
        self.status = ctk.CTkLabel(status_head, text="Bereit.", text_color=MUTED, anchor="w")
        self.status.grid(row=0, column=0, sticky="ew")
        self.log_toggle = AnimButton(status_head, text="Protokoll anzeigen", width=132, height=25,
                                     corner_radius=8, fg_color="transparent", hover_color=PANEL_HI,
                                     text_color=MUTED, font=("Segoe UI", 10),
                                     command=self._toggle_log)
        self.log_toggle.grid(row=0, column=1, padx=(8, 0))
        self.srv_label = ctk.CTkLabel(status_area, text="Server: wird geprueft ...", text_color=MUTED,
                                      font=("Segoe UI", 10), anchor="w")
        self.srv_label.grid(row=1, column=0, sticky="w", pady=(4, 5))
        self.bar = ctk.CTkProgressBar(status_area, progress_color=AQUA, fg_color=BG, height=8)
        self.bar.set(0)
        self.bar.grid(row=2, column=0, sticky="ew")
        self._log_visible = False
        self.log = ctk.CTkTextbox(status_area, height=54, fg_color=BG, text_color=MUTED,
                                  font=("Consolas", 10))
        self.log.grid(row=3, column=0, sticky="ew", pady=(6, 2))
        self.log.configure(state="disabled")
        self.log.grid_remove()
        self.chips = ctk.CTkLabel(status_area, text="", text_color=AQUA, anchor="w", font=("Segoe UI", 11))
        self.chips.grid(row=4, column=0, sticky="ew", pady=(4, 0))
        self.after(900, self._srv_check)

    def _home_panel(self, value):
        self.qj_rows.pack_forget()
        self.qj_news.pack_forget()
        if value == "Neuigkeiten":
            self.qj_news.pack(fill="x")
        else:
            self.qj_rows.pack(fill="x")

    def _toggle_log(self):
        self._log_visible = not self._log_visible
        if self._log_visible:
            self.log.grid()
            self.log_toggle.configure(text="Protokoll ausblenden")
        else:
            self.log.grid_remove()
            self.log_toggle.configure(text="Protokoll anzeigen")

    # ------------------------------------------------------------- Screenshots
    def _build_shots(self):
        p = self._page("shots")
        p.grid_rowconfigure(1, weight=1)
        p.grid_columnconfigure(0, weight=1)
        top = ctk.CTkFrame(p, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 6))
        self._title(top, "Screenshots", inline=True)
        AnimButton(top, text="Ordner oeffnen", width=140, fg_color=PANEL_HI, hover_color=HOVER,
                      command=self._shots_folder).pack(side="right")
        AnimButton(top, text="Neu laden", width=110, fg_color=PANEL_HI, hover_color=HOVER,
                      command=self._render_shots).pack(side="right", padx=8)
        self.shots_list = ctk.CTkScrollableFrame(p, fg_color="transparent")
        self.shots_list.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 14))
        self._shots_width = 0
        self._shots_resize_job = None
        self.shots_list.bind("<Configure>", self._shots_grid_resize, add="+")
        self.shot_imgs = []
        self._render_shots()

    def _shots_folder(self):
        d = be.profile_dir(self.cfg.profile) / "screenshots"
        d.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(d))  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            webbrowser.open(d.as_uri())

    def _shots_grid_resize(self, e):
        width = getattr(e, "width", 0)
        if width < 220 or abs(width - self._shots_width) < 70:
            return
        if self._shots_resize_job is not None:
            try:
                self.after_cancel(self._shots_resize_job)
            except Exception:  # noqa: BLE001
                pass
        self._shots_resize_job = self.after(140, self._render_shots)

    def _render_shots(self):
        self._shots_resize_job = None
        for w in self.shots_list.winfo_children():
            w.destroy()
        self.shot_imgs.clear()
        files = be.list_screenshots(self.cfg)
        if not files:
            ctk.CTkLabel(self.shots_list, text="Noch keine Screenshots. Im Spiel mit F2 aufnehmen - sie erscheinen hier.",
                         text_color=MUTED).pack(pady=40)
            return
        width = self.shots_list.winfo_width()
        if width < 220:
            width = 860
        cols = max(1, min(4, width // 270))
        thumb_w = max(160, min(320, (width - cols * 12) // cols - 16))
        thumb_h = int(thumb_w * 9 / 16)
        self._shots_width = width
        for c in range(4):
            self.shots_list.grid_columnconfigure(c, weight=1 if c < cols else 0, uniform="shots")
        months = ("Januar", "Februar", "Maerz", "April", "Mai", "Juni", "Juli", "August", "September",
                  "Oktober", "November", "Dezember")
        groups: dict[str, list] = {}
        for f in files:
            t = time.localtime(f.stat().st_mtime)
            groups.setdefault(f"{months[t.tm_mon - 1]} {t.tm_year}", []).append(f)
        row = 0
        for title, items in groups.items():
            ctk.CTkLabel(self.shots_list, text=f"{title}   {len(items)}", font=("Segoe UI", 15, "bold"),
                         text_color=CREAM, anchor="w").grid(row=row, column=0, columnspan=cols, sticky="w",
                                                           padx=8, pady=(12, 2))
            row += 1
            for i, f in enumerate(items):
                card = ctk.CTkFrame(self.shots_list, fg_color=PANEL, corner_radius=12, border_width=1,
                                    border_color=PANEL_HI)
                card.grid(row=row + i // cols, column=i % cols, padx=6, pady=6, sticky="nsew")
                try:
                    im = Image.open(f)
                    im.thumbnail((thumb_w, thumb_h))
                    ci = ctk.CTkImage(light_image=im, dark_image=im, size=im.size)
                    self.shot_imgs.append(ci)
                    lbl = ctk.CTkLabel(card, text="", image=ci, cursor="hand2")
                except Exception:  # noqa: BLE001
                    lbl = ctk.CTkLabel(card, text="(nicht lesbar)", text_color=MUTED)
                lbl.pack(padx=8, pady=(8, 4))
                lbl.bind("<Button-1>", lambda e, p=f: self._shot_open(p))
                when = time.strftime("%d.%m.%Y, %H:%M", time.localtime(f.stat().st_mtime))
                ctk.CTkLabel(card, text=when, font=("Segoe UI", 10), text_color=MUTED).pack()
                AnimButton(card, text="Loeschen", height=24, fg_color=PANEL_HI, hover_color=CORAL,
                              command=lambda p=f: self._shot_delete(p)).pack(pady=(2, 8))
            row += (len(items) + cols - 1) // cols

    def _shot_open(self, path):
        try:
            os.startfile(str(path))  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            webbrowser.open(Path(path).as_uri())

    def _shot_delete(self, path):
        try:
            Path(path).unlink()
        except OSError:
            pass
        self._render_shots()

    # ------------------------------------------------------------- Server & Banner
    def _build_servers(self):
        p = self._page("servers")
        self._title(p, "Server")
        ctk.CTkLabel(p, text="Deine Server mit eigenem Banner-Bild. Die Server und Banner erscheinen auch in der "
                             "Serverliste im Spiel.", text_color=MUTED, wraplength=720, justify="left").pack(
            anchor="w", padx=28, pady=(2, 8))
        bar = ctk.CTkFrame(p, fg_color=PANEL, corner_radius=14)
        bar.pack(fill="x", padx=28, pady=(0, 8))
        self.sv_name = ctk.CTkEntry(bar, width=170, placeholder_text="Name", fg_color=BG, border_color=PANEL_HI)
        self.sv_name.pack(side="left", padx=(14, 8), pady=12)
        self.sv_ip = ctk.CTkEntry(bar, width=240, placeholder_text="Adresse, z. B. play.beispiel.net", fg_color=BG,
                                  border_color=PANEL_HI)
        self.sv_ip.pack(side="left", padx=(0, 8))
        AnimButton(bar, text="+ Server hinzufuegen", width=170, corner_radius=10, fg_color=AQUA,
                      text_color=ON_AQUA, hover_color=HOVER, command=self._sv_add).pack(side="left")
        inv = ctk.CTkFrame(p, fg_color=PANEL, corner_radius=14)
        inv.pack(fill="x", padx=28, pady=(0, 8))
        self.sv_inv = ctk.CTkEntry(inv, width=420, placeholder_text="Einladung eines Freundes hier einfuegen (Adresse)",
                                   fg_color=BG, border_color=PANEL_HI)
        self.sv_inv.pack(side="left", padx=(14, 8), pady=12)
        AnimButton(inv, text="Einladung beitreten", width=170, corner_radius=10, fg_color=GOLD,
                   text_color="#1A1204", hover_color="#FFD27A", command=self._sv_invite).pack(side="left")
        self.sv_msg = ctk.CTkLabel(p, text="", text_color=MUTED, anchor="w")
        self.sv_msg.pack(fill="x", padx=30)
        self.sv_list = ctk.CTkScrollableFrame(p, fg_color=BG)
        self.sv_list.pack(fill="both", expand=True, padx=22, pady=(0, 14))
        self.sv_images: list = []
        self._render_servers()

    def _sv_invite(self):
        addr = be.parse_invite(self.sv_inv.get())
        if not addr:
            self._sv_say("In dem Text steht keine Server-Adresse (z. B. 192.168.0.5:25565).", CORAL)
            return
        self.sv_inv.delete(0, "end")
        self._sv_say(f"Trete {addr} bei ...", AQUA)
        self._sv_join(addr)

    def _sv_say(self, text, color=MUTED):
        self.sv_msg.configure(text=text, text_color=color)

    def _render_servers(self):
        for w in self.sv_list.winfo_children():
            w.destroy()
        self.sv_images.clear()
        for s in be.all_servers(self.cfg):
            card = ctk.CTkFrame(self.sv_list, fg_color=PANEL, corner_radius=16, border_width=1,
                                border_color=PANEL_HI)
            card.pack(fill="x", padx=6, pady=6)
            banner = ctk.CTkLabel(card, text="", height=64, corner_radius=12, fg_color=PANEL_HI)
            path = be.banner_path(s["ip"])
            if path:
                try:
                    from PIL import Image as _I
                    im = _I.open(path)
                    im.load()
                    ci = ctk.CTkImage(light_image=im, dark_image=im, size=(536, 63))
                    self.sv_images.append(ci)
                    banner.configure(image=ci)
                except Exception:  # noqa: BLE001
                    pass
            else:
                banner.configure(text="Kein Banner - klicke auf 'Banner waehlen'", text_color=MUTED)
            banner.pack(fill="x", padx=8, pady=(8, 4))
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=(0, 10))
            col = ctk.CTkFrame(row, fg_color="transparent")
            col.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(col, text=s["name"] + ("  \u2714" if s["official"] else ""), anchor="w",
                         font=("Segoe UI", 15, "bold"), text_color=GOLD if s["official"] else CREAM).pack(fill="x")
            status = ctk.CTkLabel(col, text=s["ip"], anchor="w", text_color=MUTED, font=("Segoe UI", 11))
            status.pack(fill="x")
            threading.Thread(target=self._sv_ping, args=(status, s["ip"]), daemon=True).start()
            if not s["official"]:
                AnimButton(row, text="\u2715", width=34, fg_color=PANEL_HI, hover_color=CORAL,
                              command=lambda i=s["ip"]: self._sv_remove(i)).pack(side="right", padx=(6, 0))
            if path:
                AnimButton(row, text="Banner entfernen", width=130, fg_color=PANEL_HI, hover_color=HOVER,
                              command=lambda i=s["ip"]: self._sv_banner_clear(i)).pack(side="right", padx=6)
            AnimButton(row, text="Banner waehlen", width=130, fg_color=PANEL_HI, hover_color=HOVER,
                          command=lambda i=s["ip"]: self._sv_banner_pick(i)).pack(side="right", padx=6)
            AnimButton(row, text="Beitreten", width=100, fg_color=GOLD, text_color="#1A1204",
                          hover_color="#FFD27A", command=lambda i=s["ip"]: self._sv_join(i)).pack(side="right", padx=6)

    def _sv_ping(self, label, ip):
        host, _, port = ip.partition(":")
        st = be.server_status(host, int(port) if port.isdigit() else 25565)
        txt = (f"{ip}   \u25cf {st['players']}/{st['max']} online" if st["online"]
               else f"{ip}   \u25cb nicht erreichbar")
        self.ui(lambda: label.configure(text=txt, text_color="#4ADE80" if st["online"] else MUTED))

    def _sv_add(self):
        try:
            be.add_server(self.cfg, self.sv_name.get(), self.sv_ip.get())
        except ValueError as e:
            self._sv_say(str(e), CORAL)
            return
        self.sv_name.delete(0, "end")
        self.sv_ip.delete(0, "end")
        self._sv_say("Server hinzugefuegt. Er steht beim naechsten Start in der Serverliste im Spiel.", AQUA)
        self._render_servers()

    def _sv_remove(self, ip):
        be.remove_server(self.cfg, ip)
        self._render_servers()

    def _sv_banner_pick(self, ip):
        try:
            from tkinter import filedialog
            f = filedialog.askopenfilename(title="Bild fuer das Server-Banner waehlen", parent=self,
                                           filetypes=[("Bilder", "*.png *.jpg *.jpeg *.gif *.webp *.bmp")])
        except Exception:  # noqa: BLE001
            return
        if not f:
            return
        try:
            be.set_banner(ip, Path(f))
        except ValueError as e:
            self._sv_say(str(e), CORAL)
            return
        self._sv_say("Banner gespeichert - im Spiel siehst du es nach dem naechsten Start.", AQUA)
        self._render_servers()

    def _sv_banner_clear(self, ip):
        be.remove_banner(ip)
        self._render_servers()

    def _sv_join(self, ip):
        self.show("play")
        self.on_play_server(ip)

    def on_play_server(self, ip):
        if self.busy:
            return
        if not be.has_account(self.cfg):
            self.login(then_play=True)
            return
        self._join_host = ip
        self.busy = True
        self.play_btn.configure(state="disabled", text="BITTE WARTEN ...")
        threading.Thread(target=self._play_worker, daemon=True).start()

    # ------------------------------------------------------------- Profile
    def _build_profiles(self):
        p = self._page("profiles")
        self._title(p, "Profile")
        ram = be.total_ram_gb()
        hint = ("Jedes Profil hat eigene Mods, Welten, Einstellungen und Arbeitsspeicher."
                + (f"  Dein PC hat {ram} GB RAM - fuer fluessiges Spielen empfehlen wir die Voreinstellung "
                   "'Sparsam'." if ram <= 8 else ""))
        ctk.CTkLabel(p, text=hint, text_color=MUTED, wraplength=720, justify="left").pack(
            anchor="w", padx=28, pady=(2, 8))
        body = ctk.CTkFrame(p, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=(0, 14))
        bar = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=14)
        bar.pack(fill="x", pady=(0, 10))
        self.pf_new = ctk.CTkEntry(bar, width=220, placeholder_text="Name fuer neues Profil", fg_color=BG,
                                   border_color=PANEL_HI)
        self.pf_new.pack(side="left", padx=(14, 8), pady=12)
        self.kit_names = {"Leeres Profil": None, **{v["name"]: k for k, v in kits.KITS.items()}}
        self.pf_kit_new = ctk.CTkOptionMenu(bar, values=list(self.kit_names), width=170, fg_color=PANEL_HI,
                                            button_color=HOVER, corner_radius=10)
        self.pf_kit_new.set("Leeres Profil")
        self.pf_kit_new.pack(side="left", padx=(0, 8))
        AnimButton(bar, text="+ Neues Profil", width=130, corner_radius=10, fg_color=AQUA, text_color=ON_AQUA,
                      hover_color=HOVER, command=lambda: self._pf_create(False)).pack(side="left", padx=(0, 8))
        AnimButton(bar, text="Kopie des aktiven", width=140, corner_radius=10, fg_color=PANEL_HI,
                      hover_color=HOVER, command=lambda: self._pf_create(True)).pack(side="left")
        self.pf_search = ctk.CTkEntry(bar, width=190, placeholder_text="Profile durchsuchen ...", fg_color=BG,
                                      border_color=PANEL_HI)
        self.pf_search.pack(side="right", padx=14)
        self.pf_search.bind("<KeyRelease>", lambda e: self._refresh_profile_widgets())
        self.pf_list = ctk.CTkScrollableFrame(body, fg_color="transparent", height=300)
        self.pf_list.pack(fill="x", pady=(0, 10))

        right = ctk.CTkScrollableFrame(body, fg_color=BG, corner_radius=0)
        right.pack(fill="both", expand=True)
        self.pf_title = ctk.CTkLabel(right, text="", font=("Georgia", 21, "bold"), text_color=CREAM,
                                     anchor="w")
        self.pf_title.pack(fill="x", padx=12, pady=(8, 2))
        self.pf_msg = ctk.CTkLabel(right, text="", text_color=MUTED, wraplength=680, justify="left", anchor="w")
        self.pf_msg.pack(fill="x", padx=12, pady=(0, 6))

        self.pf_editor_tabs = ctk.CTkSegmentedButton(
            right, values=["Start & Leistung", "HUD & Hotkeys", "Profil teilen"],
            selected_color=PANEL_HI, selected_hover_color=HOVER, unselected_color=BG,
            unselected_hover_color=PANEL_HI, text_color=CREAM, command=self._pf_editor_tab)
        self.pf_editor_tabs.pack(fill="x", padx=10, pady=(0, 6))
        self.pf_editor = ctk.CTkFrame(right, fg_color="transparent")
        self.pf_editor.pack(fill="both", expand=True)
        self.pf_general = ctk.CTkFrame(self.pf_editor, fg_color="transparent")
        self.pf_hud_page = ctk.CTkFrame(self.pf_editor, fg_color="transparent")
        self.pf_tools_page = ctk.CTkFrame(self.pf_editor, fg_color="transparent")

        base = self._section(self.pf_general, "Profil & Leistung",
                             "Name, Arbeitsspeicher, Minecraft-Version und Grafik-Voreinstellung.")
        nm = ctk.CTkFrame(base, fg_color="transparent")
        nm.pack(fill="x", pady=(2, 8))
        self.pf_name = ctk.CTkEntry(nm, width=260, fg_color=BG, border_color=PANEL_HI,
                                    placeholder_text="Profilname")
        self.pf_name.pack(side="left", padx=(0, 8))
        AnimButton(nm, text="Umbenennen", width=120, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._pf_rename).pack(side="left")

        ctk.CTkLabel(base, text="Arbeitsspeicher", text_color=CREAM,
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(4, 0))
        self.ram_label = ctk.CTkLabel(base, text="", text_color=AQUA, font=("Segoe UI", 11, "bold"))
        self.ram_label.pack(anchor="w")
        self.max_ram = max(4, min(16, ram - 2))
        self.ram_slider = ctk.CTkSlider(base, from_=2, to=self.max_ram, number_of_steps=self.max_ram - 2,
                                        width=360, progress_color=AQUA, command=self._set_ram)
        self.ram_slider.pack(anchor="w", pady=(2, 8))

        ctk.CTkLabel(base, text="Minecraft-Version", text_color=CREAM,
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(3, 0))
        self.mc_menu = ctk.CTkOptionMenu(
            base, values=sorted(set(be.FALLBACK_VERSIONS + [be.mc_of(self.cfg.profile)]),
                                key=be.version_key, reverse=True),
            width=260, fg_color=PANEL_HI, button_color=HOVER, command=self._pf_mc)
        self.mc_menu.pack(anchor="w", pady=(4, 2))
        self.mc_note = ctk.CTkLabel(base, text="", text_color=MUTED, wraplength=620,
                                    justify="left", anchor="w")
        self.mc_note.pack(anchor="w", pady=(0, 6))
        threading.Thread(target=self._load_mc_versions, daemon=True).start()

        ctk.CTkLabel(base, text="Grafik-Voreinstellung", text_color=CREAM,
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(3, 0))
        self.preset_names = {v["name"]: k for k, v in be.PRESETS.items()}
        self.preset_menu = ctk.CTkOptionMenu(base, values=list(self.preset_names), width=260,
                                             fg_color=PANEL_HI, button_color=HOVER, command=self._pf_preset)
        self.preset_menu.pack(anchor="w", pady=(4, 2))
        ctk.CTkLabel(base, text="Sparsam reduziert RAM-Bedarf, Sichtweite und aufwendige Effekte. "
                                 "Jeder Wert bleibt einzeln anpassbar.",
                     text_color=MUTED, wraplength=620, justify="left").pack(anchor="w", pady=(0, 4))

        kit_card = self._section(self.pf_general, "Profil-Vorlage",
                                 "Mit einem Kit kannst du Mods, HUD und Tastenbelegung gemeinsam einrichten.")
        self.pf_kit_info = ctk.CTkLabel(kit_card, text="", text_color=MUTED, wraplength=620,
                                        justify="left", anchor="w")
        row = ctk.CTkFrame(kit_card, fg_color="transparent")
        row.pack(fill="x", pady=(2, 4))
        self.pf_kit_menu = ctk.CTkOptionMenu(row, values=[v["name"] for v in kits.KITS.values()],
                                             width=230, fg_color=PANEL_HI, button_color=HOVER)
        self.pf_kit_menu.pack(side="left", padx=(0, 8))
        AnimButton(row, text="Kit anwenden", width=130, fg_color=AQUA, text_color=ON_AQUA,
                   hover_color=HOVER, command=self._pf_apply_kit).pack(side="left")
        self.pf_kit_info.pack(fill="x", pady=(4, 0))

        hud_card = self._section(self.pf_hud_page, "HUD-Anzeigen",
                                 "Wähle die Informationen aus, die im Spiel eingeblendet werden.")
        self.hud_box = ctk.CTkFrame(hud_card, fg_color="transparent")
        self.hud_box.pack(fill="x", pady=(2, 6))
        self.hud_vars = {}
        for i, (hid, label) in enumerate(kits.HUD_LABELS):
            var = ctk.BooleanVar(value=False)
            self.hud_vars[hid] = var
            ctk.CTkSwitch(self.hud_box, text=label, variable=var, progress_color=AQUA, text_color=CREAM,
                          command=lambda h=hid: self._pf_hud(h)).grid(row=i // 3, column=i % 3, sticky="w",
                                                                      padx=(0, 18), pady=4)

        hotkey_card = self._section(self.pf_hud_page, "Tastenbelegung",
                                    "Eine Taste pro Feld. Die Belegung gilt für dieses Profil und wird beim "
                                    "Spielstart gesetzt.")
        self.hk_box = ctk.CTkFrame(hotkey_card, fg_color="transparent")
        self.hk_box.pack(fill="x", pady=(2, 6))
        self.hk_entries = {}
        for i, (key, label) in enumerate(kits.HOTKEY_ACTIONS):
            ctk.CTkLabel(self.hk_box, text=label, text_color=CREAM, anchor="w", width=230).grid(
                row=i, column=0, sticky="w", pady=3)
            e = ctk.CTkEntry(self.hk_box, width=120, fg_color=BG, border_color=PANEL_HI)
            e.grid(row=i, column=1, sticky="w", padx=8, pady=3)
            self.hk_entries[key] = e
        hrow = ctk.CTkFrame(hotkey_card, fg_color="transparent")
        hrow.pack(fill="x", pady=(2, 2))
        AnimButton(hrow, text="Tasten speichern", width=145, fg_color=AQUA, text_color=ON_AQUA,
                   hover_color=HOVER, command=self._pf_save_hotkeys).pack(side="left", padx=(0, 8))
        AnimButton(hrow, text="Aus dem Spiel übernehmen", width=200, fg_color=PANEL_HI,
                   hover_color=HOVER, command=self._pf_read_hotkeys).pack(side="left", padx=(0, 8))
        AnimButton(hrow, text="Standard", width=95, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._pf_default_hotkeys).pack(side="left")

        tools_card = self._section(self.pf_tools_page, "Profil verwalten",
                                   "Öffne den Profilordner, teile deinen Profil-Code oder entferne das Profil.")
        actions = ctk.CTkFrame(tools_card, fg_color="transparent")
        actions.pack(fill="x", pady=(2, 8))
        AnimButton(actions, text="Ordner öffnen", width=140, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._open_folder).pack(side="left", padx=(0, 8))
        AnimButton(actions, text="Profil löschen", width=140, fg_color=PANEL_HI, hover_color=CORAL,
                   command=self._pf_delete).pack(side="left")
        share = self._section(self.pf_tools_page, "Profil-Code",
                              "Exportiere dein Profil oder importiere den Code eines Freundes.")
        row = ctk.CTkFrame(share, fg_color="transparent")
        row.pack(fill="x", pady=(2, 4))
        AnimButton(row, text="Code kopieren", width=145, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._pf_export).pack(side="left", padx=(0, 8))
        self.pf_code = ctk.CTkEntry(row, width=210, placeholder_text="LI1:...", fg_color=BG,
                                    border_color=PANEL_HI)
        self.pf_code.pack(side="left", padx=(0, 6))
        AnimButton(row, text="Importieren", width=110, fg_color=AQUA, text_color=ON_AQUA,
                   hover_color=HOVER, command=self._pf_import).pack(side="left")
        self.pf_editor_tabs.set("Start & Leistung")
        self._pf_editor_tab("Start & Leistung")
        self._refresh_profile_widgets()

    def _pf_editor_tab(self, value):
        for frame in (self.pf_general, self.pf_hud_page, self.pf_tools_page):
            frame.pack_forget()
        frame = {"Start & Leistung": self.pf_general, "HUD & Hotkeys": self.pf_hud_page,
                 "Profil teilen": self.pf_tools_page}.get(value, self.pf_general)
        frame.pack(fill="both", expand=True)

    def _update_chips(self):
        pr = self.cfg.profile
        preset = be.PRESETS.get(pr["preset"], be.PRESETS["normal"])["name"]
        self.chips.configure(text=f"Profil: {pr['name']}   \u00b7   {pr['ram_gb']} GB RAM   \u00b7   {preset}"
                                  f"   \u00b7   Minecraft {be.mc_of(pr)} + Fabric")

    def _load_mc_versions(self):
        vs = be.supported_versions()

        def apply():
            cur = be.mc_of(self.cfg.profile)
            self.mc_menu.configure(values=sorted(set(vs + [cur]), key=be.version_key, reverse=True))

        self.ui(apply)

    def _mc_note(self):
        v = be.mc_of(self.cfg.profile)
        self.mc_menu.set(v)
        self.mc_note.configure(text="" if v == be.MC_VERSION else
                               f"In {v} laeuft Minecraft mit Fabric und deinen Mods - die Legenden-Insel-Mod "
                               f"(HUD, Kosmetik, Menues) gibt es nur fuer {be.MC_VERSION}.")

    def _pf_mc(self, v):
        if self.busy:
            self.set_status("Versionswechsel ist waehrend des Starts nicht moeglich.", CORAL)
            self._mc_note()
            return
        self.cfg.profile["mc_version"] = v
        self.cfg.save()
        self._mc_note()
        self._update_chips()
        self._pf_say(f"Minecraft {v} gewaehlt - beim naechsten Start wird es geladen, Mods werden passend geholt.",
                     AQUA)

    def _pf_say(self, text, color=MUTED):
        self.pf_msg.configure(text=text, text_color=color)

    def _refresh_profile_widgets(self):
        """Gleicht alle Anzeigen (Seitenleiste, Profile, Mods, RAM) mit dem aktiven Profil ab."""
        pr = self.cfg.profile
        names = [x["name"] for x in self.cfg.profiles]
        self.prof_menu.configure(values=names)
        self.prof_menu.set(pr["name"])
        if hasattr(self, "play_meta"):
            self.play_meta.configure(text=f"{pr['name']}  ·  Minecraft {be.mc_of(pr)}")
        self.pf_title.configure(text=pr["name"])
        self._mc_note()
        self.pf_name.delete(0, "end")
        self.pf_name.insert(0, pr["name"])
        pr["ram_gb"] = max(2, min(self.max_ram, int(pr["ram_gb"])))
        self.ram_slider.set(pr["ram_gb"])
        self.ram_label.configure(text=f"{pr['ram_gb']} GB (von {be.total_ram_gb()} GB im Rechner)")
        self.preset_menu.set(be.PRESETS.get(pr["preset"], be.PRESETS["normal"])["name"])
        self._update_chips()
        for m in be.CATALOG:
            if m.slug in self.mod_vars:
                self.mod_vars[m.slug].set(pr["mods"].get(m.slug, m.default))
        if hasattr(self, "mods_mine_list"):
            self._render_mine()
            for br in getattr(self, "browsers", {}).values():
                for slug in list(br.buttons):
                    br._style(slug)
        for w in self.pf_list.winfo_children():
            w.destroy()
        q = self.pf_search.get().strip().lower() if hasattr(self, "pf_search") else ""
        for x in self.cfg.profiles:
            if q and q not in x["name"].lower():
                continue
            active = x["id"] == pr["id"]
            kit = kits.KITS.get(x.get("kit", ""))
            color = x.get("color") or HOVER
            base_border = color if active else PANEL_HI
            card = ctk.CTkFrame(self.pf_list, height=80, fg_color=PANEL, corner_radius=16, border_width=2,
                                border_color=base_border)
            card.pack(fill="x", padx=6, pady=4)
            card.pack_propagate(False)
            icon = ctk.CTkFrame(card, width=62, height=62, corner_radius=12, fg_color=color)
            icon.pack(side="left", padx=(10, 12), pady=8)
            icon.pack_propagate(False)
            try:
                art = scene.profile_art(124, 124, color if str(color).startswith("#") else "#2DE2E6",
                                        sum(map(ord, x["id"])))
                ci = ctk.CTkImage(light_image=art, dark_image=art, size=(62, 62))
                ctk.CTkLabel(icon, text="", image=ci, corner_radius=12).place(relx=0, rely=0, relwidth=1, relheight=1)
            except Exception:  # noqa: BLE001
                pass
            ctk.CTkLabel(icon, text=x.get("icon") or "\u25cf", font=("Segoe UI", 22, "bold"),
                         text_color="#FFFFFF", fg_color="transparent").place(relx=0.5, rely=0.5, anchor="center")
            btns = ctk.CTkFrame(card, fg_color="transparent")
            btns.pack(side="right", padx=12)
            AnimButton(btns, text="\u25b6  SPIELEN", width=118, height=36, corner_radius=10, fg_color=GOLD,
                       text_color="#1A1204", hover_color="#FFD27A", font=("Segoe UI", 13, "bold"),
                       command=lambda i=x["id"]: self._pf_play(i)).pack(side="left", padx=(0, 8))
            AnimButton(btns, text="Bearbeiten" if not active else "\u2714 Aktiv", width=104, height=36,
                       corner_radius=10, fg_color=PANEL_HI, hover_color=HOVER, font=("Segoe UI", 12),
                       command=lambda i=x["id"]: self._select_profile(i)).pack(side="left")
            mid = ctk.CTkFrame(card, fg_color="transparent")
            mid.pack(side="left", fill="x", expand=True)
            head = ctk.CTkFrame(mid, fg_color="transparent")
            head.pack(fill="x", pady=(14, 0))
            ctk.CTkLabel(head, text=x["name"], anchor="w", text_color=GOLD if active else CREAM,
                         font=("Segoe UI", 17, "bold")).pack(side="left")
            if active:
                ctk.CTkLabel(head, text=" \u2605 AKTIV ", font=("Segoe UI", 9, "bold"), text_color="#1A1204",
                             fg_color=GOLD, corner_radius=7).pack(side="left", padx=8)
            n_mods = sum(1 for mod in be.CATALOG if x["mods"].get(mod.slug, mod.default)) \
                + len(x.get("extra_mods", [])) + 2
            pack = (x.get("pack") or {}).get("title")
            meta = [f"\u25a3 Minecraft {be.mc_of(x)}", kit["name"] if kit else ("Modpack: " + pack if pack
                                                                         else "Eigenes Profil"),
                    f"{x['ram_gb']} GB RAM", f"{n_mods} Mods"]
            ctk.CTkLabel(mid, text="   \u2502   ".join(meta), anchor="w", text_color=MUTED,
                         font=("Segoe UI", 11)).pack(fill="x", pady=(2, 0))
            # Hover: Rahmen leuchtet sanft in der Profilfarbe auf
            glow = color if str(color).startswith("#") else AQUA
            card.bind("<Enter>", lambda e, c=card, g=glow: fade_border(c, PANEL_HI, g, 5, 16), add="+")
            card.bind("<Leave>", lambda e, c=card, b=base_border, g=glow: fade_border(c, g, b, 5, 16), add="+")
        self._fill_profile_details()

    def _fill_profile_details(self):
        pr = self.cfg.profile
        kit = kits.KITS.get(pr.get("kit", ""))
        if kit:
            self.pf_kit_menu.set(kit["name"])
            self.pf_kit_info.configure(text=kit["desc"])
        else:
            self.pf_kit_info.configure(text="Waehle ein Kit und klicke auf 'Kit anwenden': Es setzt Mods, "
                                            "Anzeigen, RAM und Tastenbelegung auf einmal.")
        hud = pr.get("hud", {})
        for hid, var in self.hud_vars.items():
            var.set(bool(hud.get(hid, False)))
        have = pr.get("hotkeys", {})
        for key, e in self.hk_entries.items():
            e.delete(0, "end")
            e.insert(0, have.get(key, kits.DEFAULT_HOTKEYS.get(key, "")))

    def _pf_export(self):
        code = be.export_profile_code(self.cfg.profile)
        try:
            self.clipboard_clear()
            self.clipboard_append(code)
            self._pf_say("Profil-Code kopiert - schick ihn einem Freund, der ihn hier einfuegt.", AQUA)
        except Exception:  # noqa: BLE001
            self._pf_say("Kopieren nicht moeglich.", CORAL)

    def _pf_import(self):
        try:
            be.import_profile_code(self.cfg, self.pf_code.get())
        except ValueError as e:
            self._pf_say(str(e), CORAL)
            return
        self.pf_code.delete(0, "end")
        self._refresh_profile_widgets()
        self._pf_say("Profil importiert und ausgewaehlt.", AQUA)

    def _pf_play(self, pid):
        """Profil waehlen und sofort starten."""
        self._select_profile(pid)
        self.show("play")
        self.on_play()

    def _pf_apply_kit(self):
        key = next((k for k, v in kits.KITS.items() if v["name"] == self.pf_kit_menu.get()), None)
        if not key:
            return
        kits.apply_kit(self.cfg, key)
        self._refresh_profile_widgets()
        self._pf_say(f"Kit '{kits.KITS[key]['name']}' angewendet: Mods, Anzeigen, RAM und Tasten sind gesetzt.", AQUA)

    def _pf_hud(self, hid):
        self.cfg.profile.setdefault("hud", {})[hid] = bool(self.hud_vars[hid].get())
        self.cfg.profile["hud_applied"] = ""
        self.cfg.save()

    def _pf_save_hotkeys(self):
        keys, bad = {}, []
        for key, e in self.hk_entries.items():
            txt = e.get().strip()
            if not txt:
                continue
            if kits.key_to_option(txt) is None:
                bad.append(txt)
            elif txt.lower() != kits.DEFAULT_HOTKEYS.get(key, "").lower():
                keys[key] = txt
        if bad:
            self._pf_say("Unbekannte Taste: " + ", ".join(bad) + " - erlaubt sind Buchstaben, Zahlen, F1-F12, "
                         "Shift, Ctrl, Alt, Space, Tab.", CORAL)
            return
        self.cfg.profile["hotkeys"] = keys
        self.cfg.save()
        self._pf_say("Tastenbelegung fuer dieses Profil gespeichert (gilt ab dem naechsten Start).", AQUA)

    def _pf_read_hotkeys(self):
        read = kits.read_hotkeys(be.profile_dir(self.cfg.profile))
        if not read:
            self._pf_say("Noch keine Belegung gefunden - starte Minecraft einmal mit diesem Profil.", CORAL)
            return
        for key, e in self.hk_entries.items():
            if key in read:
                e.delete(0, "end")
                e.insert(0, read[key])
        self._pf_say("Belegung aus dem Spiel eingetragen - mit 'Tasten speichern' fuer das Profil sichern.", AQUA)

    def _pf_default_hotkeys(self):
        for key, e in self.hk_entries.items():
            e.delete(0, "end")
            e.insert(0, kits.DEFAULT_HOTKEYS.get(key, ""))
        self._pf_say("Standardtasten eingetragen - mit 'Tasten speichern' uebernehmen.", MUTED)

    def _select_profile(self, pid):
        if self.busy:
            self.set_status("Profilwechsel ist waehrend des Starts nicht moeglich.", CORAL)
            return
        self.cfg.active_profile = pid
        self.cfg.save()
        self._refresh_profile_widgets()

    def _pick_profile_name(self, name):
        for x in self.cfg.profiles:
            if x["name"] == name:
                self._select_profile(x["id"])
                return

    def _pf_create(self, copy):
        try:
            kit = self.kit_names.get(self.pf_kit_new.get())
            name = self.pf_new.get().strip() or (self.pf_kit_new.get() if kit and not copy else "")
            be.create_profile(self.cfg, name, self.cfg.profile if copy else None)
            if kit and not copy:
                kits.apply_kit(self.cfg, kit)
        except ValueError as e:
            self._pf_say(str(e), CORAL)
            return
        self.pf_new.delete(0, "end")
        self._refresh_profile_widgets()
        self._pf_say("Profil angelegt und ausgewaehlt.", AQUA)

    def _pf_rename(self):
        try:
            be.rename_profile(self.cfg, self.cfg.active_profile, self.pf_name.get())
        except ValueError as e:
            self._pf_say(str(e), CORAL)
            return
        self._refresh_profile_widgets()
        self._pf_say("Umbenannt.", AQUA)

    def _pf_delete(self):
        try:
            be.delete_profile(self.cfg, self.cfg.active_profile)
        except ValueError as e:
            self._pf_say(str(e), CORAL)
            return
        self._refresh_profile_widgets()
        self._pf_say("Profil entfernt (der Ordner mit den Welten bleibt auf der Festplatte).", AQUA)

    def _pf_preset(self, name):
        key = self.preset_names[name]
        be.apply_preset(self.cfg, key)
        self._refresh_profile_widgets()
        if key == "normal":
            self._pf_say("Voreinstellung Normal gewaehlt (bereits geaenderte Werte bleiben).", AQUA)
        else:
            self._pf_say(f"{name}: RAM {self.cfg.ram_gb} GB, Zusatz-Mods reduziert, Grafik-Optionen werden "
                         "beim naechsten Start gesetzt.", AQUA)

    DISCOVER_TABS = (("pack", "MODPACKS"), ("mod", "MODS"), ("resource", "RESSOURCENPAKETE"), ("shader", "SHADER"),
                     ("mine", "MEINE DATEIEN"))

    def _build_mods(self):
        p = self._page("mods")
        self._title(p, "Mods")
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(0, 8))
        self.disc_btns: dict[str, AnimButton] = {}
        for key, label in self.DISCOVER_TABS:
            b = AnimButton(row, text=label, height=36, corner_radius=10, fg_color=PANEL, hover_color=PANEL_HI,
                           text_color=CREAM, border_width=2, border_color=PANEL_HI,
                           command=lambda k=key: self._mods_tab(k))
            b.pack(side="left", padx=(0, 8))
            self.disc_btns[key] = b
        self.mods_mine = ctk.CTkFrame(p, fg_color=BG)
        self.mods_mine_list = ctk.CTkScrollableFrame(self.mods_mine, fg_color=BG)
        self.mods_mine_list.pack(fill="both", expand=True)
        self.browsers = {}
        for key, _ in self.DISCOVER_TABS[:4]:
            self.browsers[key] = modbrowser_ui.ModBrowser(
                p, self.cfg, self.ui, kind=key, busy_check=lambda: self.busy,
                on_change=(self._pack_installed if key == "pack" else self._render_mine))
        self.mods_browse = self.browsers["mod"]
        self.packs_browse = self.browsers["pack"]
        self._render_mine()
        self._mods_tab("mod")

    def _pack_installed(self):
        self._refresh_profile_widgets()

    def _mods_tab(self, which):
        for key, b in self.disc_btns.items():
            on = key == which
            b.configure(border_color=AQUA if on else PANEL_HI, fg_color=PANEL_HI if on else PANEL,
                        text_color=GOLD if on else CREAM)
        for br in self.browsers.values():
            br.pack_forget()
        self.mods_mine.pack_forget()
        if which == "mine":
            self._render_mine()
            self.mods_mine.pack(fill="both", expand=True, padx=18, pady=(0, 14))
        else:
            self.browsers[which].pack(fill="both", expand=True, padx=18, pady=(0, 14))
            self.browsers[which].start()

    def _render_mine(self):
        sc = self.mods_mine_list
        for w in sc.winfo_children():
            w.destroy()
        self.mod_vars = {}
        extra = self.cfg.profile.get("extra_mods", [])
        if extra:
            ctk.CTkLabel(sc, text="VON DIR HINZUGEFUEGT", text_color=GOLD, font=("Segoe UI", 12, "bold")).pack(
                anchor="w", padx=10, pady=(8, 4))
            for m in extra:
                row = ctk.CTkFrame(sc, fg_color=PANEL, corner_radius=10, border_width=1, border_color=PANEL_HI)
                row.pack(fill="x", padx=6, pady=3)
                lab = ctk.CTkLabel(row, text="", width=40, height=40)
                lab.pack(side="left", padx=(10, 6), pady=6)
                threading.Thread(target=self._mine_icon, args=(lab, m.get("icon_url", "")), daemon=True).start()
                ctk.CTkLabel(row, text=m.get("title", m["slug"]), font=("Segoe UI", 14, "bold"),
                             text_color=CREAM).pack(side="left", padx=6)
                ctk.CTkLabel(row, text=(m.get("desc") or "")[:70], text_color=MUTED).pack(side="left", padx=6)
                AnimButton(row, text="Entfernen", width=100, fg_color=PANEL_HI, hover_color=CORAL,
                              command=lambda s=m["slug"]: self._remove_extra(s)).pack(side="right", padx=12)
        for kind, heading in (("resource", "RESSOURCENPAKETE (dieses Profil)"), ("shader", "SHADER (dieses Profil)")):
            recs = packfiles.records(self.cfg, kind)
            if not recs:
                continue
            ctk.CTkLabel(sc, text=heading, text_color=GOLD, font=("Segoe UI", 12, "bold")).pack(
                anchor="w", padx=10, pady=(12, 4))
            for rec in recs:
                row = ctk.CTkFrame(sc, fg_color=PANEL, corner_radius=10, border_width=1, border_color=PANEL_HI)
                row.pack(fill="x", padx=6, pady=3)
                lab = ctk.CTkLabel(row, text="", width=40, height=40)
                lab.pack(side="left", padx=(10, 6), pady=6)
                threading.Thread(target=self._mine_icon, args=(lab, rec.get("icon_url", "")), daemon=True).start()
                ctk.CTkLabel(row, text=rec.get("title", rec["file"]), font=("Segoe UI", 14, "bold"),
                             text_color=CREAM).pack(side="left", padx=6)
                ctk.CTkLabel(row, text=rec["file"][:50], text_color=MUTED).pack(side="left", padx=6)
                AnimButton(row, text="Entfernen", width=100, fg_color=PANEL_HI, hover_color=CORAL,
                           command=lambda r=rec: self._remove_file(r)).pack(side="right", padx=12)
                if kind == "resource":
                    AnimButton(row, text="Einschalten", width=110, fg_color=AQUA, text_color=ON_AQUA, hover_color=CREAM,
                               command=lambda r=rec: self._activate_file(r)).pack(side="right", padx=4)
        for cat in be.CATEGORIES:
            ctk.CTkLabel(sc, text=cat.upper(), text_color=AQUA, font=("Segoe UI", 12, "bold")).pack(
                anchor="w", padx=10, pady=(14, 4))
            for m in (x for x in be.CATALOG if x.category == cat):
                var = ctk.BooleanVar(value=self.cfg.mods.get(m.slug, m.default))
                self.mod_vars[m.slug] = var
                row = ctk.CTkFrame(sc, fg_color=PANEL, corner_radius=10, border_width=1, border_color=PANEL_HI)
                row.pack(fill="x", padx=6, pady=3)
                ctk.CTkSwitch(row, text=m.name, variable=var, progress_color=AQUA, text_color=CREAM,
                              font=("Segoe UI", 14, "bold"),
                              command=lambda s=m.slug, v=var: self._set_mod(s, v)).pack(
                    side="left", padx=14, pady=10)
                ctk.CTkLabel(row, text=m.desc, text_color=MUTED).pack(side="left", padx=6)

    def _mine_icon(self, label, url):
        path = modbrowser.icon_file(url) if url else None
        if not path:
            return

        def apply():
            try:
                im = Image.open(path)
                im.load()
                ci = ctk.CTkImage(light_image=im, dark_image=im, size=(40, 40))
                label._li = ci
                label.configure(image=ci)
            except Exception:  # noqa: BLE001
                pass

        self.ui(apply)

    def _remove_file(self, rec):
        packfiles.remove(self.cfg, rec)
        self._render_mine()
        for br in self.browsers.values():
            for slug in list(br.buttons):
                br._style(slug)

    def _activate_file(self, rec):
        if packfiles.activate(self.cfg, rec):
            self.set_status(f"'{rec['title']}' ist eingeschaltet - gilt beim naechsten Spielstart.", AQUA)
        else:
            self.set_status("Starte Minecraft einmal, dann kannst du das Paket hier einschalten "
                            "(oder im Spiel unter Optionen > Ressourcenpakete).", GOLD)

    def _remove_extra(self, slug):
        modbrowser.remove_extra(self.cfg, slug)
        self._render_mine()
        if self.mods_browse.buttons:
            self.mods_browse._style(slug)

    def _build_friends(self):
        p = self._page("friends")
        self._title(p, "Freunde")
        top = ctk.CTkFrame(p, fg_color=PANEL, corner_radius=14, border_width=1, border_color=PANEL_HI)
        top.pack(fill="x", padx=28, pady=(10, 8))
        self.dc_status = ctk.CTkLabel(top, text="Discord: nicht geprueft", text_color=MUTED)
        self.dc_status.pack(side="left", padx=14, pady=12)
        AnimButton(top, text="Discord-Server beitreten", width=190, fg_color=PANEL_HI,
                      hover_color=HOVER, command=self._open_invite).pack(side="right", padx=(6, 12))
        AnimButton(top, text="Verbindung testen", width=150, fg_color=PANEL_HI, hover_color=HOVER,
                      command=self._test_discord).pack(side="right", padx=6)
        addc = ctk.CTkFrame(p, fg_color=PANEL, corner_radius=14, border_width=1, border_color=PANEL_HI)
        addc.pack(fill="x", padx=28, pady=(4, 6))
        ctk.CTkLabel(addc, text="Freund hinzufuegen", font=("Segoe UI", 14, "bold"), text_color=CREAM).pack(
            anchor="w", padx=16, pady=(12, 4))
        add = ctk.CTkFrame(addc, fg_color="transparent")
        add.pack(fill="x", padx=16, pady=(0, 14))
        self.fr_mc = ctk.CTkEntry(add, width=160, placeholder_text="Minecraft-Name", fg_color=BG,
                                  border_color=PANEL_HI)
        self.fr_dc = ctk.CTkEntry(add, width=190, placeholder_text="Discord-ID (optional)", fg_color=BG,
                                  border_color=PANEL_HI)
        self.fr_note = ctk.CTkEntry(add, width=170, placeholder_text="Notiz (optional)", fg_color=BG,
                                    border_color=PANEL_HI)
        for w in (self.fr_mc, self.fr_dc, self.fr_note):
            w.pack(side="left", padx=(0, 8))
        AnimButton(add, text="Hinzufuegen", width=110, fg_color=AQUA, hover_color="#7FF0F2",
                      text_color="#04202A", command=self._add_friend).pack(side="left")
        self.fr_msg = ctk.CTkLabel(p, text="", text_color=MUTED, anchor="w")
        self.fr_msg.pack(fill="x", padx=30)
        self.fr_list = ctk.CTkScrollableFrame(p, fg_color=BG)
        self.fr_list.pack(fill="both", expand=True, padx=18, pady=(4, 14))
        self._render_friends()

    def _render_friends(self):
        for w in self.fr_list.winfo_children():
            w.destroy()
        team = be.TEAM_CONTACT
        if team.get("discord_id"):
            row = ctk.CTkFrame(self.fr_list, fg_color=PANEL, corner_radius=10, border_width=1, border_color=GOLD)
            row.pack(fill="x", padx=6, pady=(3, 8))
            ctk.CTkLabel(row, text="\u2714 " + team["name"], font=("Segoe UI", 14, "bold"), text_color=GOLD,
                         anchor="w").pack(side="left", padx=14, pady=10)
            ctk.CTkLabel(row, text="Hilfe, Fragen, Ideen", text_color=MUTED).pack(side="left", padx=6)
            AnimButton(row, text="In Discord oeffnen", width=140, fg_color="#5865F2", hover_color="#7983F5",
                          command=lambda i=team["discord_id"]: self._open_dc(i)).pack(side="right", padx=10)
        if not self.cfg.friends:
            ctk.CTkLabel(self.fr_list, text="Noch keine Freunde. Trage oben Minecraft-Name und Discord-ID ein.\n"
                                            "Die Discord-ID: in Discord Entwicklermodus aktivieren, dann "
                                            "Rechtsklick auf die Person > Benutzer-ID kopieren.",
                         text_color=MUTED, justify="left").pack(anchor="w", padx=10, pady=14)
            return
        for f in self.cfg.friends:
            row = ctk.CTkFrame(self.fr_list, fg_color=PANEL, corner_radius=12, border_width=1,
                               border_color=PANEL_HI)
            row.pack(fill="x", padx=6, pady=4)
            head = ctk.CTkLabel(row, text="\u263a", width=44, height=44, corner_radius=8, fg_color=PANEL_HI,
                                text_color=CREAM, font=("Segoe UI", 20))
            head.pack(side="left", padx=(12, 10), pady=10)
            threading.Thread(target=self._friend_head, args=(head, f["mc"]), daemon=True).start()
            col = ctk.CTkFrame(row, fg_color="transparent")
            col.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(col, text=f["mc"], font=("Segoe UI", 15, "bold"), text_color=CREAM, anchor="w").pack(
                fill="x")
            ctk.CTkLabel(col, text=f.get("note") or ("Discord verknuepft" if f.get("discord_id")
                                                    else "Keine Discord-ID - Chat/Anruf nicht moeglich"),
                         text_color=MUTED, anchor="w", font=("Segoe UI", 11)).pack(fill="x")
            AnimButton(row, text="\u2715", width=34, fg_color=PANEL_HI, hover_color=CORAL,
                          command=lambda n=f["mc"]: self._del_friend(n)).pack(side="right", padx=(4, 12))
            AnimButton(row, text="Name", width=60, fg_color=PANEL_HI, hover_color=HOVER,
                          command=lambda n=f["mc"]: self._copy(n)).pack(side="right", padx=4)
            if f.get("discord_id"):
                AnimButton(row, text="Anrufen", width=90, fg_color="#3BA55D", hover_color="#57C77A",
                              command=lambda i=f["discord_id"]: self._call_friend(i)).pack(side="right", padx=4)
                AnimButton(row, text="Chat", width=80, fg_color="#5865F2", hover_color="#7983F5",
                              command=lambda i=f["discord_id"]: self._open_dc(i)).pack(side="right", padx=4)

    def _friend_head(self, label, name):
        path = be.head_file(name)
        if not path:
            return

        def apply():
            try:
                im = Image.open(path)
                im.load()
                ci = ctk.CTkImage(light_image=im, dark_image=im, size=(44, 44))
                label._ci = ci
                label.configure(image=ci, text="")
            except Exception:  # noqa: BLE001
                pass

        self.ui(apply)

    def _call_friend(self, discord_id):
        """Discord hat keinen Direkt-Anruf per Link: wir oeffnen das Profil, dort ist der Anruf-Knopf."""
        self._open_dc(discord_id)
        self.fr_msg.configure(text="Discord geoeffnet: oben rechts auf das Telefon-Symbol klicken, um anzurufen.",
                              text_color=AQUA)

    def _add_friend(self):
        try:
            be.add_friend(self.cfg, self.fr_mc.get(), self.fr_dc.get(), self.fr_note.get())
        except ValueError as e:
            self.fr_msg.configure(text=str(e), text_color=CORAL)
            return
        for w in (self.fr_mc, self.fr_dc, self.fr_note):
            w.delete(0, "end")
        self.fr_msg.configure(text="Hinzugefuegt.", text_color=AQUA)
        self._render_friends()

    def _del_friend(self, name):
        be.remove_friend(self.cfg, name)
        self._render_friends()

    def _copy(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.fr_msg.configure(text=f"{text} kopiert.", text_color=AQUA)

    def _open_dc(self, discord_id):
        try:
            webbrowser.open(be.discord_profile_url(discord_id))
        except ValueError as e:
            self.fr_msg.configure(text=str(e), text_color=CORAL)

    def _open_invite(self):
        url = self.cfg.eff_discord_invite
        if be.valid_invite(url):
            webbrowser.open(url)
        else:
            self.set_status("Fuer diesen Launcher ist noch kein Discord-Einladungslink hinterlegt.", CORAL)

    def _test_discord(self):
        app_id = self.cfg.eff_discord_app_id
        if not app_id.isdigit():
            self.dc_status.configure(text="Discord: noch nicht eingerichtet", text_color=CORAL)
            return
        self.dc_status.configure(text="Discord: pruefe ...", text_color=MUTED)

        def work():
            rpc = DiscordPresence(app_id)
            ok = rpc.connect()
            user = rpc.user
            rpc.close()
            txt = (f"Discord: verbunden als {user}" if ok else
                   "Discord: nicht gefunden - Discord-Desktop-Programm gestartet?")
            self.ui(lambda: self.dc_status.configure(text=txt, text_color=AQUA if ok else CORAL))
        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------- Kosmetik (Skins)
    def _build_cosmetics(self):
        p = self._page("cosmetics")
        self._title(p, "Kosmetik")
        body = ctk.CTkFrame(p, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=10)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # ---- links: Vorschau-Figur
        left = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=16, border_width=1, border_color=PANEL_HI)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 16))
        self.sk_canvas = tk.Canvas(left, width=280, height=340, bg=PANEL, highlightthickness=0, bd=0)
        self.sk_canvas.pack(padx=14, pady=(14, 2))
        self.sk_canvas.bind("<ButtonPress-1>", self._sk_press)
        self.sk_canvas.bind("<B1-Motion>", self._sk_drag)
        self.sk_canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "sk_dragging", False))
        self.av_label = ctk.CTkLabel(left, text="Emote: Winken", font=("Segoe UI", 13, "bold"), text_color=AQUA)
        self.av_label.pack()
        ctk.CTkLabel(left, text="Mit der Maus ziehen zum Drehen", text_color=MUTED, font=("Segoe UI", 11)).pack()
        nrow = ctk.CTkFrame(left, fg_color="transparent")
        nrow.pack(fill="x", padx=16, pady=(12, 4))
        self.sk_name = ctk.CTkEntry(nrow, placeholder_text="Dein Minecraft-Name", fg_color=BG,
                                    border_color=PANEL_HI)
        self.sk_name.pack(side="left", fill="x", expand=True, padx=(0, 8))
        if self.cfg.account.get("name"):
            self.sk_name.insert(0, self.cfg.account["name"])
        AnimButton(nrow, text="Skin laden", width=96, fg_color=AQUA, text_color=ON_AQUA, hover_color=HOVER,
                      command=self._sk_load_name).pack(side="left")
        self.cos_msg = ctk.CTkLabel(left, text="", text_color=MUTED, wraplength=300, justify="left", anchor="w")
        self.cos_msg.pack(fill="x", padx=18)
        self.sk_slim = ctk.BooleanVar(value=False)
        self.sk_layer = ctk.BooleanVar(value=True)
        self.sk_spin = ctk.BooleanVar(value=True)
        sw = ctk.CTkFrame(left, fg_color="transparent")
        sw.pack(fill="x", padx=16, pady=(4, 12))
        for text, var in (("Schmale Arme", self.sk_slim), ("2. Schicht", self.sk_layer), ("Schwenken", self.sk_spin)):
            ctk.CTkSwitch(sw, text=text, variable=var, progress_color=AQUA, text_color=CREAM,
                          font=("Segoe UI", 11), width=40, command=self._sk_changed).pack(side="left", padx=(0, 8))

        # ---- rechts: Reiter
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)
        self.cos_tab = ctk.CTkSegmentedButton(right, values=["Emotes", "Kosmetik"], selected_color=PANEL_HI,
                                              selected_hover_color=HOVER, unselected_color=BG,
                                              unselected_hover_color=PANEL_HI, text_color=CREAM,
                                              command=self._cos_tab)
        self.cos_tab.grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.cos_pages = {}
        for key in ("Emotes", "Kosmetik"):
            f = ctk.CTkFrame(right, fg_color="transparent")
            f.grid(row=1, column=0, sticky="nsew")
            self.cos_pages[key] = f

        self.buddy_panel = ctk.CTkFrame(self.cos_pages["Kosmetik"], fg_color=PANEL, corner_radius=14,
                                        border_width=1, border_color=PANEL_HI)
        self.buddy_panel.pack(fill="x", pady=(0, 8))
        buddy_head = ctk.CTkFrame(self.buddy_panel, fg_color="transparent")
        buddy_head.pack(fill="x", padx=12, pady=(8, 0))
        ctk.CTkLabel(buddy_head, text="SCHATZ-BUDDY", font=("Segoe UI", 11, "bold"),
                     text_color=AQUA).pack(side="left")
        self.buddy_controls = ctk.CTkFrame(self.buddy_panel, fg_color="transparent")
        self.buddy_controls.pack(fill="x", padx=12, pady=(4, 9))
        self.buddy_visible_var = ctk.BooleanVar(value=bool(self.cfg.buddy_visible))
        self.buddy_skin_options = {}
        self._buddy_cosmetic_refresh()

        # Emotes
        ctk.CTkLabel(self.cos_pages["Emotes"], text="Klick auf ein Emote - die Figur spielt es ab. Im Spiel startest "
                     "du Emotes mit V.", text_color=MUTED, anchor="w").pack(fill="x", pady=(0, 6))
        self.emote_box = ctk.CTkScrollableFrame(self.cos_pages["Emotes"], fg_color="transparent")
        self.emote_box.pack(fill="both", expand=True)
        self._cos_grid_width = 0
        self._cos_resize_job = None
        self.emote_box.bind("<Configure>", self._cos_grid_resize, add="+")
        # Kosmetik
        top = ctk.CTkFrame(self.cos_pages["Kosmetik"], fg_color="transparent")
        top.pack(fill="x", pady=(0, 6))
        self.cos_slots = {"Alle": None, **{avatar.SLOT_LABEL[s]: s for s in avatar.SLOT_ORDER}, "Effekte": "effect"}
        self.cos_filter = ctk.CTkOptionMenu(top, values=list(self.cos_slots), width=170, fg_color=PANEL_HI,
                                            button_color=HOVER, command=lambda v: self._render_cos())
        self.cos_filter.pack(side="left")
        AnimButton(top, text="Alles ablegen", width=120, fg_color=PANEL_HI, hover_color=CORAL,
                      command=self._cos_clear).pack(side="right")
        self.cos_info = ctk.CTkLabel(top, text="", text_color=MUTED)
        self.cos_info.pack(side="left", padx=14)
        self.cos_box = ctk.CTkScrollableFrame(self.cos_pages["Kosmetik"], fg_color="transparent")
        self.cos_box.pack(fill="both", expand=True)
        self.cos_box.bind("<Configure>", self._cos_grid_resize, add="+")
        self.sk_yaw, self.sk_pitch, self.sk_dragging, self.sk_last = 20.0, 6.0, False, (0, 0)
        self.sk_photo = None
        self.sk_sel = None
        self.av_emote = "wave"
        self.av_t0 = time.time()
        self._fig = {}
        self.av_equipped = [i for i in self.cfg.profile.get("cosmetics", []) if i in cosmetics3d.MODELS
                            or any(c["id"] == i for c in cosmetics3d.CATALOG)]
        buf = io.BytesIO()
        skin3d.default_skin().save(buf, "PNG")
        self._sk_set(buf.getvalue(), False, None, "Gib deinen Minecraft-Namen ein und klick auf 'Skin laden'.")
        self._render_emotes()
        self._render_cos()
        self.cos_tab.set("Emotes")
        self._cos_tab("Emotes")
        self._av_autoload_done = False

    # ------------------------------------------------------------------ Shop
    def _build_shop(self):
        p = self._page("shop")
        self._title(p, "Shop")
        body = ctk.CTkFrame(p, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=10)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)
        left = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=16, border_width=1, border_color=PANEL_HI)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 16))
        self.sh_canvas = tk.Canvas(left, width=300, height=400, bg=PANEL, highlightthickness=0, bd=0)
        self.sh_canvas.pack(padx=14, pady=(14, 2))
        self.sh_canvas.bind("<ButtonPress-1>", self._sk_press)
        self.sh_canvas.bind("<B1-Motion>", self._sk_drag)
        self.sh_canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "sk_dragging", False))
        self.sh_label = ctk.CTkLabel(left, text="Vorschau: Waehle ein Bundle", font=("Segoe UI", 13, "bold"),
                                     text_color=AQUA, wraplength=290)
        self.sh_label.pack(padx=10)
        ctk.CTkLabel(left, text="Alles im Shop ist kostenlos.\n[Plus]-Teile brauchen Legenden Insel Plus.",
                     text_color=MUTED, font=("Segoe UI", 11)).pack(pady=(2, 12))
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)
        self.sh_tab = ctk.CTkSegmentedButton(right, values=["Bundles", "Creator-Bundles", "Alle Items"],
                                             selected_color=PANEL_HI, selected_hover_color=HOVER, unselected_color=BG,
                                             unselected_hover_color=PANEL_HI, text_color=CREAM, command=lambda v: self._render_shop())
        self.sh_tab.grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.sh_box = ctk.CTkScrollableFrame(right, fg_color="transparent")
        self.sh_box.grid(row=1, column=0, sticky="nsew")
        self.sh_preview = []
        self.sh_photo = None
        self.sh_tab.set("Bundles")
        self._render_shop()

    def _render_shop(self):
        for w in self.sh_box.winfo_children():
            w.destroy()
        tab = self.sh_tab.get()
        if tab == "Alle Items":
            self._render_shop_items()
            return
        self.sh_box.grid_columnconfigure(0, weight=1, uniform="sh")
        self.sh_box.grid_columnconfigure(1, weight=1, uniform="sh")
        lst = shop.BUNDLES if tab == "Bundles" else shop.CREATOR_BUNDLES
        for i, b in enumerate(lst):
            hexcol = "#%02x%02x%02x" % b["color"]
            worn = all(x in self.av_equipped for x in b["items"])
            card = ctk.CTkFrame(self.sh_box, fg_color=PANEL, corner_radius=16, border_width=2,
                                border_color=hexcol if worn else PANEL_HI)
            card.grid(row=i // 2, column=i % 2, padx=6, pady=6, sticky="nsew")
            banner = ctk.CTkFrame(card, height=54, corner_radius=12, fg_color=hexcol)
            banner.pack(fill="x", padx=10, pady=(10, 6))
            ctk.CTkLabel(banner, text=b["name"], font=("Segoe UI", 17, "bold"), text_color="#FFFFFF").pack(
                expand=True)
            if b.get("creator"):
                ctk.CTkLabel(card, text="von " + b["creator"], text_color=GOLD, font=("Segoe UI", 11, "bold"),
                             anchor="w").pack(anchor="w", padx=14)
            ctk.CTkLabel(card, text=b["desc"], text_color=MUTED, font=("Segoe UI", 11), wraplength=210,
                         justify="left", anchor="w").pack(anchor="w", padx=14, pady=(2, 4))
            names = ", ".join(shop.name_of(x) for x in b["items"])
            ctk.CTkLabel(card, text=names, text_color=CREAM, font=("Segoe UI", 10), wraplength=210,
                         justify="left", anchor="w").pack(anchor="w", padx=14, pady=(0, 6))
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=(0, 12))
            AnimButton(row, text="Ansehen", height=28, width=80, corner_radius=8, fg_color=PANEL_HI,
                       hover_color=HOVER, command=lambda x=b: self._shop_view(x)).pack(side="left")
            AnimButton(row, text="Ablegen" if worn else "Alles anlegen", height=28, corner_radius=8,
                       fg_color=CORAL if worn else AQUA, text_color=ON_AQUA, hover_color=HOVER,
                       command=lambda x=b: self._shop_wear(x)).pack(side="left", fill="x", expand=True, padx=(8, 0))

    def _render_shop_items(self):
        cols = 3
        for c in range(cols):
            self.sh_box.grid_columnconfigure(c, weight=1, uniform="si")
        for i, it in enumerate(i for i in cosmetics3d.CATALOG if i["type"] != "emote"):
            on = it["id"] in self.av_equipped
            hexcol = "#%02x%02x%02x" % tuple(it["color"])
            card = ctk.CTkFrame(self.sh_box, fg_color=PANEL, corner_radius=14, border_width=2,
                                border_color=hexcol if on else PANEL_HI)
            card.grid(row=i // cols, column=i % cols, padx=6, pady=6, sticky="nsew")
            ctk.CTkFrame(card, height=30, corner_radius=8, fg_color=hexcol).pack(fill="x", padx=10, pady=(10, 6))
            ctk.CTkLabel(card, text=it["name"], font=("Segoe UI", 12, "bold"), text_color=CREAM, wraplength=140,
                         justify="left", anchor="w").pack(anchor="w", padx=12)
            AnimButton(card, text="Ablegen" if on else "Anziehen", height=26, corner_radius=8,
                       fg_color=CORAL if on else AQUA, text_color=ON_AQUA, hover_color=HOVER,
                       command=lambda x=it["id"]: self._shop_item(x)).pack(fill="x", padx=12, pady=(6, 10))

    def _shop_view(self, b):
        self.sh_preview = list(b["items"])
        self.sh_label.configure(text="Vorschau: " + b["name"])
        self._sk_draw()

    def _shop_wear(self, b):
        if all(x in self.av_equipped for x in b["items"]):
            self.av_equipped = [x for x in self.av_equipped if x not in b["items"]]
        else:
            for x in b["items"]:
                if x not in self.av_equipped:
                    self.av_equipped = avatar.toggle(self.av_equipped, x)
        self._cos_save()
        self.sh_preview = list(b["items"])
        self.sh_label.configure(text="Angezogen: " + b["name"])
        self._render_shop()
        self._render_cos()

    def _shop_item(self, item_id):
        self.av_equipped = avatar.toggle(self.av_equipped, item_id)
        self._cos_save()
        self.sh_preview = list(self.av_equipped)
        self._render_shop()
        self._render_cos()

    def _cos_tab(self, which):
        for k, f in self.cos_pages.items():
            if k == which:
                f.tkraise()
        self.cos_pages[which].lift()

    def _cos_grid_resize(self, e):
        width = getattr(e, "width", 0)
        if width < 220 or abs(width - self._cos_grid_width) < 70:
            return
        if self._cos_resize_job is not None:
            try:
                self.after_cancel(self._cos_resize_job)
            except Exception:  # noqa: BLE001
                pass
        def refresh():
            self._cos_resize_job = None
            active = self.cos_tab.get() if hasattr(self, "cos_tab") else "Emotes"
            if active == "Emotes":
                self._render_emotes()
            else:
                self._render_cos()
        self._cos_resize_job = self.after(140, refresh)

    def _render_emotes(self):
        self._cos_resize_job = None
        for w in self.emote_box.winfo_children():
            w.destroy()
        width = self.emote_box.winfo_width()
        if width < 220:
            width = 560
        cols = max(2, min(3, width // 180))
        self._cos_grid_width = width
        for c in range(3):
            self.emote_box.grid_columnconfigure(c, weight=1 if c < cols else 0, uniform="em")
        for i, it in enumerate(avatar.EMOTES):
            on = self.av_emote == it["id"]
            hexcol = "#%02x%02x%02x" % tuple(it["color"])
            card = ctk.CTkFrame(self.emote_box, fg_color=PANEL_HI if on else PANEL, corner_radius=14,
                                border_width=2, border_color=hexcol if on else PANEL_HI)
            card.grid(row=i // cols, column=i % cols, padx=6, pady=6, sticky="nsew")
            ctk.CTkFrame(card, height=6, corner_radius=3, fg_color=hexcol).pack(fill="x", padx=14, pady=(14, 8))
            ctk.CTkLabel(card, text=it["name"], font=("Segoe UI", 15, "bold"), text_color=CREAM).pack(
                anchor="w", padx=14)
            ctk.CTkLabel(card, text=it["desc"], font=("Segoe UI", 11), text_color=MUTED, wraplength=150,
                         justify="left", anchor="w").pack(anchor="w", padx=14, pady=(2, 8))
            AnimButton(card, text="Stopp" if on else "Abspielen", height=28, corner_radius=8,
                          fg_color=CORAL if on else AQUA, text_color=ON_AQUA, hover_color=HOVER,
                          command=lambda e=it["id"]: self._av_play(e)).pack(fill="x", padx=14, pady=(0, 14))

    def _av_play(self, emote):
        self.av_emote = None if self.av_emote == emote else emote
        self.av_t0 = time.time()
        self._av_caption()
        self._render_emotes()

    def _av_caption(self):
        name = next((e["name"] for e in avatar.EMOTES if e["id"] == self.av_emote), None)
        self.av_label.configure(text=f"Emote: {name}" if name else "Die Figur steht ruhig da")

    def _cos_items(self):
        sel = self.cos_slots.get(self.cos_filter.get())
        out = []
        for it in cosmetics3d.CATALOG:
            if it["type"] == "emote":
                continue
            if sel == "effect" and it["type"] != "effect":
                continue
            if sel and sel != "effect" and it["slot"] != sel:
                continue
            out.append(it)
        return out

    def _render_cos(self):
        self._cos_resize_job = None
        for w in self.cos_box.winfo_children():
            w.destroy()
        width = self.cos_box.winfo_width()
        if width < 220:
            width = 560
        cols = max(2, min(3, width // 180))
        self._cos_grid_width = width
        for c in range(3):
            self.cos_box.grid_columnconfigure(c, weight=1 if c < cols else 0, uniform="co")
        for i, it in enumerate(self._cos_items()):
            on = it["id"] in self.av_equipped
            hexcol = "#%02x%02x%02x" % tuple(it["color"])
            card = ctk.CTkFrame(self.cos_box, fg_color=PANEL_HI if on else PANEL, corner_radius=14, border_width=2,
                                border_color=hexcol if on else PANEL_HI)
            card.grid(row=i // cols, column=i % cols, padx=6, pady=6, sticky="nsew")
            sw = ctk.CTkFrame(card, height=44, corner_radius=10, fg_color=hexcol)
            sw.pack(fill="x", padx=10, pady=(10, 6))
            ctk.CTkLabel(sw, text=("\u2714 " if on else "") + ("\u2728" if it["animated"] else ""), text_color="#FFFFFF",
                         font=("Segoe UI", 16, "bold")).pack(expand=True)
            ctk.CTkLabel(card, text=it["name"], font=("Segoe UI", 13, "bold"), text_color=CREAM, anchor="w",
                         wraplength=150, justify="left").pack(anchor="w", padx=12)
            kind = "Effekt (nur im Spiel)" if it["type"] == "effect" else avatar.SLOT_LABEL.get(it["slot"], "")
            ctk.CTkLabel(card, text=kind, font=("Segoe UI", 10), text_color=MUTED, anchor="w").pack(
                anchor="w", padx=12)
            AnimButton(card, text="Ablegen" if on else "Anziehen", height=26, corner_radius=8,
                          fg_color=CORAL if on else AQUA, text_color=ON_AQUA, hover_color=HOVER,
                          command=lambda x=it["id"]: self._cos_toggle(x)).pack(fill="x", padx=12, pady=(6, 12))
        n = len(self.av_equipped)
        self.cos_info.configure(text=f"{n} getragen - wird beim naechsten Start im Spiel angezogen.")

    def _cos_toggle(self, item_id):
        self.av_equipped = avatar.toggle(self.av_equipped, item_id)
        self._cos_save()
        self._render_cos()
        if hasattr(self, "cp_grid"):
            self._render_capes()

    def _cos_clear(self):
        self.av_equipped = []
        self._cos_save()
        self._render_cos()

    def _cos_save(self):
        self.cfg.profile["cosmetics"] = list(self.av_equipped)
        self.cfg.save()
        self.hero.set_look(self.av_equipped)

    def _unlock_treasure_buddy(self):
        if self.cfg.buddy_unlocked:
            return
        self.cfg.buddy_unlocked = True
        self.cfg.buddy_visible = True
        self.cfg.save()
        self._apply_buddy()
        self._buddy_cosmetic_refresh()
        if not self.busy:
            self.set_status("Achievement freigeschaltet: Schatzjäger!", AQUA)

    def _apply_buddy(self):
        entry = next((s for s in self.cfg.skins if s.get("file") == self.cfg.buddy_skin), None)
        img, slim = None, False
        if entry:
            try:
                img = Image.open(io.BytesIO(skins.read_skin(entry))).convert("RGBA")
                slim = bool(entry.get("slim", False))
            except (OSError, ValueError):
                img = None
        self.hero.set_buddy(self.cfg.buddy_unlocked, self.cfg.buddy_visible, img, slim)
        if hasattr(self, "treasure_hint"):
            if self.cfg.buddy_unlocked:
                self.treasure_hint.configure(text="ACHIEVEMENT FREIGESCHALTET  ·  SCHATZJÄGER",
                                             text_color=GOLD)
            else:
                self.treasure_hint.configure(text="Finde die goldene Truhe im Hintergrund.", text_color=MUTED)

    def _buddy_cosmetic_refresh(self):
        if not hasattr(self, "buddy_controls"):
            return
        for child in self.buddy_controls.winfo_children():
            child.destroy()
        if not self.cfg.buddy_unlocked:
            ctk.CTkLabel(self.buddy_controls,
                         text="Gesperrt — finde die goldene Truhe im Hauptmenue.",
                         font=("Segoe UI", 10), text_color=MUTED, anchor="w").pack(fill="x")
            return

        ctk.CTkLabel(self.buddy_controls,
                     text="Freigeschaltet! Waehle einen Skin fuer deinen Begleiter.",
                     font=("Segoe UI", 10), text_color=CREAM, anchor="w").pack(fill="x", pady=(0, 5))
        row = ctk.CTkFrame(self.buddy_controls, fg_color="transparent")
        row.pack(fill="x")
        options = {"Mein Minecraft-Skin": ""}
        for entry in self.cfg.skins:
            filename = entry.get("file", "")
            if not filename:
                continue
            label = f"{entry.get('name', 'Skin')} · {filename}"
            options[label] = filename
        self.buddy_skin_options = options
        self.buddy_skin_menu = ctk.CTkOptionMenu(
            row, values=list(options), width=220, fg_color=PANEL_HI, button_color=HOVER,
            command=self._buddy_skin_selected)
        selected = next((label for label, file in options.items() if file == self.cfg.buddy_skin),
                        "Mein Minecraft-Skin")
        self.buddy_skin_menu.set(selected)
        self.buddy_skin_menu.pack(side="left", padx=(0, 8))
        self.buddy_visible_var.set(bool(self.cfg.buddy_visible))
        ctk.CTkSwitch(row, text="Im Hauptmenue zeigen", variable=self.buddy_visible_var,
                      progress_color=AQUA, text_color=CREAM, font=("Segoe UI", 10),
                      command=self._buddy_visibility_changed).pack(side="left", padx=(0, 8))
        AnimButton(self.buddy_controls, text="Eigenen Buddy-Skin waehlen", width=180, height=28,
                   corner_radius=8, fg_color=PANEL_HI, hover_color=HOVER, text_color=CREAM,
                   command=self._buddy_choose_skin).pack(anchor="e", pady=(6, 0))

    def _buddy_skin_selected(self, label):
        self.cfg.buddy_skin = self.buddy_skin_options.get(label, "")
        self.cfg.save()
        self._apply_buddy()

    def _buddy_visibility_changed(self):
        self.cfg.buddy_visible = bool(self.buddy_visible_var.get())
        self.cfg.save()
        self._apply_buddy()

    def _buddy_choose_skin(self):
        path = filedialog.askopenfilename(
            title="Skin fuer den Schatz-Buddy waehlen", parent=self,
            filetypes=[("Minecraft-Skin (PNG)", "*.png")])
        if not path:
            return
        try:
            data = Path(path).read_bytes()
            skins.validate_png(data)
            slim = bool(self.sk_slim.get()) if hasattr(self, "sk_slim") else False
            entry = skins.add_skin(self.cfg, "Schatz-Buddy", data, slim)
            self.cfg.buddy_skin = entry["file"]
            self.cfg.save()
            self._apply_buddy()
            self._buddy_cosmetic_refresh()
            self._sk_msg("Buddy-Skin aktualisiert.", AQUA)
        except (OSError, ValueError) as e:
            self._sk_msg(str(e), CORAL)

    def _sk_msg(self, text, color=MUTED):
        for w in (getattr(self, "sk_msg", None), getattr(self, "cos_msg", None), getattr(self, "cp_msg", None)):
            if w is not None:
                w.configure(text=text, text_color=color)

    def _sk_set(self, data, slim, entry, msg=""):
        self.sk_data, self.sk_sel = data, entry
        self.sk_img = Image.open(io.BytesIO(data)).convert("RGBA")
        self.sk_slim.set(bool(slim))
        self._sk_draw()
        if hasattr(self, "sk_grid"):
            self._sk_page_refresh()
        if msg:
            self._sk_msg(msg)

    def _sk_changed(self):
        if self.sk_sel is not None and self.sk_sel.get("slim") != bool(self.sk_slim.get()):
            self.sk_sel["slim"] = bool(self.sk_slim.get())
            self.cfg.save()
        self._sk_draw()

    def _draw_figure(self, canvas, size, yaw_base, emote, equipped, sway=True, elytra=None):
        bg = tuple(int(PANEL.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
        t = time.time() - self.av_t0
        yaw = yaw_base + (16 * math.sin(t * 0.8) if sway and self.sk_spin.get() and not self.sk_dragging else 0.0)
        shown = [i for i in equipped if i in cosmetics3d.MODELS]
        skin, pitch, slim, layer = self.sk_img, self.sk_pitch, bool(self.sk_slim.get()), bool(self.sk_layer.get())

        def job():
            return avatar.render_avatar(skin, yaw, pitch, slim=slim, size=size, bg=bg, overlay=layer,
                                        emote=emote, t=t, equipped=shown,
                                        elytra=elytra if elytra in cosmetics3d.MODELS else None).convert("RGB")

        st = self._fig.setdefault(str(canvas), {"photo": None, "item": None, "rend": Renderer(30.0)})
        if st["photo"] is None:
            img = job()          # erstes Bild sofort (ValueError bei kaputtem Skin wird oben gemeldet)
        else:
            st["rend"].submit(job)
            img = st["rend"].take()
        if img is not None:
            if st["photo"] is not None and hasattr(st["photo"], "paste") and st.get("size") == img.size:
                st["photo"].paste(img)
            else:
                st["photo"] = ImageTk.PhotoImage(img)
                st["size"] = img.size
                if st["item"] is None:
                    st["item"] = canvas.create_image(size[0] // 2, size[1] // 2, image=st["photo"])
                else:
                    canvas.itemconfigure(st["item"], image=st["photo"])
        return st["photo"]

    def _sk_draw(self):
        try:
            if self.page == "skins":
                self.sk2_photo = self._draw_figure(self.sk2_canvas, (300, 400), self.sk_yaw, None, [])
            elif self.page == "capeedit":
                eq = [] if self.ce_elytra else ["__edit__"]
                self.ce_photo = self._draw_figure(self.ce_canvas, (300, 400), self.ce_yaw, self.ce_pose_id(), eq,
                                                  True, "__edit__" if self.ce_elytra else None)
            elif self.page == "shop":
                self.sh_photo = self._draw_figure(self.sh_canvas, (300, 400), self.sk_yaw, self.av_emote,
                                                  self.sh_preview)
            elif self.page == "capes":
                caps = [i for i in self.av_equipped if self._slot_of(i) == "cape"]
                self.cp_photo = self._draw_figure(self.cp_canvas, (300, 400), self.sk_yaw + 180 + 0, None, caps, False)
            else:
                self.sk_photo = self._draw_figure(self.sk_canvas, (320, 430), self.sk_yaw, self.av_emote,
                                                  self.av_equipped)
        except ValueError as e:
            self._sk_msg(str(e), CORAL)

    @staticmethod
    def _slot_of(item_id):
        return next((c["slot"] for c in cosmetics3d.CATALOG if c["id"] == item_id), "")

    def _sk_press(self, e):
        self.sk_dragging, self.sk_last = True, (e.x, e.y)

    def _sk_drag(self, e):
        self.sk_yaw = (self.sk_yaw + (e.x - self.sk_last[0]) * 0.8) % 360
        self.sk_pitch = max(-60.0, min(60.0, self.sk_pitch - (e.y - self.sk_last[1]) * 0.5))
        self.sk_last = (e.x, e.y)
        self._sk_draw()

    def _spin(self):
        try:
            if self.page in ("cosmetics", "skins", "capes", "shop", "capeedit") and self.cfg.animations:
                if not getattr(self, "_av_autoload_done", True):
                    self._av_autoload_done = True
                    self._av_autoload()
                self._sk_draw()
        finally:
            self.after(33, self._spin)

    def _av_autoload(self):
        """Beim ersten Oeffnen den Skin des angemeldeten Spielers holen (ohne Klick)."""
        name = self.cfg.account.get("name", "")
        uuid = self.cfg.account.get("uuid")
        if not name or self.cfg.account.get("offline"):
            return
        if uuid:
            self._sk_fetch(name, lambda: skins.fetch_by_uuid(uuid))

    def _build_skins(self):
        p = self._page("skins")
        p.grid_rowconfigure(1, weight=1)
        p.grid_columnconfigure(0, weight=1)
        top = ctk.CTkFrame(p, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=28, pady=(22, 6))
        self._title(top, "Skins", inline=True)
        AnimButton(top, text="PNG hinzufuegen", width=140, fg_color=AQUA, text_color=ON_AQUA, hover_color=HOVER,
                      command=self._sk_add_file).pack(side="right")
        AnimButton(top, text="Meinen Skin laden", width=150, fg_color=PANEL_HI, hover_color=HOVER,
                      command=self._sk_load_mine).pack(side="right", padx=8)
        self.sk_search = ctk.CTkEntry(top, width=200, placeholder_text="Skins durchsuchen ...", fg_color=PANEL,
                                      border_color=PANEL_HI)
        self.sk_search.pack(side="right", padx=8)
        self.sk_search.bind("<KeyRelease>", lambda e: self._sk_render_list())
        self.sk_grid = ctk.CTkScrollableFrame(p, fg_color="transparent")
        self._sk_grid_width = 0
        self._sk_resize_job = None
        self.sk_grid.bind("<Configure>", self._sk_grid_resize, add="+")
        self.sk_grid.grid(row=1, column=0, sticky="nsew", padx=(22, 8), pady=(0, 14))
        side = ctk.CTkFrame(p, fg_color=PANEL, corner_radius=16, border_width=1, border_color=PANEL_HI, width=330)
        side.grid(row=1, column=1, sticky="ns", padx=(8, 28), pady=(0, 14))
        side.pack_propagate(False)
        self.sk2_canvas = tk.Canvas(side, width=270, height=320, bg=PANEL, highlightthickness=0, bd=0)
        self.sk2_canvas.pack(padx=14, pady=(14, 4))
        self.sk2_canvas.bind("<ButtonPress-1>", self._sk_press)
        self.sk2_canvas.bind("<B1-Motion>", self._sk_drag)
        self.sk2_canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "sk_dragging", False))
        self.sk2_name = ctk.CTkLabel(side, text="", font=("Segoe UI", 15, "bold"), text_color=CREAM)
        self.sk2_name.pack()
        self.sk_apply = AnimButton(side, text="ANWENDEN", height=42, corner_radius=12, fg_color=AQUA,
                                      text_color=ON_AQUA, hover_color=HOVER, font=("Segoe UI", 14, "bold"),
                                      command=self._sk_apply)
        self.sk_apply.pack(fill="x", padx=16, pady=(10, 4))
        row = ctk.CTkFrame(side, fg_color="transparent")
        row.pack(fill="x", padx=16)
        AnimButton(row, text="Anprobieren", width=130, fg_color=PANEL_HI, hover_color=HOVER,
                      command=lambda: self.show("cosmetics")).pack(side="left", padx=(0, 6))
        AnimButton(row, text="Loeschen", width=100, fg_color=PANEL_HI, hover_color=CORAL,
                      command=self._sk_delete_selected).pack(side="left")
        self.sk_msg = ctk.CTkLabel(side, text="", text_color=MUTED, wraplength=290, justify="left", anchor="w")
        self.sk_msg.pack(fill="x", padx=16, pady=(8, 0))
        self.sk_thumbs: dict = {}
        self.sk_refs: list = []
        self._sk_render_list()

    def _sk_thumb(self, key, data, slim):
        if key not in self.sk_thumbs:
            img = Image.open(io.BytesIO(data)).convert("RGBA")
            self.sk_thumbs[key] = avatar.render_avatar(img, 25, 6, slim=slim, size=(150, 200), bg=(0, 0, 0, 0))
        return self.sk_thumbs[key]

    def _sk_grid_resize(self, e):
        width = getattr(e, "width", 0)
        if width < 180 or abs(width - self._sk_grid_width) < 40:
            return
        if self._sk_resize_job is not None:
            try:
                self.after_cancel(self._sk_resize_job)
            except Exception:  # noqa: BLE001
                pass
        self._sk_resize_job = self.after(120, self._sk_render_list)

    def _sk_delete_selected(self):
        if self.sk_sel is not None:
            self._sk_remove(self.sk_sel["file"])
            self._sk_msg("Skin geloescht.")

    def _sk_page_refresh(self):
        self.sk2_name.configure(text=(self.sk_sel["name"] if self.sk_sel else "Insel-Held (Standard)"))
        self._sk_render_list()

    def _sk_render_list(self):
        self._sk_resize_job = None
        for w in self.sk_grid.winfo_children():
            w.destroy()
        self.sk_refs = []
        width = self.sk_grid.winfo_width()
        if width < 180:
            width = 520
        cols = max(2, min(4, (width - 16) // 148))
        self._sk_grid_width = width
        for c in range(4):
            self.sk_grid.grid_columnconfigure(c, weight=1 if c < cols else 0, uniform="sk")
        q = self.sk_search.get().strip().lower() if hasattr(self, "sk_search") else ""
        entries = [s for s in self.cfg.skins if q in s["name"].lower()]
        add = ctk.CTkFrame(self.sk_grid, fg_color=PANEL, corner_radius=14, border_width=1, border_color=PANEL_HI)
        add.grid(row=0, column=0, padx=6, pady=6, sticky="nsew")
        ctk.CTkLabel(add, text="+", font=("Segoe UI", 54, "bold"), text_color=AQUA).pack(pady=(24, 0))
        ctk.CTkLabel(add, text="Neuer Skin", font=("Segoe UI", 14, "bold"), text_color=CREAM).pack()
        ctk.CTkLabel(add, text="PNG oder Spielername", font=("Segoe UI", 10), text_color=MUTED).pack(pady=(0, 6))
        self.sk_new_name = ctk.CTkEntry(add, width=130, placeholder_text="Spielername", fg_color=BG,
                                        border_color=PANEL_HI)
        self.sk_new_name.pack(padx=10)
        AnimButton(add, text="Holen", width=130, height=26, fg_color=AQUA, text_color=ON_AQUA,
                      hover_color=HOVER, command=self._sk_fetch_new).pack(padx=10, pady=(4, 14))
        for i, s in enumerate(entries, start=1):
            sel = self.sk_sel is not None and self.sk_sel["file"] == s["file"]
            card = ctk.CTkFrame(self.sk_grid, fg_color=PANEL_HI if sel else PANEL, corner_radius=14,
                                border_width=2 if sel else 1, border_color=AQUA if sel else PANEL_HI)
            card.grid(row=i // cols, column=i % cols, padx=6, pady=6, sticky="nsew")
            try:
                data = skins.read_skin(s)
                th = self._sk_thumb(s["file"], data, bool(s.get("slim")))
                ci = ctk.CTkImage(light_image=th, dark_image=th, size=(120, 160))
                self.sk_refs.append(ci)
                lbl = ctk.CTkLabel(card, text="", image=ci, cursor="hand2")
            except (OSError, ValueError):
                lbl = ctk.CTkLabel(card, text="(nicht lesbar)", text_color=MUTED)
            lbl.pack(padx=8, pady=(10, 2))
            name_label = ctk.CTkLabel(card, text=s["name"], font=("Segoe UI", 12, "bold"), text_color=CREAM,
                                      wraplength=150)
            name_label.pack(fill="x", padx=6)
            style_label = ctk.CTkLabel(card, text="SCHLANK" if s.get("slim") else "KLASSISCH",
                                       fg_color=BG, corner_radius=7, font=("Segoe UI", 8, "bold"),
                                       text_color=AQUA if s.get("slim") else MUTED, height=20)
            style_label.pack(pady=(5, 10))
            def hover(on, box=card, selected=sel):
                if not selected:
                    box.configure(border_color=ui_anim.lerp_color(PANEL_HI, AQUA, 0.48) if on else PANEL_HI)
            choose = lambda _e, entry=s: self._sk_show(entry)
            for widget in (card, lbl, name_label, style_label):
                widget.bind("<Button-1>", choose, add="+")
                widget.bind("<Enter>", lambda _e, f=hover: f(True), add="+")
                widget.bind("<Leave>", lambda _e, f=hover: f(False), add="+")
        if hasattr(self, "sk2_name"):
            self.sk2_name.configure(text=(self.sk_sel["name"] if self.sk_sel else "Insel-Held (Standard)"))

    def _sk_fetch_new(self):
        name = self.sk_new_name.get().strip()
        if not name:
            self._sk_msg("Bitte einen Spielernamen eingeben.", CORAL)
            return
        self._sk_fetch(name, lambda: skins.fetch_by_name(name))

    # ------------------------------------------------------------- Capes
    def _build_capes(self):
        p = self._page("capes")
        p.grid_rowconfigure(2, weight=1)
        p.grid_columnconfigure(0, weight=1)
        top = ctk.CTkFrame(p, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=28, pady=(22, 6))
        self._title(top, "Capes", inline=True)
        AnimButton(top, text="+ Cape erstellen", width=150, fg_color=GOLD, text_color="#1A1204", hover_color="#FFD27A",
                   command=lambda: self._ce_open(None)).pack(side="right")
        self.cp_tab = ctk.CTkSegmentedButton(p, values=["Legenden-Capes", "Eigene Capes", "Offizielle Capes"], selected_color=PANEL_HI,
                                             selected_hover_color=HOVER, unselected_color=BG,
                                             unselected_hover_color=PANEL_HI, text_color=CREAM,
                                             command=self._cp_tab)
        self.cp_tab.grid(row=1, column=0, sticky="w", padx=28, pady=(0, 8))
        holder = ctk.CTkFrame(p, fg_color="transparent")
        holder.grid(row=2, column=0, sticky="nsew", padx=(22, 8), pady=(0, 14))
        holder.grid_rowconfigure(0, weight=1)
        holder.grid_columnconfigure(0, weight=1)
        self.cp_grid = ctk.CTkScrollableFrame(holder, fg_color="transparent")
        self.cp_grid.grid(row=0, column=0, sticky="nsew")
        self.cp_official = ctk.CTkScrollableFrame(holder, fg_color="transparent")
        self.cp_official.grid(row=0, column=0, sticky="nsew")
        self.cp_custom = ctk.CTkScrollableFrame(holder, fg_color="transparent")
        self.cp_custom.grid(row=0, column=0, sticky="nsew")
        self._cp_grid_width = 0
        self._cp_resize_job = None
        self.cp_grid.bind("<Configure>", self._cp_grid_resize, add="+")
        self.cp_custom.bind("<Configure>", self._cp_grid_resize, add="+")
        side = ctk.CTkFrame(p, fg_color=PANEL, corner_radius=16, border_width=1, border_color=PANEL_HI, width=330)
        side.grid(row=1, column=1, rowspan=2, sticky="ns", padx=(8, 28), pady=(0, 14))
        side.pack_propagate(False)
        self.cp_canvas = tk.Canvas(side, width=300, height=400, bg=PANEL, highlightthickness=0, bd=0)
        self.cp_canvas.pack(padx=14, pady=(14, 4))
        self.cp_canvas.bind("<ButtonPress-1>", self._sk_press)
        self.cp_canvas.bind("<B1-Motion>", self._sk_drag)
        self.cp_canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "sk_dragging", False))
        self.cp_name = ctk.CTkLabel(side, text="Kein Cape", font=("Segoe UI", 15, "bold"), text_color=CREAM)
        self.cp_name.pack()
        ctk.CTkLabel(side, text="Legenden-Capes siehst du im Spiel mit dem Client (auch animiert). Offizielle Capes "
                                "sieht jeder in Minecraft.", text_color=MUTED, wraplength=290, justify="left").pack(
            padx=16, pady=(6, 0))
        self.cp_msg = ctk.CTkLabel(side, text="", text_color=MUTED, wraplength=290, justify="left", anchor="w")
        self.cp_msg.pack(fill="x", padx=16, pady=(8, 0))
        self.cp_refs: list = []
        self.cp_thumbs: dict = {}
        self._render_capes()
        self.cp_tab.set("Legenden-Capes")
        self._cp_tab("Legenden-Capes")

    def _cp_grid_resize(self, e):
        width = getattr(e, "width", 0)
        if width < 180 or abs(width - self._cp_grid_width) < 40:
            return
        if self._cp_resize_job is not None:
            try:
                self.after_cancel(self._cp_resize_job)
            except Exception:  # noqa: BLE001
                pass
        def refresh():
            self._cp_resize_job = None
            if not hasattr(self, "cp_tab"):
                return
            active = self.cp_tab.get()
            if active == "Legenden-Capes":
                self._render_capes()
            elif active == "Eigene Capes":
                self._render_custom_capes()
        self._cp_resize_job = self.after(140, refresh)

    def _cp_tab(self, which):
        {"Legenden-Capes": self.cp_grid, "Eigene Capes": self.cp_custom}.get(which, self.cp_official).tkraise()
        if which == "Offizielle Capes":
            self._cp_load_official()
        elif which == "Eigene Capes":
            self._render_custom_capes()

    def _render_custom_capes(self):
        for w in self.cp_custom.winfo_children():
            w.destroy()
        bar = ctk.CTkFrame(self.cp_custom, fg_color=PANEL, corner_radius=14)
        bar.pack(fill="x", padx=6, pady=(0, 8))
        ctk.CTkLabel(bar, text="Cape-PNG von einer Webseite (z. B. 64x32) herunterladen und hier hinzufuegen. "
                               "Im Spiel siehst nur du sie.", text_color=MUTED, wraplength=380, justify="left",
                     anchor="w").pack(side="left", padx=14, pady=12)
        AnimButton(bar, text="+ PNG hinzufuegen", width=150, fg_color=AQUA, text_color=ON_AQUA, hover_color=HOVER,
                   command=self._cp_import).pack(side="right", padx=12)
        width = self.cp_custom.winfo_width()
        if width < 180:
            width = 520
        cols = max(2, min(4, (width - 16) // 148))
        self._cp_grid_width = width
        for c in range(4):
            self.cp_custom.grid_columnconfigure(c, weight=1 if c < cols else 0, uniform="cc")
        grid = ctk.CTkFrame(self.cp_custom, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        for c in range(cols):
            grid.grid_columnconfigure(c, weight=1, uniform="cc")
        cur = self._cp_current()
        skin = Image.open(io.BytesIO(self.sk_data)).convert("RGBA") if getattr(self, "sk_data", None) else \
            skin3d.default_skin()
        slugs = be.list_custom_capes()
        if not slugs:
            ctk.CTkLabel(grid, text="Noch keine eigenen Capes.", text_color=MUTED).grid(row=0, column=0, padx=12, pady=20)
        for i, slug in enumerate(slugs):
            cid = be.CAPE_PREFIX + slug
            sel = cid == cur
            card = ctk.CTkFrame(grid, fg_color=PANEL_HI if sel else PANEL, corner_radius=14,
                                border_width=2 if sel else 1, border_color=AQUA if sel else PANEL_HI)
            card.grid(row=i // cols, column=i % cols, padx=6, pady=6, sticky="nsew")
            try:
                th = avatar.render_avatar(skin, 160, 6, slim=bool(self.sk_slim.get()), size=(150, 200),
                                          equipped=[cid], t=0.4)
                ci = ctk.CTkImage(light_image=th, dark_image=th, size=(120, 160))
                self.cp_refs.append(ci)
                lbl = ctk.CTkLabel(card, text="", image=ci, cursor="hand2")
            except Exception:  # noqa: BLE001
                lbl = ctk.CTkLabel(card, text="(Vorschau fehlt)", text_color=MUTED)
            lbl.pack(padx=8, pady=(10, 2))
            lbl.bind("<Button-1>", lambda e, x=cid: self._cp_pick({"id": x}))
            ctk.CTkLabel(card, text=slug, font=("Segoe UI", 12, "bold"), text_color=CREAM, wraplength=130).pack()
            brow = ctk.CTkFrame(card, fg_color="transparent")
            brow.pack(pady=(2, 10))
            AnimButton(brow, text="Bearbeiten", height=24, width=84, fg_color=PANEL_HI, hover_color=HOVER,
                       command=lambda x=slug: self._ce_open(x)).pack(side="left", padx=2)
            AnimButton(brow, text="PNG", height=24, width=44, fg_color=PANEL_HI, hover_color=GOLD,
                       command=lambda x=slug: self._cp_export_png(x)).pack(side="left", padx=2)
            AnimButton(brow, text="Teilen", height=24, width=60, fg_color=PANEL_HI, hover_color=GOLD,
                       command=lambda x=slug: self._cp_export(x)).pack(side="left", padx=2)
            AnimButton(brow, text="\u2715", height=24, width=30, fg_color=PANEL_HI, hover_color=CORAL,
                       command=lambda x=slug: self._cp_delete(x)).pack(side="left", padx=2)

    # ------------------------------------------------------------- Cape-Editor
    _CE_CELL = 20
    _CE_PALETTE = ("#000000", "#FFFFFF", "#9AA5B1", "#FF5A5F", "#FF9F43", "#FACC28", "#4ADE80", "#2DD4BF",
                   "#58A6FF", "#8B7CFF", "#FF6B9A", "#7A4A2A", "#0B2A4E", "#1F8F6B", "#B02A5A", "#F4F1E8")
    _CE_POSES = {"Stehen": None, "Gehen": "walk", "Winken": "wave", "Tanz": "dance", "Jubel": "cheer"}

    def ce_pose_id(self):
        return self._CE_POSES.get(self.ce_pose)

    def _build_capeedit(self):
        p = self._page("capeedit")
        self._title(p, "Cape erstellen")
        self.ce_grid = capeedit.new_grid()
        self.ce_frames = [self.ce_grid]     # nur bei "Eigene Bilder": alle Einzelbilder
        self.ce_cur = 0
        self.ce_undo: list = []
        self.ce_color = (250, 204, 40)
        self.ce_tool = "Stift"
        self.ce_size = 1
        self.ce_strength = 1.0
        self.ce_effect = "none"
        self.ce_n = 8
        self.ce_ticks = 3
        self.ce_pose = "Stehen"
        self.ce_elytra = False
        self.ce_yaw = 160.0
        self.ce_last_cell = None
        self.ce_photo = None
        self.ce_img = None
        self.ce_slug = ""
        body = ctk.CTkFrame(p, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=6)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(2, weight=1)
        # --- Vorschau
        left = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=16, border_width=1, border_color=PANEL_HI)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        self.ce_canvas = tk.Canvas(left, width=300, height=400, bg=PANEL, highlightthickness=0, bd=0)
        self.ce_canvas.pack(padx=12, pady=(12, 4))
        self.ce_canvas.bind("<ButtonPress-1>", self._ce_view_press)
        self.ce_canvas.bind("<B1-Motion>", self._ce_view_drag)
        self.ce_canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "sk_dragging", False))
        ctk.CTkLabel(left, text="Mit der Maus ziehen zum Drehen", text_color=MUTED, font=("Segoe UI", 11)).pack()
        prow = ctk.CTkFrame(left, fg_color="transparent")
        prow.pack(fill="x", padx=14, pady=(8, 4))
        ctk.CTkLabel(prow, text="Bewegung", text_color=CREAM).pack(side="left")
        ctk.CTkOptionMenu(prow, values=list(self._CE_POSES), width=130, fg_color=PANEL_HI, button_color=HOVER,
                          command=lambda v: setattr(self, "ce_pose", v)).pack(side="right")
        self.ce_elytra_sw = ctk.CTkSwitch(left, text="Elytra statt Cape zeigen", progress_color=AQUA, text_color=CREAM,
                                          command=lambda: setattr(self, "ce_elytra", bool(self.ce_elytra_sw.get())))
        self.ce_elytra_sw.pack(anchor="w", padx=16, pady=(4, 12))
        # --- Pixelflaeche
        mid = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=16, border_width=1, border_color=PANEL_HI)
        mid.grid(row=0, column=1, sticky="ns", padx=(0, 12))
        c = self._CE_CELL
        ctk.CTkLabel(mid, text="Dein Cape (Rueckseite)", text_color=CREAM, font=("Segoe UI", 13, "bold")).pack(
            pady=(12, 4))
        self.ce_pix = tk.Canvas(mid, width=capeedit.W * c, height=capeedit.H * c, bg=PANEL, highlightthickness=1,
                                highlightbackground=PANEL_HI, bd=0, cursor="crosshair")
        self.ce_pix.pack(padx=16, pady=(0, 8))
        self.ce_pix.bind("<ButtonPress-1>", self._ce_press)
        self.ce_pix.bind("<B1-Motion>", self._ce_move)
        self.ce_pix.bind("<ButtonRelease-1>", lambda e: setattr(self, "ce_last_cell", None))
        arow = ctk.CTkFrame(mid, fg_color="transparent")
        arow.pack(fill="x", padx=16, pady=(0, 12))
        AnimButton(arow, text="Rueckgaengig", width=100, height=28, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._ce_undo_do).pack(side="left")
        AnimButton(arow, text="Alles loeschen", width=100, height=28, fg_color=PANEL_HI, hover_color=CORAL,
                   command=self._ce_clear).pack(side="right")
        # --- Werkzeuge
        right = ctk.CTkScrollableFrame(body, fg_color=PANEL, corner_radius=16, border_width=1, border_color=PANEL_HI)
        right.grid(row=0, column=2, sticky="nsew")
        ctk.CTkLabel(right, text="Werkzeug", text_color=CREAM, font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=8)
        self.ce_tools = ctk.CTkSegmentedButton(right, values=["Stift", "Radierer", "Weich radieren", "Fuellen", "Pipette"],
                                               selected_color=PANEL_HI, selected_hover_color=HOVER, unselected_color=BG,
                                               unselected_hover_color=PANEL_HI, text_color=CREAM, command=lambda v: setattr(self, "ce_tool", v))
        self.ce_tools.pack(fill="x", padx=8, pady=(4, 8))
        self.ce_tools.set("Stift")
        self.ce_size_lbl = ctk.CTkLabel(right, text="Groesse: 1", text_color=MUTED)
        self.ce_size_lbl.pack(anchor="w", padx=8)
        ctk.CTkSlider(right, from_=1, to=4, number_of_steps=3, command=self._ce_set_size).pack(fill="x", padx=8, pady=(0, 6))
        self.ce_str_lbl = ctk.CTkLabel(right, text="Staerke: 100%", text_color=MUTED)
        self.ce_str_lbl.pack(anchor="w", padx=8)
        sl = ctk.CTkSlider(right, from_=5, to=100, number_of_steps=19, command=self._ce_set_strength)
        sl.set(100)
        sl.pack(fill="x", padx=8, pady=(0, 6))
        ctk.CTkLabel(right, text="Farbe", text_color=CREAM, font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=8,
                                                                                               pady=(6, 2))
        pal = ctk.CTkFrame(right, fg_color="transparent")
        pal.pack(fill="x", padx=8)
        for i, hx in enumerate(self._CE_PALETTE):
            AnimButton(pal, text="", width=26, height=26, corner_radius=6, fg_color=hx, hover_color=hx,
                       command=lambda h=hx: self._ce_set_color(h)).grid(row=i // 8, column=i % 8, padx=2, pady=2)
        crow = ctk.CTkFrame(right, fg_color="transparent")
        crow.pack(fill="x", padx=8, pady=(4, 6))
        self.ce_swatch = ctk.CTkFrame(crow, width=34, height=28, corner_radius=6, fg_color="#FACC28")
        self.ce_swatch.pack(side="left")
        self.ce_hex = ctk.CTkEntry(crow, width=90, fg_color=BG, border_color=PANEL_HI)
        self.ce_hex.insert(0, "#FACC28")
        self.ce_hex.pack(side="left", padx=6)
        self.ce_hex.bind("<Return>", lambda e: self._ce_set_color(self.ce_hex.get()))
        AnimButton(crow, text="Waehlen ...", width=90, height=28, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._ce_choose_color).pack(side="left")
        ctk.CTkLabel(right, text="Animation", text_color=CREAM, font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=8,
                                                                                                  pady=(6, 2))
        self._ce_eff_names = dict(capeedit.EFFECTS)
        self.ce_eff_menu = ctk.CTkOptionMenu(right, values=list(self._ce_eff_names.values()), fg_color=PANEL_HI,
                                             button_color=HOVER, command=self._ce_set_effect)
        self.ce_eff_menu.pack(fill="x", padx=8)
        self.ce_hint = ctk.CTkLabel(right, text="", text_color=MUTED, wraplength=300, justify="left", anchor="w")
        self.ce_hint.pack(fill="x", padx=8, pady=(4, 0))
        self.ce_strip = ctk.CTkFrame(right, fg_color="transparent")
        self.ce_strip.pack(fill="x", padx=8, pady=(4, 0))
        self.ce_fr_lbl = ctk.CTkLabel(self.ce_strip, text="Bild 1 / 1", text_color=CREAM)
        for txt, cmd, w in (("\u25c0", lambda: self._ce_goto(-1), 32), ("\u25b6", lambda: self._ce_goto(1), 32),
                            ("+ Kopie", self._ce_add_frame, 70), ("\u2715 Bild", self._ce_del_frame, 70)):
            AnimButton(self.ce_strip, text=txt, width=w, height=26, fg_color=PANEL_HI, hover_color=HOVER,
                       command=cmd).pack(side="left", padx=2)
        self.ce_fr_lbl.pack(side="left", padx=8)
        self.ce_n_lbl = ctk.CTkLabel(right, text="Einzelbilder: 8", text_color=MUTED)
        self.ce_n_lbl.pack(anchor="w", padx=8, pady=(6, 0))
        sn = ctk.CTkSlider(right, from_=2, to=12, number_of_steps=10, command=self._ce_set_n)
        sn.set(8)
        sn.pack(fill="x", padx=8)
        self.ce_t_lbl = ctk.CTkLabel(right, text="Tempo: mittel", text_color=MUTED)
        self.ce_t_lbl.pack(anchor="w", padx=8, pady=(6, 0))
        st = ctk.CTkSlider(right, from_=1, to=10, number_of_steps=9, command=self._ce_set_tempo)
        st.set(6)
        st.pack(fill="x", padx=8, pady=(0, 6))
        ctk.CTkLabel(right, text="Speichern", text_color=CREAM, font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=8,
                                                                                                  pady=(6, 2))
        srow = ctk.CTkFrame(right, fg_color="transparent")
        srow.pack(fill="x", padx=8)
        self.ce_name = ctk.CTkEntry(srow, placeholder_text="Name des Capes", fg_color=BG, border_color=PANEL_HI)
        self.ce_name.pack(side="left", fill="x", expand=True, padx=(0, 6))
        AnimButton(srow, text="Speichern", width=100, fg_color=AQUA, text_color=ON_AQUA, hover_color=HOVER,
                   command=self._ce_save).pack(side="left")
        self.ce_msg = ctk.CTkLabel(right, text="", text_color=MUTED, wraplength=300, justify="left", anchor="w")
        self.ce_msg.pack(fill="x", padx=8, pady=(6, 2))
        AnimButton(right, text="Zurueck zu Capes", height=30, fg_color=PANEL_HI, hover_color=HOVER,
                   command=lambda: self.show("capes")).pack(fill="x", padx=8, pady=(4, 10))
        self._ce_sync_ui()
        self._ce_rebuild()
        self._ce_redraw()

    def _ce_open(self, slug):
        """Editor oeffnen: neu (slug=None) oder ein vorhandenes Cape bearbeiten."""
        g = capeedit.new_grid()
        proj = None
        self.ce_effect, self.ce_n, self.ce_ticks, name = "none", 8, 3, ""
        if slug:
            name = slug
            proj = be.load_cape_project(slug)
            if proj:
                g = capeedit.grid_from_str(proj.get("grid", ""))
                self.ce_effect = proj.get("effect", "none")
                self.ce_n = int(proj.get("frames", 8))
                self.ce_ticks = int(proj.get("ticks", 3))
            else:
                try:
                    with Image.open(be.custom_capes_dir() / f"{slug}.png") as im:
                        g = capeedit.from_texture(im)
                except (OSError, ValueError):
                    pass
        self.ce_frames, self.ce_cur = [g], 0
        if slug and proj and self.ce_effect == "manual" and proj.get("manual"):
            self.ce_frames = [capeedit.grid_from_str(x) for x in proj["manual"]][:16] or [g]
        self.ce_grid, self.ce_undo = self.ce_frames[0], []
        self.ce_eff_menu.set(self._ce_eff_names.get(self.ce_effect, "Keine Animation"))
        self._ce_sync_ui()
        self.ce_name.delete(0, "end")
        self.ce_name.insert(0, name)
        self.ce_msg.configure(text="Zeichne mit der Maus. Die Figur links zeigt dein Cape sofort.", text_color=MUTED)
        self._ce_rebuild()
        self._ce_redraw()
        self.show("capeedit")

    def _ce_view_press(self, e):
        self.sk_dragging, self.sk_last = True, (e.x, e.y)

    def _ce_view_drag(self, e):
        self.ce_yaw = (self.ce_yaw + (e.x - self.sk_last[0]) * 0.8) % 360
        self.sk_last = (e.x, e.y)

    def _ce_set_size(self, v):
        self.ce_size = int(round(v))
        self.ce_size_lbl.configure(text=f"Groesse: {self.ce_size}")

    def _ce_set_strength(self, v):
        self.ce_strength = max(0.05, min(1.0, v / 100.0))
        self.ce_str_lbl.configure(text=f"Staerke: {int(round(v))}%")

    def _ce_set_color(self, hx):
        hx = (hx or "").strip()
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", hx):
            self.ce_msg.configure(text="Farbe bitte als #RRGGBB eingeben.", text_color=CORAL)
            return
        self.ce_color = tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))
        self.ce_swatch.configure(fg_color=hx)
        self.ce_hex.delete(0, "end")
        self.ce_hex.insert(0, hx.upper())
        if self.ce_tool in ("Radierer", "Weich radieren", "Pipette"):
            self.ce_tool = "Stift"
            self.ce_tools.set("Stift")

    def _ce_choose_color(self):
        try:
            from tkinter import colorchooser
            rgb, hx = colorchooser.askcolor(color="#%02x%02x%02x" % self.ce_color, parent=self)
        except Exception:  # noqa: BLE001
            return
        if hx:
            self._ce_set_color(hx)

    def _ce_set_effect(self, label):
        self.ce_effect = next((k for k, v in self._ce_eff_names.items() if v == label), "none")
        if self.ce_effect != "manual":                  # Effekte nutzen das erste Bild
            self.ce_grid, self.ce_cur = self.ce_frames[0], 0
            self.ce_undo = []
            self._ce_redraw()
        self._ce_sync_ui()
        self._ce_rebuild()

    def _ce_all(self):
        """Alle Einzelbilder der Animation (bei 'Eigene Bilder' die selbst gezeichneten)."""
        if self.ce_effect == "manual":
            return self.ce_frames
        n = 1 if self.ce_effect == "none" else self.ce_n
        return capeedit.effect_frames(self.ce_grid, self.ce_effect, n)

    def _ce_sync_ui(self):
        manual = self.ce_effect == "manual"
        self.ce_fr_lbl.configure(text=f"Bild {self.ce_cur + 1} / {len(self.ce_frames)}")
        self.ce_hint.configure(text=(
            "So geht's: Zeichne das erste Bild. Dann '+ Kopie' druecken, das neue Bild leicht veraendern "
            "(z. B. alles einen Pixel verschieben), wieder '+ Kopie' usw. Mit den Pfeilen blaetterst du. "
            "Links siehst du die Animation live." if manual else
            "Tipp: Waehle 'Eigene Bilder', um jedes Einzelbild selbst zu zeichnen."))
        if manual:
            self.ce_strip.pack(fill="x", padx=8, pady=(4, 0), after=self.ce_hint)
        else:
            self.ce_strip.pack_forget()

    def _ce_goto(self, d):
        self.ce_cur = max(0, min(len(self.ce_frames) - 1, self.ce_cur + d))
        self.ce_grid, self.ce_undo = self.ce_frames[self.ce_cur], []
        self._ce_sync_ui()
        self._ce_redraw()

    def _ce_add_frame(self):
        if len(self.ce_frames) >= 16:
            self.ce_msg.configure(text="Mehr als 16 Bilder gehen nicht.", text_color=CORAL)
            return
        self.ce_frames.insert(self.ce_cur + 1, capeedit.copy_grid(self.ce_grid))
        self._ce_goto(1)
        self._ce_rebuild()

    def _ce_del_frame(self):
        if len(self.ce_frames) <= 1:
            return
        del self.ce_frames[self.ce_cur]
        self.ce_cur = min(self.ce_cur, len(self.ce_frames) - 1)
        self.ce_grid, self.ce_undo = self.ce_frames[self.ce_cur], []
        self._ce_sync_ui()
        self._ce_rebuild()
        self._ce_redraw()

    def _ce_set_n(self, v):
        self.ce_n = int(round(v))
        self.ce_n_lbl.configure(text=f"Einzelbilder: {self.ce_n}")
        self._ce_rebuild()

    def _ce_set_tempo(self, v):
        self.ce_ticks = max(1, 11 - int(round(v)))        # 10 = schnell (1 Tick), 1 = langsam (10 Ticks)
        names = {1: "sehr schnell", 2: "schnell", 3: "mittel", 4: "mittel", 5: "langsam"}
        self.ce_t_lbl.configure(text="Tempo: " + names.get(self.ce_ticks, "sehr langsam"))
        self._ce_rebuild()

    def _ce_rebuild(self):
        """Vorschau-Modell der Figur aus dem aktuellen Bild und der gewaehlten Animation neu bauen."""
        frames = [capeedit.to_hex_frame(f) for f in self._ce_all()]
        cosmetics3d.MODELS["__edit__"] = {"parent": "cape", "boxes": [(-5.0, 8.0, -3.2, 5.0, 24.0, -2.2)],
                                          "color": (250, 204, 40), "frames": frames, "fps": 20.0 / self.ce_ticks}

    def _ce_redraw(self):
        c = self._CE_CELL
        w, h = capeedit.W * c, capeedit.H * c
        base = Image.new("RGBA", (w, h))
        px = base.load()
        for y in range(h):
            for x in range(w):
                px[x, y] = (58, 62, 78, 255) if ((x // 10) + (y // 10)) % 2 else (44, 47, 60, 255)
        small = Image.new("RGBA", (capeedit.W, capeedit.H))
        small.putdata([cell for row in self.ce_grid for cell in row])
        base.alpha_composite(small.resize((w, h), Image.NEAREST))
        from PIL import ImageDraw
        d = ImageDraw.Draw(base)
        for i in range(capeedit.W + 1):
            d.line((i * c, 0, i * c, h), fill=(255, 255, 255, 28))
        for j in range(capeedit.H + 1):
            d.line((0, j * c, w, j * c), fill=(255, 255, 255, 28))
        self.ce_img = ImageTk.PhotoImage(base)
        self.ce_pix.delete("all")
        self.ce_pix.create_image(0, 0, anchor="nw", image=self.ce_img)

    def _ce_cell(self, e):
        return int(e.x // self._CE_CELL), int(e.y // self._CE_CELL)

    def _ce_press(self, e):
        self.ce_undo.append(capeedit.copy_grid(self.ce_grid))
        del self.ce_undo[:-30]
        self.ce_last_cell = None
        self._ce_apply(*self._ce_cell(e), first=True)

    def _ce_move(self, e):
        self._ce_apply(*self._ce_cell(e), first=False)

    def _ce_apply(self, x, y, first):
        if not (0 <= x < capeedit.W and 0 <= y < capeedit.H):
            return
        if (x, y) == self.ce_last_cell:
            return
        self.ce_last_cell = (x, y)
        t, g = self.ce_tool, self.ce_grid
        if t == "Stift":
            capeedit.paint(g, x, y, self.ce_size, self.ce_color, self.ce_strength)
        elif t == "Radierer":
            capeedit.erase(g, x, y, self.ce_size, soft=False)
        elif t == "Weich radieren":
            capeedit.erase(g, x, y, self.ce_size, soft=True, strength=self.ce_strength)
        elif t == "Fuellen" and first:
            capeedit.fill(g, x, y, self.ce_color)
        elif t == "Pipette" and first:
            col = capeedit.pick(g, x, y)
            if col:
                self._ce_set_color("#%02x%02x%02x" % col)
                self.ce_tool = "Stift"
                self.ce_tools.set("Stift")
        self._ce_rebuild()
        self._ce_redraw()

    def _ce_undo_do(self):
        if self.ce_undo:
            self.ce_grid = self.ce_undo.pop()
            self.ce_frames[self.ce_cur] = self.ce_grid
            self._ce_rebuild()
            self._ce_redraw()

    def _ce_clear(self):
        self.ce_undo.append(capeedit.copy_grid(self.ce_grid))
        self.ce_grid = capeedit.new_grid()
        self.ce_frames[self.ce_cur] = self.ce_grid
        self._ce_rebuild()
        self._ce_redraw()

    def _ce_save(self):
        name = self.ce_name.get().strip()
        if not name:
            self.ce_msg.configure(text="Bitte einen Namen eingeben.", text_color=CORAL)
            return
        if all(c[3] == 0 for row in self.ce_frames[0] for c in row):
            self.ce_msg.configure(text="Das Cape ist noch leer.", text_color=CORAL)
            return
        frames = [capeedit.to_texture(f) for f in self._ce_all()]
        proj = {"grid": capeedit.grid_to_str(self.ce_frames[0]), "effect": self.ce_effect, "frames": self.ce_n,
                "ticks": self.ce_ticks, "manual": [capeedit.grid_to_str(f) for f in self.ce_frames]}
        try:
            cid = be.save_cape_frames(name, frames, self.ce_ticks, proj)
        except OSError as e:
            self.ce_msg.configure(text=f"Speichern nicht moeglich: {e}", text_color=CORAL)
            return
        cur = self._cp_current()
        if cur:
            self.av_equipped = [i for i in self.av_equipped if i != cur]
        self.av_equipped = avatar.toggle(self.av_equipped, cid)
        self._cos_save()
        self._render_capes()
        self._render_cos()
        self.ce_msg.configure(text=f"'{name}' gespeichert und angezogen. Im Spiel siehst du es beim naechsten Start.",
                              text_color=AQUA)

    def _cp_import(self):
        try:
            from tkinter import filedialog
            files = filedialog.askopenfilenames(title="Cape waehlen (PNG oder .licape)", parent=self,
                                                filetypes=[("Capes", "*.png *.licape"), ("Alle Dateien", "*.*")])
        except Exception:  # noqa: BLE001
            return
        ok, bad = 0, ""
        for f in files:
            try:
                if f.lower().endswith(".licape"):
                    be.import_licape(Path(f))
                else:
                    be.import_cape(Path(f))
                ok += 1
            except (ValueError, OSError, zipfile.BadZipFile) as e:
                bad = str(e)
        if ok:
            self._sk_msg(f"{ok} Cape(s) hinzugefuegt.", AQUA)
        elif bad:
            self._sk_msg(bad, CORAL)
        self._render_custom_capes()

    def _cp_export(self, slug):
        try:
            from tkinter import filedialog
            dest = filedialog.asksaveasfilename(title="Cape speichern und weitergeben", parent=self,
                                                initialfile=f"{slug}.licape", defaultextension=".licape",
                                                filetypes=[("Legenden-Insel-Cape", "*.licape")])
        except Exception:  # noqa: BLE001
            return
        if not dest:
            return
        try:
            be.export_cape(slug, Path(dest))
            self._sk_msg("Gespeichert! Schick die Datei einem Freund - er fuegt sie bei 'Eigene Capes' hinzu.", AQUA)
        except (ValueError, OSError) as e:
            self._sk_msg(str(e), CORAL)

    def _cp_export_png(self, slug):
        try:
            from tkinter import filedialog
            dest = filedialog.asksaveasfilename(title="Cape als Bild speichern", parent=self, initialfile=f"{slug}.png",
                                                defaultextension=".png", filetypes=[("PNG-Bild", "*.png")])
        except Exception:  # noqa: BLE001
            return
        if not dest:
            return
        try:
            n = be.export_cape_png(slug, Path(dest))
            self._sk_msg("Als PNG gespeichert." if n == 1 else f"Als PNG gespeichert ({n} Bilder, Animation).", AQUA)
        except (ValueError, OSError) as e:
            self._sk_msg(str(e), CORAL)

    def _cp_delete(self, slug):
        cid = be.CAPE_PREFIX + slug
        self.av_equipped = [i for i in self.av_equipped if i != cid]
        be.delete_custom_cape(slug)
        self._cos_save()
        self._render_custom_capes()
        self._render_capes()

    def _cp_current(self):
        return next((i for i in self.av_equipped if self._slot_of(i) == "cape"), None)

    def _render_capes(self):
        for w in self.cp_grid.winfo_children():
            w.destroy()
        self.cp_refs = []
        width = self.cp_grid.winfo_width()
        if width < 180:
            width = 520
        cols = max(2, min(4, (width - 16) // 148))
        self._cp_grid_width = width
        for c in range(4):
            self.cp_grid.grid_columnconfigure(c, weight=1 if c < cols else 0, uniform="cp")
        cur = self._cp_current()
        items = [None] + [c for c in cosmetics3d.CATALOG if c["slot"] == "cape"]
        skin = Image.open(io.BytesIO(self.sk_data)).convert("RGBA") if getattr(self, "sk_data", None) else \
            skin3d.default_skin()
        for i, it in enumerate(items):
            sel = (it is None and cur is None) or (it is not None and it["id"] == cur)
            card = ctk.CTkFrame(self.cp_grid, fg_color=PANEL_HI if sel else PANEL, corner_radius=14,
                                border_width=2 if sel else 1, border_color=AQUA if sel else PANEL_HI)
            card.grid(row=i // cols, column=i % cols, padx=6, pady=6, sticky="nsew")
            if it is None:
                lbl = ctk.CTkLabel(card, text="\u2716", font=("Segoe UI", 40), text_color=MUTED, height=160,
                                   cursor="hand2")
                name = "Kein Cape"
            else:
                key = (it["id"], bool(self.sk_slim.get()), hash(getattr(self, "sk_data", b"")))
                if key not in self.cp_thumbs:
                    self.cp_thumbs[key] = avatar.render_avatar(skin, 160, 6, slim=bool(self.sk_slim.get()),
                                                               size=(150, 200), equipped=[it["id"]], t=0.4)
                th = self.cp_thumbs[key]
                ci = ctk.CTkImage(light_image=th, dark_image=th, size=(120, 160))
                self.cp_refs.append(ci)
                lbl = ctk.CTkLabel(card, text="", image=ci, cursor="hand2")
                name = it["name"]
            lbl.pack(padx=8, pady=(10, 2))
            lbl.bind("<Button-1>", lambda e, x=it: self._cp_pick(x))
            ctk.CTkLabel(card, text=name, font=("Segoe UI", 12, "bold"), text_color=CREAM, wraplength=130).pack()
            ctk.CTkLabel(card, text="animiert" if it and it["animated"] else " ", font=("Segoe UI", 10),
                         text_color=MUTED).pack(pady=(0, 10))
        self.cp_name.configure(text=next((c["name"] for c in cosmetics3d.CATALOG if c["id"] == cur), "Kein Cape"))

    def _cp_pick(self, it):
        cur = self._cp_current()
        if cur:
            self.av_equipped = [i for i in self.av_equipped if i != cur]
        if it is not None:
            self.av_equipped = avatar.toggle(self.av_equipped, it["id"])
        self._cos_save()
        self._render_capes()
        self._render_cos()
        self._sk_msg("Cape gespeichert - im Spiel siehst du es beim naechsten Start." if it else "Cape abgelegt.", AQUA)

    def _cp_load_official(self):
        for w in self.cp_official.winfo_children():
            w.destroy()
        if not self.cfg.account.get("refresh_token"):
            ctk.CTkLabel(self.cp_official, text="Offizielle Capes brauchen ein Microsoft-Konto (Offline-Testkonto "
                         "geht nicht). Melde dich links unten an.", text_color=MUTED, wraplength=520,
                         justify="left").pack(anchor="w", padx=12, pady=20)
            return
        ctk.CTkLabel(self.cp_official, text="Capes werden geladen ...", text_color=MUTED).pack(anchor="w", padx=12,
                                                                                               pady=20)

        def work():
            try:
                account = be.refresh_account(self.cfg)
                capes = skins.list_capes(account["access_token"])
                self.ui(lambda: self._cp_show_official(capes, account["access_token"]))
            except Exception as e:  # noqa: BLE001
                msg = be.explain_error(e)
                self.ui(lambda: self._sk_msg(f"Capes konnten nicht geladen werden: {msg}", CORAL))
        threading.Thread(target=work, daemon=True).start()

    def _cp_show_official(self, capes, token):
        for w in self.cp_official.winfo_children():
            w.destroy()
        if not capes:
            ctk.CTkLabel(self.cp_official, text="Dein Konto besitzt keine offiziellen Capes.", text_color=MUTED).pack(
                anchor="w", padx=12, pady=20)
        rows = [{"id": None, "alias": "Kein Cape (verstecken)", "active": not any(c["active"] for c in capes)}] + capes
        for c in rows:
            r = ctk.CTkFrame(self.cp_official, fg_color=PANEL_HI if c["active"] else PANEL, corner_radius=12,
                             border_width=1, border_color=AQUA if c["active"] else PANEL_HI)
            r.pack(fill="x", padx=6, pady=4)
            ctk.CTkLabel(r, text=c["alias"], font=("Segoe UI", 14, "bold"), text_color=CREAM).pack(side="left",
                                                                                                    padx=14, pady=12)
            AnimButton(r, text="Aktiv" if c["active"] else "Anziehen", width=100, height=28,
                          fg_color=PANEL_HI if c["active"] else AQUA, text_color=ON_AQUA, hover_color=HOVER,
                          command=lambda i=c["id"], t=token: self._cp_set_official(i, t)).pack(side="right", padx=12)

    def _cp_set_official(self, cape_id, token):
        def work():
            try:
                skins.set_cape(token, cape_id)
                self.ui(lambda: (self._sk_msg("Cape gewechselt - in Minecraft nach dem naechsten Start sichtbar.",
                                              AQUA), self._cp_load_official()))
            except Exception as e:  # noqa: BLE001
                msg = be.explain_error(e) if not isinstance(e, RuntimeError) else str(e)
                self.ui(lambda: self._sk_msg(msg, CORAL))
        threading.Thread(target=work, daemon=True).start()

    def _sk_show(self, entry):
        try:
            self._sk_set(skins.read_skin(entry), entry.get("slim", False), entry, f"{entry['name']} - Vorschau.")
        except (OSError, ValueError) as e:
            self._sk_msg(f"Skin konnte nicht gelesen werden: {e}", CORAL)

    def _sk_remove(self, file):
        skins.remove_skin(self.cfg, file)
        if self.sk_sel and self.sk_sel["file"] == file:
            self.sk_sel = None
        self._sk_render_list()

    def _sk_import(self, data, slim, name):
        try:
            entry = skins.add_skin(self.cfg, name, data, slim)
        except ValueError as e:
            self._sk_msg(str(e), CORAL)
            return
        self._sk_render_list()
        self._sk_set(data, slim, entry, f"{entry['name']} gespeichert. Mit 'Diesen Skin tragen' uebernimmst du ihn.")

    def _sk_add_file(self):
        path = filedialog.askopenfilename(title="Skin waehlen", filetypes=[("Skin (PNG)", "*.png")])
        if not path:
            return
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError as e:
            self._sk_msg(f"Datei nicht lesbar: {e}", CORAL)
            return
        stem = os.path.splitext(os.path.basename(path))[0]
        self._sk_import(data, bool(self.sk_slim.get()), stem)

    def _sk_fetch(self, label, getter):
        self._sk_msg(f"{label} wird geladen ...")

        def work():
            try:
                data, slim = getter()
                skins.validate_png(data)
                self.ui(lambda: self._sk_import(data, slim, label))
            except Exception as e:  # noqa: BLE001
                msg = be.explain_error(e) if not isinstance(e, ValueError) else str(e)
                self.ui(lambda: self._sk_msg(msg, CORAL))
        threading.Thread(target=work, daemon=True).start()

    def _sk_load_mine(self):
        uuid = self.cfg.account.get("uuid")
        if not uuid:
            self._sk_msg("Bitte zuerst anmelden (links unten).", CORAL)
            return
        self._sk_fetch(self.cfg.account.get("name", "Mein Skin"), lambda: skins.fetch_by_uuid(uuid))

    def _sk_load_name(self):
        name = self.sk_name.get().strip()
        if not name:
            self._sk_msg("Bitte einen Spielernamen eingeben.", CORAL)
            return
        self._sk_fetch(name, lambda: skins.fetch_by_name(name))

    def _sk_apply(self):
        if self.busy:
            return
        data, slim = self.sk_data, bool(self.sk_slim.get())
        if not self.cfg.account.get("refresh_token"):
            # Testkonto: Hochladen geht nicht, aber die Figur auf der Startseite traegt den Skin trotzdem
            try:
                skins.save_worn(data, slim)
                self.hero.set_skin(Image.open(io.BytesIO(data)).convert("RGBA"), slim,
                                   self.cfg.account.get("name", ""))
                self._sk_msg("Skin angelegt - die Figur im Launcher traegt ihn. Im Spiel zeigt er sich erst mit "
                             "einem Microsoft-Konto.", AQUA)
            except OSError:
                self._sk_msg("Der Skin konnte nicht gespeichert werden.", CORAL)
            return
        self.sk_apply.configure(state="disabled", text="WIRD HOCHGELADEN ...")

        def work():
            try:
                account = be.refresh_account(self.cfg)
                skins.upload(account["access_token"], data, slim)
                img_new = Image.open(io.BytesIO(data)).convert("RGBA")
                skins.save_worn(data, slim)
                self.ui(lambda: self.hero.set_skin(img_new, slim, self.cfg.account.get("name", "")))
                try:     # Zwischenspeicher fuer die Startseite aktualisieren
                    uid = self.cfg.account.get("uuid")
                    if uid:
                        (skins.skins_dir() / f"me_{uid}.png").write_bytes(data)
                        (skins.skins_dir() / f"me_{uid}.json").write_text(json.dumps({"slim": slim}), encoding="utf-8")
                except OSError:
                    pass
                self.ui(lambda: self._sk_msg("Skin gewechselt. Im Spiel siehst du ihn nach dem naechsten "
                                             "Start (oder Serverwechsel).", AQUA))
            except Exception as e:  # noqa: BLE001
                msg = f"Skin-Wechsel fehlgeschlagen: {be.explain_error(e)}"
                self.ui(lambda: self._sk_msg(msg, CORAL))
            finally:
                self.ui(lambda: self.sk_apply.configure(state="normal", text="DIESEN SKIN TRAGEN"))
        threading.Thread(target=work, daemon=True).start()

    def _build_bedrock(self):
        p = self._page("bedrock")
        self._title(p, "Bedrock")
        ctk.CTkLabel(p, text="Auch Spieler mit Minecraft Bedrock (Handy, Konsole, Windows 10/11) koennen "
                             "auf Legenden Insel mitspielen.", text_color=MUTED, justify="left",
                     wraplength=640).pack(anchor="w", padx=28, pady=(2, 10))
        card = ctk.CTkFrame(p, fg_color=PANEL, corner_radius=14, border_width=1, border_color=PANEL_HI)
        card.pack(fill="x", padx=28, pady=6)
        srv = be.BEDROCK_SERVER
        self.bd_status = ctk.CTkLabel(card, text="Status wird geprueft ...", font=("Segoe UI", 15, "bold"),
                                      text_color=MUTED)
        self.bd_status.pack(anchor="w", padx=18, pady=(16, 2))
        self.bd_detail = ctk.CTkLabel(card, text="", text_color=MUTED)
        self.bd_detail.pack(anchor="w", padx=18)
        info = ctk.CTkFrame(card, fg_color=BG, corner_radius=8)
        info.pack(fill="x", padx=18, pady=12)
        ctk.CTkLabel(info, text="Adresse", text_color=MUTED).grid(row=0, column=0, padx=14, pady=(10, 0), sticky="w")
        ctk.CTkLabel(info, text=srv["host"], font=("Consolas", 18, "bold"), text_color=AQUA).grid(
            row=1, column=0, padx=14, pady=(0, 10), sticky="w")
        ctk.CTkLabel(info, text="Port", text_color=MUTED).grid(row=0, column=1, padx=40, pady=(10, 0), sticky="w")
        ctk.CTkLabel(info, text=str(srv["port"]), font=("Consolas", 18, "bold"), text_color=AQUA).grid(
            row=1, column=1, padx=40, pady=(0, 10), sticky="w")
        btns = ctk.CTkFrame(card, fg_color="transparent")
        btns.pack(fill="x", padx=18, pady=(0, 16))
        AnimButton(btns, text="Adresse kopieren", width=160, fg_color=GOLD, text_color=BG,
                      hover_color=CREAM, command=self._bd_copy).pack(side="left")
        AnimButton(btns, text="Status pruefen", width=140, fg_color=PANEL_HI, hover_color=HOVER,
                      command=self._bd_check).pack(side="left", padx=8)
        sb = ctk.CTkFrame(p, fg_color="transparent")
        sb.pack(fill="x", padx=28, pady=(4, 2))
        AnimButton(sb, text="Bedrock starten (mit Add-on)", width=220, height=38, fg_color=AQUA, text_color=ON_AQUA,
                      hover_color=CREAM, font=("Segoe UI", 14, "bold"),
                      command=lambda: self._bd_start(False)).pack(side="left", padx=(0, 8))
        AnimButton(sb, text="Direkt auf Legenden Insel", width=200, height=38, fg_color=PANEL_HI,
                      hover_color=HOVER, command=lambda: self._bd_start(True)).pack(side="left")
        self.bd_msg = ctk.CTkLabel(p, text="Installiert das Add-on, schaltet es in deinen Welten ein und startet "
                                           "Minecraft Bedrock (Windows). Das Add-on wirkt in eigenen Welten; auf "
                                           "dem Server laeuft es nicht.", text_color=MUTED, wraplength=640,
                                   justify="left", anchor="w")
        self.bd_msg.pack(fill="x", padx=30, pady=(4, 0))
        ctk.CTkLabel(p, text="So verbindest du dich mit Bedrock", font=("Segoe UI", 15, "bold"),
                     text_color=CREAM).pack(anchor="w", padx=28, pady=(16, 4))
        srow = ctk.CTkFrame(p, fg_color="transparent")
        srow.pack(fill="x", padx=22)
        for i, txt in enumerate(("Minecraft Bedrock starten > Spielen > Server",
                                 "Ganz unten \"Server hinzufuegen\" waehlen",
                                 "Name: Legenden Insel, Adresse und Port wie oben",
                                 "Speichern und auf den Server tippen")):
            srow.grid_columnconfigure(i, weight=1, uniform="steps")
            c = ctk.CTkFrame(srow, fg_color=PANEL, corner_radius=12, border_width=1, border_color=PANEL_HI)
            c.grid(row=0, column=i, sticky="nsew", padx=6)
            ctk.CTkLabel(c, text=str(i + 1), width=28, height=28, corner_radius=14, fg_color=AQUA,
                         text_color=BG, font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
            ctk.CTkLabel(c, text=txt, text_color=CREAM, wraplength=140, justify="left", anchor="w",
                         font=("Segoe UI", 12)).pack(anchor="w", padx=12, pady=(0, 12))
        ctk.CTkLabel(p, text="Hinweis: Das funktioniert nur, wenn auf dem Server das Plugin Geyser laeuft. "
                             "Der Status oben zeigt, ob der Server fuer Bedrock gerade erreichbar ist.",
                     text_color=MUTED, wraplength=640, justify="left").pack(anchor="w", padx=34, pady=(14, 14))
        self.after(600, self._bd_check)

    def _bd_start(self, join):
        self.bd_msg.configure(text="Bedrock wird vorbereitet ...", text_color=MUTED)

        def work():
            try:
                res = bedrock_local.prepare_and_start(join)
            except Exception as e:  # noqa: BLE001
                res = {"started": False, "message": f"Das hat nicht geklappt: {e}"}
                be.append_log(f"[Bedrock] {e!r}")
            self.ui(lambda: self.bd_msg.configure(text=res["message"],
                                                  text_color=AQUA if res.get("started") else CORAL))
        threading.Thread(target=work, daemon=True).start()

    def _bd_copy(self):
        srv = be.BEDROCK_SERVER
        try:
            self.clipboard_clear()
            self.clipboard_append(f"{srv['host']}:{srv['port']}")
            self.set_status("Bedrock-Adresse kopiert.", AQUA)
        except Exception:  # noqa: BLE001
            self.set_status("Kopieren nicht moeglich - bitte die Adresse abtippen.", CORAL)

    def _bd_check(self):
        self.bd_status.configure(text="Status wird geprueft ...", text_color=MUTED)
        self.bd_detail.configure(text="")

        def work():
            try:
                st = be.bedrock_status()
            except Exception:  # noqa: BLE001
                st = {"online": False}
            def show():
                if st.get("online"):
                    self.bd_status.configure(text="Bedrock ist aktiv", text_color="#4ADE80")
                    self.bd_detail.configure(text=f"{st.get('players', 0)} von {st.get('max', 0)} Spielern  |  "
                                                  f"Version {st.get('version', '?')}")
                else:
                    self.bd_status.configure(text="Bedrock ist gerade nicht erreichbar", text_color=CORAL)
                    self.bd_detail.configure(text="Geyser laeuft auf dem Server noch nicht oder Port 19132 (UDP) "
                                                  "ist gesperrt.")
            self.ui(show)
        threading.Thread(target=work, daemon=True).start()

    _TITLE_INFO = {
        "Server": ("Deine Server, Banner und Einladungen", "\u25a3", "#2DD4BF"),
        "Profile": ("Jedes Profil mit eigenen Mods und Einstellungen", "\u25c6", "#8B7CFF"),
        "Mods": ("Modpacks, Mods, Ressourcenpakete und Shader von Modrinth & CurseForge", "\u25a6", "#FFB84D"),
        "Modpacks": ("Fertige Modpacks von Modrinth und CurseForge", "\u2726", "#FF8A4D"),
        "Freunde": ("Freunde, Discord und Einladungen", "\u2665", "#FF6B9A"),
        "Kosmetik": ("Emotes, Capes und Accessoires anprobieren", "\u2605", "#F2B84B"),
        "Shop": ("Bundles und Creator-Sets - alles kostenlos", "\u2756", "#FACC28"),
        "Bedrock": ("Mit der Bedrock-Edition auf die Insel", "\u25c8", "#4ADE80"),
        "Einstellungen": ("Design, Leistung und Launcher", "\u2699", "#58A6FF"),
        "Texturen": ("Mische einzelne Items aus mehreren Resource Packs", "\u25a9", "#F59E0B"),
        "Impressum": ("Quellen, Urheber und rechtliche Hinweise", "\u00a7", "#9AA5B1"),
        "Screenshots": ("Deine Momente aus dem Spiel", "\u25a4", "#4DB6FF"),
        "Skins": ("Gestalte deinen Charakter", "\u263a", "#FF8FB8"),
        "Capes": ("Klassische und eigene Capes", "\u25ac", "#F2B84B"),
    }

    def _title(self, parent, text, inline=False):
        """Einheitlicher Seitenkopf; auch kompakte Ansichten behalten das Seiten-Branding."""
        info = self._TITLE_INFO.get(text)
        if inline:
            f = ctk.CTkFrame(parent, fg_color="transparent")
            f.pack(side="left")
            if info is not None:
                sub, glyph, accent = info
                badge = ctk.CTkFrame(f, width=40, height=40, corner_radius=13, fg_color=accent)
                badge.pack(side="left", padx=(0, 10))
                badge.pack_propagate(False)
                ctk.CTkLabel(badge, text=glyph, font=("Segoe UI Symbol", 18, "bold"),
                             text_color="#FFFFFF").place(relx=0.5, rely=0.5, anchor="center")
                col = ctk.CTkFrame(f, fg_color="transparent")
                col.pack(side="left")
                ctk.CTkLabel(col, text=text, font=("Segoe UI", 20, "bold"), text_color=CREAM,
                             anchor="w").pack(anchor="w")
                ctk.CTkLabel(col, text=sub, font=("Segoe UI", 10), text_color=MUTED,
                             anchor="w").pack(anchor="w", pady=(1, 0))
                return f
            ctk.CTkFrame(f, width=5, height=30, corner_radius=3, fg_color=AQUA).pack(side="left", padx=(0, 12))
            ctk.CTkLabel(f, text=text, font=("Segoe UI", 26, "bold"), text_color=CREAM).pack(side="left")
            return f
        if info is None:
            f = ctk.CTkFrame(parent, fg_color="transparent")
            f.pack(anchor="w", padx=28, pady=(22, 2))
            ctk.CTkFrame(f, width=5, height=30, corner_radius=3, fg_color=AQUA).pack(side="left", padx=(0, 12))
            ctk.CTkLabel(f, text=text, font=("Segoe UI", 26, "bold"), text_color=CREAM).pack(side="left")
            return f
        sub, glyph, accent = info
        H = 84
        cv = tk.Canvas(parent, height=H, bg=BG, highlightthickness=0, bd=0)
        cv.pack(fill="x", padx=22, pady=(18, 6))
        st = {"w": 0, "job": None}

        def draw(w):
            st["w"] = w
            img = ui_anim.render_banner(w, H, accent, PANEL, BG)
            cv._img = ImageTk.PhotoImage(img)
            cv.delete("all")
            cv.create_image(0, 0, anchor="nw", image=cv._img)
            cv.create_oval(18, 16, 70, 68, fill=accent, outline="")
            cv.create_text(44, 42, text=glyph, fill="#FFFFFF", font=("Segoe UI", 20, "bold"))
            cv.create_text(88, 33, text=text, anchor="w", fill="#FFFFFF", font=("Segoe UI", 24, "bold"))
            cv.create_text(90, 62, text=sub, anchor="w", fill="#DDE6F5", font=("Segoe UI", 11))
            chip_x = max(18, w - 204)
            cv.create_rectangle(chip_x, 17, w - 18, 67, fill=PANEL, outline=accent, width=1)
            cv.create_polygon((chip_x + 16, 29, chip_x + 23, 42, chip_x + 16, 55, chip_x + 9, 42),
                              fill=accent, outline="")
            cv.create_text(chip_x + 34, 34, text="LEGENDEN INSEL", anchor="w", fill="#FFFFFF",
                           font=("Segoe UI", 9, "bold"))
            cv.create_text(chip_x + 34, 52, text="MINECRAFT CLIENT", anchor="w", fill="#C5D1E4",
                           font=("Segoe UI", 8, "bold"))

        def on_size(e):
            w = e.width if isinstance(e.width, int) else 0
            if w < 200 or abs(w - st["w"]) < 8:
                return
            if st["job"] is not None:
                try:
                    cv.after_cancel(st["job"])
                except Exception:  # noqa: BLE001
                    pass
            st["job"] = cv.after(70, lambda: draw(w))

        draw(1000)
        cv.bind("<Configure>", on_size)
        return cv

    def _section(self, parent, title, hint=""):
        """Karte mit Titel fuer eine Gruppe von Einstellungen."""
        border = ui_anim.lerp_color(PANEL_HI, AQUA, 0.12)
        card = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16, border_width=1, border_color=border)
        card.pack(fill="x", padx=24, pady=9)
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(anchor="w", padx=20, pady=(15, 2))
        ctk.CTkFrame(head, width=4, height=20, corner_radius=2, fg_color=AQUA).pack(side="left", padx=(0, 9))
        ctk.CTkLabel(head, text=title, text_color=CREAM, font=("Segoe UI", 15, "bold")).pack(side="left")
        if hint:
            ctk.CTkLabel(card, text=hint, text_color=MUTED, wraplength=680, justify="left", anchor="w").pack(
                anchor="w", padx=20, pady=(0, 4))
        ctk.CTkFrame(card, height=1, fg_color=PANEL_HI).pack(fill="x", padx=20, pady=(8, 0))
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=(10, 15))
        return inner

    def _label(self, parent, text):
        ctk.CTkLabel(parent, text=text, text_color=CREAM, font=("Segoe UI", 14, "bold")).pack(
            anchor="w", pady=(8, 0))

    # ------------------------------------------------------------- Texturen-Mischer
    def _tex_dir(self) -> Path:
        d = be.profile_dir(self.cfg.profile) / "resourcepacks"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _build_tex(self):
        p = self._page("tex")
        self._title(p, "Texturen")
        self.tx_packs: list = []
        self.tx_cov: dict = {}
        self.tx_sel: dict = {}
        self.tx_cat = texmix.CATEGORIES[0]
        self.tx_refs: list = []
        self.tx_auto = True
        try:
            self.tx_sel = json.loads((be.data_dir() / "texmix.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.tx_sel = {}
        bar = ctk.CTkFrame(p, fg_color=PANEL, corner_radius=14, border_width=1, border_color=PANEL_HI)
        bar.pack(fill="x", padx=28, pady=(0, 8))
        self.tx_info = ctk.CTkLabel(bar, text="", text_color=MUTED, wraplength=420, justify="left", anchor="w")
        self.tx_info.pack(side="left", padx=14, pady=12)
        AnimButton(bar, text="Mix bauen", width=110, fg_color=GOLD, text_color="#1A1204", hover_color="#FFD27A",
                   command=self._tex_build).pack(side="right", padx=(6, 12))
        AnimButton(bar, text="Neu einlesen", width=110, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._tex_scan).pack(side="right", padx=6)
        AnimButton(bar, text="+ Pack hinzufuegen", width=150, fg_color=AQUA, text_color=ON_AQUA, hover_color=HOVER,
                   command=self._tex_add).pack(side="right", padx=6)
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=28, pady=(0, 6))
        ctk.CTkLabel(row, text="Bereich", text_color=CREAM).pack(side="left")
        ctk.CTkOptionMenu(row, values=texmix.CATEGORIES, width=220, fg_color=PANEL_HI, button_color=HOVER,
                          command=self._tex_set_cat).pack(side="left", padx=8)
        self.tx_all_menu = ctk.CTkOptionMenu(row, values=["(kein Pack)"], width=200, fg_color=PANEL_HI,
                                             button_color=HOVER)
        self.tx_all_menu.pack(side="right")
        AnimButton(row, text="Alles in diesem Bereich aus:", width=210, height=30, fg_color=PANEL_HI,
                   hover_color=HOVER, command=self._tex_all).pack(side="right", padx=8)
        self.tx_box = ctk.CTkScrollableFrame(p, fg_color="transparent")
        self.tx_box.pack(fill="both", expand=True, padx=22, pady=(0, 4))
        self.tx_msg = ctk.CTkLabel(p, text="", text_color=MUTED, anchor="w", wraplength=760, justify="left")
        self.tx_msg.pack(fill="x", padx=30, pady=(0, 10))
        self._tex_scan()

    def _tex_scan(self):
        for pk in self.tx_packs:
            try:
                pk.close()
            except Exception:  # noqa: BLE001
                pass
        self.tx_packs = []
        for path in texmix.scan_folder(self._tex_dir()):
            try:
                self.tx_packs.append(texmix.Pack(path))
            except (OSError, zipfile.BadZipFile):
                continue
        self.tx_cov = texmix.coverage(self.tx_packs)
        names = [pk.name for pk in self.tx_packs]
        self.tx_all_menu.configure(values=names or ["(kein Pack)"])
        self.tx_all_menu.set(names[0] if names else "(kein Pack)")
        self.tx_sel = {k: v for k, v in self.tx_sel.items() if v in names}
        self.tx_info.configure(text=(f"{len(names)} Resource Pack(s) gefunden im Ordner 'resourcepacks'. Waehle pro Item, "
                                     "aus welchem Pack es kommen soll." if names else
                                     "Noch keine Packs. Lege .zip-Packs in den Ordner 'resourcepacks' oder nutze "
                                     "'+ Pack hinzufuegen'."))
        self._tex_render()

    def _tex_add(self):
        try:
            from tkinter import filedialog
            files = filedialog.askopenfilenames(title="Resource Packs waehlen", parent=self,
                                                filetypes=[("Resource Pack", "*.zip")])
        except Exception:  # noqa: BLE001
            return
        for f in files:
            try:
                shutil.copyfile(f, self._tex_dir() / Path(f).name)
            except OSError as e:
                self.tx_msg.configure(text=f"Konnte nicht kopieren: {e}", text_color=CORAL)
        self._tex_scan()

    def _tex_set_cat(self, c):
        self.tx_cat = c
        self._tex_render()

    def _tex_thumb(self, pack, item):
        key = (pack.name, item["id"])
        cache = getattr(self, "_tx_thumbs", None)
        if cache is None:
            cache = self._tx_thumbs = {}
        if key in cache:
            return cache[key]
        img = None
        try:
            raw = texmix.thumbnail_bytes(pack, item)
            if raw:
                im = Image.open(io.BytesIO(raw)).convert("RGBA")
                if im.height > im.width * 2:                      # animierte Streifen: erstes Bild
                    im = im.crop((0, 0, im.width, im.width))
                im.thumbnail((256, 256))
                scale = max(1, 40 // max(1, max(im.size)))
                im = im.resize((min(40, im.width * scale), min(40, im.height * scale)), Image.NEAREST)
                img = ctk.CTkImage(light_image=im, dark_image=im, size=im.size)
        except Exception:  # noqa: BLE001
            img = None
        cache[key] = img
        return img

    def _tex_render(self):
        for w in self.tx_box.winfo_children():
            w.destroy()
        self.tx_refs = []
        shown = 0
        for item in (i for i in texmix.ITEMS if i["cat"] == self.tx_cat):
            have = [pk for pk in self.tx_packs if pk.name in self.tx_cov.get(item["id"], [])]
            if not have:
                continue
            shown += 1
            sel = self.tx_sel.get(item["id"])
            card = ctk.CTkFrame(self.tx_box, fg_color=PANEL, corner_radius=12, border_width=1,
                                border_color=AQUA if sel else PANEL_HI)
            card.pack(fill="x", padx=6, pady=4)
            ctk.CTkLabel(card, text=item["label"], text_color=CREAM, font=("Segoe UI", 13, "bold"), width=190,
                         anchor="w").pack(side="left", padx=(14, 6), pady=8)
            opts = ctk.CTkFrame(card, fg_color="transparent")
            opts.pack(side="left", fill="x", expand=True, padx=4)
            for pk in have:
                th = self._tex_thumb(pk, item)
                if th is not None:
                    self.tx_refs.append(th)
                on = sel == pk.name
                AnimButton(opts, text=pk.name[:18], image=th, compound="left", height=44, corner_radius=10,
                           fg_color=AQUA if on else PANEL_HI, hover_color=HOVER,
                           text_color="#FFFFFF", font=("Segoe UI", 11),
                           command=lambda i=item["id"], n=pk.name: self._tex_pick(i, n)).pack(side="left", padx=3)
            AnimButton(card, text="Keins", width=60, height=30, fg_color=PANEL_HI if sel else CORAL, hover_color=HOVER,
                       command=lambda i=item["id"]: self._tex_pick(i, None)).pack(side="right", padx=10)
        if not shown:
            ctk.CTkLabel(self.tx_box, text="In deinen Packs gibt es in diesem Bereich nichts zu waehlen.",
                         text_color=MUTED).pack(pady=24)
        n = len(self.tx_sel)
        self.tx_msg.configure(text=f"{n} Item(s) ausgewaehlt. 'Mix bauen' erzeugt daraus dein Pack.", text_color=MUTED)

    def _tex_pick(self, item_id, pack_name):
        if pack_name is None:
            self.tx_sel.pop(item_id, None)
        else:
            self.tx_sel[item_id] = pack_name
        self._tex_save()
        self._tex_render()

    def _tex_all(self):
        name = self.tx_all_menu.get()
        for item in texmix.ITEMS:
            if item["cat"] == self.tx_cat and name in self.tx_cov.get(item["id"], []):
                self.tx_sel[item["id"]] = name
        self._tex_save()
        self._tex_render()

    def _tex_save(self):
        try:
            (be.data_dir() / "texmix.json").write_text(json.dumps(self.tx_sel), encoding="utf-8")
        except OSError:
            pass

    def _tex_build(self):
        if not self.tx_sel:
            self.tx_msg.configure(text="Waehle zuerst mindestens ein Item aus.", text_color=CORAL)
            return
        dest = self._tex_dir() / texmix.MIX_NAME
        try:
            r = texmix.build_mix(self.tx_sel, self.tx_packs, dest)
            on = texmix.activate_in_options(be.profile_dir(self.cfg.profile) / "options.txt")
        except (OSError, zipfile.BadZipFile, ValueError) as e:
            self.tx_msg.configure(text=f"Fehler beim Bauen: {e}", text_color=CORAL)
            return
        note = ("Es ist schon fuer das Spiel eingeschaltet." if on else
                "Schalte es im Spiel unter Optionen > Ressourcenpakete ein (ganz nach oben).")
        self.tx_msg.configure(text=f"Fertig: {r['items']} Items, {r['files']} Dateien -> '{texmix.MIX_NAME}'. {note}",
                              text_color=AQUA)

    def _build_legal(self):
        outer = self._page("legal")
        p = ctk.CTkScrollableFrame(outer, fg_color=BG)
        p.pack(fill="both", expand=True)
        self._title(p, "Impressum")
        s = self._section(p, "Anbieter", "Angaben zum Betreiber dieses Clients.")
        filled = {k: v for k, v in legal.OPERATOR.items() if v}
        if filled:
            for k, v in filled.items():
                ctk.CTkLabel(s, text=f"{k}: {v}", text_color=CREAM, anchor="w", justify="left").pack(anchor="w")
        else:
            ctk.CTkLabel(s, text=legal.OPERATOR_HINT, text_color=MUTED, wraplength=640, justify="left",
                         anchor="w").pack(anchor="w")
        for title, text in legal.CREDITS:
            card = self._section(p, title)
            ctk.CTkLabel(card, text=text, text_color=CREAM, wraplength=640, justify="left", anchor="w").pack(anchor="w")
        ctk.CTkFrame(p, height=16, fg_color="transparent").pack()

    def _build_settings(self):
        outer = self._page("settings")
        self._title(outer, "Einstellungen")
        self.settings_tabs = ctk.CTkSegmentedButton(
            outer, values=["Design", "Leistung", "Discord", "Erweitert", "Dateien"],
            selected_color=PANEL_HI, selected_hover_color=HOVER, unselected_color=BG,
            unselected_hover_color=PANEL_HI, text_color=CREAM, command=self._settings_tab)
        self.settings_tabs.pack(fill="x", padx=24, pady=(0, 8))
        self.settings_content = ctk.CTkFrame(outer, fg_color="transparent")
        self.settings_content.pack(fill="both", expand=True)
        self.settings_pages = {
            key: ctk.CTkScrollableFrame(self.settings_content, fg_color=BG)
            for key in ("Design", "Leistung", "Discord", "Erweitert", "Dateien")
        }

        # ---- Design
        p = self.settings_pages["Design"]
        s = self._section(p, "Farbschema", "Wähle die Grundstimmung für den Launcher.")
        self.theme_tiles: dict[str, ctk.CTkFrame] = {}
        grid = ctk.CTkFrame(s, fg_color="transparent")
        grid.pack(anchor="w", pady=(2, 8))
        for i, (key, t) in enumerate(THEMES.items()):
            tile = ctk.CTkFrame(grid, width=196, height=64, corner_radius=12, fg_color=t["PANEL"],
                                border_width=2, border_color=AQUA if key == self.cfg.theme else t["PANEL_HI"])
            tile.grid(row=i // 3, column=i % 3, padx=5, pady=5)
            tile.grid_propagate(False)
            ctk.CTkLabel(tile, text=t["name"], text_color=t["CREAM"], font=("Segoe UI", 12, "bold"),
                         anchor="w").place(x=12, y=8)
            for j, col in enumerate((t["BG"], t["AQUA"], t["GOLD"], t["PANEL_HI"])):
                ctk.CTkFrame(tile, width=22, height=14, corner_radius=5, fg_color=col, border_width=1,
                             border_color=t["MUTED"]).place(x=12 + j * 28, y=38)
            for w in [tile, *tile.winfo_children()]:
                w.bind("<Button-1>", lambda _e, k=key: self._pick_theme_tile(k))
            self.theme_tiles[key] = tile

        s = self._section(p, "Akzentfarben", "Passe die Highlights an dein Farbschema an.")
        self._label(s, "Schnellwahl")
        sw = ctk.CTkFrame(s, fg_color="transparent")
        sw.pack(anchor="w", pady=(3, 6))
        for i, col in enumerate(("#00B8E6", "#4F8DFF", "#9B5CFF", "#8B5CF6", "#EC4899", "#10B981", "#059669",
                                 "#14B8A6", "#F97316", "#F59E0B", "#EF4444", "#F43F5E", "#6366F1", "#64748B")):
            AnimButton(sw, text="", width=32, height=32, corner_radius=9, fg_color=col, hover_color=col,
                       command=lambda c=col: self._quick_accent(c)).grid(row=i // 7, column=i % 7, padx=3,
                                                                         pady=3)
        self._label(s, "Eigene Farben")
        crow = ctk.CTkFrame(s, fg_color="transparent")
        crow.pack(anchor="w", pady=(3, 2))
        self.accent_entry = ctk.CTkEntry(crow, width=110, placeholder_text="#2DE2E6", fg_color=BG,
                                         border_color=PANEL_HI)
        self.accent_entry.insert(0, self.cfg.accent)
        self.accent_entry.pack(side="left", padx=(0, 6))
        AnimButton(crow, text="Hauptfarbe", width=120, fg_color=PANEL_HI, hover_color=HOVER,
                   command=lambda: self._pick_color(self.accent_entry)).pack(side="left", padx=(0, 14))
        self.accent2_entry = ctk.CTkEntry(crow, width=110, placeholder_text="#F2B84B", fg_color=BG,
                                          border_color=PANEL_HI)
        self.accent2_entry.insert(0, self.cfg.accent2)
        self.accent2_entry.pack(side="left", padx=(0, 6))
        AnimButton(crow, text="Zweitfarbe", width=120, fg_color=PANEL_HI, hover_color=HOVER,
                   command=lambda: self._pick_color(self.accent2_entry)).pack(side="left")
        brow = ctk.CTkFrame(s, fg_color="transparent")
        brow.pack(anchor="w", pady=(8, 0))
        AnimButton(brow, text="Farben speichern", width=150, fg_color=AQUA, text_color=ON_AQUA,
                   hover_color=CREAM, command=self._save_colors).pack(side="left", padx=(0, 8))
        AnimButton(brow, text="Zurücksetzen", width=140, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._reset_colors).pack(side="left", padx=(0, 8))
        AnimButton(brow, text="Neu starten", width=130, fg_color=GOLD, text_color=BG,
                   hover_color=CREAM, command=self._restart).pack(side="left")

        s = self._section(p, "Bewegung", "Schalte visuelle Effekte unabhängig von den Spieloptionen.")
        self.var_anim = ctk.BooleanVar(value=self.cfg.animations)
        ctk.CTkSwitch(s, text="Launcher-Animationen", variable=self.var_anim,
                      progress_color=AQUA, text_color=CREAM, command=self._save_cid).pack(anchor="w", pady=4)
        self.mascot_var = ctk.BooleanVar(value=self.cfg.mascot_visible)
        ctk.CTkSwitch(s, text="Kleinen Buddy anzeigen", variable=self.mascot_var,
                      progress_color=AQUA, text_color=CREAM, command=self._toggle_mascot).pack(anchor="w", pady=4)

        # ---- Spiel und Leistung
        p = self.settings_pages["Leistung"]
        s = self._section(p, "Beim Start", "Wichtige Aktionen erscheinen weiter auf der Startseite.")
        self.var_min = ctk.BooleanVar(value=self.cfg.minimize_on_launch)
        ctk.CTkSwitch(s, text="Launcher beim Spielstart verkleinern", variable=self.var_min,
                      progress_color=AQUA, text_color=CREAM, command=self._save_cid).pack(anchor="w", pady=4)
        self._label(s, "Zusätzliche Java-Argumente")
        self.java_entry = ctk.CTkEntry(s, width=460, fg_color=BG, border_color=PANEL_HI,
                                       placeholder_text="z. B. -XX:+UseZGC")
        self.java_entry.insert(0, self.cfg.java_args)
        self.java_entry.pack(anchor="w", pady=(4, 6))
        AnimButton(s, text="Speichern", width=140, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._save_cid).pack(anchor="w", pady=(2, 0))
        s = self._section(p, "Updates", "Mod-Updates lassen sich getrennt vom Client-Start steuern.")
        self.var_check = ctk.BooleanVar(value=self.cfg.mod_check_hours > 0)
        self.var_autoup = ctk.BooleanVar(value=self.cfg.auto_update)
        ctk.CTkSwitch(s, text="Updates automatisch suchen und installieren", variable=self.var_autoup,
                      progress_color=AQUA, text_color=CREAM, command=self._save_cid).pack(anchor="w", pady=4)
        ctk.CTkSwitch(s, text="Mod-Updates höchstens alle 24 Stunden prüfen", variable=self.var_check,
                      progress_color=AQUA, text_color=CREAM, command=self._save_cid).pack(anchor="w", pady=4)

        # ---- Discord
        p = self.settings_pages["Discord"]
        s = self._section(p, "Discord-Verbindung", "Status und Einladungslink für deine Freunde.")
        self.dc_sw_var = ctk.BooleanVar(value=self.cfg.discord_presence)
        ctk.CTkSwitch(s, text="Status in Discord anzeigen", variable=self.dc_sw_var,
                      progress_color=AQUA, text_color=CREAM, command=self._save_cid).pack(anchor="w", pady=4)
        self._label(s, "Eigener Discord-Einladungslink")
        self.dc_inv = ctk.CTkEntry(s, width=460, fg_color=BG, border_color=PANEL_HI)
        self.dc_inv.insert(0, self.cfg.discord_invite)
        self.dc_inv.pack(anchor="w", pady=(4, 6))
        AnimButton(s, text="Speichern", width=140, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._save_cid).pack(anchor="w", pady=(2, 0))

        # ---- Fortgeschrittene Einstellungen
        p = self.settings_pages["Erweitert"]
        s = self._section(p, "Entwickleroptionen", "Nur ändern, wenn du weißt, wofür du diese Kennungen brauchst.")
        self._label(s, "Eigene Azure Client-ID")
        self.cid = ctk.CTkEntry(s, width=460, fg_color=BG, border_color=PANEL_HI)
        self.cid.insert(0, self.cfg.client_id)
        self.cid.pack(anchor="w", pady=(4, 6))
        self._label(s, "CurseForge-Schlüssel")
        self.cf_key = ctk.CTkEntry(s, width=460, show="*", fg_color=BG, border_color=PANEL_HI)
        self.cf_key.insert(0, self.cfg.cf_key)
        self.cf_key.pack(anchor="w", pady=(4, 6))
        self._label(s, "Eigene Discord-Anwendungs-ID")
        self.dc_id = ctk.CTkEntry(s, width=460, fg_color=BG, border_color=PANEL_HI)
        self.dc_id.insert(0, self.cfg.discord_app_id)
        self.dc_id.pack(anchor="w", pady=(4, 6))
        AnimButton(s, text="Speichern", width=140, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._save_cid).pack(anchor="w", pady=(2, 0))
        s = self._section(p, "Analyse & Feedback", "Erstellt einen Diagnose- und Feedbacktext für Support.")
        ar = ctk.CTkFrame(s, fg_color="transparent")
        ar.pack(anchor="w")
        AnimButton(ar, text="Client analysieren", width=180, fg_color=AQUA, text_color=ON_AQUA,
                   hover_color=CREAM, command=self._analyze).pack(side="left", padx=(0, 8))
        AnimButton(ar, text="Feedback geben", width=170, fg_color=GOLD, text_color=BG,
                   hover_color=CREAM, command=self._feedback).pack(side="left")

        # ---- Hilfe und Dateien
        p = self.settings_pages["Dateien"]
        s = self._section(p, "Hilfe & Dateien", "Schneller Zugriff auf Protokoll und Spielordner.")
        hr = ctk.CTkFrame(s, fg_color="transparent")
        hr.pack(anchor="w")
        AnimButton(hr, text="Spielordner öffnen", width=170, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._open_folder).pack(side="left", padx=(0, 8))
        AnimButton(hr, text="Protokoll öffnen", width=170, fg_color=PANEL_HI, hover_color=HOVER,
                   command=self._open_log).pack(side="left", padx=(0, 8))
        AnimButton(hr, text="Fehler melden", width=170, fg_color=AQUA, text_color=ON_AQUA,
                   hover_color=HOVER,
                   command=lambda: self._report_error("Fehler gemeldet (Spiel/Launcher)",
                                                      "Vom Nutzer manuell gemeldet")).pack(side="left")
        self.settings_tabs.set("Design")
        self._settings_tab("Design")

    # ------------------------------------------------------------- Analyse & Feedback
    def _text_window(self, title, text, extra=None):
        """Fenster mit kopierbarem Text und Knopf 'In Zwischenablage'."""
        win = ctk.CTkToplevel(self)
        win.title(title)
        win.geometry("720x560")
        win.configure(fg_color=BG)
        try:
            win.attributes("-topmost", True)
        except Exception:  # noqa: BLE001
            pass
        box = ctk.CTkTextbox(win, fg_color=PANEL, text_color=CREAM, font=("Consolas", 12), wrap="word")
        box.pack(fill="both", expand=True, padx=16, pady=(16, 8))
        box.insert("1.0", text)
        row = ctk.CTkFrame(win, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(0, 14))
        msg = ctk.CTkLabel(row, text="", text_color=AQUA)

        def copy():
            try:
                self.clipboard_clear()
                self.clipboard_append(box.get("1.0", "end").strip())
                msg.configure(text="Kopiert - jetzt im Chat einfuegen.")
            except Exception:  # noqa: BLE001
                msg.configure(text="Kopieren nicht moeglich - Text bitte markieren und Strg+C.", text_color=CORAL)
        AnimButton(row, text="In Zwischenablage kopieren", width=210, fg_color=AQUA, text_color=ON_AQUA,
                      hover_color=CREAM, command=copy).pack(side="left")
        if extra:
            AnimButton(row, text=extra[0], width=190, fg_color=PANEL_HI, hover_color=HOVER,
                          command=lambda: extra[1](box.get("1.0", "end").strip())).pack(side="left", padx=8)
        msg.pack(side="left", padx=8)
        AnimButton(row, text="Schliessen", width=100, fg_color=PANEL_HI, hover_color=HOVER,
                      command=win.destroy).pack(side="right")
        return win

    def _analyze(self):
        self.set_status("Client wird analysiert ...", MUTED)

        def work():
            try:
                text = diagnose.report_text(diagnose.analyze(self.cfg))
            except Exception as e:  # noqa: BLE001
                text = f"Die Analyse selbst ist fehlgeschlagen: {e!r}"
                be.append_log(f"[Analyse] {e!r}")

            def show():
                self.set_status("Analyse fertig.", AQUA)
                self._text_window("Client-Analyse", text,
                                  ("Als GitHub-Meldung", lambda t: be.open_report("Analyse", t[:2000], "")))
            self.ui(show)
        threading.Thread(target=work, daemon=True).start()

    def _feedback(self):
        win = ctk.CTkToplevel(self)
        win.title("Feedback")
        win.geometry("560x440")
        win.configure(fg_color=BG)
        ctk.CTkLabel(win, text="Was sollen wir wissen?", font=("Georgia", 20, "bold"), text_color=GOLD).pack(
            anchor="w", padx=20, pady=(18, 6))
        kind = ctk.CTkOptionMenu(win, values=list(diagnose.FEEDBACK_KINDS), width=260, fg_color=PANEL_HI,
                                 button_color=HOVER)
        kind.pack(anchor="w", padx=20)
        box = ctk.CTkTextbox(win, fg_color=PANEL, text_color=CREAM, height=190, wrap="word")
        box.pack(fill="x", padx=20, pady=10)
        attach = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(win, text="Analyse des Clients anhaengen", variable=attach, progress_color=AQUA,
                      text_color=CREAM).pack(anchor="w", padx=20)
        msg = ctk.CTkLabel(win, text="", text_color=AQUA)

        def make():
            analysis = ""
            if attach.get():
                try:
                    analysis = diagnose.report_text(diagnose.analyze(self.cfg))
                except Exception:  # noqa: BLE001
                    analysis = ""
            return diagnose.feedback_text(kind.get(), box.get("1.0", "end"), analysis)

        def copy():
            try:
                self.clipboard_clear()
                self.clipboard_append(make())
                msg.configure(text="Kopiert - jetzt im Chat einfuegen.", text_color=AQUA)
            except Exception:  # noqa: BLE001
                msg.configure(text="Kopieren nicht moeglich.", text_color=CORAL)

        def issue():
            be.open_report("Feedback", make()[:3000], "")
            msg.configure(text="Browser geoeffnet - dort auf 'Submit new issue' klicken.", text_color=AQUA)

        row = ctk.CTkFrame(win, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=12)
        AnimButton(row, text="Kopieren (fuer Claude)", width=190, fg_color=AQUA, text_color=ON_AQUA,
                      hover_color=CREAM, command=copy).pack(side="left")
        AnimButton(row, text="Als GitHub-Meldung", width=170, fg_color=PANEL_HI, hover_color=HOVER,
                      command=issue).pack(side="left", padx=8)
        AnimButton(row, text="Schliessen", width=90, fg_color=PANEL_HI, hover_color=HOVER,
                      command=win.destroy).pack(side="right")
        msg.pack(anchor="w", padx=20)

    def _settings_tab(self, value):
        for frame in self.settings_pages.values():
            frame.pack_forget()
        page = self.settings_pages.get(value, self.settings_pages["Design"])
        page.pack(fill="both", expand=True)

    def _pick_color(self, entry):
        try:
            from tkinter import colorchooser
            rgb, hexval = colorchooser.askcolor(color=entry.get() or None, parent=self)
        except Exception:  # noqa: BLE001
            return
        if hexval:
            entry.delete(0, "end")
            entry.insert(0, hexval)

    def _save_colors(self):
        import re
        vals = []
        for e in (self.accent_entry, self.accent2_entry):
            v = e.get().strip()
            if v and not re.fullmatch(r"#[0-9a-fA-F]{6}", v):
                self.set_status("Farben bitte als #RRGGBB eintragen, z. B. #2DE2E6.", CORAL)
                return
            vals.append(v)
        self.cfg.accent, self.cfg.accent2 = vals
        self.cfg.save()
        self.set_status("Farben gespeichert - mit 'Launcher neu starten' ansehen.", AQUA)

    def _quick_accent(self, col):
        self.accent_entry.delete(0, "end")
        self.accent_entry.insert(0, col)
        self._save_colors()

    def _reset_colors(self):
        for e in (self.accent_entry, self.accent2_entry):
            e.delete(0, "end")
        self.cfg.accent = self.cfg.accent2 = ""
        self.cfg.save()
        self.set_status("Eigene Farben entfernt - gilt nach einem Neustart.", AQUA)

    def _restart(self):
        if self.busy:
            self.set_status("Waehrend des Spielstarts ist ein Neustart nicht moeglich.", CORAL)
            return
        try:
            be.restart_launcher()
        except Exception as e:  # noqa: BLE001
            self.set_status(f"Neustart nicht moeglich: {e}", CORAL)
            return
        self.after(200, self.destroy)

    # ------------------------------------------------------------- Aktionen
    def show(self, key: str):
        changed = key != getattr(self, "page", None)
        for k, f in self.pages.items():
            f.grid() if k == key else f.grid_remove()
        if changed and self.cfg.animations and key in self.pages:
            slide_in(self.pages[key])
        for k, b in self.nav.items():
            b.set_selected(k == key)
        if key in getattr(self, "nav_titles", {}):
            self.top_title.configure(text=self.nav_titles[key].upper())
        self.page = key

    def _set_mod(self, slug, var):
        self.cfg.mods[slug] = bool(var.get())
        self.cfg.save()

    def _pick_theme_tile(self, key):
        for k, tile in self.theme_tiles.items():
            tile.configure(border_color=AQUA if k == key else THEMES[k]["PANEL_HI"])
        self._set_theme(key)

    def _set_theme(self, key):
        self.cfg.theme = key
        self.cfg.save()
        self.set_status("Farbschema gespeichert - gilt nach dem naechsten Start des Launchers.", AQUA)

    def _set_ram(self, v):
        self.cfg.ram_gb = int(v)
        self.ram_label.configure(text=f"{self.cfg.ram_gb} GB (von {be.total_ram_gb()} GB im Rechner)")
        self.cfg.save()
        self._update_chips()

    def _save_cid(self):
        self.cfg.client_id = self.cid.get().strip()
        self.cfg.cf_key = self.cf_key.get().strip()
        self.cfg.discord_app_id = self.dc_id.get().strip()
        inv = self.dc_inv.get().strip()
        if inv and not be.valid_invite(inv):
            self.set_status("Einladungslink muss mit https://discord.gg/ beginnen - nicht gespeichert.", CORAL)
            inv = self.cfg.discord_invite
        self.cfg.discord_invite = inv
        self.cfg.discord_presence = bool(self.dc_sw_var.get())
        self.cfg.animations = bool(self.var_anim.get())
        self.cfg.mod_check_hours = 24 if self.var_check.get() else 0
        self.cfg.minimize_on_launch = bool(self.var_min.get())
        self.cfg.auto_update = bool(self.var_autoup.get())
        self.cfg.java_args = self.java_entry.get().strip()
        self.cfg.save()
        self.set_status("Einstellungen gespeichert.", AQUA)

    def _open_folder(self):
        be.open_path(str(be.profile_dir(self.cfg.profile)))

    def _open_log(self):
        if not be.log_path().exists():
            be.reset_log()
        be.open_path(str(be.log_path()))

    # ------------------------------------------------------------- Absturz-Analyse
    def _show_crash(self, summary: dict, code):
        win = ctk.CTkToplevel(self)
        win.title("Minecraft ist abgestuerzt")
        win.geometry("580x640")
        win.configure(fg_color=BG)
        try:
            win.attributes("-topmost", True)
        except Exception:  # noqa: BLE001
            pass
        ctk.CTkLabel(win, text="Das Spiel ist abgestuerzt", font=("Georgia", 22, "bold"), text_color=CORAL).pack(
            anchor="w", padx=22, pady=(18, 0))
        ctk.CTkLabel(win, text=f"Beendet mit Code {code}. Das habe ich herausgefunden:", text_color=MUTED).pack(
            anchor="w", padx=22, pady=(2, 8))
        body = ctk.CTkScrollableFrame(win, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=12)
        suspects = summary.get("suspects", [])
        if suspects:
            ctk.CTkLabel(body, text="MOGLICHER VERURSACHER", text_color=MUTED, font=("Segoe UI", 10, "bold")).pack(
                anchor="w", padx=10, pady=(4, 0))
            for sus in suspects:
                box = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=10, border_width=2, border_color=CORAL)
                box.pack(fill="x", padx=10, pady=5)
                ctk.CTkLabel(box, text=f"Mod: {sus['name']}", font=("Segoe UI", 15, "bold"), text_color=CORAL,
                             anchor="w").pack(fill="x", padx=14, pady=(10, 0))
                ctk.CTkLabel(box, text=sus["reason"] + (f"  (Datei: {sus['file']})" if sus.get("file") else ""),
                             text_color=CREAM, anchor="w", justify="left", wraplength=480).pack(fill="x", padx=14,
                                                                                                pady=(2, 10))
        ctk.CTkLabel(body, text="URSACHE", text_color=MUTED, font=("Segoe UI", 10, "bold")).pack(
            anchor="w", padx=10, pady=(8, 0))
        for f in summary.get("findings", []):
            box = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=10)
            box.pack(fill="x", padx=10, pady=5)
            ctk.CTkLabel(box, text=f["title"], font=("Segoe UI", 14, "bold"), text_color=GOLD, anchor="w").pack(
                fill="x", padx=14, pady=(10, 0))
            ctk.CTkLabel(box, text=f["advice"], text_color=CREAM, anchor="w", justify="left",
                         wraplength=480).pack(fill="x", padx=14, pady=(2, 10))
        self.crash_msg = ctk.CTkLabel(win, text="", text_color=AQUA, wraplength=520, justify="left", anchor="w")
        self.crash_msg.pack(fill="x", padx=22, pady=(6, 0))
        fixable = bool(summary.get("fixes") or suspects)

        def fix_and_restart():
            msgs = be.apply_fixes(self.cfg, summary.get("fixes", []), suspects)
            self.crash_msg.configure(text="\n".join(msgs))
            self._refresh_profile_widgets()
            win.after(1800, lambda: (win.destroy(), self.on_play()))

        row = ctk.CTkFrame(win, fg_color="transparent")
        row.pack(fill="x", padx=22, pady=(10, 4))
        if fixable:
            AnimButton(row, text="Fehler beheben und neu starten", height=36, fg_color=AQUA, text_color=ON_AQUA,
                       hover_color=HOVER, command=fix_and_restart).pack(side="left", fill="x", expand=True)
        AnimButton(row, text="Nochmal starten", height=36, width=140, fg_color=GOLD, text_color=BG, hover_color=CREAM,
                   command=lambda: (win.destroy(), self.on_play())).pack(side="left", padx=(8, 0))
        row2 = ctk.CTkFrame(win, fg_color="transparent")
        row2.pack(fill="x", padx=22, pady=(4, 14))
        AnimButton(row2, text="Protokoll", width=100, fg_color=PANEL_HI, hover_color=HOVER,
                   command=lambda: be.open_path(str(be.log_path()))).pack(side="left")
        if summary.get("report"):
            AnimButton(row2, text="Absturzbericht", width=120, fg_color=PANEL_HI, hover_color=HOVER,
                       command=lambda: be.open_path(summary["report"])).pack(side="left", padx=6)
        AnimButton(row2, text="Melden", width=90, fg_color=PANEL_HI, hover_color=HOVER,
                   command=lambda: self._report_error(
                       "Spiel abgestuerzt (Code %s)" % code,
                       "\n".join([f"Verdaechtig: {x['name']}" for x in suspects]
                                  + [f["title"] for f in summary.get("findings", [])]) or f"Code {code}")
                   ).pack(side="left")
        AnimButton(row2, text="Schliessen", width=100, fg_color=PANEL_HI, hover_color=HOVER,
                   command=win.destroy).pack(side="right")

    def _offer_report(self, kind: str, detail: str):
        try:
            self.report_btn.destroy()
        except Exception:  # noqa: BLE001
            pass
        self.report_btn = AnimButton(self, text="Fehler melden", width=130, height=28, fg_color=AQUA,
                                        text_color=BG, hover_color=CREAM,
                                        command=lambda: self._report_error(kind, detail))
        self.report_btn.place(relx=0.5, rely=1.0, anchor="s", y=-70)

    def _report_error(self, kind: str, detail: str):
        try:
            text = be.log_path().read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        be.open_report(kind, detail, text)
        self.set_status("Bericht im Browser geoeffnet - dort nur noch auf 'Submit new issue' klicken.", AQUA)

    # ------------------------------------------------------------- Auto-Update
    def _check_update(self):
        """Sucht im Hintergrund nach Updates - beim Start und danach alle 20 Minuten, solange der Launcher offen ist."""
        self.after(20 * 60 * 1000, self._check_update)
        if getattr(self, "update_bar", None) is not None and self.update_bar.winfo_exists():
            return

        def work():
            info = be.check_update()
            if info:
                self.ui(lambda: self._offer_update(info))
        threading.Thread(target=work, daemon=True).start()

    def _offer_update(self, info: dict):
        bar = ctk.CTkFrame(self, fg_color=GOLD, corner_radius=10)
        bar.place(relx=0.5, y=8, anchor="n")
        self.update_bar = bar
        ctk.CTkLabel(bar, text=f"Update verfuegbar (Build {info['build']})", text_color=BG,
                     font=("Segoe UI", 13, "bold")).pack(side="left", padx=(14, 8), pady=8)
        AnimButton(bar, text="Jetzt aktualisieren", width=140, height=28, fg_color=BG, text_color=GOLD,
                      hover_color=PANEL_HI, command=lambda: self._do_update(info)).pack(side="left", padx=4)
        AnimButton(bar, text="Spaeter", width=70, height=28, fg_color="transparent", text_color=BG,
                      hover_color=CREAM, command=lambda: (setattr(self, "_auto_cancel", True), bar.destroy())
                      ).pack(side="left", padx=(0, 10))
        if self.cfg.auto_update and not self.busy:      # selbst installieren, wenn der Spieler nicht dazwischenfunkt
            self._auto_cancel = False
            self.set_status(f"Update (Build {info['build']}) wird in 8 Sekunden automatisch installiert ...", AQUA)
            self.after(8000, lambda: self._auto_update(info))

    def _auto_update(self, info: dict):
        if getattr(self, "_auto_cancel", False) or self.busy or not self.cfg.auto_update:
            return                                       # Spiel laeuft oder Spieler hat 'Spaeter' gedrueckt
        self._do_update(info)

    def _do_update(self, info: dict):
        try:
            self.update_bar.destroy()
        except Exception:  # noqa: BLE001
            pass
        self.set_status("Update wird geladen ...", AQUA)

        def work():
            try:
                restart = be.apply_update(info, lambda v: self.ui(lambda: self.bar.set(v)))
            except Exception as e:  # noqa: BLE001
                msg = f"Update fehlgeschlagen: {be.explain_error(e)}"
                be.append_log(msg)
                self.ui(lambda: self.set_status(msg, CORAL))
                return
            if restart:
                self.ui(lambda: self.set_status("Update geladen - Launcher startet neu ...", AQUA))
                self.ui(lambda: self.after(800, self.destroy))
            else:
                self.ui(lambda: self.set_status("Neue Mod geladen - sie gilt ab dem naechsten Spielstart.", AQUA))
        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------- Maskottchen
    def _build_mascot(self):
        self.mascot_canvas = tk.Canvas(self, width=72, height=116, bg=BG, highlightthickness=0, cursor="hand2")
        self._mascot_pos = None  # (x, y) nach dem Verschieben
        self.mascot = mascot.Mascot(self.mascot_canvas, on_click=self._mascot_tip, bg=BG, body=AQUA, accent=GOLD,
                                    on_drag=self._mascot_drag, on_hide=self._mascot_hide, k=0.55)
        self.tip_label = ctk.CTkLabel(self, text="", fg_color=PANEL_HI, text_color=CREAM, corner_radius=10,
                                      wraplength=230, justify="left", font=("Segoe UI", 12))
        self._tip_job = None
        self._mascot_place()
        self.after(200, self._mascot_tick)
        threading.Thread(target=self._mascot_load_skin, daemon=True).start()

    def _mascot_place(self):
        c = self.mascot_canvas
        if not self.cfg.mascot_visible:
            c.place_forget()
            return
        if self._mascot_pos:
            c.place(x=self._mascot_pos[0], y=self._mascot_pos[1], relx=0, rely=0, anchor="nw")
        else:
            c.place(relx=1.0, rely=1.0, anchor="se", x=-4, y=-34)

    def _mascot_load_skin(self):
        try:
            import mascot_skin
            from PIL import Image
            path = mascot_skin.fetch_skin(mascot.NAME, be.data_dir() / "mascot_skin.png")
            if not path:
                return
            img = Image.open(path)
            img.load()
            self.after(0, lambda: self._mascot_use_skin(img))
        except Exception as e:  # noqa: BLE001
            be.append_log(f"[Maskottchen] Skin: {e!r}")

    def _mascot_use_skin(self, img):
        if self.mascot.set_skin(img):
            self.mascot_canvas.configure(width=mascot.Mascot.SKIN_W, height=mascot.Mascot.SKIN_H)
            self._mascot_place()

    def _mascot_drag(self, dx, dy):
        c = self.mascot_canvas
        x = max(0, min(self.winfo_width() - c.winfo_width(), c.winfo_x() + dx))
        y = max(0, min(self.winfo_height() - c.winfo_height(), c.winfo_y() + dy))
        self._mascot_pos = (x, y)
        c.place(x=x, y=y, relx=0, rely=0, anchor="nw")
        self.tip_label.place_forget()

    def _mascot_hide(self):
        self.cfg.mascot_visible = False
        self.cfg.save()
        self.tip_label.place_forget()
        self._mascot_place()
        if hasattr(self, "mascot_var"):
            self.mascot_var.set(False)
        self.set_status("Buddy ausgeblendet - in den Einstellungen kannst du ihn wieder einschalten.", MUTED)

    def _toggle_mascot(self):
        self.cfg.mascot_visible = bool(self.mascot_var.get())
        self.cfg.save()
        self._mascot_place()

    def _mascot_tick(self):
        try:
            if self.mascot_canvas.winfo_ismapped():
                self.mascot.draw()
        except Exception as e:  # noqa: BLE001
            be.append_log(f"[Maskottchen] {e!r}")
        finally:
            self.after(90, self._mascot_tick)

    def _mascot_tip(self, text: str):
        self.tip_label.configure(text=f"{mascot.NAME}:\n{text}")
        c = self.mascot_canvas
        self.update_idletasks()
        tx = max(4, min(self.winfo_width() - 240, c.winfo_x() + c.winfo_width() - 236))
        ty = max(4, c.winfo_y() - 70)
        self.tip_label.place(x=tx, y=ty, relx=0, rely=0, anchor="nw")
        self.tip_label.lift()
        if self._tip_job is not None:
            try:
                self.after_cancel(self._tip_job)
            except Exception:  # noqa: BLE001
                pass
        self._tip_job = self.after(8000, self.tip_label.place_forget)

    def set_status(self, text: str, color: str = MUTED):
        self.status.configure(text=text, text_color=color)

    def add_log(self, line: str):
        self.log.configure(state="normal")
        self.log.insert("end", line.rstrip() + "\n")
        if int(self.log.index("end-1c").split(".")[0]) > 1500:  # Anzeige klein halten
            self.log.delete("1.0", "500.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _refresh_hero_skin(self):
        """Holt (einmalig, dann aus dem Zwischenspeicher) den Skin des Spielers fuer die Startszene."""
        uuid, name = self.cfg.account.get("uuid"), self.cfg.account.get("name", "")
        worn = skins.load_worn()
        if worn is not None:           # der im Launcher getragene Skin gilt vor allem anderen
            self.hero.set_skin(worn[0], worn[1], name)
            return
        if not uuid:
            self.hero.set_skin(None, False, "")
            return
        cache = skins.skins_dir() / f"me_{uuid}.png"
        meta = cache.with_suffix(".json")

        def work():
            data, slim = None, False
            try:
                if cache.exists() and time.time() - cache.stat().st_mtime < 20 * 60:
                    data = cache.read_bytes()
                    slim = json.loads(meta.read_text(encoding="utf-8")).get("slim", False)
                else:
                    data, slim = skins.fetch_by_uuid(uuid)
                    skins.validate_png(data)
                    cache.write_bytes(data)
                    meta.write_text(json.dumps({"slim": slim}), encoding="utf-8")
            except Exception:  # noqa: BLE001  (offline/Rate-Limit: alten Zwischenspeicher nutzen, sonst keine Figur)
                try:
                    data = cache.read_bytes()
                    slim = json.loads(meta.read_text(encoding="utf-8")).get("slim", False)
                except (OSError, ValueError):
                    data = None
            if data:
                img = Image.open(io.BytesIO(data)).convert("RGBA")
                self.ui(lambda: self.hero.set_skin(img, slim, name))
        threading.Thread(target=work, daemon=True).start()

    def _refresh_account(self):
        acc = self.cfg.account
        if acc.get("name"):
            self.acc_label.configure(text=acc["name"])
            if getattr(self, "_head_for", None) != acc["name"]:
                self._head_for = acc["name"]
                threading.Thread(target=self._friend_head, args=(self.acc_head, acc["name"]), daemon=True).start()
            self.acc_sub.configure(text="Offline-Testkonto" if acc.get("offline") else "Microsoft-Konto verbunden")
            self.acc_btn.configure(text="Abmelden")
        else:
            self.acc_label.configure(text="Nicht angemeldet")
            self.acc_sub.configure(text="Login mit Microsoft")
            self.acc_btn.configure(text="Anmelden")

    def on_account(self):
        if self.logging_in:
            be.cancel_login()
            return
        if self.cfg.account.get("name"):
            self.cfg.account = {}
            self.cfg.save()
            self._refresh_account()
            self._refresh_hero_skin()
        else:
            self.login(then_play=False)

    # ------------------------------------------------------------- Login
    def login(self, then_play: bool):
        if self.logging_in:
            return
        if not self.cfg.eff_client_id:
            self._offline_login(then_play)  # Microsoft-Login noch nicht eingerichtet -> Testkonto
            return
        self.logging_in = True
        self.acc_btn.configure(text="Login abbrechen")
        self.set_status("Browser oeffnet sich - bitte bei Microsoft anmelden ...", AQUA)
        threading.Thread(target=self._login_worker, args=(then_play,), daemon=True).start()

    def _offline_login(self, then_play: bool):
        dlg = ctk.CTkInputDialog(
            title="Offline-Testkonto",
            text="Microsoft-Login ist noch nicht eingerichtet.\nWaehle einen Spielernamen fuer ein lokales\n"
                 "Testkonto (3-16 Zeichen: Buchstaben, Zahlen, _):")
        name = (dlg.get_input() or "").strip()
        if not name:
            return
        try:
            be.store_offline_account(self.cfg, name)
        except ValueError as e:
            self.set_status(str(e), CORAL)
            return
        self.set_status(f"Offline-Testkonto \"{name}\" angelegt (nur Einzelspieler/Test-Server ohne Online-Modus).", AQUA)
        self._refresh_account()
        self._refresh_hero_skin()
        if then_play:
            self.on_play()

    def _login_worker(self, then_play: bool):
        ok = False
        try:
            url, state, verifier = be.begin_login(self.cfg.eff_client_id)
            if not webbrowser.open(url):
                self.ui(lambda: self.set_status("Browser konnte nicht geoeffnet werden - Adresse steht im "
                                                "Protokoll.", CORAL))
                be.append_log(f"Login-Adresse: {url}")
            redirected = be.wait_for_redirect()
            data = be.finish_login(self.cfg.eff_client_id, redirected, state, verifier)
            be.store_account(self.cfg, data)
            ok = True
            self.ui(lambda: self.set_status(f"Angemeldet als {data['name']}.", AQUA))
        except Exception as e:  # noqa: BLE001
            msg = f"Login fehlgeschlagen: {be.explain_error(e)}"
            be.append_log(msg)
            self.ui(lambda: self.set_status(msg, CORAL))
        finally:
            self.logging_in = False
            self.ui(self._refresh_account)
            self.ui(self._refresh_hero_skin)
            if ok and then_play:
                self.ui(self.on_play)

    # ------------------------------------------------------------- Spielen
    def _qj_refresh(self):
        servers = be.all_servers(self.cfg)

        def work():
            res = []
            for s in servers:
                host, _, port = s["ip"].partition(":")
                res.append((s, be.server_status(host, int(port) if port.isdigit() else 25565)))
            self.ui(lambda: self._qj_render(res))
        threading.Thread(target=work, daemon=True).start()

    def _qj_render(self, res):
        for w in self.qj_rows.winfo_children():
            w.destroy()
        self.qj_imgs.clear()
        if not res:
            ctk.CTkLabel(self.qj_rows, text="Noch keine Server gespeichert.", text_color=MUTED,
                         font=("Segoe UI", 11)).pack(pady=(10, 4))
            AnimButton(self.qj_rows, text="+ Server hinzufuegen", width=190, height=30,
                       fg_color=PANEL_HI, hover_color=HOVER, text_color=CREAM,
                       command=lambda: self.show("servers")).pack(pady=(0, 8))
            return
        for s, st in res[:6]:
            row = ctk.CTkFrame(self.qj_rows, fg_color=PANEL_HI, corner_radius=10, height=44)
            row.pack(fill="x", padx=4, pady=3)
            path = be.banner_path(s["ip"])
            if path:
                try:
                    im = Image.open(path)
                    im.load()
                    ci = ctk.CTkImage(light_image=im, dark_image=im, size=(224, 26))
                    self.qj_imgs.append(ci)
                    ctk.CTkLabel(row, text="", image=ci, height=26).pack(fill="x", padx=6, pady=(6, 0))
                except Exception:  # noqa: BLE001
                    pass
            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(fill="x", padx=8, pady=4)
            ctk.CTkLabel(info, text=s["name"], font=("Segoe UI", 12, "bold"), text_color=CREAM,
                         anchor="w").pack(side="left")
            txt = f"{st['players']}/{st['max']}" if st["online"] else "offline"
            ctk.CTkLabel(info, text=("\u25cf " if st["online"] else "\u25cb ") + txt, font=("Segoe UI", 11),
                         text_color="#4ADE80" if st["online"] else MUTED).pack(side="right")
            for wdg in [row, info] + list(info.winfo_children()):
                wdg.bind("<Button-1>", lambda e, i=s["ip"]: self.on_play_server(i))
                try:
                    wdg.configure(cursor="hand2")
                except Exception:  # noqa: BLE001
                    pass

    def _srv_check(self):
        self._qj_refresh()

        def work():
            st = be.server_status()
            txt = (f"\u25cf {st['players']}/{st['max']} online" if st["online"] else "\u25cb Server nicht erreichbar")
            col = "#4ADE80" if st["online"] else CORAL
            self.ui(lambda: self.srv_label.configure(text=txt, text_color=col))
        threading.Thread(target=work, daemon=True).start()
        self.after(60000, self._srv_check)

    def on_play(self, join=False):
        if self.busy:
            return
        self._join_host = be.OFFICIAL_SERVER["ip"] if join else None
        if not be.has_account(self.cfg):
            self.login(then_play=True)
            return
        self.busy = True
        self.play_btn.configure(state="disabled", text="BITTE WARTEN ...")
        threading.Thread(target=self._play_worker, daemon=True).start()

    def _play_worker(self):
        status = lambda t, c=MUTED: self.ui(lambda: self.set_status(t, c))  # noqa: E731
        def logf(t):
            be.append_log(str(t))
            self.ui(lambda: self.add_log(t))
        prog = lambda v: self.ui(lambda: self.bar.set(v))               # noqa: E731
        rpc = None
        minimized = False
        try:
            be.reset_log()
            status("Konto wird geprueft ...")
            account = be.refresh_account(self.cfg)
            self.ui(self._refresh_account)
            cb = be.make_callback(lambda t: (status(t), logf(t)), prog)
            status("Minecraft & Fabric werden vorbereitet ...")
            version_id = be.ensure_installed(cb, logf, be.mc_of(self.cfg.profile))
            status("Java wird geprueft ...")
            java = be.java_executable(cb, logf, be.mc_of(self.cfg.profile))
            status("Mods werden synchronisiert ...")
            be.sync_mods(self.cfg, logf, prog)
            try:
                kits.apply_profile_files(self.cfg)
            except Exception as e:  # noqa: BLE001
                be.append_log(f"[Profil] Tasten/HUD konnten nicht gesetzt werden: {e!r}")
            if be.apply_pending_preset(self.cfg):
                logf("  Voreinstellung: Grafik-Optionen gesetzt.")
            try:
                be.sync_servers(self.cfg, be.profile_dir(self.cfg.profile))
                logf("  Serverliste und Server-Banner aktualisiert.")
            except Exception as e:  # noqa: BLE001
                logf(f"  Serverliste konnte nicht aktualisiert werden: {e!r}")
            status("Spiel startet ...")
            t_start = time.time()
            proc = be.launch(self.cfg, account, version_id, java, join=getattr(self, "_join_host", None))
            self.ui(lambda: self.play_btn.configure(text="SPIEL LAEUFT"))
            if self.cfg.minimize_on_launch:
                minimized = True
                self.ui(self.iconify)
            if self.cfg.discord_presence and self.cfg.eff_discord_app_id.isdigit():
                rpc = DiscordPresence(self.cfg.eff_discord_app_id)
                if rpc.set_activity(f"Spielt Minecraft {be.mc_of(self.cfg.profile)}", "Legenden Insel",
                                    image=be.DISCORD_IMAGE, image_text="legendeninsel.net"):
                    logf("Discord-Status gesetzt.")
                else:
                    logf("Discord-Status nicht gesetzt (Discord nicht gefunden?).")
            self.ui(lambda: self.bar.set(1))
            for line in proc.stdout:  # type: ignore[union-attr]
                logf(line)
            code = proc.wait()
            if code == 0:
                status("Spiel beendet.")
            else:
                status(f"Spiel beendet (Code {code}) - Einstellungen > Protokoll oeffnen.", CORAL)
                try:
                    text = be.log_path().read_text(encoding="utf-8", errors="replace")[-200_000:]
                except OSError:
                    text = ""
                summary = be.crash_summary(be.profile_dir(self.cfg.profile), t_start, code, text)
                self.ui(lambda: self._show_crash(summary, code))
        except Exception as e:  # noqa: BLE001
            import traceback
            msg = f"Fehler: {be.explain_error(e)}"
            tb = traceback.format_exc()
            self.ui(lambda: self.set_status(msg, CORAL))
            self.ui(lambda: self._offer_report("Fehler beim Spielstart", msg + "\n" + tb))
            logf(msg)
            be.append_log(tb)
        finally:
            if rpc is not None:
                rpc.clear()
                rpc.close()
            if minimized:
                self.ui(self.deiconify)
            self.busy = False
            self.ui(lambda: self.play_btn.configure(state="normal", text="INSEL BETRETEN"))
            self.ui(lambda: self.bar.set(0))


_CRASH_LOG_HANDLE = None


def _install_crash_handler():
    """Unerwartete Fehler landen im Protokoll und in einem Fenster, statt dass der Launcher still haengt."""
    import faulthandler
    import traceback

    global _CRASH_LOG_HANDLE
    try:
        _CRASH_LOG_HANDLE = be.log_path().open("a", encoding="utf-8")
        faulthandler.enable(file=_CRASH_LOG_HANDLE, all_threads=True)
    except Exception:  # noqa: BLE001
        _CRASH_LOG_HANDLE = None

    def show(kind, value, tb):
        text = "".join(traceback.format_exception(kind, value, tb))
        try:
            be.append_log("ABSTURZ:\n" + text)
        except Exception:  # noqa: BLE001
            pass
        try:
            from tkinter import messagebox
            if messagebox.askyesno("Legenden Insel", f"Unerwarteter Fehler:\n\n{value}\n\n"
                                   "Soll der Fehler an den Entwickler gemeldet werden?\n"
                                   "(Es oeffnet sich eine vorbereitete Seite - dort nur auf 'Submit' klicken.)"):
                be.open_report("Unerwarteter Fehler im Launcher", text)
        except Exception:  # noqa: BLE001
            pass

    sys.excepthook = show
    threading.excepthook = lambda a: show(a.exc_type, a.exc_value, a.exc_traceback)


if __name__ == "__main__":
    _install_crash_handler()
    try:
        if getattr(sys, "frozen", False) and not os.environ.get("LEGENDENINSEL_NO_UPDATE"):
            import updater_ui
            if updater_ui.run_startup_update():
                be.append_log("[Updater] Launcher-Prozess endet fuer den EXE-Neustart.")
                sys.exit(0)
            os.environ["LEGENDENINSEL_NO_UPDATE"] = "1"
            be.append_log("[Start] Update-Fenster geschlossen; starte das Hauptfenster in einem frischen Prozess.")
            be.restart_launcher()
            sys.exit(0)
        be.append_log(f"[Start] Build {be.current_build()}: Hauptfenster wird konstruiert.")
        app = App()
        root_exists = bool(app.winfo_exists())
        be.append_log(f"[Start] App-Objekt erstellt; root_exists={root_exists}")
        if not root_exists:
            raise RuntimeError("Das Tk-Hauptfenster wurde schon waehrend des Aufbaus geschlossen.")
        app.mainloop()
        be.append_log("[Start] Hauptfenster wurde geschlossen.")
    except Exception:  # noqa: BLE001
        sys.excepthook(*sys.exc_info())
