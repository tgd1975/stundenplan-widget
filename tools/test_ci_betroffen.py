"""Tests für tools/ci_betroffen.py.  Start: python3 -m unittest -v tools/test_ci_betroffen.py"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))
import ci_betroffen  # noqa: E402

ALLE = ["linux", "windows", "android", "ios", "mac", "docs"]


class TabelleTest(unittest.TestCase):
    def pruefen(self, faelle: dict):
        for datei, erwartet in faelle.items():
            with self.subTest(datei=datei):
                self.assertEqual(ci_betroffen.bereiche_fuer(datei), erwartet)

    def test_linux(self):
        self.pruefen({"linux/untis.py": ["linux"], "linux/test_stundenplan.py": ["linux"],
                      "linux/README.md": ["linux"]})

    def test_windows(self):
        self.pruefen({"windows/src/App.cs": ["windows"], "windows/tests/Test.cs": ["windows"]})
        # die Tests lesen die Testfälle der Diagnose von Android
        self.pruefen({"android/app/src/test/resources/diagnose/anonymisieren.json": ["windows", "android", "ios", "mac"]})

    def test_android(self):
        self.pruefen({"android/app/build.gradle.kts": ["android"], "android/.gitignore": ["android"],
                     "tools/android_bilder.sh": ["android"]})

    def test_ios(self):
        self.pruefen({"ios/App/App.swift": ["ios"], "ios/Core/Tests/StundenplanCoreTests/RulesTests.swift": ["ios", "mac"],
                      "ios/Core/Sources/StundenplanCore/Untis.swift": ["ios", "mac"],
                      "android/app/src/test/resources/regeln.json": ["windows", "android", "ios", "mac"]})

    def test_mac(self):
        self.pruefen({"mac/Package.swift": ["mac"], "mac/Tests/StundenplanMacTests/StoreTests.swift": ["mac"],
                      "mac/Sources/StundenplanMac/Core": ["mac"], "mac/README.md": ["mac"]})
        # build.sh nimmt das App-Symbol der iPhone-App
        self.pruefen({"ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png": ["ios", "mac"]})

    def test_docs(self):
        self.pruefen({"docs/anleitung/linux.md": ["docs"], "docs/requirements.txt": ["docs"],
                      "mkdocs.yml": ["docs"], "tools/test_website.py": ["docs"],
                      "tools/website_bilder.py": ["docs"]})

    def test_gemeinsam_betrifft_jede_plattform(self):
        # die gemeinsamen Testfälle, die fiktiven Daten und die Farben der Gestaltung lesen die Tests aller Plattformen
        plattformen = ["linux", "windows", "android", "ios", "mac"]
        self.pruefen({"gemeinsam/fiktiv.json": plattformen, "gemeinsam/faelle/regeln.json": plattformen,
                      "gemeinsam/faelle/webuntis/timetable.json": plattformen, "gemeinsam/README.md": plattformen,
                      "docs/gestaltung/tokens.json": plattformen + ["docs"]})

    def test_erzeuger_der_gemeinsamen_dateien_laeuft_unter_linux(self):
        self.pruefen({"tools/gemeinsam.py": ["linux"]})

    def test_gemeinsame_dateien(self):
        self.pruefen({"assets/decor/winter.png": ["linux", "windows", "ios", "mac"], "LICENSE": ["linux", "windows", "mac"],
                      "tools/mock_untis.py": ["linux", "windows", "android", "ios", "mac"]})

    def test_versionsrechnung_betrifft_die_website(self):
        self.pruefen({"tools/versionen.py": ["docs"]})

    def test_alle(self):
        self.pruefen({".github/workflows/ci.yml": ALLE, ".github/workflows/neu.yml": ALLE,
                      "tools/ci_betroffen.py": ALLE})

    def test_keiner(self):
        self.pruefen({d: [] for d in (
            "README.md", "TODO.md", "CLAUDE.md", "CONTRIBUTING.md", ".github/ISSUE_TEMPLATE/fehler.yml",
            ".gitignore", "tools/test_versionen.py", "tools/test_ci_betroffen.py",
            "tools/make_decor.py", "tools/make_ios_icon.py", "tools/make_logo.py",
            "konzepte/offen/lehrer.md", "konzepte/erledigt/ci-sparsam.md", "konzepte/bilder/neu.png",
            ".claude/skills/pr/SKILL.md", ".claude/agents/umsetzer.md", "tools/pr_warten.py")})

    def test_unbekannte_datei_betrifft_alle(self):
        self.pruefen({d: ALLE for d in ("neu/datei.txt", "tools/neu.py", "assets/logo.png", "setup.cfg",
                                         "LICENSE.txt", "irgendwo/README.md", ".github/dependabot.yml")})


class VergleichTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alt = os.getcwd()
        os.chdir(self.tmp.name)
        self.git("init", "-q", "-b", "main")
        for k, v in (("user.email", "test@example.invalid"), ("user.name", "Test"), ("commit.gpgsign", "false")):
            self.git("config", k, v)
        self.commit("android/a.kt", "README.md")

    def tearDown(self):
        os.chdir(self.alt)
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, *dateien):
        for d in dateien:
            p = Path(d)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(p.read_text() + "x" if p.exists() else f"Inhalt von {d}\n")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "ci: Stand")
        return self.git("rev-parse", "HEAD")

    def ja(self, basis, kopf):
        return [b for b, grund in ci_betroffen.betroffen(basis, kopf).items() if grund]

    def test_ganzer_pr_zaehlt_und_main_nicht(self):
        self.git("switch", "-q", "-c", "pr")
        self.commit("windows/a.cs")
        kopf = self.commit("docs/a.md")           # letzter Push: nur Doku
        self.git("switch", "-q", "main")
        basis = self.commit("linux/neu.py")       # main ist inzwischen weiter
        self.assertEqual(self.ja(basis, kopf), ["windows", "docs"])

    def test_verschieben_zaehlt_alten_ort(self):
        basis = self.git("rev-parse", "HEAD")
        Path("docs").mkdir()
        self.git("mv", "android/a.kt", "docs/a.kt")
        self.assertEqual(self.ja(basis, self.commit()), ["android", "docs"])

    def test_umlaute_im_dateinamen(self):
        basis = self.git("rev-parse", "HEAD")
        self.assertEqual(self.ja(basis, self.commit("docs/Übersicht.md")), ["docs"])

    def test_nur_doku_dateien_im_wurzelverzeichnis(self):
        basis = self.git("rev-parse", "HEAD")
        self.assertEqual(self.ja(basis, self.commit("README.md")), [])

    def test_kein_pull_request(self):
        for basis, kopf in ((None, None), ("", ""), ("HEAD", "")):
            with self.subTest(basis=basis, kopf=kopf):
                self.assertEqual(self.ja(basis, kopf), ALLE)

    def test_fehler_beim_vergleich(self):
        fehler = StringIO()
        with redirect_stderr(fehler):
            self.assertEqual(self.ja("0" * 40, "HEAD"), ALLE)
        self.assertIn("Vergleich fehlgeschlagen", fehler.getvalue())

    def test_github_ausgaben(self):
        basis = self.git("rev-parse", "HEAD")
        kopf = self.commit("docs/a.md", "docs/b.md")
        umgebung = {"GITHUB_OUTPUT": "aus.txt", "GITHUB_STEP_SUMMARY": "summe.md"}
        with mock.patch.dict(os.environ, umgebung), redirect_stdout(StringIO()):
            self.assertEqual(ci_betroffen.main(["--basis", basis, "--kopf", kopf, "--github"]), 0)
        self.assertEqual(Path("aus.txt").read_text().splitlines(),
                         ["linux=false", "windows=false", "android=false", "ios=false", "mac=false", "docs=true"])
        summe = Path("summe.md").read_text()
        self.assertIn("| docs | ja | `docs/a.md` und 1 weitere |", summe)
        self.assertIn("| linux | nein | – |", summe)


class LaufTest(unittest.TestCase):
    """Welche Jobs je nach Lauf starten (konzepte/erledigt/release-branch.md)."""

    def ja(self, ereignis, ziel, dateien):
        with mock.patch.object(ci_betroffen, "geaenderte_dateien", return_value=dateien):
            ergebnis, hinweis = ci_betroffen.fuer_lauf(ereignis, ziel, "a", "b")
        return [b for b, grund in ergebnis.items() if grund], hinweis

    def test_pr_auf_main_ohne_apple(self):
        ja, hinweis = self.ja("pull_request", "main", [".github/workflows/ci.yml"])
        self.assertEqual(ja, ["linux", "windows", "android", "docs"])
        self.assertIn("ios, mac", hinweis)
        self.assertEqual(self.ja("pull_request", "main", ["linux/untis.py"]), (["linux"], ""))
        self.assertEqual(self.ja("pull_request", "anderer-branch", ["mac/Package.swift"])[0], [])

    def test_merge_auf_main_nur_apple(self):
        self.assertEqual(self.ja("push", "main", [".github/workflows/ci.yml"])[0], ["ios", "mac"])
        self.assertEqual(self.ja("push", "main", ["mac/Package.swift", "linux/untis.py"])[0], ["mac"])
        self.assertEqual(self.ja("push", "main", ["linux/untis.py"])[0], [])

    def test_alles(self):
        for ereignis, ziel in (("pull_request", "release"), ("push", "release"), ("workflow_dispatch", "main")):
            with self.subTest(ereignis=ereignis, ziel=ziel):
                self.assertEqual(self.ja(ereignis, ziel, ["README.md"])[0], ALLE)

    def test_release_nur_von_main(self):
        argumente = ["--ereignis", "pull_request", "--ziel", "release"]
        for quelle, code in (("main", 0), ("fix/etwas", 1), ("", 1)):
            with self.subTest(quelle=quelle), redirect_stdout(StringIO()):
                self.assertEqual(ci_betroffen.main(argumente + ["--quelle", quelle]), code)


class WorkflowTest(unittest.TestCase):
    def test_job_ci_wartet_auf_alle_jobs(self):
        # Pflichtprüfung ist nur „CI“: Ein Job, der in ihren needs fehlt, dürfte rot sein.
        text = (WURZEL / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        jobs = re.findall(r"^  ([a-z_-]+):$", text.split("\njobs:\n")[1], re.M)
        needs = re.search(r"\n  ergebnis:\n    name: [^\n]*'CI'[^\n]*\n    needs: \[([^\]]+)\]", text)[1]
        self.assertEqual(sorted(needs.split(", ")), sorted(j for j in jobs if j != "ergebnis"))


if __name__ == "__main__":
    unittest.main()
