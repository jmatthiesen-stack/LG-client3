# Legenden Insel – dein persönlicher Minecraft-Client

Desktop-Launcher mit Microsoft-Login, Design im Insel-Look, automatischem Mod-Sync (Modrinth)
und einer eigenen Fabric-Mod (HUD, Mod-Menü, Hauptmenü). Minecraft **Java Edition 1.20.1**, Fabric.

Nur für den persönlichen Gebrauch. Du brauchst ein gekauftes Minecraft-Java-Konto.

## Was ist drin

| Teil | Inhalt |
|---|---|
| Launcher (`launcher/`) | Login mit Microsoft, Play-Button, Mod-Liste mit Schaltern, RAM-Regler, Fortschrittsanzeige |
| Mod-Katalog (automatisch von Modrinth) | Sodium, Lithium, FerriteCore, Entity Culling, ImmediatelyFast, Sodium Extra, Dynamic FPS, Zoomify, AppleSkin, Xaero's Minimap, Mod Menu, Mouse Tweaks, No Chat Reports, 3D Skin Layers (optional: Inventory Profiles Next, Not Enough Animations, Iris) |
| Eigene Mod (`mod/`) | FPS, CPS, Ping, Koordinaten, Uhrzeit, Keystrokes, Armor-Status, Potion-Status, Toggle Sprint, eigenes Hauptmenü, Mod-Menü (Rechte Shift), HUD-Editor per Drag & Drop |

## Einrichtung (einmalig)

### Schritt 1 (nur du als Entwickler, einmalig): Azure-App für den Microsoft-Login anlegen

Microsoft erlaubt Launchern den Login nur mit einer eigenen App-Registrierung. Die ID wird **fest in den Launcher eingebaut**:
Danach klickt ein Spieler nur auf „Insel betreten“, der Browser öffnet die Microsoft-Seite, fertig – ohne irgendetwas einzustellen.

1. Öffne <https://portal.azure.com> → **App-Registrierungen** → **Neue Registrierung**.
2. Name: `Legenden Insel`. Kontotypen: **Nur persönliche Microsoft-Konten** (bzw. „Personal Microsoft accounts only").
3. Weiterleitungs-URI: Plattform **Mobil- und Desktopanwendungen** bzw. „Public client", Wert `http://localhost:8765`.
4. Registrieren. Auf der Übersicht die **Anwendungs-(Client-)ID** kopieren.
5. Unter **Authentifizierung** → „Öffentliche Clientflows zulassen" auf **Ja** stellen.
6. Hinweis: Neue Azure-Apps müssen für die Minecraft-Dienste ggf. erst von Mojang freigeschaltet werden
   (Formular: <https://aka.ms/AppRegInfo>). Kommt beim Login „Invalid app registration", ist das der Grund.
   Das dauert einige Tage und lässt sich nicht umgehen.
7. Trage die ID in `launcher/backend.py` bei `DEFAULT_CLIENT_ID = "..."` ein und baue den Launcher neu (GitHub baut ihn von selbst, sobald die Datei hochgeladen ist).
   Zum schnellen Testen geht auch Einstellungen → „Eigene Azure Client-ID“.

### Schritt 2: Launcher starten

Voraussetzung: Python 3.10+ (<https://python.org>, beim Installieren „Add to PATH" anhaken).

- Windows: Doppelklick auf `start_windows.bat`
- Linux/macOS: `./start.sh`

Optional eine echte `LegendenInsel.exe` bauen: `build_exe.bat` (Ergebnis in `dist\`).

### Schritt 3: HUD-Mod bauen (einmalig)

Voraussetzung: **nur JDK 17** (z. B. <https://adoptium.net>). Der Gradle-Wrapper (`mod/gradlew`) liegt bei und
lädt beim ersten Build selbst Gradle 8.5 (Loom 1.5 läuft nicht mit Gradle 9). Internet nötig (Minecraft-Mappings).

- Windows: `build_mod.bat`, Linux/macOS: `./build_mod.sh`
- Ergebnis: `mod/build/libs/legendeninsel-0.1.0.jar` – der Launcher kopiert sie beim Start automatisch in den Mods-Ordner.
- Fertige Mods von dir selbst kannst du als `.jar` in `local_mods/` legen, sie werden mitgeladen.

Falls der Build wegen Versionsnummern meckert: in `mod/gradle.properties` die Werte von <https://fabricmc.net/develop/> für 1.20.1 eintragen.

## Benutzung

1. Launcher öffnen → **Anmelden** (Browser öffnet sich) → bei Microsoft einloggen.
2. Unter **Mods** Schalter nach Wunsch setzen.
3. **INSEL BETRETEN** – beim ersten Start werden Minecraft, Fabric, Java und die Mods geladen.
4. Im Spiel: **Rechte Shift** = Mod-Menü, dort **HUD-Editor** zum Verschieben der Anzeigen.

## Profile & Sparmodus für schwächere PCs

Tab **Profile** (und Auswahl links unten): Jedes Profil hat eigene Mods, Welten, Optionen und eigenen Arbeitsspeicher,
z. B. „Standard“, „PvP“ oder „Bauen“. Neu/Kopie/Umbenennen/Löschen gehen direkt im Tab. Beim Löschen bleibt der Ordner
mit den Welten auf der Festplatte (aus Sicherheit).

**Voreinstellung „Sparsam (schwache PCs)“:** 3 GB RAM (nie mehr als vorher), kurze Sichtweite (6 Chunks), schnelle Grafik,
wenig Partikel, keine Wolken/Entity-Schatten, 60 FPS-Limit und rechenintensive Zusatz-Mods aus (Minimap, 3D-Skin-Layers,
Zoom, AppleSkin, Animationen, Inventar-Sortierung, Iris/Shader). Die Grafikwerte werden einmal beim nächsten Start in
`options.txt` geschrieben – was du danach im Spiel änderst, bleibt.

**Einstellungen → Starter & Leistung:** Launcher-Animationen abschaltbar (spart CPU), Mod-Updates nur alle 24 Stunden
prüfen (weniger Daten, schnellerer Start), Launcher beim Spielstart verkleinern, zusätzliche Java-Argumente.

## Kosmetik (Skins) & Farbschemata

Tab **Kosmetik**: Dein Skin in 3D (mit der Maus drehen, zweite Schicht und schmale Arme schaltbar).
- **PNG-Datei hinzufügen:** eigene Skin-Datei (64×64, max. 24 KB) in deine Skin-Liste legen. Vorher „Schmale Arme“ einstellen, falls es ein Alex-Skin ist.
- **Meinen Skin laden / Skin von Spieler holen:** lädt den Skin von Mojang (Spielername genügt).
- **Diesen Skin tragen:** lädt den angezeigten Skin zu Mojang hoch (Anmeldung nötig). Mojang begrenzt die Wechsel pro Minute.

Einstellungen → **Farbschema**: Insel-Nacht, Dämmerung oder Wald (gilt nach Neustart des Launchers).

## Freunde & Discord

Tab **Freunde**: Liste mit Minecraft-Name, Notiz und Discord-ID. „In Discord öffnen“ öffnet das Profil bzw. die
Direktnachricht im Discord-Programm, „Discord-Server beitreten“ öffnet deinen Einladungslink.
Die Discord-ID bekommst du, wenn du in Discord unter Einstellungen → Erweitert den **Entwicklermodus** einschaltest und
per Rechtsklick auf die Person **Benutzer-ID kopieren** wählst.

**Wichtig:** Discord gibt Launchern die echte Freundesliste und den Online-Status nicht frei (dafür ist eine Genehmigung
durch Discord nötig). Die Liste pflegst du deshalb selbst; eine Online-Anzeige gibt es nicht.

**Status „Spielt Legenden Insel“ (Rich Presence) – nur du als Entwickler, einmalig:**
1. <https://discord.com/developers/applications> → **New Application**, Name z. B. `Legenden Insel` (dieser Name erscheint im Status).
2. Die **Application ID** in `launcher/backend.py` bei `DEFAULT_DISCORD_APP_ID` eintragen, den Einladungslink bei `DEFAULT_DISCORD_INVITE`. Spieler müssen nichts einstellen.
3. Discord-Desktop-Programm muss laufen (nicht der Browser). Im Freunde-Tab **Verbindung testen**.

## Offizieller Server in der Serverliste

In `launcher/backend.py` steht `OFFICIAL_SERVER = {"name": "Legenden Insel", "ip": ""}`. Trage bei `ip` die Adresse deines
Servers ein (z. B. `"play.beispiel.de"`). Bei jedem Start schreibt der Launcher ihn mit goldenem Haken ganz oben in die
Serverliste (`servers.dat`); andere Einträge bleiben erhalten. Löscht jemand den Eintrag im Spiel, ist er beim nächsten
Start wieder da.

## Fehlersuche

- Alles, was beim Start passiert (Launcher und Spiel), steht in `latest.log` – im Launcher: **Einstellungen → Protokoll öffnen**.
- „Invalid app registration“ beim Login: Azure-App noch nicht von Mojang freigeschaltet (Schritt 1, Punkt 6).
- Login hängt: im Launcher auf **Login abbrechen** klicken und neu versuchen.
- Kein Internet: Der Launcher startet eine bereits installierte Version trotzdem (Offline-Start).
- Es wird immer nur die neueste `legendeninsel-*.jar` geladen, alte Versionen werden automatisch entfernt.
- Tests der Launcher-Logik (ohne Internet): `python -m unittest discover -s tests -v`

## Server-Regeln

Viele Server verbieten Zusatz-Mods. Erlaubt sind meist reine Performance- und Anzeige-Mods
(Sodium, Lithium, FPS/CPS, Keystrokes, Armor-Status). Minimap, Zoom und Toggle Sprint sind
auf manchen Netzwerken verboten. Prüfe die Regeln deines Servers und schalte Mods im Launcher ab.

## Ordner

```
legendeninsel/
├─ launcher/        Python-Launcher (main.py, backend.py, theme.py)
├─ mod/             Fabric-Mod (Gradle-Projekt, inkl. gradlew)
├─ tests/           Tests für den Launcher-Kern
├─ local_mods/      eigene .jar-Dateien (optional)
├─ start_windows.bat / start.sh / build_exe.bat / build_mod.bat / build_mod.sh
└─ requirements.txt
```

Spieldaten liegen unter `%APPDATA%\LegendenInsel` (Windows) bzw. `~/.local/share/LegendenInsel`.
