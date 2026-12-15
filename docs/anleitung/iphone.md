# iPhone und iPad

Nach dieser Seite zeigen Widgets auf deinem iPhone oder iPad Stundenplan, die nächste Stunde,
Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten und Mitteilungen. Die App gibt es nicht im App Store. Du
installierst sie von einem Computer aus mit dem Programm AltStore.

<!-- geprueft: iphone -->

![Das Stundenplan-Widget auf dem iPhone: die Stunden von morgen mit Uhrzeit, Fach, Lehrkraft und Raum](../assets/bilder/iphone-stundenplan-standard-hell.png#only-light){ width="360" }
![Das Stundenplan-Widget auf dem iPhone: die Stunden von morgen mit Uhrzeit, Fach, Lehrkraft und Raum](../assets/bilder/iphone-stundenplan-standard-dunkel.png#only-dark){ width="360" }

Du brauchst:

- iOS 17 oder neuer, also ein iPhone XS, XR oder neuer
- eine Apple-ID, die kostenlose genügt
- ein Kabel und einen Windows-PC oder Mac
- deinen [WebUntis-Zugang](zugaenge.md)

!!! warning "Die App läuft immer nur 7 Tage"
    Apple lässt eine so installierte App nur 7 Tage laufen. AltStore verlängert sie von selbst,
    solange der Computer im selben WLAN läuft.

## So installierst du die App

**Am Computer:**

1. Installiere AltServer von [altstore.io](https://altstore.io). Unter Windows brauchst du dazu
   **iTunes** und **iCloud** von der Apple-Website, nicht aus dem Microsoft Store.
2. Schließ das iPhone mit dem Kabel an und vertraue dem Computer.
3. Klick auf das Symbol von AltServer, wähle **Install AltStore** und dann dein iPhone.
4. Gib deine Apple-ID ein.

**Am iPhone:**

1. Öffne **Einstellungen** → **Allgemein** → **VPN und Geräteverwaltung**.
2. Tippe auf deine Apple-ID und dann auf **Vertrauen**.
3. Öffne **Einstellungen** → **Datenschutz & Sicherheit** und schalte den **Entwicklermodus** ein.
   Das iPhone startet neu.
4. Öffne in Safari die
   [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) und lade
   `StundenplanWidget-iOS-….ipa`. Die Datei liegt danach in der App **Dateien** unter
   **Downloads**.
5. Öffne **AltStore**, tippe auf **My Apps** und dann auf **+**. Wähle die Datei.
6. Öffne die App **Stundenplan** und richte einen [Zugang](zugaenge.md) ein.
7. Schau unten unter **Info** nach. Dort steht **Datenaustausch mit Widgets: OK**.

## So kommt ein Widget auf den Home-Bildschirm

1. Drück lange auf eine freie Stelle und tippe auf **Bearbeiten** → **Widget hinzufügen**. Unter
   iOS 17 tippst du oben links auf **+**.
2. Such **Stundenplan**. Dort stehen Stundenplan, Nächste Stunde, Hausübungen, Tests,
   Klassenbucheinträge, Abwesenheiten, Mitteilungen, Sammel (das Sammelwidget) und Übersicht.
3. Wische zur Größe **mittel** oder **groß** und tippe auf **Widget hinzufügen**. Auf dem iPad
   gibt es auch **extra groß**. **Nächste Stunde** gibt es nur in **klein** und **mittel**.
4. Drück lange auf das Widget und tippe auf **Widget bearbeiten**.
5. Wähle bei **Kind** ein Kind oder **Alle**. Mit nur einem Kind gilt dieses fest.
6. Beim Stundenplan kannst du **Kompakt – eine Zeile je Stunde** einschalten. Bei den Hausübungen
   gibt es **Überfällige Hausübungen zeigen (bis 7 Tage)**. Das Sammelwidget hat beide Schalter,
   dazu die **Bereiche**. Dort ist **Kompakt** schon eingeschaltet.
7. Bei den Abwesenheiten wählst du unter **Entschuldigte ausblenden**, wann Entschuldigtes
   verschwindet. Bei den Mitteilungen heißt die Wahl **Gelesene ausblenden**. Das Sammelwidget hat
   beide.

### Nächste Stunde

Was das Widget zeigt, steht unter [Nächste Stunde](../widgets/naechste-stunde.md). Auf dem iPhone
hat es zwei Besonderheiten:

- **Klein** zeigt Jetzt (in der Pause: Pause) und Dann. Es erscheint auch in **StandBy**. **Mittel**
  zeigt alle Zeilen.
- Ein Tippen öffnet die App. Das Kind wählst du wie bei den anderen Widgets.

Du kannst mehrere Widgets aufstellen, etwa eine Übersicht und je Kind einen Stundenplan. Wie sie
aussehen, zeigt die App unter **Vorschau der Widgets**. Zwei gleiche Widgets mit derselben
Kindwahl wechseln mit ◀ ▶ gemeinsam.

## So kommt ein Widget auf den Sperrbildschirm

1. Drück lange auf den Sperrbildschirm und entsperre dabei das iPhone.
2. Tippe auf **Anpassen** und wähle den **Sperrbildschirm**.
3. Tippe auf die Fläche unter der Uhr, wenn du ein Rechteck oder einen Kreis willst. Für die
   Zeile tippst du auf die Fläche über der Uhr.
4. Such **Stundenplan** und wähle ein Widget.
5. Tippe auf das Widget, um das Kind zu wählen, und dann auf **Fertig**.

Am Sperrbildschirm stehen vier Widgets zur Wahl: **Nächste Stunde**, **Stundenplan**, **Tests** und
**Hausübungen**. Klassenbucheinträge, Abwesenheiten, Mitteilungen, Übersicht und Sammel stehen dort
nie, denn jeder sieht den Sperrbildschirm. Die Formen stehen unter
[Nächste Stunde](../widgets/naechste-stunde.md) und bei den anderen drei Widgets.

## So stellst du alles ein

Öffne die App **Stundenplan**. Sie hat diese Abschnitte untereinander:

- **Zugänge:** einen Zugang hinzufügen, ändern oder entfernen. Tipp dazu auf den Zugang.
- **Kinder:** Anzeigename und Geburtstag jedes Kindes
- **Anzeige:** **Kürzel statt Namen**, **Lehrkraft anzeigen** und **Aktualisieren**, also wie oft
  die Daten laden
- **Design** und **Feste:** siehe [Design & Feste](design.md)
- **Widgets:** die **Vorschau der Widgets** und eine Anleitung zum Hinzufügen
- **Info** und **Fehlerbehandlung:** siehe unten

Einen Zugang und ein Kind speicherst du in ihrer Ansicht mit **Speichern**. Alles andere gilt
sofort.

## Wenn die 7 Tage ablaufen

AltStore verlängert die App im Hintergrund. Dafür muss AltServer auf dem Computer laufen, im
selben WLAN wie das iPhone. Klappt das nicht, tippst du in AltStore unter **My Apps** auf
**Refresh All**.

Ist die Zeit abgelaufen, startet die App nicht mehr. Deine Daten bleiben erhalten. Nach dem
Verlängern geht alles weiter.

## Wenn die Widgets keinen Zugang finden

Steht in der App **Datenaustausch mit Widgets: nicht verfügbar**? Dann geht die App, aber die
Widgets sehen ihre Daten nicht. Installiere die App mit AltStore neu.

## Wenn du lieber Sideloadly nimmst

[Sideloadly](https://sideloadly.io) läuft unter Windows und auf dem Mac. Zieh die Datei in das
Fenster, gib deine Apple-ID ein und klick auf **Start**. Danach vertraust du am iPhone und
schaltest den Entwicklermodus ein, wie oben. Nach 7 Tagen wiederholst du das alles.

??? info "Genauer: warum es so umständlich ist"
    Der App Store und TestFlight setzen das Entwicklerprogramm von Apple voraus. Es kostet 99 € im
    Jahr, und dieses Projekt ist ein kostenloses Hobbyprojekt.

    App und Widgets teilen sich eine gemeinsame Ablage, Apple nennt sie App Group. AltStore
    übernimmt sie beim Unterschreiben der App. Manche anderen Werkzeuge tun das nicht.

    Die 7 Tage sind eine Regel von Apple für kostenlose Apple-IDs. Mit einer neuen Version von iOS
    kann sich das ändern.

## So öffnest du die Info

Die **Info** steht in der App ganz unten, unter den Einstellungen. Darunter folgt die
**Fehlerbehandlung** mit **Diagnose erstellen …**. Alles dazu steht auf der Seite
[Info und Diagnose](diagnose.md).

## Wenn etwas nicht geht

Such zuerst in den [Häufigen Fragen](faq.md). Zeigt ein Widget alte Daten, tipp im Widget auf ⟳
oder auf Titel oder Datum. Das Widget lädt dann neu, ohne dass sich die App öffnet. Neu laden geht
auch [in der App](#so-ladst-du-in-der-app-neu). Hilft das nicht, erstell eine
[Diagnose](diagnose.md#so-erstellst-du-eine-diagnose).

## So lädst du in der App neu

Öffne die App und zieh die Anzeige nach unten. Die App öffnet sich auch, wenn du im Widget neben
die Einträge tippst. Du kannst auch bei den Zugängen auf **Jetzt
aktualisieren** tippen. Beim Öffnen lädt die App auch von selbst, wenn die Daten alt sind.

## So aktualisierst du die App

1. Öffne in Safari die [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) und
   lade die neue Datei `StundenplanWidget-iOS-….ipa`.
2. Öffne **AltStore**, tippe auf **My Apps** und dann auf **+**. Wähle die Datei.
3. Öffne die App und schau unten unter **Info** nach. Dort muss **Datenaustausch mit Widgets: OK**
   stehen.

Die neue Version ersetzt die alte. Das Verlängern nach 7 Tagen ist etwas anderes: Es steht
[weiter oben](#wenn-die-7-tage-ablaufen).

## So entfernst du die App

1. Öffne die App, tipp auf einen Zugang und wähl **Zugang entfernen**. Das löscht den Zugang und
   seine gespeicherten Daten von diesem iPhone.
2. Drück lange auf die App und wähl **App entfernen**. Die Widgets verschwinden damit auch.
3. Öffne **AltStore**. Dort verlängert nichts mehr die App.

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Design & Feste](design.md)
