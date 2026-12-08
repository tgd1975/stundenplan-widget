# CI: nur laufen lassen, was betroffen ist

Stand 2026-12-08, **umgesetzt** am 2026-12-07 ([Ergebnis](#ergebnis-der-umsetzung-2026-12-07)). Baut auf dem Pull Request 1 (PR-Pflicht, Release nach jedem Merge) auf.

## Ausgangslage

| Frage | Stand |
|---|---|
| Bricht ein neuer Push den laufenden Lauf desselben PR ab? | Ja, schon heute: `concurrency` mit `cancel-in-progress: true` in `ci.yml` und `android-emulator.yml`, je Branch bzw. PR. |
| Läuft ein PR doppelt (Push und Pull Request)? | Auf `main` heute ja; PR 1 stellt `ci.yml` auf `pull_request` um, dann nicht mehr. |
| Läuft der Emulator nur bei Android-Änderungen? | Ja (Pfadfilter, in PR 1 als Job „Android betroffen?“). |
| Laufen Linux, Windows, Android-Build, Doku und iPhone nur, wenn betroffen? | Nein, immer alle. Das ist die Lücke. |

Gemessene Laufzeiten pro Push (Läufe vom 2026-12-07):

| Job | Runner | Dauer |
|---|---|---|
| Linux (Python 3.10 und 3.13) | Ubuntu | 2 × 10 s |
| Dokumentation | Ubuntu | 15 s |
| Windows | Windows | 25 s |
| Android (Build, Tests, Lint) | Ubuntu | 1 min 45 s |
| Emulator (Android 8.0, 11, 15) | Ubuntu | 3 × 3 min |
| iPhone (Branch `feat/iphone`) | macOS | 12 min |

Ziel ist, keine Rechenzeit zu verschwenden: Ein Job, dessen Plattform der PR nicht ändert, kann
nichts finden und soll nicht laufen. Ein PR nur für Windows oder nur für die Doku verbraucht heute
1 min 45 s Runner-Zeit für den Android-Build und nach dem Merge von `feat/iphone` 12 min auf einem
macOS-Runner für den iPhone-Job. Danach verbraucht er nur noch die Jobs seines Bereichs (unter
1 min).

## Lösung

### 1. Abbrechen

Bleibt, wie es ist. Der Release-Lauf auf `main` wird weiterhin nie abgebrochen.

### 2. Eine Tabelle sagt, welcher Bereich betroffen ist

Neues Skript `tools/ci_betroffen.py` mit Tests in `tools/test_ci_betroffen.py`. Es vergleicht
den ganzen PR (Basis gegen Kopf, nicht nur den letzten Push) und gibt pro Bereich `true` oder
`false` aus.

| Bereich | betroffen bei Änderungen an |
|---|---|
| `linux` | `linux/`, `assets/decor/`, `tools/mock_untis.py`, `LICENSE` |
| `windows` | `windows/`, `assets/decor/`, `tools/mock_untis.py`, `LICENSE` |
| `android` (Build und Emulator) | `android/`, `tools/mock_untis.py`, `tools/android_bilder.sh` |
| `ios` | `ios/`, `assets/decor/`, `android/app/src/test/resources/`, `tools/mock_untis.py` |
| `docs` | `docs/`, `mkdocs.yml`, `tools/test_website.py`, `tools/versionen.py` (baut die Seite „Was ist neu“), `tools/website_bilder.py` |
| alle | `.github/workflows/`, `tools/ci_betroffen.py` |
| keiner | `*.md` im Wurzelverzeichnis, `.github/ISSUE_TEMPLATE/`, `.gitignore`, `tools/test_versionen.py`, `tools/test_ci_betroffen.py`, `tools/make_decor.py`, `konzepte/` |

Regeln:

- Eine Datei, die in keiner Zeile steht, betrifft **alle** Bereiche. Ein neues Verzeichnis
  läuft also nie ungeprüft durch.
- Kein Pull Request (Release-Lauf, Start von Hand): alle Bereiche.
- Schlägt der Vergleich fehl: alle Bereiche.
- Das Skript schreibt die Tabelle „Bereich, betroffen, wegen welcher Datei“ in die
  Zusammenfassung des Laufs.

Die Tabelle ist getrennt von `ARTEFAKTE` in `tools/versionen.py`: Dort zählt, was ins Paket
geht (Tests nicht), hier, was einen Test nötig macht (Tests schon).

### 3. Workflows

`ci.yml`:

- Neuer Job „Betroffen?“ ruft das Skript auf.
- `linux`, `windows`, `android`, `docs` bekommen `needs` und `if` auf ihren Bereich.
- „Versionen“ läuft bei jedem PR (10 s, prüft die Commit-Nachrichten).
- Neuer Job „CI“ am Ende (`if: always()`): grün, wenn „Betroffen?“ grün ist und jeder andere
  Job grün oder übersprungen.

`android-emulator.yml`: Der Job „Android betroffen?“ ruft dasselbe Skript auf statt des
eigenen `grep`. Der Job „Emulator“ bleibt.

`release.yml`: unverändert. Ein Release baut immer alle Pakete.

iPhone: Die Zeile `ios` steht schon in der Tabelle. Der iPhone-Job bekommt beim Zusammenführen
dieselben zwei Zeilen (`needs`, `if`) und kommt in die `needs` des Jobs „CI“.

### 4. Pflichtprüfungen

Heute sind sieben Jobs einzeln Pflicht. Ein übersprungener Matrix-Job (Linux) meldet seine
Namen „Linux (Python 3.10)“ und „Linux (Python 3.13)“ nicht, der PR bliebe hängen. Deshalb:

| | Pflichtprüfungen für `main` |
|---|---|
| heute | Versionen, Linux (Python 3.10), Linux (Python 3.13), Windows (.NET Framework csc), Android, Dokumentation, Emulator |
| neu | CI, Emulator |

Neue Jobs (iPhone) brauchen dann keine Änderung am Branch-Schutz mehr.

Mit dem [Release-Branch](release-branch.md) kommen eigene Prüfungen für `release` dazu, und
iPhone und Mac laufen nicht mehr im Pull Request auf `main`:

| Branch | Pflichtprüfungen |
|---|---|
| `main` | CI, Emulator |
| `release` | Release-CI, Release-Emulator |

## Reihenfolge

| Schritt | Was | Fertig, wenn |
|---|---|---|
| S-1 (Skript) | `tools/ci_betroffen.py` mit Tests | Tests decken jede Tabellenzeile, unbekannte Datei, kein PR und Fehler beim Vergleich ab |
| S-2 (Workflows) | `ci.yml` und `android-emulator.yml` umbauen, Tests des Skripts im Job „Versionen“ | der eigene PR ist grün (er ändert Workflows, also läuft alles) |
| S-3 (Nachweis) | Wegwerf-PR mit einer reinen Doku-Änderung auf den Branch | nur „Betroffen?“, „Versionen“, „Dokumentation“, „CI“ und „Emulator“ laufen, Rest übersprungen, PR mergebar; danach schließen |
| S-4 (Branch-Schutz) | Pflichtprüfungen auf „CI“ und „Emulator“ umstellen | erst, wenn PR 1 gemergt ist; direkt vor dem Merge dieses PR |
| S-5 (Doku) | `docs/entwicklung/releases.md`: Tabelle der Workflows und Pflichtprüfungen | steht im selben PR |

Nach S-4 brauchen andere offene PRs einmal den Stand von `main`, damit sie die Prüfung „CI“
melden.

## Ergebnis der Umsetzung (2026-12-07)

- Die Tabelle stimmt: Kein Job liest Dateien außerhalb seiner Zeile; `mkdocs build --strict`
  braucht nur `docs/` und `mkdocs.yml`.
- Nachweis S-3 (PR 4, nur eine Datei in `docs/`): gelaufen sind „Betroffen?“, „Android
  betroffen?“, „Versionen“, „Dokumentation“, „CI“ und „Emulator“; Linux, Windows, Android und die
  Emulator-Matrix wurden übersprungen; der PR war mergebar.
- Bestätigt: Der übersprungene Linux-Job meldet sich als `Linux (Python ${{ matrix.python }})`,
  die bisherigen Pflichtprüfungen „Linux (Python 3.10/3.13)“ kämen also nie an.
- Zusätzlich: Ein Test prüft, dass jeder Job aus `ci.yml` in den `needs` von „CI“ steht.

## Nicht Teil davon

- Release nur für geänderte Pakete bauen.
- Emulator-Matrix auf dem PR verkleinern.
- Läufe für Entwurfs-PRs aussetzen.
