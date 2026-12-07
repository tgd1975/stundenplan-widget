# TODO

Nächste Kennung: TD-8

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

## Erledigt

- [x] TD-5 - **S-4 (Branch-Schutz) und Merge von PR 3 freigeben:** freigegeben; Pflichtprüfungen von `main` sind jetzt „CI“ und „Emulator“. [2026-12-07]
- [x] TD-4 - **S-3 (Nachweis)** Reine Doku-Änderung (PR 4): nur Doku, „Versionen“, „CI“, „Emulator“ liefen, Rest übersprungen, mergebar; PR geschlossen, Branch gelöscht. [2026-12-07]
- [x] TD-6 - **S-5 (Doku)** Workflows, Pflichtprüfungen und Tabelle der Bereiche in `docs/entwicklung/releases.md`. [2026-12-07]
- [x] TD-3 - **S-2 (Workflows)** `ci.yml` mit „Betroffen?“ und „CI“, `android-emulator.yml` nutzt dasselbe Skript. [2026-12-07]
- [x] TD-2 - **S-1 (Skript)** `tools/ci_betroffen.py` mit Tests. [2026-12-07]
