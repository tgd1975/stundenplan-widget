# stundenplan-widget

- `main` ist geschützt: nie direkt auf `main` committen oder pushen. Jede Änderung auf einem
  Branch `<typ>/<kurzname>`, dann Pull Request auf `main`.
- Commit-Nachrichten: `typ(bereich): Text` auf Deutsch (Conventional Commits), `!` nach dem Typ
  für inkompatible Änderungen. Der Typ bestimmt die nächste Version; die CI lehnt andere Formate
  ab.
- Jeder Merge auf `main` erzeugt automatisch ein Release (wenn ein Artefakt geändert ist).
  Mergen nur nach OK des Besitzers.
- Regeln für Versionen und Ablauf: `docs/entwicklung/releases.md`; nachrechnen mit
  `python3 tools/versionen.py plan`.
