# Mac

Nach dieser Seite zeigen Widgets auf dem Schreibtisch deines Macs Stundenplan, die nächste Stunde, Hausübungen, Tests,
Klassenbucheinträge, Abwesenheiten und Mitteilungen. Du brauchst macOS 13 (Ventura) oder neuer und
deinen [WebUntis-Zugang](zugaenge.md). Es geht mit Apple- und mit Intel-Prozessor.

<!-- geprueft: mac -->

![Das Stundenplan-Widget auf dem Mac: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/mac-stundenplan-standard-hell.png#only-light){ width="300" }
![Das Stundenplan-Widget auf dem Mac: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/mac-stundenplan-standard-dunkel.png#only-dark){ width="300" }

!!! info "Vorabversion"
    Die Mac-Fassung ist neu und bisher nur automatisch geprüft. Verhält sich bei dir etwas anders?
    Dann hilft eine [Rückmeldung](kontakt.md#etwas-fehlt-oder-stimmt-nicht).

## So installierst du die App

1. Öffne die [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases).
2. Lade beim obersten Release `StundenplanWidget-macOS-….zip` herunter.
3. Mach einen Doppelklick auf das ZIP, falls Safari es nicht schon entpackt hat.
4. Zieh `StundenplanWidget` in den Ordner **Programme**.
5. Öffne die App und gib sie beim ersten Mal frei.

!!! warning "„StundenplanWidget wurde nicht geöffnet“"
    Die App ist nicht von Apple beglaubigt, denn das kostet Geld. macOS startet sie deshalb erst,
    wenn du sie freigibst. Das ist einmal je Version nötig.

    - **macOS 15 oder neuer:** Schließ die Meldung. Öffne **Systemeinstellungen** → **Datenschutz &
      Sicherheit**, blättere nach unten und wähle **Dennoch öffnen**.
    - **macOS 13 und 14:** Klick die App im Ordner **Programme** mit rechts an. Wähle **Öffnen** →
      **Öffnen**.

??? info "Genauer: den Download prüfen oder selbst bauen"
    Auf der Release-Seite steht in `SHA256SUMS.txt` die Prüfsumme des ZIP. Dieser Befehl im
    Terminal zeigt die Prüfsumme deiner Datei:

    ```bash
    shasum -a 256 ~/Downloads/StundenplanWidget-macOS-*.zip
    ```

    Eine selbst gebaute App musst du nicht freigeben. Lade den Quelltext herunter, installiere
    einmal die Command Line Tools und baue die App:

    ```bash
    xcode-select --install
    mac/build.sh
    ```

    Die App liegt dann in `mac/dist/`.

## So richtest du deinen Zugang ein

Beim ersten Start öffnet sich das Fenster für deinen Zugang. Das erste Stundenplan-Widget steht
dann schon auf dem Schreibtisch. Nach dem Speichern zeigt es deine Daten.

1. Such deine Schule mit Name oder Ort und klick auf den Treffer.
2. Trag Benutzername und Passwort ein.
3. Klick auf **Verbindung testen**. Du siehst die gefundenen Kinder und Bereiche.
4. Klick auf **Speichern**.

![Einstellungen auf dem Mac: Zugang mit Verbindungstest](../assets/bilder/mac-zugang-standard-hell.png#only-light){ width="480" }
![Einstellungen auf dem Mac: Zugang mit Verbindungstest](../assets/bilder/mac-zugang-standard-dunkel.png#only-dark){ width="480" }

## So verwaltest du die Widgets

Die Widgets sind kleine Fenster auf dem Schreibtisch. Das Programm hat kein Symbol im Dock. Sein
Kalender-Symbol steht oben rechts in der **Menüleiste**. Im Kopf eines Widgets stehen kein ⟳ und
kein ⚙. Alles andere steht in den Menüs.

| Wo | Menüpunkt | Wirkung |
|---|---|---|
| Symbol in der Menüleiste | **Widget hinzufügen ▸** | Stundenplan, Nächste Stunde, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen, Sammel (das Sammelwidget), Übersicht |
| | **Zugänge & Einstellungen …** | Zugänge, Widgets, Anordnung, Darstellung, Allgemein (Kinder und Geburtstage im Reiter Zugänge) |
| | **Jetzt aktualisieren** | lädt die Daten sofort neu |
| | **Beim Anmelden starten** | startet die App bei jeder Anmeldung |
| | **Beenden** | schließt die App |
| Rechtsklick (oder ++ctrl++ + Klick) auf ein Widget | **Kind ▸** | wählt das Kind. Der Punkt steht nur da, wenn es mehrere Kinder gibt |
| | **Kompakt – eine Zeile je Stunde** | Stundenplan und Sammelwidget: eine Zeile je Stunde statt zwei (beim Sammelwidget am Anfang eingeschaltet) |
| | **Überfällige Hausübungen zeigen (bis 7 Tage)** | Hausübungen und Sammelwidget: nicht erledigte, die schon vorbei sind, stehen oben in Rot |
| | **Entschuldigte ausblenden ▸** | Abwesenheiten und Sammelwidget: entschuldigte verschwinden nach 3, 7 oder 14 Tagen oder nie (am Anfang nach 7) |
| | **Gelesene ausblenden ▸** | Mitteilungen und Sammelwidget: gelesene verschwinden nach 3, 7 oder 14 Tagen oder nie (am Anfang nach 14) |
| | **Bereiche ▸** | Sammelwidget: welche Bereiche es zeigt, mindestens einer |
| | **Immer im Vordergrund** | sonst liegt das Widget hinter allen Fenstern auf dem Schreibtisch |
| | **Größer**, **Kleiner**, **100 %** | die Größe des Widgets, 70 bis 130 Prozent in Schritten von 5 |
| | **Widget entfernen** | nimmt das Widget vom Schreibtisch |
| | die Punkte des Symbols | dazu **WebUntis im Browser öffnen**. Der Punkt steht nur da, wenn der Zugang eine Adresse hat |

**Nächste Stunde** ist ein Widget wie die anderen. Was es zeigt, steht unter
[Nächste Stunde](../widgets/naechste-stunde.md). Das Kind wählst du im Rechtsklick-Menü.

Du verschiebst ein Widget, indem du es mit der Maus ziehst. Am rechten Rand ziehst du es breiter.
Es merkt sich Platz und Breite. Die **Größe** stellst du im Rechtsklick-Menü ein (**Größer**,
**Kleiner**, **100 %**) oder im Einstellungsfenster unter **Widgets**. Schrift, Zeilen, Abstände
und Breite wachsen gemeinsam, der Umbruch bleibt gleich: Ein Widget bei 80 % zeigt dieselben Zeilen
wie bei 100 %, nur kleiner.

In der Mitteilungszentrale gibt es keine Widgets. Dafür wäre ein kostenpflichtiges Konto bei Apple
nötig.

## So stellst du alles ein

Wähl im Menü des Symbols **Zugänge & Einstellungen …**. Das Fenster hat fünf Reiter:

- **Zugänge:** Zugänge hinzufügen, ändern und entfernen, dazu Anzeigename und Geburtstag jedes Kindes
- **Widgets:** Reihenfolge, **Höhe** und **Größe** jedes Widgets
- **Anordnung:** die Anordnung der Widgets und der **Bildschirm**, siehe unten
- **Darstellung:** **Hintergrund** (**Wie macOS**, **Dunkel** oder **Hell**), Deckkraft, **Design** und
  **Feste**, siehe [Design & Feste](design.md)
- **Allgemein:** wie oft die Daten laden, Breite neuer Widgets, Kürzel, Lehrkraft und **Beim
  Anmelden starten**; darunter die **Info** und die **Fehlerbehandlung**, siehe unten

Einen Zugang und ein Kind speicherst du in ihrem Fenster mit **Speichern**. Alles andere gilt
sofort. Unter den Reitern gibt es kein **Speichern** und kein **Abbrechen**.

![Einstellungen auf dem Mac, Reiter Widgets: die Liste der Widgets mit Höhe und Größe](../assets/bilder/mac-einstellung_widgets-standard-hell.png#only-light){ width="360" }
![Einstellungen auf dem Mac, Reiter Widgets: die Liste der Widgets mit Höhe und Größe](../assets/bilder/mac-einstellung_widgets-standard-dunkel.png#only-dark){ width="360" }

## So ordnest du die Widgets an

Im Reiter **Anordnung** wählst du die **Anordnung** für alle Widgets:

- **Frei:** Jedes Widget steht, wo du es hinziehst.
- **Zeile:** Alle stehen nebeneinander.
- **Spalte:** Alle stehen untereinander.
- **Block:** Sie stehen in einem Raster. Die Zahl der **Spalten** wählst du.

Bei Zeile, Spalte und Block wählst du auch die **Ausrichtung**: rechts, links oder mittig.

![Einstellungen auf dem Mac, Reiter Anordnung: Anordnung und Bildschirm](../assets/bilder/mac-einstellung_anordnung-standard-hell.png#only-light){ width="480" }
![Einstellungen auf dem Mac, Reiter Anordnung: Anordnung und Bildschirm](../assets/bilder/mac-einstellung_anordnung-standard-dunkel.png#only-dark){ width="480" }

Zwischen zwei Widgets und zum Rand des Bildschirms bleiben 24 Punkte. Passt eine Zeile, eine Spalte
oder ein Block nicht auf den Bildschirm, bricht sie um. Der Rand gilt zur Menüleiste und zum Dock. Zeile, Spalte und Block ordnen in der
Reihenfolge der Liste unter **Widgets** an. Ändere sie mit den Pfeilen.

Hast du mehr als einen Bildschirm, wählst du unter **Bildschirm**, auf welchem Zeile, Spalte und
Block anordnen. Der Hauptbildschirm (der mit der Menüleiste) gilt am Anfang. Die Liste zeigt jeden
weiteren Bildschirm mit Nummer, Auflösung und Lage, zum Beispiel „Bildschirm 2 · 2560 × 1440 · rechts
vom Hauptbildschirm“. Steckst du den gewählten Bildschirm ab, stehen die Widgets auf dem
Hauptbildschirm; steckst du ihn wieder an, gehen sie zurück. Deine Wahl bleibt dabei erhalten. Bei
**Frei** bleibt jedes Widget, wo es ist; liegt eines auf keinem Bildschirm mehr, kommt es auf den
Hauptbildschirm.

Ziehst du ein Widget in einer Zeile, Spalte oder einem Block mit der Maus, wechselt die Anordnung
auf **Frei**. Das Widget bleibt, wo du es loslässt. Die anderen bleiben stehen.

Im Reiter **Widgets** wählst du auch die **Höhe** jedes Widgets: **so hoch wie der Inhalt** oder
**fest**. Eine feste Höhe liegt zwischen 120 und 1600 Punkten. Was nicht hineinpasst, wird gekürzt.
Am Ende steht dann zum Beispiel „+ 3 weitere“.

## Wenn macOS nach einem Update fragt

Nach einem Update fragt macOS vielleicht, ob StundenplanWidget auf den Schlüsselbund zugreifen
darf. Das ist kein Fehler, denn dort liegt dein Passwort. So gehst du vor:

1. Gib das Anmeldepasswort deines Macs ein.
2. Wähle **Immer erlauben**.

Wählst du **Ablehnen**, meldet sich das Widget nicht an. Mit **Jetzt aktualisieren** fragt macOS
noch einmal.

??? info "Genauer: warum macOS fragt"
    macOS erlaubt einer App den Zugriff nur, solange sie dieselbe Signatur trägt wie beim Erlauben.
    Solange noch kein festes Zertifikat hinterlegt ist, bekommt jede Version eine neue Signatur.
    Dann fragt macOS nach jedem Update. Mit einem festen Zertifikat fragt macOS beim ersten Update
    einmal je Zugang und danach nicht mehr. Das ist noch nicht auf einem echten Mac bestätigt.

## So öffnest du die Info

Die **Info** liegt im Einstellungsfenster, unter **Zugänge & Einstellungen …**, im Reiter
**Allgemein**. Blättere nach unten. Darunter steht die **Fehlerbehandlung** mit **Diagnose erstellen …**. Alles dazu steht auf
der Seite [Info und Diagnose](diagnose.md).

## Wenn etwas nicht geht

Such zuerst in den [Häufigen Fragen](faq.md). Zeigt ein Widget alte Daten, wähl im Menü des Symbols
**Jetzt aktualisieren**. Hilft das nicht, erstell eine
[Diagnose](diagnose.md#so-erstellst-du-eine-diagnose). Fragt macOS nach dem Schlüsselbund, hilft
der [Abschnitt oben](#wenn-macos-nach-einem-update-fragt).

## So aktualisierst du die App

1. Wähl im Menü des Symbols in der Menüleiste **Beenden**.
2. Lade auf der [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) das neue
   ZIP.
3. Zieh `StundenplanWidget` in den Ordner **Programme**. Ersetz die alte App.
4. Gib die App wieder frei, wie oben beschrieben.

Deine Zugänge, Passwörter und Widgets bleiben.

## So entfernst du die App

1. Entferne in **Zugänge & Einstellungen** die Zugänge. Das löscht auch die Passwörter aus dem
   Schlüsselbund.
2. Schalte **Beim Anmelden starten** aus und wähle **Beenden**.
3. Lösch die App aus **Programme** und den Ordner
   `~/Library/Application Support/StundenplanWidget`.

??? info "Genauer: wo die Daten liegen"
    Alles liegt in `~/Library/Application Support/StundenplanWidget`. Lesen kann das nur dein
    Benutzerkonto.

    - `config.json`: Zugänge ohne Passwort, Widgets und Einstellungen
    - `state-<zugang>.json`: zuletzt geladene Daten, damit die Widgets auch ohne Internet etwas
      zeigen
    - `error.log`: das Fehlerprotokoll, siehe [Datenschutz](datenschutz.md#fehlerprotokolle)

    Die Passwörter stehen nur im Schlüsselbund, im Eintrag „StundenplanWidget (WebUntis)“.

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Design & Feste](design.md)
