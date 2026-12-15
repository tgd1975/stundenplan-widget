# stundenplan-widget – iPhone

App mit Homescreen-Widgets für iPhone und iPad ab iOS 17 (Swift, SwiftUI, WidgetKit, App Intents –
ohne Zusatzbibliotheken). Regeln und Datenquellen wie auf den anderen Plattformen
([`docs/DESIGN.md`](../docs/DESIGN.md)); Anleitung für Nutzer:
[iPhone](https://tgd1975.github.io/stundenplan-widget/anleitung/iphone/).

| Ordner | Inhalt |
|---|---|
| `Core/` | Datenkern als Swift-Paket (Port der Referenz `linux/untis.py`, siehe [DESIGN](../docs/DESIGN.md)), auch der Kern des Macs (`mac/Sources/StundenplanMac/Core` verweist auf ihn): `Untis.swift` (Abruf), `Parse.swift`, `Rules.swift`, `NextLesson.swift` („Nächste Stunde“: Jetzt, Pause, Dann, Danach und der Zeitpunkt des nächsten Wechsels), `Feste.swift`, `Present.swift` (Widget-Inhalte), `EntryTimes.swift` (die Zeitpunkte der Timeline-Einträge), `JSON.swift`, `Day.swift`, `Diagnose.swift` (Mitschnitt und Anonymisierung der Serverantworten), `Account.swift`, `Settings.swift`, `ConfigStore.swift` (Zugänge, Einstellungen, Speicher und Zwischenspeicher je Zugang), `Secrets.swift` (Schlüsselbund hinter `canImport(Security)`, sonst nur ein Speicher für Tests), `Sessions.swift` (Sperre und Laufzustand), `Refresher.swift` (Abruf mit Wiederholungsregeln), `AccountForm.swift` (Zugangsformular: prüfen, testen, speichern), `Demo.swift` (Beispieldaten), `Tokens.swift`, `TokenColors.swift` (Farben und Maße aus `docs/gestaltung/tokens.json`), `Texte.swift` (erzeugt aus `gemeinsam/texte.json`, nicht von Hand ändern), `AppInfo.swift` (Texte und Links der Info, auch die vorausgefüllte Vorlage „Auf meinem Gerät geprüft“; Apple-Grenzen: als Gerät steht die Modellkennung wie „iPhone15,2“ oder „Mac14,2“, weil es den Verkaufsnamen nicht öffentlich gibt, und die Version ohne `-beta.N`, weil `CFBundleShortVersionString` nur Zahlen kennt). Tests in `Core/Tests` (gemeinsame Fälle aus `gemeinsam/faelle/`, Mock-Server) |
| `Shared/` | App und Widgets gemeinsam, nur WidgetKit und UIKit: `Phone.swift` (App Group, Schlüsselbund mit Zugriffsgruppe, Dateisperre; hängt Speicher und Abruf aus dem Kern zusammen und lädt danach die Timelines), `Intents.swift` (Kindwahl und Bereiche des Sammelwidgets, ◀ ▶, ⟳; die Titel stehen dort als Zeichenketten, weil App Intents sie zur Übersetzungszeit lesen), `WidgetViews.swift` (Darstellung) |
| `App/` | Einstellungen: Zugänge mit Schulsuche und Verbindungstest, Kinder, Anzeige, Design, Vorschau, Info mit Fehlerbehandlung (Diagnose über den Teilen-Dialog); `Brand.swift`: Farben der Einstellungen (Schalter `tinte`, Akzent `accent`, Fehler `cancel`) |
| `Widgets/` | Widget-Erweiterung: neun Widgets (Stundenplan, Nächste Stunde, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen, Sammel, Übersicht), Timeline mit Einträgen zu jedem Stundenwechsel |
| `project.yml` | Xcode-Projekt für XcodeGen |

Bauen und Testen: [docs/entwicklung/bauen.md](../docs/entwicklung/bauen.md#iphone).

## Nächste Stunde

Neues Widget `next` (`NextWidget`) in **Klein** (`systemSmall`, erscheint auch in StandBy) und **Mittel**; die übrigen Widgets
bleiben bei Mittel, Groß und Extragroß. Regeln: [DESIGN](../docs/DESIGN.md), Abschnitt „Nächste Stunde“; Konzept
[konzepte/erledigt/sperrbildschirm.md](../konzepte/erledigt/sperrbildschirm.md) (Sperrbildschirm folgt dort in SB-5).

- **Rechnung im Kern:** `NextLesson.view` rechnet nur aus den geladenen Stunden und der Uhrzeit, `NextLesson.change` nennt den
  nächsten Wechsel. Beide bestehen die Fälle `next_lesson` und `next_change` aus `gemeinsam/faelle/regeln.json`.
- **Timeline:** `EntryTimes.nextLessonTimes` legt einen Eintrag je Wechsel der Anzeige bereit (über die Kinder, die das Widget
  zeigen kann); der Wechsel von einer Stunde zur nächsten braucht keinen Abruf. Geladen wird wie bei den anderen Widgets.
- **Klein:** Jetzt und Dann bzw. Pause und Dann; vor der Schule, nach Schluss und in den Ferien nur Dann (Überschrift
  „Schluss für heute“ bleibt), beide Stunden zeigt Mittel. Jede Stunde hat zwei Zeilen wie auf Android klein: Fach (fett) mit Raum rechts, darunter „Jetzt · bis 10:35“ bzw. „Dann · ⇄ Raum 203 statt 101“ oder „Dann · ✗ Entfall“, ohne Lehrkraft; die Pause ist eine Zeile („Pause bis 09:50“). Im Kopf steht kein Datum (Platz), die Kindwahl (◀ Name ▶) hat eine eigene
  Zeile, und der Stand steht nur ab dem Vortag („Stand gestern 16:30“). Ein Tippen öffnet die App (Klein kennt nur ein Tippziel).
- **Gestaltung:** Farben, Designs und Feste wie bei den anderen Widgets; ⇄ und ✗ stehen immer mit dem Wort („⇄ Raum 112 statt 105“,
  „✗ Entfall“, das Fach durchgestrichen und rot).
- **Vorschau und Bilder:** die App zeigt „Nächste Stunde“ klein und mittel untereinander; die CI fotografiert sie im Simulator zu
  sechs Tageszeiten (`-preview-kinds next -preview-zeit …`).

## Technisches

- **Gemeinsame Daten:** App Group `group.de.stundenplanwidget.app` (Einstellungen, `state-<id>.json`
  je Zugang, Widget-Zustand). AltStore benennt die Gruppe beim Signieren um und trägt sie in
  `ALTAppGroups` ein – `Phone.group` liest das. Fehlt die Gruppe, arbeitet die App allein und
  meldet „Datenaustausch mit Widgets: nicht verfügbar“.
- **Speicherordner (SI-6):** Der Ordner ist die Wurzel der App Group und gehört dem System (dort liegt auch `Library/`);
  die App ändert weder seine Rechte noch die von Unterordnern oder fremden Dateien, nur ihre eigenen Dateien
  (`config.json`, `state-<id>.json`, `widgets.json`, `runtime.json`, `refresh.lock`, `error.log`) bekommen `0600`, den
  Dateischutz „bis zum ersten Entsperren“ und `isExcludedFromBackup` (kein iCloud- und kein Computer-Backup;
  der Mac bleibt in Time Machine). Markiert wird die Zwischendatei vor dem ersten Byte, Vorhandenes beim Start; die
  leere `refresh.lock` (über `FileLock`) erst beim nächsten Start. Liegen gebliebene Zwischendateien
  (`.<Datei>.<UUID>`, älter als 10 min) löscht der Start. Lässt sich der Ordner nicht anlegen, gibt es keinen Ausweichordner: die App
  speichert nichts und meldet es (`Phone.store.isAvailable`, Text `einst_speicher_nicht_verfuegbar`).
- **Passwörter** im Schlüsselbund (Zugriffsgruppe = App Group, `AfterFirstUnlockThisDeviceOnly`),
  damit die Widgets auch bei gesperrtem Gerät laden können.
- **Abruf:** Die Timeline jedes Widgets lädt fällige Zugänge selbst (iOS bestimmt, wie oft
  Timelines angefordert werden). Eine Dateisperre (`flock`) verhindert gleichzeitige Abrufe von
  App und Widgets – eine Sitzung je Konto, ob WebUntis mehrere zur selben Zeit zulässt, ist
  ungeprüft. Die Timeline eines Widgets wartet nicht auf die Sperre (läuft schon ein Abruf, überspringt sie
  ihren: der laufende lädt alle Timelines neu); „Verbindung testen“, „Diagnose erstellen“ und der manuelle
  Abruf warten auf sie, und lässt sich die Sperrdatei nicht öffnen, wird nicht abgerufen. Erfolglose Abrufe werden
  frühestens nach 5 Minuten wiederholt, bei „Passwort falsch“/„Schule nicht gefunden“ gar nicht
  automatisch.
- **Diagnose (SI-7):** Fehlerbehandlung → „Diagnose erstellen“ zeichnet die Antworten von WebUntis auf und ersetzt
  Namen und Texte durch Platzhalter (wie `stundenplan.py diagnose`); die Rohantwort verlässt die Sitzung nie.
  Die Datei `stundenplan-diagnose.json` liegt nur kurz im temporären Ordner der App und wird über den
  Teilen-Dialog weitergegeben. Der Abruf läuft unter derselben Sperre wie die Widgets.
  Fehlertexte im Bericht sind fest („<Code>: <Text>“, ohne Werte aus dem Zugang und ohne Servertext), Kennungen werden zu Ersatznummern 1, 2, 3 …, Geburtsdaten zu `<Datum>`; die Regeln und Testfälle sind die der gemeinsamen Datei `gemeinsam/faelle/diagnose.json`. Je Zugang steht `serverVersion` im Bericht (die WebUntis-Version der Schule, nur Ziffern und Punkte, `""` = unbekannt).
- **Einstellungen sichern:** `config.json` wird atomar geschrieben, ein Schreibfehler wird gemeldet. Eine
  beschädigte Datei wird nie überschrieben, sondern als `config.unlesbar.json` zur Seite gelegt (die App sagt es,
  bis wieder ein Zugang da ist); eine, die sich gerade nicht lesen lässt (Dateischutz vor dem ersten Entsperren),
  bleibt unberührt, und es wird nichts gespeichert. Das Passwort ändert `SecItemUpdate`; ein neuer Eintrag entsteht
  nur mit `SecItemAdd` – scheitert das Speichern, bleibt das alte Passwort. Die Ausnahme für den Mock-Server
  (`allowLocalHttp`) gibt es nur in Debug-Builds; ausgeliefert wird Release.
- **Widget-Zustand:** WidgetKit kennt keine Widget-IDs. Position (◀ ▶) hängt an
  Art + Kindwahl + gewählten Bereichen (Sammel); zwei gleich eingerichtete Widgets teilen sie sich.
- **Verteilung:** Die CI baut eine unsignierte, ad hoc mit Entitlements versehene IPA. Signiert
  wird beim Installieren mit AltStore/Sideloadly (kostenlose Apple-ID, 7 Tage gültig).
