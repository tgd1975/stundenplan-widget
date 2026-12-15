#!/usr/bin/env python3
"""Tests für tools/ci/abdeckung.py (GU-3): Berichte lesen, Diff, Ratsche, Regel für neuen Code, Ausnahmeliste.

Aufruf: python3 -m unittest tools/test_abdeckung.py
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent / "ci"))
import abdeckung as a  # noqa: E402

KONFIG = {
    "pflicht": {"neuer_code_prozent": 90, "toleranz_prozentpunkte": 0.05},
    "plattformen": {
        "linux": {"name": "Linux", "quellen": ["linux/*.py"], "ohne": ["linux/test_*.py"]},
        "windows": {"name": "Windows", "quellen": ["windows/src/**/*.cs"]},
    },
    "ausnahmen": [{"plattform": "linux", "dateien": ["linux/ui.py"], "grund": "Oberfläche, nur mit Anzeige lauffähig."}],
    "senkungen": [],
}
DATEIEN = ["linux/a.py", "linux/ui.py", "linux/test_a.py", "windows/src/X.cs", "windows/src/sub/Y.cs"]


def bericht(plattform: str, **dateien: tuple[int, int]) -> dict:
    """bericht("linux", **{"linux/a.py": (gedeckt, offen)}) – Zeilen 1..n, erst die gedeckten."""
    return {"plattform": plattform, "dateien": {
        d: {"gedeckt": list(range(1, g + 1)), "offen": list(range(g + 1, g + o + 1))} for d, (g, o) in dateien.items()}}


def rechne(berichte, basis=None, neu=None, pflicht=True, konfig=None, erwartet=(), stille=(), dateien=DATEIEN):
    konfig = konfig or KONFIG
    return a.auswerten({b["plattform"]: b for b in berichte}, list(erwartet), basis, neu, konfig,
                       a.quelldateien(konfig, dateien), list(stille), pflicht)


def zahlen_von(*berichte) -> dict:
    return {"plattformen": {b["plattform"]: a.zahlen(b) for b in berichte}}


class Glob(unittest.TestCase):
    def test_muster(self):
        self.assertTrue(a.glob_regex("li?ux/**").match("linux/a/b.py"))
        self.assertTrue(a.glob_regex("linux/*.py").match("linux/a.py"))
        self.assertFalse(a.glob_regex("linux/*.py").match("linux/sub/a.py"))
        self.assertTrue(a.glob_regex("windows/src/**/*.cs").match("windows/src/X.cs"))
        self.assertTrue(a.glob_regex("windows/src/**/*.cs").match("windows/src/sub/Y.cs"))
        self.assertTrue(a.glob_regex("ios/App/**/*.swift").match("ios/App/A.swift"))
        self.assertFalse(a.glob_regex("linux/*.py").match("linux/a.pyc"))

    def test_quelldateien_ohne_tests(self):
        q = a.quelldateien(KONFIG, DATEIEN)
        self.assertEqual(q["linux"], ["linux/a.py", "linux/ui.py"])
        self.assertEqual(q["windows"], ["windows/src/X.cs", "windows/src/sub/Y.cs"])


class Pfade(unittest.TestCase):
    def test_repo_pfad(self):
        self.assertEqual(a.repo_pfad("/repo/ios/Core/Sources/StundenplanCore/A.swift"), "ios/Core/Sources/StundenplanCore/A.swift")
        self.assertEqual(a.repo_pfad("D:\\a\\stundenplan-widget\\stundenplan-widget\\windows\\src\\Logic.cs"), "windows/src/Logic.cs")
        self.assertEqual(a.repo_pfad("/tmp/build/x86_64/debug/Foo.derived/runner.swift"), None)
        self.assertEqual(a.repo_pfad("linux/untis.py"), "linux/untis.py")
        self.assertEqual(a.repo_pfad("./tools/x.py"), "tools/x.py")


class Lesen(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.p = Path(self.t.name)

    def tearDown(self):
        self.t.cleanup()

    def datei(self, name: str, text: str) -> Path:
        f = self.p / name
        f.write_text(text, encoding="utf-8")
        return f

    def test_coverage_json(self):
        f = self.datei("c.json", json.dumps({"files": {"linux/a.py": {"executed_lines": [1, 2], "missing_lines": [5]}}}))
        self.assertEqual(a.lies_coverage_json(f), {"linux/a.py": {1: True, 2: True, 5: False}})

    def test_jacoco(self):
        f = self.datei("k.xml", '<report><package name="de/x/core"><sourcefile name="Rules.kt">'
                       '<line nr="3" mi="0" ci="4" mb="0" cb="0"/><line nr="4" mi="2" ci="0" mb="0" cb="0"/>'
                       '</sourcefile></package></report>')
        alle = ["android/core/src/main/kotlin/de/x/core/Rules.kt", "android/core/src/test/kotlin/de/x/core/Rules.kt"]
        self.assertEqual(a.lies_jacoco(f, alle), {"android/core/src/main/kotlin/de/x/core/Rules.kt": {3: True, 4: False}})
        with self.assertRaises(SystemExit):   # Datei nicht eindeutig zu finden
            a.lies_jacoco(f, [])

    def test_lcov(self):
        f = self.datei("l.info", "SF:/repo/ios/Core/Sources/StundenplanCore/A.swift\nFNDA:1,x\nDA:1,3\nDA:2,0\nend_of_record\n"
                       "SF:/tmp/build/x/runner.swift\nDA:1,1\nend_of_record\n")
        self.assertEqual(a.lies_lcov(f), {"ios/Core/Sources/StundenplanCore/A.swift": {1: True, 2: False}})

    def test_cobertura_mit_windows_pfad(self):
        f = self.datei("c.xml", '<coverage><sources><source>D:\\a\\w\\w\\windows\\src\\</source></sources><packages><package>'
                       '<classes><class filename="Logic.cs"><lines><line number="1" hits="2"/><line number="2" hits="0"/></lines></class>'
                       '<class filename="Logic.cs"><lines><line number="2" hits="1"/></lines></class></classes></package></packages></coverage>')
        self.assertEqual(a.lies_cobertura(f), {"windows/src/Logic.cs": {1: True, 2: True}})

    def test_einlesen_behaelt_nur_quelldateien(self):
        f = self.datei("c.json", json.dumps({"files": {
            "linux/a.py": {"executed_lines": [1], "missing_lines": []},
            "linux/test_a.py": {"executed_lines": [1], "missing_lines": []}}}))
        b = a.einlesen("linux", "coverage-json", [f], KONFIG, DATEIEN)
        self.assertEqual(list(b["dateien"]), ["linux/a.py"])


class GitUndCli(unittest.TestCase):
    """Mit einem echten, kleinen Git-Repository: Diff, Dateiliste, stille Ausschlüsse und der Aufruf von der Befehlszeile."""

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.p = Path(self.t.name)
        self.alt = os.getcwd()
        os.chdir(self.p)
        self.git("init", "-q")
        (self.p / "linux").mkdir()
        (self.p / "linux" / "a.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
        (self.p / "linux" / "ui.py").write_text("z = 1\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "eins")
        (self.p / "linux" / "a.py").write_text("x = 1\ny = 3\nw = 4\n", encoding="utf-8")
        self.git("commit", "-q", "-am", "zwei")

        patcher = mock.patch.object(a, "konfig_laden", return_value=KONFIG)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        os.chdir(self.alt)
        self.t.cleanup()

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args], check=True, capture_output=True)

    def test_neue_zeilen_und_dateiliste(self):
        self.assertEqual(a.neue_zeilen("HEAD~1", "HEAD"), {"linux/a.py": {2, 3}})
        self.assertEqual(sorted(a.git_dateien()), ["linux/a.py", "linux/ui.py"])

    def test_stille_ausschluesse_werden_gefunden(self):
        (self.p / "linux" / "a.py").write_text("x = 1\ny = 2  # pragma: " + "no cover\n", encoding="utf-8")
        quellen = {"linux": ["linux/a.py", "linux/ui.py", "linux/weg.py"]}
        self.assertEqual(a.stille_ausschluesse(quellen, self.p), ["linux/a.py:2"])

    def lauf(self, *argv) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = a.main(list(argv))
        return code, out.getvalue()

    def test_einlesen_auswerten_tabelle(self):
        (self.p / "cov.json").write_text(json.dumps({"files": {"linux/a.py": {"executed_lines": [1, 2], "missing_lines": [3]}}}))
        (self.p / "k.xml").write_text('<report/>')
        (self.p / "l.info").write_text("SF:linux/a.py\nDA:1,1\nend_of_record\n")
        (self.p / "c.xml").write_text("<coverage><sources/><packages/></coverage>")
        for fmt, datei in (("coverage-json", "cov.json"), ("lcov", "l.info"), ("cobertura", "c.xml"), ("jacoco", "k.xml")):
            code, text = self.lauf("einlesen", "--plattform", "linux", "--format", fmt, "--aus", f"abd/{fmt}.json", datei)
            self.assertEqual(code, 0, fmt)
        with self.assertRaises(SystemExit):
            a.einlesen("linux", "unbekannt", [self.p / "cov.json"], KONFIG, ["linux/a.py"])
        Path("abd/linux.json").write_text((self.p / "abd/coverage-json.json").read_text())
        (self.p / "abd/coverage-json.json").unlink()
        (self.p / "abd/lcov.json").unlink()
        (self.p / "abd/cobertura.json").unlink()
        (self.p / "abd/jacoco.json").unlink()
        # ohne Pflicht: nur Zahlen; die echte Konfiguration kennt linux/a.py (linux/*.py) und verlangt weitere Quelldateien nicht
        code, text = self.lauf("auswerten", "--berichte", "abd", "--zahlen-aus", "zahlen.json", "--bericht-aus", "bericht.md")
        self.assertEqual(code, 0)   # linux/ui.py ist als Ausnahme aufgeführt
        self.assertIn("Nur Zahlen", Path("bericht.md").read_text(encoding="utf-8"))
        code, text = self.lauf("tabelle", "zahlen.json")
        self.assertIn("`linux/a.py`", text)
        # Pflicht mit Vergleichswert und Diff: a.py sinkt nicht, neue Zeilen 2 und 3 (2 gedeckt, 3 offen) = 50 %
        Path("basis.json").write_text(Path("zahlen.json").read_text())
        code, text = self.lauf("auswerten", "--berichte", "abd", "--pflicht", "--basis-zahlen", "basis.json", "--diff", "HEAD~1", "HEAD")
        self.assertIn("Neuer Code linux: 50,0 %", text)
        self.assertEqual(code, 1)


class Diff(unittest.TestCase):
    def test_neue_zeilen(self):
        diff = ("diff --git a/linux/a.py b/linux/a.py\n--- a/linux/a.py\n+++ b/linux/a.py\n"
                "@@ -3,2 +3,3 @@ def f():\n@@ -10 +11 @@\n@@ -20,2 +22,0 @@\n"
                "diff --git a/x b/x\n--- a/x\n+++ /dev/null\n@@ -1,3 +0,0 @@\n")
        self.assertEqual(a.neue_zeilen_aus_diff(diff), {"linux/a.py": {3, 4, 5, 11}})


class Pflicht(unittest.TestCase):
    def test_alles_gut(self):
        b = bericht("linux", **{"linux/a.py": (9, 1), "linux/ui.py": (1, 9)})
        e = rechne([b], basis=zahlen_von(b))
        self.assertEqual(e["fehler"], [])
        self.assertNotIn("linux/ui.py", e["plattformen"]["linux"]["module"])   # ausgenommen, mit Grund
        self.assertEqual(e["plattformen"]["linux"]["ausnahmen"][0]["zeilen"], 10)

    def test_ratsche_lehnt_sinkende_abdeckung_ab(self):
        alt = bericht("linux", **{"linux/a.py": (90, 10)})
        neu = bericht("linux", **{"linux/a.py": (88, 12)})
        e = rechne([neu], basis=zahlen_von(alt))
        self.assertEqual(len(e["fehler"]), 1)
        self.assertIn("Ratsche linux: linux/a.py sinkt von 90,0 % auf 88,0 %", e["fehler"][0])

    def test_ratsche_gleich_oder_besser_ist_ok(self):
        alt = bericht("linux", **{"linux/a.py": (90, 10)})
        for neu in (bericht("linux", **{"linux/a.py": (90, 10)}), bericht("linux", **{"linux/a.py": (95, 5)}),
                    bericht("linux", **{"linux/a.py": (900, 99)})):   # 90,09 %: Zeilen dazu, Quote nicht gesunken
            self.assertEqual(rechne([neu], basis=zahlen_von(alt))["fehler"], [])

    def test_ratsche_toleranz(self):
        alt = bericht("linux", **{"linux/a.py": (1000, 0)})
        neu = bericht("linux", **{"linux/a.py": (1000, 0)})
        neu["dateien"]["linux/a.py"]["offen"] = [2000]    # 99,9 %: 0,1 Punkte weniger, über der Toleranz
        self.assertEqual(len(rechne([neu], basis=zahlen_von(alt))["fehler"]), 1)
        alt2 = bericht("linux", **{"linux/a.py": (3000, 0)})
        neu2 = bericht("linux", **{"linux/a.py": (3000, 0)})
        neu2["dateien"]["linux/a.py"]["offen"] = [9000]   # 99,967 %: 0,033 Punkte, unter der Toleranz
        self.assertEqual(rechne([neu2], basis=zahlen_von(alt2))["fehler"], [])

    def test_ratsche_nur_in_der_pflicht(self):
        alt = bericht("linux", **{"linux/a.py": (90, 10)})
        neu = bericht("linux", **{"linux/a.py": (10, 90)})
        self.assertEqual(rechne([neu], basis=zahlen_von(alt), pflicht=False)["fehler"], [])

    def test_senkung_mit_grund_erlaubt(self):
        konfig = json.loads(json.dumps(KONFIG))
        konfig["senkungen"] = [{"plattform": "linux", "dateien": ["linux/a.py"], "grund": "Der gut getestete Teil ist ausgebaut worden."}]
        alt = bericht("linux", **{"linux/a.py": (90, 10)})
        neu = bericht("linux", **{"linux/a.py": (10, 10)})
        self.assertEqual(rechne([neu], basis=zahlen_von(alt), konfig=konfig)["fehler"], [])

    def test_ohne_vergleichswert_blockiert_nichts(self):
        b = bericht("linux", **{"linux/a.py": (1, 9)})
        e = rechne([b], basis=None)
        self.assertEqual(e["fehler"], [])
        self.assertTrue(e["hinweise"])
        # Plattform fehlt im Vergleichswert: auch das blockiert nicht, es gibt nur einen Hinweis
        e = rechne([b], basis={"plattformen": {"windows": {}}})
        self.assertEqual(e["fehler"], [])
        self.assertIn("fehlt die Plattform linux", e["hinweise"][0])

    def test_neuer_code_unter_90_prozent(self):
        b = bericht("linux", **{"linux/a.py": (95, 5)})     # Zeilen 96..100 offen
        e = rechne([b], neu={"linux/a.py": set(range(91, 101))})   # zehn neue Zeilen, fünf gedeckt
        self.assertEqual(len(e["fehler"]), 1)
        self.assertIn("Neuer Code linux: 50,0 %", e["fehler"][0])
        self.assertEqual(e["plattformen"]["linux"]["neu"]["offen"], {"linux/a.py": [96, 97, 98, 99, 100]})

    def test_neuer_code_ab_90_prozent_und_nicht_messbare_zeilen(self):
        b = bericht("linux", **{"linux/a.py": (95, 5)})
        # 9 von 10 gedeckt (87..96); Zeilen 200+ sind Kommentare/Leerzeilen (nicht messbar) und zählen nicht
        e = rechne([b], neu={"linux/a.py": set(range(87, 97)) | {200, 201}, "linux/ui.py": {1, 2}, "README.md": {1}})
        self.assertEqual(e["fehler"], [])
        self.assertEqual(e["plattformen"]["linux"]["neu"]["gesamt"], 10)

    def test_ohne_neue_messbare_zeilen_ist_ok(self):
        b = bericht("linux", **{"linux/a.py": (9, 1)})
        self.assertEqual(rechne([b], neu={"docs/x.md": {1}})["fehler"], [])

    def test_quelldatei_ohne_messung_braucht_eine_ausnahme(self):
        b = bericht("linux", **{"linux/a.py": (9, 1)})      # linux/b.py fehlt, linux/ui.py ist ausgenommen
        e = rechne([b], dateien=DATEIEN + ["linux/b.py"])
        self.assertEqual(len(e["fehler"]), 1)
        self.assertIn("linux/b.py: nicht gemessen", e["fehler"][0])

    def test_unbekannte_plattform_im_bericht(self):
        e = a.auswerten({"amiga": {"plattform": "amiga", "dateien": {}}}, [], None, None, KONFIG, a.quelldateien(KONFIG, DATEIEN), [], True)
        self.assertIn("amiga: unbekannte Plattform", e["fehler"][0])

    def test_bericht_fehlt_obwohl_der_job_lief(self):
        e = rechne([], erwartet=["linux"])
        self.assertIn("linux: Der Job lief durch, aber es gibt keinen Bericht", e["fehler"][0])

    def test_stille_ausschluesse_im_quelltext(self):
        b = bericht("linux", **{"linux/a.py": (9, 1)})
        e = rechne([b], stille=["linux/a.py:12"])
        self.assertIn("linux/a.py:12", e["fehler"][0])
        for text in ("x = 1  # pragma: no cover", "[ExcludeFromCodeCoverage]", "// LCOV_EXCL_LINE"):
            self.assertTrue(a.STILLE_AUSSCHLUESSE.search(text), text)
        self.assertFalse(a.STILLE_AUSSCHLUESSE.search("print('covered')"))

    def test_ausnahmeliste_wird_geprueft(self):
        konfig = json.loads(json.dumps(KONFIG))
        konfig["ausnahmen"] = [{"plattform": "linux", "dateien": ["linux/gibts_nicht.py"], "grund": "kurz"},
                               {"plattform": "mac", "dateien": ["x"], "grund": "Eine Plattform, die es nicht gibt."}]
        fehler = a.pruefe_konfig(konfig, a.quelldateien(konfig, DATEIEN))
        self.assertTrue(any("ohne Grund" in f for f in fehler))
        self.assertTrue(any("trifft keine Quelldatei" in f for f in fehler))
        self.assertTrue(any("unbekannte Plattform" in f for f in fehler))

    def test_echte_konfiguration_ist_in_ordnung(self):
        konfig = a.konfig_laden()
        self.assertEqual(konfig["pflicht"]["neuer_code_prozent"], 90)
        for e in konfig["ausnahmen"]:
            self.assertGreaterEqual(len(e["grund"]), 15, e)
            self.assertIn(e["plattform"], konfig["plattformen"])


class Sicherheit(unittest.TestCase):
    """TCS-2: Sicherheitsrelevantes hat alle ausführbaren Zeilen gedeckt – auch ohne Vergleichswert und ohne Ratsche."""
    KONF = {**KONFIG, "sicherheit": {"linux": ["linux/a.py"]}}

    def test_hundert_prozent_besteht(self):
        e = rechne([bericht("linux", **{"linux/a.py": (10, 0)})], konfig=self.KONF)
        self.assertEqual(e["fehler"], [])

    def test_eine_offene_zeile_besteht_nicht(self):
        e = rechne([bericht("linux", **{"linux/a.py": (99, 1)})], konfig=self.KONF)
        self.assertEqual(e["fehler"], ["Sicherheit linux: linux/a.py ist nur zu 99,0 % gedeckt (99/100 Zeilen), verlangt sind 100 %"])

    def test_gilt_auch_wenn_die_abdeckung_nicht_sinkt(self):
        b = bericht("linux", **{"linux/a.py": (99, 1)})
        e = rechne([b], basis=zahlen_von(b), konfig=self.KONF)
        self.assertEqual(len(e["fehler"]), 1)

    def test_andere_dateien_bleiben_bei_der_ratsche(self):
        b = bericht("linux", **{"linux/a.py": (10, 0)})
        konf = {**KONFIG, "sicherheit": {"linux": ["linux/a.py"]}}
        e = rechne([b], konfig=konf, dateien=DATEIEN + ["linux/b.py"])
        self.assertIn("linux/b.py: nicht gemessen", e["fehler"][0])   # nur die Vollständigkeit, nicht die 100 %

    def test_nur_in_der_pflicht(self):
        e = rechne([bericht("linux", **{"linux/a.py": (1, 9)})], konfig=self.KONF, pflicht=False)
        self.assertEqual(e["fehler"], [])

    def test_liste_wird_geprueft(self):
        quellen = a.quelldateien(KONFIG, DATEIEN)
        konf = {**KONFIG, "sicherheit": {"linux": ["linux/fehlt.py", "linux/ui.py"], "mars": ["x"]}}
        fehler = a.pruefe_konfig(konf, quellen)
        self.assertEqual(len(fehler), 3, fehler)
        self.assertTrue(any("keine Quelldatei" in f for f in fehler))
        self.assertTrue(any("Ausnahmeliste" in f for f in fehler))
        self.assertTrue(any("unbekannte Plattform" in f for f in fehler))

    def test_die_liste_des_repos_stimmt(self):
        konfig = a.konfig_laden()
        quellen = a.quelldateien(konfig, a.git_dateien())
        self.assertEqual(a.pruefe_konfig(konfig, quellen), [])
        self.assertTrue(konfig["sicherheit"])



class Ausgabe(unittest.TestCase):
    def test_zusammenfassung_und_tabelle(self):
        alt = bericht("linux", **{"linux/a.py": (90, 10)})
        neu = bericht("linux", **{"linux/a.py": (80, 20)})
        e = rechne([neu], basis=zahlen_von(alt), neu={"linux/a.py": {95}})
        text = a.zusammenfassung(e, KONFIG, True, True)
        self.assertIn("**Nicht bestanden:**", text)
        gut = a.zusammenfassung({"fehler": [], "hinweise": [], "plattformen": {}}, KONFIG, True, True)
        self.assertIn("Pflicht erfüllt", gut)
        self.assertIn("keine Prüfung", a.zusammenfassung({"fehler": [], "hinweise": [], "plattformen": {}}, KONFIG, False, False))
        self.assertIn("| Linux | 80 / 100 | 80,0 % | 90,0 % | 0,0 % (0/1) |", text)
        self.assertIn("`linux/a.py`", text)
        tab = a.tabelle(zahlen_von(neu), KONFIG)
        self.assertIn("| Linux | `linux/a.py` | 100 | 80,0 % |", tab)
        self.assertIn("| **Linux** | **gesamt** | **100** | **80,0 %** |", tab)


if __name__ == "__main__":
    unittest.main()
