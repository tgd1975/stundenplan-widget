# Weihnachten im stundenplan-widget – Konzept zur Durchsicht

Stand: 7. Dezember 2026

## Worum es geht

Dieses Konzept beschreibt Weihnachten im selben Aufbau wie die Konzepte zu
[Chanukka](chanukka.md) sowie [Ramadan und Zuckerfest](ramadan-zuckerfest.md). So lässt sich
vergleichen, wie genau die Feste jeweils umgesetzt sind. Die Unterschiede stehen gesammelt im
Abschnitt [Vergleich mit Chanukka, Ramadan und Zuckerfest](#vergleich-mit-chanukka-ramadan-und-zuckerfest).
Rückmeldungen gern als [GitHub-Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) oder direkt an die Projektbetreuung.

stundenplan-widget ist ein kostenloses, quelloffenes Hobbyprojekt. Es zeigt Schulkindern und Eltern auf Computer und Handy den Stundenplan, Hausübungen und Tests aus dem Schulsystem WebUntis. Ein optionales Design „Jahreszeiten & Feste“ passt Farben und ein kleines Schmuckbild an Jahreszeit, Feste und Geburtstage an.

Jede Familie wählt höchstens ein Fest; voreingestellt ist keines. Zur Auswahl stehen Weihnachten, Chanukka sowie Ramadan und Zuckerfest. Weihnachten heißt in den Einstellungen „Weihnachten (Advent bis 6. Januar)“ und umfasst Adventszeit, Weihnachtstage und die Tage bis Dreikönig. Silvester und Neujahr gehören nicht dazu: Vom 31. Dezember bis 2. Januar zeigt das Widget für alle ein Feuerwerk – unabhängig vom gewählten Fest, so wie die Ballons am Geburtstag.

Dargestellt werden nur Farben und Bilder – kein Text, keine Zeiten, keine Erinnerungen. Die Regeln, die für alle Feste gelten, stehen in den [allgemeinen Regeln](feste.md).

## Was angezeigt wird

Das Widget zeigt oben rechts ein Bild, das sich mit der Zeit ändert. Text gibt es keinen:

| Zeitraum | Bild |
| --- | --- |
| Adventsonntage (1. Advent bis 4. Advent) | Adventkranz; es brennen so viele Kerzen wie der Wievielte Advent ist |
| 6. Dezember (Nikolaus), wenn kein Adventsonntag | Nikolausstiefel |
| übrige Tage vom 1. Advent bis 23. Dezember | jeden Tag ein anderes Bild, der Reihe nach: Tanne mit Schnee, Schneemann, Geschenk, Glocke, Kerze, Lebkuchenmann, Zuckerstange, Christbaumkugel, Schlitten, Stechpalme, Fäustlinge – danach wieder von vorn |
| 24. Dezember | Krippe |
| 25. Dezember | Tannenbaum |
| 26. Dezember | Engel |
| 27. bis 30. Dezember | Tannenbaum |
| 31. Dezember bis 2. Januar | Feuerwerk (Silvester und Neujahr, für alle – nicht Teil von Weihnachten) |
| 3. bis 5. Januar | Tannenbaum |
| 6. Januar | Stern (Dreikönig) |

| Element | Umsetzung |
| --- | --- |
| Tagesgrenze | jeweils ganztägig ab 0 Uhr, auch Heiligabend |
| Bilder | Adventkranz aus grünen Zweigen mit roten Beeren und vier roten Kerzen, von denen eine bis vier brennen (vier Bilder, nur am Adventsonntag). An den Tagen dazwischen wechseln elf Motive: Tanne mit Schnee auf den Zweigen, Schneemann mit Hut und Schal, Geschenk mit Schleife, goldene Glocke, rote Kerze mit Tannenzweig, Lebkuchenmann, Zuckerstange, Christbaumkugel, Schlitten, Stechpalme mit roten Beeren, Fäustlinge an einer Schnur. Am 6. Dezember ein roter Nikolausstiefel. Krippe: Stall mit Futterkrippe, Kind im Stroh und Stern über dem Dach. Tannenbaum in drei Stufen mit braunem Stamm, roten, goldenen und blauen Kugeln und goldenem Stern an der Spitze. Engel mit goldenen Flügeln, hellblauem Kleid und goldenem Reif. Stern mit Schweif, wie ihn die Sternsinger tragen. |
| Farben | dunkles Design: Hintergrund dunkles Weinrot, Akzent Gold; helles Design: Hintergrund warmes Cremeweiß, Akzent Rot. Die Schriftfarben bleiben unverändert, damit alles lesbar bleibt. |

Die Abbildungen am Ende dieses Dokuments zeigen alle Bilder und das Widget an Neujahr (mit erfundenen Testdaten).

Fällt der 1. Advent in den November (2026: 29. November, 2027: 28. November, 2031: 30. November), beginnt die Anzeige schon dann.

## Wie die Daten bestimmt werden

Weihnachten und Neujahr haben feste Termine. Der 4. Advent ist der Sonntag vor dem 25. Dezember, der 1. Advent liegt drei Wochen davor. Mondkalender, Sichtung oder Verschiebung spielen keine Rolle.

| Jahr | 1. Advent | 4. Advent | Dauer bis 6. Januar |
| --- | --- | --- | --- |
| 2026 | So, 29. November | So, 20. Dezember | 39 Tage |
| 2027 | So, 28. November | So, 19. Dezember | 40 Tage |
| 2028 | So, 3. Dezember | So, 24. Dezember | 35 Tage |
| 2029 | So, 2. Dezember | So, 23. Dezember | 36 Tage |
| 2030 | So, 1. Dezember | So, 22. Dezember | 37 Tage |

2028 fällt der 4. Advent auf Heiligabend. An diesem Tag steht schon die Krippe; der Kranz mit vier Kerzen erscheint in diesem Jahr nicht.

Die Termine gelten für die westlichen Kirchen (gregorianischer Kalender). Orthodoxe Kirchen, die nach dem julianischen Kalender feiern, begehen Weihnachten am 7. Januar – dann ist die Weihnachtszeit im Widget schon vorbei.

## Zusammentreffen mit Geburtstagen

Weil eine Familie höchstens ein Fest wählt, erscheinen Weihnachten und Chanukka oder Ramadan nie gemeinsam. Wer Weihnachten gewählt hat, sieht es an allen Tagen vom 1. Advent bis zum 6. Januar.

Zwei Dinge gehen vor: Hat das angezeigte Kind in dieser Zeit Geburtstag, zeigt das Widget an diesem Tag die Ballons. Und vom 31. Dezember bis 2. Januar steht das Feuerwerk.

## Entscheidungen und Vereinfachungen

- **Eine Wahl für die ganze Zeit.** Adventszeit, Weihnachtstage und die Tage bis zum 6. Januar lassen sich nicht einzeln wählen.
- **Neujahr ist Neujahr.** Silvester und Neujahr (31. Dezember bis 2. Januar) gelten für alle, die „Jahreszeiten & Feste“ eingeschaltet haben – mit eigenem Bild und eigenen Farben, unabhängig vom gewählten Fest. Nur ein Geburtstag geht vor.
- **Kein Text.** Kein „Frohe Weihnachten!“, kein „2. Advent“ – den Adventsonntag zeigt der Kranz.
- **Der Kranz nur am Adventsonntag.** Am 1. bis 4. Advent zeigt das Widget den Adventkranz mit der passenden Zahl brennender Kerzen. An allen Tagen dazwischen wechselt das Bild jeden Tag; Krippe und Tannenbaum kommen erst ab dem 24. Dezember.
- **Brauchtum ja, Glaubenszeichen nein.** Kein Kreuz, keine Bibelverse. Krippe, Engel und der Stern der Sternsinger gehören als Brauchtum dazu.
- **Tageswechsel um Mitternacht.** Heiligabend gilt ab 0 Uhr als Weihnachtstag, obwohl die Bescherung meist am Abend ist.
- **Westlicher Termin.** Orthodoxes Weihnachten am 7. Januar ist nicht vorgesehen.
- **Nikolaus hat ein Bild.** Am 6. Dezember steht der Nikolausstiefel – außer an einem Adventsonntag, dann geht der Kranz vor.

## Vergleich mit Chanukka, Ramadan und Zuckerfest

| | Weihnachten | Chanukka | Ramadan und Zuckerfest |
| --- | --- | --- | --- |
| Auswahl | eine Wahl für Advent bis 6. Januar | eine Wahl | eine gemeinsame Wahl für beide |
| Dauer | 35 bis 40 Tage | 8 Tage | 29 oder 30 Tage, Zuckerfest 3 Tage |
| Kalender | feste Termine, Advent nach Regel | jüdischer Kalender, exakt berechnet | arithmetischer islamischer Kalender |
| Unterschiede zwischen Gemeinden | orthodoxes Weihnachten nicht abgebildet | keine | Verschiebung um −2 bis +2 Tage einstellbar |
| Beginn des Tages | 0 Uhr, auch Heiligabend | 16 Uhr am Vorabend | 0 Uhr (eigentlich Sonnenuntergang) |
| Was sich ändert | im Advent täglich das Bild, am Adventsonntag der Kranz mit mehr Kerzen, dann Krippe, Tannenbaum, Engel, Stern | Zahl der Lichter am Leuchter | einmal: vom Ramadan zum Zuckerfest (Bild, Farben) |
| Bilder | zwanzig: Adventkranz mit ein bis vier brennenden Kerzen, elf Tagesmotive, Nikolausstiefel, Krippe, Tannenbaum, Engel, Stern | acht, eines je Abend | je eines |

Was daraus folgt:

- **Bild:** Chanukka und der Advent bilden den Ablauf im Bild ab (Leuchter mit der Zahl der Lichter, Adventkranz mit der Zahl der Kerzen am Adventsonntag, dazwischen ein täglich wechselndes Bild). Bei Ramadan und Zuckerfest bleibt das Bild je Abschnitt gleich.
- **Symbole:** Überall dieselbe Linie – Brauchtum ja, Glaubenszeichen und heilige Texte nein: kein Kreuz und keine Bibelverse, kein Davidstern, keine Moschee, Kaaba oder Koranverse.
- **Tagesbeginn:** Nur Chanukka beginnt am Vorabend. Heiligabend und die islamischen Tage beginnen um Mitternacht.
- **Gemeinden:** Für Ramadan und Zuckerfest gibt es eine Einstellung für abweichende Termine, für orthodoxes Weihnachten nicht.
- **Jahreswechsel:** Silvester und Neujahr gelten für alle und gehen dem gewählten Fest vor. Das trifft auch Chanukka (Jahreswechsel 2027/28 und 2035/36, sonst stünden die letzten Lichter) und den Ramadan (Jahreswechsel 2030/31 bis 2032/33).
- **Durchsicht:** Für Chanukka, Ramadan und Zuckerfest ist eine fachkundige Durchsicht vorgesehen; Weihnachten wurde ohne eine solche umgesetzt.

## Fragen an die Prüferinnen und Prüfer

Antworten bitte mit der Nummer der jeweiligen Frage.

1. **Advent:** Passt es, dass der Kranz nur an den vier Adventsonntagen erscheint und dazwischen jeden Tag ein anderes Bild?
2. **Bild im Advent:** Passen der Adventkranz mit vier roten Kerzen und die elf Tagesmotive – oder sollten es drei violette und eine rosa Kerze sein? Krippe und Tannenbaum erst ab dem 24. Dezember?
3. **Heiligabend:** Ist die Krippe ab 0 Uhr am 24. Dezember in Ordnung?
4. **Zwischen den Jahren:** entfällt – es gibt keinen Gruß mehr; Silvester gehört zum Feuerwerk.
5. **Neujahr:** entschieden – das Feuerwerk steht vom 31. Dezember bis 2. Januar für alle, unabhängig vom Fest. Passt es als Bild?
6. **6. Januar:** Passt der Stern mit Schweif für Heilige Drei Könige?
7. **Orthodoxes Weihnachten:** Als eigenes Fest oder als Einstellung bei Weihnachten aufnehmen?
8. **Farben:** Passen dunkles Weinrot mit Gold und Cremeweiß mit Rot?
9. **Sonst:** Fehlt etwas Wichtiges, oder sollte etwas weg? Passen Krippe (24. Dezember) und Engel (26. Dezember), und welche weiteren Bilder wären schön?

## Abbildungen

![Alle Weihnachtsbilder: Adventkranz mit einer bis vier brennenden Kerzen, elf Tagesmotive, Nikolausstiefel, Krippe, Tannenbaum, Engel und Stern im dunklen und hellen Design](bilder/weihnachten-bild.png)

Die Bilder für die Weihnachtszeit, oben im dunklen, unten im hellen Design: der Kranz an den vier Adventsonntagen, die elf Tagesmotive dazwischen, der Nikolausstiefel, dann Krippe, Tannenbaum, Engel und Stern.

![Stundenplan-Widget am 1. Januar 2027 mit Feuerwerk](bilder/widget-neujahr.png)

Stundenplan-Widget (Linux-Fassung) am 1. Januar 2027 – Neujahr, hier ohne gewähltes Weihnachten. Das Widget zeigt schon den nächsten Schultag, den 7. Januar. Unter Windows, Android und auf dem iPhone ist zusätzlich der Hintergrund getönt.
