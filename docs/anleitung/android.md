# Android

Nach dieser Seite zeigt dein Handy oder Tablet die Widgets auf dem Startbildschirm. Du brauchst
Android 8 oder neuer und deinen [WebUntis-Zugang](zugaenge.md).

<!-- geprueft: android -->

![Das Stundenplan-Widget unter Android: die heutigen Stunden, die laufende ist hinterlegt, eine fällt aus](../assets/bilder/android-stundenplan-standard-hell.png#only-light){ width="300" }
![Das Stundenplan-Widget unter Android: die heutigen Stunden, die laufende ist hinterlegt, eine fällt aus](../assets/bilder/android-stundenplan-standard-dunkel.png#only-dark){ width="300" }

## So installierst du die App

1. Öffne auf dem Handy die
   [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases).
2. Lade die Installationsdatei (APK) herunter. Sie heißt `StundenplanWidget-….apk`.
3. Öffne die Datei. Android fragt einmal, ob der Browser oder die Dateien-App **Apps
   installieren** darf. Erlaub es.
4. Tippe auf **Installieren**.
5. Öffne die App **Stundenplan** und richte einen [Zugang](zugaenge.md) ein.

Die App gibt es nicht im Play Store, denn das Projekt ist ein kostenloses Hobbyprojekt.

## So aktualisierst du die App

1. Öffne auf dem Handy die
   [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases).
2. Lade die neue Installationsdatei (APK) herunter.
3. Öffne die Datei und tippe auf **Installieren**.

Du installierst die neue Datei über die alte. Android erkennt die App und ersetzt sie. Zugänge,
Passwörter und Widgets bleiben.

## So kommt ein Widget auf den Startbildschirm

1. Drück lange auf eine freie Stelle des Startbildschirms und tippe auf **Widgets**.
2. Such **Stundenplan**. Dort stehen Stundenplan, Hausübungen, Tests, Klassenbucheinträge,
   Abwesenheiten, Mitteilungen, Sammel (das Sammelwidget) und Übersicht.
3. Zieh ein Widget auf den Startbildschirm.
4. Wähle ein bestimmtes Kind oder **Alle (wechselbar)**; mit nur einem Kind entfällt die Auswahl.
   Beim Stundenplan kannst du **Kompakt – eine Zeile je Stunde** ankreuzen, bei den Hausübungen
   **Überfällige Hausübungen zeigen (bis 7 Tage)**. Beim Sammelwidget wählst du auch die
   **Darstellung** (Liste oder Reiter) und die **Bereiche**.

Die Größe änderst du wie bei jedem Widget: Drück lange darauf und zieh am Rahmen. Kind und
Startbereich änderst du später mit ⚙ im Widget.

!!! info "Warum wechselst du das Kind mit Pfeilen?"
    Android lässt Widgets nicht wischen, denn Wischen blättert zwischen den Startbildschirmen.
    Deshalb gibt es ◀ ▶.

## So stellst du alles ein

Öffne die App **Stundenplan**. Sie hat diese Abschnitte untereinander:

- **Zugänge:** einen Zugang hinzufügen, ändern oder entfernen
- **Kinder:** Anzeigename und Geburtstag jedes Kindes. Tipp ein Kind an, um sie zu ändern.
- **Anzeige:** wie oft die Daten laden, Kürzel statt Namen und Lehrkraft anzeigen
- **Design** und **Feste:** siehe [Design & Feste](design.md)

Mit **Jetzt aktualisieren** lädst du die Daten sofort neu. Oben rechts liegt der Knopf **Info**.

Die Einstellungen speichern sich sofort, du musst nichts bestätigen. Tipp ganz unten auf **Fertig**,
um die Seite zu schließen. Die Zurück-Taste oder -Geste von Android tut dasselbe.

## So öffnest du die Info

Tipp in der App oben rechts auf **Info**. Die Seite zeigt:

- Name und Version der App
- den Hinweis, dass das Projekt inoffiziell ist und nicht mit der Untis GmbH verbunden
- das Versprechen: keine Werbung, kein Tracking, keine Server außer WebUntis
- Links zu Website, Anleitung für Android, Quelltext und „Problem melden“ sowie **Auf meinem Gerät geprüft**: Das öffnet im Browser das Formular für die Seite [Geprüfte Geräte](geprueft.md), schon mit Plattform, Gerät, Betriebssystem und Version der Widgets ausgefüllt (nie mit Namen, Schulen oder Zugängen). GitHub sieht diese Angaben schon beim Öffnen. Ein Eintrag entsteht erst, wenn du abschickst; vorher kannst du alles ändern. [Mehr dazu](datenschutz.md#die-meldung-auf-meinem-gerat-gepruft)
- die Zeile „© 2026 tgd1975 · MIT-Lizenz“ und darunter **Lizenztext anzeigen**

Unter **Fehlerbehandlung** stehen die Versionen von App und Android. Namen, Schulen und Zugänge
stehen nicht darin. Mit **Kopieren** legst du den Text in die Zwischenablage. Füg ihn in eine
Fehlermeldung ein.

## So erstellst du eine Diagnose

Fehlt ein Eintrag oder stimmt etwas nicht? Dann hilft eine Diagnose. Sie zeigt, wie WebUntis auf
deine Zugänge antwortet. Sie entsteht nur, wenn du es auslöst.

1. Öffne die **Info** und such **Fehlerbehandlung**.
2. Tipp auf **Diagnose erstellen …**.
3. Warte kurz. Die App zeigt „Diagnose wird erstellt … (kann eine halbe Minute dauern)“.
4. Lies den Bericht durch. Tipp dann auf **Teilen** und wähl eine App, zum Beispiel deine
   Mail-App.

Es entsteht keine Datei auf dem Handy. Namen und Texte werden durch Platzhalter ersetzt, Kennungen
durch fortlaufende Nummern; Passwörter kommen nie hinein. Häng den Bericht an ein
[Issue](faq.md#etwas-fehlt-oder-stimmt-nicht).

Steht dort „Bitte zuerst einen Zugang hinzufügen.“, fehlt dir noch ein Zugang. Steht dort „Die Diagnose konnte nicht erstellt werden.“, versuch es noch einmal.

## Wenn das Widget alte Daten zeigt

Manche Handys beenden Apps im Hintergrund, um Strom zu sparen. Dann lädt das Widget nicht mehr.
Das kommt bei Xiaomi und Huawei vor, bei Samsung im Energiesparmodus.

1. Öffne in den Einstellungen des Handys die Akku-Einstellungen der App **Stundenplan**.
2. Wähle **Nicht optimieren** oder **Keine Einschränkungen**.

## Wenn etwas nicht geht

Such zuerst in den [Häufigen Fragen](faq.md). Zeigt ein Widget alte Daten, tipp auf ⟳ im Widget
oder in der App auf **Jetzt aktualisieren**. Hilft das nicht, erstell eine
[Diagnose](#so-erstellst-du-eine-diagnose).

## So entfernst du die App

1. Öffne die App und tipp auf einen Zugang. Wähl **Zugang entfernen**. Das löscht den Zugang, sein
   Passwort und seine gespeicherten Daten von diesem Gerät.
2. Drück lange auf ein Widget auf dem Startbildschirm und entfern es.
3. Deinstalliere die App wie jede andere in den Einstellungen des Handys.

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Design & Feste](design.md)
