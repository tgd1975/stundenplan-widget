# Sammelwidget

Das Widget zeigt mehrere Bereiche an einem Platz. Du wählst, ob sie als Liste untereinander
stehen oder als Reiter zum Umschalten. Welche Bereiche es hat, wählst du ebenfalls selbst.

## Das Widget

<div class="sw-widget" markdown>
<div class="sw-bild" markdown>
![Sammelwidget als Liste: Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten und Mitteilungen untereinander, je mit Überschrift](../assets/bilder/android-sammelwidget-standard-hell.png#only-light){ .sw-ausblenden }
![Sammelwidget als Liste: Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten und Mitteilungen untereinander, je mit Überschrift](../assets/bilder/android-sammelwidget-standard-dunkel.png#only-dark){ .sw-ausblenden }
</div>
<div class="sw-erklaerung" markdown>

**Was du siehst,** von oben nach unten:

1. **Kopf:** „Heute“ und das Datum von heute. Gibt es nur ein Kind,
   steht statt „Heute“ der Vorname des Kindes.
2. **Name des Kindes,** wenn es mehrere gibt. Mit ◀ ▶ wechselst du das Kind. „1/2“ heißt: das
   erste von zwei.
3. **Abschnitte:** die Bereiche, die du gewählt hast, in fester Reihenfolge: Stundenplan,
   Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten und Mitteilungen. Jeder Abschnitt hat
   eine blaue Überschrift. Der Stundenplan steht vollständig da. Von jedem anderen Bereich siehst
   du höchstens drei Einträge. Gibt es mehr, steht darunter zum Beispiel „+ 2 weitere“.
4. **Stand:** unten rechts steht, wann zuletzt geladen wurde.

Die Einträge sehen aus wie im eigenen Widget des Bereichs. Hat ein Bereich nichts zu zeigen, steht
unter seiner Überschrift ein kurzer Hinweis, zum Beispiel „Keine Tests in den nächsten Wochen.“
Das Bild zeigt nur den oberen Teil. Auf deinem Gerät folgen die übrigen Abschnitte darunter.

</div>
</div>

## Farben und Zeichen

<div class="sw-zeichen" markdown>

| Im Widget | Bedeutung | Wann du es siehst |
|---|---|---|
| ![Die Reiter; „Plan“ ist farbig unterlegt](../assets/bilder/android-sammelwidget_reiterleiste-standard-hell.png#only-light) ![Die Reiter; „Plan“ ist farbig unterlegt](../assets/bilder/android-sammelwidget_reiterleiste-standard-dunkel.png#only-dark) | **Offener Reiter:** hervorgehoben. Diesen Bereich siehst du gerade. | Nur bei der Darstellung Reiter. |

</div>

Alle anderen Farben und Zeichen sind dieselben wie im eigenen Widget des Bereichs:
[Stundenplan](stundenplan.md), [Hausübungen](hausuebungen.md), [Tests](tests.md),
[Klassenbucheinträge](klassenbuch.md), [Abwesenheiten](abwesenheiten.md),
[Mitteilungen](mitteilungen.md).

## Was wann zu sehen ist

- Als Liste stehen die Bereiche untereinander, in der Reihenfolge Stundenplan, Hausübungen,
  Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen. Die Reihenfolge änderst du nicht.
- Die Überschrift des Stundenplans nennt den Tag, den du siehst, zum Beispiel „Stundenplan –
  Heute (Mo, 09.11.)“.
- Als Reiter ist am Anfang der erste gewählte Bereich offen. Tippst du auf einen anderen Reiter,
  siehst du dessen Inhalt. Das Widget merkt sich den zuletzt gewählten Reiter.
- Die Mitteilungen sind die des Zugangs, zu dem das gezeigte Kind gehört.
- Was in einem Bereich wann erscheint, steht auf der Seite seines Widgets.

## Einstellungen

- **Kind:** ein bestimmtes Kind oder alle zum Wechseln. Wie du das einstellst, steht unter
  [Bedienung](bedienung.md).
- **Darstellung:** **Liste** oder **Reiter**. Am Anfang ist **Liste** gewählt. Jedes Sammelwidget hat
  seine eigene Darstellung. Die Reiter siehst du unten.
- **Bereiche:** welche Bereiche das Widget hat, mindestens einer. Am Anfang sind alle sechs
  gewählt. Mit „Klassenbucheinträge“, „Abwesenheiten“ und „Mitteilungen“ wird es zum Widget für
  alles, was die Schule mitteilt. Ein zweites Sammelwidget kann „Stundenplan“, „Hausübungen“ und
  „Tests“ zeigen.
- **Kompakt** und **Überfällige Hausübungen zeigen (bis 7 Tage):** Beide gelten auch hier, für den
  Stundenplan und für die Hausübungen im Sammelwidget.

### Darstellung Reiter

<div class="sw-widget" markdown>
<div class="sw-bild" markdown>
![Sammelwidget mit den Reitern Plan, HÜ, Tests, Einträge, Abwesend und Mitteilungen; offen ist der Stundenplan](../assets/bilder/android-sammelwidget_reiter-standard-hell.png#only-light)
![Sammelwidget mit den Reitern Plan, HÜ, Tests, Einträge, Abwesend und Mitteilungen; offen ist der Stundenplan](../assets/bilder/android-sammelwidget_reiter-standard-dunkel.png#only-dark)
</div>
<div class="sw-erklaerung" markdown>

Mit der Darstellung **Reiter** zeigt das Widget einen Bereich auf einmal:

1. **Kopf:** wie beim gewählten Bereich, beim Stundenplan zum Beispiel „Heute“.
2. **Name des Kindes,** wie oben.
3. **Reiter:** Plan (Stundenplan), HÜ (Hausübungen), Tests, Einträge (Klassenbucheinträge),
   Abwesend (Abwesenheiten) und Mitteil. (Mitteilungen). Du tippst auf den Bereich, den du sehen
   willst.
4. **Inhalt:** derselbe wie im eigenen Widget des Bereichs.
5. **Stand:** unten rechts.

</div>
</div>

## Je Plattform

=== "iPhone"

    Das Widget kann nicht scrollen. Es zeigt so viele Zeilen, wie hineinpassen, darunter zum
    Beispiel „+ 3 weitere“ für alles, was fehlt. Eine Überschrift steht nie allein am Ende.

=== "Windows und Mac"

    Hat das Widget eine feste Höhe, zeigt es nur ganze Einträge. Eine Überschrift fällt mit ihrem
    ersten Eintrag weg. Darunter steht zum Beispiel „+ 3 weitere“ für alles, was fehlt.

=== "Linux"

    Es gibt keine Reiter. Die gewählten Bereiche stehen immer als Liste untereinander. Die Bereiche
    wählst du im Einstellungsfenster unter **Bereiche** oder mit `--bereiche`.

    Der Kopf zeigt den Vornamen (mit „1/2“) und das Datum, nicht „Heute“. Hat das Widget eine feste
    Höhe, zeigt es wie auf den anderen Plattformen nur ganze Einträge. Eine Überschrift fällt mit
    ihrem Eintrag weg. Am Ende steht eine Zeile wie „+ 3 weitere“ für alles, was fehlt.

    Der Stundenplan hat im Sammelwidget eine Zeile je Stunde: Nummer, Beginn, Fach und Raum. Eine
    Marke steht nur bei einer entfallenen Stunde.
