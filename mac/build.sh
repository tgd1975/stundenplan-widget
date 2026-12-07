#!/bin/sh
# Baut mac/dist/StundenplanWidget.app – nur mit den Command Line Tools (xcode-select --install).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")

swift build --package-path "$here" -c release --product StundenplanWidget
bin=$(swift build --package-path "$here" -c release --show-bin-path)

app="$here/dist/StundenplanWidget.app"
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources/decor"
cp "$bin/StundenplanWidget" "$app/Contents/MacOS/"
cp "$here/Info.plist" "$app/Contents/"
cp "$root"/assets/decor/*.png "$app/Contents/Resources/decor/"
codesign --force --sign - "$app"
echo "Fertig: $app"
