# Gestaltung

Logo, Farben, Schrift und Bausteine von stundenplan-widget – die Quelle für die Widgets auf allen
Plattformen, die Website und alles andere, was für das Projekt gestaltet wird. Für alle, die an der
Oberfläche, an Bildern oder an der Website arbeiten. Regeln und Daten der Widgets stehen in
[DESIGN.md](../DESIGN.md), die Regeln der Website in [Website](../entwicklung/website.md).

![Muster: Stundenplan und Übersicht, hell und dunkel](muster.png)

Das Muster entsteht aus [`muster.html`](muster.html) mit den Werten aus `tokens.json`: `uv run tools/muster_bild.py`
rendert daraus `muster.png`; von Hand wird das Bild nicht geändert. Es zeigt nur fiktive Daten.

## Idee: Heft & Marker

Die Widgets lesen Schülerinnen und Schüler ab etwa zehn Jahren und ihre Eltern, meist im
Vorbeigehen auf dem Startbildschirm. Die Gestaltung nimmt, was auf jedem Schreibtisch liegt:

- **Tinte** – Königsblau wie die Patrone im Füller: die Farbe des Projekts, der Überschriften und der
  laufenden Stunde.
- **Textmarker** – Gelb über dem, was jetzt dran ist: die laufende Stunde, im Logo die mittlere Zeile.
- **Rotstift** – Rot für das, was ausfällt oder fehlt.
- **Heftpapier** – ein warmes Weiß statt Grau; dunkel ein Tintenblau statt Schwarz.

Das gilt für die Widgets und Apps. Die Website trägt Lektüre-Gelb und Graphit ([Website](#website)).

Freundlich, nicht kindlich: runde Formen und eine klare Schrift, keine Comicfiguren, keine
Emojis in der Oberfläche. Was zählt, ist auf einen Blick lesbar.

## Logo

Die Bildmarke zeigt drei Zeilen eines Stundenplans – Stundennummer und Fach –, die mittlere mit dem
Textmarker markiert. Die Wortmarke ist „stundenplan-widget“, klein geschrieben, in Lexend SemiBold:
„stundenplan“ in `ink`, „-widget“ in `accent`. Alle Dateien sind SVG mit Pfaden und brauchen keine
Schrift. Sie entstehen mit `uv run tools/make_logo.py` aus den Farben in `tokens.json`; von Hand
werden sie nicht geändert.

| Datei | Wofür |
| --- | --- |
| `logo.svg`, `logo-dunkel.svg` | Bildmarke und Wortmarke auf hellem / dunklem Grund – das Logo |
| `logo-schwarz.svg`, `logo-weiss.svg` | Einfarbig: Druck, Stempel, Aufkleber, Fotos |
| `bildmarke.svg`, `bildmarke-dunkel.svg` | Bildmarke allein, farbig |
| `bildmarke-auf-tinte.svg` | Bildmarke auf `tinte`: Flächen in der Projektfarbe |
| `bildmarke-auf-gelb.svg`, `bildmarke-gelb.svg` | Kopf der Website: einfarbig `graphit` auf `gelb` (hell), `gelb` auf `web-surface` (dunkel) |
| `bildmarke-schwarz.svg`, `bildmarke-weiss.svg` | Bildmarke einfarbig; der Marker als Fläche, die Zeile ausgespart |
| `wortmarke.svg`, `wortmarke-dunkel.svg`, `wortmarke-weiss.svg` | Wortmarke allein |
| `app-symbol.svg` | Bildmarke auf `tinte`-Quadrat: App-Symbol, Avatar, Vorschaubild |
| `favicon.svg` | 16–48 px: ohne Stundennummern, dickere Balken |

- Schutzzone: eine Zeilenhöhe der Bildmarke auf jeder Seite. Kleinste Bildmarke: 24 px hoch,
  darunter das Favicon.
- Nicht: die Bildmarke drehen oder spiegeln, den Marker in einer anderen Farbe als `marker`, die
  farbige Bildmarke auf `tinte` oder `gelb` (dort `bildmarke-auf-tinte.svg`,
  `bildmarke-auf-gelb.svg`), die Wortmarke in einer anderen Schrift setzen.

## Farben

`tokens.json` hält jede Farbe für das helle und das dunkle Design, dazu Schrift, Abstände und
Radien. Die Namen gelten überall: in den Widgets, in Bildern und in der Website (`stundenplan.css`), die
dazu eigene Farben hat ([Website](#website)).

| Token | Hell | Dunkel | Wofür |
| --- | --- | --- | --- |
| `bg` | #fbfaf6 | #151931 | Hintergrund von Widget und Seite |
| `surface` | #ffffff | #1d2240 | Karten, Tabellen, Eingabefelder, Einstellungen |
| `ink` | #191c32 | #eceef8 | Text |
| `muted` | #596079 | #a2a8c6 | Zweiter Text: Datum, Uhrzeit, Lehrkraft, Raum, Stand |
| `faded` | #868ca5 | #666c90 | Vergangene Stunden, erledigte Hausübungen |
| `line` | #e2e4ee | #2d3358 | Trennlinien, Rahmen – nie Text |
| `accent` | #2b45d4 | #8ea0ff | Tinte: Überschriften, Links, laufende Stunde, Nachrichten |
| `tinte` / `on-tinte` | #2b45d4 / #ffffff | gleich | Flächen in der Projektfarbe und Text darauf |
| `marker` | #ffe14a | gleich | Textmarker im Logo – nur Fläche, nie Text |
| `now` | #fff2a8 | #403a1a | Hintergrund der laufenden Stunde |
| `cancel` | #c42a22 | #ff7b72 | Rotstift: Entfall, unentschuldigt, Fehler |
| `change` | #a35000 | #ffae57 | Änderung, Vertretung, Raum; Hausübung fällig heute/morgen |
| `exam` | #7a3bdb | #c3a2ff | Tests und Schularbeiten |
| `on-status` | #ffffff | #151931 | Text auf gefüllten Pills |

- **Gleiche Bedeutung, gleiche Farbe** – auf allen Plattformen, hell und dunkel mit den Werten der
  Tabelle. Die Bedeutungen stehen in [DESIGN.md](../DESIGN.md#widgets).
- **Kontrast:** Jede Textfarbe hat mindestens 4,5:1 auf `bg`, `surface` und `now`, in beiden
  Designs. Ausnahme ist `faded` mit mindestens 3:1 – Vergangenes tritt bewusst zurück.
  `tools/test_website.py` rechnet das nach.
- **Farbe nie allein:** Entfall ist zusätzlich durchgestrichen und trägt die Pill „Entfall“, ein
  Test die Pill „Prüfung“, Erledigtes ein ✓. Wer Rot und Orange nicht unterscheidet, liest den Text.
- **Android ab 12** nimmt für `bg`, `ink`, `muted`, `now` und `accent` die Farben des
  Hintergrundbilds (Material You). Die Statusfarben bleiben die der Tabelle.

### Website

Die Website trägt **Lektüre-Gelb und Graphit**, wie die gelben Lektürehefte und der Bleistift.
Königsblau als Kopf las sich wie Buchhaltungssoftware, nicht wie Schule. Die Widgets behalten ihre
Farben, auch auf ihren Bildern in der Website.

| Token | Hell | Dunkel | Wofür |
| --- | --- | --- | --- |
| `gelb` | #f5c400 | gleich | Kopf (hell); Schrift im Kopf und Links (dunkel); Markerstrich unter Links |
| `graphit` | #1d1d1b | gleich | Schrift und Bildmarke auf `gelb`; Links (hell) |
| `web-bg` | #fbf9f3 | #1b1b19 | Hintergrund |
| `web-surface` | #ffffff | #252522 | Code und Flächen; dunkel der Kopf |
| `web-ink` | #1d1d1b | #f1eee4 | Text |
| `web-muted` | #5c5a54 | #a8a59c | Navigation, Inhaltsverzeichnis, Suche |
| `web-line` | #e6e2d6 | #34332f | Trennlinien, Rahmen – nie Text |

- **Kopf:** hell `gelb` mit Schrift und `bildmarke-auf-gelb.svg` in `graphit`, dunkel `web-surface`
  mit Schrift und `bildmarke-gelb.svg` in `gelb`. Der gewählte Reiter ist unterstrichen.
- **Links:** im Text dünn unterstrichen, damit sie nicht nur an der Farbe zu erkennen sind. Hell
  `graphit` mit einem Markerstrich in `gelb`, beim Zeigen ganz markiert – Gelb ist als Schrift auf
  hellem Grund nicht lesbar (1,6:1). Dunkel sind Links `gelb`. Knöpfe in der Linkfarbe.
- **Gelb nur auf der Website:** In den Widgets heißt Gelb „läuft jetzt“ (`now`). Als Akzent der
  Widgets kommt es deshalb nicht in Frage.
- `<mark>`, die Marken in „Was ist neu“ und die Statusfarben nehmen weiter `now`, `change` und
  `on-status`. Favicon und App-Symbol bleiben in `tinte`, sie stehen für die Apps.
  `tools/test_website.py` rechnet die Kontraste nach.

## Schrift

| Wo | Schrift | Warum |
| --- | --- | --- |
| Widgets und Apps | Systemschrift: Roboto (Android), SF Pro (iPhone, Mac), Segoe UI (Windows), DejaVu Sans (Conky) | Keine Schrift aus dem Netz (SI-6), keine Abhängigkeit |
| Website, Logo, Bilder | [Lexend](https://www.lexend.com/) (SIL Open Font License) | Für flüssiges Lesen entwickelt, breite, offene Formen |
| Befehle, Dateinamen | Roboto Mono | Material-Vorgabe |

Größen im Widget, in px (= dp auf Android, = pt auf dem iPhone; Windows: pt = px × 0,75):

| Stil | Größe | Gewicht | Wofür |
| --- | --- | --- | --- |
| `titel` | 18 | Bold | Heute, Morgen, Wochentag; Name des Widgets |
| `fach` | 15 | Bold | Fach und Stundennummer im Stundenplan, Ziffern tabellarisch |
| `eintrag` | 14 | Bold | Fach einer Hausübung, eines Tests, eines Eintrags |
| `text` | 14 | Regular | Raum, Name des Kindes, Hinweis bei leerer Liste |
| `gruss` | 13 | Regular | das Datum im Kopf in `muted` (die Grußzeile gibt es nicht mehr, der Name ist geblieben) |
| `abschnitt` | 13 | Bold | Abschnittsüberschrift im Sammelwidget als Liste, in `accent` (wie unter Linux: Conky Bold 10 pt) |
| `klein` | 12 | Regular | Uhrzeit, Lehrkraft, Text, Fehlerzeile, „+ N weitere“, Hinweis unter einer Überschrift |
| `stand` | 11 | Regular | „Stand 07:45“ |
| `pill` | 10 | Bold | Entfall, Vertretung, Raum, Änderung, Prüfung |

Auf der Website: Überschriften SemiBold (600), Fließtext Regular, die Größen der Material-Vorgabe.

## Bausteine im Widget

Von oben nach unten, wie im Muster oben:

| Baustein | Gestaltung |
| --- | --- |
| Kopf | `titel` in `ink`, daneben das Datum in `muted`; rechts Aktualisieren und Einstellungen in `muted`, mit Schmuckbild davor. Reicht der Platz nicht, bleibt das Datum ganz und der Titel wird mit „…“ gekürzt (Android, iPhone und Mac verkleinern ihn vorher); in ganz schmalen Android-Widgets (unter 200 dp) fällt das Schmuckbild weg |
| Kindwahl | ◀ Name ▶ mittig in der Zeile: Pfeile in `accent` an den Rändern, Name in `text` Bold, „1/2“ in `muted` |
| Abschnittsüberschrift (Sammelwidget als Liste) | `abschnitt` (13 Bold) in `accent`, mit etwas Luft darüber |
| „+ N weitere“ und Hinweis unter einer Überschrift | `klein` in `muted`, ein Fehler in `cancel` |
| Trennlinie | 1 px `line` |
| Zeile | links ein Balken 4 × 34 px, `radius-bar`, in der Statusfarbe; ohne Status kein Balken |
| Laufende Stunde | Zeile auf `now`, `radius-row`; Balken und Uhrzeit in `accent`. **Ein Status geht vor „läuft“:** eine Stunde mit Änderung (Vertretung, Raum) zeigt den Balken in `change` (orange), eine Prüfung in `exam`, ein Entfall in `cancel`; blau ist der Balken nur ohne Status. Das gilt für den Stundenplan wie für „Nächste Stunde“ auf allen Plattformen |
| Vergangen, erledigt | ganze Zeile in `faded`; erledigte Hausübung mit ✓ vor dem Fach; das Rot eines Entfalls und die orange Raumänderung einer vergangenen Stunde bleiben (wie `room_col` unter Linux) |
| Entfall | Fach durchgestrichen in `cancel` (Conky: „✗ “ davor), Balken und Pill in `cancel`; Uhrzeit, Lehrkraft und Raum in `faded` – das Rot wird nie mit ausgeblendet |
| Pill | `pill` in `on-status` auf der Statusfarbe, `radius-pill`, 6 px Innenabstand seitlich |
| Kompakte Zeile (Stundenplan) | Einstellung je Widget „Kompakt – eine Zeile je Stunde“, Standard aus, beim Sammelwidget für neue Widgets an. Eine Zeile je Stunde: Nummer, Uhrzeit „von–bis“ nebeneinander (`klein`, wie sonst `muted`), Fach (`fach`), Pill und Raum rechts; die zweite Zeile (Lehrkraft, „Becker statt WEB“, „Raum statt 101“, Info) entfällt, die Änderung steht in der Farbe von Fach bzw. Raum und in der Pill (Entfall, Vertretung, Raum, Prüfung). Statusbalken links und die Hervorhebung der laufenden Stunde bleiben; ein Entfall hat das Fach durchgestrichen in `cancel`, den Rest in `faded`. Der Balken ist so hoch wie die einzeilige Zeile. **Plattformgrenzen:** Die Pill steht auf Android und Windows vor dem Raum am rechten Rand, auf iPhone und Mac direkt hinter dem Fach (der Raum bleibt rechts), unter Linux ganz rechts, der Raum davor (Conky malt die Fläche der Pill bis zum rechten Rand; ein Raum dahinter läge darunter) |
| Überfällige Hausübung | Einstellung je Widget „Überfällige Hausübungen zeigen (bis 7 Tage)“, Standard aus. Nicht erledigt und vor heute fällig, höchstens 7 Tage zurück: ganz oben, Balken und Termin in `cancel` (das Fach bleibt in `ink`); danach die offenen, zuletzt die erledigten. „Bald fällig“ (heute, morgen) bleibt `change` |
| Erledigtes ausblenden | Zwei Einstellungen je Widget, Auswahl „nach 3 Tagen“, „nach 7 Tagen“, „nach 14 Tagen“, „nie“: „Entschuldigte ausblenden“ (Abwesenheiten und Sammelwidget, Vorgabe 7) und „Gelesene ausblenden“ (Mitteilungen und Sammelwidget, Vorgabe 14). Ausgeblendetes fehlt ohne Hinweis |
| Laufende Stunde bei wenig Platz | Passen nicht alle Stunden von heute, steht die laufende so weit oben wie möglich (in der Pause die nächste, vor dem Unterricht die erste, nach der letzten Stunde wie bisher). Wo das Widget scrollt (Android), wird nach jedem Neuzeichnen dorthin gescrollt, Zurückscrollen bleibt möglich. Wo es nicht scrollt (iPhone, Mac, Windows, Linux), fallen die früheren Stunden oben weg, ohne Hinweis; passt alles, fällt nichts weg |
| Leere Liste | `text` in `muted`, mittig (Linux, iPhone und Windows: oben links, siehe Plattformgrenzen) |
| Fehlerzeile | ⚠ und Text in `klein`, `cancel`. Ein Bereich mit Fehler zeigt zuerst seinen Hinweis bzw. seine Liste und darunter die Fehlerzeile, nie die Fehlerzeile statt des Hinweises. Im Sammelwidget als Liste steht sie je Abschnitt unter dessen Hinweis bzw. Liste, nicht gesammelt am Ende. Eine Ausnahme: ein Stundenplan ohne eine einzige Stunde und mit Fehler zeigt nur die Fehlerzeile („keine Stunden“ wüssten wir nicht). Ein Bereich, den die Schule nicht freigibt, ist nie ein Fehler. |
| Fehler der Zugänge | im Fuß über „Stand“, je ein kaputter Zugang eine Fehlerzeile (höchstens zwei), in jedem Widget – auch wenn das Widget das Kind eines anderen Zugangs zeigt. Sie sind immer sichtbar: iPhone und Linux rechnen den Platz dafür ein (bei kleinen Widgets lieber ein Eintrag weniger). Beim Einzel-Widget gilt auf Android und iPhone die Plattformgrenze unten |
| Eine Fehlerzeile verschwindet nie | Bei fester Höhe oder gekürztem Inhalt (Linux, Windows, iPhone, Mac) bleibt die Fehlerzeile eines weggefallenen Abschnitts erhalten: sie rückt ans Ende zu den Fehlern der Zugänge (erst die der Abschnitte, dann die der Zugänge) |
| Stand | `stand` in `muted`, rechts unten |

Symbole der Übersicht, in ihrer Farbe: ★ Nachricht und ✉ Mitteilung `accent`, ✗ Entfall `cancel`,
⇄ Änderung `change`, ✎ Test `exam`, ☐ Hausübung `change`, ⚑ Abwesenheit `cancel`, ☰ Klassenbucheintrag
`muted`. Es sind Textzeichen aus der Systemschrift, keine Bilder. Im Widget Mitteilungen dieselben
Zeichen: ★ und ungelesene ✉ in `accent` mit Statusbalken, gelesene ✉ in `muted` ohne Balken.

**Zeilensymbole (★ ✉ ☐ ✎) optisch gleich groß, Titel fluchten, Unterzeile unter dem Titel.** Die Systemschrift zeichnet die
Zeichen unterschiedlich groß (✉ und ☐ viel kleiner als ★, in der Textdarstellung U+FE0E noch dazu in einer Ersatzschrift).
Jedes bekommt deshalb einen Faktor auf die Schriftgröße des ★; gemessen an den Bildschirmfotos der CI so, dass die größte
Kantenlänge des Zeichens ungefähr der des ★ entspricht (das ✎ liegt schräg und ist breiter als hoch, das ✉ flach). Das
Symbol steht in einer festen Box vor dem Titel (Android und Windows 20 dp bzw. 20 px, iPhone 1,3 × und Mac 20 × Schriftgröße
des Symbols); die zweite Zeile beginnt unter dem Titel, nicht unter dem Symbol. Alle Zeichen und Zeilen ohne Eintrag in der
Tabelle haben Faktor 1.

| Zeichen | iPhone | Mac | Android | Windows | Linux |
|---|---|---|---|---|---|
| ★ | 1 | 1 | 1 | 1 | – |
| ✉ | 1,65 | 1,5 | 1,25 | 1,2 | – |
| ☐ | 1,5 | 1,4 | 1 | 1 | – |
| ✎ | 1,1 | 1,05 | 0,9 | 1 | – |

Die Faktoren stehen in `Zeilensymbol` (`ios/Core/Sources/StundenplanCore/Tokens.swift`, iPhone und Mac), `Stil.symbolFaktor`
(Android) und `Painter.SymbolFactor` (Windows); je ein Test prüft die Tabelle. Beim iPhone und Mac sitzen ✉ und ☐ außerdem
etwas höher, damit sie auf der Mitte der Titelzeile stehen. **Plattformgrenze Linux (Conky):** Dort gibt es keine Faktoren und die
Unterzeile beginnt unter dem Symbol, nicht unter dem Titel: Conky setzt Zeilen mit festen Spalten und kennt keinen Einzug nach
einem Symbol in derselben Zeile.

**Plattformgrenze Android (laufende Stunde bei wenig Platz):** Das Widget scrollt nach jedem Neuzeichnen (Stundenwechsel, Abruf)
mit `setScrollPosition` zur laufenden Stunde. Die Liste richtet ein Ziel unterhalb am unteren Rand aus, deshalb ist das Ziel die
Zeile der laufenden Stunde plus die geschätzten sichtbaren Zeilen minus eins; die Zahl der Zeilen schätzt `WidgetRenderer.visibleRows`
vorsichtig aus der Höhe des Widgets. Die laufende Stunde steht damit oben oder, bei einer Fehlschätzung, ein bis zwei Zeilen darunter. Auf einem echten Startbildschirm ist das nicht geprüft; die CI-Bilder legen die Wirkung mit `setSelectionFromTop` nach.

**Plattformgrenze iPhone (Widgets):** Die Widgets nehmen die Systemstile von SwiftUI (`headline`, `subheadline`,
`caption`, `caption2`) und nicht die festen Größen der Tabelle: das Fach steht mit 12 (`caption`, SemiBold) statt 15, Uhrzeit,
Lehrkraft und Datum mit 10 bis 12, die Abschnittsüberschrift mit 13 (`footnote`, Bold), der Titel mit 17 (kompakt 15). Gründe: WidgetKit gibt feste, kleine Flächen vor (klein und
mittel zeigen vier, groß neun Zeilen, Widgets scrollen nicht) und die Schrift soll mit der Schriftgröße des Systems
mitwachsen. Pill (10) und alle Abstände und Radien sind die Werte aus `tokens.json`. In den kleinen und mittleren
Widgets steht die Kindwahl mit den Vornamen im Kopf („◀ Max 1/2 ▶“, dicht beisammen) statt in einer eigenen Zeile über die
volle Breite; im großen Widget und am Mac steht sie über die volle Breite, Pfeile an den Rändern, Name und „1/2“ mittig.

**Plattformgrenze Android und iPhone (Einzel-Widgets):** Die Fehlerzeile eines Bereichs steht beim Einzel-Widget im Fuß:
auf Android über „Stand“, auf dem iPhone links neben „Stand“ bzw. darüber. Die Liste darüber scrollt (Android) oder wird
gekürzt (iPhone), die Fehlerzeile bleibt stehen. Linux, Windows und Mac setzen sie unter den Hinweis bzw. die Liste des
Bereichs (Referenz ist Linux). Im Sammelwidget steht die Fehlerzeile bei allen Plattformen je Abschnitt, außer ihr Abschnitt
fällt bei fester Höhe weg (siehe „Eine Fehlerzeile verschwindet nie“).

**Plattformgrenze Leere Liste:** Der Hinweis bei leerer Liste steht unter Linux (Referenz) und auf dem iPhone oben links
unter der Trennlinie, ebenso Windows (linksbündig); Android und Mac setzen ihn mittig in die Fläche. Eine Änderung, die alle
Plattformen angleicht, ist nicht beschlossen.

**Plattformgrenze Linux (Conky):** Conky kennt weder abgerundete Flächen noch eine Hintergrundfarbe für Text. Statusbalken, die
laufende Stunde und die Pills sind deshalb Rechtecke ohne `radius-bar`, `radius-row` und `radius-pill`, gezeichnet vor dem Text
(`execbar`, `hr`). Der Statusbalken ist 4 px breit und besteht aus einem Stück je Zeile (zwei Zeilen: 34 px); die laufende
Stunde liegt über die ganze Breite auf `now`. Die Pill hat die Schrift der Zeile (9 pt statt 10 px): eine kleinere Schrift macht
die Zeile in Conky höher. Im Sammelwidget steht „Entfall“ in der Stundenzeile als Text in `cancel` ohne Fläche, weil dort
die Zeile den Raum rechts trägt und Conky die Breite des Textes davor nicht kennt. Beim Start eines Widgets zeigen die Statusbalken für einen Takt (bis 2 s) nur den Rahmen,
bis Conky ihren Wert gelesen hat; Pills und laufende Stunde sind sofort gefüllt. Bei fester Höhe bleiben 12 px unter der
letzten Zeile frei (`FIT_RESERVE`), damit „Stand“ nicht angeschnitten wird.

## Einstellungen

Das Fenster oder die Seite, in der Zugänge, Kinder, Anzeige und Widgets eingestellt werden. Es
soll sich bedienen wie jede andere App der Plattform und trotzdem zum Projekt gehören.

- **Bedienelemente vom System:** Knöpfe, Schalter, Listen, Dialoge, Schrift, Hintergründe und
  hell/dunkel kommen aus der Plattform – libadwaita (Linux), WinForms (Windows), SwiftUI (Mac,
  iPhone), Material (Android). Keine eigenen Schalter oder Hintergrundfarben.
- **Projektfarbe nur als Akzent:** Gefüllte Bedienelemente (Schalter an, Häkchen, Auswahlpunkte,
  Hauptknopf) sind **hell `tinte`** (#2B45D4) mit `on-tinte`, **dunkel `accent`** (#8EA0FF) mit
  `on-status` als Schrift darauf – `tinte` hat auf dem dunklen Grund nur 2,4:1. Akzent-Text und
  Links in `accent`, Fehlermeldungen in `cancel`, je Design der Wert aus der Tabelle oben. Die
  Überschriften der Gruppen bleiben in der Systemfarbe, nicht blau. Wo die Plattform keinen
  App-Akzent vorsieht (Android mit Material You), bleibt der des Systems.
- **Grenzen je Plattform:**
    - **Linux** (libadwaita): `accent-bg-color` hell `tinte`, dunkel `accent`; sonst wie oben.
    - **Windows:** Die Dialoge (WinForms) gibt es nur hell. Es gibt keine gefüllten Akzentflächen in
      `tinte`: Schalter und Knöpfe zeichnet das System. `accent` hell steht nur bei Links.
    - **Mac:** Der gefüllte Standardknopf („Speichern“) bleibt in beiden Modi `tinte` mit weißer Schrift
      (7,9:1), weil macOS die Schrift nicht umfärbt. Schalter, Pfeile, Auswahl und Links sind dunkel
      `accent`. Maße gelten in Punkten, nicht in Pixeln: der Rand von 24 sind 24 Punkte.
    - **iPhone:** Der Tint der Bedienelemente und die Links folgen dem Design (hell `tinte`, dunkel
      `accent`). Maße gelten in Punkten, nicht in Pixeln.
    - **Android:** Die Farbe der gefüllten Bedienelemente heißt `control`: hell `tinte`, dunkel
      `accent`; ab Android 12 gilt der Akzent des Systems.
    - **Meldungen:** Alle Plattformen zeigen „Bitte zuerst einen Zugang hinzufügen.“, „Gespeichert …“
      und „Die Diagnose konnte nicht erstellt werden.“ als Zeile im Fenster, Fehler in `cancel`.
      Android und iPhone speichern die Diagnose nicht in eine Datei, sondern teilen sie: Android mit dem
      Dialog „Diagnose erstellt“ (Teilen), iPhone mit dem Teilen-Blatt; dort steht statt „Gespeichert …“
      der Hinweis des Teilen-Wegs. Windows meldet zusätzlich „Kopieren nicht möglich: …“, wenn die
      Zwischenablage gesperrt ist.
    - **Fehlerbehandlung:** Reihenfolge überall wie unter Linux: Versionen, „Kopieren“, Erklärung,
      Status, Knopf „Diagnose erstellen …“. Nur der Knopf „Schließen“ des Windows-Dialogs bleibt
      nach Systemkonvention in der Knopfreihe unten rechts. Unerwartete Fehler zeigt Android mit Typ und
      Meldung wie die anderen Plattformen; der Zusatz „(Bericht gespeichert – er erscheint beim nächsten
      Öffnen der App zum Teilen.)“ ist Android-eigen, weil nur Android den Bericht beim nächsten Start anbietet.
    - **Zugang anlegen:** Unter Linux gibt es nur „Prüfen und speichern“; das Feld „Klasse“ erscheint erst,
      wenn der Stundenplan für das Konto gesperrt ist. Windows, Mac, iPhone und Android haben einen eigenen
      Knopf „Verbindung testen“ und das Feld „Klasse (optional)“ von Anfang an.
- **Marke:** App-Symbol (`app-symbol.svg`) und der Name „Stundenplan-Widget“ im Fenstertitel bzw.
  Menüeintrag. Kein Logo im Dialog.
- **Gleiche Seiten und Begriffe auf allen Plattformen:**

| Seite | Inhalt |
| --- | --- |
| Zugänge | Liste der Zugänge; „Zugang hinzufügen“, Schule suchen, Benutzername, Passwort, „Prüfen und speichern“; je Kind „Anzeigename“ und „Geburtstag“ (TT.MM. oder TT.MM.JJJJ) |
| Widgets | die Widgets: anlegen, Reihenfolge, Inhalt, Kind, Höhe, **Größe** (70 bis 130 %), Hintergrund |
| Anordnung | Frei, Zeile, Spalte, Block, Ausrichtung; **Bildschirm** der Anordnung |
| Darstellung | Design und Fest |
| Allgemein | Kürzel statt Namen, Lehrkraft anzeigen, neu laden alle … Minuten; Info (Version, Beschreibung, Links, Lizenz; **Fehlerbehandlung** mit den Versionen (kopieren) und **Diagnose erstellen …**); Ordner der Dateien (Linux) |

Die fünf Reiter stehen in dieser Reihenfolge auf Linux, Windows und Mac (Android und iPhone behalten ihre Seiten).

- **Texte:** Du-Form, ganze Sätze ohne Ausrufezeichen; ein Fehler sagt, was passiert ist und was zu
  tun ist („Benutzername oder Passwort falsch.“). Das Passwort wird nie angezeigt; der Hinweis
  „liegt nur im Schlüsselbund des Systems“ steht beim Feld (SI-1).

- **Anordnung und Rand:** Zwischen Widgets und zum Rand des Bildschirms sind es 24 px. Oben bleibt
  die Leiste des Desktops frei. „Frei“ lässt jedes Widget an seinem Platz; Zeile, Spalte und
  Block brechen um, wenn sie zu breit oder hoch werden.
  Die Auswahl heißt auf Windows und Mac „Frei (jedes Widget, wo du es hinziehst)“, unter Linux
  „Frei (bleibt stehen)“, weil sich Conky-Widgets nicht ziehen lassen. Der
  Hinweis, dass das Ziehen mit der Maus die Anordnung auf „Frei“ stellt, entfällt unter Linux.

- **Abweichung: Größe auf Android und iPhone.** Dort gibt es keine Größe je Widget; die Größe bestimmt das System
  (Raster, Schriftgröße, Widget-Größe auf dem Startbildschirm).

Stand: Linux folgt dem (`linux/einstellungen.py`). Windows und Mac heißen noch „Zugänge &
Einstellungen“; die Begriffe dort werden beim nächsten Umbau angeglichen.

## Abstände und Radien

Abstände im 2er- und 4er-Raster: `space-1` 2 px, `space-2` 4 px, `space-3` 8 px, `space-4` 12 px
(Rand des Widgets), `space-5` 16 px. Radien: `radius-bar` 2 px, `radius-row` 10 px, `radius-card`
14 px (Website), `radius-widget` 22 px, wo die App die Ecken selbst zeichnet, `radius-pill` ganz rund.

**Plattformgrenze Windows:** Das Widget-Fenster hat eckige Ecken mit einem 1-px-Rand in `line`; `radius-widget` gilt dort
nicht. Ein WinForms-Fenster lässt sich nur mit einer Region runden, und die hat harte Treppen statt glatter Kanten; glatte
Ecken gingen nur mit einem Fenster mit Alphakanal (`UpdateLayeredWindow`), das ist eine eigene Aufgabe. Bis dahin bleibt
es bei eckigen Fenstern; was Windows 11 an Ecken selbst zeichnet, ist nicht geprüft.

**Plattformgrenze Windows, Karten im Widget-Board:** Das Bild der Karte nimmt dieselben Werte (Farben, Radien der Zeilen, Abstände).
Den Rand, die Ecken und den Kopf mit Name und Symbol zeichnet Windows. Schrift und Maße der Karte sind ein Anteil der normalen
(Schriftgrößen, Zeilenhöhen und Abstände wachsen und schrumpfen gemeinsam; das Bild ist doppelt so dicht gezeichnet): **klein 70 %**,
**mittel und groß 80 %**. Bei 80 % ist das Fach 12 epx hoch wie bei den iPhone-Widgets, und die längste Zeile des Stundenplans (Fach,
Marke, Raum) passt in mittel (268 epx) ohne Kürzen. In „klein“ entfallen der Kopf des Bildes (Titel, Datum), der Stand und der Schmuck, damit der
Platz dem Inhalt bleibt, und die Zeilen sind kürzer, nach dem Vorbild von `nextSmall` am iPhone: bei „Nächste Stunde“ steht in
Zeile 1 das Fach (fett) und rechts der Raum, in Zeile 2 das Wort und die Zeit in Kürze („Jetzt · bis 10:35“, „Dann · ✗ Entfall“, ⇄ mit
Änderung), ohne Lehrkraft und ohne „3. Stunde, …“; die Pause steht in einer Zeile („Pause bis 09:50“). Stundenplan, Tests und
Hausübungen zeigen in klein den Beginn statt „von–bis“, keine Lehrkraft und keine Detailzeile. In „mittel“ zeigen Klassenbuch,
Abwesenheiten, Mitteilungen und Übersicht nur die Titelzeile (keine Detailzeile, wie Hausübungen), und das Kind steht in der Titelzeile
rechts statt in einer eigenen Zeile.
In allen Größen steht der Name der Art (zum Beispiel „Tests“) nur im Kopf der Karte, den Windows zeichnet, nicht noch einmal im
Bild; der Stundenplan behält „Heute“ oder „Morgen“. Die Pfeile zum Wechseln des Kindes sind die Knöpfe der Karte, im Bild
stehen nur der Name und „1/2“.

## Farbvorlagen

Sechs Designs zum Aussuchen, vor allem für die Kinder. Die Werte stehen in `tokens.json` unter
`templates`, die Regeln in [DESIGN.md](../DESIGN.md#farbvorlagen).

| Vorlage | Hell: Grund / Akzent | Dunkel: Grund / Akzent |
| --- | --- | --- |
| Weltraum | #f5f2ff / #5b2fc0 | #181140 / #ffd45c |
| Ozean | #ecfafc / #006c7a | #0a2231 / #4fd8e8 |
| Dschungel | #f2f9e9 / #3d6b12 | #13230f / #a6e35a |
| Einhorn | #fff1fa / #a8158a | #2a1433 / #ff8ee0 |
| Lava | #fff3ec / #b23a00 | #29130f / #ff8a4c |
| Goth | immer dunkel | #000000 / #c9ced9 |

Für neue Vorlagen: dieselben Kontraste wie oben auf `bg` und `now` (`tools/test_website.py` rechnet
nach), und kein Akzent, der wie eine Statusfarbe etwas bedeutet – darum ist Goth silbern, nicht rot.

## Jahreszeiten & Feste

In den Jahreszeiten (`saisonal`) und an Festtagen ersetzt jedes Design `bg` und `accent`, die Textfarben bleiben
([DESIGN.md](../DESIGN.md#jahreszeiten-und-feste)). Die Werte stehen in `tokens.json` unter
`seasonal`. Jeder Akzent hat mindestens 4,5:1 auf seinem Hintergrund; Ramadan ist dafür im hellen
Design dunkler als bisher. Die vier Jahreszeiten sind so kräftig wie die Farbvorlagen und haben wie diese
`now` für die laufende Stunde; der Winter ist eisblau mit weißem Akzent (hell: tiefes Eisblau), damit er
sich vom Standard abhebt. Schmuckbilder: `assets/decor/`, erzeugt
mit `tools/make_decor.py`.

## Stand der Umsetzung

Diese Seite beschreibt das Ziel. Die Website folgt ihr, mit eigenen Farben ([Website](#website));
die Widgets und App-Symbole tragen noch die alte Gestaltung (Blau #1a73e8, graues Dunkel,
kalenderförmiges Symbol). Die Umstellung je Plattform steht in [TODO.md](../../TODO.md). Bis dahin
gilt: Neue Oberfläche entsteht schon nach dieser Seite.
