# Linux (Conky)

Nach dieser Seite zeichnet [Conky](https://github.com/brndnmtthws/conky) die Widgets auf den
Hintergrund deines Desktops. Du brauchst Debian, Ubuntu, Fedora oder Arch mit Python 3.10 oder
neuer und deinen [WebUntis-Zugang](zugaenge.md).

<!-- geprueft: linux -->

![Conky-Widget Stundenplan](../assets/bilder/linux-stundenplan.png){ width="600" }

## So installierst du die Widgets

Gib diesen Befehl im Terminal ein:

```bash
curl -fsSL https://raw.githubusercontent.com/tgd1975/stundenplan-widget/release/linux/get.sh | sh
```

Fehlt dir `curl`, wie manchmal bei Ubuntu, nimmst du diesen:

```bash
wget -qO- https://raw.githubusercontent.com/tgd1975/stundenplan-widget/release/linux/get.sh | sh
```

Der Befehl installiert fehlende Pakete und fragt dafür nach deinem Passwort. Er lädt das neueste
Paket, prüft es und installiert es. Danach öffnet sich das Einstellungsfenster. Das Widget
„Übersicht“ startet ab jetzt bei jeder Anmeldung.

Mit demselben Befehl aktualisierst du später. Deine Einstellungen bleiben.

??? note "Von Hand installieren"

    ```bash
    sudo apt install conky-all libsecret-tools python3-gi gir1.2-adw-1
    ```

    Unter Fedora heißt der Befehl `sudo dnf install conky libsecret python3-gobject libadwaita`.
    Unter Arch heißt er `sudo pacman -S conky libsecret python-gobject libadwaita`.

    Lade `stundenplan-widget-linux-….tar.gz` von der
    [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) und entpacke es. Starte
    dann:

    ```bash
    sh linux/install.sh
    ```

    Das Skript kopiert alles nach `~/.local/share/stundenplan-widget/` und legt den Eintrag im
    App-Menü an. Beim ersten Mal öffnet es das Einstellungsfenster. Es startet auch das Widget
    „Übersicht“ und richtet den Autostart ein.

## So stellst du alles ein

Öffne im App-Menü **Stundenplan-Widget**. Das Fenster hat vier Seiten:

- **Zugänge:** hinzufügen, ändern und entfernen
- **Kinder:** Anzeigename und Geburtstag
- **Anzeige:** Kürzel, Lehrkraft, Design und Fest, Anordnung der Widgets
- **Widgets:** weitere Widgets und ihre Reihenfolge

Jede Änderung gilt sofort, auch in Widgets, die gerade laufen.

![Einstellungsfenster, Seite Widgets](../assets/bilder/linux-einstellungen.png){ width="520" }

## So ordnest du die Widgets an

Auf der Seite **Widgets** legst du weitere Widgets an. Du wählst Inhalt, Kind, Höhe und einen
hellen oder dunklen Hintergrund. Die Reihenfolge änderst du mit ↑ ↓ oder indem du ein Widget am
Griff links auf einen anderen Platz ziehst. Auf der Seite **Anzeige** wählst du die **Anordnung**
für alle:

- **Frei:** Jedes Widget steht in seiner Ecke. Widgets derselben Seite stehen nebeneinander.
- **Zeile:** Alle stehen nebeneinander, rechts, links oder mittig.
- **Spalte:** Alle stehen untereinander.
- **Block:** Sie stehen in einem Raster, die Zahl der Spalten wählst du.

Zwischen zwei Widgets bleiben 24 px. Passt eine Zeile oder Spalte nicht auf den Bildschirm, geht
sie in einer zweiten weiter.

Die **Höhe** kann fest sein, dann steht am Ende „… und 3 weitere“. Oder sie richtet sich nach dem
Inhalt, dann rücken die Widgets nach.

## So geht es im Terminal

Alles geht auch ohne Fenster:

```bash
P=~/.local/share/stundenplan-widget/stundenplan.py
```

```bash
python3 $P add-widget uebersicht --position top_left
```

```bash
python3 $P add-widget hausuebungen -k mia --theme hell
```

| Befehl | Wirkung |
|---|---|
| `python3 $P setup` | Zugänge, Anzeige, Design, Geburtstage, Namen der Kinder (im Terminal) |
| `python3 $P kinder` | gefundene Kinder |
| `python3 $P add-widget ART [-k KIND] [--position …] [--theme hell] [--height PX]` | Widget anlegen (erster freier Platz, mit Autostart) |
| `python3 $P anordnen zeile\|spalte\|block\|frei [--seite rechts\|links\|mitte] [--spalten N]` | alle Widgets anordnen |
| `python3 $P list-widgets` / `remove-widget NAME` | Widgets verwalten |
| `python3 $P show -w tests` | Inhalt im Terminal |
| `python3 $P refresh` | sofort neu laden |
| `python3 $P diagnose` | Antworten von WebUntis ohne Namen, für eine Fehlermeldung |

Als `ART` gehen `stundenplan`, `hausuebungen`, `tests`, `klassenbuch` (die Klassenbucheinträge),
`abwesenheiten`, `mitteilungen`, `sammel` (das Sammelwidget) und `uebersicht`. Bei `-k` gibst du
Vorname, Nachname, Schüler-ID oder `alle` an. Beim Sammelwidget wählst du mit `--bereiche` die
Bereiche, zum Beispiel `--bereiche klassenbuch,abwesenheiten,mitteilungen`.

Mit `alle` wechselt das Widget alle 20 Sekunden das Kind, denn Conky reagiert nicht auf Klicks.
Die Zeit änderst du mit `--rotate`.

## Wenn unter Wayland kein Widget bleibt

| Desktop | Was du tust |
|---|---|
| alle mit X11 | nichts |
| KDE Plasma, Sway, Hyprland mit Wayland | in der Datei des Widgets `out_to_wayland = true, out_to_x = false,` setzen |
| GNOME mit Wayland | bei der Anmeldung **GNOME unter Xorg** wählen |

Die Dateien der Widgets liegen in `~/.local/share/stundenplan-widget/widgets/`. Unter GNOME mit
Wayland bleibt Conky nicht zuverlässig auf dem Desktop.

## So entfernst du die Widgets

```bash
pkill -f stundenplan-widget/; rm -r ~/.local/share/stundenplan-widget ~/.config/stundenplan-widget ~/.cache/stundenplan-widget ~/.config/autostart/stundenplan-widget*.desktop ~/.local/share/applications/de.stundenplanwidget.Einstellungen.desktop ~/.local/share/icons/hicolor/scalable/apps/stundenplan-widget.svg
```

Die Passwörter entfernst du so aus dem Schlüsselbund:

```bash
secret-tool clear service stundenplan-widget
```

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Jahreszeiten & Feste](design.md)
