#!/bin/sh
# stundenplan-widget für Linux in einem Schritt installieren oder aktualisieren:
#
#   curl -fsSL https://raw.githubusercontent.com/tgd1975/stundenplan-widget/release/linux/get.sh | sh
#   wget -qO- https://raw.githubusercontent.com/tgd1975/stundenplan-widget/release/linux/get.sh | sh
#
# Installiert fehlende Pakete (curl, Conky, secret-tool, Python 3, für das Einstellungsfenster GTK 4 mit
# libadwaita – fragt dafür nach dem sudo-Passwort),
# lädt das neueste Linux-Paket von der Release-Seite, prüft die Prüfsumme, entpackt es und ruft
# install.sh auf. Läuft es ein zweites Mal, aktualisiert es nur; die Einstellungen bleiben.
# Eine bestimmte Version: … | STUNDENPLAN_WIDGET_VERSION=2.0.0 sh
#
# Alles steht in main(), die erst in der letzten Zeile aufgerufen wird: so liest sh das ganze
# Skript ein, bevor etwas läuft, und kein Befehl verschluckt Teile davon aus der Pipe.

main() {
  set -eu
  REPO=tgd1975/stundenplan-widget
  API="https://api.github.com/repos/$REPO/releases"

  # Geladen wird nur mit curl: wget folgt auch mit --https-only einer Weiterleitung auf http://
  # (SI-5). Fehlt curl, installiert es install_packages mit.
  fetch() { curl -fsSL --proto '=https' --tlsv1.2 "$1"; }
  fetch_to() { curl -fsSL --proto '=https' --tlsv1.2 -o "$2" "$1"; }
  command -v sha256sum >/dev/null 2>&1 || {
    echo "sha256sum fehlt – ohne Prüfsumme wird nichts installiert (Paket coreutils installieren)." >&2; exit 1; }

  step "1/4 Pakete prüfen"
  install_packages
  install_gui_packages

  step "2/4 Neuestes Linux-Paket suchen"
  if [ -n "${STUNDENPLAN_WIDGET_VERSION:-}" ]; then
    json=$(fetch "$API/tags/v${STUNDENPLAN_WIDGET_VERSION#v}")
  else
    # /latest kennt keine Vorab-Versionen, und ein Release enthält nur die geänderten Pakete –
    # dann das neueste Release mit Linux-Paket aus der Liste
    json=$(fetch "$API/latest" 2>/dev/null || true)
    [ -n "$(asset_url "$json" 'stundenplan-widget-linux-[^"]*\.tar\.gz')" ] || json=$(fetch "$API?per_page=50")
  fi
  url=$(asset_url "$json" 'stundenplan-widget-linux-[^"]*\.tar\.gz')
  [ -n "$url" ] || { echo "Kein Linux-Paket auf https://github.com/$REPO/releases gefunden." >&2; exit 1; }
  file=${url##*/}
  echo "   $file"

  step "3/4 Herunterladen und prüfen"
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT INT TERM
  fetch_to "$url" "$tmp/$file"
  # Prüfsummen aus demselben Release wie das Paket; ohne bestandene Prüfung wird nichts installiert
  fetch_to "${url%/*}/SHA256SUMS.txt" "$tmp/SHA256SUMS.txt" 2>/dev/null \
    || { echo "SHA256SUMS.txt ließ sich nicht laden – ohne Prüfsumme wird nichts installiert." >&2; exit 1; }
  (cd "$tmp" && grep " $file\$" SHA256SUMS.txt | sha256sum -c --status) \
    || { echo "Prüfsumme stimmt nicht – Abbruch." >&2; exit 1; }
  echo "   Prüfsumme stimmt."
  tar -xzf "$tmp/$file" -C "$tmp"

  step "4/4 Installieren"
  # Die Einrichtung fragt im Terminal – stdin ist hier aber die Pipe von curl/wget.
  if (exec </dev/tty) 2>/dev/null; then
    sh "$tmp/${file%.tar.gz}/linux/install.sh" </dev/tty
  else
    sh "$tmp/${file%.tar.gz}/linux/install.sh"
  fi
}

step() { printf '\n== %s\n' "$1"; }

# URL des ersten Release-Anhangs, dessen Name auf das Muster passt (ohne jq)
asset_url() {
  printf '%s\n' "$1" | grep -o "\"browser_download_url\": *\"[^\"]*/$2\"" | head -n 1 \
    | sed 's/.*"\(https:[^"]*\)"$/\1/'
}

# $sudo und die Paketlisten sollen bewusst in einzelne Wörter zerfallen
# shellcheck disable=SC2086,SC2046
install_packages() {
  missing=""
  command -v curl >/dev/null 2>&1 || missing="$missing curl"
  command -v conky >/dev/null 2>&1 || missing="$missing conky"
  command -v secret-tool >/dev/null 2>&1 || missing="$missing secret-tool"
  if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    missing="$missing python3"
  fi
  if [ -z "$missing" ]; then
    echo "   alles da (curl, Conky, secret-tool, Python ≥ 3.10)"; return 0
  fi
  echo "   fehlt:$missing"
  sudo=""
  [ "$(id -u)" -eq 0 ] || sudo=sudo
  if command -v apt-get >/dev/null 2>&1; then
    pkgs=$(pkgnames "$missing" conky-all libsecret-tools python3)
    # erst ohne, dann mit „apt-get update“ – auf frischen Systemen sind die Paketlisten oft leer
    $sudo apt-get install -y $pkgs </dev/null || { $sudo apt-get update </dev/null && $sudo apt-get install -y $pkgs </dev/null; } || pkg_hint
  elif command -v dnf >/dev/null 2>&1; then
    $sudo dnf install -y $(pkgnames "$missing" conky libsecret python3) </dev/null || pkg_hint
  elif command -v pacman >/dev/null 2>&1; then
    $sudo pacman -S --needed --noconfirm $(pkgnames "$missing" conky libsecret python) </dev/null || pkg_hint
  else
    pkg_hint
  fi
  if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    echo "Python ≥ 3.10 wird gebraucht – bitte installieren und das Skript neu starten." >&2; exit 1
  fi
  command -v curl >/dev/null 2>&1 || pkg_hint
}

# Paketnamen der Distribution für die fehlenden Programme: pkgnames "<fehlend>" conky secret python
# Einstellungsfenster: GTK 4 und libadwaita für Python. Fehlen sie und lassen sich nicht installieren,
# geht es ohne weiter – die Einrichtung öffnet sich dann im Terminal.
install_gui_packages() {
  gui_ok() { python3 -c 'import gi; gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")' 2>/dev/null; }
  if gui_ok; then
    echo "   GTK 4 und libadwaita für das Einstellungsfenster da"; return 0
  fi
  sudo=""
  [ "$(id -u)" -eq 0 ] || sudo=sudo
  if command -v apt-get >/dev/null 2>&1; then
    $sudo apt-get install -y python3-gi gir1.2-adw-1 </dev/null || true
  elif command -v dnf >/dev/null 2>&1; then
    $sudo dnf install -y python3-gobject libadwaita </dev/null || true
  elif command -v pacman >/dev/null 2>&1; then
    $sudo pacman -S --needed --noconfirm python-gobject libadwaita </dev/null || true
  fi
  gui_ok || echo "   GTK 4/libadwaita für Python fehlt – die Einstellungen öffnen sich dann im Terminal."
}

pkgnames() {
  out=""
  case "$1" in *conky*) out="$out $2";; esac
  case "$1" in *secret-tool*) out="$out $3";; esac
  case "$1" in *python3*) out="$out $4";; esac
  case "$1" in *curl*) out="$out curl";; esac
  echo "$out"
}

pkg_hint() {
  echo "   Pakete konnten nicht installiert werden. Bitte von Hand nachholen:"
  echo "     Debian/Ubuntu: sudo apt install curl conky-all libsecret-tools"
  echo "     Fedora:        sudo dnf install curl conky libsecret"
  echo "     Arch:          sudo pacman -S curl conky libsecret"
  echo "   Danach diesen Befehl noch einmal aufrufen."
  exit 1
}

main "$@"
