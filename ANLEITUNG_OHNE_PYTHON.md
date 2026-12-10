# Legenden Insel ohne Python / Java auf deinem PC

Du installierst nichts. GitHub (kostenlos) baut dir die fertige `LegendenInsel.exe` samt HUD-Mod.

1. Konto auf <https://github.com> anlegen, oben rechts **+ → New repository**, Name z. B. `legendeninsel`, **Private**, erstellen.
2. **uploading an existing file** klicken und den **Inhalt** dieses Ordners (launcher, mod, tests, .github, requirements.txt ...) hineinziehen, **Commit changes**.
   Falls `.github` fehlt: **Add file → Create new file**, Name `.github/workflows/build.yml` eingeben und den Inhalt der Datei einfügen.
3. **Prüfen, ob die Build-Anleitung angekommen ist:** Im Repository muss es den Ordner `.github` → `workflows` → `build.yml` geben
   (versteckte Ordner werden beim Hochladen oft übersehen). Fehlt er:
   **Add file → Create new file**, oben im Namensfeld genau `.github/workflows/build.yml` eintippen (beim Tippen von `/`
   entstehen die Ordner), den Inhalt der Datei `github-workflow-zum-einfuegen.yml` aus diesem Paket hineinkopieren und **Commit changes**.
4. Reiter **Actions**. Sobald `build.yml` existiert, startet der Bau von selbst (er läuft bei jedem Hochladen). Falls Actions
   nach „Workflows aren't being run“ fragt: **I understand my workflows, go ahead and enable them**. Zusätzlich links
   „Windows-Paket bauen“ → **Run workflow** (erscheint nur, wenn die Datei im Hauptzweig `main` liegt). Dauer ca. 5-10 Minuten, am Ende grün.
5. Den Lauf öffnen, unten bei **Artifacts** `LegendenInsel-Windows` herunterladen und entpacken.
6. `LegendenInsel.exe` doppelklicken (Windows-Warnung: „Weitere Informationen → Trotzdem ausführen“). Die `.jar` im selben Ordner lassen.
7. Im Launcher Azure-Client-ID eintragen (siehe README, Schritt 1) – das braucht ebenfalls nichts Installiertes, nur den Browser.
