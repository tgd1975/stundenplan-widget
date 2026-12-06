"""Tests für linux/untis.py und linux/stundenplan.py.
Start: python3 -m unittest linux/test_stundenplan.py
Mit laufendem Mock-Server (tools/mock_untis.py) zusätzlich: STUNDENPLAN_MOCK=http://127.0.0.1:8765
"""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import untis as u  # noqa: E402
import stundenplan as sp  # noqa: E402

FIX = HERE.parent / "android" / "app" / "src" / "test" / "resources"
MOCK = os.environ.get("STUNDENPLAN_MOCK")


def lessons():
    tt = json.loads((FIX / "timetable.json").read_text("utf-8"))["result"]
    tg = json.loads((FIX / "timegrid.json").read_text("utf-8"))["result"]
    grid = [(d["day"], x["name"], x["startTime"], x["endTime"]) for d in tg for x in d["timeUnits"]]
    return u.apply_timegrid([u.parse_lesson(x) for x in tt], grid)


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
        self.assertIn("1. Std", items[1].title)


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
        self.assertEqual({"absence", "late", "entry"}, {c.kind for c in cd.classreg})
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

    def test_bad_login(self):
        with self.assertRaises(u.UntisError) as e:
            u.fetch_account(MOCK, "gym-musterstadt", "eltern", "falsch")
        self.assertEqual(-8504, e.exception.code)

    def test_school_search(self):
        r = u.search_schools("muster", [MOCK + "/schoolquery2"])
        self.assertEqual("gym-musterstadt", r[0]["loginName"])

    def test_cli_render_all_widgets(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["XDG_CONFIG_HOME"] = d + "/c"; os.environ["XDG_CACHE_HOME"] = d + "/k"
            for mod_attr, sub in (("CONFIG_DIR", "c"), ("CACHE_DIR", "k")):
                setattr(sp, mod_attr, Path(d) / sub / sp.APP)
            sp.CONFIG_FILE, sp.SECRET_FILE, sp.LOCK_FILE = sp.CONFIG_DIR / "config.json", sp.CONFIG_DIR / "password", sp.CACHE_DIR / "refresh.lock"
            cfg = sp.Config(accounts=[sp.Account("a1", MOCK, "gym-musterstadt", "eltern")])
            sp.save_config(cfg)
            sp._write_secret_file({cfg.accounts[0].secret_key: "geheim"})
            sp.refresh_all(sp.load_config(), force=True)
            states = {a.id: sp.load_state(a) for a in cfg.accounts}
            self.assertEqual(2, len(states["a1"].children))
            now = dt.datetime.now()
            for w in ("timetable", "homework", "exams", "classreg", "all", "overview"):
                for kid in ("alle", "mia", "1234"):
                    out = sp.render(cfg, states, w, kid, now)
                    self.assertTrue(out.strip(), (w, kid))
                    self.assertNotIn("Kein passendes Kind", out)
            self.assertIn("Mia Muster", sp.render(cfg, states, "homework", "mia", now))
            ov = sp.render_plain(cfg, states, "overview", "alle", now)
            self.assertIn("Elternabend", ov); self.assertIn("Schulfrei", ov)
            self.assertEqual(["Max", "Mia"], [k.name.split()[0] for k in sp.select_kids(sp.all_kids(cfg, states), "alle")])
            self.assertEqual(2, len(sp.select_kids(sp.all_kids(cfg, states), "Muster")))


if __name__ == "__main__":
    unittest.main()
