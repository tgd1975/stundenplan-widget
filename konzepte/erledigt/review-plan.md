# Parallelisierungsplan zum Review (RF-1 bis RF-10)

Stand 2026-12-08, **umgesetzt** – Plan der Regie zur Umsetzung von [review.md](review.md), auf Wunsch des Besitzers
(„kannst du deine arbeit mehr parallelisieren?“). Er ändert keine Entscheidung des Konzepts, nur die
Reihenfolge und den Schnitt der Pull Requests. Grundlage: Dateigrößen und Fundstellen auf `main`
(12bb2ac).

## Kernaussage

RF-2 (Abruf robust) und RF-3 (Sitzung, Speichern, Sicherheit) ändern fast alle Code- und Testdateien
aller Plattformen. Für diese Dateien ist **der Merge von RF-3 das Tor**. Vorher geht nur, was neue
Dateien oder Werkzeuge anlegt. Danach zerfällt der Rest in **vier unabhängige Ketten, eine je
Plattform** (Linux, Android, Apple, Windows).

## Abhängigkeiten auf Datei-Ebene

| Schritt | Dateien (Zeilen) | hart nach | weich nach |
| --- | --- | --- | --- |
| RF-5 (gemeinsame Testfälle) | neu `gemeinsam/`, `tools/gemeinsam.py`; geändert `mock_untis.py` (fiktiv.json), `ci_betroffen.py`, `ci.yml`, kopierte Regeltests in `test_stundenplan.py` (2233), `RulesTest`/`FesteTest`/`MockDaten.kt`, `app/build.gradle` (RFB-41), `WidgetRenderer.kt`, Swift-Tests, `windows/tests/Test.cs` (1659) | RF-2 (Erwartungen aus `untis.py`); Plattform-Tests erst nach RF-3 | Gerüst und Linux-Fälle sofort |
| RF-6 (Texte) | neu `texte.json`, Erzeuger, `linux/texte.py`, `Texte.kt/.swift/.cs`, `texte.xml`; Texte in jeder Oberfläche (`stundenplan.py` 2239, `einstellungen.py` 1147, `Present.kt` 475, `Present.swift` 527, `SettingsView` 704, `WidgetForm.cs` 1159, `Untis.cs` 1090 …), `install.sh`, `ci.yml:131` | RF-5 (nur `tools/gemeinsam.py`, Fälle HTML/Entfall) | Bestandsaufnahme und Erzeuger sofort |
| RF-7 (Linux entflechten) | nur `linux/` | RF-3, RF-5, RF-6 Linux (dieselben Zeilen) | – |
| RF-8 (Android entflechten) | ganz `android/` | RF-3, RF-5 Android | RF-6 Android (nur Reihenfolge) |
| RF-9 (Windows entflechten) | `windows/src`, Tests, `ci.yml` (Testbau, Bitmaps) | RF-3, RF-5 Windows | `Painter` verschieben schon vor RF-6 |
| RF-10 (Apple-Schicht, mit TD-20) | `ios/Core`, `ios/Shared`, `ios/App`, `mac/` | RF-3, RF-6 Apple | – |

Die Spalte „nach“ im Konzept ist gröber: hart ist überall „RF-3 auf derselben Plattform“ und „RF-5 als
Sicherheitsnetz vor dem Umbau“; „RF-6 vor RF-7 bis RF-10“ ist nur bei Linux inhaltlich zwingend, weil
die Texte der Referenz von dort kommen.

## Schnitte

- **RF-5 = Gerüst G1 + drei Leser.** G1 legt `gemeinsam/` und `tools/gemeinsam.py` an, dazu den
  Linux-Leser als neue Datei `linux/test_gemeinsam.py`, `ci_betroffen.py` (`gemeinsam/` betrifft alle)
  und `ci.yml` (`--pruefen`). `diagnose.json` und `webuntis/` werden zuerst **kopiert**, nicht
  verschoben – so ändert G1 keine Testdatei einer Plattform. Die alten Kopien löscht der letzte Pull
  Request von Welle 2. Dann je ein Leser für Android (A5), Apple (S5) und Windows (W5).
- **RF-6 = Gerüst G2 + vier Umstellungen.** G2: `texte.json` mit der Bestandsaufnahme aller fünf
  Plattformen, Erzeuger, `--pruefen`, die ganze Doku (Regel für neue Texte, Skill `alle-plattformen`);
  kein Plattform-Code. Zwei Regeln halten die Umstellungen konfliktfrei:
  - Der Erzeuger schreibt nur Zieldateien, die es schon gibt; die Suche nach kopierten Texten prüft
    nur Plattformen mit erzeugter Datei. Jede Umstellung legt ihre Datei selbst an.
  - Umstellungen ändern `texte.json` nicht. Fehlt ein gemeinsamer Text, meldet der Umsetzer ihn der
    Regie; sie sammelt Nachträge in einem eigenen Pull Request.
- **Windows zieht vor:** `Painter` verschieben und alle Widget-Arten hell und dunkel in Bitmaps
  zeichnen geht in W5 – reiner Umbau, Sicherheitsnetz für die Entfall-Änderung (RFE-3). Bei Linux und
  Android lohnt das Vorziehen nicht (Konflikte mit RF-6).

**Preis:** etwa 15 statt 6 Pull Requests. CI kostet kaum mehr, weil jeder Teil nur seine Plattform
trifft; mehr Prüfrunden; die Apple-Jobs laufen nach den Merges dreimal.

**Grundsatz 2** (Verhalten im selben Pull Request auf allen Plattformen) wird nur bei den beiden
Hinweisen aus RFE-2 formal gebrochen: die Referenz ändert sich in L6, die anderen ziehen in A6, S6
und W6 nach. Entfall (RFB-29), HTML (RFB-30) und Intervall am Mac (RFB-28) gleichen andere
Plattformen an Linux an – „Nachziehen“ nach CLAUDE.md. Bedingung: Zeilen „Nachziehen“ schon mit G2,
und **kein Release, bevor Welle 3 fertig ist**. Grundsatz 7 (Apple gebündelt) gilt für die
Auslieferung und bleibt gewahrt.

## Wellen

| Welle | Auftrag | Inhalt | Start, Push, Merge |
| --- | --- | --- | --- |
| 0 | RF-1, RF-4, RF-2, RF-3 | wie im Konzept | laufen; Merge RF-1 → RF-4 → RF-2 → RF-3 |
| 1 | G1 (gemeinsam-Gerüst) | RF-5 ohne Plattform-Leser | sofort; Push nach Merge von RF-2 und RF-4 |
| 1 | G2 (Texte-Gerüst) | RF-6 ohne Plattform-Code; Texte aus RF-2/RF-3 nach deren Merge nachtragen | sofort; Push nach Merge von G1, spätestens nach RF-3 |
| 2 | L6 (Linux-Texte) | `linux/texte.py`, Linux umgestellt, Hinweise RFE-2, kopierte Regeltests weg; danach `linux-lokal` | nach RF-3, G1, G2; Merge als Erster der Welle |
| 2 | A5 (Android-Leser) | srcDir, Regeltests weg, Decor per Gradle (RFB-41), HTML (RFB-30) | nach RF-3 und G1, parallel |
| 2 | S5 (Apple-Leser) | Kern- und Mac-Tests auf `gemeinsam/`, HTML (RFB-30) | nach RF-3 und G1, parallel |
| 2 | W5 (Windows-Netz) | `Test.cs` auf `gemeinsam/`, `Painter` verschieben, Bitmaps in der CI | nach RF-3 und G1, parallel; Merge als Letzter, löscht die alten Kopien |
| 3 | RF-7 | Linux entflechten | nach L6 |
| 3 | A6 (Android-Texte) | `Texte.kt`, `texte.xml`, Entfall | nach A5 |
| 3 | S6 (Apple-Texte) | `Texte.swift`, Verb und Intervall am Mac, Entfall, Test gegen `tokens.json` | nach S5 |
| 3 | W6 (Windows-Texte) | `Texte.cs`, Entfall, Test gegen `tokens.json` | nach W5 |
| 4 | RF-8 | Android: Modul `:core`, `Session.kt` teilen, RFB-22/23/40/46 | nach A6 |
| 4 | RF-9 | Windows: `Present`, `Refresh`, Tests; RFB-24 erst mit TD-49 | nach W6 |
| 4 | RF-10 + TD-20 | Apple-Schicht; vor dem Merge `workflow_dispatch` auf dem Branch | nach S6 |

Regeln für die Regie in diesem Plan:

- `TODO.md` ändern die Teil-Pull-Requests nicht; die Zeile eines Schritts hakt der letzte Teil ab
  (RF-5 mit W5, RF-6 mit dem letzten aus Welle 3). Abweichung von Skill `regie` §3.4, weil sonst jeder
  parallele Teil an `TODO.md` kollidiert.
- `plattform-abgleich` mit „alles“ am Ende von Welle 3.
- Wer dieselben Dateien wie ein älterer offener Pull Request ändert, pusht erst nach dessen Merge
  (nach Merge von `origin/main`).

**Kritischer Pfad:** RF-2 → RF-3 (≈ 4 Tage) → S5 → S6 → RF-10 mit TD-20 (dazu Wartezeit auf die
macOS-Runner), zusammen ≈ 10 bis 11 Arbeitstage. Die Ketten Android ≈ 9, Windows ≈ 8,5, Linux ≈ 8.
Zum Vergleich: Konzept-Tabelle mit RF-7 bis RF-10 nebeneinander ≈ 14, rein nacheinander ≈ 21.

## Risiken

| Risiko | Gegenmaßnahme |
| --- | --- |
| RF-3 ist groß und das Tor; verzögert es sich, steht Welle 2. | Welle 2 erst nach dem Merge von RF-3 beauftragen; G1 und G2 ohne Dateien von RF-3 halten. Überschneidet sich G1 in `ci.yml` mit RF-3, wandert dieser Teil in L6. |
| `texte.json` als versteckte gemeinsame Datei: Lücken in der Bestandsaufnahme zwingen die Umstellungen hintereinander. | G2 nimmt alle fünf Plattformen auf und gleicht nach RF-3 ab; Umstellungen ergänzen nur Texte ihrer eigenen Plattform; gemeinsame Nachträge sammelt die Regie. |
| Gemeinsame Fälle decken Drift auf (Advent, Ramadan ±2, `pick_day`, HTML); ist dabei Linux falsch, müsste ein Plattform-Teil die Referenz ändern. | In Leser-Teilen an Linux angleichen. Ist Linux belegt falsch: Fall als „bekannt abweichend“ markieren, Fix in der Referenz über L6 oder RF-7; nach L6 und RF-7 jeweils `linux-lokal`. |

## Nachtrag 2026-12-08: weniger Pull Requests

Der Besitzer: „vergiss nicht, dass ci zeitlich nicht gratis ist ... vor allem mac und iphone können
mehr als eine stunde verzögerung durch warten bedeuten ... also versuch bitte die prs nach main zu
minimieren“. Die macOS-Jobs laufen nach jedem Merge, der `.github/workflows/`, `tools/ci_betroffen.py`,
`tools/mock_untis.py`, `android/app/src/test/resources/`, `ios/` oder `mac/` ändert. Deshalb gilt statt
der Wellen oben:

| Pull Request | Inhalt | macOS nach dem Merge |
| --- | --- | --- |
| #113 | RF-1 (Testgrundlage) | ja |
| Sammel-PR | RF-2, RF-3, RF-4, G1 (gemeinsam-Gerüst), G2 (Texte-Gerüst) – parallel lokal umgesetzt, gebündelt zusammengeführt; dazu die CI-Haken für die Plattform-PRs | ja |
| Linux | L6 + RF-7 | nein |
| Android | A5 + A6 + RF-8 | nein |
| Windows | W5 + W6 + RF-9 (RFB-24 erst mit TD-49) | nein |
| Apple | S5 + S6 + RF-10 + TD-20; löscht die alten Kopien unter `android/app/src/test/resources/` | ja, dazu vorher einmal `workflow_dispatch` auf dem Branch |

Die vier Plattform-PRs laufen nebeneinander und ändern keine der Dateien, die macOS auslösen, und
`gemeinsam/texte.json` nicht (fehlende gemeinsame Texte sammelt die Regie). Die CI-Haken dafür
(Linux-Tests über `discover`, Windows über `windows/tests/ci.cmd` mit Bilder-Artefakt) kommen mit dem
Sammel-PR. Kein Release, bevor die vier Plattform-PRs gemergt sind.

Entscheidungen zu den Texten (Besitzer 2026-12-08, Formular): Linux-Wortlaut überall, wo eine Plattform
abweicht (Plattformwörter wie Tippen/Klicken bleiben); Texte ohne Linux-Fassung: die Mehrheit der
Plattformen gilt, bei Gleichstand Android; App-Name bleibt („Stundenplan-Widget“ auf der Info-Seite,
„Stundenplan“ kurz); die Widget-Art heißt überall „Sammel“. Wortlaut der neuen Meldungen aus RF-3 wie
vorgeschlagen bestätigt.
