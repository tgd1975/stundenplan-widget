---
name: konzept
description: Ein Konzept für stundenplan-widget schreiben und entscheiden lassen – Befund, Vorgaben des Besitzers, Grundsätze, Schritte mit Kennung, Entscheidungen –, offene Punkte gesammelt als Fragen-Formular, Ablage in konzepte/ oder docs/entwicklung/ mit Eintrag in der Übersicht. Verwenden bei „mach ein Konzept“, „Konzeptphase“, „schlag vor, wie wir …“, „mach ein ordentliches Review von …“ und vor größeren Änderungen mit mehreren Entscheidungen. Die Umsetzung danach steuert der Skill regie.
---

# Konzept

## Konzeptphase

Bis der Besitzer „umsetzen“ oder „los“ sagt, ändert jede Bitte nur das Konzept. Das steht in der
ersten Statuszeile („Konzeptphase: Ich ändere nur das Konzept.“).

## Wo

| Art | Ort | Übersicht |
|---|---|---|
| Technik und Ablauf (neue Plattform, CI, Releases) | `docs/entwicklung/<thema>.md` | Liste „Weiter“ in `docs/entwicklung/index.md` |
| Inhalt, Gestaltung, Ideen, fachliche Durchsicht (Feste, Website, Lehrer) | `konzepte/<thema>.md` | Tabelle in `konzepte/README.md` (Datei, Thema, Stand) |

`konzepte/` löst keine CI-Jobs aus; `docs/entwicklung/` nur den Job „Dokumentation“. Das Konzept
kommt über einen Pull Request auf `main` (Skill `pr`, Typ `docs`).

## Aufbau

Vorlagen zum Ansehen: `konzepte/website.md`, `docs/entwicklung/mac.md`,
`docs/entwicklung/release-branch.md`.

1. Titel und ein bis zwei Sätze: worum es geht, Stand (Entwurf, entschieden, in Umsetzung).
2. **Vorgaben des Besitzers** – wörtlich zitiert, mit Datum.
3. **Befund** (bei Reviews): B-1, B-2 … – was ist, mit Fundstelle.
4. **Grundsätze** – die Regeln, nach denen der Rest entschieden ist.
5. Inhalt in Abschnitten nach Sache.
6. **Schritte**: `<Buchstabe>-<n>` mit Namen, je ein Pull Request, mit „fertig, wenn …“. Ein
   Buchstabe je Konzept, der noch nicht vergeben ist (vergeben: M Mac, W Website, RB
   Release-Branch, S CI sparsam, LW Lehrer, B Befund, E Entscheidung).
7. **Entscheidungen**: E-1 … – Frage, Antwort des Besitzers, Datum.
8. **Offen** – was noch nicht entschieden ist.

Kennungen im Text immer mit ein paar Worten: „W-6 (Plattformbilder)“.

## Fragen

- Alle offenen Punkte sammeln und **in einem Aufruf** mit dem Fragen-Formular (AskUserQuestion)
  stellen, nie als Liste im Antworttext. Jede Frage für sich verständlich, empfohlene Wahl zuerst.
- Die Entscheidungen des Besitzers sind Aussehen, Wortlaut, Inhalt, was das Ding können muss,
  Aufwand. Technische Wahl trifft der Chat selbst und schreibt sie mit Grund ins Konzept.
- Keine Vorgaben erfinden, die der Besitzer nicht gemacht hat (zum Beispiel Sparsamkeit bei
  Bildern), und eine Nebenbemerkung („wir könnten auch …“) nicht zur Vorgabe machen.
- Ist es nur eine Ideensammlung („ich frag mal rum“), keine Fragen an den Besitzer stellen.

## Danach

Sagt der Besitzer „umsetzen“: Skill `regie`. Steht das Konzept auf „entschieden“, aber noch nicht
in Umsetzung, kommen die Schritte noch nicht in `TODO.md`.
