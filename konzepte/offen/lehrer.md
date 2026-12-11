# Widgets für Lehrkräfte

Stand 2026-12-11, **Ideensammlung**: nichts entschieden, nichts umgesetzt. Die offenen Fragen
(LF-1 bis LF-7) stehen am Ende. Seit 2026-12-11 hat jede Idee ein Mockup.

Heute kennen die Widgets nur Schüler- und Eltern-Konten. Dieses Konzept sammelt, was ein
**Lehrerkonto** in WebUntis sieht und welche Widgets einer Lehrkraft im Alltag helfen würden. Es
bewertet jede Idee nach Nutzen, Sicherheit der Datenquelle, Datenschutz und Aufwand und schlägt
eine Reihenfolge vor. Die Ideen sollten Lehrkräfte durchsehen, bevor etwas gebaut wird.

## Ausgangslage

- **Erkennung:** Die Anmeldung über JSON-RPC liefert `personType`. Schüler sind Typ 5, Lehrkräfte
  Typ 2, Eltern-Konten haben eine eigene Art. `children()` in `linux/untis.py` sucht nur Personen
  vom Typ `STUDENT`. Bei einem Lehrerkonto findet es niemanden, und das Widget bleibt leer.
- **Datenmodell:** Ein Zugang liefert heute ein oder mehrere *Kinder*. Für Lehrkräfte bräuchte es
  stattdessen die *Person*: die Lehrkraft selbst, mit Typ 2. Eine Lehrkraft, die auch Elternteil
  ist, hat zwei Konten. Beide Zugänge laufen dann nebeneinander, wie heute zwei Eltern-Konten.
- **Gleiche Technik:** Anmeldung, Token, Tenant-Id, Zwischenspeicher, Designs, Feste und die
  Sicherheitsregeln SI-1 bis SI-12 gelten unverändert.
- **Begriffe:** wie in WebUntis (Vertretung, Entfall, Pausenaufsicht, Lehrstoff,
  Klassenbucheinträge, Abwesenheiten, Sprechstunde). Wo die Schule österreichisch spricht, sagt
  WebUntis selbst „Supplierung“ oder „Klassenvorstand“. Die Widgets übernehmen, was der Server
  liefert, und erfinden keine eigenen Wörter.

## Was ein Lehrerkonto abrufen kann

Was die Weboberfläche einer Lehrkraft zeigt, steht fest. Wie die Widgets es abrufen, ist nur für
den eigenen Stundenplan belegt. Alles andere klärt erst ein Diagnoselauf mit einem echten
Lehrerkonto (Schritt LS-1).

| Daten | Quelle | Sicherheit |
|---|---|---|
| Eigener Stundenplan mit Entfall, Vertretung, Raumänderung | JSON-RPC `getTimetable` mit Element `{id: personId, type: 2}` | hoch |
| Zeitraster | JSON-RPC `getTimegridUnits` | hoch |
| Stundenplan einer Klasse, eines Raums, einer anderen Lehrkraft | `getTimetable` mit Typ 1, 4 oder 2; Lehrkräfte dürfen das meist | mittel, hängt von den Rechten der Schule ab |
| Mitteilungen, Nachrichten des Tages | wie heute | mittel bis hoch |
| Tests der eigenen Klassen | `api/rest/view/v1/exams`, gefiltert nach Lehrkraft oder Klasse | mittel |
| Hausübungen, die man gegeben hat | `classreg/homework/list` mit `teacherId` statt `classId` (das Feld steht schon in unserer Anfrage) | mittel |
| Vertretungen im Haus | JSON-RPC `getSubstitutions`, braucht das passende Recht | mittel |
| Pausenaufsichten | in der neuen Stundenplanansicht sichtbar, Endpunkt unbekannt | niedrig |
| Offene Klassenbuchstunden (ohne Lehrstoff, ohne Abwesenheitskontrolle) | im Klassenbuch der Lehrkraft sichtbar, Endpunkt unbekannt | niedrig |
| Vertretungsanfragen | WebUntis schickt sie Lehrkräften zum Annehmen, Endpunkt unbekannt | niedrig |
| Abwesenheiten der eigenen Klasse (Klassenleitung) | `api/classreg/absences/…` mit Klasse statt Schüler | niedrig |
| Sprechstunden, Sprechtag-Termine | in der Weboberfläche, Endpunkt unbekannt | niedrig |

Nicht nutzbar ist die offizielle Schnittstelle `api/rest/extern/v1/…`. Sie ist für
Integrationspartner gedacht, braucht Zugangsdaten, die die Schule vergibt, und funktioniert nicht
mit einer normalen Benutzeranmeldung.

## Grundsätze

1. **Nur lesen.** Die Widgets tragen nichts ein, nehmen keine Vertretung an und schreiben nichts
   ins Klassenbuch. Ein Tippen öffnet höchstens WebUntis an der passenden Stelle.
2. **Keine Schülernamen ohne Not.** Ein Widget für Lehrkräfte zeigt Klassen, Fächer, Räume und
   Zahlen. Namen von Schülerinnen und Schülern erscheinen nur, wo die Lehrkraft das ausdrücklich
   einschaltet (LF-3).
3. **Der eigene Tag zuerst.** Was die Lehrkraft heute selbst tun muss, kommt vor allem, was im Haus
   passiert.
4. **Dieselben Bausteine.** Lehrer-Widgets nutzen dieselben Farben, Zeichen und Regeln wie die
   bestehenden Widgets. Wo eine Regel für Lehrkräfte anders lautet, steht das in `docs/DESIGN.md`.

## Ideen für Widgets

Jede Idee hat eine Kennung LW-n (Lehrer-Widget). Aufwand gilt für alle Plattformen zusammen:
**S** heißt nur Logik und Darstellung, **M** einen neuen Abruf mit Parser, **L** einen neuen Abruf
mit unbekanntem Endpunkt oder neue Bedienung.

Die **Mockups** zeigen jede Idee hell und dunkel, mit den Farben, Zeilen und Pills der bestehenden
Widgets ([Gestaltung](../../docs/gestaltung/README.md)). Sie sind Skizzen zum Verstehen, keine
Vorgabe für Pixel. Alle Daten sind erfunden: die Lehrkraft Weber, ein Dienstag um 09:12, keine
Schülernamen. Quelle ist [`lehrer/mockups.html`](lehrer/mockups.html), neu gerendert mit
`uv run konzepte/offen/lehrer/bilder.py`. Zwei Bausteine gibt es heute noch nicht: die schmale Zeile
für eine **Freistunde** (gestrichelt, `faded`) und die für eine **Pausenaufsicht** (Balken in `muted`).

### LW-1 (Mein Tag)

*Frage: Was habe ich heute, und was hat sich geändert?*

![LW-1: Mein Tag, hell und dunkel](lehrer/lw-1.png)

Der Stundenplan aus Sicht der Lehrkraft. Statt der Lehrkraft steht in jeder Zeile die **Klasse**,
dazu Fach und Raum.

- **Entfall** rot und durchgestrichen, mit Grund, wenn WebUntis einen liefert (zum Beispiel
  „4b Exkursion“).
- **Vertretung, die ich übernehme,** orange mit „für XY“: Das ist die wichtigste Änderung für eine
  Lehrkraft, denn sie hat eine Stunde mehr.
- **Raumänderung** orange mit dem alten Raum.
- **Freistunden** zwischen der ersten und der letzten Stunde als eigene, graue Zeile („frei
  9:50–10:40“). Sie lassen sich aus dem Zeitraster berechnen.
- **Pausenaufsicht** als schmale Zeile zwischen den Stunden, wenn der Endpunkt gefunden ist
  (LW-4).

Tag wie heute: der laufende Tag, bis die letzte Stunde vorbei ist, dann der nächste Schultag.

Quelle: hoch. Aufwand: S bis M. Offen bleibt nur, ob eine Stunde, die jemand anderes für mich
übernimmt, noch in meinem Plan steht (als Entfall) oder verschwindet. Das klärt LS-1.

### LW-2 (Nächste Stunde)

*Frage: Wohin muss ich jetzt?*

![LW-2: Nächste Stunde, als Widget und auf dem Sperrbildschirm, hell und dunkel](lehrer/lw-2.png)

Ein kleines Widget, gedacht für den Sperrbildschirm (iPhone, Android) und für einen Platz am Rand
des Schreibtischs.

Zwischen den Stunden zeigt es „Pause, Aufsicht Hof bis 09:50“, sobald LW-4 steht. Diese Idee nützt
auch Schülerinnen und Schülern. Sie kann für beide Kontoarten gebaut werden.

Quelle: hoch (wie LW-1). Aufwand: S für die Logik, M für die Sperrbildschirm-Widgets auf iPhone
und Android.

Für Schülerinnen, Schüler und Eltern ist „Nächste Stunde“ seit 2026-12-11 im Konzept
[sperrbildschirm.md](sperrbildschirm.md) entschieden, mit Sperrbildschirm auf iPhone, Android und
Windows. LS-3 setzt die Zeilen für Lehrkräfte darauf.

### LW-3 (Vertretungen)

*Frage: Muss ich heute oder morgen für jemanden einspringen?*

![LW-3: Vertretungen, hell und dunkel](lehrer/lw-3.png)

- Die Stunden, die ich zusätzlich halte, mit Klasse, Fach, Raum und wen ich vertrete.
- Meine Stunden, die entfallen, weil die Klasse nicht da ist: gewonnene Freistunden.
- **Vertretungsanfragen**, die noch auf eine Antwort warten, als Zahl mit Hinweis („2 Anfragen
  offen, in WebUntis beantworten“). Das Widget nimmt nichts an (Grundsatz 1).

Heute bis übermorgen. Die ersten beiden Punkte stecken schon im eigenen Stundenplan. Die Anfragen
brauchen einen eigenen Endpunkt.

Quelle: hoch für die Stunden, niedrig für die Anfragen. Aufwand: S, mit Anfragen L.

### LW-4 (Pausenaufsichten)

*Frage: Wann und wo habe ich Aufsicht?*

![LW-4: Pausenaufsichten, hell und dunkel](lehrer/lw-4.png)

Die Aufsichten dieser Woche mit Tag, Uhrzeit und Ort („Di 9:50 Hof“, „Do 12:25 Gang 1. Stock“).
Die heutige hervorgehoben. Eine geänderte oder zusätzliche Aufsicht (Vertretung) orange.

Am besten nicht als eigenes Widget, sondern als Zeilen in LW-1 und LW-2 und als Eintrag in der
Übersicht (LW-10). Ein eigenes Widget nur, wenn Lehrkräfte es wünschen.

Quelle: niedrig. Aufwand: L.

### LW-5 (Offenes im Klassenbuch)

*Frage: Was habe ich im Klassenbuch noch nicht eingetragen?*

![LW-5: Offenes im Klassenbuch, hell und dunkel](lehrer/lw-5.png)

Die Stunden der letzten 14 Tage, in denen der **Lehrstoff** fehlt oder die
**Abwesenheitskontrolle** nicht gemacht ist, mit Datum, Klasse und Fach. Neueste zuerst, die von
heute hervorgehoben.

Diese Erinnerung spart Lehrkräften am meisten Ärger, und sie kommt ohne einen einzigen
Schülernamen aus.

Quelle: niedrig (Endpunkt unbekannt). Aufwand: L.

### LW-6 (Tests meiner Klassen)

*Frage: Welche Tests stehen an, und wie voll ist die Woche meiner Klassen?*

![LW-6: Tests meiner Klassen, hell und dunkel](lehrer/lw-6.png)

- Die eigenen Tests und Schularbeiten mit Datum, Klasse, Fach und Stoff.
- Darunter, auf Wunsch: die Tests anderer Lehrkräfte in den Klassen, die ich unterrichte. Das hilft
  beim Planen: „4b hat diese Woche schon zwei Tests.“
- Eine Woche, in der eine Klasse mehr als eine einstellbare Zahl Tests hat, wird orange markiert.
  Die Grenze legt die Lehrkraft fest. Das Widget kennt keine Schulordnung.

Heute bis 42 Tage, wie das Tests-Widget heute.

Quelle: mittel. Aufwand: M.

### LW-7 (Gegebene Hausübungen)

*Frage: Was habe ich aufgegeben, und was ist wann fällig?*

![LW-7: Gegebene Hausübungen, hell und dunkel](lehrer/lw-7.png)

Die Hausübungen, die die Lehrkraft gegeben hat, nach Fälligkeit, mit Klasse und Fach. Fällige von
heute und morgen hervorgehoben: Dann wird eingesammelt oder besprochen. Ob einzelne Schüler sie
abgegeben haben, zeigt das Widget nicht (Grundsatz 2).

Quelle: mittel. Aufwand: M.

### LW-8 (Meine Klasse)

*Frage: Was ist in meiner Klasse los?* Nur für die Klassenleitung (den Klassenvorstand).

![LW-8: Meine Klasse, hell und dunkel](lehrer/lw-8.png)

- Abwesenheiten heute als Zahl („3 abwesend, 1 offen“), dazu die Zahl der offenen, noch nicht
  entschuldigten Abwesenheiten der letzten 14 Tage.
- Klassenbucheinträge der letzten 7 Tage als Zahl je Art.
- Tests und Entfall der Klasse in den nächsten Tagen.
- Namen nur, wenn die Lehrkraft sie einschaltet (LF-3).

Diese Idee berührt am meisten Daten über Schülerinnen und Schüler. Sie sollte als letzte kommen,
wenn überhaupt.

Quelle: niedrig. Aufwand: L.

### LW-9 (Plan von Klasse, Raum oder Kollegin)

*Frage: Ist Raum 204 frei? Wo ist meine Kollegin gerade? Was hat die 3a heute?*

![LW-9: Plan eines Raums, hell und dunkel](lehrer/lw-9.png)

Das Stundenplan-Widget für ein frei gewähltes Element: eine Klasse, einen Raum oder eine andere
Lehrkraft. Gewählt wird in den Einstellungen aus der Liste, die WebUntis liefert (`getKlassen`,
`getRooms`, `getTeachers`). Darstellung wie das Stundenplan-Widget heute.

Eine **Raumsuche** („Welche Räume sind jetzt frei?“) passt nicht in ein Widget. Sie bleibt in
WebUntis.

Quelle: mittel (hängt von den Rechten ab, die die Schule Lehrkräften gibt). Aufwand: M, vor allem
für die Auswahl in den Einstellungen auf fünf Plattformen.

### LW-10 (Übersicht für Lehrkräfte)

*Frage: Muss ich mich um etwas kümmern?*

![LW-10: Übersicht für Lehrkräfte, hell und dunkel](lehrer/lw-10.png)

Wie die Übersicht heute, mit anderen Einträgen. Höchstens zwölf, nach Datum und Vorrang:

| Vorrang | Eintrag | Zeichen | Zeitraum |
|---|---|---|---|
| 0 | Nachricht des Tages | ★ | heute |
| 1 | Mitteilung, ungelesen | ✉ | solange ungelesen |
| 2 | Vertretung, die ich halte; Vertretungsanfrage offen | ⇄ | heute bis +2 Tage |
| 2 | Pausenaufsicht | neu, Vorschlag ⌂ | heute |
| 3 | Entfall, Raumänderung in meinen Stunden | ✗ / ⇄ | heute bis +3 Tage |
| 3 | Eigener Test | ✎ | heute bis +14 Tage |
| 4 | Offene Klassenbuchstunde | ☰ | letzte 14 Tage |
| 4 | Gegebene Hausübung fällig | ☐ | heute und morgen |

Das neue Zeichen für Aufsichten müsste in `docs/gestaltung/README.md` aufgenommen werden.

Quelle: wie die einzelnen Teile. Aufwand: M, sobald die Teile stehen.

### LW-11 (Sammelwidget für Lehrkräfte)

![LW-11: Sammelwidget für Lehrkräfte, hell und dunkel](lehrer/lw-11.png)

Wie das Sammelwidget heute, als Liste mit den Bereichen **Mein Tag** (LW-1), **Vertretungen** (LW-3),
**Tests** (LW-6) und **Klassenbuch** (LW-5). Die Bereiche richten sich nach den Teilen, die gebaut
sind.

Quelle: wie die Teile. Aufwand: S.

### Verworfen oder nur am Rand

| Idee | Warum nicht |
|---|---|
| Vertretung annehmen, Lehrstoff eintragen | Grundsatz 1 (nur lesen). Schreiben bräuchte eigene Sicherheitsregeln und Tests gegen den echten Server. |
| Raumsuche, Raum buchen | Suche und Buchung sind Bedienung, kein Blick auf den Bildschirm. Bleibt in WebUntis. |
| Sprechtag und Sprechstunden | Wenige Termine im Jahr. Lohnt erst, wenn der Endpunkt ohnehin anfällt; dann als Eintrag in der Übersicht. |
| Noten, Notenstand einer Klasse | Besonders schützenswerte Daten. Gehören nicht auf einen Bildschirm, den andere sehen. |
| Supplier- oder Mehrdienstkonto (Stunden über dem Soll) | Nicht jede Schule pflegt es in WebUntis. Die Daten sind dienstrechtlich, nicht für den Alltag. |

## Datenschutz

Eine Lehrkraft sieht in WebUntis Daten vieler Schülerinnen und Schüler. Ein Widget liegt dauernd
offen auf dem Bildschirm. Zwei Lagen sind heikel:

- **Laptop am Beamer:** Spiegelt die Lehrkraft ihren Bildschirm, sieht die ganze Klasse die
  Widgets auf dem Schreibtisch, bei Windows, Linux und Mac sogar hinter allen Fenstern.
- **Dienstgerät:** Viele Schulen geben Lehrkräften Geräte mit eigenen Regeln für Software und
  Daten. Das Widget darf nur installiert werden, wo die Schule das erlaubt.

Vorschlag:

1. Keine Schülernamen in Lehrer-Widgets, solange die Lehrkraft sie nicht für ein Widget einschaltet
   (Grundsatz 2). LW-1 bis LW-7 und LW-9 bis LW-11 kommen ganz ohne Namen aus.
2. Auf Windows, Linux und Mac ein Befehl **„Widgets ausblenden“** im Symbol der Taskleiste und als
   Tastenkürzel, für den Moment vor dem Beamer. Ob sich ein gespiegelter Bildschirm zuverlässig
   erkennen lässt, ist offen (LF-4).
3. Der Zwischenspeicher enthält für Lehrkräfte nur, was ein Widget zeigt. Abwesenheiten von
   Schülern werden nicht auf Vorrat geladen.

Das ist eine Einschätzung, keine Rechtsberatung, und ohne Gewähr. Ob eine Schule den Einsatz
erlaubt, entscheidet sie selbst, oft mit ihrer Datenschutzbeauftragten.

## Risiko: eine Sitzung pro Konto

Mit einem Elternkonto ist geprüft: Eine Anmeldung der Widgets beendet die Sitzung im Browser nicht
(Test am 2026-12-08, `docs/entwicklung/schnittstellen.md`). Für Lehrerkonten steht der Test noch
aus. Lehrkräfte haben WebUntis oft den ganzen Vormittag offen,
etwa das digitale Klassenbuch auf dem Tablet. Meldet sich das Widget im Hintergrund an, könnte es
diese Sitzung beenden, mitten in der Stunde.

Ob das wirklich passiert, prüft LS-1: Klassenbuch im Browser offen lassen, Widget aktualisieren,
im Browser weiterarbeiten. Wahrscheinlichkeit nach dem Test mit dem Elternkonto gering. Kosten, wenn es passiert: eine neue Anmeldung
mitten im Unterricht, also hoch. Passiert es, gibt es zwei Auswege:

- Abrufe für Lehrerkonten nur außerhalb der Unterrichtszeit (vor der ersten Stunde, in Freistunden,
  nach der letzten Stunde). Das Zeitraster kennt diese Zeiten.
- Oder Lehrerkonten nicht unterstützen. Das wäre ehrlicher als ein Widget, das stört.

## Schritte

Erst wenn das Konzept entschieden ist. Bis dahin stehen die Schritte nur hier, nicht in `TODO.md`.

| Schritt | Was | Hängt ab von |
|---|---|---|
| LS-1 (Diagnose) | `stundenplan.py diagnose` mit einem echten Lehrerkonto, erweitert um die Endpunkte aus der Tabelle oben; Sitzungstest mit offenem Klassenbuch; anonymisierte Antworten auswerten | ein Lehrerkonto (LF-1) |
| LS-2 (Lehrerkonto erkennen) | Typ 2 erkennen, Person statt Kind, Mock-Server um ein Lehrerkonto erweitern, Regeln in `docs/DESIGN.md` | LS-1 |
| LS-3 (Mein Tag, Nächste Stunde) | LW-1 und LW-2 auf allen Plattformen, Referenz zuerst in `linux/untis.py` | LS-2 |
| LS-4 (Vertretungen, Tests) | LW-3 ohne Anfragen, LW-6 | LS-2 |
| LS-5 (Übersicht und Sammelwidget) | LW-10 und LW-11 mit den Teilen, die stehen | LS-3, LS-4 |
| LS-6 (Was die Diagnose hergibt) | LW-4, LW-5, LW-7, Vertretungsanfragen, LW-9, je nach Ergebnis von LS-1 | LS-1, LS-5 |
| LS-7 (Meine Klasse) | LW-8, nur nach Entscheidung LF-3 | LS-6 |
| LS-8 (Website) | Seite für Lehrkräfte unter „Widgets“, Bilder aus dem Mock-Server | LS-3 |

## Offene Fragen an den Besitzer

| Nr. | Frage | Vorschlag |
|---|---|---|
| LF-1 (Lehrerkonto) | Gibt es ein Lehrerkonto für die Diagnose, und darf es dafür benutzt werden? | Ohne Konto bleibt alles außer LW-1 und LW-2 Vermutung. Dann lieber nicht anfangen. |
| LF-2 (Umfang) | Lehrkräfte überhaupt unterstützen? Wenn ja, wie weit? | Stufe 1 = LS-2 bis LS-5. Den Rest nach der Diagnose entscheiden. |
| LF-3 (Schülernamen) | Dürfen Lehrer-Widgets je Namen zeigen? | Nein. Höchstens in LW-8, dort ausdrücklich einzuschalten. |
| LF-4 (Beamer) | „Widgets ausblenden“ als Befehl und Tastenkürzel, oder zusätzlich automatisch beim Spiegeln? | Befehl und Tastenkürzel. Automatik nur, wenn sie auf allen drei Systemen zuverlässig geht. |
| LF-5 (Nächste Stunde) | LW-2 auch für Schülerinnen und Schüler? | Ja. Gleiche Logik, kleiner Aufwand. |
| LF-6 (Sitzung) | Wenn die Diagnose zeigt, dass das Widget die Sitzung beendet: nur außerhalb der Unterrichtszeit abrufen oder Lehrerkonten nicht unterstützen? | Erst die Diagnose abwarten. |
| LF-7 (Durchsicht) | Wer sieht das Konzept als Lehrkraft durch? | Zwei oder drei Lehrkräfte verschiedener Schulen, über ein Issue. |
