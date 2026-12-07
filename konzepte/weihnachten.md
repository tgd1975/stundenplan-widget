# Weihnachten im stundenplan-widget – Konzept zur Durchsicht

Stand: 7. Dezember 2026

## Worum es geht

Dieses Konzept beschreibt Weihnachten im selben Aufbau wie die Konzepte zu
[Chanukka](chanukka.md) sowie [Ramadan und Zuckerfest](ramadan-zuckerfest.md). So lässt sich
vergleichen, wie genau die Feste jeweils umgesetzt sind. Die Unterschiede stehen gesammelt im
Abschnitt [Vergleich mit Chanukka, Ramadan und Zuckerfest](#vergleich-mit-chanukka-ramadan-und-zuckerfest).
Rückmeldungen gern als [GitHub-Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) oder direkt an die Projektbetreuung.

stundenplan-widget ist ein kostenloses, quelloffenes Hobbyprojekt. Es zeigt Schulkindern und Eltern auf Computer und Handy den Stundenplan, Hausübungen und Tests aus dem Schulsystem WebUntis. Ein optionales Design „Jahreszeiten & Feste“ passt Farben und ein kleines Schmuckbild an Jahreszeit, Feste und Geburtstage an.

Jede Familie wählt höchstens ein Fest; voreingestellt ist keines. Zur Auswahl stehen Weihnachten, Chanukka sowie Ramadan und Zuckerfest. Weihnachten heißt in den Einstellungen „Weihnachten (Advent bis 6. Januar)“ und umfasst Adventszeit, Weihnachtstage und die Tage bis Dreikönig. Neujahr gehört nicht dazu: Am 1. und 2. Januar zeigt das Widget für alle ein Feuerwerk und „Frohes neues Jahr!“ – unabhängig vom gewählten Fest, so wie der Glückwunsch zum Geburtstag.

Dargestellt werden nur ein Gruß, ein Bild und eine Farbstimmung – keine religiösen Texte, keine Gottesdienstzeiten, keine Erinnerungen.

## Was angezeigt wird

Das Widget zeigt oben rechts ein Bild und unter der Überschrift einen Gruß. Beide ändern sich mit der Zeit:

| Zeitraum | Bild | Gruß |
| --- | --- | --- |
| 1. Advent bis 23. Dezember | Adventkranz; es brennen so viele Kerzen, wie Adventsonntage vorbei sind | „1. Advent“ bis „4. Advent“, jeweils ab dem Adventssonntag die ganze Woche |
| 24. bis 26. Dezember | Tannenbaum | „Frohe Weihnachten!“ |
| 27. bis 31. Dezember | Tannenbaum | „Schöne Feiertage“ |
| 1. und 2. Januar | Feuerwerk (Neujahr, für alle – nicht Teil von Weihnachten) | „Frohes neues Jahr!“ |
| 3. bis 6. Januar | Tannenbaum | kein Gruß, nur Bild und Farben |

| Element | Umsetzung |
| --- | --- |
| Tagesgrenze | jeweils ganztägig ab 0 Uhr, auch Heiligabend |
| Bilder | Adventkranz aus grünen Zweigen mit roten Beeren und vier roten Kerzen, von denen eine bis vier brennen (vier Bilder). Ab dem 24. Dezember ein Tannenbaum in drei Stufen mit braunem Stamm, roten, goldenen und blauen Kugeln und goldenem Stern an der Spitze. |
| Farben | dunkles Design: Hintergrund dunkles Weinrot, Akzent Gold; helles Design: Hintergrund warmes Cremeweiß, Akzent Rot. Die Schriftfarben bleiben unverändert, damit alles lesbar bleibt. |

Die Abbildungen am Ende dieses Dokuments zeigen die Bilder und Widgets, wie sie in der Adventszeit und an Neujahr aussehen (mit erfundenen Testdaten).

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

2028 fällt der 4. Advent auf Heiligabend. An diesem Tag erscheint „Frohe Weihnachten!“, nicht „4. Advent“.

Die Termine gelten für die westlichen Kirchen (gregorianischer Kalender). Orthodoxe Kirchen, die nach dem julianischen Kalender feiern, begehen Weihnachten am 7. Januar – dann ist die Weihnachtszeit im Widget schon vorbei.

## Zusammentreffen mit Geburtstagen

Weil eine Familie höchstens ein Fest wählt, erscheinen Weihnachten und Chanukka oder Ramadan nie gemeinsam. Wer Weihnachten gewählt hat, sieht es an allen Tagen vom 1. Advent bis zum 6. Januar.

Zwei Dinge gehen vor: Hat das angezeigte Kind in dieser Zeit Geburtstag, zeigt das Widget an diesem Tag den Glückwunsch. Und am 1. und 2. Januar steht Neujahr.

## Entscheidungen und Vereinfachungen

- **Eine Wahl für die ganze Zeit.** Adventszeit, Weihnachtstage und die Tage bis zum 6. Januar lassen sich nicht einzeln wählen.
- **Neujahr ist Neujahr.** „Frohes neues Jahr!“ erscheint am 1. und 2. Januar für alle, die „Jahreszeiten & Feste“ eingeschaltet haben – mit eigenem Bild und eigenen Farben, unabhängig vom gewählten Fest. Nur ein Geburtstag geht vor.
- **Der Kranz zählt mit.** Im Advent brennt am Adventkranz jede Woche eine Kerze mehr; der Tannenbaum kommt erst am 24. Dezember.
- **Brauchtum ja, Glaubenszeichen nein.** Kein Kreuz, keine Bibelverse. Krippe und Engel wären als Bilder möglich, sind aber noch nicht umgesetzt.
- **Tageswechsel um Mitternacht.** Heiligabend gilt ab 0 Uhr als Weihnachtstag, obwohl die Bescherung meist am Abend ist.
- **Westlicher Termin.** Orthodoxes Weihnachten am 7. Januar ist nicht vorgesehen.
- **Keine weiteren Tage.** Nikolaus (6. Dezember), Silvester und Heilige Drei Könige (6. Januar) haben keinen eigenen Gruß.

## Vergleich mit Chanukka, Ramadan und Zuckerfest

| | Weihnachten | Chanukka | Ramadan und Zuckerfest |
| --- | --- | --- | --- |
| Auswahl | eine Wahl für Advent bis 6. Januar | eine Wahl | eine gemeinsame Wahl für beide |
| Dauer | 35 bis 40 Tage | 8 Tage | 29 oder 30 Tage, Zuckerfest 3 Tage |
| Kalender | feste Termine, Advent nach Regel | jüdischer Kalender, exakt berechnet | arithmetischer islamischer Kalender |
| Unterschiede zwischen Gemeinden | orthodoxes Weihnachten nicht abgebildet | keine | Verschiebung um −2 bis +2 Tage einstellbar |
| Beginn des Tages | 0 Uhr, auch Heiligabend | 16 Uhr am Vorabend | 0 Uhr (eigentlich Sonnenuntergang) |
| Was sich ändert | Gruß je Abschnitt: Advent, Weihnachten, Feiertage; Zahl der Kerzen am Adventkranz | Zahl der Lichter in Bild und Gruß | einmal: vom Ramadan zum Zuckerfest (Gruß, Bild, Farben) |
| Bilder | fünf: Adventkranz mit ein bis vier brennenden Kerzen, dann Tannenbaum | acht, eines je Abend | je eines |
| Sprache des Grußes | Deutsch | hebräische Wendung in deutscher Umschrift | arabische Wendung, beim Zuckerfest mit deutschem Zusatz |

Was daraus folgt:

- **Bild:** Chanukka und der Advent bilden den Ablauf im Bild ab (Leuchter mit der Zahl der Lichter, Adventkranz mit der Zahl der Kerzen). Bei Ramadan und Zuckerfest bleibt das Bild je Abschnitt gleich.
- **Symbole:** Überall dieselbe Linie – Brauchtum ja, Glaubenszeichen und heilige Texte nein: kein Kreuz und keine Bibelverse, kein Davidstern, keine Moschee, Kaaba oder Koranverse.
- **Gruß:** Weihnachten hat die meisten Abschnitte, Ramadan und Zuckerfest wechseln nur einmal.
- **Tagesbeginn:** Nur Chanukka beginnt am Vorabend. Heiligabend und die islamischen Tage beginnen um Mitternacht.
- **Gemeinden:** Für Ramadan und Zuckerfest gibt es eine Einstellung für abweichende Termine, für orthodoxes Weihnachten nicht.
- **Jahreswechsel:** Neujahr gilt für alle und geht dem gewählten Fest vor. Das trifft auch Chanukka (1. Januar 2028 und 1./2. Januar 2036 wären das 8. Licht) und den Ramadan (1./2. Januar 2031 bis 2033).
- **Durchsicht:** Für Chanukka, Ramadan und Zuckerfest ist eine fachkundige Durchsicht vorgesehen; Weihnachten wurde ohne eine solche umgesetzt.

## Fragen an die Prüferinnen und Prüfer

Antworten bitte mit der Nummer der jeweiligen Frage.

1. **Advent:** Soll „3. Advent“ die ganze Woche erscheinen, oder nur am Sonntag – und unter der Woche etwa „3. Adventswoche“ oder gar nichts?
2. **Bild im Advent:** Passt der Adventkranz mit vier roten Kerzen, von denen jede Woche eine mehr brennt – oder sollten es drei violette und eine rosa Kerze sein? Tannenbaum erst ab dem 24. Dezember?
3. **Heiligabend:** Ist „Frohe Weihnachten!“ ab 0 Uhr am 24. Dezember in Ordnung?
4. **Zwischen den Jahren:** Passt „Schöne Feiertage“ für den 27. bis 31. Dezember? Braucht Silvester einen eigenen Gruß?
5. **Neujahr:** entschieden – „Frohes neues Jahr!“ erscheint am 1. und 2. Januar für alle, unabhängig vom Fest. Passt das Feuerwerk als Bild?
6. **6. Januar:** Soll Heilige Drei Könige (Feiertag in Österreich und Teilen Deutschlands) einen Gruß bekommen?
7. **Orthodoxes Weihnachten:** Als eigenes Fest oder als Einstellung bei Weihnachten aufnehmen?
8. **Farben:** Passen dunkles Weinrot mit Gold und Cremeweiß mit Rot?
9. **Sonst:** Fehlt etwas Wichtiges, oder sollte etwas weg?

## Abbildungen

![Adventkranz mit einer bis vier brennenden Kerzen und Tannenbaum im dunklen und hellen Design](bilder/weihnachten-bild.png)

Die Bilder für die Weihnachtszeit, oben im dunklen, unten im hellen Design, mit dem Gruß in der Akzentfarbe.

![Stundenplan-Widget am 15. Dezember 2026 mit dem Gruß 3. Advent](bilder/widget-weihnachten-advent.png)

Stundenplan-Widget (Linux-Fassung) am Dienstag, 15. Dezember 2026, in der Woche nach dem 3. Advent.

![Stundenplan-Widget am 1. Januar 2027 mit Feuerwerk und dem Gruß Frohes neues Jahr](bilder/widget-neujahr.png)

Stundenplan-Widget (Linux-Fassung) am 1. Januar 2027 – Neujahr, hier ohne gewähltes Weihnachten. Das Widget zeigt schon den nächsten Schultag, den 7. Januar. Unter Windows, Android und auf dem iPhone ist zusätzlich der Hintergrund getönt.
