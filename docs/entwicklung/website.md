# Website

Für alle, die an der Website (<https://tgd1975.github.io/stundenplan-widget/>) schreiben oder ihr
Aussehen ändern. Danach ist klar, welche Dateien dazugehören, wie eine Seite aussieht und klingt
und was `tools/test_website.py` prüft. Logo, Farben und Schrift stehen in der
[Gestaltung](../gestaltung/README.md).

## Was dazugehört

| Datei | Inhalt |
| --- | --- |
| `docs/index.md`, `docs/widgets/`, `docs/anleitung/` | die Seiten der Website |
| `docs/assets/bilder/` | Bildschirmfotos |
| `docs/theme/` | eigene Vorlagen für das Theme; `hooks.py` setzt die Karten der Widgets und „Geprüfte Geräte“ ein |
| `docs/geprueft.yml` | womit und auf welchen Geräten die Widgets geprüft sind |
| `docs/wichtigstes/` | „Das Wichtigste“ je Version (stabil oder Vorabversion), für „Was ist neu“ |
| `docs/gestaltung/` | Logo, Favicon, `stundenplan.css`; `README.md` und `tokens.json` bleiben im Repo |
| `mkdocs.yml` | Navigation, Theme, Plugins |
| `.github/workflows/pages.yml` | baut und veröffentlicht den Stand von `main` nach jedem Merge, der die Website betrifft, und nach jedem Release erneut |

`docs/entwicklung/`, `docs/DESIGN.md` und `docs/gestaltung/README.md` sind Entwickler-Doku: Sie
stehen nicht auf der Website, GitHub zeigt sie im Repo. Im Pull Request baut der CI-Job
„Dokumentation“ die Website mit `mkdocs build --strict` und führt `tools/test_website.py` aus.

## Aussehen

- **Theme Material in den Farben der Gestaltung:** `primary` und `accent` stehen auf `custom`, die
  Werte setzt `docs/gestaltung/stundenplan.css`: Lektüre-Gelb und Graphit
  ([Gestaltung](../gestaltung/README.md#website)). Kopf: `bildmarke-auf-gelb.svg`, dunkel
  `bildmarke-gelb.svg` (Vorlage `docs/theme/partials/logo.html`), Tab: `favicon.svg`, Schrift
  Lexend, Code Roboto Mono.
- **Eine Farbe ändert sich zuerst in `tokens.json`,** dann in `stundenplan.css`. Danach bekommt die
  CSS-Datei in `mkdocs.yml` einen neuen Hash (`sha256sum docs/gestaltung/stundenplan.css | cut -c1-8`),
  damit Browser die alten Stile nicht aus dem Cache nehmen. Der Test nennt den richtigen Wert.
- **Nichts von fremden Servern:** Das Plugin `privacy` lädt Schriften beim Bauen und liefert sie
  selbst aus. Keine eingebetteten Videos, Karten, Zähler oder Analyse-Dienste, keine Bilder per URL.
  Viele Besucher sind Kinder; es gilt dasselbe wie für die Apps (SI-6 in
  [Sicherheit](sicherheit.md)).
- **Der Link zum Repository** im Kopf kommt aus `docs/theme/partials/source.html`. Die Vorlage von
  Material fragt für Sterne und Release-Nummer bei jedem Besuch `api.github.com`.
- **Die Fußzeile** nennt die Lizenz und verlinkt die Issue-Vorlagen: „Etwas unklar oder falsch?
  Schreib ein Issue“. Dass das Projekt nicht von Untis ist, steht auf der Startseite und in
  „Technischer Hintergrund“, nicht in der Fußzeile.

## Navigation

- **Reiter nach Frage,** nicht nach Plattform:

    | Reiter | Frage |
    | --- | --- |
    | Start | Was ist das, und ist es etwas für mich? |
    | Widgets | Was zeigt welches Widget, und was bedeutet es? |
    | Einrichten | Wie kommt das Widget auf mein Gerät? |
    | Design & Feste | Wie stelle ich Farben und Feste ein? |
    | Hilfe | Etwas geht nicht. Läuft es auf meinem Gerät? Was hat sich geändert? Was passiert mit meinen Daten? Wie melde ich mich? |

- **Höchstens acht Einträge** je Reiter, **Titel mit höchstens fünf Wörtern**. Ein Eintrag darf Unterpunkte haben und
  zählt einmal: „Nächste Stunde“ steht unter „Stundenplan“, damit der Reiter „Widgets“ bei acht bleibt.
- Seiten liegen in `docs/widgets/` und `docs/anleitung/`, **jede steht in der Navigation.** Eine
  Seite ohne Platz in der Navigation gehört in die Entwickler-Doku.
- **Adressen bleiben.** Auf die Plattformseiten und die Häufigen Fragen verlinken das README, die
  iPhone- und die Mac-App und die Issue-Vorlagen. Zieht eine Seite um, bekommt die alte Adresse
  in `mkdocs.yml` eine Umleitung (Plugin `redirects`).

## Für wen

Die Website lesen Schülerinnen und Schüler ab etwa zehn Jahren und ihre Eltern, oft am Handy und
nebenbei. Sie wollen ein Widget auf den Startbildschirm bringen, nicht WebUntis verstehen.

- **„Technischer Hintergrund“ ist für Erwachsene:** Eltern, Lehrkräfte und andere, die die Technik
  nicht kennen und sonst Falsches vermuten könnten. Die Seite erklärt das Wichtigste in einfachen
  Worten; die Regeln hier gelten weiter.
- **Du.** Die Website duzt, Eltern wie Kinder. „Sie“ nur als Pronomen („die Widgets … sie zeigen“).
- **Ganze Sätze mit „du“,** auch in Anweisungen („Lass das Feld leer“, nicht „Feld leer lassen“).
  Pfeile nur in Klickwegen: **Einstellungen** → **Design**.
- **Kurze Sätze:** im Schnitt höchstens 15 Wörter, keiner über 25. Ein zweiter Satz statt eines
  Einschubs.
- **Keine Abkürzungen** wie „bzw.“, „z. B.“ oder „o. Ä.“. Nur die, die das Widget selbst zeigt
  (HÜ, Std); die werden einmal erklärt.
- **Fachwörter:** Was man antippen oder suchen muss, bleibt und wird einmal erklärt („die
  Installationsdatei (APK)“). Alles andere wird umschrieben. Technik für Eltern, die es genau
  wissen wollen, kommt in eine aufklappbare Box „Genauer“ am Ende des Abschnitts. Linux ist die
  Ausnahme: Befehle und Paketnamen darf die Seite voraussetzen.
- **Erst der Schritt, dann der Grund.** Was vor dem Start wichtig ist, steht im ersten Absatz.
- **Ein Schritt je Listenpunkt,** nummeriert. Was man antippt oder anklickt, steht fett und so wie
  auf dem Bildschirm: **Einstellungen** → **Zugang hinzufügen**. Tasten mit `++ctrl+c++`.
- **Überschriften in den Worten des Lesers:** „Wenn das Widget alte Daten zeigt“, nicht
  „Aktualisierung und Akku“.
- **Die Antwort zuerst,** besonders in den Häufigen Fragen: dann der Grund, dann was zu tun ist.
- **Ein Wort für eine Sache**, so wie die Widgets es zeigen: Zugang (was man im Widget einrichtet),
  Anmeldung, Schülerkonto und Eltern-Konto (die Art des WebUntis-Kontos), Kind, Widget,
  Sammelwidget, Bereich (was das Sammelwidget zeigt), Übersicht,
  Hausübung, Test (auch für Schularbeit und Prüfung, einmal erklärt), Klassenbuch, Entfall,
  Vertretung, Design.
- **Keine Superlative und keine Werbung:** kein „einfach“, „schnell“, „kinderleicht“, „super“,
  „perfekt“, „optimal“. Die Seite sagt, was passiert.
- **Zahlen wie im Widget:** Uhrzeit 07:45, Datum „Mo 07.12.“, Zahl und Einheit mit Leerzeichen
  (5 MB). Gedankenstrich mit Leerzeichen: ` – `.
- **Keine Emojis im Text.** Material-Symbole (`:material-android:`) nur in Knöpfen und Karten der
  Startseite.

## Eine Seite

- **Eine Seite beantwortet eine Frage,** und der Titel im Menü nennt sie.
- Der erste Absatz sagt in ein bis zwei Sätzen, was man nach der Seite kann und was man dafür
  braucht.
- **Jede Angabe steht einmal.** Was für alle Plattformen gilt, steht bei den Widgets oder unter
  „Einrichten“; die anderen Seiten verlinken dorthin.
- **Bild und Erklärung stehen nebeneinander,** am Handy direkt untereinander. Kein Bild ohne Text
  daneben, der sagt, was darauf zu sehen ist.
- **Zeigen statt beschreiben:** Farben und Zeichen stehen mit einem Ausschnitt aus einem echten
  Bild in einer Tabelle.
- **Seiten der Widgets** sind alle gleich aufgebaut: Einleitung (ein Satz), „Das Widget“ (Bild und
  „Was du siehst“), „Farben und Zeichen“, „Was wann zu sehen ist“, „Einstellungen“, „Je Plattform“
  (nur was abweicht).
- **Karten der Widgets:** `<!-- widget-karten -->` auf einer Seite; Titel und Satz stehen nur in
  `docs/theme/hooks.py`.
- Boxen sparsam, höchstens eine je Abschnitt: `!!! warning` für das, was schiefgehen kann,
  `!!! info` für Hintergrund, `!!! tip` für einen Abkürzungsweg.
- Zeilen im Markdown bei etwa 100 Zeichen umbrechen.

## Bilder

- **Bildschirmfotos echter Widgets,** nie nachgebaut, mit den fiktiven Daten aus
  `tools/mock_untis.py` (SI-7). Hell und dunkel, wo beides vorkommt. **Die CI macht sie, niemand fotografiert von
  Hand.** Der Weg:
    1. Die CI lädt die Bilder als Artefakte hoch: `mac-bildschirmfotos` und `ios-bildschirmfotos` (`ci.yml`, nach dem
       Merge, nur wenn sich dort etwas ändert), `windows-bilder`, `linux-bilder` und `android-bilder`
       (`bilder.yml`, nach einem Merge, der die Plattform betrifft; Android auch im Pull Request).
    2. Der Pages-Bau (`pages.yml`) holt das neueste Artefakt je Name aus einem grünen Push-Lauf auf `main`
       (`tools/ci/bilder_holen.py`; nie aus einem Pull Request), legt die Bilder mit
       `tools/website_bilder.py --artefakte` nach `docs/assets/bilder/` und baut. Er läuft nach jedem Merge, der die
       Website betrifft, und nach jedem abgeschlossenen Lauf von „CI“ und „Bilder“ auf `main`; die Apple-Bilder
       kommen so nach, wenn die macOS-Runner fertig sind. Ein Pull Request wartet auf sie nie.
    3. **Rückfall:** Fehlt ein Artefakt (abgelaufen nach 90 Tagen, noch nie gelaufen) oder ist es unvollständig, bleiben
       die eingecheckten Bilder in `docs/assets/bilder/`; der Bau scheitert daran nicht und schreibt eine Warnung ins
       Protokoll.
  Die eingecheckten Bilder sind der Stand für Pull Requests, das README und den Rückfall. Sie ändern sich nur, wenn
  jemand ein Bild neu aufnimmt oder eine Seite ein neues braucht (Namen siehe unten): das Artefakt eines grünen Laufs
  herunterladen und `uv run tools/website_bilder.py --mac|--ios|--windows|--linux|--android <Ordner>` ausführen;
  der Kopf von `tools/website_bilder.py` nennt die Namen. Was die Plattformen zeigen:
    - Android: `tools/android_bilder.sh` im Emulator (Android 15), alle Designs. `uv run tools/website_bilder.py
      <Designs>` legt sie auch lokal ab.
    - Mac: die App zeichnet sie mit ihren eigenen fiktiven Beispieldaten (`Demo.swift`). Die Reiter des Einstellungsfensters (Widgets,
      Anordnung, Darstellung) nimmt die App aus einem echten Fenster auf dem Bildschirm auf (`screencapture -l`): `cacheDisplay`
      zeichnet die Reiterleiste im dunklen Aussehen weiß und ohne Beschriftung. Diese Bilder haben die Auflösung des
      Bildschirms (auf dem Runner einfach), die anderen Mac-Bilder die doppelte.
    - iPhone: das mittlere Stundenplan-Widget, „Nächste Stunde“ (klein und mittel in einem Bild), der Abschnitt „Design“ der
      Einstellungen und die Vorschau des Sperrbildschirms (Nächste Stunde; Stundenplan, Tests und Hausübungen) aus dem Simulator.
    - Windows: ein Bildschirmfoto des laufenden Programms (Test-Build mit dem Mock-Server, eigene Ordner,
      `windows/tests/Bildschirmfoto.cs`) vom Einstellungsfenster (die Reiter Widgets, Anordnung und Darstellung) und vom Menü eines Widgets,
      dazu die Widgets (`Bilder.cs`, gezeichnet mit dem Programmcode, in einfacher Auflösung und mit der Ersatzschrift
      des CI-Rechners) und die Karten im Widget-Board (`KartenBilder.cs`, doppelte Dichte; `WINDOWS_KARTEN` in
      `tools/website_bilder.py` nennt, welche auf die Website gehen, `windows-karte_<widget>_<größe>-standard-…`). Einstellungsfenster und Menü gibt es nur hell: Windows-Dialoge haben kein dunkles Aussehen.
      Den Desktop fotografiert der Test nur in der CI (`GITHUB_ACTIONS`); sonst zeichnet er die Fenster mit
      `DrawToBitmap` und schreibt kein Rohbild (SI-7).
    - Linux: Conky in einem eigenen Xvfb, den das Skript selbst startet (ein geerbtes `DISPLAY` zählt nie, SI-7), und
      `linux/einstellungen.py --bild` (`tools/ci/linux_bilder.py`), mit eigenen Ordnern, dem
      Mock-Server und einer Uhr auf dem 9.11.2026, 9:50 Uhr (`faketime`); das Passwort liegt in einem Ersatz für
      `secret-tool` im Testordner. Das Conky-Fenster ist deckend (der Xvfb hat keinen Compositor).
- **Ein Widget je Bild,** damit die Schrift am Handy lesbar bleibt.
- **Standard-Design ist der Normalfall,** oder eine Jahreszeit. Feste und Geburtstage sind nur auf
  `anleitung/design.md` zu sehen.
- **Name:** `<plattform>-<widget>-<design>-<hell|dunkel>.png`, zum Beispiel
  `android-tests-standard-hell.png`; ein Ausschnitt daraus `android-tests_bald-standard-hell.png`, ein
  zweites Bild desselben Designs `android-stundenplan_werktag-advent-hell.png`. Der Bindestrich im Namen der Seite wird ein
  Unterstrich (`widgets/naechste-stunde.md` → `android-naechste_stunde-standard-hell.png`); mehrere Zeichen nacheinander
  (`android-naechste_stunde_klein_pause-…`) sind erlaubt. Designs: `standard`, `winter`, `fruehling`, `sommer`,
  `herbst`; nur Feste: `advent`, `weihnachten`, `neujahr`, `chanukka`,
  `ramadan`, `zuckerfest`, `geburtstag`; die Farbvorlagen: `weltraum`, `ozean`, `dschungel`, `einhorn`,
  `lava`, `goth`.
- **PNG in `docs/assets/bilder/`,** in doppelter Auflösung, so klein wie möglich (verlustfrei
  komprimiert). Der Alternativtext sagt, was zu sehen ist.
- **Grafiken als SVG** in den Farben von `tokens.json`; Logo und Bildmarke nur aus
  `docs/gestaltung/`.

Ältere Seiten und Bilder werden Schritt für Schritt angepasst
([Konzept](../../konzepte/erledigt/website.md)).

## Geprüfte Geräte

Die Seite „Geprüfte Geräte“ und die Zeile auf jeder Plattformseite entstehen beim Bauen aus
`docs/geprueft.yml`. Jede Angabe steht nur dort. Die Mindestversion (`ab`) nennt auf den
Plattformseiten der Einstieg, deshalb fehlt sie in deren Zeile; der Test sucht sie dort.

Unter der Zeile steht auf jeder Plattformseite die aktuelle Version mit einem Knopf, der die Datei
direkt aus dem neuesten Release lädt. Die Dateinamen stehen in `docs/theme/hooks.py` (`DOWNLOADS`);
ändert sich ein Name in den Workflows, ändert er sich dort mit.

- **Ein gemeldetes Gerät** (Issue-Vorlage „Auf meinem Gerät geprüft“) wird eine Zeile unter
  `geraete`: Gerät, Betriebssystem, Version der Widgets, Datum. Keine Namen von Personen.
- **Eine Tabelle**, eine Zeile je Plattform: Mindestversion, was automatisch geprüft wird, die
  gemeldeten Geräte. Die Version eines Geräts steht als x.y (Patches und Betas zählen nicht); ist
  sie älter als die neueste Version der Plattform (Tag `<plattform>-v…`, sonst `v…`), steht
  „nicht die neueste Version“ dabei. `docs/theme/hooks.py` liest die Versionen aus den
  Release-Tags; ohne Tags bricht der Bau ab (`git fetch --tags`).
- **Ändert sich in den Workflows** eine Android-, Python- oder Runner-Version, ändert sie sich auch
  in der Datei; der Test vergleicht beides.

## Was ist neu

Die Seite entsteht beim Bauen aus den Release-Tags und Commits (`tools/versionen.py`). Niemand
pflegt dort Texte; ein Commit-Text nach `feat`, `fix` oder `perf` steht so auf der Website. Für
Versionen mit einer Datei `docs/wichtigstes/<Version>.md` (stabil oder Vorabversion) kommt „Das Wichtigste“ dazu, geschrieben
in der Sprache der Leser; das ist der Weg, große Neuerungen ohne Kürzel und Technik zu nennen.

## Was der Test prüft

`tools/test_website.py` liest `mkdocs.yml`, `docs/gestaltung/` und die Seiten:

- der Hash von `stundenplan.css` in `extra_css`, Logo und Favicon vorhanden, `primary` und `accent`
  auf `custom`, das Plugin `privacy` an, die Fußzeile mit dem Link zu den Issue-Vorlagen, der Link
  zum Repository ohne Abruf bei `api.github.com`;
- jede Farbe in `stundenplan.css` gleich der in `tokens.json`;
- die Kontraste der Tokens: Textfarben mindestens 4,5:1 auf `bg`, `surface` und `now`, `faded`
  mindestens 3:1, die Akzente der saisonalen Designs mindestens 4,5:1 auf ihrem Hintergrund;
- die Navigation: die fünf Reiter, höchstens acht Einträge je Reiter, Titel mit höchstens fünf
  Wörtern, jede Seite aus `docs/widgets/` und `docs/anleitung/` darin, die festen Adressen noch da,
  die alten Adressen leiten um;
- auf den Seiten: keine Bilder oder Skripte von fremden Servern, keine Wörter aus der Liste oben,
  keine Abkürzungen „bzw.“, „z. B.“, „o. Ä.“, ein „→“ nur zwischen fett gesetzten Klickzielen;
- jede Widget-Seite mit ihrem Bild, hell und dunkel;
- „Geprüfte Geräte“: die Versionen wie in den Workflows, jede Plattformseite mit ihrer Zeile, die
  Geräte vollständig, die Issue-Vorlage vorhanden;
- die Bilder: Namen nach dem Muster oben (Ausnahmen stehen im Test), Android hell und dunkel
  paarweise, Feste nur auf `anleitung/design.md`.

Satzlänge, Reihenfolge und das richtige Wort bleiben Sache der Durchsicht im Pull Request.
