# Hausübungen

Das Widget zeigt, welche Hausübungen offen sind und bis wann.

## Das Widget

<div class="sw-widget" markdown>
<div class="sw-bild" markdown>
![Hausübungen-Widget: Mathematik bis morgen, Englisch, Biologie und eine erledigte in Deutsch](../assets/bilder/android-hausuebungen-standard-hell.png#only-light)
![Hausübungen-Widget: Mathematik bis morgen, Englisch, Biologie und eine erledigte in Deutsch](../assets/bilder/android-hausuebungen-standard-dunkel.png#only-dark)
</div>
<div class="sw-erklaerung" markdown>

**Was du siehst,** von oben nach unten:

1. **Kopf:** „Hausübungen“ mit dem heutigen Datum.
2. **Name des Kindes,** wenn es mehrere gibt. Mit ◀ ▶ wechselst du das Kind. „1/2“ heißt: das
   erste von zwei.
3. **Hausübungen:** links, bis wann sie fällig ist, daneben Fach und Aufgabe.
4. **Stand:** unten rechts steht, wann zuletzt geladen wurde.

</div>
</div>

## Farben und Zeichen

<div class="sw-zeichen" markdown>

| Im Widget | Bedeutung | Wann du es siehst |
|---|---|---|
| ![Mathematik, fällig morgen, in Orange](../assets/bilder/android-hausuebungen_bald-standard-hell.png#only-light) ![Mathematik, fällig morgen, in Orange](../assets/bilder/android-hausuebungen_bald-standard-dunkel.png#only-dark) | **Bald fällig:** oranger Balken und Termin. | Die Hausübung ist heute oder morgen fällig. |
| ![Deutsch in Grau mit Häkchen](../assets/bilder/android-hausuebungen_erledigt-standard-hell.png#only-light) ![Deutsch in Grau mit Häkchen](../assets/bilder/android-hausuebungen_erledigt-standard-dunkel.png#only-dark) | **Erledigt:** grau mit Häkchen. | Sie ist in WebUntis als erledigt eingetragen. |

</div>

## Was wann zu sehen ist

- Oben stehen die offenen Hausübungen. Was zuerst fällig ist, steht zuerst.
- Erledigte stehen darunter, bis ihr Termin vorbei ist.
- Was vor heute fällig war, verschwindet. Das Widget schaut vier Wochen voraus.
- Mit der Einstellung **Überfällige Hausübungen zeigen** bleibt es stehen, bis es sieben Tage her ist (siehe unten).

### Zustände

WebUntis kennt nur „erledigt“ oder nicht und das Fälligkeitsdatum; „überfällig“ gibt es dort nicht als eigenen Zustand.
Das Widget leitet es ab: nicht erledigt **und** fällig vor heute.

| Zustand | Bedingung | Standard | mit „Überfällige zeigen“ |
|---|---|---|---|
| Offen | nicht erledigt, fällig heute oder später | zeigen | zeigen |
| Bald fällig | offen, fällig heute oder morgen | orange | orange |
| Erledigt | in WebUntis erledigt, Termin noch nicht vorbei | grau mit Häkchen | grau mit Häkchen |
| Überfällig | nicht erledigt, fällig vor heute, höchstens 7 Tage zurück | verschwindet | **ganz oben, rot** |
| Überfällig, älter als 7 Tage | nicht erledigt, mehr als 7 Tage zurück | verschwindet | verschwindet |

Die Reihenfolge ist überfällig, offen, erledigt; innerhalb davon wie bisher nach Fälligkeit.

## Einstellungen

- **Kind:** ein bestimmtes Kind oder alle zum Wechseln. Wie du das einstellst, steht unter
  [Bedienung](bedienung.md).
- **Überfällige Hausübungen zeigen (bis 7 Tage):** Ausgeschaltet zeigt das Widget wie bisher nur, was
  bis einschließlich heute fällig ist. Eingeschaltet stehen nicht erledigte Hausübungen, die
  schon vorbei sind, ganz oben in Rot – bis sieben Tage danach. Das hilft, wenn eure Schule Hausübungen nie als erledigt
  abhakt. Die Einstellung gilt je Widget, auch für die Hausübungen im Sammelwidget.

## Je Plattform

=== "iPhone"

    Das Widget kann nicht scrollen. Es zeigt so viele Hausübungen, wie hineinpassen, darunter
    „+ 3 weitere“. Das große Widget zeigt mehr als das mittlere.

=== "Linux"

    Das Widget wechselt die Kinder von selbst. Hat es eine feste Höhe, steht unten
    „+ 3 weitere“.
