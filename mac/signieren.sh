#!/bin/sh
# Signiert eine App: mit dem festen, selbst erzeugten Zertifikat, wenn MAC_SIGN_KEY_PEM (privater
# Schlüssel) und MAC_SIGN_CERT_PEM (Zertifikat), beide als PEM-Text, gesetzt sind, sonst ad hoc
# (docs/entwicklung/releases.md, Abschnitt „Signatur der Mac-App“). Beides liegt nur in einem eigenen,
# zufällig benannten Schlüsselbund, den dieses Skript am Ende wieder löscht – auch bei einem Fehler oder
# Abbruch. Es braucht nur die Werkzeuge des Systems (security, codesign). Aufruf: mac/signieren.sh <App>
set -eu

app=${1:?Aufruf: mac/signieren.sh <App>}
schluessel=${MAC_SIGN_KEY_PEM:-}
zertifikat=${MAC_SIGN_CERT_PEM:-}

if [ -z "$schluessel" ] && [ -z "$zertifikat" ]; then
  # Ad-hoc-Signatur: Apple Silicon startet nur signierte Programme. Sie ist bei jedem Bau anders,
  # deshalb fragt der Schlüsselbund nach jedem Update erneut.
  codesign --force --sign - "$app"
  echo "Signatur: ad hoc (kein festes Zertifikat hinterlegt)"
  exit 0
fi
if [ -z "$schluessel" ] || [ -z "$zertifikat" ]; then
  # Halb gesetzt ist ein Fehler im Eintragen der Secrets – nicht stillschweigend ad hoc ausliefern
  echo "Es ist nur eines von MAC_SIGN_KEY_PEM und MAC_SIGN_CERT_PEM gesetzt: beide oder keines." >&2
  exit 1
fi

# Das openssl von macOS (LibreSSL), nicht das, was zufällig im PATH steht (auf dem Runner Homebrew 1.1.1)
openssl=/usr/bin/openssl
umask 077
arbeit=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/signieren.XXXXXX")
schluesselbund="$arbeit/signieren.keychain-db"
suchliste_geaendert=""
# Setzt die Suchliste der Schlüsselbunde auf die Pfade aus $arbeit/suchliste.txt (eine Zeile je Pfad, Leerzeichen
# bleiben erhalten), ein optionaler Schlüsselbund ($1) kommt davor.
suchliste_setzen() {
  vorn=${1:-}
  set --
  [ -z "$vorn" ] || set -- "$vorn"
  while IFS= read -r zeile; do
    [ -z "$zeile" ] || set -- "$@" "$zeile"
  done < "$arbeit/suchliste.txt"
  security list-keychains -d user -s "$@"
}
aufraeumen() {
  if [ -n "$suchliste_geaendert" ]; then
    suchliste_setzen "" || echo "Warnung: Suchliste der Schlüsselbunde nicht zurückgesetzt" >&2
  fi
  if [ -e "$schluesselbund" ]; then
    security delete-keychain "$schluesselbund" || echo "Warnung: Schlüsselbund nicht gelöscht" >&2
  fi
  rm -rf "$arbeit"
}
# Auch bei Abbruch von außen (Strg-C, Beenden des Laufs) aufräumen: das EXIT-Trap läuft bei „exit 1“
trap aufraeumen EXIT
trap 'exit 1' INT TERM HUP

# Zufallspasswort nur für diesen Schlüsselbund
kbpasswort=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')
printf '%s\n' "$schluessel" > "$arbeit/schluessel.pem"
printf '%s\n' "$zertifikat" > "$arbeit/zertifikat.pem"

security create-keychain -p "$kbpasswort" "$schluesselbund"
# codesign findet die Identität nur über die Suchliste der Schlüsselbunde („The specified item could not be found in
# the keychain“, auch mit --keychain); der eigene Schlüsselbund kommt für die Dauer des Skripts dazu, danach geht es zurück.
security list-keychains -d user | sed 's/^ *"//; s/"$//' > "$arbeit/suchliste.txt"
if ! grep -q . "$arbeit/suchliste.txt"; then
  # Ohne die alte Liste ließe sie sich nicht zurückstellen
  echo "Die Suchliste der Schlüsselbunde ist nicht lesbar oder leer; sie wird nicht verändert." >&2
  exit 1
fi
suchliste_geaendert=1
suchliste_setzen "$schluesselbund"
security set-keychain-settings -lut 3600 "$schluesselbund"
security unlock-keychain -p "$kbpasswort" "$schluesselbund"
# Der Schlüssel ist unverschlüsselt (er liegt nur als Secret). `security import` liest je nach macOS-Version das
# PEM von `openssl req` (PKCS#8, „BEGIN PRIVATE KEY“) nicht und meldet „Unknown format in import“; deshalb der Reihe
# nach: das PEM, wie es ist (zwei Formate), dann dasselbe klassisch als RSA-PEM und als DER, umgewandelt mit dem
# `/usr/bin/openssl` des Systems. Welche Form angenommen wurde, steht in der Ausgabe (nichts Geheimes).
importieren() {   # Art Datei Format [weitere Argumente]
  security import "$2" -k "$schluesselbund" -t "$1" -f "$3" ${4:+"$4"} ${5:+"$5"} > /dev/null
}
schluessel_import=""
for versuch in pem-openssl pem-pkcs8 rsa-pem rsa-der pkcs8-der; do
  case "$versuch" in
    pem-openssl) datei="$arbeit/schluessel.pem"; format=openssl ;;
    pem-pkcs8) datei="$arbeit/schluessel.pem"; format=pkcs8 ;;
    rsa-pem) datei="$arbeit/schluessel-rsa.pem"; format=openssl
      # OpenSSL 3 schreibt ohne -traditional wieder PKCS#8; LibreSSL und 1.1 kennen die Option nicht und schreiben klassisch
      { "$openssl" rsa -traditional -in "$arbeit/schluessel.pem" -out "$datei" || "$openssl" rsa -in "$arbeit/schluessel.pem" -out "$datei"; } > /dev/null 2>&1 || continue ;;
    rsa-der) datei="$arbeit/schluessel-rsa.der"; format=openssl
      "$openssl" rsa -in "$arbeit/schluessel.pem" -outform DER -out "$datei" > /dev/null 2>&1 || continue ;;
    pkcs8-der) datei="$arbeit/schluessel-pkcs8.der"; format=pkcs8
      "$openssl" pkcs8 -topk8 -nocrypt -in "$arbeit/schluessel.pem" -outform DER -out "$datei" > /dev/null 2>&1 || continue ;;
  esac
  if importieren priv "$datei" "$format" -T /usr/bin/codesign; then
    schluessel_import=$versuch
    break
  fi
done
if [ -z "$schluessel_import" ]; then
  echo "macOS hat den Schlüssel in keiner Form angenommen (PEM, RSA-PEM, DER)." >&2
  exit 1
fi
echo "Schlüssel importiert als: $schluessel_import"
zertifikat_import=""
for versuch in pem-openssl pem-x509 der-x509; do
  case "$versuch" in
    pem-openssl) datei="$arbeit/zertifikat.pem"; format=openssl ;;
    pem-x509) datei="$arbeit/zertifikat.pem"; format=x509 ;;
    der-x509) datei="$arbeit/zertifikat.der"; format=x509
      "$openssl" x509 -in "$arbeit/zertifikat.pem" -outform DER -out "$datei" > /dev/null 2>&1 || continue ;;
  esac
  if importieren cert "$datei" "$format"; then
    zertifikat_import=$versuch
    break
  fi
done
if [ -z "$zertifikat_import" ]; then
  echo "macOS hat das Zertifikat in keiner Form angenommen (PEM, DER)." >&2
  exit 1
fi
echo "Zertifikat importiert als: $zertifikat_import"
# codesign darf den Schlüssel ohne Abfrage benutzen (im Runner gibt es niemanden, der sie bestätigt)
# `-s` nimmt nur Schlüssel, die als „signieren“ markiert sind; ein aus PEM importierter trägt die Markierung nicht
# immer – dann ohne `-s` (im eigenen Schlüsselbund liegt ohnehin nur dieser Schlüssel).
if ! security set-key-partition-list -S apple-tool:,apple: -s -k "$kbpasswort" "$schluesselbund" > /dev/null; then
  if ! security set-key-partition-list -S apple-tool:,apple: -k "$kbpasswort" "$schluesselbund" > /dev/null; then
    echo "Die Zugriffsliste des Schlüssels ließ sich nicht setzen. Inhalt des Schlüsselbunds (nur Eigenschaften):" >&2
    security dump-keychain "$schluesselbund" 2>&1 | grep -E 'class:|"labl"|"alis"|"sign"|"decr"|"perm"' >&2 || true
    exit 1
  fi
fi

# Selbst signierte Zertifikate gelten als „nicht vertrauenswürdig“; ohne -v werden sie trotzdem gelistet
kennung=$(security find-identity -p codesigning "$schluesselbund" | sed -n 's/^ *[0-9][0-9]*) \([0-9A-F]\{40\}\) .*/\1/p')
if [ "$(printf '%s\n' "$kennung" | grep -c .)" -ne 1 ]; then
  echo "Aus Schlüssel und Zertifikat muss genau eine Identität zum Signieren werden." >&2
  exit 1
fi

codesign --force --sign "$kennung" --keychain "$schluesselbund" --timestamp=none "$app"
echo "Signatur: festes Zertifikat ($kennung)"
