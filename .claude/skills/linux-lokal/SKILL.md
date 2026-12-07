---
name: linux-lokal
description: Die Linux-Widgets (Conky und Einstellungsfenster) auf dem Rechner des Besitzers installieren, neu starten und Fehler eingrenzen – aus main statt aus einem Release, mit den bekannten Fallen (Snap-Umgebung von VS Code und Schlüsselbund, Symbol-Cache, „Desktop anzeigen“, Neustart der Widgets). Verwenden, wenn der Besitzer ein Problem mit seinen Linux-Widgets meldet („Widgets weg“, „Passwort weg“, „flackert“, „fehlt“) und nach jedem Merge einer Linux-Änderung, die er nutzen soll.
---

# Linux auf diesem Rechner

Der Besitzer nutzt die Linux-Widgets selbst, mit echtem Zugang. Seine Daten sind echt: nichts davon
in Tests, Issues, Commits oder Bilder im Repo (SI-7); das Passwort nie lesen oder ausgeben.

## Wo was liegt

| Was | Ort |
|---|---|
| Programm, Widgets (`widgets/<name>.conkyrc`) | `~/.local/share/stundenplan-widget/` |
| Einstellungen (ohne Passwort) | `~/.config/stundenplan-widget/config.json` |
| Zwischenspeicher, `refresh.lock` | `~/.cache/stundenplan-widget/` |
| Passwort | Schlüsselbund (libsecret, `secret-tool`) |
| Eintrag im App-Menü, Symbol | `~/.local/share/applications/`, `~/.local/share/icons/hicolor/` |

`P=~/.local/share/stundenplan-widget/stundenplan.py`; Befehle: `python3 $P list-widgets`,
`refresh`, `show -w <widget> -k alle`, `anordnen …`, `diagnose` (siehe `linux/README.md`,
„Bedienung“).

## Installieren

Nach dem Merge aus `main`, nicht auf ein Release warten:

```bash
cd ~/Dokumente/Projekte/stundenplan-widget && git pull -q --ff-only origin main
sh linux/install.sh
```

`install.sh` liest nur aus dem Checkout, kopiert, trägt das App-Menü ein und startet laufende
Widgets nahtlos neu. Einen Branch vor dem Merge zeigen: `sh ../stundenplan-widget-<kurzname>/linux/install.sh`
– dem Besitzer sagen, dass jetzt der Stand des Branches läuft, und nach dem Merge aus `main` neu
installieren.

## Bekannte Fallen

- **Snap-Umgebung:** Diese Shell läuft in VS Code als Snap. Mit gesetztem `SNAP_NAME` sucht
  libsecret nur die Einträge des Snaps – das Passwort fehlt scheinbar („Passwort weg“). Das
  Programm entfernt `SNAP*` selbst; eigene Aufrufe von `secret-tool` oder `python3 $P` von hier aus
  mit `env $(env | grep -o '^SNAP[^=]*' | sed 's/^/-u /') …` starten.
- **Widgets beim Schließen weg:** Conky startet über `systemd-run --user --scope` in eine eigene
  Einheit. Von Hand gestartete Conky-Prozesse aus dieser Shell hängen an VS Code und sterben mit
  ihm – Widgets deshalb über das Programm (Einstellungsfenster, `add-widget`, `install.sh`)
  starten, nicht mit `conky -c` aus der Shell.
- **„Desktop anzeigen“ (Super+D):** Widgets sind Fenster vom Typ `'dock'` unter allen anderen.
  Verschwinden sie trotzdem, `own_window_type` in der `.conkyrc` prüfen. GNOME unter Wayland hält
  Conky nicht zuverlässig auf dem Desktop (`linux/README.md`, „Desktops & Wayland“).
- **Symbol fehlt im App-Menü:** veralteter Cache –
  `gtk-update-icon-cache -f -t ~/.local/share/icons/hicolor`.
- **Bereich mit Fehler** (zum Beispiel Klassenbucheinträge mit WebUntis-Fehler -32601): Die
  Schule gibt den Bereich nicht frei. Das Widget soll ihn leer oder „nicht freigegeben“ zeigen,
  nie als Fehler – sonst ist es ein Fehler im Programm, auf allen Plattformen (Skill
  `alle-plattformen`).
- **Designwechsel** startet alle Widgets einmal neu, ein kurzes Flackern ist dabei in Ordnung
  (Besitzer, 2026-12-07). Beim normalen Aktualisieren darf nichts verschwinden.

## Eingrenzen

1. `python3 $P list-widgets` und `pgrep -af conky` – laufen die Widgets, welche Datei?
2. `python3 $P show -w <widget> -k alle` – stimmt der Inhalt ohne Conky?
3. `python3 $P refresh` und `journalctl --user -n 50 --no-pager | grep -i -E 'conky|stundenplan'`.
4. Was der Besitzer auf dem Bildschirm sieht, kann dieser Chat nicht sehen: nach einem
   Bildschirmfoto fragen, statt zu raten.

Der Fehler kommt ins Repo mit einem Test gegen den Mock-Server, nicht mit den echten Daten.
