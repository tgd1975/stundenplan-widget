# Weihnachten im stundenplan-widget – Konzept zur Durchsicht

Stand: 7. Dezember 2026

## Worum es geht

Dieses Konzept beschreibt Weihnachten im selben Aufbau wie die Konzepte zu
[Chanukka](chanukka.md) sowie [Ramadan und Zuckerfest](ramadan-zuckerfest.md). So lässt sich
vergleichen, wie genau die Feste jeweils umgesetzt sind. Die Unterschiede stehen gesammelt im
Abschnitt [Vergleich mit Chanukka, Ramadan und Zuckerfest](#vergleich-mit-chanukka-ramadan-und-zuckerfest).
Rückmeldungen gern als [GitHub-Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) oder direkt an die Projektbetreuung.

stundenplan-widget ist ein kostenloses, quelloffenes Hobbyprojekt. Es zeigt Schulkindern und Eltern auf Computer und Handy den Stundenplan, Hausübungen und Tests aus dem Schulsystem WebUntis. Ein optionales Design „Jahreszeiten & Feste“ passt Farben und ein kleines Schmuckbild an Jahreszeit, Feste und Geburtstage an.

Jede Familie wählt höchstens ein Fest; voreingestellt ist keines. Zur Auswahl stehen Weihnachten, Chanukka sowie Ramadan und Zuckerfest. Weihnachten heißt in den Einstellungen „Weihnachten (Advent bis 6. Januar)“ und umfasst Adventszeit, Weihnachtstage und Jahreswechsel.

Dargestellt werden nur ein Gruß, ein Bild und eine Farbstimmung – keine religiösen Texte, keine Gottesdienstzeiten, keine Erinnerungen.

## Was angezeigt wird

Während der ganzen Zeit zeigt das Widget oben rechts einen Tannenbaum. Unter der Überschrift steht ein Gruß, der sich mit der Zeit ändert:

| Zeitraum | Gruß |
| --- | --- |
| 1. Advent bis 23. Dezember | „1. Advent“ bis „4. Advent“, jeweils ab dem Adventssonntag die ganze Woche |
| 24. bis 26. Dezember | „Frohe Weihnachten!“ |
| 27. bis 31. Dezember | „Schöne Feiertage“ |
| 1. und 2. Januar | „Frohes neues Jahr!“ |
| 3. bis 6. Januar | kein Gruß, nur Bild und Farben |

| Element | Umsetzung |
| --- | --- |
| Tagesgrenze | jeweils ganztägig ab 0 Uhr, auch Heiligabend |
| Bild | Tannenbaum in drei Stufen mit braunem Stamm, roten, goldenen und blauen Kugeln und goldenem Stern an der Spitze. Dasselbe Bild für die ganze Zeit. |
| Farben | dunkles Design: Hintergrund dunkles Weinrot, Akzent Gold; helles Design: Hintergrund warmes Cremeweiß, Akzent Rot. Die Schriftfarben bleiben unverändert, damit alles lesbar bleibt. |

Die Abbildungen am Ende dieses Dokuments zeigen das Bild und Widgets, wie sie in der Adventszeit und an Neujahr aussehen (mit erfundenen Testdaten).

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

Nur ein Geburtstag geht vor: Hat das angezeigte Kind in dieser Zeit Geburtstag, zeigt das Widget an diesem Tag den Glückwunsch.

## Entscheidungen und Vereinfachungen

- **Eine Wahl für die ganze Zeit.** Adventszeit, Weihnachtstage und Jahreswechsel lassen sich nicht einzeln wählen.
- **Neujahr hängt an Weihnachten.** „Frohes neues Jahr!“ erscheint nur, wenn Weihnachten ausgewählt ist.
- **Ein Bild für alles.** Der Tannenbaum steht schon ab dem 1. Advent; die Adventssonntage zählt nur der Gruß, nicht das Bild.
- **Weltliches Bild.** Tannenbaum mit Stern – keine Krippe, kein Kreuz, keine Engel, keine Bibelverse.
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
| Was sich ändert | Gruß je Abschnitt: Advent, Weihnachten, Feiertage, Neujahr | Zahl der Lichter in Bild und Gruß | einmal: vom Ramadan zum Zuckerfest (Gruß, Bild, Farben) |
| Bilder | eines für alle Abschnitte | acht, eines je Abend | je eines |
| Sprache des Grußes | Deutsch | hebräische Wendung in deutscher Umschrift | arabische Wendung, beim Zuckerfest mit deutschem Zusatz |

Was daraus folgt:

- **Bild:** Chanukka bildet den Ablauf im Bild ab (Leuchter mit der Zahl der Lichter). Bei Weihnachten fehlt das Gegenstück, etwa ein Adventskranz mit ein bis vier brennenden Kerzen; der Advent ist nur im Text zu sehen.
- **Gruß:** Weihnachten hat die meisten Abschnitte, Ramadan und Zuckerfest wechseln nur einmal.
- **Tagesbeginn:** Nur Chanukka beginnt am Vorabend. Heiligabend und die islamischen Tage beginnen um Mitternacht.
- **Gemeinden:** Für Ramadan und Zuckerfest gibt es eine Einstellung für abweichende Termine, für orthodoxes Weihnachten nicht.
- **Jahreswechsel:** Der Neujahrsgruß ist an Weihnachten gekoppelt. Familien, die Chanukka oder Ramadan und Zuckerfest wählen, bekommen keinen.
- **Durchsicht:** Für Chanukka, Ramadan und Zuckerfest ist eine fachkundige Durchsicht vorgesehen; Weihnachten wurde ohne eine solche umgesetzt.

## Fragen an die Prüferinnen und Prüfer

Antworten bitte mit der Nummer der jeweiligen Frage.

1. **Advent:** Soll „3. Advent“ die ganze Woche erscheinen, oder nur am Sonntag – und unter der Woche etwa „3. Adventswoche“ oder gar nichts?
2. **Bild im Advent:** Tannenbaum schon ab dem 1. Advent – oder in der Adventszeit ein Adventskranz mit ein bis vier brennenden Kerzen und der Tannenbaum erst ab dem 24. Dezember?
3. **Heiligabend:** Ist „Frohe Weihnachten!“ ab 0 Uhr am 24. Dezember in Ordnung?
4. **Zwischen den Jahren:** Passt „Schöne Feiertage“ für den 27. bis 31. Dezember? Braucht Silvester einen eigenen Gruß?
5. **Neujahr:** Soll „Frohes neues Jahr!“ unabhängig von Weihnachten erscheinen, etwa für alle, die „Jahreszeiten & Feste“ gewählt haben?
6. **6. Januar:** Soll Heilige Drei Könige (Feiertag in Österreich und Teilen Deutschlands) einen Gruß bekommen?
7. **Orthodoxes Weihnachten:** Als eigenes Fest oder als Einstellung bei Weihnachten aufnehmen?
8. **Farben:** Passen dunkles Weinrot mit Gold und Cremeweiß mit Rot?
9. **Sonst:** Fehlt etwas Wichtiges, oder sollte etwas weg?

## Abbildungen

![Weihnachtsbild im dunklen und hellen Design](bilder/weihnachten-bild.png)

Das Bild für die Weihnachtszeit, oben im dunklen, unten im hellen Design, mit dem Gruß in der Akzentfarbe.

![Stundenplan-Widget am 15. Dezember 2026 mit dem Gruß 3. Advent](bilder/widget-weihnachten-advent.png)

Stundenplan-Widget (Linux-Fassung) am Dienstag, 15. Dezember 2026, in der Woche nach dem 3. Advent.

![Stundenplan-Widget am 1. Januar 2027 mit dem Gruß Frohes neues Jahr](bilder/widget-weihnachten-neujahr.png)

Stundenplan-Widget (Linux-Fassung) am 1. Januar 2027. Das Widget zeigt schon den nächsten Schultag, den 7. Januar. Unter Windows, Android und auf dem iPhone ist zusätzlich der Hintergrund getönt.
