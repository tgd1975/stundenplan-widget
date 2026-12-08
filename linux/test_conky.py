"""linux/conky.py: Ausgabe der Widgets, Vorlage und Farben der Conky-Datei.
Start: python3 -m unittest linux/test_conky.py
"""
import contextlib
import datetime as dt
import io
import os
import unittest
from unittest import mock

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (SERVER, sandbox)  # noqa: E402
import conky  # noqa: E402
import konfig  # noqa: E402
import stundenplan  # noqa: E402
import untis as u  # noqa: E402
import widgets  # noqa: E402


NOW = dt.datetime(2026, 11, 30, 9, 0)


def demo(max_errors=None, messages_error="", second_account=False):
    """Eltern-Zugang mit Max (Eintrag, offene Abwesenheit) und Mia (nichts); Mitteilungen wie im Android-Test."""
    max_ = u.ChildData(u.Child(1234, "Max Muster", 71, "8b"), errors=dict(max_errors or {}))
    max_.classreg = [u.ClassregItem("entry", 20261126, title="Hausübung vergessen", text="Mathe-HÜ fehlt",
                                    subject="Deutsch"),
                     u.ClassregItem("absence", 20261125, 800, 1310, title="Krankheit", status="offen", excused=False)]
    mia = u.ChildData(u.Child(1235, "Mia Muster", 52, "5a"))
    msgs = [u.Message(1, "news", 20261130, subject="Schulfrei", preview="Lehrerkonferenz"),
            u.Message(31, "message", 20261129, 1015, "Elternabend", "Schmidt", "Liebe Eltern", unread=True),
            u.Message(30, "message", 20261121, 800, "Wandertag", "Direktion", "Schuhe"),
            u.Message(20, "message", 20261001, 800, "Alt und gelesen", "Direktion"),
            u.Message(19, "message", 20260901, 800, "Alt, ungelesen", "Direktion", unread=True)]
    cfg = konfig.Config(accounts=[konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")])
    states = {"a1": u.AccountData([max_, mia], msgs, messagesError=messages_error)}
    if second_account:
        cfg.accounts.append(konfig.Account("a2", SERVER, "gym-musterstadt", "max"))
        states["a2"] = u.AccountData([], [], messagesError="Keine Berechtigung.")
    return cfg, states


class Sections(unittest.TestCase):
    """Klassenbucheinträge, Abwesenheiten und Mitteilungen als eigene Widgets; Bereiche des Sammel-Widgets."""

    def plain(self, widget, kid="alle", tabs=None, **kw):
        cfg, states = demo(**kw)
        return conky.render_plain(cfg, states, widget, kid, NOW, tabs).replace("\n", " ")   # Hinweise sind umbrochen

    def test_classreg_and_absences_separate(self):
        c = self.plain("classreg", "max")
        self.assertIn("Klassenbucheinträge", c); self.assertIn("Hausübung vergessen", c); self.assertIn("Deutsch", c)
        self.assertNotIn("Abwesend", c)
        a = self.plain("absences", "max")
        self.assertIn("Abwesenheiten", a); self.assertIn("Abwesend: Krankheit", a); self.assertIn("offen", a)
        self.assertIn("08:00–13:10", a); self.assertNotIn("Hausübung vergessen", a)
        cfg, states = demo()
        raw = conky.render(cfg, states, "absences", "max", NOW)
        self.assertIn("${color2}▍", raw)                  # nicht entschuldigt: rot
        self.assertIn("Keine Abwesenheiten in den letzten 30 Tagen.", self.plain("absences", "mia"))
        self.assertIn("Keine Klassenbucheinträge in den letzten 30 Tagen.", self.plain("classreg", "mia"))
        # Fehler nur im betroffenen Bereich
        err = {"absences": "Keine Berechtigung."}
        self.assertIn("⚠ Abwesenheiten: Keine Berechtigung.", self.plain("absences", "max", max_errors=err))
        self.assertNotIn("⚠", self.plain("classreg", "max", max_errors=err))

    def test_section_error_hint_then_red_line(self):
        """TD-54: Bereich mit Fehler – zuerst der Hinweis (Leertext), darunter die rote Zeile; im Sammelwidget je
        Abschnitt unter seinem Hinweis, nicht gesammelt am Ende."""
        err = {"homework": "Keine Berechtigung.", "exams": "Keine Berechtigung."}
        h = self.plain("homework", "max", max_errors=err)
        self.assertLess(h.index("Keine offenen Hausübungen."), h.index("⚠ Hausübungen: Keine Berechtigung."))
        a = self.plain("all", "max", max_errors=err)
        self.assertLess(a.index("Keine offenen Hausübungen."), a.index("⚠ Hausübungen: Keine Berechtigung."))
        self.assertLess(a.index("⚠ Hausübungen: Keine Berechtigung."), a.index("Tests"))     # vor der nächsten Überschrift
        self.assertLess(a.index("Keine Tests in den nächsten Wochen."), a.index("⚠ Tests: Keine Berechtigung."))
        self.assertLess(a.index("⚠ Tests: Keine Berechtigung."), a.index("Klassenbucheinträge"))
        # Mitteilungen im Sammelwidget: Fehler des Zugangs unter der Liste des Abschnitts, vor dem nächsten Abschnitt
        m = self.plain("all", "max", tabs=["messages", "absences"], messages_error="Keine Berechtigung.")
        self.assertLess(m.index("Abwesenheiten"), m.index("Mitteilungen"))
        self.assertTrue(m.index("⚠ Mitteilungen: Keine Berechtigung.") > m.index("Elternabend"))
        # Mitteilungen mit Einträgen: Zeile unter der Liste, nicht darüber
        w = self.plain("messages", messages_error="Keine Berechtigung.")
        self.assertLess(w.index("Wandertag"), w.index("⚠ Mitteilungen: Keine Berechtigung."))

    def test_account_errors_for_all_accounts(self):
        """TD-54: der Fuß zeigt die Fehler aller Zugänge, auch wenn das Widget ein Kind eines anderen zeigt."""
        cfg, states = demo(second_account=True)
        states["a2"].error = "Netzfehler"
        e = conky.render_plain(cfg, states, "homework", "max", NOW).replace("\n", " ")
        self.assertIn("⚠ max: Netzfehler", e)

    def test_classreg_not_offered_is_no_error(self):
        """-32601 bei getClassregEvents: ruhiger Hinweis statt ⚠ und ohne „keine Einträge“."""
        err = {"classreg": u.CLASSREG_NOT_OFFERED}
        for widget in ("classreg", "all"):
            c = self.plain(widget, "max", max_errors=err)
            self.assertIn(u.CLASSREG_NOT_OFFERED, c)
            self.assertNotIn("⚠", c)
            self.assertNotIn("Keine Klassenbucheinträge", c)

    def test_combined_chosen_tabs(self):
        self.assertEqual(["classreg", "absences", "messages"],
                         konfig.shown_tabs(["messages", "absences", "classreg", "quatsch"]))
        self.assertEqual(list(u.SECTIONS), konfig.shown_tabs([]))
        self.assertEqual(list(u.SECTIONS), konfig.shown_tabs(["quatsch"]))
        self.assertEqual(["classreg", "absences"], konfig.parse_tabs("abwesenheiten, klassenbuch"))
        s = self.plain("all", "max", tabs=["messages", "absences", "classreg"])
        self.assertLess(s.index("Klassenbucheinträge"), s.index("Abwesenheiten"))
        self.assertLess(s.index("Abwesenheiten"), s.index("Mitteilungen"))
        for gone in ("Stundenplan", "Hausübungen", "Tests"):
            self.assertNotIn(gone, s)
        self.assertIn("Elternabend", s); self.assertIn("Abwesend: Krankheit", s)
        full = self.plain("all", "max")                  # alte Konfiguration ohne Bereiche: alle
        for title in ("Stundenplan", "Hausübungen", "Tests", "Klassenbucheinträge", "Abwesenheiten", "Mitteilungen"):
            self.assertIn(title, full)
        e = self.plain("all", "max", tabs=["messages"], messages_error="Keine Berechtigung.")
        self.assertIn("⚠ Mitteilungen: Keine Berechtigung.", e)

    def test_list_cut_rule(self):
        """Sammelwidget als Liste: Stundenplan ganz, sonst höchstens 3 und „+ N weitere“ – dasselbe Beispiel in Kotlin,
        Swift und C#."""
        self.assertEqual((8, 0), u.list_cut("timetable", 8))
        self.assertEqual((3, 2), u.list_cut("homework", 5))
        self.assertEqual((3, 0), u.list_cut("exams", 3))
        self.assertEqual((2, 0), u.list_cut("classreg", 2))
        self.assertEqual((3, 1), u.list_cut("messages", 4))
        self.assertEqual((0, 0), u.list_cut("absences", 0))
        self.assertEqual("+ 2 weitere", u.more_text(2))

    def test_combined_list_cuts_with_more_line(self):
        s = self.plain("all", "max")                    # Mitteilungen: 4 Einträge, drei gezeigt
        self.assertIn("+ 1 weitere", s)
        self.assertEqual(1, s.count("weitere"))          # Max hat sonst höchstens drei Einträge je Bereich
        self.assertNotIn("Alt, ungelesen", s)
        self.assertIn("Alt, ungelesen", self.plain("messages"))   # eigenes Widget zeigt alles

    def test_combined_fixed_height_folds_headings(self):
        """Feste Höhe im Sammelwidget: Überschrift fällt mit ihrem letzten Eintrag weg, am Ende EINE Zeile
        „+ N weitere“, die auch die schon auf drei gekürzten Einträge zählt."""
        import re
        cfg, states = demo()

        def lines(height):
            txt = conky.render(cfg, states, "all", "max", NOW, rotate=10 ** 9, height=height)
            txt = re.sub(r"\$\{[^}]*\}", "", txt)
            return [ln for ln in txt.splitlines() if ln.strip()]
        voll = lines(0)
        self.assertIn("+ 1 weitere", voll)               # Mitteilungen: 4 Einträge, drei gezeigt
        z = lines(330)                                   # nur der erste Eintrag der Klassenbucheinträge passt
        self.assertEqual(1, sum("weitere" in ln for ln in z))
        self.assertEqual("+ 5 weitere", z[-1])           # 4 weggelassen + 1 schon gekürzt, am Ende
        self.assertIn("Klassenbucheinträge", z)
        self.assertNotIn("Abwesenheiten", z); self.assertNotIn("Mitteilungen", z)   # Überschriften fallen mit weg
        self.assertIn("Hausübung vergessen", " ".join(z))
        self.assertNotIn("Krankheit", " ".join(z))
        k = lines(250)                                   # kein Eintrag passt: auch Klassenbuch ohne Überschrift
        self.assertEqual("+ 6 weitere", k[-1])
        self.assertNotIn("Klassenbucheinträge", k)
        self.assertIn("Hausübungen", k)                  # Bereich ohne Einträge behält Überschrift und Hinweis

    def test_messages_widget(self):
        cfg, states = demo()
        s = conky.render_plain(cfg, states, "messages", "alle", NOW)
        titles = ["Schulfrei", "Elternabend", "Wandertag", "Alt, ungelesen"]
        self.assertEqual(sorted(titles, key=s.index), titles)
        self.assertNotIn("Alt und gelesen", s)
        self.assertIn("★ Schulfrei", s); self.assertIn("✉ Elternabend", s)
        self.assertNotIn("Max", s)                       # alle zusammen: keine Kinderzeile, kein Wechsel
        self.assertNotIn("1/2", s)
        raw = conky.render(cfg, states, "messages", "alle", NOW)
        line = {t: next(ln for ln in raw.splitlines() if t in ln) for t in titles}
        self.assertIn("${color4}▍", line["Schulfrei"]); self.assertIn("${color4}▍", line["Elternabend"])
        self.assertNotIn("▍", line["Wandertag"])         # gelesen: ohne Balken, Symbol grau
        self.assertIn("${color1}✉", line["Wandertag"])
        self.assertIn("gestern", line["Elternabend"]); self.assertIn("Schmidt", line["Elternabend"])
        self.assertIn("Mia", conky.render_plain(cfg, states, "messages", "mia", NOW))
        e = self.plain("messages", messages_error="Keine Berechtigung.")
        self.assertIn("⚠ Mitteilungen: Keine Berechtigung.", e)
        cfg, states = demo(second_account=True)
        states["a1"].messages = []
        e = conky.render_plain(cfg, states, "messages", "alle", NOW).replace("\n", " ")
        self.assertIn("⚠ Mitteilungen: max: Keine Berechtigung.", e)
        self.assertIn("Keine Mitteilungen", e)          # Hinweis, darunter die rote Zeile (TD-54)
        self.assertLess(e.index("Keine Mitteilungen"), e.index("⚠ Mitteilungen"))
        states["a2"].error = "Netzfehler"                # Zugang mit allgemeinem Fehler zählt nicht
        e = conky.render_plain(cfg, states, "messages", "alle", NOW).replace("\n", " ")
        self.assertNotIn("⚠ Mitteilungen", e); self.assertIn("Keine Mitteilungen in den letzten 30 Tagen.", e)
        self.assertIn("⚠ max: Netzfehler", e)

    def test_sammel_tabs_in_conky_file(self):
        with sandbox():
            with mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""}):
                cfg = konfig.Config()
                w = widgets.add_widget(cfg, "sammel", tabs=["messages", "classreg"])
                self.assertIn("--bereiche classreg,messages --name", w.file.read_text())
                self.assertEqual(["classreg", "messages"], widgets.read_conkyrc(w.name, w.file).tabs)
                self.assertEqual(["classreg", "messages"], konfig.load_config().widgets[0].tabs)
                widgets.update_widget(cfg, w, tabs=[])
                self.assertNotIn("--bereiche", w.file.read_text())
                t = widgets.add_widget(cfg, "tests", tabs=["classreg"])   # nur beim Sammel-Widget
                self.assertNotIn("--bereiche", t.file.read_text())
                with contextlib.redirect_stdout(io.StringIO()):
                    stundenplan.main(["add-widget", "sammel", "--bereiche", "abwesenheiten,mitteilungen", "--name", "s2"])
                self.assertEqual(["absences", "messages"],
                                 next(x for x in konfig.load_config().widgets if x.name == "s2").tabs)


class Farben(unittest.TestCase):
    """Farbvorlagen und Jahreszeiten in der Conky-Datei."""

    def test_color_theme_in_conky_file(self):
        w = konfig.Widget("uebersicht")
        with mock.patch.object(konfig, "load_config", return_value=konfig.Config(theme="ozean")):
            self.assertIn("own_window_colour = '0A2231'", conky.conky_text(w))
            self.assertIn("color4 = '4FD8E8'", conky.conky_text(w))
            w.theme = "hell"
            self.assertIn("own_window_colour = 'ECFAFC'", conky.conky_text(w))
        with mock.patch.object(konfig, "load_config", return_value=konfig.Config(theme="goth")):   # auch "hell" bleibt schwarz
            self.assertIn("own_window_colour = '000000'", conky.conky_text(w))
            self.assertIn("default_color = 'EAEDF3'", conky.conky_text(w))

    def test_season_in_conky_file(self):
        w = konfig.Widget("uebersicht")
        with mock.patch.object(konfig, "load_config", return_value=konfig.Config(theme="saisonal")):
            for day, bg, accent in (("2027-01-18", "122637", "DDF4FF"), ("2027-07-05", "2A2406", "FFDA45")):
                with mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": f"{day} 09:55"}):
                    self.assertIn(f"own_window_colour = '{bg}'", conky.conky_text(w))
                    self.assertIn(f"color4 = '{accent}'", conky.conky_text(w))


class Vorlage(unittest.TestCase):
    """Die Conky-Datei: Takt, Mindesthöhe, Anpassung älterer Dateien (RFB-19, RFB-21)."""

    def test_lauf_im_takt_des_wechsels(self):
        """RFB-19: bei 60 s Takt und rotate 20 sprang der Index je Lauf um drei – bei drei Kindern immer dasselbe Kind."""
        for rotate, takt in ((20, 20), (45, 45), (90, 60), (1, 5), (0, 5)):   # nie unter 5 s, nie über 60 s
            with self.subTest(rotate), mock.patch.object(konfig, "load_config", return_value=konfig.Config()):
                text = conky.conky_text(konfig.Widget("w", widget="stundenplan", rotate=rotate))
            self.assertIn(f"${{texeci {takt} python3 ", text)
            self.assertIn(f" conky -w stundenplan --rotate {rotate} ", text)

    def test_widgets_ohne_wechsel_bleiben_bei_60_sekunden(self):
        """Übersicht und Mitteilungen zeigen alles zusammen, ein bestimmtes Kind wechselt nie: kein Grund für 20 s."""
        for art, kind in (("uebersicht", "alle"), ("mitteilungen", "alle"), ("stundenplan", "Mia"), ("tests", "Mia")):
            with self.subTest(art=art, kind=kind):
                self.assertEqual(60, conky.refresh_interval(konfig.Widget("w", widget=art, kind=kind, rotate=20)))
        for art in ("stundenplan", "hausuebungen", "tests", "klassenbuch", "abwesenheiten", "sammel"):
            self.assertEqual(20, conky.refresh_interval(konfig.Widget("w", widget=art, kind="alle", rotate=20)), art)

    def test_wechsel_und_lauf_stimmen_ueberein(self):
        """Der Lauf zeigt zu jedem Takt das nächste Kind: bei drei und bei sechs Kindern kommen alle dran."""
        for kinder in (3, 6):
            laeufe = [int(sekunde // conky.refresh_interval(konfig.Widget("w", widget="tests", rotate=20))) % kinder
                      for sekunde in range(0, 20 * 2 * kinder, 20)]   # int(time.time() // max(5, rotate)) % kinder wie render
            self.assertEqual(set(range(kinder)), set(laeufe))

    def test_mindesthoehe_ohne_rand_und_rahmen(self):
        """RFB-21: von der Fensterhöhe geht WINDOW_EXTRA_H ab (nicht die Breite WINDOW_EXTRA_W)."""
        with mock.patch.object(konfig, "load_config", return_value=konfig.Config()):
            fest = conky.conky_text(konfig.Widget("w", height=300))
            frei = conky.conky_text(konfig.Widget("w", height=0))
        self.assertIn(f"    minimum_height = {300 - conky.WINDOW_EXTRA_H},\n", fest)
        self.assertIn("    minimum_height = 0,\n", frei)
        self.assertNotEqual(conky.WINDOW_EXTRA_H, conky.WINDOW_EXTRA_W)   # sonst wäre die Prüfung oben leer

    def test_interval_aelterer_datei_wird_angepasst(self):
        with sandbox() as d:
            f = d / "w.conkyrc"
            neu = "${texeci 20 python3 '/x/stundenplan.py' conky -w tests --rotate 20 --font 'DejaVu Sans' --width 320 --name w}\n"
            f.write_text("a\n" + neu.replace("texeci 20", "texeci 60"))
            self.assertTrue(conky.adopt_interval(f, 20))
            self.assertEqual("a\n" + neu, f.read_text())
            self.assertFalse(conky.adopt_interval(f, 20))                   # schon im Takt
            f.write_text(neu.replace("texeci 20", "texeci 45"))
            self.assertFalse(conky.adopt_interval(f, 20))                   # von Hand gesetzt: bleibt
            f.write_text(neu.replace("texeci 20", "texeci 60"))
            self.assertFalse(conky.adopt_interval(f, 60))                   # ohne Wechsel: 60 bleibt
            self.assertIn("texeci 60 ", f.read_text())

    def test_mindesthoehe_aelterer_datei_wird_angepasst(self):
        with sandbox() as d:
            f = d / "w.conkyrc"
            f.write_text(f"    minimum_height = {300 - conky.WINDOW_EXTRA_W},\n")
            self.assertTrue(conky.adopt_min_height(f, 300))
            self.assertEqual(f"    minimum_height = {300 - conky.WINDOW_EXTRA_H},\n", f.read_text())
            self.assertFalse(conky.adopt_min_height(f, 300))                # schon neu
            f.write_text("    minimum_height = 123,\n")
            self.assertFalse(conky.adopt_min_height(f, 300))                # von Hand gesetzt: bleibt
            self.assertFalse(conky.adopt_min_height(f, 0))                  # Höhe nach Inhalt: keine feste Mindesthöhe


class Terminalausgabe(unittest.TestCase):
    """stundenplan.py show: Spalten kleben nicht zusammen (RFB-21: „1–208:00Mathematik“)."""

    def test_stunde_zeit_und_fach_getrennt(self):
        tt = [u.Lesson(20261130, 800, 845, "G", "Geschichte", periodFrom="1", periodTo="1", room="105"),
              u.Lesson(20261130, 845, 930, "Ph", "Physik", periodFrom="2", periodTo="3", room="PH2")]
        kid = u.ChildData(u.Child(1234, "Max Muster", 71, "8b"), tt)
        cfg = konfig.Config(accounts=[konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")])
        text = conky.render_plain(cfg, {"a1": u.AccountData([kid], [])}, "timetable", "alle", NOW)
        zeilen = [ln.lstrip(" ▌") for ln in text.splitlines()]
        self.assertTrue(any(ln.startswith("1   08:00   Geschichte") for ln in zeilen), zeilen)
        self.assertTrue(any(ln.startswith("2–3   08:45   Physik") for ln in zeilen), zeilen)
        self.assertNotRegex(text, r"\d{2}:\d{2}[A-Za-zÄÖÜ]")   # Uhrzeit und Fach nie ohne Abstand

