# Windows-Paket mit Widgets im Widget-Board (GU-4)

Dasselbe Programm wie die ZIP, als MSIX-Paket verpackt, und zugleich der **Widget-Anbieter** für das Widget-Board von
Windows 11 (Win+W, auf Wunsch auch der Sperrbildschirm). Ein Programm, ein Paket: Wer es startet – der Nutzer, der
Autostart oder das Board –, ist gleich; es lädt seine Daten selbst und hält Zugänge, Passwort und Sitzung an der einen Stelle,
die das Einstellungsfenster verwaltet (DPAPI, SI-1). Die Karten im Board zeigen nur, was das Widget am Schreibtisch auch zeigt.
Den Zugang gibt man nie in einer Karte ein: „Zugang einrichten“ in der Karte öffnet das Einstellungsfenster der App.

Dieses Verzeichnis baut zwei Pakete aus einem Quelltext (GU-5). Das **Testpaket aus der CI** (Profil `test`, selbst signiert, nur für den
eigenen Rechner) und das **Paket für den Microsoft Store** (Profil `store`): x64 und arm64 als ein `.msixbundle`, nicht signiert (der Store signiert),
gebaut vom Release-Lauf. Beide unterscheiden sich nur in der Identität (`identitaet.json`, eine Stelle: Name, Publisher, Anzeigename, Store-ID) und
in der Signatur. Einreichung, Zugangsdaten und Ablauf: [docs/entwicklung/store.md](../../docs/entwicklung/store.md) und
[releases.md](../../docs/entwicklung/releases.md#microsoft-store-und-msix).

## Was die Widgets können

Neun Widgets, jedes mehrfach anheftbar: Nächste Stunde, Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten,
Mitteilungen, Übersicht und das Sammelwidget. Größen: klein, mittel, groß – **klein** bieten nur Nächste Stunde, Stundenplan,
Hausübungen und Tests an, deshalb stehen nur diese am Sperrbildschirm zur Auswahl (SBE-5).

- **Bild:** der `Painter` der App zeichnet das Widget in der Größe der Karte; das Board zeigt es als Bild (`data:`-PNG, doppelte
  Dichte für 150 und 200 % Skalierung, je ein Bild für hell und dunkel; bei festem Design nur eines). Der Inhalt steht zusätzlich als
  Text für die Sprachausgabe in der Karte. Designs, Farbvorlagen und Feste wie am Schreibtisch.
- **Widget anpassen** (die drei Punkte im Widget): Kind (oder „alle“) und die Einstellungen, die das Fenster am Schreibtisch je Widget
  hat (Kompakt, Überfälliges, Entschuldigte und Gelesene ausblenden, Bereiche des Sammelwidgets).
- **Mittel und groß:** Knöpfe ◀ ▶ (Kind wechseln, nur bei „alle“ mit mehreren Kindern) und der Knopf zu den Einstellungen.
  Tippen auf die Karte öffnet WebUntis im Browser. Ohne Zugang steht „Zugang einrichten“ in der Karte.
- **Zeit:** der Stundenwechsel erscheint ohne neuen Abruf zur vollen Minute (`Views.NextChange`), geladen wird im üblichen Rhythmus.
- **Am Sperrbildschirm** (`isUserContextAuthenticated = false`) gibt es nur das Öffnen von WebUntis; die Knöpfe fehlen.

## Aufbau

| Datei | Zweck |
|---|---|
| `manifest.py` | erzeugt `AppxManifest.xml`: neun Widget-Definitionen, COM-Server, Bilder; Namen und Beschreibungen aus `gemeinsam/texte.json` |
| `test_manifest.py`, `test_paket.py` | prüfen, dass Manifest und `windows/src/Karten.cs` zusammenpassen und das Paket nichts Verbotenes enthält (SI-5, SI-8, SI-10) |
| `zertifikat.ps1` | Testzertifikat im Lauf (privater Schlüssel nicht exportierbar, nie im Artefakt) |
| `bauen.ps1` | `dotnet publish -p:Paket=true`, Architektur prüfen, Bilder, Manifest, `makeappx`, `signtool` |
| `installieren.ps1`, `entfernen.ps1` | Testpaket und Testzertifikat auf einem PC einrichten und wieder entfernen |
| `pruefen.ps1` | CI: Paket installieren, COM-Klasse aktivieren wie das Board |
| `manifest-ersatz.sh` | nur zum Übersetzen unter Linux (ersetzt `mt.exe`); ausgeliefert wird unter Windows |

`StundenplanWidget.csproj` baut ohne Angabe die ZIP wie bisher (ohne Windows App SDK, ohne Anbieter); mit `-p:Paket=true` das
Programm für das Paket (Windows App SDK mit eigener Laufzeit, `windows/anbieter/`, eigene Lock-Datei
`StundenplanWidget.paket.packages.lock.json`). Was im Anbieter steckt, ist nur die Anbindung an COM und das Windows App SDK
(`windows/anbieter/`); was eine Karte zeigt und wie sie reagiert, steht in `windows/src/Karten.cs`, `KartenDienst.cs` und
`KartenBild.cs` und hat Tests.

Start durch das Board: Windows startet `StundenplanWidget.exe -RegisterProcessAsComServer`. Das Programm läuft dann **ohne
Fenster und ohne Symbol im Infobereich**, lädt die Daten und füllt die Karten. Es beendet sich zehn Minuten nach der letzten
Karte, wenn nichts anderes (Fenster am Schreibtisch) läuft. Startet der Nutzer es danach von Hand, während es unsichtbar läuft,
zeigt dieser Start die Fenster am Schreibtisch in dem laufenden Programm statt eines zweiten.

## Maße der Karten

Microsoft nennt für das Board keine Pixelmaße der Größen klein, mittel und groß. Belegt ist nur das Auswahlbild der mittleren
Größe: 300 × 304 (Windows-App-Doku „Integrate with the widget picker“, abgerufen für GU-4). Ebenso dokumentiert: Rand 16, Kopf
mit Name und Symbol 48, Abstand 4, alles in Vielfachen von 4. Klein (144 × 146) und groß (300 × 620) sind daraus **abgeleitet
und nicht gemessen** (halbe Breite und Höhe abzüglich der Lücke 12; doppelte Höhe plus Lücke). Alle Maße stehen an **einer** Stelle:
`KartenMasse` in `windows/src/Karten.cs`. Stimmt am echten PC etwas nicht, ändert man nur diese Tabelle (TD-106).

## Am echten PC (Windows 11, Entwicklermodus)

Ob die Widgets mit dem Testpaket im Board erscheinen, wie sie dort aussehen und ob die Knöpfe wirken, kann nur ein echter PC
zeigen; die CI prüft Bau, Signatur, Installation und das Aktivieren des COM-Servers (Befund im Artefakt `aktivierung-…`).

Vorher den Entwicklermodus einschalten (Einstellungen, System, Für Entwickler). Für Widgets am Sperrbildschirm braucht Windows 11
mindestens Build 26100.5061 (Einstellungen, System, Info). Artefakte verfallen nach 30 Tagen; danach den Ablauf „Windows-Paket“
unter Actions von Hand starten.

1. Artefakt `windows-testpaket` des Laufs „Windows-Paket“ laden (Actions, Lauf öffnen, unten „Artifacts“) und entpacken.
   Nur Läufe auf dem eigenen Branch oder von Hand gestartete Läufe im eigenen Repository nehmen: Das Skript vertraut dem
   mitgelieferten Zertifikat und läuft als Administrator.
2. Rechtsklick auf `installieren.ps1`, „Mit PowerShell ausführen“, Administratorrechte bestätigen. Das Testpaket ist eine eigene
   Installation neben der ZIP und teilt mit ihr den Datenordner (siehe „Daten der ZIP“ unten).
3. **Win+W**, im Board oben rechts „+“, die neun Widgets „Stundenplan“ suchen und anheften. Größe über die drei Punkte im Widget.
4. Beim ersten Mal sagen die Karten „Zugang einrichten“. Darauf tippen: Das Einstellungsfenster öffnet sich; Zugang eintragen
   (am besten ein Testzugang). Danach füllen sich die Karten.
5. Prüfen und fotografieren (Bildschirmfoto mit Win+Umschalt+S; nur die Karten ausschneiden, ohne Kontobild, Namen und andere Widgets
   des Boards), jeweils mit der Windows-Skalierung dazu (Einstellungen, System, Anzeige):
   - **Erscheinen** alle neun? Stehen Namen und Beschreibung in der Liste? Zeigen die Karten ihr Bild, oder bleibt die Fläche
     leer oder fehlerhaft (dann trägt das Bild in der Karte nicht: das Ergebnis genau so melden, nichts umbauen)?
   - **Maße:** Füllt das Bild die Karte, oder bleibt Rand, ist es abgeschnitten oder verzerrt? Je Art in klein, mittel, groß,
     bei 100, 150 und 200 %. Bitte beschreiben, an welcher Seite wie viel fehlt: daraus werden die Zahlen in `KartenMasse`.
   - **Hell und dunkel:** Windows auf hell und dunkel stellen (Einstellungen, Personalisierung, Farben): wechselt das Bild?
   - **Bedienung:** ◀ ▶ bei „alle“ mit mehreren Kindern; Knopf zu den Einstellungen; Tippen auf die Karte öffnet WebUntis im Browser;
     „Widget anpassen“ (drei Punkte): Kind und Einstellungen ändern, „Fertig“.
   - **Daten der ZIP (SI-6, SI-11):** Ist daneben die ZIP-Fassung eingerichtet, zeigt das Paket beim ersten Start schon deren Zugang
     (Karten mit Daten statt „Zugang einrichten“). Das hat die CI so gemessen (`uebernahme.ps1`, Ergebnis unten); bleibt es am echten PC
     bei „Zugang einrichten“, genau so melden.
   - **Neustart:** Windows abmelden und anmelden: sind die Widgets mit ihren Einstellungen wieder da?
   - **Sperrbildschirm:** Einstellungen, Personalisierung, Sperrbildschirm, Widgets: Stehen nur Nächste Stunde, Stundenplan,
     Hausübungen und Tests zur Auswahl? Win+L: zeigt die Karte das Bild?
6. Zum Schluss `entfernen.ps1`: entfernt Paket, Prozess des Pakets und Testzertifikat. Die ZIP-Fassung bleibt unberührt.

## Selbst bauen (Windows, .NET-8-SDK und Windows SDK)

```powershell
windows\paket\zertifikat.ps1 -Ausgabe ergebnis
# die Bilder des Pakets zeichnen die Tests (Mock-Server auf Port 8765 starten: python tools\mock_untis.py 8765):
$env:STUNDENPLAN_PAKETBILDER = "$PWD\paketbilder"; $env:STUNDENPLAN_REPO = "$PWD"
dotnet test windows\tests\StundenplanWidget.Tests.csproj
windows\paket\bauen.ps1 -Architektur x64 -Version 0.1.1.0 -Fingerabdruck <aus der Ausgabe> -Ausgabe ergebnis -Bilder paketbilder
```

## Daten der ZIP-Fassung (Übernahme, SI-11)

Die ZIP legt ihre Daten unter `%APPDATA%\StundenplanWidget` ab (Einstellungen, Passwörter mit DPAPI). Offen war, ob das Paket sie sieht oder Windows
ihm einen leeren, privaten Speicher gibt. Der Job „COM-Aktivierung und Übernahme“ des Ablaufs „Windows-Paket“ misst es auf `windows-latest`
(x64) und `windows-11-arm`: `uebernahme.ps1` legt Platzhalterdateien und ein DPAPI-Geheimnis an, installiert das Testpaket und startet ein
Programm mit der Identität des Pakets (`Invoke-CommandInDesktopPackage`, der Beweis steht in `uebernahme.txt`, Artefakt `aktivierung-<Runner>`).
Ergebnis auf beiden Runnern: das Paket sieht die Dateien der ZIP, entschlüsselt das Geheimnis, schreibt in den echten Ordner
(`LocalCache\Roaming` des Pakets bleibt leer) und ändert vorhandene Dateien dort. Folgen:

- Die Zugänge der ZIP gelten im Paket nach dieser Messung ohne Übernahmecode; ein Wechsel von der ZIP auf das Paket (und zurück) braucht dann keine neue
  Einrichtung.
- Beide Fassungen teilen einen Datenordner, wenn es ihn bei der Installation schon gibt; Änderungen der einen sieht die andere. Gibt es ihn
  nicht (nur das Paket), leitet Windows die Daten in den privaten Speicher des Pakets um (`LocalCache\Roaming`), und sie verschwinden beim
  Deinstallieren; der Ordner der ZIP bleibt dagegen nach dem Deinstallieren des Pakets liegen.
- Der Schritt „Ablageort der Daten wie dokumentiert“ (`ablageort_pruefen.py`) prüft beide Fälle und scheitert bei einer Abweichung.
- In der CI mit einem Probeprogramm unter Paketidentität gemessen; für die EXE im Paket am echten PC zu bestätigen (TD-106: Zugang der ZIP
  sichtbar? Schreibt das Paket in den echten Ordner?). Die EXE bekommt keinen Messschalter.
