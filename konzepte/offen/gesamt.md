# Gesamtumsetzung: echte Windows-Widgets, Größe und Bildschirme, Sperrbildschirm, Abdeckung

Stand 2026-12-14, **in Umsetzung** – der Besitzer hat am 2026-12-14 GUE-1 bis GUE-4 entschieden und die
Umsetzung freigegeben („umsetzen“). Läuft: GU-8 (Größe und Bildschirme: Windows, Pull Request #198). Fertig: GU-11 (Lücken schließen, Pull Request #197), GU-5 (Paket und Store, Pull Request #194; die erste Einreichung von Hand und die Store-Werte brauchen den Besitzer, TD-107 und TD-108), GU-1 (Windows-Probe, Pull Request #185; die Fragen zu Bild, Maßen und Sperrbildschirm sind am echten PC noch offen, TD-106), GU-2 (Windows auf .NET 8),
GU-6 (Größe und Bildschirme: Regeln und Linux, Pull Request #188), GU-3 (Abdeckung messen und Pflicht, Pull Request #189), GU-7 (Größe und Bildschirme: Mac, Pull Request #190), GU-4 (Widget-Anbieter, Pull Request #193; ob die Widgets mit dem Testpaket im Board laufen und wie die Karten dort aussehen, zeigt nur ein echter PC, TD-106), GU-9 (Sperrbildschirm iPhone, Pull Request #195; der echte Sperrbildschirm zeigt sich nur auf einem Gerät) und GU-10 (Sperrbildschirm Android, Pull Request #196; Prüfung am Emulator mit Android 16 QPR2, Job „Sperrbildschirm“). Schritte in `TODO.md` (TD-93 bis TD-104).

Dieses Konzept fasst die drei offenen Konzepte [anordnung.md](anordnung.md) (AN), [abdeckung.md](abdeckung.md)
(TC) und [sperrbildschirm.md](sperrbildschirm.md) (SB) zu **einer** Reihenfolge zusammen und stellt eines
nach vorn: Windows bekommt echte Widgets im Widget-Board (Win+W) und am Sperrbildschirm. Die drei Konzepte
bleiben als Begründung und Protokoll stehen; **was gebaut wird und in welcher Reihenfolge, steht hier.**
[lehrer.md](lehrer.md) gehört nicht dazu.

## Vorgaben des Besitzers

> „wir müssen über das windoes ‚widget‘ reden ... hä? ... wie kamst du auf die idee kein widget zu machen,
> weil wir dafür irgendeinen key bräuchten ... das ist unbrauchbar ... ich habs auf windows getestet und das
> ist wäh ... auch wichtig - die widgets für computer (mac, win, linux) müssen größer und kleiner gemacht
> werden können und beim anordnen gibts auch themen rund um multidisplay systeme ... schau dir die offenen
> konzepte an (außer lehrer) - abdekcung, anordnung, sperrspbildschirm ... mach ein gesamtumsetzungskonzept
> ... ich will echte windowswidgets ahben. ...“ (2026-12-14)

Daraus gelesen:

- Windows bekommt echte Widgets. Das ist keine Option mehr, sondern der Kern.
- Die Widgets am Schreibtisch (Mac, Windows, Linux) lassen sich größer und kleiner machen. Windows ist
  ausdrücklich mitgenannt – die Fenster am Schreibtisch bleiben dort also neben den echten Widgets bestehen.
- Das Anordnen kommt mit mehreren Bildschirmen zurecht.

## Befund

- **GUB-1 (Warum es bisher kein echtes Widget ist):** Die Windows-Fassung wurde als Fenster am Schreibtisch
  gebaut, mit dem C#-Compiler von .NET Framework 4.x, ausgeliefert als ZIP ohne Signatur. Die Begründung steht
  in `windows/README.md`, „Einschränkungen“: Für das Widget-Board „wäre eine signierte, als MSIX paketierte App
  nötig“; `docs/entwicklung/releases.md` ergänzt: „Code-Signing-Zertifikate kosten Geld“. Die Begründung
  trägt nicht: Der Microsoft Store signiert ein MSIX kostenlos, und die Anmeldung als Einzelperson kostet
  nichts ([Code-Signing-Optionen](https://learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options),
  [Anmeldung für Einzelpersonen](https://learn.microsoft.com/windows/apps/publish/whats-new-individual-developer)).
  Die Entscheidung wurde dem Besitzer damals nicht vorgelegt.
- **GUB-2 (Schon entschieden, aber hinten angestellt):** SBE-2 (MSIX) und SBE-7 (Microsoft Store) vom
  2026-12-11 sagen bereits Ja zu einem Widget-Anbieter. Geplant war er aber nur für vier Arten („Nächste
  Stunde“, Stundenplan, Tests, Hausübungen), als schlichte Karte, und die Schritte SB-6 bis SB-8 sind nicht
  begonnen.
- **GUB-3 (Was ein echtes Windows-Widget verlangt, Stand 2026-12):**
  - Der Anbieter muss eine **paketierte App (MSIX)** sein, angemeldet im Paket als App-Erweiterung
    `com.microsoft.windows.widgets` mit einem COM-Server. Microsofts Anleitung baut ihn mit **.NET 8** und
    dem Windows App SDK. Mit .NET Framework 4.x gibt es keinen brauchbaren Weg
    ([Widget-Anbieter](https://learn.microsoft.com/windows/apps/develop/widgets/widget-providers),
    [Anleitung C#](https://learn.microsoft.com/windows/apps/develop/widgets/implement-widget-provider-cs)).
  - Ein Widget ist eine **Adaptive Card** in den Größen klein, mittel, groß. Hell und dunkel meldet das
    System (`$host.hostTheme`). Jedes Widget kann mehrfach angeheftet werden, jede Instanz hat einen eigenen
    Zustand und über „Widget anpassen“ eine eigene Einstellung
    ([Vorlagen](https://learn.microsoft.com/windows/apps/develop/widgets/widgets-create-a-template),
    [Manifest](https://learn.microsoft.com/windows/apps/develop/widgets/widget-provider-manifest)).
  - **Sperrbildschirm:** Jedes Widget, das die Größe klein anbietet, kann dort hinzugefügt werden – seit
    August 2025 in allen Regionen
    ([Windows-Insider-Blog](https://blogs.windows.com/windows-insider/2025/08/14/releasing-windows-11-build-26100-5061-to-the-release-preview-channel/)).
  - **Am Schreibtisch** kennt Windows keine Widgets. Es gibt nur das Board und den Sperrbildschirm.
  - **Ohne Store** lässt sich ein MSIX bei Fremden nicht installieren: selbst signiert wird es abgelehnt,
    ein OV-Zertifikat kostet 150 bis 300 $ im Jahr, Azure Artifact Signing gibt es für Einzelpersonen nur in
    den USA und in Kanada. Für freie Software nennt Microsoft die SignPath Foundation (kostenlos, auf Antrag).
  - **Store aus der CI:** `msstore publish` lädt Updates hoch; die erste Einreichung geht nur von Hand
    ([msstore in GitHub Actions](https://learn.microsoft.com/windows/apps/publish/msstore-dev-cli/github-actions)).
- **GUB-4 (beantwortet, soweit ein Runner es zeigt – Rest nur am echten PC, siehe „Ergebnis der Probe GU-1“):** ob eine Karte ein selbst gezeichnetes Bild (PNG als
  `data:`-Adresse) zeigt und wie groß es sein darf; die Maße der drei Größen in Pixeln; ob das Board auf einem
  Runner von GitHub läuft (`windows-11-arm` ist ein Windows 11, die anderen sind Windows Server).
- **GUB-5 (Größe am Schreibtisch):** Ziehen am rechten Rand ändert auf Windows und Mac nur die Breite
  (`WidgetForm.cs`, `WidgetWindow.swift`), unter Linux gibt es `--width`. Schrift, Zeilenhöhe und Abstände
  wachsen nirgends mit (ANB-3).
- **GUB-6 (Bildschirme):** Alle drei Schreibtisch-Plattformen rechnen nur mit dem Hauptbildschirm
  (ANB-1, ANB-2, ANB-5).
- **GUB-7 (Abdeckung):** wird nirgends gemessen (TCB-1). Windows hat mit `csc.exe` kein Werkzeug dafür
  (TCB-4) – das erledigt der Umstieg auf .NET 8 mit.

### Ergebnis der Probe GU-1

Stand 2026-12-15. Pull Request #185, Läufe des Ablaufs „Windows-Probe“ (`.github/workflows/windows-probe.yml`) bis
Lauf 49415482823; Code und Anleitung in `probe/windows-widget/`, Belege und Bilder in
[gesamt/](gesamt/). Die Probe kommt in kein Release und liest keine Daten.

**Kurz:** Der Bau eines echten Widget-Anbieters (.NET 8, Windows App SDK, MSIX) klappt in der CI, das Paket
lässt sich auf Windows 11 und Windows Server installieren, und Windows startet unseren COM-Server. Ob das
Board ein selbst gezeichnetes Bild zeigt, wie groß die drei Größen sind und was der Sperrbildschirm anbietet, zeigt
**kein Runner**: Auf `windows-11-arm` startet Win+W den Prozess des Boards (`WidgetBoard.exe`); ein Bildschirmfoto
aus einem von drei Läufen zeigt seinen Rahmen mit Ladeanzeige, in den anderen war kein Board zu sehen. Die
Auswahl der Widgets war nie erreichbar. Diese drei Fragen klärt nur ein echter PC (Anleitung unten).

| Frage | Stand | Beleg |
| --- | --- | --- |
| 1 Bild als `data:`-PNG in der Karte, Grenzen, Schärfe | **offen, nur am PC.** Nach der Doku erlaubt (Adaptive Cards 1.2 und neuer); die Widget-Doku nennt weder Pixel- noch Bytegrenze | Doku-Quellen unten; Testbild gezeichnet (Bilder) |
| 2 Maße klein, mittel, groß | **offen, nur am PC.** Die Doku nennt keine Pixelmaße; Karte „Probe: Maße“ liest sie ab | Doku unten |
| 3 Sperrbildschirm | **offen, nur am PC.** Nach dem Windows-Insider-Blog (2025-08) bietet er jedes Widget mit der Größe „klein“ an; Karten „nur klein“ und „nur mittel“ prüfen es | GUB-3 |
| 4 Board auf einem Runner | **beantwortet:** `windows-11-arm` ja, startet, aber ohne Inhalt; `windows-latest` nein | Befunde und Bilder unten |

**Was gebaut und belegt ist (Frage 4 und Technik):**

- **Bau:** `dotnet publish` (eigenständig, `net8.0-windows10.0.19041.0`, Windows App SDK Base 2.0.4, Foundation
  2.3.12, Widgets 2.0.5 mit festen Versionen und Lock-Datei – das ist der Satz, den die Metapaket-Fassung 2.5.1
  nach Microsofts Anleitung mitbringt, ohne WinUI, KI und Suche) und `makeappx`/`signtool` auf `windows-latest`
  für x64 und arm64. Das MSIX hat 46 bis 48 MB (x64 47,7 MB, arm64 46,4 MB). Das Testzertifikat entsteht im
  Lauf (`New-SelfSignedCertificate`, nicht exportierbar), im Artefakt liegt nur das `.cer`.
- **Paketeinträge:** Weil die Laufzeit mitgeliefert wird, muss das Manifest die Einträge selbst tragen, die sonst
  das Framework-Paket ergänzt (`windows.activatableClass.inProcessServer` und `proxyStub` für
  `Microsoft.Windows.Widgets.dll`, aus `package.appxfragment` des NuGet-Pakets), dazu `windows.comServer` und die
  Erweiterung `com.microsoft.windows.widgets` mit vier Widget-Definitionen. `makeappx` nimmt das Manifest ohne
  Warnung an, `Add-AppxPackage` installiert es.
- **Installation auf Runnern:** Zertifikat nach `TrustedPeople`, `Add-AppxPackage` – auf Windows 11 (ARM) und auf
  Windows Server 2025 (x64) erfolgreich (ob der Entwicklermodus auf den Runnern an war, wurde nicht geprüft).
- **COM-Server:** Ein Aufruf von außen (`Activator.CreateInstance` auf die CLSID, so wie das Board es tut) startet
  `ProbeWidget.exe`, der Anbieter wird erzeugt (Protokoll `Anbieter erzeugt`), `Microsoft.Windows.Widgets.dll`
  lädt. Das gilt auf x64 (Server 2025) und, nach einer Korrektur, auf ARM64. **Das ist ein Weg, den Anbieter in der
  CI zu prüfen, ohne das Board** (für GU-4).
- **Falle ARM64:** Mit `AppendRuntimeIdentifierToOutputPath=false` und gemeinsamem `obj/` landete eine x64-Startdatei
  im arm64-Paket; Windows meldete `hostfxr.dll … 0x800700C1` und `CO_E_SERVER_EXEC_FAILURE`. Jetzt wird `obj/`
  je Bau gelöscht und `bauen.ps1` prüft die Architektur von Startdatei, `hostfxr.dll`, `coreclr.dll` und
  `Microsoft.Windows.Widgets.dll` im PE-Kopf.
- **Zeichnen in der CI:** Der Selbsttest `ProbeWidget.exe --selbsttest` zeichnet das Testbild hell und dunkel in neun
  Größen (120×60 bis 2000×1000) und Rauschflächen von 20 kB bis 4 MB. PNG-Größen: 120×60 2,6 kB, 300×150 8,5 kB,
  800×400 33 kB, 2000×1000 126 kB; als Base64 in der Karte 3,5 kB bis 168 kB.

**Frage 4 im Einzelnen** (Rohbefunde: [windows-11-arm](gesamt/gu1-runner-windows-11-arm-befund.txt),
[windows-latest](gesamt/gu1-runner-windows-latest-befund.txt)):

| | `windows-11-arm` | `windows-latest` |
| --- | --- | --- |
| System | Windows 11 Enterprise (Client), ARM64 | Windows Server 2025 Datacenter, x64 |
| Widgets-Host | ja: `MicrosoftWindows.Client.WebExperience` 526.28801.60.0 und `Microsoft.WidgetsPlatformRuntime` 1.6.19.0 | nein (kein Paket, kein `SystemApps`-Ordner) |
| Paket installieren | ja | ja |
| Anbieter über COM erzeugen | ja | ja |
| `WidgetManager.GetDefault().GetWidgetInfos()` | Fehler `0x80040154` (Klasse nicht registriert; Deutung: der Widgets-Dienst ist in dieser Sitzung nicht erreichbar) | Fehler `0x80040154` |
| Win+W | startet `WidgetBoard.exe` (Prozessliste). Ein Bildschirmfoto aus einem von drei Läufen (49413501096, 10 Sekunden danach) zeigt den Rahmen des Boards (etwa 739×695 Pixel bei 1024×768, 100 %) mit Ladeanzeige; in den anderen Läufen war kein Board zu sehen (davor stand der Dialog der ersten Anmeldung, dann Fenster anderer Programme, die der Versuch selbst geöffnet hatte). Die Widget-Auswahl wurde nie erreicht, unser Anbieter wurde nie vom Board aufgerufen | nichts |
| Bildschirmfoto | ja (ganzer Bildschirm, 1024×768) | ja |
| Besonderheit | Beim Start steht auf dem Bildschirm der Dialog „Choose privacy settings“ der ersten Anmeldung (englisch). Das Skript versuchte, ihn mit Mausklicks zu schließen; ob das gelang und ob er das Board verdeckt, zeigen die Läufe nicht eindeutig (Läufe 4 bis 6 widersprechen sich) | – |

Bilder: [Board auf windows-11-arm](gesamt/gu1-runner-arm-board-nach-win-w.png) (Lauf 49413501096; der helle Rahmen
links mit Ladeanzeige ist das Board, der Text rechts dahinter gehört zum Programm des Runners),
[Bildschirm auf windows-latest](gesamt/gu1-runner-server-nach-win-w.png) (Windows Server, nichts passiert; der Text ist
das Protokoll des Runner-Programms). Die Rohbefunde stammen aus Lauf 49415482823.
Die CI-Läufe für das Board verwenden `continue-on-error`: Dass es fehlt, ist eine Antwort, kein Fehler.

**Was die Doku sagt** (Stand der Seiten 2026-12; die Widget-Doku sagt zu Bildern wenig):

- *Bilder in Karten:* Das Schema der Adaptive Cards sagt zu `Image`: „Displays an image. Acceptable formats are PNG,
  JPEG, and GIF.“, `url`: „Supports data URI in version 1.2+“, `size: auto`: „Image will scale down to fit if
  needed, but will not scale up“, `width`/`height` in `px` („the image will distort to fit that exact height“),
  „The physical dimensions will vary per host.“
  ([Image Element](https://learn.microsoft.com/adaptive-cards/schema-explorer/image)). Die Widget-Seiten
  ([Vorlage](https://learn.microsoft.com/windows/apps/develop/widgets/widgets-create-a-template),
  [Anbieter in C#](https://learn.microsoft.com/windows/apps/develop/widgets/implement-widget-provider-cs)) nennen
  keine Größen- oder Bytegrenze für Bilder und kein Beispiel mit `data:`; die Beispiele laden Bilder von https-Adressen
  und setzen `backgroundImage`. Die Vorlagen der Doku tragen `"version": "1.5"` und `"1.6"`. Dass das Board
  `data:`-Adressen zeigt, ist also nach dem Schema möglich, aber **nicht von Microsoft für Widgets zugesagt**.
- *Hell und dunkel:* Das Board liefert `$host.hostTheme` mit den Werten `"light"` oder `"dark"` („The current theme
  of the device on which the Widgets Board is displayed“), außerdem `$host.widgetSize` (`"small"`, `"medium"`,
  `"large"`), `$host.isUserContextAuthenticated` (bei `false` nur `Action.OpenUrl`) und weitere
  ([Windows widget host properties](https://learn.microsoft.com/windows/apps/develop/widgets/widgets-create-a-template#windows-widget-host-properties)).
  Die Probe zeigt alle drei in jeder Karte. Hell und dunkel ist damit in der Karte lesbar, ein eigenes Bild kann
  dem Thema folgen, wenn der Anbieter es neu zeichnet; **ob und wann das Board bei einem Themenwechsel
  `OnWidgetContextChanged` ruft, ist offen** (die Doku nennt dort nur die Größe).
- *Maße:* Es gibt keine Pixelmaße für klein, mittel, groß. Die Doku nennt Ränder und Raster: 16 px Rand, 48 px
  Kopfbereich für Name und Symbol, 4 px Abstand, Vielfache von 4 px; Schrift 12/16, 14/20, 18/24, 20/28 und 28/36 epx;
  Profilbilder 24, 32, 48 oder 96 px; das Vorschaubild für die Auswahl 300×304 Pixel mit abgerundeten Ecken, mittlere
  Größe
  ([Gestaltung](https://learn.microsoft.com/windows/apps/design/widgets/widgets-design-fundamentals),
  [Auswahl](https://learn.microsoft.com/windows/apps/design/widgets/widgets-picker-integration)).
- *Sperrbildschirm:* wie GUB-3 (Insider-Blog 2025-08): jedes Widget mit der Größe „klein“.
- *Web-Widgets* (HTML aus einer Adresse, `metadata.webUrl`) wären eine zweite Möglichkeit für Bilder, gelten laut
  Doku aber **nur im EWR**
  ([Web widget providers](https://learn.microsoft.com/windows/apps/develop/widgets/web-widget-providers)).

**Anleitung für den echten PC:** `probe/windows-widget/README.md`, Abschnitt „Am echten PC“. Das Artefakt
`windows-probe` jedes Laufs enthält MSIX (x64 und arm64), Zertifikat, `installieren.ps1`, `entfernen.ps1` und
`bericht.ps1`. Bilder der Probe selbst (hell und dunkel): [Testbild 300×150](gesamt/gu1-testbild-300x150-hell.png)
([dunkel](gesamt/gu1-testbild-300x150-dunkel.png)), [Testbild 800×400](gesamt/gu1-testbild-800x400-hell.png)
([dunkel](gesamt/gu1-testbild-800x400-dunkel.png)), [Vorschau in der Widget-Auswahl](gesamt/gu1-vorschau-bild-hell.png)
([dunkel](gesamt/gu1-vorschau-bild-dunkel.png)), [ein Balken der Maß-Leiter](gesamt/gu1-balken-300.png).

**GUE-1:** Weder bestätigt noch widerlegt. Bleibt „unser Bild“, bis der PC das Gegenteil zeigt. GU-4 beginnt nach GUE-1 mit unserem Bild (Painter) in der Karte; die Prüfung am echten PC (TD-106) bestätigt es – zeigt sie, dass das Bild nicht geht, gilt die Karte von Windows und GU-4 wird angepasst.

## Grundsätze

1. **Echte Widgets zuerst.** Unter Windows sind die Widgets im Board das Hauptprodukt, die Fenster am
   Schreibtisch die Zugabe. Website und Anleitung stellen es in dieser Reihenfolge dar.
2. **Ein Programm, ein Paket.** Der Widget-Anbieter und die Schreibtisch-App sind dasselbe Programm in einem
   MSIX. Wer es startet – das Board oder der Autostart –, ist gleich: Es lädt selbst. Die Widgets im Board
   brauchen kein „Mit Windows starten“. (Das ändert den Satz „Damit das klappt, muss die App laufen“ aus
   `sperrbildschirm.md`; technische Wahl, Grund: ein echtes Widget darf nicht von einem zweiten Programm
   abhängen.)
3. **Sicherheit unverändert** (SI-1 bis SI-12): ein Ort für das Passwort (DPAPI), nur HTTPS, kein neuer
   Speicher. Zugänge werden nur im Einstellungsfenster der App eingegeben, nie in einer Karte.
4. **Am Sperrbildschirm nichts Heikles** (SBE-5). Unter Windows erzwingt das die Größe: Klassenbuch,
   Abwesenheiten, Mitteilungen, Übersicht und Sammel bieten **kein** „klein“ an und können deshalb nicht auf
   den Sperrbildschirm.
5. **Gleich auf allen Plattformen, wo es geht.** Regeln für Größe und Bildschirme rechnet zuerst die
   Referenz (Linux, die einzige am echten Gerät bestätigte Plattform); Mac und Windows bestehen dieselben
   Fälle aus `gemeinsam/faelle/`.
6. **Nichts geht verloren, was heute läuft – aber ohne Rücksicht auf alte Einrichtungen.** Wer von der ZIP
   auf den Store wechselt, richtet notfalls neu ein.
7. **Tests wachsen mit.** Sobald gemessen wird (GU-3), gilt die Regel für neuen Code für alle späteren
   Schritte.

## Windows: echte Widgets

### Was der Nutzer bekommt

- Im Widget-Board (Win+W) unter „Widgets hinzufügen“ steht jede unserer Arten als eigenes Widget:
  Nächste Stunde, Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen,
  Übersicht, Sammel. (Erweitert SB-7, das nur vier Arten vorsah.)
- Größen je Art:

  | Art | klein | mittel | groß | Sperrbildschirm |
  | --- | --- | --- | --- | --- |
  | Nächste Stunde | Jetzt und Dann | alle vier Zeilen | – | ja |
  | Stundenplan | die nächsten Stunden | der Tag | der Tag mit Hinweisen | ja |
  | Tests | der nächste, Zahl der Woche | Liste | Liste mit Stoff | ja |
  | Hausübungen | bis morgen, Zahl bis Freitag | Liste | Liste mit Text | ja |
  | Klassenbucheinträge, Abwesenheiten, Mitteilungen | – | Liste | Liste lang | nein |
  | Übersicht, Sammel | – | kompakt | voll | nein |

  *Umsetzung GU-4:* Sammel „kompakt“ ist die vorhandene Darstellung „Kompakt“ (eine Zeile je Stunde), in „groß“ voll. Die Übersicht hat
  keine kompakte Form: In „mittel“ zeigt sie, was in die Höhe der Karte passt, den Rest als „+ N weitere“, in „groß“ mehr davon.
  „Zahl der Woche“ und „bis morgen, Zahl bis Freitag“ sind in `docs/DESIGN.md` festgelegt (`exams_week`, `homework_soon` in
  `linux/untis.py`, Fälle in `gemeinsam/faelle/regeln.json`); Windows setzt sie um, das iPhone setzt sie um (GU-9); Linux, Mac und Android haben keine kleine Form für Tests und Hausübungen und brauchen sie nicht.

- **Einstellen je Widget:** „Widget anpassen“ zeigt Kind (oder „alle“) und die Optionen, die das Fenster am
  Schreibtisch je Widget hat. Zugänge, Design und Feste kommen aus dem Einstellungsfenster der App; ein
  Knopf in der Karte öffnet es.
- **Ohne Zugang:** Die Karte sagt „Zugang einrichten“ und öffnet das Einstellungsfenster.
- **Tippen** öffnet WebUntis im Browser wie am Schreibtisch; am Sperrbildschirm verlangt Windows vorher das
  Entsperren.
- **Die Zeit läuft aus dem Speicher:** Der Stundenwechsel kommt ohne Abruf zur vollen Minute
  (`Views.NextChange`), geladen wird im gewohnten Takt.

### Aussehen (GUE-1)

Entschieden: unser Bild. Die Probe GU-1 klärt, ob Windows es zulässt:

- **Unser Bild (entschieden):** Der vorhandene `Painter` zeichnet das Widget in der Größe der Karte, die Karte
  zeigt es als Bild. Es sieht aus wie auf allen anderen Plattformen – mit Designs, Farbvorlagen und Festen.
  Der Inhalt steht zusätzlich als Text für die Sprachausgabe im Bild (`altText`). Gezeichnet wird in doppelter
  Auflösung, damit es bei 150 und 200 % scharf bleibt.
- **Karte von Windows:** Text und Spalten als Adaptive Card. Sieht aus wie die Widgets von Microsoft, ohne
  Designs, Schmuckbild und Feste; Farbe nur für Entfall und Änderung. Das ist auch der Rückfall, wenn die
  Probe zeigt, dass Bilder nicht gehen.

### Technik

- **Umstieg auf .NET 8** (`net8.0-windows`, Projektdateien statt `build.cmd` mit `csc.exe`). WinForms läuft
  dort weiter, `Logic.cs`, `Painter.cs` und der Abruf bleiben. Die Tests laufen über `dotnet test`, damit
  misst `coverlet` die Abdeckung (ersetzt die Ausnahme für Windows in TCS-3).
- **Paket:** ein MSIX mit App und Anbieter. Daten liegen wie bisher unter `%APPDATA%\StundenplanWidget`. **Gemessen in der CI
  (GU-5, Ablauf „Windows-Paket“, Job „COM-Aktivierung und Übernahme“, `windows/paket/uebernahme.ps1`, Pull Request #194, Lauf 49444772286, Windows 11 auf
  `windows-latest` (x64, Build 26100) und `windows-11-arm`):** Ein Programm mit der Identität des Pakets (`GetCurrentPackageFullName` gibt 0 zurück)
  sieht die Dateien der ZIP-Fassung unter dem echten `%APPDATA%\StundenplanWidget`, entschlüsselt ein DPAPI-Geheimnis des Benutzers, schreibt in den
  echten Ordner (nicht nach `LocalCache\Roaming` des Pakets) und verändert dort vorhandene Dateien. Das Paket liest also die Zugänge der ZIP
  ohne Umweg; es braucht dafür keinen Code für die Übernahme, und Paket und ZIP teilen sich einen Datenordner. Das gilt für die CI mit einem
  Probeprogramm unter Paketidentität; für die EXE im Paket ist es am echten PC zu bestätigen (TD-106: „Zugang der ZIP sichtbar? Schreibt das
  Paket in den echten Ordner?“), sie bekommt keinen Messschalter (SI). **Neuinstallation ohne vorhandenen Ordner der ZIP** (derselbe Lauf,
  auf beiden Runnern gleich): Windows leitet die Schreibzugriffe dann in den privaten Speicher des Pakets um
  (`%LOCALAPPDATA%\Packages\<Paketfamilie>\LocalCache\Roaming\StundenplanWidget`); nach dem Deinstallieren ist die Datei dort weg, und der Ordner der
  ZIP-Fassung (wenn es ihn gab) bleibt samt Inhalt liegen. Der Ablageort hängt also davon ab, ob der echte Ordner schon da ist; der Schritt „Ablageort
  der Daten wie dokumentiert“ im Ablauf Windows-Paket hält das fest und scheitert bei einer Abweichung. Grundsatz 6 (Zugänge übernehmen, wenn es ohne Umweg geht) gilt damit
  nach der Messung als erfüllt, bis der echte PC etwas anderes zeigt.
- **Was das Board je Widget aufbewahrt:** nur die Einstellungen des Widgets in `CustomState` (Art, Größe, Kennung des Kindes aus
  Zugang und Schüler-Nummer, Kompakt, Überfälliges, Ausblenden, Bereiche), nie Namen, Zugang, Passwort oder Sitzung (SI-1, SI-3, SI-4).
- **Auslieferung:** Microsoft Store (SBE-7); Updates lädt der Release-Lauf mit `msstore publish` hoch. Das
  MSIX liegt mit Prüfsumme und Herkunftsnachweis auch im GitHub-Release (SI-9). Die **ZIP bleibt** für alle
  ohne Store, nur mit den Fenstern am Schreibtisch; sie bringt .NET 8 selbst mit und wird dadurch größer
  (etwa 60 MB statt unter 1 MB).
- **Prüfen:** Die Bilder der Karten zeichnet die CI wie heute die Widget-Bilder (hell, dunkel, je Größe). Ob
  das Board selbst auf einem Runner läuft, klärt GU-1; wenn nicht, bleibt ein Blick am echten PC (TD-49,
  Test auf einem echten Windows-PC).

## Schreibtisch: Größe, Einstellungsfenster, Bildschirme

Gilt für Windows, Mac und Linux gleich. Einzelheiten und Fundstellen in [anordnung.md](anordnung.md).

- **Größe (GUE-2, entschieden):** Jedes Widget hat eine Größe von 70 bis 130 % in 5-%-Schritten (`scale`,
  Vorgabe 100). Sie skaliert Schrift, Zeilenhöhe, Abstände, Rundungen und Breite gemeinsam, der Umbruch
  bleibt gleich. Geändert wird sie im Einstellungsfenster und im Menü des Widgets („Größer“, „Kleiner“,
  „100 %“) – auf allen drei Plattformen gleich, ohne Ziehen an der Ecke. Ziehen am rechten Rand ändert wie
  bisher nur die Breite.
- **Einstellungsfenster (Vorschlag aus ANS-2, gilt ohne Einwand):** Reiter Zugänge, Widgets, Anordnung,
  Darstellung, Allgemein – auf allen drei Plattformen in dieser Reihenfolge.
- **Bildschirme (GUE-3, entschieden):** Zeile, Spalte und Block ordnen auf **einem wählbaren Bildschirm** an
  (Vorgabe Hauptbildschirm), mit dessen Arbeitsbereich und Skalierung. Bei „Frei“ bleibt jedes Widget, wo es
  liegt, auch auf einem anderen Bildschirm. Wird ein Bildschirm abgesteckt, kommen seine Widgets auf den
  Hauptbildschirm und beim Anstecken zurück. Ändert sich der Aufbau, wird neu angeordnet. Unter Windows
  zeichnet jedes Widget mit der Skalierung **seines** Bildschirms (ANB-2).
- **Android und iPhone** sind nicht betroffen: Dort bestimmt das System die Größe (Annahme zu ANE-4; als
  Abweichung in `docs/gestaltung/README.md`).

## Sperrbildschirm am Handy

Unverändert aus [sperrbildschirm.md](sperrbildschirm.md): iPhone bekommt Rechteck, Kreis und Zeile (SB-5),
Android sperrt die heiklen Widgets für den Sperrbildschirm aus (SB-3). Beides teilt keine Dateien mit den
Arbeiten an Windows und am Schreibtisch und läuft daneben.

## Abdeckung

Aus [abdeckung.md](abdeckung.md), mit einer Änderung: Windows ist von Anfang an dabei (nach GU-2).
Entschieden (GUE-4): **Ratsche** (die Abdeckung je Plattform und Modul sinkt nie) und **90 % für neuen und
geänderten Code**; Zielwerte nach Art des Codes wie in TCS-2 (Regeln und Daten 95–100 %, Sicherheit 100 %
der Zweige, Oberflächen 60–70 % plus Bildtests).

## Schritte

Je Schritt ein Pull Request, Umsetzung über den Skill `regie`. In Klammern, welche Schritte der drei
Konzepte darin aufgehen. Erst mit „umsetzen“ kommen sie in `TODO.md`.

| Schritt | Was | fertig, wenn … | nach |
| --- | --- | --- | --- |
| GU-1 (Windows-Probe) | kleinster Widget-Anbieter mit .NET 8 in einem MSIX, in der CI gebaut; ein Skript installiert ihn mit Testzertifikat auf einem PC im Entwicklermodus. Klärt GUB-4: Bild in der Karte, Maße der Größen, Sperrbildschirm, Board auf einem Runner (SB-6) | die Antworten stehen mit Bildern hier; der Bau ist in der CI grün | – |
| GU-2 (Windows auf .NET 8) | Projektdateien, `dotnet build` und `dotnet test` in `ci.yml` und im Release, `Painter` nimmt Größe und Skalierung als Parameter, ZIP mit eigener Laufzeit; Funktion und Bilder unverändert | alle bisherigen Windows-Tests und Bildtests grün, die ZIP startet auf einem Runner | – |
| GU-3 (Abdeckung messen und Pflicht) | Werkzeuge je Plattform in der CI (Python, Kotlin, Swift, C#), Zahlen je Modul im Job-Bericht und in `abdeckung.md`, Ratsche und Regel für neuen Code als Pflichtprüfung, Ausnahmeliste, Regel in `docs/entwicklung/mitmachen.md` (TC-1, TC-2, TC-3) | ein Probe-Pull-Request mit sinkender Abdeckung wird abgelehnt | GU-2 |
| GU-4 (Widget-Anbieter) | alle Arten und Größen nach der Tabelle, Aussehen nach GUE-1, „Widget anpassen“, ein Programm für Board und Schreibtisch, Stundenwechsel aus dem Speicher, Fälle aus `gemeinsam/faelle/`, Bilder je Art und Größe hell und dunkel (SB-7, erweitert) | Bilder aller Karten aus der CI; `sicherheits-pruefer` und `plattform-abgleich` geben frei; Widgets laufen mit dem Testpaket im Board | GU-1, GU-2 |
| GU-5 (Paket und Store) | MSIX im Release mit Prüfsumme und Herkunftsnachweis, Übernahme der Zugänge, `msstore publish` im Release-Lauf, Anleitung, Einschränkung aus `windows/README.md` und `releases.md` gestrichen (SB-8) | die App ist im Store, ein Release-Lauf lädt ein Update hoch | GU-4 |
| GU-6 (Größe und Bildschirme: Regeln und Linux) | `scale` und Bildschirmwahl in der Referenz, Regeln in `docs/DESIGN.md`, Fälle in `gemeinsam/faelle/` (zweiter Bildschirm links, rechts, höher, anderer Maßstab, fehlt), Texte der Reiter; Linux vollständig: Reiter, Größe, Monitor über `xrandr` (AN-6, Rechenteil von AN-1) | Fälle grün, Bilder bei 80 und 100 %, am Rechner des Besitzers aus `main` installiert | – |
| GU-7 (Größe und Bildschirme: Mac) | Reiter, Größe, Bildschirmwahl, Neuanordnung bei geänderten Bildschirmen (AN-5) | Fälle aus GU-6 grün, Bilder je Reiter hell und dunkel | GU-6 |
| GU-8 (Größe und Bildschirme: Windows) | dasselbe für die Fenster am Schreibtisch, Skalierung je Bildschirm (AN-1 bis AN-4) | Fälle aus GU-6 grün; Einstellungsfenster bei 100 und 150 % auf 1366×768 ohne Rollen | GU-5, GU-6 |
| GU-9 (Sperrbildschirm iPhone) | Rechteck, Kreis, Zeile für „Nächste Stunde“; Rechteck für Stundenplan, Tests, Hausübungen (SB-5); Kreis Tests/Hausübungen mit `exams_week`/`homework_soon` aus `regeln.json` (Swift), Texte für iphone freischalten | Bilder aller Formen aus dem Simulator | – |
| GU-10 (Sperrbildschirm Android) | `not_keyguard` für die heiklen Widgets, Prüfung mit Android 16 QPR2 (SB-3) | ein Bild vom Sperrbildschirm aus dem Emulator | – |
| GU-11 (Lücken schließen) | Tests je Modul nachziehen, Sicherheit zuerst, die Lücken aus RFB-45 (TC-4) | die Zielwerte aus TCS-2 sind erreicht oder die Ausnahme steht mit Grund in der Liste | GU-3 |
| GU-12 (Website und Anleitungen) | Windows-Seiten mit den echten Widgets voran, Sperrbildschirm je Plattform, Größe und Bildschirme in den Anleitungen, „Was ist neu“ (AN-8, Rest von SB-10) | `mkdocs build --strict` grün, hell, dunkel und bei 360 px angesehen | GU-5, GU-8, GU-9, GU-10 |

### Reihenfolge

Vier Spuren, die keine Dateien teilen; höchstens drei Umsetzer gleichzeitig.

```text
Windows:       GU-1 ─┐
               GU-2 ─┴─► GU-4 ─► GU-5 ─► GU-8
Schreibtisch:  GU-6 ─► GU-7 ───────────────┘ (GU-8 braucht die Fälle aus GU-6)
Handy:         GU-9, GU-10
Tests:         GU-3 (nach GU-2) ─────────► GU-11
Abschluss:     GU-12
```

GU-1, GU-2 und GU-6 beginnen gleichzeitig. GU-3 folgt auf GU-2, weil beide `ci.yml` ändern. Die echten
Widgets (GU-4, GU-5) kommen vor Größe und Bildschirmen der Windows-Fenster (GU-8) – das ändert die
Reihenfolge „Windows zuerst“ aus ANS-4: Bei Größe und Bildschirmen geht Linux voraus. Ein Release gibt es
erst, wenn eine Spur fertig ist, nicht dazwischen.

### Wellen

So laufen die Schritte nebeneinander (Besitzer, 2026-12-14: „können wir bei der umsetzung parallelisieren?“):

| Welle | Gleichzeitig | Warum erst dann |
| --- | --- | --- |
| 1 | GU-1 (Windows-Probe), GU-2 (Windows auf .NET 8), GU-6 (Größe und Bildschirme: Regeln und Linux) | Start, keine Abhängigkeiten |
| 2 | GU-4 (Widget-Anbieter), GU-7 (Mac), GU-3 (Abdeckung messen und Pflicht) | GU-4 braucht Probe und .NET 8, GU-7 die Fälle aus GU-6, GU-3 ändert wie GU-2 die `ci.yml` |
| 3 | GU-5 (Paket und Store), GU-9 (Sperrbildschirm iPhone), GU-10 (Sperrbildschirm Android) | GU-5 braucht den Anbieter |
| 4 | GU-8 (Größe und Bildschirme: Windows), GU-11 (Lücken schließen) | GU-8 ändert dieselben Windows-Dateien wie GU-4 und GU-5 |
| 5 | GU-12 (Website und Anleitungen) | braucht die Bilder aus allem davor |

- Die Windows-Spur (GU-2, GU-4, GU-5, GU-8) ist eine Kette und bestimmt die Gesamtdauer.
- `TODO.md`, `ci.yml` und `gemeinsam/texte.json` ändern mehrere Schritte: Die Regie gibt die Merges der Reihe
  nach frei; wer später dran ist, holt `main` vorher in den Branch.
- GU-5 (Paket und Store) braucht die erste Einreichung von Hand (das Store-Konto steht seit 2026-12-14). Fehlt
  sie, wird GU-8 vorgezogen.
- GU-9 und GU-10 hängen an nichts und können früher laufen, wenn ein Umsetzer frei ist.

### Risiken

- **Bild in der Karte geht nicht** (offen, etwa 50 %): dann die Karte von Windows; GU-4 wird um die Vorlagen
  je Art und Größe größer, das Aussehen weicht von den anderen Plattformen ab.
- **Board läuft auf keinem Runner** (wahrscheinlich): Die Karten sind trotzdem aus der CI fotografiert;
  das Board selbst sieht nur der echte PC.
- **Store verlangt eine Begründung für `runFullTrust`** (gelegentlich): ein Absatz bei der Einreichung, im
  schlechten Fall eine zweite Einreichung.
- **Umstieg auf .NET 8 ändert die Schriftdarstellung** (selten): Die Bildtests zeigen es in GU-2, dann ein
  Tag Nacharbeit.

## Verhältnis zu den drei Konzepten

- **anordnung.md:** Inhalt gilt; Reihenfolge und Zuschnitt der Schritte hier (GU-6 bis GU-8, GU-12). Die
  Fragen ANE-1 und ANE-3 sind hier GUE-2 und GUE-3; ANE-2 und ANE-4 stehen unter „Offen“.
- **abdeckung.md:** Inhalt gilt; Schritte hier (GU-3, GU-11). TCE-1 und TCE-3 sind hier GUE-4; TC-5 und
  TCE-4 (Windows) entfallen durch GU-2.
- **sperrbildschirm.md:** Die Entscheidungen SBE-1 bis SBE-8 gelten. Erweitert wird Windows: alle Arten statt
  vier, ein Programm statt Anbieter neben der App, Aussehen nach GUE-1. SB-3, SB-5 bis SB-8 und der Rest von
  SB-10 sind hier GU-10, GU-9, GU-1, GU-4, GU-5 und GU-12.

## Entscheidungen

| Nr. | Frage | Antwort des Besitzers | Datum |
| --- | --- | --- | --- |
| GUE-1 (Aussehen im Board) | Unser Bild oder die Karte von Windows? | „Unser Bild“ – wenn die Probe zeigt, dass Windows es nicht zulässt, die Karte von Windows | 2026-12-14 |
| GUE-2 (Größe ändern) | Ziehen an der Ecke und Einstellung je Widget, nur Einstellung je Widget oder eine Größe für alle? | „Nur Einstellung je Widget“ | 2026-12-14 |
| GUE-3 (Bildschirme) | Ein wählbarer Bildschirm für die Anordnung, ein Bildschirm je Widget oder eine Fläche über alle? | „Ein wählbarer Bildschirm“ | 2026-12-14 |
| GUE-4 (Abdeckung) | Ratsche und 90 % für neuen Code, feste Stufen 80/90/100 % oder gleich 100 %? | „Ratsche + 90 % neu“ | 2026-12-14 |

## Offen

- Vorschläge, die ohne Einwand gelten: Reiter auf allen drei Schreibtisch-Plattformen (ANE-2); Größe am Handy
  bleibt Sache des Systems (ANE-4); Zielwerte der Abdeckung wie in TCS-2 (TCE-2).
- Was die Probe GU-1 nur am echten PC klärt (GUB-4: Bild in der Karte, Maße, Sperrbildschirm); Anleitung in
  `probe/windows-widget/README.md`, Abschnitt „Am echten PC“.
- Für GU-5 braucht es ein Entwicklerkonto des Besitzers im Microsoft Store (kostenlos, mit Ausweis und
  Selfie; angelegt am 2026-12-14, TD-105) und die erste Einreichung von Hand.
- Signatur über die SignPath Foundation, damit das MSIX auch ohne Store installierbar wäre: nicht Teil dieses
  Konzepts, möglich nach GU-5.
