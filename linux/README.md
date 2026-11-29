# stundenplan-widget – Linux (Conky)

Zeigt den heutigen Schultag aus WebUntis als Widget auf dem Desktop an – nach der letzten
(nicht entfallenen) Stunde den nächsten Schultag. Umgesetzt mit [Conky](https://github.com/brndnmtthws/conky)
und einem Python-Skript ohne Zusatzpakete (Python ≥ 3.8).

## Installation

```bash
sudo apt install conky-all libsecret-tools
```

(Fedora: `sudo dnf install conky libsecret`, Arch: `sudo pacman -S conky libsecret`)

```bash
sh linux/install.sh
```

Das Skript
1. kopiert `stundenplan.py` und die Conky-Konfiguration nach `~/.local/share/stundenplan-widget/`,
2. legt einen Autostart-Eintrag an (`~/.config/autostart/stundenplan-widget.desktop`),
3. startet beim ersten Mal die Einrichtung (Schule suchen, Benutzername, Passwort),
4. startet Conky.

Kein root nötig (außer für die Paketinstallation).

## Bedienung

| Befehl | Wirkung |
|---|---|
| `~/.local/share/stundenplan-widget/stundenplan.py setup` | Einstellungen ändern |
| `… stundenplan.py show` | angezeigten Tag im Terminal ausgeben |
| `… stundenplan.py refresh` | sofort neu laden (auch nach „Passwort falsch“) |

Conky fragt das Skript jede Minute ab. Die Daten werden alle 30 Minuten (einstellbar)
im Hintergrund neu geladen – Conky hängt dabei nicht.

## Aussehen anpassen

In `~/.local/share/stundenplan-widget/stundenplan.conkyrc`:
- Position: `alignment`, `gap_x`, `gap_y`
- Breite: `minimum_width`/`maximum_width` **und** `--width` in der letzten Zeile
- Schrift: `font` **und** `--font` in der letzten Zeile
- Farben und Deckkraft: `own_window_colour`, `own_window_argb_value`, `color1` … `color6`
  (Werte für ein helles Design stehen als Kommentar in der Datei)

Danach Conky neu starten: `pkill conky`, dann `conky -c ~/.local/share/stundenplan-widget/stundenplan.conkyrc &`.

## Desktops & Wayland

- **X11** (alle Desktops): funktioniert direkt.
- **Wayland mit KDE Plasma, Sway, Hyprland:** in der Conky-Konfiguration
  `out_to_wayland = true, out_to_x = false,` aktivieren (Conky ≥ 1.19).
- **GNOME unter Wayland** (Standard bei Ubuntu/Fedora): Conky läuft dort nur als normales
  Fenster und bleibt nicht zuverlässig auf dem Desktop. Ausweg: bei der Anmeldung
  „GNOME unter Xorg“ wählen.
- Erscheint das Widget nicht oder liegt es über anderen Fenstern: `own_window_type`
  auf `'desktop'` oder `'dock'` ändern.
- Ohne Compositor ist der Hintergrund nicht halbtransparent; dann
  `own_window_argb_visual = false` setzen.

## Daten & Sicherheit

- Einstellungen: `~/.config/stundenplan-widget/config.json` (ohne Passwort)
- Passwort: im Schlüsselbund (GNOME-Schlüsselbund/KWallet über libsecret). Ohne
  `secret-tool` in `~/.config/stundenplan-widget/password` – unverschlüsselt, Rechte 0600.
- Zwischenspeicher: `~/.cache/stundenplan-widget/state.json`
- Bei „Benutzername oder Passwort falsch“ keine automatischen Wiederholungen
  (Schutz vor Kontosperre) – nach `setup` oder `refresh` geht es weiter.

## Deinstallation

```bash
rm -r ~/.local/share/stundenplan-widget ~/.config/stundenplan-widget ~/.cache/stundenplan-widget ~/.config/autostart/stundenplan-widget.desktop
```

Passwort aus dem Schlüsselbund entfernen: `secret-tool clear service stundenplan-widget`

## Tests

```bash
python3 tools/mock_untis.py 8765
```

```bash
STUNDENPLAN_MOCK=http://127.0.0.1:8765 python3 -m unittest linux/test_stundenplan.py
```
