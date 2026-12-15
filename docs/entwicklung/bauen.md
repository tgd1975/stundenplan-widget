# Bauen und Testen

Alle Tests laufen gegen `tools/mock_untis.py`, einen nachgebauten WebUntis-Server mit fiktiven
Daten:

```bash
python3 tools/mock_untis.py 8765
python3 tools/mock_untis.py --port 8765 --warten   # im Hintergrund; kehrt zurück, sobald er antwortet (CI: tools/ci/mock_starten.sh)
```

| Konto | Passwort | Kinder |
|---|---|---|
| `max` (Schülerkonto) | `geheim` | Max Muster, 8b |
| `eltern` (Eltern-Konto) | `geheim` | Max Muster, 8b · Mia Muster, 5a |

Schule `gym-musterstadt`, Server `http://127.0.0.1:8765`. Hilfsendpunkte: `GET /_log` (empfangene
Anfragen mit Headern), `GET /_config?examsRest=403` (REST-Tests abschalten → Rückfall prüfen).
Hausübungen und Tests liegen relativ zum heutigen Datum; `GET /_config?heute=20261223` setzt „heute“ im
Mock (so lässt sich prüfen, ob ein Test vom Tag abhängt, an dem er läuft). Der Mock hat standardmäßig keine Ferien:
`GET /_config?ferien=1` schaltet die Weihnachtsferien 23.12.2026 bis 6.1.2027 ein (ohne Stunden), `ferien=0`
wieder aus. Tests schreiben die Ferientermine des Mocks nicht ab.

Fehlerfälle für die Tests des Abrufs schaltet `GET /_config?…` ein, zurück mit `reset=1`; die Liste steht im Kopf
von `tools/mock_untis.py`. Zum Beispiel `fehler=rest/view/v1/exams:401:1` (ein 401 auf diesen Pfad), `fehler=getTimetable:rpc-7004`
(JSON-RPC-Fehler), `fehler=…:abbruch` (Verbindung ohne Antwort), `homeworkRest=403`, `messagesRest=403`, `news=404`,
`examsDeleted=1`, `namenLeer=1`, `classregElement=0`, `ungueltigesDatum=1`; `/_log` nennt je `getTimetable` den
Zeitraum (`span`) und je `getClassregEvents`, ob ein Element dabei war (`element`).

Klassenbucheinträge liefert der Mock zuerst über `api/classreg/classregevents` (die Zeilen kommen mit Zahl- und mit
ISO-Datum). `classregWeb=404` (auch 400, 403, 405) weist den Web-Abruf ab: dann antwortet der Rückfall `getClassregEvents`;
`classreg=0` schaltet diesen auf `-32601` – beides zusammen ergibt „Klassenbuch nicht freigegeben“. `classregFremd=1` hängt
eine Zeile eines anderen Kindes und eine ohne `studentId` an. Die Startseite `/WebUntis/` nennt die Version 2027.5.4 in
den Adressen ihrer Skripte; `startseite=0` antwortet 404, `startseite=2` liefert eine Seite ohne Version, `startseite=3` leitet mit 302 auf
`http://127.0.0.1:<Port>/WebUntis/static/2027.5.4/` um (SI-5: ein Client ohne Weiterleitungen ruft das Ziel nie ab). `/_log`
nennt je Web-Abruf des Klassenbuchs `von` und `bis` (Tage vor „heute“ des Mocks, erwartet 60 und 0). Die Version steht in
`gemeinsam/fiktiv.json` (`webuntis_version`).

## Linux

```bash
STUNDENPLAN_MOCK=http://127.0.0.1:8765 python3 -m unittest discover -s linux -p "test_*.py"
```

`test_gemeinsam.py` darunter prüft die Referenz gegen die gemeinsamen Testfälle (siehe unten) und braucht keinen
Mock-Server.

Ausprobieren ohne Installation – **nie mit der echten Umgebung**: `stundenplan.py` legt Einstellungen
(`XDG_CONFIG_HOME`), Daten (`XDG_DATA_HOME`) und Zwischenspeicher (`XDG_CACHE_HOME`) unter `~` an und
spricht den echten Schlüsselbund an. Wer nur zwei der Ordner umbiegt, überschreibt trotzdem die Daten
einer laufenden Installation. Deshalb alles umbiegen und mit `env -i` starten – das entfernt auch
`DBUS_SESSION_BUS_ADDRESS`, der Schlüsselbund bleibt unerreichbar, und es wird kein Passwort
gespeichert:

```bash
H=$(mktemp -d)    # eigener Ordner statt des echten ~
env -i PATH="$PATH" HOME="$H" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" \
  XDG_CACHE_HOME="$H/.cache" python3 linux/stundenplan.py setup
```

Ohne Schlüsselbund speichert das Programm nichts (kein Rückfall, [SI-1](sicherheit.md)); der Befehl
zeigt dann die Meldung dazu. Gegen den Mock-Server (`http://`) laufen nur die Tests oben: sie ersetzen
`untis.url_allowed` selbst – im Programm gibt es dafür keinen Schalter, die Widgets lehnen `http://` ab
([SI-5](sicherheit.md)). Wer Skripte schreibt, die das Modul importieren, prüft gleich nach dem Import mit `assert`, dass `stundenplan.CONFIG_DIR`, `DATA_DIR`
und `CACHE_DIR` unter dem eigenen Ordner liegen.

## Gemeinsame Testfälle und fiktive Daten

Was alle Plattformen gleich können müssen, steht einmal in `gemeinsam/` (Aufbau: `gemeinsam/README.md`):
Testfälle zu den Regeln, zum Auslesen der Antworten und zu den Festen, dazu die fiktiven Namen des Mocks. Die
erwarteten Ergebnisse rechnet die Python-Referenz; `tools/gemeinsam.py` schreibt sie:

```bash
uv run tools/gemeinsam.py            # neu erzeugen, danach den Diff von gemeinsam/ ansehen
uv run tools/gemeinsam.py --pruefen  # meldet jede Datei, die nicht zum Code passt (läuft im Linux-Job der CI)
```

Wer `linux/untis.py` oder `linux/feste.py` ändert, erzeugt neu und gibt den Diff mit in den Pull Request: Jede
geänderte Erwartung ist sichtbar, und jede Plattform, die nicht nachzieht, wird rot.

## Windows

Die App ist ein .NET-8-Programm (`net8.0-windows`, WinForms; Projekte in `windows/`, Überblick in
[windows/README.md](../../windows/README.md)). Gebaut wird mit dem [.NET-8-SDK](https://dotnet.microsoft.com/download/dotnet/8.0).
Unter Windows:

```bat
cd windows
dotnet build StundenplanWidget.csproj -c Release
dotnet publish StundenplanWidget.csproj -c Release -r win-x64 --self-contained true -o paket
```

`publish` ist das Paket der ZIP: das Programm mit der Laufzeit (rund 150 MB, gezippt rund 64 MB). `build` allein braucht ein
installiertes .NET 8. Die Pakete (nur `System.Security.Cryptography.ProtectedData` von Microsoft für DPAPI, dazu im Testprojekt
MSTest) stehen mit fester Version in `windows/**/*.packages.lock.json`; die CI und `CI=true` verlangen genau diesen Stand
(`RestoreLockedMode`). Ein Paket ändern: `dotnet restore`, die Lock-Datei mit committen.

Tests (Mock-Server auf Port 8765 muss laufen; `python3 tools/mock_untis.py 8765`). Sie brauchen einen eigenen Test-Build mit
dem Compiler-Schalter `MOCK`: nur er enthält die Ausnahme für den Mock-Server (`http://127.0.0.1`, [SI-5](sicherheit.md));
das ausgelieferte Programm hat sie nicht, und `StundenplanWidget.csproj` setzt `MOCK` nie – das tut allein
`tests/StundenplanWidget.Tests.csproj`:

```bat
cd windows
tests\ci.cmd
```

`ci.cmd` baut den Kern allein (`kern/Kern.csproj`, ohne WinForms und System.Drawing) und ruft `dotnet test` auf. Die CI macht
dasselbe auf `windows-latest` und prüft zusätzlich, dass das Paket den Schalter nicht enthält, und startet die ZIP
(Startprobe, Artefakt `windows-zip-start`). Bilder der Widgets gehen mit `STUNDENPLAN_BILDER` in einen Ordner.

### Auf dem Linux-Rechner (Docker, ohne Windows)

Ein .NET-SDK ist hier nicht installiert, es läuft im Container `mcr.microsoft.com/dotnet/sdk:8.0` (einmal laden;
ohne Anmeldehelfer siehe Skill `lokal-testen`). Das Repo kommt schreibgeschützt hinein, gebaut wird in einer Kopie. Ein
Docker-Volume `sp-nuget` hält die geladenen Pakete:

```bash
# übersetzen: App, Kern und alle Tests (die Oberfläche läuft hier nicht, aber ein Fehler im Quelltext fällt auf)
docker run --rm -v sp-nuget:/nuget -e NUGET_PACKAGES=/nuget -e DOTNET_NOLOGO=1 -v "$PWD:/repo:ro" mcr.microsoft.com/dotnet/sdk:8.0 bash -c \
  'mkdir /tmp/w && tar -C /repo --exclude=.git -cf - . | tar -C /tmp/w -xf - && cd /tmp/w/windows && export CI=true && for p in StundenplanWidget.csproj kern/Kern.csproj tests/StundenplanWidget.Tests.csproj; do dotnet build $p -c Release || exit 1; done'
```

Der **Kern mit seinen Tests** läuft dort wirklich (Mock-Server auf dem Rechner, `--network host`; gleiche Regeln wie unter Windows;
ohne Abschnitte für DPAPI, Zeichnen und Oberfläche – die laufen nur in der CI):

```bash
PORT=$(python3 -c 'import socket; s=socket.socket(); s.bind(("", 0)); print(s.getsockname()[1])')
python3 tools/mock_untis.py "$PORT" > "$S/mock.log" 2>&1 & MOCK=$!
curl "http://127.0.0.1:$PORT/_config?heute=20261223"
docker run --rm --network host -e STUNDENPLAN_REPO=/tmp/w -e STUNDENPLAN_MOCK_PORT=$PORT -v sp-nuget:/nuget -e NUGET_PACKAGES=/nuget -e DOTNET_NOLOGO=1 -v "$PWD:/repo:ro" \
  mcr.microsoft.com/dotnet/sdk:8.0 bash -c 'mkdir /tmp/w && tar -C /repo --exclude=.git -cf - . | tar -C /tmp/w -xf - && cd /tmp/w && dotnet test windows/tests/kern/KernTests.csproj' 2>&1 | tail -30
kill "$MOCK"
```

Nicht lokal prüfbar (nur die CI auf `windows-latest`): die Oberfläche, `Painter` und die Bilder (GDI+), DPAPI, die ZIP mit
ihrer Laufzeit. `dotnet publish -r win-x64 --self-contained true` lässt sich im Container ausführen, die EXE nicht.

> [!NOTE]
> Der Quelltext in `windows/src` ist in schlichtem C# geschrieben, weil er für den alten Compiler (C# 5) entstand. Das ist kein
> Zwang mehr; neuer Code darf die Sprache von .NET 8 nutzen.

## Android

Mit Android Studio (Meerkat oder neuer) den Ordner `android/` öffnen. Kommandozeile mit
Android-SDK (Plattform 35):

```bash
cd android && ./gradlew test assembleDebug
```

Mit Integrationstests gegen den Mock-Server:

```bash
cd android && ./gradlew test -Duntis.mock=http://127.0.0.1:8765
```

Geräte-Tests (Emulator oder angeschlossenes Handy, Mock-Server auf dem Rechner):

```bash
cd android && ./gradlew connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.mock=http://10.0.2.2:8765
```

`10.0.2.2` ist im Emulator der Rechner selbst; nur Debug-Builds erlauben dafür unverschlüsseltes
HTTP (`app/src/debug/`). Stürzt die App ab, steht der Bericht in `files/crash.txt` und erscheint
beim nächsten Öffnen der App.

So wie in der CI, mit schon gebauten APKs und ohne Gradle im Emulator:

```bash
cd android && ./gradlew assembleDebug assembleDebugAndroidTest && cd ..
tools/ci/android_tests.sh android/app/build/outputs/apk http://10.0.2.2:8765 android/app/build/reports/androidTests
```

Der Sperrbildschirm (Android 16 QPR2, GU-10) lässt sich nur mit einem Abbild der API 36.1 prüfen
(`sdkmanager 'system-images;android-36.1;google_apis;x86_64'`, mit Root, also `google_apis`, nie `google_apis_playstore`).
Der Emulator braucht dafür mehr als 7 GB freien Platz für sein Benutzerverzeichnis; `ANDROID_AVD_HOME` nicht unter `/tmp`.
Dann `tools/ci/android_sperrbildschirm.sh android/app/build/outputs/apk <Ausgabeordner>`: öffnet die Auswahl „Lock screen
widgets“, prüft sie gegen den Quelltext (`tools/ci/sperrbildschirm_pruefen.py`) und fotografiert hell und dunkel. Im Emulator
schaltet das Skript die Widgets am Sperrbildschirm selbst ein (sie sind dort aus); einen PIN setzt es auch. Nur für den Emulator.

### Emulator ohne Android Studio

Voraussetzungen: Android-SDK mit `emulator`, `platform-tools` und einem System-Image, z. B.
`system-images;android-34;google_apis;x86_64` (installieren mit `sdkmanager`), und KVM
(`/dev/kvm`, Benutzer in der Gruppe `kvm`). `ANDROID_HOME` zeigt auf das SDK, im Folgenden
z. B. `/opt/Android/Sdk`.

Einmalig ein Gerät anlegen (liegt dann in `~/.android/avd/`):

```bash
avdmanager create avd -n stundenplan-test-34 -k "system-images;android-34;google_apis;x86_64" -d pixel_6
```

Mock-Server und Emulator ohne Fenster starten, auf das Hochfahren warten (dauert unter einer
Minute):

```bash
python3 tools/mock_untis.py 8765 &
```

```bash
$ANDROID_HOME/emulator/emulator -avd stundenplan-test-34 -no-window -gpu swiftshader_indirect -noaudio -no-boot-anim -no-snapshot &
```

```bash
adb wait-for-device && until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 5; done
```

Dann laufen die Geräte-Tests oben und [die Bilder der Widgets](#bilder-der-android-widgets).
Läuft mehr als ein Emulator oder ein Handy, vorher `export ANDROID_SERIAL=emulator-5554` (Name aus
`adb devices`). Beenden:

```bash
adb emu kill
```

Gerät wieder löschen: `avdmanager delete avd -n stundenplan-test-34`.

### Farben und App-Symbol

Die Farben stehen in `res/values*/colors.xml` unter den Namen der Tokens aus
`docs/gestaltung/tokens.json`, die saisonalen in `core/Feste.kt` und `res/drawable*/bg_*.xml`;
`GestaltungTest` vergleicht sie mit `tokens.json`. Das adaptive App-Symbol (farbig und einfarbig)
erzeugt `python3 tools/make_android_icon.py` aus `docs/gestaltung/app-symbol.svg`.

### Signatur der Release-APK

Ohne eigenen Schlüssel wird die Release-APK mit dem Debug-Schlüssel signiert; siehe
[Branches, CI und Releases](releases.md#signaturschlüssel-für-android).

## iPhone

**Datenkern** (`ios/Core`, Swift-Paket ohne UIKit) – auf dem Mac oder unter Linux mit Swift 5.9+:

```bash
cd ios/Core && STUNDENPLAN_MOCK=http://127.0.0.1:8765 swift test
```

Ohne Swift unter Linux geht es mit dem offiziellen Docker-Image (Mock-Server läuft auf dem Rechner):

```bash
docker run --rm --network host -e STUNDENPLAN_MOCK=http://127.0.0.1:8765 -v "$PWD:/repo:ro" -w /repo/ios/Core swift:6.1 swift test --scratch-path /tmp/build
```

**App und Widgets** brauchen einen Mac mit Xcode 16 und [XcodeGen](https://github.com/yonaskolb/XcodeGen)
(die `.xcodeproj` ist nicht eingecheckt):

```bash
brew install xcodegen && cd ios && xcodegen generate && open Stundenplan.xcodeproj
```

Zum Ausprobieren auf dem eigenen iPhone in Xcode unter *Signing & Capabilities* bei beiden Targets
das eigene Team wählen; die App Group `group.de.stundenplanwidget.app` legt Xcode dann an (bei
kostenlosem Konto ggf. umbenennen – App und Widgets lesen die Kennung aus `ALTAppGroups` bzw.
nehmen die Voreinstellung). Ohne Mac baut die CI (`macos-15`) Simulator-Version und IPA und
legt Bildschirmfotos der Widget-Vorschau in hell und dunkel ab. Die Vorschau lässt sich auch im
Simulator mit Startargumenten öffnen: `-preview medium|large`, `-preview-kinds timetable,all`,
`-preview-theme saisonal`, `-preview-zeit 2026-12-07T10:40` (feste Uhrzeit). „Nächste Stunde“ (`-preview-kinds next`)
zeigt die Vorschau klein und mittel untereinander; die CI fotografiert sie zu sechs Tageszeiten.

Das App-Symbol erzeugt `uv run tools/make_ios_icon.py`. Es zeichnet noch das alte Motiv und wird mit TD-20
(iPhone-Gestaltung) auf das aktuelle umgestellt; bis dahin weicht es vom Android-Symbol ab.

## Mac

Auf einem Mac mit macOS 13 oder neuer, nur mit den Command Line Tools (`xcode-select --install`):

```bash
mac/build.sh && open mac/dist/StundenplanWidget.app
```

`mac/build.sh --paket` baut für Apple Silicon und Intel und packt das ZIP wie im Release. Tests
(mit Xcode, wegen XCTest; Mock-Server läuft):

```bash
cd mac && STUNDENPLAN_MOCK=http://127.0.0.1:8765 swift test
```

Ohne Mac laufen die Teile ohne Schlüsselbund und Oberfläche unter Linux mit dem Docker-Image:

```bash
docker run --rm --network host -e STUNDENPLAN_MOCK=http://127.0.0.1:8765 -v "$PWD:/repo:ro" -w /repo/mac swift:6.1 swift test --scratch-path /tmp/build
```

Alles Weitere baut und prüft die CI (`macos-15`) und legt Bildschirmfotos hell und dunkel als
Artefakt `mac-bildschirmfotos` ab. Aufbau und Startargumente:
[mac/README.md](https://github.com/tgd1975/stundenplan-widget/blob/main/mac/README.md).

## Abdeckung messen

Was die CI misst und welche Regeln gelten: [Mitmachen](mitmachen.md#abdeckung). Lokal geht es je Plattform so (Mock-Server
läuft wie bei den Tests; Ausgaben ins Scratchpad). `tools/ci/abdeckung.py einlesen` macht aus dem Bericht die gemeinsame
Form, `auswerten --berichte <Ordner>` zeigt die Zahlen und prüft die Vollständigkeit (die Ratsche braucht
`--basis-zahlen`, den Vergleichswert von `main`, die neuen Zeilen `--diff <Basis> <Kopf>` mit `--pflicht`):

```bash
# Python (coverage.py in der festen Version aus tools/ci/requirements-abdeckung.txt; Python 3.11 oder neuer)
uv run --no-project --with-requirements tools/ci/requirements-abdeckung.txt python -m coverage run --source=linux --omit='linux/test_*' -m unittest discover -s linux -p 'test_*.py'
uv run --no-project --with-requirements tools/ci/requirements-abdeckung.txt python -m coverage json -o coverage-linux.json
python3 tools/ci/abdeckung.py einlesen --plattform linux --format coverage-json --aus abdeckung/linux.json coverage-linux.json
# Android: Kover schreibt android/core/build/reports/kover/report.xml und android/app/build/reports/kover/reportDebug.xml
cd android && ./gradlew --no-daemon testDebugUnitTest :core:koverXmlReport :app:koverXmlReportDebug -Duntis.mock=http://127.0.0.1:8765
# Swift (Docker): im Container swift test --enable-code-coverage und llvm-cov export -format=lcov, siehe den Job „Swift (Linux)“ in ci.yml
# Windows: windows\tests\ci.cmd mit gesetztem STUNDENPLAN_ABDECKUNG (Ordner für die Cobertura-Berichte von coverlet)
```

## Docker

Die Container für Swift und .NET hängen das Repo schreibgeschützt ein (`:ro`) und bauen unter
`/tmp` im Container. So legt Docker keine Dateien von root im Arbeitsverzeichnis an.

Scheitert `docker pull` an einem Anmeldehelfer, den es nicht gibt (zum Beispiel
`docker-credential-desktop` nach dem Entfernen von Docker Desktop), hilft eine leere
Konfiguration nur für diesen Aufruf:

```bash
mkdir -p /tmp/dockercfg && echo '{}' > /tmp/dockercfg/config.json
DOCKER_CONFIG=/tmp/dockercfg docker pull swift:6.1
```

## Dokumentation

```bash
uv run --with-requirements docs/requirements.txt mkdocs serve
```

Dann <http://127.0.0.1:8000> öffnen. `mkdocs build --strict` prüft Links,
`python3 -m unittest -v tools/test_website.py` die Vorgaben der [Website](website.md).

Die Website enthält nur die Anleitung; `docs/entwicklung/`, `docs/DESIGN.md` und
`docs/gestaltung/README.md` sind in `mkdocs.yml` ausgeschlossen und werden direkt auf GitHub gelesen.

## Logo

```bash
uv run tools/make_logo.py
```

Schreibt Logo, Bildmarke, Wortmarke, App-Symbol und Favicon nach `docs/gestaltung/`, mit den Farben
aus `docs/gestaltung/tokens.json` (Regeln: [Gestaltung](../gestaltung/README.md)). Ohne
`--schrift Lexend-SemiBold.ttf` lädt es die Schrift von Google Fonts.

## Schmuckbilder

```bash
uv run tools/make_decor.py
```

Schreibt `assets/decor/*.png`. Android, iPhone und Windows übernehmen die Bilder beim Bauen.

## Bilder der Android-Widgets

Der Geräte-Test `WidgetBilder` zeichnet die Widgets gegen den Mock-Server, ein Widget je Bild, hell
und dunkel, in doppelter Auflösung. Beim Design `standard` entstehen alle acht Widgets und die
Ausschnitte für „Farben und Zeichen“ (`android-<widget>_<zeichen>-…`), bei Jahreszeiten und Festen
der Stundenplan. Welches Design an welchem Tag aufgenommen wird, steht in `tools/android_bilder.sh`;
der Mock-Server liefert dafür auf Wunsch des Tests Daten zu diesem Tag.

Mit laufendem Emulator und Mock-Server (`python3 tools/mock_untis.py 8765`, siehe
[Emulator ohne Android Studio](#emulator-ohne-android-studio)):

```bash
tools/android_bilder.sh                  # alle Designs, oder z. B.: tools/android_bilder.sh standard
uv run tools/website_bilder.py           # standard verkleinert nach docs/assets/bilder/
uv run tools/website_bilder.py chanukka  # ein anderes Design
```

Die PNGs liegen zuerst in `android/app/build/bilder/`. Die CI erzeugt sie im Emulator (Android 15) als Artefakt
`android-bilder` (Workflow `bilder.yml` auf `main`, bei Android-Änderungen auch im Pull Request); der Pages-Bau legt sie
auf die Website ab ([Website, Abschnitt Bilder](website.md#bilder)).

**Netz im Emulator (Android 15):** Der Emulator meldet „Boot completed“, bevor sein Netz zum Rechner (`10.0.2.2`) steht (1 bis 10 s),
und hat zwei Schnittstellen im selben Netz (`eth0` 10.0.2.15, `wlan0` 10.0.2.16; die App nutzt das WLAN). Die Läufe warten deshalb mit
`tools/ci/emulator_netz.sh warten` auf den Mock und schreiben mit `start` alle 5 s auf, wie es um das Netz steht (je Schnittstelle,
mit der Last des Emulators; `netz.log` im Bericht der Geräte-Tests). Schlägt ein Lauf mit „Keine Verbindung zu 10.0.2.2“ fehl, steht
im Protokoll, ob der Mock zu dieser Zeit erreichbar war, und `befund` zeigt Regeln, Nachbarn und Verbindungen im Emulator. Der
Bilder-Test wiederholt einen Abruf, der nur an der Verbindung scheitert, bis zu dreimal.
