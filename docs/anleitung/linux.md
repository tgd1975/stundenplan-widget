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
Paket, prüft es und installiert es. Bei der ersten Installation öffnet sich danach das
Einstellungsfenster. Fehlen GTK 4 und libadwaita, läuft die Einrichtung stattdessen im Terminal.
Das Widget „Übersicht“ startet ab jetzt bei jeder Anmeldung.

??? info "Genauer: von Hand installieren"

    ```bash
    sudo apt install conky-all libsecret-tools python3-gi gir1.2-adw-1
    ```

    Unter Fedora heißt der Befehl `sudo dnf install conky libsecret python3-gobject libadwaita`.
    Unter Arch heißt er `sudo pacman -S conky libsecret python-gobject libadwaita`.

    Lade `stundenplan-widget-linux-….tar.gz` von der
    [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) und entpacke es. Das
    Archiv enthält den Ordner `stundenplan-widget-linux-<Version>`. Wechsle dorthin und starte
    das Skript:

    ```bash
    cd stundenplan-widget-linux-<Version>
    ```

    ```bash
    sh linux/install.sh
    ```

    Das Skript kopiert alles nach `~/.local/share/stundenplan-widget/` und legt den Eintrag im
    App-Menü an. Beim ersten Mal öffnet es das Einstellungsfenster. Es startet auch das Widget
    „Übersicht“ und richtet den Autostart ein.

## So stellst du alles ein

Öffne im App-Menü **Stundenplan-Widget**. Das Fenster hat fünf Reiter:

- **Zugänge:** hinzufügen, ändern und entfernen, dazu Anzeigename und Geburtstag der Kinder. Beim
  Hinzufügen prüft **Prüfen und speichern** die Anmeldung.
- **Widgets:** weitere Widgets, ihre Reihenfolge und die **Größe** jedes Widgets
- **Anordnung:** wie die Widgets stehen und auf welchem Bildschirm
- **Darstellung:** Design und Fest
- **Allgemein:** Kürzel, Lehrkraft, Neu laden, Info und die Ordner der Dateien

Jede Änderung gilt sofort, auch in Widgets, die gerade laufen. Mit dem Knopf ⟳ oben links lädst du
die Daten sofort neu.

![Einstellungsfenster, Reiter Widgets: die Liste der Widgets, das erste aufgeklappt](../assets/bilder/linux-einstellung_widgets-standard-hell.png#only-light){ width="520" }
![Einstellungsfenster, Reiter Widgets: die Liste der Widgets, das erste aufgeklappt](../assets/bilder/linux-einstellung_widgets-standard-dunkel.png#only-dark){ width="520" }

## So ordnest du die Widgets an

Im Reiter **Widgets** legst du weitere Widgets an. Du wählst Inhalt, Kind, Höhe, **Größe** (70 bis
130 Prozent, in Fünferschritten) und einen hellen oder dunklen **Hintergrund**. Die Größe ändert
Schrift, Zeilen, Abstände und Breite gemeinsam; was in der Zeile steht und wo sie umbricht, bleibt
gleich. Die Reihenfolge änderst du mit ↑ ↓ oder indem du ein Widget am
Griff links auf einen anderen Platz ziehst. Im Reiter **Anordnung** wählst du die **Anordnung**
für alle:

- **Frei (bleibt stehen):** Die Widgets bleiben, wo sie sind. Ein neues Widget bekommt den ersten
  freien Platz in seiner Ecke.
- **Zeile:** Alle stehen nebeneinander.
- **Spalte:** Alle stehen untereinander.
- **Block:** Sie stehen in einem Raster. Die Zahl der **Spalten** wählst du.

Bei Zeile, Spalte und Block wählst du auch die **Ausrichtung**: rechts, links oder mittig.

![Einstellungsfenster, Reiter Anordnung: Anordnung und Bildschirm](../assets/bilder/linux-einstellung_anordnung-standard-hell.png#only-light){ width="520" }
![Einstellungsfenster, Reiter Anordnung: Anordnung und Bildschirm](../assets/bilder/linux-einstellung_anordnung-standard-dunkel.png#only-dark){ width="520" }

Mit mehreren Bildschirmen wählst du im Reiter **Anordnung** auch den **Bildschirm**, auf dem Zeile,
Spalte und Block anordnen (Vorgabe: der Hauptbildschirm). Ist er nicht angeschlossen, stehen die
Widgets so lange auf dem Hauptbildschirm; sie kehren nach spätestens einer Minute zurück, sobald er wieder da ist. Unter Wayland
sieht Linux nur, was XWayland meldet; ohne Angabe gilt der Hauptbildschirm.

Zwischen zwei Widgets und zum Rand des Bildschirms bleiben 24 px. Die Leisten deines
Desktops bleiben frei. Passt eine Zeile, eine Spalte oder ein Block nicht auf den Bildschirm, geht sie in
einer zweiten Zeile oder Spalte weiter. Der Block hat dann weniger Spalten.

Wechselst du zu **Frei**, rührt sich kein Widget. Linux kennt kein Ziehen der Widgets mit der Maus.
Einen anderen Platz wählst du im Reiter **Widgets** bei **Ecke**.

Die **Höhe** kann fest sein. Dann steht am Ende zum Beispiel „+ 3 weitere“. Oder sie richtet sich
nach dem Inhalt. Dann rücken die Widgets nach.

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

Als `ART` gehen `stundenplan`, `naechste` ([Nächste Stunde](../widgets/naechste-stunde.md)), `hausuebungen`, `tests`, `klassenbuch` (die Klassenbucheinträge),
`abwesenheiten`, `mitteilungen`, `sammel` (das Sammelwidget) und `uebersicht`. Bei `-k` gibst du
Vorname, Nachname, Schüler-ID oder `alle` an. Beim Sammelwidget wählst du mit `--bereiche` die
Bereiche, zum Beispiel `--bereiche klassenbuch,abwesenheiten,mitteilungen`.

Mit `--kompakt` zeigt der Stundenplan jede Stunde in einer Zeile. Das gilt auch für den
Stundenplan im Sammelwidget. Ein neues Sammelwidget legst du immer kompakt an, im Einstellungsfenster
kannst du es ausschalten. Mit `--ueberfaellig` zeigen die Hausübungen auch die überfälligen der
letzten 7 Tage. Im Einstellungsfenster sind es die Schalter **Kompakt – eine Zeile je Stunde** und
**Überfällige Hausübungen zeigen (bis 7 Tage)** im Reiter **Widgets**. Mit nur einem Kind fragt das
Fenster nicht nach dem Kind. Das Widget bekommt es fest.

Entschuldigte Abwesenheiten verschwinden nach 7 Tagen, gelesene Mitteilungen nach 14 Tagen. Willst
du das anders, gib `--entschuldigte-ausblenden` oder `--gelesene-ausblenden` an, gefolgt von `3`,
`7`, `14` oder `0` für nie. Im Einstellungsfenster sind es die Zeilen **Entschuldigte ausblenden**
und **Gelesene ausblenden** im Reiter **Widgets**.

Mit `alle` wechselt das Widget alle 20 Sekunden das Kind, denn Conky reagiert nicht auf Klicks.
Die Zeit änderst du mit `--rotate`. Übersicht und Mitteilungen wechseln nie. Sie zeigen alle Kinder
zusammen.

## Wenn unter Wayland kein Widget bleibt

| Desktop | Was du tust |
|---|---|
| alle mit X11 | nichts |
| GNOME mit Wayland, zum Beispiel Ubuntu | nichts |
| KDE Plasma, Sway, Hyprland mit Wayland | in der Datei des Widgets `out_to_wayland = true, out_to_x = false,` setzen |

Die Dateien der Widgets liegen in `~/.local/share/stundenplan-widget/widgets/`.

Die Änderung bleibt nicht dauerhaft. Das Programm schreibt die Dateien neu:

- bei jeder Änderung im Einstellungsfenster
- bei **Zeile**, **Spalte** und **Block** immer wieder, sobald ein Widget neu zeichnet
- beim Design **Jahreszeiten**

Am längsten hält sie bei der Anordnung **Frei** ohne Jahreszeiten: bis zur nächsten Änderung im
Einstellungsfenster. Ein Update der Widgets lässt die Datei stehen. Einen dauerhaften Weg gibt es noch
nicht. Schreib dazu ein [Issue](kontakt.md#etwas-fehlt-oder-stimmt-nicht).

## So öffnest du die Info

Öffne im Einstellungsfenster oben rechts das Menü ☰ und wähle **Info zu Stundenplan-Widget**.
Dort steht auch die **Fehlerbehandlung** mit **Diagnose erstellen …**. Alles dazu steht auf der
Seite [Info und Diagnose](diagnose.md), auch der Befehl für das Terminal.

## Wenn etwas nicht geht

Such zuerst in den [Häufigen Fragen](faq.md). Zeigt das Widget alte Daten, lade neu. Klick im
Einstellungsfenster auf den Knopf ⟳ oben links oder gib im Terminal `python3 ~/.local/share/stundenplan-widget/stundenplan.py refresh` ein. Hilft
das nicht, erstell eine [Diagnose](diagnose.md#so-erstellst-du-eine-diagnose).

## So aktualisierst du die Widgets

Gib denselben Befehl noch einmal ein. Er lädt die neueste Version und ersetzt die alte. Deine
Zugänge, Passwörter und Einstellungen bleiben. Laufende Widgets starten dabei neu.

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
