# Ramadan und Zuckerfest im stundenplan-widget – Konzept zur Durchsicht

Stand: 7. Dezember 2026

## Worum es geht

Wir bitten um eine kurze Durchsicht: Werden Ramadan und Zuckerfest im stundenplan-widget respektvoll und sachlich richtig dargestellt? Rückmeldungen gern als [GitHub-Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) oder direkt an die Projektbetreuung.

stundenplan-widget ist ein kostenloses, quelloffenes Hobbyprojekt. Es zeigt Schulkindern und Eltern auf Computer und Handy den Stundenplan, Hausübungen und Tests aus dem Schulsystem WebUntis. Ein optionales Design „Jahreszeiten & Feste“ passt Farben und ein kleines Schmuckbild an Jahreszeit, Feste und Geburtstage an.

Welche Feste erscheinen, wählt jede Familie selbst; voreingestellt ist keines. Ramadan und Zuckerfest sind zwei getrennte Schalter – eine Familie kann also zum Beispiel nur das Zuckerfest anzeigen lassen. Zur Auswahl stehen Weihnachten, Chanukka, Ramadan und Zuckerfest.

Dargestellt werden nur ein Gruß, ein Bild und eine Farbstimmung – keine religiösen Texte, keine Gebets- oder Fastenzeiten, keine Erinnerungen.

## Ramadan

Während des Ramadan zeigt das Widget oben rechts eine Mondsichel mit Laterne und unter der Überschrift „Ramadan Mubarak“. Die Gestaltung ist bewusst ruhig, weil der Ramadan ein Fastenmonat ist.

| Element | Umsetzung |
| --- | --- |
| Zeitraum | vom 1. Ramadan bis zum letzten Ramadan-Tag, jeweils ganztägig ab 0 Uhr |
| Gruß | „Ramadan Mubarak“, unter der Überschrift in der Akzentfarbe |
| Bild | goldene Mondsichel mit kleinem Stern, daneben eine hängende Laterne (Fanous) mit warmem Licht |
| Farben | dunkles Design: Hintergrund Nachtindigo, Akzent Gold; helles Design: Hintergrund warmes Weiß, Akzent Ocker. Die Schriftfarben bleiben unverändert, damit alles lesbar bleibt. |

Die Abbildungen am Ende dieses Dokuments zeigen die Bilder für Ramadan und Zuckerfest sowie Widgets, wie sie an diesen Tagen aussehen (mit erfundenen Testdaten).

## Zuckerfest

An den drei Tagen nach dem Ramadan zeigt das Widget eine festliche Mondsichel und den Gruß „Eid Mubarak – schönes Zuckerfest!“.

| Element | Umsetzung |
| --- | --- |
| Zeitraum | 1. bis 3. Schawwal, jeweils ganztägig ab 0 Uhr |
| Gruß | „Eid Mubarak – schönes Zuckerfest!“ |
| Bild | große goldene Mondsichel mit Stern, dazu kleine violette Funkelsterne |
| Farben | dunkles Design: Hintergrund tiefes Violett, Akzent Gold; helles Design: Hintergrund zartes Flieder-Weiß, Akzent Violett |
| Bezeichnung in den Einstellungen | „Zuckerfest (Eid al-Fitr)“ |

„Zuckerfest“ ist die im Deutschen verbreitete Bezeichnung, angelehnt an das türkische Şeker Bayramı. Ebenfalls gebräuchlich sind Ramadanfest, Ramazan Bayramı und Eid al-Fitr.

## Wie die Daten bestimmt werden

Die Termine werden mit dem arithmetischen islamischen Kalender berechnet; jede Familie kann sie um bis zu zwei Tage verschieben. Der tatsächliche Beginn hängt von der Sichtung bzw. Berechnung der Mondsichel ab und unterscheidet sich je nach Land und Gemeinde oft um einen Tag.

Verglichen mit den 2024 bis 2026 tatsächlich gefeierten Terminen lag die Berechnung höchstens einen Tag daneben. Die Verschiebung (Einstellung „−2 bis +2 Tage“) gilt für Ramadan und Zuckerfest gemeinsam.

| Jahr | Ramadan (berechnet) | Zuckerfest (berechnet) |
| --- | --- | --- |
| 2027 | Mo, 8. Februar – Di, 9. März | Mi, 10. – Fr, 12. März |
| 2028 | Fr, 28. Januar – Sa, 26. Februar | So, 27. – Di, 29. Februar |
| 2029 | Di, 16. Januar – Mi, 14. Februar | Do, 15. – Sa, 17. Februar |
| 2030 | So, 6. Januar – Mo, 4. Februar | Di, 5. – Do, 7. Februar |
| 2030/31 | Do, 26. Dezember 2030 – Fr, 24. Januar 2031 | Sa, 25. – Mo, 27. Januar 2031 |
| 2031/32 | Mo, 15. Dezember 2031 – Di, 13. Januar 2032 | Mi, 14. – Fr, 16. Januar 2032 |

2030 beginnt der Ramadan zweimal im selben Kalenderjahr, im Januar und im Dezember. Ab 2030 fällt er in die Advents- und Weihnachtszeit.

## Zusammentreffen mit anderen Festen und Geburtstagen

Treffen mehrere ausgewählte Anlässe auf einen Tag, zeigt das Widget nur einen – den ersten dieser Liste:

1. Geburtstag des angezeigten Kindes
2. Zuckerfest (1.–3. Schawwal)
3. Weihnachtstage (24.–26. Dezember)
4. Chanukka
5. Ramadan
6. Adventszeit und Zeit bis 6. Januar
7. Jahreszeit

Die Liste gilt nur für Feste, die eine Familie ausgewählt hat. Das Zuckerfest steht weit oben, weil es nur drei Tage dauert. Der Ramadan verdrängt die Adventszeit, nicht aber die drei Weihnachtstage oder Chanukka.

Beispiel Dezember 2030, wenn alle Feste ausgewählt sind: Ab 20. Dezember Chanukka, 24. bis 26. Dezember Weihnachten, 27. und 28. Dezember wieder Chanukka, ab 29. Dezember Ramadan. Ist nur Ramadan ausgewählt, erscheint er an allen Tagen ab dem 26. Dezember.

## Bewusste Entscheidungen

- **Zwei getrennte Schalter.** Ramadan und Zuckerfest lassen sich einzeln auswählen.
- **Ruhiger Ramadan, festliches Zuckerfest.** Der Fastenmonat bekommt eine zurückhaltende Gestaltung, das Fest eine fröhlichere.
- **Nur allgemein verbreitete Symbole.** Mondsichel, Stern und Laterne – keine Moschee, keine Kaaba, keine arabische Schrift oder Koranverse, damit nichts Heiliges als Dekoration dient.
- **Keine Gebets-, Fasten- oder Iftar-Zeiten.** Dafür fehlen Ortsangaben und die Wahl einer Berechnungsmethode.
- **Tageswechsel um Mitternacht.** Islamische Tage beginnen mit dem Sonnenuntergang. Das Widget wechselt der Einfachheit halber um 0 Uhr.
- **Verschiebung statt fester Tabelle.** Unterschiede zwischen Gemeinden gleicht die Einstellung ±2 Tage aus.
- **Opferfest nicht enthalten.** Das Opferfest (Eid al-Adha, Kurban Bayramı) ist bisher nicht vorgesehen.

## Fragen an die Prüferinnen und Prüfer

Antworten bitte mit der Nummer der jeweiligen Frage.

1. **Gruß Ramadan:** „Ramadan Mubarak“, „Ramadan Kareem“ oder ein deutscher Gruß wie „Gesegneten Ramadan“ – was passt am besten?
2. **Gruß und Name Zuckerfest:** Passt „Eid Mubarak – schönes Zuckerfest!“? Ist „Zuckerfest“ als Bezeichnung in Ordnung, oder wäre „Ramadanfest“ bzw. „Bayram“ besser? Wäre eine Auswahl der Sprache sinnvoll, etwa „Bayramınız mübarek olsun“ auf Türkisch?
3. **Bilder:** Sind Mondsichel, Stern und Laterne passend? Wirkt etwas unpassend oder fehlt etwas Wichtiges?
4. **Farben:** Passen Nachtindigo und Gold für den Ramadan sowie Violett und Gold für das Zuckerfest?
5. **Termine:** Reicht die Berechnung mit einer Verschiebung von ±2 Tagen? Nach welchem Kalender richtet sich eure Gemeinde (z. B. Diyanet, örtliche Ankündigung, Saudi-Arabien)? Wäre eine Auswahl nach Kalender besser als eine Verschiebung in Tagen?
6. **Tagesbeginn:** Sollte die Anzeige schon am Vorabend beginnen, also mit dem Sonnenuntergang statt um Mitternacht?
7. **Rangfolge:** Ist die Reihenfolge für Dezember 2030 bis 2032 in Ordnung (Weihnachtstage und Chanukka vor Ramadan, Ramadan vor Adventszeit)?
8. **Wünsche:** Sollte das Opferfest dazukommen? Wären Iftar-Zeiten gewünscht, obwohl dafür der Wohnort nötig ist?
9. **Sonst:** Fehlt etwas Wichtiges, oder sollte etwas weg?

## Abbildungen

![Bilder für Ramadan und Zuckerfest im dunklen und hellen Design](bilder/ramadan-zuckerfest-bilder.png)

Die Bilder für Ramadan (links) und Zuckerfest (rechts), oben im dunklen, unten im hellen Design.

![Stundenplan-Widget am 22. Februar 2027 mit dem Gruß Ramadan Mubarak](bilder/widget-ramadan.png)

Stundenplan-Widget (Linux-Fassung) am 22. Februar 2027 während des Ramadan.

![Stundenplan-Widget am 10. März 2027 mit dem Gruß Eid Mubarak – schönes Zuckerfest](bilder/widget-zuckerfest.png)

Stundenplan-Widget (Linux-Fassung) am 10. März 2027, dem ersten Tag des Zuckerfests. Unter Windows, Android und auf dem iPhone ist zusätzlich der Hintergrund getönt.
