# gemeinsam/ – Daten, die alle Plattformen teilen

Fünf Plattformen haben fünf eigene Umsetzungen (Kotlin, Swift, C#, Python); gemeinsam ist nicht der Code, sondern
das, wogegen sich jeder Code prüft. Die Dateien hier sind **reine Daten**. Gegen Drift: Ändert sich eine Regel in
der Referenz (`linux/untis.py`, `linux/feste.py`), ändert sich die erwartete Datei im selben Pull Request, und jede
Plattform, die nicht nachzieht, wird rot.

```text
gemeinsam/
  README.md            diese Datei
  fiktiv.json          Namen, Klassen, Fächer, Geburtstage und Server des Mocks (nur fiktiv, SI-7)
  faelle/
    regeln.json        list_cut, more_text, day_label, merge, pick_day, homework_view, exams_view,
                       exams_week und homework_soon (Tests und Hausübungen in kleiner Größe: nächster Test und Zahl der Woche, bis morgen und Zahl bis Freitag),
                       classreg_view, messages_view, overview, compact_line (die eine Zeile
                       der kompakten Sicht), kid_choice (Kindauswahl der Widget-Einstellung; genau ein Kind gilt für jedes Widget),
                       first_visible (laufende Stunde oben bei knappem Platz), stand_text („Stand …“ in allen Widgets), next_lesson und next_change (das Widget
                       „Nächste Stunde“ und der Zeitpunkt seines nächsten Wechsels; die Stunden stehen einmal in
                       next_lesson_plaene) – Eingabe, festes „jetzt“, Ergebnis
    auslesen.json      parse_date, parse_time, strip_html, parse_lesson, parse_homework, parse_exam_*,
                       parse_absence und die Stunden aus webuntis/ (Rohantwort + Stundenraster)
    feste.json         Kalender je Jahr 2023–2035 (Advent, Chanukka, Ramadan, Zuckerfest), Geburtstage und je
                       Einstellung für jeden Tag das aktive Design und Schmuckbild (als Zeiträume)
    anordnung.json     Größe und Bildschirme (Desktop): `groesse` (normieren, Pixel runden), `bildschirme` (Auswahl
                       des Bildschirms aus dem Schlüssel, Lage, fehlender Bildschirm) und `anordnung` (Ecken der Widgets
                       je Anordnung, Bildschirm und Maßstab; der Bildschirm mit seinem `arbeitsbereich` ohne Leisten), `abstecken`
                       (Bildschirm weg und wieder da) und `zuordnung` (zu welchem Bildschirm ein Fenster bei „Frei“ gehört) – Regeln in `docs/DESIGN.md`, „Größe und Bildschirme“
    diagnose.json      Testfälle der Anonymisierung (SI-7)
    webuntis/          Rohantworten von WebUntis (timetable.json, timegrid.json)
```

## Wer erzeugt, wer liest

- **Erzeugen:** `uv run tools/gemeinsam.py` rechnet die Ergebnisse mit der Python-Referenz und schreibt die Dateien
  in `faelle/`. Die Eingaben stehen in `tools/gemeinsam.py`. `--pruefen` meldet jede Datei, die nicht zum Code
  passt; der Linux-Job der CI ruft es auf. Die Dateien nie von Hand ändern.
- **Lesen:** jede Plattform mit einem kleinen Test. Linux: `linux/test_gemeinsam.py`. Android, Apple und Windows
  folgen in eigenen Schritten. Die Tests rechnen die Eingaben mit der eigenen Umsetzung und vergleichen mit
  `ergebnis`. `anordnung.json` lesen Linux (`linux/test_gemeinsam.py`, Klasse `Anordnung`) und der Mac
  (`mac/Tests/StundenplanMacTests/GemeinsamAnordnungTests.swift`); Windows liest die Datei in `windows/tests/Anordnung.cs` (GU-8), Android und iPhone sind nicht betroffen
  (Größe bestimmt dort das System). Der Mac rechnet in Punkten ohne Maßstab je Bildschirm, prüft aber auch die Fälle mit Maßstab ≠ 100:
  `Arrangement.topLefts` hat den Rand als Parameter (`gap`).
- **Betroffen:** `gemeinsam/` lässt die Jobs aller Plattformen laufen (`tools/ci_betroffen.py`).

## Schreibweise

- Modelle wie in der Referenz (`Lesson`, `Homework`, `Exam`, `ClassregItem`, `Message`, `Child`, `ChildData`,
  `OverviewItem`) mit denselben Feldnamen. **Felder mit dem Standardwert fehlen:** Zahl 0, Text leer, Wahrheitswert
  false, Liste leer, `excused` null. Wer liest, setzt sie wieder ein.
- Zeiten als `hmm` (Stunde · 100 + Minute, 7:45 Uhr = 745), Daten als `yyyymmdd`; Tage und Zeitpunkte, die ein
  Fall selbst festlegt (`heute`, `jetzt`), als ISO-Text (`2026-12-07`, `2026-12-07T07:00`).
- `ergebnis: null` heißt „nichts“ (kein Treffer, nicht auslesbar).
- Kotlin, Swift und C# dürfen von den Namen abweichen, nicht vom Ergebnis. Ein Fall, den eine Plattform bewusst
  anders löst, steht nicht hier, sondern mit Begründung in `docs/` unter „Je Plattform“.
- **`first_visible` prüft nur die Regel** (welche Stunde oben steht und wie viele davor wegfallen), nicht, wie eine Plattform
  das darstellt: das Weglassen oben in Conky (`Out.trim_top`), in Swift (`Present.fit`), in C# (`Fit.SkipTop`) und das
  Scrollen unter Android (`WidgetRenderer.scrollTarget`) haben eigene Tests in der jeweiligen Plattform.

## Was bewusst fehlt

- **Zahlen jenseits von 32 Bit** in `parse_time` (zum Beispiel 9,3·10¹⁸ oder eine 20-stellige Ziffernfolge): Referenz
  (Python, beliebig große Ganzzahl), Kotlin (`toInt` begrenzt auf 2147483647), Swift (64 Bit, ab 9,2·10¹⁸ 0) und C#
  (Überlauf: 0) rechnen verschieden. Für `parse_date` gilt überall 0 und steht als Fall hier (RFB-6). Für `parse_time` fehlt
  eine Entscheidung; bis dahin stehen nur Werte bis 2147483647 hier.
- **Ausnahmen beim Auslesen** (RFB-3): welche Rohantwort in welcher Sprache eine Ausnahme wirft, hängt von der Sprache
  ab (Python wirft bei `"te": 5`, die anderen lesen nachsichtig). Das Verhalten „Fehler des Bereichs mit festem Text“
  prüfen die Fälle gegen den Mock (`/_config?fehler=…`, Kopf von `tools/mock_untis.py`) auf jeder Plattform; hier stehen
  die Tage, die es nicht gibt (Ergebnis 0 oder „nichts“).
- **Ersatzname „Kind <Nr>“** (RFB-5) entsteht beim Abruf (`children()`), nicht in der Übersicht; die Fälle `overview`
  prüfen den leeren Namen und den Ersatznamen.

## fiktiv.json

Nur erfundene Namen, Klassen, Fächer, Server (`*.example`), Geburtstage und die WebUntis-Version der Schule (SI-7). `tools/mock_untis.py` und die Tests aller
Plattformen lesen die Datei.
