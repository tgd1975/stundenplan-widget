# Linux (Conky)

Die Linux-Widgets nutzen [Conky](https://github.com/brndnmtthws/conky), ein schlankes Programm,
das Text und Bilder direkt auf den Desktop-Hintergrund zeichnet.

![Conky-Widget Stundenplan](../assets/bilder/linux-stundenplan.png){ width="600" }

## Installation

Ein Befehl im Terminal erledigt alles: fehlende Pakete installieren (Conky, secret-tool, Python –
fragt dafür nach deinem Passwort), das neueste Linux-Paket herunterladen und prüfen, installieren,
den Zugang einrichten (Schulsuche im Terminal) und ein Stundenplan-Widget mit Autostart starten.

```bash
curl -fsSL https://raw.githubusercontent.com/tgd1975/stundenplan-widget/main/linux/get.sh | sh
```

Ohne `curl` (bei Ubuntu nicht immer dabei):

```bash
wget -qO- https://raw.githubusercontent.com/tgd1975/stundenplan-widget/main/linux/get.sh | sh
```

Derselbe Befehl bringt eine bestehende Installation auf den neuesten Stand; die Einstellungen
bleiben. Geht mit Debian/Ubuntu (apt), Fedora (dnf) und Arch (pacman).

??? note "Von Hand installieren"

    ```bash
    sudo apt install conky-all libsecret-tools
    ```

    (Fedora: `sudo dnf install conky libsecret`, Arch: `sudo pacman -S conky libsecret`)

    Das Linux-Paket `stundenplan-widget-linux-….tar.gz` von der
    [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases/latest) entpacken, dann:

    ```bash
    sh linux/install.sh
    ```

    Das Skript kopiert alles nach `~/.local/share/stundenplan-widget/`, richtet beim ersten Mal den
    Zugang ein und startet ein Stundenplan-Widget mit Autostart.

## Weitere Widgets

```bash
P=~/.local/share/stundenplan-widget/stundenplan.py
```

```bash
python3 $P add-widget uebersicht --position top_left
```

```bash
python3 $P add-widget hausuebungen -k mia --theme hell
```

| Befehl | Wirkung |
|---|---|
| `python3 $P setup` | Zugänge, Anzeige, Design, Geburtstage, Namen der Kinder |
| `python3 $P kinder` | gefundene Kinder |
| `python3 $P add-widget ART [-k KIND] [--position …] [--theme hell]` | Widget anlegen (mit Autostart) |
| `python3 $P list-widgets` / `remove-widget NAME` | Widgets verwalten |
| `python3 $P show -w tests` | Inhalt im Terminal |
| `python3 $P refresh` | sofort neu laden |
| `python3 $P diagnose` | anonymisierte Serverantworten für eine Fehlermeldung |

Widget-Arten: `stundenplan`, `hausuebungen`, `tests`, `klassenbuch`, `sammel`, `uebersicht`.
`-k` nimmt Vorname, Nachname, Schüler-ID oder `alle` (Wechsel alle 20 Sekunden; mit `--rotate`
änderbar). Conky kann nicht auf Klicks reagieren – deshalb wechselt es automatisch.

## Wayland

| Desktop | Hinweis |
|---|---|
| X11 (alle) | funktioniert direkt |
| KDE Plasma, Sway, Hyprland unter Wayland | in der `.conkyrc` `out_to_wayland = true, out_to_x = false,` aktivieren |
| GNOME unter Wayland | Conky bleibt nicht zuverlässig auf dem Desktop → bei der Anmeldung „GNOME unter Xorg“ wählen |

## Deinstallieren

```bash
pkill -f stundenplan-widget/; rm -r ~/.local/share/stundenplan-widget ~/.config/stundenplan-widget ~/.cache/stundenplan-widget ~/.config/autostart/stundenplan-widget*.desktop
```

Passwörter aus dem Schlüsselbund entfernen: `secret-tool clear service stundenplan-widget`
