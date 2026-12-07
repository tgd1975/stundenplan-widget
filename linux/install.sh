#!/bin/sh
# Installiert stundenplan-widget für Conky im Benutzerverzeichnis (kein root nötig).
set -e
SRC=$(cd "$(dirname "$0")" && pwd)
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/stundenplan-widget"
AUTOSTART="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"

mkdir -p "$DEST" "$AUTOSTART"
cp "$SRC/stundenplan.py" "$SRC/untis.py" "$SRC/feste.py" "$DEST/"
mkdir -p "$DEST/decor" && cp "$SRC/../assets/decor/"*.png "$DEST/decor/"
chmod +x "$DEST/stundenplan.py"
sed "s|@SCRIPT@|$DEST/stundenplan.py|" "$SRC/stundenplan.conkyrc" > "$DEST/stundenplan.conkyrc"

cat > "$AUTOSTART/stundenplan-widget.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Stundenplan (Conky)
Comment=Heutiger bzw. nächster Schultag aus WebUntis
Exec=sh -c "sleep 8; exec conky -c '$DEST/stundenplan.conkyrc'"
X-GNOME-Autostart-enabled=true
NoDisplay=false
DESKTOP

echo "Installiert nach $DEST"
echo "Weitere Widgets: python3 $DEST/stundenplan.py add-widget uebersicht   (siehe README)"
echo "Autostart: $AUTOSTART/stundenplan-widget.desktop"

if ! command -v conky >/dev/null 2>&1; then
  echo
  echo "Conky ist nicht installiert. Zum Beispiel:"
  echo "  Debian/Ubuntu: sudo apt install conky-all"
  echo "  Fedora:        sudo dnf install conky"
  echo "  Arch:          sudo pacman -S conky"
fi
if ! command -v secret-tool >/dev/null 2>&1; then
  echo
  echo "secret-tool fehlt – das Passwort wird nur im Schlüsselbund gespeichert. Zum Beispiel:"
  echo "  Debian/Ubuntu: sudo apt install libsecret-tools"
  echo "  Fedora:        sudo dnf install libsecret"
  echo "  Arch:          sudo pacman -S libsecret"
  echo "Danach einrichten: python3 $DEST/stundenplan.py setup"
  exit 1
fi

if [ ! -f "${XDG_CONFIG_HOME:-$HOME/.config}/stundenplan-widget/config.json" ]; then
  echo
  python3 "$DEST/stundenplan.py" setup
fi

if command -v conky >/dev/null 2>&1; then
  echo
  echo "Starte Conky …"
  pkill -f "conky -c $DEST/stundenplan.conkyrc" 2>/dev/null || true
  nohup conky -c "$DEST/stundenplan.conkyrc" >/dev/null 2>&1 &
fi
