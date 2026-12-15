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
standard@2026-11-09T09:50
winter@2027-01-18T09:50
fruehling@2027-04-12T09:50
sommer@2027-06-14T09:50
herbst@2026-10-12T09:50
advent@2026-12-06T09:50
advent_werktag@2026-12-01T09:50
weihnachten@2026-12-29T09:50
neujahr@2027-01-01T09:50
chanukka@2026-12-07T09:50
ramadan@2027-02-09T09:50
zuckerfest@2027-03-10T09:50
geburtstag@2026-11-09T09:50
weltraum@2026-11-09T09:50
ozean@2026-11-09T09:50
dschungel@2026-11-09T09:50
einhorn@2026-11-09T09:50
lava@2026-11-09T09:50
goth@2026-11-09T09:50
"
# „Nächste Stunde“ über den Tag und klein (Name@Zeit:Breite×Höhe in dp, WidgetBilder.naechsteStundeZustaende), Montag mit dem Bilderplan des Mock-Servers
# (Zustände mit „schluss“ im Namen: Abruf um 15:50, nicht um 09:50);
# nur bei „standard“, hinter dem Strich das Design
ZUSTAENDE="wochenende@2026-11-14T10:00:300x260 vorher@2026-11-09T07:30:300x260 pause@2026-11-09T09:40:300x260 pause_aenderung@2026-11-09T10:40:300x260 schluss@2026-11-09T16:00:300x260
gestern@2026-11-09T09:50:300x260 weltraum-weltraum@2026-11-09T09:50:300x260 goth-goth@2026-11-09T10:40:300x260
klein@2026-11-09T09:50:146x146 klein_pause@2026-11-09T09:40:146x146 klein_aenderung@2026-11-09T10:40:146x146
klein_schluss@2026-11-09T16:00:146x146 klein_gestern@2026-11-09T09:50:146x146 klein_aenderung_gestern@2026-11-09T10:40:146x146
klein_jetzt_aenderung@2026-11-09T11:50:146x146 klein_jetzt_aenderung_gestern@2026-11-09T11:50:146x146
klein_einkind@2026-11-09T09:50:146x146 klein_einkind_gestern@2026-11-09T10:40:146x146
mittel@2026-11-09T09:50:300x146 mittel_aenderung@2026-11-09T10:40:300x146 mittel_aenderung_gestern@2026-11-09T10:40:300x146"
zustaende=""
if [ $# -eq 0 ] || [[ " $* " == *" standard "* ]]; then zustaende=$(printf '%s' "$ZUSTAENDE" | tr -s ' \n' ','); fi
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
  # Der Emulator erreicht den Mock erst, wenn sein Netz steht (nicht schon bei „Boot completed“) – sonst ConnectException in mockStellen
  bash "$werkzeuge/ci/emulator_netz.sh" warten "http://10.0.2.2:$PORT" 240 || exit 1
  if [ "$modus" = dunkel ]; then adb shell cmd uimode night yes; else adb shell cmd uimode night no; fi
  sleep 3
  out=$(adb shell am instrument -w -e class de.stundenplanwidget.app.WidgetBilder -e bilder "$modus" \
        -e motive "$wahl" ${zustaende:+-e zustaende "$zustaende"} -e mock "http://10.0.2.2:$PORT" \
        de.stundenplanwidget.app.test/androidx.test.runner.AndroidJUnitRunner | tr -d '\r')
  echo "$out"
  echo "$out" | grep -q "^OK (1 test)" || { echo "Bilder ($modus) fehlgeschlagen"; exit 1; }
done
adb shell cmd uimode night no
for f in $(adb shell run-as de.stundenplanwidget.app ls files/bilder | tr -d '\r'); do
  adb exec-out run-as de.stundenplanwidget.app cat "files/bilder/$f" > "app/build/bilder/$f"
done
ls app/build/bilder
