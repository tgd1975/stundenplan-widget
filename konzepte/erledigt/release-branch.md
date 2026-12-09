# Release-Branch: schnelle Pull Requests, volle Prüfung erst beim Release

Stand 2026-12-08, **umgesetzt** am 2026-12-07 ([Ergebnis](#ergebnis-der-umsetzung-2026-12-07)); RB-6 (erstes Release) am 2026-12-08 erledigt. Vom Besitzer beschlossen; ersetzt „Release nach
jedem Merge auf `main`“ in [Branches, CI und Releases](../../docs/entwicklung/releases.md).

## Ausgangslage

Jeder Pull Request auf `main`, der iPhone oder Mac berührt, wartet auf die Apple-Jobs. Gemessen an
den Läufen vom 2026-12-07:

| Job | Runner | Laufzeit |
|---|---|---|
| iPhone (iOS 17+, Xcode) | macOS | 11 min im Mittel, bis 13 min |
| Mac (macOS 13+, SwiftPM) | macOS | 2 min |
| Android (Build, Tests, Lint) | Ubuntu | 2 min |
| Emulator (Android 8.0, 11, 15) | Ubuntu | 3 × 3 min |
| Windows, Linux, Dokumentation | Windows/Ubuntu | je unter 30 s |

Dazu kommt die Wartezeit auf einen freien macOS-Runner: mit mehreren Chats gleichzeitig dauerten
Läufe mit Apple-Job bis zu 55 min, ohne höchstens wenige Minuten. Weil Änderungen am Datenkern
und an den Festen alle Plattformen berühren, trifft das die meisten Pull Requests.

## Entscheidungen

| Frage | Entscheidung |
|---|---|
| Wo wird gearbeitet? | Wie bisher: Branch → Pull Request auf `main`. |
| Was prüft ein Pull Request auf `main`? | Alles außer den Apple-Jobs (iPhone, Mac). |
| Wann laufen die Apple-Jobs? | Nach jedem Merge auf `main`, ohne etwas zu blockieren – und im Release-Pull-Request als Pflicht. |
| Wie entsteht ein Release? | Pull Request von `main` nach `release`, von keinem anderen Branch. Der Merge erzeugt das Release. |
| Wer löst ein Release aus? | Nur der Besitzer. Ein Chat öffnet und mergt den Release-Pull-Request auf sein Wort. |

Angenommene Folgen: Ein Fehler in iPhone oder Mac blockiert keinen Merge mehr und fällt erst
nach dem Merge auf (Lauf auf `main`) bzw. spätestens im Release-Pull-Request. Releases entstehen
nicht mehr von selbst.

## Ablauf

```text
Branch ──PR──► main ──PR (nur auf Wort des Besitzers)──► release ──► Tags, GitHub-Release, Website
        schnell       danach Apple-Jobs,                 alles Pflicht
                      nicht blockierend
```

1. **Pull Request auf `main`:** Pflichtprüfungen bleiben „CI“ und „Emulator“. In „CI“ laufen
   iPhone und Mac nicht mehr; alles andere wie bisher nach `tools/ci_betroffen.py`.
2. **Nach dem Merge auf `main`:** `ci.yml` läuft für den Merge und startet nur die Apple-Jobs,
   die der Merge berührt. Kein Release, keine Website.
   Schlägt der Lauf fehl, behebt der Chat, der gemergt hat, den Fehler mit einem neuen Pull
   Request – er wartet dafür nicht auf den Lauf, sondern sieht nach, bevor er seine Aufgabe als
   fertig meldet.
3. **Release:** Der Besitzer sagt einem Chat „Release“. Der Chat prüft, dass der letzte Lauf auf
   `main` grün ist, öffnet den Pull Request `main` → `release` (Titel `release: <Datum>`, im Text
   die Tabelle aus `python3 tools/versionen.py plan`) und mergt ihn mit Merge-Commit, sobald alle
   Pflichtprüfungen grün sind. `main` wird dabei nicht gelöscht.
4. **Nach dem Merge auf `release`:** `release.yml` wie heute – Versionen berechnen, mit diesen
   Versionen alles bauen und testen, Tags setzen, GitHub-Release anlegen. Die Website wird von
   `release` gebaut.

Schlägt im Release-Pull-Request etwas fehl, wird es auf `main` behoben (Branch → Pull Request);
der offene Release-Pull-Request zieht den neuen Stand von `main` von selbst nach.

## Änderungen

### Workflows

| Datei | Änderung |
|---|---|
| `ci.yml` | Zusätzlicher Auslöser `push` auf `main`. Jeder Merge bekommt seinen eigenen Lauf, damit ein späterer die Apple-Jobs des früheren nicht abbricht. Der letzte Job heißt „CI“ (Pull Request), „Release-CI“ (Pull Request auf `release`) oder „Nach dem Merge“. |
| `android-emulator.yml` | Im Pull Request auf `release` laufen alle drei Emulatoren; der letzte Job heißt dort „Release-Emulator“. |
| `tools/ci_betroffen.py` | Entscheidet je Lauf, was startet (mit Tests): Pull Request auf `main` ohne iPhone und Mac, Merge auf `main` nur diese, Pull Request auf `release` alles. Es bricht ab („Quelle ist main“), wenn der Pull Request auf `release` nicht von `main` oder aus einem Fork kommt – dann läuft nichts weiter. |
| `release.yml` | Auslöser `push` auf `release` statt `main`; ein Start von Hand wirkt nur auf `release`. Tags liegen auf den Merge-Commits von `release`. |
| `pages.yml` | Auslöser `push` auf `release` statt `main`. In den Einstellungen der Umgebung `github-pages` muss `release` als Branch erlaubt sein. |
| `tools/versionen.py` | Zählt auch die Tags von `origin/release` (mit Test): `main` enthält die Merge-Commits von `release` nicht und rechnete sonst vom letzten Release vor der Umstellung weg. Der Release-Workflow rechnet mit `--nur-bis` wie bisher. |

Eigene Namen für die Release-Prüfungen, weil der Kopf des Release-Pull-Requests ein Commit von
`main` ist, auf dem schon andere Läufe liegen: ein grünes „CI“ von dort würde die Pflichtprüfung
sonst erfüllen, bevor etwas gelaufen ist.

### Branch `release`

- Einmalig auf dem Commit des neuesten Release anlegen (`git push origin <tag>^{}:refs/heads/release`).
  Dessen Workflows hören noch nicht auf `release`: beim Anlegen läuft nichts und entsteht kein
  Release, auch wenn `main` schon weiter ist. Das geht vor oder nach dem Merge von RB-1.
- Schutz wie `main`: nur per Pull Request, gilt auch für Administratoren, kein Force-Push, kein
  Löschen. Pflichtprüfungen: „Release-CI“ und „Release-Emulator“, ohne „Branch muss aktuell sein“
  (sonst müsste `release` nach `main` zurück).
- `release` wird nie nach `main` zurückgemergt und nie direkt geändert.

### Verweise auf `main`

- Der Installer-Befehl (`docs/anleitung/linux.md`, `linux/README.md`, Kopf von `linux/get.sh`)
  zeigt auf `…/release/linux/get.sh` statt `…/main/…`: Nutzer bekommen den Installer des
  veröffentlichten Stands.
- `edit_uri` in `mkdocs.yml` bleibt `edit/main/docs/` – geändert wird auf `main`.

### Doku und Regeln

- `docs/entwicklung/releases.md`: Abschnitte „Branches und Pull Requests“, „Ablauf“ und „Was im
  Pull Request läuft“ auf den neuen Ablauf.
- `CLAUDE.md`: „Jeder Merge auf `main` erzeugt automatisch ein Release“ ersetzen durch: Release
  nur über einen Pull Request `main` → `release`, nur auf Wort des Besitzers; nach dem eigenen
  Merge auf `main` den Lauf der Apple-Jobs nachsehen. Die Regel zum Schritt auf die stabile
  Version (`VORAB = None`) bleibt.
- `docs/entwicklung/ci-sparsam.md`: Tabelle der Pflichtprüfungen ergänzen.

## Schritte

| Schritt | Was | Fertig, wenn |
|---|---|---|
| RB-1 (Workflows) | Änderungen an `ci.yml`, `android-emulator.yml`, `release.yml`, `pages.yml`, `tools/ci_betroffen.py` mit Test | Pull Request auf `main` grün; in ihm laufen iPhone und Mac nicht |
| RB-2 (Verweise und Doku) | Installer-Befehl, `releases.md`, `CLAUDE.md`, `ci-sparsam.md` | im selben oder einem zweiten Pull Request gemergt |
| RB-3 (Branch) | `release` auf dem neuesten Release anlegen, Schutz und Pflichtprüfungen setzen, `release` für GitHub Pages erlauben | Schutz per API nachgelesen; Push auf `release` wird abgelehnt |
| RB-4 (Nachweis Merge auf `main`) | Ein Pull Request, der iPhone oder Mac berührt | er ist ohne Apple-Job mergebar; nach dem Merge laufen die Apple-Jobs auf `main`; kein Release |
| RB-5 (Nachweis Quelle) | Probe-Pull-Request von einem anderen Branch nach `release` | „Quelle ist main“ schlägt fehl, nicht mergebar; Pull Request geschlossen |
| RB-6 (Erstes Release) | Auf Wort des Besitzers: Pull Request `main` → `release` | alle Jobs liefen, Release und Website veröffentlicht, Versionen wie von `versionen.py plan` vorhergesagt |

Reihenfolge: RB-3 möglichst vor dem Merge von RB-1/RB-2, damit der Installer-Befehl nie ins
Leere zeigt. RB-3 braucht Administrator-Rechte am Repository und das Wort des Besitzers.

## Ergebnis der Umsetzung (2026-12-07)

- RB-1 und RB-2: Pull Request 32; in ihm liefen iPhone und Mac nicht.
- RB-3: `release` steht auf `v2.0.0-beta.11`, ein direkter Push wird abgelehnt. Beim Anlegen lief
  nichts.
- RB-4: Nach dem Merge von Pull Request 32 starteten auf `main` nur iPhone und Mac, kein Release.
- RB-5: Pull Request 34 (anderer Branch nach `release`) brach nach Sekunden mit „Quelle ist main“
  ab, „Release-CI“ und „Release-Emulator“ rot, nicht mergebar.
- Dabei gefunden: GitHub Pages stand noch auf „aus Branch `main` bauen“. Dieser Bau überschrieb die
  Website mit der README. Umgestellt auf „GitHub Actions“ und einmal von `release` veröffentlicht.
- RB-6 (2026-12-08): Pull Request 92, Release `v2.0.0-beta.12`, alle Tags gesetzt, Versionen wie geplant.

## Beobachteter Fehler: Tags abgelehnt, wenn sich die Workflows nebenher ändern

Am 2026-12-08 in die Dokumentation verschoben: [Branches, CI und Releases](../../docs/entwicklung/releases.md#bekannter-fehler-tags-abgelehnt-wenn-sich-die-workflows-nebenher-ändern).
