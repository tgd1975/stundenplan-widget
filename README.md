<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/gestaltung/logo-dunkel.svg">
  <img src="docs/gestaltung/logo.svg" alt="stundenplan-widget" height="48">
</picture>

# stundenplan-widget

[![CI](https://github.com/tgd1975/stundenplan-widget/actions/workflows/ci.yml/badge.svg)](https://github.com/tgd1975/stundenplan-widget/actions/workflows/ci.yml)
[![Dokumentation](https://img.shields.io/badge/Doku-GitHub%20Pages-blue)](https://tgd1975.github.io/stundenplan-widget/)
[![Release](https://img.shields.io/github/v/release/tgd1975/stundenplan-widget?include_prereleases&label=Release)](https://github.com/tgd1975/stundenplan-widget/releases)

Widgets für **Windows**, **Mac**, **Android**, **iPhone** und **Linux** mit Daten aus **WebUntis**: Stundenplan
(heute, nach der letzten Stunde der nächste Schultag), die nächste Stunde (Jetzt, Pause, Dann, Danach), Hausübungen, Tests, Klassenbucheinträge,
Abwesenheiten, Mitteilungen, ein Sammelwidget als Liste und eine Übersicht mit dem
Wichtigsten. Für Schüler- und Eltern-Konten, auch mit
mehreren Kindern. Optional mit einem Design, das Jahreszeiten, Feste und Geburtstage aufgreift.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/bilder/android-stundenplan-standard-dunkel.png">
  <img src="docs/assets/bilder/android-stundenplan-standard-hell.png" width="300"
       alt="Stundenplan-Widget mit laufender Stunde, Entfall, Vertretung, Raumänderung und Prüfung">
</picture>

**Anleitung: <https://tgd1975.github.io/stundenplan-widget/>**

| | |
|---|---|
| Herunterladen | [Releases](https://github.com/tgd1975/stundenplan-widget/releases) – APK, Windows-ZIP, Mac-ZIP, iPhone-IPA, Linux-Paket |
| Installation | [Windows](https://tgd1975.github.io/stundenplan-widget/anleitung/windows/) · [Mac](https://tgd1975.github.io/stundenplan-widget/anleitung/mac/) · [Android](https://tgd1975.github.io/stundenplan-widget/anleitung/android/) · [iPhone](https://tgd1975.github.io/stundenplan-widget/anleitung/iphone/) · [Linux](https://tgd1975.github.io/stundenplan-widget/anleitung/linux/) |
| Fragen, Fehler | [Häufige Fragen](https://tgd1975.github.io/stundenplan-widget/anleitung/faq/) · [Issues](https://github.com/tgd1975/stundenplan-widget/issues) |
| Mitmachen | [CONTRIBUTING.md](CONTRIBUTING.md) · [Entwickler-Doku](docs/entwicklung/index.md) · [Bauen und Testen](docs/entwicklung/bauen.md) |

## Aufbau

| Ordner | Inhalt |
|---|---|
| [`windows/`](windows/) | Desktop-Widget für Windows 10/11 (C# 5/WinForms; `build.cmd` kompiliert mit Windows-Bordmitteln) |
| [`android/`](android/) | Homescreen-Widgets für Android 8+ (Kotlin, ohne Zusatzbibliotheken) |
| [`ios/`](ios/) | App mit Homescreen-Widgets für iPhone/iPad ab iOS 17 (Swift, SwiftUI/WidgetKit, ohne Zusatzbibliotheken) |
| [`mac/`](mac/) | Menüleisten-App mit Widget-Fenstern ab macOS 13 (Swift, mit dem Datenkern aus `ios/Core`) |
| [`linux/`](linux/) | Conky-Widgets + Python-Datenkern (Referenzimplementierung) |
| [`docs/`](docs/) | Website mit der Anleitung (MkDocs); [Entwickler-Doku](docs/entwicklung/index.md) und [DESIGN.md](docs/DESIGN.md) mit Regeln und Schnittstellen nur hier im Repo; [Gestaltung](docs/gestaltung/README.md): Logo, Farben, Schrift |
| [`konzepte/`](konzepte/README.md) | Konzepte, offen und erledigt: Widgets für Lehrkräfte, Mac, Website, CI, Release-Branch (nur im Repo, nicht auf der Website) |
| [`docs/feste/`](docs/feste/README.md) | Regeln für alle Feste und je Fest ein Konzept zur fachkundigen Durchsicht: Weihnachten, Chanukka, Ramadan und Zuckerfest (nur im Repo) |
| [`tools/`](tools/) | Mock-WebUntis-Server für Tests, Generatoren für Schmuckbilder und Logo |

> Inoffizielles Projekt, nicht mit der Untis GmbH verbunden oder von ihr unterstützt.
> „Untis“ und „WebUntis“ sind Marken bzw. Produkte der Untis GmbH. Die Widgets nutzen den
> eigenen WebUntis-Zugang der Nutzerin/des Nutzers; Zugangsdaten bleiben auf dem Gerät.

## Lizenz

MIT – siehe [LICENSE](LICENSE).
