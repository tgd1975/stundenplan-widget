---
name: fest
description: Ein Fest oder einen besonderen Tag in stundenplan-widget neu aufnehmen oder ändern – Recherche (Agent fest-recherche), Fest-Konzept zur Durchsicht in docs/feste/ nach den allgemeinen Regeln in docs/feste/fest.md, Entscheidungen des Besitzers, Terminberechnung in der Referenz und auf allen Plattformen, Palette, viele Schmuckbilder, Tests über Jahre, Bilder und Website. Verwenden bei „neues Fest“, „Feiertag“, „Weihnachten/Chanukka/Ramadan/Neujahr ändern“, „mehr Bilder für …“, „der Termin stimmt nicht“.
---

# Fest aufnehmen oder ändern

Regeln für alle Feste: `docs/feste/fest.md` – sie gehen jedem Fest-Konzept vor. Kurz: kein Text,
nur Farben und Bilder; viele verschiedene Bilder sind erwünscht (nicht sparen); Brauchtum ja,
Glaubenszeichen nein; keine Gebets-, Fasten- oder Zündzeiten; Reihenfolge Geburtstag > Silvester
und Neujahr > gewähltes Fest > Design; Tageswechsel um Mitternacht (Ausnahme Chanukka 16 Uhr);
Termine werden berechnet, wo Gemeinden abweichen bis zwei Tage verschiebbar. Feste sind eine
eigene Einstellung, unabhängig vom Design.

## 1. Recherche

Agent `fest-recherche` mit dem Fest und der offenen Frage. Sein Ergebnis mit Quellen kommt ins
Konzept; Vermutungen bleiben als solche gekennzeichnet.

## 2. Konzept zur Durchsicht

`docs/feste/<fest>.md` im Aufbau der vorhandenen (`chanukka.md`, `ramadan-zuckerfest.md`,
`weihnachten.md`): Worum es geht, Was angezeigt wird (Bild je Tag), Wie das Datum bestimmt wird
(Rechnung, Termine der nächsten Jahre im Vergleich mit Quellen), Bewusste Entscheidungen, Fragen an
die Prüferinnen und Prüfer. Nur was dieses Fest betrifft: Was für alle Feste gilt (höchstens ein
Fest, Vorrang von Geburtstag und Silvester, nur Farben und Bilder), steht allein in
`docs/feste/fest.md`; die Folgen des Vorrangs für das neue Fest kommen dort als Zeile unter „Was gilt
wann“. Kein Vergleich mit anderen Festen. Zeile in `docs/feste/README.md` und – bei neuen Symbolen – in
der Tabelle „Symbole“ von `docs/feste/fest.md`.
Entscheidungen des Besitzers gesammelt im Fragen-Formular (Skill `konzept`).

## 3. Umsetzen (nach „los“)

Mit dem Skill `regie` und dem Agenten `umsetzer`; eine Plattform darf vorausgehen, die anderen
werden nachgezogen.

- **Referenz** `linux/feste.py`: Name in `FESTIVALS` und `FESTIVAL_NAMES`, Terminrechnung, Bild je
  Tag, Palette in `PALETTES`; Tests in `linux/test_stundenplan.py` mit Terminen über mindestens zehn
  Jahre aus der Recherche, dazu Jahreswechsel und Geburtstag am selben Tag.
- **Ports:** `core/Feste.kt` (dazu `res/drawable/bg_<fest>.xml` und `res/drawable-night/`),
  `ios/Core/Sources/StundenplanCore/Feste.swift`, `windows/src/Feste.cs`; dieselben Testtermine
  in `FesteTest.kt`, `FesteTests.swift`, `windows/tests/Test.cs`; Auswahl in den Einstellungen
  jeder Plattform.
- **Farben:** Palette zuerst in `docs/gestaltung/tokens.json` (`seasonal`), hell und dunkel, Akzent
  mindestens 4,5:1 auf seinem Hintergrund (`tools/test_website.py` prüft das) – Werte nur, die der
  Besitzer freigegeben hat.
- **Bilder:** je Motiv eine Zeichenfunktion in `tools/make_decor.py` (flache Formen, 512er-Fläche
  → 128 px, transparenter Hintergrund, kein Text, erkennbar auf `#FBF6EC` und `#2A1B1F`), dann
  `uv run --with pillow python3 tools/make_decor.py 2>&1 | cat`; die neuen PNGs aus `assets/decor/`
  auch nach `android/app/src/main/res/drawable-nodpi/` kopieren. Jedes Bild mit Read ansehen, hell
  und dunkel.
- **Website:** Zeile in `MOTIVE` von `tools/android_bilder.sh` mit einem Tag, an dem das Fest gilt;
  Name in der Liste der Designs in `docs/entwicklung/website.md`; Bilder und Text auf
  `docs/anleitung/design.md` (Feste nur dort, Skill `website`); `docs/DESIGN.md` und
  `docs/gestaltung/README.md` ergänzen.
- **Prüfen:** Agent `plattform-abgleich` für das Fest (Termine, Bild je Tag, Palette auf allen
  Plattformen).

## 4. Termine pflegen

Weicht ein Termin ab (Rückmeldung, Issue): Recherche mit Quellen, dann die Rechnung in der Referenz
und allen Ports gleich ändern – nie einen Einzeltermin von Hand eintragen, ohne die Regel zu
dokumentieren. Bei Festen mit Mondsichtung bleibt die Verschiebung um bis zu zwei Tage die Antwort
für Gemeinden, die anders feiern.
