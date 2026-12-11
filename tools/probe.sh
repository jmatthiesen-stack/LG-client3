#!/bin/bash
# Recherche-Hilfe (nur CI): baut den Fabric-Beispielmod fuer 26.3, damit Loom Minecraft laedt,
# und listet danach per javap die oeffentliche API der in tools/probe_classes.txt genannten Klassen.
set -e
git clone --depth 1 https://github.com/FabricMC/fabric-example-mod /tmp/ex
cd /tmp/ex
chmod +x gradlew
./gradlew build -x test --no-daemon -q 2>&1 | tail -5 || true
echo "=== JARS"
find / -name "*.jar" \( -path "*loom*" -o -path "*.gradle*" \) \( -iname "*minecraft*" -o -iname "fabric-*" \) 2>/dev/null | grep -v "/wrapper/" | head -60
