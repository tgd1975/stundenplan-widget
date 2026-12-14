---
name: alle-plattformen
description: Eine Änderung an Regeln, Daten, Widgets, Farben oder Festen in stundenplan-widget durch alle fünf Plattformen führen – erst die Python-Referenz, dann Kotlin (Android), der Swift-Kern (iPhone und Mac) und C# (Windows), mit Tests je Plattform, Mock-Server und Doku. Mit Anleitungen für „neuer WebUntis-Bereich oder neues Widget“ und „neue Farbvorlage oder neues Fest“. Verwenden, sobald sich Verhalten ändert, das Nutzer auf mehr als einer Plattform sehen, und bei einem Fehler, der auf einer Plattform behoben wird.
---

# Eine Änderung auf allen Plattformen

**Gleiche Regeln überall:** `linux/untis.py` und `linux/feste.py` sind die Referenz; Android,
der Swift-Kern und Windows setzen dieselben Regeln um. Wer Logik ändert, ändert sie überall und
in den Tests. Regeln: `docs/DESIGN.md`; Grundsätze: `docs/entwicklung/index.md`.

## Wo was steht

| Teil | Linux (Referenz) | Android | iPhone und Mac | Windows |
|---|---|---|---|---|
| Abruf, Auslesen, Regeln | `linux/untis.py` | `core/Session.kt`, `Parse.kt`, `Model.kt`, `Rules.kt` | `Core/…/Untis.swift`, `Parse.swift`, `Model.swift`, `Rules.swift`, `Day.swift` | `src/Untis.cs`, `Model.cs`, `Logic.cs` |
| Darstellung | `linux/conky.py` | `core/Present.kt`, `WidgetRenderer.kt`, `Widgets.kt`, `res/` | `Present.swift`; `ios/Shared/WidgetViews.swift`, `ios/Widgets/`; `mac/…/WidgetView.swift`, `Board.swift` | `src/WidgetForm.cs` |
| Einstellungen | `linux/einstellungen.py`, `stundenplan.py setup` | `SettingsActivity.kt`, `WidgetConfigActivity.kt` | `ios/App/`, `ios/Shared/Intents.swift`; `mac/…/SettingsView.swift` | `src/SettingsForm.cs`, `Config.cs` |
| Feste, Paletten | `linux/feste.py` | `core/Feste.kt`, `res/drawable*/bg_*.xml`, `row_current_*.xml`, `res/values*/colors.xml` | `Feste.swift` | `src/Feste.cs` |
| Texte | `gemeinsam/texte.json` → `linux/texte.py` | → `core/Texte.kt`, `res/values/texte.xml` | → `Core/…/Texte.swift` | → `src/Texte.cs` |
| Tests | `linux/test_*.py` | `android/core/src/test/…/core/*Test.kt` | `ios/Core/Tests/`, `mac/Tests/` | `windows/tests/*.cs` |

Android unter `android/app/src/main/java/de/stundenplanwidget/app/`, Swift-Kern unter
`ios/Core/Sources/StundenplanCore/` – der Mac nutzt ihn über den Link
`mac/Sources/StundenplanMac/Core`, eine Änderung dort liefert also iPhone **und** Mac neu aus.
Texte: `gemeinsam/texte.json`, erzeugt von `tools/gemeinsam_texte.py`. Mock-Server: `tools/mock_untis.py`; gemeinsame Testfälle: `gemeinsam/faelle/`, fiktive Namen: `gemeinsam/fiktiv.json`.

## Texte: nur über `gemeinsam/texte.json`

**Ein neuer oder geänderter Text für Nutzer kommt nur über `gemeinsam/texte.json`** (Format, Erzeugen und
Prüfen: `docs/entwicklung/texte.md`). Wortlaut von Linux als Ausgangspunkt, Bedienhinweise (Tippen, Klicken,
Rechtsklick) als eigene Texte mit einer Fassung je Plattform. Dann `python3 tools/gemeinsam_texte.py` (schreibt
die erzeugten Dateien neu, nur die, die es schon gibt) und im Code `Texte` verwenden – nie eine Zeichenkette für
Nutzer in `stundenplan.py`, `Present.kt`, `strings.xml`, einem Layout, `Present.swift`, `WidgetForm.cs` und so
weiter, sobald die Plattform eine erzeugte Datei hat. `python3 tools/gemeinsam_texte.py --pruefen` ist in der CI;
die erzeugten Dateien nie von Hand ändern. Gilt auch für Texte neuer Widgets, Feste und Fehlertexte.

## Grenzen

- Keine Abhängigkeiten zur Laufzeit: Android nur Framework (kein AndroidX), Apple nur Apple-
  Frameworks, Linux nur Standardbibliothek (GTK über PyGObject fürs Fenster), Windows nur
  .NET 8 (`net8.0-windows`) mit C#; schlichter Quelltext bleibt Stil, eine Sprachgrenze gibt es nicht mehr.
- Eine Sitzung je Konto, alles seriell, danach abmelden.
- Fehler je Bereich: Gibt die Schule einen Bereich nicht frei (WebUntis-Fehler -32601 „method not
  found“, 403), zeigt das Widget den Bereich leer oder „nicht freigegeben“ – die anderen Bereiche
  laufen weiter. Falsches Passwort stoppt Wiederholungen.
- Begriffe wie in WebUntis: Klassenbucheinträge sind keine Abwesenheiten, Mitteilungen keine
  Nachrichten des Tages.
- Sicherheit (SI-1 bis SI-12) gilt auf jeder Plattform; nur fiktive Daten in Tests.

## Reihenfolge

1. Referenz in `linux/` ändern und testen.
2. Mock-Server ergänzen, wenn neue Daten oder Fehlerfälle nötig sind.
3. Android, Swift-Kern, Windows nachziehen, dann die Oberfläche je Plattform. Neue Texte vorher in
   `gemeinsam/texte.json` eintragen und erzeugen (siehe oben).
4. Je Plattform testen (Skill `lokal-testen`) – den Swift-Kern immer lokal, die CI baut iPhone und
   Mac erst nach dem Merge.
5. Agent `plattform-abgleich` für den geänderten Bereich (Funktion und Gestaltung); sein Urteil
   in den Text des Pull Requests. Was auf einer Plattform nicht geht oder nicht sinnvoll ist,
   im Abschnitt „Je Plattform“ der Widget-Seite dokumentieren – sonst gilt es als Fehler.
6. Doku: `docs/DESIGN.md` (Regeln), `docs/widgets/…` (Skill `website`), README der Plattform.
7. Ein Pull Request, ein Commit je Plattform (Skill `pr`).

## Neuer WebUntis-Bereich oder neues Widget

Vorbild: Abwesenheiten, Klassenbucheinträge, Mitteilungen (Pull Request #52).

- `docs/entwicklung/schnittstellen.md`: Endpunkt, was belegt ist und was nur vermutet.
- `tools/mock_untis.py`: Endpunkt mit fiktiven Daten und dem Fall „nicht freigegeben“.
- Auslesen und Modell auf allen Plattformen; Fehler je Bereich.
- Widget je Plattform: Android `res/xml/widget_<art>_info.xml`, Vorschau
  `res/layout/widget_preview_<art>.xml`, Empfänger in `AndroidManifest.xml`, Texte (Name,
  Beschreibung) in `gemeinsam/texte.json` – erzeugt `res/values/texte.xml`; iPhone `ios/Widgets/StundenplanWidgets.swift` und `Intents.swift`;
  Mac `Board.swift`; Windows `WidgetForm.cs`; Linux `BEREICHE` in `linux/konfig.py` und das
  Einstellungsfenster. Den Bereich auch im Sammelwidget anbieten.
- Website: eigene Seite unter `docs/widgets/` im festen Aufbau, Karte in `docs/theme/hooks.py`,
  Bilder (Skill `website`); `WidgetBilder.kt` zeichnet das neue Widget.

## Neue Farbvorlage oder neues Fest

Ein Fest mit Recherche, Konzept und Terminen: Skill `fest`. Hier nur, was für beide gilt.

Regeln: `docs/gestaltung/README.md` (Farbvorlagen, Jahreszeiten & Feste), `docs/feste/fest.md`.

- **Design und Feste sind getrennte Einstellungen.** Design: Standard, Jahreszeiten oder eine
  Farbvorlage. Feste: höchstens eines, gilt zu jedem Design. Vorrang: Geburtstag > Silvester und
  Neujahr > gewähltes Fest > Design.
- Feste zeigen keinen Text, nur Farben und Bilder; viele verschiedene Bilder sind erwünscht.
- Farben zuerst in `docs/gestaltung/tokens.json` (hell und dunkel), nur mit Werten, die der
  Besitzer freigegeben hat – nie erfinden. Dann `docs/gestaltung/stundenplan.css`, falls die
  Website sie nutzt.
- Paletten: `linux/feste.py`, `Feste.kt` und Android-Ressourcen (`bg_<name>.xml` und
  `row_current_<name>.xml` in `drawable/` und `drawable-night/`), `Feste.swift`, `Feste.cs`.
- Schmuckbilder: Zeichenfunktion in `tools/make_decor.py`, `python3 tools/make_decor.py` schreibt
  `assets/decor/`; dieselben PNGs zusätzlich nach `android/app/src/main/res/drawable-nodpi/`
  kopieren (Android nimmt sie nicht von selbst). Erkennbar auf hellem und dunklem Grund.
- Tests: `GestaltungTest`, `FesteTest` (Android), `FesteTests` (Swift), Abschnitt „Jahreszeiten &
  Feste“ in `windows/tests/*.cs`, `linux/test_*.py`.
- Bilder: Zeile in `MOTIVE` von `tools/android_bilder.sh`, Name in der Liste der Designs in
  `docs/entwicklung/website.md`, Seite `docs/anleitung/design.md`.
