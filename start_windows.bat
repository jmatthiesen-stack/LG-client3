@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python wurde nicht gefunden. Es wird die Download-Seite geoeffnet.
  echo Installiere Python 3.12 und setze beim Installieren den Haken "Add python.exe to PATH".
  echo Danach diese Datei erneut doppelklicken.
  start https://www.python.org/downloads/
  pause
  exit /b 1
)
py -3 -m pip install -r requirements.txt --quiet
if errorlevel 1 (
  echo Installation der Abhaengigkeiten fehlgeschlagen. Ist Python 3.10+ installiert und das Internet da?
  pause
  exit /b 1
)
py -3 launcher\main.py
