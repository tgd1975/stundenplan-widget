# Website neu ordnen

Stand 2026-12-08, **umgesetzt** am 2026-12-07 (Entscheidungen E-1 bis E-6 vom Besitzer), W-1 bis W-9 sind auf
`main`. Die Plattformbilder aus W-6 (Linux, iPhone, Windows; TD-41) sind am 2026-12-08 dazugekommen; für Windows
fehlt die Einstellung „Design“, weil die CI die Dialoge nicht fotografiert.

Seit 2026-12-08 baut `pages.yml` die Website aus `main` statt aus `release` (Wort des Besitzers);
vorher stand der neue Aufbau zwar auf `main`, online aber erst mit dem nächsten Release.

Die Website (<https://tgd1975.github.io/stundenplan-widget/>) soll informieren und schnell zum
Gesuchten führen. Dieses Konzept hält fest, was an der heutigen Website stört (Befund B-1 bis
B-10), und schlägt Navigation, Seitenaufbau, Texte und Bilder neu vor. Die drei
Entscheidungen dazu (E-1 bis E-6) stehen am Ende.

## Vorgaben des Besitzers

- Ein Bild oben und die Erklärung irgendwo darunter im Text ist unbrauchbar: Bild und Erklärung
  gehören zusammen.
- Bilder der Widgets zeigen im Normalfall das Standard-Design oder eine Jahreszeit. Feste und
  Geburtstage sind nur dort zu sehen, wo ihre Einstellung erklärt wird.
- Ein Menüpunkt **Widgets** erklärt jedes Widget genau.
- Die Website sagt, auf welchen Plattformen geprüft wurde, mindestens für die aktuelle
  Hauptversion.
- Die Website hat einen Changelog.

## Befund

Geprüft: `mkdocs.yml`, `docs/index.md`, die zehn Seiten in `docs/anleitung/`, die zehn Bilder in
`docs/assets/bilder/`.

| Nr. | Wo | Was stört |
| --- | --- | --- |
| B-1 (Startbild) | Start, Windows, README | Ein Bild mit vier Widgets nebeneinander, 1340 px breit. Am Handy schrumpft es auf etwa ein Viertel, die Schrift ist nicht lesbar. Zwei der vier Widgets zeigen denselben Stundenplan. Es gibt das Bild nur dunkel, auch auf der hellen Seite. |
| B-2 (Feste überall) | Start, Windows, Die Widgets, README | Die Bilder von Windows und Linux zeigen Geburtstag und Chanukka. Nur Android zeigt das Standard-Design. Eine Jahreszeit ohne Fest zeigt kein Bild. |
| B-3 (Widgets-Seite) | Die Widgets | Ein Linux-Bild oben, darunter acht Abschnitte Text. Farben sind beschrieben („rot, durchgestrichen“) statt gezeigt. Das Bild zeigt drei von sechs Widgets. |
| B-4 (fehlende Bilder) | ganze Website | Tests und Klassenbuch sind nirgends abgebildet. Die iPhone-Seite hat kein Bild. |
| B-5 (Karten ohne Ziel) | Start | Sechs Karten nennen die Widgets, ohne Bild und ohne Link zur Erklärung. |
| B-6 (Navigation) | Reiter | Fünf Reiter für Plattformen, mit Mac bald sechs. Was alle betrifft, steckt unter „Allgemein“; „Die Widgets“ ist dort der dritte Eintrag. „Allgemein“ sagt nicht, was darin steht. |
| B-7 (Doppeltes) | Android, iPhone, Windows, Die Widgets, Häufige Fragen | Kind wechseln, Reiter und Aktualisieren stehen je Plattform in einer eigenen Tabelle und noch einmal auf „Die Widgets“. Wie oft geladen wird, steht an vier Stellen. |
| B-8 (Einstieg) | Start, Erste Schritte | „Erste Schritte“ wiederholt die Plattform-Auswahl der Startseite. „Was du brauchst“ liegt eine Seite hinter den Knöpfen zum Herunterladen. |
| B-9 (Feste-Seite) | Jahreszeiten & Feste | Drei Bilder am Anfang, alle mit Chanukka oder Geburtstag. Weihnachten, Ramadan, Zuckerfest und die vier Jahreszeiten sind nur beschrieben. Wo man das Fest wählt, zeigt kein Bild. |
| B-10 (Stand-Tabelle) | Start | Die Tabelle hat in jeder Zelle ein Häkchen. Die einzige Aussage ist eine Klammer zu Linux. |

Gut und bleibt: Ton und Regeln aus `docs/entwicklung/website.md`, die Plattformseiten als
Schritt-für-Schritt-Anleitung, Häufige Fragen nach Fehlermeldung, hell/dunkel bei Android.

## Grundsätze

1. **Ein Bild zeigt ein Widget.** Kein Bild mit mehreren Widgets nebeneinander. So bleibt die
   Schrift am Handy lesbar.
2. **Bild und Erklärung stehen nebeneinander,** am Handy direkt untereinander. Kein Bild ohne
   Text daneben, der sagt, was darauf zu sehen ist.
3. **Zeigen statt beschreiben.** Jede Farbe und jedes Zeichen steht mit einem Ausschnitt aus
   einem echten Bild in der Tabelle.
4. **Standard-Design als Normalfall.** Feste und Geburtstage nur auf „Jahreszeiten & Feste“.
5. **Jede Angabe steht einmal.** Was für alle Plattformen gilt, steht bei den Widgets. Die
   Plattformseiten verlinken dorthin.
6. **Jede Seite beantwortet eine Frage.** Der Titel im Menü nennt sie.

## Navigation

Reiter nach Frage statt nach Plattform. Fünf Reiter statt heute sechs (mit Mac sieben):

| Reiter | Seiten | Frage |
| --- | --- | --- |
| **Start** | Start | Was ist das, und ist es etwas für mich? |
| **Widgets** | Überblick · Stundenplan · Hausübungen · Tests · Klassenbuch · Sammelwidget · Übersicht · Bedienung | Was zeigt welches Widget, und was bedeutet es? |
| **Einrichten** | Was du brauchst · Windows · Android · iPhone · Mac · Linux · Zugänge und Kinder | Wie kommt das Widget auf mein Gerät? |
| **Jahreszeiten & Feste** | eine Seite | Wie stelle ich das Design ein? |
| **Hilfe** | Häufige Fragen · Geprüfte Geräte · Was ist neu · Datenschutz | Etwas geht nicht. Läuft es auf meinem Gerät? Was hat sich geändert? Was passiert mit meinen Daten? |

- „Allgemein“ und „Erste Schritte“ entfallen. „Was du brauchst“ wird die erste Seite unter
  „Einrichten“ und steht zusätzlich als Kasten auf der Startseite.
- Die Plattformseiten behalten ihre Adressen (`anleitung/windows/` usw.). Darauf verlinken das
  README, die iPhone-App und die Issue-Vorlagen.
- `anleitung/widgets/` leitet auf den neuen Überblick um, `anleitung/` auf „Was du brauchst“.
- Mac kommt dazu, sobald die Anleitung des Mac-Chats auf `main` ist.

## Startseite

Von oben nach unten:

1. **Ein Satz und ein Bild:** das Stundenplan-Widget im Standard-Design, hell oder dunkel wie die
   Seite. Daneben drei Zeilen: was die Widgets zeigen, für wen, dass sie nichts kosten.
2. **Dein Gerät:** fünf Knöpfe zu den Plattformseiten. Darunter der Kasten „Was du brauchst“:
   WebUntis-Zugang mit Passwort, Name der Schule.
3. **Die sechs Widgets:** je eine Karte mit kleinem Bild, einem Satz und Link zur Seite des
   Widgets.
4. **Jahreszeiten & Feste:** zwei Sätze und ein Link, ohne Bild eines Fests.
5. **Geprüft:** ein Satz, womit die aktuelle Hauptversion geprüft ist, mit Link zu „Geprüfte
   Geräte“.
6. **Inoffizielles Projekt:** der Kasten wie heute.

Die Stand-Tabelle entfällt. Unterschiede zwischen den Plattformen stehen auf den Seiten der
Widgets.

## Reiter „Widgets“

**Überblick:** eine Tabelle „Ich will wissen … → dieses Widget“ und die sechs Karten der
Startseite. Dazu ein Beispiel für eine Familie: eine Übersicht für alle, je ein Stundenplan pro
Kind.

**Je Widget eine Seite,** alle gleich aufgebaut:

| Abschnitt | Inhalt |
| --- | --- |
| Einleitung | Ein Satz: Was zeigt das Widget? |
| Das Widget | Links das Bild (Standard, hell oder dunkel wie die Seite). Rechts „Was du siehst“: der Aufbau von oben nach unten, vom Kopf bis „Stand 07:12“. |
| Farben und Zeichen | Tabelle mit drei Spalten: Ausschnitt aus dem Bild, Bedeutung, wann es erscheint. Beim Stundenplan: Entfall, Vertretung, Raumänderung, Prüfung, laufende Stunde, vorbei. |
| Was wann zu sehen ist | Die Regeln: Stundenplan wechselt nach der letzten Stunde zum nächsten Schultag, Tests sechs Wochen voraus, Klassenbuch 30 Tage zurück. |
| Einstellungen | Was sich an diesem Widget einstellen lässt: Kind, beim Sammelwidget der Startbereich. |
| Je Plattform | Nur was abweicht, als Reiter je Plattform. Beispiele: Sammelwidget unter Linux untereinander statt mit Reitern, iPhone zeigt „+ 3 weitere“ statt zu scrollen. |

**Bedienung:** Kind wählen und wechseln, Bereich wechseln, jetzt aktualisieren, was ein Tipp auf
einen Eintrag öffnet, wie oft geladen wird. Eine Tabelle mit einer Spalte je Plattform ersetzt die
Tabellen auf den Plattformseiten. Dort bleibt nur, was es sonst nirgends gibt (Akku unter Android,
Menü im Infobereich unter Windows, Befehle unter Linux).

## Reiter „Einrichten“

Die Plattformseiten bleiben Anleitungen: Installation, Zugang, erstes Widget, Besonderheiten,
Deinstallieren. Neu:

- Oben ein Bild dieser Plattform: ein Widget, Standard-Design. Für iPhone gibt es heute keines.
- Bilder stehen beim Schritt, den sie zeigen (wie heute das Windows-Menü), nicht am Seitenanfang.
- Am Ende ein Abschnitt „Weiter“: zu den Widgets, zur Bedienung, zu Jahreszeiten & Feste.

## Seite „Jahreszeiten & Feste“

Die einzige Seite mit Bildern von Festen und Geburtstagen. Aufbau:

1. **Einschalten:** je Plattform ein Reiter mit den Schritten und einem Bild der Einstellung
   **Design** – dort, wo man das Fest wählt.
2. **Jahreszeiten:** vier Bilder desselben Widgets nebeneinander, am Handy zwei mal zwei.
3. **Feste:** die Tabelle wie heute, mit einer Spalte Bild: Advent, Weihnachten, Neujahr,
   Chanukka, Ramadan, Zuckerfest.
4. **Verschiebung** bei Ramadan und Zuckerfest: wozu, mit Bild der Einstellung.
5. **Geburtstage:** Eintragen, dazu das Bild mit den Ballons. Einen Gruß, einen Glückwunsch und das
   Alter zeigen die Widgets seit PR 26 (nur Farben und Bilder) nicht mehr.
6. **Was gewinnt:** wie heute.

## Texte

Länge und Ton passen: Die Seiten duzen, die Sätze haben im Schnitt 9 bis 14 Wörter, Werbung fehlt.
Die Texte sind aber für jemanden geschrieben, der das Projekt kennt. Sieben Punkte stören:

| Nr. | Was stört | Beispiel heute |
| --- | --- | --- |
| T-1 (Einstieg fehlt) | Die Regel „Der erste Absatz sagt, was man nach der Seite kann“ erfüllt fast keine Seite. Android, Windows und „Die Widgets“ beginnen mit einem Bild, Häufige Fragen und Datenschutz ohne Einleitung. | Android: Titel, Bild, „Installation“ |
| T-2 (Stichwortstil) | Pfeile, Gedankenstriche und Klammern ersetzen Sätze. Anweisungen stehen im Infinitiv statt mit „du“. Ein Kind von zehn Jahren muss den Satz selbst zusammensetzen. | „Fällig heute oder morgen → orange markiert.“ · „Normalerweise leer lassen.“ |
| T-3 (Fachwörter) | Wörter, die nur Entwickler kennen, stehen im Fließtext ohne Erklärung. | Sideloading, App Group, signieren, DPAPI, Keystore, Sitzung, Schnittstelle, Kontingent, Hintergrundarbeit, Login, kompilieren |
| T-4 (mehrere Wörter für eine Sache) | Die Wortliste aus `website.md` wird nicht durchgehalten. | Test, Schularbeit, Prüfung · Bereich, Reiter, Startreiter, Startbereich · Sammel, Sammelwidget · Zugang, Login |
| T-5 (Grund vor Schritt) | Erklärungen stehen vor dem ersten Schritt statt danach oder in einer Box. | iPhone: ein Absatz über die App Group vor Schritt 1. Linux: ein Satz mit 37 Wörtern vor dem Befehl. |
| T-6 (Überschriften) | Manche Überschriften nennen ein Bauteil statt der Frage des Lesers, „Gut zu wissen“ sammelt Reste. | „Aktualisierung und Akku“, „Feld ‚Klasse‘“, „Wayland“, „Gut zu wissen“ |
| T-7 (Antwort zuletzt) | In den Häufigen Fragen kommt erst die Technik, dann die Antwort. Dazu einzelne Verstöße gegen die eigene Liste. | „Am einfachsten“, „leider“, „erledigt alles“, „sehr aggressiv“, ❄ im Text, „bzw.“, „o. Ä.“ |

**So werden die Texte:**

- **Einstieg:** Jede Seite beginnt mit ein bis zwei Sätzen: was du danach kannst und was du dafür
  brauchst. Bei iPhone gehört dazu, dass es einen Computer braucht und die App alle 7 Tage
  verlängert wird.
- **Ganze Sätze mit „du“.** Pfeile nur in Klickwegen (**Einstellungen** → **Design**). Keine
  Abkürzungen außer denen, die das Widget selbst zeigt (HÜ, Std); die werden einmal erklärt.
- **Fachwörter:** Was der Leser antippen oder suchen muss, bleibt und wird einmal erklärt
  („die Installationsdatei (APK)“). Alles andere wird umschrieben. Technik für Eltern, die es
  genau wissen wollen (wo das Passwort liegt, welche Dateien es gibt), kommt in eine aufklappbare
  Box „Genauer“ am Ende des Abschnitts.
- **Wortliste ergänzen:** Test (auch für Schularbeit und Prüfung, einmal erklärt), Bereich (was
  das Sammelwidget zeigt), Reiter (worauf man tippt), Sammelwidget, Zugang, Anmeldung.
- **Erst der Schritt, dann der Grund.** Was vor dem Start wichtig ist, steht im Einstieg. Der
  Rest steht nach den Schritten.
- **Überschriften in den Worten des Lesers:** „Wenn das Widget alte Daten zeigt“ statt
  „Aktualisierung und Akku“, „Stundenplan gesperrt? Trag die Klasse ein“ statt „Feld ‚Klasse‘“.
- **Häufige Fragen:** Die Antwort steht im ersten Satz, dann der Grund, dann was zu tun ist.
- **Datenschutz:** oben vier Sätze, die ein Kind versteht (Passwort bleibt auf dem Gerät, kein
  Server dazwischen, nichts wird gezählt, nur verschlüsselt). Darunter je Plattform „Genauer“.
- **Linux ist die Ausnahme:** Wer Conky nutzt, kennt das Terminal. Die Seite darf Befehle und
  Paketnamen voraussetzen, hält aber Einstieg, Reihenfolge und Wortliste ein.

**Drei Beispiele:**

| Seite | Heute | Neu |
| --- | --- | --- |
| Hausübungen | Offene Hausübungen nach Fälligkeit, darunter erledigte (✓, ausgegraut). Fällig heute oder morgen → orange markiert. | Oben stehen die offenen Hausübungen. Was zuerst fällig ist, steht zuerst. Ist etwas heute oder morgen fällig, hat es einen orangen Balken. Erledigte Hausübungen stehen grau darunter. |
| iPhone, Einstieg | Die App gibt es nicht im App Store. Ohne kostenpflichtiges Apple-Entwicklerkonto lässt sie sich nur selbst installieren („Sideloading“). Das geht mit einer kostenlosen Apple-ID. Die App läuft dann jeweils 7 Tage und wird danach neu signiert; AltStore erledigt das automatisch. | Die App gibt es nicht im App Store. Du installierst sie von einem Computer aus mit dem Programm AltStore. Dafür brauchst du eine Apple-ID, ein Kabel und einen Windows-PC oder Mac. Apple lässt die App so immer nur 7 Tage laufen. AltStore verlängert sie von selbst, solange der Computer im selben WLAN läuft. |
| Häufige Fragen, Untis-App | WebUntis erlaubt pro Konto nur eine Sitzung gleichzeitig. Die Widgets melden sich nur kurz zum Abrufen an und sofort wieder ab. Läuft genau in diesem Moment eine Sitzung im Browser, kann sie beendet werden – in der Praxis selten. | Selten. WebUntis lässt je Konto nur eine Anmeldung zur selben Zeit zu. Die Widgets melden sich zum Laden kurz an und gleich wieder ab. Bist du genau dann im Browser angemeldet, musst du dich dort vielleicht neu anmelden. |

## Was geprüft ist

Vorgabe des Besitzers: Die Website sagt, auf welchen Plattformen die Widgets geprüft wurden –
mindestens für die aktuelle Hauptversion (heute 2, noch als Beta).

Heute steht dazu ein Satz auf der Startseite („Getestet wird gegen einen nachgebauten
WebUntis-Server“). Welche Versionen von Android, iOS, Windows oder Linux gemeint sind, steht
nirgends, und was auf einem echten Gerät lief, ist nirgends festgehalten.

**Automatisch geprüft ist alles, immer.** Jedes Release baut und prüft alle Plattformen gegen
einen nachgebauten WebUntis-Server (`release.yml` ruft `ci.yml` für alle Bereiche auf). Keine
Änderung kommt in ein Release, ohne dass die Prüfungen ihrer Plattform grün waren – bei Android
auch die Emulatoren. Das ist
deshalb keine Stufe, die Plattformen unterscheidet, sondern ein Satz am Anfang der Seite.

Unterschiede gibt es bei zwei Fragen, und nur die zeigt die Seite je Plattform:

| Frage | Was die Seite sagt |
| --- | --- |
| **Womit läuft die automatische Prüfung?** | Version des Betriebssystems und was dabei wirklich läuft: das Widget selbst (Android im Emulator, iPhone im Simulator) oder nur die Daten dahinter (Linux ohne Conky). |
| **Hat es jemand auf einem echten Gerät benutzt?** | „Auf einem Gerät geprüft“ mit Gerät, Version der Widgets und Datum – oder „noch nicht auf einem Gerät geprüft“. Gilt nur für die aktuelle Hauptversion. |

**Wo es steht:**

- **Neue Seite „Geprüfte Geräte“** unter „Hilfe“. Der Einstieg nennt die Hauptversion, für die
  die Seite gilt. Darunter je Plattform zwei kurze Tabellen: womit automatisch geprüft
  wird, und auf welchen Geräten (Gerät, Betriebssystem, Version der Widgets, Datum).
- **Je Plattformseite eine Zeile** unter dem Einstieg, mit Link zur Seite. Beispiel Android:
  „Automatisch geprüft mit Android 8, 11 und 15.“ Die Mindestversion nennt schon der Einstieg.
- **Startseite:** ein Satz mit Link statt der Stand-Tabelle.
- Am Ende der Seite: „Dein Gerät fehlt?“ mit Link zu einer Issue-Vorlage „Auf meinem Gerät
  geprüft“ (Plattform, Version des Betriebssystems, Gerät, Version der Widgets, was ging und was
  nicht). Eine Meldung wird eine Zeile der Tabelle, ohne Namen.

**Woher die Angaben kommen:**

- Eine Datei `docs/geprueft.yml` hält alle Zeilen. Die Seite wird beim Bauen daraus erzeugt,
  die Zeile der Plattformseiten ebenso. So steht jede Angabe einmal.
- **Automatisch:** Die Zeilen müssen zu den Workflows passen. `tools/test_website.py` vergleicht
  sie mit `ci.yml` und `android-emulator.yml`. Ändert jemand dort eine Version, schlägt der Test
  fehl, bis die Datei stimmt.
- **Auf einem Gerät:** Jede Zeile trägt die Version der Widgets, mit der geprüft wurde. Der
  Besitzer oder ein Chat trägt sie ein, wenn ein Test gemeldet ist.
- **Neue Hauptversion:** Zeilen einer älteren Hauptversion zeigt die Seite getrennt unter
  „Zuletzt mit Version 2 geprüft“. Der Test vergleicht dazu mit `tools/versionen.py`. „Auf einem Gerät geprüft“ gilt
  nur für die aktuelle Hauptversion.

**Was heute bekannt ist** (Version 2, Beta):

| Plattform | Automatisch | Auf einem Gerät |
| --- | --- | --- |
| Android | Emulator mit Android 8, 11 und 15 | noch nicht (TD-24) |
| iPhone | Bau und Bildschirmfotos im Simulator; der Datenkern mit `swift test` | noch nicht (TD-7) |
| Windows | Bau und Tests auf `windows-latest`, also Windows Server, nicht Windows 10 oder 11 | noch nicht |
| Linux | Tests mit Python 3.10 und 3.13 unter Ubuntu; die Anzeige in Conky prüft kein Test | noch nicht |
| Mac | `swift test` unter macOS 15; noch in Arbeit | – |

Stand 2026-12-07, Auskunft des Besitzers: Version 2 lief noch auf keinem echten Gerät. Die Seite
startet deshalb auf jeder Plattform mit „noch nicht auf einem Gerät geprüft“, nicht mit Häkchen.
Die erste Zeile kommt mit dem ersten gemeldeten Test.

## Was ist neu

Vorgabe des Besitzers: Die Website hat einen Changelog. Heute gibt es nur die Release-Notizen auf
GitHub, in Entwicklersprache („nur TLS 1.2 und 1.3 zulassen (SI-5)“).

**Neue Seite „Was ist neu“** unter „Hilfe“, neueste Version oben:

- **Jede Version ein Eintrag,** Beta wie stabil nach denselben Regeln. Eine Marke am Eintrag
  sagt, was sie ist: **Stabil** oder **Beta** (Vorabversion zum Ausprobieren).
- **Im Eintrag:** Datum, je geänderter Plattform ihre Version und die Punkte „Neu“ und
  „Behoben“, dazu der Link zum Release auf GitHub zum Herunterladen.
- **Stabile Versionen** haben oben zusätzlich „Das Wichtigste“: ein paar Sätze für Leser, nach
  den Regeln aus dem Abschnitt Texte.
- Reiter oder Filter je Plattform, damit jemand mit Android nur Android sieht.

**Woher es kommt:**

- Dieselbe Quelle wie die Release-Notizen: `tools/versionen.py` liest Tags und Commits. Es
  bekommt eine zweite Ausgabe für die Website. Niemand pflegt zwei Texte.
- Auf die Website kommen nur `feat` („Neu“) und `fix`, `perf` („Behoben“), ohne Commit-Kennung
  und ohne interne Kürzel wie „(SI-5)“. Alles andere bleibt auf GitHub.
- „Das Wichtigste“ liegt je stabiler Version als Datei im Repo. Das Skript setzt sie in die
  Release-Notizen und in die Website ein. Es schreibt der Chat, der den Schritt zur stabilen
  Version macht; den gibt ohnehin der Besitzer frei.
- Die Website wird nach dem Release gebaut, sonst fehlt der neueste Eintrag.

Auf den Plattformseiten nennt die Zeile unter dem Einstieg auch die aktuelle Version, mit Link
hierher.

## Bilder

**Regel:** ein Widget je Bild, echte Widgets mit den Daten aus `tools/mock_untis.py`, doppelte
Auflösung, hell und dunkel. Der Stichtag der Bilder ist ein Schultag ohne Fest und ohne
Geburtstag.

**Name:** `<plattform>-<widget>-<design>-<hell|dunkel>.png`, zum Beispiel
`android-tests-standard-hell.png`. Erlaubte Designs überall: `standard`, `winter`, `fruehling`,
`sommer`, `herbst`. Nur auf „Jahreszeiten & Feste“: `advent`, `weihnachten`, `neujahr`,
`chanukka`, `ramadan`, `zuckerfest`, `geburtstag`. `tools/test_website.py` prüft das am Namen.

**Was gebraucht wird:**

| Wofür | Bilder | Woher |
| --- | --- | --- |
| Seiten der Widgets, Karten, Startbild | 6 Widgets × hell/dunkel = 12 | Android, `WidgetBilder` schreibt je Widget eine Datei statt eines Sammelbilds |
| Farben und Zeichen | etwa 20 Ausschnitte | ein Skript schneidet sie aus den 12 Bildern |
| Jahreszeiten & Feste | 4 Jahreszeiten, 7 Fest-Stände (Advent am Sonntag und am Werktag), 1 Geburtstag, hell/dunkel = 24 | Android, `WidgetBilder` mit Datum und Design als Argument |
| Plattformseiten | je 1 Widget, hell/dunkel wo es beides gibt | iPhone aus dem CI-Artefakt, Windows, Mac und Linux von Hand |
| Einstellung „Design“ | je Plattform 1 | von Hand, Android und iPhone aus dem Emulator bzw. Simulator |
| Abweichungen je Plattform | etwa 3 (Sammelwidget Linux, „+ 3 weitere“ iPhone, Menü Windows) | wie Plattformseiten |

Die heutigen Sammelbilder (`windows-widgets.png`, `linux-widgets.png`, `linux-feste.png`,
`android-widgets*.png`, `android-feste*.png`) entfallen. Das README bekommt das neue Startbild.

## Regeln und Test

`docs/entwicklung/website.md` ändert sich in vier Punkten:

- „Navigation“: Reiter nach Frage statt nach Leser; Seiten liegen in `docs/widgets/` und
  `docs/anleitung/`, jede steht in der Navigation.
- „Eine Seite“: die Grundsätze 1 bis 6 und der feste Aufbau der Widget-Seiten.
- „Für wen“: die Regeln aus dem Abschnitt Texte (ganze Sätze mit „du“, Fachwörter, ergänzte
  Wortliste, Antwort zuerst, Box „Genauer“).
- „Bilder“: ein Widget je Bild, die Namensregel, Feste nur auf einer Seite.

`tools/test_website.py` prüft zusätzlich: jede Seite in `docs/widgets/` steht in der Navigation;
jede Widget-Seite hat ein Bild hell und dunkel; Bilder mit einem Fest im Namen kommen nur auf
`anleitung/design.md` vor; keine Abkürzungen „bzw.“, „z. B.“, „o. Ä.“ und kein „→“ außerhalb
von Klickwegen; jedes Bild in `docs/assets/bilder/` wird verwendet; die alten Adressen
leiten um.

## Schritte

Je Schritt ein Pull Request; der Stand steht in `TODO.md`.

| Nr. | Schritt | Hängt ab von |
| --- | --- | --- |
| W-1 (Navigation) | Fünf Reiter, Umleitungen, „Erste Schritte“ auflösen, Regeln und Test anpassen. Noch ohne neue Bilder. | Mac-Anleitung auf `main`, weil sie `mkdocs.yml` und `docs/index.md` ändert |
| W-2 (Android-Bilder) | `WidgetBilder`: eine Datei je Widget, Datum und Design als Argument. Skript für die Ausschnitte. | Pull Request 22 (Gestaltung „Heft & Marker“ für Android), sonst zweimal |
| W-3 (Widget-Seiten) | Überblick, sechs Seiten, Bedienung. Doppeltes von den Plattformseiten entfernen. | W-1, W-2 |
| W-4 (Startseite) | Neuer Aufbau, Karten mit Bild, README. | W-2, W-3 |
| W-5 (Feste-Seite) | Neuer Aufbau mit Bildern je Jahreszeit und Fest und der Einstellung. | W-2 |
| W-6 (Plattformbilder) | Je Plattform ein Bild und die Einstellung „Design“; Abweichungen. | Gestaltung „Heft & Marker“ auf der jeweiligen Plattform (TD-18 Linux und folgende) |
| W-7 (übrige Texte) | Plattformseiten, Zugänge und Kinder, Häufige Fragen, Datenschutz nach dem Abschnitt Texte überarbeiten. Die neuen Seiten aus W-3 bis W-5 entstehen gleich so. | W-1 |
| W-8 (Geprüfte Geräte) | `docs/geprueft.yml`, Seite und Zeile je Plattformseite daraus erzeugen, Test gegen die Workflows und die Hauptversion, Issue-Vorlage. | W-1; die Angaben „auf einem Gerät“ vom Besitzer |
| W-9 (Was ist neu) | Zweite Ausgabe von `tools/versionen.py` für die Website, Marken Stabil und Beta, „Das Wichtigste“ als Datei je stabiler Version, Website nach dem Release bauen. | W-1 |

W-1 bringt allein schon die neue Ordnung. W-6 kann je Plattform einzeln nachkommen.

## Entscheidungen

Vom Besitzer am 2026-12-07 entschieden. Automatisch geprüft ist alles bei jedem Release; das
ist auf „Geprüfte Geräte“ die Grundlage, keine Stufe. Der Ton der Beispiele im Abschnitt Texte passt ihm.

| Nr. | Frage | Entschieden | Verworfen |
| --- | --- | --- | --- |
| E-1 (Widget-Seiten) | Je Widget eine eigene Seite oder alle auf einer? | Je Widget eine Seite, dazu Überblick und „Bedienung“. | Eine Seite „Die Widgets“ mit sechs Abschnitten: mit zwölf Bildern am Handy sehr lang. |
| E-2 (Plattform-Reiter) | Plattformen unter „Einrichten“ zusammenfassen? | Ja, fünf Reiter: Start · Widgets · Einrichten · Jahreszeiten & Feste · Hilfe. | Plattform-Reiter behalten und „Widgets“ dazunehmen: mit Mac acht Reiter. |
| E-3 (Bilder der Widget-Seiten) | Eine Plattform als Vorbild oder jede Plattform im Bild? | Android als Vorbild, andere Plattformen nur, wo sie abweichen. | Je Plattform ein eigenes Bild: etwa 60 Bilder, rund 35 von Hand. |
| E-4 (Changelog, Quelle) | Woraus entsteht „Was ist neu“? | Automatisch aus den Commits, dazu je stabiler Version ein Text „Das Wichtigste“. | Nur automatisch: Entwicklersprache. Nur von Hand: kann vergessen werden. |
| E-5 (Changelog, Betas) | Wie erscheinen Vorabversionen? | Wie stabile: jede Version ein Eintrag nach denselben Regeln, mit Marke **Beta** bzw. **Stabil**. | Betas zusammenfassen oder weglassen. |
| E-6 (Changelog, Ort) | Website oder nur die Release-Seite von GitHub? | Website, aus derselben Quelle wie die Release-Notizen; jeder Eintrag verlinkt sein Release. | Nur GitHub: englisch, technisch, führt von der Website weg. |
