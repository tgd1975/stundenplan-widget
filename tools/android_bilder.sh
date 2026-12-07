#!/usr/bin/env bash
# Erzeugt die Bilder der Android-Widgets im laufenden Emulator, hell und dunkel, nach
# android/app/build/bilder/ (Test WidgetBilder gegen tools/mock_untis.py auf Port 8765).
# Aufruf aus der CI (android-emulator.yml, Android 15) oder lokal mit laufendem Emulator.
set -euo pipefail
cd "$(dirname "$0")/../android"
./gradlew --no-daemon installDebug installDebugAndroidTest
mkdir -p app/build/bilder
for modus in hell dunkel; do
  if [ "$modus" = dunkel ]; then adb shell cmd uimode night yes; else adb shell cmd uimode night no; fi
  sleep 3
  out=$(adb shell am instrument -w -e class de.stundenplanwidget.app.WidgetBilder -e bilder "$modus" \
        -e mock http://10.0.2.2:8765 de.stundenplanwidget.app.test/androidx.test.runner.AndroidJUnitRunner | tr -d '\r')
  echo "$out"
  echo "$out" | grep -q "^OK (1 test)" || { echo "Bilder ($modus) fehlgeschlagen"; exit 1; }
done
adb shell cmd uimode night no
for f in $(adb shell run-as de.stundenplanwidget.app ls files/bilder | tr -d '\r'); do
  adb exec-out run-as de.stundenplanwidget.app cat "files/bilder/$f" > "app/build/bilder/$f"
done
ls -l app/build/bilder
