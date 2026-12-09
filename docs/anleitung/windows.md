# Windows

Nach dieser Seite liegen die Widgets auf deinem Desktop. Du brauchst Windows 10 oder 11 und deinen
[WebUntis-Zugang](zugaenge.md).

<!-- geprueft: windows -->

![Das Stundenplan-Widget unter Windows: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/windows-stundenplan-standard-hell.png#only-light){ width="300" }
![Das Stundenplan-Widget unter Windows: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/windows-stundenplan-standard-dunkel.png#only-dark){ width="300" }

## So startest du das Programm

1. Öffne die [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases).
2. Lade `StundenplanWidget-Windows-….zip` herunter.
3. Entpacke die Datei in einen Ordner, in dem sie bleiben soll, etwa
   `Dokumente\StundenplanWidget`.
4. Starte `StundenplanWidget.exe`. Installieren musst du nichts.

!!! warning "Windows meldet „Unbekannter Herausgeber“"
    Windows kennt das Programm nicht, denn eine Unterschrift dafür kostet Geld. Klick auf
    **Weitere Informationen** → **Trotzdem ausführen**.

??? info "Genauer: das Programm selbst bauen"
    Wenn du das Programm selbst baust, kommt die Meldung nicht. Mach dazu im entpackten Ordner
    einen Doppelklick auf `build.cmd`. Das nötige Werkzeug ist in Windows schon enthalten.

## So aktualisierst du das Programm

1. Wähl im Menü des Symbols im Infobereich **Beenden**.
2. Lade auf der [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) die neue
   ZIP-Datei.
3. Entpack sie in denselben Ordner wie die alte. Ersetz die vorhandenen Dateien.
4. Starte `StundenplanWidget.exe`.

Deine Zugänge, Passwörter und Widgets bleiben. Sie liegen nicht im Programmordner.

## So richtest du deinen Zugang ein

Beim ersten Start öffnet sich das Fenster für deinen Zugang.

1. Gib bei **Schule suchen** den Namen oder den Ort ein, klick auf **Suchen** und dann auf den
   Treffer.
2. Trag Benutzername und Passwort ein.
3. Klick auf **Verbindung testen**. Du siehst die gefundenen Kinder und Bereiche.
4. Klick auf **OK** und dann auf **Speichern**. Auf dem Desktop erscheint ein Stundenplan-Widget.

## So verwaltest du die Widgets

Das Programm hat ein Symbol neben der Uhr, im **Infobereich** der Taskleiste.

| Wo | Menüpunkt | Wirkung |
|---|---|---|
| Symbol im Infobereich | **Widget hinzufügen ▸** | Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen, Sammelwidget, Übersicht |
| | **Zugänge & Einstellungen …** | Zugänge, Anzeige, Design, Geburtstage |
| | **Jetzt aktualisieren** | lädt die Daten sofort neu |
| | **Mit Windows starten** | startet das Programm bei jeder Anmeldung |
| Rechtsklick auf ein Widget | **Kompakt – eine Zeile je Stunde** | Stundenplan und Sammelwidget: eine Zeile je Stunde statt zwei |
| | **Überfällige Hausübungen zeigen (bis 7 Tage)** | Hausübungen und Sammelwidget: nicht erledigte, die schon vorbei sind, stehen oben in Rot |
| | **Immer im Vordergrund** | sonst liegt das Widget hinter allen Fenstern |
| | **Widget entfernen** | nimmt das Widget vom Desktop |

![Menü eines Widgets: oben Kind und Immer im Vordergrund, darunter Widget hinzufügen mit der Liste der Widgets, unten Info und Beenden](../assets/bilder/windows-menu-standard-hell.png){ width="430" }

Du verschiebst ein Widget, indem du es mit der linken Maustaste ziehst. Am rechten Rand ziehst du
es breiter. Es merkt sich Platz und Breite.

## So stellst du alles ein

Wähl im Menü des Symbols **Zugänge & Einstellungen …**. Das Fenster hat diese Abschnitte:

- **WebUntis-Zugänge** und **Kinder:** Zugänge hinzufügen, ändern und entfernen. Dazu Anzeigename
  und Geburtstag jedes Kindes.
- **Widgets:** Reihenfolge und Höhe jedes Widgets
- **Anordnung der Widgets:** siehe unten
- **Anzeige:** wie oft die Daten laden, Grunddesign, Breite neuer Widgets, Deckkraft, Kürzel,
  Lehrkraft und **Mit Windows starten**
- **Design** und **Feste:** siehe [Design & Feste](design.md)

Eine Änderung gilt, sobald du auf **Speichern** klickst. Unten liegt der Knopf **Info**.

## So ordnest du die Widgets an

Unter **Anordnung der Widgets** wählst du die **Anordnung** für alle Widgets:

- **Frei:** Jedes Widget steht, wo du es hinziehst.
- **Zeile:** Alle stehen nebeneinander, rechts, links oder mittig.
- **Spalte:** Alle stehen untereinander.
- **Block:** Sie stehen in einem Raster, die Zahl der Spalten wählst du.

Zwischen zwei Widgets und zum Rand des Bildschirms bleiben 24 px. Passt eine Zeile, eine Spalte
oder ein Block nicht auf den Bildschirm, bricht sie um. Zeile, Spalte und Block ordnen in der
Reihenfolge der Liste unter **Widgets** an. Ändere sie mit den Pfeilen.

Ziehst du ein Widget in einer Zeile, Spalte oder einem Block mit der Maus, wechselt die Anordnung
auf **Frei**. Das Widget bleibt, wo du es loslässt. Die anderen bleiben stehen.

Unter **Widgets** wählst du auch die **Höhe** jedes Widgets: **so hoch wie der Inhalt** oder
**fest**. Eine feste Höhe liegt zwischen 120 und 1600 Pixeln. Was nicht hineinpasst, wird gekürzt.
Am Ende steht dann „+ 3 weitere“.

## So öffnest du die Info

Wähl im Menü des Symbols **Info**. Du erreichst sie auch im Einstellungsfenster mit dem Knopf
**Info**. Das Fenster zeigt:

- Name und Version des Programms
- den Hinweis, dass das Projekt inoffiziell ist und nicht mit der Untis GmbH verbunden
- das Versprechen: keine Werbung, kein Tracking, keine Server außer WebUntis
- Links zu Website, Anleitung für Windows, Quelltext und „Problem melden“ sowie **Auf meinem Gerät geprüft**: Das öffnet im Browser das Formular für die Seite [Geprüfte Geräte](geprueft.md), schon mit Plattform, Gerät, Betriebssystem und Version der Widgets ausgefüllt (nie mit Namen, Schulen oder Zugängen). GitHub sieht diese Angaben schon beim Öffnen. Ein Eintrag entsteht erst, wenn du abschickst; vorher kannst du alles ändern. [Mehr dazu](datenschutz.md#die-meldung-auf-meinem-gerat-gepruft)
- die Zeile „© 2026 tgd1975 · MIT-Lizenz“ und daneben **Lizenztext anzeigen**

Unter **Fehlerbehandlung** stehen die Versionen von Programm, Windows und .NET Framework. Namen,
Schulen und Zugänge stehen nicht darin. Mit **Kopieren** legst du den Text in die Zwischenablage.
Füg ihn in eine Fehlermeldung ein.

## So erstellst du eine Diagnose

Fehlt ein Eintrag oder stimmt etwas nicht? Dann hilft eine Diagnose-Datei. Sie zeigt, wie WebUntis
auf deine Zugänge antwortet. Sie entsteht nur, wenn du es auslöst.

1. Öffne die **Info** und such **Fehlerbehandlung**.
2. Klick auf **Diagnose erstellen …**.
3. Wähl im Speichern-Dialog Ordner und Namen. Vorgeschlagen wird `stundenplan-diagnose.json` im
   Ordner Dokumente.
4. Warte kurz. Das Fenster zeigt „Diagnose wird erstellt … (kann eine halbe Minute dauern)“.
5. Danach steht dort „Gespeichert“ mit dem Namen der Datei.

Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern;
Passwörter kommen nie hinein. Sieh die Datei vor dem Weitergeben kurz durch. Häng sie dann an ein
[Issue](faq.md#etwas-fehlt-oder-stimmt-nicht).

Steht dort „Bitte zuerst einen Zugang hinzufügen.“, fehlt dir noch ein Zugang. Steht dort „Die Diagnose konnte nicht erstellt werden.“, versuch es noch einmal mit einem anderen Ordner.

## So entfernst du das Programm

1. Schalte im Menü **Mit Windows starten** aus und beende das Programm.
2. Lösch den Ordner mit `StundenplanWidget.exe`.
3. Lösch den Ordner `%APPDATA%\StundenplanWidget`.

??? info "Genauer: wo die Daten liegen"
    - Einstellungen: `%APPDATA%\StundenplanWidget\config.txt`. Die Passwörter darin sind
      verschlüsselt, mit dem Schutz von Windows (DPAPI). Lesen kann sie nur dein Windows-Konto.
    - Zuletzt geladene Daten: `%APPDATA%\StundenplanWidget\cache-<zugang>.json`
    - Nach einem Absturz: `%APPDATA%\StundenplanWidget\error.log` (Fehlertyp und Stelle im Programm, ohne Namen oder Inhalte)
    - Einstellungen aus Version 1 übernimmt das Programm von selbst. Die alte Datei bleibt ohne
      das Passwort als `config-v1.txt` erhalten.

## Wenn etwas nicht geht

Such zuerst in den [Häufigen Fragen](faq.md). Zeigt ein Widget alte Daten, wähl im Menü des Symbols
**Jetzt aktualisieren**. Hilft das nicht, erstell eine [Diagnose](#so-erstellst-du-eine-diagnose).
Nach einem Absturz steht eine Datei `error.log` im Ordner `%APPDATA%\StundenplanWidget`.

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Design & Feste](design.md)
