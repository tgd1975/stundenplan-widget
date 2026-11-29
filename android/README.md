# stundenplan-widget – Android

Homescreen-Widget, das den heutigen Schultag aus WebUntis anzeigt und nach der letzten
(nicht entfallenen) Stunde auf den nächsten Schultag umschaltet („Morgen“, am
Freitagnachmittag „Montag“).

- Stundennummer, Uhrzeit, Fach, Raum, Lehrkraft, Hinweistexte; Doppelstunden zusammengefasst
- Entfall (rot, durchgestrichen), Vertretung/Raumänderung (orange), Prüfung (violett),
  laufende Stunde hervorgehoben, vergangene Stunden ausgegraut
- Hell/Dunkel automatisch; ab Android 12 Farben passend zum Hintergrundbild
- Tippen auf den Kopf bzw. ⟳ = aktualisieren, Zahnrad = Einstellungen,
  Tippen auf eine Stunde = Untis-Mobile-App öffnen (sonst WebUntis im Browser)
- Android 8.0 oder neuer

## Installation

1. APK erzeugen: Ordner `android/` in Android Studio (Meerkat 2024.3 oder neuer) öffnen,
   *Build → Generate App Bundles or APKs → Generate APKs*. Die signierte Release-APK
   entsteht mit `./gradlew assembleRelease` in `app/build/outputs/apk/release/`.
   (Liegt bereits eine fertige APK bei, diesen Schritt überspringen.)
2. Die APK aufs Handy kopieren und öffnen. Android fragt einmalig,
   ob die App (z. B. „Dateien“ oder der Browser) Apps installieren darf → erlauben.
3. App „Stundenplan“ öffnen, Schule suchen und antippen, Benutzername und
   Passwort eintragen, „Verbindung testen“, „Speichern“.
4. Startbildschirm: lange auf eine freie Stelle tippen → Widgets → „Stundenplan“
   auf den Startbildschirm ziehen. Größe ist frei veränderbar (Standard 4×3).

Updates lassen sich nur drüberinstallieren, wenn sie mit demselben Schlüssel signiert sind.
Eigenen Schlüssel einrichten: `keystore.properties.example` nach `keystore.properties`
kopieren und ausfüllen (beides wird von git ignoriert). Ohne diese Datei signiert
`assembleRelease` mit dem Debug-Schlüssel des jeweiligen Rechners.

## Aktualisierung & Akku

- Daten werden per JobScheduler (Android-Bordmittel, keine Zusatzbibliotheken) alle 30 Minuten (einstellbar 15 min – 4 h) geladen,
  nur bei bestehender Netzverbindung. Abgerufen wird heute + 13 Tage, die Anzeige
  wechselt danach ohne erneuten Netzabruf.
- Zum nächsten Stundenbeginn/-ende wird das Widget neu gezeichnet (ungenauer Alarm,
  weckt das Gerät nicht).
- Manche Hersteller (Xiaomi, Huawei, Samsung mit „Energiesparen“) beenden
  Hintergrundarbeit aggressiv. Wenn das Widget veraltet: in den Akku-Einstellungen
  der App „Nicht optimieren“/„Keine Einschränkungen“ wählen.

## Selbst bauen

Mit Android Studio (Meerkat 2024.3 oder neuer) den Ordner `android/` öffnen und
`app` starten (Handy per USB/WLAN-Debugging) oder eine APK erzeugen. Kommandozeile
(Android-SDK mit Plattform 35 nötig):

```bash
./gradlew assembleRelease
```

Die APK liegt danach in `app/build/outputs/apk/release/`. Unit-Tests: `./gradlew test`.

## Technisches

- Schnittstelle: WebUntis-JSON-RPC (`/WebUntis/jsonrpc.do`), Anmelden → Stundenplan +
  Zeitraster → Abmelden. Schulsuche über `schoolsearch.webuntis.com`.
- Passwort: AES-GCM mit Schlüssel im Android-Keystore, Backup der App-Daten deaktiviert.
- Bei „Benutzername oder Passwort falsch“ keine weiteren automatischen Anmeldeversuche
  (Schutz vor Kontosperre) – erst nach Änderung der Einstellungen oder manuellem Aktualisieren.
- Keine Werbung, kein Tracking, keine weiteren Server außer WebUntis.

## Einschränkungen

- Schulen mit reiner SSO-Anmeldung (Microsoft, Google, IServ …) werden nicht
  unterstützt – es braucht ein WebUntis-Passwort.
- Einige Schulen sperren den API-Zugriff für Schülerkonten („Keine Berechtigung“);
  dann ggf. die Klasse in den Einstellungen eintragen.
- Eltern-Konten: Klasse eintragen (der persönliche Plan des Kindes ist über diese
  Schnittstelle nicht direkt abrufbar).
