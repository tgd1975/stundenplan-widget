# Entwicklung: Überblick

## Aufbau des Repos

```text
android/        Android-App (Kotlin, Framework-APIs, keine Abhängigkeiten)
  core/src/main/kotlin/de/stundenplanwidget/app/core/   Datenkern ohne android.* (Modul :core, JVM-testbar)
  app/src/main/java/de/stundenplanwidget/app/           Widgets, Einstellungen, Hintergrundabruf
ios/            iPhone-App mit Widgets (Swift, SwiftUI/WidgetKit, ab iOS 17)
  Core/         Datenkern als Swift-Paket ohne UIKit (swift test, auch unter Linux)
  App/ Widgets/ Shared/   App, Widget-Erweiterung, gemeinsamer Speicher und Darstellung
  project.yml   Xcode-Projekt (XcodeGen)
mac/            Mac-App (Swift, AppKit/SwiftUI, ab macOS 13) – baut die Quellen aus ios/Core mit
windows/        Windows-Widget (C# / WinForms, .NET 8; Projektdateien `*.csproj`, `dotnet build`)
  src/          Quellcode (App; `kern/` baut davon nur den Kern ohne Oberfläche)
  tests/        Tests (`dotnet test`, MSTest um die Prüfungen `Check(…)`)
linux/          Conky-Widgets (Python ≥ 3.10, nur Standardbibliothek)
  untis.py      Datenkern – Referenzimplementierung
  feste.py      Jahreszeiten, Feste, Geburtstage – Referenzimplementierung
  stundenplan.py  Kommandozeile und Einrichtungsdialog
  konfig.py, schluessel.py, abruf.py, conky.py, widgets.py, diagnose.py  Einstellungen, Schlüsselspeicher, Abruf,
                Darstellung, Widget-Verwaltung, Diagnose (Aufbau: linux/README.md)
  texte.py      erzeugt aus gemeinsam/texte.json
assets/decor/   Schmuckbilder (erzeugt mit tools/make_decor.py)
gemeinsam/      Testfälle, fiktive Daten und alle sichtbaren Texte für alle Plattformen (erzeugt mit tools/gemeinsam.py
                und tools/gemeinsam_texte.py; README.md, texte.md)
tools/          mock_untis.py (nachgebauter WebUntis-Server), gemeinsam.py, gemeinsam_texte.py, make_decor.py, make_logo.py, versionen.py
docs/           Website mit der Anleitung (MkDocs); entwicklung/, feste/ und DESIGN.md nur im Repo
  feste/        Regeln für alle Feste, je Fest ein Konzept zur fachkundigen Durchsicht
  gestaltung/   Logo, Farben, Schrift (README.md, tokens.json), CSS der Website
.github/        CI, Releases, Pages, Issue-Vorlagen
.claude/        Skills und Agents für Claude Code (Abläufe, Umsetzer, Prüfer)
konzepte/       Konzepte: offen/ in Arbeit, erledigt/ umgesetzt oder verworfen (README.md)
```

## Grundsätze

1. **Gleiche Regeln überall.** Die Python-Module `linux/untis.py` und `linux/feste.py` sind die
   Referenz; Android (Kotlin), iPhone (Swift, vom Mac mitbenutzt) und Windows (C#) setzen dieselben Regeln um. Wer Logik ändert,
   ändert sie auf allen Plattformen und in den Tests. Die Regeln stehen in
   [Regeln und Datenmodell](../DESIGN.md).
2. **Keine Abhängigkeiten zur Laufzeit.** Windows: nur .NET 8 mit WinForms (die ZIP bringt die Laufzeit mit) und ein
   Paket von Microsoft für DPAPI, mit fester Version und Lock-Datei; nur im MSIX für das Widget-Board zusätzlich das Windows App SDK
   (Microsoft, fest versioniert, eigene Lock-Datei, mit eigener Laufzeit im Paket – die ZIP enthält es nicht). Android: nur Framework-APIs (kein AndroidX). iPhone und Mac: nur Apple-Frameworks (keine Swift-Pakete). Linux: nur die
   Python-Standardbibliothek. Das hält Installation und Prüfung einfach.
3. **Eine Sitzung pro Konto, sparsam abrufen.** Die Widgets melden sich an, holen alles seriell
   und melden sich ab. Ob WebUntis mehrere API-Sitzungen eines Kontos gleichzeitig zulässt, ist
   ungeprüft; die Sitzung im Browser beendet ein Abruf nicht
   ([Schnittstellen](schnittstellen.md)).
4. **Fehler pro Bereich.** Ein gesperrter Bereich (z. B. Klassenbuch) darf die anderen nicht
   verhindern. Falsche Zugangsdaten stoppen automatische Wiederholungen.
5. **Keine persönlichen Daten** in Tests, Issues oder Logs. Testdaten sind fiktiv
   (`tools/mock_untis.py`).
6. **Verschlüsselung ist Pflicht, nie eine Option.** Passwörter nur im Schlüsselspeicher des
   Systems, Verbindungen nur über HTTPS, kein Rückfall auf Schwächeres:
   [Sicherheit und Verschlüsselung](sicherheit.md).

## Arten von Dateien

| Art | Wo | Wie sie sich ändert |
| --- | --- | --- |
| Dokumentation | `docs/` (Website), `docs/entwicklung/`, die READMEs | wird mit dem Code wahr gehalten; ein Review der Dokumentation korrigiert sie |
| Vorgabe | `docs/DESIGN.md`, `docs/gestaltung/`, `docs/feste/`, [sicherheit.md](sicherheit.md) | mit der Änderung, die sie betrifft (Skills `alle-plattformen`, `fest`); die Sicherheitsregeln ändert nur der Besitzer |
| Konzept | `konzepte/offen/`, `konzepte/erledigt/` | durch die Arbeit, zu der es gehört; ein Review liest Entscheidungen, schreibt sie nie um |
| Todos | `TODO.md` | nach den Regeln im Kopf der Datei |

## Weiter

- [WebUntis-Schnittstellen](schnittstellen.md) – welche Endpunkte, was belegt ist, was nicht
- [Sicherheit und Verschlüsselung](sicherheit.md) – verbindliche Regeln SI-1 bis SI-12
- [Texte für alle Plattformen](texte.md) – `gemeinsam/texte.json`, Regel für neue Texte, Erzeuger und Prüfung
- [Gestaltung](../gestaltung/README.md) – Logo, Farben, Schrift, Bausteine der Widgets
- [Website](website.md) – Aufbau, Schreibweise und Bilder der Anleitung
- [Bauen und Testen](bauen.md)
- [Branches, CI und Releases](releases.md) – Pull Requests, Commit-Format, Versionen
- [Microsoft Store](store.md) – erste Einreichung von Hand, Zugangsdaten für den Upload im Release-Lauf
- [Feste](../feste/README.md) – Regeln für alle Feste, je Fest ein Konzept zur Durchsicht
- [Konzepte](../../konzepte/README.md) – offene und erledigte Konzepte, ihre Kürzel und ihr Lebenslauf
- [Mitmachen](mitmachen.md)
