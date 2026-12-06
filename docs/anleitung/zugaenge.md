# Zugänge und Kinder

Ein **Zugang** ist ein WebUntis-Login (Schule, Benutzername, Passwort). Du kannst beliebig viele
Zugänge eintragen – auch für verschiedene Schulen.

| Zugang | Was die Widgets sehen |
|---|---|
| **Schülerkonto** | das Kind selbst |
| **Eltern-Konto** | alle Kinder, die mit dem Konto verknüpft sind – sie werden nach der Anmeldung automatisch erkannt |

Beispiele:

- Zwei Kinder an derselben Schule, ein Eltern-Zugang → **ein** Zugang, beide Kinder erscheinen.
- Ein Kind am Gymnasium, eines an der Volksschule mit eigenem Schülerkonto → **zwei** Zugänge.

## Schule finden

Die Schulsuche nimmt den Namen oder den Ort der Schule. Alternativ die Adresse der
WebUntis-Anmeldeseite aus dem Browser einfügen, z. B.
`https://nessa.webuntis.com/WebUntis/?school=gym-musterstadt` – Server und Schulname werden daraus
übernommen.

## Verbindung testen

Der Test zeigt pro gefundenem Kind, was verfügbar ist, z. B.:

```text
✓ Max Muster (8b): 48 Stunden, 4 Hausübungen, 2 Tests, 3 Klassenbuch-Einträge
✓ Mia Muster (5a): 40 Stunden, 2 Hausübungen, 1 Tests, 1 Klassenbuch-Einträge
  nicht verfügbar – Klassenbuch: Keine Berechtigung (von der Schule nicht freigegeben).
```

„Nicht verfügbar“ heißt: Die Schule gibt diesen Bereich für dein Konto nicht frei. Die übrigen
Widgets funktionieren trotzdem.

## Feld „Klasse“

Normalerweise leer lassen. Nur wenn der persönliche Stundenplan gesperrt ist („Keine
Berechtigung“), die Klasse eintragen (z. B. `8b`) – dann wird der Klassenstundenplan angezeigt,
inklusive Stunden anderer Gruppen.

## Anzeigenamen

Kinder erscheinen mit dem Namen aus WebUntis. In den Einstellungen lässt sich pro Kind ein
eigener Anzeigename setzen (z. B. „Mia“ statt „Mia Muster“).

## Passwort falsch?

Nach „Benutzername oder Passwort falsch“ versuchen die Widgets **keine** weiteren automatischen
Anmeldungen, damit dein Konto nicht gesperrt wird. Nach dem Korrigieren des Passworts – oder
mit „Jetzt aktualisieren“ – geht es weiter.
