---
name: lokal-testen
description: Die Tests von stundenplan-widget auf diesem Linux-Rechner laufen lassen, je Plattform der kürzeste Weg gegen den Mock-Server – Linux, Android (Gradle, Emulator), Swift-Kern und Mac (Docker swift:6.1), Windows (Docker mono:6.12), Website, Werkzeuge, shellcheck – mit den Umgehungen, die hier nötig sind (freie Ports, mehrere Chats, Docker ohne Anmeldehelfer). Verwenden vor jedem Push und wenn eine Plattform ohne eigenes Gerät geprüft werden soll.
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

Nicht mit `pkill -f mock_untis` beenden (trifft die Server anderer Chats). Ausnahme: Die
Windows-Tests verlangen Port **8765** – vorher `ss -ltn | grep ':8765 '`; läuft dort schon ein
Mock eines anderen Chats, ihn mitbenutzen oder warten, nicht beenden.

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

Windows (C# 5 mit Mono, Mock-Server auf 8765; `-define:MOCK` baut die Ausnahme für den Mock-Server nur in
diesen Test-Build, SI-5):

```bash
docker run --rm --network host -e STUNDENPLAN_REPO=/repo -v "$PWD:/repo:ro" -w /repo/windows mono-xvfb sh -c 'mkdir -p /tmp/w && res=""; for f in ../assets/decor/*.png; do res="$res -resource:$f,decor.$(basename $f)"; done; mcs -langversion:5 -define:MOCK -target:winexe -codepage:utf8 -win32icon:app.ico -out:/tmp/w/StundenplanWidget.exe -r:System.dll -r:System.Drawing.dll -r:System.Windows.Forms.dll -r:System.Web.Extensions.dll -r:System.Security.dll $res src/*.cs && mcs -langversion:5 -codepage:utf8 -out:/tmp/w/test.exe -r:/tmp/w/StundenplanWidget.exe -r:System.Web.Extensions.dll -r:System.Drawing.dll -r:System.Windows.Forms.dll tests/*.cs && cd /tmp/w && xvfb-run -n 137 -s "-screen 0 1280x1024x24 -nolisten unix" mono test.exe' 2>&1 | grep -vE '^PASS' | tail
```

Das Image `mono-xvfb` (mono:6.12 mit Xvfb und Schriften, Dockerfile in `docs/entwicklung/bauen.md`) ist nötig, weil `Present`/`Painter`/`Bilder.cs` unter Mono einen X-Server brauchen; Bilder in einen Ordner mit `-e STUNDENPLAN_BILDER=/bilder -v <Ordner>:/bilder`.

Ohne `STUNDENPLAN_REPO` finden die Tests `LICENSE`, `tokens.json` und den Mock-Quelltext nicht (rund 50 Fehler). Belegt
ein anderer Chat Port 8765, bleibt dieser Mock stehen: im Container die Zeile `const string Mock` aus `tests/Test.cs` (und die anderen `tests/*.cs`) mit
`sed` auf einen freien Port umschreiben (Kopie unter `/tmp/w`, nicht im Repo).

Mono prüft nicht alles, was der echte Compiler unter Windows ablehnt; die CI baut mit `csc.exe`.
Die Oberfläche unter Windows prüft niemand lokal – nicht als geprüft melden.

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

iPhone-App und -Widgets, Mac mit Schlüsselbund und Oberfläche, Windows mit `csc.exe`, Emulatoren
mit Android 8, 11 und 15. Im Pull Request schreiben, was lokal lief und was nicht.
