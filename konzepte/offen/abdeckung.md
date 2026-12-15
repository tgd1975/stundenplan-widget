# Testabdeckung als Pflicht

Stand 2026-12-15, **in Umsetzung** (GU-3, Pull Request #189): Gemessen wird in der CI, die Pflicht gilt. Entschieden
am 2026-12-14 (GUE-4 in [gesamt.md](gesamt.md)): Ratsche und 90 % für neuen Code, Zielwerte nach TCS-2, Windows von
Anfang an dabei (TC-5 und TCE-4 entfallen). Offen ist nur GU-11 (Lücken schließen).

**Reihenfolge, Zuschnitt der Schritte und die Entscheidungen vom 2026-12-14 stehen in [gesamt.md](gesamt.md)** (Gesamtumsetzung); dieses Konzept bleibt als Begründung stehen.

Das Projekt verlässt die Beta. Die Funktion soll durch Tests festgezurrt werden, und die Abdeckung soll
Pflicht werden. Gemessen wird sie bisher nirgends.

## Vorgaben des Besitzers

> „ich würde die testcoverage als pflicht aufnehmen ... jetzt wo wir beta langsam hinter uns lassen werden
> ... (android und linux ist schon sehr gut) ... da sollten wir die funktionialität auch durch mehr tests
> festzurren. schrittweise 80%, 90%, 100%? oder gleich auf 100%?“ (2026-12-11)

## Befund

- **TCB-1 (keine Messung):** Weder `.github/workflows/` (`ci.yml`, `bilder.yml`, `android-emulator.yml`,
  `pages.yml`, `release.yml`) noch die Build-Dateien enthalten ein Werkzeug für Abdeckung. „Sehr gut“ bei
  Android und Linux ist ein Eindruck, keine Zahl.
- **TCB-2 (Zählung nach Quelltext, Stand 2026-12-11):** Python 550 (`linux/` 339, `tools/` 211), Swift 290
  (iPhone-Kern 238, Mac 52), Kotlin 229 (`@Test`), Windows ca. 590 `Check(…)`-Aufrufe. Die Windows-Zahl ist
  nicht vergleichbar: eigenes Testprogramm (`windows/tests/Test.cs`) ohne Framework, Prüfstellen statt Fälle.
- **TCB-3 (bekannte Lücken):** Das Review (`konzepte/erledigt/review.md`, RFB-45) fand Abrufpfade, die auf
  keiner Plattform getestet waren: Rückfall der Hausübungen bei 400/403/404/405, Neuanmeldung nach 401,
  kürzerer Zeitraum bei -7004/-8507, `getClassregEvents` (weitere Fälle in RFB-45); teils kann der Mock sie nicht abbilden. Ob
  RF-2 und RF-5 alle geschlossen haben, ist nicht geprüft.
- **TCB-4 (Windows ohne Werkzeug):** Windows kompiliert mit `csc.exe` (.NET Framework 4.x, `build.cmd`) und hat
  kein `dotnet test`; ein Messwerkzeug gibt es dafür nicht ohne Umbau.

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
| Sicherheitsrelevantes (Schlüsselspeicher, nur HTTPS, Rückfälle) | 100 % der Entscheidungszweige |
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

- **TC-1 (Messen):** einmal lokal je Plattform messen, Zahlen je Modul in dieses Konzept eintragen. Fertig,
  wenn eine Tabelle „Modul – Abdeckung“ für Linux, Android, iPhone-Kern und Mac hier steht und die Lücken
  aus RFB-45 geprüft sind. Nichts ändert sich in der CI.
- **TC-2 (CI misst):** Werkzeuge aus TCS-3 in `ci.yml`, Bericht im Job, kein Abbruch. Fertig, wenn jeder Lauf
  die Zahlen zeigt und die Ablage des Vergleichswerts entschieden ist.
- **TC-3 (Pflicht):** Ratsche und Diff-Regel als Pflichtprüfung, Ausnahmeliste mit Gründen, Regel in
  `docs/entwicklung/mitmachen.md` und `pr`-Skill; `CLAUDE.md` nur auf Wort des Besitzers. Fertig, wenn ein
  Pull Request mit sinkender Abdeckung abgelehnt wird (Probe).
- **TC-4 (Lücken schließen):** je Modul Tests nachziehen, größte Lücken zuerst, Sicherheitsrelevantes vor
  allem anderen. Mehrere Pull Requests, keine neue Funktion darin.
- **TC-5 (Windows):** nach dem Umbau auf `dotnet test` messen und in die Pflicht aufnehmen; bis dahin die
  Ausnahme als Todo in `TODO.md`.

## Entscheidungen

Noch keine. Fragen an den Besitzer (2026-12-11, offen):

- **TCE-1 (Form der Pflicht):** Ratsche und Diff-Abdeckung (Empfehlung) oder feste Stufen 80/90/100 %?
- **TCE-2 (Zielwerte):** Die Werte aus TCS-2 übernehmen oder andere? Ist 100 % bei Regeln und Sicherheit
  gewollt?
- **TCE-3 (Diff-Grenze):** 90 % für neuen Code (Empfehlung), 80 % oder 100 %?
- **TCE-4 (Windows):** bis zum Umbau ausgenommen (Empfehlung) oder sofort mit einem Fremdwerkzeug gemessen?

## Offen

- Messwerte aus TC-1; erst mit ihnen sind die Zielwerte sinnvoll.
- Ablage des Vergleichswerts für die Ratsche (Datei im Repository gegen Artefakt von `main`).
- Ob die Bildtests und die gemeinsamen Fälle (`gemeinsam/faelle`) in die Abdeckung der Plattformen einfließen
  oder getrennt geführt werden.
