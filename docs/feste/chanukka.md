# Chanukka im stundenplan-widget – Konzept zur Durchsicht

Stand: 9. Dezember 2026

## Worum es geht

Wir bitten um eine kurze Durchsicht: Wird Chanukka im stundenplan-widget respektvoll und sachlich richtig dargestellt? Rückmeldungen gern als [GitHub-Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) oder direkt an die Projektbetreuung.

stundenplan-widget ist ein kostenloses, quelloffenes Hobbyprojekt. Es zeigt Schulkindern und Eltern auf Computer und Handy den Stundenplan, Hausübungen und Tests aus dem Schulsystem WebUntis. Auf Wunsch passen sich Farben und ein kleines Schmuckbild an ein gewähltes Fest und an Geburtstage an.

Was für alle Feste gilt – eine Familie wählt höchstens eines, nur Farben und Bilder, Geburtstag sowie Silvester und Neujahr gehen vor –, steht in den [allgemeinen Regeln](fest.md).

## Was angezeigt wird

Während Chanukka zeigt das Widget oben rechts einen Leuchter mit den Lichtern des Abends. Text gibt es keinen. Am Vormittag des 6. Dezember 2026 sind es zum Beispiel 2 Lichter, ab 16 Uhr 3.

| Element | Umsetzung |
| --- | --- |
| Zeitraum | ab 16:00 Uhr an dem Abend, mit dem der 25. Kislew beginnt (der jüdische Tag beginnt am Abend; im bürgerlichen Kalender ist das der Tag davor), bis zum Ende des achten Tages (24 Uhr) |
| Zahl der Lichter | Zahl der Abende, an denen bisher gezündet wurde; ab 16:00 Uhr zählt der heutige Abend mit; höchstens 8 |
| Bild | Chanukkia mit acht Haltern und erhöhtem Schamasch in der Mitte. An Abend n stecken n Kerzen in den rechten Haltern, alle brennen; die übrigen Halter bleiben leer. Der Schamasch brennt immer. |
| Farben | dunkles Design: Hintergrund Nachtblau, Akzent Hellblau; helles Design: Hintergrund fast Weiß, Akzent Blau. Kerzen hellblau, Leuchter gold. Die Schriftfarben bleiben unverändert, damit alles lesbar bleibt. |

Die Abbildungen am Ende dieses Abschnitts zeigen den Leuchter für alle acht Abende und ein Widget, wie es während Chanukka aussieht: je ein Bild der Linux-Fassung und der Android-Fassung, im dunklen und im hellen Design (mit erfundenen Testdaten). Die Android-Bilder zeigen auch den getönten Hintergrund, den Linux nicht ändert.

![Chanukkia für den 1. bis 8. Abend](bilder/chanukka-leuchter.png)

Der Leuchter für den 1. bis 8. Abend: an Abend n stecken n Kerzen in den rechten Haltern, der Schamasch steht erhöht in der Mitte.

![Stundenplan-Widget im dunklen Design am 7. Dezember 2026 um 17 Uhr mit vier Lichtern](bilder/widget-chanukka.png)

Stundenplan-Widget (Linux-Fassung) im dunklen Design am 7. Dezember 2026 um 17 Uhr: vier Lichter. Unter Linux kommt der Leuchter dazu, der Hintergrund bleibt; unter Windows, Android und auf dem iPhone ist zusätzlich der Hintergrund getönt (siehe die Android-Bilder unten).

![Stundenplan-Widget im hellen Design am 7. Dezember 2026 um 17 Uhr mit vier Lichtern](bilder/widget-chanukka-hell.png)

Dasselbe Widget (Linux-Fassung) im hellen Design, ebenfalls am 7. Dezember 2026 um 17 Uhr: vier Lichter.

![Stundenplan-Widget (Android) im dunklen Design am 7. Dezember 2026 vormittags mit drei Lichtern](bilder/widget-chanukka-android-dunkel.png)

Stundenplan-Widget (Android) im dunklen Design am 7. Dezember 2026, „Stand 09:42“, also vor 16 Uhr: drei Lichter. Hintergrund Nachtblau, Trennlinie und Akzent Hellblau.

![Stundenplan-Widget (Android) im hellen Design am 7. Dezember 2026 vormittags mit drei Lichtern](bilder/widget-chanukka-android-hell.png)

Dasselbe Widget (Android) im hellen Design, ebenfalls am 7. Dezember 2026, „Stand 09:42“: drei Lichter. Hintergrund fast Weiß mit bläulichem Ton, Akzent Blau. Die Bilder der beiden Plattformen zeigen verschiedene Uhrzeiten (Linux 17 Uhr, Android vormittags), darum 4 und 3 Lichter.

## Wie das Datum bestimmt wird

Das Datum wird nach dem jüdischen Kalender exakt berechnet: Chanukka beginnt am 25. Kislew. Der jüdische Tag beginnt schon am Abend davor; der Abend, mit dem der 25. Kislew beginnt, ist also der Abend des ersten Lichts. Im bürgerlichen Kalender ist das der Tag davor, so nennt ihn auch die Tabelle. Die Berechnung folgt dem Standardverfahren aus Dershowitz/Reingold, „Calendrical Calculations“. Gegen die bekannten Termine 2023 bis 2030 geprüft, stimmt sie in allen Fällen.

| Jahr | erstes Licht (Abend) | letzter Tag |
| --- | --- | --- |
| 2026 | Fr, 4. Dezember | Sa, 12. Dezember |
| 2027 | Fr, 24. Dezember | Sa, 1. Jänner 2028 |
| 2028 | Di, 12. Dezember | Mi, 20. Dezember |
| 2029 | Sa, 1. Dezember | So, 9. Dezember |
| 2030 | Fr, 20. Dezember | Sa, 28. Dezember |

Der Wechsel auf das nächste Licht um 16:00 Uhr ist eine feste Vereinfachung; wann es am Wohnort dunkel wird, spielt keine Rolle.

**Fällt das Ende auf den Jahreswechsel,** gehen Silvester und Neujahr vor (Regel 6 in den [allgemeinen Regeln](fest.md)). Das nächste Mal ist das 2027 der Fall, danach 2035/36 (und in späteren Jahren wieder). 2027 endet Chanukka am 1. Jänner 2028: Am 31. Dezember 2027 und am 1. Jänner 2028 steht das Feuerwerk, der Leuchter kommt in diesem Jahr nur bis zum 7. Licht, das 8. erscheint nicht. Bei 2035/36 fehlt der 7er, und der Leuchter mit dem 8. Licht steht erst am 2. Jänner 2036 wieder da. Dazu die Frage 5 unten.

## Bewusste Entscheidungen

- **Ein eigenes Fest, kein „jüdisches Weihnachten“.** Chanukka ist eine eigene Wahl neben Weihnachten, mit eigenen Farben und eigenen Bildern.
- **Nur die Chanukkia.** Der Leuchter ist das zentrale Bild des Festes und zugleich sein Kern, das Anzünden der Lichter; er zeigt jeden Abend ein Licht mehr. Dreidel und Speisen (Sufganiot, Latkes) sind Bräuche und bekommen kein eigenes Bild, damit die Zahl der Lichter sichtbar bleibt. Der Davidstern bleibt außen vor – so wie das Kreuz bei Weihnachten. Keine Tannen- oder Weihnachtsmotive.
- **Der achte Tag gilt bis 24 Uhr.** Am achten Tag steht der Leuchter mit 8 Lichtern bis Mitternacht, obwohl an diesem Abend nicht mehr gezündet wird. Das ist eine bewusste Vereinfachung: Ein Bild gilt bis Mitternacht wie bei allen Festen ([Regel 8](fest.md)); nur das nächste Licht kommt schon um 16 Uhr dazu. Dazu die Frage 1.
- **Der Leuchter zählt mit.** Die Zahl der Lichter folgt den Abenden, weil das Anzünden der Kern des Festes ist.
- **Keine Zündzeiten, Segenssprüche oder Erinnerungen.** Dafür fehlen Ortsangaben, und das Widget soll nichts vorschreiben.
- **Kein Text.** Kein Gruß und keine Zählung in Worten – die Zahl der Lichter zeigt der Leuchter. In den Einstellungen heißt das Fest „Chanukka“.
- **Kerzenfarbe Hellblau.** Als Bezug auf die oft verwendeten Farben Blau und Weiß.

## Fragen an die Prüferinnen und Prüfer

Antworten bitte mit der Nummer der jeweiligen Frage.

1. **16-Uhr-Regel und Ende:** Ist ein fester Wechsel um 16 Uhr als Näherung in Ordnung? Und ist es in Ordnung, dass der Leuchter mit 8 Lichtern am achten Tag bis 24 Uhr steht, obwohl an diesem Abend nicht mehr gezündet wird?
2. **Bild:** Stimmen Anordnung und Aussehen – Kerzen von rechts beginnend, Schamasch erhöht in der Mitte, leere Halter für noch nicht gezündete Lichter? Wirkt etwas unpassend?
3. **Farben:** Passen Nachtblau, Hellblau und Gold, oder wären andere Farben stimmiger? Die Farben des Fests sind auf den Android-Bildern zu sehen.
4. **Symbole:** Passt es, dass nur der Leuchter gezeigt wird – ohne Dreidel, Speisen und Davidstern?
5. **Jahreswechsel:** Silvester und Neujahr gehen vor dem Fest. In manchen Jahren fällt das Ende von Chanukka darauf (2027: Das 8. Licht erscheint gar nicht, am 31. Dezember und 1. Jänner steht das Feuerwerk). Stört das, oder wäre eine andere Regel stimmiger?
6. **Sonst:** Fehlt etwas Wichtiges, oder sollte etwas weg?
