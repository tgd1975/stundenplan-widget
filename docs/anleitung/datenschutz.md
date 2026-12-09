# Datenschutz

Hier steht, was mit deinen Daten passiert. Kurz gesagt:

- **Dein Passwort bleibt auf deinem Gerät.**
- **Kein Server steht dazwischen.** Die Widgets reden direkt mit WebUntis.
- **Nichts wird gezählt.** Es gibt keine Werbung und keine Statistik.
- **Alles läuft verschlüsselt.**

## Womit sich die Widgets verbinden

Die Widgets verbinden sich mit dem WebUntis-Server deiner Schule. Für die Schulsuche fragen sie
`schoolsearch.webuntis.com`. Andere Server fragen sie nicht. Nur wenn du in der Info auf einen Link
tippst oder klickst, öffnet dein Browser eine Seite.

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
    Das Passwort liegt im Schlüsselbund dieses Geräts. In den iCloud-Schlüsselbund kommt es nicht.
    In einem Backup des Geräts ist es mit einem Schlüssel verschlüsselt, den nur dieses Gerät hat.
    Auf einem anderen Gerät lässt es sich nicht wiederherstellen. Auch Apple kann es nicht lesen.
    App und Widgets dürfen es beide lesen, weil sie zur selben App Group gehören.

    Einstellungen und zuletzt geladene Daten kommen in kein Backup. Sie gehen also weder in die
    iCloud noch auf einen Computer. Auf einem neuen Gerät gibst du die Zugänge neu ein. Backups aus
    der Zeit vor diesem Update können sie noch enthalten. Löschst du ein solches Backup, sind sie weg.

??? info "Genauer: Mac"
    Das Passwort liegt nur im Anmelde-Schlüsselbund dieses Macs. In den iCloud-Schlüsselbund kommt
    es nicht. Einstellungen und zuletzt geladene Daten kann nur dein Benutzer lesen. Sie liegen im
    Ordner `~/Library/Application Support/StundenplanWidget`. Diesen Ordner gleicht iCloud Drive nicht
    ab. Time Machine sichert Ordner und Schlüsselbund wie deine anderen Dateien. Diese Sicherung
    liegt auf deinem eigenen Laufwerk, nicht in der iCloud.

??? info "Genauer: Linux"
    Das Passwort liegt nur im Schlüsselbund, etwa bei GNOME, KWallet oder KeePassXC. Ohne
    Schlüsselbund speichert das Widget kein Passwort. Einstellungen und zuletzt geladene Daten kann
    nur dein Benutzer lesen. Ist die Einstellungsdatei kaputt, legt das Widget sie als
    `config.unlesbar.json` im selben privaten Ordner beiseite (bei weiteren `config.unlesbar-2.json`
    usw.). Sie wird nie überschrieben und nicht vom Widget gelöscht – das tust du selbst, wenn du sie
    nicht mehr brauchst. Ein Passwort steht nie darin.
    Der Eintrag im Schlüsselbund trägt statt Benutzer, Schule und Server eine Kennung, die das Widget aus
    diesen Angaben und einem Zufallswert in der Datei `schluessel.salz` (im selben privaten Ordner) berechnet;
    so steht dein Name bei keinem Aufruf des Schlüsselbund-Programms in der Prozessliste. Löschst du
    diese Datei, musst du die Passwörter neu eingeben.

## Was auf dem Gerät gespeichert wird

Die Widgets merken sich die zuletzt geladenen Daten auf deinem Gerät. So zeigen sie auch ohne
Internet etwas. Entfernst du einen Zugang, werden diese Daten gelöscht.

## Das Fehlerprotokoll unter Android

Stürzt die App ab oder geht im Hintergrund etwas schief, schreibt sie eine kurze Datei `crash.txt` in ihren
privaten Speicher. Beim nächsten Öffnen zeigt die App den Inhalt, und du kannst ihn kopieren oder teilen –
von selbst verlässt er das Gerät nie. Darin stehen nur Zeit, die Art des Fehlers und die Stelle im Programm,
die Version von App und Android und das Gerätemodell. Namen, Texte und Zugangsdaten stehen nicht darin.
Mit „Weiter“ in der Anzeige verschwindet die Datei; beim Deinstallieren der App ebenfalls.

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

## Die Meldung „Auf meinem Gerät geprüft“

In der Info der App öffnet **Auf meinem Gerät geprüft** im Browser das Formular für die Seite
[Geprüfte Geräte](geprueft.md). Darin steht schon:

- die Plattform, zum Beispiel Android;
- das Gerätemodell, so wie es das Gerät selbst nennt, zum Beispiel „Google Pixel 7“ oder
  „iPhone15,2“;
- das Betriebssystem mit Version;
- die Version der Widgets.

Nie darin stehen Namen, Schule, Zugang, der Name deines Rechners oder dein Benutzername.

Die Angaben stehen in der Adresse der Seite. Dein Browser schickt sie also an GitHub, sobald du den
Link öffnest, vorher nie. Bist du bei GitHub angemeldet, sieht GitHub sie zusammen mit deinem Konto.
Ein öffentlicher Eintrag entsteht erst, wenn du das Formular abschickst. Vorher kannst du alles
ändern oder löschen.

## Du kannst selbst nachsehen

Der ganze Code steht auf [GitHub](https://github.com/tgd1975/stundenplan-widget), unter der
MIT-Lizenz.
