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
| | **Überfällig:** ganz oben und rot. | Der Termin ist vorbei, und sie ist nicht erledigt. Nur mit der Einstellung **Überfällige Hausübungen zeigen (bis 7 Tage)**. |

</div>

## Was wann zu sehen ist

- Oben stehen die offenen Hausübungen. Was zuerst fällig ist, steht zuerst.
- Erledigte stehen darunter, bis ihr Termin vorbei ist.
- Das Widget zeigt, was ab heute fällig ist. Es schaut vier Wochen voraus.
- Ist der Termin vorbei und die Hausübung nicht erledigt, ist sie überfällig. Sie verschwindet,
  außer du schaltest **Überfällige Hausübungen zeigen (bis 7 Tage)** ein.
- Eine erledigte Hausübung mit vergangenem Termin verschwindet immer.

## Einstellungen

- **Kind:** ein bestimmtes Kind oder alle zum Wechseln. Wie du das einstellst, steht unter
  [Bedienung](bedienung.md).
- **Überfällige Hausübungen zeigen (bis 7 Tage):** Ausgeschaltet zeigt das Widget nur, was ab heute fällig ist.
  Eingeschaltet stehen nicht erledigte Hausübungen mit vergangenem Termin ganz oben in Rot. Das gilt
  bis sieben Tage nach dem Termin. Das hilft, wenn eure Schule Hausübungen nie als erledigt abhakt.
- Die Einstellung gilt für jedes Widget einzeln. Sie gilt auch für die Hausübungen im
  Sammelwidget.

## Je Plattform

=== "iPhone"

    Das Widget kann nicht scrollen. Es zeigt so viele Hausübungen, wie hineinpassen, darunter zum
    Beispiel „+ 3 weitere“. Das große Widget zeigt mehr als das mittlere.

    **Am Sperrbildschirm** gibt es das Widget als Rechteck und als Kreis, einfarbig, vom System
    getönt. Das **Rechteck** zeigt „Hausübungen bis morgen“ mit den Fächern, die bis morgen fällig
    sind, darunter, wie viele danach bis Freitag dazukommen („1 bis Freitag“; ab Samstag der Freitag
    der kommenden Woche). Jede Hausübung steht mit ihrem Fach da; zwei im selben Fach stehen zweimal, damit die Zeile dasselbe zählt wie der Kreis. Ist bis morgen nichts fällig, steht „Nichts bis morgen“. Erledigte zählen
    nicht; überfällige nur, wenn du sie in den Einstellungen des Widgets eingeschaltet hast, dann steht eine Zeile „1 überfällig“ dabei (es gibt keine Farbe). Der
    **Kreis** zeigt die Zahl bis morgen, mit „HÜ“ darüber und „morgen“ darunter. Bei mehreren Kindern
    steht im Rechteck der Vorname. Ein Tipp öffnet die App, vorher verlangt das iPhone das
    Entsperren.

=== "Android"

    Am Sperrbildschirm (ab Android 16 mit dem Update QPR2) steht dasselbe Widget wie am Startbildschirm,
    mit Kopf, ⟳ und ⚙. Die Zahl „bis Freitag“ im kleinen Widget zeigen nur iPhone und Windows.

=== "Windows"

    Das Widget zeigt höchstens zwölf Einträge.

    Im Widget-Board (Win+W) gibt es das Widget in **klein**, **mittel** und **groß**. **Klein** zeigt, was
    bis morgen fällig ist, darunter zum Beispiel „2 bis Freitag“; ist bis morgen nichts fällig, steht
    „Nichts bis morgen“. **Mittel** zeigt die Hausübungen ohne Text, **groß** mit Text.

    ![Hausübungen im Widget-Board, klein: morgen Mathematik, eine Hausübung bis Freitag](../assets/bilder/windows-karte_hausuebungen_klein-standard-hell.png#only-light){ width="112" }
    ![Hausübungen im Widget-Board, klein: morgen Mathematik, eine Hausübung bis Freitag](../assets/bilder/windows-karte_hausuebungen_klein-standard-dunkel.png#only-dark){ width="112" }

    **Am Sperrbildschirm** (Windows 11) steht die kleine Karte, ohne Knöpfe. Sie zeigt nur an, ein Tippen öffnet nichts.

=== "Linux"

    Das Widget wechselt die Kinder von selbst. Es zeigt höchstens zwölf Einträge. Hat es eine feste
    Höhe, steht unten zum Beispiel „+ 3 weitere“.
