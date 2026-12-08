#!/usr/bin/env bash
# Installiert App und Test-APK, die schon gebaut sind, im laufenden Emulator (ohne Gradle).
#   tools/ci/apks_installieren.sh ORDNER
# ORDNER ist aufgebaut wie android/app/build/outputs/apk/ – so kommt er auch aus dem Artefakt
# „emulator-apks“ des Workflows android-emulator.yml.
set -euo pipefail
apks=${1:?Ordner mit den APKs fehlt}
for apk in debug/app-debug.apk androidTest/debug/app-debug-androidTest.apk; do
  [ -f "$apks/$apk" ] || { echo "::error title=APK fehlt::$apks/$apk"; exit 1; }
  adb install -r -t "$apks/$apk"
done
