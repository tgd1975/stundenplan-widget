# Chanukka im stundenplan-widget – Konzept zur Durchsicht

Stand: 7. Dezember 2026

## Worum es geht

Wir bitten um eine kurze Durchsicht: Wird Chanukka im stundenplan-widget respektvoll und sachlich richtig dargestellt? Rückmeldungen gern als [GitHub-Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) oder direkt an die Projektbetreuung.

stundenplan-widget ist ein kostenloses, quelloffenes Hobbyprojekt. Es zeigt Schulkindern und Eltern auf Computer und Handy den Stundenplan, Hausübungen und Tests aus dem Schulsystem WebUntis. Ein optionales Design „Jahreszeiten & Feste“ passt Farben und ein kleines Schmuckbild an Jahreszeit, Feste und Geburtstage an.

Jede Familie wählt höchstens ein Fest; voreingestellt ist keines. Zur Auswahl stehen Weihnachten, Chanukka sowie Ramadan und Zuckerfest. Chanukka sehen also nur Familien, die es ausdrücklich auswählen.

Dargestellt werden nur Farben und Bilder – kein Text, keine Zeiten, keine Erinnerungen. Die Regeln, die für alle Feste gelten, stehen in den [allgemeinen Regeln](feste.md).

## Was angezeigt wird

Während Chanukka zeigt das Widget oben rechts einen Leuchter mit den Lichtern des Abends. Text gibt es keinen. Am Vormittag des 6. Dezember 2026 sind es zum Beispiel 2 Lichter, ab 16 Uhr 3.

| Element | Umsetzung |
| --- | --- |
| Zeitraum | ab 16:00 Uhr am Vorabend des 25. Kislew bis zum Ende des achten Tages (24 Uhr) |
| Zahl der Lichter | Zahl der Abende, an denen bisher gezündet wurde; ab 16:00 Uhr zählt der heutige Abend mit; höchstens 8 |
| Bild | Chanukkia mit acht Haltern und erhöhtem Schamasch in der Mitte. An Abend n stecken n Kerzen in den rechten Haltern, alle brennen; die übrigen Halter bleiben leer. Der Schamasch brennt immer. |
| Farben | dunkles Design: Hintergrund Nachtblau, Akzent Hellblau; helles Design: Hintergrund fast Weiß, Akzent Blau. Kerzen hellblau, Leuchter gold. Die Schriftfarben bleiben unverändert, damit alles lesbar bleibt. |

Die Abbildungen am Ende dieses Abschnitts zeigen den Leuchter für alle acht Abende und ein Widget, wie es während Chanukka aussieht (mit erfundenen Testdaten).

![Chanukkia für den 1. bis 8. Abend](bilder/chanukka-leuchter.png)

Der Leuchter für den 1. bis 8. Abend: an Abend n stecken n Kerzen in den rechten Haltern, der Schamasch steht erhöht in der Mitte.

![Stundenplan-Widget am 7. Dezember 2026 um 17 Uhr mit vier Lichtern](bilder/widget-chanukka.png)

Stundenplan-Widget (Linux-Fassung) am 7. Dezember 2026 um 17 Uhr: vier Lichter, Trennlinie in der Akzentfarbe. Unter Windows, Android und auf dem iPhone ist zusätzlich der Hintergrund getönt.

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

## Zusammentreffen mit Geburtstagen

Weil eine Familie höchstens ein Fest wählt, erscheinen Chanukka und Weihnachten nie gemeinsam. Wer Chanukka gewählt hat, sieht es an allen acht Tagen – auch 2027, wenn das erste Licht am Abend des 24. Dezember brennt.

Zwei Dinge gehen vor: Hat das angezeigte Kind während Chanukka Geburtstag, zeigt das Widget an diesem Tag die Ballons. Und vom 31. Dezember bis 2. Januar zeigt jedes Widget das Feuerwerk für Silvester und Neujahr – unabhängig vom gewählten Fest. Das trifft Chanukka selten: am 31. Dezember 2027 und 1. Januar 2028 sowie vom 31. Dezember 2035 bis 2. Januar 2036 stünden sonst die letzten Lichter.

## Bewusste Entscheidungen

- **Ein eigenes Fest, kein „jüdisches Weihnachten“.** Chanukka ist eine eigene Wahl neben Weihnachten, mit eigenen Farben und eigenen Bildern.
- **Nur die Chanukkia.** Der Leuchter ist das zentrale Bild des Festes und zugleich sein Kern, das Anzünden der Lichter; er zeigt jeden Abend ein Licht mehr. Dreidel und Speisen (Sufganiot, Latkes) sind Bräuche und bekommen kein eigenes Bild, damit die Zahl der Lichter sichtbar bleibt. Der Davidstern bleibt außen vor – so wie das Kreuz bei Weihnachten. Keine Tannen- oder Weihnachtsmotive.
- **Der Leuchter zählt mit.** Die Zahl der Lichter folgt den Abenden, weil das Anzünden der Kern des Festes ist.
- **Keine Zündzeiten, Segenssprüche oder Erinnerungen.** Dafür fehlen Ortsangaben, und das Widget soll nichts vorschreiben.
- **Kein Text.** Kein Gruß und keine Zählung in Worten – die Zahl der Lichter zeigt der Leuchter. In den Einstellungen heißt das Fest „Chanukka“.
- **Kerzenfarbe Hellblau.** Als Bezug auf die oft verwendeten Farben Blau und Weiß.

## Fragen an die Prüferinnen und Prüfer

Antworten bitte mit der Nummer der jeweiligen Frage.

1. **Gruß:** entfällt – das Widget zeigt keinen Text mehr.
2. **Zählung:** entfällt – die Zahl der Lichter zeigt nur der Leuchter.
3. **16-Uhr-Regel:** Ist ein fester Wechsel um 16 Uhr als Näherung in Ordnung? Sollten Freitag und Samstag (Schabbat) anders behandelt werden?
4. **Bild:** Stimmen Anordnung und Aussehen – Kerzen von rechts beginnend, Schamasch erhöht in der Mitte, leere Halter für noch nicht gezündete Lichter? Wirkt etwas unpassend?
5. **Farben:** Passen Nachtblau, Hellblau und Gold, oder wären andere Farben stimmiger?
6. **Symbole:** Passt es, dass nur der Leuchter gezeigt wird – ohne Dreidel, Speisen und Davidstern?
7. **Sonst:** Fehlt etwas Wichtiges, oder sollte etwas weg?
