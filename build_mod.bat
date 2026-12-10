@echo off
rem Baut die HUD-Mod. Ergebnis: mod\build\libs\legendeninsel-0.1.0.jar
cd /d "%~dp0mod"
if exist gradlew.bat (
  call gradlew.bat build
) else (
  where gradle >nul 2>nul
  if errorlevel 1 (
    echo Weder gradlew noch gradle gefunden. Installiere Gradle 8.5+ und JDK 17 - siehe README.
    pause
    exit /b 1
  )
  gradle build
)
pause
