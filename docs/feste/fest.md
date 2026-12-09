# Feste im stundenplan-widget – allgemeine Regeln

Stand: 9. Dezember 2026

## Worum es geht

Jahreszeiten, Feste und besondere Tage passen Farben und ein kleines Bild oben rechts im Widget an. Dieses Konzept hält die Regeln fest, die für alle Feste
gleich gelten. Was ein einzelnes Fest zeigt – Zeitraum, Bilder, Farben, Termine –, steht in seinem
eigenen Konzept: [Weihnachten](weihnachten.md), [Chanukka](chanukka.md),
[Ramadan und Zuckerfest](ramadan-zuckerfest.md). Weicht ein Fest-Konzept von diesen Regeln ab, gelten
die Regeln hier.

## Die Regeln

1. **Freiwillig.** Eine Familie wählt höchstens ein Fest; voreingestellt ist keines. Die Wahl ist
   unabhängig vom Design. Geburtstage (sobald eingetragen) sowie Silvester und Neujahr erscheinen immer.
2. **Kein Text – nur Farben und Bilder.** Kein Gruß, kein Name des Fests, keine Zahl, kein Vers. Was
   ein Tag bedeutet, zeigt das Bild: die Kerzen am Adventkranz, die Lichter am Leuchter.
3. **Viele Bilder sind erwünscht.** Ein Fest darf viele verschiedene Bilder haben, auch jeden Tag ein
   anderes. Das macht Kindern Freude und ersetzt den Text.
4. **Brauchtum ja, Glaubenszeichen nein.** Bilder zeigen, was Familien zu Hause tun und schmücken.
   Zeichen des Glaubens, heilige Orte und heilige Texte dienen nicht als Schmuck.
5. **Nichts, was Ort oder Gemeinde braucht.** Keine Gebets-, Fasten- oder Zündzeiten und keine
   Erinnerungen. Das Widget schreibt nichts vor.
6. **Feste Reihenfolge.** Geburtstag vor Silvester und Neujahr, vor dem gewählten Fest, vor dem
   gewählten Design (Standard, Farbvorlage oder Jahreszeiten). An einem Tag gilt genau ein Design.
7. **Lesbar bleiben.** Ein Design ändert nur den Hintergrund und die Akzentfarbe. Die Schriftfarben
   bleiben; jeder Akzent hat im hellen und im dunklen Design mindestens 4,5:1 Kontrast zu seinem
   Hintergrund.
8. **Tageswechsel um Mitternacht.** Ein Bild gilt von 0 bis 24 Uhr, ohne Ausnahme. Auch wenn ein
   Fest am Abend gefeiert wird (Heiliger Abend, Chanukka), steht sein Bild schon ab 0 Uhr.
9. **Termine werden berechnet.** Wo Gemeinden abweichen (Ramadan und Zuckerfest), lässt sich der
   Termin um bis zu zwei Tage verschieben.
10. **Überall gleich.** Linux, Windows, Android, iPhone und Mac folgen denselben Regeln; die Referenz
    ist `linux/feste.py`.

## Was gilt wann

| Rang | Was | Wann | Für wen | Bild |
| --- | --- | --- | --- | --- |
| 1 | Geburtstag | am Geburtstag des angezeigten Kindes (29. Februar: in anderen Jahren am 28.) | alle, die einen Geburtstag eingetragen haben | Ballons |
| 2 | Silvester und Neujahr | 31. Dezember und 1. Jänner | alle | Feuerwerk |
| 3 | das gewählte Fest | siehe Konzept des Fests | wer es gewählt hat | je nach Fest und Tag |
| 4 | gewähltes Design | sonst | alle | nur bei Jahreszeiten: Schneeflocke, Blume, Sonne, Laub |

Der höhere Rang verdrängt den niedrigeren für den ganzen Tag. Das hat Folgen für die Feste:

- **Weihnachten:** Am 31. Dezember und 1. Jänner steht das Feuerwerk statt des Christbaums; ab dem 2. Jänner gilt wieder das gewählte Fest.
  Krippe (24. Dezember), Engel (26. Dezember) und Stern (6. Jänner) sind davon nicht berührt.
- **Chanukka:** Selten fällt das Ende auf den Jahreswechsel, das nächste Mal 2027/28 und dann 2035/36
  (danach wieder in späteren Jahren). Am 31. Dezember 2027 und 1. Jänner 2028
  sowie am 31. Dezember 2035 und 1. Jänner 2036 steht das Feuerwerk statt des Leuchters mit den
  letzten Lichtern; am 2. Jänner 2036 steht der Leuchter mit dem 8. Licht wieder da. 2027 erreicht
  der Leuchter so nur das 7. Licht, 2035/36 nur das 6. und dann wieder das 8.
- **Ramadan:** An den Jahreswechseln 2030/31, 2031/32 und 2032/33 steht am 31. Dezember und
  1. Jänner das Feuerwerk statt des Ramadan-Bilds.

![Stundenplan-Widget am 1. Jänner 2027 mit Feuerwerk](bilder/widget-neujahr.png)

Stundenplan-Widget (Linux-Fassung) am 1. Jänner 2027 – Neujahr, hier ohne gewähltes Fest. Das Widget zeigt schon den nächsten Schultag, den 7. Jänner. Unter Windows, Android und auf dem iPhone ist zusätzlich der Hintergrund getönt.

## Symbole

| Fest | Bilder heute | Möglich, noch nicht gezeichnet | Bleibt draußen |
| --- | --- | --- | --- |
| Weihnachten | Adventkranz mit ein bis vier brennenden Kerzen am Adventsonntag, Nikolausstiefel, im Advent täglich wechselnd Tanne, Schneemann, Geschenk, Glocke, Kerze, Vanillekipferl, Strohstern, Christbaumkugel, Schlitten, Bratapfel, Fäustlinge; Krippe, Christbaum, Engel, Stern | – | Kreuz, Bibelverse |
| Chanukka | Chanukkia mit ein bis acht Lichtern | – | Davidstern, Segenssprüche; Dreidel und Speisen bewusst nicht, damit der Leuchter zählt |
| Ramadan und Zuckerfest | Im Ramadan täglich wechselnd Mondsichel mit Stern und Laterne, Laterne, Datteln, Ramadankalender, Lichterkette, Kekse, Fenster mit Mond, Ramazan-Pide, Vollmond, Tee, Suppe, Kaffee, drei Laternen, Papiersterne, Lokum; am Zuckerfest festliche Mondsichel, Zuckerl und Baklava, Geschenk | – | Moschee, Kaaba, arabische Schrift, Koranverse |
