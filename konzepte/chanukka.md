# Chanukka im stundenplan-widget – Konzept zur Durchsicht

Stand: 7. Dezember 2026

## Worum es geht

Wir bitten um eine kurze Durchsicht: Wird Chanukka im stundenplan-widget respektvoll und sachlich richtig dargestellt? Rückmeldungen gern als [GitHub-Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) oder direkt an die Projektbetreuung.

stundenplan-widget ist ein kostenloses, quelloffenes Hobbyprojekt. Es zeigt Schulkindern und Eltern auf Computer und Handy den Stundenplan, Hausübungen und Tests aus dem Schulsystem WebUntis. Ein optionales Design „Jahreszeiten & Feste“ passt Farben und ein kleines Schmuckbild an Jahreszeit, Feste und Geburtstage an.

Welche Feste erscheinen, wählt jede Familie selbst; voreingestellt ist keines. Chanukka sehen also nur Familien, die es ausdrücklich auswählen. Zur Auswahl stehen Weihnachten, Chanukka, Ramadan und Zuckerfest.

Dargestellt werden nur ein Gruß, ein Bild und eine Farbstimmung – keine religiösen Texte, keine Zeiten, keine Erinnerungen.

## Was angezeigt wird

Während Chanukka zeigt das Widget oben rechts einen Leuchter mit den Lichtern des Abends und unter der Überschrift einen Gruß. Am Vormittag des 6. Dezember 2026 sind es zum Beispiel 2 Lichter, ab 16 Uhr 3.

| Element | Umsetzung |
| --- | --- |
| Zeitraum | ab 16:00 Uhr am Vorabend des 25. Kislew bis zum Ende des achten Tages (24 Uhr) |
| Zahl der Lichter | Zahl der Abende, an denen bisher gezündet wurde; ab 16:00 Uhr zählt der heutige Abend mit; höchstens 8 |
| Gruß | „Chag Chanukka sameach – 3. Licht“, unter der Überschrift in der Akzentfarbe |
| Bild | Chanukkia mit acht Haltern und erhöhtem Schamasch in der Mitte. An Abend n stecken n Kerzen in den rechten Haltern, alle brennen; die übrigen Halter bleiben leer. Der Schamasch brennt immer. |
| Farben | dunkles Design: Hintergrund Nachtblau, Akzent Hellblau; helles Design: Hintergrund fast Weiß, Akzent Blau. Kerzen hellblau, Leuchter gold. Die Schriftfarben bleiben unverändert, damit alles lesbar bleibt. |

Die Abbildungen am Ende dieses Abschnitts zeigen den Leuchter für alle acht Abende und ein Widget, wie es während Chanukka aussieht (mit erfundenen Testdaten).

![Chanukkia für den 1. bis 8. Abend](bilder/chanukka-leuchter.png)

Der Leuchter für den 1. bis 8. Abend: an Abend n stecken n Kerzen in den rechten Haltern, der Schamasch steht erhöht in der Mitte.

![Stundenplan-Widget am 7. Dezember 2026 um 17 Uhr mit vier Lichtern](bilder/widget-chanukka.png)

Stundenplan-Widget (Linux-Fassung) am 7. Dezember 2026 um 17 Uhr: vier Lichter, Gruß unter der Überschrift, Trennlinie in der Akzentfarbe. Unter Windows, Android und auf dem iPhone ist zusätzlich der Hintergrund getönt.

## Wie das Datum bestimmt wird

Das Datum wird nach dem jüdischen Kalender exakt berechnet: Chanukka beginnt am 25. Kislew, das erste Licht brennt am Abend davor. Die Berechnung folgt dem Standardverfahren aus Dershowitz/Reingold, „Calendrical Calculations“. Gegen die bekannten Termine 2023 bis 2030 geprüft, stimmt sie in allen Fällen.

| Jahr | erstes Licht (Abend) | letzter Tag |
| --- | --- | --- |
| 2026 | Fr, 4. Dezember | Sa, 12. Dezember |
| 2027 | Fr, 24. Dezember | Sa, 1. Januar 2028 |
| 2028 | Di, 12. Dezember | Mi, 20. Dezember |
| 2029 | Sa, 1. Dezember | So, 9. Dezember |
| 2030 | Fr, 20. Dezember | Sa, 28. Dezember |

Der Wechsel auf das nächste Licht um 16:00 Uhr ist eine feste Vereinfachung. Er berücksichtigt weder die tatsächliche Dunkelheit am Wohnort noch Schabbat (Zünden am Freitag vor Schabbatbeginn, am Samstag erst nach Hawdala).

## Zusammentreffen mit Weihnachten und Geburtstagen

Treffen mehrere ausgewählte Anlässe auf einen Tag, zeigt das Widget nur einen – den ersten dieser Liste:

1. Geburtstag des angezeigten Kindes
2. Zuckerfest (1.–3. Schawwal)
3. Weihnachtstage (24.–26. Dezember)
4. Chanukka
5. Ramadan
6. Adventszeit und Zeit bis 6. Januar
7. Jahreszeit

Die Liste gilt nur für Feste, die eine Familie ausgewählt hat. Ist nur Chanukka ausgewählt, erscheint es an allen acht Tagen. Sind Chanukka und Weihnachten ausgewählt, verdrängt Chanukka die Adventszeit, die Weihnachtstage aber verdrängen Chanukka.

2027 betrifft das drei Tage: Chanukka beginnt am Abend des 24. Dezember. Bei beiden ausgewählten Festen zeigt das Widget vom 24. bis 26. Dezember Weihnachten und vom 27. Dezember bis 1. Januar Chanukka mit dem jeweils richtigen Lichterstand.

## Bewusste Entscheidungen

- **Ein eigenes Fest, kein „jüdisches Weihnachten“.** Chanukka ist unabhängig von Weihnachten wählbar, hat eigene Farben, ein eigenes Bild und einen eigenen Gruß.
- **Nur Chanukkia und Gruß.** Kein Davidstern, kein Dreidel und keine Speisen, um die Darstellung schlicht und frei von politischen Bezügen zu halten.
- **Der Leuchter zählt mit.** Die Zahl der Lichter folgt den Abenden, weil das Anzünden der Kern des Festes ist.
- **Keine Zündzeiten, Segenssprüche oder Erinnerungen.** Dafür fehlen Ortsangaben, und das Widget soll nichts vorschreiben.
- **Deutsche Umschrift.** „Chanukka“ und „Chag Chanukka sameach“ in der im Deutschen üblichen Schreibweise.
- **Kerzenfarbe Hellblau.** Als Bezug auf die oft verwendeten Farben Blau und Weiß.

## Fragen an die Prüferinnen und Prüfer

Antworten bitte mit der Nummer der jeweiligen Frage.

1. **Gruß:** Passt „Chag Chanukka sameach“? Ist die Schreibweise so üblich, oder wäre „Chanukka sameach“ bzw. ein deutscher Gruß besser?
2. **Zählung:** „3. Licht“, „3. Kerze“ oder „3. Abend“ – was ist am natürlichsten?
3. **16-Uhr-Regel:** Ist ein fester Wechsel um 16 Uhr als Näherung in Ordnung? Sollten Freitag und Samstag (Schabbat) anders behandelt werden?
4. **Bild:** Stimmen Anordnung und Aussehen – Kerzen von rechts beginnend, Schamasch erhöht in der Mitte, leere Halter für noch nicht gezündete Lichter? Wirkt etwas unpassend?
5. **Farben:** Passen Nachtblau, Hellblau und Gold, oder wären andere Farben stimmiger?
6. **Weihnachten:** Ist es in Ordnung, dass an den Weihnachtstagen Weihnachten statt Chanukka erscheint, wenn eine Familie beides ausgewählt hat? Oder sollte Chanukka Vorrang haben bzw. beides zugleich erscheinen?
7. **Symbole:** Ist der Verzicht auf Davidstern und Dreidel richtig, oder fehlt dadurch etwas?
8. **Sonst:** Fehlt etwas Wichtiges, oder sollte etwas weg?
