# Bedienung

Hier steht, wie du bei jedem Gerät das Kind wählst, den Bereich wechselst und neu lädst. Wie du
ein Widget aufstellst, steht in der Anleitung für dein Gerät unter „Einrichten“.

<div class="sw-bedienung" markdown>

| Du willst | Windows | Android | iPhone | Mac | Linux |
|---|---|---|---|---|---|
| **Kind festlegen** | Widget rechts anklicken, **Kind** | im Widget auf ⚙ tippen | Widget lange drücken, **Widget bearbeiten**, **Kind** | Widget rechts anklicken, **Kind** | beim Anlegen, Einstellungsfenster, Seite **Widgets** |
| **Kompakt oder Überfällige** (Stundenplan, Hausübungen, Sammelwidget) | Widget rechts anklicken, **Kompakt – eine Zeile je Stunde** oder **Überfällige Hausübungen zeigen** | im Widget auf ⚙ tippen, die Kästchen ankreuzen | **Widget bearbeiten**, **Kompakt** oder **Überfällige Hausübungen zeigen** | Widget rechts anklicken, **Kompakt – eine Zeile je Stunde** oder **Überfällige Hausübungen zeigen** | beim Anlegen, Einstellungsfenster, Seite **Widgets**, **Kompakt** oder **Überfällige** |
| **Altes ausblenden** (Abwesenheiten, Mitteilungen, Sammelwidget) | Widget rechts anklicken, **Entschuldigte ausblenden** oder **Gelesene ausblenden** | im Widget auf ⚙ tippen, bei **Entschuldigte ausblenden** oder **Gelesene ausblenden** wählen | **Widget bearbeiten**, **Entschuldigte ausblenden** oder **Gelesene ausblenden** | Widget rechts anklicken, **Entschuldigte ausblenden** oder **Gelesene ausblenden** | beim Anlegen, Einstellungsfenster, Seite **Widgets**, **Entschuldigte ausblenden** oder **Gelesene ausblenden** |
| **Kind wechseln** (bei „Alle“) | ◀ ▶ oder den Namen anklicken, oder Mausrad über dem Kopf | ◀ ▶ oder den Namen antippen | ◀ ▶ oder den Namen antippen | ◀ ▶ oder den Namen anklicken, oder über dem Kopf scrollen | wechselt von selbst alle 20 Sekunden |
| **Bereiche wählen** (Sammelwidget) | Widget rechts anklicken, **Bereiche** | im Widget auf ⚙ tippen, **Bereiche** | **Widget bearbeiten**, **Bereiche** | Widget rechts anklicken, **Bereiche** | beim Anlegen, Einstellungsfenster, Seite **Widgets**, **Bereiche** |
| **Jetzt neu laden** | Widget rechts anklicken, **Jetzt aktualisieren** | auf ⟳ oder die Kopfzeile tippen | auf ⟳, den Titel oder das Datum tippen | Widget rechts anklicken, **Jetzt aktualisieren** | im Einstellungsfenster auf ⟳ oben links klicken, oder im Terminal `python3 $P refresh` (siehe [Linux](../anleitung/linux.md)) |
| **Eintrag öffnen** | Doppelklick: WebUntis im Browser | antippen: die App Untis Mobile, sonst WebUntis im Browser | antippen: WebUntis in Safari | Doppelklick: WebUntis im Browser | geht nicht |

</div>

Hast du nur ein Kind, gibt es keine Kindauswahl: Jedes Widget zeigt dieses Kind, auch eines, das
du früher mit „Alle“ oder einem anderen Kind eingerichtet hattest. Bei mehreren Kindern gilt deine
Wahl.

## Wie aktuell sind die Daten?

Unten rechts im Widget steht „Stand 07:12“. Sind die Daten von gestern, steht „Stand gestern 16:30“.
Sind sie älter, steht das Datum dabei.

- Die Widgets laden von selbst alle 30 Minuten. Die Zeit stellst du in den Einstellungen unter
  **Anzeige** ein.
    - Windows, Mac und Linux: frei von 5 bis 240 Minuten, bei **Daten neu laden alle … Minuten**.
    - Android: **Daten aktualisieren** mit 15, 30, 60, 120 oder 240 Minuten.
    - iPhone: **Aktualisieren** mit denselben Werten wie bei Android.
- Windows und Mac laden auch nach dem Standby neu.
- Beim iPhone entscheidet iOS, wie oft ein Widget wirklich laden darf. Mit ⟳ lädst du jederzeit.
- Ohne Internet zeigen die Widgets den letzten Stand.
- Android: Wenn du ⟳ tippst, zeigt das Handy kurz eine Benachrichtigung „Aktualisiere …“; so darf der Abruf auch bei Datensparmodus oder im Hintergrund laden. Nach dem Start des Handys oder mit einem neuen Widget wartet Android bei fehlendem Internet, bis es wieder Netz gibt.

Zeigt ein Android-Handy alte Daten, hilft meist eine Einstellung beim
[Akku](../anleitung/android.md#wenn-das-widget-alte-daten-zeigt).
