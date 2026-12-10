#!/usr/bin/env bash
# Baut die HUD-Mod. Ergebnis: mod/build/libs/legendeninsel-0.1.0.jar
cd "$(dirname "$0")/mod"
if [ -x ./gradlew ]; then
  ./gradlew build
elif command -v gradle >/dev/null 2>&1; then
  gradle build
else
  echo "Weder gradlew noch gradle gefunden. Installiere Gradle 8.5+ und JDK 17 (siehe README)."
  exit 1
fi
