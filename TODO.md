# TODO

Nächste Kennung: TD-110

Aufbau: offene Todos oben unter „Für dich“ (nur der Besitzer kann sie erledigen), gegliedert in
„Allgemein“ und je Plattform (Android, iPhone, Mac, Windows, Linux) – die Abschnitte bleiben auch
leer stehen. Danach je ein Abschnitt für ein Konzept in Umsetzung (die Schritte des Auftrags, kein Besitzer-Todo),
vor „Erledigt“. Eine Zeile pro Todo: `- [ ] TD-<n> - **Was:** Befehl oder Link – warum. *(Chat)*`. Erledigte abhaken, mit Datum
nach „Erledigt“ verschieben (neueste zuerst), nie löschen. Kennungen werden nicht wiederverwendet.

## Für dich

### Allgemein

### Android

- [ ] TD-82 - **Kompakte Sicht auf einem echten Android-Gerät prüfen:** Stundenplan mit „Kompakt“ in einem niedrigen Widget auf dem echten Startbildschirm – steht die laufende Stunde sichtbar (das Scrollen ist eine Näherung)? Teil (1), die überfälligen Hausübungen, ist mit TD-84 erledigt. *(Chat)*

### iPhone

- [ ] TD-7 - **iPhone-App auf einem echten iPhone testen:** `StundenplanWidget-iOS-….ipa` vom
  neuesten Release mit AltStore installieren (`docs/anleitung/iphone.md`), Zugang einrichten,
  Widgets hinzufügen; unter *Info* muss „Datenaustausch mit Widgets: OK“ stehen – geprüft sind
  bisher nur Simulator und Bildschirmfotos. Fehler mit Bildschirmfoto im iPhone-Chat melden. *(iPhone)*

### Mac

- [ ] TD-29 - **M-6 (Test auf einem echten Mac):** `StundenplanWidget-macOS-….zip` vom obersten Release der
  [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) installieren, beim ersten
  Start unter *Systemeinstellungen → Datenschutz & Sicherheit → Dennoch öffnen* freigeben
  (`docs/anleitung/mac.md`) und einen Zugang einrichten. Prüfen: Widgets liegen hinter allen
  Fenstern auf dem Schreibtisch (auch nach Klick auf den Hintergrund), Klicken und Ziehen, Abfrage
  des Schlüsselbunds, „Beim Anmelden starten“ nach neuem Anmelden, mehrere Bildschirme – bisher lief
  die App nur in der CI. Rückmeldung im Mac-Chat. *(Mac)*
- [ ] TD-57 - **M-7 (feste Mac-Signatur) – Zertifikat anlegen:** auf Linux die Befehle aus `docs/entwicklung/releases.md`, Abschnitt „Signatur der Mac-App“, ausführen (erzeugt Schlüssel und Zertifikat, setzt die Secrets `MAC_SIGN_KEY_PEM` und `MAC_SIGN_CERT_PEM` mit `gh secret set`, löscht den Ordner wieder) – ohne sie signiert jedes Release ad hoc und der Schlüsselbund fragt nach jedem Update. Fertig, wenn nach dem nächsten Release ein Update auf einem echten Mac ohne Abfrage läuft (`codesign -dvv` zeigt `Authority=Stundenplan Widget Mac`). *(Mac)*

### Windows

- [ ] TD-107 - **GU-5 (Paket und Store): Name reservieren und erste Einreichung von Hand:** nach `docs/entwicklung/store.md`, Teil 1 und 2 – im Partner Center den App-Namen reservieren, die vier Werte (Name, Publisher, PublisherDisplayName, Store ID) und den Namen dem GU-Chat nennen; danach das Paket aus dem Trockenlauf des Release-Ablaufs hochladen und einreichen. Nur so kommt die App in den Store (Microsoft erlaubt die erste Einreichung nicht über die Schnittstelle). *(Regie GU)*
- [ ] TD-108 - **GU-5 (Paket und Store): Zugangsdaten für den Upload eintragen:** erst nach der Veröffentlichung (TD-107), nach `docs/entwicklung/store.md`, Teil 3 – Entra-App mit Rolle Manager in Partner Center, Environment `microsoft-store` mit Schutzregel und den vier Secrets `MSSTORE_…`. Ohne sie überspringt der Release-Lauf den Upload mit einer Meldung. *(Regie GU)*
- [ ] TD-106 - **GU-1 (Windows-Probe) am echten PC:** Artefakt `windows-probe` aus dem neuesten Lauf
  „Windows-Probe“ laden, `installieren.ps1`, Win+W, die vier Probe-Widgets hinzufügen, fotografieren und
  `bericht.ps1` wie in `probe/windows-widget/README.md`, Abschnitt „Am echten PC“ – nur dort lässt sich
  klären, ob die Karte unser Bild zeigt (GUE-1), welche Maße klein/mittel/groß haben und ob „klein“ am
  Sperrbildschirm erscheint; danach `entfernen.ps1`. Dazu für die Übernahme (GU-5): Zeigt das Testpaket
  beim ersten Start den Zugang einer eingerichteten ZIP-Fassung, und schreibt es in deren echten Ordner
  `%APPDATA%\StundenplanWidget`? *(Regie GU)*
- [ ] TD-49 - **Test auf einem echten Windows-PC:** `StundenplanWidget-Windows-….zip` vom obersten
  Release der [Release-Seite](https://github.com/tgd1975/stundenplan-widget/releases) entpacken, die
  Meldung „Unbekannter Herausgeber“ wie in `docs/anleitung/windows.md` übergehen und einen Zugang
  einrichten. Prüfen: Widgets liegen auf dem Desktop hinter allen Fenstern, Klicken und Ziehen,
  Zugang bleibt nach Neustart erhalten, „Mit Windows starten“ nach neuem Anmelden, Skalierung über
  100 % und mehrere Bildschirme – bisher lief das Programm nur in der CI. Dazu mit zwei Bildschirmen
  (der zweite mit anderer Skalierung, zum Beispiel 100 % und 150 %): in „Zugänge & Einstellungen →
  Anordnung“ den zweiten wählen, Widgets ordnen sich dort an und passen ihre Größe an; Widget auf den
  anderen Bildschirm ziehen; zweiten Bildschirm abstecken und wieder anstecken; „Größer“ und „Kleiner“
  im Menü; das Einstellungsfenster auf dem zweiten Bildschirm. Fehler mit Bildschirmfoto
  im Windows-Chat melden. *(Plattformtests)*

### Linux

## Nachziehen

- [ ] TD-109 - **Mac: Reiterleiste im dunklen Aussehen leer im CI-Bild – Ursache klären:** In den Bildern der Einstellungs-Reiter
  (`mac/Sources/StundenplanMac/Screenshots.swift`, `png(…)`) zeichnet die Reiterleiste (SwiftUI-`TabView`, am Mac ein `NSTabView`)
  im dunklen Aussehen keine Reiter, obwohl Fenster, Anwendung und Ansicht schon auf `darkAqua` stehen. Auf der Website steht deshalb
  für die Reiter nur das helle Bild (`MAC_NUR_HELL` in `tools/website_bilder.py`). Klären, ob es an der Aufnahme außerhalb des
  Bildschirms liegt oder an der App; danach die dunklen Bilder aufnehmen und `MAC_NUR_HELL` leeren. *(Regie GU)*

## Erledigt

- [x] TD-104 - **GU-12 (Website und Anleitungen):** Windows-Seiten mit den echten Widgets voran, Sperrbildschirm je Plattform, Größe und Bildschirme, „Was ist neu“. *(Regie GU)* Mit dem Pull Request #201 (`docs/gu12-website`): Seite Windows mit den Karten im Widget-Board (klein, mittel, groß) vor den Fenstern am Schreibtisch und der ZIP ohne Store, der Store ohne Link und Datum; Sperrbildschirm je Plattform auf den Seiten der Widgets (iPhone mit Bildern der Vorschau, Android ab 16 mit QPR2, Windows 11, der Mac hat keinen), Abschnitt „Größe und Sperrbildschirm“ bei den Widgets; Reiter, Größe und Bildschirm in den Anleitungen für Windows, Mac und Linux (Mac-Reiter nur hell); „Das Wichtigste“ auch für Vorabversionen, Text für `2.0.0-beta.17`; die Unterlage des Menü-Bilds unter Windows höher; GU, AN, TC und SB nach `konzepte/erledigt/`. Der Rest ist am echten Gerät: TD-106, TD-107, TD-108, TD-49, TD-29. [2026-12-15]
- [x] TD-103 - **GU-11 (Lücken schließen):** Tests je Modul nachziehen, Sicherheit zuerst, Lücken aus RFB-45. *(Regie GU)* Mit dem Pull Request #197 (`test/gu11-luecken`): Wackler des Emulators mit Android 15 behoben und belegt (`tools/ci/emulator_netz.sh`, das Netz zum Mock wird abgewartet und mitgeschrieben), Entscheidungen des Schlüsselspeichers ohne das System prüfbar (`PasswordBox.kt`, `KeychainLogic`, Linux `schluessel.py`, Windows `Secrets.cs`) und als Pflicht "100 % der Zeilen" (Liste `sicherheit` in `tools/ci/abdeckung.json`), Regeln und Daten je Plattform über 95 %, `tools/gemeinsam.py` mit eigenen Tests, Tabelle "Modul – Abdeckung" in `konzepte/erledigt/abdeckung.md` neu. [2026-12-15]
- [x] TD-100 - **GU-8 (Größe und Bildschirme: Windows):** dasselbe für die Fenster am Schreibtisch, Skalierung je Bildschirm. *(Regie GU)* Mit dem Pull Request #198 (`feat/gu8-windows`): `scale` je Widget und Bildschirm der Anordnung, Per-Monitor-DPI v2, Menü „Größer“, „Kleiner“, „100 %“, Neuanordnung bei geänderten Bildschirmen, Einstellungsfenster mit fünf Reitern ohne Rollen (100 und 150 % auf 1366 × 768), alle Fälle aus `anordnung.json`; echte Aufstellung mit mehreren Bildschirmen und gemischter Skalierung nur am echten PC (TD-49). [2026-12-15]
- [x] TD-97 - **GU-5 (Paket und Store):** MSIX im Release mit Prüfsumme und Herkunftsnachweis, Übernahme der Zugänge, `msstore publish` im Release-Lauf, Anleitung. *(Regie GU)* Mit dem Pull Request #194 (`feat/gu5-paket-store`): Paketidentität an einer Stelle (`windows/paket/identitaet.json`, Profile test und store), MSIX-Bundle (x64 und arm64, unsigniert, der Store signiert) im Release mit Prüfsumme und Herkunftsnachweis, Versionsabbildung `tools/versionen.py msix`, Upload mit `msstore publish` im Job „Microsoft Store“ (Environment `microsoft-store`, ohne Secrets übersprungen), Trockenlauf des Release-Laufs ohne Veröffentlichung, Anleitung `docs/entwicklung/store.md`, sechs Bildschirmfotos für die Store-Liste (Artefakt `windows-store-bilder`), Übernahme der ZIP-Zugänge in der CI gemessen (das Paket liest sie ohne Umweg). Die erste Einreichung und die echten Werte kommen vom Besitzer (TD-107, TD-108). [2026-12-15]
- [x] TD-102 - **GU-10 (Sperrbildschirm Android):** `not_keyguard` für Klassenbuch, Abwesenheiten, Mitteilungen, Übersicht und Sammel in `res/xml-v36/`, Prüfung mit Android 16 QPR2. *(Regie GU)* Umgesetzt mit dem Pull Request #196 (`feat/gu10-sperrbildschirm-android`): fünf Dateien in `res/xml-v36/` (Kategorie 9 = `home_screen` + `not_keyguard`, der Name steht erst im Platform-SDK ab 36), Test `WidgetSperrbildschirmTest`, Emulator-Job „Sperrbildschirm“ (Abbild API 36.1, kein Pflichtjob) prüft die Auswahl „Lock screen widgets“ und fotografiert „Nächste Stunde“ am Sperrbildschirm, Anleitungen. [2026-12-15]
- [x] TD-101 - **GU-9 (Sperrbildschirm iPhone):** Rechteck, Kreis, Zeile für „Nächste Stunde“; Rechteck für Stundenplan, Tests, Hausübungen; Kreis Tests/Hausübungen mit `exams_week`/`homework_soon` aus `gemeinsam/faelle/regeln.json` (Swift), Texte für iphone freigeschaltet. *(Regie GU)* Mit dem Pull Request #195 (`feat/gu9-sperrbildschirm-iphone`): `Lock.swift` (Inhalt der Formen), `Rules.examsWeek`/`homeworkSoon` im Swift-Kern nach den Fällen in `regeln.json`, `LockViews.swift`, die vier Widgets melden `accessoryRectangular`/`accessoryCircular`/`accessoryInline`, Vorschau `-preview lock` und sechs Bilder im iPhone-Lauf; der echte Sperrbildschirm lässt sich nur auf einem Gerät ansehen. [2026-12-15]
- [x] TD-96 - **GU-4 (Widget-Anbieter):** alle neun Arten und Größen im Widget-Board, Aussehen nach GUE-1, „Widget anpassen“, ein Programm für Board und Schreibtisch, Bilder je Art und Größe hell und dunkel. *(Regie GU)* Umgesetzt mit dem Pull Request #193 (`feat/gu4-widget-anbieter`): neun Widget-Arten mit Größen nach der Tabelle (klein nur für Nächste Stunde, Stundenplan, Hausübungen, Tests), Karte mit dem Bild des `Painter` (hell und dunkel, doppelte Dichte) und Text für die Sprachausgabe, „Widget anpassen“, ein Programm für Board und Schreibtisch (vom Board gestartet ohne Fenster), Testpaket als MSIX (x64, arm64) aus dem Ablauf „Windows-Paket“, Karten-Bilder im Artefakt `windows-bilder`; die Anzeige im Board prüft nur ein echter PC (TD-106). [2026-12-15]
- [x] TD-99 - **GU-7 (Größe und Bildschirme: Mac):** Reiter, Größe, Bildschirmwahl, Neuanordnung bei geänderten Bildschirmen. *(Regie GU)* Mit dem Pull Request #190 (`feat/gu7-groesse-bildschirme-mac`): fünf Reiter im Einstellungsfenster, `scale` je Widget (Reiter „Widgets“ und Widget-Menü), Bildschirmwahl mit Beschreibung, Neuanordnung bei geänderten Bildschirmen, alle Abschnitte von `anordnung.json` im Swift-Test, auch `zuordnung` (Mittelpunkt entscheidet); Bilder je Reiter und Größe aus dem macOS-Runner. [2026-12-15]
- [x] TD-95 - **GU-3 (Abdeckung messen und Pflicht):** Werkzeuge je Plattform in der CI, Zahlen je Modul, Ratsche und 90 % für neuen Code als Pflichtprüfung, Ausnahmeliste, Regel in `mitmachen.md`. *(Regie GU)* Mit dem Pull Request #189 (`ci/abdeckung`): coverage.py, Kover, llvm-cov und coverlet; Job „Abdeckung“ in der Prüfung „CI“, Vergleichswert als Artefakt von `main`, `tools/ci/abdeckung.py` und `tools/ci/abdeckung.json`; Tabelle und Lücken aus RFB-45 in `abdeckung.md`. [2026-12-15]
- [x] TD-98 - **GU-6 (Größe und Bildschirme: Regeln und Linux):** `scale` und Bildschirmwahl in der Referenz, Regeln in `docs/DESIGN.md`, Fälle in `gemeinsam/faelle/`, Texte der Reiter; Linux mit Reitern, Größe und Monitor über `xrandr`. *(Regie GU)* Mit dem Pull Request #188 (`feat/gu6-groesse-bildschirme`): `scale` je Widget, Bildschirmwahl und Schlüssel, Fälle `anordnung.json`, fünf Reiter und Größe unter Linux; Mac (GU-7) und Windows (GU-8) lesen die Fälle noch nicht. [2026-12-15]
- [x] TD-94 - **GU-2 (Windows auf .NET 8):** Projektdateien, `dotnet build` und `dotnet test` in CI und Release, `Painter` mit Größe und Skalierung als Parameter, ZIP mit eigener Laufzeit; Funktion und Bilder unverändert. Umgesetzt mit #187: Projektdateien (`windows/*.csproj`, Lock-Dateien), `dotnet publish` und `dotnet test` in `ci.yml` und `bilder.yml` (das Release ruft `ci.yml`), Tests als MSTest um `Check(…)`, `Painter(Board, WidgetDef, Skalierung, Größe in Prozent)`, ZIP mit eigener Laufzeit (rund 64 MB), Startprobe der ZIP; `build.cmd` entfernt. *(Regie GU)* [2026-12-15]
- [x] TD-93 - **GU-1 (Windows-Probe):** echter Widget-Anbieter als MSIX (.NET 8, Windows App SDK) in `probe/windows-widget/`, in der CI gebaut und signiert, Installationsskripte; Board startet auf `windows-11-arm`, die Auswahl der Widgets war auf keinem Runner erreichbar; Bild, Maße und Sperrbildschirm klärt nur ein echter PC; Ergebnis in `konzepte/erledigt/gesamt.md` (#185). *(Regie GU)* [2026-12-15]
- [x] TD-105 - **Entwicklerkonto im Microsoft Store angelegt (für GU-5, Paket und Store):** vom Besitzer als Einzelperson angelegt; die erste Einreichung von Hand bereitet GU-5 vor. *(Regie GU)* [2026-12-14]
- [x] TD-92 - **SB-1 (Referenz und Linux):** `next_lesson` und `next_change` in `linux/untis.py` (Jetzt, Pause, Dann, Danach, alle Zustände; Zeitpunkt des nächsten Wechsels), Regeln in `docs/DESIGN.md`, Fälle `next_lesson` und `next_change` in `gemeinsam/faelle/regeln.json`, Texte `naechste_*` in `gemeinsam/texte.json`; Linux: Conky-Widget `naechste` („Nächste Stunde“), im Einstellungsfenster wählbar, rechnet alle 30 Sekunden aus dem Zwischenspeicher; `stand_text` („Stand gestern 16:30“) gilt in allen Linux-Widgets. *(Nächste Stunde)* [2026-12-11]
- [x] TD-91 - **SB-10 (Website, ohne Sperrbildschirm):** Seite „Nächste Stunde“ unter „Widgets“ mit Startbildschirm und Schreibtisch je Plattform, Karte in `docs/theme/hooks.py`, Anleitungen, „Was ist neu“; `linux_bilder.py` fotografiert die Linux-Bilder; `mkdocs build --strict` grün, hell, dunkel und bei 360 px angesehen. *(Nächste Stunde)* Umgesetzt mit #173: Seite `docs/widgets/naechste-stunde.md` (Unterpunkt unter „Stundenplan“), Karte, Anleitungen, Bilder aus den CI-Artefakten; der Sperrbildschirm steht nicht auf der Seite (nicht umgesetzt). [2026-12-11]
- [x] TD-90 - **SB-9 (Schreibtisch Windows und Mac):** „Nächste Stunde“ als Widget-Art in `WidgetForm.cs` (Windows) und im Mac-Fenster, Fälle aus SB-1; Bilder je Plattform hell und dunkel. Dazu „Stand gestern“ in allen Widgets (`stand_text`, Fälle aus SB-1). Linux ist mit TD-92 fertig. *(Nächste Stunde)* Umgesetzt mit #173: Widget-Art unter Windows (Wecker auf `next_change`) und im Mac-Fenster. [2026-12-11]
- [x] TD-89 - **SB-4 (iPhone-Startbildschirm):** „Nächste Stunde“ in Klein und Mittel, ein Eintrag je Stundenwechsel (`next_change`), Fälle aus SB-1 im Swift-Kern; Bildschirmfotos aus dem Simulator hell und dunkel. Dazu „Stand gestern“ in allen Widgets (`stand_text`, Fälle aus SB-1). *(Nächste Stunde)* Umgesetzt mit #173: Klein (auch StandBy) und Mittel, ein Timeline-Eintrag je Wechsel; Bildschirmfotos aus dem Simulator hell und dunkel. [2026-12-11]
- [x] TD-88 - **SB-2 (Android-Startbildschirm):** neues Widget „Nächste Stunde“ mit dynamischer Größe (Klein: Jetzt und Dann, Groß: alle Zeilen), Wecker je Stundenwechsel ohne Recht auf exakte Wecker (`next_change`), Fälle aus SB-1 in Kotlin; Widget im Emulator hell und dunkel fotografiert. Dazu „Stand gestern“ in allen Widgets (`stand_text`, Fälle aus SB-1). *(Nächste Stunde)* Umgesetzt mit #173: Widget „Nächste Stunde“ (Klein, schmal, Groß), Wecker je Wechsel mit `setWindow`; im Emulator hell und dunkel fotografiert. [2026-12-11]
- [x] TD-87 - **Nachziehen Android und Mac (lange Titel):** Reicht der Platz im Kopf nicht, wird jetzt wie unter Linux der Titel gekürzt und das Datum bleibt ganz (Android und Mac verkleinern ihn vorher); am Mac stehen Eintragstitel einzeilig mit „…“ wie auf den anderen Plattformen (aus #169), #170. *(Chat)* [2026-12-11]
- [x] TD-86 - **Erledigtes bei Abwesenheiten und Mitteilungen ausblenden:** Je Widget einstellbar (nach 3, 7 oder 14 Tagen oder nie): entschuldigte Abwesenheiten und Verspätungen (Vorgabe 7 Tage) und gelesene Mitteilungen (Vorgabe 14 Tage), beim Sammelwidget beides; auf Android, iPhone, Mac, Windows und Linux, #165. *(Chat)* [2026-12-11]
- [x] TD-85 - **Reiter im Sammelwidget entfernen, Kompakt vorgeben:** Die Darstellung „Reiter“ ist auf Android, iPhone, Mac, Windows und Linux samt Einstellung, Reiterleiste, Texten, Ressourcen und Tests weg; das Sammelwidget zeigt immer die Liste und ist für neue Widgets kompakt (Linux: der Schalter „Kompakt“ ist beim neuen Sammelwidget an), #153. *(Chat)* [2026-12-10]
- [x] TD-81 - **Sammelwidget mit Reitern nach dem nächsten Release auf dem eigenen Android-Gerät prüfen:** Hervorhebung stimmt nach jedem Tipp, Reiterleiste verschwindet beim Wechsel auf „Liste“ sofort. Verworfen – Reiter entfernt (#153). *(Chat)* [2026-12-10]
- [x] TD-24 - **Android-App mit echtem Zugang geprüft:** auf einem Pixel 9 (Android 17) mit 2.0.0-beta.10, Zugang eingerichtet, Stundenplan lädt – TLS 1.2 auf einem echten Gerät bestätigt; eingetragen in `docs/geprueft.yml`. *(Sicherheit)* [2026-12-09]
- [x] TD-84 - **Überfällige Hausübungen am echten Konto (Teil 1 aus TD-82):** Elternkonto im Browser geprüft. REST `classreg/homework/list` antwortet Eltern mit 403, die Widgets nehmen wie die Weboberfläche `api/homeworks/lessons`; der filtert nach `dueDate`, überfällige der letzten 7 Tage kommen; das Widget zeigt dieselben drei wie der Abruf (vom Besitzer bestätigt). `completed` steht bei allen Hausübungen des Schuljahrs auf `false`. Festgehalten in `docs/entwicklung/schnittstellen.md`. *(Chat)* [2026-12-09]
- [x] TD-83 - **Klassenbuch über Web-Abruf, WebUntis-Version im Widget:** Klassenbucheinträge holen alle Plattformen zuerst über `api/classreg/classregevents` (Weboberfläche); `getClassregEvents` ist nur noch der Rückfall bei 400/403/404/405, „Klassenbuch nicht freigegeben“ erst, wenn beide nicht gehen. Die WebUntis-Version der Schule wird beim Abruf einmal von der Startseite gelesen, steht im Zwischenspeicher, im Verbindungsbericht und in der Diagnose und erscheint bei „Unerwartete Antwort“ („… – mit WebUntis 2027.5.4 nicht geprüft.“); Mock-Server und Tests je Plattform. Auf der Schule des Besitzers ist die Zeilenform mit echten Einträgen noch nicht gesehen (0 Zeilen). *(Regie)* [2026-12-09]
- [x] TD-80 - **Zeilensymbole und Unterzeile auf allen Plattformen:** Auf dem iPhone stand die mehrzeilige Unterzeile mittig (`Link` zentriert Text; jetzt `.multilineTextAlignment(.leading)`), und ✉ und ☐ waren in der Textdarstellung (U+FE0E) viel kleiner als ★. Jetzt sind ★ ✉ ☐ ✎ auf iPhone, Mac, Android und Windows gleich groß (Faktor je Symbol, Tabelle in `docs/gestaltung/README.md`, je Plattform ein Test dagegen), in fester Box vor dem Titel, die Unterzeile steht auf iPhone und Mac wie auf Android und Windows unter dem Titel; Linux bleibt als dokumentierte Ausnahme (Conky). Mit #134; Bilder aus den CI-Läufen auf dem Branch. *(Nacharbeiten)* [2026-12-09]
- [x] TD-79 - **Windows-Bilder der Einstellung „Design“ und des Menüs:** ersetzt: CI fotografiert Einstellung „Design“ und Menü auf windows-latest, Website-Bilder aller Plattformen holt der Pages-Bau aus den CI-Artefakten auf main, #135. *(Website)* [2026-12-09]
- [x] TD-69 - **Herkunftsnachweis prüfen:** verworfen. Der Schritt aus RF-4 lief mit v2.0.0-beta.13 grün durch; die Stichprobe mit `gh attestation verify` bringt dem Besitzer nichts, die Prüfsummen schützen weiter. *(Refactoring)* [2026-12-09]
- [x] TD-1 - **Android-Signaturschlüssel angelegt und als Secrets hinterlegt:** Keystore (PKCS12, Alias `stundenplan`) liegt beim Besitzer, die vier Secrets `ANDROID_KEY*` sind im Repo; der nächste Release-Lauf signiert damit (Log: „Signiert mit dem hinterlegten Schlüssel.“). *(Branching/Releases)* [2026-12-08]
- [x] TD-21 - **Windows:** Farben in `WidgetForm.cs` und `Feste.cs`; `app.ico` und Ersatzsymbol in `App.cs`. (Der Fehlertext in `SettingsForm.cs` ist mit TD-53 in `cancel`.) *(Gestaltung)* Schon umgesetzt: `Palette.cs` (Grunddesign und alle Designs, Test gegen `tokens.json` in `windows/tests/Anzeige.cs`), `app.ico` und Ersatzsymbol in `App.cs` mit #123 (Commits 6d9b93f, 0869530, 66831b2). [2026-12-08]
- [x] TD-22 - **Bildschirmfotos der Website** neu aufnehmen, wenn TD-18 bis TD-21 umgesetzt sind (`docs/entwicklung/website.md`, Abschnitt Bilder). *(Gestaltung)* Mit dem Pull Request `docs/nacharbeiten-bilder`: Android, Mac, iPhone, Windows aus den CI-Artefakten von #128, Linux mit Conky im Xvfb und `einstellungen.py --bild` gegen den Mock mit eigenen Ordnern; `tools/website_bilder.py` mit `--ios`, `--windows`, `--fertig`. [2026-12-08]
- [x] TD-41 - **W-6 (Plattformbilder):** Android und Mac sind drin. Offen: Linux (nach TD-18), iPhone (nach TD-20), Windows (nach TD-21, dort fotografiert die CI nichts) – aufgenommen mit TD-22. *(Website)* Mit dem Pull Request `docs/nacharbeiten-bilder`: `iphone-stundenplan-standard` und `iphone-einstellung_design-standard`, `windows-stundenplan-standard` (aus `windows-bilder`, ersetzt `windows-widgets.png`), `linux-stundenplan-standard`, `linux-einstellung_widgets-standard` und `linux-einstellung_design-standard`. Windows: die Einstellung „Design“ und das Menü fehlen noch (TD-79, erledigt mit #135). [2026-12-08]
- [x] TD-74 - **Website-Bilder mit dem Entfall im neuen Aussehen:** `android-stundenplan-standard`, das Sammelwidget und die übrigen Bilder zeigen den Entfall noch im alten Aussehen (Rest `faded`, Fach rot); aus den CI-Bildern neu aufnehmen, zusammen mit TD-22. *(Refactoring, #124)* Mit dem Pull Request `docs/nacharbeiten-bilder`: alle Android-, Mac-, iPhone-, Windows- und Linux-Bilder neu aus den Artefakten von #128. [2026-12-08]
- [x] TD-75 - **`docs/gestaltung/muster.png` nach RFE-3 neu:** In der Zeile Entfall stehen Nummer, Uhrzeit, Lehrkraft und Raum in `faded`, das Fach durchgestrichen in `cancel`. *(Refactoring, #124)* Neu aus `docs/gestaltung/muster.html` mit `tokens.json`, gerendert von `tools/muster_bild.py`; die Prüfung steht in `tools/test_website.py`. [2026-12-08]
- [x] TD-71 - **Linux-Schlüsselbund ohne Benutzer auf der Befehlszeile:** `secret-tool` bekommt als `account` eine Kennung (HMAC mit Salz in `schluessel.salz`) statt Benutzer@Schule@Server; Einträge älterer Versionen ziehen beim ersten Zugriff um (Befund der Sicherheitsprüfung zu #115). *(Refactoring)* Mit fix/linux-schluessel-argv. [2026-12-08]
- [x] TD-18 - **Linux/Conky:** `THEMES` und `CONKY_TEMPLATE` in `linux/stundenplan.py` (daraus entsteht die `stundenplan.conkyrc`), `PALETTES` in `linux/feste.py`
  mit den Werten aus `seasonal` (Standard neu, Frühling, Sommer, Herbst, Ramadan dunkler); Tests.
  *(Gestaltung)* Mit #128 (fix/td18-linux-farben). [2026-12-08]
- [x] TD-72 - **Windows-Bilder:** Text im hellen Design zu fett und dunkel (vergangene Stunde fast `ink` statt `faded`), Pill-Text im dunklen Design verschmiert – ClearType von `TextRenderer` auf einer Bitmap. Mit einem Bildschirmfoto vom echten PC vergleichen; wenn nur die CI-Bilder betroffen sind, dort auf `Graphics.DrawString` mit `AntiAliasGridFit` umstellen. *(Refactoring, #124)* Mit #128: Text über `Graphics.DrawString` (`AntiAlias`, Segoe UI Bold, eigene Kürzung) statt `TextRenderer`; Fenster und CI-Bild zeichnen gleich. [2026-12-08]
- [x] TD-76 - **Prüfung der Texte um Verkettungen erweitern:** `tools/gemeinsam_texte.py --pruefen` findet nur wörtlich kopierte Texte; ein Satz, den der Code aus Teilen zusammensetzt (`"⚠ " + …`, Interpolation mit dem Wortlaut aus `texte.json`), bleibt unbemerkt, auch wenn es dafür schon eine Funktion in `Texte.*` gibt. Die Prüfung auf solche Zusammensetzungen erweitern (Kotlin, Swift, C#, Python). *(Plattform-Abgleich zu #124)* Mit #128 (fix/td76-verkettungen): Prüfung findet auch zusammengesetzte Texte. [2026-12-08]
- [x] TD-77 - **Titel der Abschnitte im Sammelwidget einheitlich:** Android und Apple zeigen die Abschnittsüberschrift mit 13 fett in `accent`, die Gestaltung (`docs/gestaltung/README.md`, Zeile „Abschnittsüberschrift“, `klein` 12) und Windows 12. Einheitlich nach Linux festlegen und auf Android, iPhone und Mac nachziehen. *(Plattform-Abgleich zu #124)* Mit #128: Stil `abschnitt` (13 Bold, accent) in tokens.json und README, Windows und iPhone nachgezogen; Android und Mac waren schon so. [2026-12-08]
- [x] TD-78 - **iPhone, großes Widget „Übersicht“: „Stand …“ unten abgeschnitten** (hell und dunkel, CI-Bild `6-gross-uebersicht-*`, schon vor #124 so): acht Einträge plus „+ 3 weitere“ füllen die Fläche, die Zeile „Stand“ ragt über den Rand. Weniger Einträge im großen Widget oder „Stand“ fest unten halten; mit den CI-Bildern prüfen. *(Bildprüfung zu #124)* Mit #128: `ViewThatFits` wählt die Zeilenzahl nach der Höhe, „Stand“ bleibt sichtbar. [2026-12-08]
- [x] TD-54 - **Gesperrter oder fehlerhafter Bereich angleichen (alle Bereiche, nicht nur das Sammelwidget):**
  die Plattformen zeigen ihn verschieden – Android, iPhone und Mac ersetzen den Leertext durch die rote
  Fehlerzeile „⚠ …“, Windows zeigt den Hinweis und darunter die Fehlerzeile, Linux zeigt Leertext und
  Fehlerzeile (und sammelt in der Liste die Fehler am Widget-Ende). Das war schon vor der Liste so und gilt für
  jedes Widget mit einem Fehler. Dazu der Fuß mit den Zugangsfehlern je Zugang: Windows zeigt nur die des
  gewählten Kindes – mitentscheiden. Zuerst festlegen, welche
  Plattform die Referenz ist (Linux, Windows oder Android), dann die anderen angleichen. Ein gesperrter
  Bereich (nicht freigegeben) erscheint nie als Fehler. *(Sammelwidget)* Mit #128 (fix/td54-fehlerbereich). [2026-12-08]
- [x] TD-73 - **Android: Hinweis „höchstens eines“ bei den Festen:** verworfen: die Auswahl zeigt schon, dass nur eines geht (Besitzer). *(Refactoring, #124)* [2026-12-08]
- [x] TD-70 - **RF-4 Rest (RFB-50):** App und Test-APK entstehen einmal im Job „App und Test-APK bauen“, die drei Emulator-Jobs installieren sie ohne Gradle; ob die Tests grün sind, entscheidet `tools/ci/instrument_pruefen.py`. *(Refactoring)* Mit ci/td70-apk-einmal. [2026-12-08]
- [x] TD-68 - **RF-10 (Gemeinsame Apple-Schicht):** iPhone nutzt Store, Refresher und Formular aus dem Kern; RFB-26, RFB-36, RFB-39, RFB-40, RFB-42, RFB-46. Nach RF-6, mit TD-20 oder nach TD-7. Im Nachtrag (review-plan.md) zusammen mit S5, S6 und TD-20 in einem Pull Request; löscht die alten Kopien unter `android/app/src/test/resources/`; vorher einmal `workflow_dispatch` auf dem Branch. *(Refactoring)* Mit #124 (Apple). [2026-12-08]
- [x] TD-67 - **RF-9 (Windows entflechten):** RFB-25, RFB-34, RFB-39, RFB-40, RFB-42, RFB-46; RFB-24 mit TD-49; die CI zeichnet alle Widget-Arten. Nach RF-6. Im Nachtrag (review-plan.md) zusammen mit W5 und W6 (Leser, Texte) in einem Pull Request. *(Refactoring)* Mit #123 (Windows); RFB-24 bleibt bei TD-49. [2026-12-08]
- [x] TD-66 - **RF-8 (Android entflechten):** Modul `:core`, RFB-22, RFB-23, RFB-37, RFB-38, RFB-40, RFB-42, RFB-46, RFB-49. Nach RF-6. Im Nachtrag (review-plan.md) zusammen mit A5 und A6 (Leser, Texte) in einem Pull Request. *(Refactoring)* Mit #121 (Android). [2026-12-08]
- [x] TD-65 - **RF-7 (Linux entflechten):** `stundenplan.py` nur noch Befehle und Dialog; RFB-19 bis RFB-21, RFB-34, RFB-37, RFB-42, RFB-49; danach Linux lokal neu installieren. Nach RF-6. Im Nachtrag (review-plan.md) zusammen mit L6 (Linux-Texte und Leser) in einem Pull Request. *(Refactoring)* Mit #122 (Linux). [2026-12-08]
- [x] TD-64 - **RF-6 (Texte und Abweichungen):** `texte.json` mit `tools/gemeinsam.py`, alle sichtbaren Texte aus der erzeugten Datei; RFB-27 bis RFB-30, RFB-33 nach RFE-2 und RFE-3; TD-20 und TD-21 um RFB-32 ergänzt; danach Linux lokal neu installieren. Nach RF-5. Gerüst mit #115 (G2: `texte.json`, Erzeuger, Doku); Rest in den vier Plattform-PRs (review-plan.md, Nachtrag). *(Refactoring)* Mit #115 (Gerüst) und #121, #122, #123, #124 (alle sichtbaren Texte). [2026-12-08]
- [x] TD-63 - **RF-5 (Gemeinsame Testfälle):** Ordner `gemeinsam/faelle/` ohne `texte.json`; RFB-41, RFB-44, Rest aus RFB-45. Nach RF-2. Gerüst mit #115 (G1: `gemeinsam/`, `tools/gemeinsam.py`, Linux-Leser); Rest in den vier Plattform-PRs (review-plan.md, Nachtrag). *(Refactoring)* Mit #115 (Gerüst) und #121, #122, #123, #124 (Leser). [2026-12-08]
- [x] TD-20 - **iPhone:** `Accent` in `Core/…/Present.swift` je Design, `Feste.palettes`, Pills wie
  Android; App-Symbol aus `app-symbol.svg` (`tools/make_ios_icon.py` anpassen). Der Mac übernimmt
  beides ([Konzept](konzepte/erledigt/mac.md)). *(Gestaltung)* Mit #124 (refactor/apple-schicht; iPhone und Mac aus `tokens.json`, App-Symbol aus `app-symbol.svg`). [2026-12-08]
- [x] TD-62 - **RF-4 (CI härten):** RFB-17, RFB-18, RFB-50 bis RFB-52, Doku aus RFB-53; Signaturschlüssel nur im Release, Aktionen gepinnt, Dependabot, Lint zählt, Zeitgrenzen. *(Refactoring)* Mit #115 (Sammel-Pull-Request, ci/rf4-ci-haerten). Rest RFB-50 → TD-70; Windows-Entwicklungsstand behält die Nummer aus dem Quelltext (0.0.0.N erschiene als Vorab-Version). [2026-12-08]
- [x] TD-61 - **RF-3 (Sitzung, Speichern, Sicherheit):** RFB-7 bis RFB-16; `sicherheit.md` „Stand“, `crash.txt` in der Datenschutz-Seite. *(Refactoring)* Mit #115 (Sammel-Pull-Request, fix/rf3-sitzung-speichern). [2026-12-08]
- [x] TD-60 - **RF-2 (Abruf robust):** RFB-1 bis RFB-6, RFB-31, Mock-Fälle aus RFB-45, RFE-1; Sollverhalten auf allen Plattformen mit Tests gegen den Mock. *(Refactoring)* Mit #115 (Sammel-Pull-Request, fix/rf2-abruf-robust). [2026-12-08]
- [x] TD-59 - **RF-1 (Testgrundlage):** Mock ohne Ferien außer mit `/_config?ferien=1`, Kopien der Ferientermine in
  den Tests weg, alle Tests auch mit `heute=20261223` grün; Tabelle „Betroffen?“ um die gelesenen Dateien ergänzt, Test
  Doku ↔ Tabelle; Job „Swift (Linux)“ für Kern und Mac im Pull Request mit Prüfung des Verweises; `docs/feste/` aus der
  CI und `pages.yml`, Verweise auf verschobene Konzepte nachgezogen; Doku aus RFB-53 (`releases.md`, TD-18, TD-21)
  (test/rf1-testgrundlage). [2026-12-08]
- [x] TD-55 - **Konzepte und Feste aus der CI nehmen, Verweise nachziehen:** `docs/feste/` ohne Job in
  `tools/ci_betroffen.py` und kein Auslöser in `pages.yml`; Verweise in `ci_betroffen.py`, `mac/Package.swift` und
  `mac/README.md` auf `konzepte/erledigt/` (test/rf1-testgrundlage). [2026-12-08]
- [x] TD-58 - **Nachziehen Android (Meldung beim Speichern):** eigene Meldung mit Abhilfe, wenn der Keystore
  das Passwort ablehnt, mit Tests (fix/td58-keystore-meldung). [2026-12-08]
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
