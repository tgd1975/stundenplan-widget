# Stundenplan

Das Widget zeigt deinen Schultag mit allen Änderungen.

## Das Widget

<div class="sw-widget" markdown>
<div class="sw-bild" markdown>
![Stundenplan-Widget am Montag: sieben Stunden, die dritte läuft, danach Entfall, Vertretung, Raumänderung und Prüfung](../assets/bilder/android-stundenplan-standard-hell.png#only-light)
![Stundenplan-Widget am Montag: sieben Stunden, die dritte läuft, danach Entfall, Vertretung, Raumänderung und Prüfung](../assets/bilder/android-stundenplan-standard-dunkel.png#only-dark)
</div>
<div class="sw-erklaerung" markdown>

**Was du siehst,** von oben nach unten:

1. **Kopf:** „Heute“, „Morgen“ oder der Wochentag, daneben das Datum. Rechts lädst du mit ⟳ neu
   und öffnest mit ⚙ die Einstellungen.
2. **Name des Kindes,** wenn es mehrere gibt. Mit ◀ ▶ wechselst du das Kind. „1/2“ heißt: das
   erste von zwei.
3. **Stunden:** links die Nummer der Stunde mit Beginn und Ende, dann Fach und Lehrkraft, rechts
   der Raum. Eine Doppelstunde steht in einer Zeile.
4. **Stand:** unten rechts steht, wann zuletzt geladen wurde.

</div>
</div>

## Farben und Zeichen

<div class="sw-zeichen" markdown>

| Im Widget | Bedeutung | Wann du es siehst |
|---|---|---|
| ![Stunde 3, Englisch, hell unterlegt](../assets/bilder/android-stundenplan_laeuft-standard-hell.png#only-light) ![Stunde 3, Englisch, hell unterlegt](../assets/bilder/android-stundenplan_laeuft-standard-dunkel.png#only-dark) | **Laufende Stunde:** hell unterlegt, Uhrzeit in Blau. | Die Stunde läuft gerade. |
| ![Stunde 1, Mathematik, in Grau](../assets/bilder/android-stundenplan_vorbei-standard-hell.png#only-light) ![Stunde 1, Mathematik, in Grau](../assets/bilder/android-stundenplan_vorbei-standard-dunkel.png#only-dark) | **Vorbei:** alles grau. | Die Stunde ist schon aus. |
| ![Geschichte rot durchgestrichen mit der Marke Entfall](../assets/bilder/android-stundenplan_entfall-standard-hell.png#only-light) ![Geschichte rot durchgestrichen mit der Marke Entfall](../assets/bilder/android-stundenplan_entfall-standard-dunkel.png#only-dark) | **Entfall:** rot, das Fach ist durchgestrichen. | Die Stunde findet nicht statt. |
| ![Physik mit der Marke Vertretung: Becker statt WEB](../assets/bilder/android-stundenplan_vertretung-standard-hell.png#only-light) ![Physik mit der Marke Vertretung: Becker statt WEB](../assets/bilder/android-stundenplan_vertretung-standard-dunkel.png#only-dark) | **Vertretung:** orange. | Jemand anderes hält die Stunde. Darunter steht, für wen. |
| ![Biologie mit der Marke Raum: Raum statt 101](../assets/bilder/android-stundenplan_raum-standard-hell.png#only-light) ![Biologie mit der Marke Raum: Raum statt 101](../assets/bilder/android-stundenplan_raum-standard-dunkel.png#only-dark) | **Raumänderung:** orange, auch der neue Raum. | Die Stunde ist in einem anderen Raum. Darunter steht der übliche. |
| ![Mathematik mit der Marke Prüfung](../assets/bilder/android-stundenplan_pruefung-standard-hell.png#only-light) ![Mathematik mit der Marke Prüfung](../assets/bilder/android-stundenplan_pruefung-standard-dunkel.png#only-dark) | **Prüfung:** violett. | In dieser Stunde ist ein Test oder eine Schularbeit. |

</div>

Steht bei einer Stunde **Änderung**, hat die Schule etwas anderes an ihr geändert.

## Was wann zu sehen ist

- Das Widget zeigt **heute**, solange noch Unterricht ist. Eine entfallene letzte Stunde zählt
  nicht.
- Danach zeigt es den **nächsten Schultag**: „Morgen“, am Freitagnachmittag „Montag“, nach den
  Ferien mit dem Datum.
- Zum Stundenwechsel zeichnet sich das Widget neu.
- Passen nicht alle Stunden von heute hinein, steht die **laufende Stunde** so weit oben wie
  möglich. Wo das Widget scrollt, scrollt es dorthin. Du kannst zurückscrollen. Sonst fallen die
  früheren Stunden oben weg. In der Pause steht die nächste Stunde oben, vor dem Unterricht die
  erste.

## Einstellungen

- **Kind:** ein bestimmtes Kind oder alle zum Wechseln. Wie du das einstellst, steht unter
  [Bedienung](bedienung.md).
- **Kompakt – eine Zeile je Stunde:** Jede Stunde steht in einer Zeile statt in zwei. Dort stehen
  Nummer, Beginn und Ende, Fach und Raum. Die Lehrkraft und Zeilen wie „Becker statt WEB“ oder
  „Raum statt 101“ fehlen dann. Entfall, Vertretung, Raumänderung und Prüfung siehst du weiter an
  Farbe und Marke. Der Balken links und die laufende Stunde bleiben. Das Widget braucht weniger
  Höhe. Die Einstellung gilt für jedes Widget einzeln. Sie gilt auch für den Stundenplan im
  Sammelwidget.
- **Anzeige:** In den Einstellungen des Programms kannst du unter **Anzeige** Kürzel statt Namen
  zeigen und die Lehrkraft ausblenden. Das gilt für alle Widgets.

## Je Plattform

=== "iPhone"

    Das Widget kann nicht scrollen. Es zeigt so viele Stunden, wie hineinpassen, darunter zum
    Beispiel „+ 3 weitere“. Das große Widget zeigt mehr als das mittlere.

    Im Kopf steht ⟳, aber kein ⚙. Ein Tipp auf ⟳, auf den Titel oder auf das Datum lädt neu, ohne
    die App zu öffnen. Die Einstellungen öffnest du in der App.

    **Am Sperrbildschirm** gibt es das Widget als Rechteck, einfarbig, vom System getönt. Es zeigt
    die Stunden von jetzt an: oben „Stundenplan ab 3.“ (nach der letzten Stunde „Stundenplan morgen
    ab 1.“; bei einer Doppelstunde steht nur die erste Nummer), darunter die laufende oder nächste Stunde mit Fach und Raum, darunter die beiden
    folgenden. Weil es keine Farbe gibt, steht bei einer Änderung ein ⇄ und bei einer Stunde, die
    entfällt, ein ✗ vor dem Fach, nur das Zeichen: der Platz reicht für das Wort „Entfall“ nicht. Bei mehreren Kindern steht der Vorname dabei. Ein Tipp öffnet die
    App, vorher verlangt das iPhone das Entsperren.

    ![Stundenplan, Tests und Hausübungen am Sperrbildschirm, Vorschau in der App: Stundenplan ab 3. als Rechteck, Test Mi 09.12. als Rechteck und Kreis, Hausübungen bis morgen als Rechteck und Kreis](../assets/bilder/iphone-sperr_stundenplan_tests_hausuebungen-standard-hell.png#only-light)
    ![Stundenplan, Tests und Hausübungen am Sperrbildschirm, Vorschau in der App: Stundenplan ab 3. als Rechteck, Test Mi 09.12. als Rechteck und Kreis, Hausübungen bis morgen als Rechteck und Kreis](../assets/bilder/iphone-sperr_stundenplan_tests_hausuebungen-standard-dunkel.png#only-dark)

    Das Bild zeigt die Vorschau in der App, mit den Formen aller drei Widgets. Tests und
    Hausübungen gibt es auch als Kreis.

=== "Android"

    Das Widget scrollt nach jedem Neuzeichnen zur laufenden Stunde. Das ist nur eine Näherung. Die
    Stunde steht oben oder ein bis zwei Zeilen darunter. Du kannst jederzeit zurückscrollen.

    Am Sperrbildschirm (ab Android 16 mit dem Update QPR2) steht dasselbe Widget wie am Startbildschirm,
    mit Kopf, ⟳ und ⚙.

=== "Windows und Mac"

    Im Kopf stehen kein ⟳ und kein ⚙. Zum Neuladen und für die Einstellungen klickst du das Widget
    rechts an: **Jetzt aktualisieren** und **Zugänge & Einstellungen …**.

    Im Widget-Board unter Windows (Win+W) gibt es **klein**, **mittel** und **groß**. **Klein** und
    **mittel** zeigen eine Zeile je Stunde (kompakt); **klein** beginnt bei der laufenden Stunde, zeigt je
    Stunde Nummer, Fach und Raum und bei mehreren Kindern statt des Datums den Vornamen. Eine Stunde,
    die entfällt, steht mit ✗ und rot durchgestrichen da. **Groß** zeigt alle Angaben mit Hinweisen. Wie du eine
    Karte aufstellst, steht unter [Windows](../anleitung/windows.md#die-widgets-im-widget-board).

    ![Stundenplan im Widget-Board, klein: Stunde 3 Englisch läuft, Stunde 4 Geschichte entfällt](../assets/bilder/windows-karte_stundenplan_klein-standard-hell.png#only-light){ width="112" }
    ![Stundenplan im Widget-Board, klein: Stunde 3 Englisch läuft, Stunde 4 Geschichte entfällt](../assets/bilder/windows-karte_stundenplan_klein-standard-dunkel.png#only-dark){ width="112" }

    **Am Sperrbildschirm** (Windows 11) steht die kleine Karte. Sie hat keine Knöpfe, zeigt nur an
    und öffnet bei einem Tippen nichts. Der Mac hat am Sperrbildschirm keine Widgets.

    Die Fenster am Schreibtisch kannst du unter Windows, am Mac und unter Linux von 70 bis 130
    Prozent vergrößern oder verkleinern, siehe
    [Windows](../anleitung/windows.md#so-verwaltest-du-die-fenster-am-desktop),
    [Mac](../anleitung/mac.md#so-verwaltest-du-die-widgets) und
    [Linux](../anleitung/linux.md#so-ordnest-du-die-widgets-an).

=== "Linux"

    Das Widget wechselt die Kinder von selbst. Hat es eine feste Höhe, steht unten zum Beispiel
    „+ 3 weitere“.

    Im Kopf stehen kein ⟳ und kein ⚙. Zum Neuladen nimmst du das Einstellungsfenster (siehe
    [Bedienung](bedienung.md)). Eine entfallene Stunde ist nicht durchgestrichen. Dort steht „✗“ vor
    dem Fach, in Rot.
