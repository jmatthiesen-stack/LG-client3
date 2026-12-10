# Legenden Insel ohne Python / Java auf deinem PC

Du installierst nichts. GitHub (kostenlos) baut dir die fertige `LegendenInsel.exe` samt HUD-Mod.

1. Konto auf <https://github.com> anlegen, oben rechts **+ → New repository**, Name z. B. `legendeninsel`, **Private**, erstellen.
2. **uploading an existing file** klicken und den **Inhalt** dieses Ordners (launcher, mod, tests, .github, requirements.txt ...) hineinziehen, **Commit changes**.
   Falls `.github` fehlt: **Add file → Create new file**, Name `.github/workflows/build.yml` eingeben und den Inhalt der Datei einfügen.
3. Reiter **Actions** → links „Windows-Paket bauen“ → **Run workflow**. Nach ca. 5-10 Minuten ist der Lauf grün.
4. Den Lauf öffnen, unten bei **Artifacts** `LegendenInsel-Windows` herunterladen und entpacken.
5. `LegendenInsel.exe` doppelklicken (Windows-Warnung: „Weitere Informationen → Trotzdem ausführen“). Die `.jar` im selben Ordner lassen.
6. Im Launcher Azure-Client-ID eintragen (siehe README, Schritt 1) – das braucht ebenfalls nichts Installiertes, nur den Browser.
