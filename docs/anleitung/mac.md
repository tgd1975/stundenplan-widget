# Mac

Nach dieser Seite zeigen Widgets auf dem Schreibtisch deines Macs Stundenplan, Hausübungen, Tests,
Klassenbucheinträge, Abwesenheiten und Mitteilungen.

<!-- geprueft: mac -->

![Das Stundenplan-Widget auf dem Mac: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/mac-stundenplan-standard-hell.png#only-light){ width="300" }
![Das Stundenplan-Widget auf dem Mac: die heutigen Stunden, eine fällt aus, eine hat einen anderen Raum](../assets/bilder/mac-stundenplan-standard-dunkel.png#only-dark){ width="300" }

Das Widget zeigt dasselbe wie unter Android, hat aber keine Knöpfe ⟳ und ⚙. Neu laden und das Kind
festlegen kannst du mit der rechten Maustaste auf das Widget.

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

## Wenn macOS nach einem Update fragt

Dein Passwort liegt im Schlüsselbund deines Macs. Nach einem Update fragt macOS einmal je Zugang,
ob StundenplanWidget darauf zugreifen darf.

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

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Jahreszeiten & Feste](design.md)
