# Weihnachten im stundenplan-widget – Konzept

Stand: 7. Dezember 2026 – fachkundige Durchsicht abgenommen am 11. Dezember 2026

## Worum es geht

Weitere Rückmeldungen gern als [GitHub-Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) oder direkt an die Projektbetreuung.

stundenplan-widget ist ein kostenloses, quelloffenes Hobbyprojekt. Es zeigt Schulkindern und Eltern auf Computer und Handy den Stundenplan, Hausübungen und Tests aus dem Schulsystem WebUntis. Auf Wunsch passen sich Farben und ein kleines Schmuckbild an ein gewähltes Fest und an Geburtstage an.

Weihnachten heißt in den Einstellungen „Weihnachten (Advent bis 6. Jänner)“ und umfasst Adventzeit, Weihnachtstage und die Tage bis Dreikönig.

Was für alle Feste gilt – eine Familie wählt höchstens eines, nur Farben und Bilder, Geburtstag sowie Silvester und Neujahr gehen vor –, steht in den [allgemeinen Regeln](fest.md).

## Was angezeigt wird

Das Widget zeigt oben rechts ein Bild, das sich mit der Zeit ändert. Text gibt es keinen:

| Zeitraum | Bild |
| --- | --- |
| Adventsonntage (1. Advent bis 4. Advent) | Adventkranz; es brennen so viele Kerzen wie der Wievielte Advent ist |
| 6. Dezember (Nikolaus), wenn kein Adventsonntag | Nikolausstiefel |
| übrige Tage vom 1. Advent bis 23. Dezember | jeden Tag ein anderes Bild, der Reihe nach: Tanne mit Schnee, Schneemann, Geschenk, Glocke, Kerze, Vanillekipferl, Strohstern, Christbaumkugel, Schlitten, Bratapfel, Fäustlinge – danach wieder von vorn |
| 24. Dezember | Krippe |
| 25. Dezember | Christbaum |
| 26. Dezember | Engel |
| 27. Dezember bis 5. Jänner | Christbaum |
| 6. Jänner | Stern (Dreikönig) |

| Element | Umsetzung |
| --- | --- |
| Tagesgrenze | jeweils ganztägig ab 0 Uhr, auch am Heiligen Abend |
| Bilder | Adventkranz aus grünen Zweigen mit roten Beeren und vier roten Kerzen, von denen eine bis vier brennen (vier Bilder, nur am Adventsonntag). An den Tagen dazwischen wechseln elf Motive: Tanne mit Schnee auf den Zweigen, Schneemann mit Hut und Schal, Geschenk mit Schleife, goldene Glocke, rote Kerze mit Tannenzweig, Vanillekipferl mit Staubzucker, Strohstern aus Strohhalmen mit Bindfaden und roter Masche, Christbaumkugel, Schlitten, Bratapfel (glänzender roter Apfel mit Zimtstange und Dampf), Fäustlinge an einer Schnur. Am 6. Dezember ein roter Nikolausstiefel. Krippe: Stall mit Futterkrippe, Kind im Stroh und Stern über dem Dach. Christbaum in drei Stufen mit braunem Stamm, roten, goldenen und blauen Kugeln und goldenem Stern an der Spitze. Engel mit goldenen Flügeln, hellblauem Kleid und goldenem Reif. Stern mit Schweif, wie ihn die Sternsinger tragen. |
| Farben | dunkles Design: Hintergrund dunkles Weinrot, Akzent Gold; helles Design: Hintergrund warmes Cremeweiß, Akzent Rot. Die Schriftfarben bleiben unverändert, damit alles lesbar bleibt. |

Die Abbildungen am Ende dieses Dokuments zeigen alle Bilder und das Widget an Neujahr (mit erfundenen Testdaten).

Fällt der 1. Advent in den November (2026: 29. November, 2027: 28. November, 2031: 30. November), beginnt die Anzeige schon dann.

## Wie die Daten bestimmt werden

Weihnachten und Neujahr haben feste Termine. Der 4. Advent ist der Sonntag vor dem 25. Dezember, der 1. Advent liegt drei Wochen davor. Mondkalender, Sichtung oder Verschiebung spielen keine Rolle.

| Jahr | 1. Advent | 4. Advent | Dauer bis 6. Jänner |
| --- | --- | --- | --- |
| 2026 | So, 29. November | So, 20. Dezember | 39 Tage |
| 2027 | So, 28. November | So, 19. Dezember | 40 Tage |
| 2028 | So, 3. Dezember | So, 24. Dezember | 35 Tage |
| 2029 | So, 2. Dezember | So, 23. Dezember | 36 Tage |
| 2030 | So, 1. Dezember | So, 22. Dezember | 37 Tage |

2028 fällt der 4. Advent auf den Heiligen Abend. An diesem Tag steht schon die Krippe; der Kranz mit vier Kerzen erscheint in diesem Jahr nicht.

## Entscheidungen und Vereinfachungen

- **Eine Wahl für die ganze Zeit.** Adventzeit, Weihnachtstage und die Tage bis zum 6. Jänner lassen sich nicht einzeln wählen.
- **Kein Text.** Kein „Frohe Weihnachten!“, kein „2. Advent“ – den Adventsonntag zeigt der Kranz.
- **Der Kranz nur am Adventsonntag.** Am 1. bis 4. Advent zeigt das Widget den Adventkranz mit der passenden Zahl brennender Kerzen. An allen Tagen dazwischen wechselt das Bild jeden Tag; Krippe und Christbaum kommen erst ab dem 24. Dezember.
- **Brauchtum ja, Glaubenszeichen nein.** Kein Kreuz, keine Bibelverse. Krippe, Engel und der Stern der Sternsinger gehören als Brauchtum dazu.
- **Tageswechsel um Mitternacht.** Der Heilige Abend gilt ab 0 Uhr als Weihnachtstag, obwohl die Bescherung meist am Abend ist.
- **Nikolaus hat ein Bild.** Am 6. Dezember steht der Nikolausstiefel – außer an einem Adventsonntag, dann geht der Kranz vor.
- **Motive aus Österreich.** Vanillekipferl, Strohstern und Bratapfel stehen im Advent, nicht Lebkuchenmann, Zuckerstange und Stechpalme: Zuckerstange und Stechpalme sind eher britisch-amerikanischer Weihnachtsschmuck, der Bratapfel gehört dagegen zum österreichischen Advent.

## Fragen an die Prüferinnen und Prüfer

Antworten bitte mit der Nummer der jeweiligen Frage.

1. **Advent:** Passt es, dass der Kranz nur an den vier Adventsonntagen erscheint und dazwischen jeden Tag ein anderes Bild?
2. **Bild im Advent:** Passen der Adventkranz mit vier roten Kerzen und die elf Tagesmotive – oder sollten es drei violette und eine rosa Kerze sein? Krippe und Christbaum erst ab dem 24. Dezember?
3. **Heiliger Abend:** Ist die Krippe ab 0 Uhr am 24. Dezember in Ordnung?
4. **6. Jänner:** Passt der Stern mit Schweif für Heilige Drei Könige?
5. **Farben:** Passen dunkles Weinrot mit Gold und Cremeweiß mit Rot?
6. **Sonst:** Fehlt etwas Wichtiges, oder sollte etwas weg? Passen Krippe (24. Dezember) und Engel (26. Dezember), und welche weiteren Bilder wären schön?

## Abbildungen

![Alle Weihnachtsbilder: Adventkranz mit einer bis vier brennenden Kerzen, elf Tagesmotive, Nikolausstiefel, Krippe, Christbaum, Engel und Stern im dunklen und hellen Design](bilder/weihnachten-bild.png)

Die Bilder für die Weihnachtszeit, oben im dunklen, unten im hellen Design: der Kranz an den vier Adventsonntagen, die elf Tagesmotive dazwischen, der Nikolausstiefel, dann Krippe, Christbaum, Engel und Stern.
