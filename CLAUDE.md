# stundenplan-widget

- `main` ist geschützt: nie direkt auf `main` committen oder pushen. Jede Änderung auf einem
  Branch `<typ>/<kurzname>`, dann Pull Request auf `main`.
- Mehrere Chats arbeiten gleichzeitig. Jeder arbeitet in einem eigenen Worktree neben dem
  Haupt-Checkout, nie im Haupt-Checkout selbst – der bleibt auf `main` und ohne Änderungen:
  `git worktree add ../stundenplan-widget-<kurzname> -b <typ>/<kurzname> origin/main`.
  Nicht unter `/tmp`: ein Neustart löscht dort, was noch nicht gepusht ist.
- Abläufe stehen als Skills und Agents in `.claude/` (`pr`, `stand`, `konzept`, `regie`, `release`,
  `alle-plattformen`, `fest`, `lokal-testen`, `website`, `linux-lokal`). Umgesetzt wird je Schritt mit dem
  Agenten `umsetzer`, gesteuert vom Haupt-Chat (Skill `regie`); geprüft mit `pr-pruefer`,
  `sicherheits-pruefer` und `plattform-abgleich`. Funktion und Design bleiben auf allen
  Plattformen gleich, wo es möglich und sinnvoll ist. Eine Plattform darf vorausgehen, die
  anderen werden nachgezogen (Zeile „Nachziehen“ in `TODO.md`) – möglichst wenig Drift.
- Ein Branch und sein Worktree gehören dem Chat, der sie angelegt hat. Ein Branch pro Chat ist
  der Normalfall. Chats dürfen sich einen Branch teilen, wenn sie es miteinander abgesprochen
  haben; dann arbeitet immer nur einer zur selben Zeit in dessen Worktree. Ohne Absprache fremde
  Branches und Worktrees nicht ändern.
- Ist `main` weiter als der Branch oder gibt es Konflikte: `origin/main` in den Branch mergen
  (kein Rebase, kein Force-Push auf einen Branch mit offenem Pull Request).
- Commit-Nachrichten: `typ(bereich): Text` auf Deutsch (Conventional Commits), `!` nach dem Typ
  für inkompatible Änderungen. Der Typ bestimmt die nächste Version; die CI lehnt andere Formate
  ab.
- Release nur über einen Pull Request `main` → `release`, nur auf Wort des Besitzers. Ein Merge
  auf `main` erzeugt keines; nach dem eigenen Merge auf `main` den Lauf der Apple-Jobs (iPhone,
  Mac) dort nachsehen und Fehler mit einem neuen Pull Request beheben.
- Jeder Chat mergt seinen eigenen Pull Request selbst (Merge-Commit, Branch löschen), sobald
  die Pflichtprüfungen grün sind und kein anderer offener Pull Request vor ihm an der Reihe ist
  – auch wenn das ein Release auslöst. Fremde Pull Requests nicht mergen. Ausnahme: der Schritt
  zur stabilen Version (`VORAB = None` in `tools/versionen.py`) nur nach OK des Besitzers.
- Sicherheit ist Pflicht, nie eine Option: Passwörter nur im Schlüsselspeicher des Systems,
  nur HTTPS, kein Rückfall auf Klartext oder Selbstgebautes, keine Einstellung zum Abschalten.
  Verbindlich: `docs/entwicklung/sicherheit.md` (SI-1 bis SI-12). Ein Pull Request, der eine
  Regel verletzt, wird nicht gemergt; die Regeln ändert nur der Besitzer.
- Regeln für Versionen und Ablauf: `docs/entwicklung/releases.md`; nachrechnen mit
  `python3 tools/versionen.py plan`.
