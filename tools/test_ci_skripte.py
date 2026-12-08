"""Tests für tools/ci/ (Lint auswerten, Geräte-Tests im Emulator, Bildschirmfotos des iPhone-Laufs).
Start: python3 -m unittest -v tools/test_ci_skripte.py"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "ci"))
import instrument_pruefen  # noqa: E402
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


def status(code, name="eins", angekuendigt=2, **mehr):
    """Ein Statusblock von am instrument -r."""
    werte = {"class": "de.stundenplanwidget.app.ProbeTest", "numtests": angekuendigt, "test": name, **mehr}
    return "".join(f"INSTRUMENTATION_STATUS: {k}={v}\n" for k, v in werte.items()) + f"INSTRUMENTATION_STATUS_CODE: {code}\n"


def ausgabe(*ausgaenge, schluss="OK (2 tests)", code=-1, angekuendigt=None):
    n = len(ausgaenge) if angekuendigt is None else angekuendigt
    text = ""
    for i, a in enumerate(ausgaenge):
        mehr = {"stack": "java.lang.AssertionError: kaputt\n\tat de.Probe.x(Probe.kt:1)\n"} if a in (-1, -2) else {}
        text += status(1, f"t{i}", n) + status(a, f"t{i}", n, **mehr)
    return text + f"INSTRUMENTATION_RESULT: stream=\n\nTime: 1.2\n\n{schluss}\n\n\nINSTRUMENTATION_CODE: {code}\n"


# So sehen die Fehlerfälle von am instrument aus – immer mit Exit-Code 0
ROT = {
    "gescheitert": ausgabe(0, -2, schluss="FAILURES!!!\nTests run: 2,  Failures: 1"),
    "fehler": ausgabe(0, -1, schluss="FAILURES!!!\nTests run: 2,  Failures: 1"),
    "gescheitert ohne Schlussmeldung": ausgabe(0, -2),
    "Absturz": status(1) + "INSTRUMENTATION_RESULT: shortMsg=Process crashed.\nINSTRUMENTATION_CODE: 0\n",
    "Absturz zwischen zwei Tests": status(1) + status(0) + "INSTRUMENTATION_RESULT: shortMsg=Process crashed.\n"
                                   "INSTRUMENTATION_CODE: 0\n",
    "abgeschnitten": status(1) + status(0),
    "Ergebnis fehlt": ausgabe(0, angekuendigt=2, schluss="OK (1 test)"),
    "keine Tests": ausgabe(schluss="OK (0 tests)"),
    "nur übersprungene": ausgabe(-3, -4),
    "Runner fehlt": "android.util.AndroidException: INSTRUMENTATION_FAILED: de.x.test/androidx.Runner\n"
                    "INSTRUMENTATION_STATUS: Error=Unable to find instrumentation info\n"
                    "INSTRUMENTATION_STATUS_CODE: -1\n",
    "leer": "",
    "adb ohne Gerät": "adb: no devices/emulators found\n",
}


class InstrumentTest(unittest.TestCase):
    """tools/ci/instrument_pruefen.py: am instrument endet immer mit 0, die Auswertung entscheidet."""

    def pruefen(self, text):
        with tempfile.TemporaryDirectory() as d:
            pfad = Path(d) / "instrument.txt"
            pfad.write_text(text, encoding="utf-8")
            with redirect_stdout(StringIO()) as aus:
                code = instrument_pruefen.main([str(pfad), "--bericht", d])
            xml = ElementTree.parse(Path(d) / "TEST-geraet.xml").getroot()
        return code, aus.getvalue(), xml

    def test_gruen_mit_uebersprungenen(self):
        code, aus, xml = self.pruefen(ausgabe(0, 0, -3, -4, schluss="OK (4 tests)").replace("\n", "\r\n"))
        self.assertEqual(code, 0, aus)
        self.assertIn("4 Tests: 2 bestanden, 2 übersprungen, 0 gescheitert", aus)
        self.assertEqual((xml.get("tests"), xml.get("failures"), xml.get("skipped")), ("4", "0", "2"))

    def test_alles_andere_ist_rot(self):
        for fall, text in ROT.items():
            code, aus, _ = self.pruefen(text)
            self.assertEqual(code, 1, fall)
            self.assertIn("::error title=Geräte-Tests::", aus, fall)

    def test_stacktrace_in_log_und_bericht(self):
        _, aus, xml = self.pruefen(ROT["gescheitert"])
        self.assertIn("at de.Probe.x(Probe.kt:1)", aus)
        self.assertIn("at de.Probe.x(Probe.kt:1)", xml.find("testcase/failure").text)

    def test_ohne_ausgabe_rot(self):
        with redirect_stdout(StringIO()):
            self.assertEqual(instrument_pruefen.main(["/gibt/es/nicht.txt"]), 2)


class AndroidTestsSkriptTest(unittest.TestCase):
    """tools/ci/android_tests.sh mit nachgemachtem adb: Der Schritt im Workflow wird wirklich rot."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pfad = Path(self.tmp.name)
        for apk in ("debug/app-debug.apk", "androidTest/debug/app-debug-androidTest.apk"):
            (self.pfad / "apks" / apk).parent.mkdir(parents=True, exist_ok=True)
            (self.pfad / "apks" / apk).write_text("x")
        adb = self.pfad / "bin" / "adb"
        adb.parent.mkdir()
        adb.write_text('#!/bin/sh\necho "$*" >> "$PROTOKOLL"\n'
                       'case "$*" in\n'
                       '  "shell am instrument"*) cat "$AUSGABE" ;;\n'
                       '  install*) exit "$INSTALL" ;;\n'
                       'esac\n')
        adb.chmod(0o755)

    def lauf(self, text, install=0):
        (self.pfad / "ausgabe.txt").write_text(text, encoding="utf-8")
        (self.pfad / "protokoll.txt").write_text("")
        env = os.environ | {"PATH": f"{self.pfad / 'bin'}{os.pathsep}{os.environ['PATH']}", "INSTALL": str(install),
                            "PROTOKOLL": str(self.pfad / "protokoll.txt"), "AUSGABE": str(self.pfad / "ausgabe.txt")}
        r = subprocess.run(["bash", str(ROOT / "tools/ci/android_tests.sh"), "apks", "http://10.0.2.2:8765", "berichte"],
                           cwd=self.pfad, env=env, capture_output=True, text=True)
        return r.returncode, (self.pfad / "protokoll.txt").read_text().splitlines(), r.stdout

    def test_gruen_raeumt_auf(self):
        code, adb, aus = self.lauf(ausgabe(0, 0))
        self.assertEqual(code, 0, aus)
        self.assertEqual([z.split()[0] for z in adb], ["install", "install", "shell", "uninstall", "uninstall"])
        self.assertTrue((self.pfad / "berichte/instrument.txt").is_file())
        self.assertTrue((self.pfad / "berichte/TEST-geraet.xml").is_file())

    def test_rot_mit_logcat_und_crash_txt(self):
        for fall, text in ROT.items():
            code, adb, aus = self.lauf(text)
            self.assertNotEqual(code, 0, fall)
            self.assertTrue(any(z.startswith("logcat -d") for z in adb), fall)
            self.assertIn("shell run-as de.stundenplanwidget.app cat files/crash.txt", adb, fall)
            self.assertFalse(any(z.startswith("uninstall") for z in adb), fall)

    def test_gescheiterte_installation_ist_rot(self):
        code, adb, _ = self.lauf(ausgabe(0, 0), install=1)
        self.assertNotEqual(code, 0)
        self.assertFalse(any("instrument" in z for z in adb))

    def test_fehlendes_apk_ist_rot(self):
        (self.pfad / "apks/debug/app-debug.apk").unlink()
        code, adb, aus = self.lauf(ausgabe(0, 0))
        self.assertNotEqual(code, 0)
        self.assertIn("APK fehlt", aus)
        self.assertEqual(adb, [])

    def test_argumente_wie_bei_gradle(self):
        # Was connectedDebugAndroidTest durchreicht, muss auch hier ankommen – sonst fehlt es den Tests
        _, adb, _ = self.lauf(ausgabe(0, 0))
        aufruf = next(z for z in adb if "am instrument" in z)
        gradle = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")
        namen = re.findall(r'testInstrumentationRunnerArguments\["(\w+)"\]', gradle)
        self.assertIn("fiktiverServer", namen)
        for name in ["mock", *namen]:
            self.assertRegex(aufruf, rf" -e {name} \S+")
        self.assertIn(" -r -w ", aufruf)
        self.assertNotIn(" -e class ", aufruf)   # alle Tests, keine Auswahl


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
