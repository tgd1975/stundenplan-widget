# stundenplan-widget

Widgets für Windows, Android und Linux mit Daten aus WebUntis: Stundenplan (heute, nach der
letzten Stunde der nächste Schultag), Hausübungen, Tests, Klassenbuch, ein Sammelwidget und eine
Übersicht mit dem Wichtigsten. Für Schüler- und Eltern-Konten, auch mit mehreren Kindern.

> Stand: Linux (Conky) unterstützt alle Widgets. Windows und Android zeigen bisher nur den
> Stundenplan; die übrigen Widgets folgen. Regeln und Schnittstellen: [docs/DESIGN.md](docs/DESIGN.md).

> Inoffizielles Projekt, nicht mit der Untis GmbH verbunden oder von ihr unterstützt.
> „Untis“ und „WebUntis“ sind Marken bzw. Produkte der Untis GmbH. Das Projekt nutzt die
> WebUntis-Schnittstelle mit den eigenen Zugangsdaten der Nutzerin/des Nutzers.

| Ordner | Inhalt |
|---|---|
| [`windows/`](windows/) | Desktop-Widget für Windows 10/11 (C#/WinForms, `build.cmd` kompiliert mit Windows-Bordmitteln) |
| [`android/`](android/) | Homescreen-Widget für Android 8+ (Kotlin, ohne Zusatzbibliotheken) |
| [`linux/`](linux/) | Desktop-Widget mit Conky + Python-Skript (ohne Zusatzpakete) |
| [`tools/`](tools/) | `mock_untis.py`: nachgebauter WebUntis-Server mit fiktiven Daten für Tests |

## Funktionen

- Heute wird angezeigt, solange die letzte **nicht entfallene** Stunde läuft (entfallen
  alle: bis zum Ende der letzten Stunde). Danach erscheint der nächste Tag mit Unterricht –
  Wochenenden und Ferien werden übersprungen.
- Stundennummer, Uhrzeit, Fach, Raum, Lehrkraft, Hinweistexte
- Doppelstunden zusammengefasst (auch über eine kurze Pause ≤ 25 min, nicht über
  Freistunden oder die Mittagspause)
- Entfall rot/durchgestrichen, Vertretung und Raumänderung orange, Prüfungen violett,
  laufende Stunde hervorgehoben
- Schulsuche nach Name/Ort oder einfach die Adresse der WebUntis-Anmeldeseite einfügen
- Zugangsdaten bleiben lokal; Passwort verschlüsselt (Windows: DPAPI, Android: Keystore,
  Linux: Schlüsselbund über libsecret)

Abgerufen werden heute + 13 Tage über die JSON-RPC-Schnittstelle (`/WebUntis/jsonrpc.do`):
anmelden → Stundenplan + Zeitraster → abmelden. Bei falschem Passwort keine automatischen
Wiederholungen (Schutz vor Kontosperre).

## Einschränkungen

- Schulen mit reiner SSO-Anmeldung (Microsoft, Google, IServ …) werden nicht unterstützt.
- Manche Schulen sperren den API-Zugriff für Schülerkonten („Keine Berechtigung“).
- Eltern-Konten: in den Einstellungen die Klasse eintragen.

## Tests

```bash
python3 tools/mock_untis.py 8765
```

- Windows: siehe [`windows/README.md`](windows/README.md#tests)
- Android: `./gradlew test -Duntis.mock=http://127.0.0.1:8765` im Ordner `android/`
  (ohne `-Duntis.mock` laufen nur die Offline-Tests)
- Linux: `STUNDENPLAN_MOCK=http://127.0.0.1:8765 python3 -m unittest linux/test_stundenplan.py`

Stand der Prüfung: Beide Clients sind gegen den Mock-Server getestet (Tageslogik,
Anmeldung, Fehlercodes, Schulsuche). Ein Test gegen einen echten WebUntis-Server steht
noch aus; Rückmeldungen dazu bitte als Issue.

## Lizenz

MIT – siehe [LICENSE](LICENSE).
