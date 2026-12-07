# TODO

Nächste Kennung: TD-7

Aufbau: offene Todos oben unter „Für dich“ (nur der Besitzer kann sie erledigen), eine Zeile pro
Todo: `- [ ] TD-<n> - **Was:** Befehl oder Link – warum. *(Chat)*`. Erledigte abhaken, mit Datum
nach „Erledigt“ verschieben (neueste zuerst), nie löschen. Kennungen werden nicht wiederverwendet.

## Für dich

- [ ] TD-5 - **S-4 (Branch-Schutz) und Merge von PR 3 freigeben:** <https://github.com/tgd1975/stundenplan-widget/pull/3> –
  direkt davor werden die Pflichtprüfungen von `main` auf „CI“ und „Emulator“ umgestellt. *(CI-Umsetzung)*
- [ ] TD-1 - **Android-Signaturschlüssel anlegen und als Secrets hinterlegen** (Anleitung:
  `docs/entwicklung/releases.md#signaturschlüssel-für-android`) – ohne ihn hat jede APK einen
  neuen Debug-Schlüssel, Updates gehen nur nach Deinstallation. Im Debug-Betrieb (Betas) nicht nötig;
  spätestens vor dem ersten stabilen Release 2.0.0, danach wäre ein Schlüsselwechsel eine
  inkompatible Änderung. *(Branching/Releases)*

## Erledigt

- [x] TD-4 - **S-3 (Nachweis)** Reine Doku-Änderung (PR 4): nur Doku, „Versionen“, „CI“, „Emulator“ liefen, Rest übersprungen, mergebar; PR geschlossen, Branch gelöscht. [2026-12-07]
- [x] TD-6 - **S-5 (Doku)** Workflows, Pflichtprüfungen und Tabelle der Bereiche in `docs/entwicklung/releases.md`. [2026-12-07]
- [x] TD-3 - **S-2 (Workflows)** `ci.yml` mit „Betroffen?“ und „CI“, `android-emulator.yml` nutzt dasselbe Skript. [2026-12-07]
- [x] TD-2 - **S-1 (Skript)** `tools/ci_betroffen.py` mit Tests. [2026-12-07]
