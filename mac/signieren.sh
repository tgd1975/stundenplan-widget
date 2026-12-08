#!/bin/sh
# Signiert eine App: mit dem festen, selbst erzeugten Zertifikat, wenn MAC_SIGN_P12_BASE64 und
# MAC_SIGN_PASSWORD gesetzt sind, sonst ad hoc (docs/entwicklung/releases.md, Abschnitt „Signatur der
# Mac-App“). Das Zertifikat liegt nur in einem eigenen, zufällig benannten Schlüsselbund, den dieses
# Skript am Ende wieder löscht – auch bei einem Fehler. Aufruf: mac/signieren.sh <App>
set -eu

app=${1:?Aufruf: mac/signieren.sh <App>}
p12=${MAC_SIGN_P12_BASE64:-}
passwort=${MAC_SIGN_PASSWORD:-}

if [ -z "$p12" ] && [ -z "$passwort" ]; then
  # Ad-hoc-Signatur: Apple Silicon startet nur signierte Programme. Sie ist bei jedem Bau anders,
  # deshalb fragt der Schlüsselbund nach jedem Update erneut.
  codesign --force --sign - "$app"
  echo "Signatur: ad hoc (kein festes Zertifikat hinterlegt)"
  exit 0
fi
if [ -z "$p12" ] || [ -z "$passwort" ]; then
  # Halb gesetzt ist ein Fehler im Eintragen der Secrets – nicht stillschweigend ad hoc ausliefern
  echo "Es ist nur eines von MAC_SIGN_P12_BASE64 und MAC_SIGN_PASSWORD gesetzt: beide oder keines." >&2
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
trap aufraeumen EXIT

# Zufallspasswort nur für diesen Schlüsselbund
kbpasswort=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')
printf '%s' "$p12" | base64 --decode > "$arbeit/zertifikat.p12"

security create-keychain -p "$kbpasswort" "$schluesselbund"
security set-keychain-settings -lut 3600 "$schluesselbund"
security unlock-keychain -p "$kbpasswort" "$schluesselbund"
security import "$arbeit/zertifikat.p12" -k "$schluesselbund" -P "$passwort" -f pkcs12 -T /usr/bin/codesign
# codesign darf den Schlüssel ohne Abfrage benutzen (im Runner gibt es niemanden, der sie bestätigt)
security set-key-partition-list -S apple-tool:,apple: -s -k "$kbpasswort" "$schluesselbund" > /dev/null

# Selbst signierte Zertifikate gelten als „nicht vertrauenswürdig“; ohne -v werden sie trotzdem gelistet
kennung=$(security find-identity -p codesigning "$schluesselbund" | sed -n 's/^ *[0-9][0-9]*) \([0-9A-F]\{40\}\) .*/\1/p')
if [ "$(printf '%s\n' "$kennung" | grep -c .)" -ne 1 ]; then
  echo "Im Zertifikat muss genau eine Identität zum Signieren stecken." >&2
  exit 1
fi

codesign --force --sign "$kennung" --keychain "$schluesselbund" --timestamp=none "$app"
echo "Signatur: festes Zertifikat ($kennung)"
