#!/bin/sh
# Probe für mac/signieren.sh auf dem macOS-Runner: erzeugt ein Wegwerf-Zertifikat (nicht das echte),
# signiert damit Kopien der fertigen App – einmal mit dem Schlüssel wie erzeugt, einmal als PKCS#8 – und
# prüft die Signatur mit `codesign --verify --strict`. So ist der Weg (Import in einen eigenen
# Schlüsselbund, Signatur, Aufräumen) bei jedem Lauf echt durchgespielt, auch wenn es im Pull Request
# kein Geheimnis gibt. Aufruf: tools/ci/mac_signierprobe.sh <App>
set -eu

app=${1:?Aufruf: tools/ci/mac_signierprobe.sh <App>}
here=$(cd "$(dirname "$0")" && pwd)
signieren="$here/../../mac/signieren.sh"
temp=${RUNNER_TEMP:-${TMPDIR:-/tmp}}
d=$(mktemp -d "$temp/signierprobe.XXXXXX")
trap 'rm -rf "$d"' EXIT
trap 'exit 1' INT TERM HUP

cat > "$d/openssl.cnf" <<'CNF'
[req]
distinguished_name = dn
x509_extensions = ext
prompt = no
[dn]
CN = Stundenplan Widget Probe
[ext]
basicConstraints = critical,CA:false
keyUsage = critical,digitalSignature
extendedKeyUsage = critical,codeSigning
CNF
# Das openssl von macOS (LibreSSL), wie in mac/signieren.sh – nicht das im PATH
openssl=/usr/bin/openssl
"$openssl" version
"$openssl" req -x509 -newkey rsa:2048 -nodes -days 1 -config "$d/openssl.cnf" -keyout "$d/schluessel.pem" -out "$d/zertifikat.pem"
"$openssl" pkcs8 -topk8 -nocrypt -in "$d/schluessel.pem" -out "$d/schluessel-pkcs8.pem"

for form in schluessel schluessel-pkcs8; do
  echo "== Probe mit $form.pem"
  kopie="$d/$form.app"
  cp -R "$app" "$kopie"
  MAC_SIGN_KEY_PEM=$(cat "$d/$form.pem") MAC_SIGN_CERT_PEM=$(cat "$d/zertifikat.pem") sh "$signieren" "$kopie"
  codesign --verify --strict --verbose=2 "$kopie"
  if codesign -dv "$kopie" 2>&1 | grep -q 'Signature=adhoc'; then
    echo "Signatur ist ad hoc, erwartet war das Wegwerf-Zertifikat." >&2
    exit 1
  fi
  codesign -d -r- "$kopie" 2>&1 | grep '^designated' | tee "$d/$form.anforderung"
  grep -q 'certificate leaf' "$d/$form.anforderung"
done
# Beide Formen sind dasselbe Zertifikat und müssen dieselbe Anforderung ergeben – die hängt der Schlüsselbund an
cmp "$d/schluessel.anforderung" "$d/schluessel-pkcs8.anforderung"

# signieren.sh hat seinen Schlüsselbund und den Arbeitsordner wieder gelöscht
if ls -d "$temp"/signieren.* > /dev/null 2>&1; then
  echo "Arbeitsordner von signieren.sh ist noch da:" >&2
  ls -d "$temp"/signieren.* >&2
  exit 1
fi
echo "Signierprobe bestanden."
