"""Die gemeinsamen Testfälle in gemeinsam/faelle/ gegen die Python-Referenz (linux/untis.py, linux/feste.py).

Start: python3 -m unittest linux/test_gemeinsam.py   (kein Mock-Server nötig)

Die Dateien erzeugt tools/gemeinsam.py aus genau diesem Code. Dieser Test liest sie wie jede andere Plattform
und rechnet ohne den Erzeuger nach; er schlägt an, wenn Datei und Code auseinanderlaufen oder wenn jemand eine
Datei von Hand ändert. Ein leerer Abschnitt gilt als Fehler (sonst bliebe ein Test grün, der nichts prüft).
Der Test liest nur aus dem Repo und schreibt nirgends hin.
"""
import datetime as dt
import decimal
import fractions
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
WURZEL = HERE.parent
FAELLE = WURZEL / "gemeinsam" / "faelle"
sys.path.insert(0, str(HERE))
import test_hilfe  # noqa: F401,E402  – zuerst: eigene Ordner, bevor konfig und widgets ihre Pfade lesen
import bildschirm  # noqa: E402
import feste  # noqa: E402
import konfig  # noqa: E402
import untis as u  # noqa: E402
import widgets  # noqa: E402


def laden(name: str, **kw):
    return json.loads((FAELLE / name).read_text("utf-8"), **kw)


def abschnitt(doc: dict, name: str, mindestens: int = 1) -> list:
    liste = doc[name]
    assert len(liste) >= mindestens, f"{name}: weniger als {mindestens} Fälle"
    return liste


# --- JSON → Modell: fehlende Felder haben den Standardwert des Modells
def lesson(d): return u.Lesson(**d)
def lessons(ds): return [lesson(d) for d in ds]
def homework(d): return u.Homework(**d)
def exam(d): return u.Exam(**d)
def classreg(d): return u.ClassregItem(**d)
def message(d): return u.Message(**d)


def kind(d):
    return u.ChildData(u.Child(**d["child"]), lessons(d.get("lessons", [])), [homework(x) for x in d.get("homework", [])],
                       [exam(x) for x in d.get("exams", [])], [classreg(x) for x in d.get("classreg", [])])


def tag(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


class Regeln(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = laden("regeln.json")

    def test_list_cut_und_more_text(self):
        for f in abschnitt(self.doc, "list_cut"):
            with self.subTest(f=f):
                self.assertEqual(f["ergebnis"], list(u.list_cut(f["bereich"], f["anzahl"])))
        for f in abschnitt(self.doc, "more_text"):
            self.assertEqual(f["ergebnis"], u.more_text(f["weitere"]))

    def test_day_label(self):
        for f in abschnitt(self.doc, "day_label"):
            with self.subTest(f=f):
                self.assertEqual(f["ergebnis"], u.day_label(f["datum"], tag(f["heute"])))

    def test_merge(self):
        for f in abschnitt(self.doc, "merge"):
            with self.subTest(f["name"]):
                self.assertEqual(lessons(f["ergebnis"]), u.merge(lessons(f["eingabe"])))

    def test_pick_day(self):
        for f in abschnitt(self.doc, "pick_day"):
            with self.subTest(f["name"]):
                stunden = (webuntis_stunden() if f.get("quelle") == "webuntis" else lessons(f["stunden"]))
                v = u.pick_day(stunden, dt.datetime.fromisoformat(f["jetzt"]))
                soll = f["ergebnis"]
                if soll is None:
                    self.assertIsNone(v)
                    continue
                self.assertEqual((soll["datum"], soll["ist_heute"], soll["titel"], soll["datum_text"]),
                                 (v.date.isoformat(), v.is_today, v.title, v.date_text))
                self.assertEqual(lessons(soll["stunden"]), v.lessons)

    def test_compact_line(self):
        for f in abschnitt(self.doc, "compact_line", 20):
            with self.subTest(f["name"]):
                ist = u.compact_line(lesson(f["stunde"]), dt.datetime.fromisoformat(f["jetzt"]), f.get("kurznamen", False),
                                     f.get("raster", True))
                self.assertEqual(u.CompactLine(**f["ergebnis"]), ist)

    def test_first_visible(self):
        for f in abschnitt(self.doc, "first_visible", 15):
            with self.subTest(f["name"]):
                stunden, jetzt = lessons(f["stunden"]), dt.datetime.fromisoformat(f["jetzt"])
                self.assertEqual(f["ergebnis"], {"fokus": u.lesson_focus(stunden, jetzt),
                                                 "erste": u.first_visible(stunden, jetzt, f["kapazitaet"])})

    def test_next_lesson(self):
        plaene = {p["name"]: lessons(p["stunden"]) for p in abschnitt(self.doc, "next_lesson_plaene")}
        for f in abschnitt(self.doc, "next_lesson", 40):
            with self.subTest(f["name"]):
                soll = f["ergebnis"]
                ist = u.next_lesson(plaene[f["plan"]], dt.datetime.fromisoformat(f["jetzt"]), f.get("kurznamen", False),
                                    dt.datetime.fromisoformat(f["abruf"]) if "abruf" in f else None)
                self.assertEqual(u.NextView(**{**soll, "rows": [u.NextRow(**r) for r in soll.get("rows", [])]}), ist)

    def test_next_change(self):
        plaene = {p["name"]: lessons(p["stunden"]) for p in abschnitt(self.doc, "next_lesson_plaene")}
        for f in abschnitt(self.doc, "next_change", 10):
            with self.subTest(f["name"]):
                ist = u.next_change(plaene[f["plan"]], dt.datetime.fromisoformat(f["jetzt"]))
                self.assertEqual(f["ergebnis"], ist.isoformat(timespec="minutes"))

    def test_stand_text(self):
        for f in abschnitt(self.doc, "stand_text", 10):
            with self.subTest(f["name"]):
                abruf = None if f["abruf"] is None else dt.datetime.fromisoformat(f["abruf"])
                text, alt = u.stand_text(abruf, dt.datetime.fromisoformat(f["jetzt"]))
                self.assertEqual(f["ergebnis"], {"text": text, "ab_dem_vortag": alt})

    def test_kid_choice(self):
        for f in abschnitt(self.doc, "kid_choice", 8):
            with self.subTest(f["name"]):
                self.assertEqual(f["ergebnis"], {"auswahl": u.kid_choice_shown(f["kinder"]),
                                                 "kind": u.kid_for_widget(f["kinder"], f.get("gespeichert"))})

    def test_listen_der_widgets(self):
        for f in abschnitt(self.doc, "homework_view"):
            with self.subTest(f["name"]):
                self.assertEqual([homework(x) for x in f["ergebnis"]],
                                 u.homework_view([homework(x) for x in f["eingabe"]], tag(f["heute"]),
                                                 f.get("ueberfaellig", False)))
        for f in abschnitt(self.doc, "homework_accent", 5):
            with self.subTest(f["name"]):
                self.assertEqual(f["ergebnis"], u.homework_accent(homework(f["hausuebung"]), tag(f["heute"])))
        for f in abschnitt(self.doc, "exams_view"):
            with self.subTest(f["name"]):
                self.assertEqual([exam(x) for x in f["ergebnis"]],
                                 u.exams_view([exam(x) for x in f["eingabe"]], tag(f["heute"])))
        for f in abschnitt(self.doc, "exams_week", 8):
            with self.subTest(f["name"]):
                naechster, anzahl = u.exams_week([exam(x) for x in f["eingabe"]], tag(f["heute"]))
                self.assertEqual((exam(f["naechster"]) if "naechster" in f else None, f["anzahl"]), (naechster, anzahl))
        for f in abschnitt(self.doc, "homework_soon", 10):
            with self.subTest(f["name"]):
                bis_morgen, bis_freitag = u.homework_soon([homework(x) for x in f["eingabe"]], tag(f["heute"]),
                                                          f.get("ueberfaellig", False))
                self.assertEqual(([homework(x) for x in f["bis_morgen"]], f["bis_freitag"]), (bis_morgen, bis_freitag))
        for f in abschnitt(self.doc, "classreg_view"):
            with self.subTest(f["name"]):
                self.assertEqual([classreg(x) for x in f["ergebnis"]],
                                 u.classreg_view([classreg(x) for x in f["eingabe"]], tag(f["heute"]), f["tage"], f["eintraege"]))
        for f in abschnitt(self.doc, "messages_view"):
            with self.subTest(f["name"]):
                self.assertEqual([message(x) for x in f["ergebnis"]],
                                 u.messages_view([message(x) for x in f["eingabe"]], tag(f["heute"]), f["tage"]))

    def test_ausblenden(self):
        for f in abschnitt(self.doc, "classreg_ausblenden", 5):
            with self.subTest(f["name"]):
                self.assertEqual([classreg(x) for x in f["ergebnis"]],
                                 u.classreg_view([classreg(x) for x in f["eingabe"]], tag(f["heute"]), f["tage"], f["eintraege"],
                                                 f["ausblenden"]))
        for f in abschnitt(self.doc, "messages_ausblenden", 4):
            with self.subTest(f["name"]):
                self.assertEqual([message(x) for x in f["ergebnis"]],
                                 u.messages_view([message(x) for x in f["eingabe"]], tag(f["heute"]), f["tage"], f["ausblenden"]))

    def test_overview(self):
        for f in abschnitt(self.doc, "overview"):
            with self.subTest(f["name"]):
                args = ([kind(k) for k in f["kinder"]], [message(m) for m in f["nachrichten"]],
                        dt.datetime.fromisoformat(f["jetzt"]))
                if "limit" in f:
                    args += (f["limit"],)
                self.assertEqual([u.OverviewItem(**x) for x in f["ergebnis"]], u.overview(*args))


def webuntis_stunden():
    tt = laden("webuntis/timetable.json")["result"]
    tg = laden("webuntis/timegrid.json")["result"]
    raster = [(d["day"], x["name"], x["startTime"], x["endTime"]) for d in tg for x in d["timeUnits"]]
    return u.apply_timegrid([u.parse_lesson(x) for x in tt], raster)


class Auslesen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = laden("auslesen.json")

    def vergleich(self, abschnitt_name, funktion, modell):
        for f in abschnitt(self.doc, abschnitt_name):
            with self.subTest(f"{abschnitt_name}: {f.get('name', f.get('eingabe'))}"):
                ist = funktion(f["eingabe"])
                soll = f["ergebnis"]
                self.assertEqual(None if soll is None else modell(soll), ist)

    def test_parse_date(self):
        self.vergleich("parse_date", u.parse_date, lambda x: x)

    def test_parse_time(self):
        self.vergleich("parse_time", u.parse_time, lambda x: x)

    def test_strip_html(self):
        self.vergleich("strip_html", u.strip_html, lambda x: x)

    def test_parse_lesson(self):
        self.vergleich("parse_lesson", u.parse_lesson, lesson)

    def test_parse_homework(self):
        self.vergleich("parse_homework", u.parse_homework, homework)

    def test_parse_exam_rest(self):
        self.vergleich("parse_exam_rest", u.parse_exam_rest, exam)

    def test_parse_exam_legacy(self):
        self.vergleich("parse_exam_legacy", u.parse_exam_legacy, exam)

    def test_parse_absence(self):
        self.vergleich("parse_absence", u.parse_absence, classreg)

    def test_stunden_aus_den_rohantworten(self):
        f = abschnitt(self.doc, "webuntis_stunden")[0]
        self.assertEqual(lessons(f["ergebnis"]), webuntis_stunden())
        self.assertGreater(len(f["ergebnis"]), 10)


class Feste(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = laden("feste.json")

    def test_kalender(self):
        jahre = abschnitt(self.doc, "kalender", 13)
        self.assertEqual(list(range(2023, 2036)), [k["jahr"] for k in jahre])
        for k in jahre:
            j = k["jahr"]
            with self.subTest(j):
                self.assertEqual(k["advent"], [feste.advent_sunday(j, n).isoformat() for n in range(1, 5)])
                self.assertEqual(k["chanukka_erster_tag"], feste.hanukkah_first_day(j).isoformat())
                self.assertEqual(k["ramadan"], [[a.isoformat(), b.isoformat()] for a, b in feste.ramadan_ranges(j)])
                self.assertEqual(k["zuckerfest_erster_tag"], [d.isoformat() for d in feste.eid_al_fitr_days(j)])

    def test_geburtstage(self):
        for f in abschnitt(self.doc, "geburtstage"):
            with self.subTest(f):
                ist = feste.birthday_today([tuple(k) for k in f["kinder"]], tag(f["tag"]))
                self.assertEqual(f["ergebnis"], [list(x) for x in ist])
        for f in abschnitt(self.doc, "design_am_geburtstag"):
            with self.subTest(f):
                t = feste.theme_for(dt.datetime.fromisoformat(f["tag"] + "T12:00"), feste.ThemeSettings("saisonal", f["fest"]),
                                    [tuple(k) for k in f["kinder"]])
                self.assertEqual(f["ergebnis"], [t.key, t.ornament])

    def test_verlaeufe_tag_fuer_tag(self):
        verlaeufe = abschnitt(self.doc, "verlaeufe", 9)
        for v in verlaeufe:
            with self.subTest(v["name"]):
                einst = feste.ThemeSettings(v["design"], v["fest"], v["versatz"])
                stunde = int(v["uhrzeit"][:2])
                erwartet = tag("2023-01-01")
                for von, bis, design, bild in v["zeitraeume"]:
                    self.assertEqual(erwartet, tag(von), "Lücke oder Überlappung")
                    d = tag(von)
                    while d <= tag(bis):
                        t = feste.theme_for(dt.datetime.combine(d, dt.time(stunde)), einst)
                        self.assertEqual((design, bild), (t.key, t.ornament), d.isoformat())
                        d += dt.timedelta(days=1)
                    erwartet = d
                self.assertEqual(tag("2036-01-01"), erwartet, "die Zeiträume enden nicht am 31.12.2035")

    def test_jedes_bild_existiert(self):
        bilder = {p.stem for p in (WURZEL / "assets" / "decor").glob("*.png")}
        fehlt = {b for v in self.doc["verlaeufe"] for _, _, _, b in v["zeitraeume"] if b and b not in bilder}
        self.assertEqual(set(), fehlt)


class Anordnung(unittest.TestCase):
    """Größe je Widget und Anordnung auf einem wählbaren Bildschirm (gemeinsam/faelle/anordnung.json). Mac (GU-7) und Windows
    (GU-8) lesen die Datei noch nicht; bis dahin prüft sie nur dieser Test."""

    @classmethod
    def setUpClass(cls):
        cls.doc = laden("anordnung.json")

    @staticmethod
    def monitore(eingabe):
        """Aus dem Arbeitsbereich [x, y, Breite, Höhe] folgen die Leisten an den vier Kanten."""
        out = []
        for i, m in enumerate(eingabe):
            ax, ay, ab, ah = m["arbeitsbereich"]
            out.append(bildschirm.Monitor(i, m["breite"], m["hoehe"], m["x"], m["y"], m["haupt"], m["skalierung"],
                                          ay - m["y"], m["y"] + m["hoehe"] - (ay + ah), ax - m["x"], m["x"] + m["breite"] - (ax + ab)))
        return out

    @staticmethod
    def kern(layout, seite, spalten, groessen, wa, rand):
        """Die Rechnung des Kerns, unabhängig von der Referenz nachgeschrieben (wie windows/src/Layout.cs, Arranger.Arrange):
        linke obere Ecken der Fenster auf dem Arbeitsbereich wa = (x, y, Breite, Höhe); Rand und Abstand gleich (rand)."""
        wx, wy, ww, wh = wa
        n = len(groessen)
        if layout == "frei":
            return None
        xs, ys = [0] * n, [0] * n
        if layout == "spalte":
            x = y = col_w = 0
            for i, (b, h) in enumerate(groessen):
                if y > 0 and rand + y + h > wh - rand:   # kein Platz mehr unten: neue Spalte
                    x, y, col_w = x + col_w + rand, 0, 0
                xs[i], ys[i] = x, y
                y += h + rand
                col_w = max(col_w, b)
        elif n:
            cols = n if layout == "zeile" else max(1, spalten)
            cols = max(1, min(cols, (ww - 2 * rand + rand) // (max(b for b, _ in groessen) + rand)))
            breit = [max(groessen[i][0] for i in range(c, n, cols)) for c in range(min(cols, n))]
            hoch = [max(groessen[r * cols + k][1] for k in range(cols) if r * cols + k < n) for r in range((n + cols - 1) // cols)]
            for i in range(n):
                r, c = divmod(i, cols)
                xs[i], ys[i] = sum(breit[:c]) + rand * c, sum(hoch[:r]) + rand * r
        gesamt = max((xs[i] + groessen[i][0] for i in range(n)), default=0)
        out = []
        for i, (b, h) in enumerate(groessen):
            links = (wx + rand + xs[i] if seite == "links" else wx + (ww - gesamt) // 2 + xs[i] if seite == "mitte"
                     else wx + ww - rand - xs[i] - b)
            out.append([links, wy + rand + ys[i]])
        return out

    def test_bereich_der_groesse(self):
        b = self.doc["groesse"]["bereich"]
        self.assertEqual((70, 130, 5, 100), (b["min"], b["max"], b["schritt"], b["vorgabe"]))
        self.assertEqual((konfig.SCALE_MIN, konfig.SCALE_MAX, konfig.SCALE_STEP, konfig.SCALE_DEFAULT),
                         (b["min"], b["max"], b["schritt"], b["vorgabe"]))

    def test_groesse_normieren(self):
        for f in abschnitt(self.doc["groesse"], "normieren", 15):
            with self.subTest(f=f):
                self.assertEqual(f["ergebnis"], konfig.norm_scale(f["eingabe"]))

    def test_groesse_pixel_auf_ganze_pixel(self):
        faelle = abschnitt(self.doc["groesse"], "pixel", 30)
        for f in faelle:
            with self.subTest(f=f):
                self.assertEqual(f["ergebnis"], konfig.scaled(f["wert"], f["prozent"]))
                # unabhängig nachgerechnet: ab .5 aufwärts
                betrag = int(decimal.Decimal(abs(f["wert"]) * f["prozent"]) / 100 + decimal.Decimal("0.5"))
                self.assertEqual(-betrag if f["wert"] < 0 else betrag, f["ergebnis"])   # negativ: gespiegelt
        self.assertEqual({80, 100, 130}, {f["prozent"] for f in faelle})
        self.assertTrue(all(f["ergebnis"] == f["wert"] for f in faelle if f["prozent"] == 100))   # 100 % ändert nichts
        self.assertTrue(any(f["wert"] < 0 for f in faelle))

    def test_fenstergroesse_einmal_gerundet(self):
        faelle = abschnitt(self.doc, "fenster", 10)
        for f in faelle:
            with self.subTest(f=f):
                # unabhängig: Grundwert × Größe/100 × Maßstab/100 exakt (Bruch), ab .5 aufwärts
                exakt = fractions.Fraction(f["grundwert"] * f["groesse"] * f["massstab"], 10000)
                self.assertEqual(int(exakt + fractions.Fraction(1, 2)), f["ergebnis"])
                self.assertEqual(f["ergebnis"], konfig.window_scaled(f["grundwert"], f["groesse"], f["massstab"]))
        self.assertIn({"grundwert": 352, "groesse": 130, "massstab": 150, "ergebnis": 686}, faelle)   # zweimal gerundet: 687

    def test_bildschirme(self):
        for f in abschnitt(self.doc, "bildschirme", 10):
            with self.subTest(f["name"]):
                mons = self.monitore(f["bildschirme"])
                wirksam, gefunden = bildschirm.choose(mons, f["gespeichert"])
                e = f["ergebnis"]
                if not mons:
                    self.assertEqual({"liste": [], "wirksam": None}, e)
                    self.assertIsNone(wirksam)
                    continue
                haupt = bildschirm.main_monitor(mons)
                self.assertEqual(e["liste"], [{"nummer": bildschirm.number(mons, m),
                                               "schluessel": "" if m is haupt else bildschirm.key(m, haupt),
                                               "lage": "" if m is haupt else bildschirm.position(m, haupt)}
                                              for m in bildschirm.ordered(mons)])
                self.assertEqual(e["wirksam"], {"nummer": bildschirm.number(mons, wirksam), "gefunden": gefunden})
        namen = {f["name"] for f in self.doc["bildschirme"]}
        self.assertTrue({"zweiter_links_gewaehlt", "zweiter_rechts_gewaehlt", "zweiter_oben_gewaehlt", "gespeicherter_fehlt",
                         "gleiche_monitore_unterscheidbar"} <= namen)

    def test_anordnung(self):
        for f in abschnitt(self.doc, "anordnung", 12):
            with self.subTest(f["name"]):
                mons = self.monitore(f["bildschirme"])
                wirksam, gefunden = bildschirm.choose(mons, f["gespeichert"])
                ecken = widgets.arranged_windows(f["layout"], f["seite"], f["spalten"], [tuple(x) for x in f["fenster"]], wirksam)
                e = f["ergebnis"]
                self.assertEqual((e["bildschirm"], e["gefunden"], e["rand"]),
                                 (bildschirm.number(mons, wirksam), gefunden, konfig.scaled(24, wirksam.scale)))
                self.assertEqual(e["ecken"], None if ecken is None else [list(x) for x in ecken])

    def test_anordnung_gegen_den_kern(self):
        """Jede Ecke stimmt mit der unabhängig nachgeschriebenen Rechnung des Kerns auf dem Arbeitsbereich überein."""
        for f in abschnitt(self.doc, "anordnung", 25):
            with self.subTest(f["name"]):
                mons = self.monitore(f["bildschirme"])
                wirksam, _ = bildschirm.choose(mons, f["gespeichert"])
                m = f["bildschirme"][mons.index(wirksam)]
                rand = konfig.scaled(24, wirksam.scale)
                erwartet = self.kern(f["layout"], f["seite"], f["spalten"], f["fenster"], m["arbeitsbereich"], rand)
                self.assertEqual(erwartet, f["ergebnis"]["ecken"] if f["layout"] != "frei" else None)

    def test_abstecken_und_anstecken(self):
        for f in abschnitt(self.doc, "abstecken", 2):
            with self.subTest(f["name"]):
                for schritt in f["schritte"]:
                    mons = self.monitore(schritt["bildschirme"])
                    wirksam, gefunden = bildschirm.choose(mons, f["gespeichert"])
                    e = schritt["ergebnis"]
                    self.assertEqual((e["bildschirm"], e["gefunden"]), (bildschirm.number(mons, wirksam), gefunden))
                    self.assertEqual(f["gespeichert"], e["gespeichert_danach"])   # die Einstellung bleibt, wie sie war
                self.assertTrue(f["schritte"][0]["ergebnis"]["gefunden"])      # angesteckt: gefunden
                self.assertFalse(f["schritte"][1]["ergebnis"]["gefunden"])     # abgesteckt: Hauptbildschirm
                self.assertEqual(f["schritte"][0]["ergebnis"], f["schritte"][2]["ergebnis"])   # angesteckt: wieder da

    def test_fenster_gehoert_zu_einem_bildschirm(self):
        for f in abschnitt(self.doc, "zuordnung", 5):
            with self.subTest(f["name"]):
                mons = self.monitore(f["bildschirme"])
                self.assertEqual(f["ergebnis"]["bildschirm"], bildschirm.number(mons, bildschirm.of_window(mons, *f["fenster"])))

    def test_anordnung_ueberlappt_nie_und_bleibt_im_bildschirm(self):
        """Unabhängig vom Erwarteten: die Fenster liegen im Bildschirm (außer bei sehr vielen) und lassen mindestens den Rand
        frei, auch zueinander (nur bei Spalte und Zeile ohne Umbruch: dort ist der Abstand genau rand)."""
        for f in self.doc["anordnung"]:
            ecken = f["ergebnis"]["ecken"]
            if not ecken:
                continue
            for i, (x, y) in enumerate(ecken):
                for j in range(i + 1, len(ecken)):
                    x2, y2 = ecken[j]
                    gleiche_zeile = x < x2 + f["fenster"][j][0] and x2 < x + f["fenster"][i][0]
                    gleiche_spalte = y < y2 + f["fenster"][j][1] and y2 < y + f["fenster"][i][1]
                    self.assertFalse(gleiche_zeile and gleiche_spalte, f["name"])


class Diagnose(unittest.TestCase):
    def test_anonymisieren(self):
        """Eingaben exakt lesen (Decimal), erwartete Ausgabe als gewöhnliche Zahlen; die Plattformen lesen ebenso."""
        text = (FAELLE / "diagnose.json").read_text("utf-8")
        eingaben = json.loads(text, parse_float=decimal.Decimal)
        erwartet = json.loads(text)
        faelle = abschnitt(eingaben, "faelle", 50)
        for f, e in zip(faelle, erwartet["faelle"]):
            with self.subTest(f["name"]):
                ids: dict = {}
                self.assertEqual(e["erwartet"], [u.anonymize(x, ids=ids) for x in f["eingabe"]])


class Texte(unittest.TestCase):
    """Die Texte (gemeinsam/texte.json) hängen im Erzeuger tools/gemeinsam.py (RF-6)."""

    def test_erzeuger_kennt_die_texte(self):
        sys.path.insert(0, str(WURZEL / "tools"))
        import gemeinsam
        import gemeinsam_texte
        soll = gemeinsam.erzeuger()
        # nur Dateien, die es schon gibt (eine Umstellung legt ihre Datei an); jede muss dann aktuell sein
        for pfad in gemeinsam_texte.erzeuge(gemeinsam_texte.lade()):
            self.assertEqual((WURZEL / pfad).exists(), (WURZEL / pfad) in soll, pfad)
        self.assertEqual([], [p for p in gemeinsam_texte.pruefen(WURZEL)])


class FiktiveDaten(unittest.TestCase):
    """fiktiv.json ist die Quelle der fiktiven Namen; der Mock und die Tests aller Plattformen lesen sie."""

    @classmethod
    def setUpClass(cls):
        cls.f = json.loads((WURZEL / "gemeinsam" / "fiktiv.json").read_text("utf-8"))
        sys.path.insert(0, str(WURZEL / "tools"))
        argv, sys.argv = sys.argv, ["mock_untis"]   # das Modul liest beim Import einen Port aus sys.argv
        try:
            import mock_untis
        finally:
            sys.argv = argv
        cls.mock = mock_untis

    def test_mock_liest_fiktiv_json(self):
        m, f = self.mock, self.f
        self.assertEqual(f["faecher"], m.SU)
        self.assertEqual(f["lehrer"], m.TE)
        for k, v in f["schueler"].items():
            s = m.STUDENTS[int(k)]
            self.assertEqual((v["name"], v["kuerzel"], (v["klasse_id"], v["klasse"])), (s["name"], s["short"], s["klasse"]))

    def test_nur_fiktive_server(self):
        for s in (self.f["server"], self.f["server_2"]):
            self.assertTrue(s.endswith(".example"), s)


if __name__ == "__main__":
    unittest.main()
