---
name: stand
description: Beantwortet in stundenplan-widget „status?“, „progress?“, „wo stehen wir?“ (offene Pull Requests und ihre Prüfungen, Läufe auf main, Warteschlange der macOS-Runner, Worktrees, beauftragte Umsetzer, aktive Chats) und „sind wir in diesem Chat fertig?“ (was von diesem Chat noch offen ist – eigener Pull Request, Branch, Worktree, Stash, TODO.md, Apple-Jobs, Hintergrundaufgaben) in einem festen Kurzformat. Verwenden bei jeder dieser Fragen.
---

# Stand und „fertig?“

## Daten holen

Ein Aufruf, aus dem Haupt-Checkout:

```bash
cd ~/Dokumente/Projekte/stundenplan-widget && git fetch -q --prune origin
gh pr list --state open
for n in $(gh pr list --json number -q '.[].number'); do echo "#$n"; python3 tools/pr_warten.py pr "$n" --einmal | tail -2; done
gh run list --branch main --limit 6
gh run list --status queued --limit 20 | grep -c . ; gh run list --status in_progress --limit 20
git worktree list; git stash list
```

Dazu: eigene Monitore und Hintergrundaufgaben, gestartete Agents (`umsetzer` und andere),
andere Chats mit `ListAgents`, die Abschnitte „Für dich“ und die eigenen Zeilen in `TODO.md`.

## „status?“

Kurz, ohne Vorgeschichte:

```text
#64 fix/conky-puffer – Android 15 läuft, Rest grün (eigener Pull Request)
#65 docs/website-x – gehört Chat stundenplan-widget-5e
main nach #63: Mac wartet seit 25 min auf einen macOS-Runner (8 Läufe in der Warteschlange)
Hier: W-4 (Startseite) beim Umsetzer, nächster Schritt: Prüfung mit pr-pruefer
```

- Ein Pull Request oder Lauf je Zeile, mit Besitzer, wenn es nicht dieser Chat ist. Für fremde
  Chats nichts tun und nichts weitergeben (globale Regel).
- Kennungen immer mit ein paar Worten: „W-4 (Startseite)“, nie nur „W-4“.
- Lange Wartezeit: sagen, worauf (fast immer macOS-Runner), nicht nur „läuft“.
- Offene Zeilen „Nachziehen“ in `TODO.md` (Drift zwischen den Plattformen): eine Zeile mit Zahl
  und der ältesten, zum Beispiel „Nachziehen offen: 3 (älteste TD-48, Mitteilungen auf iPhone und
  Mac)“.

## „sind wir fertig?“

Nur was dieser Chat angefangen hat:

1. Eigene Pull Requests gemergt oder bewusst geschlossen?
2. Branch auf GitHub und lokal weg, Worktree entfernt (`git worktree list`), kein eigener Stash?
3. Apple-Jobs auf `main` nach dem eigenen Merge grün (`python3 tools/pr_warten.py main <sha> --einmal`)?
4. TODO.md: eigene Schritte abgehakt und nach „Erledigt“ verschoben, Todos für den Besitzer
   eingetragen?
5. Beauftragte Umsetzer fertig und ihre Pull Requests gemergt? Monitore und Hintergrundaufgaben
   beendet?
6. Linux-Änderung auf diesem Rechner installiert, wenn der Besitzer sie nutzt (Skill `linux-lokal`)?
7. Offene Fragen an den Besitzer?

Was ohne Rückfrage geht, gleich erledigen (nachweislich Gemergtes aufräumen, Monitore stoppen)
und in einer Zeile melden. Antwort: „Ja, fertig.“ oder „Nein:“ mit nummerierten Punkten – was
noch läuft und wer es tut. Was nur der Besitzer tun kann, in einen Block „## Für dich“ am Ende;
ein Release ist kein offener Punkt dieses Chats, wenn der Besitzer es nicht verlangt hat.
