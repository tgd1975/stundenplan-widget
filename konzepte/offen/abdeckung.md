# Testabdeckung als Pflicht

Stand 2026-12-15, **umgesetzt** (GU-3, Pull Request #189, und GU-11, Pull Request #197): Gemessen wird in der CI, die Pflicht
gilt, die Lücken sind geschlossen und die Zielwerte nach TCS-2 erreicht (Tabelle unter „Messwerte“, Reste dort benannt). Entschieden
am 2026-12-14 (GUE-4 in [gesamt.md](gesamt.md)): Ratsche und 90 % für neuen Code, Zielwerte nach TCS-2, Windows von
Anfang an dabei (TC-5 und TCE-4 entfallen). Zu GU-11 kam eine dritte Pflicht dazu: Sicherheitsrelevantes (Liste `sicherheit` in
`tools/ci/abdeckung.json`) muss zu 100 % der Zeilen gedeckt sein.

**Reihenfolge, Zuschnitt der Schritte und die Entscheidungen vom 2026-12-14 stehen in [gesamt.md](gesamt.md)** (Gesamtumsetzung); dieses Konzept bleibt als Begründung stehen.

Das Projekt verlässt die Beta. Die Funktion soll durch Tests festgezurrt werden, und die Abdeckung soll
Pflicht werden. Bis GU-3 wurde sie nirgends gemessen; seitdem misst die CI (Abschnitt „Umsetzung“).

## Vorgaben des Besitzers

> „ich würde die testcoverage als pflicht aufnehmen ... jetzt wo wir beta langsam hinter uns lassen werden
> ... (android und linux ist schon sehr gut) ... da sollten wir die funktionialität auch durch mehr tests
> festzurren. schrittweise 80%, 90%, 100%? oder gleich auf 100%?“ (2026-12-11)

## Befund

- **TCB-1 (keine Messung, behoben mit GU-3):** Weder `.github/workflows/` (`ci.yml`, `bilder.yml`, `android-emulator.yml`,
  `pages.yml`, `release.yml`) noch die Build-Dateien enthalten ein Werkzeug für Abdeckung. „Sehr gut“ bei
  Android und Linux ist ein Eindruck, keine Zahl.
- **TCB-2 (Zählung nach Quelltext, Stand 2026-12-11):** Python 550 (`linux/` 339, `tools/` 211), Swift 290
  (iPhone-Kern 238, Mac 52), Kotlin 229 (`@Test`), Windows ca. 590 `Check(…)`-Aufrufe. Die Windows-Zahl ist
  nicht vergleichbar: eigenes Testprogramm (`windows/tests/Test.cs`) ohne Framework, Prüfstellen statt Fälle.
- **TCB-3 (bekannte Lücken):** Das Review (`konzepte/erledigt/review.md`, RFB-45) fand Abrufpfade, die auf
  keiner Plattform getestet waren: Rückfall der Hausübungen bei 400/403/404/405, Neuanmeldung nach 401,
  kürzerer Zeitraum bei -7004/-8507, `getClassregEvents` (weitere Fälle in RFB-45); teils kann der Mock sie nicht abbilden. Ob
  RF-2 und RF-5 alle geschlossen haben, ist nicht geprüft.
- **TCB-4 (Windows ohne Werkzeug):** Windows kompilierte mit `csc.exe` (.NET Framework 4.x, `build.cmd`) und hatte
  kein `dotnet test`; ein Messwerkzeug gab es dafür nicht ohne Umbau. Seit GU-2 (.NET 8) misst coverlet.

## Grundsätze

1. Erst messen, dann Schwellen festlegen. Keine Zahl ohne Ausgangswert.
2. Die Pflicht besteht aus Regeln, die sich nach dem Messwert richten, nicht aus einer festen Stufenfolge.
3. Eine Abdeckung zählt nur mit Tests, die etwas prüfen. Ein Test ohne Behauptung zählt im Review nicht.
4. Ausnahmen stehen sichtbar in einer Liste mit Grund (Code, der in der CI nicht läuft). Keine stillen
   Ausschlüsse.
5. Sicherheit (SI-1 bis SI-12) hat Vorrang: Entscheidungszweige der Sicherheitsregeln sind vollständig
   getestet. Die Regeln selbst ändert nur der Besitzer.

## Vorschlag

### Zwei Regeln (TCS-1)

- **Ratsche:** Die Abdeckung je Plattform und Modul darf gegenüber `main` nicht sinken. Die CI lehnt einen Pull
  Request darunter ab. Der Wert steigt mit jedem Schritt von selbst.
- **Diff-Abdeckung:** Neuer und geänderter Code hat mindestens 90 % Zeilenabdeckung. Alte Lücken blockieren nicht.

### Zielwerte nach Art des Codes (TCS-2)

| Code | Ziel |
| --- | --- |
| Regeln und Daten (`Rules`, `Present`, `Parse`, Untis-Abruf, Feste, Anordnung) | 95–100 % |
| Sicherheitsrelevantes (Schlüsselspeicher, nur HTTPS, Rückfälle) | 100 % der Zeilen (Pflicht); Zweige je Datei erreicht, noch ohne Pflicht |
| Oberflächen und Systemanbindung (WinForms, SwiftUI, Compose, Conky, Keychain, DPAPI) | 60–70 %, der Rest über die Bildtests |

Nicht empfohlen: sofort 100 % überall. Oberflächen und Systemanbindung laufen in der CI nicht, Ausschlusslisten
kosten Pflege, Zeilenabdeckung ist durch Tests ohne Aussage erreichbar, und die letzten Prozent prüfen oft nur
Fehlerpfade, die der Mock nicht abbildet.

### Werkzeuge (TCS-3)

| Plattform | Werkzeug |
| --- | --- |
| Linux und Werkzeuge (Python) | `coverage.py` |
| Android (Kotlin) | Kover (Gradle) |
| iPhone-Kern und Mac (Swift) | `swift test --enable-code-coverage`, `llvm-cov`; im Docker `swift:6.1` |
| Windows (C#) | zunächst keine Pflicht (Ausnahme, offen geführt); nach dem Umbau auf `dotnet test` (gemeinsam mit dem Widget-Board, `sperrbildschirm.md` SB-7/SB-8) mit `coverlet` |

Die CI schreibt je Lauf eine Zusammenfassung (Zahl je Modul) in den Job-Bericht; die Ratsche liest den Wert von
`main` aus der letzten Messung (Artefakt oder Datei im Repository, in TC-2 entschieden).

## Schritte

Je ein Pull Request, Umsetzung nach Entscheidung über den Skill `regie`.

- **TC-1 (Messen), erledigt mit GU-3:** einmal lokal je Plattform messen, Zahlen je Modul in dieses Konzept eintragen. Fertig,
  wenn eine Tabelle „Modul – Abdeckung“ für Linux, Android, iPhone-Kern und Mac hier steht und die Lücken
  aus RFB-45 geprüft sind. Nichts ändert sich in der CI.
- **TC-2 (CI misst), erledigt mit GU-3:** Werkzeuge aus TCS-3 in `ci.yml`, Bericht im Job, kein Abbruch. Fertig, wenn jeder Lauf
  die Zahlen zeigt und die Ablage des Vergleichswerts entschieden ist.
- **TC-3 (Pflicht), erledigt mit GU-3:** Ratsche und Diff-Regel als Pflichtprüfung, Ausnahmeliste mit Gründen, Regel in
  `docs/entwicklung/mitmachen.md` und `pr`-Skill; `CLAUDE.md` nur auf Wort des Besitzers. Fertig, wenn ein
  Pull Request mit sinkender Abdeckung abgelehnt wird (Probe).
- **TC-4 (Lücken schließen):** je Modul Tests nachziehen, größte Lücken zuerst, Sicherheitsrelevantes vor
  allem anderen. Mehrere Pull Requests, keine neue Funktion darin.
- **TC-5 (Windows), entfallen (gesamt.md):** nach dem Umbau auf `dotnet test` messen und in die Pflicht aufnehmen; bis dahin die
  Ausnahme als Todo in `TODO.md`.

## Umsetzung (GU-3, Pull Request #189)

Ersetzt TC-1 bis TC-3. Alles Technische steht in `tools/ci/abdeckung.py` (Aufruf, Tests in `tools/test_abdeckung.py`) und
in `tools/ci/abdeckung.json` (Ausnahmen mit Grund); die Regeln für Mitwirkende stehen in
[Mitmachen](../../docs/entwicklung/mitmachen.md#abdeckung).

- **Messung:** Linux und Werkzeuge mit coverage.py 7.18.0 (Prüfsummen in `tools/ci/requirements-abdeckung.txt`), Android mit
  Kover 0.9.11 (Unit-Tests von `:core` und `:app`), iPhone-Kern und Mac mit `swift test --enable-code-coverage` und
  `llvm-cov export` im Job „Swift (Linux)“, Windows mit coverlet 10.1.1 (`dotnet test`, Zeichnen und Logik auf dem
  Runner). Jeder Job übersetzt seinen Bericht in eine kleine JSON-Datei (je Quelldatei gedeckte und offene Zeilen); der Job
  „Abdeckung“ fasst zusammen, schreibt die Zahlen je Modul in den Job-Bericht und prüft. „Modul“ ist eine Quelldatei.
- **Ablage des Vergleichswerts (TC-2):** Artefakt `abdeckung-zahlen` (nur Zahlen je Datei) des letzten Push-Laufs auf `main`,
  90 Tage aufgehoben. Eine Datei im Repository würde jeder Pull Request ändern und mit jedem anderen in Konflikt geraten. Dafür
  laufen nach einem Merge auf `main` auch Linux, Windows, Android, Swift (Linux) und Versionen, nicht nur die Apple-Jobs. Fehlt
  der Vergleichswert (erster Lauf, abgelaufen), entfällt nur die Ratsche.
- **Pflicht (TC-3):** im Pull Request auf `main` Teil der Prüfung **CI**: Ratsche je Modul (Messrauschen unter 0,05
  Prozentpunkten zählt nicht), 90 % der neuen und geänderten Zeilen je Plattform (Zeilen, die kein Werkzeug als ausführbar
  zählt – Kommentare, Leerzeilen –, zählen nicht), jede Quelldatei gemessen oder mit Grund ausgenommen, keine Marken im
  Quelltext, die Code stillschweigend aus der Messung nehmen. Die Pflicht ist in den bestehenden Prüfungen „CI“ aufgegangen;
  am Branch-Schutz ändert sich nichts.
- **Nicht gemessen** (mit Grund in der Ausnahmeliste): Tk-Einstellungsfenster (Linux), die WinForms-Oberfläche
  (`WidgetForm`, `SettingsForm`, `App`, `Program`, `About`; Painter, Layout und Logik bleiben in der Messung, Entscheidung der
  Regie nach GU-3: wie bei den anderen Plattformen, sonst blockierte die 90-%-Regel jede Änderung an WinForms-Code und die
  Plattformen maßen ungleich), Hilfsskripte, der Mock-Server als
  eigener Prozess und die Android-Klassen, die nur die Geräte-Tests des Emulators ausführen (je Android-Version eine eigene
  Instrumentierung, zu teuer für die Pflichtprüfung; darunter `Crypto.kt`, nur noch die Aufrufe des Android-Keystores – die
  Entscheidungen des Passwortspeichers stehen seit GU-11 in `PasswordBox.kt`, laufen auf der JVM und sind bei 100 % der Zeilen und Zweige); `ios/App`, `ios/Widgets` und die AppKit-Dateien
  des Mac, die erst die Apple-Jobs nach dem Merge übersetzen. Unterprozesse misst coverage.py hier nicht. Verzweigungen
  (Zweigabdeckung) zählt die Pflicht noch nicht, nur Zeilen.
- **Probe vor dem ersten Merge:** Vor dem ersten Merge gibt es noch keinen Vergleichswert von `main`; die Ablehnung durch Ratsche
  und Regel für neuen Code wird mit Probe-Pull-Requests gezeigt, deren Vergleichswert aus diesem Pull Request stammt (Links im
  Pull Request #189).

### Messwerte (TC-1)

Stand nach GU-11 (Lauf des Pull Requests #197; Zeilen je Modul; je Plattform die Summe der gemessenen Dateien, ohne die
Ausnahmen). Vorher war es der Stand des Laufs auf `main` am 2026-12-15 (Pull Request #189 mit GU-3):

| Plattform | vorher (main, Lauf 49486907862) | nachher (GU-11, Pull Request #197) | Dateien unter 95 % |
|---|---:|---:|---|
| Android (Kotlin) | 94,3 % (1933) | 97,0 % (1965) | Themes.kt |
| iPhone-Kern (Swift) | 93,8 % (3809) | 98,2 % (3833) | – |
| Linux (Python) | 90,7 % (4270) | 96,4 % (4270) | stundenplan.py, widgets.py |
| Mac (Swift) | 97,1 % (478) | 97,7 % (478) | Autostart.swift |
| Werkzeuge (Python) | 89,9 % (1992) | 92,4 % (2475) | bilder_holen.py, eigener_xvfb.py, ios_fotos.py, lint_pruefen.py, gemeinsam_texte.py, pr_warten.py, website_bilder.py |
| Windows (C#) | 96,6 % (3631) | 98,0 % (3650) | AboutInfo.cs |

Die Zielwerte nach TCS-2 sind erreicht (Oberflächen: über die Ausnahmeliste mit Grund (GU-3)): Regeln und Daten liegen bei allen Plattformen über 95 % (Linux `untis.py`, `abruf.py`,
`schluessel.py`, `texte.py` 100 %; Android `Fetch.kt` 99,5 %; iPhone-Kern alle Dateien über 95 %; Windows alles außer
`AboutInfo.cs` über 95 %); Sicherheitsrelevantes steht in der Liste `sicherheit` (100 % der Zeilen, Pflicht), Oberflächen und
Systemanbindung liegen bei 63–90 % (Android `Themes.kt` 63 %, Linux `stundenplan.py` 84 % und `widgets.py` 89 %, Windows
`AboutInfo.cs` 93 % mit dem Start des Browsers, Mac `Autostart.swift` 91 % mit den Vorgaben des Bibliotheksordners). Die
Werkzeuge (Python) gehören zu keiner Art in TCS-2: Das Skript von GU-11 hat `gemeinsam.py` aus der Ausnahmeliste geholt (99 %); sieben
Hilfsskripte der CI liegen noch unter 95 % (`pr_warten.py` 75 %, `website_bilder.py` 59 %, `ios_fotos.py` 56 %), ein Wunsch, kein Ziel.

| Plattform | Modul | Zeilen | Abdeckung |
|---|---|---:|---:|
| **Android (Kotlin)** | **gesamt** | **1965** | **97,0 %** |
| Android (Kotlin) | `android/app/src/main/java/de/stundenplanwidget/app/Config.kt` | 23 | 100,0 % |
| Android (Kotlin) | `android/app/src/main/java/de/stundenplanwidget/app/SessionLock.kt` | 8 | 100,0 % |
| Android (Kotlin) | `android/app/src/main/java/de/stundenplanwidget/app/Themes.kt` | 84 | 63,1 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/CacheJson.kt` | 74 | 100,0 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Diagnose.kt` | 96 | 97,9 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/ErrorReport.kt` | 15 | 100,0 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/ExactJson.kt` | 62 | 96,8 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Feste.kt` | 135 | 97,0 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Fetch.kt` | 210 | 99,5 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Http.kt` | 85 | 97,6 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Links.kt` | 15 | 100,0 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Model.kt` | 110 | 100,0 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Parse.kt` | 140 | 97,9 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/PasswordBox.kt` | 9 | 100,0 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Present.kt` | 357 | 98,0 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Refresh.kt` | 13 | 100,0 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Rules.kt` | 293 | 98,6 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Section.kt` | 9 | 100,0 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Session.kt` | 121 | 97,5 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Texte.kt` | 92 | 100,0 % |
| Android (Kotlin) | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Tls.kt` | 14 | 100,0 % |
| **iPhone-Kern (Swift)** | **gesamt** | **3833** | **98,2 %** |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Account.swift` | 27 | 96,3 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/AccountForm.swift` | 73 | 97,3 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/AppInfo.swift` | 35 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/ConfigStore.swift` | 124 | 98,4 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Day.swift` | 83 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Demo.swift` | 72 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Diagnose.swift` | 333 | 97,9 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/EntryTimes.swift` | 21 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Feste.swift` | 188 | 98,9 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/JSON.swift` | 235 | 99,1 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Lock.swift` | 152 | 97,4 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Model.swift` | 105 | 98,1 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/NextLesson.swift` | 120 | 99,2 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Parse.swift` | 188 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Present.swift` | 447 | 99,6 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/PrivateFiles.swift` | 57 | 96,5 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Refresher.swift` | 152 | 98,7 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Rules.swift` | 330 | 96,4 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/SafeFile.swift` | 33 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Secrets.swift` | 55 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Sessions.swift` | 44 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Settings.swift` | 36 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Texte.swift` | 297 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Tokens.swift` | 34 | 100,0 % |
| iPhone-Kern (Swift) | `ios/Core/Sources/StundenplanCore/Untis.swift` | 592 | 95,3 % |
| **Linux (Python)** | **gesamt** | **4270** | **96,4 %** |
| Linux (Python) | `linux/abruf.py` | 108 | 100,0 % |
| Linux (Python) | `linux/bildschirm.py` | 67 | 100,0 % |
| Linux (Python) | `linux/conky.py` | 668 | 96,9 % |
| Linux (Python) | `linux/diagnose.py` | 81 | 100,0 % |
| Linux (Python) | `linux/feste.py` | 144 | 100,0 % |
| Linux (Python) | `linux/konfig.py` | 275 | 99,3 % |
| Linux (Python) | `linux/schluessel.py` | 166 | 100,0 % |
| Linux (Python) | `linux/stundenplan.py` | 429 | 84,4 % |
| Linux (Python) | `linux/texte.py` | 596 | 100,0 % |
| Linux (Python) | `linux/untis.py` | 1149 | 100,0 % |
| Linux (Python) | `linux/widgets.py` | 587 | 89,4 % |
| **Mac (Swift)** | **gesamt** | **478** | **97,7 %** |
| Mac (Swift) | `mac/Sources/StundenplanMac/Arrangement.swift` | 65 | 100,0 % |
| Mac (Swift) | `mac/Sources/StundenplanMac/Autostart.swift` | 33 | 90,9 % |
| Mac (Swift) | `mac/Sources/StundenplanMac/Board.swift` | 102 | 96,1 % |
| Mac (Swift) | `mac/Sources/StundenplanMac/DemoMode.swift` | 12 | 100,0 % |
| Mac (Swift) | `mac/Sources/StundenplanMac/Groesse.swift` | 30 | 100,0 % |
| Mac (Swift) | `mac/Sources/StundenplanMac/Monitors.swift` | 78 | 98,7 % |
| Mac (Swift) | `mac/Sources/StundenplanMac/Placement.swift` | 47 | 100,0 % |
| Mac (Swift) | `mac/Sources/StundenplanMac/StartFehler.swift` | 3 | 100,0 % |
| Mac (Swift) | `mac/Sources/StundenplanMac/Store.swift` | 108 | 97,2 % |
| **Werkzeuge (Python)** | **gesamt** | **2475** | **92,4 %** |
| Werkzeuge (Python) | `tools/ci/abdeckung.py` | 342 | 99,4 % |
| Werkzeuge (Python) | `tools/ci/bilder_holen.py` | 80 | 86,2 % |
| Werkzeuge (Python) | `tools/ci/eigener_xvfb.py` | 41 | 87,8 % |
| Werkzeuge (Python) | `tools/ci/instrument_pruefen.py` | 103 | 98,1 % |
| Werkzeuge (Python) | `tools/ci/ios_fotos.py` | 36 | 55,6 % |
| Werkzeuge (Python) | `tools/ci/lint_pruefen.py` | 31 | 87,1 % |
| Werkzeuge (Python) | `tools/ci/sperrbildschirm_pruefen.py` | 109 | 99,1 % |
| Werkzeuge (Python) | `tools/ci/store_einreichen.py` | 69 | 98,6 % |
| Werkzeuge (Python) | `tools/ci_betroffen.py` | 86 | 98,8 % |
| Werkzeuge (Python) | `tools/gemeinsam.py` | 366 | 99,2 % |
| Werkzeuge (Python) | `tools/gemeinsam_texte.py` | 566 | 92,6 % |
| Werkzeuge (Python) | `tools/pr_warten.py` | 142 | 75,4 % |
| Werkzeuge (Python) | `tools/versionen.py` | 375 | 96,5 % |
| Werkzeuge (Python) | `tools/website_bilder.py` | 129 | 58,9 % |
| **Windows (C#)** | **gesamt** | **3650** | **98,0 %** |
| Windows (C#) | `windows/src/AboutInfo.cs` | 44 | 93,2 % |
| Windows (C#) | `windows/src/Cache.cs` | 19 | 100,0 % |
| Windows (C#) | `windows/src/Config.cs` | 261 | 95,0 % |
| Windows (C#) | `windows/src/Diagnose.cs` | 187 | 100,0 % |
| Windows (C#) | `windows/src/Feste.cs` | 150 | 99,3 % |
| Windows (C#) | `windows/src/Fetch.cs` | 78 | 97,4 % |
| Windows (C#) | `windows/src/Karten.cs` | 230 | 99,6 % |
| Windows (C#) | `windows/src/KartenBild.cs` | 49 | 100,0 % |
| Windows (C#) | `windows/src/KartenDienst.cs` | 62 | 100,0 % |
| Windows (C#) | `windows/src/Layout.cs` | 89 | 100,0 % |
| Windows (C#) | `windows/src/Logic.cs` | 489 | 98,8 % |
| Windows (C#) | `windows/src/Model.cs` | 281 | 96,1 % |
| Windows (C#) | `windows/src/Painter.cs` | 417 | 97,4 % |
| Windows (C#) | `windows/src/Palette.cs` | 35 | 100,0 % |
| Windows (C#) | `windows/src/Parse.cs` | 147 | 100,0 % |
| Windows (C#) | `windows/src/Present.cs` | 345 | 98,6 % |
| Windows (C#) | `windows/src/RawJson.cs` | 89 | 100,0 % |
| Windows (C#) | `windows/src/Refresh.cs` | 11 | 100,0 % |
| Windows (C#) | `windows/src/Secrets.cs` | 17 | 100,0 % |
| Windows (C#) | `windows/src/SessionLock.cs` | 10 | 100,0 % |
| Windows (C#) | `windows/src/Texte.cs` | 90 | 100,0 % |
| Windows (C#) | `windows/src/UntisApi.cs` | 296 | 97,3 % |
| Windows (C#) | `windows/src/UntisSession.cs` | 254 | 95,3 % |

### Lücken aus RFB-45

Gegen die Tests geprüft (Schalter des Mocks in den Tests, Zeilen aus der Messung): **geschlossen** sind auf Linux, Android,
iPhone-Kern und Windows der Rückfall der Hausübungen (`homeworkRest`), die Neuanmeldung nach 401, der kürzere Zeitraum bei
-7004 und -8507, `getClassregEvents` und der Rückfall des Klassenbuchs (`classregWeb`, `classreg`), eine ausfallende
Mitteilungsquelle (`messagesRest`, `news`), Einträge mit `deleted` (`examsDeleted`), kaputte Antworten, leere Namen
(`namenLeer`), ungültige Daten (`ungueltigesDatum`) und der Jahreswechsel und die Ramadan-Termine (`gemeinsam/faelle/`, alle
Plattformen). Unter Linux sind `homework_view`, `exams_view` und `day_label` vollständig gedeckt. Mit GU-11 geschlossen: Linux
`untis.py` 100 %, Android `Fetch.kt` 99,5 %, iPhone-Kern `Untis.swift` 95 %, Windows `UntisApi.cs` 97 %. Der Mac teilt den Kern mit
dem iPhone und hat keine eigenen Abrufpfade. Nachgeprüft (Stichprobe Linux, Android, iPhone-Kern: Rückfall der Hausübungen bei
400/403/404/405 und ohne Rückfall bei 5xx, Neuanmeldung nach 401 genau einmal je Sitzung, kürzerer Zeitraum bei -7004 und
-8507 bis null, `getClassregEvents` ohne Element, `namenLeer`, `examsDeleted`): Jeder dieser Fälle prüft eine Behauptung
(Fehlerliste leer oder mit festem Text, Zahl der Einträge, Reihenfolge der Aufrufe im Protokoll des Mocks), keiner ruft nur auf.

## Entscheidungen

Entschieden am 2026-12-14 (GUE-4 in [gesamt.md](gesamt.md)): TCE-1 Ratsche und Diff-Abdeckung, TCE-3 90 %, TCE-4 Windows von
Anfang an dabei, TCE-2 Zielwerte wie in TCS-2 (Annahme). Die Fragen vom 2026-12-11 zur Erinnerung:

- **TCE-1 (Form der Pflicht):** Ratsche und Diff-Abdeckung (Empfehlung) oder feste Stufen 80/90/100 %?
- **TCE-2 (Zielwerte):** Die Werte aus TCS-2 übernehmen oder andere? Ist 100 % bei Regeln und Sicherheit
  gewollt?
- **TCE-3 (Diff-Grenze):** 90 % für neuen Code (Empfehlung), 80 % oder 100 %?
- **TCE-4 (Windows):** bis zum Umbau ausgenommen (Empfehlung) oder sofort mit einem Fremdwerkzeug gemessen?

## Offen

- Zweigabdeckung für Sicherheitsrelevantes (Ziel 100 % der Zweige): erreicht ist sie je Datei (Linux `schluessel.py`, Kotlin
  `PasswordBox.kt` mit 8 von 8 Zweigen, Swift `KeychainLogic`, Windows `Secrets.cs`), die Pflicht zählt aber Zeilen: 100 % der Zeilen
  für die Dateien der Liste `sicherheit`. Eine Pflicht für Zweige bräuchte je Plattform eine Auswertung der Zweige im Bericht
  (`abdeckung.py` liest bisher nur Zeilen); sie ist nicht gebaut.
- Ob die Bildtests und die gemeinsamen Fälle (`gemeinsam/faelle`) in die Abdeckung der Plattformen einfließen
  oder getrennt geführt werden.
