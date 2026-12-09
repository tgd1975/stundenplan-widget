# Linux (Conky)

Nach dieser Seite zeichnet [Conky](https://github.com/brndnmtthws/conky) die Widgets auf den
Hintergrund deines Desktops. Du brauchst Debian, Ubuntu, Fedora oder Arch mit Python 3.10 oder
neuer und deinen [WebUntis-Zugang](zugaenge.md).

<!-- geprueft: linux -->

![Das Stundenplan-Widget unter Linux: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/linux-stundenplan-standard-hell.png#only-light){ width="378" }
![Das Stundenplan-Widget unter Linux: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/linux-stundenplan-standard-dunkel.png#only-dark){ width="378" }

## So installierst du die Widgets

Gib diesen Befehl im Terminal ein:

```bash
curl -fsSL https://raw.githubusercontent.com/tgd1975/stundenplan-widget/release/linux/get.sh | sh
```

Fehlt dir `curl`, wie manchmal bei Ubuntu, nimmst du diesen. Er installiert `curl` mit:

```bash
wget -qO- https://raw.githubusercontent.com/tgd1975/stundenplan-widget/release/linux/get.sh | sh
```

Der Befehl installiert fehlende Pakete und fragt dafür nach deinem Passwort. Er lädt das neueste
Paket, prüft es und installiert es. Danach öffnet sich das Einstellungsfenster. Das Widget
„Übersicht“ startet ab jetzt bei jeder Anmeldung.

## So aktualisierst du die Widgets

Gib denselben Befehl noch einmal ein. Er lädt die neueste Version und ersetzt die alte. Deine
Zugänge, Passwörter und Einstellungen bleiben. Laufende Widgets starten dabei neu.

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

Jede Änderung gilt sofort, auch in Widgets, die gerade laufen. Oben rechts im Menü ☰ liegt **Info
zu Stundenplan-Widget**. Mit dem Knopf oben links lädst du die Daten sofort neu.

![Einstellungsfenster, Seite Widgets: die Liste der Widgets, das erste aufgeklappt](../assets/bilder/linux-einstellung_widgets-standard-hell.png#only-light){ width="520" }
![Einstellungsfenster, Seite Widgets: die Liste der Widgets, das erste aufgeklappt](../assets/bilder/linux-einstellung_widgets-standard-dunkel.png#only-dark){ width="520" }

## So ordnest du die Widgets an

Auf der Seite **Widgets** legst du weitere Widgets an. Du wählst Inhalt, Kind, Höhe und einen
hellen oder dunklen Hintergrund. Die Reihenfolge änderst du mit ↑ ↓ oder indem du ein Widget am
Griff links auf einen anderen Platz ziehst. Auf der Seite **Anzeige** wählst du die **Anordnung**
für alle:

- **Frei (bleibt stehen):** Die Widgets bleiben, wo sie sind. Ein neues
  Widget bekommt den ersten freien Platz in seiner Ecke.
- **Zeile:** Alle stehen nebeneinander, rechts, links oder mittig.
- **Spalte:** Alle stehen untereinander.
- **Block:** Sie stehen in einem Raster, die Zahl der Spalten wählst du.

Zwischen zwei Widgets und zum Rand des Bildschirms bleiben 24 px. Oben bleibt die Leiste deines
Desktops frei. Passt eine Zeile, eine Spalte oder ein Block nicht auf den Bildschirm, geht sie in
einer zweiten Zeile oder Spalte weiter. Der Block hat dann weniger Spalten.

Wechselst du zu **Frei**, rührt sich kein Widget. Linux kennt kein Ziehen der Widgets mit der Maus.
Einen anderen Platz wählst du auf der Seite **Widgets** bei **Ecke**.

Die **Höhe** kann fest sein, dann steht am Ende „+ 3 weitere“. Oder sie richtet sich nach dem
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
| `python3 $P diagnose [--out DATEI]` | Antworten von WebUntis ohne Namen, für eine Fehlermeldung (im Fenster: **Info**) |

Als `ART` gehen `stundenplan`, `hausuebungen`, `tests`, `klassenbuch` (die Klassenbucheinträge),
`abwesenheiten`, `mitteilungen`, `sammel` (das Sammelwidget) und `uebersicht`. Bei `-k` gibst du
Vorname, Nachname, Schüler-ID oder `alle` an. Beim Sammelwidget wählst du mit `--bereiche` die
Bereiche, zum Beispiel `--bereiche klassenbuch,abwesenheiten,mitteilungen`.

Mit `--kompakt` zeigt der Stundenplan (und der Stundenplan im Sammelwidget) jede Stunde in einer
Zeile, mit `--ueberfaellig` zeigen die Hausübungen auch die überfälligen der letzten 7 Tage; im
Einstellungsfenster sind es die Schalter **Kompakt – eine Zeile je Stunde** und **Überfällige
Hausübungen zeigen (bis 7 Tage)** der Seite **Widgets**. Mit nur einem Kind fragt das Fenster nicht nach dem
Kind, das Widget bekommt es fest.

Mit `alle` wechselt das Widget alle 20 Sekunden das Kind, denn Conky reagiert nicht auf Klicks.
Die Zeit änderst du mit `--rotate`.

## So öffnest du die Info

Öffne im Einstellungsfenster oben rechts das Menü ☰ und wähle **Info zu Stundenplan-Widget**. Das
Fenster zeigt:

- Name und Version der Widgets
- den Hinweis, dass das Projekt inoffiziell ist und nicht mit der Untis GmbH verbunden
- das Versprechen: keine Werbung, kein Tracking, keine Server außer WebUntis
- Links zu Website, Anleitung für Linux, Quelltext und „Problem melden“ sowie **Auf meinem Gerät geprüft**: Das öffnet im Browser das Formular für die Seite [Geprüfte Geräte](geprueft.md), schon mit Plattform, Gerät, Betriebssystem und Version der Widgets ausgefüllt (nie mit Namen, Schulen oder Zugängen). GitHub sieht diese Angaben schon beim Öffnen. Ein Eintrag entsteht erst, wenn du abschickst; vorher kannst du alles ändern. [Mehr dazu](datenschutz.md#die-meldung-auf-meinem-gerat-gepruft)
- die Zeile „© 2026 tgd1975 · MIT-Lizenz“ und darunter **Lizenztext anzeigen**

Unter **Fehlerbehandlung** stehen die Versionen von Widgets, Python, GTK, libadwaita, Sitzung und
Conky. Namen, Schulen und Zugänge stehen nicht darin. Mit **Kopieren** legst du den Text in die
Zwischenablage. Füg ihn in eine Fehlermeldung ein.

## So erstellst du eine Diagnose

Fehlt ein Eintrag oder stimmt etwas nicht? Dann hilft eine Diagnose-Datei. Sie zeigt, wie WebUntis
auf deine Zugänge antwortet. Sie entsteht nur, wenn du es auslöst.

1. Öffne die **Info** und such **Fehlerbehandlung**.
2. Klick auf **Diagnose erstellen …**.
3. Wähl im Speichern-Dialog Ordner und Namen. Vorgeschlagen wird `stundenplan-diagnose.json`.
4. Warte kurz. Das Fenster zeigt „Diagnose wird erstellt … (kann eine halbe Minute dauern)“. Es
   bleibt dabei bedienbar.
5. Danach steht dort „Gespeichert“ mit dem Namen der Datei.

Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern;
Passwörter kommen nie hinein. Sieh die Datei vor dem Weitergeben kurz durch. Häng sie dann an ein
[Issue](faq.md#etwas-fehlt-oder-stimmt-nicht).

Steht dort „Bitte zuerst einen Zugang hinzufügen.“, fehlt dir noch ein Zugang. Steht dort „Die
Diagnose konnte nicht erstellt werden.“, versuch es noch einmal mit einem anderen Ordner. Im
Terminal geht dasselbe mit `diagnose`.

## Wenn etwas nicht geht

Such zuerst in den [Häufigen Fragen](faq.md). Zeigt das Widget alte Daten, lade neu: Klick im
Einstellungsfenster auf den Knopf oben links oder gib im Terminal `stundenplan.py refresh` ein.
Hilft das nicht, erstell eine [Diagnose](#so-erstellst-du-eine-diagnose).

## Wenn unter Wayland kein Widget bleibt

| Desktop | Was du tust |
|---|---|
| alle mit X11 | nichts |
| GNOME mit Wayland, zum Beispiel Ubuntu | nichts |
| KDE Plasma, Sway, Hyprland mit Wayland | in der Datei des Widgets `out_to_wayland = true, out_to_x = false,` setzen |

Die Dateien der Widgets liegen in `~/.local/share/stundenplan-widget/widgets/`.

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
- [Design & Feste](design.md)
