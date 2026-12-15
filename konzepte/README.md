# Konzepte

Konzepte mit kurzem Leben: Vorschläge, Pläne und Reviews, die entschieden und umgesetzt werden.
Der Ordner gehört nicht zur Website und löst keinen CI-Job aus. Wie ein Konzept entsteht, steht
im Skill `konzept` (`.claude/skills/konzept/SKILL.md`), wie es umgesetzt wird, im Skill `regie`.

Was dauerhaft gilt, steht nicht hier, sondern in der Dokumentation: Regeln in
[DESIGN.md](../docs/DESIGN.md), Abläufe in [docs/entwicklung/](../docs/entwicklung/index.md),
die Feste in [docs/feste/](../docs/feste/README.md).

## Offen

In [offen/](offen/): Ideensammlung, Entwurf, entschieden oder in Umsetzung.

| Datei | Kürzel | Thema | Stand |
| --- | --- | --- | --- |
| [lehrer.md](offen/lehrer.md) | LW | Widgets für Lehrkräfte: was ein Lehrerkonto abrufen kann, elf Ideen (LW-1 bis LW-11) mit Mockups, Datenschutz, offene Fragen | Ideensammlung, nichts entschieden |

## Erledigt

In [erledigt/](erledigt/): umgesetzt oder verworfen. Diese Konzepte werden nicht mehr nachgeführt;
sie halten fest, warum etwas so ist.

| Datei | Kürzel | Thema | Stand |
| --- | --- | --- | --- |
| [gesamt.md](erledigt/gesamt.md) | GU | Gesamtumsetzung: echte Windows-Widgets im Widget-Board und am Sperrbildschirm (MSIX, Microsoft Store), Größe und Bildschirme am Schreibtisch, Sperrbildschirm am Handy, Abdeckung – eine Reihenfolge für AN, TC und SB; zwölf Schritte (GU-1 bis GU-12) | umgesetzt am 2026-12-15 (#185 bis #201); echter PC und Store sind TD-106, TD-107, TD-108, TD-49, TD-29 |
| [anordnung.md](erledigt/anordnung.md) | AN | Größe der Widgets, Einstellungsdialog mit Reitern, Anordnung auf mehreren Bildschirmen (Windows, Mac, Linux); acht Schritte (AN-1 bis AN-8) | umgesetzt am 2026-12-15 über [gesamt.md](erledigt/gesamt.md) (GU-6, GU-7, GU-8, GU-12); AN-7 entfällt |
| [abdeckung.md](erledigt/abdeckung.md) | TC | Testabdeckung als Pflicht: messen, Ratsche und Diff-Abdeckung, Zielwerte nach Art des Codes; fünf Schritte (TC-1 bis TC-5) | umgesetzt am 2026-12-15 über [gesamt.md](erledigt/gesamt.md) (GU-3, GU-11) |
| [sperrbildschirm.md](erledigt/sperrbildschirm.md) | SB | Sperrbildschirm und „Nächste Stunde“: iPhone, Android und Windows (MSIX über den Microsoft Store), Startbildschirm-Widget für Android und iPhone, Schreibtisch-Widget für Windows, Mac und Linux; zehn Schritte (SB-1 bis SB-10) mit Mockups | umgesetzt am 2026-12-15 über [gesamt.md](erledigt/gesamt.md); echter PC und Store sind TD-106, TD-107, TD-108 |
| [ci-sparsam.md](erledigt/ci-sparsam.md) | S | CI: nur laufen lassen, was betroffen ist | umgesetzt am 2026-12-07 |
| [mac.md](erledigt/mac.md) | M | Mac als fünfte Plattform: Menüleisten-App mit Widget-Fenstern | umgesetzt bis M-5; M-7 (feste Signatur) ist TD-57, M-6 (Test auf einem echten Mac) TD-29 |
| [review.md](erledigt/review.md) | RF | Review der Implementierung aller Plattformen: 53 Befunde, Refactoring in zehn Schritten (RF-1 bis RF-10); dazu der [Parallelisierungsplan](erledigt/review-plan.md) | umgesetzt am 2026-12-08 (#115, #121, #122, #123, #124); RFB-24 hängt an TD-49, Nachträge TD-69 bis TD-75 |
| [release-branch.md](erledigt/release-branch.md) | RB | Release-Branch: Apple-Jobs raus aus den Pull Requests, Release über `main` → `release` | umgesetzt am 2026-12-07; RB-6 (erstes Release) am 2026-12-08 erledigt |
| [website.md](erledigt/website.md) | W | Website neu ordnen: Befund, Navigation, Seiten der Widgets, Bilder | umgesetzt am 2026-12-07; W-6 (Plattformbilder für Linux, iPhone und Windows) ist TD-41 |

## Lebenslauf eines Konzepts

1. **Neu** in `offen/<thema>.md`, mit einer Zeile in der Tabelle „Offen“ und dem Kürzel unten.
2. **Stand-Zeile** gleich unter dem Titel: `Stand 2026-12-08, **in Umsetzung** – …`, dazu kurz,
   wer was wann entschieden hat und was schon gebaut ist. Status: Ideensammlung, Entwurf,
   entschieden, in Umsetzung, umgesetzt, verworfen.
3. **Nach `erledigt/`** mit `git mv`, sobald der Kern umgesetzt ist – im Pull Request dieses
   Schritts, nicht später; Zeile von „Offen“ nach „Erledigt“. Was dann noch fehlt – ein Schritt,
   der an anderer Arbeit hängt, oder einer, den nur der Besitzer erledigen kann (Test auf einem
   echten Gerät, ein Release auslösen) –, steht als eigene Todo-Zeile in [TODO.md](../TODO.md)
   und in der Stand-Zeile; es hält das Konzept nicht in `offen/` (Besitzer 2026-12-08).
4. **Vorher** kommt, was dauerhaft gilt, in die Dokumentation (Anleitung, `DESIGN.md`,
   `docs/entwicklung/`). Danach wird das erledigte Konzept nicht mehr nachgeführt.
5. **Entscheidungen sind ein Protokoll:** Ein Review liest sie und meldet, was es findet, schreibt
   sie aber nie um, auch nicht ihren Wortlaut. Nummern werden nie geändert oder neu vergeben.

Konzepte, die dauerhaft gelten und mit ihrem Bereich weiterleben, liegen bei diesem Bereich statt
hier – so die Feste in [docs/feste/](../docs/feste/README.md).

Bilder eines Konzepts liegen in `konzepte/bilder/` (wird mit dem ersten Bild angelegt); der
Verweis `../bilder/…` bleibt beim Verschieben nach `erledigt/` gültig.

## Kürzel

Jedes Konzept hat ein eigenes Kürzel. Alles Nummerierte darin trägt es: Schritte `W-1`,
Entscheidungen `WE-1`, Befunde `WB-1`. Ein Kürzel wird nur einmal vergeben, auch wenn das Konzept
erledigt ist. Im Text immer mit ein paar Worten: „W-6 (Plattformbilder)“.

| Kürzel | Konzept | Reihen |
| --- | --- | --- |
| AN | [anordnung.md](erledigt/anordnung.md) | AN- Schritte; dazu ANB- (Befund) und ANE- (Entscheidungen), ANS- (Vorschläge) |
| GU | [gesamt.md](erledigt/gesamt.md) | GU- Schritte; dazu GUB- (Befund) und GUE- (Entscheidungen) |
| LW | [lehrer.md](offen/lehrer.md) | LW- Ideen; dazu LF- (Fragen) und LS- (Sicherheit) |
| M | [mac.md](erledigt/mac.md) | M- Schritte |
| RB | [release-branch.md](erledigt/release-branch.md) | RB- Schritte |
| RF | [review.md](erledigt/review.md) | RF- Schritte; dazu RFB- (Befunde) und RFE- (Entscheidungen) |
| S | [ci-sparsam.md](erledigt/ci-sparsam.md) | S- Schritte |
| SB | [sperrbildschirm.md](erledigt/sperrbildschirm.md) | SB- Schritte; dazu SBB- (Befund) und SBE- (Entscheidungen) |
| TC | [abdeckung.md](erledigt/abdeckung.md) | TC- Schritte; dazu TCB- (Befund), TCS- (Vorschläge) und TCE- (Entscheidungen) |
| W | [website.md](erledigt/website.md) | W- Schritte; dazu B-, E-, T- (Befund, Entscheidung, Texte) – vor dieser Regel vergeben, bleiben so |

Außerdem vergeben, nie für ein neues Konzept: SI (Sicherheitsregeln in
[sicherheit.md](../docs/entwicklung/sicherheit.md)), TD (Todos in [TODO.md](../TODO.md)), VL
(eine Reihe nur in TODO.md), B und E allein.
