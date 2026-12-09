# Sicherheit und Verschlüsselung

Diese Regeln gelten für jede Plattform – die vorhandenen und jede künftige. Sie sind
**Pflicht**: keine davon ist abschaltbar, weder durch eine Einstellung noch durch eine
Umgebungsvariable, einen Schalter beim Bauen oder einen stillen Rückfall. Kann eine Plattform eine
Regel nicht erfüllen, verweigert das Widget die Funktion mit einer verständlichen Meldung – es
weicht nicht auf eine schwächere Lösung aus.

Ein Pull Request, der eine Regel verletzt, wird nicht gemergt. Wer eine Regel ändern will, ändert
zuerst diese Seite in einem eigenen Pull Request, und das nur mit OK des Besitzers.

## Was geschützt wird

| Stufe | Was | Schutz |
|---|---|---|
| **Geheim** | WebUntis-Passwort; Sitzung (`JSESSIONID`, JWT); Signaturschlüssel und deren Passwörter | nur im Schlüsselspeicher des Systems bzw. nur im Arbeitsspeicher bzw. nur als GitHub-Secret |
| **Persönlich** | Namen der Kinder, Klasse, Stundenplan, Hausübungen, Tests, Klassenbuch, Mitteilungen, Geburtstage; Benutzername, Schule | nur im privaten Bereich des Benutzers auf dem Gerät, nie in Logs, Issues oder Tests |
| **Öffentlich** | Code, Doku, fiktive Testdaten | – |

## Regeln

### SI-1 (Passwort nur im Schlüsselspeicher des Systems)

Das Passwort liegt ausschließlich im Schlüsselspeicher, den das Betriebssystem dafür vorsieht:

| Plattform | Pflicht | Einstellungen |
|---|---|---|
| Windows | DPAPI (`ProtectedData.Protect`) | `DataProtectionScope.CurrentUser`, nie `LocalMachine` |
| Android | AES-GCM mit Schlüssel aus dem Android-Keystore | Schlüssel im Keystore erzeugt, nicht exportierbar; neuer Zufalls-IV pro Verschlüsselung (vom `Cipher` erzeugt) |
| iPhone | Schlüsselbund (`kSecClassGenericPassword`) | `kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly` (oder strenger); nie ohne `ThisDeviceOnly`, nie `kSecAttrSynchronizable` |
| Linux | Schlüsselbund über libsecret (`secret-tool`: GNOME-Schlüsselbund, KWallet, KeePassXC) | Passwort an `secret-tool` nur über die Standardeingabe |
| Mac | Anmelde-Schlüsselbund des Benutzers (`kSecClassGenericPassword`) | nie `kSecAttrSynchronizable` (kein iCloud-Schlüsselbund); Zugriff nur für die App selbst |
| neue Plattform | der Schlüsselspeicher des Systems | an Benutzer und Gerät gebunden, nicht synchronisiert |

### SI-2 (Kein Rückfall, nichts Selbstgebautes)

Fehlt der Schlüsselspeicher, ist er gesperrt oder schlägt er fehl, dann wird **nichts
gespeichert und nicht angemeldet**; das Widget zeigt den Fehler und wie er sich beheben lässt.
Verboten sind insbesondere:

- eine Klartextdatei, auch mit Dateirechten `0600`, auch „nur vorübergehend“
- eine eigene Verschlüsselung, deren Schlüssel im Code, in einer Datei daneben oder aus
  Rechnername/Benutzername abgeleitet ist
- Verschleierung (Base64, XOR, ROT13) als Ersatz
- eine Einstellung, Umgebungsvariable oder Befehlszeilenoption wie „ohne Schlüsselbund
  speichern“ oder „Verschlüsselung aus“
- eine Anmeldung mit leerem Passwort, wenn keins gelesen werden konnte (zählt beim Server als
  Fehlversuch)

### SI-3 (Das Passwort steht nirgends sonst)

Nicht in der Einstellungsdatei, im Zwischenspeicher, in Logs, Fehlermeldungen, Absturzberichten
oder der Diagnose-Datei; nicht als Befehlszeilenargument (für andere Prozesse sichtbar), nicht in
einer Umgebungsvariable, nicht in der Zwischenablage; nicht in Sicherungen oder
Cloud-Synchronisation (Android: `allowBackup="false"`; iPhone: `ThisDeviceOnly`). Eingabefelder
für das Passwort sind verdeckt (`getpass`, Passwortfeld).

### SI-4 (Sitzung nur im Arbeitsspeicher)

`JSESSIONID` und JWT werden nie auf Datenträger geschrieben und nie ausgegeben. Nach dem Abruf
meldet sich das Widget ab. Cookies verwaltet der Datenkern selbst – kein gemeinsamer
Cookie-Speicher des Systems.

### SI-5 (Nur HTTPS mit Zertifikatsprüfung)

- Jede Verbindung zu WebUntis und zur Schulsuche läuft über `https://`. Eine Server-Adresse mit
  `http://` wird abgelehnt – nicht stillschweigend benutzt.
- Zertifikat und Rechnername prüft das System mit seinen Stammzertifikaten. Verboten: Prüfung
  abschalten (`ssl._create_unverified_context`, `CERT_NONE`, eigener `TrustManager`/
  `HostnameVerifier`, `ServerCertificateValidationCallback`, `NSAllowsArbitraryLoads`), eigene
  Zertifikate mitliefern, „trotzdem fortfahren“ anbieten.
- Mindestens TLS 1.2.
- Weiterleitungen auf `http://` werden nicht verfolgt.
- **Einzige Ausnahme:** der nachgebaute Server `tools/mock_untis.py` auf dem eigenen Rechner
  (`127.0.0.1`, `localhost`, im Android-Emulator `10.0.2.2`) – nur in Tests und Debug-Builds,
  nie in einem ausgelieferten Paket.

### SI-6 (Persönliche Daten nur im privaten Bereich)

Einstellungen und Zwischenspeicher liegen nur dort, wo andere Benutzer und andere Apps nicht
lesen können:

| Plattform | Pflicht |
|---|---|
| Windows | unter `%APPDATA%\StundenplanWidget` (Rechte des Benutzerprofils), nie im Programmordner oder unter `%TEMP%` |
| Android | privater App-Speicher (`MODE_PRIVATE`), nie externer Speicher; `allowBackup="false"` |
| iPhone | Container der App Group, Dateischutz mindestens `completeFileProtectionUntilFirstUserAuthentication`; Dateien des Speichers mit `isExcludedFromBackup` (kein iCloud- und kein Computer-Backup), markiert schon an der Zwischendatei vor dem ersten Byte |
| Linux | `~/.config/stundenplan-widget` und `~/.cache/stundenplan-widget`: Ordner `0700`, Dateien `0600`, unabhängig von der `umask`; nie unter `/tmp` |
| Mac | `~/Library/Application Support/StundenplanWidget`: Ordner `0700`, Dateien `0600`, unabhängig von der `umask`; nie unter `/tmp` |

Wird ein Zugang entfernt, werden sein Passwort und sein Zwischenspeicher gelöscht. Außer an den
WebUntis-Server der Schule und an die Schulsuche geht nichts ins Netz – keine Statistik, kein
Absturzdienst, keine Schriftarten oder Bilder von fremden Servern.

### SI-7 (Keine persönlichen Daten in Logs, Diagnose und Tests)

Logs und Fehlermeldungen enthalten keine Namen, Texte oder Serverantworten. Das gilt für alles,
was in Dateien oder Systemprotokolle geht: Fehler- und Absturzdateien, Logcat, Journal und die
Diagnose-Datei. Dort stehen nur feste Texte. Was ein Widget oder das Einstellungsfenster dem
Besitzer auf dem eigenen Bildschirm zeigt, darf Angaben aus seinem Zugang nennen, zum Beispiel
die Klasse, den Server oder den Fehlertext von WebUntis. Es verlässt das Gerät nicht
(Entscheidung des Besitzers, 2026-12-08). Dazu gehört der private Zwischenspeicher (SI-6), aus
dem die Anzeige liest (OK des Besitzers, 2026-12-08). Die Diagnose auf allen Plattformen
(`stundenplan.py diagnose`, Info → „Diagnose erstellen …“) schreibt nur anonymisierte Antworten
nach den Regeln von `untis.anonymize` und der gemeinsamen Testdatei
`gemeinsam/faelle/diagnose.json`. Tests,
Bildschirmfotos und Beispiele nutzen ausschließlich die fiktiven Daten aus `tools/mock_untis.py`.

### SI-8 (Keine Geheimnisse im Repo)

- Signaturschlüssel, `keystore.properties`, Passwörter und Token werden nie committet, auch nicht
  in Tests oder Beispielen (dort nur erkennbare Platzhalter).
- In der CI stehen sie nur als GitHub-Secrets; Workflows geben sie nie aus und reichen sie nicht
  an Schritte weiter, die Code aus einem Pull Request eines Forks ausführen.
- Jeder Workflow setzt `permissions:` auf das Nötigste (Standard `contents: read`).
- Ist ein Geheimnis doch im Repo oder in einem Log gelandet, gilt es als bekannt: sofort
  austauschen, erst danach aufräumen.

### SI-9 (Auslieferung nachprüfbar)

- Jedes Release enthält `SHA256SUMS.txt` über alle Pakete.
- Ein Installer, der ein Paket lädt (`linux/get.sh`), prüft die Prüfsumme und **bricht ab**, wenn
  sie fehlt, nicht stimmt oder nicht geprüft werden kann.
- Downloads nur über `https://` von der Release-Seite des Repos.
- Stabile Android-Releases sind mit dem Signaturschlüssel des Projekts signiert.

### SI-10 (Kryptografie nur vom System)

Nur die Verfahren des Betriebssystems bzw. der Standardbibliothek, keine eigenen Algorithmen und
keine Krypto-Bibliothek als Abhängigkeit. Wo ein Verfahren zu wählen ist: authentifizierte
Verschlüsselung (AES-GCM, Schlüssel mindestens 128 Bit), Zufall aus der Krypto-Quelle des Systems
(`secrets`, `SecureRandom`, `RNGCryptoServiceProvider`, `SecRandomCopyBytes`). Verboten: ECB,
feste IVs, MD5/SHA-1 als Schutz, fest eingebaute Schlüssel.

### SI-11 (Altdaten werden übernommen, nicht geduldet)

Findet eine neue Version Daten einer älteren, die diese Regeln nicht erfüllen (z. B. die
Klartextdatei `~/.config/stundenplan-widget/password`), übernimmt sie sie beim nächsten Start in
den Schlüsselspeicher, überschreibt die alte Datei und löscht sie. Gelingt die Übernahme nicht,
bleibt die alte Datei nicht in Benutzung – der Zugang muss neu eingegeben werden.

### SI-12 (Nachweis im Pull Request)

Wer Speicherung, Anmeldung, Netzwerk, Installer oder Workflows ändert,

1. nennt im Pull Request die betroffenen Regeln (SI-…) und wie sie erfüllt bleiben,
2. ergänzt einen Test, der die Regel prüft (z. B. „Einstellungsdatei enthält das Passwort
   nicht“, „ohne Schlüsselbund wird nichts gespeichert“, „`http://` wird abgelehnt“),
3. gleicht [Datenschutz](../anleitung/datenschutz.md) und die README der Plattform an, wenn sich
   für Nutzer etwas ändert.

Eine neue Plattform kommt erst dazu, wenn sie SI-1 bis SI-11 erfüllt – ohne Übergangslösung.

## Stand

Geprüft am 2026-12-08 am Code von `main` und dem Stand von RF-3.

| Regel | Windows | Android | iPhone | Linux | Mac |
|---|---|---|---|---|---|
| SI-1 bis SI-3 (Passwort) | erfüllt (DPAPI, `CurrentUser`, kein Rückfall) | erfüllt (Keystore, AES-GCM, kein Backup) | erfüllt (Schlüsselbund, `ThisDeviceOnly`) | erfüllt (nur libsecret, kein Rückfall; der Eintrag trägt eine Kennung statt Benutzer, Schule und Server, auf der Befehlszeile von `secret-tool` steht kein Zugangsname, außer beim Umzug alter Einträge: scheitert er, bei jedem weiteren Versuch) | erfüllt (Anmelde-Schlüsselbund, nicht synchronisiert, kein Rückfall) |
| SI-5 (nur HTTPS) | erfüllt (`http://` abgelehnt, TLS 1.2 und 1.3 ausdrücklich; Ausnahme für den Mock nur in Testbuilds, `#if MOCK`) | erfüllt (`http://` abgelehnt, nur TLS 1.2 und 1.3; Ausnahme nur im Debug-Build) | erfüllt (`http://` abgelehnt, App Transport Security ohne Ausnahme, TLS ab 1.2 ausdrücklich; Ausnahme nur in `#if DEBUG`) | erfüllt (`http://` abgelehnt, TLS ab 1.2 durch Python; kein Schalter, Tests ersetzen `url_allowed`) | erfüllt (`http://` abgelehnt, App Transport Security ohne Ausnahme, TLS ab 1.2 ausdrücklich; Ausnahme nur in `#if DEBUG`) |
| SI-6 (privater Bereich) | erfüllt | erfüllt | erfüllt (App Group, Dateischutz, kein Backup seit #143) | erfüllt (Ordner `0700`, Dateien `0600`, auch Widget- und Autostart-Dateien; im Dateinamen und in der Befehlszeile nur die Kennung, kein Zugangsname) | erfüllt (Ordner `0700`, Dateien `0600`) |
| SI-9 (Auslieferung) | – | Signaturschlüssel fehlt noch – TD-1 | – | erfüllt (`get.sh` bricht ohne Prüfsumme ab) | erfüllt (ZIP in `SHA256SUMS.txt`) |
| SI-11 (Altdaten) | erfüllt | – | – | erfüllt | – (keine Vorversion) |

Die offenen Punkte stehen in `TODO.md`. SI-4, SI-7 und SI-10 sind für Windows durch Lesen des
Codes geprüft, ohne Abweichung.
