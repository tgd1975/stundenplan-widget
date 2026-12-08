---
name: konzept
description: Ein Konzept für stundenplan-widget schreiben und entscheiden lassen – Befund, Vorgaben des Besitzers, Grundsätze, Schritte mit Kennung, Entscheidungen –, offene Punkte gesammelt als Fragen-Formular, Ablage in konzepte/offen/ mit eigenem Kürzel und Eintrag in konzepte/README.md, nach der Umsetzung nach konzepte/erledigt/. Verwenden bei „mach ein Konzept“, „Konzeptphase“, „schlag vor, wie wir …“, „mach ein ordentliches Review von …“ und vor größeren Änderungen mit mehreren Entscheidungen. Die Umsetzung danach steuert der Skill regie.
---

# Konzept

## Konzeptphase

Bis der Besitzer „umsetzen“ oder „los“ sagt, ändert jede Bitte nur das Konzept. Das steht in der
ersten Statuszeile („Konzeptphase: Ich ändere nur das Konzept.“).

## Wo

Jedes Konzept kommt nach `konzepte/offen/<thema>.md`, auch eines zu Technik und Ablauf – mit
einer Zeile in der Tabelle „Offen“ und seinem Kürzel in der Tabelle „Kürzel“ von
`konzepte/README.md`. Dort steht auch der Lebenslauf bis `konzepte/erledigt/`.
`docs/entwicklung/` enthält nur, was dauerhaft gilt. Ausnahme: ein neues Fest kommt nach
`docs/feste/` (Skill `fest`).

`konzepte/` löst keine CI-Jobs aus. Das Konzept kommt über einen Pull Request auf `main` (Skill
`pr`, Typ `docs`).

## Aufbau

Vorlagen zum Ansehen: `konzepte/erledigt/website.md`, `konzepte/erledigt/mac.md`,
`konzepte/erledigt/release-branch.md` (deren Nummern stammen noch aus der Zeit vor den Kürzeln je
Konzept).

1. Titel, darunter die Stand-Zeile `Stand <Datum>, **<Status>** – …` (Ideensammlung, Entwurf,
   entschieden, in Umsetzung, umgesetzt, verworfen), dann ein bis zwei Sätze: worum es geht.
2. **Vorgaben des Besitzers** – wörtlich zitiert, mit Datum.
3. **Befund** (bei Reviews): `<Kürzel>B-1` … – was ist, mit Fundstelle.
4. **Grundsätze** – die Regeln, nach denen der Rest entschieden ist.
5. Inhalt in Abschnitten nach Sache.
6. **Schritte**: `<Kürzel>-<n>` mit Namen, je ein Pull Request, mit „fertig, wenn …“. Ein
   Kürzel je Konzept, das noch nicht vergeben ist – Liste in `konzepte/README.md`, Abschnitt
   „Kürzel“; dort eintragen.
7. **Entscheidungen**: `<Kürzel>E-1` … – Frage, Antwort des Besitzers, Datum. Nie umnummerieren,
   nie den Wortlaut einer Entscheidung umschreiben.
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
in Umsetzung, kommen die Schritte noch nicht in `TODO.md`. Der Pull Request, der den Kern
abschließt, trägt jeden noch offenen Schritt als eigene Todo-Zeile in `TODO.md` ein, bringt, was dauerhaft gilt, in die Dokumentation, verschiebt das Konzept mit `git mv` nach
`konzepte/erledigt/` und setzt die Stand-Zeile auf „umgesetzt“ (`konzepte/README.md`,
„Lebenslauf eines Konzepts“).
