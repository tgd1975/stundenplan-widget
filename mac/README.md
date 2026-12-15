# stundenplan-widget – Mac

Menüleisten-App mit Widget-Fenstern auf dem Schreibtisch, in Swift mit dem Datenkern der
iPhone-App. Konzept: [konzepte/erledigt/mac.md](../konzepte/erledigt/mac.md).

**Stand:** Vorabversion, im Release als `StundenplanWidget-macOS-<version>.zip` – noch nicht auf
einem echten Mac im Alltag erprobt.

## Aufbau

| Pfad | Inhalt |
|---|---|
| `Sources/StundenplanMac/Core` | Verweis auf `ios/Core/Sources/StundenplanCore` – dieselben Quelltexte wie auf dem iPhone, dazu die gemeinsame Schicht: Speicher (`ConfigStore`), Zugänge, Schlüsselbund (`Secrets`), Dateirechte (`PrivateFiles`), Abruf (`Refresher`, hier wartet der automatische Abruf auf die Sperre), Zugangsformular (`AccountForm`), Beispieldaten (`Demo`), Farben und Maße (`Tokens`), Texte (`Texte`, erzeugt) |
| `Sources/StundenplanMac/Store.swift` | was nur der Mac hat: Widgets, Anordnung, Ordner `~/Library/Application Support/StundenplanWidget`, Konfiguration auf dem Speicher des Kerns |
| `Sources/StundenplanMac/Board.swift`, `Placement.swift` | was ein Widget zeigt und was Klicks ändern; Platz für neue Widgets |
| `Sources/StundenplanMac/Arrangement.swift` | Anordnung (Zeile, Spalte, Block) auf dem Arbeitsbereich eines Bildschirms (y nach unten wie die gemeinsamen Fälle, `windowOrigins` für AppKit) und Kürzen bei fester Höhe, ohne AppKit |
| `Sources/StundenplanMac/Groesse.swift` | Größe je Widget (70 bis 130 %, `scale`): Normieren, Runden, Fenstergröße einmal gerundet, ohne AppKit |
| `Sources/StundenplanMac/Monitors.swift`, `MonitorsAppKit.swift` | Bildschirme: Schlüssel, Lage, Auswahl, Hauptbildschirm statt fehlendem, Umrechnung von `NSScreen` (y nach oben) |
| `Sources/StundenplanMac/WidgetView.swift` | Darstellung eines Widgets (SwiftUI), auch „Nächste Stunde“; `ScaledWidget` bringt es auf die Größe |
| `Sources/StundenplanMac/WidgetWindow.swift` | randloses Fenster, Maus (Klick, Ziehen, Breite, Doppelklick, Mausrad) |
| `Sources/StundenplanMac/AppController.swift` | Menüleiste, Kontextmenü, Zeitgeber, Aufwachen, Netz |
| `Sources/StundenplanMac/SettingsView.swift` | Einstellungsfenster mit Reitern (`TabView`): Zugänge (Schulsuche, Verbindungstest, Kinder), Widgets (Reihenfolge, Höhe, Größe), Anordnung (mit Bildschirm), Darstellung (Grunddesign, Deckkraft, Design, Feste), Allgemein (Anzeige, Info mit Fehlerbehandlung, Diagnose) |
| `Sources/StundenplanMac/Autostart.swift` | „Beim Anmelden starten“ (LaunchAgent `~/Library/LaunchAgents/de.stundenplanwidget.mac.plist`) |
| `Sources/StundenplanMac/DemoMode.swift`, `Screenshots.swift` | `--demo` und `--bildschirmfotos` |
| `Sources/StundenplanWidget/main.swift` | Programm: startet nur die Bibliothek |

## Nächste Stunde

Eine eigene Widget-Art (**Widget hinzufügen ▸ Nächste Stunde**), ausgewählt und eingerichtet wie die anderen (Kind im Rechtsklick-Menü,
Breite, Höhe, Reihenfolge). Sie zeigt Jetzt, Pause, Dann und Danach nach den Regeln in [DESIGN](../docs/DESIGN.md), Abschnitt
„Nächste Stunde“ (`NextLesson` im Datenkern). Der Zeitgeber zeichnet alle 15 Sekunden neu (`AppController.tick`), der Wechsel zur
nächsten Stunde erscheint also höchstens 15 Sekunden nach der vollen Minute – ohne Abruf, aus dem Zwischenspeicher. Wie bei allen
Widgets steht unten „Stand 09:12“, ab dem Vortag „Stand gestern 16:30“. Ein Sperrbildschirm für Widgets fehlt dem Mac.

## Größe und Bildschirme

- **Größe:** Jedes Widget hat eine Größe von 70 bis 130 % in 5er-Schritten (`scale` in `config.json`, Vorgabe 100), im Rechtsklick-Menü
  (**Größer**, **Kleiner**, **100 %**) und im Reiter Widgets. Das fertig gesetzte Widget wird als Ganzes skaliert (`ScaledWidget`):
  Schrift, Zeilen, Abstände, Rundung und Breite wachsen gemeinsam, der Umbruch bleibt. Das Fenster ist einmal gerundet
  `Breite × Größe`; der Rand zieht weiter die Breite in Standardmaßen.
- **Bildschirm:** Zeile, Spalte und Block ordnen auf dem gewählten Bildschirm an (`screen` und die Nummer als Hinweis `screenNr` in `config.json`, `screen` leer = Hauptbildschirm, sonst
  `<Breite>x<Höhe><±x><±y>` in Punkten relativ zum Hauptbildschirm), auf dessen `visibleFrame`. Fehlt er, gilt der Hauptbildschirm und
  die Einstellung bleibt; `screensChanged` ordnet neu an (nicht bei „Frei“). AppKit zählt y nach oben, die Regeln nach unten
  (`Monitors.list`, `Arrangement.windowOrigins`). Regeln und Abweichungen: [DESIGN](../docs/DESIGN.md), „Größe und Bildschirme“.
- **Tests:** `GemeinsamAnordnungTests` liest `gemeinsam/faelle/anordnung.json` (alle Abschnitte, auch `zuordnung`: bei „Frei“ entscheidet der Mittelpunkt, auf welchem Bildschirm ein Widget steht).

## Bauen und ausprobieren

Auf einem Mac mit macOS 13 oder neuer, nur mit den Command Line Tools (`xcode-select --install`):

```bash
mac/build.sh
open mac/dist/StundenplanWidget.app
```

`mac/build.sh --paket` baut für Apple Silicon und Intel und packt zusätzlich das ZIP
(`mac/dist/`).

| Startargument | Wirkung |
|---|---|
| `--demo` | Beispieldaten und je ein Widget jeder Art – kein Netz, kein Schlüsselbund, eigener temporärer Ordner |
| `--bildschirmfotos <ordner>` | alle Widget-Arten (Nächste Stunde auch zu mehreren Tageszeiten, der Stundenplan bei 80, 100 und 130 %) und jeden Reiter der Einstellungen hell und dunkel als PNG zeichnen und beenden; die Reiter nimmt es mit `screencapture` aus einem Fenster auf dem Bildschirm auf (braucht einen Bildschirm) |

**Wie die Bilder der Reiter entstehen:** Die Reiter der Einstellungen kommen per `screencapture -l` aus einem echten Fenster auf dem
Bildschirm, nicht per `cacheDisplay`: `cacheDisplay` zeichnet die Reiterleiste (`NSTabView`) im dunklen Aussehen nicht (weißes Feld
ohne Beschriftung); `screencapture` zeigt sie hell und dunkel richtig, auch im echten Einstellungsfenster der App (TD-109). Die
Auflösung ist die des Bildschirms, auf dem Runner einfach. Die Widget-Bilder entstehen weiter mit `cacheDisplay` in doppelter Auflösung.

## Sicherheit

Regeln: [docs/entwicklung/sicherheit.md](../docs/entwicklung/sicherheit.md).

- **Passwort (SI-1 bis SI-3):** nur im Anmelde-Schlüsselbund, Dienst
  `de.stundenplanwidget.mac.password`, ohne iCloud-Abgleich. Ist er nicht lesbar, wird nicht
  angemeldet; nach einer abgelehnten Abfrage fragt die App erst wieder bei „Jetzt aktualisieren“
  oder nach einem Neustart.
- **Nur HTTPS (SI-5):** Prüfung beim Speichern und vor jedem Abruf, mindestens TLS 1.2 (ausdrücklich gesetzt).
  Den Mock-Server auf dem eigenen Rechner geben nur die Tests frei: der Schalter (`allowLocalHttp`) steht im
  Datenkern nur in Debug-Builds (`#if DEBUG`), nie im ausgelieferten Programm.
- **Signatur (SI-8, SI-10):** Die Releases sind mit einem selbst erzeugten Zertifikat signiert (nicht bei Apple
  beglaubigt), damit die Schlüsselbund-Erlaubnis ein Update überlebt; ohne hinterlegtes Zertifikat ad hoc. Das
  Zertifikat gibt es nur im Release-Lauf, `mac/signieren.sh` benutzt nur `security` und `codesign` des Systems und
  löscht seinen Schlüsselbund wieder (`docs/entwicklung/releases.md`, „Signatur der Mac-App“).
- **Eine Sitzung je Konto:** Abruf, „Verbindung testen“ und „Diagnose erstellen …“ nehmen dieselbe Sperre
  (`SessionLock` aus dem Kern) und warten aufeinander.
- **Einstellungen sichern:** Eine beschädigte `config.json` wird nie überschrieben, sondern als
  `config.unlesbar.json` zur Seite gelegt und gemeldet; eine, die sich gerade nicht lesen lässt, bleibt unberührt
  (Speichern wird abgelehnt). Das Passwort ändert `SecItemUpdate`, ein neuer Eintrag entsteht mit `SecItemAdd`.
- **Dateien (SI-6, SI-7):** `~/Library/Application Support/StundenplanWidget`, Ordner `0700`,
  Dateien `0600`; `error.log` nur mit Fehlertyp und Stelle.
- **Sicherung:** Ordner und Anmelde-Schlüsselbund bleiben in der Sicherung des Benutzers (Time Machine,
  eigenes Laufwerk); iCloud Drive gleicht `~/Library` nicht ab. Abweichung vom iPhone, das seine Dateien mit
  `isExcludedFromBackup` aus jedem Backup nimmt (`PrivateFiles.excludeFromBackup`).
- **Diagnose (SI-7):** Einstellungen → Fehlerbehandlung → „Diagnose erstellen …“ fragt zuerst im Speichern-Dialog nach
  der Datei und ruft danach die Antworten von WebUntis ab (Abbrechen im Dialog ruft nichts ab). Der Datenkern ersetzt
  Namen und Texte durch Platzhalter (wie `stundenplan.py diagnose`); Passwort, Token und
  Sitzungsschlüssel kommen nicht vor.
  Fehlertexte im Bericht sind fest („<Code>: <Text>“, ohne Werte aus dem Zugang und ohne Servertext), Kennungen werden zu Ersatznummern 1, 2, 3 …, Geburtsdaten zu `<Datum>`; die Regeln und Testfälle sind die der gemeinsamen Datei `gemeinsam/faelle/diagnose.json`. Je Zugang steht `serverVersion` im Bericht (die WebUntis-Version der Schule, nur Ziffern und Punkte, `""` = unbekannt).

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
docker run --rm --network host -e STUNDENPLAN_MOCK=http://127.0.0.1:8765 -v "$PWD:/repo:ro" -w /repo/mac \
  swift:6.1 swift test --scratch-path /tmp/build
```
