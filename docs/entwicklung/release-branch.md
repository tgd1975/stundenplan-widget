# Release-Branch: schnelle Pull Requests, volle Prüfung erst beim Release

Stand 2026-12-07. Konzept, vom Besitzer beschlossen; ersetzt nach der Umsetzung „Release nach
jedem Merge auf `main`“ in [Branches, CI und Releases](releases.md).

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
| `ci.yml` | Zusätzlicher Auslöser `push` auf `main`. Jobs `ios` und `mac` laufen nur, wenn (a) der Lauf kein Pull Request ist oder (b) der Pull Request `release` als Ziel hat – und der Bereich betroffen ist. Bei `push` rechnet „Betroffen?“ mit `github.event.before` und `github.sha`. Im Pull Request auf `release` gelten alle Bereiche als betroffen. Bei `push` auf `main` laufen nur die Apple-Jobs (der Rest ist im Pull Request geprüft). |
| `ci.yml`, neuer Job „Quelle ist main“ | Läuft nur im Pull Request auf `release`; schlägt fehl, wenn `github.head_ref` nicht `main` ist oder der Pull Request aus einem Fork kommt. Teil der `needs` des Jobs „CI“, damit er Pflicht ist. |
| `android-emulator.yml` | Im Pull Request auf `release` laufen alle drei Emulatoren unabhängig von den Pfaden. |
| `release.yml` | Auslöser `push` auf `release` statt `main`. Sonst unverändert; Tags liegen dann auf den Merge-Commits von `release`. |
| `pages.yml` | Auslöser `push` auf `release` statt `main`. In den Einstellungen der Umgebung `github-pages` muss `release` als Branch erlaubt sein. |

`tools/versionen.py` braucht keine Änderung: es liest die Tags, die im geprüften Stand enthalten
sind, und die Commits ohne Merge-Commits – das stimmt auf `release` genauso, solange mit
Merge-Commit gemergt wird (kein Squash, kein Rebase). `tools/ci_betroffen.py` bekommt einen
Schalter „alle Bereiche“ mit Test.

### Branch `release`

- Einmalig von `main` anlegen, wenn der letzte Release-Lauf auf `main` durch ist (dann sind alle
  Tags enthalten und der erste Lauf auf `release` erzeugt kein Release).
- Schutz wie `main`: nur per Pull Request, gilt auch für Administratoren, kein Force-Push, kein
  Löschen. Pflichtprüfungen: „CI“ und „Emulator“.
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
| RB-3 (Branch) | `release` von `main` anlegen, Schutz und Pflichtprüfungen setzen, `release` für GitHub Pages erlauben | Schutz per API nachgelesen; Push auf `release` wird abgelehnt |
| RB-4 (Nachweis Merge auf `main`) | Ein Pull Request, der iPhone oder Mac berührt | er ist ohne Apple-Job mergebar; nach dem Merge laufen die Apple-Jobs auf `main`; kein Release |
| RB-5 (Nachweis Quelle) | Probe-Pull-Request von einem anderen Branch nach `release` | „Quelle ist main“ schlägt fehl, nicht mergebar; Pull Request geschlossen |
| RB-6 (Erstes Release) | Auf Wort des Besitzers: Pull Request `main` → `release` | alle Jobs liefen, Release und Website veröffentlicht, Versionen wie von `versionen.py plan` vorhergesagt |

Reihenfolge: RB-3 erst, wenn RB-1 gemergt ist – zwischen dem Merge von RB-1 und RB-3 entsteht
kein Release (gewollt, kein anderer Chat muss warten). RB-3 braucht Administrator-Rechte am
Repository und das Wort des Besitzers.

## Beobachteter Fehler: Tags abgelehnt, wenn sich die Workflows nebenher ändern

Beobachtet am 2026-12-07 im Release-Lauf [47856710443](https://github.com/tgd1975/stundenplan-widget/actions/runs/47856710443)
(Merge von Pull Request 26, gedachtes Release `v2.0.0-beta.11`). Alle Jobs zum Bauen waren grün;
der Schritt „Tags setzen“ schlug fehl, für jedes der sechs Tags mit:

```text
! [remote rejected] mac-v2.0.0-beta.2 -> mac-v2.0.0-beta.2 (refusing to allow a GitHub App to
create or update workflow `.github/workflows/ci.yml` without `workflows` permission)
```

| Was | Stand |
|---|---|
| Belegt | Der Lauf startete um 15:39 UTC für den Commit `be406a9`. Bis zum Schritt „Tags setzen“ (16:01 UTC) kam Pull Request 28 auf `main`, der `.github/workflows/` ändert. Der Lauf davor (`v2.0.0-beta.10`), während dessen sich `main` nicht bewegte, setzte seine Tags ohne Fehler – obwohl sein Commit selbst `ci.yml` änderte. |
| Vermutet, nicht belegt | GitHub vergleicht die Workflow-Dateien des getaggten Commits mit dem aktuellen Stand des Zielzweigs und wertet ein Tag auf einen älteren Stand als Änderung an einem Workflow, die `GITHUB_TOKEN` nicht darf. |
| Folge | Kein Release für diesen Stand. „Re-run failed jobs“ hilft nicht, weil der Commit derselbe bleibt; erst der nächste Lauf für den neuesten Stand ging wieder. |

Für dieses Konzept heißt das:

- `release` bewegt sich während eines Release-Laufs nicht, `main` aber schon. Trifft die Vermutung
  zu und GitHub vergleicht mit dem Standardzweig (`main`), kann derselbe Fehler auch nach der
  Umstellung auftreten – dann ohne den Ausweg „nächster Lauf“, weil ein Release nur auf Wort des
  Besitzers entsteht.
- In RB-6 (Erstes Release) deshalb prüfen: Ändert ein Pull Request auf `main` die Workflows,
  während der Release-Lauf auf `release` baut, und werden die Tags trotzdem gesetzt?
- Schlägt das fehl, sind zwei Auswege zu bewerten: die Tags gleich nach `tools/versionen.py plan`
  setzen, also vor dem Bauen (kurzes Zeitfenster; ein gescheiterter Bau hinterlässt dann Tags ohne
  Release, was `release.yml` beim erneuten Lauf schon verträgt), oder ein Token mit dem Recht
  `workflows` als Secret (ein Geheimnis mehr, SI-8).
