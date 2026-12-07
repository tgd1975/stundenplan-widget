"""Tests für linux/untis.py und linux/stundenplan.py.
Start: python3 -m unittest linux/test_stundenplan.py
Mit laufendem Mock-Server (tools/mock_untis.py) zusätzlich: STUNDENPLAN_MOCK=http://127.0.0.1:8765
"""
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from unittest import mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import untis as u  # noqa: E402
import stundenplan as sp  # noqa: E402
import feste  # noqa: E402

u.ALLOW_LOCAL_HTTP = True   # nur in den Tests: Mock-Server auf diesem Rechner (SI-5)

FIX = HERE.parent / "android" / "app" / "src" / "test" / "resources"
MOCK = os.environ.get("STUNDENPLAN_MOCK")
REAL_CONKY = shutil.which("conky")   # vor sandbox(), die PATH ersetzt


def lessons():
    tt = json.loads((FIX / "timetable.json").read_text("utf-8"))["result"]
    tg = json.loads((FIX / "timegrid.json").read_text("utf-8"))["result"]
    grid = [(d["day"], x["name"], x["startTime"], x["endTime"]) for d in tg for x in d["timeUnits"]]
    return u.apply_timegrid([u.parse_lesson(x) for x in tt], grid)


FAKE_SECRET_TOOL = """#!/usr/bin/env python3
import json, os, sys
f = os.environ["FAKE_KEYRING"]
if os.environ.get("FAKE_KEYRING_DOWN"):
    print("Cannot autolaunch D-Bus without X11 $DISPLAY", file=sys.stderr); sys.exit(1)
a = [x for x in sys.argv[1:] if not x.startswith("--")]
d = json.load(open(f)) if os.path.exists(f) else {}
k = "|".join(a[1:])
if a[0] == "store":
    d[k] = sys.stdin.read()
elif a[0] == "lookup":
    if k not in d: sys.exit(1)
    sys.stdout.write(d[k])
elif a[0] == "clear":
    d.pop(k, None)
json.dump(d, open(f, "w"))
"""


@contextlib.contextmanager
def sandbox(with_secret_tool=True):
    """Eigene Konfigurations- und Cache-Ordner; secret-tool durch einen Ersatz mit JSON-Datei ersetzt."""
    with tempfile.TemporaryDirectory() as d:
        old = {k: os.environ.get(k) for k in ("PATH", "FAKE_KEYRING", "FAKE_KEYRING_DOWN")}
        saved = (sp.CONFIG_DIR, sp.CACHE_DIR, sp.CONFIG_FILE, sp.LEGACY_SECRET_FILE, sp.LOCK_FILE, sp.DATA_DIR,
                 sp.AUTOSTART_DIR)
        bin_dir = Path(d) / "bin"
        bin_dir.mkdir()
        if with_secret_tool:
            tool = bin_dir / "secret-tool"
            tool.write_text(FAKE_SECRET_TOOL.replace("/usr/bin/env python3", sys.executable))
            tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
        os.environ["PATH"] = str(bin_dir)
        os.environ["FAKE_KEYRING"] = str(Path(d) / "keyring.json")
        sp.CONFIG_DIR, sp.CACHE_DIR = Path(d) / "c" / sp.APP, Path(d) / "k" / sp.APP
        sp.CONFIG_FILE, sp.LEGACY_SECRET_FILE = sp.CONFIG_DIR / "config.json", sp.CONFIG_DIR / "password"
        sp.LOCK_FILE = sp.CACHE_DIR / "refresh.lock"
        sp.DATA_DIR, sp.AUTOSTART_DIR = Path(d) / "d" / sp.APP, Path(d) / "c" / "autostart"
        try:
            yield Path(d)
        finally:
            (sp.CONFIG_DIR, sp.CACHE_DIR, sp.CONFIG_FILE, sp.LEGACY_SECRET_FILE, sp.LOCK_FILE, sp.DATA_DIR,
             sp.AUTOSTART_DIR) = saved
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


class Keyring(unittest.TestCase):
    ACC = sp.Account("a1", "nessa.webuntis.com", "gym", "eltern")

    def test_store_and_load(self):
        with sandbox():
            sp.store_password(self.ACC, "geheim")
            self.assertEqual("geheim", sp.load_password(self.ACC))
            self.assertFalse(sp.LEGACY_SECRET_FILE.exists())
            sp.delete_password(self.ACC)
            self.assertEqual("", sp.load_password(self.ACC))

    def test_no_secret_tool_stores_nothing(self):
        with sandbox(with_secret_tool=False):
            with self.assertRaises(sp.KeyringError):
                sp.store_password(self.ACC, "geheim")
            with self.assertRaises(sp.KeyringError):
                sp.check_keyring()
            self.assertFalse(sp.CONFIG_DIR.exists())

    def test_keyring_without_snap_environment(self):
        """Aus einem Snap gestartet (VS Code) fände libsecret mit SNAP_NAME unser Passwort nicht."""
        with sandbox(), mock.patch.dict(os.environ, {"SNAP_NAME": "code", "SNAP": "/snap/code/1"}):
            tool = Path(os.environ["PATH"]) / "secret-tool"
            tool.write_text(tool.read_text().replace("import json, os, sys\n",
                                                     "import json, os, sys\nassert 'SNAP_NAME' not in os.environ\n"))
            sp.store_password(self.ACC, "geheim")
            self.assertEqual("geheim", sp.load_password(self.ACC))
            self.assertNotIn("SNAP_NAME", sp.host_env())
            self.assertEqual(os.environ["PATH"], sp.host_env()["PATH"])

    def test_keyring_down_stores_nothing(self):
        with sandbox():
            os.environ["FAKE_KEYRING_DOWN"] = "1"
            with self.assertRaises(sp.KeyringError):
                sp.store_password(self.ACC, "geheim")
            with self.assertRaises(sp.KeyringError):
                sp.load_password(self.ACC)
            self.assertFalse(sp.CONFIG_DIR.exists())

    def test_legacy_file_moves_into_keyring(self):
        other = sp.Account("a2", "nessa.webuntis.com", "gym", "schueler")
        with sandbox():
            sp.CONFIG_DIR.mkdir(parents=True)
            sp.LEGACY_SECRET_FILE.write_text(json.dumps({self.ACC.secret_key: "alt", other.secret_key: "alt2"}))
            self.assertEqual("alt", sp.load_password(self.ACC))
            self.assertEqual({other.secret_key: "alt2"}, json.loads(sp.LEGACY_SECRET_FILE.read_text()))
            self.assertEqual("alt2", sp.load_password(other))
            self.assertFalse(sp.LEGACY_SECRET_FILE.exists())
            self.assertEqual("alt", sp.load_password(self.ACC))   # jetzt aus dem Schlüsselbund

    def test_legacy_file_stays_while_keyring_down(self):
        with sandbox():
            sp.CONFIG_DIR.mkdir(parents=True)
            sp.LEGACY_SECRET_FILE.write_text(json.dumps({"key": self.ACC.secret_key, "password": "alt"}))
            os.environ["FAKE_KEYRING_DOWN"] = "1"
            with self.assertRaises(sp.KeyringError):
                sp.load_password(self.ACC)
            self.assertTrue(sp.LEGACY_SECRET_FILE.exists())

    def test_refresh_without_password_does_not_log_in(self):
        with sandbox():
            data = sp.refresh_account(self.ACC)   # Server nicht erreichbar: würde sonst einen Netzfehler melden
            self.assertIn("Kein Passwort im Schlüsselbund", data.error)
            self.assertEqual(0, data.errorCode)   # kein -8504: Abruf wird später erneut versucht
            self.assertTrue(sp.needs_refresh(sp.Config(), data) or data.fetchedAt == 0)


class DayLogic(unittest.TestCase):
    L = lessons()

    def at(self, *a):
        return u.pick_day(self.L, dt.datetime(*a))

    def test_morning_today(self):
        v = self.at(2026, 11, 30, 7, 0)
        self.assertTrue(v.is_today); self.assertEqual(5, len(v.lessons))

    def test_switch_after_last_lesson(self):
        self.assertTrue(self.at(2026, 11, 30, 15, 29).is_today)
        self.assertEqual(("Morgen", "Di, 01.12."), (self.at(2026, 11, 30, 15, 30).title, self.at(2026, 11, 30, 15, 30).date_text))

    def test_cancelled_last_lesson_ignored(self):
        self.assertEqual("Morgen", self.at(2026, 12, 3, 11, 20).title)

    def test_friday_to_monday(self):
        self.assertEqual("Montag", self.at(2026, 12, 4, 12, 25).title)

    def test_merge_and_changes(self):
        mo = self.at(2026, 11, 30, 7, 0).lessons
        self.assertEqual(("1", "2", 800, 930), (mo[0].periodFrom, mo[0].periodTo, mo[0].start, mo[0].end))
        self.assertEqual((71, "8b"), (mo[0].classId, mo[0].className))
        self.assertTrue(mo[1].cancelled and mo[2].roomChanged)


class Parsing(unittest.TestCase):
    def test_dates_and_times(self):
        for v in (20261207, "20261207", "2026-12-07", "2026-12-07T08:00", "2026-12-07T08:00:00+01:00"):
            self.assertEqual(20261207, u.parse_date(v), v)
        self.assertEqual(0, u.parse_date(None))
        for v, want in ((745, 745), ("0745", 745), ("07:45", 745), ("2026-12-07T07:45", 745)):
            self.assertEqual(want, u.parse_time(v))

    def test_html(self):
        self.assertEqual("Wegen der Lehrerkonferenz ist frei.", u.strip_html("<p>Wegen der <b>Lehrerkonferenz</b> ist frei.</p>"))

    def test_anonymize(self):
        a = u.anonymize({"status": "CANCELLED", "displayName": "Max Muster", "date": "2026-12-07", "id": 5, "items": list(range(5))})
        self.assertEqual("CANCELLED", a["status"]); self.assertTrue(a["displayName"].startswith("<Text"))
        self.assertEqual("2026-12-07", a["date"]); self.assertEqual(5, a["id"]); self.assertEqual(4, len(a["items"]))

    def test_overview_order(self):
        today = dt.date(2026, 12, 7)
        cd = u.ChildData(u.Child(1, "Max Muster"))
        cd.lessons = [u.Lesson(20261207, 800, 845, "M", "Mathe", code="cancelled", periodFrom="1", periodTo="1"),
                      u.Lesson(20261207, 845, 930, "D", "Deutsch")]
        cd.exams = [u.Exam(1, 20261209, 800, 930, "Mathe", "Schularbeit")]
        cd.homework = [u.Homework(1, "Englisch", 20261208, text="Vokabeln"),
                       u.Homework(2, "Bio", 20261208, completed=True)]
        cd.classreg = [u.ClassregItem("entry", 20261204, title="Hausübung vergessen", subject="Deutsch")]
        msgs = [u.Message(1, "message", 20261206, subject="Elternabend", unread=True),
                u.Message(2, "message", 20261201, subject="alt", unread=False)]
        items = u.overview([cd], msgs, dt.datetime(2026, 12, 7, 7, 0))
        kinds = [i.kind for i in items]
        self.assertEqual(["message", "cancel", "homework", "exam", "entry"], kinds)
        self.assertEqual("Klassenbucheintrag", items[-1].title)
        self.assertIn("1. Std", items[1].title)

    def test_classreg_view_separates_entries_and_absences(self):
        today = dt.date(2026, 12, 7)
        cr = [u.ClassregItem("entry", 20261201), u.ClassregItem("absence", 20261204, 800),
              u.ClassregItem("late", 20261204, 1000), u.ClassregItem("entry", 20261001)]
        self.assertEqual([20261201], [c.date for c in u.classreg_view(cr, today)])
        self.assertEqual([1000, 800], [c.start for c in u.classreg_view(cr, today, entries=False)])

    def test_messages_view(self):
        today = dt.date(2026, 11, 30)
        ms = [u.Message(30, "message", 20261121, 800, "Wandertag"), u.Message(1, "news", 20261130, subject="Schulfrei"),
              u.Message(31, "message", 20261129, 1015, "Elternabend", unread=True),
              u.Message(31, "message", 20261129, 1015, "Elternabend", unread=True),   # aus dem zweiten Zugang
              u.Message(20, "message", 20261001, 800, "Alt und gelesen"),
              u.Message(19, "message", 20260901, 800, "Alt, ungelesen", unread=True)]
        self.assertEqual(["Schulfrei", "Elternabend", "Wandertag", "Alt, ungelesen"],
                         [m.subject for m in u.messages_view(ms, today)])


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
    cfg = sp.Config(accounts=[sp.Account("a1", "x.webuntis.com", "schule", "eltern")])
    states = {"a1": u.AccountData([max_, mia], msgs, messagesError=messages_error)}
    if second_account:
        cfg.accounts.append(sp.Account("a2", "x.webuntis.com", "schule", "max"))
        states["a2"] = u.AccountData([], [], messagesError="Keine Berechtigung.")
    return cfg, states


class Sections(unittest.TestCase):
    """Klassenbucheinträge, Abwesenheiten und Mitteilungen als eigene Widgets; Bereiche des Sammel-Widgets."""

    def plain(self, widget, kid="alle", tabs=None, **kw):
        cfg, states = demo(**kw)
        return sp.render_plain(cfg, states, widget, kid, NOW, tabs).replace("\n", " ")   # Hinweise sind umbrochen

    def test_classreg_and_absences_separate(self):
        c = self.plain("classreg", "max")
        self.assertIn("Klassenbucheinträge", c); self.assertIn("Hausübung vergessen", c); self.assertIn("Deutsch", c)
        self.assertNotIn("Abwesend", c)
        a = self.plain("absences", "max")
        self.assertIn("Abwesenheiten", a); self.assertIn("Abwesend: Krankheit", a); self.assertIn("offen", a)
        self.assertIn("08:00–13:10", a); self.assertNotIn("Hausübung vergessen", a)
        cfg, states = demo()
        raw = sp.render(cfg, states, "absences", "max", NOW)
        self.assertIn("${color2}▍", raw)                  # nicht entschuldigt: rot
        self.assertIn("Keine Abwesenheiten in den letzten 30 Tagen.", self.plain("absences", "mia"))
        self.assertIn("Keine Klassenbucheinträge in den letzten 30 Tagen.", self.plain("classreg", "mia"))
        # Fehler nur im betroffenen Bereich
        err = {"absences": "Keine Berechtigung."}
        self.assertIn("⚠ Abwesenheiten: Keine Berechtigung.", self.plain("absences", "max", max_errors=err))
        self.assertNotIn("⚠", self.plain("classreg", "max", max_errors=err))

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
                         sp.shown_tabs(["messages", "absences", "classreg", "quatsch"]))
        self.assertEqual(list(u.SECTIONS), sp.shown_tabs([]))
        self.assertEqual(list(u.SECTIONS), sp.shown_tabs(["quatsch"]))
        self.assertEqual(["classreg", "absences"], sp.parse_tabs("abwesenheiten, klassenbuch"))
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

    def test_messages_widget(self):
        cfg, states = demo()
        s = sp.render_plain(cfg, states, "messages", "alle", NOW)
        titles = ["Schulfrei", "Elternabend", "Wandertag", "Alt, ungelesen"]
        self.assertEqual(sorted(titles, key=s.index), titles)
        self.assertNotIn("Alt und gelesen", s)
        self.assertIn("★ Schulfrei", s); self.assertIn("✉ Elternabend", s)
        self.assertNotIn("Max", s)                       # alle zusammen: keine Kinderzeile, kein Wechsel
        self.assertNotIn("1/2", s)
        raw = sp.render(cfg, states, "messages", "alle", NOW)
        line = {t: next(ln for ln in raw.splitlines() if t in ln) for t in titles}
        self.assertIn("${color4}▍", line["Schulfrei"]); self.assertIn("${color4}▍", line["Elternabend"])
        self.assertNotIn("▍", line["Wandertag"])         # gelesen: ohne Balken, Symbol grau
        self.assertIn("${color1}✉", line["Wandertag"])
        self.assertIn("gestern", line["Elternabend"]); self.assertIn("Schmidt", line["Elternabend"])
        self.assertIn("Mia", sp.render_plain(cfg, states, "messages", "mia", NOW))
        e = self.plain("messages", messages_error="Keine Berechtigung.")
        self.assertIn("⚠ Mitteilungen: Keine Berechtigung.", e)
        cfg, states = demo(second_account=True)
        states["a1"].messages = []
        e = sp.render_plain(cfg, states, "messages", "alle", NOW).replace("\n", " ")
        self.assertIn("⚠ Mitteilungen: max: Keine Berechtigung.", e)
        self.assertNotIn("Keine Mitteilungen", e)       # Fehler statt Leertext
        states["a2"].error = "Netzfehler"                # Zugang mit allgemeinem Fehler zählt nicht
        e = sp.render_plain(cfg, states, "messages", "alle", NOW).replace("\n", " ")
        self.assertNotIn("⚠ Mitteilungen", e); self.assertIn("Keine Mitteilungen in den letzten 30 Tagen.", e)
        self.assertIn("⚠ max: Netzfehler", e)

    def test_sammel_tabs_in_conky_file(self):
        with sandbox():
            with mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""}):
                cfg = sp.Config()
                w = sp.add_widget(cfg, "sammel", tabs=["messages", "classreg"])
                self.assertIn("--bereiche classreg,messages --name", w.file.read_text())
                self.assertEqual(["classreg", "messages"], sp._read_conkyrc(w.name, w.file).tabs)
                self.assertEqual(["classreg", "messages"], sp.load_config().widgets[0].tabs)
                sp.update_widget(cfg, w, tabs=[])
                self.assertNotIn("--bereiche", w.file.read_text())
                t = sp.add_widget(cfg, "tests", tabs=["classreg"])   # nur beim Sammel-Widget
                self.assertNotIn("--bereiche", t.file.read_text())
                with contextlib.redirect_stdout(io.StringIO()):
                    sp.main(["add-widget", "sammel", "--bereiche", "abwesenheiten,mitteilungen", "--name", "s2"])
                self.assertEqual(["absences", "messages"],
                                 next(x for x in sp.load_config().widgets if x.name == "s2").tabs)


class Festivals(unittest.TestCase):
    XMAS, HANUKKAH, RAMADAN = (feste.ThemeSettings("saisonal", f) for f in ("weihnachten", "chanukka", "ramadan"))

    def at(self, s, settings, bdays=()):
        return feste.theme_for(dt.datetime.strptime(s, "%Y-%m-%d %H:%M"), settings, list(bdays))

    def test_festivals_with_every_design(self):   # Feste sind unabhängig vom Design, an anderen Tagen gilt das Design
        for key in ("standard", *feste.COLOR_THEMES):
            fest = feste.ThemeSettings(key, "weihnachten")
            self.assertEqual(("weihnachten", "krippe"), (lambda t: (t.key, t.ornament))(self.at("2026-12-24 10:00", fest)))
            self.assertEqual((key, ""), (lambda t: (t.key, t.ornament))(self.at("2026-11-09 10:00", fest)))
            self.assertEqual("geburtstag", self.at("2026-11-09 10:00", feste.ThemeSettings(key), [("Mia", "9.11.")]).key)
        self.assertEqual("standard", self.at("2026-12-24 10:00", feste.ThemeSettings("gibtsnicht")).key)

    def test_color_theme_in_conky_file(self):
        w = sp.Widget("uebersicht")
        with mock.patch.object(sp, "load_config", return_value=sp.Config(theme="ozean")):
            self.assertIn("own_window_colour = '0A2231'", sp.conky_text(w))
            self.assertIn("color4 = '4FD8E8'", sp.conky_text(w))
            w.theme = "hell"
            self.assertIn("own_window_colour = 'ECFAFC'", sp.conky_text(w))
        with mock.patch.object(sp, "load_config", return_value=sp.Config(theme="goth")):   # auch "hell" bleibt schwarz
            self.assertIn("own_window_colour = '000000'", sp.conky_text(w))
            self.assertIn("default_color = 'EAEDF3'", sp.conky_text(w))

    def test_season_in_conky_file(self):
        w = sp.Widget("uebersicht")
        with mock.patch.object(sp, "load_config", return_value=sp.Config(theme="saisonal")):
            for day, bg, accent in (("2027-01-18", "122637", "DDF4FF"), ("2027-07-05", "2A2406", "FFDA45")):
                with mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": f"{day} 09:55"}):
                    self.assertIn(f"own_window_colour = '{bg}'", sp.conky_text(w))
                    self.assertIn(f"color4 = '{accent}'", sp.conky_text(w))

    def test_new_season_restarts_free_widget(self):   # Conky liest Farben nur beim Start
        w = sp.Widget("uebersicht")
        cfg = sp.Config(theme="saisonal", layout="frei", widgets=[w])
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(sp, "load_config", return_value=cfg), \
                mock.patch.object(sp, "DATA_DIR", Path(tmp)), mock.patch.object(sp, "AUTOSTART_DIR", Path(tmp)), \
                mock.patch.object(sp, "restart_widgets") as restart:
            with mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": "2027-02-28 23:00"}):
                sp.write_widget(w)
                sp.recolor_widget(cfg, w.name)
                restart.assert_not_called()
            with mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": "2027-03-01 07:00"}):
                sp.recolor_widget(cfg, w.name)
                restart.assert_called_once_with([w.file])
                self.assertIn("own_window_colour = '132818'", w.file.read_text("utf-8"))

    def test_palettes_follow_tokens(self):
        tokens = json.loads((Path(__file__).resolve().parent.parent / "docs/gestaltung/tokens.json").read_text("utf-8"))
        templates = tokens["templates"]["palettes"]
        self.assertEqual(list(feste.COLOR_THEMES), list(templates))
        for key, t in templates.items():
            self.assertEqual(feste.COLOR_THEMES[key], t["name"])
            for palette, mode in zip(feste.PALETTES[key], ("dark", "light")):
                self.assertEqual((t[mode]["bg"], t[mode]["accent"]), (f"#{palette.bg.lower()}", f"#{palette.accent.lower()}"))
        for key in feste.SEASONS:
            for palette, mode in zip(feste.PALETTES[key], ("dark", "light")):
                t = tokens["seasonal"]["palettes"][key][mode]
                self.assertEqual((t["bg"], t["accent"]), (f"#{palette.bg.lower()}", f"#{palette.accent.lower()}"))

    def test_hanukkah_dates(self):   # erster Tag (25. Kislew); bekannte Termine
        want = {2023: "2023-12-08", 2024: "2024-12-26", 2025: "2025-12-15", 2026: "2026-12-05",
                2027: "2027-12-25", 2028: "2028-12-13", 2029: "2029-12-02", 2030: "2030-12-21"}
        for y, d in want.items():
            self.assertEqual(d, feste.hanukkah_first_day(y).isoformat())

    def test_ramadan_eid_close_to_observed(self):   # tabellarisch: ±1 Tag zur Beobachtung
        observed = {2024: ("2024-03-11", "2024-04-10"), 2025: ("2025-03-01", "2025-03-30"), 2026: ("2026-02-18", "2026-03-20")}
        for y, (r, e) in observed.items():
            start = feste.ramadan_ranges(y)[0][0]
            eid = feste.eid_al_fitr_days(y)[0]
            self.assertLessEqual(abs((start - dt.date.fromisoformat(r)).days), 1)
            self.assertLessEqual(abs((eid - dt.date.fromisoformat(e)).days), 1)
        self.assertEqual(2, len(feste.ramadan_ranges(2030)))   # Januar und Dezember 2030

    def test_advent(self):
        self.assertEqual(dt.date(2026, 11, 29), feste.advent_sunday(2026, 1))
        self.assertEqual(dt.date(2026, 12, 20), feste.advent_sunday(2026, 4))

    def test_one_festival(self):
        self.assertEqual("standard", self.at("2026-12-24 10:00", feste.ThemeSettings()).key)
        self.assertEqual("winter", self.at("2026-12-24 10:00", feste.ThemeSettings("saisonal")).key)   # kein Fest gewählt
        h = self.at("2026-12-06 10:00", self.HANUKKAH)
        self.assertEqual(("chanukka", 2), (h.key, h.candles))
        self.assertEqual("winter", self.at("2026-12-04 15:00", self.HANUKKAH).key)   # Chanukka erst ab dem Abend
        self.assertEqual(1, self.at("2026-12-04 17:00", self.HANUKKAH).candles)
        self.assertEqual("winter", self.at("2026-12-24 10:00", self.HANUKKAH).key)   # kein Weihnachten bei Chanukka
        self.assertEqual(("chanukka", 2), (self.at("2027-12-26 10:00", self.HANUKKAH).key, self.at("2027-12-26 10:00", self.HANUKKAH).candles))
        self.assertEqual("weihnachten", self.at("2027-12-26 10:00", self.XMAS).key)
        self.assertEqual("advent2", self.at("2026-12-06 10:00", self.XMAS).ornament)   # kein Chanukka bei Weihnachten
        self.assertEqual(["advent1", "zuckerstange", "advent2", "geschenk", "krippe", "weihnachten", "engel", "weihnachten"],   # Kranz nur am Adventsonntag, sonst ein Tagesbild, dann Krippe, Baum, Engel
                         [self.at(f"2026-{t} 10:00", self.XMAS).ornament for t in ("11-29", "12-05", "12-06", "12-23", "12-24", "12-25", "12-26", "12-28")])
        self.assertEqual(("weihnachten", "krippe"), (self.at("2026-12-06 10:00", self.XMAS).key, self.at("2028-12-24 10:00", self.XMAS).ornament))
        self.assertEqual("weihnachten", self.at("2027-12-30 10:00", self.XMAS).ornament)
        self.assertEqual("schneemann", self.at("2026-11-30 10:00", self.XMAS).ornament)   # 1. Advent im November, Tag danach
        self.assertEqual("herbst", self.at("2026-11-28 10:00", self.XMAS).key)
        for s in (self.XMAS, self.HANUKKAH, self.RAMADAN, feste.ThemeSettings("saisonal")):   # Silvester und Neujahr immer, vor dem Fest
            n = self.at("2031-01-01 10:00", s)                                               # (2031: Ramadan am 1.1.)
            self.assertEqual(("neujahr", "neujahr"), (n.key, n.ornament))
            self.assertEqual(["neujahr", "neujahr"], [self.at(t, s).key for t in ("2026-12-31 00:00", "2027-01-02 23:59")])
        self.assertEqual("chanukka", self.at("2027-12-30 10:00", self.HANUKKAH).key)   # 2027/28: 8. Licht am 1.1. weicht Neujahr
        self.assertEqual("neujahr", self.at("2027-01-01 10:00", feste.ThemeSettings()).key)   # auch zum Standard
        self.assertEqual(["weihnachten", "weihnachten", "stern"], [self.at(t, self.XMAS).ornament for t in ("2026-12-30 10:00", "2027-01-03 10:00", "2027-01-06 10:00")])
        self.assertEqual("weihnachten", self.at("2027-01-06 10:00", self.XMAS).key)
        self.assertEqual("winter", self.at("2027-01-07 10:00", self.XMAS).key)
        self.assertEqual("winter", self.at("2027-01-03 10:00", self.HANUKKAH).key)
        self.assertEqual("geburtstag", self.at("2027-01-01 10:00", self.XMAS, bdays=[("Mia Muster", "01.01.2015")]).key)
        self.assertEqual("zuckerfest", self.at("2027-03-10 10:00", self.RAMADAN).key)
        self.assertEqual("ramadan", self.at("2027-02-20 10:00", self.RAMADAN).key)
        self.assertEqual("ramadan", self.at("2031-01-03 10:00", self.RAMADAN).key)
        self.assertEqual("winter", self.at("2027-02-20 10:00", self.XMAS).key)
        self.assertEqual("winter", self.at("2030-12-24 10:00", self.RAMADAN).key)
        self.assertEqual(("herbst", "sommer"), (self.at("2027-10-01 10:00", self.XMAS).key, self.at("2027-07-01 10:00", self.XMAS).key))
        b = self.at("2026-12-06 10:00", self.HANUKKAH, bdays=[("Mia Muster", "06.12.2015")])
        self.assertEqual(("geburtstag", "geburtstag"), (b.key, b.ornament))

    def test_advent_daily_images(self):
        ornament = lambda t: self.at(f"{t} 10:00", self.XMAS).ornament
        self.assertEqual(["advent1", "schneemann", "advent2", "schlitten", "advent3", "lebkuchen", "advent4", "schneemann", "geschenk"],
                         [ornament(t) for t in ("2026-11-29", "2026-11-30", "2026-12-06", "2026-12-07", "2026-12-13", "2026-12-15", "2026-12-20", "2026-12-22", "2026-12-23")])
        self.assertEqual("zuckerstange", ornament("2026-12-05"))
        self.assertEqual("stiefel", ornament("2027-12-06"))                       # Nikolaus (Montag), kein Adventsonntag
        self.assertEqual("advent2", ornament("2026-12-06"))                       # Nikolaus am Adventsonntag: Kranz
        self.assertEqual(("krippe", "stechpalme"), (ornament("2028-12-24"), ornament("2028-12-23")))   # 4. Advent = Heiligabend
        self.assertEqual("advent1", ornament("2028-12-03"))
        for y in (2026, 2027, 2028, 2029):                                        # jeden Tag ein anderes Bild
            first = feste.advent_sunday(y, 1)
            days = [first + dt.timedelta(days=i) for i in range((dt.date(y, 12, 23) - first).days + 1)]
            names = [self.at(f"{d.isoformat()} 10:00", self.XMAS).ornament for d in days]
            self.assertTrue(all(a != b for a, b in zip(names, names[1:])), (y, names))

    def test_festival_from_old_list(self):
        self.assertEqual("chanukka", feste.festival_from_list(["chanukka", "weihnachten"]))
        self.assertEqual("ramadan", feste.festival_from_list(["zuckerfest"]))
        self.assertEqual("", feste.festival_from_list([]))
        self.assertEqual("", feste.festival_from_list(["ostern"]))

    def test_config_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp, "config.json")
            f.write_text(json.dumps({"accounts": [], "theme": "saisonal", "festivals": ["zuckerfest", "ramadan"]}), "utf-8")
            with mock.patch.object(sp, "CONFIG_FILE", f):
                cfg = sp.load_config()
            self.assertEqual("ramadan", cfg.festival)
            self.assertFalse(hasattr(cfg, "festivals"))

    def test_birthday_formats(self):
        self.assertEqual((6, 12, 0), feste.parse_birthday("6.12"))
        self.assertIsNone(feste.parse_birthday("31.02."))
        hits = feste.birthday_today([("Leo", "29.02.2016")], dt.date(2027, 2, 28))
        self.assertEqual([("Leo", 11)], hits)

    def test_all_ornaments_exist(self):
        for n in ["winter", "fruehling", "sommer", "herbst", "weihnachten", "ramadan", "zuckerfest", "geburtstag", "neujahr"] + [f"chanukka{i}" for i in range(1, 9)] + [f"advent{i}" for i in range(1, 5)] + ["krippe", "engel", "stern", "stiefel"] + list(feste.ADVENT_MOTIVE):
            self.assertIsNotNone(sp.decor_path(n), n)


class HttpsOnly(unittest.TestCase):
    """SI-5: http:// wird abgelehnt."""

    def setUp(self):
        self.addCleanup(setattr, u, "ALLOW_LOCAL_HTTP", u.ALLOW_LOCAL_HTTP)

    def test_http_server_rejected(self):
        for local in (False, True):   # auch mit Mock-Schalter nur der eigene Rechner
            u.ALLOW_LOCAL_HTTP = local
            for server in ("http://nessa.webuntis.com", "HTTP://nessa.webuntis.com", "ftp://nessa.webuntis.com",
                           "http://127.0.0.1@nessa.webuntis.com", "http://10.0.2.2:8765"):
                with self.assertRaises(u.UntisError, msg=server) as e:
                    u.Session(server, "gym")
                self.assertIn("https://", str(e.exception))
                with self.assertRaises(u.UntisError, msg=server):
                    u._http("POST", server + "/x", {}, b"")

    def test_local_http_only_in_tests(self):
        u.ALLOW_LOCAL_HTTP = False
        with self.assertRaises(u.UntisError):
            u.Session("http://127.0.0.1:8765", "gym")
        self.assertEqual("https://nessa.webuntis.com", u.Session("nessa.webuntis.com", "gym").base)


class PrivateFiles(unittest.TestCase):
    """SI-6: Ordner 0700, Dateien 0600, unabhängig von der umask."""

    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o000))

    def mode(self, p: Path) -> int:
        return stat.S_IMODE(p.stat().st_mode)

    def test_new_files(self):
        acc = sp.Account("a1", "nessa.webuntis.com", "gym", "eltern")
        with sandbox():
            sp.save_config(sp.Config(accounts=[acc]))
            sp.save_state(acc, u.AccountData())
            sp.refresh_all(sp.Config())
            self.assertEqual([0o700, 0o700], [self.mode(sp.CONFIG_DIR), self.mode(sp.CACHE_DIR)])
            self.assertEqual([0o600, 0o600], [self.mode(sp.CONFIG_FILE), self.mode(sp.state_file(acc))])
            sp.write_private(sp.LOCK_FILE, "1")
            self.assertEqual(0o600, self.mode(sp.LOCK_FILE))

    def test_existing_files_are_tightened(self):
        with sandbox():
            for p in (sp.CONFIG_FILE, sp.CACHE_DIR / "state-a1.json"):
                p.parent.mkdir(parents=True)
                p.write_text("{}")
                self.assertEqual(0o666, self.mode(p))
            with contextlib.redirect_stdout(io.StringIO()):
                sp.main(["list-widgets"])
            self.assertEqual([0o700, 0o600], [self.mode(sp.CONFIG_DIR), self.mode(sp.CONFIG_FILE)])
            self.assertEqual([0o700, 0o600], [self.mode(sp.CACHE_DIR), self.mode(sp.CACHE_DIR / "state-a1.json")])


FAKE_CURL = """#!/bin/sh
out=""
while [ $# -gt 0 ]; do
  case "$1" in -o) out=$2; shift 2;; --proto) shift 2;; -*) shift;; *) url=$1; shift;; esac
done
case "$url" in *api.github.com*) f=$FAKE_SITE/release.json;; *) f=$FAKE_SITE/${url##*/};; esac
[ -f "$f" ] || exit 22
if [ -n "$out" ]; then cat "$f" > "$out"; else cat "$f"; fi
"""


class Installer(unittest.TestCase):
    """SI-9: get.sh installiert nur mit bestandener Prüfsumme."""

    def run_get(self, sums="richtig", sha256sum=True):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            bin_dir, site = d / "bin", d / "site"
            bin_dir.mkdir()
            site.mkdir()
            tools = ["sh", "cat", "grep", "head", "sed", "mktemp", "rm", "tar", "gzip", "id"]
            for t in tools + (["sha256sum"] if sha256sum else []):
                (bin_dir / t).symlink_to(shutil.which(t))
            (bin_dir / "python3").symlink_to(sys.executable)
            for name, body in (("curl", FAKE_CURL), ("conky", "#!/bin/sh\n"), ("secret-tool", "#!/bin/sh\n")):
                (bin_dir / name).write_text(body)
                (bin_dir / name).chmod(0o755)
            pkg = "stundenplan-widget-linux-9.9.9"
            (d / pkg / "linux").mkdir(parents=True)
            (d / pkg / "linux" / "install.sh").write_text(f"echo installiert > '{d}/installiert'\n")
            subprocess.run(["tar", "-C", d, "-czf", site / f"{pkg}.tar.gz", pkg], check=True)
            (site / "release.json").write_text(
                f'{{"browser_download_url": "https://example.invalid/dl/{pkg}.tar.gz"}}\n')
            if sums:
                digest = hashlib.sha256((site / f"{pkg}.tar.gz").read_bytes()).hexdigest()
                (site / "SHA256SUMS.txt").write_text(f"{digest if sums == 'richtig' else '0' * 64}  {pkg}.tar.gz\n")
            r = subprocess.run([shutil.which("sh"), HERE / "get.sh"], capture_output=True, text=True,
                               env={"PATH": str(bin_dir), "FAKE_SITE": str(site), "HOME": str(d)},
                               start_new_session=True, stdin=subprocess.DEVNULL)
            return r.returncode, r.stdout + r.stderr, (d / "installiert").exists()

    def test_with_matching_checksum(self):
        code, out, installed = self.run_get()
        self.assertEqual((0, True), (code, installed), out)

    def test_aborts_without_checksum(self):
        for kwargs, message in ((dict(sums=None), "ließ sich nicht laden"), (dict(sums="falsch"), "stimmt nicht"),
                                (dict(sha256sum=False), "sha256sum fehlt")):
            code, out, installed = self.run_get(**kwargs)
            self.assertEqual((1, False), (code, installed), out)
            self.assertIn(message, out)


OLD_CONKYRC = """conky.config = {
    alignment = 'top_right',
    gap_x = 40,
    gap_y = 70,
    minimum_width = 320,
}
conky.text = [[
${execpi 60 python3 '/x/stundenplan.py' conky --font 'DejaVu Sans' --width 320}
]]
"""


class Widgets(unittest.TestCase):
    """Mehrere Widgets: freier Platz statt übereinander, Übernahme alter Dateien, Neuladen nach dem Speichern."""

    def setUp(self):
        self.sb = sandbox()
        self.dir = self.sb.__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)
        self.env = mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""})   # kein echtes Conky
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_free_place_next_to_each_other(self):
        cfg = sp.Config()
        a = sp.add_widget(cfg, "uebersicht")
        b = sp.add_widget(cfg, "stundenplan")
        c = sp.add_widget(cfg, "tests", position="bottom_right")
        d = sp.add_widget(cfg, "hausuebungen", position="top_left")
        self.assertEqual([40, 416, 792, 40], [a.gapX, b.gapX, c.gapX, d.gapX])
        self.assertIn("gap_x = 416,", b.file.read_text())
        self.assertTrue((sp.AUTOSTART_DIR / "stundenplan-widget-stundenplan.desktop").exists())
        self.assertEqual(["uebersicht", "stundenplan", "tests", "hausuebungen"],
                         [w.name for w in sp.load_config().widgets])

    def test_change_corner_and_remove(self):
        cfg = sp.Config()
        a = sp.add_widget(cfg, "uebersicht")
        b = sp.add_widget(cfg, "stundenplan", position="top_left")
        sp.update_widget(cfg, b, position="bottom_right")
        self.assertEqual(416, b.gapX)                   # rechts ist der erste Platz belegt
        self.assertIn("alignment = 'bottom_right'", b.file.read_text())
        sp.remove_widget(cfg, a)
        self.assertFalse(a.file.exists())
        self.assertEqual(["stundenplan"], [w.name for w in sp.load_config().widgets])
        c = sp.add_widget(cfg, "tests")
        self.assertEqual(40, c.gapX)                    # frei gewordener Platz wird wieder genutzt

    def test_adopt_old_files(self):
        """bis 2.0.0-beta: stundenplan.conkyrc aus install.sh und add-widget-Dateien, alle auf derselben Stelle."""
        sp.widgets_dir().mkdir(parents=True)
        sp.legacy_widget_file().write_text(OLD_CONKYRC)
        (sp.widgets_dir() / "uebersicht.conkyrc").write_text(sp.conky_text(sp.Widget("uebersicht", kind="Mia Maier")))
        sp.AUTOSTART_DIR.mkdir(parents=True)
        (sp.AUTOSTART_DIR / "stundenplan-widget.desktop").write_text("[Desktop Entry]\n")
        sp.save_config(sp.Config())
        cfg = sp.load_config_with_widgets()
        self.assertEqual([("stundenplan", "stundenplan", "alle", 40), ("uebersicht", "uebersicht", "Mia Maier", 416)],
                         [(w.name, w.widget, w.kind, w.gapX) for w in cfg.widgets])
        self.assertFalse(sp.legacy_widget_file().exists())
        self.assertFalse((sp.AUTOSTART_DIR / "stundenplan-widget.desktop").exists())
        self.assertIn("gap_x = 416,", (sp.widgets_dir() / "uebersicht.conkyrc").read_text())
        self.assertEqual(2, len(sp.load_config().widgets))   # gespeichert, beim nächsten Mal nichts mehr zu tun

    def test_layouts(self):
        """Zeile, Spalte, Block: 24 px sichtbarer Abstand; Fenster = Inhalt + 32 px breit."""
        cfg = sp.Config()
        ws = [sp.Widget(n, width=320) for n in ("a", "b", "c")]
        cfg.widgets = ws
        h = {"a": 300, "b": 500, "c": 200}
        cfg.layout, cfg.layoutSide = "zeile", "rechts"
        sp.arrange(cfg, h)
        self.assertEqual([("top_right", 40, 70), ("top_right", 416, 70), ("top_right", 792, 70)],
                         [(w.position, w.gapX, w.gapY) for w in ws])
        cfg.layout, cfg.layoutSide = "spalte", "links"
        sp.arrange(cfg, h)
        self.assertEqual([("top_left", 40, 70), ("top_left", 40, 394), ("top_left", 40, 918)],
                         [(w.position, w.gapX, w.gapY) for w in ws])
        cfg.layout, cfg.layoutSide, cfg.layoutColumns = "block", "rechts", 2
        sp.arrange(cfg, h)            # Zeile 1: a, b (höher: 500); Zeile 2: c
        self.assertEqual([(40, 70), (416, 70), (40, 594)], [(w.gapX, w.gapY) for w in ws])
        cfg.layout, cfg.layoutSide = "zeile", "mitte"
        sp.arrange(cfg, h)            # Gesamtbreite 3 × 352 + 2 × 24 = 1104, Mitte bei 552
        self.assertEqual([376, 0, -376], [w.gapX for w in ws])   # positiv = nach links (Conky)
        cfg.layout, cfg.layoutSide = "spalte", "rechts"
        sp.arrange(cfg, h, screen=(2560, 1000))   # c passt nicht mehr darunter: zweite Spalte
        self.assertEqual([(40, 70), (40, 394), (416, 70)], [(w.gapX, w.gapY) for w in ws])
        cfg.layout = "zeile"
        sp.arrange(cfg, h, screen=(900, 1440))    # nur zwei passen nebeneinander
        self.assertEqual([(40, 70), (416, 70), (40, 594)], [(w.gapX, w.gapY) for w in ws])

    def test_layout_applies_and_follows_content(self):
        cfg = sp.Config()
        a = sp.add_widget(cfg, "uebersicht")
        b = sp.add_widget(cfg, "tests", height=300)
        sp.set_layout(cfg, "spalte", "rechts")
        ha = sp.widget_height(cfg, {}, a, sp.now())
        self.assertEqual(70 + ha + 24, b.gapY)
        self.assertIn(f"gap_y = {70 + ha + 24},", b.file.read_text())
        self.assertIn("minimum_height = 268,", b.file.read_text())        # 300 − 32
        self.assertIn("--height 300", b.file.read_text())
        self.assertEqual(0, sp.apply_layout(cfg))                          # unverändert: nichts neu schreiben
        sp.set_layout(cfg, "frei")
        self.assertEqual([("top_right", 40), ("top_right", 416)], [(w.position, w.gapX) for w in cfg.widgets])

    def test_fixed_height_cuts_whole_entries(self):
        o = sp.Out("DejaVu Sans", 320, max_height=150)
        o.header("Tests", "Mo")
        for i in range(10):
            o.item("", "Mo", f"Fach {i}", "", f"Text {i}")
        o.add("${alignr}Stand 10:00")
        text = o.text()
        self.assertLessEqual(sp.text_height(text.split("\n")), 150)
        self.assertIn("weitere", text)
        n = int(text.split("… und ")[1].split()[0])
        self.assertEqual(10, n + sum(f"Fach {i}" in text for i in range(10)))   # nur ganze Einträge
        self.assertTrue(text.rstrip().endswith("Stand 10:00"))

    def test_upgrade_moves_overlapping_widgets_apart(self):
        cfg = sp.Config(widgets=[sp.Widget("a", gapX=40), sp.Widget("b", gapX=380), sp.Widget("c", gapX=720)])
        sp.save_config(cfg, reload=False)
        sp.main(["upgrade"])
        self.assertEqual([40, 416, 792], [w.gapX for w in sp.load_config().widgets])
        self.assertIn("gap_x = 792,", (sp.widgets_dir() / "c.conkyrc").read_text())

    def test_child_name_is_quoted_for_the_shell(self):
        import shlex
        cfg = sp.Config()
        w = sp.add_widget(cfg, "tests", kind="D'Ang; rm -rf ~")
        self.assertRegex(w.name, r"^[a-z0-9_-]+$")      # steht in Dateiname und Autostart-Zeile
        line = next(ln for ln in w.file.read_text().splitlines() if "texeci" in ln)
        args = shlex.split(line[line.index("python3"):line.index("}${catp ")])
        self.assertEqual("D'Ang; rm -rf ~", args[args.index("-k") + 1])
        self.assertEqual("D'Ang; rm -rf ~", sp._read_conkyrc(w.name, w.file).kind)

    def fake_conky(self, files):
        """Laufende „Conkys“ für diese Dateien: melden Start (.bereit) und Ende (.ende); ein neu gestartetes
        hinterlässt .neu (conky -c DATEI). Gibt eine Funktion zum Warten auf eine Datei zurück."""
        bin_dir = Path(os.environ["PATH"].split(os.pathsep)[0])
        (bin_dir / "conky").write_text(f"#!{sys.executable}\nimport sys, time\n"
                                       "open(sys.argv[2] + '.neu', 'w').write(str(time.time()))\n")
        (bin_dir / "conky").chmod(0o755)
        code = ("import signal, sys, time\n"
                "signal.signal(signal.SIGTERM, lambda *a: (open(sys.argv[1] + '.ende', 'w').write(str(time.time())),"
                " sys.exit(0)))\n"
                "open(sys.argv[1] + '.bereit', 'w').close()\n"
                "time.sleep(10)\n")
        procs = [subprocess.Popen(["conky", "-c", code, str(f)], executable=sys.executable) for f in files]

        def stop():
            for pr in procs:
                pr.kill()
                pr.wait()
        self.addCleanup(stop)

        def wait_for(path):
            for _ in range(100):
                if Path(path).exists():
                    return True
                time.sleep(0.05)
            return False
        self.assertTrue(all(wait_for(f"{f}.bereit") for f in files))
        return wait_for

    def test_saving_draws_new_content_without_restart(self):
        """Namen, Design, frische Daten: das Widget liest seinen Inhalt aus einer Datei (catp) – kein Neustart, kein
        leeres Fenster."""
        cfg = sp.Config()
        mine = sp.add_widget(cfg, "uebersicht")
        text = mine.file.read_text()
        out = sp.output_file(mine.name)
        self.assertIn(f"${{catp {out}}}", text)
        self.assertIn("update_interval = 2,", text)
        wait_for = self.fake_conky([mine.file])
        cfg.shortNames = True
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(sp, "systemd_user", return_value=False):
            sp.save_config(cfg)
        self.assertIn("Noch nicht eingerichtet", out.read_text())   # Inhalt geschrieben …
        self.assertFalse(wait_for(f"{mine.file}.ende"))             # … und das Widget läuft weiter
        self.assertFalse(Path(f"{mine.file}.neu").exists())

    def test_new_colors_restart_seamlessly(self):
        """Hintergrund und Position liest Conky nur beim Start: erst steht das neue Fenster, dann geht das alte –
        und nur dieses Widget, fremde Conkys bleiben unberührt."""
        cfg = sp.Config()
        mine = sp.add_widget(cfg, "uebersicht")
        other = self.dir / "fremd.conkyrc"
        other.write_text("")
        wait_for = self.fake_conky([mine.file, other])
        mine.theme = "hell"
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(sp, "systemd_user", return_value=False):
            sp.save_config(cfg)
        self.assertTrue(wait_for(f"{mine.file}.neu"))        # neuer gestartet: conky -c DATEI
        self.assertTrue(wait_for(f"{mine.file}.ende"))       # alter Prozess beendet …
        self.assertLess(float(Path(f"{mine.file}.neu").read_text()), float(Path(f"{mine.file}.ende").read_text()))
        self.assertFalse(Path(f"{other}.ende").exists())     # … aber erst danach; der fremde läuft

    @unittest.skipUnless(REAL_CONKY, "ohne Conky")
    def test_long_content_fits_the_buffer(self):
        """catp schneidet ab, was nicht in text_buffer_size passt: der Puffer reicht für ein langes Widget."""
        out = self.dir / "lang.txt"
        lines = [f"${{color1}}Zeile {i}${{font DejaVu Sans:size=9}} {'x' * 120}${{font}}${{color}}" for i in range(150)]
        out.write_text("\n".join(lines + ["ENDE"]))
        buf = sp._template_lines("text_buffer_size", "max_user_text")
        rc = self.dir / "lang.conkyrc"
        rc.write_text("conky.config = { out_to_x = false, out_to_console = true, total_run_times = 1,\n"
                      f"{buf}}}\nconky.text = [[\n${{catp {out}}}\n]]\n")
        self.assertGreater(out.stat().st_size, 16000)
        r = subprocess.run([REAL_CONKY, "-c", str(rc)], capture_output=True, text=True, timeout=30)
        self.assertIn("ENDE", r.stdout)

    def test_upgrade_restarts_widget_that_crashed_on_reload(self):
        """Ein Update ändert die Dateien laufender Widgets; stürzt ein Conky dabei ab, startet es trotzdem wieder."""
        cfg = sp.Config()
        w = sp.add_widget(cfg, "uebersicht")
        alive = {w.file: [4711]}
        started = []

        def launch(f):
            started.append(f)
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), \
                mock.patch.object(sp, "_conky_pids", side_effect=lambda fs: alive.pop(fs[0], [])), \
                mock.patch.object(sp, "launch_conky", side_effect=launch), mock.patch.object(sp, "SWAP_OVERLAP", 0), \
                mock.patch.object(sp, "can_start_conky", return_value=True), \
                mock.patch.object(sp, "restart_widgets", wraps=sp.restart_widgets) as restart:
            sp.main(["upgrade"])
            restart.assert_called_once()
            self.assertEqual([w.file], restart.call_args.kwargs["ensure"])
            for t in __import__("threading").enumerate():
                if t.name == "widgets-tauschen":
                    t.join()
        self.assertEqual([w.file], started)   # lief vorher, lief beim Neustart nicht mehr: gestartet

    def test_upgrade_reads_content_from_file(self):
        """Alte Dateien (execpi) lesen nach dem Update ihren Inhalt aus der Datei; eigene Zeilen bleiben."""
        cfg = sp.Config()
        w = sp.add_widget(cfg, "tests", kind="Max")
        new = w.file.read_text()
        old = new.replace(next(ln for ln in new.splitlines(keepends=True) if "update_interval" in ln), sp.OLD_UPDATE)
        old = old.replace(sp._template_lines("text_buffer_size", "max_user_text"), sp.OLD_BUFFER)
        old = old.replace(sp._template_lines("disable_auto_reload"), "")   # Conky lud selbst neu und stürzte ab
        line = next(ln for ln in old.splitlines() if "texeci" in ln)
        old = old.replace(line, "${execpi 60 " + line[len("${texeci 60 "):line.index(" --datei ")] + "}")
        w.file.write_text(old)
        self.assertEqual(sp._read_conkyrc(w.name, w.file).kind, "Max")
        self.assertFalse(sp.render_widget_file(w.file))      # alt: neuer Inhalt nur mit Neustart
        self.assertTrue(sp.adopt_text_line(w.file))
        self.assertTrue(sp.adopt_buffer(w.file))
        self.assertTrue(sp.adopt_auto_reload(w.file))
        self.assertEqual(new, w.file.read_text())
        self.assertFalse(sp.adopt_buffer(w.file))
        self.assertFalse(sp.adopt_auto_reload(w.file))
        self.assertTrue(sp.render_widget_file(w.file))
        self.assertTrue(sp.output_file(w.name).exists())
        w.file.write_text(old.replace("execpi 60", "execpi 30"))   # von Hand geändert: bleibt
        self.assertFalse(sp.adopt_text_line(w.file))

    def test_desktop_shown_keeps_widgets(self):
        """„Desktop anzeigen“ (Super+D) minimiert normale Fenster: Widgets sind Docks unter allen Fenstern. Ein Update
        übernimmt das in alte Dateien, ein von Hand gesetzter Typ bleibt."""
        cfg = sp.Config()
        w = sp.add_widget(cfg, "uebersicht")
        text = w.file.read_text()
        self.assertIn("own_window_type = 'dock'", text)
        self.assertIn("below", text)
        w.file.write_text(text.replace(next(ln for ln in text.splitlines(keepends=True) if "own_window_type" in ln),
                                       sp.OLD_WINDOW_TYPE))
        self.assertTrue(sp.adopt_window_type(w.file))
        self.assertEqual(text, w.file.read_text())
        w.file.write_text(text.replace("'dock'", "'desktop'"))
        self.assertFalse(sp.adopt_window_type(w.file))
        self.assertIn("own_window_type = 'desktop'", w.file.read_text())

    def test_widget_gets_own_systemd_unit(self):
        """Ein Widget gehört nicht zum Programm, das es startet (Einstellungsfenster, Terminal): mit systemd startet
        Conky in einer eigenen Einheit, ohne systemd wie bisher direkt."""
        f = self.dir / "uebersicht.conkyrc"
        with mock.patch.object(sp, "systemd_user", return_value=True):
            cmd = sp.conky_command(f)
        self.assertEqual(["systemd-run", "--user", "--scope"], cmd[:3])
        self.assertEqual(["conky", "-c", str(f)], cmd[-3:])
        with mock.patch.object(sp, "systemd_user", return_value=False):
            self.assertEqual(["conky", "-c", str(f)], sp.conky_command(f))


class SettingsApp(unittest.TestCase):
    def test_compiles(self):
        compile((HERE / "einstellungen.py").read_text("utf-8"), "einstellungen.py", "exec")

    def test_install_creates_menu_entry_and_adopts_widgets(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            bin_dir = d / "bin"
            bin_dir.mkdir()
            for t in ("sh", "mkdir", "cp", "chmod", "cat", "dirname", "rm"):
                (bin_dir / t).symlink_to(shutil.which(t))
            (bin_dir / "python3").symlink_to(sys.executable)
            (bin_dir / "git").write_text("#!/bin/sh\necho linux-v2.1.0-3-gabc1234\n")   # Installation aus git
            (bin_dir / "git").chmod(0o755)
            (bin_dir / "secret-tool").write_text("#!/bin/sh\nexit 1\n")
            (bin_dir / "secret-tool").chmod(0o755)
            data = d / ".local" / "share" / "stundenplan-widget"
            data.mkdir(parents=True)
            (data / "stundenplan.conkyrc").write_text(OLD_CONKYRC)
            (d / ".config" / "stundenplan-widget").mkdir(parents=True)
            (d / ".config" / "stundenplan-widget" / "config.json").write_text('{"accounts": []}')
            r = subprocess.run([shutil.which("sh"), HERE / "install.sh"], capture_output=True, text=True,
                               env={"PATH": str(bin_dir), "HOME": str(d)}, stdin=subprocess.DEVNULL)
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            desktop = (d / ".local/share/applications/de.stundenplanwidget.Einstellungen.desktop").read_text()
            self.assertIn(f'Exec=python3 "{data}/einstellungen.py"', desktop)
            self.assertEqual("2.1.0-3-gabc1234", (data / "VERSION").read_text().strip())   # für „Info zu …“
            self.assertTrue((d / ".local/share/icons/hicolor/scalable/apps/stundenplan-widget.svg").exists())
            self.assertTrue((data / "einstellungen.py").exists())
            self.assertFalse((data / "stundenplan.conkyrc").exists())
            self.assertTrue((data / "widgets" / "stundenplan.conkyrc").exists())
            cfg = json.loads((d / ".config" / "stundenplan-widget" / "config.json").read_text())
            self.assertEqual(["stundenplan"], [w["name"] for w in cfg["widgets"]])


@unittest.skipUnless(MOCK, "Mock-Server nicht angegeben")
class AgainstMock(unittest.TestCase):
    def setUp(self):
        urllib.request.urlopen(MOCK + "/_config?examsRest=200").read()

    def test_student_account(self):
        acc = u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim")
        self.assertEqual(1, len(acc.children))
        cd = acc.children[0]
        self.assertEqual((1234, "Max Muster", 71, "8b"), (cd.child.id, cd.child.name, cd.child.classId, cd.child.className))
        self.assertEqual({}, cd.errors)
        self.assertTrue(cd.lessons and all(l.periodFrom for l in cd.lessons))
        self.assertEqual(4, len(cd.homework)); self.assertEqual(1, sum(h.completed for h in cd.homework))
        self.assertEqual(2, len(cd.exams)); self.assertEqual("Mathematik", cd.exams[0].subject)
        self.assertEqual({"absence", "late", "entry"}, {c.kind for c in cd.classreg})   # zwei Abrufe, eine Liste
        self.assertEqual({"news", "message"}, {m.kind for m in acc.messages})
        self.assertEqual("Schulfrei am Freitag", next(m for m in acc.messages if m.kind == "news").subject)
        log = json.loads(urllib.request.urlopen(MOCK + "/_log").read())
        rest = [x for x in log if "/api/rest/" in x["path"] and not x["path"].endswith("app/data")]
        self.assertTrue(rest and all(x["tenant"] == "4711" and x["auth"].startswith("Bearer ") for x in rest[-4:]))

    def test_parent_account_two_children(self):
        acc = u.fetch_account(MOCK, "gym-musterstadt", "eltern", "geheim")
        names = [c.child.name for c in acc.children]
        self.assertEqual(["Max Muster", "Mia Muster"], names)
        mia = acc.children[1]
        self.assertEqual((52, "5a"), (mia.child.classId, mia.child.className))
        self.assertEqual(2, len(mia.homework))            # nur Mias Klasse
        self.assertEqual(["Deutsch"], [e.subject for e in mia.exams])
        self.assertEqual(["entry"], [c.kind for c in mia.classreg])
        self.assertTrue(all(l.className == "5a" for l in mia.lessons))

    def test_exam_fallback_to_legacy(self):
        urllib.request.urlopen(MOCK + "/_config?examsRest=403").read()
        try:
            acc = u.fetch_account(MOCK, "gym-musterstadt", "eltern", "geheim")
        finally:
            urllib.request.urlopen(MOCK + "/_config?examsRest=200").read()
        self.assertEqual(["Deutsch"], [e.subject for e in acc.children[1].exams])
        self.assertEqual(2, len(acc.children[0].exams))
        self.assertNotIn("exams", acc.children[0].errors)

    def test_classreg_method_missing(self):
        urllib.request.urlopen(MOCK + "/_config?classreg=0").read()
        try:
            acc = u.fetch_account(MOCK, "gym-musterstadt", "eltern", "geheim")
        finally:
            urllib.request.urlopen(MOCK + "/_config?classreg=1").read()
        self.assertEqual(u.CLASSREG_NOT_OFFERED, acc.children[0].errors["classreg"])
        self.assertNotIn("absences", acc.children[0].errors)    # Abwesenheiten kommen trotzdem

    def test_bad_login(self):
        with self.assertRaises(u.UntisError) as e:
            u.fetch_account(MOCK, "gym-musterstadt", "eltern", "falsch")
        self.assertEqual(-8504, e.exception.code)

    def test_school_search(self):
        r = u.search_schools("muster", [MOCK + "/schoolquery2"])
        self.assertEqual("gym-musterstadt", r[0]["loginName"])

    def test_cli_render_all_widgets(self):
        with sandbox():
            cfg = sp.Config(accounts=[sp.Account("a1", MOCK, "gym-musterstadt", "eltern")])
            sp.save_config(cfg)
            sp.store_password(cfg.accounts[0], "geheim")
            sp.refresh_all(sp.load_config(), force=True)
            states = {a.id: sp.load_state(a) for a in cfg.accounts}
            self.assertEqual(2, len(states["a1"].children))
            now = dt.datetime.now()
            for w in ("timetable", "homework", "exams", "classreg", "absences", "messages", "all", "overview"):
                for kid in ("alle", "mia", "1234"):
                    out = sp.render(cfg, states, w, kid, now)
                    self.assertTrue(out.strip(), (w, kid))
                    self.assertNotIn("Kein passendes Kind", out)
            self.assertIn("Mia Muster", sp.render(cfg, states, "homework", "mia", now))
            self.assertIn("Elternabend", sp.render_plain(cfg, states, "messages", "alle", now))
            self.assertIn("Klassenbucheinträge", sp.render_plain(cfg, states, "all", "1234", now, ["classreg"]))
            ov = sp.render_plain(cfg, states, "overview", "alle", now)
            self.assertIn("Elternabend", ov); self.assertIn("Schulfrei", ov)
            self.assertEqual(["Max", "Mia"], [k.name.split()[0] for k in sp.select_kids(sp.all_kids(cfg, states), "alle")])
            self.assertEqual(2, len(sp.select_kids(sp.all_kids(cfg, states), "Muster")))


if __name__ == "__main__":
    unittest.main()
