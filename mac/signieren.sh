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

umask 077
arbeit=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/signieren.XXXXXX")
schluesselbund="$arbeit/signieren.keychain-db"
aufraeumen() {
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
security set-keychain-settings -lut 3600 "$schluesselbund"
security unlock-keychain -p "$kbpasswort" "$schluesselbund"
# Der Schlüssel ist unverschlüsselt (er liegt nur als Secret und in der Sicherung des Besitzers);
# `openssl req` schreibt PKCS#8, ältere Werkzeuge das klassische Format – beides wird angenommen.
if ! security import "$arbeit/schluessel.pem" -k "$schluesselbund" -t priv -f openssl -T /usr/bin/codesign; then
  security import "$arbeit/schluessel.pem" -k "$schluesselbund" -t priv -f pkcs8 -T /usr/bin/codesign
fi
security import "$arbeit/zertifikat.pem" -k "$schluesselbund" -t cert -f openssl
# codesign darf den Schlüssel ohne Abfrage benutzen (im Runner gibt es niemanden, der sie bestätigt)
security set-key-partition-list -S apple-tool:,apple: -s -k "$kbpasswort" "$schluesselbund" > /dev/null

# Selbst signierte Zertifikate gelten als „nicht vertrauenswürdig“; ohne -v werden sie trotzdem gelistet
kennung=$(security find-identity -p codesigning "$schluesselbund" | sed -n 's/^ *[0-9][0-9]*) \([0-9A-F]\{40\}\) .*/\1/p')
if [ "$(printf '%s\n' "$kennung" | grep -c .)" -ne 1 ]; then
  echo "Aus Schlüssel und Zertifikat muss genau eine Identität zum Signieren werden." >&2
  exit 1
fi

codesign --force --sign "$kennung" --keychain "$schluesselbund" --timestamp=none "$app"
echo "Signatur: festes Zertifikat ($kennung)"
