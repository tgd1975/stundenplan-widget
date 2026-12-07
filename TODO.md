# TODO

Nächste Kennung: TD-18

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
- [ ] TD-11 - **Mac-Zeilen in `docs/entwicklung/sicherheit.md` freigeben** (die Regeln ändert nur
  der Besitzer): SI-1 „Mac: Anmelde-Schlüsselbund, nicht synchronisiert“, SI-6 „Mac:
  `~/Library/Application Support/StundenplanWidget`, `0700`/`0600`“ und eine Spalte Mac unter „Stand“ –
  Wortlaut in `docs/entwicklung/mac.md#sicherheit`. Bis dahin gilt für den Mac die Zeile „neue
  Plattform“. OK im Mac-Chat geben. *(Mac-Konzept)*

- [ ] TD-12 - **Neue Gestaltung freigeben:** `docs/gestaltung/README.md` mit Logo, Farben und
  Muster ansehen – erst danach stellen die Plattformen um (TD-13 bis TD-17). *(Gestaltung)*

## Sicherheit

Abweichungen von `docs/entwicklung/sicherheit.md`, gefunden am 2026-12-07.

- [ ] TD-8 - **SI-5 (nur HTTPS) unter Linux und Windows:** eine Server-Adresse mit `http://`
  ablehnen (`normalize_server` in `linux/untis.py`, `NormalizeServer` in `windows/src/Untis.cs`,
  gleich in Kotlin und Swift), Ausnahme nur der Mock auf dem eigenen Rechner in Tests; Test
  „`http://` wird abgelehnt“ je Plattform. *(Sicherheit)*
- [ ] TD-9 - **SI-6 (privater Bereich) unter Linux:** `~/.config/stundenplan-widget` und
  `~/.cache/stundenplan-widget` mit `0700`, alle Dateien darin mit `0600` anlegen und vorhandene
  beim Start nachziehen (`linux/stundenplan.py`); Test dazu. *(Sicherheit)*
- [ ] TD-10 - **SI-9 (Auslieferung) in `linux/get.sh`:** abbrechen, wenn `SHA256SUMS.txt` fehlt
  oder `sha256sum` nicht vorhanden ist, statt „ohne Prüfung weiter“. *(Sicherheit)*

## Gestaltung

Abweichungen von `docs/gestaltung/README.md`, gefunden am 2026-12-07. Jede Plattform nimmt die
Farben aus `tokens.json` (hell/dunkel), die Statusfarben je Design statt einer für beide, `now`
für die laufende Stunde, Pills in `on-status` auf der Statusfarbe, den Statusbalken 4 px breit.

- [ ] TD-13 - **Linux/Conky:** `THEMES` und `stundenplan.conkyrc`, `PALETTES` in `linux/feste.py`
  mit den Werten aus `seasonal` (Standard neu, Frühling, Sommer, Herbst, Ramadan dunkler); Tests.
  *(Gestaltung)*
- [ ] TD-14 - **Android:** `values*/colors.xml`, `Accent` in `core/Present.kt` (heute eine Farbe
  für hell und dunkel), `drawable/pill_*`, `bg_*` und `PALETTES` in `core/Feste.kt`; App-Symbol aus
  `app-symbol.svg` (adaptive Icon mit Schutzzone). *(Gestaltung)*
- [ ] TD-15 - **iPhone:** `Accent` in `Core/…/Present.swift` je Design, `Feste.palettes`, Pills wie
  Android; App-Symbol aus `app-symbol.svg` (`tools/make_ios_icon.py` anpassen). Der Mac übernimmt
  beides ([Konzept](docs/entwicklung/mac.md)). *(Gestaltung)*
- [ ] TD-16 - **Windows:** Farben in `WidgetForm.cs`, Fehlertext in `SettingsForm.cs` (heute
  `Color.Firebrick`) in `cancel`, `Feste.cs`; `app.ico` und Ersatzsymbol in `App.cs`. *(Gestaltung)*
- [ ] TD-17 - **Bildschirmfotos der Website** neu aufnehmen, wenn TD-13 bis TD-16 umgesetzt sind
  (`docs/entwicklung/website.md`, Abschnitt Bilder). *(Gestaltung)*

## Erledigt

- [x] TD-5 - **S-4 (Branch-Schutz) und Merge von PR 3 freigeben:** freigegeben; Pflichtprüfungen von `main` sind jetzt „CI“ und „Emulator“. [2026-12-07]
- [x] TD-4 - **S-3 (Nachweis)** Reine Doku-Änderung (PR 4): nur Doku, „Versionen“, „CI“, „Emulator“ liefen, Rest übersprungen, mergebar; PR geschlossen, Branch gelöscht. [2026-12-07]
- [x] TD-6 - **S-5 (Doku)** Workflows, Pflichtprüfungen und Tabelle der Bereiche in `docs/entwicklung/releases.md`. [2026-12-07]
- [x] TD-3 - **S-2 (Workflows)** `ci.yml` mit „Betroffen?“ und „CI“, `android-emulator.yml` nutzt dasselbe Skript. [2026-12-07]
- [x] TD-2 - **S-1 (Skript)** `tools/ci_betroffen.py` mit Tests. [2026-12-07]
