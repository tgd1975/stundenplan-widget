# Bedienung

Hier steht, wie du bei jedem Gerät das Kind wählst, den Bereich wechselst und neu lädst. Wie du
ein Widget aufstellst, steht in der Anleitung für dein Gerät unter „Einrichten“.

<div class="sw-bedienung" markdown>

| Du willst | Windows | Android | iPhone | Mac | Linux |
|---|---|---|---|---|---|
| **Kind festlegen** | Widget rechts anklicken, **Kind** | im Widget auf ⚙ tippen | Widget lange drücken, **Widget bearbeiten**, **Kind** | Widget rechts anklicken, **Kind** | beim Anlegen, Einstellungsfenster, Seite **Widgets** |
| **Kompakt oder Überfällige** (Stundenplan, Hausübungen, Sammelwidget) | Widget rechts anklicken, **Kompakt – eine Zeile je Stunde** oder **Überfällige Hausübungen zeigen** | im Widget auf ⚙ tippen, die Kästchen ankreuzen | **Widget bearbeiten**, **Kompakt** oder **Überfällige Hausübungen zeigen** | Widget rechts anklicken, **Kompakt – eine Zeile je Stunde** oder **Überfällige Hausübungen zeigen** | beim Anlegen, Einstellungsfenster, Seite **Widgets**, **Kompakt** oder **Überfällige** |
| **Kind wechseln** (bei „Alle“) | ◀ ▶ oder den Namen anklicken, oder Mausrad über dem Kopf | ◀ ▶ oder den Namen antippen | ◀ ▶ oder den Namen antippen | ◀ ▶ oder den Namen anklicken, oder über dem Kopf scrollen | wechselt von selbst alle 20 Sekunden |
| **Bereich wechseln** (Sammelwidget mit Reitern) | Reiter anklicken | Reiter antippen | Reiter antippen | Reiter anklicken | geht nicht, alle Bereiche stehen untereinander |
| **Liste oder Reiter wählen** (Sammelwidget) | Widget rechts anklicken, **Darstellung** | im Widget auf ⚙ tippen, **Darstellung** | **Widget bearbeiten**, **Darstellung** | Widget rechts anklicken, **Darstellung** | geht nicht, es ist immer eine Liste |
| **Bereiche wählen** (Sammelwidget) | Widget rechts anklicken, **Bereiche** | im Widget auf ⚙ tippen, **Bereiche** | **Widget bearbeiten**, **Bereiche** | Widget rechts anklicken, **Bereiche** | beim Anlegen, Einstellungsfenster, Seite **Widgets**, **Bereiche** |
| **Jetzt neu laden** | Widget rechts anklicken, **Jetzt aktualisieren** | auf ⟳ oder die Kopfzeile tippen | auf ⟳ oder den Titel tippen | Widget rechts anklicken, **Jetzt aktualisieren** | im Terminal: `stundenplan.py refresh` |
| **Eintrag öffnen** | Doppelklick: WebUntis im Browser | antippen: die App Untis Mobile, sonst WebUntis im Browser | antippen: WebUntis in Safari | Doppelklick: WebUntis im Browser | geht nicht |

</div>

Hast du nur ein Kind, gibt es keine Kindauswahl: Ein neues Widget zeigt dieses Kind fest. Ein
Widget, das du schon mit „Alle“ eingerichtet hattest, bleibt so. Legt das Programm beim ersten
Start ein Widget an, bevor es die Kinder kennt (Linux, Windows, Mac), und das erste Laden findet
genau ein Kind, zeigt das Widget danach dieses Kind fest; bei mehreren Kindern bleibt es bei „Alle“.
Wählst du selbst ein Kind, gilt deine Wahl.

## Wie aktuell sind die Daten?

Unten rechts im Widget steht „Stand 07:12“. Ist der Stand nicht von heute, steht auch das Datum
dabei.

- Die Widgets laden alle 30 Minuten. Die Zeit stellst du in den Einstellungen unter **Anzeige**
  ein.
- Nach dem Standby laden sie auch neu.
- Beim iPhone entscheidet iOS, wie oft ein Widget wirklich laden darf. Mit ⟳ lädst du jederzeit.
- Ohne Internet zeigen die Widgets den letzten Stand.

Zeigt ein Android-Handy alte Daten, hilft meist eine Einstellung beim
[Akku](../anleitung/android.md#wenn-das-widget-alte-daten-zeigt).
