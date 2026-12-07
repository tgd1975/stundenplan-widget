# TODO

Nächste Kennung: TD-12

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

## Erledigt

- [x] TD-5 - **S-4 (Branch-Schutz) und Merge von PR 3 freigeben:** freigegeben; Pflichtprüfungen von `main` sind jetzt „CI“ und „Emulator“. [2026-12-07]
- [x] TD-4 - **S-3 (Nachweis)** Reine Doku-Änderung (PR 4): nur Doku, „Versionen“, „CI“, „Emulator“ liefen, Rest übersprungen, mergebar; PR geschlossen, Branch gelöscht. [2026-12-07]
- [x] TD-6 - **S-5 (Doku)** Workflows, Pflichtprüfungen und Tabelle der Bereiche in `docs/entwicklung/releases.md`. [2026-12-07]
- [x] TD-3 - **S-2 (Workflows)** `ci.yml` mit „Betroffen?“ und „CI“, `android-emulator.yml` nutzt dasselbe Skript. [2026-12-07]
- [x] TD-2 - **S-1 (Skript)** `tools/ci_betroffen.py` mit Tests. [2026-12-07]
