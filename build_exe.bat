@echo off
rem Baut LegendenInsel.exe (Ergebnis: dist\LegendenInsel.exe)
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt pyinstaller --quiet
py -3 launcher\appicon.py
py -3 -m PyInstaller --noconfirm --onefile --windowed --name LegendenInsel --icon icon.ico ^
  --collect-all customtkinter --collect-all minecraft_launcher_lib ^
  --paths launcher launcher\main.py
echo.
echo Fertig: dist\LegendenInsel.exe
echo Lege dist\LegendenInsel.exe zusammen mit dem Ordner "mod" (oder legendeninsel-0.1.0.jar) in einen Ordner.
pause
