# Jahreszeiten & Feste

Neben dem Standard-Design gibt es **Jahreszeiten & Feste**: Akzentfarbe, Hintergrundton und ein
kleines Schmuckbild wechseln mit der Jahreszeit, mit Festen und an Geburtstagen.

![Schmuckbilder](../assets/bilder/schmuck.png)

![Geburtstag und Chanukka unter Linux](../assets/bilder/linux-feste.png)

![Chanukka auf Android](../assets/bilder/android-feste.png#only-light)
![Chanukka auf Android](../assets/bilder/android-feste-dunkel.png#only-dark)

## Einschalten

- **Windows:** Zugänge & Einstellungen → Design
- **Android:** App **Stundenplan** öffnen → Abschnitt **Design**; Geburtstage beim jeweiligen Kind (Kind antippen)
- **iPhone:** App **Stundenplan** öffnen → Abschnitt **Design**; Geburtstage unter **Kinder** (Kind antippen)
- **Linux:** `stundenplan.py setup` → *d) Design, Feste, Geburtstage*

## Jahreszeiten

Winter (Dez–Feb) ❄ · Frühling (Mär–Mai) · Sommer (Jun–Aug) · Herbst (Sep–Nov)

## Feste

Du wählst höchstens ein Fest – voreingestellt ist keines.

| Fest | Zeitraum | Gruß |
|---|---|---|
| **Weihnachten** | 1. Advent bis 6. Januar | „2. Advent“, „Frohe Weihnachten!“; im Advent ein Adventkranz, an dem jede Woche eine Kerze mehr brennt, ab dem 24. Dezember der Tannenbaum |
| **Chanukka** | acht Tage im Dezember (nach dem jüdischen Kalender) | „Chag Chanukka sameach – 3. Licht“; der Leuchter zeigt die Lichter des Abends, ab 16 Uhr kommt das nächste dazu |
| **Ramadan und Zuckerfest** | der Fastenmonat (nach dem islamischen Kalender) und die drei Tage danach | „Ramadan Mubarak“, dann „Eid Mubarak – schönes Zuckerfest!“ |

Chanukka, Ramadan und Zuckerfest folgen Mondkalendern und wandern durchs Jahr – die Termine
werden berechnet. **Ramadan und Zuckerfest** beginnen mit der Sichtung der Mondsichel; je nach
Land und Gemeinde kann das um einen Tag abweichen. Dafür gibt es die Einstellung
**Verschiebung (±2 Tage)**.

## Neujahr

Am 1. und 2. Januar zeigt jedes Widget ein Feuerwerk und „Frohes neues Jahr!“ – egal, welches Fest
gewählt ist, und auch ohne Fest.

## Geburtstage

Pro Kind lässt sich der Geburtstag eintragen: `14.03.` oder mit Jahr `14.03.2015` (dann steht
das Alter im Glückwunsch). Am Geburtstag zeigt das Widget dieses Kindes Ballons und
„Alles Gute zum 12. Geburtstag, Mia!“ – die Übersicht, wenn eines der Kinder Geburtstag hat.

## Was gewinnt, wenn mehreres zusammenfällt?

Geburtstag → Neujahr → gewähltes Fest → Jahreszeit. Hat ein Kind Geburtstag, zeigt sein Widget an diesem
Tag den Glückwunsch statt des Fests.

!!! note "Linux"
    Conky kann die Hintergrundfarbe nicht während des Betriebs ändern – unter Linux wechseln
    Schmuckbild, Grußzeile und Akzentfarbe.
