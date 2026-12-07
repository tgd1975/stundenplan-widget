# Mac

![Mac-Widgets: Übersicht, Sammelwidget, Hausübungen, Stundenplan](../assets/bilder/mac-widgets.png#only-light)
![Mac-Widgets: Übersicht, Sammelwidget, Hausübungen, Stundenplan](../assets/bilder/mac-widgets-dunkel.png#only-dark)

Für macOS 13 (Ventura) oder neuer, auf Macs mit Apple- und mit Intel-Prozessor. Die Widgets sind
eigene kleine Fenster auf dem Schreibtisch; dazu gibt es ein Symbol in der Menüleiste.

!!! info "Vorabversion"
    Die Mac-Fassung ist neu und wird bisher nur automatisch geprüft. Wenn sich bei dir etwas
    anders verhält als hier beschrieben, hilft eine [Rückmeldung](faq.md#etwas-fehlt-oder-stimmt-nicht).

## Installation

1. Auf der [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases/latest)
   `StundenplanWidget-macOS-….zip` herunterladen. Safari entpackt es gleich; sonst doppelklicken.
2. `StundenplanWidget` in den Ordner **Programme** ziehen.
3. Die App öffnen und beim ersten Mal freigeben (siehe unten).

!!! note "„StundenplanWidget wurde nicht geöffnet“"
    Die App ist nicht kostenpflichtig bei Apple beglaubigt. macOS lässt sie deshalb erst nach
    deiner Freigabe starten – das ist einmal pro Version nötig:

    - **macOS 15 oder neuer:** die Meldung schließen, dann **Systemeinstellungen → Datenschutz &
      Sicherheit** öffnen, nach unten blättern und bei StundenplanWidget **Dennoch öffnen** wählen.
    - **macOS 13 und 14:** im Ordner Programme mit der rechten Maustaste (oder `ctrl` + Klick) auf
      die App → **Öffnen** → **Öffnen**.

    Prüfen, ob der Download unverändert ist: Die Prüfsumme des ZIP steht in `SHA256SUMS.txt` auf
    der Release-Seite. Im Terminal: `shasum -a 256 ~/Downloads/StundenplanWidget-macOS-*.zip`

### Selbst bauen

Eine selbst gebaute App meldet nichts. Dazu den Quelltext herunterladen, einmal die Command Line
Tools installieren und bauen:

```bash
xcode-select --install
mac/build.sh
```

Die App liegt dann in `mac/dist/`.

## Erster Start

Beim ersten Start öffnet sich **Zugänge & Einstellungen**:

1. Schule suchen (Name oder Ort) und Treffer anklicken.
2. Benutzername und Passwort eintragen → **Verbindung testen**. Angezeigt wird, welche Kinder
   gefunden wurden und welche Bereiche (Stundenplan, Hausübungen, …) verfügbar sind.
3. **Speichern**. Auf dem Schreibtisch erscheint ein Stundenplan-Widget.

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
| Rechtsklick (oder `ctrl` + Klick) auf ein Widget | **Kind ▸** | „Alle (wechseln)“ oder ein bestimmtes Kind |
| | **Bereich ▸** (Sammelwidget) | Startbereich |
| | **Immer im Vordergrund** | sonst liegt das Widget hinter allen Fenstern auf dem Schreibtisch |
| | **Widget entfernen** | |
| | **WebUntis im Browser öffnen** | |

- **Verschieben:** mit gedrückter Maustaste ziehen. **Breite ändern:** am rechten Rand ziehen.
  Position und Breite werden pro Widget gespeichert.
- **Kind wechseln** (bei „Alle“): auf ◀ ▶ oder den Namen im Kopf klicken oder über dem Kopf
  scrollen.
- **Sammelwidget:** auf die Reiter Stundenplan · HÜ · Tests · Klassenbuch klicken.
- **Doppelklick:** öffnet WebUntis im Browser.

Widgets in der Mitteilungszentrale gibt es nicht – dafür bräuchte es ein kostenpflichtiges
Apple-Entwicklerkonto.

## Schlüsselbund nach einem Update

Dein Passwort liegt im Schlüsselbund deines Macs. Nach einem Update fragt macOS einmal je Zugang,
ob StundenplanWidget darauf zugreifen darf: Anmeldepasswort des Macs eingeben und **Immer
erlauben** wählen. Wählst du **Ablehnen**, wird nicht angemeldet; **Jetzt aktualisieren** fragt
erneut.

## Wo liegen die Daten?

Alles liegt in `~/Library/Application Support/StundenplanWidget`, nur für dein Benutzerkonto
lesbar:

- `config.json` – Zugänge (ohne Passwort), Widgets, Einstellungen
- `state-<zugang>.json` – Zwischenspeicher, damit die Widgets auch offline etwas zeigen
- `error.log` – bei Fehlern, ohne Namen oder Inhalte

Die Passwörter stehen nur im Schlüsselbund (Eintrag „StundenplanWidget (WebUntis)“).

## Deinstallieren

1. In **Zugänge & Einstellungen** die Zugänge entfernen – das löscht auch die Passwörter aus dem
   Schlüsselbund.
2. **Beim Anmelden starten** ausschalten und die App **beenden**.
3. Die App aus **Programme** und den Ordner `~/Library/Application Support/StundenplanWidget`
   löschen.
