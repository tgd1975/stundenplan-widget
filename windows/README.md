# stundenplan-widget – Windows

Desktop-Widgets mit Daten aus WebUntis – für Schüler- und Eltern-Konten, auch mit mehreren
Kindern und mehreren Zugängen. Beliebig viele Widgets gleichzeitig, jedes für ein bestimmtes
Kind oder für „alle“.

| Widget | Inhalt |
|---|---|
| **Stundenplan** | heutiger Schultag; nach dem Ende der letzten (nicht entfallenen) Stunde der nächste („Morgen“, am Freitagnachmittag „Montag“, nach den Ferien das Datum). Stundennummer, Uhrzeit, Fach, Raum, Lehrkraft, Hinweise; Doppelstunden zusammengefasst; Entfall rot/durchgestrichen, Vertretung/Raumänderung orange, Prüfungen violett, laufende Stunde hervorgehoben |
| **Nächste Stunde** | beantwortet „was ist jetzt, wohin geht es als Nächstes?“ für ein Kind: **Jetzt** (laufende Stunde mit Hintergrund, „3. Stunde, bis 10:35“), in der Pause **Pause** („bis 10:50“), dazu **Dann** und **Danach** (das ist, wenn Dann entfällt, die nächste stattfindende Stunde desselben Tages). Je Zeile Fach, Lehrkraft, Raum; Entfall mit **✗ Entfall** rechts statt des Raums (Fach durchgestrichen, rot), Änderungen mit **⇄** und Wort („Raum 112 statt 105“, „Vertretung statt MUE“, orange). Vor der Schule „1. Stunde 07:50“, nach der letzten Stunde „Schluss für heute“ mit dem nächsten Schultag, an freien Tagen „Keine Stunden bis morgen“. Rechnet nur aus den geladenen Stunden und der Uhr (`Views.NextLesson`): der Stundenwechsel erscheint genau zur vollen Minute ohne neuen Abruf (Wecker auf `Views.NextChange`, `WidgetApp.ArmChangeTimer`; zusätzlich zeichnet der 15-Sekunden-Takt neu) |
| **Hausübungen** | offene nach Fälligkeit (heute/morgen fällig: orange), danach erledigte ausgegraut mit ✓ |
| **Tests** | ab heute: Datum, Uhrzeit, Fach, Art, Stoff, Raum (in ≤ 3 Tagen: violett) |
| **Klassenbucheinträge** | Klassenbucheinträge der letzten 30 Tage, neueste zuerst (Grund, Fach, Text) |
| **Abwesenheiten** | Abwesenheiten und Verspätungen der letzten 30 Tage, neueste zuerst; nicht entschuldigte („offen“) rot; entschuldigte nach 7 Tagen ausgeblendet (Menü **Entschuldigte ausblenden**: 3, 7, 14 Tage, nie) |
| **Mitteilungen** | Nachrichten des Tages (★) und Mitteilungen (✉) – ungelesene immer, gelesene 14 Tage lang (Menü **Gelesene ausblenden**: 3, 7, 14 Tage, nie = 30 Tage); Ungelesenes blau markiert. Gehört zum Zugang: bei „alle“ die Mitteilungen aller Zugänge zusammen |
| **Sammelwidget** | mehrere Bereiche als Liste untereinander – du wählst, welche (der Stundenplan ganz, sonst höchstens drei Einträge und „+ N weitere“); Kompakt ist beim neuen Sammelwidget eingeschaltet |
| **Übersicht** | das Wichtigste: ★ Nachricht des Tages, ✉ ungelesene Mitteilung, ✗ Entfall, ⇄ Änderung, ✎ Test, ☐ fällige Hausübung, ⚑ Abwesenheit, ☰ Klassenbucheintrag – bei mehreren Kindern mit Vorname |

Der **Stand** unten rechts steht in jedem Widget als „Stand 09:12“, am Tag nach dem letzten Abruf als „Stand gestern 16:30“, davor
mit Datum („Stand 12.12. 16:30“; `Views.StandText`, bei mehreren Zugängen der älteste Abruf).

Regeln und Datenquellen: [docs/DESIGN.md](../docs/DESIGN.md) (gemeinsam mit Android und Linux).

## Installation

**Variante A – fertige ZIP:** `StundenplanWidget-Windows-….zip` entpacken (ganz, nicht nur die EXE) und
`StundenplanWidget.exe` starten. Die ZIP bringt die Laufzeit (.NET 8) selbst mit, du musst nichts
installieren. Sie ist deshalb rund 64 MB groß. Windows SmartScreen meldet eventuell „Unbekannter
Herausgeber“ (die Datei ist nicht signiert) → „Weitere Informationen“ → „Trotzdem ausführen“.

**Variante B – selbst bauen (empfohlen, wenn SmartScreen stört):** das [.NET-8-SDK](https://dotnet.microsoft.com/download/dotnet/8.0)
installieren, den Quelltext (dieses Repository) laden und im Ordner `windows` aufrufen:

```bat
dotnet publish StundenplanWidget.csproj -c Release -r win-x64 --self-contained true -o paket
```

Ergebnis: der Ordner `paket` mit `StundenplanWidget.exe` und der Laufzeit, wie in der ZIP. Ohne `-r … --self-contained`
(`dotnet build StundenplanWidget.csproj -c Release`) entsteht eine kleinere EXE, die ein installiertes .NET 8
(Desktop-Laufzeit) braucht. Die Schmuckbilder für Jahreszeiten und Feste werden aus `..\assets\decor\` in die EXE
eingebettet. Die Abhängigkeit (DPAPI-Paket von Microsoft) steht mit fester Version in `StundenplanWidget.packages.lock.json`.

Voraussetzung: Windows 10 (ab Version 1607) oder 11, 64-Bit. Nicht mehr unterstützt sind 32-Bit-Windows und Windows 10 vor Version 1607 (das Programm läuft seit der Umstellung auf .NET 8). Unter Windows 11 auf ARM läuft das Programm emuliert.

## Einrichtung

Beim ersten Start erscheint ein Stundenplan-Widget und das Fenster **„Zugänge & Einstellungen“**
mit dem Dialog für den ersten Zugang:

1. **Schule suchen** (Name oder Ort) und Treffer anklicken – füllt Server und Schulname.
   Alternativ die Adresse der WebUntis-Anmeldeseite in das Feld *Server* einfügen,
   z. B. `https://nessa.webuntis.com/WebUntis/?school=gym-musterstadt`.
2. **Benutzername und Passwort** wie bei der WebUntis-Anmeldung im Browser – Schülerkonto
   (ein Kind) oder Eltern-Konto (alle verknüpften Kinder werden gefunden).
3. **Klasse** normalerweise leer lassen. Nur wenn der Stundenplan des Kindes gesperrt ist, die
   Klasse eintragen (z. B. `8b`) – dann wird der Klassenplan gezeigt.
4. **„Verbindung testen“** zeigt die gefundenen Kinder und welche Bereiche verfügbar sind,
   z. B. `✓ Mia Muster (5a): 44 Stunden, 2 Hausübungen, 1 Tests, 1 Klassenbucheinträge, 0 Abwesenheiten` bzw.
   `nicht verfügbar – Tests: Keine Berechtigung …`. → „OK“ → „Speichern“.

Im selben Fenster: weitere Zugänge hinzufügen, bearbeiten, entfernen; bei den **Kindern**
Anzeigename und Geburtstag (für die Ballons); **Widgets** und **Anordnung der Widgets** (Reihenfolge, Höhe, siehe unten);
**Anzeige** (Aktualisieren
alle … Minuten, Grunddesign Wie Windows/Dunkel/Hell, Breite neuer Widgets, Deckkraft, Kürzel statt
Namen, Lehrkraft anzeigen, Mit Windows starten), **Design** und **Feste**.

## Bedienung

| Aktion | Wirkung |
|---|---|
| Ziehen mit linker Maustaste | Widget verschieben (Position wird je Widget gespeichert). Bei der Anordnung Zeile, Spalte oder Block stellt das die Anordnung auf „frei“: das Widget bleibt, wo du es loslässt, die anderen bleiben stehen |
| Ziehen am rechten Rand | Breite ändern (je Widget gespeichert); in einer Anordnung rücken die übrigen nach |
| ◀ ▶ oder Klick auf den Namen, Mausrad über dem Kopf | bei „alle“: zum vorigen/nächsten Kind wechseln (Anzeige „1/2“) |
| Doppelklick | WebUntis im Browser öffnen |
| Rechtsklick auf ein Widget | **Kind** ▸ (Alle bzw. ein bestimmtes Kind), beim Sammelwidget **Bereiche** ▸ (welche Bereiche es zeigt, mindestens einer), **Immer im Vordergrund**, **Größer**, **Kleiner**, **100 %** (je 5 Prozentpunkte, 70 bis 130 %), **Widget entfernen**, dazu die Einträge des Infobereich-Menüs |
| Symbol im Infobereich (Rechtsklick) | **Widget hinzufügen** ▸ (neun Arten), **Zugänge & Einstellungen …**, **Jetzt aktualisieren**, **Mit Windows starten**, **Info**, **Beenden** |
| Doppelklick auf das Symbol | alle Widgets kurz nach vorn holen |

„Alle“ heißt bei Stundenplan, Nächste Stunde, Hausübungen, Tests, Klassenbucheinträgen, Abwesenheiten und Sammelwidget:
zwischen den Kindern wechseln. Bei der Übersicht: alle Kinder gemeinsam in einer Liste, jeweils mit
Vorname. Mitteilungen gehören zum WebUntis-Zugang: ein bestimmtes Kind wählt dessen Zugang, „Alle“
zeigt die Mitteilungen aller Zugänge zusammen.

Beim Sammelwidget sind anfangs alle sechs Bereiche da; unter **Bereiche** ▸ lassen sich einzelne
abwählen (das Menü bleibt dafür offen). Das Sammelwidget zeigt die Bereiche untereinander, je mit
Überschrift; ein neues Sammelwidget ist **Kompakt – eine Zeile je Stunde**; bei fester Höhe fällt die Überschrift mit ihrem ersten Eintrag weg. Die Mitteilungen
sind die des Zugangs des gerade gezeigten Kindes.
Neue Widgets nehmen bei der Anordnung „frei“ den ersten freien Platz mit ihrer echten Höhe (oben rechts beginnend,
24 px Abstand zum Rand und zum nächsten), sonst das Ende der Reihenfolge.

## Anordnung, Reihenfolge und Höhe

Unter *Zugänge & Einstellungen → Widgets* und *Anordnung der Widgets*:

- **Anordnung** (für alle Widgets): **Frei** (jedes Widget bleibt, wo es steht), **Zeile** (nebeneinander), **Spalte**
  (untereinander) oder **Block** (Raster mit wählbarer Spaltenzahl). Zeile, Spalte und Block ordnen in der Reihenfolge der
  Widget-Liste an, mit 24 px sichtbarem Abstand, am rechten oder linken Rand oder mittig. Eine zu breite Zeile oder ein zu breiter Block (es zählen höchstens so viele Spalten,
  wie in die Breite passen) und eine zu hohe Spalte brechen um (Arbeitsbereich des Bildschirms). Wird ein Widget höher oder niedriger (neue Daten,
  Kindwechsel, feste Höhe), ordnet sich der Rest neu, damit nichts überlappt.
- **Reihenfolge**: in der Widget-Liste mit den Pfeilen ↑ und ↓.
- **Höhe je Widget**: *so hoch wie der Inhalt* oder *fest* (120 bis 1600 Pixel). Bei fester Höhe fallen die letzten
  ganzen Einträge weg, dafür steht am Ende „+ N weitere“.
- **Größe je Widget**: 70 bis 130 % in Schritten von 5 (Zahlenfeld im Reiter *Widgets* oder Menü des Widgets). Schrift, Zeilenhöhe,
  Abstände und Breite wachsen gemeinsam; der Umbruch bleibt gleich. Die Fenstergröße wird einmal gerundet.
- **Bildschirm** (Reiter *Anordnung*): Zeile, Spalte und Block ordnen auf dem gewählten Bildschirm an (Vorgabe Hauptbildschirm,
  ausgewählt nach Größe und Lage, zum Beispiel `2560x1440+1920+0`). Fehlt er, stehen die Widgets auf dem Hauptbildschirm und kehren
  zurück, sobald er wieder da ist. Neue Widgets kommen auf den gewählten Bildschirm. „Frei“ nutzt alle Bildschirme; ein Widget,
  dessen Mittelpunkt auf keinem liegt, kommt auf den Hauptbildschirm. Jeder Bildschirm hat seinen Maßstab (Per-Monitor-DPI v2,
  zum Beispiel 150 %): Widgets, Rand und Abstand wachsen mit ihm.
- Ein Widget mit der Maus zu ziehen stellt die Anordnung auf „frei“. Zurück zu „frei“ über die Einstellungen:
  die Widgets bleiben an ihren Plätzen. Einstellungen aus älteren Versionen ohne Anordnung gelten als „frei“, die
  Positionen bleiben.

Standardmäßig liegen die Widgets auf dem Desktop hinter allen Fenstern; „Immer im Vordergrund“
legt ein Widget über alle Fenster.

Fehler eines Bereichs (z. B. „Tests: Keine Berechtigung“) stehen im jeweiligen Widget, die anderen
Bereiche laufen weiter. Abwesenheiten und Klassenbucheinträge werden getrennt geladen; sperrt die
Schule einen der beiden, steht der Fehler nur dort. Anmelde- und Verbindungsfehler eines Zugangs stehen unten im Widget.

## Info

Im Menü des Infobereichs (und im Rechtsklick-Menü der Widgets) und im Einstellungsfenster (Knopf **Info**):
Symbol, Name und Version, Beschreibung („stundenplan-widget ist ein eigenes Projekt und nicht von Untis. Untis und WebUntis sind
Marken der Untis GmbH.“ – „Keine Werbung, kein Tracking, keine Server außer WebUntis.“), Links zur Website, zur Anleitung für Windows, zum Quelltext, zu
„Problem melden“ und „Auf meinem Gerät geprüft“ (öffnet die Vorlage `geraet.yml` schon ausgefüllt: Plattform, Gerät aus den
BIOS-Angaben, Windows-Version, Version; `AboutInfo.DeviceLink`; alle in der Tintenfarbe `accent`), dann © 2026 tgd1975 mit MIT-Lizenz (Text unter „Lizenztext anzeigen“).
Unter **Fehlerbehandlung** stehen die Versionen von Widget, Windows und .NET (die Laufzeit des Programms) – ohne Namen, Schulen oder
Zugänge – mit einem Knopf zum Kopieren. Die Version trägt die CI beim Release in die EXE ein (`Program.cs`); eine selbst
gebaute EXE zeigt die dort stehende.

**Diagnose erstellen …** (ebenfalls unter „Fehlerbehandlung“): ruft jeden Zugang einmal ab und speichert über einen
Speichern-Dialog (Vorgabe `stundenplan-diagnose.json` in Dokumente) den Aufbau und die Statuswerte der
Serverantworten. Regeln (SI-7), auf allen Plattformen gleich (`anonymize` in `linux/untis.py`, Testfälle in
`gemeinsam/faelle/diagnose.json`):

- Texte werden zu `<Text, 12 Zeichen>` (Unicode-Codepunkte); stehen bleiben nur leere Texte, `true`/`false`,
  Datums- und Zeitformen und Aufzählungswerte (`A-Z a-z 0-9 _ -`, höchstens 40 Zeichen) unter den bekannten Schlüsseln.
- Kennungen (jede Zahl größer 0 unter `id` und Schlüsseln, die auf `Id`/`Ids` enden, und Objektschlüssel aus Ziffern)
  werden durch Nummern 1, 2, 3 … ersetzt, gleiche Kennung = gleiche Nummer im ganzen Bericht. Das gilt in jeder
  Schreibweise (`1234`, `1234.0`, `1.234e3`, `12340e-1`) und jeder Größe; gleich ist, was mathematisch gleich ist,
  ohne Rundung. Dafür liest die Diagnose die Zahlen der Antworten als Text (`RawJson.cs`), nicht über double oder
  decimal; der Rohtext einer Kennung kommt nie in die Datei. Werte unter Schlüsseln mit
  „birth“ werden `<Datum>`. Listen sind auf drei Einträge gekürzt, mehr als 12 Ebenen werden zu `…`.
- Fehler im Bericht sind feste Texte der Form `<Code>: <fester Text>` (`error`, `sectionErrors`, `messagesError`):
  nichts vom Server, Zugang (Server, Schule, Benutzer, Klasse) oder von Windows. Eine fremde Ausnahme steht nur als
  `0: <Typname>`; kann Windows ein gespeichertes Passwort nicht entschlüsseln, steht `0: Windows-Verschlüsselung (DPAPI):
  Lesen fehlgeschlagen` und es wird nicht angemeldet. Der Abruf je Aufruf heißt `rpc:<Methode>` oder der Pfad ohne Query.
- Je Zugang steht `serverVersion` im Bericht (nur Ziffern und Punkte, `""` = unbekannt).
- Passwort, Token und Sitzungsschlüssel kommen nie hinein.

JSON-Format (`version: 2`, `accounts` mit `calls`) wie unter Linux. Bitte vor dem Weitergeben kurz durchsehen.

## Design und Feste

Unter *Zugänge & Einstellungen → Design*: „Standard“, „Jahreszeiten“ oder eine Farbvorlage (Weltraum,
Ozean, Dschungel, Einhorn, Lava, Goth). Bei den Jahreszeiten wechseln Hintergrundton, Akzentfarbe (Name,
Trennlinie) und ein Schmuckbild oben rechts – ohne Text. Zu jedem Design kommen:

- der **Geburtstag** eines angezeigten Kindes (Ballons),
- **Silvester und Neujahr** am 31. Dezember und 1. Jänner (Feuerwerk),
- und – nur wenn ausgewählt – ein Fest: **Weihnachten** (Advent bis 6. Jänner), **Chanukka** (mit der
  Zahl der Lichter, der Tag zeigt ab Mitternacht das Licht des Abends) oder **Ramadan und Zuckerfest**. Es ist höchstens ein
  Fest wählbar. Ramadan und Zuckerfest richten sich nach der Mondsichtung; dafür lässt sich der Beginn
  um −2 … +2 Tage verschieben.

Maße und Schriften folgen `docs/gestaltung/tokens.json` (Schriftgrößen in pt = px × 0,75, Balken 4 × 34 px, Pill mit 6 px Innenabstand);
`tests/Anzeige.cs` vergleicht sie damit. **Plattformgrenze:** Das Fenster hat eckige Ecken mit 1-px-Rand, `radius-widget` (22 px) gilt
unter Windows nicht – eine Region hätte harte Treppen, glatte Ecken bräuchten ein Fenster mit Alphakanal.

Angezeigt ist bei einem Widget für ein bestimmtes Kind dieses Kind, bei „alle“ das gerade gezeigte,
bei der Übersicht alle ausgewählten Kinder. Textfarben bleiben die des Grunddesigns (Dunkel/Hell).

## Technisches

- Abruf pro Zugang nacheinander in **einer** WebUntis-Sitzung: JSON-RPC-Anmeldung, daraus ein
  Token für die REST-Schnittstelle (mit `Tenant-Id`), ältere Endpunkte mit dem Sitzungs-Cookie,
  am Ende Abmelden. Stundenplan heute + 13 Tage, Hausübungen −7 … +28 Tage, Tests bis +42 Tage,
  Abwesenheiten und Klassenbucheinträge der letzten 60 Tage, Mitteilungen und Nachrichten des Tages. Rückfälle (z. B. ältere
  Endpunkte, Klassenplan) wie in [docs/DESIGN.md](../docs/DESIGN.md).
- Aktualisiert wird alle 30 Minuten (einstellbar), beim Tageswechsel, nach dem Aufwachen aus dem
  Standby und – nach einem Fehler – sobald wieder Netz da ist. Ein Prozess, ein Symbol, ein
  gemeinsamer Abruf aller Zugänge; danach zeichnen sich alle Widgets neu.
- Bei „Benutzername oder Passwort falsch“ und „Schule nicht gefunden“ versucht das Widget
  keine weiteren automatischen Anmeldungen (Schutz vor Kontosperre, auch nach einem Neustart),
  bis der Zugang geändert oder „Jetzt aktualisieren“ gewählt wird.
- Einstellungen: `%APPDATA%\StundenplanWidget\config.txt` (Zeilen `schlüssel=wert`; Zugänge als
  `account.<id>.…`, Widgets als `widget.<id>.…` – beim Sammelwidget `sections` mit den gewählten Bereichen (kommagetrennt; alte Zeilen `section`, `tabs` und `presentation` werden ignoriert),
  leer oder fehlend = alle; `height` = feste Höhe, 0 = nach Inhalt; die Reihenfolge der Zeilen ist die Reihenfolge der Widgets –,
  Anordnung als `layout`, `layoutSide`, `layoutColumns`, Anzeigenamen/Geburtstage als `alias.…`/`birthday.…`).
  Passwörter sind per Windows-DPAPI verschlüsselt (nur mit demselben Windows-Konto lesbar).
  Eine `config.txt` der Version 1 (ein Zugang, ein Fenster) wird beim ersten Start übernommen –
  ein Zugang und ein Stundenplan-Widget an der alten Position; die alte Datei bleibt ohne das
  Passwort als `config-v1.txt` erhalten.
- Unlesbare `config.txt` (gesperrt oder beschädigt): Windows meldet es und beendet sich, ohne etwas zu überschreiben
  (Plattformunterschied: die anderen Plattformen starten mit leerer Einstellung; unter Windows gingen sonst beim
  nächsten Speichern alle Zugänge verloren).
- Eine Sitzung je Zugang: Abruf im Hintergrund, „Verbindung testen“ und Diagnose warten aufeinander (Sperre je Zugang,
  `SessionLock.cs`), das Konto hat nie zwei Sitzungen gleichzeitig.
- Der Test-Build (`MOCK`, nur das Testprojekt `tests\StundenplanWidget.Tests.csproj`) erlaubt als einzige
  Ausnahme `http://127.0.0.1`; die ausgelieferte `StundenplanWidget.exe` enthält sie nicht (SI-5). Die CI prüft das am Paket.
- Verbindungen nur über `https://` (TLS 1.2 und 1.3 ausdrücklich eingestellt, nicht der Systemstandard); eine Adresse mit
  `http://` wird abgelehnt. Zertifikat und Rechnername prüft Windows.
- Letzter Stand je Zugang in `cache-<id>.json` → Anzeige auch offline nach Neustart.
- Autostart: Registry-Eintrag unter `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
- Fehlerprotokoll bei Abstürzen: `%APPDATA%\StundenplanWidget\error.log`.
- Quelltext (C# für .NET 8, WinForms; einzige Abhängigkeit ist das Paket `System.Security.Cryptography.ProtectedData` von Microsoft
  für DPAPI; flach in `src/`), geteilt in einen **Kern** ohne WinForms und System.Drawing und die **Oberfläche**. Projekte:
  `StundenplanWidget.csproj` (die App), `kern/Kern.csproj` (nur der Kern, wird in der CI gebaut), `tests/StundenplanWidget.Tests.csproj`
  (alle Tests) und `tests/kern/KernTests.csproj` (der Kern mit seinen Tests, läuft auch unter Linux). Kern: `Model.cs` (Datenmodell, JSON), `RawJson.cs` (Zahlen der Antworten als Text),
  `UntisSession.cs` (JSON-RPC, REST, Sitzung), `UntisApi.cs` (Abruf eines Zugangs), `Fetch.cs` (Abruf aller Zugänge),
  `Parse.cs` (Parser), `Logic.cs` (Tageslogik, Listen und ihre Zeilen, Übersicht, Nächste Stunde, Stand), `Present.cs` (was ein Widget
  zeigt, als reines Modell mit Tönen), `Refresh.cs` (wann geladen wird), `Palette.cs` (Farben aus
  `docs/gestaltung/tokens.json`), `Layout.cs` (Anordnung, Kürzen bei fester Höhe), `Feste.cs` (Jahreszeiten, Feste,
  Geburtstage), `Config.cs` (Einstellungen), `Cache.cs` (Zwischenspeicher), `Secrets.cs` (DPAPI), `SessionLock.cs`
  (Sperre je Zugang), `Diagnose.cs` (anonymisierte Diagnose), `AboutInfo.cs` (Version, Lizenz, Systemangaben),
  `Texte.cs` (erzeugt aus `gemeinsam/texte.json`, nicht von Hand ändern). Oberfläche: `Program.cs` (Start,
  Fehlerprotokoll), `App.cs` (Infobereich, Abruf, Widgets verwalten), `WidgetForm.cs` (ein Widget-Fenster),
  `Painter.cs` (zeichnet ein `Present`-Modell auf ein `Graphics`; Größe in Prozent und Skalierung des Bildschirms bekommt er vom Aufrufer), `Groesse.cs` und `Bildschirme.cs` (Größe und Bildschirme, reine Regeln im Kern), `Monitore.cs` (liest die Bildschirme mit Per-Monitor-DPI), `SettingsForm.cs` (Dialoge mit Reitern), `About.cs` (Info).
- Symbol: `app.ico` stammt aus `docs/gestaltung/app-symbol.svg` (PNG in 16, 24, 32, 48, 64, 128 und 256 px); neu erzeugen
  mit einem SVG-Renderer, der die Datei in diesen Größen als PNG schreibt, und die PNGs zu einer ICO-Datei zusammenfügen
  (zum Beispiel `convert 16.png … 256.png app.ico`). Das Ersatzsymbol in `App.cs` (`DrawAppSymbol`) zeichnet dieselben Formen.

## Widgets im Widget-Board (Paket)

Dasselbe Programm gibt es zusätzlich als MSIX-Paket mit allen neun Widget-Arten im Windows-11-Widget-Board und – für Nächste Stunde,
Stundenplan, Hausübungen und Tests in klein – am Sperrbildschirm. Die Karten zeigen das Bild des `Painter` (hell und dunkel, doppelte
Dichte) und den Inhalt zusätzlich als Text für die Sprachausgabe; „Widget anpassen“ wählt Kind und die Einstellungen des
Widgets; Zugang, Passwort und Sitzung bleiben in der App (DPAPI), nie in einer Karte. Vom Board gestartet läuft das Programm ohne
Fenster und Symbol im Infobereich. Ist die ZIP-Fassung schon eingerichtet, liest das Paket deren Zugänge mit (gleicher Datenordner; in der CI mit einem Probeprogramm
unter Paketidentität gemessen, für die EXE im Paket am echten PC zu bestätigen). Aufbau, Maße der Karten, Bau und Prüfung am echten PC: [paket/README.md](paket/README.md).
Quelltext: `src/Karten.cs` (Arten, Größen, Maße, Zustand, Vorlagen), `src/KartenDienst.cs` (Dienst hinter den Karten),
`src/KartenBild.cs` (Bild), `anbieter/` (COM und Windows App SDK; nur im Paket). `dotnet build StundenplanWidget.csproj` baut
weiterhin die ZIP-Fassung; mit `-p:Paket=true` die für das Paket.

## Tests

`tests/*.cs`: Tageslogik, Parser (`Parse.Date`, `Parse.Time`, HTML), Übersicht (Reihenfolge,
Vornamen), Klassenbucheinträge und Abwesenheiten getrennt, Mitteilungen (Auswahl, Reihenfolge,
Markierung, Fehler je Zugang), Sammelwidget als Liste (`Views.ListCut`, Überschriften), Bereiche des Sammelwidgets (Auswahl, mindestens einer), gegen den Mock-Server Schüler- und Eltern-Konto (beide Kinder, alle Bereiche, getrennte Abrufe),
Rückfall bei gesperrtem REST-Endpunkt für Tests, Header-Prüfung (Bearer-Token, `Tenant-Id`, Cookie),
Fehlerfälle, Übernahme der Version-1-Einstellungen, Bereiche in den Einstellungen (alte Zeilen ignoriert, ohne `sections` = alle), Zwischenspeicher, Jahreszeiten & Feste
(Chanukka-Termine 2023–2030, Ramadan/Zuckerfest, Advent, ein Fest je Auswahl, Geburtstage, eingebettete Bilder).
Info (Version, Lizenztext gleich `LICENSE`, Versionsangaben ohne Namen), Diagnose (alle Fälle und festen Fehlertexte aus
`gemeinsam/faelle/diagnose.json`, nicht abgeschrieben; die Schlüsselbund-Texte dort haben unter Windows
kein Gegenstück; JSON-Format; gegen den Mock-Server: kein Name, Text, Passwort, Token, Sitzungsschlüssel oder echte Kennung in der Datei).
Anordnung (Zeile, Spalte, Block, Umbruch, neuer Platz mit echter Höhe), feste Höhe (ganze Einträge, „+ N weitere“),
Einstellungen (alte ohne Anordnung = frei). Größe und Bildschirme: alle Abschnitte von `anordnung.json` (`tests/Anordnung.cs`), das Widget bei 80, 100 und 130 % und bei 150 % Maßstab, mehrere Bildschirme (zweiter rechts, links, höher, anderer Maßstab, abgesteckt) und das Menü (`tests/GroesseBildschirme.cs`), der Einstellungsdialog je Reiter bei 100 und 150 % ohne Rollen (`tests/Bildschirmfoto.cs`). Dazu die gemeinsamen Fälle aus `gemeinsam/faelle/` (Regeln mit `next_lesson`, `next_change` und `stand_text`, Auslesen, Feste, Diagnose;
`tests/Gemeinsam.cs`), `Palette` gegen `docs/gestaltung/tokens.json`, `Present` (was ein Widget zeigt, Töne) und `Refresh` (wann
geladen wird, darunter: nach „Benutzername oder Passwort falsch“ und „Schule nicht gefunden“ kein automatischer Abruf, alter Stand
bleibt). `tests/Bilder.cs` zeichnet alle Widget-Arten (dazu „Nächste Stunde“ in der Pause und nach der letzten Stunde, und drei Designs) hell und dunkel in Bitmaps, wenn `STUNDENPLAN_BILDER` auf
einen Ordner zeigt; `tests\ci.cmd` baut außerdem den Kern allein ohne WinForms und System.Drawing (`kern\Kern.csproj`). Die Karten im Widget-Board (`tests/Karten.cs`): Arten und Größen, Maße, Zustand und seine Prüfung, der Dienst mit Ersatz für Zeichnen
und Board, ohne Zugang und ohne Daten, Inhalt je Größe, „Widget anpassen“; `tests/KartenBilder.cs` zeichnet jede Art in jeder Größe hell und
dunkel (Artefakt `windows-bilder`, `windows-karte-*`). Nicht von der CI geprüft: das Aktivieren durch das Board (COM) und die Anzeige im Board.
Rückgabewert 1, wenn ein Test fehlschlägt. Die Tests suchen `LICENSE` und die Testfälle der Diagnose vom Arbeitsordner nach oben, sonst im Ordner aus `STUNDENPLAN_REPO`.

Mock-Server starten (Repository-Wurzel):

```bash
python3 tools/mock_untis.py 8765
```

Unter Windows (.NET-8-SDK; baut den Kern allein, dann das Testprojekt mit dem Schalter `MOCK`, übersetzt alle `tests\*.cs` mit
und führt sie mit `dotnet test` aus – je Abschnitt ein Testfall; die ausgelieferte `StundenplanWidget.exe` enthält die Ausnahme für
`http://127.0.0.1` nicht, SI-5):

```bat
cd windows
tests\ci.cmd
```

Abdeckung (coverlet, Pflicht in der CI, [Mitmachen](../docs/entwicklung/mitmachen.md#abdeckung)): mit gesetzter Umgebungsvariable `STUNDENPLAN_ABDECKUNG` (ein
Ordner) legt `tests\ci.cmd` dort die Cobertura-Berichte ab (`tests\abdeckung.runsettings`); ohne sie läuft alles wie sonst.

Einzeln: `dotnet test tests\StundenplanWidget.Tests.csproj` (anderer Port des Mock-Servers: Umgebungsvariable `STUNDENPLAN_MOCK_PORT`).
`dotnet test` und `dotnet build` verlangen die Pakete aus den Lock-Dateien (`*.packages.lock.json`): in der CI und mit
`CI=true` bricht die Wiederherstellung ab, wenn sie nicht stimmen; wer ein Paket ändert, ruft einmal `dotnet restore` auf und
committet die geänderte Lock-Datei.

Unter Linux und macOS (ohne Windows) läuft der Kern mit seinen Tests: `dotnet test tests/kern/KernTests.csproj` (Abschnitte, die
DPAPI, Zeichnen oder die Oberfläche brauchen, fehlen oder werden übersprungen; das komplette `dotnet test` läuft nur unter Windows).
Übersetzen lässt sich die ganze App auch dort, `EnableWindowsTargeting` steht in `Directory.Build.props`:
`dotnet build StundenplanWidget.csproj`. Genaue Befehle im Docker-Container: [Bauen](../docs/entwicklung/bauen.md).

## Einschränkungen

- Die ZIP ist ein Desktop-Widget, kein Eintrag im Windows-11-Widget-Board (Win+W) und nicht am Sperrbildschirm. Beides bietet nur das
  Paket (MSIX), das der Release-Lauf für den Microsoft Store baut ([paket/README.md](paket/README.md),
  [Einreichung](../docs/entwicklung/store.md)). Die ZIP bleibt für alle ohne Store.
- Schulen, die nur Anmeldung per Microsoft/Google/IServ (SSO) zulassen, funktionieren
  nicht – es wird ein WebUntis-Passwort benötigt.
- Einige Schulen sperren einzelne Bereiche für Schüler- oder Eltern-Konten; dann steht im Widget
  z. B. „Tests: Keine Berechtigung“. Für den Stundenplan hilft ggf. das Feld *Klasse*.
- Einige Antwortfelder (Kinderliste, Hausübungen für Eltern, Klassenbucheinträge) sind aus
  Open-Source-Clients erschlossen und bisher nur gegen den Mock-Server geprüft.
