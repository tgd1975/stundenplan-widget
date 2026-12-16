#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Gemeinsame Testfälle und Daten aller Plattformen: erzeugt die Dateien in gemeinsam/ aus der Referenz.

Start:
  uv run tools/gemeinsam.py            schreibt, was sich geändert hat (danach `git diff gemeinsam/` ansehen)
  uv run tools/gemeinsam.py --pruefen  meldet jede Datei, die nicht zum Code passt (Exit 1); die CI ruft das auf

Die erwarteten Ergebnisse rechnet die Python-Referenz (linux/untis.py, linux/feste.py); jede Plattform liest sie
und prüft ihre eigene Umsetzung dagegen. Ändert sich die Referenz absichtlich, ändert sich die Datei im selben
Pull Request – der Diff zeigt jede geänderte Erwartung, und jede Plattform, die nicht nachzieht, wird rot.
Die Eingaben stehen hier im Quelltext; es entsteht nur Daten, nie Programmlogik (Konzept review.md, Grundsatz 4).
Ohne Pakete: läuft auch mit `python3 tools/gemeinsam.py`.

Was erzeugt wird (WURZEL = Ordner des Repos), je Eintrag eine Funktion in ERZEUGER:
  gemeinsam/faelle/regeln.json     Regeln der Referenz mit festem „jetzt“
  gemeinsam/faelle/auslesen.json   Parser, Rohantworten von WebUntis → Modell
  gemeinsam/faelle/feste.json      Kalender und aktives Design je Tag 2023–2035
  gemeinsam/faelle/anordnung.json  Größe je Widget (Rundung auf ganze Pixel) und Anordnung auf einem wählbaren Bildschirm
  linux/texte.py, Texte.kt, texte.xml, Texte.swift, Texte.cs
                                   die Texte aus gemeinsam/texte.json (tools/gemeinsam_texte.py) – nur die Dateien,
                                   die es schon gibt; eine Umstellung legt ihre Datei an
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "linux"))
import bildschirm  # noqa: E402
import feste  # noqa: E402
import konfig  # noqa: E402
import untis as u  # noqa: E402
import widgets  # noqa: E402
sys.path.insert(0, str(WURZEL / "tools"))
import gemeinsam_texte  # noqa: E402  (die Texte aus gemeinsam/texte.json, RF-6)

GEMEINSAM = WURZEL / "gemeinsam"
FAELLE = GEMEINSAM / "faelle"


# =========================================================================== Schreibweise
def kompakt(v: Any) -> Any:
    """Modell → JSON-Wert. Felder mit dem Standardwert fehlen (Zahl 0, Text leer, Wahrheitswert false, Liste leer);
    wer liest, setzt sie wieder ein."""
    if dataclasses.is_dataclass(v) and not isinstance(v, type):
        out = {}
        for f in dataclasses.fields(v):
            wert = getattr(v, f.name)
            if f.default is not dataclasses.MISSING:
                standard = f.default
            elif f.default_factory is not dataclasses.MISSING:
                standard = f.default_factory()
            else:
                out[f.name] = kompakt(wert)
                continue
            if wert != standard or type(wert) is not type(standard):
                out[f.name] = kompakt(wert)
        return out
    if isinstance(v, (list, tuple)):
        return [kompakt(x) for x in v]
    if isinstance(v, dict):
        return {k: kompakt(x) for k, x in v.items()}
    return v


def schreiben(doc: dict) -> str:
    """JSON mit einem Eintrag je Zeile (kurze Einträge) – der Diff zeigt genau die geänderte Erwartung."""
    teile = []
    for schluessel, wert in doc.items():
        k = json.dumps(schluessel, ensure_ascii=False)
        if isinstance(wert, list) and wert:
            zeilen = []
            for x in wert:
                z = json.dumps(x, ensure_ascii=False)
                if len(z) > 150 and isinstance(x, dict):
                    z = "\n".join("  " + s for s in json.dumps(x, ensure_ascii=False, indent=1).splitlines()).lstrip()
                zeilen.append("  " + z)
            teile.append(f" {k}: [\n" + ",\n".join(zeilen) + "\n ]")
        else:
            teile.append(f" {k}: {json.dumps(wert, ensure_ascii=False)}")
    return "{\n" + ",\n".join(teile) + "\n}\n"


def tag(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def jetzt(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s)


# =========================================================================== Eingaben der Regeln
def L(datum: int, start: int, ende: int, fach: str = "M", **kw) -> u.Lesson:
    """Eine Stunde mit den Angaben, die ein Fall braucht."""
    return u.Lesson(datum, start, ende, fach, **kw)


def hw(id: int, fach: str, faellig: int, **kw) -> u.Homework:
    return u.Homework(id, fach, faellig, **kw)


def regeln() -> dict:
    heute = dt.date(2026, 12, 7)   # ein Montag
    doc: dict[str, Any] = {
        "beschreibung": "Regeln der Referenz (linux/untis.py) mit festem jetzt. Modelle ohne Standardwerte: fehlende "
                        "Felder sind 0, \"\", false, [] oder {} (excused: null). Zeiten hmm = Stunde*100+Minute, "
                        "Daten yyyymmdd. Erzeugt von tools/gemeinsam.py – nicht von Hand ändern.",
        "version": 1,
    }

    # ---- list_cut, more_text
    doc["list_cut"] = [{"bereich": b, "anzahl": n, "ergebnis": list(u.list_cut(b, n))} for b, n in (
        ("timetable", 8), ("timetable", 0), ("homework", 5), ("homework", 4), ("homework", 3), ("homework", 0),
        ("exams", 3), ("exams", 7), ("classreg", 2), ("classreg", 3), ("messages", 4), ("absences", 0),
        ("absences", 1), ("timetable", -1), ("homework", -2))]
    doc["more_text"] = [{"weitere": n, "ergebnis": u.more_text(n)} for n in (0, 1, 2, 12, 100)]

    # ---- day_label
    d0 = to_int(heute)
    doc["day_label"] = [{"datum": d, "heute": heute.isoformat(), "ergebnis": u.day_label(d, heute)} for d in (
        0, d0, d0 + 1, d0 - 1, 20261209, 20261205, 20261214, 20261231, 20270101, 20260101, 20280229)]
    for h in ("2026-12-31", "2028-02-28"):   # Monats- und Jahreswechsel, Schalttag
        for d in (20261231, 20270101, 20261230, 20280229, 20280301, 20280228):
            doc["day_label"].append({"datum": d, "heute": h, "ergebnis": u.day_label(d, tag(h))})

    # ---- merge
    def m(name, eingabe):
        return {"name": name, "eingabe": kompakt(eingabe), "ergebnis": kompakt(u.merge(list(eingabe)))}
    montag = 20261207
    doc["merge"] = [
        m("leer", []),
        m("doppelstunde", [L(montag, 800, 845, periodFrom="1", periodTo="1"), L(montag, 845, 930, periodFrom="2", periodTo="2")]),
        m("pause_25_minuten_wird_zusammengefasst", [L(montag, 800, 845, periodFrom="1", periodTo="1"),
                                                    L(montag, 910, 955, periodFrom="2", periodTo="2")]),
        m("pause_26_minuten_nicht", [L(montag, 800, 845, periodFrom="1", periodTo="1"),
                                     L(montag, 911, 955, periodFrom="2", periodTo="2")]),
        m("drei_stunden_in_folge", [L(montag, 800, 845, periodFrom="1", periodTo="1"), L(montag, 845, 930, periodFrom="2", periodTo="2"),
                                    L(montag, 950, 1035, periodFrom="3", periodTo="3")]),
        m("unsortiert_wird_sortiert", [L(montag, 950, 1035, "D"), L(montag, 800, 845, "M"), L(20261208, 800, 845, "E")]),
        m("gleiche_stunde_doppelt_einmal", [L(montag, 800, 845), L(montag, 800, 845)]),
        m("anderer_raum_nicht", [L(montag, 800, 845, room="101"), L(montag, 845, 930, room="102")]),
        m("andere_lehrkraft_nicht", [L(montag, 800, 845, teacher="MUE"), L(montag, 845, 930, teacher="WEB")]),
        m("entfall_und_normal_nicht", [L(montag, 800, 845), L(montag, 845, 930, code="cancelled")]),
        m("beide_entfallen", [L(montag, 800, 845, code="cancelled"), L(montag, 845, 930, code="cancelled")]),
        m("vertretung_gleich_zusammen", [L(montag, 800, 845, teacher="WEB", teacherOrg="MUE", teacherChanged=True, code="irregular"),
                                         L(montag, 845, 930, teacher="WEB", teacherOrg="MUE", teacherChanged=True, code="irregular")]),
        m("andere_info_nicht", [L(montag, 800, 845, info="Test"), L(montag, 845, 930)]),
        m("pruefung_und_stunde_nicht", [L(montag, 800, 845, lsType="ex"), L(montag, 845, 930)]),
        m("anderer_tag_nicht", [L(montag, 1445, 1530), L(20261208, 800, 845)]),
        m("ohne_stundennummer", [L(montag, 800, 845), L(montag, 845, 930)]),
        m("zweite_hat_keine_nummer", [L(montag, 800, 845, periodFrom="1", periodTo="1"), L(montag, 845, 930)]),
        m("ueberlappend_gleich_zusammen", [L(montag, 800, 930), L(montag, 845, 930)]),
    ]

    # ---- pick_day
    def p(name, jetzt_, stunden=None, quelle=None):
        """stunden: Liste von Stunden; quelle: "webuntis" = timetable.json mit timegrid.json, vom Leser selbst ausgelesen
        (Parser und Stundenraster); sonst stehen die Stunden in der Eingabe."""
        if quelle == "webuntis":
            lessons = webuntis_stunden()
        else:
            lessons = list(stunden)
        v = u.pick_day(lessons, jetzt(jetzt_))
        fall = {"name": name, "jetzt": jetzt_}
        if quelle:
            fall["quelle"] = quelle
        else:
            fall["stunden"] = kompakt(stunden)
        fall["ergebnis"] = None if v is None else {
            "datum": v.date.isoformat(), "ist_heute": v.is_today, "titel": v.title, "datum_text": v.date_text,
            "stunden": kompakt(v.lessons)}
        return fall
    tag_ = [L(montag, 800, 845, periodFrom="1", periodTo="1"), L(montag, 845, 930, periodFrom="2", periodTo="2"),
            L(montag, 1000, 1100, "D", periodFrom="3", periodTo="3"), L(20261208, 800, 845), L(20261211, 800, 845)]
    letzte_entfall = [L(montag, 800, 900), L(montag, 1000, 1100, "D", code="cancelled"), L(20261208, 800, 845)]
    alle_entfall = [L(montag, 800, 900, code="cancelled"), L(montag, 1000, 1100, "D", code="cancelled"), L(20261208, 800, 845)]
    doc["pick_day"] = [
        p("heute_morgens", "2026-12-07T07:00", tag_),
        p("heute_vor_dem_ende_der_letzten", "2026-12-07T10:59", tag_),
        p("minute_des_endes_wechselt", "2026-12-07T11:00", tag_),
        p("nach_der_letzten_morgen", "2026-12-07T15:30", tag_),
        p("entfallene_letzte_wird_ignoriert", "2026-12-07T09:30", letzte_entfall),
        p("entfallene_letzte_noch_vor_dem_ende_der_vorigen", "2026-12-07T08:59", letzte_entfall),
        p("alles_entfallen_zaehlt_das_ende_aller", "2026-12-07T10:30", alle_entfall),
        p("alles_entfallen_danach", "2026-12-07T11:00", alle_entfall),
        p("freitag_nach_schulschluss_montag", "2026-12-11T12:00", [L(20261211, 800, 845), L(20261214, 800, 845)]),
        p("tag_in_3_tagen_heisst_wie_der_wochentag", "2026-12-07T12:00", [L(20261210, 800, 845)]),
        p("tag_in_6_tagen", "2026-12-07T12:00", [L(20261213, 800, 845)]),
        p("tag_in_7_tagen_mit_vollem_datum", "2026-12-07T12:00", [L(20261214, 800, 845)]),
        p("nur_vergangenes", "2026-12-07T12:00", [L(20261204, 800, 845)]),
        p("keine_stunden", "2026-12-07T12:00", []),
        p("jahreswechsel", "2026-12-31T13:00", [L(20261231, 800, 845), L(20270104, 800, 845)]),
        p("webuntis_montag_morgens", "2026-11-30T07:00", quelle="webuntis"),
        p("webuntis_montag_vor_dem_ende", "2026-11-30T15:29", quelle="webuntis"),
        p("webuntis_montag_nach_dem_ende", "2026-11-30T15:30", quelle="webuntis"),
        p("webuntis_donnerstag_letzte_entfallen", "2026-12-03T11:20", quelle="webuntis"),
        p("webuntis_freitag_zu_montag", "2026-12-04T12:25", quelle="webuntis"),
    ]

    # ---- compact_line: die eine Zeile einer Stunde in der kompakten Sicht
    def cl(name, stunde, wann="2026-12-07T07:00", kurz=False, raster=True):
        fall = {"name": name, "jetzt": wann}
        if kurz:
            fall["kurznamen"] = True
        if not raster:
            fall["raster"] = False
        fall["stunde"] = kompakt(stunde)
        fall["ergebnis"] = kompakt(u.compact_line(stunde, jetzt(wann), kurz, raster))
        return fall
    mathe = dict(subject="M", subjectLong="Mathematik", teacher="MUE", teacherLong="Müller", room="101", roomLong="Raum 101",
                 periodFrom="1", periodTo="1")
    doc["compact_line"] = [
        cl("normale_stunde", u.Lesson(montag, 800, 845, **mathe)),
        cl("laufende_stunde", u.Lesson(montag, 800, 845, **mathe), "2026-12-07T08:20"),
        cl("erste_minute_laeuft", u.Lesson(montag, 800, 845, **mathe), "2026-12-07T08:00"),
        cl("letzte_minute_vorbei", u.Lesson(montag, 800, 845, **mathe), "2026-12-07T08:45"),
        cl("vergangene_stunde", u.Lesson(montag, 800, 845, **mathe), "2026-12-07T09:30"),
        cl("morgen_nicht_laufend", u.Lesson(20261208, 800, 845, **mathe), "2026-12-07T08:20"),
        cl("entfall", u.Lesson(montag, 800, 845, **{**mathe, "code": "cancelled"})),
        cl("entfall_laufend", u.Lesson(montag, 800, 845, **{**mathe, "code": "cancelled"}), "2026-12-07T08:20"),
        cl("vertretung", u.Lesson(montag, 800, 845, **{**mathe, "teacher": "BEC", "teacherLong": "Becker", "teacherOrg": "WEB",
                                              "teacherChanged": True, "code": "irregular", "info": "Aufgaben im Buch"})),
        cl("vertretung_laufend", u.Lesson(montag, 800, 845, **{**mathe, "teacher": "BEC", "teacherOrg": "WEB",
                                                       "teacherChanged": True, "code": "irregular"}), "2026-12-07T08:20"),
        cl("raumaenderung", u.Lesson(montag, 800, 845, **{**mathe, "room": "203", "roomLong": "Raum 203", "roomOrg": "101",
                                                  "roomChanged": True, "code": "irregular"})),
        cl("raumaenderung_vergangen", u.Lesson(montag, 800, 845, **{**mathe, "room": "203", "roomOrg": "101", "roomChanged": True,
                                                            "code": "irregular"}), "2026-12-07T09:30"),
        cl("pruefung", u.Lesson(montag, 800, 845, **{**mathe, "lsType": "ex"})),
        cl("aenderung_sonst", u.Lesson(montag, 800, 845, **{**mathe, "code": "irregular", "info": "Film"})),
        cl("entfall_vor_pruefung", u.Lesson(montag, 800, 845, **{**mathe, "lsType": "ex", "code": "cancelled"})),
        cl("doppelstunde", u.Lesson(montag, 800, 930, **{**mathe, "periodTo": "2"})),
        cl("ohne_stundennummer", u.Lesson(montag, 800, 845, **{**mathe, "periodFrom": "", "periodTo": ""}), raster=False),
        cl("tag_ohne_raster_zeigt_keine_nummer", u.Lesson(montag, 800, 845, **mathe), raster=False),
        cl("kurzname", u.Lesson(montag, 800, 845, **mathe), kurz=True),
        cl("nur_langname", u.Lesson(montag, 800, 845, subjectLong="Mathematik", roomLong="Raum 101", periodFrom="1", periodTo="1")),
        cl("nur_langname_kurz", u.Lesson(montag, 800, 845, subjectLong="Mathematik", roomLong="Raum 101", periodFrom="1", periodTo="1"),
           kurz=True),
        cl("nur_kurzname", u.Lesson(montag, 800, 845, subject="M", room="101", periodFrom="1", periodTo="1")),
        cl("ohne_raum", u.Lesson(montag, 800, 845, **{**mathe, "room": "", "roomLong": ""})),
        cl("zweistellige_zeit", u.Lesson(montag, 1355, 1440, **mathe)),
    ]

    # ---- first_visible: welche Stunde bei knappem Platz oben steht
    def fv(name, stunden, wann, kapazitaet):
        return {"name": name, "jetzt": wann, "kapazitaet": kapazitaet, "stunden": kompakt(stunden),
                "ergebnis": {"fokus": u.lesson_focus(stunden, jetzt(wann)),
                             "erste": u.first_visible(stunden, jetzt(wann), kapazitaet)}}
    tag8 = [u.Lesson(montag, h, e, "M", periodFrom=str(i + 1), periodTo=str(i + 1))
            for i, (h, e) in enumerate(((800, 845), (845, 930), (1000, 1045), (1045, 1130), (1140, 1225), (1225, 1310),
                                        (1400, 1445), (1445, 1530)))]
    doc["first_visible"] = [
        fv("vor_beginn_die_erste", tag8, "2026-12-07T07:00", 4),
        fv("erste_laeuft", tag8, "2026-12-07T08:10", 4),
        fv("laufende_oben", tag8, "2026-12-07T10:20", 4),
        fv("laufende_in_der_minute_des_beginns", tag8, "2026-12-07T10:00", 4),
        fv("letzte_minute_der_vorigen", tag8, "2026-12-07T09:59", 4),
        fv("pause_die_naechste", tag8, "2026-12-07T09:45", 4),
        fv("mittagspause_die_naechste", tag8, "2026-12-07T13:30", 4),
        fv("ende_der_stunde_gilt_als_vorbei", tag8, "2026-12-07T10:45", 4),
        fv("laufende_nahe_dem_ende_nicht_weiter_als_die_liste", tag8, "2026-12-07T14:50", 4),
        fv("letzte_laeuft", tag8, "2026-12-07T15:00", 3),
        fv("nach_der_letzten_alles_wie_sonst", tag8, "2026-12-07T15:30", 4),
        fv("alles_passt", tag8, "2026-12-07T10:20", 8),
        fv("mehr_platz_als_stunden", tag8, "2026-12-07T10:20", 20),
        fv("genau_eine_zu_viel", tag8, "2026-12-07T10:20", 7),
        fv("kapazitaet_eins", tag8, "2026-12-07T10:20", 1),
        fv("kapazitaet_null_zeigt_ab_anfang", tag8, "2026-12-07T10:20", 0),
        fv("morgen_ab_anfang", [u.Lesson(20261208, 800 + 100 * i, 845 + 100 * i, "M") for i in range(6)], "2026-12-07T10:20", 3),
        fv("entfallene_laufende_zaehlt_wie_jede", [u.Lesson(montag, 800, 845, "M"), u.Lesson(montag, 900, 945, "D", code="cancelled"),
                                                  u.Lesson(montag, 1000, 1045, "E"), u.Lesson(montag, 1100, 1145, "BIO")],
           "2026-12-07T09:20", 2),
        fv("keine_stunden", [], "2026-12-07T10:20", 4),
    ]

    # ---- next_lesson und next_change: das Widget „Nächste Stunde“ (docs/DESIGN.md)
    di, mi = 20261215, 20261216   # Dienstag und Mittwoch
    def st(d, von, bis, fach, nr, lang="", lehrer="", raum="", **kw):
        return u.Lesson(d, von, bis, fach, subjectLong=lang, teacher=lehrer, room=raum, periodFrom=nr, periodTo=nr, **kw)
    dienstag = [st(di, 750, 840, "D", "1", "Deutsch", "WEB", "210", teacherLong="Weber"),
                st(di, 845, 935, "M", "2", "Mathematik", "MUE", "204", teacherLong="Müller"),
                st(di, 950, 1040, "E", "3", "Englisch", "SCH", "112", teacherLong="Schmidt", roomOrg="105", roomChanged=True,
                   code="irregular"),
                st(di, 1050, 1140, "PH", "4", "Physik", "BEC", "PH1", code="cancelled"),
                st(di, 1145, 1235, "BIO", "5", "Biologie", "KOC", "015"),
                st(mi, 750, 840, "BIO", "1", "Biologie", "KOC", "015"),
                st(20270107, 750, 840, "D", "1", "Deutsch", "WEB", "210"),
                st(20270107, 845, 935, "M", "2", "Mathematik", "MUE", "204")]
    plaene = [
        ("dienstag", dienstag),
        ("mittagspause", [st(di, 750, 840, "D", "1", "Deutsch", "WEB", "210"), st(di, 845, 935, "M", "2", "Mathematik", "MUE", "204"),
                          st(di, 1330, 1420, "SP", "7", "Sport", "HAU", "Turnsaal")]),
        ("doppelstunde", [st(di, 750, 840, "M", "1", "Mathematik", "MUE", "204"), st(di, 845, 935, "M", "2", "Mathematik", "MUE", "204"),
                          st(di, 1100, 1150, "E", "4", "Englisch", "SCH", "112")]),
        ("ohne_stundennummern", [u.Lesson(di, 750, 840, "D", room="210"), u.Lesson(di, 845, 935, "M", room="204"),
                                 u.Lesson(mi, 750, 840, "BIO", room="015")]),
        ("freitag_und_montag", [st(20261211, 750, 840, "D", "1", "Deutsch", "WEB", "210"),
                                st(20261214, 750, 840, "M", "1", "Mathematik", "MUE", "204")]),
        ("aenderungen", [st(di, 750, 840, "D", "1", "Deutsch", "BEC", "210", teacherOrg="WEB", teacherChanged=True, code="irregular"),
                         st(di, 845, 935, "M", "2", "Mathematik", "MUE", "204", roomChanged=True, code="irregular"),
                         st(di, 950, 1040, "E", "3", "Englisch", "BEC", "112", teacherOrg="SCH", teacherChanged=True,
                            roomOrg="105", roomChanged=True, code="irregular"),
                         st(di, 1050, 1140, "PH", "4", "Physik", "PHY", "PH1", code="irregular"),
                         st(di, 1145, 1235, "CH", "5", "Chemie", "CHE", "C2", roomOrg="C1", roomChanged=True, code="cancelled"),
                         st(di, 1240, 1330, "BIO", "6", "Biologie", "KOC", "015", lsType="ex")]),
        ("erste_entfaellt", [st(di, 750, 840, "D", "1", "Deutsch", "WEB", "210", code="cancelled"),
                             st(di, 845, 935, "M", "2", "Mathematik", "MUE", "204"),
                             st(di, 950, 1040, "E", "3", "Englisch", "SCH", "112")]),
        ("zwei_entfallen_hintereinander", [st(di, 750, 840, "D", "1", "Deutsch", "WEB", "210"),
                                           st(di, 845, 935, "M", "2", "Mathematik", "MUE", "204", code="cancelled"),
                                           st(di, 950, 1040, "E", "3", "Englisch", "SCH", "112", code="cancelled"),
                                           st(di, 1050, 1140, "PH", "4", "Physik", "BEC", "PH1")]),
        ("heute_entfaellt_alles", [st(di, 750, 840, "D", "1", "Deutsch", "WEB", "210", code="cancelled"),
                                   st(di, 845, 935, "M", "2", "Mathematik", "MUE", "204", code="cancelled"),
                                   st(mi, 750, 840, "BIO", "1", "Biologie", "KOC", "015")]),
        ("nur_vergangenes", [st(20261214, 750, 840, "D", "1", "Deutsch", "WEB", "210")]),
        ("leer", []),
        ("jahreswechsel", [st(20261231, 750, 840, "D", "1", "Deutsch", "WEB", "210"), st(20270104, 750, 840, "M", "1", "Mathematik", "MUE", "204")]),
        ("nur_langname_und_kurzname", [u.Lesson(di, 750, 840, subjectLong="Deutsch", teacherLong="Weber", roomLong="Raum 210",
                                                periodFrom="1", periodTo="1"),
                                       u.Lesson(di, 845, 935, "M", teacher="MUE", room="204", periodFrom="2", periodTo="2")]),
    ]
    doc["next_lesson_plaene"] = [{"name": n, "stunden": kompakt(x)} for n, x in plaene]
    plan_ = dict(plaene)

    def nl(name, plan, wann, kurz=False, abruf=None):
        fall = {"name": name, "plan": plan, "jetzt": wann}
        if kurz:
            fall["kurznamen"] = True
        if abruf:
            fall["abruf"] = abruf
        fall["ergebnis"] = kompakt(u.next_lesson(plan_[plan], jetzt(wann), kurz, None if not abruf else jetzt(abruf)))
        return fall
    d15 = "2026-12-15T"
    doc["next_lesson"] = [
        nl("vor_der_schule", "dienstag", d15 + "06:30"),
        nl("eine_minute_vor_der_ersten", "dienstag", d15 + "07:49"),
        nl("erste_minute_der_ersten", "dienstag", d15 + "07:50"),
        nl("in_einer_stunde", "dienstag", d15 + "08:50"),
        nl("letzte_minute_der_stunde", "dienstag", d15 + "09:34"),
        nl("pause_beginnt_mit_dem_ende", "dienstag", d15 + "09:35"),
        nl("pause_mit_aenderung_und_entfall", "dienstag", d15 + "09:45"),
        nl("stunde_mit_raumaenderung_laeuft", "dienstag", d15 + "10:00"),
        nl("naechste_stunde_entfaellt", "dienstag", d15 + "10:39"),
        nl("pause_vor_entfallener", "dienstag", d15 + "10:40"),
        nl("mitten_in_der_entfallenen", "dienstag", d15 + "11:00"),
        nl("letzte_stunde_laeuft_dann_morgen", "dienstag", d15 + "12:00"),
        nl("nach_der_letzten_schluss", "dienstag", d15 + "12:35"),
        nl("abends_schluss_naechster_schultag_in_wochen", "dienstag", "2026-12-16T20:00"),
        nl("ferien_keine_stunden_bis", "dienstag", "2026-12-17T10:00"),
        nl("ferien_am_vorabend_des_ersten_tages", "dienstag", "2027-01-06T23:59"),
        nl("ferien_ende_vor_der_schule", "dienstag", "2027-01-07T07:00"),
        nl("jahreswechsel_in_den_ferien", "dienstag", "2026-12-31T12:00"),
        nl("mittagspause_lang", "mittagspause", d15 + "10:00"),
        nl("mittagspause_dann_nachmittag", "mittagspause", d15 + "13:29"),
        nl("nachmittagsstunde_ist_die_letzte", "mittagspause", d15 + "13:45"),
        nl("doppelstunde_erste_haelfte", "doppelstunde", d15 + "08:00"),
        nl("doppelstunde_zweite_haelfte_zeigt_das_ende_beider", "doppelstunde", d15 + "08:50"),
        nl("doppelstunde_vor_der_schule", "doppelstunde", d15 + "07:00"),
        nl("ohne_stundennummern_laufend", "ohne_stundennummern", d15 + "07:55"),
        nl("ohne_stundennummern_vor_der_schule", "ohne_stundennummern", d15 + "07:00"),
        nl("freitag_nach_der_schule_montag", "freitag_und_montag", "2026-12-11T12:00"),
        nl("samstag_keine_stunden_bis_montag", "freitag_und_montag", "2026-12-12T10:00"),
        nl("sonntag_bis_morgen", "freitag_und_montag", "2026-12-13T10:00"),
        nl("vertretung_mit_kuerzel_der_lehrkraft", "aenderungen", d15 + "07:00"),
        nl("raum_ohne_bisherigen_raum", "aenderungen", d15 + "08:00"),
        nl("vertretung_und_raum", "aenderungen", d15 + "09:40"),
        nl("aenderung_ohne_angabe", "aenderungen", d15 + "10:00"),
        nl("entfall_geht_vor_aenderung", "aenderungen", d15 + "11:00"),
        nl("pruefung_ist_keine_aenderung", "aenderungen", d15 + "12:00"),
        nl("erste_stunde_entfaellt_vor_der_schule", "erste_entfaellt", d15 + "06:30"),
        nl("erste_stunde_entfaellt_nach_ihrem_beginn", "erste_entfaellt", d15 + "08:00"),
        nl("zwei_entfallen_hintereinander_zeigt_die_naechste_stattfindende", "zwei_entfallen_hintereinander", d15 + "08:00"),
        nl("zwei_entfallen_pause_bis_zur_naechsten_stattfindenden", "zwei_entfallen_hintereinander", d15 + "09:00"),
        nl("heute_entfaellt_alles_ist_kein_schultag", "heute_entfaellt_alles", d15 + "07:00"),
        nl("nur_vergangenes", "nur_vergangenes", d15 + "07:00"),
        nl("keine_stunden", "leer", d15 + "07:00"),
        nl("jahreswechsel_schluss", "jahreswechsel", "2026-12-31T12:00"),
        nl("jahreswechsel_neujahr_ferien", "jahreswechsel", "2027-01-01T08:00"),
        nl("kurznamen", "dienstag", d15 + "08:50", kurz=True),
        nl("nur_langname_und_kurzname", "nur_langname_und_kurzname", d15 + "08:00"),
        nl("nur_langname_und_kurzname_kurz", "nur_langname_und_kurzname", d15 + "08:00", kurz=True),
        nl("stand_heute", "dienstag", d15 + "09:12", abruf=d15 + "09:10"),
        nl("stand_gestern", "dienstag", d15 + "09:12", abruf="2026-12-14T16:30"),
        nl("stand_vorgestern_mit_datum", "dienstag", d15 + "09:12", abruf="2026-12-13T16:30"),
        nl("stand_gestern_kurz_vor_mitternacht", "dienstag", d15 + "00:05", abruf="2026-12-14T23:58"),
        nl("stand_im_jahreswechsel", "jahreswechsel", "2027-01-02T09:00", abruf="2026-12-31T23:59"),
    ]

    def wechsel(name, plan, wann):
        return {"name": name, "plan": plan, "jetzt": wann,
                "ergebnis": u.next_change(plan_[plan], jetzt(wann)).isoformat(timespec="minutes")}
    doc["next_change"] = [
        wechsel("vor_der_schule_bis_zum_beginn", "dienstag", d15 + "06:30"),
        wechsel("in_der_stunde_bis_zum_ende", "dienstag", d15 + "08:50"),
        wechsel("sekunden_zaehlen_nicht", "dienstag", d15 + "09:34:59"),
        wechsel("ab_der_vollen_minute_ist_es_gewechselt", "dienstag", d15 + "09:35:00"),
        wechsel("zum_beginn_der_naechsten_ist_schon_gewechselt", "dienstag", d15 + "09:50"),
        wechsel("pause_bis_zum_beginn", "dienstag", d15 + "09:36"),
        wechsel("pause_vor_entfallener_bis_zu_deren_beginn", "dienstag", d15 + "10:40"),
        wechsel("in_der_entfallenen_bis_zur_naechsten", "dienstag", d15 + "11:00"),
        wechsel("letzte_stunde_bis_zum_ende", "dienstag", d15 + "12:00"),
        wechsel("schluss_bis_mitternacht", "dienstag", d15 + "12:35"),
        wechsel("ferien_bis_mitternacht", "dienstag", "2026-12-17T10:00"),
        wechsel("mitternacht_jahreswechsel", "dienstag", "2026-12-31T12:00"),
        wechsel("doppelstunde_ohne_wechsel_in_der_mitte", "doppelstunde", d15 + "08:40"),
        wechsel("beginn_entfallener_erster_vor_der_schule", "erste_entfaellt", d15 + "06:30"),
        wechsel("beginn_ohne_neue_zeilen", "heute_entfaellt_alles", d15 + "07:00"),
        wechsel("keine_stunden_bis_mitternacht", "leer", d15 + "07:00"),
    ]

    # ---- stand_text: „Stand …“ in allen Widgets
    def stt(name, abruf, wann):
        text, alt = u.stand_text(None if abruf is None else jetzt(abruf), jetzt(wann))
        return {"name": name, "abruf": abruf, "jetzt": wann, "ergebnis": {"text": text, "ab_dem_vortag": alt}}
    doc["stand_text"] = [
        stt("ohne_abruf", None, "2026-12-15T09:12"),
        stt("heute", "2026-12-15T09:10", "2026-12-15T09:12"),
        stt("heute_frueh_um_mitternacht", "2026-12-15T00:00", "2026-12-15T23:59"),
        stt("abruf_in_der_zukunft_zaehlt_als_heute", "2026-12-15T09:20", "2026-12-15T09:12"),
        stt("gestern", "2026-12-14T16:30", "2026-12-15T09:12"),
        stt("gestern_obwohl_keine_24_stunden", "2026-12-14T23:58", "2026-12-15T00:05"),
        stt("gestern_obwohl_fast_48_stunden", "2026-12-14T00:01", "2026-12-15T23:59"),
        stt("vorgestern_mit_datum", "2026-12-13T16:30", "2026-12-15T09:12"),
        stt("vor_einer_woche", "2026-12-08T07:05", "2026-12-15T09:12"),
        stt("gestern_ueber_den_monatswechsel", "2026-11-30T18:00", "2026-12-01T08:00"),
        stt("gestern_ueber_den_jahreswechsel", "2026-12-31T23:59", "2027-01-01T00:01"),
        stt("vorgestern_ueber_den_jahreswechsel", "2026-12-31T12:00", "2027-01-02T09:00"),
        stt("einstellige_uhrzeit_mit_null", "2026-12-14T07:05", "2026-12-15T09:12"),
    ]

    # ---- kid_choice: Auswahl des Kindes in der Einstellung eines Widgets
    def kc(name, kinder, gespeichert=None):
        fall = {"name": name, "kinder": kinder}
        if gespeichert is not None:
            fall["gespeichert"] = gespeichert
        fall["ergebnis"] = {"auswahl": u.kid_choice_shown(kinder), "kind": u.kid_for_widget(kinder, gespeichert)}
        return fall
    doc["kid_choice"] = [
        kc("ein_kind_neues_widget", ["a1:1234"]),
        kc("ein_kind_widget_mit_alle_zeigt_das_kind", ["a1:1234"], "alle"),
        kc("ein_kind_widget_mit_anderem_kind_zeigt_das_kind", ["a1:1234"], "a1:1235"),
        kc("ein_kind_widget_mit_kind_bleibt", ["a1:1234"], "a1:1234"),
        kc("zwei_kinder_neues_widget", ["a1:1234", "a1:1235"]),
        kc("zwei_kinder_widget_mit_kind_bleibt", ["a1:1234", "a1:1235"], "a1:1235"),
        kc("zwei_kinder_widget_mit_alle_bleibt", ["a1:1234", "a1:1235"], "alle"),
        kc("zwei_kinder_aus_zwei_zugaengen", ["a1:1234", "a2:77"]),
        kc("zwei_zugaenge_ein_kind_nur_eines", ["a2:77"]),
        kc("keine_daten_neues_widget", []),
        kc("keine_daten_widget_mit_alle", [], "alle"),
    ]

    # ---- homework_view, exams_view, classreg_view, messages_view
    def hv(name, liste, ueberfaellig=False):
        fall = {"name": name, "heute": heute.isoformat()}
        if ueberfaellig:
            fall["ueberfaellig"] = True
        fall.update({"eingabe": kompakt(liste), "ergebnis": kompakt(u.homework_view(list(liste), heute, ueberfaellig))})
        return fall
    doc["homework_view"] = [
        hv("leer", []),
        hv("offene_zuerst_dann_erledigte", [hw(1, "M", 20261209), hw(2, "D", 20261208, completed=True), hw(3, "E", 20261208),
                                            hw(4, "BIO", 20261210, completed=True)]),
        hv("vergangene_fehlen_heute_zaehlt", [hw(1, "M", 20261206), hw(2, "D", 20261207), hw(3, "E", 20261207, completed=True)]),
        hv("gleicher_tag_nach_fach", [hw(1, "M", 20261209), hw(2, "BIO", 20261209), hw(3, "D", 20261209)]),
        hv("gleiches_fach_bleibt_stabil", [hw(2, "M", 20261209, text="zweite"), hw(1, "M", 20261209, text="erste")]),
        hv("ohne_fach", [hw(1, "", 20261209), hw(2, "D", 20261209)]),
        hv("standard_aus_ueberfaellige_fehlen", [hw(1, "M", 20261204), hw(2, "D", 20261209), hw(3, "E", 20261206)]),
        hv("ueberfaellig_zuerst", [hw(1, "M", 20261209), hw(2, "D", 20261204), hw(3, "E", 20261208, completed=True),
                                   hw(4, "BIO", 20261207)], True),
        hv("ueberfaellig_nur_nicht_erledigte", [hw(1, "M", 20261204, completed=True), hw(2, "D", 20261205)], True),
        hv("ueberfaellig_genau_7_tage", [hw(1, "M", 20261130), hw(2, "D", 20261129)], True),
        hv("ueberfaellig_aelter_als_7_tage", [hw(1, "M", 20261129), hw(2, "D", 20261101), hw(3, "E", 20261209)], True),
        hv("ueberfaellig_sortiert_nach_termin_und_fach", [hw(1, "M", 20261205), hw(2, "BIO", 20261205), hw(3, "D", 20261203)],
           True),
        hv("ueberfaellig_heute_ist_nicht_ueberfaellig", [hw(1, "M", 20261207), hw(2, "D", 20261206)], True),
        hv("ueberfaellig_ohne_ueberfaellige", [hw(1, "M", 20261209), hw(2, "D", 20261208, completed=True)], True),
        hv("ueberfaellig_leer", [], True),
    ]
    # Farbe in der Liste: überfällig cancel, bis morgen fällig change
    doc["homework_accent"] = [
        {"name": name, "heute": heute.isoformat(), "hausuebung": kompakt(h), "ergebnis": u.homework_accent(h, heute)}
        for name, h in (
            ("ueberfaellig", hw(1, "M", 20261204)), ("gestern_ueberfaellig", hw(1, "M", 20261206)),
            ("heute_faellig", hw(1, "M", 20261207)), ("morgen_faellig", hw(1, "M", 20261208)),
            ("uebermorgen", hw(1, "M", 20261209)), ("erledigt_ueberfaellig", hw(1, "M", 20261204, completed=True)),
            ("erledigt_heute", hw(1, "M", 20261207, completed=True)))]
    def ev(name, liste):
        return {"name": name, "heute": heute.isoformat(), "eingabe": kompakt(liste),
                "ergebnis": kompakt(u.exams_view(list(liste), heute))}
    doc["exams_view"] = [
        ev("leer", []),
        ev("nach_datum_und_beginn", [u.Exam(1, 20261210, 950, 1035, "E"), u.Exam(2, 20261210, 800, 930, "M"),
                                     u.Exam(3, 20261208, 1400, 1445, "D")]),
        ev("vergangene_fehlen_heute_zaehlt", [u.Exam(1, 20261206, 800, 930), u.Exam(2, 20261207, 800, 930), u.Exam(3, 20261207, 0, 0)]),
    ]
    # Tests und Hausübungen in kleiner Größe: „diese Woche“, „bis morgen“, „bis Freitag“ (Montag 07.12., Donnerstag 10.12.,
    # Freitag 11.12., Samstag 12.12., Sonntag 13.12.2026)
    def ew(name, liste, tag=heute):
        naechster, anzahl = u.exams_week(list(liste), tag)
        fall = {"name": name, "heute": tag.isoformat(), "eingabe": kompakt(liste), "anzahl": anzahl}
        if naechster is not None:
            fall["naechster"] = kompakt(naechster)
        return fall
    woche = [u.Exam(1, 20261209, 800, 930, "M", "Schularbeit"), u.Exam(2, 20261211, 800, 845, "E", "Test"),
             u.Exam(3, 20261214, 800, 845, "D", "Test"), u.Exam(4, 20261221, 800, 845, "BIO", "Test")]
    doc["exams_week"] = [
        ew("leer", []),
        ew("montag_zwei_in_der_woche", woche),
        ew("donnerstag_naechste_woche_zaehlt_nicht", [u.Exam(1, 20261214, 800, 845, "D"), u.Exam(2, 20261215, 800, 845, "E")],
           dt.date(2026, 12, 10)),
        ew("freitag_nur_heute_und_wochenende", woche, dt.date(2026, 12, 11)),
        ew("samstag_zaehlt_die_kommende_woche", woche, dt.date(2026, 12, 12)),
        ew("sonntag_zaehlt_die_kommende_woche", woche, dt.date(2026, 12, 13)),
        ew("sonntag_naechster_montag_ist_in_der_woche", [u.Exam(1, 20261214, 800, 845, "D"), u.Exam(2, 20261220, 800, 845, "E"),
                                                          u.Exam(3, 20261221, 800, 845, "M")], dt.date(2026, 12, 13)),
        ew("vergangene_zaehlen_nicht", [u.Exam(1, 20261204, 800, 845, "M"), u.Exam(2, 20261207, 800, 845, "D")]),
        ew("ferien_ohne_test_in_der_woche_null", [u.Exam(1, 20270112, 800, 845, "M")], dt.date(2026, 12, 28)),
    ]

    def hs(name, liste, tag=heute, ueberfaellig=False):
        bis_morgen, bis_freitag = u.homework_soon(list(liste), tag, ueberfaellig)
        fall = {"name": name, "heute": tag.isoformat()}
        if ueberfaellig:
            fall["ueberfaellig"] = True
        fall.update({"eingabe": kompakt(liste), "bis_morgen": kompakt(bis_morgen), "bis_freitag": bis_freitag})
        return fall
    stoff = [hw(1, "M", 20261207), hw(2, "D", 20261208), hw(3, "E", 20261209), hw(4, "BIO", 20261211), hw(5, "PH", 20261214),
             hw(6, "GE", 20261208, completed=True)]
    doc["homework_soon"] = [
        hs("leer", []),
        hs("montag_heute_und_morgen_dann_bis_freitag", stoff),
        hs("erledigte_zaehlen_nicht", [hw(1, "M", 20261208, completed=True), hw(2, "D", 20261210, completed=True)]),
        hs("donnerstag_freitag_ist_morgen", stoff, dt.date(2026, 12, 10)),
        hs("freitag_nichts_mehr_bis_freitag", [hw(1, "M", 20261211), hw(2, "D", 20261212), hw(3, "E", 20261214)], dt.date(2026, 12, 11)),
        hs("samstag_morgen_ist_sonntag_freitag_der_kommenden_woche", [hw(1, "M", 20261213), hw(2, "D", 20261214), hw(3, "E", 20261218),
                                                                        hw(4, "BIO", 20261221)], dt.date(2026, 12, 12)),
        hs("sonntag_morgen_ist_montag", [hw(1, "M", 20261213), hw(2, "D", 20261214), hw(3, "E", 20261215), hw(4, "BIO", 20261219)],
           dt.date(2026, 12, 13)),
        hs("ueberfaelliges_fehlt_ohne_einstellung", [hw(1, "M", 20261204), hw(2, "D", 20261208)]),
        hs("ueberfaelliges_zuerst_mit_einstellung", [hw(1, "M", 20261204), hw(2, "D", 20261208), hw(3, "E", 20261210)], heute, True),
        hs("ueberfaellige_erledigte_zaehlen_nie", [hw(1, "M", 20261204, completed=True)], heute, True),
        hs("ferien_nichts_bis_freitag", [hw(1, "M", 20270112)], dt.date(2026, 12, 28)),
    ]
    cr = [u.ClassregItem("entry", 20261201), u.ClassregItem("absence", 20261204, 800), u.ClassregItem("late", 20261204, 1000),
          u.ClassregItem("entry", 20261001), u.ClassregItem("entry", 20261107, 900), u.ClassregItem("absence", 20261106, 800),
          u.ClassregItem("late", 20261207, 745), u.ClassregItem("entry", 20261201, 1100)]
    doc["classreg_view"] = []
    for name, tage, eintraege in (("eintraege_30_tage", 30, True), ("abwesenheiten_30_tage", 30, False),
                                  ("eintraege_7_tage", 7, True), ("abwesenheiten_7_tage", 7, False),
                                  ("eintraege_0_tage", 0, True)):
        doc["classreg_view"].append({"name": name, "heute": heute.isoformat(), "tage": tage, "eintraege": eintraege,
                                     "eingabe": kompakt(cr),
                                     "ergebnis": kompakt(u.classreg_view(cr, heute, tage, eintraege))})
    doc["classreg_view"].append({"name": "leer", "heute": heute.isoformat(), "tage": 30, "eintraege": True, "eingabe": [],
                                 "ergebnis": []})
    msgs = [u.Message(30, "message", 20261121, 800, "Wandertag"), u.Message(1, "news", 20261207, subject="Schulfrei"),
            u.Message(31, "message", 20261206, 1015, "Elternabend", unread=True),
            u.Message(31, "message", 20261206, 1015, "Elternabend", unread=True),
            u.Message(20, "message", 20261001, 800, "Alt und gelesen"),
            u.Message(19, "message", 20260901, 800, "Alt, ungelesen", unread=True),
            u.Message(2, "news", 20261201, subject="Nachricht von letzter Woche"),
            u.Message(3, "news", 0, subject="Nachricht ohne Datum"),
            u.Message(31, "news", 20261207, subject="gleiche Nummer, andere Art"),
            u.Message(40, "message", 20261107, 800, "genau 30 Tage her"), u.Message(41, "message", 20261106, 800, "31 Tage her"),
            u.Message(42, "message", 20261206, 900, "später am selben Tag"), u.Message(43, "message", 20261206, 800, "früher")]
    doc["messages_view"] = []
    for name, tage in (("30_tage", 30), ("7_tage", 7), ("0_tage", 0)):
        doc["messages_view"].append({"name": name, "heute": heute.isoformat(), "tage": tage, "eingabe": kompakt(msgs),
                                     "ergebnis": kompakt(u.messages_view(msgs, heute, tage))})
    doc["messages_view"].append({"name": "leer", "heute": heute.isoformat(), "tage": 30, "eingabe": [], "ergebnis": []})

    # ---- „Entschuldigte ausblenden“ und „Gelesene ausblenden“ (heute = 07.12.2026; 04.12. = 3, 30.11. = 7, 23.11. = 14 Tage her)
    def ab(art, datum, titel, excused=None):
        return u.ClassregItem(art, datum, 800, 845, title=titel, excused=excused)
    abwesend = [ab("absence", 20261207, "heute", True), ab("absence", 20261204, "3 Tage", True),
                ab("absence", 20261203, "4 Tage", True), ab("late", 20261130, "7 Tage", True),
                ab("late", 20261129, "8 Tage", True), ab("absence", 20261123, "14 Tage", True),
                ab("absence", 20261122, "15 Tage", True), ab("absence", 20261106, "31 Tage", True),
                ab("absence", 20261121, "offen", False), ab("late", 20261120, "ohne Angabe"),
                ab("absence", 20261101, "offen, über 30 Tage", False), ab("entry", 20261121, "Eintrag", True)]
    doc["classreg_ausblenden"] = [
        {"name": name, "heute": heute.isoformat(), "tage": 30, "eintraege": eintraege, "ausblenden": n, "eingabe": kompakt(abwesend),
         "ergebnis": kompakt(u.classreg_view(abwesend, heute, 30, eintraege, n))}
        for name, n, eintraege in (("nach_3_tagen", 3, False), ("nach_7_tagen", 7, False), ("nach_14_tagen", 14, False),
                                   ("nie", 0, False), ("eintraege_bleiben", 3, True))]

    def mi(nr, datum, titel, unread=False, art="message"):
        return u.Message(nr, art, datum, 800, titel, unread=unread)
    gelesen = [mi(1, 20261207, "heute"), mi(2, 20261204, "3 Tage"), mi(3, 20261203, "4 Tage"), mi(4, 20261130, "7 Tage"),
               mi(5, 20261129, "8 Tage"), mi(6, 20261123, "14 Tage"), mi(7, 20261122, "15 Tage"), mi(8, 20261106, "31 Tage"),
               mi(9, 20261001, "alt, ungelesen", unread=True), mi(10, 20261001, "alte Nachricht des Tages", art="news")]
    doc["messages_ausblenden"] = [
        {"name": name, "heute": heute.isoformat(), "tage": 30, "ausblenden": n, "eingabe": kompakt(gelesen),
         "ergebnis": kompakt(u.messages_view(gelesen, heute, 30, n))}
        for name, n in (("nach_3_tagen", 3), ("nach_7_tagen", 7), ("nach_14_tagen", 14), ("nie", 0))]

    # ---- overview
    def ov(name, kinder, nachrichten, wann, limit=None):
        args = (kinder, nachrichten, jetzt(wann)) + ((limit,) if limit else ())
        fall = {"name": name, "jetzt": wann, "kinder": kompakt(kinder), "nachrichten": kompakt(nachrichten)}
        if limit:
            fall["limit"] = limit
        fall["ergebnis"] = kompakt(u.overview(*args))
        return fall
    max_ = u.ChildData(u.Child(1, "Max Muster"))
    max_.lessons = [u.Lesson(20261207, 800, 845, "M", "Mathe", code="cancelled", periodFrom="1", periodTo="1"),
                    u.Lesson(20261207, 845, 930, "D", "Deutsch")]
    max_.exams = [u.Exam(1, 20261209, 800, 930, "Mathe", "Schularbeit")]
    max_.homework = [u.Homework(1, "Englisch", 20261208, text="Vokabeln"), u.Homework(2, "Bio", 20261208, completed=True)]
    max_.classreg = [u.ClassregItem("entry", 20261204, title="Hausübung vergessen", subject="Deutsch")]
    msgs1 = [u.Message(1, "message", 20261206, subject="Elternabend", unread=True),
             u.Message(2, "message", 20261201, subject="alt", unread=False)]

    kind_a = u.ChildData(u.Child(1234, "Max Muster", 71, "8b"))
    kind_a.lessons = [
        u.Lesson(20261207, 800, 845, "M", "Mathematik", "MUE", "Müller", "", False, "101", "Raum 101", "", False, "cancelled",
                 periodFrom="1", periodTo="1", classId=71, className="8b"),
        u.Lesson(20261207, 1000, 1100, "PH", "Physik", "BEC", "Becker", "WEB", True, "PH2", "Raum PH2", "", False, "irregular",
                 periodFrom="3", periodTo="4"),
        u.Lesson(20261208, 845, 930, "E", "Englisch", "WEB", "Weber", "", False, "203", "Raum 203", "101", True, "irregular",
                 periodFrom="2", periodTo="2"),
        u.Lesson(20261209, 800, 845, "D", "Deutsch", "SCH", "Schmidt", "", False, "012", "Raum 012", "", False, "", lsType="ex",
                 periodFrom="1", periodTo="1"),
        u.Lesson(20261210, 800, 845, "M", "Mathematik", code="cancelled"),
        u.Lesson(20261211, 800, 845, "M", "Mathematik", code="cancelled"),
        u.Lesson(20261207, 700, 745, "M", "Mathematik", code="cancelled", periodFrom="0", periodTo="0"),
    ]
    kind_a.exams = [u.Exam(1, 20261207, 800, 930, "Mathematik", "Schularbeit", text="Bruchrechnen"),
                    u.Exam(2, 20261221, 800, 930, "Deutsch", ""), u.Exam(3, 20261221 - 7, 0, 0, "Englisch", "Test"),
                    u.Exam(4, 20261221 - 6, 0, 0, "Physik", "")]
    kind_a.homework = [u.Homework(1, "M", 20261210, text="Aufgaben 1–6"), u.Homework(2, "D", 20261211, text="zu spät fällig"),
                       u.Homework(3, "E", 20261207, text="heute fällig"), u.Homework(4, "BIO", 20261208, completed=True),
                       u.Homework(5, "", 20261209, text="ohne Fach")]
    kind_a.classreg = [u.ClassregItem("absence", 20261204, 800, 1310, title="Krankheit", status="offen", excused=False),
                       u.ClassregItem("late", 20261207, 805, 805, title="Verspätung", status="entschuldigt", excused=True),
                       u.ClassregItem("entry", 20261130, title="Hausübung vergessen", subject="Deutsch"),
                       u.ClassregItem("entry", 20261129, title="zu alt")]
    kind_b = u.ChildData(u.Child(1235, "Mia Muster", 52, "5a"))
    kind_b.lessons = [u.Lesson(20261208, 1445, 1530, "MU", "Musik", code="cancelled")]
    kind_b.exams = [u.Exam(5, 20261208, 845, 930, "Deutsch", "Test", text="Diktat")]
    # RFB-5: ein leerer Name wirft nicht mehr; der Ersatzname „Kind <Nr>“ entsteht beim Abruf (untis.py children()),
    # die Übersicht nimmt den ersten Teil des Namens, bei leerem Namen nichts
    kind_leer, kind_ersatz, kind_blank = (u.ChildData(u.Child(1236, n, 71, "8b")) for n in ("", "Kind 1236", "  "))
    for kd in (kind_leer, kind_ersatz, kind_blank):
        kd.lessons = [u.Lesson(20261207, 1000, 1100, "M", "Mathematik", code="cancelled", periodFrom="3", periodTo="4")]
    nachrichten = [u.Message(1, "news", 20261207, subject="Schulfrei", preview="Lehrerkonferenz"),
                   u.Message(2, "news", 0, subject="ohne Datum", preview="x" * 130),
                   u.Message(3, "news", 20261201, subject="alt"),
                   u.Message(31, "message", 20261206, 1015, "Elternabend", "Schmidt", "Liebe Eltern", unread=True),
                   u.Message(32, "message", 20261206, 1015, "ohne Absender", unread=True),
                   u.Message(30, "message", 20261121, 800, "Wandertag", "Direktion")]
    doc["overview"] = [
        ov("ein_kind", [max_], msgs1, "2026-12-07T07:00"),
        ov("nichts", [u.ChildData(u.Child(1, "Max Muster"))], [], "2026-12-07T07:00"),
        ov("zwei_kinder_mit_allem", [kind_a, kind_b], nachrichten, "2026-12-07T07:00"),
        ov("zwei_kinder_nach_dem_ende_heutiger_stunden", [kind_a, kind_b], nachrichten, "2026-12-07T10:30"),
        ov("zwei_kinder_mit_limit_5", [kind_a, kind_b], nachrichten, "2026-12-07T07:00", 5),
        ov("limit_1", [kind_a, kind_b], nachrichten, "2026-12-07T07:00", 1),
        ov("am_naechsten_tag", [kind_a, kind_b], nachrichten, "2026-12-08T07:00"),
        ov("leerer_kindname_bei_zwei_kindern", [kind_leer, kind_b], nachrichten, "2026-12-07T07:00"),
        ov("ersatzname_kind_nummer", [kind_ersatz, kind_b], nachrichten, "2026-12-07T07:00"),
        ov("leerer_kindname_allein", [kind_leer], [], "2026-12-07T07:00"),
        ov("name_nur_leerzeichen", [kind_blank, kind_b], nachrichten, "2026-12-07T07:00"),
    ]
    return doc


def to_int(d: dt.date) -> int:
    return d.year * 10000 + d.month * 100 + d.day


def webuntis_stunden() -> list:
    """Die Stunden aus den Rohantworten in gemeinsam/faelle/webuntis/ (Parser und Stundenraster der Referenz)."""
    tt = json.loads((FAELLE / "webuntis" / "timetable.json").read_text("utf-8"))["result"]
    tg = json.loads((FAELLE / "webuntis" / "timegrid.json").read_text("utf-8"))["result"]
    raster = [(d["day"], x["name"], x["startTime"], x["endTime"]) for d in tg for x in d["timeUnits"]]
    return u.apply_timegrid([u.parse_lesson(x) for x in tt], raster)


# =========================================================================== Eingaben des Auslesens
def auslesen() -> dict:
    doc: dict[str, Any] = {
        "beschreibung": "Auslesen der Antworten von WebUntis (linux/untis.py parse_*). eingabe ist der JSON-Wert, wie "
                        "er in der Antwort steht (Zahl, Text, null, Objekt); ergebnis das Modell, null = „nichts“. "
                        "Fehlende Felder des Modells sind 0, \"\", false, [] (excused: null). Erzeugt von "
                        "tools/gemeinsam.py – nicht von Hand ändern.",
        "version": 1,
    }
    datum = [20261207, "20261207", "2026-12-07", "2026-12-07T08:00", "2026-12-07T08:00:00", "2026-12-07T08:00:00Z",
             "2026-12-07T08:00:00+01:00", "2026-12-07T08:00:00.123+01:00", " 2026-12-07 ", 20261207.0, 19000101, 29991231,
             18991231, 30000101, 0, -20261207, None, "", "abc", "2026", "12.07.2026", True, 9.3e18, 1e30, "99999999999999999999",
             "2026-12-07x", "20261207abc",
             # Tage, die es im Kalender nicht gibt, sind „unbekannt“ (0) – damit rechnet nichts weiter (RFB-3, RF-2)
             "2026-02-30", 20261345, "20261301", "2026-13-01", "2026-04-31", 20260231, "2026-12-00", "2026-00-10",
             "2023-02-29", "2024-02-29", 20240229, "1900-02-29", "2000-02-29"]
    doc["parse_date"] = [{"eingabe": v, "ergebnis": u.parse_date(v)} for v in datum]
    zeit = [745, "0745", "07:45", "7:45", "2026-12-07T07:45", "2026-12-07T07:45:30", "2026-12-07T23:59", "1530", 1530, 0, 945.0,
            None, "", "abc", "07:45:10", "0", "12", 2147483647, "2147483647", 1e-5, 745.9, True, -5]
    doc["parse_time"] = [{"eingabe": v, "ergebnis": u.parse_time(v)} for v in zeit]
    html = ["<p>Wegen der <b>Lehrerkonferenz</b> ist frei.</p>", "a<br>b", "a<br/>b<br />c", "<div>x</div><div>y</div>",
            "<ul><li>eins</li><li>zwei</li></ul>", "Müller &amp; Söhne", "&lt;kein Tag&gt;", "x&nbsp;y", "&#252;ber &#x44;",
            "  viele   Leerzeichen\t\tund Tabs ", "", None, "<p></p>", "<script>alert(1)</script>Text", "Zeile 1\n\nZeile 2",
            "a <3 b > c", "&unbekannt; bleibt"]
    doc["strip_html"] = [{"eingabe": v, "ergebnis": u.strip_html(v)} for v in html]

    def lesson(name, roh):
        return {"name": name, "eingabe": roh, "ergebnis": None if (v := u.parse_lesson(roh)) is None else kompakt(v)}
    ro = lambda n, ln=None, **kw: {"id": 1, "name": n, "longname": ln if ln is not None else "Raum " + n, **kw}
    doc["parse_lesson"] = [
        lesson("normal", {"id": 1, "date": 20261207, "startTime": 800, "endTime": 845,
                          "kl": [{"id": 71, "name": "8b", "longname": "Klasse 8b"}],
                          "su": [{"id": 1, "name": "M", "longname": "Mathematik"}],
                          "te": [{"id": 1, "name": "MUE", "longname": "Müller"}], "ro": [ro("101")]}),
        lesson("vertretung_und_raumaenderung", {"date": 20261208, "startTime": 845, "endTime": 930, "code": "irregular",
                                                "substText": "Vertretung",
                                                "su": [{"name": "PH", "longname": "Physik"}],
                                                "te": [{"name": "BEC", "longname": "Becker", "orgid": 5, "orgname": "WEB"}],
                                                "ro": [ro("PH2", orgid=3, orgname="101")]}),
        lesson("entfall_mit_text", {"date": 20261208, "startTime": 950, "endTime": 1035, "code": "cancelled",
                                    "substText": "Entfall wegen Fortbildung", "su": [{"name": "D", "longname": "Deutsch"}],
                                    "te": [], "ro": []}),
        lesson("pruefung", {"date": 20261209, "startTime": 800, "endTime": 930, "lstype": "ex", "info": "Schularbeit",
                            "su": [{"name": "M"}]}),
        lesson("ohne_datum", {"startTime": 800, "endTime": 845, "su": [{"name": "M"}]}),
        lesson("datum_null", {"date": 0, "startTime": 800, "su": [{"name": "M"}]}),
        lesson("kein_objekt_text", "Stunde"),
        lesson("kein_objekt_null", None),
        lesson("ohne_fach_mit_lstext", {"date": 20261207, "startTime": 800, "endTime": 845, "lstext": "Ausflug"}),
        lesson("ohne_fach_mit_art", {"date": 20261207, "startTime": 800, "endTime": 845, "activityType": "Veranstaltung"}),
        lesson("ohne_alles", {"date": 20261207}),
        lesson("mehrere_faecher_und_lehrer", {"date": 20261207, "startTime": 800, "endTime": 845,
                                              "su": [{"name": "M", "longname": "Mathematik"}, {"name": "D", "longname": "Deutsch"}],
                                              "te": [{"name": "MUE"}, {"name": "SCH", "longname": "Schmidt"}]}),
        lesson("infos_ohne_doppelte", {"date": 20261207, "startTime": 800, "endTime": 845, "su": [{"name": "M"}],
                                       "substText": "Aufgaben", "lstext": "Aufgaben", "info": " Klassenarbeit "}),
        lesson("info_gleich_fach_entfaellt", {"date": 20261207, "startTime": 800, "endTime": 845, "su": [{"name": "M"}],
                                              "lstext": "M"}),
        lesson("klasse_nicht_objekt", {"date": 20261207, "startTime": 800, "endTime": 845, "su": [{"name": "M"}],
                                       "kl": ["8b", {"id": 71, "name": "8b"}]}),
        lesson("fach_ohne_kurznamen", {"date": 20261207, "startTime": 800, "endTime": 845, "su": [{"longname": "Mathematik"}]}),
        lesson("lehrer_nur_langname", {"date": 20261207, "startTime": 800, "endTime": 845, "su": [{"name": "M"}],
                                       "te": [{"longname": "Müller"}]}),
        lesson("unmoegliches_datum", {"date": 20261345, "startTime": 800, "endTime": 845, "su": [{"name": "M"}]}),
        lesson("unmoegliches_datum_text", {"date": "2026-02-30", "startTime": 800, "su": [{"name": "M"}]}),
        lesson("org_ohne_namen", {"date": 20261207, "startTime": 800, "endTime": 845, "su": [{"name": "M"}],
                                  "ro": [{"name": "101", "orgid": 7}]}),
    ]

    def homework(name, roh):
        return {"name": name, "eingabe": roh, "ergebnis": None if (v := u.parse_homework(roh)) is None else kompakt(v)}
    doc["parse_homework"] = [
        homework("normal", {"id": 5, "date": "2026-12-05", "dueDate": "2026-12-09", "homework": "Aufgaben 1–6", "remark": "",
                            "completed": False, "subject": {"name": "Mathematik", "nameShort": "M"}}),
        homework("erledigt_mit_html", {"id": 6, "date": 20261205, "dueDate": 20261210, "homework": "<p>Lesen <b>S. 4</b></p>",
                                       "remark": "&amp;mehr", "completed": True, "subject": {"nameShort": "D"}}),
        homework("fach_als_text", {"id": 7, "dueDate": "2026-12-09T08:00:00", "text": "alt", "subject": "Englisch"}),
        homework("fach_reihenfolge_der_namen", {"id": 8, "dueDate": 20261209,
                                                "subject": {"longName": "Lang", "displayName": "Anzeige", "nameShort": "K"}}),
        homework("ohne_faelligkeit", {"id": 9, "homework": "x"}),
        homework("faelligkeit_leer", {"id": 10, "dueDate": "", "homework": "x"}),
        homework("faelligkeit_unmoeglich", {"id": 11, "dueDate": "2026-02-30", "homework": "x"}),
        homework("faelligkeit_unmoeglich_zahl", {"id": 12, "dueDate": 20261345, "homework": "x"}),
        homework("kein_objekt", "x"),
        homework("kein_objekt_null", None),
        homework("ohne_fach_und_kennung", {"dueDate": 20261209}),
        homework("completed_null", {"dueDate": 20261209, "completed": None}),
    ]

    def exam(fn):
        def f(name, roh):
            return {"name": name, "eingabe": roh, "ergebnis": kompakt(fn(roh))}
        return f
    rest, alt = exam(u.parse_exam_rest), exam(u.parse_exam_legacy)
    doc["parse_exam_rest"] = [
        rest("normal", {"examId": 4, "examName": "Schularbeit Mathematik", "examText": "<p>Bruchrechnen</p>",
                        "examStart": "2026-12-10T08:00:00", "examEnd": "2026-12-10T09:30:00",
                        "subject": {"shortName": "M", "longName": "Mathematik", "displayName": "Mathe"},
                        "examType": {"shortName": "SA", "longName": "Schularbeit", "displayName": "Schularbeit"},
                        "rooms": [{"shortName": "101", "displayName": "Raum 101"}, {"shortName": "102"}],
                        "teachers": [{"displayName": "Müller", "shortName": "MUE"}, {"shortName": "SCH"}]}),
        rest("nur_id_und_zeit", {"id": 9, "examStart": "2026-12-10T08:00", "examEnd": "2026-12-10T08:45"}),
        rest("leer", {}),
        rest("ohne_namen", {"examId": 1, "examStart": 20261210, "subject": None, "examType": "x", "rooms": None, "teachers": []}),
        rest("datum_unmoeglich", {"examId": 2, "examStart": "2026-02-30T08:00:00", "examEnd": "2026-02-30T09:30:00"}),
        rest("fach_nur_kurzname", {"examId": 1, "examStart": "2026-12-10T08:00", "subject": {"shortName": "M"}}),
    ]
    doc["parse_exam_legacy"] = [
        alt("normal", {"id": 3, "examDate": 20261210, "startTime": 800, "endTime": 930, "subject": "Mathematik",
                       "examType": "Schularbeit", "name": "Schularbeit Mathematik", "text": "<p>Bruchrechnen</p>",
                       "rooms": ["101", "102"], "teachers": ["MUE", "SCH"]}),
        alt("zeiten_als_text", {"id": 3, "examDate": "2026-12-10", "startTime": "0800", "endTime": "09:30"}),
        alt("leer", {}),
        alt("datum_unmoeglich", {"id": 4, "examDate": 20261345, "startTime": 800}),
        alt("listen_mit_zahlen", {"examDate": 20261210, "rooms": [101, 102], "teachers": []}),
    ]

    def absence(name, roh):
        return {"name": name, "eingabe": roh, "ergebnis": None if (v := u.parse_absence(roh)) is None else kompakt(v)}
    doc["parse_absence"] = [
        absence("entschuldigt", {"startDate": 20261204, "startTime": 800, "endDate": 20261204, "endTime": 1310,
                                 "reason": "Krankheit", "isExcused": True, "text": "<p>Grippe</p>"}),
        absence("offen", {"startDate": 20261204, "startTime": 800, "endTime": 1310, "reason": "Krankheit", "isExcused": False}),
        absence("status_vom_server", {"startDate": 20261204, "reason": "Arzt", "excuseStatus": "ausstehend", "isExcused": False}),
        absence("ohne_angabe", {"startDate": 20261204}),
        absence("verspaetung_deutsch", {"startDate": 20261204, "startTime": 805, "reason": "Verspätung"}),
        absence("verspaetung_englisch", {"startDate": 20261204, "reason": "Late arrival"}),
        absence("verspaetung_gross", {"startDate": 20261204, "reason": "VERSPÄTET"}),
        absence("ohne_grund", {"startDate": "2026-12-04T08:00:00", "endDate": "2026-12-05"}),
        absence("datum_unmoeglich", {"startDate": 20261345, "endDate": "2026-04-31", "reason": "Krankheit"}),
        absence("kein_objekt", "x"),
        absence("kein_objekt_null", None),
    ]

    # die Stunden aus den Rohantworten von WebUntis mit dem Stundenraster
    doc["webuntis_stunden"] = [{"stundenplan": "webuntis/timetable.json", "stundenraster": "webuntis/timegrid.json",
                                "ergebnis": kompakt(webuntis_stunden())}]
    return doc


# =========================================================================== Feste
JAHRE = range(2023, 2036)
# (Name, Design, Fest, Verschiebung, Uhrzeit). Chanukka: ganztägig, die Uhrzeit spielt keine Rolle (0 und 23 Uhr zeigen dasselbe).
VERLAEUFE = [
    ("standard", "standard", "", 0, 12), ("saisonal", "saisonal", "", 0, 12), ("farbvorlage_ozean", "ozean", "", 0, 12),
    ("weihnachten", "saisonal", "weihnachten", 0, 12),
    ("chanukka_mitternacht", "saisonal", "chanukka", 0, 0), ("chanukka_mittags", "saisonal", "chanukka", 0, 12),
    ("chanukka_spaetabends", "saisonal", "chanukka", 0, 23),
    ("ramadan", "saisonal", "ramadan", 0, 12), ("ramadan_minus_2", "saisonal", "ramadan", -2, 12),
    ("ramadan_plus_2", "saisonal", "ramadan", 2, 12),
]


def feste_tage() -> dict:
    doc: dict[str, Any] = {
        "beschreibung": "Feste und Jahreszeiten (linux/feste.py). kalender: die Termine je Jahr (Versatz 0). verlaeufe: "
                        "je Einstellung (design, fest, versatz der Mondsichtung in Tagen, uhrzeit des Aufrufs) die Tage "
                        "von 2023-01-01 bis 2035-12-31 als Zeiträume [von, bis, design, bild], aufeinanderfolgende Tage "
                        "mit gleichem Ergebnis zusammengefasst; ohne Geburtstag. bild ist der Dateiname ohne Endung in "
                        "assets/decor/ (leer: keines). geburtstage: birthday_today. Erzeugt von tools/gemeinsam.py – "
                        "nicht von Hand ändern.",
        "version": 1,
    }
    doc["kalender"] = [{"jahr": j, "advent": [feste.advent_sunday(j, n).isoformat() for n in range(1, 5)],
                        "chanukka_erster_tag": feste.hanukkah_first_day(j).isoformat(),
                        "ramadan": [[a.isoformat(), b.isoformat()] for a, b in feste.ramadan_ranges(j)],
                        "zuckerfest_erster_tag": [d.isoformat() for d in feste.eid_al_fitr_days(j)]} for j in JAHRE]

    def geb(kinder, t):
        return {"kinder": [[n, a] for n, a in kinder], "tag": t,
                "ergebnis": [list(x) for x in feste.birthday_today(kinder, tag(t))]}
    doc["geburtstage"] = [geb([("Max", spec)], t) for spec, tage in (
        ("14.03.", ("2026-03-14", "2026-03-15")), ("14.3", ("2026-03-14",)), ("14.03.2012", ("2026-03-14", "2012-03-14")),
        ("29.02.", ("2024-02-29", "2023-02-28", "2023-03-01", "2025-02-28", "2028-02-28", "2028-02-29")),
        ("29.02.2016", ("2020-02-29", "2021-02-28")), ("31.04.", ("2026-04-30",)), ("kaputt", ("2026-03-14",)),
        ("", ("2026-03-14",)), ("1.1.", ("2027-01-01",)), ("14-03-2012", ("2026-03-14",))) for t in tage]
    doc["geburtstage"].append(geb([("Max", "14.03.2012"), ("Mia", "14.03.2014"), ("Tim", "15.03.")], "2026-03-14"))

    # der Geburtstag gewinnt gegen Silvester und gegen das Fest
    kinder = [("Max", "24.12.2012"), ("Mia", "31.12."), ("Tim", "06.12.")]
    doc["design_am_geburtstag"] = []
    for t in ("2026-12-24", "2026-12-31", "2026-12-06", "2026-12-07"):
        for fest in ("", "weihnachten"):
            th = feste.theme_for(dt.datetime.fromisoformat(t + "T12:00"), feste.ThemeSettings("saisonal", fest), kinder)
            doc["design_am_geburtstag"].append({"kinder": [list(k) for k in kinder], "tag": t, "fest": fest,
                                                "ergebnis": [th.key, th.ornament]})

    verlaeufe = []
    for name, design, fest, versatz, stunde in VERLAEUFE:
        einst = feste.ThemeSettings(design, fest, versatz)
        tage, d = [], dt.date(JAHRE[0], 1, 1)
        while d.year <= JAHRE[-1]:
            t = feste.theme_for(dt.datetime.combine(d, dt.time(stunde)), einst)
            erg = [t.key, t.ornament]
            if tage and tage[-1][2:] == erg and tage[-1][1] == (d - dt.timedelta(days=1)).isoformat():
                tage[-1][1] = d.isoformat()
            else:
                tage.append([d.isoformat(), d.isoformat(), *erg])
            d += dt.timedelta(days=1)
        verlaeufe.append({"name": name, "design": design, "fest": fest, "versatz": versatz, "uhrzeit": f"{stunde:02d}:00",
                          "zeitraeume": tage})
    doc["verlaeufe"] = verlaeufe
    return doc


# =========================================================================== Größe und Bildschirme
def mon(breite: int, hoehe: int, x: int, y: int, haupt: bool = False, skalierung: int = 100, oben: int = 0, unten: int = 0,
        links: int = 0, rechts: int = 0) -> dict:
    """Ein Bildschirm der Eingabe: Auflösung (px), Lage auf dem Desktop (linke obere Ecke, der Hauptbildschirm braucht nicht
    bei 0, 0 zu liegen; y nach unten), Skalierung in Prozent und sein Arbeitsbereich [x, y, Breite, Höhe] auf dem Desktop (der
    Bildschirm ohne Leisten und Docks; `oben`, `unten`, `links` und `rechts` sind deren Breite oder Höhe). Die Reihenfolge der
    Liste ist die des Systems; die Nummer eines Bildschirms folgt aus ihr und aus `haupt`."""
    return {"breite": breite, "hoehe": hoehe, "x": x, "y": y, "haupt": haupt, "skalierung": skalierung,
            "arbeitsbereich": [x + links, y + oben, breite - links - rechts, hoehe - oben - unten]}


def monitore(eingabe: list) -> list:
    """Eingabe → bildschirm.Monitor, in der Reihenfolge der Liste (so liefert sie das System); die Leisten sind der Abstand
    zwischen den Kanten des Bildschirms und denen des Arbeitsbereichs."""
    out = []
    for i, m in enumerate(eingabe):
        ax, ay, ab, ah = m["arbeitsbereich"]
        out.append(bildschirm.Monitor(i, m["breite"], m["hoehe"], m["x"], m["y"], m["haupt"], m["skalierung"],
                                      ay - m["y"], m["y"] + m["hoehe"] - (ay + ah), ax - m["x"], m["x"] + m["breite"] - (ax + ab)))
    return out


def bildschirm_ergebnis(eingabe: list, gespeichert: str) -> dict:
    mons = monitore(eingabe)
    haupt = bildschirm.main_monitor(mons)
    wirksam, gefunden = bildschirm.choose(mons, gespeichert)
    if wirksam is None:   # das System nennt keinen Bildschirm (kein xrandr, kein Wayland-Compositor mit Angaben)
        return {"liste": [], "wirksam": None}
    return {"liste": [{"nummer": bildschirm.number(mons, m), "schluessel": "" if m is haupt else bildschirm.key(m, haupt),
                       "lage": "" if m is haupt else bildschirm.position(m, haupt)} for m in bildschirm.ordered(mons)],
            "wirksam": {"nummer": bildschirm.number(mons, wirksam), "gefunden": gefunden}}


def anordnung() -> dict:
    doc: dict[str, Any] = {
        "beschreibung": "Größe je Widget und Anordnung auf einem wählbaren Bildschirm (Referenz: linux/konfig.py, "
                        "linux/bildschirm.py, linux/widgets.py; Regeln in docs/DESIGN.md, „Größe und Bildschirme“). "
                        "groesse: bereich (70 bis 130 %, Schritt 5, Vorgabe 100), normieren (Eingabe der Einstellung → "
                        "gespeicherte Größe; alles, was keine Zahl ist, ergibt 100) und pixel (wert × prozent / 100 auf ganze "
                        "Pixel, ab .5 aufwärts). fenster: Größe eines Fensters = grundwert × groesse/100 × massstab/100, einmal auf ganze "
                        "Pixel gerundet (ab .5 aufwärts). bildschirme: aus der Liste der Bildschirme des Systems (haupt = der "
                        "Hauptbildschirm) je Bildschirm Nummer (Hauptbildschirm 1, die übrigen in der Reihenfolge der "
                        "Liste), schluessel (Auflösung und Lage zum Hauptbildschirm, der Hauptbildschirm: leer) und lage "
                        "(links, rechts, oben, unten) sowie der Bildschirm, der für den gespeicherten Schlüssel gilt (leer "
                        "oder nicht da: der Hauptbildschirm, gefunden false nur bei einem Schlüssel, der fehlt). anordnung: "
                        "Zeile, Spalte oder Block auf dem gewählten Bildschirm, mit seinem arbeitsbereich [x, y, Breite, Höhe] "
                        "(Bildschirm ohne Leisten und Docks, in Desktop-Koordinaten, y nach unten) und seiner Skalierung: "
                        "rand = Abstand zum Rand = Abstand zwischen den Widgets = 24 px × Skalierung. fenster: Breite und Höhe der "
                        "Fenster (so groß, wie sie auf diesem Bildschirm gezeichnet werden); ergebnis.ecken: linke obere Ecke je "
                        "Fenster auf dem Desktop; null bei „frei“; „mitte“: x = arbeitsbereich.x + (arbeitsbereich.breite − Summe) // 2 + Platz. abstecken: der Bildschirm verschwindet und kommt wieder "
                        "(schritte in dieser Reihenfolge): die gespeicherte Einstellung bleibt unverändert (gespeichert_danach), "
                        "und ein Bildschirm mit demselben Schlüssel ist wieder derselbe. zuordnung: zu welchem Bildschirm ein "
                        "Fenster [x, y, Breite, Höhe] bei „frei“ gehört – der, auf dem sein Mittelpunkt liegt, auf keinem: der "
                        "Hauptbildschirm. "
                        "Erzeugt von tools/gemeinsam.py – nicht von Hand ändern.",
        "version": 1,
    }
    # ---- Größe
    doc["groesse"] = {
        "bereich": {"min": konfig.SCALE_MIN, "max": konfig.SCALE_MAX, "schritt": konfig.SCALE_STEP, "vorgabe": konfig.SCALE_DEFAULT},
        "normieren": [{"eingabe": e, "ergebnis": konfig.norm_scale(e)} for e in (
            100, 70, 130, 85, 90, 87, 88, 102, 103, 69, 131, 0, -50, 1000, 82.4, 82.5, 82.6, 127.6, None, "abc", True, [])],
        "pixel": [{"prozent": p, "wert": v, "ergebnis": konfig.scaled(v, p)} for p in (80, 100, 130)
                  for v in (0, 1, 5, 6, 9, 14, 15, 17, 24, 25, 34, 42, 320, 352, -5, -6, -15)],   # negativ: wie der Betrag, gespiegelt
    }

    # Fenstergröße: Grundwert × Größe × Maßstab des Bildschirms, einmal gerundet (nicht zweimal)
    doc["fenster"] = [{"grundwert": g, "groesse": gr, "massstab": m, "ergebnis": konfig.window_scaled(g, gr, m)}
                      for g, gr, m in ((352, 130, 150), (352, 80, 100), (352, 80, 125), (352, 100, 125), (320, 100, 125),
                                       (320, 80, 125), (350, 85, 125), (30, 85, 100), (10, 85, 100), (320, 70, 100),
                                       (320, 130, 100), (320, 130, 150), (0, 100, 100), (1, 70, 100), (1, 130, 100))]

    # ---- Bildschirme: Lage, Schlüssel, Wahl
    haupt = mon(1920, 1080, 0, 0, True)
    rechts = mon(2560, 1440, 1920, 0)
    links = mon(1920, 1080, -1920, 0)
    oben = mon(1920, 1080, 0, -1080)
    unten = mon(1920, 1080, 0, 1080)
    gleich1, gleich2 = mon(1920, 1080, 1920, 0), mon(1920, 1080, 3840, 0)
    faelle = [("ein_bildschirm", [haupt], ""),
              ("zweiter_rechts", [haupt, rechts], ""),
              ("zweiter_rechts_gewaehlt", [haupt, rechts], "2560x1440+1920+0"),
              ("zweiter_links_gewaehlt", [haupt, links], "1920x1080-1920+0"),
              ("zweiter_oben_gewaehlt", [haupt, oben], "1920x1080+0-1080"),
              ("zweiter_unten_gewaehlt", [haupt, unten], "1920x1080+0+1080"),
              ("gleiche_monitore_unterscheidbar", [haupt, gleich1, gleich2], "1920x1080+3840+0"),
              ("gespeicherter_fehlt", [haupt], "2560x1440+1920+0"),
              ("gespeicherter_fehlt_wiederkehr_mit_anderer_lage", [haupt, mon(2560, 1440, -2560, 0)], "2560x1440+1920+0"),
              ("hauptbildschirm_liegt_nicht_bei_null", [mon(1920, 1080, 1920, 0, True), mon(1920, 1080, 0, 0),
                                                         mon(1920, 1080, 3840, 0)], "1920x1080-1920+0"),
              ("hauptbildschirm_nicht_zuerst_in_der_liste", [mon(1920, 1080, 0, 0), mon(2560, 1440, 1920, 0, True)],
               "1920x1080-1920+0"),
              ("schluessel_des_hauptbildschirms_gilt_nicht", [haupt, rechts], "1920x1080+0+0"),
              ("diagonal_waagrecht_gewinnt", [haupt, mon(1920, 1080, 1920, 1080)], "1920x1080+1920+1080"),
              ("ohne_bildschirme", [], "")]
    doc["bildschirme"] = [{"name": n, "bildschirme": b, "gespeichert": g, "ergebnis": bildschirm_ergebnis(b, g)} for n, b, g in faelle]

    # ---- Anordnung auf dem gewählten Bildschirm
    drei = [[352, 300], [352, 500], [352, 200]]
    sechs = [[352, 300]] * 6

    def an(name, eingabe, gespeichert, layout, seite, spalten, fenster):
        mons = monitore(eingabe)
        wirksam, gefunden = bildschirm.choose(mons, gespeichert)
        ecken = widgets.arranged_windows(layout, seite, spalten, [tuple(f) for f in fenster], wirksam)
        rand = konfig.scaled(widgets.RAND, wirksam.scale)
        return {"name": name, "bildschirme": eingabe, "gespeichert": gespeichert, "layout": layout, "seite": seite,
                "spalten": spalten, "fenster": fenster,
                "ergebnis": {"bildschirm": bildschirm.number(mons, wirksam), "gefunden": gefunden, "rand": rand,
                             "ecken": None if ecken is None else [list(e) for e in ecken]}}
    leiste = mon(1920, 1080, 0, 0, True, 100, 32)
    unten_leiste = mon(1920, 1080, 0, 0, True, 100, 0, 48)   # Taskleiste unten (Windows)
    doc["anordnung"] = [
        an("hauptbildschirm_zeile_rechts", [leiste], "", "zeile", "rechts", 2, drei),
        an("hauptbildschirm_spalte_links", [leiste], "", "spalte", "links", 2, drei),
        an("hauptbildschirm_block_rechts", [leiste], "", "block", "rechts", 2, drei),
        an("hauptbildschirm_zeile_mitte", [leiste], "", "zeile", "mitte", 2, drei),
        an("zweiter_links_gewaehlt_spalte_links", [leiste, links], "1920x1080-1920+0", "spalte", "links", 2, drei),
        an("zweiter_rechts_gewaehlt_block_mitte", [leiste, rechts], "2560x1440+1920+0", "block", "mitte", 2, drei),
        an("zweiter_rechts_gewaehlt_zeile_rechts", [leiste, rechts], "2560x1440+1920+0", "zeile", "rechts", 2, drei),
        an("zweiter_oben_gewaehlt_zeile_links", [leiste, oben], "1920x1080+0-1080", "zeile", "links", 2, drei),
        an("zweiter_unten_gewaehlt_spalte_rechts", [leiste, unten], "1920x1080+0+1080", "spalte", "rechts", 2, drei),
        # eine Spalte bricht um, wo der Bildschirm nicht hoch genug ist – und nicht, wo er höher ist
        an("sechs_spalte_rechts_auf_dem_hauptbildschirm", [leiste, rechts], "", "spalte", "rechts", 2, sechs),
        an("sechs_spalte_rechts_auf_dem_hoeheren_bildschirm", [leiste, rechts], "2560x1440+1920+0", "spalte", "rechts", 2, sechs),
        # ein Bildschirm mit anderer Skalierung: Rand und Abstand wachsen mit (36 px bei 150 %), die Fenster sind dort größer
        an("anderer_massstab_zeile_links", [leiste, mon(1920, 1080, 1920, 0, False, 150)], "1920x1080+1920+0", "zeile", "links", 2,
           [[528, 450], [528, 750], [528, 300]]),
        an("anderer_massstab_125_spalte_rechts", [leiste, mon(2560, 1440, 1920, 0, False, 125, 40)], "2560x1440+1920+0", "spalte",
           "rechts", 2, [[440, 375], [440, 500], [440, 250]]),
        an("bildschirm_fehlt_zeile_rechts", [leiste], "2560x1440+1920+0", "zeile", "rechts", 2, drei),
        an("leere_einstellung_mit_zwei_bildschirmen", [leiste, rechts], "", "zeile", "rechts", 2, drei),
        an("frei_bleibt_stehen", [leiste, rechts], "2560x1440+1920+0", "frei", "rechts", 2, drei),
        an("ohne_widgets", [leiste], "", "zeile", "rechts", 2, []),
        # Leiste unten (Taskleiste): sie nimmt Höhe weg, die Spalte bricht früher um (Arbeitsbereich 1032 hoch, Rand 24: 24 + 648 + H <= 1008, also H <= 336)
        an("leiste_unten_spalte_passt_genau", [unten_leiste], "", "spalte", "rechts", 2, [[352, 300], [352, 300], [352, 336]]),
        an("leiste_unten_spalte_eine_zu_hoch", [unten_leiste], "", "spalte", "rechts", 2, [[352, 300], [352, 300], [352, 337]]),
        an("leiste_unten_zeile_links", [unten_leiste], "", "zeile", "links", 2, drei),
        # Umbruch an der Grenze (Rand und Abstand 24 px, Leiste oben 32 px): Spalte: 24 + 32 + y + H <= 1080 - 24, y nach zwei
        # Fenstern 648, also H <= 352; Zeile und Block: n * B + (n - 1) * 24 + 2 * 24 <= 1920, bei vier Fenstern B <= 450
        an("spalte_passt_genau", [leiste], "", "spalte", "rechts", 2, [[352, 300], [352, 300], [352, 352]]),
        an("spalte_eine_zu_hoch", [leiste], "", "spalte", "rechts", 2, [[352, 300], [352, 300], [352, 353]]),
        an("zeile_passt_genau", [leiste], "", "zeile", "rechts", 2, [[450, 300]] * 4),
        an("zeile_eine_zu_breit", [leiste], "", "zeile", "rechts", 2, [[451, 300]] * 4),
        an("block_passt_genau", [leiste], "", "block", "links", 4, [[450, 300]] * 5),
        an("block_eine_zu_breit", [leiste], "", "block", "links", 4, [[451, 300]] * 5),
        an("zeile_bricht_wegen_breite_um", [leiste], "", "zeile", "mitte", 2, [[352, 300]] * 7),
        # „mitte“: x = Arbeitsbereich.x + (Arbeitsbereich.Breite − Summe) // 2 (abgerundet); Summe = Breiten + Abstände
        an("mitte_ungerade_summe", [leiste], "", "zeile", "mitte", 2, [[351, 300]] * 3),
        an("mitte_ungerade_breite", [mon(1921, 1080, 0, 0, True, 100, 32)], "", "zeile", "mitte", 2, [[351, 300]] * 3),
        an("mitte_ungerade_breite_und_summe", [mon(1921, 1080, 0, 0, True, 100, 32)], "", "spalte", "mitte", 2, [[351, 300]] * 2),
        an("mitte_zweiter_bildschirm_ungerade", [leiste, mon(2561, 1440, 1920, 0)], "2561x1440+1920+0", "block", "mitte", 2,
           [[351, 300], [352, 200], [351, 250]]),
        # Leiste links oder rechts (Dock): der Arbeitsbereich beginnt später oder endet früher, der Rand gilt dort
        an("dock_links_zeile_links", [mon(1920, 1080, 0, 0, True, 100, 32, 0, 64)], "", "zeile", "links", 2, drei),
        an("dock_links_zeile_rechts", [mon(1920, 1080, 0, 0, True, 100, 32, 0, 64)], "", "zeile", "rechts", 2, drei),
        an("dock_rechts_spalte_rechts", [mon(1920, 1080, 0, 0, True, 100, 32, 0, 0, 64)], "", "spalte", "rechts", 2, drei),
        an("dock_links_block_mitte", [mon(1920, 1080, 0, 0, True, 100, 32, 0, 64)], "", "block", "mitte", 2, [[351, 300]] * 3),
        an("dock_links_zeile_passt_genau", [mon(1920, 1080, 0, 0, True, 100, 32, 0, 64)], "", "zeile", "links", 2, [[434, 300]] * 4),
        an("dock_links_zeile_eine_zu_breit", [mon(1920, 1080, 0, 0, True, 100, 32, 0, 64)], "", "zeile", "links", 2, [[435, 300]] * 4),
        # dieselben Grenzen bei Maßstab 125 (Rand 30, Leiste 40) und 150 (Rand 36): 40 + 30 + y + H <= 1440 - 30, y = 440 + 30 + 440 + 30 = 940, also H <= 400
        an("massstab_125_spalte_passt_genau", [mon(2560, 1440, 0, 0, True, 125, 40)], "", "spalte", "rechts", 2,
           [[440, 440], [440, 440], [440, 400]]),
        an("massstab_125_spalte_eine_zu_hoch", [mon(2560, 1440, 0, 0, True, 125, 40)], "", "spalte", "rechts", 2,
           [[440, 440], [440, 440], [440, 401]]),
        an("massstab_150_zeile_passt_genau", [mon(1920, 1080, 0, 0, True, 150)], "", "zeile", "links", 2, [[592, 400]] * 3),
        an("massstab_150_zeile_eine_zu_breit", [mon(1920, 1080, 0, 0, True, 150)], "", "zeile", "links", 2, [[593, 400]] * 3),
    ]

    # ---- Abstecken und wieder Anstecken: die gespeicherte Einstellung wird nie überschrieben, der Bildschirm kehrt zurück
    zwei = [leiste, rechts]
    schluessel = "2560x1440+1920+0"
    doc["abstecken"] = []
    for name, folge in (("bildschirm_2_abgesteckt_und_wieder_angesteckt", (zwei, [leiste], zwei)),
                        ("anderer_bildschirm_an_der_alten_stelle_ist_nicht_derselbe",
                         (zwei, [leiste, mon(1920, 1080, 1920, 0)], zwei))):
        schritte = []
        for eingabe in folge:
            mons = monitore(eingabe)
            wirksam, gefunden = bildschirm.choose(mons, schluessel)
            schritte.append({"bildschirme": eingabe, "ergebnis": {"bildschirm": bildschirm.number(mons, wirksam),
                                                                  "gefunden": gefunden, "gespeichert_danach": schluessel}})
        doc["abstecken"].append({"name": name, "gespeichert": schluessel, "schritte": schritte})

    # ---- „Frei“: zu welchem Bildschirm ein Fenster gehört (Mittelpunkt); auf keinem: der Hauptbildschirm
    doc["zuordnung"] = []
    for name, eingabe, fenster in (
            ("auf_dem_hauptbildschirm", zwei, [100, 100, 352, 300]),
            ("auf_dem_zweiten", zwei, [2000, 200, 352, 300]),
            ("mittelpunkt_entscheidet", zwei, [1800, 200, 352, 300]),
            ("auf_keinem_bildschirm", zwei, [5000, 3000, 352, 300]),
            ("links_neben_dem_hauptbildschirm", [haupt, links], [-2000, 100, 352, 300]),
            ("abgesteckt_war_auf_dem_zweiten", [leiste], [2000, 200, 352, 300])):
        mons = monitore(eingabe)
        doc["zuordnung"].append({"name": name, "bildschirme": eingabe, "fenster": fenster,
                                 "ergebnis": {"bildschirm": bildschirm.number(mons, bildschirm.of_window(mons, *fenster))}})
    return doc


# =========================================================================== Erzeugen und Prüfen
def erzeuger() -> dict[Path, Callable[[], bytes]]:
    """Datei → Inhalt, den sie haben soll. Weitere Erzeuger kommen hier dazu."""
    soll: dict[Path, Callable[[], bytes]] = {
        FAELLE / "regeln.json": lambda: schreiben(regeln()).encode("utf-8"),
        FAELLE / "auslesen.json": lambda: schreiben(auslesen()).encode("utf-8"),
        FAELLE / "feste.json": lambda: schreiben(feste_tage()).encode("utf-8"),
        FAELLE / "anordnung.json": lambda: schreiben(anordnung()).encode("utf-8"),
    }
    # Texte: die erzeugten Dateien der Plattformen, die schon eine haben (eine Umstellung legt ihre Datei selbst an,
    # `python3 tools/gemeinsam_texte.py --anlegen <plattform>`)
    try:
        for pfad, inhalt in gemeinsam_texte.erzeuge(gemeinsam_texte.lade(WURZEL / gemeinsam_texte.TEXTE_JSON)).items():
            if (WURZEL / pfad).exists():
                soll[WURZEL / pfad] = lambda inhalt=inhalt: inhalt.encode("utf-8")
    except gemeinsam_texte.TexteFehler as e:
        sys.exit(str(e))
    return soll


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pruefen", action="store_true", help="nur prüfen, nichts schreiben; Exit 1 bei Abweichungen")
    args = p.parse_args(argv)
    # Die Rohantworten zuerst, die Fälle brauchen sie.
    soll = erzeuger()
    reihenfolge = sorted(soll, key=lambda d: (d.parent != FAELLE / "webuntis", str(d)))
    abweichend = []
    for datei in reihenfolge:
        inhalt = soll[datei]()
        ist = datei.read_bytes() if datei.exists() else None
        if ist == inhalt:
            continue
        abweichend.append(datei)
        if not args.pruefen:
            datei.parent.mkdir(parents=True, exist_ok=True)
            datei.write_bytes(inhalt)
    rel = [str(d.relative_to(WURZEL)) for d in abweichend]
    if args.pruefen:
        # Texte, die auf einer Plattform mit erzeugter Datei noch als Zeichenkette im Code stehen
        kopiert = [p for p in gemeinsam_texte.pruefen(WURZEL) if "steht noch als Zeichenkette" in p]
        if kopiert:
            print("Texte nicht aus der erzeugten Datei:\n  " + "\n  ".join(kopiert))
            if not rel:
                return 1
        if rel:
            print("Nicht aktuell (mit `uv run tools/gemeinsam.py` neu erzeugen und den Diff durchsehen):\n  " + "\n  ".join(rel))
            return 1
        print(f"gemeinsam: {len(soll)} Dateien passen zum Code.")
        return 0
    print("Geschrieben:\n  " + "\n  ".join(rel) if rel else f"gemeinsam: {len(soll)} Dateien waren aktuell.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
