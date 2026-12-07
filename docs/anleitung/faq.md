# Häufige Fragen

## „Benutzername oder Passwort falsch“

Benutzername und Passwort genauso eingeben wie auf der WebUntis-Anmeldeseite im Browser. Die
Widgets versuchen danach keine automatischen Anmeldungen mehr (Schutz vor Kontosperre) – nach dem
Korrigieren oder mit „Jetzt aktualisieren“ geht es weiter.

## „Schule nicht gefunden“

Der **Schulname** ist der Login-Name der Schule (z. B. `gym-musterstadt`), nicht der
ausgeschriebene Name. Am einfachsten über die Schulsuche wählen oder die Adresse der
Anmeldeseite einfügen.

## „Keine Berechtigung“ bei einem Bereich

Die Schule hat diesen Bereich (z. B. Klassenbuch) für dein Konto nicht freigegeben. Die anderen
Widgets funktionieren weiter. Beim Stundenplan hilft oft das Feld **Klasse** (siehe
[Zugänge](zugaenge.md#feld-klasse)).

## Meine Schule nutzt „Mit Microsoft anmelden“

Ohne WebUntis-Passwort geht es leider nicht. Manche Schulen vergeben auf Nachfrage zusätzlich ein
Passwort.

## Werde ich in der Untis-App abgemeldet?

WebUntis erlaubt pro Konto nur eine Sitzung gleichzeitig. Die Widgets melden sich nur kurz zum
Abrufen an und sofort wieder ab. Läuft genau in diesem Moment eine Sitzung im Browser, kann sie
beendet werden – in der Praxis selten.

## Die Daten sind veraltet

Unten rechts steht der Stand. Unter Android beenden manche Hersteller Hintergrundarbeit – siehe
[Android → Akku](android.md#aktualisierung-und-akku).

## Etwas fehlt oder stimmt nicht

Teile der Schnittstelle sind nicht offiziell dokumentiert. Hilfreich ist eine Meldung als
[GitHub-Issue](https://github.com/tgd1975/stundenplan-widget/issues/new/choose) mit:

- Plattform und Version
- welches Widget, was erwartet, was angezeigt wird
- unter Linux zusätzlich die Datei aus `stundenplan.py diagnose` – sie enthält nur den **Aufbau**
  der Serverantworten (Felder, Statuswerte, Datumsangaben); Namen und Texte sind durch
  Platzhalter ersetzt. Bitte vor dem Hochladen kurz durchsehen.

**Keine** Passwörter, Namen von Kindern oder Screenshots mit persönlichen Daten in Issues stellen.

<!-- Wegwerf-Änderung für den CI-Nachweis -->
