"""linux/conky.py: Ausgabe der Widgets, Vorlage und Farben der Conky-Datei.
Start: python3 -m unittest linux/test_conky.py
"""
import contextlib
import datetime as dt
import io
import json
import os
import re
import unittest
from pathlib import Path
from unittest import mock

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (SERVER, sandbox)  # noqa: E402
import conky  # noqa: E402
import konfig  # noqa: E402
import stundenplan  # noqa: E402
import untis as u  # noqa: E402
import widgets  # noqa: E402


NOW = dt.datetime(2026, 11, 30, 9, 0)


def bar(color):
    """Statusbalken in dieser Farbe (`${color2}` …) so, wie Out.bar ihn schreibt (ohne voffset)."""
    return f"{color}${{execbar {conky.LINE_H - 1},{conky.BAR_W - 1} echo 100}}"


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

    def plain(self, widget, kid="alle", sections=None, **kw):
        cfg, states = demo(**kw)
        return conky.render_plain(cfg, states, widget, kid, NOW, sections).replace("\n", " ")   # Hinweise sind umbrochen

    def test_classreg_and_absences_separate(self):
        c = self.plain("classreg", "max")
        self.assertIn("Klassenbucheinträge", c); self.assertIn("Hausübung vergessen", c); self.assertIn("Deutsch", c)
        self.assertNotIn("Abwesend", c)
        a = self.plain("absences", "max")
        self.assertIn("Abwesenheiten", a); self.assertIn("Abwesend: Krankheit", a); self.assertIn("offen", a)
        self.assertIn("08:00–13:10", a); self.assertNotIn("Hausübung vergessen", a)
        cfg, states = demo()
        raw = conky.render(cfg, states, "absences", "max", NOW)
        self.assertIn(bar("${color2}"), raw)              # nicht entschuldigt: rot
        self.assertIn("Keine aktuellen Abwesenheiten.", self.plain("absences", "mia"))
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
        m = self.plain("all", "max", sections=["messages", "absences"], messages_error="Keine Berechtigung.")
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

    def test_timetable_without_lessons_with_error_is_only_the_red_line(self):
        """A8: Stundenplan ohne Stunden mit Fehler = nur die rote Zeile, kein „Keine Stunden“ daneben."""
        cfg, states = demo(max_errors={"timetable": "Keine Berechtigung."})
        for widget in ("timetable", "all"):
            c = conky.render_plain(cfg, states, widget, "max", NOW).replace("\n", " ")
            self.assertIn("⚠ Stundenplan: Keine Berechtigung.", c)
            self.assertNotIn("Keine Stunden", c)
        cfg, states = demo()
        self.assertIn("Keine Stunden", conky.render_plain(cfg, states, "timetable", "max", NOW).replace("\n", " "))

    def test_error_line_of_a_cut_section_moves_to_the_footer(self):
        """A5: eine Fehlerzeile fällt nie weg. Fällt ein Abschnitt bei fester Höhe samt Überschrift weg, steht seine
        Fehlerzeile am Ende bei den Fehlern der Zugänge – nicht ohne Überschrift mitten im Widget."""
        import re
        cfg, states = demo(max_errors={"absences": "Keine Berechtigung."})
        states["a1"].error = "Netzfehler"

        def lines(height):
            txt = conky.render(cfg, states, "all", "max", NOW, rotate=10 ** 9, height=height)
            return [ln for ln in re.sub(r"\$\{[^}]*\}", "", txt).splitlines() if ln.strip()]
        voll = lines(0)
        self.assertLess(voll.index("Abwesenheiten"), voll.index("⚠ Abwesenheiten: Keine Berechtigung."))   # ohne Kürzung am Abschnitt
        z = lines(330)
        self.assertNotIn("Abwesenheiten", z)                                  # Überschrift fiel weg
        fehler = [ln for ln in z if "Keine Berechtigung" in ln]
        self.assertEqual(["⚠ Abwesenheiten: Keine Berechtigung."], fehler)    # die Zeile blieb
        self.assertEqual(1, sum("Netzfehler" in ln for ln in z))
        self.assertLess(z.index(fehler[0]), next(i for i, ln in enumerate(z) if "Netzfehler" in ln))
        self.assertLess(max(i for i, ln in enumerate(z) if "Hausübung vergessen" in ln), z.index(fehler[0]))

    def test_classreg_not_offered_is_no_error(self):
        """-32601 bei getClassregEvents: ruhiger Hinweis statt ⚠ und ohne „keine Einträge“."""
        err = {"classreg": u.CLASSREG_NOT_OFFERED}
        for widget in ("classreg", "all"):
            c = self.plain(widget, "max", max_errors=err)
            self.assertIn(u.CLASSREG_NOT_OFFERED, c)
            self.assertNotIn("⚠", c)
            self.assertNotIn("Keine Klassenbucheinträge", c)

    def test_combined_chosen_sections(self):
        self.assertEqual(["classreg", "absences", "messages"],
                         konfig.shown_sections(["messages", "absences", "classreg", "quatsch"]))
        self.assertEqual(list(u.SECTIONS), konfig.shown_sections([]))
        self.assertEqual(list(u.SECTIONS), konfig.shown_sections(["quatsch"]))
        self.assertEqual(["classreg", "absences"], konfig.parse_sections("abwesenheiten, klassenbuch"))
        s = self.plain("all", "max", sections=["messages", "absences", "classreg"])
        self.assertLess(s.index("Klassenbucheinträge"), s.index("Abwesenheiten"))
        self.assertLess(s.index("Abwesenheiten"), s.index("Mitteilungen"))
        for gone in ("Stundenplan", "Hausübungen", "Tests"):
            self.assertNotIn(gone, s)
        self.assertIn("Elternabend", s); self.assertIn("Abwesend: Krankheit", s)
        full = self.plain("all", "max")                  # alte Konfiguration ohne Bereiche: alle
        for title in ("Stundenplan", "Hausübungen", "Tests", "Klassenbucheinträge", "Abwesenheiten", "Mitteilungen"):
            self.assertIn(title, full)
        e = self.plain("all", "max", sections=["messages"], messages_error="Keine Berechtigung.")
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

    def test_fixed_height_keeps_stand_visible(self):
        """Bei fester Höhe bleiben FIT_RESERVE px unter der letzten Zeile frei (gemessen: Conky setzt die Zeilen bis zu 11 px
        höher als line_height rechnet, „Stand“ stand sonst im unteren Rand und wurde angeschnitten): lieber ein Eintrag
        weniger und „+ N weitere“."""
        cfg, states = demo()
        states["a1"].fetchedAt = NOW.timestamp()
        for height in range(240, 700, 7):
            with self.subTest(height=height):
                txt = conky.render(cfg, states, "all", "max", NOW, rotate=10 ** 9, height=height)
                zeilen = txt.split("\n")
                self.assertIn("Stand 09:00", txt)
                if "weitere" in txt:   # gekürzt: mit Reserve unter dem Limit; ausgenommen, wenn nichts mehr zu kürzen ist
                    voll = conky.text_height(zeilen) <= height - conky.WINDOW_EXTRA_H - 11   # 11 px: größte gemessene Abweichung
                    self.assertTrue(voll or "Abwesenheiten" not in txt, conky.text_height(zeilen))

    def test_stand_gestern_in_allen_widgets(self):
        """Eine Regel für alle Widgets (`stand_text`): Abruf von gestern heißt „Stand gestern 16:30“, nicht „Stand 29.11. …“."""
        cfg, states = demo()
        for st in states.values():
            st.fetchedAt = (NOW - dt.timedelta(days=1)).replace(hour=16, minute=30).timestamp()
        for widget in ("all", "timetable", "messages", "homework", "next"):
            with self.subTest(widget=widget):
                txt = conky.render(cfg, states, widget, "max", NOW, rotate=10 ** 9)
                self.assertIn("Stand gestern 16:30", txt)
                self.assertNotIn("Stand 29.11.", txt)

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
        self.assertIn(bar("${color4}"), line["Schulfrei"]); self.assertIn(bar("${color4}"), line["Elternabend"])
        self.assertNotIn("execbar", line["Wandertag"])   # gelesen: ohne Balken, Symbol grau
        self.assertIn("${color1}✉", line["Wandertag"])
        self.assertIn("gestern", line["Elternabend"]); self.assertIn("Schmidt", line["Elternabend"])
        self.assertIn("Mia", conky.render_plain(cfg, states, "messages", "mia", NOW))
        e = self.plain("messages", messages_error="Keine Berechtigung.")
        self.assertIn("⚠ Mitteilungen: Keine Berechtigung.", e)
        cfg, states = demo(second_account=True)
        states["a1"].messages = []
        e = conky.render_plain(cfg, states, "messages", "alle", NOW).replace("\n", " ")
        self.assertIn("⚠ Mitteilungen: max: Keine Berechtigung.", e)
        self.assertIn("Keine neuen Mitteilungen", e)          # Hinweis, darunter die rote Zeile (TD-54)
        self.assertLess(e.index("Keine neuen Mitteilungen"), e.index("⚠ Mitteilungen"))
        states["a2"].error = "Netzfehler"                # Zugang mit allgemeinem Fehler zählt nicht
        e = conky.render_plain(cfg, states, "messages", "alle", NOW).replace("\n", " ")
        self.assertNotIn("⚠ Mitteilungen", e); self.assertIn("Keine neuen Mitteilungen.", e)
        self.assertIn("⚠ max: Netzfehler", e)

    def test_sammel_sections_in_conky_file(self):
        with sandbox():
            with mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""}):
                cfg = konfig.Config()
                w = widgets.add_widget(cfg, "sammel", sections=["messages", "classreg"])
                self.assertIn("--bereiche classreg,messages --kompakt\n", w.file.read_text())
                self.assertEqual(["classreg", "messages"], widgets.read_conkyrc(w.name, w.file).sections)
                self.assertEqual(["classreg", "messages"], konfig.load_config().widgets[0].sections)
                widgets.update_widget(cfg, w, sections=[])
                self.assertNotIn("--bereiche", w.file.read_text())
                t = widgets.add_widget(cfg, "tests", sections=["classreg"])   # nur beim Sammel-Widget
                self.assertNotIn("--bereiche", t.file.read_text())
                with contextlib.redirect_stdout(io.StringIO()):
                    stundenplan.main(["add-widget", "sammel", "--bereiche", "abwesenheiten,mitteilungen", "--name", "s2"])
                self.assertEqual(["absences", "messages"],
                                 next(x for x in konfig.load_config().widgets if x.name == "s2").sections)


class Ausblenden(unittest.TestCase):
    """„Entschuldigte ausblenden“ (Vorgabe 7 Tage) und „Gelesene ausblenden“ (Vorgabe 14 Tage), je Widget; 0 = nie."""

    def daten(self):
        cfg, states = demo()
        states["a1"].children[0].classreg = [    # NOW ist der 30.11.
            u.ClassregItem("absence", 20261124, title="Zahnarzt", status="entschuldigt", excused=True),    # 6 Tage
            u.ClassregItem("absence", 20261122, title="Feier", status="entschuldigt", excused=True),  # 8 Tage
            u.ClassregItem("absence", 20261110, title="Krankheit", status="offen", excused=False),         # 20 Tage
            u.ClassregItem("late", 20261109, title="Bus", status="", excused=None)]
        states["a1"].messages = [u.Message(1, "message", 20261117, 800, "Wandertag", "Direktion"),         # 13 Tage
                                 u.Message(2, "message", 20261115, 800, "Schulfest", "Direktion"),         # 15 Tage
                                 u.Message(3, "message", 20261001, 800, "Alt, ungelesen", unread=True)]
        return cfg, states

    def text(self, widget, daten=None, **kw):
        cfg, states = daten or self.daten()
        return conky.render_plain(cfg, states, widget, "max", NOW, **kw).replace("\n", " ")

    def test_abwesenheiten(self):
        vorgabe = self.text("absences")
        self.assertIn("Zahnarzt", vorgabe); self.assertNotIn("Feier", vorgabe)
        self.assertIn("Krankheit", vorgabe); self.assertIn("Bus", vorgabe)      # offen und ohne Angabe bleiben
        self.assertIn("Feier", self.text("absences", hide_excused=14))
        self.assertIn("Feier", self.text("absences", hide_excused=0))
        self.assertNotIn("Zahnarzt", self.text("absences", hide_excused=3))

    def test_mitteilungen(self):
        vorgabe = self.text("messages")
        self.assertIn("Wandertag", vorgabe); self.assertNotIn("Schulfest", vorgabe); self.assertIn("Alt, ungelesen", vorgabe)
        self.assertNotIn("Wandertag", self.text("messages", hide_read=7))
        self.assertIn("Schulfest", self.text("messages", hide_read=0))

    def test_sammelwidget_beide(self):
        bereiche = ["absences", "messages"]
        vorgabe = self.text("all", sections=bereiche)
        self.assertNotIn("Feier", vorgabe); self.assertNotIn("Schulfest", vorgabe)
        nie = self.text("all", sections=bereiche, hide_excused=0, hide_read=0)
        self.assertIn("Feier", nie); self.assertIn("Schulfest", nie)

    def test_leertext(self):
        cfg, states = self.daten()
        states["a1"].children[0].classreg = []
        states["a1"].messages = []
        for widget, kw, kurz, lang in (
                ("absences", "hide_excused", "Keine aktuellen Abwesenheiten.", "Keine Abwesenheiten in den letzten 30 Tagen."),
                ("messages", "hide_read", "Keine neuen Mitteilungen.", "Keine Mitteilungen in den letzten 30 Tagen.")):
            an = self.text(widget, (cfg, states))
            self.assertIn(kurz, an); self.assertNotIn("30 Tagen", an)
            self.assertIn(lang, self.text(widget, (cfg, states), **{kw: 0}))
            sammel = self.text("all", (cfg, states), sections=[widget])
            self.assertIn(kurz, sammel)

    def test_gespeichert_und_beim_zeichnen_gelesen(self):
        with sandbox():
            with mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""}):
                cfg = konfig.Config()
                a = widgets.add_widget(cfg, "abwesenheiten")
                self.assertEqual((7, 14), (a.hideExcused, a.hideRead))
                datei = a.file.read_text()
                widgets.update_widget(cfg, a, hideExcused=0)
                self.assertEqual(0, konfig.load_config().widgets[0].hideExcused)
                # nicht in der Conky-Datei: Conky schneidet lange Befehle in ${texeci} ab
                self.assertEqual(datei, a.file.read_text())
                with contextlib.redirect_stdout(io.StringIO()):
                    stundenplan.main(["add-widget", "sammel", "--entschuldigte-ausblenden", "14", "--gelesene-ausblenden", "0",
                                      "--name", "s9"])
                x = next(x for x in konfig.load_config().widgets if x.name == "s9")
                self.assertEqual((14, 0), (x.hideExcused, x.hideRead))
                self.assertNotIn("--entschuldigte", x.file.read_text())
                with mock.patch.object(conky, "render", return_value="") as render:
                    self.assertTrue(widgets.render_widget_file(x.file))   # der Befehl aus der Datei, die Werte aus den Einstellungen
                    self.assertEqual((14, 0), (render.call_args.kwargs["hide_excused"], render.call_args.kwargs["hide_read"]))
                    self.assertTrue(widgets.render_widget_file(a.file))
                    self.assertEqual((0, 14), (render.call_args.kwargs["hide_excused"], render.call_args.kwargs["hide_read"]))
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                    stundenplan.main(["add-widget", "sammel", "--gelesene-ausblenden", "5"])

    def test_aenderung_zeichnet_sofort_neu(self):
        """„… ausblenden“ ändert die Conky-Datei nicht: der Inhalt muss trotzdem bei jeder Anordnung sofort neu sein."""
        with sandbox():
            with mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""}):
                for layout in ("frei", "spalte", "zeile", "block"):
                    with self.subTest(layout):
                        cfg = konfig.Config(layout=layout)
                        a = widgets.add_widget(cfg, "abwesenheiten", name=f"a-{layout}")
                        anzeige = konfig.output_file(a.name)
                        konfig.write_private(anzeige, "alt")
                        widgets.update_widget(cfg, a, hideExcused=0)
                        self.assertNotEqual("alt", anzeige.read_text())

    def test_alte_einstellungen_bekommen_die_vorgabe(self):
        def lesen(**felder):
            w = konfig.config_from_dict({"widgets": [{"name": "x", "widget": "sammel", **felder}]}).widgets[0]
            return w.hideExcused, w.hideRead
        self.assertEqual((7, 14), lesen())                                  # Einstellung fehlt
        self.assertEqual((0, 3), lesen(hideExcused=0, hideRead=3))
        self.assertEqual((7, 14), lesen(hideExcused=5, hideRead="nie"))      # steht nicht zur Wahl: Vorgabe
        self.assertEqual((7, 14), lesen(hideExcused=False, hideRead=None))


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
            self.assertIn("default_color = 'ECEEF8'", conky.conky_text(w))

    def test_season_in_conky_file(self):
        w = konfig.Widget("uebersicht")
        with mock.patch.object(konfig, "load_config", return_value=konfig.Config(theme="saisonal")):
            for day, bg, accent in (("2027-01-18", "122637", "DDF4FF"), ("2027-07-05", "2A2406", "FFDA45")):
                with mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": f"{day} 09:55"}):
                    self.assertIn(f"own_window_colour = '{bg}'", conky.conky_text(w))
                    self.assertIn(f"color4 = '{accent}'", conky.conky_text(w))


TOKENS = json.loads((Path(__file__).resolve().parent.parent / "docs/gestaltung/tokens.json").read_text("utf-8"))
TOKEN = {t["name"]: t["value"] for t in TOKENS["color"]["tokens"]}
HEUTE = dt.datetime(2026, 12, 7, 10, 20)   # Montag; die dritte Stunde läuft


def tagesplan():
    """Ein Tag mit allen Zuständen: vergangen, Entfall, Vertretung, laufend mit Raumänderung, Prüfung, kommend."""
    def l(von, bis, fach, nr, **kw):
        return u.Lesson(20261207, von, bis, fach, fach, teacher="Ber", room="201", periodFrom=nr, **kw)
    lessons = [l(745, 830, "D", "1"), l(830, 915, "M", "2", code="cancelled"),
               l(915, 1000, "E", "3", teacherChanged=True, teacherOrg="Kra"),
               l(1000, 1045, "GWK", "4", roomChanged=True, roomOrg="302"), l(1045, 1130, "Ph", "5", lsType="ex"),
               l(1130, 1215, "Bio", "6")]
    cfg = konfig.Config(accounts=[konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")])
    return cfg, {"a1": u.AccountData([u.ChildData(u.Child(1234, "Max Muster", 71, "8b"), lessons)], [])}


class Gestaltung(unittest.TestCase):
    """docs/gestaltung/README.md in Conky: Farben aus tokens.json, laufende Stunde auf `now`, Statusbalken 4 px, Pill in
    `on-status` (TD-18). Wert für Wert gegen tokens.json, wie windows/tests/Anzeige.cs."""

    # Namen der Conky-Vorlage → Token
    NAMEN = {"bg": "bg", "fg": "ink", "muted": "muted", "faded": "faded", "line": "line", "blue": "accent", "now": "now",
             "red": "cancel", "orange": "change", "purple": "exam", "on_status": "on-status"}

    def test_themes_follow_tokens(self):
        for theme, mode in ((konfig.THEME_DUNKEL, "dark"), (konfig.THEME_HELL, "light")):
            self.assertEqual(sorted(self.NAMEN), sorted(conky.THEMES[theme]))
            for name, token in self.NAMEN.items():
                self.assertEqual(TOKEN[token][mode].lstrip("#").upper(), conky.THEMES[theme][name], (theme, name))

    def test_template_uses_every_color_once(self):
        with mock.patch.object(konfig, "load_config", return_value=konfig.Config()):
            text = conky.conky_text(konfig.Widget("w"))
        dunkel = conky.THEMES[konfig.THEME_DUNKEL]
        self.assertIn(f"own_window_colour = '{dunkel['bg']}'", text)
        self.assertIn(f"default_color = '{dunkel['fg']}'", text)
        for i, name in enumerate(("muted", "red", "orange", "blue", "purple", "faded", "now", "line", "on_status"), 1):
            self.assertIn(f"color{i} = '{dunkel[name]}'", text, name)

    def test_hell_themes_have_their_own_status_colors(self):
        self.assertNotEqual(conky.THEMES[konfig.THEME_DUNKEL]["red"], conky.THEMES[konfig.THEME_HELL]["red"])
        with mock.patch.object(konfig, "load_config", return_value=konfig.Config()):
            self.assertIn("color2 = 'C42A22'", conky.conky_text(konfig.Widget("w", theme=konfig.THEME_HELL)))

    def test_running_lesson_color_per_design(self):
        """color7 ist die laufende Stunde: die des Designs, wo tokens.json eine nennt, sonst die des Grunddesigns."""
        for design, hell, now in (("ozean", False, "133A49"), ("ozean", True, "D4ECEF"), ("winter", False, "283D4D"),
                                  ("standard", False, "403A1A"), ("standard", True, "FFF2A8"), ("goth", True, "1C1D1F")):
            with self.subTest(design=design, hell=hell), mock.patch.object(konfig, "load_config", return_value=konfig.Config(theme=design)), \
                    mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": "2027-01-18 09:55"}):
                w = konfig.Widget("w", theme=konfig.THEME_HELL if hell else konfig.THEME_DUNKEL)
                self.assertIn(f"color7 = '{now}'", conky.conky_text(w))

    def test_running_lesson_has_background_and_accent_time(self):
        cfg, states = tagesplan()
        raw = conky.render(cfg, states, "timetable", "alle", HEUTE)
        zeilen = raw.splitlines()
        laufend = [ln for ln in zeilen if "${color7}${hr " in ln]
        self.assertEqual(1, len(laufend))
        self.assertIn("GWK", laufend[0])
        self.assertIn(f"${{hr {conky.BAR_H + 4}}}", laufend[0])   # beide Zeilen und etwas Luft
        self.assertIn("${color4}10:00", laufend[0])               # Uhrzeit in accent
        nachher = conky.render(cfg, states, "timetable", "alle", HEUTE.replace(hour=11, minute=40))
        self.assertEqual(1, nachher.count("${color7}${hr "))      # eine andere Stunde läuft
        self.assertNotIn("${color7}", conky.render(cfg, states, "timetable", "alle", HEUTE.replace(hour=18)))

    def test_status_bar_is_four_wide_and_never_taller_than_a_line(self):
        """Zwei Zeilen zu je 17 px ergeben 34 px. Ein `execbar`, der höher als eine Zeile wäre, vergrößert die Zeile."""
        cfg, states = tagesplan()
        raw = "\n".join(conky.render(cfg, states, w, "alle", HEUTE, sections=None) for w in ("timetable", "all"))
        balken = re.findall(r"\$\{execbar (\d+),(\d+) echo 100\}", raw)
        self.assertTrue(balken)
        for h, w in balken:
            self.assertLess(int(h), conky.LINE_H)
        status = [(h, w) for h, w in balken if int(w) == conky.BAR_W - 1]
        self.assertTrue(status)
        self.assertEqual(conky.LINE_H, int(status[0][0]) + 1)   # execbar zeichnet einen Pixel mehr
        self.assertEqual(conky.BAR_H, 2 * conky.LINE_H)         # zwei Zeilen übereinander: 4 × 34 px
        self.assertEqual(4, conky.BAR_W)                        # execbar zeichnet auch in der Breite einen Pixel mehr
        # eine Zeile mit Balken ist so hoch wie dieselbe ohne (voffset heben sich auf)
        for ln in raw.splitlines():
            if "execbar" in ln:
                ohne = re.sub(r"\$\{voffset (-?\d+)\}\$\{color\d\}\$\{execbar [^}]*\}\$\{voffset -?\d+\}", " ", ln)
                self.assertEqual(conky.line_height(ohne), conky.line_height(ln), ln)

    def test_pill_in_on_status_on_the_status_color(self):
        cfg, states = tagesplan()
        raw = conky.render(cfg, states, "timetable", "alle", HEUTE, width=320)
        for tag, color in (("Entfall", "${color2}"), ("Vertretung", "${color3}"), ("Raum", "${color3}"), ("Prüfung", "${color5}")):
            ln = next(x for x in raw.splitlines() if f"${{color9}}{tag}" in x)
            w = conky.text_width(tag, conky.PILL_SIZE) + 2 * conky.PILL_PAD
            self.assertIn(f"{color}${{hr {conky.PILL_H}}}", ln)                              # Fläche in der Statusfarbe, ohne execbar
            self.assertNotIn("execbar", ln.split("${color9}")[0].split(f"${{goto {320 - w}}}")[-1])
            self.assertIn(f"${{goto {320 - w}}}", ln)                                        # bündig am rechten Rand
        w = conky.text_width("Entfall", conky.PILL_SIZE) + 2 * conky.PILL_PAD
        pill = conky.Out("DejaVu Sans", 320).pill("${color2}", "Entfall")
        self.assertIn(f"${{goto {320 - w + conky.PILL_PAD}}}", pill)                          # Text mit Innenabstand

    def test_text_width_of_pill_texts(self):
        """Gemessen mit DejaVu Sans Bold, 8 pt bei 96 dpi."""
        for text, px in (("Entfall", 39), ("Prüfung", 48), ("Vertretung", 66), ("Raum", 34), ("Änderung", 59)):
            self.assertAlmostEqual(px, conky.text_width(text, 8), delta=1, msg=text)

    def test_terminal_keeps_the_status_marker(self):
        cfg, states = tagesplan()
        text = conky.render_plain(cfg, states, "timetable", "alle", HEUTE)
        self.assertNotIn("execbar", text)
        self.assertNotIn("${", text)
        self.assertEqual(8, sum(ln.lstrip().startswith("▌") for ln in text.splitlines()))   # vier Stunden mit Status, je zwei Zeilen
        self.assertIn("Entfall", text)

    def test_separator_in_line_color_for_standard(self):
        cfg, states = tagesplan()
        self.assertIn("${color8}${hr 1}", conky.render(cfg, states, "timetable", "alle", HEUTE))

    def test_separator_in_line_color_in_every_design(self):
        """A3: die Trennlinie unter dem Kopf ist in jedem Design `line`, nicht in accent (Gestaltung: Trennlinie)."""
        cfg, states = tagesplan()
        for design in ("standard", "saisonal", "ozean", "goth", "weltraum", "lava", "einhorn", "dschungel"):
            with self.subTest(design=design):
                cfg.theme = design
                text = conky.render(cfg, states, "timetable", "alle", HEUTE)
                self.assertIn("${color8}${hr 1}", text)
                self.assertNotRegex(text, r"\$\{color #[0-9A-Fa-f]{6}\}\$\{hr 1\}")


class Vorlage(unittest.TestCase):
    """Die Conky-Datei: Takt, Mindesthöhe, Anpassung älterer Dateien (RFB-19, RFB-21)."""

    def test_lauf_im_takt_des_wechsels(self):
        """RFB-19: bei 60 s Takt und rotate 20 sprang der Index je Lauf um drei – bei drei Kindern immer dasselbe Kind."""
        for rotate, takt in ((20, 20), (45, 45), (90, 60), (1, 5), (0, 5)):   # nie unter 5 s, nie über 60 s
            with self.subTest(rotate), mock.patch.object(konfig, "load_config", return_value=konfig.Config()):
                text = conky.conky_text(konfig.Widget("w", widget="stundenplan", rotate=rotate))
            self.assertIn(f"${{texeci {takt} python3 ", text)
            self.assertIn(f"{conky.OPTIONS_PREFIX}-w stundenplan --rotate {rotate} ", text)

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


class NaechsteStunde(unittest.TestCase):
    """Das Widget „Nächste Stunde“ (SB-1): die Zeilen aus u.next_lesson, Zeichen und Wort, Takt der Conky-Datei."""

    DI = 20261215

    def lessons(self):
        def st(von, bis, fach, nr, lang, lehrer, raum, **kw):
            return u.Lesson(self.DI, von, bis, fach, subjectLong=lang, teacher=lehrer, teacherLong=lehrer, room=raum,
                            periodFrom=nr, periodTo=nr, **kw)
        return [st(750, 840, "D", "1", "Deutsch", "Weber", "210"), st(845, 935, "M", "2", "Mathematik", "Müller", "204"),
                st(950, 1040, "E", "3", "Englisch", "Schmidt", "112", roomOrg="105", roomChanged=True, code="irregular"),
                st(1050, 1140, "PH", "4", "Physik", "Becker", "PH1", code="cancelled"),
                u.Lesson(20261216, 750, 840, "BIO", subjectLong="Biologie", room="015", periodFrom="1", periodTo="1")]

    def setUp(self):
        self.cfg, self.states = demo()
        self.states["a1"].children[0].lessons = self.lessons()

    def plain(self, wann, kid="max"):
        return conky.render_plain(self.cfg, self.states, "next", kid, dt.datetime.fromisoformat("2026-12-15T" + wann))

    def test_jetzt_dann_danach_mit_zeichen_und_wort(self):
        text = self.plain("08:50")
        self.assertIn("Nächste Stunde", text)
        for teil in ("Jetzt   Mathematik Müller   204", "2. Stunde, bis 09:35", "Dann   Englisch Schmidt   112",
                     "⇄ Raum 112 statt 105", "Danach   ✗ Physik   Entfall"):
            self.assertIn(teil, text)
        raw = conky.render(self.cfg, self.states, "next", "max", dt.datetime(2026, 12, 15, 8, 50))
        self.assertIn(bar("${color3}"), raw)    # Änderung: orange Balken
        self.assertIn(bar("${color2}"), raw)    # Entfall: roter Balken
        self.assertIn("${color7}", raw)         # die laufende Stunde hat den Hintergrund `now`

    def test_pause_und_schluss_und_ferien(self):
        pause = self.plain("09:40")
        self.assertIn("Pause   bis 09:50", pause)
        self.assertNotIn("Jetzt", pause)
        schluss = self.plain("12:50")
        self.assertIn("Schluss für heute", schluss)
        self.assertIn("morgen 07:50", schluss)
        self.assertIn("Keine Stunden in den nächsten zwei Wochen.", self.plain("10:00", "mia").replace("\n", " "))   # fett, umbrochen

    def test_der_wechsel_braucht_keinen_neuen_abruf(self):
        """Dieselben Daten, eine Minute später: Grundsatz 2 – die Anzeige springt um, ohne dass etwas geladen wird."""
        vorher, nachher = self.plain("09:34"), self.plain("09:35")
        self.assertIn("Jetzt   Mathematik", vorher)
        self.assertIn("Pause   bis 09:50", nachher)

    def test_ohne_lehrkraft_und_mit_kurznamen(self):
        self.cfg.showTeacher = False
        self.assertNotIn("Müller", self.plain("08:50"))
        self.cfg.showTeacher, self.cfg.shortNames = True, True
        self.assertIn("Jetzt   M Müller", self.plain("08:50"))

    def test_stand_gestern(self):
        gestern = dt.datetime(2026, 12, 14, 16, 30).timestamp()
        self.states["a1"].fetchedAt = gestern
        self.assertIn("Stand gestern 16:30", self.plain("09:12"))

    def test_zwei_zeilen_wenn_zeit_und_aenderung_nicht_nebeneinander_passen(self):
        text = self.plain("10:00")
        self.assertIn("3. Stunde, bis 10:40\n", text)
        self.assertIn("⇄ Raum 112 statt 105", text)

    def test_fehler_statt_keine_stunden(self):
        self.states["a1"].children[0].lessons = []
        self.states["a1"].children[0].errors = {"timetable": "Keine Berechtigung."}
        text = self.plain("10:00")
        self.assertIn("⚠ Stundenplan: Keine Berechtigung.", text)
        self.assertNotIn("Keine Stunden", text)

    def test_art_und_takt_der_conky_datei(self):
        art = konfig.BEREICH_NACH_NAME["naechste"]
        self.assertEqual(("next", "Nächste Stunde"), (art.art, art.titel))
        self.assertEqual("next", konfig.WIDGETS["naechste"])
        for rotate, takt in ((20, 20), (90, conky.NEXT_INTERVAL)):
            self.assertEqual(takt, conky.refresh_interval(konfig.Widget("w", widget="naechste", kind="alle", rotate=rotate)))
        self.assertEqual(conky.NEXT_INTERVAL, conky.refresh_interval(konfig.Widget("w", widget="naechste", kind="Mia")))
        with mock.patch.object(konfig, "load_config", return_value=konfig.Config()):
            text = conky.conky_text(konfig.Widget("w", widget="naechste", kind="Mia"))
        self.assertIn(f"${{texeci {conky.NEXT_INTERVAL} python3 ", text)
        self.assertIn("-- Optionen: -w naechste ", text)
        self.assertIn(" conky --name w", text)


class KompakteSicht(unittest.TestCase):
    """Einstellung „Kompakt – eine Zeile je Stunde“: Nummer, von–bis, Fach, Raum, Pill; laufende Stunde oben bei knapper Höhe;
    überfällige Hausübungen."""

    def zeilen(self, now=HEUTE, widget="timetable", **kw):
        cfg, states = tagesplan()
        raw = conky.render(cfg, states, widget, "alle", now, rotate=10 ** 9, **kw)
        return raw, [ln for ln in raw.splitlines() if "${goto 46}" in ln]

    def test_eine_zeile_je_stunde_mit_von_bis(self):
        raw, z = self.zeilen(one_line=True)
        self.assertEqual(6, len(z))
        self.assertIn("07:45–08:30", z[0]); self.assertIn("10:00–10:45", z[3])
        self.assertTrue(all(ln.count("${font DejaVu Sans:bold:size=10}") >= 2 for ln in z))   # Nummer und Fach
        zwei = conky.render(*tagesplan(), "timetable", "alle", HEUTE, rotate=10 ** 9)
        self.assertGreater(len(zwei.splitlines()), len(raw.splitlines()))   # ausführlich: zwei Zeilen je Stunde

    def test_ohne_zweite_zeile_und_pill_bei_aenderung(self):
        raw, z = self.zeilen(one_line=True)
        for weg in ("statt Kra", "Raum statt 302", "Ber"):
            self.assertNotIn(weg, raw)                                            # Lehrkraft und „statt …“ fallen weg
        self.assertIn("Entfall", z[1]); self.assertIn("Vertretung", z[2]); self.assertIn("Prüfung", z[4])
        self.assertIn("Raum", z[3]); self.assertNotIn("Raumänderung", raw)
        self.assertIn(f"${{hr {conky.PILL_H}}}", z[1])                           # Pill als Fläche
        self.assertNotIn(f"${{hr {conky.PILL_H}}}", z[0])
        self.assertIn("✗ M", z[1]); self.assertIn("${color2}✗ M", z[1])          # Entfall: Fach in cancel
        self.assertIn(bar("${color2}"), z[1]); self.assertIn(bar("${color3}"), z[2]); self.assertIn(bar("${color5}"), z[4])

    def test_laufende_stunde_bleibt_hervorgehoben(self):
        raw, z = self.zeilen(one_line=True)
        laufend = [ln for ln in z if "${color7}${hr " in ln]
        self.assertEqual(1, len(laufend))
        self.assertIn("GWK", laufend[0])
        self.assertIn(f"${{hr {conky.LINE_H + 4}}}", laufend[0])                 # eine Zeile
        self.assertIn("${color4}10:00–10:45", laufend[0])

    def test_fach_bleibt_ungekuerzt_wenn_platz_ist(self):
        """Das Fach bekommt die Breite, die neben Pill und Raum frei bleibt (text_width), nicht eine feste Zeichenzahl."""
        cfg = konfig.Config(accounts=[konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")])
        lang = [u.Lesson(20261207, 1000, 1045, "M", "Mathematik", teacher="Ber", room="201", periodFrom="4"),
                u.Lesson(20261207, 1045, 1130, "Ph", "Physik", teacher="Ber", room="302", periodFrom="5", code="cancelled"),
                u.Lesson(20261207, 1130, 1215, "Bio", "Wirtschaftsinformatik", teacher="Ber", room="101", periodFrom="6")]
        states = {"a1": u.AccountData([u.ChildData(u.Child(1234, "Max Muster", 71, "8b"), lang)], [])}
        raw = conky.render(cfg, states, "timetable", "alle", HEUTE, width=320, rotate=10 ** 9, one_line=True)
        zeilen = [ln for ln in raw.splitlines() if "${goto 46}" in ln]
        self.assertIn("Mathematik", zeilen[0]); self.assertNotIn("Mat…", raw)
        self.assertIn("✗ Physik", zeilen[1])                                     # auch mit Pill „Entfall“ daneben
        self.assertNotIn("Wirtschaftsinformatik", raw); self.assertIn("…", zeilen[2])   # zu lang: gekürzt
        schmal = conky.render(cfg, states, "timetable", "alle", HEUTE, width=240, rotate=10 ** 9, one_line=True)
        self.assertNotIn("Mathematik", [ln for ln in schmal.splitlines() if "${goto 46}" in ln][0])   # schmaler: gekürzt

    def test_pill_ganz_rechts_raum_davor(self):
        """Conky malt die Pill-Fläche (hr) bis zum rechten Rand: sie steht ganz rechts, der Raum davor, ohne Überdeckung."""
        raw, z = self.zeilen(one_line=True)
        entfall = z[1]
        pill_x = int(re.search(r"goto (\d+)\}\$\{voffset -2\}", entfall).group(1))
        raum_x = int(re.search(r"goto (\d+)\}\$\{color\d\}201", entfall).group(1))
        self.assertLess(entfall.index("201"), entfall.index("${hr "))              # Raum zuerst, dann die Pill
        self.assertEqual(320, pill_x + conky.text_width("Entfall", conky.PILL_SIZE) + 2 * conky.PILL_PAD)
        self.assertLessEqual(raum_x + conky.text_width("201", 10), pill_x)          # Raum endet vor der Pill

    def test_standard_bleibt_ausfuehrlich(self):
        cfg, states = tagesplan()
        self.assertEqual(conky.render(cfg, states, "timetable", "alle", HEUTE, rotate=10 ** 9),
                         conky.render(cfg, states, "timetable", "alle", HEUTE, rotate=10 ** 9, one_line=False))
        self.assertIn("Kra", conky.render(cfg, states, "timetable", "alle", HEUTE, rotate=10 ** 9))

    def test_sammel_stundenplan_kompakt(self):
        cfg, states = tagesplan()
        raw = conky.render(cfg, states, "all", "alle", HEUTE, rotate=10 ** 9, sections=["timetable"], one_line=True)
        self.assertIn("10:00–10:45", raw)
        alt = conky.render(cfg, states, "all", "alle", HEUTE, rotate=10 ** 9, sections=["timetable"])
        self.assertNotIn("10:00–10:45", alt)

    def test_conky_datei_einstellungen_und_einlesen(self):
        with sandbox():
            with mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""}):
                cfg = konfig.Config()
                w = widgets.add_widget(cfg, "stundenplan", compact=True)
                self.assertIn(" --kompakt\n", w.file.read_text())
                self.assertTrue(widgets.read_conkyrc(w.name, w.file).compact)
                self.assertTrue(konfig.load_config().widgets[0].compact)
                widgets.update_widget(cfg, w, compact=False)
                self.assertNotIn("--kompakt", w.file.read_text())
                self.assertFalse(konfig.load_config().widgets[0].compact)
                t = widgets.add_widget(cfg, "tests", compact=True, overdue=True)   # nur bei Stundenplan, Sammel, Hausübungen
                self.assertNotIn("--kompakt", t.file.read_text()); self.assertNotIn("--ueberfaellig", t.file.read_text())
                h = widgets.add_widget(cfg, "hausuebungen", overdue=True)
                self.assertIn(" --ueberfaellig\n", h.file.read_text())
                self.assertTrue(widgets.read_conkyrc(h.name, h.file).overdue)
                with contextlib.redirect_stdout(io.StringIO()):
                    stundenplan.main(["add-widget", "sammel", "--kompakt", "--ueberfaellig", "--name", "s3"])
                x = next(x for x in konfig.load_config().widgets if x.name == "s3")
                self.assertEqual((True, True), (x.compact, x.overdue))
                self.assertIn("--kompakt --ueberfaellig", x.file.read_text())
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                    stundenplan.main(["add-widget", "sammel", "--kompakt=1"])

    def test_kompakt_vorgabe_beim_sammel_widget(self):
        """Das Sammel-Widget ist neu kompakt, der Stundenplan nicht; eine gespeicherte Wahl bleibt."""
        with sandbox():
            with mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""}):
                cfg = konfig.Config()
                s = widgets.add_widget(cfg, "sammel")
                self.assertTrue(s.compact); self.assertIn(" --kompakt", s.file.read_text())
                self.assertFalse(widgets.add_widget(cfg, "stundenplan").compact)
                self.assertFalse(widgets.add_widget(cfg, "sammel", compact=False).compact)
                u_ = widgets.add_widget(cfg, "uebersicht")
                widgets.update_widget(cfg, u_, widget="sammel")   # von einer Art ohne Kompakt: die Vorgabe
                self.assertTrue(u_.compact)
                self.assertEqual([True, False, False, True],
                                 [w.compact for w in konfig.load_config().widgets])
                w = konfig.config_from_dict({"widgets": [{"name": "a", "widget": "sammel"},
                                                          {"name": "b", "widget": "sammel", "compact": False},
                                                          {"name": "c", "widget": "stundenplan"}]}).widgets
                self.assertEqual([True, False, False], [x.compact for x in w])

    def nummern(self, text):
        return re.findall(r"goto 10\}\$\{font [^}]*\}\$\{color\d?\}(\d)", text)

    def test_laufende_stunde_oben_bei_knapper_hoehe(self):
        """Fenster zu niedrig: frühere Stunden fallen oben weg (kein Hinweis), die laufende (4) steht oben, soweit die Liste
        es zulässt (u.first_visible: nie weiter, als dass die letzte Stunde unten steht)."""
        cfg, states = tagesplan()
        for one_line, height, soll in ((False, 230, ["4", "5", "6"]), (False, 290, ["3", "4", "5", "6"]),
                                       (True, 200, ["3", "4", "5", "6"])):
            with self.subTest(one_line=one_line, height=height):
                mager = conky.render(cfg, states, "timetable", "alle", HEUTE, rotate=10 ** 9, one_line=one_line, height=height)
                self.assertEqual(soll, self.nummern(mager))
                self.assertNotIn("weitere", mager)

    def test_laufende_stunde_faellt_nie_weg_solange_ein_eintrag_platz_hat(self):
        """trim_top lässt die laufende Stunde (4) stehen: sobald überhaupt ein Eintrag Platz hat, ist sie dabei."""
        cfg, states = tagesplan()
        for one_line in (False, True):
            for height in range(100, 520, 10):
                with self.subTest(one_line=one_line, height=height):
                    mager = conky.render(cfg, states, "timetable", "alle", HEUTE, rotate=10 ** 9, one_line=one_line, height=height)
                    nr = self.nummern(mager)
                    if nr:
                        self.assertIn("4", nr)

    def test_laufende_stunde_oben_auch_im_sammelwidget(self):
        cfg, states = tagesplan()
        mager = conky.render(cfg, states, "all", "alle", HEUTE, rotate=10 ** 9, sections=["timetable"], one_line=True, height=190)
        nr = self.nummern(mager)
        self.assertIn("4", nr); self.assertNotIn("1", nr)

    def test_passt_alles_bleibt_alles(self):
        cfg, states = tagesplan()
        raw = conky.render(cfg, states, "timetable", "alle", HEUTE, rotate=10 ** 9, height=900)
        self.assertEqual(raw, conky.render(cfg, states, "timetable", "alle", HEUTE, rotate=10 ** 9))
        self.assertEqual(["1", "2", "3", "4", "5", "6"], self.nummern(raw))

    def test_vor_beginn_steht_die_erste_oben(self):
        cfg, states = tagesplan()
        fruehmorgens = HEUTE.replace(hour=6, minute=30)
        mager = conky.render(cfg, states, "timetable", "alle", fruehmorgens, rotate=10 ** 9, height=230)
        self.assertEqual("1", self.nummern(mager)[0])
        self.assertIn("weitere", mager)                                    # unten gekürzt wie bisher

    def test_ueberfaellige_hausuebungen(self):
        hw = [u.Homework(1, "M", 20261204, text="alt"), u.Homework(2, "D", 20261208, text="morgen"),
              u.Homework(3, "E", 20261129, text="zu alt")]
        kid = u.ChildData(u.Child(1234, "Max Muster", 71, "8b"), homework=hw)
        cfg = konfig.Config(accounts=[konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")])
        states = {"a1": u.AccountData([kid], [])}
        aus = conky.render(cfg, states, "homework", "alle", HEUTE, rotate=10 ** 9)
        self.assertNotIn("alt", aus)
        an = conky.render(cfg, states, "homework", "alle", HEUTE, rotate=10 ** 9, overdue=True)
        self.assertLess(an.index("alt"), an.index("morgen"))                # überfällige zuerst
        self.assertNotIn("zu alt", an)                                      # älter als 7 Tage: nicht
        zeile = next(ln for ln in an.splitlines() if "alt" in ln or "Fr 04.12." in ln)
        self.assertIn("${color2}", zeile)                                   # rot (cancel)
        morgen = next(ln for ln in an.splitlines() if "morgen" in ln)
        self.assertNotIn("${color2}", morgen)


class LangeTexte(unittest.TestCase):
    """Ein langer Text wird gekürzt, bevor er in das läuft, was rechts steht („Elternabend am Donnerstag“ lag unter dem
    Absender) oder über den Rand."""

    LANG = "Geographie und wirtschaftliche Bildung für alle"

    def daten(self, design="standard"):
        h = 20261130
        tt = [u.Lesson(h, 800, 845, "BSPM", self.LANG, periodFrom="1", periodTo="1", room="Turnhalle A", code="cancelled"),
              u.Lesson(h, 1000, 1045, "DG", self.LANG, periodFrom="2", periodTo="2", room="207", info="Bitte Zirkel mitbringen",
                       teacherLong="Hoffmann", teacherChanged=True, teacherOrg="Müller")]
        kid = u.ChildData(u.Child(1234, "Max Muster", 71, "8b"), tt,
                          exams=[u.Exam(1, 20261203, 800, subject=self.LANG, kind="Test")],
                          classreg=[u.ClassregItem("entry", 20261127, title=self.LANG, subject="Bewegung und Sport"),
                                    u.ClassregItem("absence", 20261126, title=self.LANG, status="entschuldigt", excused=True)])
        msgs = [u.Message(1, "message", 20261129, 800, "Elternabend am Donnerstag", "Schmidt", unread=True),
                u.Message(2, "message", 20261128, 800, self.LANG, "Direktion Hoffmann")]
        cfg = konfig.Config(accounts=[konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")], theme=design)
        return cfg, {"a1": u.AccountData([kid], msgs)}

    @staticmethod
    def sichtbar(teil):
        return re.sub(r"\$\{[^}]*\}", "", teil)

    def raender(self, zeile, width):
        """(Ende des linken Textes, Anfang des rechten) in px für eine Zeile mit ${alignr}."""
        links, rechts = re.split(r"\$\{alignr[^}]*\}", zeile)
        rand = re.search(r"\$\{alignr (\d+)\}", zeile)
        kopf = ":bold:size=14}" in links
        x = 0 if kopf else int(re.findall(r"\$\{goto (\d+)\}", links)[-1])
        text = self.sichtbar(links if kopf else links[links.rindex("${goto "):])
        ende = x + conky.text_width(text, 14 if kopf else 10)
        raum, *klein = re.split(r"(?=\$\{font [^}]*:size=8\})", rechts)   # Sammelwidget: „Entfall“ kleiner hinter dem Raum
        breite = conky.text_width(self.sichtbar(raum).rstrip(), 10, False) \
            + sum(conky.text_width(f" {self.sichtbar(k)}", 8, False) for k in klein)
        rechter_rand = width - int(rand.group(1)) if rand else width if kopf else width + conky.RIGHT_EXTRA
        return ende, rechter_rand - breite

    def test_nichts_ueberlappt(self):
        for design in ("standard", "saisonal"):   # saisonal: Schmuckbild neben dem Kopf
            cfg, states = self.daten(design)
            for width in (260, 320, 420):
                for widget in ("messages", "absences", "classreg", "exams", "timetable", "all"):
                    text = conky.render(cfg, states, widget, "1234", NOW, width=width, rotate=10 ** 9)
                    zeilen = [z for z in text.split("\n") if "${alignr" in z and not z.startswith("${alignr")]
                    self.assertGreater(len(zeilen), 1, widget)
                    for zeile in zeilen:
                        with self.subTest(design=design, width=width, widget=widget, zeile=self.sichtbar(zeile)):
                            ende, anfang = self.raender(zeile, width)
                            self.assertLessEqual(ende, anfang)

    def test_betreff_gekuerzt_absender_ganz(self):
        cfg, states = self.daten()
        text = conky.render_plain(cfg, states, "messages", "1234", NOW)
        self.assertRegex(text, r"Elternabend am D\S*… +Schmidt")
        self.assertNotIn("Donnerstag", text)

    def test_was_platz_hat_bleibt_ganz(self):
        """Bis zum rechten Rand sind es mehr Pixel, als die Breite vermuten lässt (RIGHT_EXTRA): bei 320 steht neben
        „entschuldigt“ noch „Abwesend: Krankheit“ ganz."""
        for titel in ("Abwesend: Krankheit", "Abwesend: Zahnarzt"):
            with self.subTest(titel):
                o = conky.Out("DejaVu Sans", 320)
                o.item("", "Do 26.11.", titel, "entschuldigt", "")
                self.assertIn(titel, o.text())

    def test_ohne_text_rechts_bleibt_mehr_platz(self):
        o = conky.Out("DejaVu Sans", 320)
        o.item("", "gestern", "Elternabend am Donnerstag", "", "")
        self.assertIn("Elternabend am Donnerstag", o.text())

    def test_text_vor_der_pill_gekuerzt(self):
        cfg, states = self.daten()
        for width in (260, 320, 420):
            text = conky.render(cfg, states, "timetable", "1234", NOW, width=width, rotate=10 ** 9)
            zeile = next(z for z in text.split("\n") if "Hoffmann" in z and "${hr " in z)
            x, detail = re.search(r"\$\{goto (\d+)\}\$\{color3\}([^$]*)", zeile).groups()
            pill = int(re.search(rf"\$\{{goto (\d+)\}}\$\{{voffset {conky.PILL_DY}\}}", zeile).group(1))
            with self.subTest(width):
                self.assertLessEqual(int(x) + conky.text_width(detail, 9, False), pill)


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

