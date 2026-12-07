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
   [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) öffnen und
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

## Gut zu wissen

- Ein Tipp neben die Einträge oder auf die Fehlerzeile öffnet die App.
- In der App lädt Herunterziehen sofort neu. Beim Öffnen lädt sie auch, wenn die Daten alt sind.
- Zwei Widgets derselben Art mit derselben Kindwahl wechseln mit ◀ ▶ gemeinsam.
- Passwörter liegen im Schlüsselbund des iPhones, nur auf diesem Gerät, nicht in iCloud.
- Auf dem iPad gibt es die Widgets zusätzlich in der Größe **extra groß**.

## Weiter

- [Was die Widgets zeigen](../widgets/index.md)
- [Bedienung](../widgets/bedienung.md): Kind wählen, neu laden, Einträge öffnen
- [Jahreszeiten & Feste](design.md)
