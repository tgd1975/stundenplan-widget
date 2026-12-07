# stundenplan-widget – Mac

Menüleisten-App mit Widget-Fenstern auf dem Schreibtisch, in Swift mit dem Datenkern der
iPhone-App. Konzept: [docs/entwicklung/mac.md](../docs/entwicklung/mac.md).

**Stand:** im Aufbau – bisher Speicher, Schlüsselbund und Abruf, noch ohne Oberfläche und ohne
Paket.

## Aufbau

| Pfad | Inhalt |
|---|---|
| `Sources/StundenplanMac/Core` | Verweis auf `ios/Core/Sources/StundenplanCore` – dieselben Quelltexte wie auf dem iPhone |
| `Sources/StundenplanMac/Store.swift` | Einstellungen, Widgets, Zwischenspeicher je Zugang, HTTPS-Prüfung |
| `Sources/StundenplanMac/Keychain.swift` | Passwörter im Anmelde-Schlüsselbund |
| `Sources/StundenplanMac/PrivateFiles.swift` | Dateirechte, `error.log` |
| `Sources/StundenplanMac/Refresher.swift` | Abruf aller Zugänge nacheinander, Wiederholungsregeln |

## Sicherheit

Regeln: [docs/entwicklung/sicherheit.md](../docs/entwicklung/sicherheit.md).

- **Passwort (SI-1 bis SI-3):** nur im Anmelde-Schlüsselbund, Dienst
  `de.stundenplanwidget.mac.password`, ohne iCloud-Abgleich. Ist er nicht lesbar, wird nicht
  angemeldet; nach einer abgelehnten Abfrage fragt die App erst wieder bei „Jetzt aktualisieren“
  oder nach einem Neustart.
- **Nur HTTPS (SI-5):** Prüfung beim Speichern und vor jedem Abruf. Den Mock-Server auf dem
  eigenen Rechner geben nur die Tests im Code frei.
- **Dateien (SI-6, SI-7):** `~/Library/Application Support/StundenplanWidget`, Ordner `0700`,
  Dateien `0600`; `error.log` nur mit Fehlertyp und Stelle.

## Tests

Auf einem Mac (Xcode, für die Tests wird XCTest gebraucht), mit dem Mock-Server aus der
Repository-Wurzel:

```bash
python3 tools/mock_untis.py 8765 &
cd mac && STUNDENPLAN_MOCK=http://127.0.0.1:8765 swift test
```

Ohne Mac laufen alle Teile ohne Schlüsselbund und Oberfläche auch unter Linux (aus der
Repository-Wurzel, Mock-Server wie oben):

```bash
docker run --rm --network host -e STUNDENPLAN_MOCK=http://127.0.0.1:8765 -v "$PWD:/repo" -w /repo/mac \
  swift:6.1 swift test --scratch-path /tmp/build
```
