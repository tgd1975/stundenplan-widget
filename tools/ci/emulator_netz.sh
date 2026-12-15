#!/usr/bin/env bash
# Netz zwischen dem Emulator und dem Mock-Server auf dem Rechner (10.0.2.2) – abwarten, mitschreiben, Befund.
#   tools/ci/emulator_netz.sh warten MOCK-URL [SEKUNDEN]   wartet (Standard 240 s), bis der Emulator den Mock erreicht; sonst Befund und Exit 1
#   tools/ci/emulator_netz.sh start DATEI MOCK-URL         schreibt alle 5 s eine Zeile in DATEI (im Hintergrund, bis „stop“)
#   tools/ci/emulator_netz.sh stop                         beendet das Mitschreiben
#   tools/ci/emulator_netz.sh befund                       gibt den Zustand von Netz und Last im Emulator aus
#
# Warum: Auf Android 15 (API 35) meldet der Emulator „Boot completed“, bevor sein Netz zum Rechner steht. Ein Test, der gleich danach
# den Mock ruft, scheitert dann mit „ConnectException“ (WidgetBilder.mockStellen) oder läuft in die Zeitüberschreitung
# (DeviceSmokeTest.setupAccountLikeAUser) – obwohl der Mock längst antwortet. Die Tests warten deshalb vorher hierauf, und das
# Mitschreiben zeigt, wie lange es dauert und ob das Netz später noch einmal ausfällt.
#
# Geprüft wird vom Emulator aus mit `nc` (toybox, in jedem Android-Abbild) – derselbe Weg wie bei der App: 10.0.2.2 ist der Rechner.
set -euo pipefail

adresse() { # MOCK-URL → „Host Port“ (http://10.0.2.2:8765 → 10.0.2.2 8765)
  local u=${1:?Adresse des Mock-Servers fehlt}
  u=${u#*://}; u=${u%%/*}
  local port=80
  [[ $u == *:* ]] && port=${u##*:}
  echo "${u%%:*} $port"
}

erreichbar() { # $1 Host, $2 Port, $3 Quelladresse (leer = wie das System wählt): antwortet der Mock auf ein GET?
  local aus
  aus=$(adb shell "printf 'GET / HTTP/1.0\r\n\r\n' | nc -w 3 ${3:+-s $3 }$1 $2" 2>/dev/null | tr -d '\r' || true)
  [[ $aus == *HTTP/1* ]]
}

adresse_von() { # $1 Schnittstelle (eth0, wlan0): ihre IPv4-Adresse im Emulator, leer wenn es sie nicht gibt
  adb shell "ip -4 -o addr show dev $1" 2>/dev/null | tr -d '\r' | sed -n 's/.* inet \([0-9.]*\)\/.*/\1/p' | head -1 || true
}

befund() { # jede Zeile für sich: ein leerer Treffer von grep darf den Rest nicht abbrechen
  echo "===== Netz im Emulator ====="
  { adb shell 'ip route; ip -4 addr show | grep -E "inet |^[0-9]+:"' 2>&1 | head -20; } || true
  { adb shell 'ip rule; ip neigh; grep -c . /proc/net/tcp; grep -E "^ *[0-9]+: [0-9A-F:]+ [0-9A-F:]+ 02 " /proc/net/tcp' 2>&1 | head -30; } || true
  { adb shell 'dumpsys connectivity' 2>&1 | grep -E "Active default network|NetworkAgentInfo\{|state:|validated|VALIDATED|Doze|doze" | head -20; } || true
  echo "----- Last und Ruhezustand -----"
  { adb shell 'cat /proc/loadavg; dumpsys deviceidle | grep -E "mState|mLightState|mDeepEnabled|mLightEnabled"; top -b -n 1 -m 8 | tail -10' 2>&1 | head -30; } || true
  echo "----- Logcat Netz -----"
  { adb logcat -d -v time ConnectivityService:W netd:W WifiService:W '*:S' 2>&1 | tail -40; } || true
}

warten() {
  local url=${1:?Adresse des Mock-Servers fehlt} grenze=${2:-240} host port
  read -r host port < <(adresse "$url")
  if ! adb shell 'command -v nc' 2>/dev/null | grep -q nc; then
    echo "::warning title=Emulator-Netz::kein nc im Emulator, das Warten auf $host:$port entfällt"
    return 0
  fi
  local start=$SECONDS
  until erreichbar "$host" "$port"; do
    if (( SECONDS - start >= grenze )); then
      echo "::error title=Emulator-Netz::$host:$port aus dem Emulator nach ${grenze} s nicht erreichbar"
      befund
      return 1
    fi
    (( (SECONDS - start) % 15 == 0 )) && echo "Emulator erreicht $host:$port noch nicht ($((SECONDS - start)) s)"
    sleep 1
  done
  echo "Emulator erreicht $host:$port nach $((SECONDS - start)) s"
}

schreiben() { # Endlosschleife: Uhrzeit, Ergebnis, Dauer in ms, Last des Emulators und je Schnittstelle (die App benutzt die des
  # Standardnetzes, auf Android 15 ist es wlan0 mit 10.0.2.16 neben eth0 mit 10.0.2.15 im selben Netz)
  local datei=$1 host=$2 port=$3 t0 t1 erg last schnittstelle quelle zeile
  while true; do
    t0=$(date +%s%N)
    if erreichbar "$host" "$port"; then erg=ok; else erg=FEHLT; fi
    t1=$(date +%s%N)
    last=$(adb shell cat /proc/loadavg 2>/dev/null | tr -d '\r' | cut -d' ' -f1-3 || true)
    zeile="$(date +%T) $erg $(( (t1 - t0) / 1000000 )) ms Last $last"
    for schnittstelle in eth0 wlan0; do
      quelle=$(adresse_von "$schnittstelle")
      [[ -z $quelle ]] && continue
      t0=$(date +%s%N)
      if erreichbar "$host" "$port" "$quelle"; then erg=ok; else erg=FEHLT; fi
      t1=$(date +%s%N)
      zeile+=" | $schnittstelle $quelle $erg $(( (t1 - t0) / 1000000 )) ms"
    done
    echo "$zeile" >> "$datei"
    sleep 5
  done
}

pidfile() { echo "${TMPDIR:-/tmp}/emulator_netz.pid"; }

befehl=${1:?warten | start | stop | befund}
shift
case "$befehl" in
  warten) warten "$@" ;;
  befund) befund ;;
  start)
    datei=${1:?Datei fehlt}
    mkdir -p "$(dirname "$datei")"
    read -r host port < <(adresse "${2:?Adresse des Mock-Servers fehlt}")
    "$0" stop
    # ohne Verbindung zum Aufrufer (stdout/stderr), sonst wartet der Schritt im Workflow auf das Ende
    ich=$(cd "$(dirname "$0")" && pwd)/$(basename "$0")
    nohup setsid "$ich" schreiben "$datei" "$host" "$port" > /dev/null 2>&1 < /dev/null &
    echo $! > "$(pidfile)"
    ;;
  schreiben) schreiben "$@" ;;
  stop)
    if [ -f "$(pidfile)" ]; then
      kill -- "-$(cat "$(pidfile)")" 2> /dev/null || kill "$(cat "$(pidfile)")" 2> /dev/null || true
      rm -f "$(pidfile)"
    fi
    ;;
  *) echo "unbekannt: $befehl" >&2; exit 2 ;;
esac
