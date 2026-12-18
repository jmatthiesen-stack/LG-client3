"""Oberflaeche der Entdecken-Seite: Mods, Modpacks, Ressourcenpakete und Shader (Modrinth + CurseForge)."""
from __future__ import annotations

import threading

import customtkinter as ctk
from ui_anim import AnimButton, lerp_color
from PIL import Image

import backend as be
import curseforge
import modbrowser as mb
import modpacks
import packfiles
from theme import AQUA, BG, ON_AQUA, CORAL, CREAM, GOLD, HOVER, MUTED, PANEL, PANEL_HI

SOURCE_COLORS = {"modrinth": "#1BD96A", "curseforge": "#F16436"}


def _placeholder(letter: str, size: int = 56) -> ctk.CTkImage:
    img = Image.new("RGBA", (size, size), (30, 34, 52, 255))
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


def fmt_count(n: int) -> str:
    return f"{int(n):,}".replace(",", ".")


class Section(ctk.CTkFrame):
    """Aufklappbarer Filter-Abschnitt (wie die Filter rechts bei grossen Launchern)."""

    def __init__(self, master, title: str, open_: bool = True):
        super().__init__(master, fg_color=PANEL, corner_radius=12, border_width=1, border_color=PANEL_HI)
        self._title, self._open = title, open_
        self.head = AnimButton(self, text="", anchor="w", height=34, corner_radius=12, fg_color="transparent",
                               hover_color=PANEL_HI, text_color=CREAM, command=self.toggle)
        self.head.pack(fill="x", padx=2, pady=2)
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self._sync()

    def _sync(self):
        self.head.configure(text=f"{self._title.upper()}   {'▾' if self._open else '▸'}")
        if self._open:
            self.body.pack(fill="x", padx=10, pady=(0, 10))
        else:
            self.body.pack_forget()

    def toggle(self):
        self._open = not self._open
        self._sync()


class ModBrowser(ctk.CTkFrame):
    """Suche, Quelle, Filter und Trefferliste. kind: 'mod', 'pack', 'resource' oder 'shader'."""

    def __init__(self, master, cfg, ui, on_change=None, kind="mod", busy_check=None):
        super().__init__(master, fg_color=BG)
        self.cfg, self.ui, self.on_change, self.kind = cfg, ui, on_change, kind
        self.busy_check = busy_check
        self.gen = 0            # erhoeht sich bei jeder neuen Suche; alte Antworten werden verworfen
        self.offset = 0
        self.total = 0
        self.source = cfg.browse_source if cfg.browse_source in dict(mb.SOURCES).values() else "modrinth"
        self.cats: list = list(mb.categories_for("modrinth", kind))
        self.buttons: dict[str, ctk.CTkButton] = {}
        self.hits: dict[str, dict] = {}
        self.installing: set[str] = set()
        self.images: list = []  # Bilder festhalten, sonst loescht tkinter sie
        self.all_versions = ctk.BooleanVar(value=False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        main = ctk.CTkFrame(self, fg_color=BG)
        main.grid(row=0, column=0, sticky="nsew")
        side = ctk.CTkFrame(self, fg_color="transparent", width=250)
        side.grid(row=0, column=1, sticky="ns", padx=(10, 0))

        # ---- Kopfzeile: Suchfeld + Quellen-Knoepfe
        bar = ctk.CTkFrame(main, fg_color=PANEL, corner_radius=14, border_width=1, border_color=PANEL_HI)
        bar.pack(fill="x", padx=2, pady=(0, 8))
        what = mb.WHAT[kind].lower()
        self.query = ctk.CTkEntry(bar, placeholder_text=f"{what} durchsuchen ...", fg_color="transparent",
                                  border_width=0, height=40, font=("Segoe UI", 13))
        self.query.pack(side="left", fill="x", expand=True, padx=(14, 6), pady=4)
        self.query.bind("<Return>", lambda _e: self.search())
        self.src_btns: dict[str, AnimButton] = {}
        for label, value in reversed(mb.SOURCES):
            b = AnimButton(bar, text=label.upper(), width=118, height=34, corner_radius=10,
                           command=lambda v=value: self._set_source(v))
            b.pack(side="right", padx=(0, 8), pady=6)
            self.src_btns[value] = b
        self._style_sources()
        self.info = ctk.CTkLabel(main, text="", text_color=MUTED, anchor="w", justify="left", wraplength=620)
        self.info.pack(fill="x", padx=6)
        # Schluessel-Eingabe fuer CurseForge (nur sichtbar, wenn noetig)
        self.keybox = ctk.CTkFrame(main, fg_color=PANEL, corner_radius=12, border_width=1, border_color=PANEL_HI)
        ctk.CTkLabel(self.keybox, justify="left", anchor="w", wraplength=600, text_color=CREAM,
                     text="CurseForge braucht einen kostenlosen Schluessel (API-Key):\n"
                          "1. console.curseforge.com oeffnen und mit Google/GitHub anmelden\n"
                          "2. Links 'API keys' waehlen und den Schluessel kopieren\n"
                          "3. Hier einfuegen und speichern - gilt fuer alles von CurseForge."
                     ).pack(anchor="w", padx=14, pady=(12, 6))
        row = ctk.CTkFrame(self.keybox, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(0, 12))
        self.key_entry = ctk.CTkEntry(row, width=360, show="*", placeholder_text="CurseForge-Schluessel",
                                      fg_color=BG, border_color=PANEL_HI)
        self.key_entry.pack(side="left", padx=(0, 8))
        AnimButton(row, text="Speichern", width=110, fg_color=AQUA, text_color=ON_AQUA, hover_color=CREAM,
                   command=self._save_key).pack(side="left")
        self.list = ctk.CTkScrollableFrame(main, fg_color=BG)
        self.list.pack(fill="both", expand=True, padx=0, pady=(2, 0))
        self.more = AnimButton(self.list, text="Mehr laden", fg_color=PANEL_HI, hover_color=HOVER,
                               command=self.load_more)

        # ---- Filter rechts
        sec = Section(side, "Spielversion")
        sec.pack(fill="x", pady=(0, 8))
        self.ver = ctk.CTkOptionMenu(sec.body, values=self._version_values(), width=210, fg_color=PANEL_HI,
                                     button_color=HOVER, command=lambda _v: self.search())
        self.ver.pack(fill="x")
        self.ver.set(self._version_values()[0])
        self.ver_note = ctk.CTkLabel(sec.body, text="", text_color=MUTED, wraplength=200, justify="left",
                                     anchor="w", font=("Segoe UI", 11))
        self.ver_note.pack(fill="x", pady=(4, 0))
        sec = Section(side, "Kategorie")
        sec.pack(fill="x", pady=(0, 8))
        self.cat = ctk.CTkOptionMenu(sec.body, values=[c[0] for c in self.cats], width=210, fg_color=PANEL_HI,
                                     button_color=HOVER, command=lambda _v: self.search())
        self.cat.pack(fill="x")
        sec = Section(side, "Sortierung")
        sec.pack(fill="x", pady=(0, 8))
        self.sort = ctk.CTkOptionMenu(sec.body, values=[s[0] for s in mb.SORTS], width=210, fg_color=PANEL_HI,
                                      button_color=HOVER, command=lambda _v: self.search())
        self.sort.pack(fill="x")
        if kind == "pack":
            sec = Section(side, "Anzeige")
            sec.pack(fill="x", pady=(0, 8))
            ctk.CTkCheckBox(sec.body, text="Auch nicht installierbare\nPacks zeigen", variable=self.all_versions,
                            text_color=MUTED, fg_color=AQUA, command=self.search).pack(anchor="w")
        AnimButton(side, text="Suchen", height=36, fg_color=AQUA, text_color=ON_AQUA, hover_color=CREAM,
                   command=self.search).pack(fill="x", pady=(4, 0))
        self._started = False

    # ------------------------------------------------------------------ Hilfen
    def _source_label(self):
        return next(n for n, v in mb.SOURCES if v == self.source)

    def _style_sources(self):
        for value, b in self.src_btns.items():
            on = value == self.source
            b.configure(fg_color=SOURCE_COLORS[value] if on else PANEL_HI,
                        text_color="#10121A" if on else CREAM, hover_color=SOURCE_COLORS[value])

    def _profile_mc(self) -> str:
        return be.mc_of(self.cfg.profile)

    def _version_values(self) -> list[str]:
        base = "Alle unterstuetzten" if self.kind == "pack" else f"Profil ({self._profile_mc()})"
        vs = [v for v in be.cached_versions() if v != self._profile_mc() or self.kind == "pack"]
        return [base] + vs

    def _mc_filter(self) -> str | None:
        """None = Standard (Profil-Version bzw. alle bei Modpacks), sonst die gewaehlte Version."""
        v = self.ver.get()
        if v.startswith(("Profil", "Alle")):
            return None if self.kind == "pack" else self._profile_mc()
        return v

    def start(self):
        """Beim Anzeigen laden; wurde die Quelle in einem anderen Reiter gewechselt, uebernehmen."""
        wanted = self.cfg.browse_source if self.cfg.browse_source in dict(mb.SOURCES).values() else "modrinth"
        self.ver.configure(values=self._version_values())
        profile_changed = False
        if self.ver.get().startswith("Profil"):
            new = self._version_values()[0]
            profile_changed = new != self.ver.get()
            self.ver.set(new)
        if not self._started or wanted != self.source or profile_changed:
            self._started = True
            self.source = wanted
            self._style_sources()
            self._load_cats()
            self.search()
            threading.Thread(target=self._load_versions, daemon=True).start()

    def _load_versions(self):
        vs = be.supported_versions()

        def apply():
            cur = self.ver.get()
            self.ver.configure(values=self._version_values())
            self.ver.set(cur)

        if vs:
            self.ui(apply)

    # ------------------------------------------------------------------ Quelle / Schluessel
    def _set_source(self, value):
        if value == self.source:
            return
        self.source = value
        self.cfg.browse_source = value
        self.cfg.save()
        self._style_sources()
        self._load_cats()
        self.search()

    def _load_cats(self):
        """Kategorien der gewaehlten Quelle (CurseForge wird live geholt)."""
        self.cats = list(mb.categories_for("modrinth", self.kind))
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
        self.keybox.pack(fill="x", padx=4, pady=(4, 6), before=self.list)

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
        mcv = self._mc_filter()
        self.ver_note.configure(text="" if self.kind != "mod" or mcv == be.MC_VERSION else
                                f"Die Legenden-Insel-Mod gibt es nur fuer {be.MC_VERSION}.")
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
        mcv = self._mc_filter()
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
        what = mb.WHAT[self.kind]
        if total:
            self.info.configure(text=f"{fmt_count(total)} {what} auf {self._source_label()} - "
                                     f"{self.offset} angezeigt", text_color=MUTED)
        else:
            self.info.configure(text=f"Keine {what} gefunden.", text_color=MUTED)
        if self.offset < total:
            self.more.pack(pady=10)

    # ------------------------------------------------------------------ Karten
    def _card(self, h: dict):
        source_color = SOURCE_COLORS.get(self.source, AQUA)
        edge_color = lerp_color(PANEL_HI, source_color, 0.24)
        row = ctk.CTkFrame(self.list, fg_color=PANEL, corner_radius=15, border_width=1, border_color=edge_color)
        row.pack(fill="x", padx=4, pady=5)
        ctk.CTkFrame(row, width=3, corner_radius=2,
                     fg_color=lerp_color(PANEL_HI, source_color, 0.52)).pack(
            side="left", fill="y", padx=(1, 0), pady=12)
        ph = _placeholder(h["title"][:1])
        self.images.append(ph)
        img = ctk.CTkLabel(row, text="", image=ph, width=56, height=56)
        img.pack(side="left", padx=(10, 9), pady=10)
        right = ctk.CTkFrame(row, fg_color="transparent")
        right.pack(side="right", padx=(8, 12))
        ctk.CTkLabel(right, text=f"{fmt_count(h['downloads'])}", text_color=CREAM,
                     font=("Segoe UI", 11, "bold")).pack(anchor="e", pady=(8, 0))
        ctk.CTkLabel(right, text="DOWNLOADS", text_color=MUTED,
                     font=("Segoe UI", 8, "bold")).pack(anchor="e", pady=(0, 5))
        btn = AnimButton(right, width=130, height=32, corner_radius=9, command=lambda x=h: self._click(x))
        btn.pack(anchor="e", pady=(0, 8))
        self.buttons[h["slug"]] = btn
        self.hits[h["slug"]] = h
        mid = ctk.CTkFrame(row, fg_color="transparent")
        mid.pack(side="left", fill="x", expand=True, pady=9)
        wrap = max(190, min(360, self.winfo_width() - 300))
        ctk.CTkLabel(mid, text=h["title"], font=("Segoe UI", 14, "bold"), text_color=CREAM, anchor="w",
                     justify="left", wraplength=min(320, wrap)).pack(fill="x")
        ctk.CTkLabel(mid, text=f"von {str(h.get('author') or 'Unbekannt')[:28]}", text_color=source_color,
                     font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x", pady=(1, 2))
        ctk.CTkLabel(mid, text=h["desc"][:110], text_color=MUTED, anchor="w", justify="left",
                     wraplength=wrap, font=("Segoe UI", 10)).pack(fill="x", pady=(0, 4))
        chips = ctk.CTkFrame(mid, fg_color="transparent")
        chips.pack(fill="x")
        for t in (h.get("tags") or [])[:3]:
            ctk.CTkLabel(chips, text=str(t).replace("-", " ").capitalize(), fg_color=PANEL_HI, text_color=CREAM,
                         corner_radius=7, font=("Segoe UI", 10), height=20).pack(side="left", padx=(0, 5))
        self._style(h["slug"])
        if h["icon_url"]:
            threading.Thread(target=self._load_icon, args=(img, h["icon_url"], self.gen), daemon=True).start()

    def _load_icon(self, label, url, gen):
        path = mb.icon_file(url, 56)
        if not path:
            return

        def apply():
            if gen != self.gen:
                return
            try:
                im = Image.open(path)
                im.load()
                ci = ctk.CTkImage(light_image=im, dark_image=im, size=(56, 56))
                self.images.append(ci)
                label.configure(image=ci)
            except Exception:  # noqa: BLE001
                pass

        self.ui(apply)

    def _is_installed(self, h: dict) -> bool:
        if self.kind == "pack":
            return bool(modpacks.installed_profile(self.cfg, h))
        if self.kind in packfiles.KINDS:
            return bool(packfiles.installed(self.cfg, h, self.kind))
        return mb.is_added(self.cfg, h["slug"])

    def _style(self, slug):
        btn = self.buttons.get(slug)
        if btn is None:
            return
        h = self.hits.get(slug, {"slug": slug})
        if slug in self.installing:
            btn.configure(text="Laedt ...", fg_color=PANEL_HI, hover_color=PANEL_HI, text_color=MUTED)
        elif self._is_installed(h):
            btn.configure(text="✔ Installiert" if self.kind != "mod" else "✔ Hinzugefuegt", fg_color=PANEL_HI,
                          hover_color=CORAL if self.kind == "mod" else PANEL_HI, text_color=GOLD)
        elif self.kind == "pack" and not h.get("compatible", True):
            btn.configure(text="Andere Version", fg_color=PANEL_HI, hover_color=PANEL_HI, text_color=MUTED)
        else:
            btn.configure(text="↓ INSTALLIEREN" if self.kind != "mod" else "↓ HINZUFUEGEN", fg_color=AQUA,
                          hover_color=CREAM, text_color=ON_AQUA)

    def _click(self, h):
        if self.kind == "mod":
            self._toggle(h)
        else:
            self._install(h)

    def _toggle(self, h):
        if mb.is_added(self.cfg, h["slug"]):
            mb.remove_extra(self.cfg, h["slug"])
        else:
            mb.add_extra(self.cfg, h)
        self._style(h["slug"])
        if self.on_change:
            self.on_change()

    # ------------------------------------------------------------------ Installieren (Modpack, Pakete, Shader)
    def _install(self, h):
        slug = h["slug"]
        if slug in self.installing or self._is_installed(h):
            return
        if self.kind == "pack" and not h.get("compatible", True):
            self.info.configure(text=f"'{h['title']}' ist nicht fuer Fabric ab Minecraft {be.MIN_MC} gebaut - "
                                     "der Launcher kann es nicht installieren.", text_color=GOLD)
            return
        if self.busy_check and self.busy_check():
            self.info.configure(text="Waehrend des Spielstarts geht das nicht.", text_color=CORAL)
            return
        self.installing.add(slug)
        self._style(slug)
        curseforge.KEY = self.cfg.eff_cf_key
        kind = self.kind

        def progress(frac, text):
            self.ui(lambda: self.info.configure(text=f"{h['title']}: {text} ({int(frac * 100)} %)",
                                                text_color=AQUA))

        def work():
            ok = False
            try:
                if kind == "pack":
                    pr = modpacks.install(self.cfg, h, progress)
                    n = len(pr["pack"].get("problems", []))
                    msg = (f"'{pr['name']}' ist installiert und als Profil ausgewaehlt - jetzt bei Spielen starten."
                           + (f" {n} Mods konnten nicht geladen werden (siehe Protokoll)." if n else ""))
                else:
                    rec = packfiles.install(self.cfg, h, kind, progress)
                    msg = (f"'{rec['title']}' ist im Profil '{self.cfg.profile['name']}' installiert. "
                           + ("Ressourcenpakete schaltest du in Meine Mods oder im Spiel ein."
                              if kind == "resource" else "Shader brauchen die Mod Iris (Mods-Reiter).")
                           + ("" if rec["exact"] else f" Hinweis: Fuer Minecraft {rec['mc']} gibt es keine "
                                                      "passende Version - es nimmt die neueste."))
                ok, color = True, AQUA
            except modpacks.PackError as e:
                msg, color = str(e), CORAL
            except Exception as e:  # noqa: BLE001
                be.append_log(f"[Installieren] {e!r}")
                msg, color = f"Installation fehlgeschlagen ({e.__class__.__name__}).", CORAL

            def done():
                self.installing.discard(slug)
                self._style(slug)
                self.info.configure(text=msg, text_color=color)
                if ok and self.on_change:
                    self.on_change()

            self.ui(done)

        threading.Thread(target=work, daemon=True).start()
