# stundenplan-widget – Linux (Conky)

Desktop-Widgets mit Daten aus WebUntis, umgesetzt mit [Conky](https://github.com/brndnmtthws/conky)
und Python ohne Zusatzpakete (Python ≥ 3.10):

| Widget | Inhalt |
|---|---|
| `stundenplan` | heutiger Schultag, nach der letzten Stunde der nächste |
| `hausuebungen` | offene Hausübungen nach Fälligkeit, erledigte ausgegraut |
| `tests` | anstehende Tests/Schularbeiten |
| `klassenbuch` | Abwesenheiten, Verspätungen, Klassenbucheinträge der letzten 30 Tage |
| `sammel` | alles in einem: Stundenplan, Hausübungen, Tests, Klassenbuch |
| `uebersicht` | das Wichtigste: Änderungen, Tests, fällige Hausübungen, Klassenbuch, Mitteilungen |

Mehrere Zugänge (Schüler- und Eltern-Konten) und mehrere Kinder: pro Widget ein bestimmtes Kind
oder „alle“ (wechselt automatisch alle 20 Sekunden; die Übersicht zeigt alle Kinder gemeinsam).

## Installation

In einem Schritt (Pakete, Download mit Prüfsumme, `install.sh`, Einrichtung):

```bash
curl -fsSL https://raw.githubusercontent.com/tgd1975/stundenplan-widget/main/linux/get.sh | sh
```

(ohne curl: `wget -qO- … | sh`; erneut aufgerufen aktualisiert er nur. Lässt sich die Prüfsumme
nicht laden oder prüfen, bricht er ab, ohne zu installieren.) Von Hand:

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

## Design „Jahreszeiten & Feste“

Im `setup` unter **d) Design, Feste, Geburtstage**:
- Farben und Schmuck wechseln mit der Jahreszeit (❄ Winter, Blume, Sonne, Blatt).
- Ein Fest nach Wahl (höchstens eines): Weihnachten (Advent bis 6. Januar), Chanukka (Leuchter mit
  der Zahl der Lichter des Abends) oder Ramadan und Zuckerfest. Ramadan und Zuckerfest lassen sich
  um ±1–2 Tage verschieben, weil der Beginn von der Mondsichtung abhängt.
- Geburtstage der Kinder: am Geburtstag Ballons und ein Glückwunsch, mit Jahrgang auch mit Alter.

Neue Widgets mit `--theme hell` bekommen die passenden dunkleren Akzentfarben.

## Bedienung

`P=~/.local/share/stundenplan-widget/stundenplan.py`

| Befehl | Wirkung |
|---|---|
| `python3 $P setup` | Zugänge hinzufügen/ändern/entfernen, Anzeige, Namen der Kinder |
| `python3 $P kinder` | gefundene Kinder mit Klasse und ID |
| `python3 $P add-widget uebersicht` | Widget anlegen, in den Autostart eintragen und starten |
| `python3 $P add-widget hausuebungen -k mia --position top_left --theme hell` | Widget für ein bestimmtes Kind |
| `python3 $P list-widgets` / `remove-widget NAME` | angelegte Widgets verwalten |
| `python3 $P show -w tests -k alle` | Inhalt im Terminal (alle Kinder nacheinander) |
| `python3 $P refresh` | sofort neu laden (auch nach „Passwort falsch“) |
| `python3 $P diagnose` | anonymisierte Serverantworten speichern (siehe unten) |

`-k` akzeptiert Vorname, Nachname, Schüler-ID oder `alle`. Positionen: `top_left`, `top_right`,
`top_middle`, `bottom_…`, `middle_…`; Abstand mit `--gap X Y`, Breite mit `--width`.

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

## Wenn etwas fehlt: `diagnose`

Stundenplan, Anmeldung und Token sind gut belegt. Wie WebUntis Hausübungen, Kinderliste
(Eltern-Konto) und Klassenbucheinträge genau liefert, ist teils nur aus anderen Projekten
erschlossen. Zeigt ein Widget „nicht verfügbar“ oder fehlen Einträge:

```bash
python3 ~/.local/share/stundenplan-widget/stundenplan.py diagnose
```

Das speichert `~/stundenplan-diagnose.json` mit dem **Aufbau** der Serverantworten
(Felder, Statuswerte, Datumsangaben). Namen und Texte sind durch Platzhalter ersetzt. Die
Datei bitte durchsehen und an ein Issue anhängen.

## Daten & Sicherheit

- Nur `https://`: Eine Server-Adresse mit `http://` wird abgelehnt.
- `~/.config/stundenplan-widget` und `~/.cache/stundenplan-widget` kann nur dein Benutzer lesen
  (Ordner `0700`, Dateien `0600`); vorhandene Dateien werden beim Start nachgezogen.
- Einstellungen: `~/.config/stundenplan-widget/config.json` (ohne Passwörter; Version 1 wird automatisch übernommen)
- Passwort: nur im Schlüsselbund (GNOME-Schlüsselbund, KWallet oder KeePassXC über libsecret,
  Befehl `secret-tool`). Fehlt er oder ist er gesperrt, speichert `setup` nichts, und das Widget
  meldet den Fehler, ohne sich mit leerem Passwort anzumelden. Eine Klartextdatei
  `~/.config/stundenplan-widget/password` älterer Versionen wandert beim nächsten Abruf in den
  Schlüsselbund und wird gelöscht.
- Zwischenspeicher: `~/.cache/stundenplan-widget/state-<zugang>.json`
- Widgets: `~/.local/share/stundenplan-widget/widgets/*.conkyrc`, Autostart je Widget in `~/.config/autostart/`
- Bei „Benutzername oder Passwort falsch“ keine automatischen Wiederholungen
  (Schutz vor Kontosperre) – nach `setup` oder `refresh` geht es weiter.

## Deinstallation

```bash
pkill -f stundenplan-widget/; rm -r ~/.local/share/stundenplan-widget ~/.config/stundenplan-widget ~/.cache/stundenplan-widget ~/.config/autostart/stundenplan-widget*.desktop
```

Passwort aus dem Schlüsselbund entfernen: `secret-tool clear service stundenplan-widget`

## Tests

```bash
python3 tools/mock_untis.py 8765
```

```bash
STUNDENPLAN_MOCK=http://127.0.0.1:8765 python3 -m unittest linux/test_stundenplan.py
```
