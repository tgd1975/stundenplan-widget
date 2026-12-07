# iPhone und iPad

Nach dieser Seite zeigen Widgets auf deinem iPhone oder iPad Stundenplan, Hausübungen, Tests,
Klassenbucheinträge, Abwesenheiten und Mitteilungen. Die App gibt es nicht im App Store. Du installierst sie von einem Computer aus mit
dem Programm AltStore.

<!-- geprueft: iphone -->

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
2. Such **Stundenplan**. Dort stehen Stundenplan, Hausübungen, Tests, Klassenbucheinträge,
   Abwesenheiten, Mitteilungen, Sammel (das Sammelwidget) und Übersicht.
3. Wische zur Größe **mittel** oder **groß** und tippe auf **Widget hinzufügen**. Auf dem iPad
   gibt es auch **extra groß**.
4. Drück lange auf das Widget und tippe auf **Widget bearbeiten**.
5. Wähle bei **Kind** ein Kind oder **Alle**. Beim Sammelwidget wählst du auch den
   **Startreiter**.

Du kannst mehrere Widgets aufstellen, etwa eine Übersicht und je Kind einen Stundenplan. Wie sie
aussehen, zeigt die App unter **Vorschau der Widgets**. Zwei gleiche Widgets mit derselben
Kindwahl wechseln mit ◀ ▶ gemeinsam.

## Wenn die 7 Tage ablaufen

AltStore verlängert die App im Hintergrund. Dafür muss AltServer auf dem Computer laufen, im
selben WLAN wie das iPhone. Klappt das nicht, tippst du in AltStore unter **My Apps** auf
**Refresh All**.

Ist die Zeit abgelaufen, startet die App nicht mehr. Deine Daten bleiben erhalten. Nach dem
Verlängern geht alles weiter.

## Wenn die Widgets keinen Zugang finden

Steht in der App **Datenaustausch mit Widgets: nicht verfügbar**? Dann geht die App, aber die
Widgets sehen ihre Daten nicht. Installiere die App mit AltStore neu.

## So lädst du in der App neu

Tippe im Widget neben die Einträge oder auf die Fehlerzeile. Dann öffnet sich die App. Zieh dort
die Anzeige nach unten. Beim Öffnen lädt die App auch von selbst, wenn die Daten alt sind.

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

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Jahreszeiten & Feste](design.md)
