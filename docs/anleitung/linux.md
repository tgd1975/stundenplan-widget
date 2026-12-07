# Linux (Conky)

Die Linux-Widgets nutzen [Conky](https://github.com/brndnmtthws/conky), ein schlankes Programm,
das Text und Bilder direkt auf den Desktop-Hintergrund zeichnet.

![Conky-Widget Stundenplan](../assets/bilder/linux-stundenplan.png){ width="600" }

## Installation

Ein Befehl im Terminal erledigt alles: fehlende Pakete installieren (Conky, secret-tool, Python,
GTK 4 – fragt dafür nach deinem Passwort), das neueste Linux-Paket herunterladen und prüfen,
installieren, das Einstellungsfenster öffnen (Schule suchen, anmelden) und das Widget „Übersicht“
mit Autostart starten.

```bash
curl -fsSL https://raw.githubusercontent.com/tgd1975/stundenplan-widget/release/linux/get.sh | sh
```

Ohne `curl` (bei Ubuntu nicht immer dabei):

```bash
wget -qO- https://raw.githubusercontent.com/tgd1975/stundenplan-widget/release/linux/get.sh | sh
```

Derselbe Befehl bringt eine bestehende Installation auf den neuesten Stand; die Einstellungen
bleiben. Geht mit Debian/Ubuntu (apt), Fedora (dnf) und Arch (pacman).

??? note "Von Hand installieren"

    ```bash
    sudo apt install conky-all libsecret-tools python3-gi gir1.2-adw-1
    ```

    (Fedora: `sudo dnf install conky libsecret python3-gobject libadwaita`, Arch:
    `sudo pacman -S conky libsecret python-gobject libadwaita`)

    Das Linux-Paket `stundenplan-widget-linux-….tar.gz` von der
    [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) entpacken, dann:

    ```bash
    sh linux/install.sh
    ```

    Das Skript kopiert alles nach `~/.local/share/stundenplan-widget/`, legt den Eintrag im
    App-Menü an, öffnet beim ersten Mal das Einstellungsfenster und startet das Widget „Übersicht“
    mit Autostart.

## Einstellungen

Im App-Menü steht **Stundenplan-Widget**. Das Fenster hat vier Seiten: **Zugänge** (hinzufügen,
ändern, entfernen), **Kinder** (Anzeigename, Geburtstag), **Anzeige** (Kürzel, Lehrkraft, Design,
Fest) und **Widgets**. Jede Änderung gilt sofort, auch in den Widgets, die gerade laufen.

![Einstellungsfenster, Seite Widgets](../assets/bilder/linux-einstellungen.png){ width="520" }

Unter **Widgets** legst du weitere Widgets an und wählst Inhalt, Kind, Höhe und einen hellen oder
dunklen Hintergrund. Oben wählst du die **Anordnung** für alle Widgets:

- **Frei:** Jedes Widget steht in seiner Ecke. Widgets derselben Seite stehen nebeneinander.
- **Zeile:** alle nebeneinander, rechts, links oder mittig.
- **Spalte:** alle untereinander.
- **Block:** ein Raster mit wählbarer Spaltenzahl.

Zwischen zwei Widgets bleiben immer 24 px. Passt eine Zeile oder Spalte nicht auf den Bildschirm,
geht sie in einer zweiten weiter. Die **Höhe** ist entweder fest, dann wird gekürzt („… und 3
weitere“), oder sie richtet sich nach dem Inhalt; dann rücken die Widgets nach, wenn er sich ändert.

## Im Terminal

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
| `python3 $P diagnose` | anonymisierte Serverantworten für eine Fehlermeldung |

Widget-Arten: `stundenplan`, `hausuebungen`, `tests`, `klassenbuch`, `sammel`, `uebersicht`.
`-k` nimmt Vorname, Nachname, Schüler-ID oder `alle` (Wechsel alle 20 Sekunden; mit `--rotate`
änderbar). Conky kann nicht auf Klicks reagieren – deshalb wechselt es automatisch.

## Wayland

| Desktop | Hinweis |
|---|---|
| X11 (alle) | funktioniert direkt |
| KDE Plasma, Sway, Hyprland unter Wayland | in der Datei des Widgets (`~/.local/share/stundenplan-widget/widgets/`) `out_to_wayland = true, out_to_x = false,` aktivieren |
| GNOME unter Wayland | Conky bleibt nicht zuverlässig auf dem Desktop → bei der Anmeldung „GNOME unter Xorg“ wählen |

## Deinstallieren

```bash
pkill -f stundenplan-widget/; rm -r ~/.local/share/stundenplan-widget ~/.config/stundenplan-widget ~/.cache/stundenplan-widget ~/.config/autostart/stundenplan-widget*.desktop ~/.local/share/applications/de.stundenplanwidget.Einstellungen.desktop ~/.local/share/icons/hicolor/scalable/apps/stundenplan-widget.svg
```

Passwörter aus dem Schlüsselbund entfernen: `secret-tool clear service stundenplan-widget`

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Jahreszeiten & Feste](design.md)
