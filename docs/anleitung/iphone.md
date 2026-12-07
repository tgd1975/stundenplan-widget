# iPhone und iPad

Voraussetzung: **iOS 17 oder neuer** (iPhone XS/XR und neuer) und ein **Windows-PC oder Mac** für die
Installation.

## Installation

Die App gibt es nicht im App Store. Ohne kostenpflichtiges Apple-Entwicklerkonto lässt sie sich nur
selbst installieren („Sideloading“). Das geht mit einer **kostenlosen Apple-ID**. Die App läuft
dann jeweils **7 Tage** und wird danach neu signiert; AltStore erledigt das automatisch.

### Mit AltStore (empfohlen)

AltStore übernimmt die gemeinsame Ablage von App und Widgets (App Group) beim Signieren. Ohne sie
können die Widgets die Daten der App nicht lesen.

1. **Am PC:** AltServer von [altstore.io](https://altstore.io) installieren. Unter Windows
   braucht AltServer **iTunes und iCloud von der Apple-Website** (nicht die Versionen aus dem
   Microsoft Store).
2. iPhone per Kabel anschließen und dem Computer vertrauen. Im AltServer-Symbol (Taskleiste)
   **Install AltStore** → dein iPhone wählen → Apple-ID eingeben.
3. **Am iPhone:** *Einstellungen → Allgemein → VPN und Geräteverwaltung* → deine Apple-ID →
   **Vertrauen**. Seit iOS 16 außerdem *Einstellungen → Datenschutz & Sicherheit →
   Entwicklermodus* einschalten (das iPhone startet neu).
4. Auf dem iPhone in Safari die
   [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases/latest) öffnen und
   `StundenplanWidget-iOS-….ipa` laden (landet in *Dateien → Downloads*).
5. In **AltStore → My Apps → +** die IPA-Datei wählen. Nach kurzer Zeit erscheint die App
   **Stundenplan** auf dem Home-Bildschirm.
6. App öffnen und einen [Zugang einrichten](zugaenge.md). Unten unter *Info* sollte
   **Datenaustausch mit Widgets: OK** stehen.

**Nach 7 Tagen:** AltStore signiert die App im Hintergrund neu, solange AltServer auf dem PC läuft
und iPhone und PC im selben WLAN sind. Sonst in AltStore unter *My Apps* auf **Refresh All**
tippen. Läuft die Frist ab, startet die App nicht mehr, Daten und Widgets bleiben aber erhalten
und gehen nach dem Erneuern weiter.

### Mit Sideloadly

[Sideloadly](https://sideloadly.io) (Windows/Mac) installiert die IPA-Datei direkt per Kabel:
Datei hineinziehen, Apple-ID eingeben, **Start**. Danach wie oben unter Schritt 3 vertrauen und
den Entwicklermodus einschalten. Nach 7 Tagen den Vorgang wiederholen.

!!! warning "„Datenaustausch mit Widgets: nicht verfügbar“"
    Dann hat das Signierwerkzeug die App Group nicht übernommen: Die App funktioniert, die Widgets
    finden aber keinen Zugang. Abhilfe: mit AltStore installieren.

!!! note "Warum nicht im App Store?"
    Das Projekt ist ein kostenloses Hobbyprojekt. Der App Store (und TestFlight) setzt das
    Apple-Entwicklerprogramm für 99 € im Jahr voraus. Die Einschätzung zu Sideloading und den
    7 Tagen beruht auf den Regeln von Apple für kostenlose Apple-IDs; sie kann sich mit neuen
    iOS-Versionen ändern.

## Widgets hinzufügen

1. Auf dem Home-Bildschirm lange auf eine freie Stelle drücken → **Bearbeiten** →
   **Widget hinzufügen** (iOS 17: **+** oben links).
2. **Stundenplan** suchen und eines der Widgets wählen: Stundenplan, Hausübungen, Tests,
   Klassenbuch, Sammel oder Übersicht. Mit Wischen zwischen **mittel** und **groß** wählen und
   **Widget hinzufügen**.
3. Kind festlegen: lange auf das Widget drücken → **Widget bearbeiten** → **Kind** (ein
   bestimmtes Kind oder „Alle“). Beim Sammelwidget auch den **Startreiter**.

Mehrere Widgets gleichzeitig sind möglich, z. B. eine Übersicht für alle und je ein Stundenplan
pro Kind. Wie die Widgets aussehen, zeigt die App unter **Vorschau der Widgets**.

## Bedienung im Widget

| Wo | Wirkung |
|---|---|
| ◀ ▶ neben dem Namen, oder der Name | anderes Kind (bei „Alle“) |
| Reiter (Sammelwidget) | Bereich wechseln |
| ⟳ bzw. Titel | jetzt aktualisieren (alle Zugänge) |
| Eintrag | öffnet WebUntis des Zugangs in Safari (bzw. in der Untis-App, wenn sie den Link übernimmt) |
| übrige Fläche, Fehlerzeile | öffnet die App |

Widgets auf dem iPhone können **nicht scrollen**: Sie zeigen so viele Einträge, wie hineinpassen,
darunter „+ 3 weitere“. Das große Widget zeigt etwa dreimal so viel wie das mittlere.

## Aktualisierung

- Die Widgets laden die Daten selbst, wenn sie älter sind als eingestellt (App → *Anzeige →
  Aktualisieren*, Standard 30 Minuten). **Wie oft genau, entscheidet iOS** (es teilt jedem
  Widget ein Kontingent zu) – bei viel benutzten Widgets eher öfter. ⟳ lädt jederzeit sofort.
- Zum Stundenwechsel, um Mitternacht und (bei Chanukka) um 16 Uhr wechselt die Anzeige ohne
  Netzabruf.
- Beim Öffnen der App wird ebenfalls geladen, wenn die Daten veraltet sind; in der App lädt
  „nach unten ziehen“ sofort.
- Pro Konto gibt es immer nur **eine** Anmeldung gleichzeitig, auch wenn mehrere Widgets und die
  App zugleich laden wollen.

## Gut zu wissen

- Zwei Widgets derselben Art mit derselben Kindwahl teilen sich die Position von ◀ ▶.
- Passwörter liegen im Schlüsselbund des iPhones, nur auf diesem Gerät (keine iCloud-Synchronisation).
- iPad: die App und die Widgets laufen dort genauso, zusätzlich in der Größe **extra groß**.
