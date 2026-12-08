# TODO

Nächste Kennung: TD-59

Aufbau: offene Todos oben unter „Für dich“ (nur der Besitzer kann sie erledigen), eine Zeile pro
Todo: `- [ ] TD-<n> - **Was:** Befehl oder Link – warum. *(Chat)*`. Erledigte abhaken, mit Datum
nach „Erledigt“ verschieben (neueste zuerst), nie löschen. Kennungen werden nicht wiederverwendet.

## Für dich

- [ ] TD-1 - **Android-Signaturschlüssel anlegen und als Secrets hinterlegen** (Anleitung:
  `docs/entwicklung/releases.md#signaturschlüssel-für-android`) – ohne ihn hat jede APK einen
  neuen Debug-Schlüssel, Updates gehen nur nach Deinstallation. Im Debug-Betrieb (Betas) nicht nötig;
  spätestens vor dem ersten stabilen Release 2.0.0, danach wäre ein Schlüsselwechsel eine
  inkompatible Änderung. *(Branching/Releases)*
- [ ] TD-7 - **iPhone-App auf einem echten iPhone testen:** `StundenplanWidget-iOS-….ipa` vom
  neuesten Release mit AltStore installieren (`docs/anleitung/iphone.md`), Zugang einrichten,
  Widgets hinzufügen; unter *Info* muss „Datenaustausch mit Widgets: OK“ stehen – geprüft sind
  bisher nur Simulator und Bildschirmfotos. Fehler mit Bildschirmfoto im iPhone-Chat melden. *(iPhone)*
- [ ] TD-24 - **Android-App nach dem Update mit echtem Zugang prüfen:** neueste APK vom Release
  installieren, Zugang testen, Stundenplan muss laden – die App verlangt jetzt TLS 1.2; mit einem
  Konto auf einem echten Gerät ist das noch nicht geprüft (nur Schulsuche und Anmeldeseite im
  Emulator mit Android 8). *(Sicherheit)*
- [ ] TD-29 - **M-6 (Test auf einem echten Mac):** `StundenplanWidget-macOS-….zip` vom obersten Release der
  [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) installieren, beim ersten
  Start unter *Systemeinstellungen → Datenschutz & Sicherheit → Dennoch öffnen* freigeben
  (`docs/anleitung/mac.md`) und einen Zugang einrichten. Prüfen: Widgets liegen hinter allen
  Fenstern auf dem Schreibtisch (auch nach Klick auf den Hintergrund), Klicken und Ziehen, Abfrage
  des Schlüsselbunds, „Beim Anmelden starten“ nach neuem Anmelden, mehrere Bildschirme – bisher lief
  die App nur in der CI. Rückmeldung im Mac-Chat. *(Mac)*
- [ ] TD-49 - **Test auf einem echten Windows-PC:** `StundenplanWidget-Windows-….zip` vom obersten
  Release der [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) entpacken, die
  Meldung „Unbekannter Herausgeber“ wie in `docs/anleitung/windows.md` übergehen und einen Zugang
  einrichten. Prüfen: Widgets liegen auf dem Desktop hinter allen Fenstern, Klicken und Ziehen,
  Zugang bleibt nach Neustart erhalten, „Mit Windows starten“ nach neuem Anmelden, Skalierung über
  100 % und mehrere Bildschirme – bisher lief das Programm nur in der CI. Fehler mit Bildschirmfoto
  im Windows-Chat melden. *(Plattformtests)*

## Gestaltung

Abweichungen von `docs/gestaltung/README.md`, gefunden am 2026-12-07. Jede Plattform nimmt die
Farben aus `tokens.json` (hell/dunkel), die Statusfarben je Design statt einer für beide, `now`
für die laufende Stunde, Pills in `on-status` auf der Statusfarbe, den Statusbalken 4 px breit.

- [ ] TD-18 - **Linux/Conky:** `THEMES` und `stundenplan.conkyrc`, `PALETTES` in `linux/feste.py`
  mit den Werten aus `seasonal` (Standard neu, Frühling, Sommer, Herbst, Ramadan dunkler); Tests.
  *(Gestaltung)*
- [ ] TD-20 - **iPhone:** `Accent` in `Core/…/Present.swift` je Design, `Feste.palettes`, Pills wie
  Android; App-Symbol aus `app-symbol.svg` (`tools/make_ios_icon.py` anpassen). Der Mac übernimmt
  beides ([Konzept](konzepte/erledigt/mac.md)). *(Gestaltung)*
- [ ] TD-21 - **Windows:** Farben in `WidgetForm.cs`, Fehlertext in `SettingsForm.cs` (heute
  `Color.Firebrick`) in `cancel`, `Feste.cs`; `app.ico` und Ersatzsymbol in `App.cs`. *(Gestaltung)*
- [ ] TD-22 - **Bildschirmfotos der Website** neu aufnehmen, wenn TD-18 bis TD-21 umgesetzt sind
  (`docs/entwicklung/website.md`, Abschnitt Bilder). *(Gestaltung)*

## Website

Rest aus [konzepte/erledigt/website.md](konzepte/erledigt/website.md).

- [ ] TD-41 - **W-6 (Plattformbilder):** Android und Mac sind drin. Offen: Linux (nach TD-18), iPhone (nach TD-20), Windows (nach TD-21, dort fotografiert die CI nichts) – aufgenommen mit TD-22. *(Website)*

## Mac

Rest aus [konzepte/erledigt/mac.md](konzepte/erledigt/mac.md).

- [ ] TD-57 - **M-7 (feste Signatur):** selbst signiertes Code-Signing-Zertifikat als Secrets
  `MAC_SIGN_P12_BASE64`/`MAC_SIGN_PASSWORD`, `build.sh` signiert damit, sonst ad hoc; Anleitung zum
  Erzeugen in `releases.md` – bis dahin fragt der Schlüsselbund nach jedem Update. Fertig, wenn ein
  Update auf dem echten Mac ohne Abfrage läuft. *(Konzepte ordnen)*

## Nachziehen

- [ ] TD-54 - **Gesperrter oder fehlerhafter Bereich im Sammelwidget (Liste) angleichen:** die
  Plattformen zeigen ihn verschieden – Android, iPhone und Mac ersetzen den Hinweis durch eine rote
  Zeile „⚠ …“, Windows zeigt den Hinweis und darunter die Fehlerzeile, Linux zeigt den Hinweis und
  sammelt die Fehler am Widget-Ende. Das war schon vor der Liste so und ist nicht Teil davon. Zuerst
  festlegen, welche Plattform die Referenz ist (Linux, Windows oder Android), dann die anderen
  angleichen. Ein gesperrter Bereich (nicht freigegeben) erscheint nie als Fehler. *(Sammelwidget)*
- [ ] TD-55 - **Konzepte und Feste aus der CI nehmen, Verweise nachziehen:** `docs/feste/` in `tools/ci_betroffen.py` ohne Job (wie `konzepte/`) und in `pages.yml` als Auslöser ausnehmen – sonst startet jede Änderung an einem Fest-Konzept den Job „Dokumentation“ und baut nach dem Merge die Website neu; dabei die Verweise auf verschobene Konzepte nachziehen: Kopf von `tools/ci_betroffen.py` (`docs/entwicklung/ci-sparsam.md`, `release-branch.md` → `konzepte/erledigt/`), `mac/Package.swift` und der Link in `mac/README.md` (`docs/entwicklung/mac.md` → `konzepte/erledigt/mac.md`). Im nächsten Pull Request, der `ci_betroffen.py` bzw. `mac/` ohnehin ändert – allein kostete das alle CI-Jobs bzw. den Mac-Job. *(Konzepte ordnen)*
- [ ] TD-58 - **Nachziehen Android (Meldung beim Speichern):** lehnt der Keystore das Passwort ab, steht dort nur
  „Interner Fehler“ – eigene Meldung mit Abhilfe wie auf dem iPhone (aus #109). *(Sicherheit)*

## Erledigt

- [x] TD-35 - **RB-6 (Erstes Release über `release`):** `v2.0.0-beta.12` über #92 veröffentlicht, alle
  Tags gesetzt, Versionen wie geplant (15366b1). [2026-12-08]
- [x] TD-56 - **Ramadan und Zuckerfest mit täglich wechselnden Bildern:** 15 Bilder im Ramadan der
  Reihe nach ab dem 1. Ramadan, drei am Zuckerfest; `ramadan` und `zuckerfest` im Stil der neuen
  Bilder nachgezeichnet; Referenz, Android, Swift-Kern (iPhone und Mac) und Windows mit denselben
  Testterminen (feat/ramadan-bilder). [2026-12-08]
- [x] TD-52 - **Vorausgefülltes Gerätformular prüfen:** Gerät, System und Version werden vorausgefüllt, die Auswahl „Plattform“ nicht – daraus ist ein Textfeld geworden (fix/plattform-feld). [2026-12-08]
- [x] TD-53 - **Nachziehen Windows-Fehlerfarbe:** Fehler im Einstellungsfenster in `cancel` statt
  `Color.Firebrick`, rot nur bei Zugangsfehler (nicht bei null Kindern), Hinweis „Kopieren nicht
  möglich“ in `docs/gestaltung/README.md` (#89). [2026-12-08]
- [x] TD-51 - **Nachziehen nach VL-1 bis VL-4:** fester Fehlertext der Diagnose überall, „Diagnose
  erstellen …“ auf dem iPhone, „Kopiert“ nach 2 s auf Windows und Android, Einzahl im Verbindungstest,
  Text nach dem Verbindungstest auf allen Plattformen zeichengleich, Reihenfolge „Fehlerbehandlung“
  wie Linux, Testdaten nur aus dem Mock, Protokolle, Absturzdateien und stderr nur mit festen Texten
  (SI-7, unter Linux auch Threads), Android ohne Sicherung und Gerätewechsel (#85, ersetzt #83); SI-7
  nennt den Zwischenspeicher der Anzeige (#86). [2026-12-08]
- [x] TD-50 - **Linux-Widgets neu eingestellt:** Namen, Geburtstage, Design, Fest, Kürzel, Lehrkraft
  und Anordnung wieder eingetragen; die Installation aus `main` (3081c9a) ließ die Einstellungen
  unverändert. [2026-12-08]
- [x] TD-48 - **VL-4 (Linux und Anleitungen):** Linux: Info als eigenes Fenster mit „Keine Werbung …“, Lizenztext und „Diagnose erstellen …“ unter „Fehlerbehandlung“, Bedienelemente dunkel in `accent`, Rand sichtbar 24 px, Leiste oben frei, Block bricht um, „Frei (bleibt stehen)“ lässt die Widgets stehen, Tests nie gegen die echte Konfiguration; Anleitungen aller Plattformen und `docs/gestaltung/README.md` (#77). [2026-12-08]
- [x] TD-47 - **VL-3 (Mac und iPhone):** Diagnose im Swift-Kern nach den Regeln der Referenz (#72, #74), Info mit Diagnose auf beiden; Mac: Anordnungen mit Reihenfolge und Höhe je Widget, Bedienelemente hell `tinte`, dunkel `accent`, Hauptknopf `tinte`; Altersberechnung weg (#70, #75, #78). [2026-12-08]
- [x] TD-46 - **VL-2 (Android):** Info mit Lizenztext und Diagnose (Teilen), gefüllte Bedienelemente hell `tinte`, dunkel `accent` (`control`), Überschriften in Systemfarbe, Altersberechnung weg (#71). [2026-12-08]
- [x] TD-45 - **VL-1 (Windows):** Info mit Version, Lizenztext, Links und Diagnose (Speichern-Dialog), Anordnungen frei/Zeile/Spalte/Block mit Reihenfolge und Höhe je Widget, Überschriften in Systemfarbe, Altersberechnung weg (#69). [2026-12-08]

- [x] TD-44 - **W-9 (Was ist neu):** Seite aus Tags und Commits (`tools/versionen.py`), „Das Wichtigste“ je stabiler Version (Branch `docs/website-neu`). [2026-12-07]
- [x] TD-43 - **W-8 (Geprüfte Geräte):** `docs/geprueft.yml`, Seite und Zeile je Plattformseite, Test, Issue-Vorlage (Branch `docs/website-geprueft`). [2026-12-07]
- [x] TD-42 - **W-7 (übrige Texte):** Plattformseiten, Zugänge und Kinder, Häufige Fragen, Datenschutz (Branch `docs/website-texte`). [2026-12-07]
- [x] TD-40 - **W-5 (Feste-Seite):** Bilder je Jahreszeit und Fest und der Einstellung „Design“ auf Android (Branch `docs/website-feste`). [2026-12-07]
- [x] TD-39 - **W-4 (Startseite):** Stundenplan-Bild, fünf Geräte, „Was du brauchst“, sechs Karten; Stand-Tabelle weg, neues Bild im README (Branch `docs/website-startseite`). [2026-12-07]
- [x] TD-38 - **W-3 (Widget-Seiten):** Überblick, sechs Seiten im festen Aufbau und „Bedienung“; Doppeltes von den Plattformseiten entfernt (Branch `docs/website-widget-seiten`). [2026-12-07]
- [x] TD-37 - **W-2 (Android-Bilder):** `WidgetBilder` schreibt je Widget eine Datei samt Ausschnitten, Design und Tag als Argument; 54 Bilder im Standard-Design (Branch `docs/website-android-bilder`). [2026-12-07]
- [x] TD-36 - **W-1 (Navigation):** fünf Reiter nach Fragen, „Erste Schritte“ wird „Was du brauchst“, alte Adressen leiten um (Branch `docs/website-navigation`). [2026-12-07]
- [x] TD-34 - **RB-5 (Nachweis Quelle):** Probe-Pull-Request 34 von `test/rb5-quelle` nach `release` war blockiert („Quelle ist main“), geschlossen, Branch gelöscht. [2026-12-07]
- [x] TD-33 - **RB-4 (Nachweis Merge auf `main`):** Pull Request 32 ohne Apple-Job gemergt; danach liefen auf `main` nur iPhone und Mac, kein Release. [2026-12-07]
- [x] TD-32 - **RB-3 (Branch):** `release` auf `v2.0.0-beta.11` angelegt und geschützt, direkter Push wird abgelehnt, für GitHub Pages erlaubt; Quelle der Website auf „GitHub Actions“ umgestellt. [2026-12-07]
- [x] TD-31 - **RB-2 (Verweise und Doku):** Installer-Befehl zeigt auf `release`; `releases.md`, `CLAUDE.md` und `ci-sparsam.md` beschreiben den neuen Ablauf (Branch `feat/release-branch`). [2026-12-07]
- [x] TD-30 - **RB-1 (Workflows):** Apple-Jobs erst nach dem Merge und im Release, Release und Website nur vom Branch `release` (Branch `feat/release-branch`). [2026-12-07]
- [x] TD-28 - **M-5 (Anleitung), Mac:** `docs/anleitung/mac.md` mit Bildern hell und dunkel, Mac auf den übrigen Seiten, in README und Issue-Vorlagen (Branch `feat/mac-release`). [2026-12-07]
- [x] TD-27 - **M-4 (Paket und Release), Mac:** `mac/build.sh --paket` für Apple Silicon und Intel; der Mac ist Artefakt in Versionen, CI und Release (Branch `feat/mac-release`). [2026-12-07]
- [x] TD-26 - **M-3 (Einstellungen), Mac:** Fenster „Zugänge & Einstellungen“ und „Beim Anmelden starten“ (Branch `feat/mac-release`). [2026-12-07]
- [x] TD-25 - **M-2 (Widgets und Menüleiste), Mac:** Widget-Fenster auf dem Schreibtisch, Menüleiste und Kontextmenü, nach der neuen Gestaltung; Bildschirmfotos und Startprobe in der CI (Branch `feat/mac-widgets`). [2026-12-07]
- [x] TD-19 - **Android:** auf „Heft & Marker“ umgestellt – Farben aus `tokens.json` hell/dunkel, Statusfarben je Design, `now` für die laufende Stunde, Pills und Balken nach Guide, saisonale Paletten, adaptives App-Symbol mit Schutzzone und einfarbig; `GestaltungTest` prüft gegen `tokens.json` (PR #22). [2026-12-07]
- [x] TD-16 - **SI-5 (nur HTTPS), TLS-Version unter Android:** eigene `SSLSocketFactory`, die nur TLS 1.2 und 1.3 zulässt, Zertifikatsprüfung beim System; im Emulator mit Android 8 geprüft (Branch `fix/android-tls`). [2026-12-07]
- [x] TD-23 - **M-1 (Gerüst und Speicher), Mac:** `mac/` mit Speicher, Schlüsselbund, HTTPS-Prüfung und Abruf ohne Oberfläche; CI-Job „Mac“ auf `macos-15` (Branch `feat/mac-geruest`). [2026-12-07]
- [x] TD-17 - **Neue Gestaltung freigeben:** freigegeben; die Plattformen stellen nach `docs/gestaltung/README.md` um (TD-18 bis TD-22). [2026-12-07]
- [x] TD-15 - **SI-5 (nur HTTPS), TLS-Version unter Windows:** fest TLS 1.2 statt Systemstandard (eceb237). [2026-12-07]
- [x] TD-14 - **SI-5 (nur HTTPS), Schulsuche:** `STUNDENPLAN_WIDGET_SEARCH_URL` konnte die Suche unter Linux und Windows auf eine beliebige Adresse umleiten; entfernt (cdf6a0f, eceb237). [2026-12-07]
- [x] TD-13 - **SI-2 (kein Rückfall), leeres Passwort:** Windows, Android und iPhone meldeten sich mit leerem Passwort an, wenn es nicht lesbar war; jetzt Fehlermeldung ohne Anmeldung (eceb237, 3089f9e). [2026-12-07]
- [x] TD-12 - **SI-2 und SI-11 (Passwort unter Windows):** kein Base64-Rückfall ohne DPAPI mehr, `config-v1.txt` ohne Passwort; alte Linux-Klartextdatei wird vor dem Löschen überschrieben (eceb237, cdf6a0f). [2026-12-07]
- [x] TD-10 - **SI-9 (Auslieferung) in `linux/get.sh`:** bricht ohne `SHA256SUMS.txt` oder `sha256sum` ab (cdf6a0f). [2026-12-07]
- [x] TD-9 - **SI-6 (privater Bereich) unter Linux:** Ordner `0700`, Dateien `0600`, vorhandene beim Start nachgezogen (cdf6a0f). [2026-12-07]
- [x] TD-8 - **SI-5 (nur HTTPS):** `http://` wird auf allen vier Plattformen abgelehnt, Mock nur in Tests und Android-Debug-Builds (cdf6a0f, eceb237, 3089f9e). [2026-12-07]
- [x] TD-11 - **Mac-Zeilen in `docs/entwicklung/sicherheit.md` freigeben:** freigegeben; SI-1 und SI-6 haben eine Zeile „Mac“, die Spalte Mac unter „Stand“ trägt der Mac-Chat nach, sobald der Code auf `main` ist. [2026-12-07]
- [x] TD-5 - **S-4 (Branch-Schutz) und Merge von PR 3 freigeben:** freigegeben; Pflichtprüfungen von `main` sind jetzt „CI“ und „Emulator“. [2026-12-07]
- [x] TD-4 - **S-3 (Nachweis)** Reine Doku-Änderung (PR 4): nur Doku, „Versionen“, „CI“, „Emulator“ liefen, Rest übersprungen, mergebar; PR geschlossen, Branch gelöscht. [2026-12-07]
- [x] TD-6 - **S-5 (Doku)** Workflows, Pflichtprüfungen und Tabelle der Bereiche in `docs/entwicklung/releases.md`. [2026-12-07]
- [x] TD-3 - **S-2 (Workflows)** `ci.yml` mit „Betroffen?“ und „CI“, `android-emulator.yml` nutzt dasselbe Skript. [2026-12-07]
- [x] TD-2 - **S-1 (Skript)** `tools/ci_betroffen.py` mit Tests. [2026-12-07]
