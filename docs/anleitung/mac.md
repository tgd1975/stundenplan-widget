# Mac

Nach dieser Seite zeigen Widgets auf dem Schreibtisch deines Macs Stundenplan, Hausübungen, Tests
und Klassenbuch.

![Mac-Widgets: Übersicht, Sammelwidget, Hausübungen, Stundenplan](../assets/bilder/mac-widgets.png#only-light)
![Mac-Widgets: Übersicht, Sammelwidget, Hausübungen, Stundenplan](../assets/bilder/mac-widgets-dunkel.png#only-dark)

Du brauchst macOS 13 (Ventura) oder neuer. Es geht mit Apple- und mit Intel-Prozessor. Die
Widgets sind kleine Fenster auf dem Schreibtisch. Dazu gibt es ein Symbol in der Menüleiste.

!!! info "Vorabversion"
    Die Mac-Fassung ist neu und bisher nur automatisch geprüft. Verhält sich bei dir etwas anders?
    Dann hilft eine [Rückmeldung](faq.md#etwas-fehlt-oder-stimmt-nicht).

## Installation

1. Die [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) öffnen. Beim
   obersten Release `StundenplanWidget-macOS-….zip` herunterladen.
2. Das ZIP doppelklicken, falls Safari es nicht schon entpackt hat.
3. `StundenplanWidget` in den Ordner **Programme** ziehen.
4. Die App öffnen und beim ersten Mal freigeben (siehe unten).

!!! note "„StundenplanWidget wurde nicht geöffnet“"
    Die App ist nicht bei Apple beglaubigt, denn das kostet Geld. macOS startet sie deshalb erst
    nach deiner Freigabe. Das ist einmal je Version nötig.

    - **macOS 15 oder neuer:** Die Meldung schließen. Dann **Systemeinstellungen** →
      **Datenschutz & Sicherheit** öffnen, nach unten blättern und **Dennoch öffnen** wählen.
    - **macOS 13 und 14:** Im Ordner **Programme** die App mit rechts anklicken (oder ++ctrl++ +
      Klick). Dann **Öffnen** → **Öffnen**.

### Download prüfen

Die Prüfsumme des ZIP steht in `SHA256SUMS.txt` auf der Release-Seite. Dieser Befehl im Terminal
zeigt die Prüfsumme deiner Datei:

```bash
shasum -a 256 ~/Downloads/StundenplanWidget-macOS-*.zip
```

### Selbst bauen

Eine selbst gebaute App musst du nicht freigeben. Lade den Quelltext herunter. Installiere einmal
die Command Line Tools und baue die App:

```bash
xcode-select --install
mac/build.sh
```

Die App liegt dann in `mac/dist/`.

## Erster Start

Beim ersten Start öffnet sich **Zugänge & Einstellungen**:

1. Die Schule suchen (Name oder Ort) und den Treffer anklicken.
2. Benutzername und Passwort eintragen.
3. **Verbindung testen** anklicken. Du siehst die gefundenen Kinder und Bereiche.
4. **Speichern** anklicken. Auf dem Schreibtisch erscheint ein Stundenplan-Widget.

![Einstellungen auf dem Mac: Zugang mit Verbindungstest](../assets/bilder/mac-zugang.png#only-light){ width="480" }
![Einstellungen auf dem Mac: Zugang mit Verbindungstest](../assets/bilder/mac-zugang-dunkel.png#only-dark){ width="480" }

## Widgets verwalten

Das Programm hat kein Symbol im Dock, sondern eines (Kalender) in der **Menüleiste** oben rechts.

| Wo | Menüpunkt | Wirkung |
|---|---|---|
| Symbol in der Menüleiste | **Widget hinzufügen ▸** | Stundenplan, Hausübungen, Tests, Klassenbuch, Sammel, Übersicht |
| | **Zugänge & Einstellungen …** | Zugänge, Anzeige, Design, Geburtstage |
| | **Jetzt aktualisieren** | Daten sofort neu laden |
| | **Beim Anmelden starten** | Autostart ein/aus |
| | **Beenden** | |
| Rechtsklick (oder ++ctrl++ + Klick) auf ein Widget | **Kind ▸** | „Alle (wechseln)“ oder ein bestimmtes Kind |
| | **Bereich ▸** (Sammelwidget) | Startbereich |
| | **Immer im Vordergrund** | sonst liegt das Widget hinter allen Fenstern auf dem Schreibtisch |
| | **Widget entfernen** | |
| | **WebUntis im Browser öffnen** | |

- **Verschieben:** mit gedrückter Maustaste ziehen.
- **Breite ändern:** am rechten Rand ziehen. Jedes Widget merkt sich Platz und Breite.
- **Kind wechseln** (bei „Alle“): auf ◀ ▶ oder den Namen im Kopf klicken oder über dem Kopf
  scrollen.
- **Sammelwidget:** auf die Reiter Stundenplan · HÜ · Tests · Klassenbuch klicken.
- **Doppelklick:** öffnet WebUntis im Browser.

Widgets in der Mitteilungszentrale gibt es nicht – dafür bräuchte es ein kostenpflichtiges
Apple-Entwicklerkonto.

## Schlüsselbund nach einem Update

Dein Passwort liegt im Schlüsselbund deines Macs. Nach einem Update fragt macOS einmal je Zugang,
ob StundenplanWidget darauf zugreifen darf.

1. Das Anmeldepasswort deines Macs eingeben.
2. **Immer erlauben** wählen.

Wählst du **Ablehnen**, meldet sich das Widget nicht an. **Jetzt aktualisieren** fragt erneut.

## Wo liegen die Daten?

Alles liegt in `~/Library/Application Support/StundenplanWidget`, nur für dein Benutzerkonto
lesbar:

- `config.json` – Zugänge (ohne Passwort), Widgets, Einstellungen
- `state-<zugang>.json` – Zwischenspeicher, damit die Widgets auch offline etwas zeigen
- `error.log` – bei Fehlern, ohne Namen oder Inhalte

Die Passwörter stehen nur im Schlüsselbund (Eintrag „StundenplanWidget (WebUntis)“).

## Deinstallieren

1. In **Zugänge & Einstellungen** die Zugänge entfernen. Das löscht auch die Passwörter aus dem
   Schlüsselbund.
2. **Beim Anmelden starten** ausschalten und die App **beenden**.
3. Die App aus **Programme** und den Ordner `~/Library/Application Support/StundenplanWidget`
   löschen.
