#!/bin/sh
# Installiert stundenplan-widget für Conky im Benutzerverzeichnis (kein root nötig).
# Erneut aufgerufen aktualisiert es: Einstellungen und Widgets bleiben, laufende Widgets starten neu.
set -e
SRC=$(cd "$(dirname "$0")" && pwd)
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
DEST="$DATA/stundenplan-widget"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}/stundenplan-widget/config.json"
APPS="$DATA/applications"
ICONS="$DATA/icons/hicolor/scalable/apps"

mkdir -p "$DEST" "$APPS" "$ICONS"
# alle Module (jede .py-Datei neben dem Skript) außer den Tests: ein neues Modul braucht hier keinen Eintrag
for f in "$SRC"/*.py; do
  case "${f##*/}" in test_*) ;; *) cp "$f" "$DEST/" ;; esac
done
mkdir -p "$DEST/decor" && cp "$SRC/../assets/decor/"*.png "$DEST/decor/"
chmod +x "$DEST/stundenplan.py" "$DEST/einstellungen.py"
cp "$SRC/stundenplan-widget.svg" "$ICONS/stundenplan-widget.svg"
# Version für „Info zu …“: aus dem Paket, sonst aus git (Installation aus einem Checkout)
rm -f "$DEST/VERSION"
if [ -f "$SRC/../VERSION" ]; then
  cp "$SRC/../VERSION" "$DEST/VERSION"
elif command -v git >/dev/null 2>&1 && v=$(git -C "$SRC" describe --tags --match 'linux-v*' 2>/dev/null); then
  echo "${v#linux-v}" > "$DEST/VERSION"
fi

# Eintrag im App-Menü: öffnet das Einstellungsfenster (Name wie die Anwendungs-ID, damit das Fenster
# im Dock das Symbol bekommt)
cat > "$APPS/de.stundenplanwidget.Einstellungen.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Stundenplan-Widget
GenericName=Stundenplan-Widgets einrichten
Comment=Zugänge, Kinder, Design und Widgets für WebUntis einrichten
Exec=python3 "$DEST/einstellungen.py"
Icon=stundenplan-widget
Terminal=false
Categories=Education;Utility;
Keywords=WebUntis;Stundenplan;Schule;Hausübungen;Conky;
DESKTOP
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS" >/dev/null 2>&1 || true
# Liegt hier schon ein Symbol-Cache (von einem anderen Programm), gilt nur er – ohne Neubau fehlt unser Symbol
# und GNOME zeigt ein Zahnrad
if [ -f "$DATA/icons/hicolor/icon-theme.cache" ] && command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q -f -t "$DATA/icons/hicolor" >/dev/null 2>&1 || true
fi

echo "Installiert nach $DEST"
echo "Einstellungen: im App-Menü 'Stundenplan-Widget' (oder python3 $DEST/einstellungen.py)"

start=""
if command -v conky >/dev/null 2>&1; then
  start="--start"
else
  echo
  echo "Conky ist nicht installiert. Zum Beispiel:"
  echo "  Debian/Ubuntu: sudo apt install conky-all"
  echo "  Fedora:        sudo dnf install conky"
  echo "  Arch:          sudo pacman -S conky"
fi

# Aktualisieren: Widgets älterer Versionen übernehmen, Dateien neu schreiben, laufende neu starten
if [ -f "$CONFIG" ]; then
  python3 "$DEST/stundenplan.py" upgrade $start
fi

if ! command -v secret-tool >/dev/null 2>&1; then
  echo
  echo "secret-tool fehlt – das Passwort wird nur im Schlüsselbund gespeichert. Zum Beispiel:"
  echo "  Debian/Ubuntu: sudo apt install libsecret-tools"
  echo "  Fedora:        sudo dnf install libsecret"
  echo "  Arch:          sudo pacman -S libsecret"
  echo "Danach einrichten: im App-Menü 'Stundenplan-Widget'"
  exit 1
fi

if [ ! -f "$CONFIG" ]; then
  echo
  if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && python3 -c 'import gi; gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")' 2>/dev/null; then
    echo "Einrichtung im Fenster 'Stundenplan-Widget' …"
    python3 "$DEST/einstellungen.py" || true
  else
    python3 "$DEST/stundenplan.py" setup
  fi
  python3 "$DEST/stundenplan.py" upgrade --first-widget $start
fi
