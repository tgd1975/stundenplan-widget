# Zugänge und Kinder

Nach dieser Seite zeigen die Widgets deine Kinder oder dich selbst. Du brauchst dafür den
Benutzernamen und das Passwort für WebUntis.

Ein **Zugang** ist eine Anmeldung bei WebUntis: Schule, Benutzername und Passwort. Du kannst
mehrere Zugänge eintragen, auch für verschiedene Schulen.

| Konto | Was die Widgets zeigen |
|---|---|
| **Schülerkonto** | das Kind selbst |
| **Eltern-Konto** | alle Kinder des Kontos; sie erscheinen nach der Anmeldung von selbst |

Zwei Beispiele:

- Zwei Kinder gehen in dieselbe Schule und du hast ein Eltern-Konto: Du brauchst **einen** Zugang.
- Ein Kind läuft über dein Eltern-Konto, das andere hat ein eigenes Schülerkonto an einer anderen
  Schule: Du brauchst **zwei** Zugänge.

## So findest du deine Schule

Such nach dem Namen oder dem Ort der Schule. Findest du sie nicht, kopierst du im Browser die
Adresse der Anmeldeseite. Sie sieht etwa so aus:

```text
https://nessa.webuntis.com/WebUntis/?school=gym-musterstadt
```

Füg sie in das Feld **Server** ein, unter Linux bei der Suche. Das Widget liest Server und
Schulname daraus.

## So testest du die Verbindung

Wähle **Verbindung testen**. Unter Linux heißt der Knopf **Prüfen und speichern**. Du siehst für
jedes Kind, was dein Konto lesen darf. Je nach Breite bricht die Anzeige die Zeilen um:

```text
Verbindung OK.

✓ Max Muster (8b):
  48 Stunden, 4 Hausübungen,
  2 Tests, 2 Klassenbucheinträge,
  1 Abwesenheit

✓ Mia Muster (5a):
  40 Stunden, 2 Hausübungen,
  1 Test, 1 Klassenbucheintrag,
  0 Abwesenheiten
   nicht verfügbar – Abwesenheiten:
   Keine Berechtigung (von der
   Schule nicht freigegeben).

✓ 3 Mitteilungen/Nachrichten

WebUntis-Version: 2027.5.4
```

Steht unter einem Kind **nicht verfügbar**, gibt die Schule diesen Bereich für dein Konto nicht
frei. Die anderen Widgets gehen trotzdem. Die letzte Zeile nennt die WebUntis-Version deiner
Schule, wenn sie sich feststellen lässt (sonst „unbekannt“). Zeigt ein Widget „Unerwartete Antwort“,
steht sie dort auch: Mit dieser Version ist das Widget noch nicht geprüft.

## Stundenplan gesperrt? Trag die Klasse ein

Lass das Feld **Klasse** zuerst leer. Steht beim Stundenplan **Keine Berechtigung**, trägst du die
Klasse ein, etwa `8b`. Du siehst dann den Plan der ganzen Klasse. Darin stehen auch Stunden
anderer Gruppen.

## So gibst du einem Kind einen anderen Namen

Die Widgets zeigen den Namen aus WebUntis. In den Einstellungen kannst du für jedes Kind einen
**Anzeigenamen** eintragen, etwa „Mia“ statt „Mia Muster“.

## Wenn das Passwort nicht stimmt

Nach **Benutzername oder Passwort falsch** melden sich die Widgets nicht mehr von selbst an. So
wird dein Konto nicht gesperrt. Trag das richtige Passwort ein. Stimmt es doch, wählst du **Jetzt
aktualisieren**. Unter Linux gibt es diesen Punkt nicht. Dort klickst du im Einstellungsfenster auf
den Knopf ⟳ oben links.
