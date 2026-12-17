"""Oberflaeche des Mod-Browsers (Reiter 'Entdecken' im Mods-Bereich)."""
from __future__ import annotations

import threading

import customtkinter as ctk
from ui_anim import AnimButton
from PIL import Image

import backend as be
import curseforge
import modbrowser as mb
import modpacks
from theme import AQUA, BG, CORAL, CREAM, GOLD, HOVER, MUTED, PANEL, PANEL_HI


def _placeholder(letter: str, size: int = 48) -> ctk.CTkImage:
    img = Image.new("RGBA", (size, size), (30, 52, 80, 255))
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


class ModBrowser(ctk.CTkFrame):
    """Suchleiste, Quelle (Modrinth/CurseForge), Kategorien, Sortierung und Trefferliste mit Bildern.
    kind='mod' fuer Mods, kind='pack' fuer Modpacks (werden als eigenes Profil installiert)."""

    def __init__(self, master, cfg, ui, on_change=None, kind="mod", busy_check=None):
        super().__init__(master, fg_color=BG)
        self.cfg, self.ui, self.on_change, self.kind = cfg, ui, on_change, kind
        self.busy_check = busy_check
        self.gen = 0            # erhoeht sich bei jeder neuen Suche; alte Antworten werden verworfen
        self.offset = 0
        self.total = 0
        self.source = cfg.browse_source if cfg.browse_source in dict(mb.SOURCES).values() else "modrinth"
        self.cats: list = list(mb.CATEGORIES)
        self.buttons: dict[str, ctk.CTkButton] = {}
        self.hits: dict[str, dict] = {}
        self.installing: set[str] = set()
        self.images: list = []  # Bilder festhalten, sonst loescht tkinter sie

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=6, pady=(0, 6))
        self.src_switch = ctk.CTkSegmentedButton(top, values=[n for n, _ in mb.SOURCES], selected_color=AQUA,
                                                 selected_hover_color=AQUA, unselected_color=PANEL, text_color=BG,
                                                 command=self._set_source)
        self.src_switch.set(self._source_label())
        self.src_switch.pack(side="left")
        self.all_versions = ctk.BooleanVar(value=False)
        if kind == "pack":
            ctk.CTkCheckBox(top, text="Auch andere Minecraft-Versionen zeigen", variable=self.all_versions,
                            text_color=MUTED, fg_color=AQUA, command=self.search).pack(side="left", padx=18)
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=6, pady=(0, 6))
        self.query = ctk.CTkEntry(bar, width=260, placeholder_text="Modpack suchen ..." if kind == "pack"
                                  else "Mod suchen ...", fg_color=PANEL, border_color=PANEL_HI)
        self.query.pack(side="left", padx=(0, 8))
        self.query.bind("<Return>", lambda _e: self.search())
        self.cat = ctk.CTkOptionMenu(bar, values=[c[0] for c in self.cats], width=170, fg_color=PANEL,
                                     button_color=PANEL_HI, command=lambda _v: self.search())
        self.cat.pack(side="left", padx=(0, 8))
        self.sort = ctk.CTkOptionMenu(bar, values=[s[0] for s in mb.SORTS], width=170, fg_color=PANEL,
                                      button_color=PANEL_HI, command=lambda _v: self.search())
        self.sort.pack(side="left", padx=(0, 8))
        AnimButton(bar, text="Suchen", width=90, fg_color=AQUA, text_color=BG, hover_color=CREAM,
                      command=self.search).pack(side="left")
        self.info = ctk.CTkLabel(self, text="", text_color=MUTED, anchor="w", justify="left", wraplength=760)
        self.info.pack(fill="x", padx=10)
        # Schluessel-Eingabe fuer CurseForge (nur sichtbar, wenn noetig)
        self.keybox = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=12, border_width=1, border_color=PANEL_HI)
        ctk.CTkLabel(self.keybox, justify="left", anchor="w", wraplength=700, text_color=CREAM,
                     text="CurseForge braucht einen kostenlosen Schluessel (API-Key):\n"
                          "1. console.curseforge.com oeffnen und mit Google/GitHub anmelden\n"
                          "2. Links 'API keys' waehlen und den Schluessel kopieren\n"
                          "3. Hier einfuegen und speichern - gilt fuer Mods und Modpacks."
                     ).pack(anchor="w", padx=14, pady=(12, 6))
        row = ctk.CTkFrame(self.keybox, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(0, 12))
        self.key_entry = ctk.CTkEntry(row, width=420, show="*", placeholder_text="CurseForge-Schluessel",
                                      fg_color=BG, border_color=PANEL_HI)
        self.key_entry.pack(side="left", padx=(0, 8))
        AnimButton(row, text="Speichern", width=110, fg_color=AQUA, text_color=BG, hover_color=CREAM,
                      command=self._save_key).pack(side="left")
        self.list = ctk.CTkScrollableFrame(self, fg_color=BG)
        self.list.pack(fill="both", expand=True, padx=0, pady=(2, 0))
        self.more = AnimButton(self.list, text="Mehr laden", fg_color=PANEL_HI, hover_color=HOVER,
                                  command=self.load_more)
        self._started = False

    def _source_label(self):
        return next(n for n, v in mb.SOURCES if v == self.source)

    def start(self):
        """Beim Anzeigen laden; wurde die Quelle im anderen Reiter gewechselt, uebernehmen."""
        wanted = self.cfg.browse_source if self.cfg.browse_source in dict(mb.SOURCES).values() else "modrinth"
        if not self._started or wanted != self.source:
            self._started = True
            self.source = wanted
            self.src_switch.set(self._source_label())
            self._load_cats()
            self.search()

    # ------------------------------------------------------------------ Quelle / Schluessel
    def _set_source(self, label):
        self.source = dict(mb.SOURCES)[label]
        self.cfg.browse_source = self.source
        self.cfg.save()
        self._load_cats()
        self.search()

    def _load_cats(self):
        """Kategorien der gewaehlten Quelle (CurseForge wird live geholt)."""
        self.cats = list(mb.CATEGORIES)
        self.cat.configure(values=[c[0] for c in self.cats])
        self.cat.set("Alle")
        if self.source != "curseforge":
            return
        src, kind = self.source, self.kind
        curseforge.KEY = self.cfg.eff_cf_key
        if not curseforge.has_key():
            return

        def work():
            try:
                cats = mb.categories_for(src, kind)
            except Exception:  # noqa: BLE001
                return

            def apply():
                if src != self.source:
                    return
                self.cats = cats
                self.cat.configure(values=[c[0] for c in cats])
                self.cat.set("Alle")

            self.ui(apply)

        threading.Thread(target=work, daemon=True).start()

    def _save_key(self):
        self.cfg.cf_key = self.key_entry.get().strip()
        self.cfg.save()
        curseforge.KEY = self.cfg.eff_cf_key
        self._load_cats()
        self.search()

    def _need_key(self, text):
        self.info.configure(text=text, text_color=GOLD)
        self.keybox.pack(fill="x", padx=8, pady=(4, 6), before=self.list)

    # ------------------------------------------------------------------ Suche
    def _selection(self):
        cat = dict(self.cats).get(self.cat.get())
        sort = dict(mb.SORTS).get(self.sort.get(), "downloads")
        return cat, sort

    def search(self):
        self.gen += 1
        self.offset, self.total = 0, 0
        self.more.pack_forget()
        self.keybox.pack_forget()
        for w in self.list.winfo_children():
            if w is not self.more:
                w.destroy()
        self.buttons.clear()
        self.hits.clear()
        self.images.clear()
        if self.source == "curseforge":
            curseforge.KEY = self.cfg.eff_cf_key
            if not curseforge.has_key():
                self._need_key("Fuer CurseForge fehlt noch der Schluessel.")
                return
        self._fetch()

    def load_more(self):
        self._fetch()

    def _fetch(self):
        gen, source, kind = self.gen, self.source, self.kind
        cat, sort = self._selection()
        query, offset = self.query.get(), self.offset
        compat = not (kind == "pack" and self.all_versions.get())
        mcv = be.mc_of(self.cfg.profile)
        name = self._source_label()
        self.info.configure(text=f"Lade von {name} ...", text_color=MUTED)

        def work():
            try:
                hits, total = mb.search(query, cat, sort, offset, source=source, kind=kind,
                                        compatible_only=compat, mc=mcv)
            except curseforge.NoKey:
                self.ui(lambda: gen == self.gen and self._need_key(
                    "CurseForge hat den Schluessel abgelehnt - bitte pruefen und neu eingeben."))
                return
            except Exception as e:  # noqa: BLE001
                self.ui(lambda: gen == self.gen and self.info.configure(
                    text=f"{name} ist gerade nicht erreichbar (Internet?). Versuche es gleich nochmal.",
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
        hide = self.kind == "pack" and not self.all_versions.get()
        for h in hits:
            if hide and not h.get("compatible", True):
                continue
            self._card(h)
        self.offset += len(hits)
        what = "Modpacks" if self.kind == "pack" else "Mods"
        if total:
            if self.kind == "pack":
                note = "" if self.all_versions.get() else f" (Fabric, Minecraft ab {be.MIN_MC})"
            else:
                note = f" fuer Minecraft {be.mc_of(self.cfg.profile)} (Fabric)"
            self.info.configure(text=f"{total} {what}{note} auf {self._source_label()} - {self.offset} angezeigt",
                                text_color=MUTED)
        else:
            self.info.configure(text=f"Keine {what} gefunden.", text_color=MUTED)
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
        btn = AnimButton(row, width=120, command=lambda x=h: self._click(x))
        btn.pack(side="right", padx=12)
        self.buttons[h["slug"]] = btn
        self.hits[h["slug"]] = h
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
        if self.kind == "pack":
            h = self.hits.get(slug, {})
            if slug in self.installing:
                btn.configure(text="Laedt ...", fg_color=PANEL_HI, hover_color=PANEL_HI, text_color=MUTED)
            elif modpacks.installed_profile(self.cfg, h):
                btn.configure(text="✔ Installiert", fg_color=PANEL_HI, hover_color=PANEL_HI, text_color=GOLD)
            elif h.get("compatible", True):
                btn.configure(text="Installieren", fg_color=AQUA, hover_color=CREAM, text_color=BG)
            else:
                btn.configure(text="Andere Version", fg_color=PANEL_HI, hover_color=PANEL_HI, text_color=MUTED)
            return
        if mb.is_added(self.cfg, slug):
            btn.configure(text="✔ Hinzugefuegt", fg_color=PANEL_HI, hover_color=CORAL, text_color=GOLD)
        else:
            btn.configure(text="Hinzufuegen", fg_color=AQUA, hover_color=CREAM, text_color=BG)

    def _click(self, h):
        if self.kind == "pack":
            self._install(h)
        else:
            self._toggle(h)

    def _toggle(self, h):
        if mb.is_added(self.cfg, h["slug"]):
            mb.remove_extra(self.cfg, h["slug"])
        else:
            mb.add_extra(self.cfg, h)
        self._style(h["slug"])
        if self.on_change:
            self.on_change()

    # ------------------------------------------------------------------ Modpack installieren
    def _install(self, h):
        slug = h["slug"]
        if slug in self.installing or modpacks.installed_profile(self.cfg, h):
            return
        if not h.get("compatible", True):
            self.info.configure(text=f"'{h['title']}' ist nicht fuer Fabric ab Minecraft {be.MIN_MC} gebaut - "
                                     "der Launcher kann es nicht installieren.", text_color=GOLD)
            return
        if self.busy_check and self.busy_check():
            self.info.configure(text="Waehrend des Spielstarts kann kein Modpack installiert werden.",
                                text_color=CORAL)
            return
        self.installing.add(slug)
        self._style(slug)
        curseforge.KEY = self.cfg.eff_cf_key

        def progress(frac, text):
            self.ui(lambda: self.info.configure(text=f"{h['title']}: {text} ({int(frac * 100)} %)",
                                                text_color=AQUA))

        def work():
            try:
                pr = modpacks.install(self.cfg, h, progress)
            except modpacks.PackError as e:
                msg, color, pr = str(e), CORAL, None
            except Exception as e:  # noqa: BLE001
                be.append_log(f"[Modpack] {e!r}")
                msg, color, pr = f"Installation fehlgeschlagen ({e.__class__.__name__}).", CORAL, None
            else:
                n = len(pr["pack"].get("problems", []))
                msg = (f"'{pr['name']}' ist installiert und als Profil ausgewaehlt - jetzt bei Spielen starten."
                       + (f" {n} Mods konnten nicht geladen werden (siehe Protokoll)." if n else ""))
                color = AQUA

            def done():
                self.installing.discard(slug)
                self._style(slug)
                self.info.configure(text=msg, text_color=color)
                if pr is not None and self.on_change:
                    self.on_change()

            self.ui(done)

        threading.Thread(target=work, daemon=True).start()
