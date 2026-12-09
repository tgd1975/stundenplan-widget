---
name: website
description: Seiten und Bilder der Website von stundenplan-widget (MkDocs Material, GitHub Pages) schreiben und prüfen – Regeln aus docs/entwicklung/website.md, mkdocs build --strict und tools/test_website.py über uv, Ansicht hell, dunkel und bei 360 px, Bildschirmfotos aus Emulator und CI-Artefakten nach Namensschema, nur fiktive Daten, Geprüfte Geräte, Was ist neu. Verwenden bei jeder Änderung unter docs/ außer docs/entwicklung/, bei neuen Widget-Seiten und wenn Bilder neu aufgenommen werden müssen.
---

# Website

Verbindlich: `docs/entwicklung/website.md` – vor dem Schreiben lesen (Leser, Ton, Aufbau einer
Seite, Bilder, Test). Hintergrund: `konzepte/erledigt/website.md`.

## Das Wichtigste aus den Regeln

- Leser: Kinder ab etwa zehn und ihre Eltern, am Handy. **Du**, kurze Sätze (im Schnitt höchstens
  15 Wörter), erst der Schritt, dann der Grund, Antwort zuerst.
- Keine Abkürzungen wie „bzw.“, „z. B.“; keine Werbewörter („einfach“, „schnell“, „super“); keine
  Emojis im Text; Klickwege fett mit Pfeil: **Einstellungen** → **Design**.
- Ein Wort für eine Sache, so wie die Widgets es zeigen; Begriffe wie in WebUntis
  (Klassenbucheinträge ≠ Abwesenheiten, Mitteilungen ≠ Nachrichten des Tages).
- Jede Angabe steht einmal; was für alle Plattformen gilt, steht bei den Widgets.
- Widget-Seiten im festen Aufbau: Einleitung, „Das Widget“, „Farben und Zeichen“, „Was wann zu
  sehen ist“, „Einstellungen“, „Je Plattform“ (nur was abweicht). Karte in `docs/theme/hooks.py`.
- Navigation: fünf Reiter, höchstens acht Einträge, Titel mit höchstens fünf Wörtern; eine
  umgezogene Seite bekommt eine Umleitung in `mkdocs.yml`.
- Nichts von fremden Servern (SI-6).

## Prüfen vor dem Push

```bash
uv run --with-requirements docs/requirements.txt mkdocs build --strict -d "$S/site" 2>&1 | grep -E 'WARNING|ERROR|built' | cat
uv run --with-requirements docs/requirements.txt python -m unittest tools/test_website.py 2>&1 | tail -3
```

Danach die gebaute Seite ansehen – **hell und dunkel und bei etwa 360 px Breite** (Claude in
Chrome, `mkdocs serve -a 127.0.0.1:<freier Port>` über uv). Bild und Text stehen nebeneinander,
am Handy untereinander.

## Bilder

Nur echte Widgets mit den fiktiven Daten aus `tools/mock_untis.py` (SI-7), nie nachgebaut, nie
retuschiert. Ein Widget je Bild, hell und dunkel. Standard-Design oder eine Jahreszeit; Feste und
Geburtstage nur auf `anleitung/design.md`. Name
`<plattform>-<widget>[_<zeichen>]-<design>-<hell|dunkel>.png`.

Die CI liefert die Bilder, nichts davon ist von Hand zu fotografieren: `bilder.yml` (Windows, Linux, Android) und die
Apple-Jobs von `CI` legen Artefakte ab, der Pages-Bau holt die des neuesten grünen Laufs auf `main` und legt sie mit
`tools/website_bilder.py --artefakte` nach `docs/assets/bilder/` (Rückfall: die eingecheckten Bilder; Einzelheiten und
Namen: `docs/entwicklung/website.md#bilder`). Die eingecheckten Bilder ändern sich nur, wenn jemand ein Bild neu aufnimmt
oder eine Seite ein neues braucht; dann das Artefakt eines grünen Laufs laden und von Hand ablegen:

| Plattform | Artefakt | Ablegen |
|---|---|---|
| Android | `android-bilder` (`bilder.yml`; Pull Requests mit Android-Änderungen auch dort) | `uv run tools/website_bilder.py --android "$S/android" 2>&1 \| cat`; lokal: Emulator und Mock-Server (Skill `lokal-testen`), `PORT=<port> tools/android_bilder.sh <designs>`, `uv run tools/website_bilder.py <designs> 2>&1 \| cat` |
| Mac | `mac-bildschirmfotos` (`CI`) | `uv run tools/website_bilder.py --mac "$S/mac" 2>&1 \| cat` |
| iPhone | `ios-bildschirmfotos` (`CI`) | `uv run tools/website_bilder.py --ios "$S/ios" 2>&1 \| cat` |
| Windows | `windows-bilder` (`bilder.yml`) | `uv run tools/website_bilder.py --windows "$S/windows" 2>&1 \| cat` |
| Linux | `linux-bilder` (`bilder.yml`) | `uv run tools/website_bilder.py --linux "$S/linux" 2>&1 \| cat` |

Das Artefakt lädt `gh run download <id> -n <Name> -D "$S/<plattform>"`. Nicht nachbauen und nicht von Hand fotografieren –
fehlt ein Bild, das melden.

Jedes neue Bild mit Read ansehen, bevor es committet wird: richtiges Widget, Datum lesbar, kein
echter Name, beide Varianten. Bilder des Besitzers von seinem eigenen Rechner zeigen echte Daten –
nie ins Repo.

## Weitere Dateien

- `docs/geprueft.yml`: ein gemeldetes Gerät wird eine Zeile (Gerät, System, Version, Datum, keine
  Personen); ändert sich eine Version in den Workflows, ändert sie sich hier mit.
- „Was ist neu“ entsteht aus Tags und Commits – der Text nach `feat`/`fix`/`perf` steht so auf der
  Website. Für stabile Versionen `docs/wichtigstes/X.Y.Z.md`.
- Farben nur über `tokens.json` → `stundenplan.css`, danach neuer Hash in `mkdocs.yml` (der Test
  nennt ihn).

## Veröffentlichen

Die Website baut `pages.yml` aus `main`, nach jedem Merge, der `docs/`, `mkdocs.yml` oder
`tools/versionen.py` ändert, und nach jedem Release erneut. Nach dem eigenen Merge den Lauf
nachsehen (`gh run list --workflow pages.yml --limit 2`). Die Anleitung kann damit Dinge
beschreiben, die erst mit dem nächsten Release kommen – ein vom Besitzer akzeptiertes Risiko
(2026-12-08).
