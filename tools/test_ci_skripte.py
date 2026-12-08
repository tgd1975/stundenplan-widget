"""Tests für tools/ci/ (Lint auswerten, Bildschirmfotos des iPhone-Laufs).
Start: python3 -m unittest -v tools/test_ci_skripte.py"""
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "ci"))
import ios_fotos  # noqa: E402
import lint_pruefen  # noqa: E402

BERICHT = """<?xml version="1.0" encoding="UTF-8"?>
<issues format="6">
{}
</issues>"""


def fund(id_, severity, datei="app/src/main/java/A.kt", zeile="7", text="Text"):
    return (f'<issue id="{id_}" severity="{severity}" message="{text}">'
            f'<location file="/x/app/src/main/{datei}" line="{zeile}"/></issue>')


class LintTest(unittest.TestCase):
    def pruefen(self, *funde):
        with tempfile.TemporaryDirectory() as d:
            pfad = Path(d) / "lint.xml"
            pfad.write_text(BERICHT.format("\n".join(funde)), encoding="utf-8")
            with redirect_stdout(StringIO()) as aus:
                code = lint_pruefen.main([str(pfad)])
        return code, aus.getvalue()

    def test_hinweise_zaehlen_nur(self):
        code, aus = self.pruefen(fund("UnusedResources", "Warning"), fund("Typos", "Information"))
        self.assertEqual(code, 0)
        self.assertIn("2 Hinweise, davon 0 schwer", aus)

    def test_schwere_funde_scheitern(self):
        for schwer in (fund("MissingPermission", "Error"), fund("Foo", "Fatal"), fund("NewApi", "Warning"),
                       fund("UnspecifiedRegisterReceiverFlag", "Warning"), fund("InlinedApi", "Warning")):
            code, aus = self.pruefen(fund("UnusedResources", "Warning"), schwer)
            self.assertEqual(code, 1, schwer)
            self.assertIn("::error title=Lint", aus)

    def test_ohne_bericht_scheitert(self):
        with redirect_stdout(StringIO()):
            self.assertEqual(lint_pruefen.main(["/gibt/es/nicht.xml"]), 2)


class MockArgumenteTest(unittest.TestCase):
    """mock_untis.py: Port als Zahl oder --port, --warten (RFB-51)."""

    @staticmethod
    def argumente(*argv):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        alt = sys.argv
        sys.argv = ["mock_untis.py"]
        try:
            import mock_untis
        finally:
            sys.argv = alt
        return mock_untis._argumente(argv)

    def test_port_und_warten(self):
        self.assertEqual((8765, False), self.argumente())
        self.assertEqual((9000, False), self.argumente("9000"))
        self.assertEqual((9001, False), self.argumente("--port", "9001"))
        self.assertEqual((9002, True), self.argumente("--port", "9002", "--warten"))
        self.assertEqual((8765, True), self.argumente("--warten"))


class IosFotosTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pfad = Path(self.tmp.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("config", "commit.gpgsign", "false")
        self.commit("start", "README.md")
        self._alt = Path.cwd()
        import os
        os.chdir(self.pfad)
        self.addCleanup(os.chdir, self._alt)

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.pfad, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, text, *dateien):
        for d in dateien:
            p = self.pfad / d
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(p.read_text() + "x" if p.exists() else "x")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", text)
        return self.git("rev-parse", "HEAD")

    def nach_merge(self, *dateien):
        vor = self.git("rev-parse", "HEAD")
        nach = self.commit("änderung", *dateien)
        return ios_fotos.noetig("push", vor, nach)

    def test_app_und_widgets_ja(self):
        for d in ("ios/App/ContentView.swift", "ios/Widgets/StundenplanWidgets.swift", "ios/Shared/WidgetViews.swift",
                  "assets/decor/winter.png", "ios/project.yml"):
            self.assertTrue(self.nach_merge(d), d)

    def test_kern_und_tests_nein(self):
        for d in ("ios/Core/Sources/StundenplanCore/Untis.swift", "ios/Core/Tests/X.swift", "mac/Sources/A.swift",
                  "docs/index.md"):
            self.assertFalse(self.nach_merge(d), d)

    def test_release_nie_und_start_von_hand_immer(self):
        vor = self.git("rev-parse", "HEAD")
        nach = self.commit("app", "ios/App/A.swift")
        self.assertFalse(ios_fotos.noetig("push", vor, nach, version="2.0.0-beta.3"))
        self.assertTrue(ios_fotos.noetig("workflow_dispatch", None, None))
        self.assertTrue(ios_fotos.noetig("push", "0" * 40, nach))   # neuer Zweig: kein Vergleich möglich


if __name__ == "__main__":
    unittest.main()
