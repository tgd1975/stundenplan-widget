#!/usr/bin/env bash
# Sperrbildschirm am Emulator mit Android 16 QPR2 (GU-10, SB-3): Welche Widgets der App bietet das System am Sperrbildschirm an?
#   tools/ci/android_sperrbildschirm.sh APK-ORDNER AUSGABE-ORDNER
# APK-ORDNER ist aufgebaut wie android/app/build/outputs/apk/. Der Lauf
#   1. schaltet die Widgets am Sperrbildschirm im Emulator ein (der Emulator-Abzug von SystemUI hat sie ausgeschaltet),
#   2. öffnet am gesperrten Gerät die Auswahl „Lock screen widgets“ und liest sie mit uiautomator aus,
#   3. prüft sie gegen den Quelltext (tools/ci/sperrbildschirm_pruefen.py): genau die erlaubten Widgets, keines der gesperrten,
#   4. legt „Nächste Stunde“ an den Sperrbildschirm und fotografiert ihn.
# Bilder (hell und dunkel) und die Abzüge landen im AUSGABE-ORDNER. Nur für den Emulator mit Root (google_apis), nie für ein Gerät.
# Dafür gilt: Das ist Test-Umgebung, kein Teil der App – die App selbst bekommt weder Schalter noch Rückfall (SI-1 bis SI-12).
set -euo pipefail
apks=${1:?APK-Ordner fehlt}
aus=${2:?Ausgabeordner fehlt}
hier=$(cd "$(dirname "$0")" && pwd)
wurzel=$(cd "$hier/../.." && pwd)
res=$wurzel/android/app/src/main/res
manifest=$wurzel/android/app/src/main/AndroidManifest.xml
pruefer=$hier/sperrbildschirm_pruefen.py
PIN=1234
mkdir -p "$aus"
rm -f "$aus"/*
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

fehler() { echo "::error title=Sperrbildschirm::$*" >&2; }

abzug() { # uiautomator-Abzug nach $1; schlägt manchmal fehl, solange sich der Bildschirm bewegt
  adb shell uiautomator dump /sdcard/u.xml > /dev/null 2>&1 && adb exec-out cat /sdcard/u.xml > "$1"
}

finde() { # finde TEXT [Sekunden] [--enthaelt]: schreibt „x y“ der Mitte; wartet bis zu so vielen Sekunden
  local text=$1 sek=${2:-30} i
  local zusatz=()
  [ $# -gt 2 ] && zusatz=("${@:3}")
  for ((i = 0; i < sek; i++)); do
    if abzug "$tmp/a.xml" && python3 "$pruefer" suche "$tmp/a.xml" "$text" "${zusatz[@]}"; then return 0; fi
    sleep 1
  done
  [ -z "${STILL:-}" ] || return 1   # vielleicht(): ein Fehlen ist kein Fehler
  fehler "\"$text\" erscheint nicht"
  cp "$tmp/a.xml" "$aus/fehler-abzug.xml" 2> /dev/null || true
  adb exec-out screencap -p > "$aus/fehler.png" || true
  return 1
}

tippe() { local p x y; p=$(finde "$@") || return 1; read -r x y <<< "$p"; adb shell input tap "$x" "$y"; }

# Bildschirmgröße: Wischen und Tippen auf Flächen, die uiautomator nicht ausgibt, rechnen mit Anteilen davon
bildmass=$(adb shell wm size | tr -d '\r' | sed -n 's/.*: *\([0-9]*\)x\([0-9]*\).*/\1 \2/p' | tail -1)
read -r B H <<< "$bildmass"
[ -n "${H:-}" ] || { fehler "Bildschirmgröße unbekannt"; exit 1; }
wischen() { adb shell input swipe "$(($1 * B / 100))" "$(($2 * H / 100))" "$(($3 * B / 100))" "$(($4 * H / 100))" "${5:-300}"; }
auf_der_flaeche() { adb shell dumpsys activity service SystemUIService 2> /dev/null | grep -q 'isOnGlanceableHub=true'; }

notfalls() { # notfalls TEXT PROZENT-X PROZENT-Y: tippt auf TEXT; steht er nicht im Abzug (manche Flächen von SystemUI melden nichts), auf die Stelle
  local p x y
  if p=$(STILL=1 finde "$1" 10); then read -r x y <<< "$p"; else x=$(($2 * B / 100)); y=$(($3 * H / 100)); fi
  adb shell input tap "$x" "$y"
}

vielleicht() { # vielleicht TEXT: tippt darauf, wenn es innerhalb von 6 s erscheint; sonst nichts
  local x y
  if read -r x y <<< "$(STILL=1 finde "$1" 6)" && [ -n "$y" ]; then adb shell input tap "$x" "$y"; sleep 1; fi
}

foto() { # foto NAME: NAME-<modus>.png vom Bildschirm, im Modus, in dem der Durchlauf gerade läuft
  adb exec-out screencap -p > "$aus/$1-$modus.png"
}

systemui_bereit() { # wartet, bis SystemUI die Widgets am Sperrbildschirm eingeschaltet meldet
  local i
  for i in $(seq 1 60); do
    adb shell dumpsys activity service SystemUIService 2> /dev/null | grep -q 'sysui_flag_communal_service_enabled: true' && return 0
    sleep 2
  done
  fehler "SystemUI hat die Widgets am Sperrbildschirm nicht eingeschaltet"
  return 1
}

# --- Gerät ---------------------------------------------------------------------------------------------------------
sdk=$(adb shell getprop ro.build.version.sdk_full | tr -d '\r')
{
  echo "Android $(adb shell getprop ro.build.version.release | tr -d '\r'), SDK_INT $(adb shell getprop ro.build.version.sdk | tr -d '\r'), voll $sdk"
  adb shell getprop ro.build.fingerprint | tr -d '\r'
} | tee "$aus/geraet.txt"
case "$sdk" in
  36.[1-9]*|3[7-9]*|[4-9]*) ;;
  *) fehler "Android 16 QPR2 (SDK 36.1) oder neuer nötig, dieses Gerät hat $sdk"; exit 1 ;;
esac
adb install -r -t "$apks/debug/app-debug.apk"

# Der Emulator-Abzug hat die Widgets am Sperrbildschirm nicht an (config_communalServiceEnabled, SystemUI); mit Root an.
adb root > /dev/null
adb wait-for-device
adb shell cmd overlay fabricate --target com.android.systemui --name sperrbildschirm_dienst \
  'com.android.systemui:bool/config_communalServiceEnabled' 0x12 0xffffffff
adb shell cmd overlay fabricate --target com.android.systemui --name sperrbildschirm_wischen \
  'com.android.systemui:bool/config_swipeToOpenGlanceableHub' 0x12 0xffffffff
adb shell cmd overlay enable --user 0 com.android.shell:sperrbildschirm_dienst
adb shell cmd overlay enable --user 0 com.android.shell:sperrbildschirm_wischen
adb shell settings put secure glanceable_hub_enabled 1
adb shell svc power stayon true
adb shell settings put system screen_off_timeout 1800000
adb shell pkill -f com.android.systemui || true
systemui_bereit

# Gesperrt (ohne Sperre gibt es keinen Sperrbildschirm mit Widgets)
adb shell locksettings set-disabled false
adb shell locksettings clear --old "$PIN" > /dev/null 2>&1 || true   # ein früherer Lauf auf demselben Gerät
adb shell locksettings set-pin "$PIN"

# --- Ein Durchlauf je Modus (hell, dunkel): sperren, nach links wischen, Auswahl prüfen, Widget anlegen ----------------
durchlauf() {
  modus=$1
  adb shell cmd uimode night "$([ "$modus" = hell ] && echo no || echo yes)"
  # Leere Fläche für Widgets: Ein Durchlauf beginnt immer gleich. Mit der App gehen ihre Widgets von der Fläche.
  adb uninstall de.stundenplanwidget.app > /dev/null 2>&1 || true
  adb install -r -t "$apks/debug/app-debug.apk" > /dev/null
  adb shell pm clear com.android.systemui > /dev/null
  sleep 5
  systemui_bereit
  adb shell input keyevent KEYCODE_SLEEP
  sleep 2
  adb shell input keyevent KEYCODE_WAKEUP
  sleep 3
  local i
  for i in 1 2 3 4 5 6; do
    wischen 96 50 6 50 250
    sleep 3
    auf_der_flaeche && break
  done
  auf_der_flaeche || { fehler "die Fläche für Widgets am Sperrbildschirm öffnet sich nicht"; exit 1; }
  foto sperrbildschirm-1-leer

  # Auswahl „Lock screen widgets“. Die Schaltfläche steht nicht im uiautomator-Abzug der Fläche: Tippen nach Anteilen
  adb shell input tap "$((B / 2))" "$((72 * H / 100))"
  # Kurz nach dem Entsperren verlangt Android die PIN nicht noch einmal
  if STILL=1 finde "Enter PIN" 8 > /dev/null; then
    adb shell input text "$PIN"
    adb shell input keyevent KEYCODE_ENTER
  fi
  # Einmalig meldet SystemUI den Vollbildmodus; dann erst kommt die Auswahl
  for i in 1 2 3 4 5 6 7 8 9 10; do
    vielleicht "Got it"
    abzug "$tmp/a.xml" && python3 "$pruefer" suche "$tmp/a.xml" "Lock screen widgets" > /dev/null && break
    sleep 2
  done
  tippe "Browse" 20
  sleep 2
  local gefunden=0 x y
  for i in $(seq 1 12); do
    abzug "$tmp/a.xml" || { sleep 1; continue; }
    if python3 "$pruefer" suche "$tmp/a.xml" "Stundenplan" > /dev/null; then gefunden=1; break; fi
    wischen 50 79 50 29
    sleep 1
  done
  [ "$gefunden" = 1 ] || { fehler "die App Stundenplan steht nicht in der Auswahl"; exit 1; }
  read -r x y <<< "$(python3 "$pruefer" suche "$tmp/a.xml" "Stundenplan")"
  adb shell input tap "$x" "$y"
  sleep 2
  # Die ganze Gruppe der App durchblättern; jeder Abzug geht in die Prüfung
  # in kleinen Schritten (ein Viertel der Höhe), damit keine Vorschau übersprungen wird
  for i in 0 1 2 3 4 5 6 7 8 9; do
    abzug "$aus/auswahl-$modus-$i.xml" || true
    adb exec-out screencap -p > "$aus/auswahl-$modus-$i.png"
    wischen 50 70 50 45
    sleep 2
  done
  python3 "$pruefer" pruefen "$res" "$manifest" "$aus"/auswahl-"$modus"-*.xml | tee "$aus/pruefung-$modus.txt"

  # Ein erlaubtes Widget an den Sperrbildschirm
  for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
    abzug "$tmp/a.xml" && python3 "$pruefer" suche "$tmp/a.xml" "Nächste Stunde" > /dev/null && break
    wischen 50 45 50 70
    sleep 1
  done
  tippe "Nächste Stunde" 10   # der erste Treffer liegt in der Vorschau des Widgets
  tippe "Add Nächste Stunde widget" 20
  tippe "FERTIG" 30
  vielleicht "Got it"
  notfalls "Done" 83 8
  sleep 3
  foto sperrbildschirm-3-widget
}

durchlauf hell
durchlauf dunkel
adb shell cmd uimode night no
echo "Bilder und Abzüge: $aus"
