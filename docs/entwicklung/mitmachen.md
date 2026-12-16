# Mitmachen

Beiträge sind willkommen – besonders Rückmeldungen von echten Schulen, weil Teile der
WebUntis-Schnittstelle nicht dokumentiert sind.

## Fehler melden

[Neues Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) mit der Vorlage
„Fehler“. Hilfreich: Plattform und Version, welches Widget, was erwartet/angezeigt wird und die
anonymisierte Diagnose-Datei (Knopf „Diagnose erstellen …“ in der Info der App, unter Linux auch
`stundenplan.py diagnose`).

> [!CAUTION]
> **Keine persönlichen Daten:** Keine Passwörter, Namen von Kindern, Screenshots mit echten
> Stundenplänen oder unbearbeitete Serverantworten in Issues stellen.

## Code beitragen

1. Branch `<typ>/<kurzname>` von `main` (von außen: Fork), Änderung.
2. Regeln beachten: [Grundsätze](index.md#grundsätze) – vor allem *gleiche Logik auf allen fünf
   Plattformen* und *keine Abhängigkeiten*.
   Die Regeln in [Sicherheit und Verschlüsselung](sicherheit.md) sind Pflicht; wer Speicherung,
   Anmeldung, Netzwerk, Installer oder Workflows ändert, nennt im Pull Request die betroffenen
   Regeln (SI-…).
3. Tests ergänzen (Python, C#, Kotlin, Swift) und lokal laufen lassen: [Bauen und Testen](bauen.md).
   Neuer und geänderter Code braucht Tests, die etwas prüfen: [Abdeckung](#abdeckung).
4. Commits im Format `typ(bereich): Text`, z. B. `fix(android): …` – der Typ bestimmt die
   nächste Version: [Branches, CI und Releases](releases.md#commit-nachrichten).
5. Pull Request auf `main` – die CI prüft die betroffenen Plattformen (iPhone und Mac erst nach
   dem Merge), die Doku und das Commit-Format und zeigt, welche Versionen der Merge ergibt. Ein
   Release entsteht erst, wenn der Besitzer `main` in `release` übernimmt.

## Abdeckung

Die CI misst auf jeder Plattform, welche Zeilen die Tests ausführen, und zeigt die Zahl je Modul (je Quelldatei) im Job
„Abdeckung“ des Laufs. Drei Regeln sind Pflicht und gehören zur Prüfung **CI**; sie schlägt fehl, wenn

1. **Ratsche:** die Abdeckung eines Moduls gegenüber `main` sinkt (Messrauschen unter 0,05 Prozentpunkten zählt nicht), oder
2. **neuer Code:** weniger als **90 %** der neuen und geänderten Zeilen einer Plattform von Tests ausgeführt werden, oder
3. **Sicherheitsrelevantes:** eine Datei aus der Liste `sicherheit` in `tools/ci/abdeckung.json` (der Schlüsselspeicher je
   Plattform) nicht zu **100 %** gedeckt ist – auch ohne Vergleichswert. Was nur auf Apple, im Android-Keystore oder unter
   Windows läuft, steht als dünner Rest in einer eigenen Datei; die Entscheidungen (welcher Status heißt „nicht gefunden“, wann
   wird nichts gespeichert, welcher Text kommt in den Bericht) stecken in Code, den die CI ohne das System ausführt
   (`PasswordBox.kt`, `KeychainLogic` in `Secrets.swift`).

Alte Lücken blockieren nie – wer eine Datei anfasst, muss nur das Neue und das, was die Quote senken würde, abdecken.
Der Vergleichswert ist die Messung des letzten Laufs auf `main`; gibt es keine (erster Lauf), fällt nur die Ratsche weg.
Ein Test zählt nur, wenn er etwas behauptet: Aufrufe ohne `assert` bringen Prozent, aber im Review keine Freigabe.

| Plattform | Werkzeug | Was gemessen wird |
|---|---|---|
| Linux (Python) | coverage.py | `linux/*.py` mit allen `linux/test_*.py` |
| Werkzeuge (Python) | coverage.py | `tools/` und `tools/ci/` mit den Tests aus dem Job „Versionen“ |
| Android (Kotlin) | Kover | Unit-Tests von `:core` und `:app` (nicht die Geräte-Tests des Emulators) |
| iPhone-Kern, Mac (Swift) | `swift test --enable-code-coverage`, llvm-cov | Job „Swift (Linux)“: Kern und der Teil des Mac ohne AppKit |
| Windows (C#) | coverlet | `windows/src/` mit allen Tests des Jobs „Windows“ (Zeichnen und Logik; die WinForms-Oberfläche ist Ausnahme) |

**Ausnahmen** stehen allein in [`tools/ci/abdeckung.json`](https://github.com/tgd1975/stundenplan-widget/blob/main/tools/ci/abdeckung.json),
je Eintrag mit Grund, und nur für Code, der in der CI nicht läuft oder dessen Lauf nicht gemessen wird (Oberflächen am
Gerät – Tk, WinForms, Xcode –, `#if canImport(AppKit)` unter Linux, Hilfsskripte von Hand). Jede Quelldatei ist gemessen oder dort aufgeführt;
eine neue Datei ohne Messung lässt die Prüfung scheitern. `# pragma: no cover` und ähnliche Marken im Quelltext sind
verboten (stille Ausschlüsse). Verschwindet gut getesteter Code absichtlich, sodass die Quote fällt, kommt die Datei mit Grund
in die Liste `senkungen` derselben Datei – für diesen einen Pull Request; danach wird der Eintrag wieder entfernt. Eine
umbenannte oder verschobene Datei zählt als neu: ohne Vergleichswert, aber mit 90 % für alle ihre Zeilen.

**Zielwerte** nach Art des Codes (Konzept `konzepte/erledigt/abdeckung.md`, TCS-2); die Pflicht oben ist die Untergrenze, die
Ziele erreichte der Schritt GU-11, die Liste `sicherheit` hält das erste davon fest:

| Code | Ziel |
|---|---|
| Regeln und Daten (`Rules`, `Present`, `Parse`, Untis-Abruf, Feste, Anordnung) | 95–100 % |
| Sicherheitsrelevantes (Schlüsselspeicher, nur HTTPS, Rückfälle) | 100 % der Zeilen (Pflicht); Zweige je Datei erreicht, noch ohne Pflicht |
| Oberflächen und Systemanbindung (WinForms, SwiftUI, Compose, Conky, Keychain, DPAPI) | 60–70 %, der Rest über die Bildtests |

Lokal messen: [Bauen und Testen](bauen.md#abdeckung-messen).

## Stil

- Oberfläche, Doku und Kommentare auf Deutsch; Bezeichner im Code englisch.
- Kurze, sachliche Texte in der Oberfläche („Keine Berechtigung …“ statt Fehlercodes).
- Commit-Nachrichten: erste Zeile ≤ 72 Zeichen, `typ(bereich): Zusammenfassung` auf Deutsch.

## Neue Feste oder Widgets

- **Fest:** Regel in `linux/feste.py` (+ Test), Farben in `PALETTES`, Schmuckbild in
  `tools/make_decor.py`, dann Kotlin-, Swift- (iPhone und Mac) und C#-Fassung, Doku unter Anleitung → Design & Feste.
- **Widget:** Datenquelle in `linux/untis.py` (+ Mock-Endpunkt in `tools/mock_untis.py`),
  Darstellung auf allen fünf Plattformen (Linux, Android, iPhone, Mac, Windows), Regeln in `docs/DESIGN.md`.
