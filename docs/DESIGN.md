# Entwurf: Daten, Regeln und Widgets

Gilt für alle Plattformen. **Referenzimplementierung ist `linux/untis.py`** – Android
(`android/…/core/`), iPhone und Mac (beide `ios/Core/`; der Mac nimmt denselben Kern über einen Verweis) und Windows (`windows/src/`) setzen dieselben Regeln um. Wer Logik ändert,
ändert sie überall (und in den Tests).

## Zugänge und Kinder

- Beliebig viele **Zugänge** (Server, Schule, Benutzer, Passwort, optional Klasse). Ein Zugang ist
  ein Schülerkonto (liefert ein Kind: sich selbst) oder ein Eltern-Konto (liefert alle verknüpften Kinder).
- **Kind** = `(Zugang, Schüler-ID)`, Anzeigename aus WebUntis (umbenennbar), Klasse aus dem Stundenplan.
- Jedes Widget hat eine **Kindwahl**: ein bestimmtes Kind oder „alle“.
  - „alle“ bei Stundenplan/Hausübungen/Tests/Klassenbucheinträgen/Abwesenheiten/Sammel: **wechseln** zwischen den Kindern
    (Android/Windows/iPhone/Mac: Pfeile ◀ ▶ im Kopf bzw. Tippen (Mac: Klicken, auch Mausrad) auf den Namen; Conky: automatisch alle N Sekunden).
  - „alle“ bei der Übersicht: alle Kinder **gemeinsam** in einer Liste, jeweils mit Vorname.
  - Mitteilungen gehören zum Zugang: „alle“ = alle Zugänge zusammen, ein Kind = sein Zugang (kein Wechsel).
- Mehrere Widgets gleichzeitig sind möglich, z. B. eins pro Kind.

## Abruf (pro Zugang, seriell, eine Sitzung)

WebUntis erlaubt pro Konto nur **eine** Sitzung. Deshalb:

1. JSON-RPC `authenticate` → `sessionId`, `personId`, `personType`.
2. `GET /WebUntis/api/token/new` mit Cookie `JSESSIONID=…; schoolname=_<base64(schule)>` → JWT (Klartext).
3. REST-Aufrufe mit `Authorization: Bearer <jwt>`, demselben Cookie und `Tenant-Id` (aus
   `GET api/rest/view/v1/app/data` → `tenant.id`; dieser eine Aufruf ohne Tenant-Id).
   401 → einmal je Sitzung abmelden, neu anmelden und wiederholen (nicht je Bereich); ein weiteres 401 ist ein
   Fehler dieses Bereichs. Scheitert die Neuanmeldung, ist das ein Fehler des ganzen Zugangs. 403 = keine
   Berechtigung (nicht neu anmelden).
4. Ältere Endpunkte (`/WebUntis/api/…`) nur mit Cookie.
5. Am Ende JSON-RPC `logout`.

| Bereich | Quelle (zuerst) | Rückfall | Kind-Auswahl |
|---|---|---|---|
| Kinder | `GET api/rest/view/v1/timetable/menu` → `dependents[type=STUDENT].resource{id,displayName}`; sonst `myTimetable` | `app/data` → `user.students[]`; sonst Schülerkonto = `personId` | – |
| Stundenplan | JSON-RPC `getTimetable` Element `{id: Kind, type: 5}`, heute … +13 Tage (bei Fehler -7004/-8507 kürzer) | mit eingetragener Klasse: Element `{id, type: 1}` | Element-ID |
| Zeitraster | JSON-RPC `getTimegridUnits` | ohne Stundennummern | – |
| Hausübungen | `POST api/rest/view/v1/classreg/homework/list` `{classId, teacherId:null, subjectId:null, dateRange:{start,end}, dateRangeType:"WEEK"}`, −7 … +28 Tage | bei 400/403/404/405: `GET api/homeworks/lessons?startDate&endDate` (yyyymmdd; Fach über `lessons[].subject`) | `classId` = Klasse des Kindes |
| Tests | `GET api/rest/view/v1/exams?start&end&withDeleted=false`, heute … +42 Tage | bei 400/403/404/405: `GET api/exams?startDate&endDate&klasseId&withGrades=false` | filtern nach `students[].id` bzw. `assignedStudents[].id`, sonst Klasse |
| Abwesenheiten | `GET api/classreg/absences/students?startDate&endDate&studentId&excuseStatusId=-1`, −60 … 0 Tage | – | `studentId` |
| Klassenbucheinträge | `GET api/classreg/classregevents?startDate&endDate&studentId` (Weboberfläche, Sitzungs-Cookie) → `data.rows[]`, −60 … 0 Tage | bei 400/403/404/405: JSON-RPC `getClassregEvents {startDate, endDate, element:{id, type:5}}` (bei -32602/-32600 ohne `element`, nach `studentid` filtern); meldet auch der -32601: „nicht freigegeben“ | `studentId` (Zeilen mit anderer `studentId` fallen weg, ohne bleiben sie) / Element / `studentid` |
| Mitteilungen | `GET api/rest/view/v1/messages` → `incomingMessages[]` | – | pro Zugang |
| Nachrichten des Tages | `GET api/public/news/newsWidgetData?date=yyyymmdd` → `messagesOfDay[]` | – | pro Zugang |

- Fehler eines Bereichs werden **pro Kind und Bereich** gespeichert und im Widget angezeigt; die
  anderen Bereiche laufen weiter. Abwesenheiten (`absences`) und Klassenbucheinträge (`classreg`) sind
  getrennte Bereiche mit eigenem Fehler; beide landen in derselben Liste `classreg` (Art `absence`,
  `late`, `entry`). Mitteilungen: Fehler pro Zugang (`messages_error`). Klassenbucheinträge werden vor den
  Abwesenheiten abgerufen. Von einer Klassenbuch-Zeile zeigt das Widget Datum (`createDate`), Grund
  (`eventReasonName`, leer: `categoryName`), Text (`text`) und Fach (`subjectName`); wer sie angelegt oder bestätigt hat,
  zeigt es nicht, und es bestätigt nie einen Eintrag.
- **Anzeige eines Fehlers (alle Plattformen gleich):** Ein Bereich mit Fehler zeigt zuerst seinen Hinweis (Leertext)
  bzw. seine Liste und darunter die rote Zeile „⚠ Bereich: Fehler“; im Sammelwidget gilt das je Abschnitt. Nur ein
  Stundenplan ohne eine einzige Stunde zeigt statt des Hinweises nur die Fehlerzeile. Ein Bereich, den die Schule nicht
  freigibt (`CLASSREG_NOT_OFFERED`: Web-Abruf abgewiesen **und** JSON-RPC `-32601`), ist nie ein Fehler; ein
  Verbindungsfehler bleibt einer (letzte Daten bleiben, kein Rückfall). Im Fuß stehen die Fehler aller Zugänge, höchstens zwei Zeilen,
  in jedem Widget.
- **Letzte Daten bei Verbindungsfehler:** Antwortet der Server in einem Bereich nicht (keine Verbindung,
  Zeitüberschreitung, HTTP 5xx), bleiben die letzten Daten dieses Bereichs stehen und der Fehler kommt dazu. Eine
  Absage des Servers (403, nicht freigegeben) leert den Bereich wie bisher. Kann die Kinderliste nicht geholt
  werden (kein Netz, 5xx) oder scheitert die Neuanmeldung, ist das ein Fehler des ganzen Zugangs: alle alten Daten
  bleiben, dazu der Fehler. 403/404 oder eine unerwartete Antwort bei einem Weg der Kinderliste führen zum nächsten
  Weg.
- **Unerwartete Antwort:** Lässt sich aus einer Antwort nichts lesen (weder Objekt noch Liste, nicht JSON – zum Beispiel
  eine HTML-Seite statt JSON, wie sie eine geänderte Schulversion liefert –, ein Tag, den es nicht gibt, eine Ausnahme beim
  Auslesen), ist das ein Fehler dieses Bereichs mit dem Text „Unerwartete Antwort.“; die anderen Bereiche laufen weiter.
  Ist die WebUntis-Version der Schule bekannt, steht sie dabei: „Unerwartete Antwort – mit WebUntis 2027.5.4 nicht
  geprüft.“ (auch bei „kein JSON“; dort entfällt dann der Hinweis auf die Server-Adresse, denn der Server hat ja
  geantwortet). Das gilt nur für Antworten, die sich nicht lesen lassen – nicht für Verbindungsfehler, 401/403 und „nicht
  freigegeben“ – und nur im Widget; die Diagnose behält den festen Text („Unerwartete Antwort.“, „… – kein JSON.“). Die Version ist eine Information, keine
  Bedingung: nichts wird gesperrt oder abgelehnt. Ein Kind ohne Namen heißt „Kind“ mit seiner Nummer.
- **Mitteilungen:** Scheitern die Mitteilungen, kommen die Nachrichten des Tages trotzdem, dazu der Fehler der
  Mitteilungen. Fehlen die Nachrichten des Tages, ist das kein Fehler (nicht jede Schule bietet sie an). Bei einem
  Verbindungsfehler bleiben die letzten Mitteilungen, die Nachrichten des Tages nie (sie gelten nur für heute).
- Anmeldefehler gelten für den ganzen Zugang. Bei `-8504` (Passwort falsch) und `-8500` (Schule falsch)
  **keine automatischen Wiederholungen** bis zur Änderung der Einstellungen oder manuellem Aktualisieren.
- Klasse des Kindes = häufigste `kl`-Angabe in seinem Stundenplan (`classId`, `className`).

Feldzuordnung (Parser in `untis.py`): `parse_lesson`, `parse_homework`, `parse_exam_rest`,
`parse_exam_legacy`, `parse_absence`. Datumsangaben können als `20261207`, `"20261207"`,
`"2026-12-07"` oder `"2026-12-07T08:00…"` kommen (`parse_date`, `parse_time`); HTML wird entfernt.

**Stand der Absicherung:** Anmeldung, Token, Tenant-Id und die Pfade stammen aus aktuellen
Open-Source-Clients. Einige Antwortfelder (Kinderliste, Hausübungen für Eltern, Klassenbucheinträge)
sind erschlossen. `stundenplan.py diagnose` speichert anonymisierte echte Antworten zum Abgleich.

## Version der Schule

Beim Abruf eines Zugangs liest das Widget einmal die **WebUntis-Version** der Schule: ein `GET` der Startseite
`/WebUntis/?school=…` (ohne Cookie); sie steht in den Adressen der Skripte (`…/WebUntis/static/2027.5.4/…`), gelesen mit
`static/([0-9]{4}\.[0-9]{1,4}\.[0-9]{1,4})`. Scheitert der Abruf oder steht keine Version darin, ist das kein Fehler:
die Version ist dann „unbekannt“. Sie steht im Zwischenspeicher je Zugang (`serverVersion`), im Verbindungsbericht
(„WebUntis-Version: 2027.5.4“ bzw. „WebUntis-Version: unbekannt“, nach den Mitteilungen) und in der Diagnose (`serverVersion`
je Zugang, `""` = unbekannt; nur Ziffern und Punkte, SI-7).

## Regeln

- **Stundenplan-Tag** (`pick_day`): heute, solange die letzte nicht entfallene Stunde läuft (entfallen
  alle: die letzte überhaupt), sonst der nächste Tag mit Stunden. Titel „Heute“/„Morgen“/Wochentag.
- **Doppelstunden** (`merge`): gleiche Stunde direkt danach oder nach ≤ 25 min Pause zusammenfassen.
- **Hausübungen** (`homework_view`): offene mit Fälligkeit ≥ heute nach Datum, danach erledigte.
  Hervorgehoben: fällig heute/morgen.
- **Tests** (`exams_view`): ab heute nach Datum/Uhrzeit. Hervorgehoben: in ≤ 3 Tagen.
- **Tests in kleiner Größe** (`exams_week`, Karte „klein“ unter Windows, Rechteck und Kreis am Sperrbildschirm des iPhones): der nächste
  Test (der erste von `exams_view`) und die Zahl der Tests „diese Woche“ – vom heutigen Tag bis zum Sonntag, der nächste mitgezählt.
  Ab Samstag zählt schon die kommende Woche (bis zu deren Sonntag, `school_week_end`). Es zählen Kalendertage: Ferien und
  Feiertage haben keine Sonderregel, liegt nichts in der Woche, ist die Zahl 0 und die Zeile fehlt.
- **Hausübungen in kleiner Größe** (`homework_soon`): die noch offenen, die bis morgen fällig sind (aus `homework_view`, mit den
  überfälligen zuerst, wenn die Einstellung „Überfälliges“ an ist), und die Zahl der offenen, die danach bis Freitag fällig sind
  (`school_friday`: der Freitag dieser Woche, ab Samstag der der kommenden Woche). Erledigte zählen nicht. Ist Freitag schon morgen
  oder vorbei, ist die Zahl 0 und die Zeile fehlt. Ferien haben keine Sonderregel (Kalendertage). Ist nichts bis morgen fällig,
  steht „Nichts bis morgen“. Fälle: `gemeinsam/faelle/regeln.json` (`exams_week`, `homework_soon`); Windows und
  das iPhone (`Rules.examsWeek`, `Rules.homeworkSoon` im Swift-Kern, Sperrbildschirm GU-9) setzen sie um. Plattformgrenze: Linux, Mac und Android haben keine kleine Form für Tests und Hausübungen und brauchen
  `exams_week` und `homework_soon` nicht (Android hat „Nächste Stunde“ klein, Tests und Hausübungen nicht).
- **Klassenbucheinträge** (`classreg_view`): letzte 30 Tage, neueste zuerst; Grund, Fach, Text.
- **Abwesenheiten** (`classreg_view` ohne Einträge): letzte 30 Tage, neueste zuerst; Abwesenheiten
  und Verspätungen mit Status (entschuldigt/offen; offen = rot). Einstellung je Widget „Entschuldigte
  ausblenden“ (3, 7, 14 Tage oder nie; Vorgabe 7, auch wenn die Einstellung fehlt): weg fällt nur, was
  entschuldigt ist (`excused == true`) und dessen Datum vor heute − N Tagen liegt. Offene, solche ohne
  Angabe und Klassenbucheinträge bleiben.
- **Mitteilungen** (`messages_view`): Nachrichten des Tages zuerst, dann Mitteilungen neueste zuerst –
  ungelesene immer, gelesene der letzten 30 Tage; ungelesene und Nachrichten blau. Einstellung je Widget
  „Gelesene ausblenden“ (3, 7, 14 Tage oder nie; Vorgabe 14, auch wenn die Einstellung fehlt): weg fallen
  nur gelesene Mitteilungen, deren Datum vor heute − N Tagen liegt (WebUntis liefert kein Lesedatum).
- Ohne Einträge heißt es bei aktivem Ausblenden „Keine aktuellen Abwesenheiten.“ bzw. „Keine neuen
  Mitteilungen.“, bei „nie“ „… in den letzten 30 Tagen.“. Die Übersicht kennt beide Einstellungen nicht.
- **Übersicht** (`overview`, max. 12 Einträge):
  1. Nachrichten des Tages (heute), ungelesene Mitteilungen
  2. Stundenplanänderungen (Entfall, Vertretung, Raumänderung, Änderung) heute (noch nicht vorbei) bis +3 Tage
  3. Tests heute bis +14 Tage
  4. offene Hausübungen, fällig heute bis +3 Tage
  5. Klassenbucheinträge und Abwesenheiten der letzten 7 Tage
  Sortierung: Heutiges/Kommendes nach (Datum, Priorität, Uhrzeit); Vergangenes (Klassenbucheinträge,
  Abwesenheiten) danach, neueste zuerst. Prioritäten: Nachricht 0, Mitteilung 1, Entfall/Test 2,
  Änderung/Hausübung 3, Klassenbucheintrag/Abwesenheit 4.
- Datumsangaben in Listen: „heute“, „morgen“, „gestern“, sonst „Mo 07.12.“.

## Widgets

| Widget | Inhalt |
|---|---|
| Stundenplan | wie bisher: Tag mit Stunden, Änderungen markiert |
| Hausübungen | Fälligkeit, Fach, Text; erledigte ausgegraut mit ✓ |
| Tests | Datum, Uhrzeit, Fach, Art, Stoff, Raum |
| Klassenbucheinträge | Datum, Grund, Fach, Text |
| Abwesenheiten | Datum, Art (Abwesend/Verspätung), Grund, Uhrzeit, Status |
| Mitteilungen | ★ Nachricht des Tages, ✉ Mitteilung: Datum, Betreff, Absender, Vorschau |
| Sammel | Bereiche nach Wahl (Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen; keine Wahl = alle), immer als Liste: die Bereiche untereinander, je mit Abschnittsüberschrift (Namen wie in den Einstellungen, Stundenplan mit Tag: „Stundenplan – Heute (Mo, 09.11.)“); der Stundenplan vollständig, jeder andere Bereich höchstens 3 Einträge, darunter „+ N weitere“ (`list_cut` und `more_text` in `linux/untis.py`, auf allen Plattformen mit denselben Testfällen); Kopf: mit Kinderzeile „Heute“ und Datum, sonst Vorname und Datum. „Kompakt – eine Zeile je Stunde“ ist beim Sammelwidget auf allen Plattformen für neue Widgets vorgegeben (aus beim Stundenplan-Widget) |
| Übersicht | das Wichtigste (siehe oben), Symbole ★ Nachricht, ✉ Mitteilung, ✗ Entfall, ⇄ Änderung, ✎ Test, ☐ Hausübung, ⚑ Abwesenheit, ☰ Klassenbucheintrag |
| Nächste Stunde | Jetzt, Pause, Dann und Danach aus Stundenplan und Uhrzeit (siehe „Nächste Stunde“); Kind wie beim Stundenplan |

**Stand** (`stand_text(abruf, jetzt)`, **alle** Widgets auf allen Plattformen): der Zeitpunkt des letzten Abrufs, bei mehreren
Zugängen der älteste. Am selben Kalendertag wie `jetzt` „Stand 09:12“ (`status_stand`), am Tag davor „Stand gestern 16:30“
(`status_stand_gestern`), früher „Stand 12.12. 16:30“ (`status_stand` mit `TT.MM. HH:MM`); ein Abruf in der Zukunft zählt als
heute; ohne Abruf kein Stand. Der zweite Wert (`ab_dem_Vortag`) ist wahr ab gestern. Gezählt wird nach Kalendertagen, nicht
nach 24 Stunden. Läuft gerade ein Abruf, steht stattdessen „Aktualisiere …“. Fälle: `stand_text` in `regeln.json`.

Farben: Entfall/offen rot, Änderung/bald fällig orange, Test violett, laufend/Überschriften blau,
vergangen/erledigt ausgegraut. Die Werte (hell/dunkel) und die Bausteine stehen in der
[Gestaltung](gestaltung/README.md).

## Nächste Stunde

Referenz: `next_lesson` und `next_change` in `linux/untis.py`; Testfälle `next_lesson` und `next_change` in
`gemeinsam/faelle/regeln.json` (die Stunden der Fälle stehen in `next_lesson_plaene`), Texte `naechste_*` in
`gemeinsam/texte.json`. Konzept: `konzepte/erledigt/sperrbildschirm.md`. Das Widget beantwortet „was ist jetzt, wohin
geht es als Nächstes?“ für ein Kind. Es rechnet **nur aus den geladenen Stunden und der Uhrzeit** und braucht für den
Wechsel von einer Stunde zur nächsten keinen neuen Abruf.

**Eingabe:** die Stunden des Kindes (alle geladenen Tage), `jetzt` (Datum und Uhrzeit, auf die Minute: eine Stunde läuft
von ihrem Beginn bis zu ihrem Ende, `Beginn ≤ Minute < Ende`), Kurz- oder Langnamen, optional der Zeitpunkt des letzten
Abrufs. Zuerst `merge` auf alle Stunden ab heute (Doppelstunden sind eine Stunde), Stunden vor heute zählen nicht.

**Schultag:** ein Tag mit mindestens einer **stattfindenden** (nicht entfallenen) Stunde. Ein Tag, an dem alles
entfällt, ist keiner. Der heutige Schultag ist aus, sobald die letzte stattfindende Stunde zu Ende ist (wie bei
`pick_day`; nur zählt ein Tag ohne stattfindende Stunde nicht).

**„Kommende“ Stunden** (`ahead`): in der Zeit geordnet, entfallene eingeschlossen: die Stunden des heutigen Schultags, die
noch nicht begonnen haben (`Beginn > Minute`), danach alle Stunden der folgenden Schultage. Ist heute kein Schultag oder
er aus, beginnen sie mit dem nächsten Schultag. **Dann** ist die erste kommende Stunde (auch wenn sie entfällt).
**Danach** ist die nächste kommende Stunde **desselben Tages** – entfällt Dann, die nächste **stattfindende**
desselben Tages (so steht die Stunde, die wirklich stattfindet, immer da). Gibt es keine, fehlt die Zeile.

**Zustand** (`state`) und Zeilen:

| Zustand | wann | Überschrift (`head`) | Zeilen |
|---|---|---|---|
| `before` | heutiger Schultag, vor dem Beginn der ersten stattfindenden Stunde | – | Dann, Danach |
| `now` | eine stattfindende Stunde läuft | – | Jetzt, Dann, Danach |
| `pause` | heutiger Schultag, nicht vor der ersten, keine läuft (auch mitten in einer entfallenen Stunde) | – | Pause, Dann, Danach |
| `after` | heute war Schultag und ist aus | „Schluss für heute“ | Dann, Danach (des nächsten Schultags) |
| `none` | heute kein Schultag, es kommt einer | „Keine Stunden bis <Tag>“, <Tag> wie `day_label` („morgen“, „Do 07.01.“) | Dann, Danach |
| `none` | keine kommende Stunde (die geladenen 14 Tage sind leer, auch nur Vergangenes) | „Keine Stunden in den nächsten zwei Wochen.“ (`leer_stundenplan`) | – |

War heute Schultag und sind die 14 Tage danach leer, steht nur „Schluss für heute“.

**Zeile** (`NextRow`): `key` (`now`, `pause`, `next`, `after`), `label` („Jetzt“, „Pause“, „Dann“, „Danach“), `subject`,
`teacher`, `room` (wie `compact_line`: Kurz- oder Langname mit dem anderen als Ersatz; Lehrkraft ebenso, Raum
`room` sonst `roomLong`), `room_accent` (`change` bei geändertem Raum, nicht bei Entfall), `strike` (Entfall), `sign`,
`change`, `when`, `date`, `start`, `end` (Beginn und Ende als hhmm, zum Beispiel 950). Die Pause hat nur `when`, `date` (heute) und `start` = Beginn der nächsten
**stattfindenden** Stunde.

- **Änderungen tragen immer Zeichen und Wort** (Grundsatz 3 des Konzepts, auch wo Farbe möglich ist): `sign` ist
  `symbol_entfall` (✗) mit `change` „Entfall“ (`tag_entfall`), oder `symbol_aenderung` (⇄) mit `change` aus: Raum – „Raum
  112 statt 105“ (`naechste_raum_statt`; ohne bisherigen Raum oder bei gleichem Raum „Raumänderung“), Lehrkraft – „Vertretung
  statt MUE“ (`naechste_vertretung_statt` mit `teacherOrg`; ohne sie „Vertretung“), nur Unregelmäßigkeit – „Änderung“;
  mehrere mit „, “ (Raum vor Lehrkraft). Entfall geht vor Änderung. Eine Prüfung (`lsType == "ex"`) ist keine Änderung.
- **`when`** (nur wo es nicht aus dem Zusammenhang folgt): Jetzt „2. Stunde, bis 09:35“ (`naechste_stunde_bis`; bei einer
  Doppelstunde „1–2. Stunde, bis 09:35“, ohne Stundennummer „bis 09:35“, `naechste_bis`); Pause „bis 09:50“; Dann und
  Danach an einem **anderen Tag** „morgen 07:50“ bzw. „Do 07.01. 07:50“ (`naechste_tag_beginn`, Tag wie `day_label`);
  **vor der Schule** „1. Stunde 07:50“ (`naechste_stunde_beginn`, ohne Stundennummer „07:50“); sonst leer.
- **Darstellung** (jede Plattform nach ihren Möglichkeiten, Grundsatz 7: Farben, Designs und Feste wie in den anderen Widgets):
  Jetzt mit dem Hintergrund der laufenden Stunde (`now`); ⇄ und Raum im Raumwechsel in `change` (orange), ✗, „Entfall“ und
  das durchgestrichene Fach in `cancel` (rot). Kleine Formen zeigen weniger Zeilen (Klein: Jetzt und Dann, Pause statt
  Jetzt), die Reihenfolge bleibt.
- **Gleich auf allen Plattformen** (Abgleich zu #173): Die Überschrift („Schluss für heute“, „Keine Stunden bis …“) steht **fett
  in `ink`**, nicht in `accent`. Gibt es keine Zeilen dazu („Schluss für heute“ allein, „Keine Stunden in den nächsten zwei
  Wochen.“), steht dieselbe fette Überschrift, kein gedämpfter Hinweis. Die Beschriftungen „Jetzt“, „Pause“, „Dann“ und „Danach“
  stehen alle in `muted`; die laufende Stunde zeigt der Hintergrund `now` und der Balken. Der Balken folgt der Regel aller
  Stundenzeilen ([Gestaltung](gestaltung/README.md)): ein Status (Entfall rot, Änderung orange) geht vor „läuft“ (blau). Kleine iPhone-Form: das
  Schmuckbild eines Festes steht rechts in der Kindzeile (neben dem Titel ließe es für „Nächste Stunde“ keinen Platz); ohne
  Kindzeile (ein Kind) entfällt es dort.

**Stand:** wie in jedem Widget (Regel „Stand“ unter „Widgets“, `stand_text`); `stand_old` ab dem Vortag. Die kleinen Formen
zeigen den Stand nur dann; ohne bekannten Abruf bleibt er leer. „Ohne Netz“ ist kein eigener Zustand: die Stunden laufen aus dem
Speicher weiter. Fehler (Anmeldung nötig …) zeigt jede Plattform nach ihren Regeln für Fehler eines Bereichs.

**Zeitpunkt des nächsten Wechsels** (`next_change(stunden, jetzt)`, für Wecker und Timeline-Einträge): der erste
Beginn oder das Ende einer Stunde **von heute** nach `jetzt` (auf die Minute), ab dem sich Zustand, Überschrift oder Zeilen
ändern; gibt es keinen, Mitternacht des nächsten Tages („morgen“, „Stand gestern“ wechseln dann). Der Wechsel gilt ab der
vollen Minute. Wer die Anzeige plant, rechnet `next_lesson` für jeden dieser Zeitpunkte voraus, ohne zu laden.

## Sperrbildschirm (iPhone)

Das iPhone zeigt am Sperrbildschirm drei einfarbige Formen, die das System passend zum Hintergrundbild tönt (`Lock.card` im Swift-Kern
`ios/Core/…/Lock.swift`, Views in `ios/Shared/LockViews.swift`; Tests `LockTests`). Weil es keine Farbe gibt, trägt jede Änderung ein Zeichen: ⇄
(Raum oder Lehrkraft), ✗ für Entfall (Grundsatz 3); das Wort „Entfall“ steht dazu nur im Rechteck von „Nächste Stunde“ („✗ Deutsch · Entfall“). In allen anderen Formen reicht der Platz nicht: dort steht nur das Zeichen (Plattformgrenze). Es gibt nur „Nächste Stunde“, Stundenplan, Tests und Hausübungen
(SBE-5) – nie Klassenbuch, Abwesenheiten, Mitteilungen, Übersicht und Sammel, weil jeder sie sieht, der das Gerät in die Hand nimmt. Der
Vorname steht nur im Rechteck und nur bei mehreren Kindern (SBE-6); Fehler stehen nur als kurzer Satz („Fehler – in der App öffnen“, ohne
Konto oder Server), der Stand nur ab dem Vortag. Die Zeilen sind höchstens drei, Hinweiszeilen (Stand, Fehler) fallen bei zu wenig
Platz als Erstes weg.

**Reihenfolge in kleinen Formen** (iPhone am Sperrbildschirm und Karte „klein“ unter Windows, gleich auf beiden): zuerst der Inhalt, dann die
Fehlerzeile. Bei „Nächste Stunde“ haben Jetzt und Dann Vorrang, bei Stundenplan, Tests und Hausübungen mindestens ein Eintrag; die Fehlerzeile
steht nur, wenn danach noch Platz ist, sonst entfällt sie. Dass die Daten alt sind, zeigt dann der Stand ab dem Vortag (Plattformgrenze: am iPhone fällt er als Hinweiszeile mit der Fehlerzeile weg, unter Windows bleibt er). Mittlere und große Karten
lassen eine Fehlerzeile nie weg. Der Satz ist überall derselbe (`sperr_fehler`), ohne Konto, Server und Text von WebUntis.

Plattformgrenzen am Sperrbildschirm: Das Rechteck von „Nächste Stunde“ zeigt weder Lehrkraft noch Stundennummer der laufenden Stunde (die Nummer steht nur in „1. Stunde 08:00“ vor der Schule); Tests stehen ohne Uhrzeit.

Die Karte „klein“ unter Windows zeigt dasselbe wie das Rechteck, das **Fach fehlt nie und steht ungekürzt**: Stundenplan je Zeile Nummer, Fach und Raum (ein Entfall mit ✗ und rot durchgestrichenem Fach statt der Marke, eine Änderung mit ⇄ hinter dem Raum, der Beginn nur, wenn er in jeder Zeile neben dem Fach Platz hat); Tests Tag, Fach und Art ohne Uhrzeit (reicht die Höhe nicht, fällt zuerst die Art weg, nie das Fach).

| Art | Rechteck (accessoryRectangular) | Kreis (accessoryCircular) | Zeile über der Uhr (accessoryInline) |
|---|---|---|---|
| Nächste Stunde | In der Stunde: „Jetzt Mathematik · 204“, „bis 09:35, dann“, „Englisch · 112 ⇄“. In der Pause: „Pause bis 09:50“, „dann“, die nächste Stunde. Vor der Schule: „1. Stunde 08:00“, die Stunde, „Danach …“. Nach Schluss und in den Ferien: die Überschrift („Schluss für heute“, „Keine Stunden bis …“), die Zeit, die nächste Stunde | „Dann“ (oder „morgen“, der Wochentag), Kürzel des Fachs, Raum und ⇄ (bei Entfall ✗) | „E 09:50 · 112 ⇄“, bei Entfall „✗ E 09:50“, am anderen Tag „E morgen 07:50 · 112“ |
| Stundenplan | „Stundenplan ab 3.“ (am anderen Tag „Stundenplan morgen ab 1.“, sonst mit dem Wochentag; bei einer Doppelstunde nur die erste Nummer: „ab 1.“), die erste Stunde mit Raum, darunter bis zu zwei weitere ohne Raum; die Stunden sind die, die noch laufen oder kommen (`pick_day`) | – | – |
| Tests | „Test Mi 09.12.“ (Tag wie `day_label`), „Fach · Art“, „n diese Woche“ (`exams_week`; fehlt bei 0) | „Tests“, n, „Woche“ | – |
| Hausübungen | „Hausübungen bis morgen“, je Hausübung bis morgen ihr Fach (höchstens drei, dann „+ N weitere“; zwei im selben Fach stehen zweimal, so zählen Zeile und Kreis dieselben Einträge) oder „Nichts bis morgen“, bei Überfälligem „n überfällig“ (ohne Farbe ein Wort, nur mit der Einstellung „Überfälliges“), „n bis Freitag“ (`homework_soon`; fehlt bei 0) | „HÜ“, Zahl bis morgen (Einträge, wie die Zeile), „morgen“ | – |

Die Anzeige wechselt wie am Startbildschirm: ein Eintrag je Stundenwechsel und um Mitternacht, ohne Abruf.

## Größe und Bildschirme (Desktop)

Windows, Mac und Linux. Die Regeln rechnet die Python-Referenz (`linux/konfig.py`, `linux/bildschirm.py`,
`linux/widgets.py`); die Fälle stehen in `gemeinsam/faelle/anordnung.json` (`groesse`, `bildschirme`, `anordnung`).

- **Größe je Widget** (`scale`, in der Widget-Definition): 70 bis 130 Prozent in Schritten von 5, Vorgabe 100; fehlt der
  Wert, gilt 100. Zahlen außerhalb oder zwischen den Schritten werden beim Lesen zum nächsten Fünfer gerundet (halbe auf,
  dann auf 70 bis 130 begrenzt), Nicht-Zahlen zählen als 100 (`norm_scale`). Eingestellt wird nur im Menü des Widgets
  („Größer“, „Kleiner“, „100 %“) und im Einstellungsfenster, nicht durch Ziehen an einer Ecke; Ziehen am rechten Rand
  ändert nur die Breite. Android und iPhone haben keine Größe: dort bestimmt das System.
- **Was wächst:** Schrift, Zeilenhöhe, Abstände, Rundung und Breite gemeinsam. Die Breite in Pixeln bleibt der
  Grundwert, angezeigt wird Breite × Größe. Der Umbruch bleibt gleich: Kürzungen, „+ N weitere“ und die Zeilen
  entstehen in Standardmaßen, erst dann wird skaliert.
- **Runden** (`scaled`, Fälle `groesse.pixel`): Wert × Prozent ÷ 100, Halbes nach oben, bei negativen Werten
  gespiegelt; Ergebnis ganze Pixel.
- **Fenstergröße auf dem Schreibtisch** (`window_scaled`, Fälle `fenster`): `round_half_up(Grundwert × Größe/100 × Maßstab/100)`,
  **einmal** gerundet, für Breite und Höhe – nicht erst mit der Größe und dann noch einmal mit dem Maßstab (352 × 130 % ×
  150 % ergibt 686, zweimal gerundet 687). Der Maßstab ist der des Bildschirms, auf dem das Widget steht (Linux: immer 100,
  Windows: aus der DPI dieses Bildschirms, `round_half_up(dpi × 100 / 96)` Prozent, Mac: immer 100, siehe Abweichung „Größe und Bildschirme (Mac)“). Rand und
  Abstand zwischen Widgets sind 24 px × Maßstab des Bildschirms (`round_half_up`) und werden nicht noch einmal mit der Größe
  des Widgets skaliert.
- **„Mitte“:** die Gruppe steht mittig im Arbeitsbereich: `x(Fenster) = Arbeitsbereich.x + floor((Arbeitsbereich.Breite −
  Summe) / 2) + Platz in der Gruppe`, mit Summe = Breiten der breitesten Fenster je Spalte plus Abstände (Fälle
  `mitte_ungerade_summe`, `mitte_ungerade_breite`). Links und rechts: Abstand `Rand` zur linken beziehungsweise rechten Kante
  des Arbeitsbereichs.
- **Umbruch:** eine Spalte bricht um, wenn die untere Kante des nächsten Fensters tiefer läge als die untere Kante des
  Arbeitsbereichs minus Rand (der Rand oben steht schon in der Lage des Fensters); eine Zeile oder ein Block bricht um,
  sobald die Fenster mit Abständen und dem Rand links und rechts nicht mehr in die Breite des Arbeitsbereichs passen, mit
  höchstens so vielen Spalten, wie hineinpassen. Der Arbeitsbereich ist der Bildschirm ohne Leisten (Fälle: `arbeitsbereich`).
- **Einstellungen:** `scale` je Widget (ganze Zahl, 70 bis 130, Vorgabe 100, fehlt: 100) und `screen` in der allgemeinen
  Einstellung neben `layout` (Bildschirm-Schlüssel, Vorgabe `""` = Hauptbildschirm); Linux und Mac merken sich zusätzlich `screenNr` (die
  Nummer nur für die Anzeige). Der Arbeitsbereich ist das Rechteck, das der Kern bekommt: Mac rechnet die y-Achse um
  (`y = Hauptbildschirm.maxY − y`, für den Arbeitsbereich wie für die Ecken; das Ergebnis `frei` ist `null`), Windows braucht
  dafür Per-Monitor-DPI v2 (`Program.cs`, `Monitore.cs`); Windows meldet Lage und Arbeitsbereich schon in Pixeln des Desktops und
  speichert wie Linux und Mac zusätzlich `screenNr`.
- **Bildschirm der Anordnung:** Zeile, Spalte und Block ordnen auf dem gewählten Bildschirm an (Vorgabe Hauptbildschirm),
  mit dessen Arbeitsbereich (ohne Leiste und Dock) und dessen Maßstab; Rand (24 px) und Abstand wachsen mit dem Maßstab
  des Bildschirms. „Frei“: jedes Widget bleibt, wo es ist; liegt es auf keinem Bildschirm, kommt es auf den
  Hauptbildschirm. Der Kern `arrange` bekommt nur das richtige Rechteck.
- **Bildschirm-Schlüssel** (`bildschirm.key`): `<Breite>x<Höhe><±x><±y>` in Pixeln, die Lage der linken oberen Ecke
  relativ zur linken oberen Ecke des Hauptbildschirms, zum Beispiel `2560x1440+1920+0` oder `1920x1080-1920+0`. Zwei
  gleiche Monitore unterscheiden sich durch die Lage. Einheit ist die des Systems für die Lage der Bildschirme (Linux und Windows: Pixel des Desktops, Mac: Punkte); y wächst nach
  unten – der Mac dreht seine nach oben wachsende y-Achse um, bevor er den Schlüssel bildet. Der Hauptbildschirm steht als leerer Text (`""`). Nummer 1 ist der
  Hauptbildschirm, die übrigen zählen in der Reihenfolge des Systems; die Nummer (`screenNr`) steht nur als Hinweis für die
  Anzeige „Bildschirm 2“, gewählt wird nach dem Schlüssel.
- **Bildschirm fehlt** (abgesteckt, andere Auflösung): die Widgets stehen auf dem Hauptbildschirm. Die Einstellung bleibt
  unverändert und wird nicht überschrieben; steckt der Bildschirm wieder, kehren die Widgets zurück. Ändert sich die
  Bildschirmaufstellung, wird neu angeordnet (nicht bei „Frei“).
- **Beschriftung:** „Bildschirm“, „Hauptbildschirm“, je Bildschirm „Bildschirm 2 · 2560 × 1440 · rechts vom Hauptbildschirm“
  (Lage nach der Verschiebung der Mittelpunkte: überwiegt die waagrechte, links/rechts, sonst über/unter), fehlend
  „Bildschirm 2 (nicht angeschlossen)“.

## Design und Feste

Zwei unabhängige Einstellungen: das **Design** (`theme`, die Farben) und das **Fest** (`festival`).

### Farbvorlagen

Referenz: `COLOR_THEMES` und `PALETTES` in `linux/feste.py`. Vorlagen: `weltraum`, `ozean`,
`dschungel`, `einhorn`, `lava`, `goth`.

- Eine Vorlage hat kein Schmuckbild. Sie ersetzt Hintergrund, Akzent und den Hintergrund der
  laufenden Stunde; den Titel im Kopf zeigt sie im Akzent. Text- und Statusfarben bleiben die des
  Grunddesigns.
- `goth` ist immer schwarz: Auch am hellen Gerät gelten die dunklen Text- und Statusfarben. An
  Festtagen gelten auch dort die Farben des Fests (Conky: Hintergrund bleibt schwarz).
- Conky schreibt Hintergrund und Akzent in die Widget-Datei; beim Speichern wird sie erneuert.

### Jahreszeiten und Feste

Referenz: `linux/feste.py`. Einstellungen (global): `theme` = `standard` | `saisonal` (Jahreszeiten) |
eine Vorlage,
`festival` ∈ {`""`, `weihnachten`, `chanukka`, `ramadan`} – höchstens ein Fest, `ramadan` steht für
Ramadan und Zuckerfest (Standard: `""` – bewusst ausgewählt), `islamicOffset` −2 … +2 Tage,
Geburtstage pro Kind (`TT.MM.` oder `TT.MM.JJJJ`). Gespeicherte Einstellungen bis 2.0.0-beta
hatten eine Liste `festivals`; beim Laden zählt deren erstes Fest (`zuckerfest` → `ramadan`).

Aktives Design: Geburtstag > Silvester und Neujahr > gewähltes Fest > gewähltes Design (bei `saisonal`
die Jahreszeit). Das Fest gilt zu jedem Design; Geburtstag sowie Silvester und Neujahr gelten immer.
Ein Design besteht nur aus Farben und einem Schmuckbild – kein Text, kein Gruß. Die Regeln für alle Feste
stehen in [`docs/feste/fest.md`](feste/fest.md).

| Fest | Design | Zeitraum | Schmuckbild |
|---|---|---|---|
| – | geburtstag | Geburtstag eines angezeigten Kindes (29.02. → 28.02. in Nicht-Schaltjahren) | `geburtstag` (Ballons) |
| – | neujahr | 31.12. und 1.1. (Silvester und Neujahr) | `neujahr` (Feuerwerk) |
| weihnachten | weihnachten | 1. Advent (auch im November) bis 23.12. | Adventsonntag: `advent1` … `advent4` (Adventkranz, so viele Kerzen brennen wie der Wievielte Advent ist); 6.12. kein Sonntag: `stiefel`; sonst ein Tagesbild aus `tanne`, `schneemann`, `geschenk`, `glocke`, `kerze`, `vanillekipferl`, `strohstern`, `kugel`, `schlitten`, `bratapfel`, `faeustlinge` mit Index (Tage seit dem 1. Advent) mod 11 |
| | weihnachten | 24.12. | `krippe` |
| | weihnachten | 26.12. | `engel` |
| | weihnachten | 6.1. (Dreikönig) | `stern` |
| | weihnachten | 25.12., 27.–30.12. und 2.–5.1. (dazwischen Silvester und Neujahr) | `weihnachten` (Christbaum) |
| chanukka | chanukka | ganztägig (0–24 Uhr) vom Tag des 1. Abends (Vorabend des 25. Kislew) bis zum letzten Tag (8. Tag ab dem 25. Kislew, neun Kalendertage); Lichter = Nummer des Abends, der zu diesem Tag gehört: 1 Licht am Tag des 1. Abends, je Tag eines mehr bis 8, die letzten beiden Tage 8; die Uhrzeit spielt keine Rolle | `chanukka1` … `chanukka8` (Leuchter) |
| ramadan | ramadan | 1. Ramadan bis Tag vor 1. Schawwal | jeden Tag ein anderes Bild, der Reihe nach ab dem 1. Ramadan (Tag 1 = Index 0, nach 15 Tagen von vorn, bei Verschiebung `islamicOffset` ab dem verschobenen Beginn): `ramadan` (Mondsichel, Laterne), `ramadan_laterne`, `ramadan_datteln`, `ramadan_kalender`, `ramadan_girlande`, `ramadan_kekse`, `ramadan_fenster`, `ramadan_pide`, `ramadan_vollmond`, `ramadan_tee`, `ramadan_suppe`, `ramadan_kaffee`, `ramadan_laternen`, `ramadan_sterne`, `ramadan_lokum` |
| | zuckerfest | 1.–3. Schawwal | 1. Tag `zuckerfest` (festliche Mondsichel), 2. Tag `zuckerfest_suesses` (Zuckerl und Baklava), 3. Tag `zuckerfest_geschenk` |
| – | Jahreszeit | sonst, nur beim Design `saisonal`; meteorologisch: Winter 12–2, Frühling 3–5, Sommer 6–8, Herbst 9–11 | `winter`, `fruehling`, `sommer`, `herbst` |

- Welches Kind „angezeigt“ ist: Widget mit festem Kind → dieses; „alle“ mit Wechsel → das gerade
  gezeigte; Übersicht → alle ausgewählten Kinder.
- Kalender: Chanukka exakt (jüdischer Kalender nach Dershowitz/Reingold); Ramadan/Zuckerfest nach
  dem arithmetischen islamischen Kalender (±1 Tag zur Mondsichtung, daher `islamicOffset`).
- Darstellung: Schmuckbild `assets/decor/<ornament>.png` rechts oben (Chanukka: `chanukka1` … `chanukka8`, Advent: `advent1` … `advent4` und die Tagesbilder, Ramadan und Zuckerfest: die Tagesbilder der Tabelle),
  Akzentfarbe für Überschriften und Trennlinie, Hintergrund
  getönt (Farben je Design in `PALETTES`, dunkel/hell). Textfarben bleiben die des Grunddesigns.
  Conky liest Farben nur beim Start: Der Hintergrund gehört dort zum Design (auch zur Jahreszeit, beim
  Wechsel wird die Widget-Datei neu geschrieben und das Widget neu gestartet), Feste ändern nur Akzent und Schmuck.
- Jahreszeiten sind so kräftig wie die Farbvorlagen: Titel in der Akzentfarbe, laufende Stunde in `now`
  (Android, Mac, iPhone). Feste behalten Titel und laufende Stunde des Grunddesigns.
- Schmuckbilder erzeugt `tools/make_decor.py` (Pillow); die PNGs liegen im Repo.
- Fachkundige Durchsicht: Konzepte zu Weihnachten, Chanukka sowie Ramadan und Zuckerfest in
  [`docs/feste/`](feste/README.md). Ändern sich Zeitraum, Bild, Farben oder Auswahl, dort nachziehen.

## Je Plattform

Abweichungen, die bewusst bestehen (alles andere ist auf allen Plattformen gleich):

- **Größe und Bildschirme (Mac):** Der Mac rechnet in Punkten (Retina ist nur eine feinere Auflösung derselben Punkte) und hat
  keinen Maßstab je Bildschirm: der Maßstab ist immer 100, Rand und Abstand sind 24 Punkte. Entscheidung in GU-7: `Arrangement`
  hat den Rand als Parameter (`gap`, Vorgabe 24); die Fälle mit anderem Maßstab prüfen den Kern damit, im Programm wird er nie
  anders aufgerufen. Das fertig gesetzte Widget wird als Ganzes auf die Fenstergröße gebracht (SwiftUI `scaleEffect`): Schrift,
  Zeilenhöhe, Abstände, Rundung und Breite wachsen gemeinsam und exakt (nicht auf ganze Punkte gerundet), Umbruch, Kürzen und
  „+ N weitere“ entstehen in Standardmaßen. Gerundet wird nur die Fenstergröße, einmal (`Groesse.windowSize`); bei 100 % ist das
  Fenster so groß wie der Inhalt, wie vor der Größe (die Höhe nach Inhalt ist eine Kommazahl und bleibt es). Die Größe ändern
  das Menü des Widgets (flache Einträge, in dieser Reihenfolge nach „Immer im Vordergrund“ und vor „Entfernen“: **Größer**, **Kleiner**, **100 %**, je 5 Prozentpunkte; „100 %“ trägt ein Häkchen, solange die Größe 100 ist – Windows ebenso) und ein Stepper im Reiter Widgets; Ziehen am
  rechten Rand ändert die Breite in Standardmaßen (die Ziehbewegung wird durch die Größe geteilt). Die Bildschirme kommen aus
  `NSScreen.screens` (der erste ist der Hauptbildschirm mit der Menüleiste), der Arbeitsbereich ist `visibleFrame` (ohne Menüleiste
  und Dock); AppKit zählt y nach oben, die Regeln und Fälle nach unten: `Monitors.list` rechnet um (`y = Oberkante des
  Hauptbildschirms − y`, für Bildschirm und Arbeitsbereich), `Arrangement.windowOrigins` zurück auf den Ursprung der Fenster. Neue
  Widgets suchen ihren Platz auf dem gewählten Bildschirm. Der Abschnitt `zuordnung` der Fälle gilt auch am Mac:
  bei „Frei“ bleibt ein Widget, solange sein Mittelpunkt auf einem Bildschirm liegt (`Monitors.ofWindow`, `Placement.visible`),
  sonst kommt es in den Arbeitsbereich des Hauptbildschirms. Ein Menü je Widget gibt es
  am Mac (anders als unter Linux), ebenso die Knöpfe „Größer“ und „Kleiner“; die Reiter haben keine Knöpfe „Speichern“ und
  „Abbrechen“ (gespeichert wird sofort, nur ein Zugang und ein Kind werden in ihrem Blatt gespeichert).
- **Größe und Bildschirme (Linux):** Conky zeichnet nur ganze Punktgrößen; die Schrift wird auf ganze Punkte gerundet
  (mindestens 1), Zeilenhöhe, Abstände und Breite sind exakt. Der Maßstab eines Bildschirms ist unter X11 immer 100
  (ein DPI für alle); der Kern rechnet andere Maßstäbe (Fälle), Linux nutzt sie nicht. Die Bildschirme kommen aus
  `xrandr --listmonitors` (Conky `xinerama_head`), die Leisten aus `_NET_WORKAREA` (ein Rechteck für alle Bildschirme: Leisten oben, unten, links und rechts
  gelten nur für den Bildschirm, der an dieser Kante des Desktops liegt). Unter Wayland sieht Linux nur, was XWayland meldet; ohne Angabe gilt der
  Hauptbildschirm. Es gibt kein Menü je Widget (Conky-Fenster sind Dock-Fenster
  ohne Bedienung): die Größe stellt ein Zahlenfeld (70 bis 130, Schritt 5) im Reiter Widgets ein, „Größer“, „Kleiner“ und „100 %“ gibt es
  nicht; Linux speichert sofort
  und hat deshalb keine Knöpfe „Speichern“ und „Abbrechen“ unter den Reitern.
  Bei „Frei“ gibt es unter Linux keinen Bildschirm je Widget (Conky-Fenster lassen sich nicht ziehen): jedes Widget behält
  seinen Platz (Ecke, Abstände), der gewählte Bildschirm gilt aber für alle Widgets; fehlt er, gilt der Hauptbildschirm.
  Eine geänderte Bildschirmaufstellung ordnet Linux beim nächsten Lauf der Widgets neu an (nach 30 bis 60 Sekunden).
- **Kartengrößen (iPhone, Android, Windows):** Die Karten „klein“, „mittel“ und „groß“ gibt es nur bei iPhone, Android und Windows (Board,
  Widget-Auswahl); der Mac hat Fenster. „Klein“ für Stundenplan, Tests und Hausübungen hat nur Windows (Karte im Board, auch am Sperrbildschirm).
  Windows: Schrift und Maße klein 70 %, mittel und groß 80 % (`docs/gestaltung/README.md`, „Karten im Widget-Board“).

- **Größe und Bildschirme (Windows):** Das Programm läuft mit Per-Monitor-DPI v2 (`Application.SetHighDpiMode`); der Maßstab
  eines Bildschirms ist `round_half_up(dpi × 100 / 96)` Prozent (`GetDpiForMonitor`), Lage, Größe und Arbeitsbereich (ohne
  Taskleiste) kommen aus `Screen.AllScreens`. Das Widget zeichnet der `Painter` in Pixeln: Schrift (in Pixeln, nicht in Punkten,
  damit sie nicht von der Auflösung der Zeichenfläche abhängt), Zeilenhöhe, Abstände und Rundung wachsen mit Größe × Maßstab und
  werden einzeln auf ganze Pixel gerundet, die Fenstergröße einmal (`Groesse.WindowScaled`); die Zeilen entstehen in
  Standardmaßen. Zieht der Nutzer ein Widget auf einen Bildschirm mit anderem Maßstab (oder ändert sich dessen Maßstab), zeichnet es sich neu und
  ordnet die Widgets neu an. Die Bildschirm-Zuordnung eines Widgets entscheidet der Mittelpunkt des Fensters. Eine geänderte
  Bildschirmaufstellung (`SystemEvents.DisplaySettingsChanged`, entprellt um 800 ms) ordnet neu an, bei „Frei“ nur die Widgets ohne
  Bildschirm (ein Widget, dessen Mittelpunkt auf keinem Bildschirm liegt, kommt auf den Hauptbildschirm; sein gespeicherter Platz bleibt, bis der Nutzer es
  verschiebt, und es kehrt zurück, wenn der Bildschirm wieder da ist). Neue Widgets stehen auf dem gewählten Bildschirm. Das
  Einstellungsfenster hat die fünf Reiter, bleibt aber ein Dialog mit „Speichern“ und „Abbrechen“ unter den Reitern (siehe
  „Einstellungen schließen“), die Schaltfläche „Info“ steht im Reiter „Allgemein“. Es ist fest hoch und rollt nie: auch bei 150 %
  Skalierung passt jeder Reiter auf 1366 × 768 (Taskleiste abgezogen). Größe: Zahlenfeld im Reiter Widgets (70 bis 130, Schritt 5),
  Menü des Widgets wie am Mac. Die Liste der Widgets trägt „· N %“ nur bei einer anderen Größe als 100 (wie Linux). „Ausrichtung“ und
  „Spalten“ sind unter Windows ausgegraut statt ausgeblendet, wenn sie nicht gelten (Plattformgrenze, kein Umbau). Auch der Text der Karten im Widget-Board wächst mit der Dichte (zuvor blieb die Schrift 1×,
  während Maße und Abstände mit der Dichte wuchsen).

- **Unlesbare Einstellungsdatei (Windows):** ist `config.txt` gesperrt oder beschädigt, meldet Windows das und beendet sich,
  ohne etwas zu überschreiben; die anderen Plattformen starten mit leerer Einstellung. Unter Windows lägen die Zugänge
  sonst nach dem nächsten Speichern nicht mehr vor.

- **Einstellungen schließen:** Android hat unten den Knopf „Fertig“ (`einst_fertig`); gespeichert wird sofort. Am iPhone
  sind die Einstellungen die Startseite der App, Unterseiten schließt „Zurück“. Mac und Linux schließen mit dem Fenster
  (Ampel, Cmd+W, Fenster-X); gespeichert wird sofort. Windows hat „Speichern“ und „Abbrechen“.

- **Reihenfolge der Widgets (Windows, Mac):** nur mit den Pfeilen; den Ziehgriff der Liste gibt es nur unter Linux
  (Text `einst_widgets_beschreibung`).

- **Hinweise zur Diagnose und zum Schlüsselbund (Linux):** Linux bricht den Text der Diagnose im Fenster um
  (`diagnose_nachher`) und nennt, wo das Passwort neu einzugeben ist (`schluessel_kein_passwort`: „unter
  ‚Stundenplan-Widget‘ → Zugänge“); die übrigen Plattformen sagen „beim Zugang“.

- **Aktualisierungsintervall (RFB-28):** Linux, Windows und Mac nehmen eine freie Zahl von 5 bis 240 Minuten (am Mac
  ein Stepper in Schritten von 5), Android und iPhone eine Auswahl aus 15, 30, 60, 120 und 240 Minuten – das ist eine
  Grenze des Systems (WidgetKit und Android bestimmen, wann ein Widget geladen wird). Text: `einst_neu_laden_minuten`.

- **Nächste Stunde, Takt des Wechsels:** Jede Plattform rechnet den Wechsel aus dem Zwischenspeicher, ohne Abruf; wie sie ihn
  anstößt, ist Sache des Systems. Linux: Conky kennt keine Zeitpunkte, das Widget rechnet seinen Inhalt alle 30 Sekunden
  neu (`NEXT_INTERVAL`, andere Widgets alle 60 Sekunden), ein Wechsel erscheint höchstens 30 Sekunden nach der vollen Minute.
  Mac: Takt alle 15 Sekunden. Windows: ein Wecker auf `next_change` (Zeichnen ab der vollen Minute), dazu der Takt alle 15
  Sekunden. Android: ein Wecker auf `next_change` mit `AlarmManager.setWindow` (kurzes Fenster, kein Recht auf exakte
  Wecker nötig), das System darf ihn im Fenster verschieben. iPhone: ein Timeline-Eintrag je Wechsel (`next_change`).
- **Nächste Stunde, kleine Formen:** Klein zeigt Jetzt (in der Pause Pause) und Dann, die Reihenfolge bleibt, „+ N weitere“
  gibt es nicht, den Stand nur ab dem Vortag. iPhone Klein: kein Datum im Kopf, die Kindwahl in einer eigenen Zeile, nur ein
  Tippziel (ein Tippen öffnet die App; die Zeilen sind keine Links auf WebUntis), keine Beschriftungsspalte und keine
  Lehrkraft: Zeile 1 das Fach (nie gekürzt, bei Entfall durchgestrichen und rot) mit dem Raum, Zeile 2 „Jetzt · bis 10:35“, „Dann ·
  ⇄ Raum 203 statt 101“ oder „Dann · ✗ Entfall“, die Änderung ganz, notfalls zweizeilig. Android klein (unter 200 dp Höhe):
  schmaler Rand, das Kind steht im Kopf statt in einer eigenen Zeile. Android schmal (unter 190 dp Breite, `Present.nextRows`):
  ohne Lehrkraft und ohne ⟳ und ⚙ (die Einstellungen öffnet das Menü des Startbildschirms), die Beschriftung steht vor der
  Zeit, eine Änderung unter dem Fach auf „⇄ Vertretung“ oder „⇄ Raum 203“ gekürzt, ohne „statt …“.
- **Nächste Stunde, Entfall (Linux):** Conky kann nicht durchstreichen; statt durchgestrichen steht „✗ Fach“ in Rot (wie im
  Stundenplan).

- **Ecken des Widget-Fensters (Windows):** eckig mit 1-px-Rand; `radius-widget` (22 px) gilt unter Windows nicht
  (Plattformgrenze, siehe [Gestaltung](gestaltung/README.md)).

- **Titel des Info-Fensters (Mac):** „Info“ statt „Info zu Stundenplan-Widget“ (Text `einst_info_titel`): am Mac heißt der Tab
  der Einstellungen nach der Systemkonvention kurz „Info“.

- **Schriften und Kindwahl der iPhone-Widgets:** Systemstile statt der festen Größen, die Kindwahl der kleinen und mittleren
  Widgets steht im Kopf (Plattformgrenze, siehe [Gestaltung](gestaltung/README.md#bausteine-im-widget)).

## Tests

`tools/mock_untis.py` bildet beide Schnittstellen nach: Schülerkonto `max`/`geheim` (Max, 8b),
Eltern-Konto `eltern`/`geheim` (Max, 8b, und Mia, 5a), Schule `gym-musterstadt`.
`GET /_config?examsRest=403` schaltet den REST-Test-Endpunkt ab (Rückfall prüfen), `GET /_log`
zeigt die empfangenen Anfragen (Header-Prüfung).
