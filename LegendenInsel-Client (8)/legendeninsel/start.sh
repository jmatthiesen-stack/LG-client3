#!/usr/bin/env bash
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt --quiet || { echo "Abhaengigkeiten konnten nicht installiert werden."; exit 1; }
python3 launcher/main.py
