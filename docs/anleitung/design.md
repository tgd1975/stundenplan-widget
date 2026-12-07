# Jahreszeiten & Feste

Neben dem Standard-Design gibt es **Jahreszeiten & Feste**: Akzentfarbe, Hintergrundton und ein
kleines Schmuckbild wechseln mit der Jahreszeit, mit Festen und an Geburtstagen.

![Schmuckbilder](../assets/bilder/schmuck.png)

![Geburtstag und Chanukka unter Linux](../assets/bilder/linux-feste.png)

![Chanukka auf Android](../assets/bilder/android-feste.png#only-light)
![Chanukka auf Android](../assets/bilder/android-feste-dunkel.png#only-dark)

## Einschalten

- **Windows:** Zugänge & Einstellungen → Design
- **Mac:** Symbol in der Menüleiste → Zugänge & Einstellungen → **Design**; Geburtstage unter **Kinder**
- **Android:** App **Stundenplan** öffnen → Abschnitt **Design**; Geburtstage beim jeweiligen Kind (Kind antippen)
- **iPhone:** App **Stundenplan** öffnen → Abschnitt **Design**; Geburtstage unter **Kinder** (Kind antippen)
- **Linux:** `stundenplan.py setup` → *d) Design, Feste, Geburtstage*

## Jahreszeiten

Winter (Dez–Feb) ❄ · Frühling (Mär–Mai) · Sommer (Jun–Aug) · Herbst (Sep–Nov)

## Feste

Welche Feste erscheinen, wählst du selbst – voreingestellt ist keines.

| Fest | Zeitraum | Gruß |
|---|---|---|
| **Weihnachten** | 1. Advent bis 6. Januar | „2. Advent“, „Frohe Weihnachten!“, „Frohes neues Jahr!“ |
| **Chanukka** | acht Tage im Dezember (nach dem jüdischen Kalender) | „Chag Chanukka sameach – 3. Licht“; der Leuchter zeigt die Lichter des Abends, ab 16 Uhr kommt das nächste dazu |
| **Ramadan** | der Fastenmonat (nach dem islamischen Kalender) | „Ramadan Mubarak“ |
| **Zuckerfest** | die drei Tage nach dem Ramadan | „Eid Mubarak – schönes Zuckerfest!“ |

Chanukka, Ramadan und Zuckerfest folgen Mondkalendern und wandern durchs Jahr – die Termine
werden berechnet. **Ramadan und Zuckerfest** beginnen mit der Sichtung der Mondsichel; je nach
Land und Gemeinde kann das um einen Tag abweichen. Dafür gibt es die Einstellung
**Verschiebung (±2 Tage)**.

## Geburtstage

Pro Kind lässt sich der Geburtstag eintragen: `14.03.` oder mit Jahr `14.03.2015` (dann steht
das Alter im Glückwunsch). Am Geburtstag zeigt das Widget dieses Kindes Ballons und
„Alles Gute zum 12. Geburtstag, Mia!“ – die Übersicht, wenn eines der Kinder Geburtstag hat.

## Was gewinnt, wenn mehreres zusammenfällt?

Geburtstag → Zuckerfest → Weihnachtstage (24.–26.12.) → Chanukka → Ramadan → Adventszeit → Jahreszeit.

Beispiel 2027: Chanukka beginnt am Abend des 24. Dezember. Vom 24. bis 26. zeigt das Widget
Weihnachten, danach bis 1. Januar Chanukka.

!!! note "Linux"
    Conky kann die Hintergrundfarbe nicht während des Betriebs ändern – unter Linux wechseln
    Schmuckbild, Grußzeile und Akzentfarbe.
