"""Tests für tools/pr_warten.py mit gestelltem `gh` (kein Netz).  Start: python3 -m unittest -v tools/test_pr_warten.py"""
import json
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pr_warten  # noqa: E402


def checks(*zeilen):
    return "\n".join("\t".join(z) for z in zeilen)


class ChecksTest(unittest.TestCase):
    def test_lesen(self):
        jobs = pr_warten.checks_lesen(checks(("CI", "pass", "5m", "http://x"), ("Emulator", "pending", "0", "http://y")))
        self.assertEqual(jobs, {"CI": ("pass", "5m"), "Emulator": ("pending", "0")})

    def test_gleicher_name_zwei_workflows_der_schlechtere_zaehlt(self):
        jobs = pr_warten.checks_lesen(checks(("CI", "pass", "1m"), ("CI", "fail", "2m"), ("CI", "pass", "3m")))
        self.assertEqual(jobs["CI"][0], "fail")

    def test_leere_und_kaputte_zeilen(self):
        self.assertEqual(pr_warten.checks_lesen("no checks reported\n\n"), {})

    def test_urteil(self):
        pflicht = ["CI", "Emulator"]
        urteil = lambda *z: pr_warten.urteil(pr_warten.checks_lesen(checks(*z)), pflicht)  # noqa: E731
        self.assertEqual(urteil(("CI", "pass"), ("Emulator", "pass")), "gruen")
        self.assertEqual(urteil(("CI", "pass"), ("Emulator", "skipping")), "gruen")
        self.assertEqual(urteil(("CI", "pass"), ("Emulator", "pending")), "laeuft")
        self.assertEqual(urteil(("CI", "pass")), "laeuft")        # Emulator noch nicht gestartet
        self.assertEqual(urteil(("CI", "fail"), ("Emulator", "pending")), "rot")
        self.assertEqual(urteil(("Android", "fail"), ("CI", "pass"), ("Emulator", "pass")), "gruen")  # nur Pflicht zählt

    def test_rote_jobs(self):
        jobs = pr_warten.checks_lesen(checks(("B", "fail"), ("A", "cancel"), ("C", "pass")))
        self.assertEqual(pr_warten.rote_jobs(jobs), ["A", "B"])


class WartenPrTest(unittest.TestCase):
    def lauf(self, antworten, **kw):
        """antworten: Ausgaben von `gh pr checks` nacheinander; `gh pr view` meldet OPEN."""
        folge = iter(antworten)

        def gh(*args):
            return (0, "OPEN") if args[:2] == ("pr", "view") else (0, next(folge))
        with mock.patch.object(pr_warten, "gh", gh), mock.patch.object(pr_warten.time, "sleep"), \
                redirect_stdout(StringIO()) as aus:
            code = pr_warten.warten_pr("7", pr_warten.PFLICHT, 1, 1e12, kw.get("einmal", False))
        return code, aus.getvalue()

    def test_gruen_nach_warten(self):
        code, aus = self.lauf([checks(("CI", "pending"), ("Emulator", "pending")),
                               checks(("CI", "pass"), ("Emulator", "pass"))])
        self.assertEqual(code, 0)
        self.assertIn("FERTIG grün", aus)

    def test_rot(self):
        code, aus = self.lauf([checks(("CI", "fail"), ("Emulator", "pending"), ("Linux", "fail"))])
        self.assertEqual(code, 1)
        self.assertIn("FERTIG rot", aus)
        self.assertIn("CI, Linux", aus)

    def test_einmal_laeuft_noch(self):
        code, aus = self.lauf([checks(("CI", "pass"), ("Emulator", "pending"))], einmal=True)
        self.assertEqual(code, 4)
        self.assertIn("läuft noch: Emulator", aus)

    def test_gemergter_pull_request(self):
        with mock.patch.object(pr_warten, "gh", lambda *a: (0, "MERGED")), redirect_stdout(StringIO()) as aus:
            code = pr_warten.warten_pr("7", pr_warten.PFLICHT, 1, 1e12, False)
        self.assertEqual(code, 3)
        self.assertIn("merged", aus.getvalue())

    def test_zeit_abgelaufen(self):
        with mock.patch.object(pr_warten, "gh", lambda *a: (0, "OPEN") if a[:2] == ("pr", "view") else
                               (0, checks(("CI", "pending")))), redirect_stdout(StringIO()) as aus:
            code = pr_warten.warten_pr("7", pr_warten.PFLICHT, 1, 0, False)
        self.assertEqual(code, 2)
        self.assertIn("Zeit abgelaufen", aus.getvalue())


class WartenMainTest(unittest.TestCase):
    def lauf(self, laeufe, jobs, einmal=False):
        def gh(*args):
            if args[:2] == ("run", "list"):
                return 0, json.dumps(laeufe)
            return 0, json.dumps({"jobs": jobs})
        with mock.patch.object(pr_warten, "gh", gh), mock.patch.object(pr_warten, "commit_aufloesen", lambda r: "a" * 40), \
                mock.patch.object(pr_warten.time, "sleep"), redirect_stdout(StringIO()) as aus:
            code = pr_warten.warten_main("abc", 1, 1e12, einmal)
        return code, aus.getvalue()

    def test_gruen(self):
        code, aus = self.lauf([{"databaseId": 1, "workflowName": "CI", "status": "completed", "conclusion": "success"}],
                              [{"name": "Mac", "conclusion": "success"}])
        self.assertEqual(code, 0)
        self.assertIn("CI / Mac: success", aus)

    def test_rot(self):
        code, aus = self.lauf([{"databaseId": 1, "workflowName": "CI", "status": "completed", "conclusion": "failure"}],
                              [{"name": "iPhone", "conclusion": "failure"}])
        self.assertEqual(code, 1)
        self.assertIn("CI / iPhone", aus)

    def test_einmal_ohne_lauf(self):
        code, aus = self.lauf([], [], einmal=True)
        self.assertEqual(code, 4)
        self.assertIn("noch kein Lauf", aus)


if __name__ == "__main__":
    unittest.main()
