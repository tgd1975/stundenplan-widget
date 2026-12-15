# Datenschutz

Hier steht, was mit deinen Daten passiert. Kurz gesagt:

- **Dein Passwort bleibt auf deinem Gerät.**
- **Kein Server steht dazwischen.** Die Widgets reden direkt mit WebUntis.
- **Nichts wird gezählt.** Es gibt keine Werbung und keine Statistik.
- **Alles läuft verschlüsselt.**

## Womit sich die Widgets verbinden

Die Widgets verbinden sich mit dem WebUntis-Server deiner Schule. Für die Schulsuche fragen sie
`schoolsearch.webuntis.com`. Antwortet dieser Server nicht, fragen sie `mobile.webuntis.com`.
Andere Server fragen sie nicht. Nur wenn du in der Info auf einen Link tippst oder klickst, öffnet
dein Browser eine Seite.

Jede Verbindung läuft über `https://`. Eine Adresse mit `http://` lehnen die Widgets ab.

## Wo dein Passwort liegt

Jedes Gerät legt das Passwort in den geschützten Speicher, den das System dafür hat.

??? info "Genauer: Windows"
    Das Passwort ist mit dem Schutz von Windows (DPAPI) verschlüsselt. Lesen kann es nur dein
    Windows-Konto.

    Die App aus dem Microsoft Store legt ihre Daten in einen privaten Ordner der App. Hattest du vorher die
    ZIP-Fassung eingerichtet, benutzt die App stattdessen denselben Ordner `%APPDATA%\StundenplanWidget` und
    liest die Zugänge von dort. Dieser Ordner bleibt auch nach dem Entfernen der App liegen, samt dem
    verschlüsselten Passwort. Lösch ihn von Hand, wenn du das willst ([So entfernst du das
    Programm](windows.md#so-entfernst-du-das-programm)). Der private Ordner der App geht beim Entfernen
    der App mit weg.

    Gibt es die Widgets im Widget-Board von Windows 11 (Win+W), zeigen die Karten nur ein Bild und
    den Text dazu. Die Zugänge trägst du nie in einer Karte ein, sondern im Einstellungsfenster der
    App. Das Board merkt sich nur, welche Art von Widget du angeheftet hast und welche Einstellungen
    du dort gewählt hast (zum Beispiel das Kind), nie ein Passwort. Am Sperrbildschirm kann Windows
    kleine Widgets zeigen, ohne dass jemand das Gerät entsperrt: Nächste Stunde, Stundenplan, Hausübungen
    und Tests. Wer auf den gesperrten Bildschirm schaut, kann dann diese Angaben sehen. Willst du das nicht,
    nimm die Widgets in den Einstellungen von Windows vom Sperrbildschirm.

??? info "Genauer: Android"
    Das Passwort ist mit einem Schlüssel aus dem Android-Keystore verschlüsselt. Die Daten der App
    kommen in keine Sicherung. Auch beim Wechsel auf ein neues Gerät kommen keine App-Daten mit:
    Du gibst die Zugänge dort neu ein.

    Ab Android 16 mit dem Update QPR2 kannst du Widgets auf den Sperrbildschirm stellen. Dort sind sie
    ohne Entsperren sichtbar. Die App bietet dafür nur **Nächste Stunde**, **Stundenplan**, **Tests** und
    **Hausübungen** an. Willst du das nicht, nimmst du das Widget wieder vom Sperrbildschirm: Wisch
    nach links und bearbeite dort die Widgets, so wie beim Hinzufügen.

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
    nur dein Benutzer lesen.

    Ist die Einstellungsdatei kaputt, legt das Widget sie beiseite. Sie heißt dann
    `config.unlesbar.json` und liegt im selben privaten Ordner. Weitere kaputte Dateien heißen
    `config.unlesbar-2.json`, `config.unlesbar-3.json` und so weiter. Das Widget überschreibt sie
    nie und löscht sie nie. Löschen kannst nur du. Ein Passwort steht nie darin.

    Der Eintrag im Schlüsselbund trägt keinen Benutzer, keine Schule und keinen Server. Er trägt
    eine Kennung. Das Widget berechnet sie aus diesen Angaben und einem Zufallswert. Der Zufallswert
    steht in der Datei `schluessel.salz` im selben privaten Ordner. So steht dein Name bei keinem
    Aufruf des Schlüsselbund-Programms in der Prozessliste. Löschst du die Datei, gibst du die
    Passwörter neu ein.

## Was auf dem Gerät gespeichert wird

Die Widgets merken sich die zuletzt geladenen Daten auf deinem Gerät. So zeigen sie auch ohne
Internet etwas. Entfernst du einen Zugang, werden diese Daten gelöscht.

## Fehlerprotokolle

Stürzt etwas ab oder geht im Hintergrund etwas schief, bleibt ein kurzes Fehlerprotokoll. Darin stehen die
Art des Fehlers und die Stelle im Programm. Namen, Texte und Zugangsdaten stehen nicht darin. Es
verlässt dein Gerät nie von selbst. Wird eine Datei zu groß, beginnt sie neu.

| Gerät | Was und wo |
|---|---|
| Windows | Die Datei `error.log` im Ordner `%APPDATA%\StundenplanWidget`. Sie nennt auch die Zeit. |
| Mac | Die Datei `error.log` im Ordner `~/Library/Application Support/StundenplanWidget`. Sie nennt auch die Zeit. |
| iPhone | Die Datei `error.log` im privaten Ordner der App. Sie nennt auch die Zeit. |
| Android | Die Datei `crash.txt` im privaten Speicher der App. Sie nennt auch die Zeit, die Version von App und Android und das Gerätemodell. Beim nächsten Öffnen zeigt die App den Bericht. Du kannst ihn mit **Kopieren** oder **Teilen** weitergeben. Mit **Weiter** verschwindet die Datei, beim Deinstallieren der App ebenfalls. |
| Linux | Es gibt keine Datei. Ein Fehler erscheint nur als kurzer Satz in den Meldungen deiner Sitzung. |

## Die Diagnose-Datei

Wenn etwas fehlt oder nicht stimmt, kannst du eine Diagnose erstellen. Sie entsteht nur, wenn du
es auslöst. Sie zeigt, wie die Antworten von WebUntis aufgebaut sind. Namen, Texte und Passwörter
kommen nicht hinein. Wie du sie erstellst und was genau darin steht, steht unter
[Info und Diagnose](diagnose.md#was-in-der-diagnose-steht).

## Die Meldung „Auf meinem Gerät geprüft“

In der Info der App öffnet **Auf meinem Gerät geprüft** im Browser das Formular für die Seite
[Geprüfte Geräte](geprueft.md). Darin steht schon:

- die Plattform, zum Beispiel Android
- das Gerätemodell, so wie es das Gerät selbst nennt, zum Beispiel „Google Pixel 7“ oder
  „iPhone15,2“
- das Betriebssystem mit Version
- die Version der Widgets

Nie darin stehen Namen, Schule, Zugang, der Name deines Rechners oder dein Benutzername.

Die Angaben stehen in der Adresse der Seite. Dein Browser schickt sie also an GitHub, sobald du den
Link öffnest, vorher nie. Bist du bei GitHub angemeldet, sieht GitHub sie zusammen mit deinem Konto.
Ein öffentlicher Eintrag entsteht erst, wenn du das Formular abschickst. Vorher kannst du alles
ändern oder löschen.

## Du kannst selbst nachsehen

Der ganze Code steht auf [GitHub](https://github.com/tgd1975/stundenplan-widget), unter der
MIT-Lizenz.
