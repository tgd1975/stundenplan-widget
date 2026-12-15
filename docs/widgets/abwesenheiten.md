# Abwesenheiten

Das Widget zeigt Abwesenheiten und Verspätungen der letzten Zeit und ob sie entschuldigt sind.

## Das Widget

<div class="sw-widget" markdown>
<div class="sw-bild" markdown>
![Widget Abwesenheiten: eine offene Abwesenheit wegen Krankheit und eine entschuldigte Verspätung](../assets/bilder/android-abwesenheiten-standard-hell.png#only-light)
![Widget Abwesenheiten: eine offene Abwesenheit wegen Krankheit und eine entschuldigte Verspätung](../assets/bilder/android-abwesenheiten-standard-dunkel.png#only-dark)
</div>
<div class="sw-erklaerung" markdown>

**Was du siehst,** von oben nach unten:

1. **Kopf:** „Abwesenheiten“ mit dem heutigen Datum.
2. **Name des Kindes,** wenn es mehrere gibt. Mit ◀ ▶ wechselst du das Kind. „1/2“ heißt: das
   erste von zwei.
3. **Abwesenheiten:** links der Tag, daneben „Abwesend“ oder „Verspätung“ mit dem Grund. Rechts
   steht, ob sie entschuldigt ist. Darunter die Uhrzeit.
4. **Stand:** unten rechts steht, wann zuletzt geladen wurde.

</div>
</div>

## Farben und Zeichen

<div class="sw-zeichen" markdown>

| Im Widget | Bedeutung | Wann du es siehst |
|---|---|---|
| ![Abwesend wegen Krankheit, Status offen in Rot](../assets/bilder/android-abwesenheiten_offen-standard-hell.png#only-light) ![Abwesend wegen Krankheit, Status offen in Rot](../assets/bilder/android-abwesenheiten_offen-standard-dunkel.png#only-dark) | **Offen:** roter Balken und Status. | Die Abwesenheit ist noch nicht entschuldigt. |
| ![Verspätung, entschuldigt](../assets/bilder/android-abwesenheiten_verspaetung-standard-hell.png#only-light) ![Verspätung, entschuldigt](../assets/bilder/android-abwesenheiten_verspaetung-standard-dunkel.png#only-dark) | **Verspätung** mit Uhrzeit und Grund. | Du bist zu spät gekommen. |

</div>

## Was wann zu sehen ist

- Das Widget zeigt die letzten 30 Tage. Das Neueste steht oben.
- Entschuldigte Abwesenheiten und Verspätungen verschwinden nach 7 Tagen. Offene bleiben stehen.
  Die Zeit änderst du in den [Einstellungen](#einstellungen).
- Gibt es nichts zu zeigen, steht im Widget „Keine aktuellen Abwesenheiten.“
- Manche Schulen geben die Abwesenheiten nicht frei. Dann steht unter dem Hinweis in Rot
  „⚠ Abwesenheiten: Keine Berechtigung (von der Schule nicht freigegeben).“

## Einstellungen

- **Kind:** ein bestimmtes Kind oder alle zum Wechseln. Wie du das einstellst, steht unter
  [Bedienung](bedienung.md).
- **Entschuldigte ausblenden:** nach 3, 7 oder 14 Tagen oder nie. Am Anfang sind es 7 Tage. Es
  zählt der Tag der Abwesenheit. Mit **nie** siehst du alles aus den letzten 30 Tagen. Ist dann
  nichts da, steht im Widget „Keine Abwesenheiten in den letzten 30 Tagen.“

## Je Plattform

=== "iPhone"

    Das Widget kann nicht scrollen. Es zeigt so viele Abwesenheiten, wie hineinpassen, darunter zum
    Beispiel „+ 3 weitere“. Das große Widget zeigt mehr als das mittlere.

=== "Windows"

    Das Widget zeigt höchstens zwölf Einträge.

    Im Widget-Board (Win+W) gibt es **mittel** und **groß**, kein klein. Am Sperrbildschirm
    stehen Abwesenheiten nie.

=== "Linux"

    Das Widget wechselt die Kinder von selbst. Es zeigt höchstens zwölf Einträge. Hat es eine feste
    Höhe, steht unten zum Beispiel „+ 3 weitere“.
