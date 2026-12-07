# Website

Für alle, die an der Website (<https://tgd1975.github.io/stundenplan-widget/>) schreiben oder ihr
Aussehen ändern. Danach ist klar, welche Dateien dazugehören, wie eine Seite aussieht und klingt
und was `tools/test_website.py` prüft. Logo, Farben und Schrift stehen in der
[Gestaltung](../gestaltung/README.md).

## Was dazugehört

| Datei | Inhalt |
| --- | --- |
| `docs/index.md`, `docs/anleitung/` | die Seiten der Website |
| `docs/assets/bilder/` | Bildschirmfotos |
| `docs/gestaltung/` | Logo, Favicon, `stundenplan.css`; `README.md` und `tokens.json` bleiben im Repo |
| `mkdocs.yml` | Navigation, Theme, Plugins |
| `.github/workflows/pages.yml` | baut nach jedem Merge auf `main` und veröffentlicht |

`docs/entwicklung/`, `docs/DESIGN.md` und `docs/gestaltung/README.md` sind Entwickler-Doku: Sie
stehen nicht auf der Website, GitHub zeigt sie im Repo. Im Pull Request baut der CI-Job
„Dokumentation“ die Website mit `mkdocs build --strict` und führt `tools/test_website.py` aus.

## Aussehen

- **Theme Material in den Farben der Gestaltung:** `primary` und `accent` stehen auf `custom`, die
  Werte setzt `docs/gestaltung/stundenplan.css`. Kopf: `bildmarke-auf-tinte.svg`, Tab:
  `favicon.svg`, Schrift Lexend, Code Roboto Mono.
- **Eine Farbe ändert sich zuerst in `tokens.json`,** dann in `stundenplan.css`. Danach bekommt die
  CSS-Datei in `mkdocs.yml` einen neuen Hash (`sha256sum docs/gestaltung/stundenplan.css | cut -c1-8`),
  damit Browser die alten Stile nicht aus dem Cache nehmen. Der Test nennt den richtigen Wert.
- **Nichts von fremden Servern:** Das Plugin `privacy` lädt Schriften beim Bauen und liefert sie
  selbst aus. Keine eingebetteten Videos, Karten, Zähler oder Analyse-Dienste, keine Bilder per URL.
  Viele Besucher sind Kinder; es gilt dasselbe wie für die Apps (SI-6 in
  [Sicherheit](sicherheit.md)).
- **Die Fußzeile** nennt Lizenz und „inoffiziell“ und verlinkt die Issue-Vorlagen: „Etwas unklar
  oder falsch? Schreib ein Issue“.

## Navigation

- **Reiter nach Leser:** Start, je Plattform ein Reiter, „Allgemein“ für alles, was für alle gilt.
  Wer ein Android-Handy hat, findet alles für Android unter einem Reiter.
- **Höchstens acht Einträge** je Reiter, **Titel mit höchstens fünf Wörtern**.
- **Jede Seite in `docs/anleitung/` steht in der Navigation.** Eine Seite ohne Platz in der
  Navigation gehört in die Entwickler-Doku.

## Für wen

Die Website lesen Schülerinnen und Schüler ab etwa zehn Jahren und ihre Eltern, oft am Handy und
nebenbei. Sie wollen ein Widget auf den Startbildschirm bringen, nicht WebUntis verstehen.

- **Du.** Die Website duzt, Eltern wie Kinder. „Sie“ nur als Pronomen („die Widgets … sie zeigen“).
- **Kurze Sätze:** im Schnitt höchstens 15 Wörter, keiner über 25. Ein zweiter Satz statt eines
  Einschubs.
- **Der kürzeste Weg zuerst:** erst die Schritte, dann Einzelheiten, Gründe am Ende oder in einer
  Box.
- **Ein Schritt je Listenpunkt,** nummeriert. Was man antippt oder anklickt, steht fett und so wie
  auf dem Bildschirm: **Einstellungen** → **Zugang hinzufügen**. Tasten mit `++ctrl+c++`.
- **Ein Wort für eine Sache**, so wie die Widgets es zeigen: Zugang (was man im Widget einrichtet),
  Schülerkonto und Eltern-Konto (die Art des WebUntis-Kontos), Kind, Widget, Sammelwidget,
  Übersicht, Hausübung, Test, Klassenbuch, Entfall, Vertretung, Design.
- **Keine Superlative und keine Werbung:** kein „einfach“, „schnell“, „kinderleicht“, „super“,
  „perfekt“, „optimal“. Die Seite sagt, was passiert.
- **Zahlen wie im Widget:** Uhrzeit 07:45, Datum „Mo 07.12.“, Zahl und Einheit mit Leerzeichen
  (5 MB). Gedankenstrich mit Leerzeichen: ` – `.
- **Keine Emojis im Text.** Material-Symbole (`:material-android:`) nur in Knöpfen und Karten der
  Startseite.

## Eine Seite

- Der erste Absatz sagt, was man nach der Seite kann.
- Boxen sparsam, höchstens eine je Abschnitt: `!!! warning` für das, was schiefgehen kann,
  `!!! info` für Hintergrund, `!!! tip` für einen Abkürzungsweg.
- Was nur für eine Plattform gilt, steht auf ihrer Seite; was für alle gilt, unter „Allgemein“ –
  einmal, und von den anderen Seiten verlinkt.
- Zeilen im Markdown bei etwa 100 Zeichen umbrechen.

## Bilder

- **Bildschirmfotos echter Widgets,** nie nachgebaut, mit den fiktiven Daten aus
  `tools/mock_untis.py` (SI-7): Android mit `tools/android_bilder.sh`, iPhone aus dem CI-Artefakt
  `ios-bildschirmfotos`, Mac aus `mac-bildschirmfotos`, Windows und Linux von Hand. Hell und dunkel, wo beides vorkommt.
- **PNG in `docs/assets/bilder/`,** in doppelter Auflösung, so klein wie möglich (verlustfrei
  komprimiert). Der Alternativtext sagt, was zu sehen ist.
- **Grafiken als SVG** in den Farben von `tokens.json`; Logo und Bildmarke nur aus
  `docs/gestaltung/`.

## Was der Test prüft

`tools/test_website.py` liest `mkdocs.yml`, `docs/gestaltung/` und die Seiten:

- der Hash von `stundenplan.css` in `extra_css`, Logo und Favicon vorhanden, `primary` und `accent`
  auf `custom`, das Plugin `privacy` an, die Fußzeile mit dem Link zu den Issue-Vorlagen;
- jede Farbe in `stundenplan.css` gleich der in `tokens.json`;
- die Kontraste der Tokens: Textfarben mindestens 4,5:1 auf `bg`, `surface` und `now`, `faded`
  mindestens 3:1, die Akzente der saisonalen Designs mindestens 4,5:1 auf ihrem Hintergrund;
- die Navigation: höchstens acht Einträge je Reiter, Titel mit höchstens fünf Wörtern, jede Seite
  aus `docs/anleitung/` darin;
- auf den Seiten: keine Bilder oder Skripte von fremden Servern, keine Wörter aus der Liste oben.

Satzlänge, Reihenfolge und das richtige Wort bleiben Sache der Durchsicht im Pull Request.
