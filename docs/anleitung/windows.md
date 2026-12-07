# Windows

Nach dieser Seite liegen die Widgets auf deinem Desktop. Du brauchst Windows 10 oder 11 und deinen
[WebUntis-Zugang](zugaenge.md).

<!-- geprueft: windows -->

![Windows-Widgets im Design „Jahreszeiten & Feste“: Übersicht, Sammelwidget, Hausübungen, Stundenplan](../assets/bilder/windows-widgets.png)

## So startest du das Programm

1. Öffne die [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases).
2. Lade `StundenplanWidget-Windows-….zip` herunter.
3. Entpacke die Datei in einen Ordner, in dem sie bleiben soll, etwa
   `Dokumente\StundenplanWidget`.
4. Starte `StundenplanWidget.exe`. Installieren musst du nichts.

!!! warning "Windows meldet „Unbekannter Herausgeber“"
    Windows kennt das Programm nicht, denn eine Unterschrift dafür kostet Geld. Klick auf
    **Weitere Informationen** → **Trotzdem ausführen**.

??? info "Genauer: das Programm selbst bauen"
    Wenn du das Programm selbst baust, kommt die Meldung nicht. Mach dazu im entpackten Ordner
    einen Doppelklick auf `build.cmd`. Das nötige Werkzeug ist in Windows schon enthalten.

## So richtest du deinen Zugang ein

Beim ersten Start öffnet sich das Fenster für deinen Zugang.

1. Gib bei **Schule suchen** den Namen oder den Ort ein, klick auf **Suchen** und dann auf den
   Treffer.
2. Trag Benutzername und Passwort ein.
3. Klick auf **Verbindung testen**. Du siehst die gefundenen Kinder und Bereiche.
4. Klick auf **OK** und dann auf **Speichern**. Auf dem Desktop erscheint ein Stundenplan-Widget.

## So verwaltest du die Widgets

Das Programm hat ein Symbol neben der Uhr, im **Infobereich** der Taskleiste.

| Wo | Menüpunkt | Wirkung |
|---|---|---|
| Symbol im Infobereich | **Widget hinzufügen ▸** | Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen, Sammelwidget, Übersicht |
| | **Zugänge & Einstellungen …** | Zugänge, Anzeige, Design, Geburtstage |
| | **Jetzt aktualisieren** | lädt die Daten sofort neu |
| | **Mit Windows starten** | startet das Programm bei jeder Anmeldung |
| Rechtsklick auf ein Widget | **Immer im Vordergrund** | sonst liegt das Widget hinter allen Fenstern |
| | **Widget entfernen** | nimmt das Widget vom Desktop |

![Menü eines Widgets mit „Widget hinzufügen“](../assets/bilder/windows-menu.png){ width="480" }

Du verschiebst ein Widget, indem du es mit der linken Maustaste ziehst. Am rechten Rand ziehst du
es breiter. Es merkt sich Platz und Breite.

## So entfernst du das Programm

1. Schalte im Menü **Mit Windows starten** aus und beende das Programm.
2. Lösch den Ordner mit `StundenplanWidget.exe`.
3. Lösch den Ordner `%APPDATA%\StundenplanWidget`.

??? info "Genauer: wo die Daten liegen"
    - Einstellungen: `%APPDATA%\StundenplanWidget\config.txt`. Die Passwörter darin sind
      verschlüsselt, mit dem Schutz von Windows (DPAPI). Lesen kann sie nur dein Windows-Konto.
    - Zuletzt geladene Daten: `%APPDATA%\StundenplanWidget\cache-<zugang>.json`
    - Nach einem Absturz: `%APPDATA%\StundenplanWidget\error.log`
    - Einstellungen aus Version 1 übernimmt das Programm von selbst. Die alte Datei bleibt ohne
      das Passwort als `config-v1.txt` erhalten.

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Jahreszeiten & Feste](design.md)
