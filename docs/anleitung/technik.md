# Technischer Hintergrund

Hier steht, wie die Widgets an deine Daten kommen und was dahintersteckt.

## Kurz gesagt

- **Die Widgets holen nur die Daten.** Sie melden sich mit deinem WebUntis-Zugang an und fragen
  dieselben Daten ab wie die WebUntis-Seite. Ihr Aussehen bringen sie selbst mit.
- **Sie sehen nur, was du siehst.** Was deine Schule für dein Konto sperrt, bleibt auch im Widget
  gesperrt.
- **Sie lesen nur.** Die Widgets ändern nichts in WebUntis.
- **Kein Server steht dazwischen.** Dein Gerät redet direkt mit dem WebUntis-Server deiner Schule.
- **Es ist nicht von Untis.** stundenplan-widget ist ein eigenes Projekt, und sein Code ist offen.

## Wie die Widgets an die Daten kommen

Öffnest du WebUntis im Browser, holt er zweierlei vom Server. Das eine ist die Darstellung, also
Knöpfe, Farben und Menüs. Das andere sind die Daten: Stundenplan, Hausübungen,
Klassenbucheinträge. Die Daten kommen als reine Liste, ohne Aussehen.

Die Widgets holen nur die Daten. Sie melden sich an wie du und fragen dieselben Listen ab. Ihr
Aussehen bringen sie selbst mit, passend für den Startbildschirm.

Das Bild zeigt es: Zum Browser führen zwei Pfeile, zum Widget nur der für die Daten.

![Der Browser holt vom WebUntis-Server Darstellung und Daten, das Widget nur die Daten](../assets/bilder/technik-abruf-hell.svg#only-light){ .sw-breit width="480" }
![Der Browser holt vom WebUntis-Server Darstellung und Daten, das Widget nur die Daten](../assets/bilder/technik-abruf-dunkel.svg#only-dark){ .sw-breit width="480" }
![Der Browser holt vom WebUntis-Server Darstellung und Daten, das Widget nur die Daten](../assets/bilder/technik-abruf-schmal-hell.svg#only-light){ .sw-schmal width="330" }
![Der Browser holt vom WebUntis-Server Darstellung und Daten, das Widget nur die Daten](../assets/bilder/technik-abruf-schmal-dunkel.svg#only-dark){ .sw-schmal width="330" }

Das läuft so ab:

1. Das Widget meldet sich mit Benutzername und Passwort an, so wie du im Browser.
2. Solange es angemeldet ist, fragt es die Bereiche ab, einen nach dem anderen.
3. Es merkt sich die Antworten auf deinem Gerät und zeigt sie an.
4. Nach einer Weile fragt es wieder.

## Was das für dich heißt

- **Deine Schule bestimmt, was du siehst.** Gibt sie einen Bereich für dein Konto nicht frei,
  zeigt das Widget dort einen Hinweis. Die anderen Bereiche gehen weiter.
- **Die Widgets fragen nicht öfter als nötig.** Alle 30 Minuten ein Durchgang, wenn du nichts
  änderst – etwa so, als würdest du die WebUntis-Seite zweimal pro Stunde öffnen. Die Zeit kannst
  du ändern. Die Werte stehen unter [Wie aktuell sind die Daten?](../widgets/bedienung.md#wie-aktuell-sind-die-daten).
- **Ohne Internet zeigen sie die letzten Daten.** Unten im Widget steht, wann das Laden zuletzt
  geklappt hat.

stundenplan-widget ist ein eigenes Projekt und nicht von Untis. Untis und
WebUntis sind Marken der Untis GmbH. Der Code ist Open Source unter der
[MIT-Lizenz](https://github.com/tgd1975/stundenplan-widget/blob/main/LICENSE). Du nutzt die Widgets
auf eigene Verantwortung. Das Projekt übernimmt keine Gewähr und keine Haftung.

## Ein Verhalten auf fünf Plattformen

Jede Plattform hat ihr eigenes Programm in der Sprache, die dort üblich ist. Alle folgen denselben
Regeln. Sie sollen gleich aussehen und dasselbe zeigen.

| Plattform | Gebaut mit | Das Widget ist |
| --- | --- | --- |
| Linux | Python und Conky | ein Fenster auf dem Schreibtisch |
| Android | Kotlin | ein Widget am Startbildschirm |
| iPhone und iPad | Swift (WidgetKit) | ein Widget am Startbildschirm |
| Mac | Swift, mit demselben Kern wie das iPhone | Fenster auf dem Schreibtisch, gesteuert über die Menüleiste |
| Windows | C# | ein Fenster auf dem Schreibtisch |

Keine Plattform braucht Zusatzbibliotheken von anderen. Jede Zeile Code, die mit deinem Passwort
oder deinen Daten zu tun hat, steht also im Projekt selbst.

## Sicherheit

Dein Passwort liegt nur im geschützten Speicher deines Systems, und jede Verbindung ist
verschlüsselt. Diese Regeln lassen sich nicht abschalten. Was genau wo liegt, steht unter
[Datenschutz](datenschutz.md).

## Selbst nachsehen

Der ganze Code steht auf [GitHub](https://github.com/tgd1975/stundenplan-widget). Dort steht auch
die Entwickler-Doku mit allen Abrufen und Regeln.
