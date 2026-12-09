# Mac

Nach dieser Seite zeigen Widgets auf dem Schreibtisch deines Macs Stundenplan, Hausübungen, Tests,
Klassenbucheinträge, Abwesenheiten und Mitteilungen.

<!-- geprueft: mac -->

![Das Stundenplan-Widget auf dem Mac: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/mac-stundenplan-standard-hell.png#only-light){ width="300" }
![Das Stundenplan-Widget auf dem Mac: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/mac-stundenplan-standard-dunkel.png#only-dark){ width="300" }

Das Widget zeigt dasselbe wie unter Android, hat aber keine Knöpfe ⟳ und ⚙. Neu laden und das Kind
festlegen kannst du mit der rechten Maustaste auf das Widget; dort schaltest du auch **Kompakt –
eine Zeile je Stunde** (Stundenplan) und **Überfällige Hausübungen zeigen (bis 7 Tage)** ein.

Du brauchst macOS 13 (Ventura) oder neuer. Es geht mit Apple- und mit Intel-Prozessor. Die
Widgets sind kleine Fenster auf dem Schreibtisch. Dazu gibt es ein Symbol in der Menüleiste.

!!! info "Vorabversion"
    Die Mac-Fassung ist neu und bisher nur automatisch geprüft. Verhält sich bei dir etwas anders?
    Dann hilft eine [Rückmeldung](faq.md#etwas-fehlt-oder-stimmt-nicht).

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

## So aktualisierst du die App

1. Wähl im Menü des Symbols in der Menüleiste **Beenden**.
2. Lade auf der [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) das neue
   ZIP.
3. Zieh `StundenplanWidget` in den Ordner **Programme**. Ersetz die alte App.
4. Gib die App wieder frei, wie oben beschrieben.

Deine Zugänge, Passwörter und Widgets bleiben.

## So richtest du deinen Zugang ein

Beim ersten Start öffnet sich das Fenster für deinen Zugang.

1. Such deine Schule mit Name oder Ort und klick auf den Treffer.
2. Trag Benutzername und Passwort ein.
3. Klick auf **Verbindung testen**. Du siehst die gefundenen Kinder und Bereiche.
4. Klick auf **Speichern**. Auf dem Schreibtisch erscheint ein Stundenplan-Widget.

![Einstellungen auf dem Mac: Zugang mit Verbindungstest](../assets/bilder/mac-zugang-standard-hell.png#only-light){ width="480" }
![Einstellungen auf dem Mac: Zugang mit Verbindungstest](../assets/bilder/mac-zugang-standard-dunkel.png#only-dark){ width="480" }

## So verwaltest du die Widgets

Das Programm hat kein Symbol im Dock. Sein Kalender-Symbol steht oben rechts in der
**Menüleiste**.

| Wo | Menüpunkt | Wirkung |
|---|---|---|
| Symbol in der Menüleiste | **Widget hinzufügen ▸** | Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen, Sammelwidget, Übersicht |
| | **Zugänge & Einstellungen …** | Zugänge, Anzeige, Design, Geburtstage |
| | **Jetzt aktualisieren** | lädt die Daten sofort neu |
| | **Beim Anmelden starten** | startet die App bei jeder Anmeldung |
| | **Beenden** | schließt die App |
| Rechtsklick (oder ++ctrl++ + Klick) auf ein Widget | **Immer im Vordergrund** | sonst liegt das Widget hinter allen Fenstern auf dem Schreibtisch |
| | **Widget entfernen** | nimmt das Widget vom Schreibtisch |
| | **WebUntis im Browser öffnen** | öffnet die Seite deiner Schule |

Du verschiebst ein Widget, indem du es mit der Maus ziehst. Am rechten Rand ziehst du es breiter.
Es merkt sich Platz und Breite.

In der Mitteilungszentrale gibt es keine Widgets. Dafür wäre ein kostenpflichtiges Konto bei Apple
nötig.

## So stellst du alles ein

Wähl im Menü des Symbols **Zugänge & Einstellungen …**. Das Fenster hat diese Abschnitte
untereinander:

- **Zugänge** und **Kinder:** Zugänge hinzufügen, ändern und entfernen. Dazu Anzeigename und
  Geburtstag jedes Kindes.
- **Anzeige:** wie oft die Daten laden, Grunddesign, Breite neuer Widgets, Deckkraft, Kürzel,
  Lehrkraft und **Beim Anmelden starten**
- **Design** und **Feste:** siehe [Design & Feste](design.md)
- **Widgets:** Reihenfolge und Höhe jedes Widgets
- **Anordnung der Widgets:** siehe unten
- **Info** und **Fehlerbehandlung:** siehe unten

Eine Änderung gilt sofort.

## So ordnest du die Widgets an

Unter **Anordnung der Widgets** wählst du die **Anordnung** für alle Widgets:

- **Frei:** Jedes Widget steht, wo du es hinziehst.
- **Zeile:** Alle stehen nebeneinander, rechts, links oder mittig.
- **Spalte:** Alle stehen untereinander.
- **Block:** Sie stehen in einem Raster, die Zahl der Spalten wählst du.

Zwischen zwei Widgets und zum Rand des Bildschirms bleiben 24 Punkte. Passt eine Zeile, eine Spalte
oder ein Block nicht auf den Bildschirm, bricht sie um. Zeile, Spalte und Block ordnen in der
Reihenfolge der Liste unter **Widgets** an. Ändere sie mit den Pfeilen.

Ziehst du ein Widget in einer Zeile, Spalte oder einem Block mit der Maus, wechselt die Anordnung
auf **Frei**. Das Widget bleibt, wo du es loslässt. Die anderen bleiben stehen.

Unter **Widgets** wählst du auch die **Höhe** jedes Widgets: **so hoch wie der Inhalt** oder
**fest**. Eine feste Höhe liegt zwischen 120 und 1600 Punkten. Was nicht hineinpasst, wird gekürzt.
Am Ende steht dann „+ 3 weitere“.

## So öffnest du die Info

Die **Info** liegt im Einstellungsfenster, unter **Zugänge & Einstellungen …**. Blätter nach
unten. Sie zeigt:

- Name und Version der App
- den Hinweis, dass das Projekt inoffiziell ist und nicht mit der Untis GmbH verbunden
- das Versprechen: keine Werbung, kein Tracking, keine Server außer WebUntis
- Links zu Website, Anleitung für Mac, Quelltext und „Problem melden“ sowie **Auf meinem Gerät geprüft**: Das öffnet im Browser das Formular für die Seite [Geprüfte Geräte](geprueft.md), schon mit Plattform, Gerät, Betriebssystem und Version der Widgets ausgefüllt (nie mit Namen, Schulen oder Zugängen). GitHub sieht diese Angaben schon beim Öffnen. Ein Eintrag entsteht erst, wenn du abschickst; vorher kannst du alles ändern. [Mehr dazu](datenschutz.md#die-meldung-auf-meinem-gerat-gepruft)
- die Zeile „© 2026 tgd1975 · MIT-Lizenz“ und darunter **Lizenztext anzeigen**

Darunter folgt **Fehlerbehandlung**. Dort stehen die Versionen von App und macOS. Namen, Schulen
und Zugänge stehen nicht darin. Mit **Kopieren** legst du den Text in die Zwischenablage. Füg ihn
in eine Fehlermeldung ein.

## So erstellst du eine Diagnose

Fehlt ein Eintrag oder stimmt etwas nicht? Dann hilft eine Diagnose-Datei. Sie zeigt, wie WebUntis
auf deine Zugänge antwortet. Sie entsteht nur, wenn du es auslöst.

1. Such im Einstellungsfenster den Abschnitt **Fehlerbehandlung**.
2. Klick auf **Diagnose erstellen …**.
3. Wähl im Speichern-Dialog Ordner und Namen. Vorgeschlagen wird `stundenplan-diagnose.json`.
4. Warte kurz. Das Fenster zeigt „Diagnose wird erstellt … (kann eine halbe Minute dauern)“.
5. Danach steht dort „Gespeichert“ mit dem Namen der Datei.

Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern;
Passwörter kommen nie hinein. Sieh die Datei vor dem Weitergeben kurz durch. Häng sie dann an ein
[Issue](faq.md#etwas-fehlt-oder-stimmt-nicht).

Steht dort „Bitte zuerst einen Zugang hinzufügen.“, fehlt dir noch ein Zugang. Steht dort „Die Diagnose konnte nicht erstellt werden.“, versuch es noch einmal mit einem anderen Ordner.

## Wenn macOS nach einem Update fragt

Dein Passwort liegt im Schlüsselbund deines Macs. macOS erlaubt einer App den Zugriff nur, solange sie
dieselbe Signatur trägt wie beim Erlauben. Solange noch kein festes Zertifikat hinterlegt ist, wird jede
Version neu signiert, und macOS fragt nach jedem Update. Sind die Updates mit einem festen Zertifikat
signiert, fragt macOS beim ersten Update danach einmal je Zugang und bei den weiteren nicht mehr. Das ist
noch nicht auf einem echten Mac bestätigt: Fragt macOS auch später, ob StundenplanWidget auf den
Schlüsselbund zugreifen darf, ist das kein Fehler, sondern geht so:

1. Gib das Anmeldepasswort deines Macs ein.
2. Wähle **Immer erlauben**.

Wählst du **Ablehnen**, meldet sich das Widget nicht an. Mit **Jetzt aktualisieren** fragt macOS
noch einmal.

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
    - `error.log`: Fehler, ohne Namen oder Inhalte

    Die Passwörter stehen nur im Schlüsselbund, im Eintrag „StundenplanWidget (WebUntis)“.

## Wenn etwas nicht geht

Such zuerst in den [Häufigen Fragen](faq.md). Zeigt ein Widget alte Daten, wähl im Menü des Symbols
**Jetzt aktualisieren**. Hilft das nicht, erstell eine [Diagnose](#so-erstellst-du-eine-diagnose).
Fragt macOS nach dem Schlüsselbund, hilft der Abschnitt oben.

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Design & Feste](design.md)
