"""Oberflaeche des Mod-Browsers (Reiter 'Entdecken' im Mods-Bereich)."""
from __future__ import annotations

import threading

import customtkinter as ctk
from ui_anim import AnimButton
from PIL import Image

import backend as be
import modbrowser as mb
from theme import AQUA, BG, CORAL, CREAM, GOLD, HOVER, MUTED, PANEL, PANEL_HI


def _placeholder(letter: str, size: int = 48) -> ctk.CTkImage:
    img = Image.new("RGBA", (size, size), (30, 52, 80, 255))
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


class ModBrowser(ctk.CTkFrame):
    """Suchleiste, Kategorien, Sortierung und Trefferliste mit Bildern."""

    def __init__(self, master, cfg, ui, on_change=None):
        super().__init__(master, fg_color=BG)
        self.cfg, self.ui, self.on_change = cfg, ui, on_change
        self.gen = 0            # erhoeht sich bei jeder neuen Suche; alte Antworten werden verworfen
        self.offset = 0
        self.total = 0
        self.buttons: dict[str, ctk.CTkButton] = {}
        self.images: list = []  # Bilder festhalten, sonst loescht tkinter sie

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=6, pady=(0, 6))
        self.query = ctk.CTkEntry(bar, width=260, placeholder_text="Mod suchen ...", fg_color=PANEL,
                                  border_color=PANEL_HI)
        self.query.pack(side="left", padx=(0, 8))
        self.query.bind("<Return>", lambda _e: self.search())
        self.cat = ctk.CTkOptionMenu(bar, values=[c[0] for c in mb.CATEGORIES], width=170, fg_color=PANEL,
                                     button_color=PANEL_HI, command=lambda _v: self.search())
        self.cat.pack(side="left", padx=(0, 8))
        self.sort = ctk.CTkOptionMenu(bar, values=[s[0] for s in mb.SORTS], width=170, fg_color=PANEL,
                                      button_color=PANEL_HI, command=lambda _v: self.search())
        self.sort.pack(side="left", padx=(0, 8))
        AnimButton(bar, text="Suchen", width=90, fg_color=AQUA, text_color=BG, hover_color=CREAM,
                      command=self.search).pack(side="left")
        self.info = ctk.CTkLabel(self, text="", text_color=MUTED, anchor="w")
        self.info.pack(fill="x", padx=10)
        self.list = ctk.CTkScrollableFrame(self, fg_color=BG)
        self.list.pack(fill="both", expand=True, padx=0, pady=(2, 0))
        self.more = AnimButton(self.list, text="Mehr laden", fg_color=PANEL_HI, hover_color=HOVER,
                                  command=self.load_more)
        self._started = False

    def start(self):
        """Beim ersten Anzeigen die beliebtesten Mods laden."""
        if not self._started:
            self._started = True
            self.search()

    # ------------------------------------------------------------------ Suche
    def _selection(self):
        cat = dict(mb.CATEGORIES).get(self.cat.get())
        sort = dict(mb.SORTS).get(self.sort.get(), "downloads")
        return cat, sort

    def search(self):
        self.gen += 1
        self.offset, self.total = 0, 0
        self.more.pack_forget()
        for w in self.list.winfo_children():
            if w is not self.more:
                w.destroy()
        self.buttons.clear()
        self.images.clear()
        self._fetch()

    def load_more(self):
        self._fetch()

    def _fetch(self):
        gen = self.gen
        cat, sort = self._selection()
        query, offset = self.query.get(), self.offset
        self.info.configure(text="Lade Mods von Modrinth ...", text_color=MUTED)

        def work():
            try:
                hits, total = mb.search(query, cat, sort, offset)
            except Exception as e:  # noqa: BLE001
                self.ui(lambda: gen == self.gen and self.info.configure(
                    text="Modrinth ist gerade nicht erreichbar (Internet?). Versuche es gleich nochmal.",
                    text_color=CORAL))
                be.append_log(f"[Mod-Browser] {e!r}")
                return
            self.ui(lambda: self._show(gen, hits, total))

        threading.Thread(target=work, daemon=True).start()

    def _show(self, gen, hits, total):
        if gen != self.gen:
            return
        self.more.pack_forget()
        self.total = total
        for h in hits:
            self._card(h)
        self.offset += len(hits)
        self.info.configure(text=f"{total} Mods fuer Minecraft {be.MC_VERSION} (Fabric) - "
                                 f"{self.offset} angezeigt" if total else
                            f"Keine Mods gefunden fuer Minecraft {be.MC_VERSION}.", text_color=MUTED)
        if self.offset < total:
            self.more.pack(pady=10)

    # ------------------------------------------------------------------ Karten
    def _card(self, h: dict):
        row = ctk.CTkFrame(self.list, fg_color=PANEL, corner_radius=10, border_width=1, border_color=PANEL_HI)
        row.pack(fill="x", padx=6, pady=3)
        ph = _placeholder(h["title"][:1])
        self.images.append(ph)
        img = ctk.CTkLabel(row, text="", image=ph, width=48, height=48)
        img.pack(side="left", padx=(10, 8), pady=8)
        mid = ctk.CTkFrame(row, fg_color="transparent")
        mid.pack(side="left", fill="x", expand=True, pady=6)
        ctk.CTkLabel(mid, text=h["title"], font=("Segoe UI", 14, "bold"), text_color=CREAM, anchor="w").pack(
            fill="x")
        ctk.CTkLabel(mid, text=h["desc"][:110], text_color=MUTED, anchor="w", justify="left",
                     wraplength=430).pack(fill="x")
        ctk.CTkLabel(mid, text=f"von {h['author']}  •  {mb.human_count(h['downloads'])} Downloads",
                     text_color=AQUA, font=("Segoe UI", 11), anchor="w").pack(fill="x")
        btn = AnimButton(row, width=120, command=lambda x=h: self._toggle(x))
        btn.pack(side="right", padx=12)
        self.buttons[h["slug"]] = btn
        self._style(h["slug"])
        if h["icon_url"]:
            threading.Thread(target=self._load_icon, args=(img, h["icon_url"], self.gen), daemon=True).start()

    def _load_icon(self, label, url, gen):
        path = mb.icon_file(url)
        if not path:
            return

        def apply():
            if gen != self.gen:
                return
            try:
                im = Image.open(path)
                im.load()
                ci = ctk.CTkImage(light_image=im, dark_image=im, size=(48, 48))
                self.images.append(ci)
                label.configure(image=ci)
            except Exception:  # noqa: BLE001
                pass

        self.ui(apply)

    def _style(self, slug):
        btn = self.buttons.get(slug)
        if btn is None:
            return
        if mb.is_added(self.cfg, slug):
            btn.configure(text="✔ Hinzugefuegt", fg_color=PANEL_HI, hover_color=CORAL, text_color=GOLD)
        else:
            btn.configure(text="Hinzufuegen", fg_color=AQUA, hover_color=CREAM, text_color=BG)

    def _toggle(self, h):
        if mb.is_added(self.cfg, h["slug"]):
            mb.remove_extra(self.cfg, h["slug"])
        else:
            mb.add_extra(self.cfg, h)
        self._style(h["slug"])
        if self.on_change:
            self.on_change()
