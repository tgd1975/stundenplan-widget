# Windows

Nach dieser Seite liegen die Widgets auf deinem Desktop. Du brauchst Windows 10 oder 11 (64-Bit) und deinen
[WebUntis-Zugang](zugaenge.md).

<!-- geprueft: windows -->

![Das Stundenplan-Widget unter Windows: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/windows-stundenplan-standard-hell.png#only-light){ width="300" }
![Das Stundenplan-Widget unter Windows: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/windows-stundenplan-standard-dunkel.png#only-dark){ width="300" }

## So startest du das Programm

1. Öffne die [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases).
2. Lade `StundenplanWidget-Windows-….zip` herunter.
3. Entpacke die Datei in einen Ordner, in dem sie bleiben soll, etwa
   `Dokumente\StundenplanWidget`.
4. Starte `StundenplanWidget.exe`. Installieren musst du nichts, auch kein .NET: die Datei bringt alles mit. Deshalb ist
   sie rund 64 MB groß.

!!! warning "Windows meldet „Unbekannter Herausgeber“"
    Windows kennt das Programm nicht, denn eine Unterschrift dafür kostet Geld. Klick auf
    **Weitere Informationen** → **Trotzdem ausführen**.

??? info "Genauer: das Programm selbst bauen"
    Wenn du das Programm selbst baust, kommt die Meldung nicht. Dazu installierst du das kostenlose
    [.NET-8-SDK](https://dotnet.microsoft.com/download/dotnet/8.0), lädst den Quelltext von der Seite des Projekts
    und rufst im Ordner `windows` den Befehl auf, den die Datei `README.md` dort nennt.

## So richtest du deinen Zugang ein

Beim ersten Start öffnet sich das Fenster für deinen Zugang. Das erste Stundenplan-Widget steht
dann schon auf dem Desktop. Nach dem Speichern zeigt es deine Daten.

1. Gib bei **Schule suchen** den Namen oder den Ort ein, klick auf **Suchen** und dann auf den
   Treffer.
2. Trag Benutzername und Passwort ein.
3. Klick auf **Verbindung testen**. Du siehst die gefundenen Kinder und Bereiche.
4. Klick auf **OK** und dann auf **Speichern**.

## So verwaltest du die Widgets

Das Programm hat ein Symbol neben der Uhr, im **Infobereich** der Taskleiste.

| Wo | Menüpunkt | Wirkung |
|---|---|---|
| Symbol im Infobereich | **Widget hinzufügen ▸** | Stundenplan, Nächste Stunde, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen, Sammel (das Sammelwidget), Übersicht |
| | **Zugänge & Einstellungen …** | Zugänge, Anzeige, Design, Geburtstage |
| | **Jetzt aktualisieren** | lädt die Daten sofort neu |
| | **Mit Windows starten** | startet das Programm bei jeder Anmeldung |
| | **Info** | öffnet die Info, siehe unten |
| | **Beenden** | schließt das Programm |
| Rechtsklick auf ein Widget | **Kind ▸** | wählt das Kind. Der Punkt steht nur da, wenn es mehrere Kinder gibt |
| | **Kompakt – eine Zeile je Stunde** | Stundenplan und Sammelwidget: eine Zeile je Stunde statt zwei (beim Sammelwidget am Anfang eingeschaltet) |
| | **Überfällige Hausübungen zeigen (bis 7 Tage)** | Hausübungen und Sammelwidget: nicht erledigte, die schon vorbei sind, stehen oben in Rot |
| | **Entschuldigte ausblenden ▸** | Abwesenheiten und Sammelwidget: entschuldigte verschwinden nach 3, 7 oder 14 Tagen oder nie (am Anfang nach 7) |
| | **Gelesene ausblenden ▸** | Mitteilungen und Sammelwidget: gelesene verschwinden nach 3, 7 oder 14 Tagen oder nie (am Anfang nach 14) |
| | **Bereiche ▸** | Sammelwidget: welche Bereiche es zeigt, mindestens einer |
| | **Immer im Vordergrund** | sonst liegt das Widget hinter allen Fenstern |
| | **Widget entfernen** | nimmt das Widget vom Desktop |
| | die Punkte des Symbols | dazu **WebUntis im Browser öffnen**. Der Punkt ist grau, wenn das Widget keinen vollständigen Zugang hat |

![Menü eines Widgets: oben Kind und Immer im Vordergrund, darunter Widget hinzufügen mit der Liste der Widgets, unten Info und Beenden](../assets/bilder/windows-menu-standard-hell.png){ width="430" }

Das Widget **Nächste Stunde** ist ein Fenster wie die anderen. Was es zeigt, steht unter
[Nächste Stunde](../widgets/naechste-stunde.md).

Du verschiebst ein Widget, indem du es mit der linken Maustaste ziehst. Am rechten Rand ziehst du
es breiter. Es merkt sich Platz und Breite.

## So stellst du alles ein

Wähl im Menü des Symbols **Zugänge & Einstellungen …**. Das Fenster hat diese Abschnitte:

- **WebUntis-Zugänge** und **Kinder:** Zugänge hinzufügen, ändern und entfernen. Dazu Anzeigename
  und Geburtstag jedes Kindes.
- **Widgets:** Reihenfolge und Höhe jedes Widgets
- **Anordnung der Widgets:** siehe unten
- **Anzeige:** wie oft die Daten laden, **Hintergrund** (**Wie Windows**, **Dunkel** oder
  **Hell**), Breite neuer Widgets, Deckkraft, Kürzel, Lehrkraft und **Mit Windows starten**
- **Design** und **Feste:** siehe [Design & Feste](design.md)

Eine Änderung gilt, sobald du auf **Speichern** klickst.

## So ordnest du die Widgets an

Unter **Anordnung der Widgets** wählst du die **Anordnung** für alle Widgets:

- **Frei:** Jedes Widget steht, wo du es hinziehst.
- **Zeile:** Alle stehen nebeneinander.
- **Spalte:** Alle stehen untereinander.
- **Block:** Sie stehen in einem Raster. Die Zahl der **Spalten** wählst du.

Bei Zeile, Spalte und Block wählst du auch die **Ausrichtung**: rechts, links oder mittig.

Zwischen zwei Widgets und zum Rand des Bildschirms bleiben 24 px. Passt eine Zeile, eine Spalte
oder ein Block nicht auf den Bildschirm, bricht sie um. Zeile, Spalte und Block ordnen in der
Reihenfolge der Liste unter **Widgets** an. Ändere sie mit den Pfeilen.

Ziehst du ein Widget in einer Zeile, Spalte oder einem Block mit der Maus, wechselt die Anordnung
auf **Frei**. Das Widget bleibt, wo du es loslässt. Die anderen bleiben stehen.

Unter **Widgets** wählst du auch die **Höhe** jedes Widgets: **so hoch wie der Inhalt** oder
**fest**. Eine feste Höhe liegt zwischen 120 und 1600 Pixeln. Was nicht hineinpasst, wird gekürzt.
Am Ende steht dann zum Beispiel „+ 3 weitere“.

## So öffnest du die Info

Klick im Menü des Symbols auf **Info**. Du erreichst sie auch im Einstellungsfenster mit dem Knopf
**Info**. Dort steht auch die **Fehlerbehandlung** mit **Diagnose erstellen …**. Alles dazu steht
auf der Seite [Info und Diagnose](diagnose.md).

## Wenn etwas nicht geht

Such zuerst in den [Häufigen Fragen](faq.md). Zeigt ein Widget alte Daten, wähl im Menü des Symbols
**Jetzt aktualisieren**. Hilft das nicht, erstell eine
[Diagnose](diagnose.md#so-erstellst-du-eine-diagnose). Nach einem Absturz hilft das
[Fehlerprotokoll](datenschutz.md#fehlerprotokolle).

## So aktualisierst du das Programm

1. Wähl im Menü des Symbols im Infobereich **Beenden**.
2. Lade auf der [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) die neue
   ZIP-Datei.
3. Entpack sie in denselben Ordner wie die alte. Ersetz die vorhandenen Dateien.
4. Starte `StundenplanWidget.exe`.

Deine Zugänge, Passwörter und Widgets bleiben. Sie liegen nicht im Programmordner.

## So entfernst du das Programm

1. Schalte im Menü **Mit Windows starten** aus und beende das Programm.
2. Lösch den Ordner mit `StundenplanWidget.exe`.
3. Lösch den Ordner `%APPDATA%\StundenplanWidget`.

**Hast du die App aus dem Microsoft Store?** Entfern sie in den Windows-Einstellungen unter **Apps**.
Wo ihre Daten liegen, hängt davon ab, ob es den Ordner `%APPDATA%\StundenplanWidget` schon gab:

- Du hattest vorher die ZIP-Fassung eingerichtet: Die App benutzt denselben Ordner und liest deine
  Zugänge und Passwörter von dort. Der Ordner bleibt nach dem Entfernen der App liegen, auch mit dem
  Passwort darin. Lösch ihn von Hand, wie oben bei Schritt 3, wenn du das willst.
- Du hast nur die App aus dem Store benutzt: Ihre Daten liegen in einem privaten Ordner der App.
  Windows löscht ihn beim Entfernen der App mit, auch das Passwort.

??? info "Genauer: wo die Daten liegen"
    - Einstellungen: `%APPDATA%\StundenplanWidget\config.txt`. Die Passwörter darin sind
      verschlüsselt, mit dem Schutz von Windows (DPAPI). Lesen kann sie nur dein Windows-Konto.
    - Zuletzt geladene Daten: `%APPDATA%\StundenplanWidget\cache-<zugang>.json`
    - Fehlerprotokoll: `%APPDATA%\StundenplanWidget\error.log`, siehe
      [Datenschutz](datenschutz.md#fehlerprotokolle)
    - Einstellungen aus Version 1 übernimmt das Programm von selbst. Die alte Datei bleibt ohne
      das Passwort als `config-v1.txt` erhalten.
    - App aus dem Microsoft Store ohne die ZIP-Fassung: Dieselben Dateien liegen im privaten Ordner
      der App, unter `%LOCALAPPDATA%\Packages\` im Ordner der App (dort in `LocalCache\Roaming\StundenplanWidget`).

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Design & Feste](design.md)
