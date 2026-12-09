# iPhone und iPad

Nach dieser Seite zeigen Widgets auf deinem iPhone oder iPad Stundenplan, Hausübungen, Tests,
Klassenbucheinträge, Abwesenheiten und Mitteilungen. Die App gibt es nicht im App Store. Du installierst sie von einem Computer aus mit
dem Programm AltStore.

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

## So aktualisierst du die App

1. Öffne in Safari die [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) und
   lade die neue Datei `StundenplanWidget-iOS-….ipa`.
2. Öffne **AltStore**, tippe auf **My Apps** und dann auf **+**. Wähle die Datei.
3. Öffne die App und schau unten unter **Info** nach. Dort muss **Datenaustausch mit Widgets: OK**
   stehen.

Die neue Version ersetzt die alte. Das Verlängern nach 7 Tagen ist etwas anderes: Es steht
[weiter unten](#wenn-die-7-tage-ablaufen).

## So stellst du alles ein

Öffne die App **Stundenplan**. Sie hat diese Abschnitte untereinander:

- **Zugänge:** einen Zugang hinzufügen, ändern oder entfernen. Tipp dazu auf den Zugang.
- **Kinder:** Anzeigename und Geburtstag jedes Kindes
- **Anzeige:** Kurze Fachnamen, Lehrkraft anzeigen und wie oft die Daten laden
- **Design** und **Feste:** siehe [Design & Feste](design.md)
- **Widgets:** die **Vorschau der Widgets** und eine Anleitung zum Hinzufügen
- **Info** und **Fehlerbehandlung:** siehe unten

Eine Änderung gilt sofort.

## So kommt ein Widget auf den Home-Bildschirm

1. Drück lange auf eine freie Stelle und tippe auf **Bearbeiten** → **Widget hinzufügen**. Unter
   iOS 17 tippst du oben links auf **+**.
2. Such **Stundenplan**. Dort stehen Stundenplan, Hausübungen, Tests, Klassenbucheinträge,
   Abwesenheiten, Mitteilungen, Sammel (das Sammelwidget) und Übersicht.
3. Wische zur Größe **mittel** oder **groß** und tippe auf **Widget hinzufügen**. Auf dem iPad
   gibt es auch **extra groß**.
4. Drück lange auf das Widget und tippe auf **Widget bearbeiten**.
5. Wähle bei **Kind** ein Kind oder **Alle**; mit nur einem Kind gilt dieses fest. Beim Stundenplan
   kannst du **Kompakt – eine Zeile je Stunde** einschalten, bei den Hausübungen **Überfällige
   Hausübungen zeigen (bis 7 Tage)**. Beide Schalter stehen bei jedem Widget zur Wahl,
   wirken aber nur beim Stundenplan, bei den Hausübungen und im Sammelwidget.
   Beim Sammelwidget wählst du auch die **Darstellung** (Liste oder Reiter) und die **Bereiche**.

Du kannst mehrere Widgets aufstellen, etwa eine Übersicht und je Kind einen Stundenplan. Wie sie
aussehen, zeigt die App unter **Vorschau der Widgets**. Zwei gleiche Widgets mit derselben
Kindwahl wechseln mit ◀ ▶ gemeinsam.

## So öffnest du die Info

Die **Info** steht in der App ganz unten, unter den Einstellungen. Sie zeigt:

- Name und Version der App
- den Hinweis, dass das Projekt inoffiziell ist und nicht mit der Untis GmbH verbunden
- das Versprechen: keine Werbung, kein Tracking, keine Server außer WebUntis
- Links zu Website, Anleitung für iPhone, Quelltext und „Problem melden“ sowie **Auf meinem Gerät geprüft**: Das öffnet im Browser das Formular für die Seite [Geprüfte Geräte](geprueft.md), schon mit Plattform, Gerät, Betriebssystem und Version der Widgets ausgefüllt (nie mit Namen, Schulen oder Zugängen). GitHub sieht diese Angaben schon beim Öffnen. Ein Eintrag entsteht erst, wenn du abschickst; vorher kannst du alles ändern. [Mehr dazu](datenschutz.md#die-meldung-auf-meinem-gerat-gepruft)
- die Zeile „© 2026 tgd1975 · MIT-Lizenz“ und darunter **Lizenztext anzeigen**
- **Datenaustausch mit Widgets**, wie oben beschrieben

Darunter folgt **Fehlerbehandlung**. Dort stehen die Versionen von App und iOS. Namen, Schulen und
Zugänge stehen nicht darin. Mit **Kopieren** legst du den Text in die Zwischenablage. Füg ihn in
eine Fehlermeldung ein.

## So erstellst du eine Diagnose

Fehlt ein Eintrag oder stimmt etwas nicht? Dann hilft eine Diagnose-Datei. Sie zeigt, wie WebUntis
auf deine Zugänge antwortet. Sie entsteht nur, wenn du es auslöst.

1. Such in der App unten den Abschnitt **Fehlerbehandlung**.
2. Tipp auf **Diagnose erstellen …**.
3. Warte kurz. Die App zeigt „Diagnose wird erstellt … (kann eine halbe Minute dauern)“.
4. Es öffnet sich **Teilen**. Wähl dort, wohin die Datei `stundenplan-diagnose.json` soll, zum
   Beispiel Mail oder **In Dateien sichern**.

Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern;
Passwörter kommen nie hinein. Sieh die Datei vor dem Weitergeben kurz durch. Häng sie dann an ein
[Issue](faq.md#etwas-fehlt-oder-stimmt-nicht).

Steht dort „Bitte zuerst einen Zugang hinzufügen.“, fehlt dir noch ein Zugang. Steht dort „Die Diagnose konnte nicht erstellt werden.“, versuch es noch einmal.

## Wenn die 7 Tage ablaufen

AltStore verlängert die App im Hintergrund. Dafür muss AltServer auf dem Computer laufen, im
selben WLAN wie das iPhone. Klappt das nicht, tippst du in AltStore unter **My Apps** auf
**Refresh All**.

Ist die Zeit abgelaufen, startet die App nicht mehr. Deine Daten bleiben erhalten. Nach dem
Verlängern geht alles weiter.

## Wenn die Widgets keinen Zugang finden

Steht in der App **Datenaustausch mit Widgets: nicht verfügbar**? Dann geht die App, aber die
Widgets sehen ihre Daten nicht. Installiere die App mit AltStore neu.

## Wenn etwas nicht geht

Such zuerst in den [Häufigen Fragen](faq.md). Zeigt ein Widget alte Daten,
[lade neu](#so-ladst-du-in-der-app-neu). Hilft das nicht, erstell eine
[Diagnose](#so-erstellst-du-eine-diagnose).

## So lädst du in der App neu

Tippe im Widget neben die Einträge oder auf die Fehlerzeile. Dann öffnet sich die App. Zieh dort
die Anzeige nach unten. Beim Öffnen lädt die App auch von selbst, wenn die Daten alt sind.

## So entfernst du die App

1. Öffne die App, tipp auf einen Zugang und wähl **Zugang entfernen**. Das löscht den Zugang und
   seine gespeicherten Daten von diesem iPhone.
2. Drück lange auf die App und wähl **App entfernen**. Die Widgets verschwinden damit auch.
3. Öffne **AltStore**. Dort verlängert nichts mehr die App.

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
- [Design & Feste](design.md)
