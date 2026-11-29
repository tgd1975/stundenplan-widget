"""Tests für stundenplan.py. Start: python3 -m unittest linux/test_stundenplan.py
Mit laufendem Mock-Server (tools/mock_untis.py) zusätzlich: STUNDENPLAN_MOCK=http://127.0.0.1:8765
"""
import datetime as dt
import json
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stundenplan as sp  # noqa: E402

FIX = HERE.parent / "android" / "app" / "src" / "test" / "resources"


def lessons():
    tt = json.loads((FIX / "timetable.json").read_text("utf-8"))["result"]
    tg = json.loads((FIX / "timegrid.json").read_text("utf-8"))["result"]
    grid = [(d["day"], u["name"], u["startTime"], u["endTime"]) for d in tg for u in d["timeUnits"]]
    return sp.apply_timegrid([sp.parse_lesson(x) for x in tt], grid)


class DayLogic(unittest.TestCase):
    L = lessons()

    def at(self, *a):
        return sp.pick_day(self.L, dt.datetime(*a))

    def test_morning_today(self):
        v = self.at(2026, 11, 30, 7, 0)
        self.assertTrue(v.is_today); self.assertEqual("Heute", v.title); self.assertEqual(5, len(v.lessons))

    def test_switch_after_last_lesson(self):
        self.assertTrue(self.at(2026, 11, 30, 15, 29).is_today)
        v = self.at(2026, 11, 30, 15, 30)
        self.assertEqual(("Morgen", "Di, 01.12."), (v.title, v.date_text))

    def test_cancelled_last_lesson_ignored(self):
        self.assertTrue(self.at(2026, 12, 3, 11, 19).is_today)
        self.assertEqual("Morgen", self.at(2026, 12, 3, 11, 20).title)

    def test_friday_to_monday(self):
        v = self.at(2026, 12, 4, 12, 25)
        self.assertEqual(("Montag", dt.date(2026, 12, 7)), (v.title, v.date))

    def test_nothing_after_range(self):
        self.assertIsNone(self.at(2026, 12, 13, 9, 0))

    def test_merge_and_changes(self):
        mo = self.at(2026, 11, 30, 7, 0).lessons
        self.assertEqual(("1", "2", 800, 930), (mo[0].periodFrom, mo[0].periodTo, mo[0].start, mo[0].end))
        self.assertTrue(mo[1].cancelled and "Fortbildung" in mo[1].info)
        self.assertTrue(mo[2].roomChanged and mo[2].roomOrg == "101")
        di = self.at(2026, 12, 1, 7, 0).lessons
        self.assertEqual((845, 1035), (di[1].start, di[1].end))
        self.assertTrue(di[1].teacherChanged and di[1].teacherOrg == "WEB")

    def test_urls(self):
        self.assertEqual("https://nessa.webuntis.com", sp.normalize_server("https://nessa.webuntis.com/WebUntis/?school=x#/a"))
        self.assertEqual("https://nessa.webuntis.com", sp.normalize_server("nessa.webuntis.com"))
        self.assertEqual("gym abc-x", sp.school_from_url("https://n.webuntis.com/WebUntis/?school=gym+abc%2Dx#/b"))

    def test_conky_escapes_dollar(self):
        cfg = sp.Config(server="x", school="y", user="z")
        l = sp.Lesson(20261130, 800, 845, "M", "Mathe $pezial", room="R$1")
        out = sp.render_conky(cfg, {"lessons": [l], "fetchedAt": 0}, dt.datetime(2026, 11, 30, 7, 0))
        self.assertIn("Mathe $$pezial", out)
        self.assertIn("R$$1", out)
        self.assertNotIn("$p", out.replace("$$p", ""))


@unittest.skipUnless(os.environ.get("STUNDENPLAN_MOCK"), "Mock-Server nicht angegeben")
class AgainstMock(unittest.TestCase):
    def test_fetch_and_errors(self):
        mock = os.environ["STUNDENPLAN_MOCK"]
        cfg = sp.Config(server=mock, school="gym-musterstadt", user="max")
        got = sp.fetch(cfg, "geheim", dt.date(2026, 11, 30))
        self.assertEqual(60, len(got)); self.assertTrue(all(l.periodFrom for l in got))
        with self.assertRaises(sp.UntisError) as e:
            sp.fetch(cfg, "falsch")
        self.assertEqual(-8504, e.exception.code)
        with self.assertRaises(sp.UntisError) as e:
            sp.fetch(sp.Config(server=mock, school="nix", user="max"), "geheim")
        self.assertEqual(-8500, e.exception.code)
        with self.assertRaises(sp.UntisError) as e:
            sp.fetch(sp.Config(server="http://127.0.0.1:1", school="a", user="b"), "c")
        self.assertEqual(0, e.exception.code)
        os.environ["STUNDENPLAN_WIDGET_SEARCH_URL"] = mock + "/schoolquery2"
        self.assertEqual("gym-musterstadt", sp.search_schools("muster")[0]["loginName"])


if __name__ == "__main__":
    unittest.main()
