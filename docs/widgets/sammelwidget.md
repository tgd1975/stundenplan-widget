# Sammelwidget

Das Widget zeigt mehrere Bereiche an einem Platz, mit Reitern zum Umschalten. Welche Bereiche es
hat, wählst du selbst.

## Das Widget

<div class="sw-widget" markdown>
<div class="sw-bild" markdown>
![Sammelwidget mit den Reitern Plan, HÜ, Tests, Einträge, Abwesend und Mitteilungen; offen ist der Stundenplan](../assets/bilder/android-sammelwidget-standard-hell.png#only-light)
![Sammelwidget mit den Reitern Plan, HÜ, Tests, Einträge, Abwesend und Mitteilungen; offen ist der Stundenplan](../assets/bilder/android-sammelwidget-standard-dunkel.png#only-dark)
</div>
<div class="sw-erklaerung" markdown>

**Was du siehst,** von oben nach unten:

1. **Kopf:** wie beim gewählten Bereich, beim Stundenplan zum Beispiel „Heute“.
2. **Name des Kindes,** wenn es mehrere gibt. Mit ◀ ▶ wechselst du das Kind. „1/2“ heißt: das
   erste von zwei.
3. **Reiter:** die Bereiche, die du gewählt hast: Plan (Stundenplan), HÜ (Hausübungen), Tests,
   Einträge (Klassenbucheinträge), Abwesend (Abwesenheiten) und Mitteil. (Mitteilungen). Du tippst
   auf den Bereich, den du sehen willst.
4. **Inhalt:** derselbe wie im eigenen Widget des Bereichs.
5. **Stand:** unten rechts steht, wann zuletzt geladen wurde.

</div>
</div>

## Farben und Zeichen

<div class="sw-zeichen" markdown>

| Im Widget | Bedeutung | Wann du es siehst |
|---|---|---|
| ![Die Reiter; „Plan“ ist farbig unterlegt](../assets/bilder/android-sammelwidget_reiter-standard-hell.png#only-light) ![Die Reiter; „Plan“ ist farbig unterlegt](../assets/bilder/android-sammelwidget_reiter-standard-dunkel.png#only-dark) | **Offener Reiter:** hervorgehoben. Diesen Bereich siehst du gerade. | Immer, außer unter Linux. |

</div>

Alle anderen Farben und Zeichen sind dieselben wie im eigenen Widget des Bereichs:
[Stundenplan](stundenplan.md), [Hausübungen](hausuebungen.md), [Tests](tests.md),
[Klassenbucheinträge](klassenbuch.md), [Abwesenheiten](abwesenheiten.md),
[Mitteilungen](mitteilungen.md).

## Was wann zu sehen ist

- Am Anfang ist der erste gewählte Bereich offen. Tippst du auf einen anderen Reiter, siehst du
  dessen Inhalt. Das Widget merkt sich den zuletzt gewählten Reiter.
- Der Reiter „Mitteil.“ zeigt die Mitteilungen des Zugangs, zu dem das gezeigte Kind gehört.
- Was in einem Bereich wann erscheint, steht auf der Seite seines Widgets.

## Einstellungen

- **Kind:** ein bestimmtes Kind oder alle zum Wechseln. Wie du das einstellst, steht unter
  [Bedienung](bedienung.md).
- **Reiter:** welche Bereiche das Widget hat, mindestens einer. Am Anfang sind alle sechs gewählt.
  Mit „Einträge“, „Abwesend“ und „Mitteil.“ wird es zum Widget für alles, was die Schule
  mitteilt; ein zweites Sammelwidget kann „Plan“, „HÜ“ und „Tests“ zeigen.

## Je Plattform

=== "iPhone"

    Das Widget kann nicht scrollen. Es zeigt so viele Einträge, wie hineinpassen, darunter
    „+ 3 weitere“.

=== "Linux"

    Es gibt keine Reiter. Die gewählten Bereiche stehen untereinander, jeder außer dem
    Stundenplan mit höchstens drei Einträgen. Die Bereiche wählst du im Einstellungsfenster unter
    **Bereiche** oder mit `--bereiche`.
