#!/usr/bin/env bash
# Erzeugt die Bilder der Android-Widgets für die Website im laufenden Emulator, hell und dunkel,
# nach android/app/build/bilder/ (Test WidgetBilder gegen tools/mock_untis.py auf Port 8765).
# Aufruf aus der CI (android-emulator.yml, Android 15) oder lokal mit laufendem Emulator.
#
#   tools/android_bilder.sh                        alle Motive
#   tools/android_bilder.sh standard chanukka      nur diese Designs
#   PORT=18765 tools/android_bilder.sh             Mock-Server auf einem anderen Port
#   APKS=<ordner> tools/android_bilder.sh          fertig gebaute APKs installieren statt Gradle (CI)
#
# Ins Repository kommen sie mit: uv run tools/website_bilder.py
set -euo pipefail
werkzeuge=$(cd "$(dirname "$0")" && pwd)
APKS=${APKS:+$(cd "$APKS" && pwd)}
cd "$werkzeuge/../android"
PORT=${PORT:-8765}

# Design und Zeitpunkt. „standard“ ist ein Schultag ohne Fest und Geburtstag; die anderen liegen so,
# dass das Design gerade gilt (der Test bricht sonst ab).
MOTIVE="
standard@2026-11-09T09:55
winter@2027-01-18T09:55
fruehling@2027-04-12T09:55
sommer@2027-06-14T09:55
herbst@2026-10-12T09:55
advent@2026-12-06T09:55
advent_werktag@2026-12-01T09:55
weihnachten@2026-12-29T09:55
neujahr@2027-01-01T09:55
chanukka@2026-12-07T09:55
ramadan@2027-02-09T09:55
zuckerfest@2027-03-10T09:55
geburtstag@2026-11-09T09:55
weltraum@2026-11-09T09:55
ozean@2026-11-09T09:55
dschungel@2026-11-09T09:55
einhorn@2026-11-09T09:55
lava@2026-11-09T09:55
goth@2026-11-09T09:55
"
wahl=""
for m in $MOTIVE; do
  if [ $# -eq 0 ] || [[ " $* " == *" ${m%%[_@]*} "* ]]; then wahl+="${wahl:+,}$m"; fi
done
[ -n "$wahl" ] || { echo "Kein Motiv für: $*"; exit 1; }

if [ -n "$APKS" ]; then
  bash "$werkzeuge/ci/apks_installieren.sh" "$APKS"
else
  ./gradlew --no-daemon installDebug installDebugAndroidTest
fi
adb shell run-as de.stundenplanwidget.app rm -rf files/bilder
rm -rf app/build/bilder
mkdir -p app/build/bilder
for modus in hell dunkel; do
  if [ "$modus" = dunkel ]; then adb shell cmd uimode night yes; else adb shell cmd uimode night no; fi
  sleep 3
  out=$(adb shell am instrument -w -e class de.stundenplanwidget.app.WidgetBilder -e bilder "$modus" \
        -e motive "$wahl" -e mock "http://10.0.2.2:$PORT" \
        de.stundenplanwidget.app.test/androidx.test.runner.AndroidJUnitRunner | tr -d '\r')
  echo "$out"
  echo "$out" | grep -q "^OK (1 test)" || { echo "Bilder ($modus) fehlgeschlagen"; exit 1; }
done
adb shell cmd uimode night no
for f in $(adb shell run-as de.stundenplanwidget.app ls files/bilder | tr -d '\r'); do
  adb exec-out run-as de.stundenplanwidget.app cat "files/bilder/$f" > "app/build/bilder/$f"
done
ls app/build/bilder
