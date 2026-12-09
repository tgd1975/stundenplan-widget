# WebUntis-Schnittstellen

WebUntis hat zwei Schnittstellen, die die Widgets kombinieren:

- **JSON-RPC** (`/WebUntis/jsonrpc.do?school=…`) – seit Jahren stabil und dokumentiert:
  Anmeldung, Stundenplan, Zeitraster, Klassen, Klassenbucheinträge.
- **REST** (`/WebUntis/api/rest/view/v1/…`) – die Schnittstelle der Weboberfläche: Kinder eines
  Eltern-Kontos, Hausübungen, Tests, Mitteilungen. Nicht offiziell dokumentiert.
- Dazu ältere Endpunkte unter `/WebUntis/api/…` (Sitzungs-Cookie) als Rückfall.

Die Tabelle aller Abrufe mit Rückfällen steht in [Regeln und Datenmodell](../DESIGN.md#abruf-pro-zugang-seriell-eine-sitzung).

## Anmeldung und Token

```text
POST /WebUntis/jsonrpc.do?school=<schule>
     {"id":"…","method":"authenticate","params":{"user":"…","password":"…","client":"StundenplanWidget"},"jsonrpc":"2.0"}
  → result: {sessionId, personType, personId, klasseId}

GET  /WebUntis/api/token/new            Cookie: JSESSIONID=<sessionId>; schoolname=_<base64(schule)>
  → JWT als Klartext (Lebensdauer ~15 min); Weiterleitung oder 401 = nicht angemeldet

GET  /WebUntis/api/rest/view/v1/app/data    Authorization: Bearer <jwt> (+ Cookie)
  → tenant.id, currentSchoolYear, user{roles, person, students?}

alle weiteren REST-Aufrufe: Authorization + Cookie + Tenant-Id: <tenant.id>
```

- **Eine Sitzung je Abruf:** Der Client holt das Token mit der JSON-RPC-Sitzung, statt sich ein
  zweites Mal (Formular-Login) anzumelden, und ruft alles nacheinander ab. Eine Anmeldung der
  Widgets beendet die Sitzung im Browser **nicht**: Test am 2026-12-08 mit einem Elternkonto,
  elf Anmeldungen in dreieinhalb Minuten, im Browser weitergearbeitet, ohne Abmeldung. Ungeprüft ist, ob
  WebUntis mehrere API-Sitzungen desselben Kontos zur selben Zeit zulässt; deshalb bleibt es bei
  einer Sitzung je Konto, seriell.
- **401** → einmal je Sitzung abmelden, neu anmelden und wiederholen (nicht je Bereich und Kind). **403** =
  fehlende Berechtigung (nicht neu anmelden). **404/405/400** bei REST → Rückfall auf den älteren Endpunkt, falls vorhanden.
- **Klassenbucheinträge:** `GET api/classreg/classregevents?startDate=yyyymmdd&endDate=yyyymmdd&studentId=<Kind>` mit
  Sitzungs-Cookie (dieselbe Familie wie `api/classreg/absences/students`); Antwort `{"data": {"rows": [...]}}`. Feldnamen
  einer Zeile laut den Spalten im Skript der Seite: `id`, `studentId`, `elementName`, `createDate`, `createTime`,
  `subjectName`, `text`, `creatorName`, `eventReasonName`, `categoryName`, `confirmedByUserName`. Das Format von
  `createDate`/`createTime` ist nicht belegt (für das Kind der Schule gab es 0 Zeilen): gelesen werden Zahl `yyyymmdd`,
  Text und ISO-Text (`parse_date`). Gezeigt werden Datum, Grund (`eventReasonName`, leer `categoryName`), Text und Fach;
  nie `creatorName` und `confirmedByUserName`. Das Bestätigen (`…/confirm`) ruft das Widget nie auf. Antwortet der
  Web-Abruf mit 400/403/404/405, gilt der Rückfall JSON-RPC `getClassregEvents` (auf dem Server der Schule mit 2027.5.4
  `-32601`); „Klassenbuch nicht freigegeben“ erst, wenn beide nicht gehen.
- **Version der Schule:** nicht in `app/data`, sondern im HTML der Startseite `GET /WebUntis/?school=<Schule>` in den
  Adressen der Skripte (`…/WebUntis/static/2027.5.4/…`). Das Widget liest sie je Abruf einmal (ohne Cookie); Weiterleitungen
  werden nicht verfolgt, ein 3xx, ein Fehler oder eine Seite ohne Version heißt „unbekannt“. Sie ist Information, keine
  Bedingung (keine Sperre, keine Liste erlaubter Versionen).
- JSON-RPC-Fehlercodes: `-8504` Passwort falsch, `-8500` Schule unbekannt, `-8520` nicht
  angemeldet, `-8509` keine Berechtigung, `-7004`/`-8507` Datum außerhalb des Schuljahres.

## Was belegt ist und was nicht

| Teil | Grundlage | Sicherheit |
|---|---|---|
| JSON-RPC Anmeldung, Stundenplan, Zeitraster | offizielle Dokumentation, jahrelang genutzt | hoch |
| Token, `app/data`, Tenant-Id, Fehlerbehandlung | aktuelle Open-Source-Clients (2026) | hoch |
| Schulsuche `schoolsearch.webuntis.com/schoolquery2` | aktuelle Open-Source-Clients | hoch |
| Tests `api/rest/view/v1/exams`, Mitteilungen | Antwortschema in Open-Source-Clients | mittel |
| Kinder eines Eltern-Kontos (`timetable/menu` → `dependents`) | Feldaufbau belegt, Bedeutung erschlossen | mittel |
| Hausübungen für ein bestimmtes Kind (`classId`) | erschlossen | niedrig |
| „Überfällig“ bei Hausübungen | kein eigener Status in WebUntis (REST und `api/homeworks/lessons`), die Widgets leiten es ab: nicht erledigt und `dueDate` vor heute, bis 7 Tage zurück. Test mit Elternkonto (2026-12-09): `api/homeworks/lessons` filtert `startDate`/`endDate` nach `dueDate` (vorher vergeben, Termin im Zeitraum: kommt; im Zeitraum vergeben, Termin danach: kommt nicht), überfällige der letzten 7 Tage kommen also. `completed` war bei allen Hausübungen des Schuljahrs `false` | hoch |
| Hausübungen über REST (`classreg/homework/list`) für Eltern | Test mit Elternkonto (2026-12-09): 403 `FORBIDDEN`. Die Weboberfläche nimmt für Eltern selbst `api/homeworks/lessons` (ein Monat je Abruf); der Rückfall ist für Eltern der Normalfall. Nach welchem Datum `dateRange` filtert, ist mit einem Elternkonto nicht zu klären | hoch |
| Klassenbucheinträge (`api/classreg/classregevents`) | Weboberfläche 2027.5.4, Feldnamen aus dem Skript der Seite, keine echte Zeile gesehen | niedrig |
| Klassenbucheinträge, Rückfall (`getClassregEvents`) | ältere JSON-RPC-Dokumentation; auf Servern mit 2027.5.4 `-32601` | niedrig |
| WebUntis-Version der Schule (Startseite, `static/<Version>/`) | Weboberfläche 2027.5.4, im Browser gesehen (2026-12-09) | mittel |
| Abwesenheiten, Nachrichten des Tages (alte Endpunkte) | älterer Client (2024) | mittel |
| Anmeldung der Widgets beendet die Sitzung im Browser nicht | Test mit Elternkonto, 2026-12-08 | hoch |
| Mehrere API-Sitzungen desselben Kontos gleichzeitig | nicht geprüft | offen |

Darum gibt es `stundenplan.py diagnose` (Linux): Es zeichnet alle Abrufe auf und speichert die
Antworten **anonymisiert** (`untis.anonymize`, Regeln SI-7) – Feldnamen, Aufzählungswerte
(`status`, `type`, …; nur ein Wort aus `A–Z a–z 0–9 _ -`), Datums- und Uhrzeitwerte und
Zahlenwerte bleiben. Ersetzt werden Texte (`<Text, 12 Zeichen>`), Kennungen (Zahlen unter `id` und
Schlüsseln auf `Id`/`Ids`/`ID`/`IDs`/`id`/`ids`, Ziffern-Schlüssel) durch Nummern 1, 2, 3 … – dieselbe
Kennung hat im ganzen Bericht dieselbe Nummer, 0 und negative Zahlen bleiben –, und alles unter
Schlüsseln mit `birth` (`<Datum>`). Listen werden auf drei Einträge gekürzt. Fehlertexte im Bericht
sind feste Sätze `<Code>: <Text>`. Die Testfälle für alle Plattformen stehen in
`gemeinsam/faelle/diagnose.json`. Mit solchen Dateien aus Issues lassen
sich die Parser gezielt anpassen.

## Datumsformate

| Wo | Format |
|---|---|
| JSON-RPC | `20261207` (Zahl), Uhrzeit `745` (hmm) |
| REST (neu) | Anfrage `2026-12-07`, Antwort `2026-12-07` oder `2026-12-07T07:45[:00][Z\|±hh:mm]` |
| alte `/api/`-Endpunkte | Anfrage `20261207`, Antwort Zahl oder Text |

Alle Parser gehen über `parse_date`/`parse_time`, die jede dieser Formen verstehen.

## Quellen

- WebUntis JSON-RPC API (Untis GmbH, PDF; nicht öffentlich verlinkt)
- npm-Paket `webuntis` (2024) und `@schnau/webuntis-api` (2026) – die Pfade und Antwortformen
  wurden daraus übernommen, kein Code
