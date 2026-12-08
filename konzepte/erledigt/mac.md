# Mac: Konzept

Stand 2026-12-08, **umgesetzt** bis M-5 (Schritte [unten](#schritte)); der Rest steht in `TODO.md`: M-7 (feste
Signatur) als TD-57, M-6 (Test auf einem echten Mac) beim Besitzer als TD-29. Fünfte Plattform neben Windows, Android, iPhone und Linux.

## Entscheidung in Kürze

Eine **Menüleisten-App mit eigenen Widget-Fenstern auf dem Schreibtisch** – dieselbe Bauart und
Bedienung wie unter Windows –, geschrieben in Swift mit dem vorhandenen Datenkern `ios/Core`.
Keine WidgetKit-Widgets (Mitteilungszentrale, „Widgets bearbeiten“).

| Frage | Entscheidung | Grund |
|---|---|---|
| WidgetKit oder eigene Fenster? | eigene Fenster | siehe [Warum kein WidgetKit](#warum-kein-widgetkit) |
| Bezahltes Apple-Entwicklerkonto? | nein | wie bei Windows (keine bezahlte Signatur) und iPhone (AltStore) |
| Systemversion | macOS 13 (Ventura) oder neuer, Apple Silicon und Intel (ein Universal-Programm) | der Datenkern verlangt schon macOS 13 |
| Sprache, Abhängigkeiten | Swift, AppKit + SwiftUI, nur Apple-Frameworks | Grundsatz 2 („keine Abhängigkeiten zur Laufzeit“) |
| Bauwerkzeug | Swift Package Manager + `mac/build.sh`, kein Xcode-Projekt | baut auch nur mit den Command Line Tools – „selbst kompilieren“ wie `build.cmd` unter Windows |
| Datenkern | Quelltexte von `ios/Core` mitübersetzt (Verweis in `mac/Sources`), unverändert | kein fünfter Port der Regeln |
| Darstellung, Speicher | eigener Code unter `mac/`, `ios/Shared` bleibt unberührt | `ios/Shared` hängt an WidgetKit, UIKit und der App Group; Änderungen dort würden die auf dem Gerät noch ungetestete iPhone-App (TD-7) neu ausliefern |
| Paket | `StundenplanWidget-macOS-<version>.zip` mit `StundenplanWidget.app` | |

### Warum kein WidgetKit

WidgetKit verlangt eine Widget-Erweiterung in einer Sandbox, die Einstellungen, Zwischenspeicher
und Passwort mit der App teilt. Ohne Team-Kennung (also ohne bezahltes Entwicklerkonto, 99 $ im
Jahr) geht das auf dem Mac nicht sauber:

| Baustein | mit Ad-hoc-Signatur |
|---|---|
| Gemeinsamer Ordner (App Group) | seit macOS 15 fragt das System bei jedem Zugriff „… möchte auf Daten anderer Apps zugreifen“, wenn die Gruppe nicht zur Team-Kennung gehört – in einer Widget-Erweiterung kann niemand antworten |
| Gemeinsames Passwort (Schlüsselbund-Zugriffsgruppe) | braucht ein Bereitstellungsprofil; ohne Profil startet die App mit diesem Entitlement nicht |
| Ausweg „Passwort in der gemeinsamen Datei“ | verboten (SI-1, SI-2) |

Die Fenster-Bauart braucht nichts davon: ein Prozess, keine Sandbox, ein eigener Ordner, der
Schlüsselbund des Benutzers. Kommt später ein Entwicklerkonto dazu, lassen sich WidgetKit-Widgets
ergänzen; die Regeln liegen ohnehin im Datenkern.

## Was der Nutzer bekommt

Wie unter Windows ([Anleitung](../../docs/anleitung/windows.md)), nur an den Stellen des Mac:

| Windows | Mac |
|---|---|
| Symbol im Infobereich | Symbol in der Menüleiste (kein Dock-Symbol, `LSUIElement`) |
| Menü: Widget hinzufügen ▸, Zugänge & Einstellungen …, Jetzt aktualisieren, Mit Windows starten, Beenden | gleich; „Beim Anmelden starten“ |
| Sechs Widget-Arten, beliebig viele, je Kind oder „Alle“ | gleich |
| Ziehen = verschieben, rechter Rand = Breite, ◀ ▶ / Klick auf den Namen / Mausrad, Reiter, Doppelklick öffnet WebUntis | gleich |
| Rechtsklick: Kind ▸, beim Sammelwidget Darstellung ▸ und Bereiche ▸, Immer im Vordergrund, Widget entfernen | gleich (auch Ctrl-Klick) |
| Hinter allen Fenstern auf dem Desktop | gleich, auf allen Spaces sichtbar |
| Einstellungen: Zugänge mit Schulsuche und Verbindungstest, Kinder (Anzeigename, Geburtstag), Anzeige, Design, Feste | gleich; Grunddesign „Wie macOS / Dunkel / Hell“ |
| Erster Start: ein Stundenplan-Widget und das Einstellungsfenster mit dem ersten Zugang | gleich |

Regeln, Texte, Farben, Reihenfolgen sowie Design und Feste kommen aus dem
Datenkern und sind damit dieselben wie auf dem iPhone ([DESIGN.md](../../docs/DESIGN.md)).

## Aufbau

```text
mac/
  Package.swift          macOS 13, keine Abhängigkeiten
  Sources/
    StundenplanMac/      Bibliothek (testbar): der ganze Code
      Core -> ../../../ios/Core/Sources/StundenplanCore
      Store.swift        Einstellungen, Widgets (id, Art, Kind, Bereich, Position, Breite, Höhe, Vordergrund), Anordnung, Zwischenspeicher
      Arrangement.swift  Anordnen (Zeile, Spalte, Block) und Kürzen bei fester Höhe – ohne AppKit, unter Linux testbar
      Keychain.swift     Passwörter im Schlüsselbund
      PrivateFiles.swift Dateirechte, error.log
      Refresher.swift    Abruf aller Zugänge, Wiederholungsregeln, Diagnose
      Autostart.swift    LaunchAgent anlegen/entfernen
      WidgetView.swift   SwiftUI-Darstellung eines Screen (Vorlage: ios/Shared/WidgetViews.swift)
      SettingsView.swift Zugänge, Kinder, Anzeige, Design (Vorlage: ios/App/*.swift)
      Demo.swift         Beispieldaten für Bildschirmfotos (Vorlage: ios/Shared/Demo.swift)
      App….swift         AppDelegate, Menüleiste, Widget-Fenster
    StundenplanWidget/   Programm: nur main
  Tests/StundenplanMacTests/
  Info.plist             Vorlage (Version trägt build.sh ein)
  build.sh               baut StundenplanWidget.app; --paket packt das ZIP
  README.md
```

Bundle-Kennung `de.stundenplanwidget.mac`, Programmname `StundenplanWidget`.

Der Datenkern hat keine öffentliche Schnittstelle (nichts ist `public`), als Paket-Abhängigkeit
ließe er sich deshalb nur mit Änderungen an `ios/` benutzen. `mac/` übersetzt darum dieselben
Quelltexte mit, wie die iPhone-App (`ios/project.yml`); der Verweis ist ein symbolischer Link.
Weil seine Typen damit nur innerhalb der Bibliothek sichtbar sind, liegt auch die Oberfläche
dort, und das Programm startet sie nur.

### Fenster

| Punkt | Umsetzung |
|---|---|
| Fenster | je Widget ein randloses `NSPanel` (`.borderless`, `.nonactivatingPanel`), Inhalt als `NSHostingView` mit abgerundetem Hintergrund in der Farbe des Designs |
| Ebene | Standard: direkt über den Schreibtisch-Symbolen (`CGWindowLevelForKey(.desktopIconWindow) + 1`) – hinter allen Fenstern, aber anklickbar; „Immer im Vordergrund“: `.floating` |
| Spaces | `collectionBehavior = [.canJoinAllSpaces, .stationary, .ignoresCycle]` – auf jedem Space, nicht in Mission Control und nicht im Fensterwechsel |
| Höhe | je Widget einstellbar: „so hoch wie der Inhalt“ (alle Zeilen sichtbar) oder fest (120 bis 1600 Punkte, Standard 420): das Fenster ist genau so hoch, gekürzt werden ganze Einträge, die letzte Zeile heißt „+ N weitere“. Breite je Widget, Standard aus den Einstellungen |
| Position | Anordnung für alle Widgets (Einstellungen): **frei** (je Widget gespeichert, Bildschirmkoordinaten; liegt sie nach einem Bildschirmwechsel außerhalb, rückt das Fenster in den sichtbaren Bereich; neue Widgets oben rechts beginnend an einen freien Platz, mit 24 Punkten Abstand zu jedem Fenster und bündig neben ihm), **Zeile**, **Spalte** oder **Block** (Ausrichtung rechts, links, mittig; Spaltenzahl) in der Reihenfolge der Widget-Liste, 24 Punkte Abstand im sichtbaren Bereich des Bildschirms mit der Menüleiste; zu breite Zeilen und zu hohe Spalten brechen um; wird ein Widget höher oder niedriger, ordnet sich der Rest neu. Zieht man ein Widget mit der Maus, stellt das die Anordnung auf „frei“: es bleibt, wo es losgelassen wird, die anderen bleiben stehen. Einstellungen ohne Anordnung gelten als „frei“, die Positionen bleiben |
| Hell/Dunkel | Grunddesign „Wie macOS“ folgt dem System sofort (`NSApp.effectiveAppearance`), sonst fest; Deckkraft einstellbar |
| Neu zeichnen | nach jedem Abruf, zu jedem Stundenwechsel, beim Tageswechsel |
| Einstellungsfenster | Bedienelemente und Hintergründe vom System; Schalter, Pfeile, Auswahl und Links hell `tinte`, dunkel `accent`; der gefüllte Standardknopf („Speichern“) in beiden Modi `tinte` mit weißer Schrift (macOS färbt die Schrift nicht um); Fehler in `cancel` – Werte aus `docs/gestaltung/tokens.json`, wie unter Linux |

### Abruf

Ein Prozess, ein gemeinsamer Abruf aller Zugänge nacheinander (eine Sitzung je Konto), außerhalb
des Haupt-Threads – Regeln wie in `ios/Shared/Refresher.swift`:

- alle n Minuten (Einstellung 15/30/60/120/240, Standard 30), beim Tageswechsel
  (`NSCalendarDayChanged`), nach dem Aufwachen (`NSWorkspace.didWakeNotification`) und nach einem
  Fehler, sobald wieder Netz da ist (`NWPathMonitor`);
- erfolglose Abrufe frühestens nach 5 Minuten erneut; bei „Passwort falsch“/„Schule nicht
  gefunden“ nie automatisch, nur über „Jetzt aktualisieren“ oder nach Ändern des Zugangs;
- eine Dateisperre ist nicht nötig, dafür startet die App nur einmal (zweiter Start holt die
  Widgets nach vorn und beendet sich).

### Autostart

LaunchAgent `~/Library/LaunchAgents/de.stundenplanwidget.mac.plist` (`RunAtLoad`, Pfad des
Programms im Bundle). Bei jedem Start gleicht die App den Pfad an, falls sie verschoben wurde.
Kein `SMAppService`: dessen Verhalten bei Ad-hoc-Signatur lässt sich in der CI nicht belegen, der
LaunchAgent schon.

## Sicherheit

Maßgeblich ist [sicherheit.md](../../docs/entwicklung/sicherheit.md) (SI-1 und SI-6 haben eine Zeile „Mac“).

| Regel | Umsetzung auf dem Mac |
|---|---|
| SI-1 (Passwort nur im Schlüsselspeicher) | Anmelde-Schlüsselbund des Benutzers: `SecItemAdd` mit `kSecClassGenericPassword`, Dienst `de.stundenplanwidget.mac.password`, Konto = Zugangs-Kennung; ohne `kSecAttrSynchronizable` (bleibt auf dem Gerät, kein iCloud-Schlüsselbund). Zugriff hat nur die App selbst (Zugriffsliste des Eintrags) |
| SI-2 (kein Rückfall) | schlägt Schreiben oder Lesen fehl (Schlüsselbund gesperrt, Zugriff abgelehnt), wird nichts gespeichert und nicht angemeldet; das Widget zeigt „Schlüsselbund nicht verfügbar – …“. `Keychain.get` liefert dafür einen Fehler, nie ein leeres Passwort |
| SI-3 (Passwort nirgends sonst) | `SecureField`; nicht in `config.json`, Zwischenspeicher, Logs, Startargumenten oder Umgebungsvariablen – auch nicht für Tests und Bildschirmfotos (die nutzen `Demo`) |
| SI-4 (Sitzung nur im Arbeitsspeicher) | erfüllt der Datenkern (`URLSessionConfiguration.ephemeral`, keine Cookie-Ablage, Abmelden) |
| SI-5 (nur HTTPS) | Regel im Datenkern (`Untis.urlAllowed`); die Mac-Schicht prüft damit zusätzlich beim Speichern, beim Verbindungstest und vor jedem Abruf. Ausnahme nur in Tests: `http://127.0.0.1` für den Mock (`Untis.allowLocalHttp`, nur im Code setzbar). `Info.plist` ohne `NSAppTransportSecurity`-Ausnahmen |
| SI-6 (privater Bereich) | `~/Library/Application Support/StundenplanWidget`: Ordner `0700`, Dateien `0600`, unabhängig von der `umask`, beim Start nachgezogen; Entfernen eines Zugangs löscht Passwort und Zwischenspeicher |
| SI-7 (keine persönlichen Daten in Logs) | `error.log` im selben Ordner nur mit Fehlertyp und Stelle, ohne Namen, Texte, Serverantworten. Die Diagnose (Einstellungen → Info → Fehlerbehandlung, Datei über den Speichern-Dialog) zeichnet nur anonymisierte Antworten auf (`Diagnose` im Datenkern); die Rohantwort verlässt die Sitzung nie; die Fehlertexte sind fest, Kennungen werden Ersatznummern (Regeln und Testfälle: `android/app/src/test/resources/diagnose/anonymisieren.json`) |
| SI-8 (keine Geheimnisse im Repo) | Signatur-Zertifikat (Schritt M-7) nur als GitHub-Secret |
| SI-9 (Auslieferung) | ZIP in `SHA256SUMS.txt`; Download nur von der Release-Seite |
| SI-10 (Krypto nur vom System) | nur Security.framework |
| SI-11 (Altdaten) | keine Vorversion |
| SI-12 (Nachweis) | Tests siehe [Tests](#tests); Pull Request nennt die Regeln |

**Schlüsselbund und Updates:** Die Zugriffsliste eines Eintrags hängt an der Signatur der App.
Eine Ad-hoc-Signatur ist bei jedem Build anders – nach jedem Update fragt macOS einmal je Zugang
„StundenplanWidget möchte auf den Schlüsselbund zugreifen“ (Anmeldepasswort, „Immer erlauben“).
Das ist sicher, aber lästig. Schritt M-7 (feste Signatur) behebt es mit einem selbst erzeugten
Zertifikat, das nichts kostet.

## Auslieferung

- **Paket:** `mac/build.sh --paket` baut Release für `arm64` und `x86_64`, legt
  `StundenplanWidget.app` an (Programm, `Info.plist`, `decor/` aus `assets/decor`, Symbol aus
  `ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png` per `sips`/`iconutil`), signiert ad
  hoc (`codesign -s -`) und packt mit `ditto -c -k --keepParent`.
- **Erster Start:** Die App ist nicht bei Apple beglaubigt (kostet das Entwicklerkonto). macOS
  meldet „… kann nicht geöffnet werden“; freigeben unter *Systemeinstellungen → Datenschutz &
  Sicherheit → Dennoch öffnen* (bis macOS 14 auch Rechtsklick → Öffnen). Die Anleitung beschreibt
  das wie SmartScreen unter Windows.
- **Selbst bauen:** `mac/build.sh` im entpackten Quelltext, nur mit den Command Line Tools
  (`xcode-select --install`); eine selbst gebaute App meldet nichts.
- **Version:** `CFBundleShortVersionString` = `X.Y.Z` (ohne `-beta.N`), `CFBundleVersion` =
  Laufnummer des Workflows; Dateiname mit voller Version.

### Versionen und CI

| Stelle | Änderung |
|---|---|
| `tools/versionen.py` `ARTEFAKTE` | `"mac"`: Name „Mac“, Pfade `mac/`, `ios/Core/Sources/`, `assets/decor/`, `LICENSE`, das App-Symbol `icon-1024.png`; außer `mac/Tests/`, `mac/README.md`. Tag `mac-vX.Y.Z`; startet wie iPhone mit der ersten Änderung bei der Zielversion |
| `tools/ci_betroffen.py` `TABELLE` | `"mac"`: `mac/`, `ios/Core/`, `assets/decor/`, `android/app/src/test/resources/`, `tools/mock_untis.py`, `LICENSE` |
| `.github/workflows/ci.yml` | Job **Mac** auf `macos-15`, Eingabe `mac_version`, in den `needs` von **CI**; lädt Artefakte `mac` (ZIP) und `mac-bildschirmfotos` hoch |
| `.github/workflows/release.yml` | Version `mac` durchreichen, ZIP ins Release und in `SHA256SUMS.txt` |
| Tests der Skripte | `tools/test_versionen.py`, `tools/test_ci_betroffen.py` ergänzen |

Der Job **Mac** braucht weder Simulator noch Xcode-Projekt: `swift test`, `build.sh`, Programm
starten. Erwartet werden 3–5 Minuten statt der 12 Minuten des iPhone-Jobs.

## Tests

| Test | prüft |
|---|---|
| `swift test` in `mac/` – Speicher | `config.json` enthält das Passwort nicht (SI-3); Ordner `0700`, Dateien `0600` auch bei `umask 022` (SI-6); Zugang entfernen löscht Passwort und Zwischenspeicher |
| – Schlüsselbund | Schreiben, Lesen, Ersetzen, Löschen mit eigenem Test-Dienstnamen (wird aufgeräumt); Fehler beim Lesen ergibt keinen Abruf (SI-2) |
| – HTTPS | `http://schule.example` wird abgelehnt, `https://…` und der Mock auf `127.0.0.1` (nur im Test) angenommen (SI-5) |
| – Diagnose | alle Testfälle und festen Fehlertexte aus `anonymisieren.json`, kein Passwort, Name, Text, Token, Sitzungsschlüssel oder keine Kennung im Bericht (gegen den Mock), kein Abruf ohne lesbares Passwort (SI-2), `http://` abgelehnt (SI-5) |
| – Abruf gegen `tools/mock_untis.py` | Schüler- und Eltern-Konto durch `Refresher`, „Passwort falsch“ stoppt automatische Wiederholungen |
| – Widgets | Anlegen, Kindwahl, ◀ ▶, Darstellung (Liste ohne Angabe), Reiter, Position/Breite speichern und laden, freier Platz für neue Widgets |
| – Anordnung | Zeile, Spalte, Block, Ausrichtung und Umbruch gegen die Rechnung von `arrange()` in `linux/stundenplan.py`; nichts überlappt, auch wenn ein Widget höher wird; Kürzen auf ganze Einträge; ältere Einstellungen ohne Anordnung gelten als „frei“; Ziehen stellt auf „frei“ und behält alle Positionen |
| – Autostart | Plist entsteht mit dem richtigen Pfad und verschwindet beim Ausschalten (in einem Testordner) |
| Bildschirmfotos | `StundenplanWidget --bildschirmfotos <ordner>` zeichnet alle acht Arten und „Jahreszeiten & Feste“ mit `Demo`-Daten **hell und dunkel** ohne Fenster in PNG-Dateien (`NSHostingView` → Bitmap) und beendet sich; CI-Artefakt `mac-bildschirmfotos` |
| Startprobe in der CI | gebaute App mit `--demo` (Beispieldaten, kein Netz, kein Schlüsselbund, eigener Datenordner) starten, nach 10 s läuft sie noch und hat Fenster (`CGWindowListCopyWindowInfo` über ein Startargument `--fenster-zaehlen` oder `osascript`), dann beenden; `codesign --verify` und `lipo -archs` (beide Architekturen) am Paket |

Der Datenkern ist durch `ios/Core/Tests` abgedeckt und läuft im iPhone-Job; der Mac-Job
wiederholt ihn nicht.

## Schritte

Jeder Schritt ist ein Pull Request, der für sich grün ist. Ausnahme: M-3 bis M-5 kommen zusammen in
einem (je Schritt eigene Commits) – jede Runde lässt alle CI-Jobs laufen und kostet 15–30 min
Runner-Zeit. Ein Release mit Mac-Paket entsteht ab M-4 (Paket und Release).

| Schritt | Inhalt | fertig, wenn |
|---|---|---|
| M-1 (Gerüst und Speicher) | `mac/Package.swift`, `Store`, `Keychain`, HTTPS-Prüfung, `Refresher` ohne Oberfläche; Job **Mac** in der CI mit `swift test`; `ci_betroffen.py` | Tests zu SI-1 bis SI-6 und Abruf gegen den Mock grün auf `macos-15` |
| M-2 (Widgets und Menüleiste) | `WidgetView`, Fenster, Menüleiste, Kontextmenü, Bedienung; `--demo`, `--bildschirmfotos` | Bildschirmfotos hell/dunkel aller sechs Arten als CI-Artefakt, mit denen des iPhone verglichen; Startprobe grün |
| M-3 (Einstellungen) | Zugänge mit Schulsuche und Verbindungstest, Kinder, Anzeige, Design; erster Start; Autostart | Bildschirmfotos des Einstellungsfensters hell/dunkel; Autostart-Test grün |
| M-4 (Paket und Release) | `build.sh --paket`, Symbol, `versionen.py`, `release.yml`, `releases.md`, `bauen.md` | Release enthält `StundenplanWidget-macOS-….zip` mit Prüfsumme, Tag `mac-v2.0.0-beta.1` |
| M-5 (Anleitung) | `docs/anleitung/mac.md` mit Bildern, Verweise in `docs/index.md`, `docs/anleitung/index.md`, `README.md`, `mkdocs.yml`, `datenschutz.md`, `entwicklung/index.md`; `mac/README.md` | Doku-Build `--strict` grün |
| M-6 (Test auf einem echten Mac) | Besitzer installiert das Release auf einem Mac – Todo in `TODO.md`, sobald M-4 gemergt ist | Rückmeldung eingearbeitet |
| M-7 (feste Signatur) | selbst signiertes Code-Signing-Zertifikat als Secrets `MAC_SIGN_P12_BASE64`/`MAC_SIGN_PASSWORD`; `build.sh` signiert damit, sonst ad hoc; Anleitung zum Erzeugen in `releases.md` | Update ohne Schlüsselbund-Abfrage (auf dem echten Mac bestätigt) |

## Was offen bleibt

| Punkt | Einschätzung |
|---|---|
| Verhalten auf einem echten Mac (Fensterebene über den Schreibtisch-Symbolen, „Schreibtisch einblenden“ beim Klick auf den Hintergrund ab macOS 14, Stage Manager, mehrere Bildschirme) | die CI zeigt nur, dass die App startet und richtig zeichnet; wahrscheinlich Kleinigkeiten, je 15–30 min – dafür M-6 |
| Schlüsselbund-Abfrage nach jedem Update bis M-7 | sicher eintretend, je Update ein Klick pro Zugang |
| Gatekeeper-Hürde beim ersten Start | bleibt ohne Entwicklerkonto; Anleitung und Selbstbauen |
