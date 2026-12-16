---
name: pr
description: Einen Pull Request in stundenplan-widget vom Worktree bis zum Aufräumen durchziehen – Branch und Worktree nach CLAUDE.md, Commit-Format, Text mit SI-Nachweis, Reihenfolge gegenüber älteren Pull Requests mit denselben Dateien, Warten auf CI und Emulator mit tools/pr_warten.py, Merge-Commit, Branch und Worktree löschen, Apple-Jobs auf main nach dem Merge. Verwenden bei „commit und push“, „PR“, „mergen“, vor jedem Push und nach jedem Merge.
---

# Pull Request durchziehen

Regeln: `CLAUDE.md` und `docs/entwicklung/releases.md`. Hier steht der Ablauf mit den Befehlen.
`gh` ist 2.46: `gh pr checks --json` gibt es nicht, `gh pr edit` scheitert – siehe unten.

## 1. Worktree

```bash
cd ~/Dokumente/Projekte/stundenplan-widget && git fetch -q origin
git worktree add ../stundenplan-widget-<kurzname> -b <typ>/<kurzname> origin/main
```

Nie im Haupt-Checkout arbeiten (bleibt auf `main`, ohne Änderungen), nie unter `/tmp`. Typen:
`feat`, `fix`, `perf`, `refactor`, `build`, `revert`, `style`, `chore`, `test`, `docs`, `ci`.

## 2. Prüfen und committen

- Lokal testen, was `python3 tools/ci_betroffen.py --basis origin/main --kopf HEAD` als betroffen
  zeigt, und den Swift-Kern, wenn `ios/` oder `mac/` sich ändern (Skill `lokal-testen`) – iPhone
  und Mac laufen in der CI erst nach dem Merge.
- **Abdeckung ist Pflicht** (Prüfung „CI“, Job „Abdeckung“; Regeln und Ausnahmen: `docs/entwicklung/mitmachen.md`,
  Abschnitt „Abdeckung“): Neuer und geänderter Code braucht Tests, die etwas prüfen – mindestens 90 % der neuen Zeilen je
  Plattform, und die Abdeckung eines Moduls (einer Quelldatei) sinkt gegenüber `main` nicht. Tests im selben Pull Request
  wie der Code, nicht „später“. Code, der in der CI nicht läuft, kommt nur mit Grund in `tools/ci/abdeckung.json`
  (nie `# pragma: no cover`); die Zahlen stehen im Job-Bericht und im Text des Pull Requests unter „Lokal geprüft“.
- Commit-Zeile `typ(bereich): Text` auf Deutsch; `feat` hebt Minor, `!` Major, alles andere
  Patch. Ändert ein Pull Request mehrere Plattformen, ein Commit je Plattform
  (`feat(android): …`, `feat(ios): …`), damit die Release-Notizen je Artefakt stimmen.
- Einen Commit zurücknehmen mit eigenem Betreff: `git revert --no-commit <sha>` und
  `git commit -m "revert(bereich): …"`. Der Betreff, den `git revert` selbst schreibt
  („Revert „…““), lehnt die Prüfung „Versionen“ ab, und ohne Force-Push bleibt er im Pull
  Request (2026-12-08, #83).
- TODO.md im selben Pull Request pflegen (Schritt eintragen oder abhaken) – `main` ist geschützt,
  später geht es nur mit einem neuen Pull Request.
- **Gleich auf allen Plattformen, möglichst wenig Drift:** Ändert der Pull Request, was Nutzer
  sehen oder erleben (Verhalten, Text, Farbe, Bild, Einstellung), dann am besten auf allen
  Plattformen im selben Pull Request (Skill `alle-plattformen`). Eine Plattform darf vorausgehen –
  dann steht im selben Pull Request je fehlender Plattform eine Zeile in `TODO.md` unter
  „Nachziehen“: `- [ ] TD-<n> - **Nachziehen <Plattform>:** <was> (aus #<nr>). *(Chat)*`, und sie
  wird bald nachgezogen. Geht es auf einer Plattform nicht oder ist es dort nicht sinnvoll: statt
  der Zeile die Abweichung im Abschnitt „Je Plattform“ der Widget-Seite. Vor dem Merge läuft der
  Agent `plattform-abgleich`; sein Urteil gehört in den Text des Pull Requests. Zieht ein Pull
  Request eine Plattform nach, hakt er deren Zeile ab.

## 3. Vor dem Push: Reihenfolge

Ändert ein älterer offener Pull Request dieselben Dateien, erst nach dessen Merge pushen – sonst
läuft die CI zweimal.

```bash
gh pr list --state open
git diff --name-only origin/main...HEAD > "$S/meine.txt"     # S = Scratchpad
gh pr diff <nr> --name-only | grep -Fxf "$S/meine.txt"       # Treffer = gleiche Dateien
```

Bei Treffern: lokal weiterarbeiten, auf dessen Merge warten (`gh pr view <nr> --json state`),
dann `git fetch && git merge origin/main` (kein Rebase, kein Force-Push), testen, pushen.

## 4. Pull Request

```bash
git push -u origin <typ>/<kurzname>
gh pr create --base main --title "<erste Commit-Zeile>" --body-file "$S/pr.md"
```

Text: Anlass (Wunsch des Besitzers in seinen Worten, wenn es einen gibt), was sich ändert (Liste),
bei Speicherung, Anmeldung, Netzwerk, Installer oder Workflows den Abschnitt
„Sicherheit (SI-12)“ (Agent `sicherheits-pruefer`), „Lokal geprüft: …“ und was erst die CI oder
nach dem Merge prüft, Bilder hell und dunkel bei sichtbaren Änderungen. Am Ende die Zeile
`🤖 Generated with [Claude Code](https://claude.com/claude-code)`.

Text ändern: `gh api -X PATCH repos/tgd1975/stundenplan-widget/pulls/<nr> -F body=@"$S/pr.md"`.

## 5. Warten

Mit Monitor, eine Zeile je Ereignis, nie mit `sleep`-Schleifen:

```bash
python3 tools/pr_warten.py pr <nr>          # endet mit „FERTIG grün|rot …“, Exit 0/1
```

Rot: `gh run view <run-id> --log-failed | tail -60`, beheben, pushen, wieder warten. Rot im Job „Abdeckung“: der
Job-Bericht (`gh run view <run-id> --log | grep -A3 "Abdeckung"`, oder die Anmerkungen am Pull Request) nennt das Modul, das
sinkt, bzw. die neuen Zeilen ohne Test; Tests ergänzen, nicht die Ausnahmeliste dehnen. Nach zwei
erfolglosen Versuchen am selben Fehler: dem Besitzer melden, mit Vorschlag
`/effort high` oder `/model fable`. Ist `main` weiter, ohne Konflikt: kein neuer Lauf nötig
(der Branch-Schutz verlangt keinen aktuellen Stand).

## 6. Mergen

Nur den eigenen Pull Request, wenn CI und Emulator grün sind und kein älterer offener Pull Request
mit denselben Dateien vor ihm dran ist. Ein Umsetzer mergt erst nach Freigabe der Regie. Den
Schritt zur stabilen Version (`VORAB = None` in `tools/versionen.py`) nur nach OK des Besitzers.

```bash
gh pr merge <nr> --merge                     # Merge-Commit; GitHub löscht den Branch selbst
cd ~/Dokumente/Projekte/stundenplan-widget
git worktree remove ../stundenplan-widget-<kurzname> && git branch -D <typ>/<kurzname>
git pull -q --ff-only origin main
git push origin --delete <typ>/<kurzname> 2>/dev/null || true   # falls noch da
```

## 7. Nach dem Merge

Auf `main` laufen jetzt iPhone und Mac, wenn der Merge sie betrifft (macOS-Runner, oft mit
Wartezeit). Mit Monitor:

```bash
python3 tools/pr_warten.py main "$(git rev-parse origin/main)"
```

Rot: Fehler mit einem neuen Pull Request beheben. Linux-Änderungen für den Rechner des Besitzers:
Skill `linux-lokal` (aus `main` installieren, nicht auf ein Release warten).

## 8. Melden

Eine Zeile: `#<n> gemergt (<Titel>), Apple-Jobs auf main grün | rot | nicht betroffen.` Ein
Release entsteht beim Merge nicht – das nicht eigens erwähnen.
