# Datenschutz

- **Kein Server dazwischen.** Die Widgets verbinden sich direkt mit dem WebUntis-Server deiner
  Schule – und für die Schulsuche mit `schoolsearch.webuntis.com`. Es gibt keine weiteren Server,
  keine Werbung, kein Tracking, keine Statistik.
- **Zugangsdaten bleiben auf dem Gerät.**
    - Windows: Passwort mit Windows-DPAPI verschlüsselt (nur mit deinem Windows-Konto lesbar)
    - Android: Passwort mit einem Schlüssel aus dem Android-Keystore verschlüsselt; Sicherung der
      App-Daten ist ausgeschaltet
    - iPhone: Passwort im Schlüsselbund des Geräts (nur dieses Gerät, keine iCloud-Synchronisation);
      die Widgets lesen es über die gemeinsame App Group
    - Linux: im Schlüsselbund (GNOME-Schlüsselbund/KWallet über libsecret); ohne `secret-tool` in
      einer Datei, die nur dein Benutzer lesen kann (dann unverschlüsselt)
- **Zwischenspeicher:** Die zuletzt geladenen Daten liegen lokal, damit die Widgets auch offline
  etwas zeigen. Beim Entfernen eines Zugangs werden sie gelöscht.
- **Quelloffen:** Der gesamte Code ist auf
  [GitHub](https://github.com/tgd1975/stundenplan-widget) einsehbar (MIT-Lizenz).
