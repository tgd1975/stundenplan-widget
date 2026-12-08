#!/usr/bin/env bash
# Geräte-Tests im laufenden Emulator mit fertig gebauten APKs, ohne Gradle (Workflow android-emulator.yml).
#   tools/ci/android_tests.sh APK-ORDNER MOCK-URL BERICHT-ORDNER
# Im Bericht-Ordner liegen danach die Rohausgabe (instrument.txt) und TEST-geraet.xml.
# Ob der Lauf grün ist, entscheidet tools/ci/instrument_pruefen.py: am instrument selbst endet immer mit 0.
# Bei Rot folgen Logcat und crash.txt, die App bleibt installiert. Bei Grün wird beides deinstalliert,
# damit danach nichts von den Tests übrig ist (wie bei connectedDebugAndroidTest).
set -euo pipefail
apks=${1:?APK-Ordner fehlt}
mock=${2:?Adresse des Mock-Servers fehlt}
berichte=${3:?Ordner für den Bericht fehlt}
hier=$(cd "$(dirname "$0")" && pwd)
app=de.stundenplanwidget.app

bash "$hier/apks_installieren.sh" "$apks"
# Gradle reicht dieses Argument bei connectedDebugAndroidTest selbst durch (app/build.gradle.kts)
fiktiv=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["server"])' \
         "$hier/../../gemeinsam/fiktiv.json")
mkdir -p "$berichte"
rm -f "$berichte/instrument.txt" "$berichte/TEST-geraet.xml"
adb shell am instrument -r -w -e mock "$mock" -e fiktiverServer "$fiktiv" \
    "$app.test/androidx.test.runner.AndroidJUnitRunner" | tee "$berichte/instrument.txt" ||
  echo "adb: am instrument endete mit Fehler"

if ! python3 "$hier/instrument_pruefen.py" "$berichte/instrument.txt" --bericht "$berichte"; then
  echo "===== Logcat (Absturz) ====="
  adb logcat -d -v brief AndroidRuntime:E StundenplanWidget:E TestRunner:E '*:S' | tail -150 || true
  echo "===== crash.txt ====="
  adb shell run-as "$app" cat files/crash.txt || true
  exit 1
fi
adb uninstall "$app.test"
adb uninstall "$app"
