# stundenplan-widget – Linux (Conky)

Desktop-Widgets mit Daten aus WebUntis, umgesetzt mit [Conky](https://github.com/brndnmtthws/conky)
und Python ohne Zusatzpakete (Python ≥ 3.10). Eingerichtet wird im Fenster **Stundenplan-Widget**
aus dem App-Menü (GTK 4 und libadwaita; fehlen sie, öffnet sich die Einrichtung im Terminal).

| Widget | Inhalt |
|---|---|
| `stundenplan` | heutiger Schultag, nach der letzten Stunde der nächste |
| `naechste` | Nächste Stunde: Jetzt, Pause, Dann und Danach mit Raum und Lehrkraft; Entfall (✗) und Änderungen (⇄) mit Zeichen und Wort; nach der letzten Stunde „Schluss für heute“ und die erste Stunde des nächsten Schultags. Springt zum Stundenwechsel ohne neuen Abruf um (der Inhalt wird alle 30 Sekunden aus dem Zwischenspeicher gerechnet) |
| `hausuebungen` | offene Hausübungen nach Fälligkeit, erledigte ausgegraut |
| `tests` | anstehende Tests/Schularbeiten |
| `klassenbuch` | Klassenbucheinträge der letzten 30 Tage |
| `abwesenheiten` | Abwesenheiten und Verspätungen der letzten 30 Tage, nicht entschuldigte rot; entschuldigte nach 7 Tagen ausgeblendet (`--entschuldigte-ausblenden 3\|7\|14\|0`, 0 = nie) |
| `mitteilungen` | Nachrichten des Tages und Mitteilungen – ungelesene immer, gelesene 14 Tage lang (`--gelesene-ausblenden 3\|7\|14\|0`, 0 = nie: 30 Tage) |
| `sammel` | mehrere Bereiche untereinander, der Stundenplan ganz, jeder andere Bereich mit höchstens drei Einträgen und „+ N weitere“ – du wählst, welche (Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen) |
| `uebersicht` | das Wichtigste: Mitteilungen, Änderungen, Tests, fällige Hausübungen, Klassenbucheinträge, Abwesenheiten |

Neun Arten, Begriffe wie in WebUntis. Mehrere Zugänge (Schüler- und Eltern-Konten) und mehrere
Kinder: pro Widget ein bestimmtes Kind oder „alle“ (wechselt automatisch alle 20 Sekunden). Übersicht
und Mitteilungen zeigen bei „alle“ alles zusammen; Mitteilungen gehören zum Zugang, mit einem Kind
zeigt das Widget die seines Zugangs.

## Installation

In einem Schritt (Pakete, Download mit Prüfsumme, `install.sh`, Einrichtung):

```bash
curl -fsSL https://raw.githubusercontent.com/tgd1975/stundenplan-widget/release/linux/get.sh | sh
```

(ohne curl: `wget -qO- … | sh`, curl wird dann mitinstalliert; erneut aufgerufen aktualisiert er nur. Lässt sich die Prüfsumme
nicht laden oder prüfen, bricht er ab, ohne zu installieren.) Von Hand:

```bash
sudo apt install conky-all libsecret-tools python3-gi gir1.2-adw-1
```

(Fedora: `sudo dnf install conky libsecret python3-gobject libadwaita`, Arch:
`sudo pacman -S conky libsecret python-gobject libadwaita`)

```bash
sh linux/install.sh
```

Das Skript
1. kopiert die Python-Dateien nach `~/.local/share/stundenplan-widget/`,
2. legt den Eintrag **Stundenplan-Widget** im App-Menü an (`~/.local/share/applications/`),
3. öffnet beim ersten Mal das Einstellungsfenster (Schule suchen, Benutzername, Passwort) und legt
   das Widget „Übersicht“ oben rechts mit Autostart an,
4. übernimmt bei einem Update die Widgets älterer Versionen und startet sie neu.

Kein root nötig (außer für die Paketinstallation).

## Design und Feste

Im Fenster unter **Darstellung** (Design, Feste) und **Zugänge** (Geburtstage der Kinder):
- Design: Standard, Jahreszeiten (Farben und Schmuck wechseln: ❄ Winter, Blume, Sonne, Blatt) oder eine
  Farbvorlage – Weltraum, Ozean, Dschungel, Einhorn, Lava, Goth (auch bei einem hellen Widget schwarz).
- Ein Fest nach Wahl (höchstens eines, zu jedem Design): Weihnachten (Advent bis 6. Jänner), Chanukka (Leuchter mit
  der Zahl der Lichter des Abends) oder Ramadan und Zuckerfest. Ramadan und Zuckerfest lassen sich
  um ±1–2 Tage verschieben, weil der Beginn von der Mondsichtung abhängt.
- Geburtstage der Kinder: am Geburtstag Ballons. Silvester und Neujahr: Feuerwerk.

Widgets mit hellem Hintergrund (im Fenster im Reiter **Widgets**, oder `--theme hell`) bekommen die
passenden dunkleren Akzentfarben.

## Einstellungen

Das Fenster **Stundenplan-Widget** (App-Menü, oder `python3 ~/.local/share/stundenplan-widget/einstellungen.py`):

| Reiter | Inhalt |
|---|---|
| Zugänge | hinzufügen (Schulsuche, Anmeldung wird geprüft), ändern, entfernen; je Kind Anzeigename im Widget und Geburtstag |
| Widgets | Reihenfolge (↑ ↓ oder am Griff ziehen); je Widget Inhalt, Kind, beim Sammel-Widget die Bereiche (mindestens einer), Ecke oder Platz, Höhe, **Größe** (70 bis 130 %, Schritt 5; `--groesse` bei `add-widget`), heller oder dunkler Hintergrund, entfernen |
| Anordnung | Frei, Zeile, Spalte, Block, Ausrichtung, Spalten; **Bildschirm**, auf dem angeordnet wird (Vorgabe: Hauptbildschirm) |
| Darstellung | Design und Fest |
| Allgemein | Kürzel, Lehrkraft, wie oft neu laden; Info; Ordner der Dateien |

**Größe:** Schrift, Zeilen, Abstände und Breite wachsen gemeinsam; was in der Zeile steht und wo sie umbricht, bleibt
gleich. Conky kennt nur ganze Punkte: die Schrift wird auf ganze Punkte gerundet. **Bildschirm:** aus
`xrandr --listmonitors` (Conky `xinerama_head`); Schlüssel aus Auflösung und Lage zum Hauptbildschirm. Fehlt der gewählte
Bildschirm, stehen die Widgets auf dem Hauptbildschirm und kehren zurück, wenn er wieder da ist. Bei **Frei** behält jedes
Widget seinen Platz, der Bildschirm gilt für alle Widgets (Conky-Fenster lassen sich nicht ziehen, es gibt keinen Bildschirm
je Widget). Unter Wayland gilt, was XWayland meldet, sonst der Hauptbildschirm.

Jede Änderung gilt sofort, auch nach `setup` im Terminal. Der Knopf oben links lädt die Daten
sofort neu.

**Info** (Hauptmenü ☰ → „Info zu Stundenplan-Widget“, ein eigenes Fenster, weil der Standard-Dialog
von libadwaita keine Knöpfe kennt): Symbol, Name und Version, Beschreibung („stundenplan-widget ist ein eigenes Projekt
und nicht von Untis. Untis und WebUntis sind Marken der Untis GmbH.“ – „Keine Werbung, kein Tracking, keine Server außer WebUntis.“),
Links (Website, Anleitung für Linux, Quelltext, Problem melden, Auf meinem Gerät geprüft – öffnet die Vorlage `geraet.yml` schon ausgefüllt, `diagnose.geraet_link`), „© 2026 tgd1975 · MIT-Lizenz“ mit
dem Lizenztext zum Aufklappen (gleich `LICENSE`, ein Test vergleicht beide). Unter **Fehlerbehandlung**
stehen die Versionen (Widget, Python, GTK, libadwaita, Sitzung, Conky, `secret-tool`; ohne Namen,
Schulen oder Zugänge) mit „Kopieren“ und der Knopf **Diagnose erstellen …**: Er fragt im Speichern-Dialog
nach der Datei (Vorgabe `stundenplan-diagnose.json`), ruft dann jeden Zugang einmal ab (im Hintergrund,
das Fenster bleibt bedienbar; „Diagnose wird erstellt … (kann eine halbe Minute dauern)“) und
speichert denselben Bericht wie `stundenplan.py diagnose` (`write_diagnose`, Regeln siehe unten).
Ohne Zugang steht dort „Bitte zuerst einen Zugang hinzufügen.“. Misslingt es, steht ein fester Satz
da („Die Diagnose konnte nicht erstellt werden.“) – nie der Text einer Ausnahme, ein Pfad oder
etwas vom Zugang (SI-7).

Farben: Schalter, Häkchen, Auswahlpunkte und der Hauptknopf sind hell in `tinte` (#2B45D4), dunkel
in `accent` (#8EA0FF) mit `on-status` als Schrift darauf; Links und Fokus in `accent`; die
Überschriften der Gruppen bleiben in der Systemfarbe (`brand_css` in `einstellungen.py`).

So bleibt das Bild ruhig: Das Skript schreibt den fertigen Inhalt jedes Widgets in eine Datei
(`~/.cache/stundenplan-widget/anzeige/`), Conky liest sie alle 2 s (`catp`) und rechnet selbst
nichts (`texeci` im Hintergrund: bei einem Widget, das zwischen Kindern wechselt, im Takt des Wechsels – Vorgabe alle 20 Sekunden, nie öfter als alle 5 und nie seltener als jede Minute –, sonst jede Minute). Neue Daten, Namen und Designs erscheinen so ohne
Neustart. Nur Position, Breite und Hintergrundfarbe liest Conky beim Start – dann startet das
betroffene Widget neu, und zwar nahtlos: Erst steht das neue Fenster mit seinem Inhalt, dann geht
das alte. (`SIGUSR1` baut das Fenster ebenso neu auf.) Ein Update übernimmt das in vorhandene
Widget-Dateien; eine von Hand geänderte Inhaltszeile bleibt, wie sie ist.

**Mehrere Widgets:** Jedes ist ein eigenes Conky-Fenster, zwischen zwei Widgets und zum Rand des
Bildschirms bleiben 24 px (sichtbar; Conky setzt ein Fenster 16 px weiter außen als `gap_x` und
`gap_y`, darum steht dort 40). Oben bleibt die Leiste des Desktops frei: Conky rechnet `gap_y` vom
Bildschirm, nicht von der Arbeitsfläche. Das Skript liest die Höhe der Leiste aus `_NET_WORKAREA`
(`xprop`) und setzt die Widgets 24 px darunter; ist sie nicht zu ermitteln, bleibt es bei `gap_y = 70`.

| Anordnung | Wirkung |
|---|---|
| frei | jedes Widget bleibt an seinem Platz (auch beim Wechsel von Zeile, Spalte oder Block); ein neues nimmt den ersten freien Platz seiner Ecke |
| Zeile | alle nebeneinander oben, rechts, links oder mittig; zu breit: weiter in einer zweiten Zeile |
| Spalte | alle untereinander, rechts, links oder mittig; zu hoch: weiter in einer zweiten Spalte |
| Block | Raster mit wählbarer Spaltenzahl, zeilenweise gefüllt; zu breit: weniger Spalten (wie bei der Zeile) |

Zeile, Spalte und Block ordnen in der Reihenfolge der Liste an (Reiter „Widgets“: ↑ ↓ oder am Griff ziehen).

**Höhe:** je Widget fest (in px; was nicht hineinpasst, wird gekürzt: „+ 3 weitere“) oder so
hoch wie der Inhalt. Für Spalte und Block berechnet das Skript die Höhe aus dem Inhalt, bei
wechselnden Kindern die größte. Es vergleicht sie mit dem echten Fenster (`xwininfo`) und rückt die
Widgets nach, wenn sich der Inhalt ändert. Den Bildschirm liest es mit `xrandr`.

## Bedienung

`P=~/.local/share/stundenplan-widget/stundenplan.py`

| Befehl | Wirkung |
|---|---|
| `python3 $P setup` | wie das Fenster, im Terminal: Zugänge, Anzeige, Namen der Kinder, Design |
| `python3 $P kinder` | gefundene Kinder mit Klasse und ID |
| `python3 $P add-widget uebersicht` | Widget anlegen (erster freier Platz), in den Autostart eintragen und starten |
| `python3 $P add-widget hausuebungen -k mia --position top_left --theme hell` | Widget für ein bestimmtes Kind |
| `python3 $P list-widgets` / `remove-widget NAME` | angelegte Widgets verwalten |
| `python3 $P anordnen block --seite rechts --spalten 2` | alle Widgets anordnen: `frei`, `zeile`, `spalte`, `block`; Seite `rechts`, `links`, `mitte` |
| `python3 $P add-widget tests --height 300` | Widget mit fester Höhe |
| `python3 $P add-widget sammel --bereiche stundenplan,hausuebungen,tests` | Sammel-Widget mit diesen Bereichen (ohne `--bereiche`: alle) |
| `python3 $P show -w tests -k alle` | Inhalt im Terminal (alle Kinder nacheinander) |
| `python3 $P refresh` | sofort neu laden (auch nach „Passwort falsch“) |
| `python3 $P diagnose` | anonymisierte Serverantworten speichern (siehe unten) |

`-k` akzeptiert Vorname, Nachname, Schüler-ID oder `alle`. Positionen: `top_left`, `top_right`,
`top_middle`, `bottom_…`, `middle_…`; Breite mit `--width`; `--gap X Y` setzt den Abstand zum Rand
fest statt des ersten freien Platzes.

Conky fragt das Skript jede Minute ab. Die Daten werden alle 30 Minuten (einstellbar)
im Hintergrund neu geladen – Conky hängt dabei nicht. Nach einem Fehler (Netz, Server, Schlüsselbund)
vergehen 5 Minuten bis zum nächsten Versuch. Pro Konto läuft immer nur eine Anmeldung bei WebUntis:
Abruf, „Verbindung testen“ und die Diagnose warten aufeinander (Sperre `refresh.lock`).

Das Widget heißt nach seiner Art (`hausuebungen`, `hausuebungen-2` …); welches Kind es zeigt, steht
nur in `config.json`, nicht im Dateinamen und nicht in der Befehlszeile (die sieht jeder auf dem Rechner).

## Aussehen anpassen

Inhalt, Kind, Ecke und Hintergrund stellt das Fenster unter **Widgets** ein. Alles Weitere steht in
der Datei des Widgets, `~/.local/share/stundenplan-widget/widgets/NAME.conkyrc`:
- Breite: `minimum_width`/`maximum_width` ändern **und** in der letzten Zeile vor `--anzeige` ein `--width 400` ergänzen
- Schrift: `font` ändern **und** dort ebenso `--font 'Noto Sans'` ergänzen
- Deckkraft: `own_window_argb_value`, Farben `color1` … `color6`

Die letzte Zeile nennt nur den Namen des Widgets; was es zeigt, liest das Skript aus `config.json`. Eine dort ergänzte
Option geht vor. Conky schneidet den Befehl nach rund 250 Zeichen ab, darum steht dort nicht mehr.

Conky liest die Datei beim Start: `pkill -f NAME.conkyrc`, dann `conky -c …/NAME.conkyrc &`.
Updates lassen die Datei, wie sie ist; ändert das Fenster das Widget (Ecke, Inhalt …), schreibt es
die Datei neu, und eigene Änderungen darin sind weg.

## Desktops & Wayland

- **X11** (alle Desktops): funktioniert direkt.
- **Wayland mit KDE Plasma, Sway, Hyprland:** in der Datei des Widgets
  `out_to_wayland = true, out_to_x = false,` aktivieren (Conky ≥ 1.19).
- **GNOME unter Wayland** (Standard bei Ubuntu/Fedora): funktioniert direkt, Conky läuft über
  XWayland. Geprüft mit Ubuntu 26.10.
- Die Widgets sind Fenster vom Typ `'dock'` unter allen anderen Fenstern: „Desktop anzeigen“
  (Super+D) lässt sie stehen. Erscheint ein Widget nicht: `own_window_type` auf `'desktop'`
  ändern – ein Update lässt einen von Hand gesetzten Typ stehen.
- Ohne Compositor ist der Hintergrund nicht halbtransparent; dann
  `own_window_argb_visual = false` setzen.

## Wenn etwas fehlt: `diagnose`

Stundenplan, Anmeldung und Token sind gut belegt. Wie WebUntis Hausübungen, Kinderliste
(Eltern-Konto), Abwesenheiten und Klassenbucheinträge genau liefert, ist teils nur aus anderen Projekten
erschlossen. Zeigt ein Widget „nicht verfügbar“ oder fehlen Einträge:

```bash
python3 ~/.local/share/stundenplan-widget/stundenplan.py diagnose
```

Dasselbe geht im Fenster: **Info** → **Fehlerbehandlung** → **Diagnose erstellen …**. Der Befehl
speichert `~/stundenplan-diagnose.json` (oder `--out DATEI`) mit dem **Aufbau** der Serverantworten
(Felder, Statuswerte, Datumsangaben). Ersetzt sind (SI-7):

- Namen und Texte durch `<Text, N Zeichen>`; Texte unter Aufzählungs-Schlüsseln (`status`, `type`, `role` …)
  bleiben nur, wenn sie ein einzelnes Wort aus `A–Z a–z 0–9 _ -` mit höchstens 40 Zeichen sind (kein
  Punkt, kein Doppelpunkt, kein Leerzeichen);
- Kennungen (Zahlen größer als 0 unter `id` oder unter Schlüsseln, die auf `Id`, `id`, `ID`, `Ids`, `ids`
  oder `IDs` enden, auch in Listen, und Ziffern-Schlüssel) durch Nummern 1, 2, 3 …; 0 und negative Werte
  („nicht gesetzt“) bleiben; dieselbe Kennung hat im ganzen Bericht dieselbe Nummer,
  auch über mehrere Zugänge;
- Werte unter Schlüsseln mit `birth` durch `<Datum>`;
- Listen auf drei Einträge (`… N Einträge insgesamt`), mehr als zwölf Ebenen Tiefe durch `…`;
- je Zugang steht `serverVersion` (nur Ziffern und Punkte, `""` = unbekannt) im Bericht;
- die Fehlertexte im Bericht (`error`, `sectionErrors`, `messagesError`) durch feste Sätze der Form
  `<Code>: <Text>` – ohne Server, Schule, Benutzer, Klasse und ohne Text vom Server. Das Fenster
  und `show` zeigen weiter die ausführlichen Meldungen.

Die Datei bitte durchsehen und an ein Issue anhängen. Die gemeinsamen Testfälle für alle Plattformen
stehen in `gemeinsam/faelle/diagnose.json`.

## Daten & Sicherheit

- Nur `https://`: Eine Server-Adresse mit `http://` wird abgelehnt.
- `~/.config/stundenplan-widget`, `~/.cache/stundenplan-widget` und die Widget-Dateien
  (`~/.local/share/stundenplan-widget/widgets/`, der Autostart-Eintrag je Widget) kann nur dein Benutzer
  lesen (Ordner `0700`, Dateien `0600`); vorhandene Dateien werden beim Start nachgezogen. Dateien
  entstehen über eine Zwischendatei und werden atomar ersetzt – ein anderer Prozess liest nie eine halbe.
- Einstellungen: `~/.config/stundenplan-widget/config.json` (ohne Passwörter, mit der Liste der Widgets;
  Version 1 wird automatisch übernommen)
- Beiseitegelegte Einstellungen: `~/.config/stundenplan-widget/config.unlesbar.json` (bei weiteren
  `config.unlesbar-2.json` usw.). Ist `config.json` kaputt, legt das Widget sie dorthin, meldet es und
  überschreibt sie nie. Sie liegt im privaten Ordner (`0600`), enthält kein Passwort, und das Widget löscht
  sie nicht – wenn du sie nicht mehr brauchst, löschst du sie selbst. Ist `config.json` nur gerade nicht
  lesbar (zum Beispiel gesperrt), bleibt sie unberührt und es wird nichts gespeichert.
- Passwort: nur im Schlüsselbund (GNOME-Schlüsselbund, KWallet oder KeePassXC über libsecret,
  Befehl `secret-tool`). Fehlt er oder ist er gesperrt, speichert `setup` nichts, und das Widget
  meldet den Fehler, ohne sich mit leerem Passwort anzumelden. Eine Klartextdatei
  `~/.config/stundenplan-widget/password` älterer Versionen wandert beim nächsten Abruf in den
  Schlüsselbund und wird gelöscht.
- Die Befehlszeile von `secret-tool` sehen alle Benutzer des Rechners (`ps`). Der Eintrag heißt darum
  „Stundenplan-Widget“ und trägt als Attribut `account` eine Kennung (32 Zeichen, ein HMAC über
  Benutzer@Schule@Server mit einem Zufallswert aus `~/.config/stundenplan-widget/schluessel.salz`, `0600`) –
  weder Benutzer noch Schule noch Server stehen darin. Einträge älterer Versionen (Attribut `account` =
  Benutzer@Schule@Server) ziehen beim ersten Zugriff von selbst um; das Passwort bleibt, der alte Eintrag wird
  gelöscht. Nur dieser Umzug nennt den alten Schlüssel noch auf der Befehlszeile, zum Lesen und zum Löschen des
  alten Eintrags. Scheitert das Speichern, meldet das Widget den Fehler und meldet sich nicht mit dem alten Eintrag
  an (der nächste Zugriff versucht den Umzug erneut). Scheitert nur das Löschen, räumt jeder weitere Zugriff auf, bis
  kein alter Eintrag mehr da ist.
- Das Salz verschlüsselt nichts. Ist es unlesbar oder kaputt, meldet das Widget einen Fehler und überschreibt es
  nie. Fehlt es, gehört kein Eintrag mehr einem Zugang: das nächste Speichern räumt sie erst weg, speichert dann und
  legt zuletzt ein neues Salz an (scheitert ein Schritt, bleibt kein neues Passwort liegen); auch das Entfernen eines
  Zugangs löscht sie, und scheitert das, bleibt der Zugang mit einer Fehlermeldung. Du gibst die Passwörter neu ein.
  `secret-tool clear service stundenplan-widget` räumt alle weg.
- Zwischenspeicher: `~/.cache/stundenplan-widget/state-<zugang>.json`
- Widgets: `~/.local/share/stundenplan-widget/widgets/*.conkyrc`, Autostart je Widget in `~/.config/autostart/`
- App-Menü: `~/.local/share/applications/de.stundenplanwidget.Einstellungen.desktop`, Symbol unter
  `~/.local/share/icons/hicolor/scalable/apps/`
- Bei „Benutzername oder Passwort falsch“ keine automatischen Wiederholungen
  (Schutz vor Kontosperre) – nach `setup` oder `refresh` geht es weiter.

## Deinstallation

```bash
pkill -f stundenplan-widget/; rm -r ~/.local/share/stundenplan-widget ~/.config/stundenplan-widget ~/.cache/stundenplan-widget ~/.config/autostart/stundenplan-widget*.desktop ~/.local/share/applications/de.stundenplanwidget.Einstellungen.desktop ~/.local/share/icons/hicolor/scalable/apps/stundenplan-widget.svg
```

Passwörter aus dem Schlüsselbund entfernen (alle Zugänge): `secret-tool clear service stundenplan-widget`

## Aufbau und Tests

| Datei | Aufgabe |
|---|---|
| `stundenplan.py` | die Befehle (`setup`, `refresh`, `show`, `conky`, `anordnen`, `upgrade`, `diagnose` …) und der Einrichtungsdialog |
| `einstellungen.py` | das Einstellungsfenster (GTK 4, libadwaita) |
| `konfig.py` | Pfade, Einstellungen, Bereiche, sicheres Schreiben, Umgang mit unlesbaren Dateien |
| `schluessel.py` | Passwörter im Schlüsselspeicher (`secret-tool`, Eintrag über eine Kennung statt Konto) |
| `abruf.py` | Abruf, Zustandsdateien, Sitzungssperre |
| `conky.py` | Darstellung, Vorlage der `.conkyrc`, Anpassung vorhandener Widget-Dateien |
| `widgets.py` | Widget-Dateien, Anordnung, Conky starten und neu starten |
| `diagnose.py` | Geräteangaben und der Diagnosebericht |
| `untis.py`, `feste.py` | WebUntis und die Regeln dazu; Feste und Designs (Referenz für die anderen Plattformen) |
| `texte.py` | erzeugt aus `gemeinsam/texte.json` (`python3 tools/gemeinsam_texte.py`), nicht von Hand ändern |

`install.sh` kopiert alle `*.py` außer den Tests. Die Tests liegen je Modul in `test_<modul>.py`;
`test_hilfe.py` ist der gemeinsame Unterbau.

```bash
python3 tools/mock_untis.py 8765
```

```bash
STUNDENPLAN_MOCK=http://127.0.0.1:8765 python3 -m unittest discover -s linux -p "test_*.py"
```
