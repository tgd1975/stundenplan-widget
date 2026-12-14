---
name: lokal-testen
description: Die Tests von stundenplan-widget auf diesem Linux-Rechner laufen lassen, je Plattform der kürzeste Weg gegen den Mock-Server – Linux, Android (Gradle, Emulator), Swift-Kern und Mac (Docker swift:6.1), Windows (Docker dotnet/sdk:8.0), Website, Werkzeuge, shellcheck – mit den Umgehungen, die hier nötig sind (freie Ports, mehrere Chats, Docker ohne Anmeldehelfer). Verwenden vor jedem Push und wenn eine Plattform ohne eigenes Gerät geprüft werden soll.
---

# Lokal testen

Ausführlich: `docs/entwicklung/bauen.md`. Was betroffen ist:
`python3 tools/ci_betroffen.py --basis origin/main --kopf HEAD`. Im Worktree arbeiten, Ausgaben
ins Scratchpad (`$S`). Mehrere Chats arbeiten gleichzeitig – deshalb eigene Ports und eigener
Emulator.

## Nie gegen die echte Installation

Auf diesem Rechner laufen die Linux-Widgets des Besitzers mit seinem echten Zugang:
`~/.config/stundenplan-widget`, `~/.local/share/stundenplan-widget`,
`~/.cache/stundenplan-widget`, Autostart und laufende Conkys. Kein Test, kein Hilfsskript, kein
Bildschirmfoto und kein `einstellungen.py` läuft dagegen. `stundenplan.py` rechnet die Pfade
schon beim Import aus. Deshalb setzt du die Ordner, bevor der Prozess startet:

```bash
H="$S/home"; mkdir -p "$H"
env -i PATH="$PATH" HOME="$H" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" \
  XDG_CACHE_HOME="$H/.cache" python3 …
```

In einem eigenen Hilfsskript prüfst du gleich nach dem Import mit `assert`, dass `sp.CONFIG_DIR`
unter `$S` liegt. Conkys des Besitzers beendest du nicht und startest sie nicht neu. Ist es doch
passiert, meldest du es sofort der Regie: was überschrieben ist und was noch läuft. Mit der
echten Installation arbeitet nur der Skill `linux-lokal`, beim Installieren nach dem Merge
(2026-12-08: ein Hilfsskript ohne eigene Ordner hat die Einstellungen des Besitzers
überschrieben).

## Mock-Server

```bash
PORT=$(python3 -c 'import socket; s=socket.socket(); s.bind(("", 0)); print(s.getsockname()[1])')
python3 tools/mock_untis.py "$PORT" > "$S/mock.log" 2>&1 & MOCK=$!
# … Tests …
kill "$MOCK"
```

Nicht mit `pkill -f mock_untis` beenden (trifft die Server anderer Chats). Die Windows-Tests der CI
verlangen Port **8765**; die lokalen Kern-Tests nehmen jeden freien Port (`STUNDENPLAN_MOCK_PORT`), den Mock also wie
oben auf einem freien Port starten.

Tests dürfen nicht vom Tag abhängen: Vor dem Lauf `curl "http://127.0.0.1:$PORT/_config?heute=20261223"` (der Mock
rechnet dann mit dem 23.12.2026) – alles muss grün bleiben. Der Mock hat Weihnachtsferien nur mit `?ferien=1`.

## Je Plattform

| Plattform | Befehl (aus dem Worktree) |
|---|---|
| Linux | `STUNDENPLAN_MOCK=http://127.0.0.1:$PORT python3 -m unittest discover -s linux -p "test_*.py"` |
| Installer | `uvx --from shellcheck-py shellcheck linux/get.sh linux/install.sh 2>&1 \| cat` |
| Werkzeuge | `python3 -m unittest tools/test_versionen.py tools/test_ci_betroffen.py tools/test_ci_skripte.py tools/test_pr_warten.py tools/test_website_bilder.py tools/test_gemeinsam_texte.py` |
| Android | `cd android && ANDROID_HOME=/opt/Android/Sdk ./gradlew --no-daemon test assembleDebug lintDebug -Duntis.mock=http://127.0.0.1:$PORT 2>&1 \| grep -vE '^\s*$\|^> Task' \| tail -30` |
| Swift-Kern (iPhone und Mac) | `docker run --rm --network host -e STUNDENPLAN_MOCK=http://127.0.0.1:$PORT -v "$PWD:/repo:ro" -w /repo/ios/Core swift:6.1 swift test --scratch-path /tmp/build 2>&1 \| grep -E 'error:\|Executed\|failed' \| tail` |
| Mac (ohne Schlüsselbund und Oberfläche) | wie Swift-Kern, mit `-w /repo/mac` |
| Windows | siehe unten |
| Website | `uv run --with-requirements docs/requirements.txt mkdocs build --strict -d "$S/site" 2>&1 \| grep -E 'WARNING\|ERROR\|built' \| cat` und `uv run --with-requirements docs/requirements.txt python -m unittest tools/test_website.py 2>&1 \| tail -3` |

`uv` ist ein Snap: Ausgabe immer durch `| cat`, den Exit-Code mit `${PIPESTATUS[0]}`. Nie
`pip install`.

**Docker mit `:ro`:** Das Repo ist im Container schreibgeschützt, gebaut wird unter `/tmp` im
Container. So legt Docker keine Dateien von root im Worktree an (am 2026-12-07 mit Swift-Kern,
Mac und Mono geprüft).

Windows (.NET 8, WinForms): Auf diesem Rechner ist kein .NET-SDK installiert; es läuft im Container
`mcr.microsoft.com/dotnet/sdk:8.0`. Die Oberfläche, `Painter` (GDI+), DPAPI und die Bilder laufen nur unter Windows (CI),
aber **übersetzen** lässt sich alles auch hier (`EnableWindowsTargeting` steht in `windows/Directory.Build.props`), und der
**Kern mit seinen Tests** läuft wirklich. Repo schreibgeschützt eingehängt, gebaut in einer Kopie unter `/tmp/w`; das Volume
`sp-nuget` hält die Pakete; `CI=true` verlangt die Lock-Dateien wie die CI:

```bash
IMG=mcr.microsoft.com/dotnet/sdk:8.0
RUN() { docker run --rm --network host -v sp-nuget:/nuget -e NUGET_PACKAGES=/nuget -e DOTNET_NOLOGO=1 -e DOTNET_CLI_HOME=/tmp/dn \
  -e STUNDENPLAN_REPO=/tmp/w -e STUNDENPLAN_MOCK_PORT=$PORT -v "$PWD:/repo:ro" $IMG bash -c \
  'mkdir -p /tmp/w && tar -C /repo --exclude=.git -cf - . | tar -C /tmp/w -xf - && cd /tmp/w && export CI=true && '"$1" 2>&1; }
# 1. alles übersetzen (App, Kern allein, Tests) – bei „error“ stimmt der Quelltext nicht
RUN 'for p in StundenplanWidget.csproj kern/Kern.csproj tests/StundenplanWidget.Tests.csproj; do dotnet build windows/$p -c Release | grep -E "error|Build succ|Warn"; done'
# 2. Kern und Tests mit dem Mock auf $PORT (Abschnitte für DPAPI, Zeichnen und Oberfläche fehlen oder sind übersprungen)
RUN 'dotnet test windows/tests/kern/KernTests.csproj 2>&1 | grep -E "Passed:|Failed|Skipped:|FAIL "'
# 3. das Paket (self-contained) lässt sich bauen; die EXE läuft hier nicht
RUN 'dotnet publish windows/StundenplanWidget.csproj -c Release -r win-x64 --self-contained true -o /tmp/pub | tail -2; du -sh /tmp/pub'
```

Der Mock läuft vorher auf `$PORT` (siehe oben, mit `?heute=20261223`). Ein Fehler hier ist meist ein echter; was nur die CI
prüft, steht im nächsten Abschnitt. Schlägt ein Kern-Abschnitt nur ab und zu fehl, ist das ein Befund (kein Rauschen): erst
herausfinden, warum. Die Lock-Dateien (`windows/**/*.packages.lock.json`) ändert nur, wer ein Paket ändert: `dotnet restore` im
Container mit eingehängtem Repo (nicht `:ro`) und danach `chown` auf den eigenen Benutzer.

**Image fehlt:** `docker pull` scheitert hier am fehlenden Anmeldehelfer
(`docker-credential-desktop`). Mit leerer Konfiguration:

```bash
mkdir -p "$S/dockercfg" && echo '{}' > "$S/dockercfg/config.json"
DOCKER_CONFIG="$S/dockercfg" docker pull -q swift:6.1
```

## Android-Emulator

Gerät `stundenplan-test-34` (Android 14) unter `/opt/Android/Sdk`. Erst schauen, ob schon einer
läuft (`/opt/Android/Sdk/platform-tools/adb devices`) – der gehört dann womöglich einem anderen
Chat. Eigenen auf eigenem Port starten:

```bash
export ANDROID_HOME=/opt/Android/Sdk PATH=/opt/Android/Sdk/platform-tools:$PATH ANDROID_SERIAL=emulator-5580
$ANDROID_HOME/emulator/emulator -avd stundenplan-test-34 -port 5580 -no-window -gpu swiftshader_indirect -noaudio -no-boot-anim -no-snapshot -read-only > "$S/emu.log" 2>&1 &
adb wait-for-device && until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 5; done
cd android && ./gradlew --no-daemon connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.mock=http://10.0.2.2:$PORT
adb emu kill
```

Das Warten auf den Start mit Monitor oder im Hintergrund, nicht im Vordergrund (dauert 1–3
Minuten). `-read-only` erlaubt einen zweiten Emulator desselben Geräts. Andere Android-Versionen
(8, 11, 15) prüft die CI im Pull Request.

## Was nur die CI kann

iPhone-App und -Widgets, Mac mit Schlüsselbund und Oberfläche, Windows (Oberfläche, Zeichnen und Bilder, DPAPI,
Startprobe der ZIP mit eigener Laufzeit – alles auf `windows-latest`), Emulatoren
mit Android 8, 11 und 15. Im Pull Request schreiben, was lokal lief und was nicht.
