# stundenplan-widget – Android

Homescreen-Widgets für WebUntis – für Schülerkonten und für Eltern-Konten mit mehreren Kindern.
Regeln und Datenquellen sind für alle Plattformen gleich (siehe [`docs/DESIGN.md`](../docs/DESIGN.md)).

## Widgets

| Widget | Inhalt |
|---|---|
| **Stundenplan** | heutiger Schultag, nach der letzten (nicht entfallenen) Stunde der nächste („Morgen“, freitags „Montag“); Stundennummer, Uhrzeit, Fach, Raum, Lehrkraft, Hinweise; Doppelstunden zusammengefasst |
| **Hausübungen** | offene Hausübungen nach Fälligkeit (heute/morgen fällig orange), danach erledigte ausgegraut mit ✓ |
| **Tests** | Tests/Schularbeiten der nächsten sechs Wochen: Datum, Uhrzeit, Fach, Art, Stoff, Raum (in ≤ 3 Tagen violett) |
| **Klassenbucheinträge** | letzte 30 Tage: Einträge mit Grund, Fach und Text |
| **Abwesenheiten** | letzte 30 Tage: Abwesenheiten und Verspätungen (offen = rot, entschuldigt); entschuldigte nach 7 Tagen ausgeblendet (einstellbar: 3, 7, 14 Tage oder nie) |
| **Mitteilungen** | Nachrichten des Tages (★) und Mitteilungen (✉): ungelesene immer (blau), gelesene 14 Tage lang (einstellbar: 3, 7, 14 Tage oder nie = 30 Tage) |
| **Sammel** | mehrere Bereiche untereinander als Liste, mit Abschnittsüberschriften (der Stundenplan ganz, sonst höchstens drei Einträge und „+ N weitere“); welche Bereiche, wählst du beim Einrichten; Kompakt (eine Zeile je Stunde) ist dort vorgegeben |
| **Übersicht** | das Wichtigste auf einen Blick: ★ Nachricht des Tages, ✉ ungelesene Mitteilung, ✗ Entfall, ⇄ Änderung, ✎ Test, ☐ fällige Hausübung, ⚑ Abwesenheit, ☰ Klassenbucheintrag |
| **Nächste Stunde** | Jetzt, Pause, Dann und Danach für ein Kind, aus dem Stundenplan und der Uhrzeit; 2 × 2 bis 4 × 3 Zellen: klein zeigt Jetzt (bzw. Pause) und Dann, groß alle Zeilen (siehe unten) |

- Nächste Stunde: Änderungen tragen immer Zeichen und Wort – ✗ Entfall (rot, Fach durchgestrichen), ⇄ Raum 112 statt 105 bzw.
  Vertretung statt MUE (orange) –, nie nur Farbe. Die Zeilen wechseln zum Stundenbeginn und -ende ohne Netz und ohne neuen
  Abruf; die kleinen Formen zeigen den Stand nur, wenn er ab gestern ist. Tippen auf eine Zeile öffnet wie bei den anderen
  Widgets die Untis-App.
- Entfall rot (durchgestrichen), Vertretung/Raumänderung orange, Prüfung/Test violett, laufende Stunde
  hervorgehoben, Vergangenes ausgegraut
- Hell/Dunkel automatisch; ab Android 12 Farben passend zum Hintergrundbild
- Tippen auf den Kopf bzw. ⟳ = aktualisieren, Zahnrad = Widget einrichten (Kind, Bereiche, Kompakt, Überfällige,
  Entschuldigte und Gelesene ausblenden), Tippen auf einen Eintrag = Untis-Mobile-App öffnen (sonst WebUntis im Browser)
- Fehler eines Bereichs (z. B. „Hausübungen: Keine Berechtigung …“) stehen im Widget, die anderen
  Bereiche laufen weiter; Anmeldefehler eines Zugangs stehen in der roten Zeile unten
- Sperrbildschirm: ab Android 16 mit QPR2 (`res/xml-v36/`) bieten nur Nächste Stunde, Stundenplan, Tests und Hausübungen
  sich dort an; Klassenbuch, Abwesenheiten, Mitteilungen, Übersicht und Sammel nehmen sich mit `not_keyguard` aus
  (SBE-5, Test `WidgetSperrbildschirmTest`)
- Android 8.0 oder neuer

## Mehrere Zugänge und Kinder

- In der App beliebig viele **Zugänge** anlegen (Schule suchen, Benutzername, Passwort). Ein
  Schülerkonto liefert ein Kind, ein **Eltern-Konto alle verknüpften Kinder**. „Verbindung testen“
  zeigt die gefundenen Kinder und welche Bereiche die Schule freigibt.
- Unter „Kinder“ lässt sich je Kind ein Anzeigename und der Geburtstag eintragen.
- Jedes Widget hat seine eigene **Kindwahl** (beim Hinzufügen, später über das Zahnrad oder
  „Widget anpassen“): ein bestimmtes Kind oder **„Alle“**.
  - „Alle“: im Kopf stehen Name und Position („Mia Muster 2/2“) mit **◀ ▶** – antippen oder auf
    den Namen tippen wechselt das Kind. (Wischen ist bei Android-Widgets nicht zuverlässig
    möglich, daher Pfeile.)
  - Übersicht mit „Alle zusammen“: alle Kinder in einer Liste, jeweils mit Vornamen.
- Mehrere Widgets gleichzeitig sind möglich, z. B. ein Stundenplan pro Kind.

## Design und Feste

In der App unter *Design*: Standard, Jahreszeiten (meteorologisch) oder eine Farbvorlage – Weltraum,
Ozean, Dschungel, Einhorn, Lava, Goth (immer schwarz). Unabhängig davon unter *Feste* höchstens ein
Fest. Jahreszeiten und Feste bringen einen getönten Hintergrund, ein Schmuckbild rechts oben und eine
Akzentfarbe; Text zeigen sie keinen.

- Feste: Weihnachten (Advent bis 6. Jänner),
  Chanukka (ab Mitternacht am Tag des ersten Abends, ein Licht mehr je Tag) oder Ramadan und Zuckerfest.
- Ramadan/Zuckerfest werden berechnet (arithmetischer islamischer Kalender); weicht die
  Mondsichtung ab, lässt sich der Beginn um bis zu zwei Tage verschieben.
- Silvester und Neujahr (31. Dezember und 1. Jänner): Feuerwerk, unabhängig vom gewählten Fest.
- Geburtstage: Ballons für das gerade angezeigte Kind; bei der Übersicht für alle gewählten Kinder.
- Textfarben bleiben die des Grunddesigns (Lesbarkeit).

## Installation

1. APK erzeugen: Ordner `android/` in Android Studio (Meerkat 2024.3 oder neuer) öffnen,
   *Build → Generate App Bundles or APKs → Generate APKs*. Die signierte Release-APK
   entsteht mit `./gradlew assembleRelease` in `app/build/outputs/apk/release/`.
   (Liegt bereits eine fertige APK bei, diesen Schritt überspringen.)
2. Die APK aufs Handy kopieren und öffnen. Android fragt einmalig,
   ob die App (z. B. „Dateien“ oder der Browser) Apps installieren darf → erlauben.
3. App „Stundenplan“ öffnen → „Zugang hinzufügen“: Schule suchen und antippen, Benutzername und
   Passwort eintragen, „Verbindung testen“, „Speichern“. Für weitere Konten wiederholen.
4. Startbildschirm: lange auf eine freie Stelle tippen → Widgets → „Stundenplan“ → gewünschtes
   Widget auf den Startbildschirm ziehen, Kind wählen, „Fertig“. Die Größe ist frei veränderbar.

Ein Update von Version 1 übernimmt den bisherigen Zugang automatisch; bereits platzierte
Stundenplan-Widgets laufen weiter (Kindwahl „Alle“).

Updates lassen sich nur drüberinstallieren, wenn sie mit demselben Schlüssel signiert sind.
Eigenen Schlüssel einrichten: `keystore.properties.example` nach `keystore.properties`
kopieren und ausfüllen (beides wird von git ignoriert). Ohne diese Datei signiert
`assembleRelease` mit dem Debug-Schlüssel des jeweiligen Rechners.

## Info und Diagnose

In der App oben rechts „Info“: Version, Hinweis „nicht von Untis“, Lizenz (MIT, Text
anzeigbar), Links zu Website, Anleitung, Quelltext, „Problem melden“ und „Auf meinem Gerät geprüft“ (öffnet die Vorlage `geraet.yml` schon
ausgefüllt: Plattform, Gerät, Android-Version, App-Version; `Links.geraetLink`). Unter „Fehlerbehandlung“
stehen App- und Android-Version (zum Kopieren, ohne Namen, Schulen oder Zugänge) und der Knopf
„Diagnose erstellen …“: Er ruft jeden Zugang einmal ab und schneidet die Antworten mit. Im Bericht
(JSON, `version: 2`, dasselbe Format und dieselben Regeln wie unter Linux mit `stundenplan.py diagnose`)
sind Texte und Namen durch `<Text, N Zeichen>` ersetzt, Kennungen (Zahlen unter `id`/`…Id`/`…Ids`
und Schlüssel aus Ziffern) durch fortlaufende Nummern 1, 2, 3 …, Geburtsdaten durch `<Datum>`, Listen
auf drei Einträge gekürzt. Fehler stehen nur als fester Text „<Code>: <Text>“ da, ohne Server, Schule,
Benutzer, Klasse und ohne Text der Schule; Passwort, Token und Sitzungsschlüssel kommen nicht hinein.
Je Zugang steht `serverVersion` im Bericht (die WebUntis-Version der Schule, nur Ziffern und Punkte, `""` = unbekannt).
Der Bericht erscheint zur Durchsicht und lässt sich über den Teilen-Dialog des Systems weitergeben.
Es entsteht keine Datei. Die Testfälle der Regeln (`gemeinsam/faelle/diagnose.json`)
teilen sich alle Plattformen; sie laufen in `DiagnoseTest` (JVM) und `DiagnoseDeviceTest` (Gerät).
Zahlen werden für die Diagnose exakt gelesen (`ExactJson`, Rohtext statt `Long`/`Double` von
`org.json`): jede Zahl über 0 unter einem Kennungsschlüssel wird zur Ersatznummer, in jeder
Schreibweise (`1234`, `1234.0`, `1.234e3`) und Größe; gleicher Wert gleiche Nummer, ohne Rundung.

## Aktualisierung & Akku

- Daten werden per JobScheduler (Android-Bordmittel, keine Zusatzbibliotheken) alle 30 Minuten
  (einstellbar 15 min – 4 h) geladen, nur bei bestehender Netzverbindung. Die Zugänge werden
  nacheinander abgerufen, je Zugang **eine** Sitzung (WebUntis erlaubt pro Konto nur eine).
- Manueller Abruf (Tipp auf „Aktualisieren“ am Widget, „Jetzt aktualisieren“ in den Einstellungen) läuft in einem
  kurzen Vordergrunddienst (`RefreshService`, Typ `shortService` ab Android 14, davor `dataSync`; Benachrichtigung
  mit niedriger Wichtigkeit, der Dienst endet gleich nach dem Abruf). Sonst sperrt Android der App im Hintergrund
  (Doze, App-Standby, Datensparmodus) das Netz, und der Abruf scheitert mit „Keine Verbindung“. Darf der Dienst
  nicht starten (z. B. Akku „Eingeschränkt“), plant `Scheduler.fallbackNow` einen Job mit Netz-Bedingung, ab
  Android 12 beschleunigt. Der automatische Sofortabruf (neues Widget, Neustart) ist ein Job, der auf Netz wartet. Läuft die Zeitgrenze von
  `shortService` ab (`onTimeout`), endet der Dienst; ein Zugang, der gerade geladen wird, wird ohne Vordergrund zu
  Ende geholt, weitere Zugänge folgen nicht.
- Abgerufen werden Stundenplan heute + 13 Tage, Hausübungen −7 … +28 Tage, Tests bis +6 Wochen,
  Klassenbucheinträge und Abwesenheiten der letzten 60 Tage, Mitteilungen und Nachrichten des Tages. Die Anzeige
  wechselt danach ohne erneuten Netzabruf.
- Zum nächsten Stundenbeginn/-ende und um Mitternacht wird neu
  gezeichnet, ohne Netzabruf: ein Alarm ohne Recht auf exakte Alarme (`AlarmManager.setWindow` mit einer Minute Fenster, kein
  `SCHEDULE_EXACT_ALARM`), der das Gerät nicht weckt. Für „Nächste Stunde“ rechnet `Rules.nextChange` den Zeitpunkt, an dem
  sich seine Zeilen ändern (`Present.nextChangeOf`, je Widget mit seinem Kind); für die anderen Widgets zählt jeder Stundenbeginn
  und jedes Stundenende (`Rules.nextBoundary`).
- Manche Hersteller (Xiaomi, Huawei, Samsung mit „Energiesparen“) beenden
  Hintergrundarbeit aggressiv. Wenn das Widget veraltet: in den Akku-Einstellungen
  der App „Nicht optimieren“/„Keine Einschränkungen“ wählen.

## Selbst bauen

Mit Android Studio (Meerkat 2024.3 oder neuer) den Ordner `android/` öffnen und
`app` starten (Handy per USB/WLAN-Debugging) oder eine APK erzeugen. Kommandozeile
(Android-SDK mit Plattform 35 nötig):

```bash
./gradlew assembleRelease -PversionName=2.0.0 -PversionCode=42   # ohne -P: 2.0.0-dev / 2
```

Die APK liegt danach in `app/build/outputs/apk/release/`.

Unit-Tests: `./gradlew test` (Kern und App). Mit laufendem Mock-Server (`python3 ../tools/mock_untis.py 8765`)
zusätzlich die Abruf-Tests gegen Schüler- und Eltern-Konto:
`./gradlew test -Duntis.mock=http://127.0.0.1:8765`.

## Technisches

- Datenkern als eigenes Modul `:core` (`core/src/main/kotlin/de/stundenplanwidget/app/core/`) – ohne
  Android-Abhängigkeiten (nur `java.*` und `org.json`), Port der Referenz `linux/untis.py` bzw.
  `linux/feste.py`: `Http.kt` (HTTPS, Fehler), `Session.kt` (Sitzung je Zugang), `Fetch.kt` (Abruf je Bereich),
  `Parse.kt`, `Rules.kt` (Tag, Doppelstunden, Listen, Übersicht), `Feste.kt` (Design), `Section.kt`
  (Bereiche), `Present.kt` (Widget-Inhalte, je Widget-Art ein Bildschirm), `Refresh.kt` (Abrufplan),
  `CacheJson.kt`, `Diagnose.kt` (anonymisierter Bericht, Port von `anonymize` in `linux/untis.py`) und
  `Texte.kt` (alle Texte, erzeugt aus `gemeinsam/texte.json`, siehe `docs/entwicklung/texte.md`). Die App
  (`app/`) enthält nur, was Android braucht: Widgets, Einstellungen, Schlüsselspeicher, Hintergrundabruf.
  Die Tests des Kerns (`core/src/test/`) laufen auf der normalen JVM und lesen die gemeinsamen Fälle in
  `gemeinsam/faelle/`; die Schmuckbilder kopiert Gradle aus `assets/decor/` in die App.
- Schnittstellen: WebUntis-JSON-RPC (`/WebUntis/jsonrpc.do`: Anmeldung, Stundenplan, Zeitraster,
  Klassenbucheinträge), REST (`/WebUntis/api/rest/view/v1/…` mit Bearer-Token und Tenant-Id:
  Kinder, Hausübungen, Tests, Mitteilungen) und ältere Endpunkte (`/WebUntis/api/…`) als Rückfall.
  Schulsuche über `schoolsearch.webuntis.com`.
- Zwischenspeicher je Zugang in `state-<id>.json` (App-Daten); Widget-Einstellungen
  (Kind, Position, Bereiche, Kompakt, Überfällige, Entschuldigte und Gelesene ausblenden) je Widget in den
  SharedPreferences.
- Passwörter: AES-GCM mit Schlüssel im Android-Keystore, Backup der App-Daten deaktiviert
  (`allowBackup=false` und `data_extraction_rules.xml`: weder Cloud-Sicherung noch Gerätewechsel
  nehmen App-Daten mit; die Zugänge werden auf dem neuen Gerät neu eingegeben).
- Eine Sitzung je Zugang (`SessionLock.kt`): der Hintergrundabruf, „Verbindung testen“ und „Diagnose erstellen“
  warten aufeinander; ein zweiter Zugang wartet nicht. Beim Ändern eines Zugangs bleibt das Passwortfeld leer
  („unverändert“) und legt nichts im Instance-State ab.
- Fehlerprotokoll `crash.txt` (privater App-Speicher, `filesDir`): Abstürze und abgefangene Fehler im Hintergrund,
  beim nächsten Start der App angezeigt (`CrashActivity`: „Kopieren“, „Teilen“) und nie von selbst verschickt.
  Es enthält Zeit, Version von App und Android, Gerätemodell sowie Typ und Stelle der Ausnahme (ohne deren
  Meldungstext) – nie Zugangsdaten oder Namen (SI-7). „Weiter“ in dieser Anzeige löscht die Datei; sie bleibt
  sonst liegen, auch wenn der Zugang entfernt wird, enthält aber nichts davon.
- Bei „Benutzername oder Passwort falsch“ bzw. „Schule nicht gefunden“ keine weiteren
  automatischen Anmeldeversuche (Schutz vor Kontosperre) – erst nach Änderung des Zugangs oder
  manuellem Aktualisieren.
- Nur HTTPS (SI-5). Die einzige Ausnahme ist der Mock-Server `tools/mock_untis.py` auf dem eigenen Rechner:
  `StundenplanApp` schaltet `Http.allowLocalHttp` nur ein, wenn die App selbst als debugbar gebaut ist
  (`FLAG_DEBUGGABLE`, also Debug-Build für die Tests); in einer Release-APK ist das Flag nie gesetzt, und es gibt
  keine Einstellung dafür.
- Abrufplan (`Refresh.kt`): automatisch frühestens 5 bzw. 10 Minuten nach dem letzten Versuch (nicht erst nach
  dem letzten Erfolg); nach einem Fehler wartet der nächste Versuch ebenfalls 5 Minuten.
- Keine Werbung, kein Tracking, keine weiteren Server außer WebUntis.
- Nächste Stunde (`WidgetKind.NEXT`): `Rules.nextLesson` rechnet Jetzt, Pause, Dann und Danach aus den gespeicherten Stunden und der
  Uhrzeit (Port von `next_lesson` in `linux/untis.py`; die Fälle `next_lesson`, `next_change` und `stand_text` aus
  `gemeinsam/faelle/regeln.json` besteht `FaelleRegelnTest`). Die Größe meldet der Startbildschirm (`NextSize.of`, Breite und
  Höhe in dp): unter 200 dp Höhe zwei Zeilen (Jetzt bzw. Pause und Dann, bei „Schluss für heute“ die Überschrift und Dann), sonst
  alle; unter 190 dp Breite (2 Zellen) steht die Beschriftung vor der Zeit statt in einer Spalte, ohne Lehrkraft, Entfall und
  Änderung in einer Zeile unter dem Fach („Dann ⇄ Vertretung“, ohne „statt …“ und Zeit, damit jede Zeile höchstens zwei Zeilen
  hoch ist und in 2×2 nichts abgeschnitten wird), ohne ⟳ ⚙ im Kopf. In den niedrigen Formen steht das Kind im Kopf („Max 1/2“,
  Tippen darauf wechselt es) statt in einer eigenen Zeile. Eine eigene Zeile (`RowType.NEXT`, `layout/next.xml`) in der gemeinsamen Liste. Der Text der Widget-Auswahl
  ist `widgetart_naechste_stunde_info` (wie in der Einrichtung und auf iPhone und Mac).
- Stand in allen Widgets: `Rules.standText` – „Stand 09:12“, gestern „Stand gestern 16:30“, früher „Stand 12.12. 16:30“.
- Listen der Widgets (`WidgetRenderer.setList`): ab Android 12 (API 31) direkt als
  `RemoteViews.RemoteCollectionItems`, davor über `WidgetListService`. Der Intent-Weg wird auf neuen
  Android-Versionen vom System im App-Prozess asynchron umgewandelt (ServiceCollectionCache); endet der Prozess
  vorher (Job, Receiver, Dienst fertig, Prozess eingefroren), bleiben Updates Minuten hängen oder gehen verloren
  (Android 17, einige Widgets veraltet). Nicht zurückbauen.

## Einschränkungen

- Schulen mit reiner SSO-Anmeldung (Microsoft, Google, IServ …) werden nicht
  unterstützt – es braucht ein WebUntis-Passwort.
- Was ein Konto sieht, legt die Schule fest. Gesperrte Bereiche erscheinen im Widget als
  „Keine Berechtigung …“. Ist der Schülerplan gesperrt, kann beim Zugang eine Klasse eingetragen
  werden (dann wird der Klassenplan gezeigt).
- Einige Antwortfelder (Kinderliste, Hausübungen für Eltern, Klassenbucheinträge) sind aus
  Open-Source-Clients erschlossen und nicht an jeder Schule geprüft.
- Kindwechsel per Wischen ist mit Android-Widgets nicht zuverlässig möglich – dafür gibt es ◀ ▶.
- Ab Android 12 folgen Akzentfarben des Designs dem Hell/Dunkel-Wechsel sofort, auf älteren
  Geräten erst beim nächsten Neuzeichnen (spätestens zur nächsten Stunde bzw. um Mitternacht).
