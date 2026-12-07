# Branches, CI und Releases

## Branches und Pull Requests

- `main` ist geschützt: Änderungen kommen nur über einen **Pull Request** hinein, auch vom
  Besitzer. Direktes Pushen ist gesperrt.
- Gearbeitet wird auf kurzlebigen Branches `<typ>/<kurzname>`, z. B. `fix/android-speichern`,
  `feat/widget-mensa`, `docs/anleitung-linux`. Ein Branch = ein Thema.
- Der PR darf erst gemergt werden, wenn alle Pflichtprüfungen grün sind (siehe unten).
- Gemergt wird mit **Merge-Commit** (Squash und Rebase sind abgeschaltet), damit jeder Commit
  mit seinem Typ erhalten bleibt. Der Branch wird nach dem Merge gelöscht.
- **Jeder Merge auf `main` erzeugt ein Release**, sobald sich mindestens ein Artefakt geändert
  hat. Wer mehrere Änderungen in einem Release haben will, sammelt sie in einem PR.

## Commit-Nachrichten

Erste Zeile im Format [Conventional Commits](https://www.conventionalcommits.org/de/v1.0.0/),
Text auf Deutsch:

```text
<typ>(<bereich>)!: <was sich ändert>
```

- **Typ** (Pflicht): `feat`, `fix`, `perf`, `refactor`, `build`, `revert`, `style`, `chore`,
  `test`, `docs`, `ci`.
- **Bereich** (freiwillig, zur Lesbarkeit): `android`, `windows`, `linux`, `docs`, `ci`, mehrere
  mit Komma. Welches Artefakt betroffen ist, entscheiden die **geänderten Dateien**, nicht der
  Bereich.
- **`!`** oder eine Zeile `BREAKING CHANGE: …` im Text markiert eine inkompatible Änderung.

Beispiele: `fix(android): Absturz beim Speichern auf Android 14 behoben`,
`feat(windows,linux): Widget „Mensa“`, `feat(android)!: Android 8 nicht mehr unterstützt`.

Die Prüfung **Versionen** im PR lehnt Commits ab, die nicht in diesem Format sind (Merge-Commits
ausgenommen). Korrigieren mit `git rebase -i` und `reword`, dann `git push --force-with-lease`.

## Versionen

Jedes Artefakt hat seine eigene Versionsnummer `X.Y.Z`; das Release hat eine Sammelversion.
Gespeichert sind sie nur als Git-Tags – es gibt keine Versionsdatei und keine Bot-Commits:

| Tag | Bedeutung |
|---|---|
| `vX.Y.Z` | Release (Sammelversion), daran hängt das GitHub-Release |
| `android-vX.Y.Z` | Android-App (APK) |
| `windows-vX.Y.Z` | Windows-Paket (ZIP) |
| `linux-vX.Y.Z` | Linux-Paket (tar.gz) |

### Wann ist ein Artefakt geändert?

Wenn ein Commit seit dem letzten Release eine Datei ändert, die in sein Paket eingeht:

| Artefakt | zählt | zählt nicht |
|---|---|---|
| Android | `android/` | `android/app/src/test/`, `android/app/src/androidTest/`, `android/README.md` |
| Windows | `windows/`, `assets/decor/`, `LICENSE` | `windows/tests/` |
| Linux | `linux/`, `assets/decor/`, `LICENSE` | `linux/test_stundenplan.py` |

Website (`docs/`), `tools/`, `.github/`, `README.md` und Tests ändern kein Artefakt. Ein PR, der
nur sie ändert, erzeugt **kein Release**.

### Was hebt welche Stelle?

Pro Artefakt zählt die höchste Stufe aller Commits, die es ändern:

| Stufe | Version | ausgelöst durch | Beispiele |
|---|---|---|---|
| **Major** | `X+1.0.0` | `!` nach Typ/Bereich oder `BREAKING CHANGE:` | Einstellungen oder gespeicherte Zugänge einer älteren Version werden nicht mehr übernommen und müssen neu eingegeben werden; eine Systemversion wird nicht mehr unterstützt (Android-`minSdk`, Windows/.NET Framework, Python, Conky); ein Widget oder eine Funktion fällt weg; ein Update geht nur nach Deinstallation (z. B. neuer Android-Signaturschlüssel) |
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

Erste stabile Version: Solange es kein Release `vX.Y.Z` gibt, wird das erste Release `2.0.0`, und
alle drei Artefakte starten mit `2.0.0` (die Vorabversion `v2.0.0-beta.1` geht voraus).

### Wo die Version im Artefakt steht

| Artefakt | Stelle |
|---|---|
| Android | `versionName` = Version, `versionCode` = X·1 000 000 + Y·1 000 + Z (z. B. `2.3.0` → 2003000) |
| Windows | `AssemblyVersion`/`AssemblyFileVersion` = `X.Y.Z.0` (beim Bauen eingetragen) |
| Linux | Datei `VERSION` im Paket |
| alle | Dateiname im Release |

Ein Release enthält immer alle drei Dateien; ein unverändertes Artefakt wird mit seiner
bisherigen Version neu gebaut.

## Ablauf

```text
Branch → PR auf main → CI + Versionen + Emulator grün → Merge-Commit
       → Release-Workflow: Versionen berechnen → mit diesen Versionen bauen und testen
       → Tags setzen → GitHub-Release mit Dateien, Prüfsummen und Notizen
```

| Datei | Wann | Was |
|---|---|---|
| `.github/workflows/ci.yml` | jeder Pull Request; vom Release-Workflow aufgerufen | Linux-Tests, Windows-Build + Tests auf `windows-latest` (echter .NET-Framework-Compiler), Android-Build + Unit-Tests + Lint, Doku-Build mit `--strict`; im PR zusätzlich **Versionen**: Commit-Format prüfen und zeigen, welche Versionen der Merge ergibt |
| `.github/workflows/android-emulator.yml` | jeder Pull Request (Emulator nur, wenn Android betroffen ist) | Geräte-Tests im Emulator mit Android 8.0, 11 und 15; der Job **Emulator** fasst zusammen |
| `.github/workflows/release.yml` | jeder Push auf `main` (= Merge eines PR), von Hand startbar | `tools/versionen.py plan` → `ci.yml` mit den Versionen → Tags → Release |
| `.github/workflows/pages.yml` | Push auf `main` mit Änderungen an `docs/` oder `mkdocs.yml` | baut die Website (nur die Anleitung) und veröffentlicht sie auf GitHub Pages |

Pflichtprüfungen für `main`: Versionen, Linux (Python 3.10), Linux (Python 3.13), Windows (.NET
Framework csc), Android, Dokumentation, Emulator.

Die Release-Notizen schreibt `tools/versionen.py`: Tabelle der Versionen und pro geändertem
Artefakt die Commits, gruppiert nach Inkompatibel, Neu, Behoben und geändert.

Lokal nachrechnen, was der nächste Merge ergäbe:

```bash
python3 tools/versionen.py plan
```

Schlägt ein Release fehl, im Release-Lauf **Re-run failed jobs** wählen. Schon gesetzte Tags
werden übersprungen, ein schon angelegtes Release bekommt die Dateien angehängt.

## Release-Dateien

| Datei | Inhalt |
|---|---|
| `StundenplanWidget-<android-version>.apk` | Android-App |
| `StundenplanWidget-Windows-<windows-version>.zip` | `StundenplanWidget.exe`, Quellcode, `build.cmd`, Anleitung |
| `stundenplan-widget-linux-<linux-version>.tar.gz` | `linux/` mit Schmuckbildern, `install.sh` und `VERSION` |
| `SHA256SUMS.txt` | Prüfsummen |

## Signaturschlüssel für Android

Android installiert ein Update nur, wenn es mit demselben Schlüssel signiert ist. Ohne eigenen
Schlüssel signiert die CI mit einem jedes Mal neuen Debug-Schlüssel – dann muss man vor jedem
Update deinstallieren – bei einem Release nach jedem Merge also ständig. Deshalb vor dem ersten
stabilen Release einmalig einen Schlüssel anlegen und als
Repository-Secrets hinterlegen (**nie** ins Repo):

```bash
keytool -genkeypair -keystore stundenplan.keystore -alias stundenplan -keyalg RSA -keysize 2048 -validity 10000
```

```bash
base64 -w0 stundenplan.keystore > keystore.b64
```

Unter **Settings → Secrets and variables → Actions** anlegen:

| Secret | Wert |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | Inhalt von `keystore.b64` |
| `ANDROID_KEYSTORE_PASSWORD` | Passwort des Keystores |
| `ANDROID_KEY_ALIAS` | `stundenplan` |
| `ANDROID_KEY_PASSWORD` | Passwort des Schlüssels |

Den Keystore sicher aufbewahren (Passwortmanager/Backup) – geht er verloren, können Nutzer nur
nach Deinstallation updaten.

## Windows-Signatur

Die EXE ist nicht signiert (Code-Signing-Zertifikate kosten Geld). SmartScreen warnt daher beim
ersten Start; die Anleitung beschreibt das, und `build.cmd` erlaubt das Selbstkompilieren.

## GitHub Pages einrichten

Einmalig unter **Settings → Pages → Build and deployment → Source: GitHub Actions** auswählen.
Danach veröffentlicht `pages.yml` die Website unter
<https://tgd1975.github.io/stundenplan-widget/>.
