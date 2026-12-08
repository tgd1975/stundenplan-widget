---
name: release
description: Ein Release von stundenplan-widget herausbringen – Pull Request main → release, Versionsplan, alle Jobs samt iPhone und Mac, Merge, Release-Lauf mit Tags, GitHub-Release und Website prüfen. Nur auf Wort des Besitzers.
disable-model-invocation: true
---

# Release

Nur der Besitzer startet diesen Ablauf (`/release`). Regeln: `docs/entwicklung/releases.md`,
Abschnitt „Ablauf“; Hintergrund: `konzepte/erledigt/release-branch.md`.

## 0. Was für ein Release?

- Vorabversion (Beta, `VORAB = "beta"`) ist der Normalfall.
- **Stabil** (`VORAB = None` in `tools/versionen.py`) nur, wenn der Besitzer es ausdrücklich sagt –
  im Zweifel mit dem Fragen-Formular nachfragen. Dann muss vorher `docs/wichtigstes/X.Y.Z.md` auf
  `main` liegen, und TD-1 (Android-Signaturschlüssel) sollte erledigt sein: Nach dem ersten
  stabilen Release wäre ein Schlüsselwechsel eine inkompatible Änderung.

## 1. Vorher prüfen

```bash
cd ~/Dokumente/Projekte/stundenplan-widget && git fetch -q --tags origin && git pull -q --ff-only
gh run list --branch main --workflow ci.yml --limit 5      # letzter Lauf grün, auch iPhone und Mac
python3 tools/versionen.py plan                            # Tabelle für den Pull Request
gh pr list --state open                                    # Pull Requests, die Workflows ändern?
```

Rote oder wartende Apple-Jobs auf `main`: melden, nicht losgehen.

**Beobachteter Fehler (Release-Lauf vom 2026-12-07, `v2.0.0-beta.11`):** Ändert sich `.github/workflows/`
auf `main`, während der Release-Lauf baut, lehnt GitHub die Tags ab
(`docs/entwicklung/releases.md`, „Bekannter Fehler“). Offene Pull Requests, die Workflows
ändern, bis zum Setzen der Tags nicht mergen – den Chats Bescheid geben, denen sie gehören.

## 2. Pull Request main → release

```bash
gh pr create --base release --head main --title "release: $(date +%F)" --body-file "$S/release.md"
```

Text: die Tabelle aus `versionen.py plan`, darunter die Zeile
`🤖 Generated with [Claude Code](https://claude.com/claude-code)`.

## 3. Warten und mergen

Mit Monitor (alle Jobs, auch macOS – das dauert):

```bash
python3 tools/pr_warten.py pr <nr> --release --hoechstens 240
```

Rot: auf `main` beheben (Skill `pr`); der offene Release-Pull-Request zieht den neuen Stand selbst
nach. Grün:

```bash
gh pr merge <nr> --merge          # nie --delete-branch: main bleibt
```

## 4. Release-Lauf

```bash
gh run list --workflow release.yml --limit 1          # Lauf-ID, dann mit Monitor beobachten
gh run watch <id> --exit-status 2>&1 | tail -5
git fetch --tags && python3 tools/versionen.py plan   # zeigt danach nichts Neues mehr
gh release view "v<version>"                          # alle Dateien und SHA256SUMS.txt
gh run list --workflow pages.yml --limit 2            # Website neu gebaut
```

Prüfen: alle Tags gesetzt (`git ls-remote --tags origin | grep <version>`), im Release je
Plattform eine Datei und `SHA256SUMS.txt`, Website-Lauf grün. Schlägt ein Job fehl: im
Release-Lauf **Re-run failed jobs** (schon gesetzte Tags werden übersprungen). Werden die Tags
abgelehnt (der Fehler oben): nichts improvisieren, Befund in `releases.md`, Abschnitt „Bekannter Fehler“,
dokumentieren und dem Besitzer die Auswege von dort vorlegen.

## 5. Melden

```text
Release v2.0.0-beta.12 ist draußen: Android …, Windows …, Linux …, iPhone …, Mac … – <Link>
Website neu gebaut. Tags: alle gesetzt.
```

TODO.md: TD-35 (erstes Release über `release`) beim ersten Mal abhaken – über einen Pull Request.
