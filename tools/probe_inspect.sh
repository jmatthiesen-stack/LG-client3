#!/bin/bash
# Zweiter Teil: javap und Klassensuche auf allen gefundenen Jars.
JARS=$(find / -name "*.jar" -path "*fabric-loom*" 2>/dev/null | grep -iE "minecraft.*(merged|client|mapped|named|common)" | head -5)
API=$(find / -name "fabric-*-26.3*.jar" -o -name "fabric-*0.169*.jar" 2>/dev/null | grep -v sources | head -80)
CP=$(echo $JARS $API | tr ' ' ':')
echo "=== CLASSPATH"; echo $CP | tr ':' '\n'
echo "=== FIND"
while read -r pat; do
  [ -z "$pat" ] && continue
  echo "--- $pat"
  for j in $JARS $API; do unzip -l "$j" 2>/dev/null | awk '{print $4}' | grep -E "$pat" | sed "s|^|[$(basename $j)] |"; done | head -40
done < tools/probe_find.txt 2>/dev/null || true
echo "=== JAVAP"
while read -r cls; do
  [ -z "$cls" ] && continue
  echo "##### $cls"
  javap -public -cp "$CP" "$cls" 2>&1 | head -150
done < tools/probe_classes.txt 2>/dev/null || true
