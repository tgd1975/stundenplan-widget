# Windows

![Windows-Widgets im Design „Jahreszeiten & Feste“: Übersicht, Sammelwidget, Hausübungen, Stundenplan](../assets/bilder/windows-widgets.png)

## Installation

1. Auf der [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases/latest)
   `StundenplanWidget-Windows-….zip` herunterladen und entpacken, z. B. nach
   `Dokumente\StundenplanWidget`.
2. `StundenplanWidget.exe` starten.

!!! note "Windows SmartScreen"
    Die Datei ist nicht kostenpflichtig signiert. Windows meldet daher eventuell
    „Unbekannter Herausgeber“. Über **Weitere Informationen → Trotzdem ausführen** startest du sie.
    Wer das vermeiden will, kompiliert selbst: `build.cmd` im entpackten Ordner doppelklicken –
    das nutzt den in Windows eingebauten C#-Compiler, es muss nichts installiert werden.

## Erster Start

Beim ersten Start öffnet sich **Zugänge & Einstellungen**:

1. **Zugang hinzufügen** → Schule suchen (Name oder Ort) und Treffer anklicken.
2. Benutzername und Passwort eintragen → **Verbindung testen**. Angezeigt wird, welche Kinder
   gefunden wurden und welche Bereiche (Stundenplan, Hausübungen, …) verfügbar sind.
3. **Speichern**. Auf dem Desktop erscheint ein Stundenplan-Widget.

## Widgets verwalten

Das Programm hat ein Symbol im **Infobereich** der Taskleiste (neben der Uhr).

| Wo | Menüpunkt | Wirkung |
|---|---|---|
| Symbol im Infobereich | **Widget hinzufügen ▸** | Stundenplan, Hausübungen, Tests, Klassenbuch, Sammel, Übersicht |
| | **Zugänge & Einstellungen …** | Zugänge, Anzeige, Design, Geburtstage |
| | **Jetzt aktualisieren** | Daten sofort neu laden |
| | **Mit Windows starten** | Autostart ein/aus |
| Rechtsklick auf ein Widget | **Kind ▸** | „Alle (wechseln)“ oder ein bestimmtes Kind |
| | **Bereich ▸** (Sammelwidget) | Startbereich |
| | **Immer im Vordergrund** | sonst liegt das Widget hinter allen Fenstern auf dem Desktop |
| | **Widget entfernen** | |

![Menü eines Widgets mit „Widget hinzufügen“](../assets/bilder/windows-menu.png){ width="480" }

- **Verschieben:** mit gedrückter linker Maustaste ziehen. **Breite ändern:** am rechten Rand
  ziehen. Position und Breite werden pro Widget gespeichert.
- **Kind wechseln** (bei „Alle“): auf ◀ ▶ oder den Namen im Kopf klicken oder das Mausrad über
  dem Kopf drehen.
- **Sammelwidget:** auf die Reiter Stundenplan · HÜ · Tests · Klassenbuch klicken.
- **Doppelklick:** öffnet WebUntis im Browser.

## Wo liegen die Daten?

- Einstellungen: `%APPDATA%\StundenplanWidget\config.txt` – Passwörter mit Windows-DPAPI
  verschlüsselt (nur mit deinem Windows-Konto lesbar). Eine Einstellungsdatei der Version 1 wird
  automatisch übernommen; das Original bleibt ohne das Passwort als `config-v1.txt` erhalten.
- Zwischenspeicher pro Zugang: `%APPDATA%\StundenplanWidget\cache-<zugang>.json`
- Bei Abstürzen: `%APPDATA%\StundenplanWidget\error.log`

## Deinstallieren

Autostart im Menü ausschalten, Programm beenden, Ordner mit der EXE und
`%APPDATA%\StundenplanWidget` löschen.
