#!/bin/sh
# Ersatz für mt.exe (Manifest-Werkzeug des Windows SDK), nur zum Übersetzen unter Linux und macOS (windows/StundenplanWidget.csproj
# setzt ihn dort als ManifestTool). Es führt nichts zusammen, sondern kopiert das erste Manifest; die ausgelieferte Datei entsteht
# nie so, sondern unter Windows (CI) mit dem echten Werkzeug.
ein=""; aus=""
while [ $# -gt 0 ]; do
  case "$1" in
    -manifest) ein="$2"; shift ;;
    -out:*) aus="${1#-out:}" ;;
  esac
  shift
done
[ -n "$ein" ] && [ -n "$aus" ] || { echo "manifest-ersatz.sh: -manifest und -out: erwartet" >&2; exit 2; }
cp "$ein" "$aus"
