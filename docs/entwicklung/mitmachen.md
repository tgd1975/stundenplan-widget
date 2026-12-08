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
4. Commits im Format `typ(bereich): Text`, z. B. `fix(android): …` – der Typ bestimmt die
   nächste Version: [Branches, CI und Releases](releases.md#commit-nachrichten).
5. Pull Request auf `main` – die CI prüft die betroffenen Plattformen (iPhone und Mac erst nach
   dem Merge), die Doku und das Commit-Format und zeigt, welche Versionen der Merge ergibt. Ein
   Release entsteht erst, wenn der Besitzer `main` in `release` übernimmt.

## Stil

- Oberfläche, Doku und Kommentare auf Deutsch; Bezeichner im Code englisch.
- Kurze, sachliche Texte in der Oberfläche („Keine Berechtigung …“ statt Fehlercodes).
- Commit-Nachrichten: erste Zeile ≤ 72 Zeichen, `typ(bereich): Zusammenfassung` auf Deutsch.

## Neue Feste oder Widgets

- **Fest:** Regel in `linux/feste.py` (+ Test), Farben in `PALETTES`, Schmuckbild in
  `tools/make_decor.py`, dann Kotlin-, Swift- (iPhone und Mac) und C#-Fassung, Doku unter Anleitung → Design & Feste.
- **Widget:** Datenquelle in `linux/untis.py` (+ Mock-Endpunkt in `tools/mock_untis.py`),
  Darstellung auf allen fünf Plattformen (Linux, Android, iPhone, Mac, Windows), Regeln in `docs/DESIGN.md`.
