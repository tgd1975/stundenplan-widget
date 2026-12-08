#!/bin/sh
# Baut mac/dist/StundenplanWidget.app – nur mit den Command Line Tools (xcode-select --install).
#
#   mac/build.sh            für den eigenen Mac
#   mac/build.sh --paket    für Apple Silicon und Intel, dazu das ZIP für das Release
#
# VERSION (z. B. 2.0.0-beta.1) und BUILD (Laufnummer) setzt die CI. Signatur: siehe signieren.sh.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
version=${VERSION:-0.0.0}
case "${1:-}" in
  "") paket="" ;;
  --paket) paket=1 ;;
  *) echo "Aufruf: mac/build.sh [--paket]" >&2; exit 2 ;;
esac

app="$here/dist/StundenplanWidget.app"
rm -rf "$here/dist"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources/decor"

# Programm: eine Architektur – oder beide einzeln gebaut und zusammengelegt (mehrere --arch
# auf einmal bräuchten das volle Xcode).
build() {
  swift build --package-path "$here" -c release --product StundenplanWidget "$@"
}
if [ -n "$paket" ]; then
  build --arch arm64
  build --arch x86_64
  lipo -create -output "$app/Contents/MacOS/StundenplanWidget" \
    "$(build --arch arm64 --show-bin-path)/StundenplanWidget" \
    "$(build --arch x86_64 --show-bin-path)/StundenplanWidget"
else
  build
  cp "$(build --show-bin-path)/StundenplanWidget" "$app/Contents/MacOS/"
fi

cp "$here/Info.plist" "$app/Contents/"
plutil -replace CFBundleShortVersionString -string "${version%%-*}" "$app/Contents/Info.plist"
plutil -replace CFBundleVersion -string "${BUILD:-1}" "$app/Contents/Info.plist"
cp "$root"/assets/decor/*.png "$app/Contents/Resources/decor/"
cp "$root/LICENSE" "$app/Contents/Resources/"

# Symbol: dasselbe Motiv wie auf dem iPhone, in den Größen, die macOS erwartet
icons="$here/dist/AppIcon.iconset"
mkdir "$icons"
source="$root/ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png"
for size in 16 32 128 256 512; do
  sips -z $size $size "$source" --out "$icons/icon_${size}x${size}.png" >/dev/null
  sips -z $((size * 2)) $((size * 2)) "$source" --out "$icons/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$icons" -o "$app/Contents/Resources/AppIcon.icns"
rm -rf "$icons"

# Apple Silicon startet nur signierte Programme: mit dem festen Zertifikat, wenn MAC_SIGN_P12_BASE64 und
# MAC_SIGN_PASSWORD gesetzt sind (nur im Release-Lauf), sonst ad hoc
sh "$here/signieren.sh" "$app"
echo "Fertig: $app"

if [ -n "$paket" ]; then
  zip="$here/dist/StundenplanWidget-macOS-$version.zip"
  ditto -c -k --keepParent "$app" "$zip"
  echo "Paket: $zip"
fi
