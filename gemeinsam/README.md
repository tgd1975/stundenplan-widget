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
                       classreg_view, messages_view, overview – Eingabe, festes „jetzt“, Ergebnis
    auslesen.json      parse_date, parse_time, strip_html, parse_lesson, parse_homework, parse_exam_*,
                       parse_absence und die Stunden aus webuntis/ (Rohantwort + Stundenraster)
    feste.json         Kalender je Jahr 2023–2035 (Advent, Chanukka, Ramadan, Zuckerfest), Geburtstage und je
                       Einstellung für jeden Tag das aktive Design und Schmuckbild (als Zeiträume)
    diagnose.json      Testfälle der Anonymisierung (SI-7)
    webuntis/          Rohantworten von WebUntis (timetable.json, timegrid.json)
```

## Wer erzeugt, wer liest

- **Erzeugen:** `uv run tools/gemeinsam.py` rechnet die Ergebnisse mit der Python-Referenz und schreibt die Dateien
  in `faelle/`. Die Eingaben stehen in `tools/gemeinsam.py`. `--pruefen` meldet jede Datei, die nicht zum Code
  passt; der Linux-Job der CI ruft es auf. Die Dateien nie von Hand ändern.
- **Lesen:** jede Plattform mit einem kleinen Test. Linux: `linux/test_gemeinsam.py`. Android, Apple und Windows
  folgen in eigenen Schritten. Die Tests rechnen die Eingaben mit der eigenen Umsetzung und vergleichen mit
  `ergebnis`.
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

## fiktiv.json

Nur erfundene Namen, Klassen, Fächer, Server (`*.example`) und Geburtstage (SI-7). `tools/mock_untis.py` liest die
Datei. Kotlin, Swift und C# lesen drei Werte noch mit einem regulären Ausdruck aus dem Quelltext des Mocks; dafür
schreibt `tools/gemeinsam.py` den Block zwischen den Marken „von tools/gemeinsam.py erzeugt“ in `mock_untis.py`
(Übergang). Sobald diese Plattformen `fiktiv.json` selbst lesen, fällt der Block weg.

## Übergang: Kopien aus android/

`faelle/diagnose.json` und `faelle/webuntis/` liegen noch ein zweites Mal unter
`android/app/src/test/resources/`, weil Android, die Kern-Tests von iPhone und Mac und Windows sie dort lesen.
`tools/gemeinsam.py` hält die Kopien gleich (und meldet es, wenn nicht). Der Eintrag `UEBERGANG` im Skript und die
alten Dateien fallen weg, sobald die Plattformen auf `gemeinsam/faelle/` umgestellt sind; die Erzeugung von
`diagnose.json` zieht dann in den Erzeuger.
