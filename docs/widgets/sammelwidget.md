# Sammelwidget

Das Widget zeigt mehrere Bereiche als Liste untereinander an einem Platz. Welche Bereiche es
hat, wählst du selbst.

## Das Widget

<div class="sw-widget" markdown>
<div class="sw-bild" markdown>
![Sammelwidget als Liste, kompakt: Stundenplan mit einer Zeile je Stunde, darunter Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten und Mitteilungen, je mit Überschrift](../assets/bilder/android-sammelwidget-standard-hell.png#only-light){ .sw-ausblenden }
![Sammelwidget als Liste, kompakt: Stundenplan mit einer Zeile je Stunde, darunter Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten und Mitteilungen, je mit Überschrift](../assets/bilder/android-sammelwidget-standard-dunkel.png#only-dark){ .sw-ausblenden }
</div>
<div class="sw-erklaerung" markdown>

**Was du siehst,** von oben nach unten:

1. **Kopf:** „Heute“ und das Datum von heute. Gibt es nur ein Kind,
   steht statt „Heute“ der Vorname des Kindes.
2. **Name des Kindes,** wenn es mehrere gibt. Mit ◀ ▶ wechselst du das Kind. „1/2“ heißt: das
   erste von zwei.
3. **Abschnitte:** die Bereiche, die du gewählt hast, in fester Reihenfolge: Stundenplan,
   Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten und Mitteilungen. Jeder Abschnitt hat
   eine blaue Überschrift. Der Stundenplan steht vollständig da, mit einer Zeile je Stunde
   (**Kompakt**). Von jedem anderen Bereich siehst
   du höchstens drei Einträge. Gibt es mehr, steht darunter zum Beispiel „+ 2 weitere“.
4. **Stand:** unten rechts steht, wann zuletzt geladen wurde.

Die Einträge sehen aus wie im eigenen Widget des Bereichs. Hat ein Bereich nichts zu zeigen, steht
unter seiner Überschrift ein kurzer Hinweis. Zum Beispiel „Keine Tests in den nächsten Wochen.“
Das Bild zeigt nur den oberen Teil. Auf deinem Gerät folgen die übrigen Abschnitte darunter.

</div>
</div>

## Farben und Zeichen

Die Farben und Zeichen sind dieselben wie im eigenen Widget des Bereichs:
[Stundenplan](stundenplan.md), [Hausübungen](hausuebungen.md), [Tests](tests.md),
[Klassenbucheinträge](klassenbuch.md), [Abwesenheiten](abwesenheiten.md),
[Mitteilungen](mitteilungen.md).

## Was wann zu sehen ist

- Als Liste stehen die Bereiche untereinander, in der Reihenfolge Stundenplan, Hausübungen,
  Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen. Die Reihenfolge änderst du nicht.
- Die Überschrift des Stundenplans nennt den Tag, den du siehst, zum Beispiel „Stundenplan –
  Heute (Mo, 09.11.)“.
- Die Mitteilungen sind die des Zugangs, zu dem das gezeigte Kind gehört.
- Was in einem Bereich wann erscheint, steht auf der Seite seines Widgets.

## Einstellungen

- **Kind:** ein bestimmtes Kind oder alle zum Wechseln. Wie du das einstellst, steht unter
  [Bedienung](bedienung.md).
- **Bereiche:** welche Bereiche das Widget hat, mindestens einer. Am Anfang sind alle sechs
  gewählt. Mit „Klassenbucheinträge“, „Abwesenheiten“ und „Mitteilungen“ wird es zum Widget für
  alles, was die Schule mitteilt. Ein zweites Sammelwidget kann „Stundenplan“, „Hausübungen“ und
  „Tests“ zeigen.
- **Kompakt – eine Zeile je Stunde:** Beim Sammelwidget ist es am Anfang eingeschaltet, anders als
  beim Stundenplan-Widget. Du kannst es ausschalten, dann hat jede Stunde zwei Zeilen (unter Linux zeigt die Zeile dann nur den Beginn der Stunde).
- **Überfällige Hausübungen zeigen (bis 7 Tage):** gilt für die Hausübungen im Sammelwidget.
- **Entschuldigte ausblenden:** gilt für die [Abwesenheiten](abwesenheiten.md#einstellungen) im
  Sammelwidget. Am Anfang sind es 7 Tage.
- **Gelesene ausblenden:** gilt für die [Mitteilungen](mitteilungen.md#einstellungen) im
  Sammelwidget. Am Anfang sind es 14 Tage.

## Je Plattform

=== "iPhone"

    Das Widget kann nicht scrollen. Es zeigt so viele Zeilen, wie hineinpassen, darunter zum
    Beispiel „+ 3 weitere“ für alles, was fehlt. Eine Überschrift steht nie allein am Ende.

=== "Windows und Mac"

    Hat das Widget eine feste Höhe, zeigt es nur ganze Einträge. Eine Überschrift fällt mit ihrem
    ersten Eintrag weg. Darunter steht zum Beispiel „+ 3 weitere“ für alles, was fehlt.

    Im Widget-Board unter Windows (Win+W) gibt es **mittel** und **groß**, kein klein. Beide haben eine
    feste Höhe. **Mittel** zeigt den Stundenplan kompakt (eine Zeile je Stunde), **groß** voll. Am
    Sperrbildschirm steht das Sammelwidget nie.

=== "Linux"

    Die gewählten Bereiche stehen untereinander. Die Bereiche wählst du im Einstellungsfenster
    unter **Bereiche** oder mit `--bereiche`.

    Der Kopf zeigt den Vornamen (mit „1/2“) und das Datum, nicht „Heute“. Hat das Widget eine feste
    Höhe, zeigt es wie auf den anderen Plattformen nur ganze Einträge. Eine Überschrift fällt mit
    ihrem Eintrag weg. Am Ende steht eine Zeile wie „+ 3 weitere“ für alles, was fehlt.

    Der Stundenplan hat im Sammelwidget eine Zeile je Stunde. **Kompakt** ist bei einem neuen
    Sammelwidget eingeschaltet wie auf den anderen Plattformen: Die Zeile zeigt Nummer, die Zeit
    „von–bis“ („10:00–10:45“), Fach, Raum und bei einer Änderung eine Marke. Schaltest du es aus,
    steht nur der Beginn der Stunde in der Zeile und die Marke nur bei einer entfallenen Stunde.
