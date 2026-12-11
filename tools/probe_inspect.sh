#!/bin/bash
# Listet Klassen und javap-Signaturen aus Minecraft 26.3 und Fabric API (nur CI-Recherche).
MC=$(find /tmp/ex/.gradle/loom-cache -name "*.jar" 2>/dev/null | tr '\n' ':')
FAPI=$(find /home/runner/.gradle/caches/modules-2 -name "*.jar" -path "*net.fabricmc*" ! -name "*sources*" 2>/dev/null | tr '\n' ':')
DEOBF=$(find / -name "minecraft-clientonly-deobf-26.3.jar" 2>/dev/null | head -1)
CP="$DEOBF:$MC$FAPI"
echo "=== DEOBF $DEOBF"
echo "=== FIND"
while read -r pat; do
  [ -z "$pat" ] && continue
  echo "--- $pat"
  for j in $DEOBF $(echo $FAPI | tr ':' ' '); do
    unzip -l "$j" 2>/dev/null | awk '{print $4}' | grep -E "$pat" | sed "s|^|[$(basename $j | cut -c1-28)] |"
  done | head -60
done < tools/probe_find.txt
echo "=== JAVAP"
while read -r cls; do
  [ -z "$cls" ] && continue
  echo "##### $cls"
  javap -public -cp "$CP" "$cls" 2>&1 | head -420
done < tools/probe_classes.txt
