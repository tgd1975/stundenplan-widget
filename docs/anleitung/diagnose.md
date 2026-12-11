# Info und Diagnose

Nach dieser Seite findest du die **Info** deiner App und kannst eine Diagnose für eine Fehlermeldung
erstellen. Du brauchst dafür die App oder das Programm auf deinem Gerät. Für die Diagnose brauchst
du auch einen eingerichteten [Zugang](zugaenge.md).

## So öffnest du die Info

| Gerät | Klickweg |
|---|---|
| Windows | Klick im Menü des Symbols im Infobereich auf **Info**. Im Einstellungsfenster geht es mit dem Knopf **Info**. |
| Android | Tipp in der App oben rechts auf **Info**. |
| iPhone | Blättere in der App ganz nach unten. Dort steht der Abschnitt **Info**. |
| Mac | Wähl im Menü des Symbols **Zugänge & Einstellungen …** und blättere nach unten. Dort steht der Abschnitt **Info**. |
| Linux | Öffne im Einstellungsfenster oben rechts das Menü ☰ und wähle **Info zu Stundenplan-Widget**. |

## Was die Info zeigt

- Name und Version
- den Hinweis, dass das Projekt inoffiziell ist und nicht mit der Untis GmbH verbunden
- das Versprechen: keine Werbung, kein Tracking, keine Server außer WebUntis
- Links zu Website, Anleitung für dein Gerät, Quelltext und „Problem melden“
- den Link **Auf meinem Gerät geprüft**, siehe unten
- die Zeile „© 2026 tgd1975 · MIT-Lizenz“ und darunter **Lizenztext anzeigen**
- am iPhone dazu **Datenaustausch mit Widgets**, siehe [iPhone](iphone.md#wenn-die-widgets-keinen-zugang-finden)
- darunter **Fehlerbehandlung**

## Fehlerbehandlung und Kopieren

Unter **Fehlerbehandlung** stehen nur Versionen. Namen, Schulen und Zugänge stehen nicht darin. Mit
**Kopieren** legst du den Text in die Zwischenablage. Füg ihn in eine Fehlermeldung ein.

| Gerät | Das steht darin |
|---|---|
| Windows | Versionen von Programm, Windows und .NET Framework |
| Android | Versionen von App und Android |
| iPhone | Versionen von App und iOS |
| Mac | Versionen von App und macOS |
| Linux | Versionen von Widgets, Python, GTK, libadwaita und Conky, die Sitzung und ob `secret-tool` da ist |

## Auf meinem Gerät geprüft

Der Link **Auf meinem Gerät geprüft** öffnet im Browser ein Formular für die Seite
[Geprüfte Geräte](geprueft.md). Plattform, Gerät, Betriebssystem und Version stehen schon darin.
Ein Eintrag entsteht erst, wenn du das Formular abschickst. Was GitHub dabei sieht, steht unter
[Datenschutz](datenschutz.md#die-meldung-auf-meinem-gerat-gepruft).

## So erstellst du eine Diagnose

Fehlt ein Eintrag oder stimmt etwas nicht? Dann hilft eine Diagnose. Sie zeigt, wie WebUntis auf
deine Zugänge antwortet. Sie entsteht nur, wenn du es auslöst.

1. Öffne die **Info** und such **Fehlerbehandlung**.
2. Klick oder tipp auf **Diagnose erstellen …**.
3. Warte kurz. Das Fenster zeigt „Diagnose wird erstellt … (kann eine halbe Minute dauern)“.
4. Speichere oder teile das Ergebnis. Wie, hängt vom Gerät ab.

| Gerät | Ablauf und Ergebnis |
|---|---|
| Windows | Ein Dialog fragt nach Ordner und Namen. Vorgeschlagen wird `stundenplan-diagnose.json` im Ordner Dokumente. Danach steht im Fenster „Gespeichert“ mit dem Namen der Datei. |
| Mac | Ein Dialog fragt nach Ordner und Namen. Vorgeschlagen wird `stundenplan-diagnose.json`. Danach steht im Fenster „Gespeichert“ mit dem Namen der Datei. |
| Linux | Ein Dialog fragt nach Ordner und Namen. Vorgeschlagen wird `stundenplan-diagnose.json`. Das Fenster bleibt bedienbar. Im Terminal geht es mit `python3 ~/.local/share/stundenplan-widget/stundenplan.py diagnose`. Die Datei landet dann in deinem Home-Ordner. Mit `--out DATEI` wählst du einen anderen Ort. |
| Android | Es entsteht keine Datei. Die App zeigt den Bericht. Lies ihn durch, tipp auf **Teilen** und wähl eine App, zum Beispiel deine Mail-App. |
| iPhone | Es öffnet sich **Teilen**. Wähl dort, wohin die Datei `stundenplan-diagnose.json` soll, zum Beispiel Mail oder **In Dateien sichern**. |

Sieh die Diagnose vor dem Weitergeben kurz durch. Häng sie dann an ein
[Issue](kontakt.md#etwas-fehlt-oder-stimmt-nicht).

## Was in der Diagnose steht

Die Datei zeigt, wie die Antworten von WebUntis aufgebaut sind. Du siehst, welche Felder es gibt,
welche Statuswerte und welche Datumsangaben. Ersetzt ist, was dich erkennbar macht. Das sind Namen,
Texte, Kennungen, Geburtsdaten und Angaben aus deinem Zugang. Stehen bleiben Datums- und
Uhrzeitangaben und die Länge von Texten. Dazu gehören die Tage von Tests und Abwesenheiten,
Schuljahr, Ferien und Unterrichtszeiten.

- **Namen und Texte** stehen nicht darin. Du siehst nur einen Platzhalter mit der Länge des Textes.
- **Kennungen** sind durch Nummern 1, 2, 3 ersetzt, zum Beispiel die von Schülern oder Klassen.
  Dieselbe Kennung hat überall dieselbe Nummer. So lassen sich Verknüpfungen nachvollziehen.
- **Geburtsdaten** sind ersetzt.
- **Die WebUntis-Version** deiner Schule (zum Beispiel `2027.5.4`) steht je Zugang darin. Es sind nur Ziffern
  und Punkte, nie Text vom Server.
- **Fehlermeldungen** sind kurze, feste Sätze. Darin stehen keine Adresse deines Servers und keine
  Schul- oder Benutzernamen. Höchstens ein Fehlercode des Servers steht dabei.
- **Passwort und Sitzungsschlüssel** kommen nie hinein.

Ohne deinen Auftrag schreiben die Widgets keine Diagnose. Weitergegeben wird sie nur, wenn du sie
selbst teilst.

## Wenn die Diagnose nicht klappt

- **„Bitte zuerst einen Zugang hinzufügen.“** Dir fehlt noch ein Zugang. Richte zuerst einen
  [Zugang](zugaenge.md) ein.
- **„Die Diagnose konnte nicht erstellt werden.“** Versuch es noch einmal. Am Computer wählst du
  dabei einen anderen Ordner.
