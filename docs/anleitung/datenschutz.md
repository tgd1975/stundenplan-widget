# Datenschutz

- **Kein Server dazwischen.** Die Widgets verbinden sich direkt mit dem WebUntis-Server deiner
  Schule – und für die Schulsuche mit `schoolsearch.webuntis.com`. Es gibt keine weiteren Server,
  keine Werbung, kein Tracking, keine Statistik.
- **Nur verschlüsselt:** Alle Verbindungen laufen über `https://`. Eine Server-Adresse mit
  `http://` lehnen die Widgets ab.
- **Zugangsdaten bleiben auf dem Gerät.**
    - Windows: Passwort mit Windows-DPAPI verschlüsselt (nur mit deinem Windows-Konto lesbar)
    - Mac: Passwort nur im Anmelde-Schlüsselbund (keine iCloud-Synchronisation); Einstellungen und
      Zwischenspeicher kann nur dein Benutzer lesen
    - Android: Passwort mit einem Schlüssel aus dem Android-Keystore verschlüsselt; Sicherung der
      App-Daten ist ausgeschaltet
    - iPhone: Passwort im Schlüsselbund des Geräts (nur dieses Gerät, keine iCloud-Synchronisation);
      die Widgets lesen es über die gemeinsame App Group
    - Linux: nur im Schlüsselbund (GNOME-Schlüsselbund, KWallet oder KeePassXC über libsecret) –
      ohne Schlüsselbund speichert das Widget kein Passwort
- **Zwischenspeicher:** Die zuletzt geladenen Daten liegen lokal, damit die Widgets auch offline
  etwas zeigen. Beim Entfernen eines Zugangs werden sie gelöscht. Unter Linux kann nur dein
  Benutzer Einstellungen und Zwischenspeicher lesen.
- **Quelloffen:** Der gesamte Code ist auf
  [GitHub](https://github.com/tgd1975/stundenplan-widget) einsehbar (MIT-Lizenz).
