# Mitmachen

Danke fürs Interesse! Die ausführliche Anleitung steht in
[docs/entwicklung/mitmachen.md](docs/entwicklung/mitmachen.md).

Kurzfassung:

- **Fehler melden:** Issue mit der Vorlage „Fehler“. Keine Passwörter, Namen von Kindern oder
  echten Stundenpläne posten. Unter Linux hilft die anonymisierte Datei aus
  `stundenplan.py diagnose`.
- **Code:** Die Regeln gelten für alle Plattformen gleich – Referenz ist `linux/untis.py`
  bzw. `linux/feste.py`, beschrieben in [docs/DESIGN.md](docs/DESIGN.md). Keine Laufzeit-
  Abhängigkeiten (Windows: .NET 8 mit schlichtem C#, Android: nur Framework-APIs, iPhone und Mac: nur
  Apple-Frameworks, Linux: nur Standardbibliothek).
- **Branches und Commits:** Arbeit auf einem Branch, Pull Request auf `main` (direktes Pushen ist
  gesperrt). Commits im Format `typ(bereich): Text`, z. B. `fix(android): …` oder
  `feat(windows): …`; `!` nach dem Typ für inkompatible Änderungen. Der Typ bestimmt die
  nächste Version; ein Release entsteht erst, wenn der Besitzer `main` in `release` übernimmt – siehe
  [Branches, CI und Releases](docs/entwicklung/releases.md).
- **Tests:** gegen `tools/mock_untis.py` – siehe
  [Bauen und Testen](docs/entwicklung/bauen.md). Die CI
  prüft in jedem Pull Request die betroffenen Plattformen, iPhone und Mac nach dem Merge.
