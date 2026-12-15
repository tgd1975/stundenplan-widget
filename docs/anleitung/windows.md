# Windows

Nach dieser Seite zeigt Windows deinen Schultag als Widget: im Widget-Board von Windows 11, am
Sperrbildschirm oder als Fenster auf dem Desktop. Du brauchst Windows 10 oder 11 (64-Bit) und
deinen [WebUntis-Zugang](zugaenge.md).

<!-- geprueft: windows -->

## Die Widgets im Widget-Board

Das Widget-Board öffnest du mit ++win+w++. Die Widgets aus dieser App stehen dort als Karten in
drei Größen. Jede Karte zeigt dasselbe wie das Fenster am Desktop, nur kleiner und ohne
Kopfzeile. Den Namen des Widgets zeigt Windows über der Karte.

<div class="sw-zeichen" markdown>

| Im Widget-Board | Größe | Was die Karte zeigt |
|---|---|---|
| ![Karte klein: Stunde 3 Englisch läuft, Stunde 4 Geschichte entfällt, darunter + 3 weitere](../assets/bilder/windows-karte_stundenplan_klein-standard-hell.png#only-light) ![Karte klein: Stunde 3 Englisch läuft, Stunde 4 Geschichte entfällt, darunter + 3 weitere](../assets/bilder/windows-karte_stundenplan_klein-standard-dunkel.png#only-dark) | **klein** | Zwei Stunden ab jetzt, je Stunde Nummer, Fach und Raum, ein Entfall mit ✗ und rot durchgestrichen, darunter „+ 3 weitere“. Zeigt die Karte mehrere Kinder, steht statt des Datums der Vorname des Kindes. |
| ![Karte mittel: sechs Stunden, Stunde 3 läuft, eine Zeile je Stunde](../assets/bilder/windows-karte_stundenplan_mittel-standard-hell.png#only-light) ![Karte mittel: sechs Stunden, Stunde 3 läuft, eine Zeile je Stunde](../assets/bilder/windows-karte_stundenplan_mittel-standard-dunkel.png#only-dark) | **mittel** | Eine Zeile je Stunde, etwa sechs Stunden. |
| ![Karte groß: sieben Stunden, jede mit Lehrkraft und Hinweis](../assets/bilder/windows-karte_stundenplan_gross-standard-hell.png#only-light) ![Karte groß: sieben Stunden, jede mit Lehrkraft und Hinweis](../assets/bilder/windows-karte_stundenplan_gross-standard-dunkel.png#only-dark) | **groß** | Alle Stunden des Tages, jede mit Lehrkraft und Hinweis. |

</div>

Die Bilder zeigen den Stundenplan. Welche Größen jedes Widget hat, steht auf seiner
[Seite](../widgets/index.md). **Klein** gibt es nur für **Nächste Stunde**, **Stundenplan**,
**Tests** und **Hausübungen**.

### So stellst du eine Karte auf

1. Öffne mit ++win+w++ das Widget-Board und klick auf **+**.
2. Wähl ein Widget aus der Liste, zum Beispiel **Stundenplan**, und eine Größe.
3. Zeigt die Karte „Noch nicht eingerichtet: Zugang einrichten“, klick darauf. Es öffnet sich das
   Fenster für deinen Zugang, wie [weiter unten](#so-richtest-du-deinen-zugang-ein) beschrieben.
4. Willst du ein anderes Kind oder eine andere Einstellung, klick in der Karte auf **···** und
   dann auf **Widget anpassen**.

Bei **mittel** und **groß** hat die Karte unten Knöpfe: ◀ ▶ wechseln das Kind, wenn die Karte alle
Kinder zeigt, und **Zugänge & Einstellungen …** öffnet das Einstellungsfenster. Ein Klick auf die
Karte öffnet WebUntis im Browser.

!!! info "Neu und erst automatisch geprüft"
    Das Widget-Board und der Sperrbildschirm sind neu in dieser App. Wir haben sie bisher nur
    automatisch geprüft, noch nicht auf einem echten PC. Sieht bei dir etwas anders aus? Dann hilft
    eine [Rückmeldung](kontakt.md#etwas-fehlt-oder-stimmt-nicht).

### Am Sperrbildschirm

Windows 11 kann kleine Widgets am Sperrbildschirm zeigen, ohne dass jemand das Gerät entsperrt.
Dafür bietet diese App vier Widgets in der Größe **klein** an: **Nächste Stunde**, **Stundenplan**,
**Tests** und **Hausübungen**. Klassenbucheinträge, Abwesenheiten, Mitteilungen, Übersicht und das
Sammelwidget stehen dort nie zur Auswahl, denn sie enthalten mehr, als jeder am gesperrten PC sehen
soll. Welche Widgets am Sperrbildschirm stehen, stellst du in den Einstellungen von Windows ein. Die Karte dort hat keine Knöpfe. Sie zeigt nur an, ein Tippen öffnet
nichts. Im entsperrten Board öffnet die kleine Karte WebUntis.

## So bekommst du das Programm

Es gibt zwei Wege. Beide bringen die Fenster auf den Desktop. Nur der erste bringt auch die Karten
ins Widget-Board.

| | Aus dem Microsoft Store | Als ZIP-Datei |
|---|---|---|
| Widget-Board und Sperrbildschirm | ja, ab Windows 11 | nein |
| Fenster am Schreibtisch | ja | ja |
| Updates | der Store lädt sie | du lädst die ZIP |

### Aus dem Microsoft Store

Die App kommt in den Microsoft Store. Sobald sie dort steht, suchst du **Stundenplan-Widget**,
installierst sie und startest sie. Bis dahin nimmst du die ZIP-Datei.

Hattest du vorher die ZIP-Fassung eingerichtet, übernimmt die App deine Zugänge von dort. Du
musst nichts neu eintragen.

### Als ZIP-Datei, ohne Store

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

## So verwaltest du die Fenster am Desktop

Die Fenster auf dem Desktop gehören zum Programm, mit der ZIP-Datei wie aus dem Store. Das Programm
hat ein Symbol neben der Uhr, im **Infobereich** der Taskleiste. Das Widget-Board zeigt eigene
Karten und braucht dieses Menü nicht.

![Das Stundenplan-Widget als Fenster auf dem Desktop: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/windows-stundenplan-standard-hell.png#only-light){ width="300" }
![Das Stundenplan-Widget als Fenster auf dem Desktop: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/windows-stundenplan-standard-dunkel.png#only-dark){ width="300" }

| Wo | Menüpunkt | Wirkung |
|---|---|---|
| Symbol im Infobereich | **Widget hinzufügen ▸** | Stundenplan, Nächste Stunde, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen, Sammel (das Sammelwidget), Übersicht |
| | **Zugänge & Einstellungen …** | Zugänge, Widgets, Anordnung, Darstellung, Allgemein (Kinder und Geburtstage im Reiter Zugänge) |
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
| | **Größer**, **Kleiner**, **100 %** | die Größe des Widgets, 70 bis 130 Prozent in Schritten von 5 |
| | **Widget entfernen** | nimmt das Widget vom Desktop |
| | die Punkte des Symbols | dazu **WebUntis im Browser öffnen**. Der Punkt ist grau, wenn das Widget keinen vollständigen Zugang hat |

![Menü eines Widgets: oben Kind, Immer im Vordergrund und Größe, darunter Widget hinzufügen mit der Liste der Widgets, unten Info und Beenden](../assets/bilder/windows-menu-standard-hell.png){ width="430" }

Das Widget **Nächste Stunde** ist ein Fenster wie die anderen. Was es zeigt, steht unter
[Nächste Stunde](../widgets/naechste-stunde.md).

Du verschiebst ein Widget, indem du es mit der linken Maustaste ziehst. Am rechten Rand ziehst du
es breiter. Es merkt sich Platz und Breite. Die **Größe** stellst du im Menü ein (**Größer**,
**Kleiner**, **100 %**) oder im Einstellungsfenster im Reiter **Widgets**. Schrift, Zeilen,
Abstände und Breite wachsen gemeinsam, der Umbruch bleibt gleich: Ein Widget bei 80 % zeigt
dieselben Zeilen wie bei 100 %, nur kleiner. Das gilt für die Fenster am Desktop, nicht für die
Karten im Widget-Board.

## So stellst du alles ein

Wähl im Menü des Symbols **Zugänge & Einstellungen …**. Das Fenster hat fünf Reiter:

- **Zugänge:** Zugänge hinzufügen, ändern und entfernen. Dazu Anzeigename und Geburtstag jedes
  Kindes.
- **Widgets:** Reihenfolge, **Höhe** und **Größe** jedes Widgets
- **Anordnung:** die Anordnung der Widgets und der **Bildschirm**, siehe unten
- **Darstellung:** **Hintergrund** (**Wie Windows**, **Dunkel** oder **Hell**), Deckkraft, **Design** und
  **Feste**, siehe [Design & Feste](design.md)
- **Allgemein:** wie oft die Daten laden, Breite neuer Widgets, Kürzel, Lehrkraft, **Mit Windows
  starten** und der Knopf **Info**

Eine Änderung gilt erst, wenn du unter den Reitern auf **Speichern** klickst. Mit **Abbrechen**
verwirfst du sie. Das Fenster ist immer hell, auch wenn Windows dunkel ist. Die Widgets selbst
folgen dem **Hintergrund**, den du gewählt hast.

![Einstellungsfenster, Reiter Widgets: die Liste der Widgets mit Höhe und Größe](../assets/bilder/windows-einstellung_widgets-standard-hell.png){ width="480" }

## So ordnest du die Widgets an

Im Reiter **Anordnung** wählst du die **Anordnung** für alle Widgets:

- **Frei:** Jedes Widget steht, wo du es hinziehst.
- **Zeile:** Alle stehen nebeneinander.
- **Spalte:** Alle stehen untereinander.
- **Block:** Sie stehen in einem Raster. Die Zahl der **Spalten** wählst du.

Bei Zeile, Spalte und Block wählst du auch die **Ausrichtung**: rechts, links oder mittig. Die
**Ausrichtung** und die **Spalten** sind grau, solange sie nicht gelten.

![Einstellungsfenster, Reiter Anordnung: Anordnung und Bildschirm](../assets/bilder/windows-einstellung_anordnung-standard-hell.png){ width="480" }

Zwischen zwei Widgets und zum Rand des Bildschirms bleiben 24 px. Passt eine Zeile, eine Spalte
oder ein Block nicht auf den Bildschirm, bricht sie um. Der Rand gilt auch zur Taskleiste. Zeile,
Spalte und Block ordnen in der Reihenfolge der Liste unter **Widgets** an. Ändere sie mit den
Pfeilen.

Hast du mehr als einen Bildschirm, wählst du unter **Bildschirm**, auf welchem Zeile, Spalte und
Block anordnen. Der Hauptbildschirm gilt am Anfang. Die Liste zeigt jeden weiteren Bildschirm mit
Nummer, Auflösung und Lage, zum Beispiel „Bildschirm 2 · 2560 × 1440 · rechts vom
Hauptbildschirm“. Steckst du den gewählten Bildschirm ab, stehen die Widgets auf dem
Hauptbildschirm; steckst du ihn wieder an, gehen sie zurück. Deine Wahl bleibt dabei erhalten.
Bei **Frei** bleibt jedes Widget, wo es ist; liegt eines auf keinem Bildschirm mehr, kommt es auf
den Hauptbildschirm. Hat ein Bildschirm eine andere Skalierung, zeichnet sich das Widget dort in
der passenden Größe neu.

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

Die App aus dem Microsoft Store aktualisiert der Store. Die ZIP-Datei ersetzt du so:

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
