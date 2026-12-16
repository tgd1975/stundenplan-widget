# Windows-Probe GU-1 – ein echtes Widget im Widget-Board

Kleinster Widget-Anbieter für das Widget-Board von Windows 11 (Win+W), gebaut mit .NET 8 und dem Windows App SDK
als COM-Server in einem MSIX mit der App-Erweiterung `com.microsoft.windows.widgets`. Die Probe beantwortet die
Fragen GUB-4 aus [konzepte/erledigt/gesamt.md](../../konzepte/erledigt/gesamt.md): Zeigt eine Karte unser gezeichnetes
Bild, wie groß sind klein, mittel und groß, erscheint „klein“ am Sperrbildschirm, läuft das Board auf einem Runner.

**Die Probe ist kein Teil des Stundenplan-Widgets.** Sie kommt in kein Release, liest keine Daten von WebUntis und
braucht kein Netzwerk. Sie zeigt nur selbst gezeichnete Testbilder.

## Was sie zeigt

Vier Widgets, alle mit Namen „Probe: …“:

| Widget | Größen | Inhalt |
| --- | --- | --- |
| Probe: Bild | klein, mittel, groß | das Testbild als PNG in einer `data:`-Adresse: Rahmen mit Eckmarken, Raster alle 10 und 100 Pixel, Streifen und Schachbrett aus 1, 2 und 4 Pixeln, Text in 9 bis 24 Pixeln, die eigenen Pixelmaße in der Mitte. Sechs Knöpfe: **Pixel −/+** (neun Stufen von 120×60 bis 2000×1000), **1×/2× Dichte** (zeigt das Bild in voller oder halber Breite: bei 200 % Skalierung ist 2× genau ein Bildpixel je Bildschirmpixel), **Bytes −/+** (eine Fläche aus zufälligen Pixeln, 20 kB bis 4 MB als PNG), **Hell/Dunkel** (Hintergrund des Bilds) |
| Probe: Maße | klein, mittel, groß | eine Leiter aus 25 Balken, 100 bis 700 Pixel breit und je 10 Pixel hoch. Der längste Balken, dessen weißer rechter Rand noch zu sehen ist, ist die nutzbare Breite der Karte; die Zahl der sichtbaren Balken zählt die Höhe |
| Probe: nur klein | klein | wie „Maße“; erscheint es am Sperrbildschirm zur Auswahl? |
| Probe: nur mittel | mittel | Gegenprobe: darf am Sperrbildschirm nicht zur Auswahl stehen |

Jede Karte nennt außerdem, was das Board über sich verrät: `$host.widgetSize` (klein, mittel, groß),
`$host.hostTheme` (hell, dunkel) und `$host.isUserContextAuthenticated` (ob Aktionen erlaubt sind; am Sperrbildschirm
voraussichtlich nicht). Jeder Aufruf des Boards steht im Protokoll `probe.log`
(`%LOCALAPPDATA%\Packages\StundenplanWidget.Probe_…\LocalState\`).

## Aufbau

| Datei | Zweck |
| --- | --- |
| `ProbeWidget.csproj`, `packages.lock.json` | .NET 8 (`net8.0-windows10.0.19041.0`), Windows App SDK (Base, Foundation, Widgets) eigenständig mitgeliefert, feste Versionen mit Lock-Datei |
| `Quelle/Program.cs`, `FactoryHelper.cs` | COM-Server wie in [Microsofts Anleitung](https://learn.microsoft.com/windows/apps/develop/widgets/implement-widget-provider-cs) |
| `Quelle/WidgetProvider.cs`, `Vorlagen.cs` | `IWidgetProvider`, Zustand je Widget, Karten (Adaptive Cards 1.5) |
| `Quelle/Testbild.cs` | Zeichnen mit `System.Drawing` (wie der Painter des Stundenplan-Widgets) |
| `Quelle/Protokoll.cs`, `Werkzeug.cs` | `probe.log`; `--assets` (Paketbilder) und `--selbsttest` (alle Testbilder hell und dunkel) |
| `Paket/AppxManifest.xml` | Paketbeschreibung: Identität, COM-Server, Widget-Erweiterung mit vier Definitionen |
| `Skripte/zertifikat.ps1`, `bauen.ps1` | Testzertifikat erzeugen, MSIX bauen und signieren (nur in der CI) |
| `Skripte/installieren.ps1`, `entfernen.ps1`, `bericht.ps1` | für den PC: installieren, entfernen, Bericht sammeln |
| `Skripte/board-pruefen.ps1` | für die Runner: installieren, COM-Server aktivieren, Win+W, Bildschirmfotos, Protokoll |

Gebaut wird in `.github/workflows/windows-probe.yml` (Pull Request mit Änderungen unter `probe/`, oder von Hand):
`bau` erzeugt ein selbst signiertes Testzertifikat, baut und signiert das MSIX für x64 und arm64 und lädt es als
Artefakt `windows-probe` hoch (`.msix`, `.cer` – nur der öffentliche Teil –, die Skripte, diese Datei). Der private
Schlüssel liegt nur im Zertifikatsspeicher des Runners und vergeht mit dem Lauf; es gibt keine `.pfx` und kein Passwort.
`board` versucht auf `windows-11-arm` und `windows-latest`, das Paket zu installieren und das Board zu öffnen
(Artefakte `board-…`).

## Am echten PC (Windows 11, Entwicklermodus)

Vorher den Entwicklermodus einschalten (Einstellungen, System, Für Entwickler; laut Microsofts Anleitung für
Widget-Anbieter vorgesehen). Für die Widgets am Sperrbildschirm braucht Windows 11 mindestens Build 26100.5061
(Release Preview 08/2025, nachsehen unter Einstellungen, System, Info); fehlt dort die Funktion, liegt es nicht an
der Probe. Die Artefakte eines Laufs verfallen nach 30 Tagen; danach den Ablauf „Windows-Probe“ unter Actions von
Hand starten.

1. Artefakt `windows-probe` des Laufs „Windows-Probe“ von GitHub laden (Actions, Lauf öffnen, unten „Artifacts“) und
   entpacken. Nur Artefakte von Läufen auf dem eigenen Branch oder von Hand gestartete Läufe im eigenen Repository
   nehmen: Das Skript vertraut dem mitgelieferten Zertifikat und läuft als Administrator.
2. Rechtsklick auf `installieren.ps1`, „Mit PowerShell ausführen“, die Rückfrage nach Administratorrechten bestätigen.
   Das Skript vertraut dem Testzertifikat (`TrustedPeople`) und installiert das Paket.
3. **Win+W**, im Board oben rechts auf „+“ (Widgets hinzufügen), ganz unten die „Probe“-Widgets: alle vier hinzufügen.
   Die Größe ändert sich über die drei Punkte oben rechts im Widget.
4. Fotografieren (Bildschirmfoto mit Win+Umschalt+S oder dem Handy; nicht verkleinern, aber nur die Karten der
   Probe ausschneiden – ohne Kontobild, Namen und die anderen Widgets des Boards, damit nichts Persönliches
   darauf ist) und die Windows-Skalierung dazuschreiben (Einstellungen, System, Anzeige, Skalierung):
   - **Maße:** „Probe: Maße“ in klein, mittel und groß, je bei 100 %, 150 % und 200 % Skalierung.
   - **Bild:** „Probe: Bild“ mittel und groß bei 100 % und bei 200 %: das Raster aus der Nähe (Handyfoto oder
     Ausschnitt) mit „1×“ und mit „2× Dichte“; ist es scharf oder verwaschen?
   - **Grenzen:** „Pixel +“ so lange drücken, bis das Bild nicht mehr erscheint oder die Karte einen Fehler zeigt.
     Foto der letzten guten und der ersten schlechten Stufe (die Textzeile nennt Pixel und Bytes). Ebenso mit
     „Bytes +“.
   - **Thema:** Windows auf hell und auf dunkel stellen (Einstellungen, Personalisierung, Farben), je ein Foto des
     Boards mit „Maße“ und „Bild“ (die Karte nennt `Thema hell/dunkel`).
   - **Sperrbildschirm:** Einstellungen, Personalisierung, Sperrbildschirm, dort die Widgets des Sperrbildschirms
     hinzufügen. Foto der Auswahlliste: Stehen „Probe: nur klein“, „Maße“ und „Bild“ darin und „Probe: nur
     mittel“ nicht? Danach Win+L und ein Foto des Sperrbildschirms mit dem Widget.
5. `bericht.ps1` ausführen: schreibt `probe-bericht.txt` auf den Schreibtisch (Windows-Version, Skalierung,
   Bildschirm, Protokoll der Probe mit Pfad ohne Benutzernamen; keine Namen, keine Zugänge).
6. Fotos und `probe-bericht.txt` zurückschicken.
7. Zum Schluss `entfernen.ps1`: entfernt Paket, Prozess und Zertifikat.
