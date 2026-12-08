# Datenschutz

Hier steht, was mit deinen Daten passiert. Kurz gesagt:

- **Dein Passwort bleibt auf deinem Gerät.**
- **Kein Server steht dazwischen.** Die Widgets reden direkt mit WebUntis.
- **Nichts wird gezählt.** Es gibt keine Werbung und keine Statistik.
- **Alles läuft verschlüsselt.**

## Womit sich die Widgets verbinden

Die Widgets verbinden sich mit dem WebUntis-Server deiner Schule. Für die Schulsuche fragen sie
`schoolsearch.webuntis.com`. Andere Server fragen sie nicht.

Jede Verbindung läuft über `https://`. Eine Adresse mit `http://` lehnen die Widgets ab.

## Wo dein Passwort liegt

Jedes Gerät legt das Passwort in den geschützten Speicher, den das System dafür hat.

??? info "Genauer: Windows"
    Das Passwort ist mit dem Schutz von Windows (DPAPI) verschlüsselt. Lesen kann es nur dein
    Windows-Konto.

??? info "Genauer: Android"
    Das Passwort ist mit einem Schlüssel aus dem Android-Keystore verschlüsselt. Die Daten der App
    kommen in keine Sicherung. Auch beim Wechsel auf ein neues Gerät kommen keine App-Daten mit:
    Du gibst die Zugänge dort neu ein.

??? info "Genauer: iPhone und iPad"
    Das Passwort liegt im Schlüsselbund dieses Geräts und geht nicht in die iCloud. App und Widgets
    lesen es über ihre gemeinsame Ablage (App Group).

??? info "Genauer: Mac"
    Das Passwort liegt nur im Anmelde-Schlüsselbund und geht nicht in die iCloud. Einstellungen und
    zuletzt geladene Daten kann nur dein Benutzer lesen.

??? info "Genauer: Linux"
    Das Passwort liegt nur im Schlüsselbund, etwa bei GNOME, KWallet oder KeePassXC. Ohne
    Schlüsselbund speichert das Widget kein Passwort. Einstellungen und zuletzt geladene Daten kann
    nur dein Benutzer lesen.

## Was auf dem Gerät gespeichert wird

Die Widgets merken sich die zuletzt geladenen Daten auf deinem Gerät. So zeigen sie auch ohne
Internet etwas. Entfernst du einen Zugang, werden diese Daten gelöscht.

## Die Diagnose-Datei

Wenn etwas fehlt oder nicht stimmt, kannst du eine Diagnose-Datei erzeugen. Sie entsteht nur, wenn
du es auslöst: mit dem Diagnose-Knopf in der Info der App, unter Linux auch mit dem Befehl
`diagnose`. Ohne deinen Auftrag schreiben die Widgets sie nie.

Die Datei zeigt, wie die Antworten von WebUntis aufgebaut sind: welche Felder es gibt, welche
Statuswerte und welche Datumsangaben. Ersetzt ist, was dich direkt erkennbar macht (Namen, Texte,
Kennungen, Geburtsdaten, Angaben aus deinem Zugang). Stehen bleiben Datums- und Uhrzeitangaben (Tage
von Tests und Abwesenheiten, Schuljahr, Ferien, Unterrichtszeiten) und die Länge von Texten. Im
Einzelnen:

- **Namen und Texte** stehen nicht darin, nur ein Platzhalter mit der Länge des Textes.
- **Kennungen** (zum Beispiel von Schülern oder Klassen) sind durch Nummern 1, 2, 3 ersetzt. Dieselbe
  Kennung hat überall dieselbe Nummer, so lassen sich Verknüpfungen nachvollziehen.
- **Geburtsdaten** sind ersetzt.
- **Fehlermeldungen** sind kurze, feste Sätze ohne Adresse deines Servers, ohne Schul- oder
  Benutzernamen und höchstens ein Fehlercode des Servers.
- **Passwort und Sitzungsschlüssel** kommen nie hinein.

Wo die Datei landet, bestimmst du; weitergegeben wird sie nur, wenn du sie selbst teilst. Sieh sie
dir vorher kurz durch.

## Du kannst selbst nachsehen

Der ganze Code steht auf [GitHub](https://github.com/tgd1975/stundenplan-widget), unter der
MIT-Lizenz.
