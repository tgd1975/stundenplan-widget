# Branches, CI und Releases

## Branches und Pull Requests

- Zwei geschützte Branches: auf **`main`** wird gearbeitet, **`release`** ist der veröffentlichte
  Stand. Änderungen kommen in beide nur über einen **Pull Request**, auch vom Besitzer. Direktes
  Pushen ist gesperrt.
- Gearbeitet wird auf kurzlebigen Branches `<typ>/<kurzname>`, z. B. `fix/android-speichern`,
  `feat/widget-mensa`, `docs/anleitung-linux`. Ein Branch = ein Thema.
- Der PR darf erst gemergt werden, wenn alle Pflichtprüfungen grün sind (siehe unten).
- Gemergt wird mit **Merge-Commit** (Squash und Rebase sind abgeschaltet), damit jeder Commit
  mit seinem Typ erhalten bleibt. Der Branch wird nach dem Merge gelöscht.
- Ein Merge auf `main` erzeugt **kein** Release. Danach laufen dort die Apple-Jobs (iPhone, Mac)
  für die geänderten Dateien; wer gemergt hat, sieht nach, ob sie grün sind, und behebt Fehler mit
  einem neuen Pull Request.
- **Release:** nur über einen Pull Request von `main` nach `release`, nur auf Wort des Besitzers
  (siehe [Ablauf](#ablauf)). `release` wird nie nach `main` zurückgemergt und nie direkt geändert.

## Commit-Nachrichten

Erste Zeile im Format [Conventional Commits](https://www.conventionalcommits.org/de/v1.0.0/),
Text auf Deutsch:

```text
<typ>(<bereich>)!: <was sich ändert>
```

- **Typ** (Pflicht): `feat`, `fix`, `perf`, `refactor`, `build`, `revert`, `style`, `chore`,
  `test`, `docs`, `ci`.
- **Bereich** (freiwillig, zur Lesbarkeit): `android`, `windows`, `linux`, `ios`, `mac`, `docs`, `ci`,
  mehrere mit Komma. Welches Artefakt betroffen ist, entscheiden die **geänderten Dateien**, nicht der
  Bereich.
- **`!`** oder eine Zeile `BREAKING CHANGE: …` im Text markiert eine inkompatible Änderung.

Beispiele: `fix(android): Absturz beim Speichern auf Android 14 behoben`,
`feat(windows,linux): Widget „Mensa“`, `feat(android)!: Android 8 nicht mehr unterstützt`.

Die Prüfung **Versionen** im PR lehnt Commits ab, die nicht in diesem Format sind (Merge-Commits
ausgenommen). Die Zeile des letzten Commits korrigiert man mit `git commit --amend`, solange der
Branch noch nicht gepusht ist. Danach gilt: kein Rebase und kein Force-Push auf einen Branch mit offenem
Pull Request (`CLAUDE.md`). Einen Commit zurücknehmen geht mit eigenem Betreff: `git revert --no-commit <sha>`
und `git commit -m "revert(bereich): …"`, denn der Betreff, den `git revert` selbst schreibt, wird abgelehnt.

## Versionen

Jedes Artefakt hat seine eigene Versionsnummer `X.Y.Z`; das Release hat eine Sammelversion.
Gespeichert sind sie nur als Git-Tags – es gibt keine Versionsdatei und keine Bot-Commits:

| Tag | Bedeutung |
|---|---|
| `vX.Y.Z` | Release (Sammelversion), daran hängt das GitHub-Release |
| `android-vX.Y.Z` | Android-App (APK) |
| `windows-vX.Y.Z` | Windows-Paket (ZIP) |
| `linux-vX.Y.Z` | Linux-Paket (tar.gz) |
| `ios-vX.Y.Z` | iPhone-App (IPA) |
| `mac-vX.Y.Z` | Mac-App (ZIP) |

### Wann ist ein Artefakt geändert?

Wenn ein Commit seit dem letzten Release eine Datei ändert, die in sein Paket eingeht:

| Artefakt | zählt | zählt nicht |
|---|---|---|
| Android | `android/`, `assets/decor/` | `android/app/src/test/`, `android/core/src/test/`, `android/app/src/androidTest/`, `android/README.md` |
| Windows | `windows/`, `assets/decor/`, `LICENSE` | `windows/tests/` |
| Linux | `linux/`, `assets/decor/`, `LICENSE` | `linux/test_*.py` |
| iPhone | `ios/`, `assets/decor/` | `ios/Core/Tests/`, `ios/README.md` |
| Mac | `mac/`, `ios/Core/Sources/`, `assets/decor/`, `LICENSE`, App-Symbol der iPhone-App | `mac/Tests/`, `mac/README.md` |

Website (`docs/`), `tools/`, `.github/`, `README.md` und Tests ändern kein Artefakt. Ein PR, der
nur sie ändert, erzeugt **kein Release**.

### Was hebt welche Stelle?

Pro Artefakt zählt die höchste Stufe aller Commits, die es ändern:

| Stufe | Version | ausgelöst durch | Beispiele |
|---|---|---|---|
| **Major** | `X+1.0.0` | `!` nach Typ/Bereich oder `BREAKING CHANGE:` | Einstellungen oder gespeicherte Zugänge einer älteren Version werden nicht mehr übernommen und müssen neu eingegeben werden; eine Systemversion wird nicht mehr unterstützt (Android-`minSdk`, Windows, .NET, Python, Conky); ein Widget oder eine Funktion fällt weg; ein Update geht nur nach Deinstallation (z. B. neuer Android-Signaturschlüssel) |
| **Minor** | `x.Y+1.0` | `feat` | neues Widget, neue Einstellung, neues Fest, neuer Datenbereich, eine Systemversion wird neu unterstützt |
| **Patch** | `x.y.Z+1` | jeder andere Typ (`fix`, `perf`, `refactor`, `build`, `docs`, …) | Fehler behoben, Text geändert, schneller, Build geändert – alles, was die Paketdateien ändert, ohne neue Funktion |

Jede Änderung an einem Artefakt hebt es also mindestens um eine Patch-Stufe – auch ein
`refactor` oder ein `docs` an `windows/README.md`, das im ZIP liegt.

### Sammelversion

| Wenn … | dann Release |
|---|---|
| mindestens ein Artefakt Major hat | `X+1.0.0` |
| keines Major, aber mindestens eines Minor hat | `x.Y+1.0` |
| sonst (mindestens eines Patch) | `x.y.Z+1` |
| kein Artefakt geändert ist | kein Release |

Beispiel: Release `2.4.7` mit Android `2.2.3`, Windows `2.1.0`, Linux `2.0.5`. Ein PR mit
`feat(android): …` und `fix(windows): …` ergibt Android `2.3.0`, Windows `2.1.1`, Linux bleibt
`2.0.5`, Release `2.5.0`.

### Vorabphase (Beta)

Solange in `tools/versionen.py` `VORAB = "beta"` steht, sind alle Releases Vorabversionen
(`X.Y.Z-beta.N`, auf GitHub als „Pre-release“ markiert):

- Die **Zielversion** `X.Y.Z` jedes Artefakts und des Release wird nach den Regeln oben
  berechnet, aber ab dem letzten **stabilen** Release. Solange es keines gibt, ist das Ziel für
  alle `2.0.0`.
- Eine neue Version bekommt nur, wer seit dem letzten Release (auch Beta) geändert ist. `N`
  zählt pro Zielversion und pro Artefakt bzw. Release hoch.
- Ohne geändertes Artefakt gibt es auch in der Vorabphase kein Release.

Beispiel: Stabil ist `2.3.0` (alle Artefakte `2.3.0`). `feat(android)` → Release
`2.4.0-beta.1`, Android `2.4.0-beta.1`. Danach `fix(android)` → `2.4.0-beta.2`, Android
`2.4.0-beta.2`. Danach `fix(windows)` → Release `2.4.0-beta.3`, Windows `2.3.1-beta.1`, Android
bleibt `2.4.0-beta.2`.

**Stabil werden:** in einem PR `VORAB = None` setzen. Das nächste Release ist dann stabil – auch
ohne geändertes Artefakt –, und jedes Artefakt steht dann auf seiner Zielversion (im Beispiel:
Release `2.4.0`, Android `2.4.0`, Windows `2.3.1`, Linux `2.3.0`). Später lässt sich die
Vorabphase für die nächste große Version wieder einschalten. Vor jedem stabilen Release liegt „Das
Wichtigste“ für Leser als `docs/wichtigstes/X.Y.Z.md` auf `main` (siehe die README dort); auch eine
Vorabversion mit großen Neuerungen kann eine Datei `X.Y.Z-beta.N.md` bekommen.

Startpunkt: das Release `v2.0.0-beta.1` mit den Artefakt-Tags `android-v2.0.0-beta.1`,
`windows-v2.0.0-beta.1`, `linux-v2.0.0-beta.1` auf demselben Commit. Das erste stabile Release
wird `2.0.0` für alle Artefakte. iPhone und Mac kamen später dazu: Ein Artefakt ohne Dateien
bekommt keine Version, mit der ersten Änderung startet es bei der Zielversion
(`ios-v2.0.0-beta.1`, `mac-v2.0.0-beta.1`).

### Wo die Version im Artefakt steht

| Artefakt | Stelle |
|---|---|
| Android | `versionName` = Version, `versionCode` = (X·10 000 + Y·100 + Z)·100 + N bei `-beta.N` bzw. + 99 bei stabil – Betas ordnen vor der stabilen Version (`2.0.0-beta.2` → 2000002, `2.0.0` → 2000099; Y, Z ≤ 99) |
| Windows | `AssemblyVersion`/`AssemblyFileVersion` = `X.Y.Z.0`, bei Betas `X.Y.Z.N` (beim Bauen eingetragen) |
| Linux | Datei `VERSION` im Paket |
| iPhone, Mac | `CFBundleShortVersionString` = `X.Y.Z` (ohne `-beta.N`), `CFBundleVersion` = Laufnummer des Workflows |
| alle | Dateiname im Release |

Ein Release enthält immer alle Dateien; ein unverändertes Artefakt wird mit seiner
bisherigen Version neu gebaut.

## Ablauf

```text
Branch ──PR──► main ──PR (nur auf Wort des Besitzers)──► release ──► Tags, GitHub-Release
        ohne Apple    danach Apple-Jobs,                 alles Pflicht
                      nicht blockierend,
                      Website
```

Release in vier Schritten:

1. Der letzte Lauf von `ci.yml` auf `main` ist grün.
2. Pull Request `main` → `release` öffnen, Titel `release: <Datum>`, im Text die Tabelle aus
   `python3 tools/versionen.py plan` (vorher `git fetch`).
3. Mit Merge-Commit mergen, sobald **Release-CI** und **Release-Emulator** grün sind. `main` dabei
   nicht löschen. Schlägt etwas fehl, wird es auf `main` behoben; der offene Release-Pull-Request
   zieht den neuen Stand von selbst nach.
4. Der Release-Workflow berechnet die Versionen, baut und testet damit, setzt die Tags und legt
   das GitHub-Release an. Danach baut `pages.yml` die Website neu, damit „Was ist neu“ die neuen Tags
   kennt.

| Datei | Wann | Was |
|---|---|---|
| `.github/workflows/ci.yml` | jeder Pull Request und jeder Merge auf `main` (Jobs je nach [Lauf](#was-im-pull-request-läuft)); vom Release-Workflow aufgerufen (alle Jobs) | Linux-Tests, Windows auf `windows-latest` (.NET 8: `dotnet publish` baut das Paket mit eigener Laufzeit, `dotnet test` mit Mock-Server, Prüfung, dass das Paket den Schalter `MOCK` nicht enthält, Startprobe der entpackten ZIP mit Bildschirmfoto als Artefakt `windows-zip-start`), Android-Build + Unit-Tests + Lint (schwere Funde – Fatal, Error, `NewApi` – lassen den Lauf scheitern, `tools/ci/lint_pruefen.py`), **Swift (Linux)** (Datenkern und Mac ohne Schlüsselbund und Oberfläche mit `swift test` im Container `swift:6.1`, dazu Prüfung des Verweises `mac/…/Core`), iPhone auf `macos-15` (Kern-Tests mit `swift test`, Simulator-Build, Bildschirmfotos hell/dunkel als Artefakt `ios-bildschirmfotos` nur nach Änderungen an App, Widgets oder Schmuckbildern und nie im Release – `tools/ci/ios_fotos.py` –, unsignierte IPA), Mac auf `macos-15` (`swift test` mit Schlüsselbund und Mock-Server, `build.sh --paket` für Apple Silicon und Intel mit Prüfung von Signatur und Architekturen, Bildschirmfotos hell/dunkel als Artefakt `mac-bildschirmfotos`, Startprobe mit `--demo`), Doku-Build mit `--strict` und `tools/test_website.py`; im PR zusätzlich **Versionen**: Commit-Format prüfen und zeigen, welche Versionen daraus entstehen; der letzte Job fasst zusammen |
| `.github/workflows/android-emulator.yml` | jeder Pull Request (Emulator nur, wenn Android betroffen ist; im PR auf `release` immer) | baut App und Test-APK einmal (Artefakt `emulator-apks`), dann Geräte-Tests damit im Emulator mit Android 8.0, 11 und 15 ohne Gradle (`tools/ci/android_tests.sh`); ob sie grün sind, entscheidet `tools/ci/instrument_pruefen.py`, der Bericht liegt im Artefakt `emulator-api…-berichte` (Rohausgabe und JUnit-XML); der Job „Sperrbildschirm“ (kein Pflichtjob) prüft mit Android 16 QPR2 (API 36.1), dass die Auswahl „Lock screen widgets“ nur die erlaubten Widgets der App zeigt, und legt Bilder und Abzüge im Artefakt `android-sperrbildschirm` ab (`tools/ci/android_sperrbildschirm.sh`); der letzte Job fasst zusammen |
| `.github/workflows/release.yml` | jeder Push auf `release` (= Merge des Release-PR), von Hand nur auf `release`; von Hand auf jedem Branch mit dem Schalter „Trockenlauf“ | `tools/versionen.py plan` → `ci.yml` mit den Versionen und das MSIX-Bundle (`windows-paket.yml`, Profil `store`) → Tags → Release → [Herkunftsnachweis](#herkunftsnachweis) → Upload in den Microsoft Store (Environment `microsoft-store`, [Microsoft Store und MSIX](#microsoft-store-und-msix)); der Trockenlauf baut das Bundle und prüft den Ablauf, legt aber nichts ab |
| `.github/workflows/bilder.yml` | Merge auf `main`, der Windows, Linux oder Android betrifft (`tools/ci_betroffen.py`); Pull Request nur, wenn er diesen Ablauf oder die Bildwerkzeuge ändert; von Hand | fotografiert die Programme für die Website gegen `tools/mock_untis.py`: Artefakte `windows-bilder` (Programm auf dem Desktop von `windows-latest`), `linux-bilder` (Conky und Einstellungsfenster im Xvfb, `tools/ci/linux_bilder.py`) und `android-bilder` (Emulator mit Android 15, `tools/android_bilder.sh`); legt nichts in Commits ab ([Website](website.md#bilder)) |
| `.github/workflows/pages.yml` | Merge auf `main` mit Änderungen an `docs/` (ohne `docs/feste/`), `mkdocs.yml` oder `tools/versionen.py`; nach jedem erfolgreichen Release; nach jedem grünen Lauf von `ci.yml` oder `bilder.yml` auf `main`; von Hand | baut die Website aus `main` (nur die Anleitung) und veröffentlicht sie auf GitHub Pages; holt vorher die Bild-Artefakte des neuesten grünen Push-Laufs auf `main` (`tools/ci/bilder_holen.py`, Recht `actions: read`) und legt die Bilder ab, fehlt ein Artefakt, bleiben die eingecheckten Bilder |

Pflichtprüfungen:

| Branch | Pflichtprüfungen | was sie zusammenfassen |
|---|---|---|
| `main` | **CI**, **Emulator** | alle Jobs des Pull Requests außer iPhone und Mac (Swift unter Linux zählt dazu) |
| `release` | **Release-CI**, **Release-Emulator** | alle Jobs, auch iPhone und Mac |

Die Prüfungen heißen je Lauf verschieden, damit ein grünes Ergebnis eines anderen Laufs auf
demselben Commit nie als Release-Prüfung zählt (nach einem Merge heißt der letzte Job
**Nach dem Merge**). Grün sind sie, wenn jeder Job grün oder übersprungen ist. Ein neuer Job in
`ci.yml` gehört in die `needs` des letzten Jobs (ein Test prüft das), am Branch-Schutz ändert sich
dadurch nichts.

### Was im Pull Request läuft

Um keine Rechenzeit zu verschwenden, läuft ein Job nur, wenn der Pull Request seinen Bereich
ändert – sonst könnte er nichts finden. `tools/ci_betroffen.py` vergleicht dafür den ganzen Pull
Request mit `main`; die Zusammenfassung des Laufs zeigt, welcher Bereich wegen welcher Datei
betroffen ist.

| Lauf | was startet |
|---|---|
| Pull Request auf `main` | die betroffenen Bereiche **ohne** iPhone und Mac (lange Wartezeiten auf macOS-Runner); Kern und Mac laufen als **Swift (Linux)** trotzdem schon im Pull Request |
| Merge auf `main` | iPhone und Mac, wenn der Merge sie betrifft; dazu immer Linux, Windows, Android, Swift (Linux) und Versionen, weil ihre Abdeckung der Vergleichswert der Ratsche ist ([Abdeckung](mitmachen.md#abdeckung)); jeder Merge bekommt seinen eigenen Lauf |
| Pull Request auf `release` | alles; Abbruch, wenn er nicht von `main` kommt |
| Release-Workflow, Start von Hand | alles |

| Bereich | betroffen bei Änderungen an |
|---|---|
| Linux | `linux/`, `assets/decor/`, `tools/mock_untis.py`, `tools/gemeinsam.py`, `tools/gemeinsam_texte.py`, `LICENSE`, `gemeinsam/`, `docs/gestaltung/tokens.json` (die Tests lesen Testdaten, Farben und Lizenz) |
| Windows | `windows/`, `assets/decor/`, `tools/mock_untis.py`, `tools/versionen.py`, `LICENSE`, `gemeinsam/`, `docs/gestaltung/tokens.json` (die Tests lesen Testdaten, Farben, Vorabbezeichnung und Lizenz) |
| Android (Build und Emulator) | `android/`, `assets/decor/`, `tools/mock_untis.py`, `tools/android_bilder.sh`, `LICENSE`, `gemeinsam/`, `docs/gestaltung/tokens.json` (der Bau übernimmt die Lizenz in die Info und die Schmuckbilder aus `assets/decor/`), `tools/versionen.py` (der Bau rechnet versionCode und versionName damit) |
| iPhone | `ios/`, `assets/decor/`, `tools/mock_untis.py`, `LICENSE`, `gemeinsam/`, `docs/gestaltung/tokens.json` |
| Mac | `mac/`, `ios/Core/`, `assets/decor/`, `tools/mock_untis.py`, `LICENSE`, `ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png` (App-Symbol der iPhone-App), `gemeinsam/`, `docs/gestaltung/tokens.json` |
| Swift (Linux) | `ios/Core/`, `mac/`, `assets/decor/`, `tools/mock_untis.py`, `LICENSE`, `gemeinsam/`, `docs/gestaltung/tokens.json` (Kern und Mac ohne Schlüsselbund und Oberfläche, mit Prüfung des Verweises von mac/ auf den Kern) |
| Dokumentation | `docs/`, `mkdocs.yml`, `README.md`, `.github/ISSUE_TEMPLATE/geraet.yml`, `tools/test_website.py`, `tools/versionen.py`, `tools/website_bilder.py`, `tools/test_website_bilder.py`, `tools/muster_bild.py` |
| alle | `.github/workflows/`, `tools/ci_betroffen.py`, `tools/ci/` (Schritte der Workflows) und jede Datei, die hier nicht steht |
| keiner | `*.md` im Wurzelverzeichnis (außer README.md), `.github/ISSUE_TEMPLATE/` (außer geraet.yml), `.gitignore`, `tools/test_versionen.py`, `tools/test_ci_betroffen.py`, `tools/test_gemeinsam.py`, `tools/test_gemeinsam_texte.py`, `tools/test_ci_skripte.py`, `tools/test_pr_warten.py`, `tools/test_mac_signieren.py`, `tools/test_store_einreichen.py`, `tools/make_decor.py`, `tools/make_ios_icon.py`, `tools/make_logo.py`, `konzepte/`, `docs/feste/`, `probe/` (Proben: nur ihr eigener Workflow), `.claude/` (Skills und Agents), `tools/pr_warten.py` |

Steht eine Datei in einer Zeile und in „keiner“, gilt der genauere (längere) Eintrag: `docs/feste/` löst
nichts aus, `docs/` sonst die Dokumentation. `tools/test_ci_betroffen.py` vergleicht diese Tabelle mit
`TABELLE` in `tools/ci_betroffen.py`; eine Änderung gehört in beide.

**Abdeckung** fasst die Messungen der Jobs zusammen und prüft im Pull Request auf `main` die Pflicht ([Mitmachen](mitmachen.md#abdeckung)); der Job steht in den `needs` des letzten Jobs und gehört damit zu **CI**. Nach einem Merge legt er die Zahlen als Artefakt `abdeckung-zahlen` ab (90 Tage), die der nächste Pull Request als Vergleichswert lädt.

**Versionen** läuft bei jedem Pull Request. Schlägt der Vergleich fehl, gelten alle Bereiche als
betroffen.

Die Release-Notizen schreibt `tools/versionen.py`: Tabelle der Versionen und pro geändertem
Artefakt die Commits, gruppiert nach Inkompatibel, Neu, Behoben und geändert.

Aus denselben Tags und Commits entsteht die Seite „Was ist neu“ der Website
(`python3 tools/versionen.py website`): nur `feat` („Neu“) und `fix`, `perf` („Behoben“), ohne
Commit-Kennungen und interne Kürzel. Der Workflow der Website läuft deshalb nach jedem
erfolgreichen Release noch einmal.

Lokal nachrechnen, was das nächste Release ergäbe (nach `git fetch`):

```bash
python3 tools/versionen.py plan
```

Die Tags eines Release liegen auf den Merge-Commits von `release`, die `main` nicht enthält.
`versionen.py` zählt deshalb auch die Tags von `origin/release`; der Release-Workflow rechnet mit
`--nur-bis` nur mit dem, was sein eigener Stand enthält. Auf `release` wird immer mit Merge-Commit
gemergt (kein Squash, kein Rebase).

Schlägt ein Release fehl, im Release-Lauf **Re-run failed jobs** wählen. Schon gesetzte Tags
werden übersprungen, ein schon angelegtes Release bekommt die Dateien angehängt.

### Bekannter Fehler: Tags abgelehnt, wenn sich die Workflows nebenher ändern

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

Was daraus folgt:

- `release` bewegt sich während eines Release-Laufs nicht, `main` aber schon. Trifft die Vermutung
  zu und GitHub vergleicht mit dem Standardzweig (`main`), kann derselbe Fehler auch mit dem
  Release-Branch auftreten – dann ohne den Ausweg „nächster Lauf“, weil ein Release nur auf Wort des
  Besitzers entsteht.
- Beim ersten Release über `release` (`v2.0.0-beta.12`, 2026-12-08) wurden alle Tags gesetzt; `main`
  bewegte sich während des Laufs nicht. Der Fall – ein Pull Request auf `main` ändert die Workflows,
  während der Release-Lauf auf `release` baut – ist damit noch ungeprüft.
- Schlägt das fehl, sind zwei Auswege zu bewerten: die Tags gleich nach `tools/versionen.py plan`
  setzen, also vor dem Bauen (kurzes Zeitfenster; ein gescheiterter Bau hinterlässt dann Tags ohne
  Release, was `release.yml` beim erneuten Lauf schon verträgt), oder ein Token mit dem Recht
  `workflows` als Secret (ein Geheimnis mehr, SI-8).

## Release-Dateien

| Datei | Inhalt |
|---|---|
| `StundenplanWidget-<android-version>.apk` | Android-App |
| `StundenplanWidget-Windows-<windows-version>.zip` | `StundenplanWidget.exe` mit der .NET-8-Laufzeit (self-contained, `win-x64`; rund 64 MB), Anleitung, Lizenz |
| `StundenplanWidget-Windows-Store-<windows-version>.msixbundle` | Paket für den Microsoft Store, x64 und arm64 in einer Datei, nicht signiert (der Store signiert); nicht zum Installieren von Hand, dafür ist die ZIP ([Microsoft Store und MSIX](#microsoft-store-und-msix)); fehlt, solange die Paketidentität aus Partner Center nicht eingetragen ist |
| `stundenplan-widget-linux-<linux-version>.tar.gz` | `linux/` mit Schmuckbildern, `install.sh` und `VERSION` |
| `StundenplanWidget-iOS-<ios-version>.ipa` | iPhone-App mit Widgets, unsigniert (ad hoc mit App-Group-Entitlement) – zum Installieren mit AltStore oder Sideloadly |
| `StundenplanWidget-macOS-<mac-version>.zip` | `StundenplanWidget.app` für Apple Silicon und Intel, mit eigenem Zertifikat signiert (ohne hinterlegtes Zertifikat ad hoc), nicht bei Apple beglaubigt |
| `SHA256SUMS.txt` | Prüfsummen |

### Herkunftsnachweis

Der letzte Schritt des Release-Workflows beglaubigt alle Dateien des Release (auch `SHA256SUMS.txt`) mit
`actions/attest-build-provenance`: GitHub signiert, dass sie dieser Workflow aus diesem Commit gebaut hat.
`SHA256SUMS.txt` allein schützt vor Übertragungsfehlern, nicht vor einer ausgetauschten Datei – der
Nachweis liegt außerhalb der Dateien. Prüfen (GitHub CLI, jede Datei einzeln):

```bash
gh attestation verify StundenplanWidget-<version>.apk --repo tgd1975/stundenplan-widget
```

**Stand:** vorbereitet, noch nie gelaufen. Er gilt ab dem ersten Release nach dieser Änderung und
nicht rückwirkend. Schlägt der Schritt fehl, bleibt das Release unberührt (Tags und Dateien stehen
schon): im Release-Lauf **Re-run failed jobs**. Gleich nach dem ersten Lauf mit `gh attestation verify`
gegen eine Datei prüfen; erst dann zählt er als geprüft.

### Aktionen in den Workflows

Jede Aktion in `.github/workflows/` hängt an einer Commit-SHA, die Version steht als Kommentar
dahinter (`uses: actions/checkout@<sha> # v4.4.0`). Ein Tag lässt sich nachträglich verschieben, eine
SHA nicht. Neue Aktionen genauso eintragen (SHA des Tags: `gh api repos/<aktion>/commits/<tag> -q .sha`).
`.github/dependabot.yml` schlägt wöchentlich neue Versionen vor, ein Pull Request je Aktion
(`ci(deps): Bump …`); vor dem Merge die Änderungen der Aktion ansehen, die CI prüft den Rest. Jeder
Job hat eine Zeitgrenze (`timeout-minutes`), damit ein hängender Lauf keinen der knappen macOS-Runner
stundenlang belegt – ein neuer Job bekommt auch eine.

## Microsoft Store und MSIX

Ab GU-5 baut der Release-Lauf neben der ZIP ein **MSIX-Bundle** für den Microsoft Store (`StundenplanWidget-Windows-Store-<windows-version>.msixbundle`, x64 und arm64
in einer Datei). Es liegt wie alle Dateien in `SHA256SUMS.txt` und trägt den [Herkunftsnachweis](#herkunftsnachweis). Es ist
unsigniert: der Store signiert es nach der Prüfung mit einem Microsoft-Zertifikat. Zum Installieren von Hand taugt es nicht, dafür
gibt es die ZIP. Die erste Einreichung und die Zugangsdaten für den Upload: [Microsoft Store](store.md).

- **Identität an einer Stelle:** `windows/paket/identitaet.json` mit zwei Profilen. `test` (Testpaket der CI, selbst signiert) und `store`
  (Name, Publisher, Anzeigename, Herausgeber und Produkt-ID aus Partner Center) unterscheiden sich nur dort und darin, dass `store`
  nicht signiert wird. `manifest.py` und `bauen.ps1` lesen die Datei. Solange das Profil `store` Platzhalter trägt, bricht
  `manifest.py` mit einer klaren Meldung ab; der Release-Lauf macht daraus eine Warnung, baut kein Store-Paket und läuft sonst durch.
- **Version:** Der Store verlangt vier Zahlen, die vierte muss 0 sein, die erste darf nicht 0 sein
  ([Microsoft-Doku](https://learn.microsoft.com/windows/apps/publish/publish-your-app/msix/app-package-requirements#package-version-numbering)).
  Die Windows-Version `X.Y.Z` wird zu `X.Y.(Z·100+99).0`, die Vorabversion `X.Y.Z-beta.N` zu `X.Y.(Z·100+N).0`
  (`python3 tools/versionen.py msix <version>`). So steigen die Nummern mit jeder Windows-Version und Vorabversionen ordnen
  vor der stabilen, wie beim Android-`versionCode`. Beispiele: `2.0.0-beta.9` → `2.0.9.0`, `2.0.0` → `2.0.99.0`,
  `2.0.1-beta.1` → `2.0.101.0`, `2.0.1` → `2.0.199.0`. Grenzen: Z ≤ 654, N ≤ 98 (`msix` bricht sonst ab).
  Auf dem Rechner steht in „Apps“ also eine andere Nummer als im Release; die Release-Version steht in der Info der App.
- **Upload (Job „Microsoft Store“):** nur wenn der Release-Plan eine neue Windows-Version hat (sonst lehnt der Store dieselbe Version ab)
  und erst nach dem Anlegen des GitHub-Releases. Der Job läuft im Environment `microsoft-store` (Schutzregel: Freigabe durch den
  Besitzer, nur Branch `release`); nur dort liegen die vier Secrets. `tools/ci/store_einreichen.py` prüft, ob alle Secrets und die
  Produkt-ID da sind; fehlt eines, meldet es das als Hinweis und beendet sich mit Erfolg, es lädt dann nichts hoch und fällt auf
  nichts zurück. Sonst: `msstore reconfigure`, Telemetrie der CLI aus (`msstore settings --enableTelemetry false`; geht erst nach dem Einrichten),
  dann `msstore publish <Bundle> --appId <Produkt-ID>`.
  `msstore reconfigure` nimmt die Zugangsdaten nur als Argumente (keine Umgebungsvariable, keine Standardeingabe, keine Datei); sie stehen in der
  Argumentliste des Prozesses auf dem für diesen Lauf angelegten Runner und maskiert im Protokoll, nie in einer Befehlszeile der Ausgabe.
- **Store Developer CLI:** Keine fremde Aktion, sondern `tools/ci/msstore_holen.ps1`. Er lädt `MSStoreCLI-win-x64.zip` der Version aus
  `MSSTORE_CLI_VERSION` (oben in `release.yml`) von der Release-Seite des Herstellers, rechnet die SHA-256 nach und vergleicht sie mit dem festen
  Wert `MSSTORE_CLI_SHA256`, prüft die Authenticode-Signatur von `msstore.exe` (gültig, Herausgeber Microsoft Corporation) und bricht bei jeder
  Abweichung ab; vorher wird nichts aus der Datei ausgeführt. Eine neue Version: ZIP laden, `sha256sum` selbst rechnen, mit der Datei
  `MSStoreCLI-win-x64.zip.sha256.txt` derselben Release-Seite vergleichen, beide Werte in `release.yml` ändern.
- **Fehler beim Store-Paket (Grundsatz 5):** Scheitert der Bau im Job `paket`, hält das das Release nicht auf: `release` läuft mit
  `paket` = gescheitert (eine Warnung nennt es), die Prüfsummen entstehen ohne Bundle, und der Job `Microsoft Store` verlangt ein gebautes Paket
  und läuft dann nicht. Das Bundle fehlt dann in diesem Release; der Fehler wird in einem neuen Pull Request behoben, das Paket
  kommt mit dem nächsten Release (zum Prüfen vorher per Trockenlauf).
- **Trockenlauf:** Release → **Run workflow** mit Haken **Trockenlauf** (von jedem Branch) berechnet den Plan, baut das Store-Paket
  und legt es als Artefakt `windows-store` ab. Er legt kein Tag und kein Release an und lädt nichts hoch; die Jobs `build`,
  `release` und `Microsoft Store` laufen dabei nicht. So entsteht auch das Paket für die erste Einreichung von Hand.

## Signaturschlüssel für Android

Android installiert ein Update nur, wenn es mit demselben Schlüssel signiert ist. Ohne eigenen
Schlüssel signiert die CI mit einem jedes Mal neuen Debug-Schlüssel – dann muss man vor jedem
Update deinstallieren. Deshalb vor dem ersten
stabilen Release einmalig einen Schlüssel anlegen und als
Repository-Secrets hinterlegen (**nie** ins Repo):

```bash
keytool -genkeypair -keystore stundenplan.keystore -alias stundenplan -keyalg RSA -keysize 2048 -validity 10000
```

```bash
base64 -w0 stundenplan.keystore > keystore.b64
```

Die Secrets setzt `gh` aus der Datei bzw. nach Eingabe, ohne `echo` und ohne Zwischenablage (so bleibt
nichts in der Shell-Chronik oder in der Zwischenablage):

```bash
gh secret set ANDROID_KEYSTORE_BASE64 -R tgd1975/stundenplan-widget < keystore.b64
gh secret set ANDROID_KEYSTORE_PASSWORD -R tgd1975/stundenplan-widget   # fragt nach dem Wert
gh secret set ANDROID_KEY_ALIAS -R tgd1975/stundenplan-widget           # fragt nach dem Wert: stundenplan
gh secret set ANDROID_KEY_PASSWORD -R tgd1975/stundenplan-widget        # fragt nach dem Wert
```

Danach `keystore.b64` löschen (`stundenplan.keystore` bleibt, siehe unten).

| Secret | Wert |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | Inhalt von `keystore.b64` |
| `ANDROID_KEYSTORE_PASSWORD` | Passwort des Keystores |
| `ANDROID_KEY_ALIAS` | `stundenplan` |
| `ANDROID_KEY_PASSWORD` | Passwort des Schlüssels – bei PKCS12 (seit Java 9 der Standard von `keytool`) dasselbe Passwort wie `ANDROID_KEYSTORE_PASSWORD`; `keytool` fragt dann nur danach |

Der Schlüssel wird nur im Release-Lauf entpackt (`release.yml` reicht die vier Secrets einzeln unter
den Namen `signatur_*` an `ci.yml` weiter, kein `secrets: inherit`) und danach gelöscht, auch bei einem
Fehler. Pull Requests kennen die Secrets nicht: ihre APK trägt immer den Debug-Schlüssel.

**`stundenplan.keystore` samt Passwort unbedingt im Passwortmanager sichern (Datei und Passwort).** Ohne ihn
gibt es kein Update mehr ohne Deinstallation – ein neuer Schlüssel macht jede bestehende Installation
unbrauchbar für Updates.

## Signatur der Mac-App

macOS knüpft die Erlaubnis „StundenplanWidget darf auf den Schlüsselbund zugreifen“ an die Signatur der
App. Eine Ad-hoc-Signatur ist bei jedem Bau anders – nach jedem Update fragt macOS wieder, einmal je
Zugang. Mit einem festen, selbst erzeugten Zertifikat bleibt die Signatur gleich, und die Abfrage
entfällt. Das Zertifikat kostet nichts, ist aber nicht bei Apple beglaubigt – an der Warnung beim
ersten Öffnen ändert es nichts.

**Wie die CI signiert:**

- Der Schritt „Paket bauen“ des Mac-Jobs (`mac/build.sh --paket`) kennt kein Zertifikat und signiert
  ad hoc.
- Danach signiert der Schritt „Fest signieren (nur Release …)“ die fertige App neu und packt das ZIP neu
  (`mac/build.sh --nur-signieren`, Skript `mac/signieren.sh`). Er läuft nur im Release-Lauf
  (`if: inputs.mac_version != ''`) und ist der einzige Schritt, der die Secrets sieht. `release.yml`
  reicht sie einzeln unter den Namen `signatur_mac_*` an `ci.yml` weiter (kein `secrets: inherit`);
  Pull Requests und Läufe auf `main` kennen sie nicht (RF-4, SI-8).
- `signieren.sh` legt einen eigenen Schlüsselbund mit Zufallspasswort an, importiert Schlüssel und
  Zertifikat einzeln als PEM (`security import`), signiert mit `codesign` und löscht Schlüsselbund und
  Arbeitsordner danach – auch bei einem Fehler oder Abbruch. Es braucht nur Werkzeuge des
  Systems (`security`, `codesign`, notfalls `openssl` zum Umwandeln des PEM, wenn macOS das PKCS#8-PEM von
  `openssl req` nicht liest), kein `.p12` und kein Passwort (SI-10). Ist nur eines der beiden Secrets gesetzt, bricht es ab; sind
  beide leer, bleibt es bei ad hoc, und der Release-Lauf warnt (`::warning::`).
- Bei **jedem** Lauf des Mac-Jobs läuft davor die „Signierprobe“ (`tools/ci/mac_signierprobe.sh`): ein
  Wegwerf-Zertifikat, in dem Lauf mit `openssl` erzeugt, geht durch `signieren.sh` auf einer Kopie der App,
  samt `codesign --verify --strict` – so ist der Weg auf dem macOS-Runner durchgespielt, auch ohne die
  echten Secrets. „Paket prüfen“ verlangt im Release-Lauf mit hinterlegtem Zertifikat, dass die Signatur
  nicht ad hoc ist.

**Einmalig anlegen** (auf Linux, ohne Mac; `openssl` und die GitHub CLI `gh`, angemeldet). Alles
zum Kopieren; die Dateien liegen nur in einem neuen Ordner, den der letzte Befehl wieder löscht:

```bash
ordner=$(mktemp -d) && cd "$ordner" && umask 077
openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -keyout schluessel.pem -out zertifikat.pem \
  -subj "/CN=Stundenplan Widget Mac" -addext "basicConstraints=critical,CA:false" \
  -addext "keyUsage=critical,digitalSignature" -addext "extendedKeyUsage=critical,codeSigning"
gh secret set MAC_SIGN_KEY_PEM -R tgd1975/stundenplan-widget < schluessel.pem
gh secret set MAC_SIGN_CERT_PEM -R tgd1975/stundenplan-widget < zertifikat.pem
cd ~ && rm -rf "$ordner"
```

Die Secrets nur so setzen (aus der Datei, nie mit `echo`, nie über die Zwischenablage). Der Ordner
gehört nie ins Repo; `.gitignore` hält `*.pem`, `*.p12`, `*.b64` und `*.keychain-db` zusätzlich draußen.
Das Löschen ist ein gewöhnliches Löschen, kein sicheres Überschreiben – deshalb gilt der Schlüssel als
ersetzbar (siehe unten). Eine Sicherung ist nicht nötig: Geht der Schlüssel verloren, wird einfach ein neuer
erzeugt, mit den Folgen von „Zertifikat wechseln“. Wer trotzdem sichern will, legt beide Dateien nur im
Passwortmanager ab.

Der Schlüssel liegt unverschlüsselt als Secret (wie der Android-Schlüsselspeicher, nur ohne Passwort), weil
macOS die neueren Verschlüsselungen von `openssl pkcs12` nicht liest und die älteren (SHA-1, 3DES) SI-10
verletzen würden.

**Zertifikat wechseln.** Die Erlaubnis im Schlüsselbund hängt am Zertifikat:

- *Planmäßig* (Ablauf nach zehn Jahren, Schlüssel verloren): Die Schritte oben noch einmal ausführen; sie
  überschreiben die Secrets. Beim ersten Update danach fragt der Schlüsselbund einmal je Zugang wieder
  (Anmeldepasswort, „Immer erlauben“); danach bleibt es still.
- *Nach einem Leck* (Verdacht, dass der Schlüssel in fremde Hände kam – Protokolle, ein Rechner, ein Backup):
  sofort tauschen, nicht erst beim nächsten Release (SI-8): Secrets neu setzen und mit dem nächsten Release
  eine neu signierte App ausliefern. Wichtig: Ein neues Zertifikat **entzieht** die schon erteilte
  „Immer erlauben“-Erlaubnis bestehender Einträge **nicht**; wer die App mit dem alten, geleakten Zertifikat
  signiert hat, bekommt weiter ohne Abfrage Zugriff auf diese Einträge. Wer sicher gehen will, löscht in der
  Schlüsselbundverwaltung den Eintrag `de.stundenplanwidget.mac.password` und gibt den Zugang in der App neu
  ein; im Zweifel das WebUntis-Passwort ändern.

**Prüfen** (nach dem ersten Release mit Zertifikat, auf einem Mac): `codesign -dvv StundenplanWidget.app`
zeigt `Authority=Stundenplan Widget Mac` und kein `Signature=adhoc`; ein Update über die App fragt nicht
mehr nach dem Schlüsselbund. Erst dann gilt M-7 als bestätigt – die CI prüft die Logik des Skripts
(`tools/test_mac_signieren.py`), die Signatur mit einem Wegwerf-Zertifikat auf macOS und dass das Release
nicht ad hoc ist, nicht aber das Verhalten des Schlüsselbunds nach einem Update.

## Windows-Signatur

Die EXE in der ZIP ist nicht signiert (Code-Signing-Zertifikate kosten Geld). SmartScreen warnt daher beim
ersten Start; die Anleitung beschreibt das, und wer dem Programm so nicht traut, baut es mit dem .NET-8-SDK selbst
(`windows/README.md`, „Selbst bauen“). Die ZIP steht wie alle Pakete in `SHA256SUMS.txt` und trägt den Herkunftsnachweis.
Das Paket aus dem Microsoft Store dagegen signiert Microsoft nach der Prüfung mit eigenem Zertifikat (kostenlos, ohne Schlüssel bei uns);
es warnt nicht und braucht weder Entwicklermodus noch ein Zertifikat des Nutzers.

## GitHub Pages einrichten

Einmalig unter **Settings → Pages → Build and deployment → Source: GitHub Actions** auswählen.
Danach veröffentlicht `pages.yml` die Website unter
<https://tgd1975.github.io/stundenplan-widget/>.
