# Mitmachen

Beiträge sind willkommen – besonders Rückmeldungen von echten Schulen, weil Teile der
WebUntis-Schnittstelle nicht dokumentiert sind.

## Fehler melden

[Neues Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) mit der Vorlage
„Fehler“. Hilfreich: Plattform und Version, welches Widget, was erwartet/angezeigt wird, unter
Linux die anonymisierte Datei aus `stundenplan.py diagnose`.

> [!CAUTION]
> **Keine persönlichen Daten:** Keine Passwörter, Namen von Kindern, Screenshots mit echten
> Stundenplänen oder unbearbeitete Serverantworten in Issues stellen.

## Code beitragen

1. Fork, Branch, Änderung.
2. Regeln beachten: [Grundsätze](index.md#grundsätze) – vor allem *gleiche Logik auf allen drei
   Plattformen* und *keine Abhängigkeiten*.
3. Tests ergänzen (Python, C#, Kotlin) und lokal laufen lassen: [Bauen und Testen](bauen.md).
4. Pull Request – die CI prüft alle Plattformen und die Doku.

## Stil

- Oberfläche, Doku und Kommentare auf Deutsch; Bezeichner im Code englisch.
- Kurze, sachliche Texte in der Oberfläche („Keine Berechtigung …“ statt Fehlercodes).
- Commit-Nachrichten: erste Zeile ≤ 72 Zeichen, Imperativ oder Zusammenfassung.

## Neue Feste oder Widgets

- **Fest:** Regel in `linux/feste.py` (+ Test), Farben in `PALETTES`, Schmuckbild in
  `tools/make_decor.py`, dann Kotlin- und C#-Port, Doku unter Anleitung → Jahreszeiten & Feste.
- **Widget:** Datenquelle in `linux/untis.py` (+ Mock-Endpunkt in `tools/mock_untis.py`),
  Darstellung in allen drei Plattformen, Regeln in `docs/DESIGN.md`.
