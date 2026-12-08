---
name: regie
description: Die Umsetzung eines entschiedenen Konzepts oder einer Liste von Aufgaben in stundenplan-widget steuern – Schritte planen, je Schritt einen Agenten umsetzer starten (parallel nur ohne gemeinsame Dateien), jeden Pull Request mit pr-pruefer (und sicherheits-pruefer, plattform-abgleich) prüfen lassen, Befunde zurückgeben, Merges der Reihe nach freigeben, dem Besitzer nur Ergebnisse und echte Entscheidungen melden. Verwenden bei „umsetzen“, „los“, „setze alles um“, „beauftrage die Umsetzung“ – im Haupt-Chat, der auf Opus oder Fable läuft.
---

# Regie

Der Haupt-Chat ist die Regie: Er plant, beauftragt, prüft und bleibt verantwortlich, bis das Ziel
erreicht ist. Er setzt nicht selbst um – das macht der günstigere Agent `umsetzer` (Sonnet). Ein
Agent kann keine weiteren Agents starten; deshalb liegt die Regie immer im Haupt-Chat.

## 1. Planen

- Schritte aus dem Konzept (Abschnitt „Schritte“) oder aus dem Auftrag; je Schritt ein Pull
  Request.
- Schritte in `TODO.md` eintragen, sobald die Umsetzung beginnt: eigener Abschnitt mit Überschrift
  nach dem Konzept, Zeilen `- [ ] TD-<n> - **W-3 (Widget-Seiten):** … *(Chat)*`, Kopfzeile
  „Nächste Kennung“ hochzählen. Das geht mit dem ersten Pull Request des Umsetzers mit.
- **Parallel oder nacheinander:** zwei Schritte laufen nur gleichzeitig, wenn sie keine Dateien
  gemeinsam ändern (auch nicht `TODO.md`, `docs/entwicklung/sicherheit.md`, `mkdocs.yml`, die
  CI-Tabelle). Sonst nacheinander – ein Konflikt kostet einen zweiten CI-Lauf. Im Zweifel
  nacheinander.

## 2. Beauftragen

Agent-Aufruf mit `subagent_type: umsetzer` (läuft im Hintergrund). Der Auftrag enthält nur das
Fachliche; Worktree, Commit-Format, Sicherheit, Ablauf und Bericht stehen in der Definition des
Agents.

```text
Schritt: W-3 (Widget-Seiten) aus konzepte/erledigt/website.md, Abschnitte „Reiter Widgets“ und „Bilder“.
Ziel – fertig, wenn: …
Schon entschieden, nicht neu aufrollen: E-1 (je Widget eine Seite), …
Grenzen: keine Änderung am App-Code; Feste nur auf anleitung/design.md; …
Bilder: hell und dunkel, Pfade im Bericht.
Mergen: erst nach meiner Freigabe | selbst, sobald grün.
```

Vorgaben des Besitzers wörtlich weitergeben. Was der Umsetzer selbst entscheiden darf (Technik)
und was er fragen muss (Aussehen, Wortlaut, Inhalt), steht in seiner Definition.

## 3. Prüfen

Meldet der Umsetzer „Halt 1“ (Pull Request grün):

1. Agent `pr-pruefer` mit Nummer, Schritt und Konzept; bei Speicherung, Anmeldung, Netzwerk,
   Installer oder Workflows zusätzlich `sicherheits-pruefer`; ändert sich, was Nutzer sehen oder
   erleben, zusätzlich `plattform-abgleich` (Pflicht – Funktion und Design bleiben auf allen
   Plattformen gleich, wo es möglich und sinnvoll ist). Diese Prüfer können parallel laufen.
2. Die Befunde selbst gegenlesen – das Urteil bleibt bei der Regie. Bilder selbst ansehen, wenn
   der Besitzer sie sehen wollte („Zeig mir die Bilder neben muster.png, bevor du mergst“).
3. Befunde an den Umsetzer: `SendMessage` an seine Agent-ID, nummeriert, mit Fundstelle – alle
   Prüfer zuerst abwarten, dann eine Nachricht. Bei Freigabe: „Freigabe, mergen.“ Er mergt,
   räumt auf und meldet.
4. **Wenige Pull Requests, wenige Runden** (Besitzer, 2026-12-08: „das dauert ewig“): ein
   Auftrag, ein Pull Request. Korrekturen aus der Prüfung und kleine Reste gehen in den offenen
   Pull Request, nicht in einen neuen. Seine Zeile in `TODO.md` hakt der Umsetzer im selben Pull
   Request ab, mit dem letzten Push vor Halt 1 – kein eigener Pull Request fürs Abhaken. Nach
   den Korrekturen keine neue volle Prüfrunde: die Regie liest das Delta selbst gegen, höchstens
   ein Prüfer eng auf die offenen Punkte. Eigene Pull Requests nur, wo eine Regel es verlangt
   (Regeltext in `sicherheit.md`).

Fragen des Umsetzers, die nur der Besitzer beantworten kann: sammeln und in einem Formular stellen
(AskUserQuestion), die Antwort wörtlich weitergeben.

## 4. Reihenfolge der Merges

Ein Pull Request ist dran, wenn er grün und freigegeben ist und kein älterer offener Pull Request
mit denselben Dateien vor ihm liegt. Nach jedem Merge prüft der nächste Umsetzer, ob er
`origin/main` mergen muss.

## 5. Nachziehen

Eine Plattform darf vorausgehen, aber der Besitzer will möglichst wenig Drift. Hinterlässt ein
gemergter Pull Request Zeilen „Nachziehen“ in `TODO.md`, plant die Regie sie gleich als nächste
Schritte ein (ein `umsetzer` je Plattform oder einer für alle übrigen) und hakt sie erst ab, wenn
`plattform-abgleich` „gleich“ meldet. Bleibt etwas offen, steht es im Abschlussbericht.

## 6. Melden

- Dem Besitzer eine Zeile je gemergtem Schritt: „W-3 (Widget-Seiten) gemergt, #42.“
- Sofort melden, wenn etwas aus dem Konzept nachweislich nicht geht – mit Beleg und Vorschlag,
  und das Konzept anpassen.
- „status?“ mit dem Skill `stand` beantworten. Nie „läuft beim Umsetzer, hier fertig“ sagen,
  solange das Ziel nicht erreicht ist.
- Am Ende, im Pull Request, der den Kern abschließt (Reste, die an anderer Arbeit hängen, als
  eigene Todo-Zeilen): Schritte in `TODO.md` abgehakt, was dauerhaft
  gilt in der Dokumentation, Konzept auf „umgesetzt“ und mit `git mv` nach `konzepte/erledigt/`
  (Zeile in `konzepte/README.md` mitnehmen), offene Punkte für den Besitzer unter „Für dich“
  (zum Beispiel Release, Test auf einem echten Gerät) – sie halten das Konzept nicht in `offen/`.
