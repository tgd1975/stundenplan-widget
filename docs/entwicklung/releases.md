# CI und Releases

## Workflows

| Datei | Wann | Was |
|---|---|---|
| `.github/workflows/ci.yml` | jeder Push und Pull Request | Linux-Tests, Windows-Build + Tests auf `windows-latest` (echter .NET-Framework-Compiler), Android-Build + Unit-Tests, iPhone auf `macos-15`: Kern-Tests (`swift test`), Simulator-Build, Bildschirmfotos hell/dunkel (Artefakt `ios-bildschirmfotos`), unsignierte IPA; Doku-Build mit `--strict` |
| `.github/workflows/android-emulator.yml` | Änderungen unter `android/` | Geräte-Tests im Emulator mit Android 8.0, 11 und 15: Abruf auf dem Gerät, Zugang einrichten wie ein Nutzer, App öffnen, Hintergrundabruf, Widget-Zeilen; bei Fehlern Logcat und Absturzbericht im Log |
| `.github/workflows/release.yml` | Tag `v*` (z. B. `v2.0.0`) oder von Hand gestartet | ruft die CI auf und veröffentlicht ein GitHub-Release mit APK, Windows-ZIP, iPhone-IPA und Linux-Paket |
| `.github/workflows/pages.yml` | Push auf `main` mit Änderungen an `docs/` oder `mkdocs.yml` | baut die Website (nur die Anleitung) und veröffentlicht sie auf GitHub Pages |

Alle Tests laufen in der CI gegen `tools/mock_untis.py`.

## Ein Release erstellen

Zuerst sicherstellen, dass die CI auf `main` grün ist. Dann einer von zwei Wegen:

**Im Browser**

1. Auf GitHub **Actions → Release → Run workflow** öffnen.
2. Branch `main` lassen, Version eintragen (z. B. `2.0.0` oder `2.1.0-beta.1`).
3. **Run workflow** – der Workflow baut alles und legt Tag und Release an.

**Mit Git**

```bash
git tag -a v2.0.0 -m "Version 2.0.0"
```
```bash
git push origin v2.0.0
```

Die Versionshinweise werden aus den Commits seit dem letzten Release erzeugt und lassen sich
danach auf GitHub bearbeiten. Ein Release, das schon auf GitHub angelegt ist, bekommt die
Dateien nur angehängt.

Versionsnummern: `vMAJOR.MINOR.PATCH`. Android übernimmt `versionName` aus dem Tag und
`versionCode` aus der fortlaufenden Workflow-Nummer; Tags mit Bindestrich (`v2.1.0-beta.1`) werden
als Vorabversion markiert.

## Release-Dateien

| Datei | Inhalt |
|---|---|
| `StundenplanWidget-<version>.apk` | Android-App |
| `StundenplanWidget-Windows-<version>.zip` | `StundenplanWidget.exe`, Quellcode, `build.cmd`, Anleitung |
| `StundenplanWidget-iOS-<version>.ipa` | iPhone-App mit Widgets, unsigniert (ad hoc mit App-Group-Entitlement) – zum Installieren mit AltStore oder Sideloadly |
| `stundenplan-widget-linux-<version>.tar.gz` | `linux/` mit Schmuckbildern und `install.sh` |
| `SHA256SUMS.txt` | Prüfsummen |

## Signaturschlüssel für Android

Android installiert ein Update nur, wenn es mit demselben Schlüssel signiert ist. Ohne eigenen
Schlüssel signiert die CI mit einem jedes Mal neuen Debug-Schlüssel – dann muss man vor jedem
Update deinstallieren. Deshalb vor dem ersten Release einmalig einen Schlüssel anlegen und als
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
