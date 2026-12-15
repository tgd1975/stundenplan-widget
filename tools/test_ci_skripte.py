"""Tests für tools/ci/ (Lint auswerten, Geräte-Tests im Emulator, Bildschirmfotos des iPhone-Laufs).
Start: python3 -m unittest -v tools/test_ci_skripte.py"""
import os
import re
import subprocess
import sys
import io
import tempfile
import time
import unittest
import zipfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "ci"))
import bilder_holen  # noqa: E402
import eigener_xvfb  # noqa: E402
import instrument_pruefen  # noqa: E402
import ios_fotos  # noqa: E402
import lint_pruefen  # noqa: E402
import sperrbildschirm_pruefen  # noqa: E402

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


class EmulatorNetzTest(unittest.TestCase):
    """tools/ci/emulator_netz.sh mit nachgemachtem adb: das Warten auf das Netz des Emulators (Android 15 meldet „Boot completed“ zu früh)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pfad = Path(self.tmp.name)
        adb = self.pfad / "bin" / "adb"
        adb.parent.mkdir()
        # „nc“ antwortet erst beim (ERST_AB + 1). Versuch; jeder Aufruf steht im Protokoll
        adb.write_text('#!/bin/sh\necho "$*" >> "$PROTOKOLL"\n'
                       'case "$*" in\n'
                       '  *"command -v nc"*) [ "$NC" = 1 ] && echo /system/bin/nc ;;\n'
                       '  *"nc -w"*) n=$(cat "$ZAEHLER" 2>/dev/null || echo 0); echo $((n + 1)) > "$ZAEHLER"\n'
                       '    [ "$n" -ge "$ERST_AB" ] && printf "HTTP/1.0 200 OK\\r\\n\\r\\n" ;;\n'
                       '  *loadavg*) echo "0.5 0.4 0.3 1/200 99" ;;\n'
                       '  *"addr show dev eth0"*) echo "15: eth0    inet 10.0.2.15/24 brd 10.0.2.255 scope global eth0" ;;\n'
                       '  *"addr show dev wlan0"*) echo "16: wlan0    inet 10.0.2.16/24 brd 10.0.2.255 scope global wlan0" ;;\n'
                       '  *) echo "Ausgabe von: $*" ;;\n'
                       'esac\nexit 0\n')
        adb.chmod(0o755)

    def lauf(self, *argumente, erst_ab=0, nc=1):
        (self.pfad / "protokoll.txt").write_text("")
        (self.pfad / "zaehler.txt").unlink(missing_ok=True)
        env = os.environ | {"PATH": f"{self.pfad / 'bin'}{os.pathsep}{os.environ['PATH']}", "NC": str(nc), "ERST_AB": str(erst_ab),
                            "PROTOKOLL": str(self.pfad / "protokoll.txt"), "ZAEHLER": str(self.pfad / "zaehler.txt"), "TMPDIR": str(self.pfad)}
        r = subprocess.run(["bash", str(ROOT / "tools/ci/emulator_netz.sh"), *argumente], cwd=self.pfad, env=env, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout + r.stderr, (self.pfad / "protokoll.txt").read_text().splitlines()

    def test_sofort_erreichbar(self):
        code, aus, adb = self.lauf("warten", "http://10.0.2.2:8765")
        self.assertEqual(code, 0, aus)
        self.assertIn("Emulator erreicht 10.0.2.2:8765 nach 0 s", aus)
        self.assertTrue(any("nc -w 3 10.0.2.2 8765" in z for z in adb), adb)

    def test_wartet_bis_das_netz_steht(self):
        code, aus, adb = self.lauf("warten", "http://10.0.2.2:8765/", "30", erst_ab=2)
        self.assertEqual(code, 0, aus)
        self.assertEqual(sum("nc -w" in z for z in adb), 3)   # zwei Fehlversuche, dann die Antwort
        self.assertRegex(aus, r"nach [2-9] s")

    def test_nie_erreichbar_ist_rot_mit_befund(self):
        code, aus, adb = self.lauf("warten", "http://10.0.2.2:8765", "2", erst_ab=10**6)
        self.assertEqual(code, 1)
        self.assertIn("nach 2 s nicht erreichbar", aus)
        self.assertIn("Netz im Emulator", aus)
        self.assertTrue(any(z.startswith("logcat -d") for z in adb), adb)

    def test_ohne_nc_entfaellt_das_warten(self):
        code, aus, adb = self.lauf("warten", "http://10.0.2.2:8765", nc=0)
        self.assertEqual(code, 0, aus)
        self.assertIn("kein nc im Emulator", aus)
        self.assertFalse(any("nc -w" in z for z in adb), adb)

    def test_mitschreiben_und_beenden(self):
        datei = self.pfad / "bericht" / "netz.log"
        code, aus, _ = self.lauf("start", str(datei), "http://10.0.2.2:8765")
        self.assertEqual(code, 0, aus)
        zeile = ""
        for _ in range(50):   # die erste Zeile kommt gleich, die nächste nach 5 s
            if datei.is_file() and datei.read_text():
                zeile = datei.read_text().splitlines()[0]
                break
            time.sleep(0.1)
        # erst wie das System wählt, dann je Schnittstelle von ihrer Adresse aus (auf Android 15 hat der Emulator zwei im selben Netz)
        self.assertRegex(zeile, r"^\d\d:\d\d:\d\d ok \d+ ms Last 0.5 0.4 0.3 \| eth0 10\.0\.2\.15 ok \d+ ms \| wlan0 10\.0\.2\.16 ok \d+ ms$")
        adb = (self.pfad / "protokoll.txt").read_text()
        self.assertIn("nc -w 3 -s 10.0.2.16 10.0.2.2 8765", adb)
        self.assertIn("nc -w 3 -s 10.0.2.15 10.0.2.2 8765", adb)
        pid = int((self.pfad / "emulator_netz.pid").read_text())
        code, aus, _ = self.lauf("stop")
        self.assertEqual(code, 0, aus)
        self.assertFalse((self.pfad / "emulator_netz.pid").exists())
        for _ in range(50):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.1)
        else:
            self.fail("Das Mitschreiben läuft nach „stop“ noch")

    def test_unbekannter_befehl(self):
        self.assertEqual(self.lauf("quatsch")[0], 2)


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


def zip_mit(*dateien):
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w") as z:
        for name, inhalt in dateien:
            z.writestr(name, inhalt)
    return puffer.getvalue()


class BilderHolenTest(unittest.TestCase):
    """tools/ci/bilder_holen.py: nur Artefakte erfolgreicher Push-Läufe auf main, sicher entpackt, Rückfall ohne Fehler."""

    REPO = "besitzer/name"

    def artefakt(self, id_, lauf, datum, **kw):
        return {"id": id_, "created_at": datum, "expired": kw.get("expired", False),
                "workflow_run": {"id": lauf, "head_branch": kw.get("zweig", "main")}}

    def lauf(self, **kw):
        return {"event": kw.get("ereignis", "push"), "head_branch": kw.get("zweig", "main"),
                "conclusion": kw.get("ergebnis", "success"),
                "head_repository": {"full_name": kw.get("repo", self.REPO)}}

    def holen(self, artefakte, laeufe, zips):
        """artefakte: Name -> Liste; laeufe: Lauf-Nummer -> Lauf; zips: Artefakt-Nummer -> Zip."""
        def json_(pfad):
            if "/artifacts?name=" in pfad:
                return {"artifacts": artefakte.get(pfad.split("name=")[1].split("&")[0], [])}
            return laeufe[int(pfad.rsplit("/", 1)[1])]
        with tempfile.TemporaryDirectory() as t, \
                mock.patch.object(bilder_holen, "gh_json", json_), \
                mock.patch.object(bilder_holen, "gh_bytes", lambda pfad: zips[int(pfad.split("/")[-2])]):
            bericht = bilder_holen.holen(self.REPO, Path(t))
            dateien = sorted(str(p.relative_to(t)) for p in Path(t).rglob("*.png"))
        return bericht, dateien

    def test_neuestes_artefakt_eines_gruenen_pushlaufs(self):
        bericht, dateien = self.holen(
            {"windows-bilder": [self.artefakt(1, 10, "2026-12-01"), self.artefakt(2, 11, "2026-12-05")]},
            {10: self.lauf(), 11: self.lauf()}, {1: zip_mit(("alt.png", b"x")), 2: zip_mit(("neu.png", b"x"), ("roh/a.png", b"x"), ("x.txt", b"x"))})
        self.assertEqual(dateien, ["windows-bilder/neu.png", "windows-bilder/roh/a.png"])
        self.assertIn("Lauf 11", bericht["windows-bilder"])

    def test_ueberspringt_pull_requests_rote_laeufe_forks_und_abgelaufene(self):
        art = [self.artefakt(1, 10, "2026-12-09"), self.artefakt(2, 11, "2026-12-08"), self.artefakt(3, 12, "2026-12-07"),
               self.artefakt(4, 13, "2026-12-06"), self.artefakt(5, 14, "2026-12-05", zweig="feature"),
               self.artefakt(6, 15, "2026-12-04", expired=True), self.artefakt(7, 16, "2026-12-03")]
        laeufe = {10: self.lauf(ereignis="pull_request"), 11: self.lauf(ergebnis="failure"), 12: self.lauf(repo="fremd/name"),
                  13: self.lauf(zweig="feature"), 14: self.lauf(), 15: self.lauf(), 16: self.lauf()}
        bericht, dateien = self.holen({"linux-bilder": art}, laeufe, {7: zip_mit(("a.png", b"x"))})
        self.assertEqual(dateien, ["linux-bilder/a.png"])
        self.assertIn("Lauf 16", bericht["linux-bilder"])

    def test_ohne_passendes_artefakt_ist_es_ein_rueckfall_kein_fehler(self):
        bericht, dateien = self.holen({"ios-bildschirmfotos": [self.artefakt(1, 10, "2026-12-01")]},
                                      {10: self.lauf(ergebnis="failure")}, {})
        self.assertEqual(dateien, [])
        self.assertIn("kein Artefakt", bericht["ios-bildschirmfotos"])
        self.assertEqual(set(bericht), set(bilder_holen.ARTEFAKTE))

    def test_unerlaubter_pfad_oder_abruffehler_raeumen_auf_und_fallen_zurueck(self):
        art = {"mac-bildschirmfotos": [self.artefakt(1, 10, "2026-12-01")], "windows-bilder": [self.artefakt(2, 10, "2026-12-01")]}
        bericht, dateien = self.holen(art, {10: self.lauf()},
                                      {1: zip_mit(("gut.png", b"x"), ("../boese.png", b"x")), 2: b"keine zip-datei"})
        self.assertEqual(dateien, [])
        self.assertIn("unerlaubter Pfad", bericht["mac-bildschirmfotos"])
        self.assertIn("BadZipFile", bericht["windows-bilder"])

    def test_die_artefakte_gibt_es_in_den_workflows_und_im_bildwerkzeug(self):
        workflows = "".join(p.read_text(encoding="utf-8") for p in (ROOT / ".github" / "workflows").glob("*.yml"))
        for name in bilder_holen.ARTEFAKTE:
            self.assertRegex(workflows, rf"name: {name}\n", name)
        sys.path.insert(0, str(ROOT / "tools"))
        with mock.patch.dict(sys.modules, {"oxipng": mock.MagicMock()}):
            import website_bilder
        self.assertEqual(sorted(website_bilder.ARTEFAKTE), sorted(bilder_holen.ARTEFAKTE))

    def test_ohne_repository_oder_ordner_kein_lauf(self):
        with mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": ""}), redirect_stdout(StringIO()):
            self.assertEqual(bilder_holen.main(["ordner"]), 2)


class WindowsProbeTest(unittest.TestCase):
    """Sicherheit der Windows-Probe GU-1 (SI-5, SI-8): Workflow und Skripte unter probe/ (Nachweis nach SI-12)."""

    WORKFLOW = ROOT / ".github" / "workflows" / "windows-probe.yml"
    PROBE = ROOT / "probe" / "windows-widget"

    def text(self):
        return self.WORKFLOW.read_text(encoding="utf-8")

    def test_rechte_nur_lesen_und_keine_secrets(self):
        t = self.text()
        self.assertRegex(t, r"(?m)^permissions:\n  contents: read\n")
        self.assertEqual(1, len(re.findall(r"(?m)^\s*permissions:", t)), "kein Job setzt eigene Rechte")
        self.assertNotIn("secrets.", t)
        self.assertNotIn("pull_request_target", t)

    def test_aktionen_mit_sha_und_ohne_gespeicherte_anmeldung(self):
        t = self.text()
        verwendet = re.findall(r"uses:\s*(\S+)", t)
        self.assertTrue(verwendet)
        for u in verwendet:
            self.assertRegex(u, r"@[0-9a-f]{40}$", u)
        self.assertEqual(t.count("actions/checkout@"), t.count("persist-credentials: false"))

    def test_kein_privater_schluessel_im_artefakt(self):
        t = self.text()
        for endung in ("*.pfx", "*.p12", "*.pvk", "*.key"):
            self.assertIn(endung, t)
        zert = (self.PROBE / "Skripte" / "zertifikat.ps1").read_text(encoding="utf-8")
        self.assertNotIn("Export-PfxCertificate", zert)
        self.assertNotIn("Export-PfxCertificate", t)
        self.assertIn("-KeyExportPolicy NonExportable", zert)
        self.assertIn("-Type CERT", zert)
        self.assertEqual([], [p.name for p in self.PROBE.rglob("*") if p.suffix.lower() in (".pfx", ".p12", ".pvk", ".key", ".pem")])

    def test_anbieter_nutzt_kein_netzwerk(self):
        for datei in (self.PROBE / "Quelle").glob("*.cs"):
            quelle = datei.read_text(encoding="utf-8")
            for verboten in ("HttpClient", "WebRequest", "WebClient", "Socket", "http://", "ServerCertificateValidationCallback"):
                # http:// steht nur im Schema-Namen der Adaptive Card
                if verboten == "http://":
                    self.assertLessEqual(set(re.findall(r"http://[\w./-]+", quelle)),
                                         {"http://adaptivecards.io/schemas/adaptive-card.json"}, datei.name)
                else:
                    self.assertNotIn(verboten, quelle, datei.name)

    def test_nuget_mit_festen_versionen_und_lock_datei(self):
        csproj = (self.PROBE / "ProbeWidget.csproj").read_text(encoding="utf-8")
        self.assertIn("<RestorePackagesWithLockFile>true", csproj)
        for version in re.findall(r'<PackageReference [^>]*Version="([^"]*)"', csproj):
            self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertTrue((self.PROBE / "packages.lock.json").exists())
        self.assertIn("RestoreLockedMode=true", (self.PROBE / "Skripte" / "bauen.ps1").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()


FALSCHER_XVFB = """#!{python}
import os, sys, time
a = sys.argv
if "{nummer}":
    os.write(int(a[a.index("-displayfd") + 1]), b"{nummer}\\n")
    time.sleep(60)
"""


class EigenerXvfbTest(unittest.TestCase):
    """SI-7: linux_bilder.py fotografiert nur einen Xvfb, den es selbst gestartet hat, nie ein geerbtes DISPLAY."""

    def falscher_xvfb(self, ordner: str, nummer: str) -> str:
        pfad = Path(ordner) / "Xvfb"
        pfad.write_text(FALSCHER_XVFB.format(python=sys.executable, nummer=nummer), encoding="utf-8")
        pfad.chmod(0o700)
        return str(pfad)

    def test_startet_und_meldet_die_nummer_des_eigenen_xvfb(self):
        with tempfile.TemporaryDirectory() as d:
            prozess, display = eigener_xvfb.starten(self.falscher_xvfb(d, "97"), warten=20)
            try:
                self.assertEqual(display, ":97")
                self.assertIsNone(prozess.poll())
            finally:
                eigener_xvfb.beenden(prozess)
            self.assertIsNotNone(prozess.poll())

    def test_ohne_displaynummer_bricht_es_ab(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RuntimeError):
                eigener_xvfb.starten(self.falscher_xvfb(d, ""), warten=20)
            with self.assertRaises(RuntimeError):
                eigener_xvfb.starten(str(Path(d) / "gibt-es-nicht"), warten=2)

    def test_linux_bilder_ignoriert_ein_geerbtes_display(self):
        code = (
            "import os, sys, datetime as dt\n"
            "sys.path.insert(0, 'tools/ci')\n"
            "import linux_bilder as l\n"
            "gesehen = {}\n"
            "def starten():\n"
            "    gesehen['vorher'] = os.environ.get('DISPLAY')\n"
            "    return None, ':77'\n"
            "def aufnehmen(ordner, mock):\n"
            "    gesehen['nachher'] = os.environ.get('DISPLAY')\n"
            "    return 0\n"
            "l.eigener_xvfb.starten = starten\n"
            "l.aufnehmen_alle = aufnehmen\n"
            "l.TAG = dt.date.today()\n"
            "rc = l.main([sys.argv[1]])\n"
            "print('ERGEBNIS', rc, gesehen)\n")
        with tempfile.TemporaryDirectory() as d:
            for vorher in (":0", None):
                env = {k: v for k, v in os.environ.items() if k != "DISPLAY"}
                env["STUNDENPLAN_MOCK"] = "http://127.0.0.1:1"
                if vorher:
                    env["DISPLAY"] = vorher
                ergebnis = subprocess.run([sys.executable, "-c", code, str(Path(d) / "aus")], cwd=ROOT, env=env,
                                          capture_output=True, text=True, timeout=120)
                self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
                self.assertIn("ERGEBNIS 0 {'vorher': None, 'nachher': ':77'}", ergebnis.stdout)


def _abzug(*knoten):
    """Ein uiautomator-Abzug aus (Text, Beschreibung, Rahmen)."""
    inhalt = "".join(f'<node text="{t}" content-desc="{b}" bounds="{r}" />' for t, b, r in knoten)
    return f'<?xml version="1.0"?><hierarchy rotation="0">{inhalt}</hierarchy>'


class SperrbildschirmPruefenTest(unittest.TestCase):
    """tools/ci/sperrbildschirm_pruefen.py (GU-10, SB-3): wertet die Auswahl am Sperrbildschirm aus und liest die Erwartung aus
    dem Quelltext der App."""
    RES = ROOT / "android/app/src/main/res"
    MANIFEST = ROOT / "android/app/src/main/AndroidManifest.xml"
    ERLAUBT = ["Stundenplan", "Hausübungen", "Tests", "Nächste Stunde"]
    GESPERRT = ["Klassenbucheinträge", "Abwesenheiten", "Mitteilungen", "Sammel", "Übersicht"]

    def test_erwartung_aus_dem_quelltext(self):
        soll = sperrbildschirm_pruefen.erwartung(self.RES, self.MANIFEST)
        self.assertEqual(sorted(soll["erlaubt"]), sorted(self.ERLAUBT))
        self.assertEqual(sorted(soll["gesperrt"]), sorted(self.GESPERRT))
        klassen = {k for k, _, g in sperrbildschirm_pruefen.widgets(self.RES, self.MANIFEST) if g}
        self.assertEqual(klassen, {"ClassregWidget", "AbsencesWidget", "MessagesWidget", "CombinedWidget", "OverviewWidget"})

    def test_kategorie_als_name_oder_zahl(self):
        with tempfile.TemporaryDirectory() as d:
            res = Path(d) / "res"
            (res / "values").mkdir(parents=True)
            (res / "xml-v36").mkdir()
            (res / "values" / "texte.xml").write_text('<resources><string name="a">A</string><string name="b">B</string>'
                                                      '<string name="c">C</string></resources>', encoding="utf-8")
            android = "http://schemas.android.com/apk/res/android"
            manifest = Path(d) / "AndroidManifest.xml"
            manifest.write_text(f'<manifest xmlns:android="{android}"><application>' + "".join(
                f'<receiver android:name=".{n}" android:label="@string/{s}"><meta-data android:name="android.appwidget.provider" '
                f'android:resource="@xml/{n}_info"/></receiver>' for n, s in (("W1", "a"), ("W2", "b"), ("W3", "c")))
                + '<receiver android:name=".Ohne" android:label="@string/a"/></application></manifest>', encoding="utf-8")
            for n, kat in (("W1", "home_screen|not_keyguard"), ("W2", "9"), ("W3", "home_screen")):
                (res / "xml-v36" / f"{n}_info.xml").write_text(f'<appwidget-provider xmlns:android="{android}" '
                                                              f'android:widgetCategory="{kat}"/>', encoding="utf-8")
            self.assertEqual(sperrbildschirm_pruefen.widgets(res, manifest),
                             [("W1", "A", True), ("W2", "B", True), ("W3", "C", False)])
            (res / "xml-v36" / "W1_info.xml").unlink()   # ohne Datei in xml-v36 bleibt ein Widget erlaubt
            self.assertFalse(sperrbildschirm_pruefen.widgets(res, manifest)[0][2])

    def test_texte_suche_und_mitte(self):
        abzug = _abzug(("Browse", "", "[100,200][300,400]"), ("", "Add Nächste Stunde widget", "[0,0][10,20]"),
                       ("Browse", "", "[0,0][2,2]"))
        self.assertEqual(sperrbildschirm_pruefen.texte(abzug), ["Browse", "Add Nächste Stunde widget", "Browse"])
        self.assertEqual(sperrbildschirm_pruefen.suche(abzug, "Browse"), (200, 300))
        self.assertIsNone(sperrbildschirm_pruefen.suche(abzug, "Add Nächste"))
        self.assertEqual(sperrbildschirm_pruefen.suche(abzug, "Add Nächste", enthaelt=True), (5, 10))
        self.assertIsNone(sperrbildschirm_pruefen.suche(abzug, "gibt es nicht"))

    def _auswahl(self, zahl, labels):
        return [_abzug(("Stundenplan", "", "[0,0][1,1]"), (f"{zahl} widgets", "", "[0,0][1,1]")),
                _abzug(*[(n, "", "[0,0][1,1]") for n in labels])]

    def test_pruefen_gruen_bei_genau_den_erlaubten(self):
        self.assertEqual(sperrbildschirm_pruefen.pruefen(self._auswahl(4, self.ERLAUBT), self.ERLAUBT, self.GESPERRT), [])

    def test_pruefen_meldet_jede_abweichung(self):
        f = sperrbildschirm_pruefen.pruefen(self._auswahl(9, self.ERLAUBT + ["Abwesenheiten"]), self.ERLAUBT, self.GESPERRT)
        self.assertEqual(len(f), 2, f)
        self.assertIn("9 Widgets", f[0])
        self.assertIn("„Abwesenheiten“", f[1])
        f = sperrbildschirm_pruefen.pruefen(self._auswahl(3, ["Stundenplan", "Tests", "Nächste Stunde"]), self.ERLAUBT, self.GESPERRT)
        self.assertEqual(len([x for x in f if "3 Widgets" in x or "„Hausübungen“" in x]), 2, f)
        f = sperrbildschirm_pruefen.pruefen([_abzug(("Chrome", "", "[0,0][1,1]"))], self.ERLAUBT, self.GESPERRT)
        self.assertIn("steht nicht in der Auswahl", f[0])
        self.assertEqual(len(f), 5)   # die Gruppe fehlt und alle vier erlaubten Namen

    def test_kommandozeile(self):
        with tempfile.TemporaryDirectory() as d:
            gut = Path(d) / "gut.xml"
            gut.write_text(self._auswahl(4, self.ERLAUBT)[0], encoding="utf-8")
            alle = Path(d) / "alle.xml"
            alle.write_text(self._auswahl(4, self.ERLAUBT)[1], encoding="utf-8")

            def lauf(*a):
                aus = StringIO()
                with redirect_stdout(aus):
                    rc = sperrbildschirm_pruefen.main([str(x) for x in a])
                return rc, aus.getvalue()

            rc, aus = lauf("erwartung", self.RES, self.MANIFEST)
            self.assertEqual(rc, 0)
            self.assertIn("Klassenbucheinträge", aus)
            rc, aus = lauf("pruefen", self.RES, self.MANIFEST, gut, alle)
            self.assertEqual(rc, 0, aus)
            self.assertIn("in Ordnung: 4 Widgets", aus)
            rc, aus = lauf("pruefen", self.RES, self.MANIFEST, gut)   # die erlaubten Namen fehlen
            self.assertEqual(rc, 1)
            self.assertIn("FEHLER", aus)
            self.assertEqual(lauf("suche", gut, "Stundenplan"), (0, "0 0\n"))
            self.assertEqual(lauf("suche", gut, "Stunden", "--enthaelt"), (0, "0 0\n"))
            self.assertEqual(lauf("suche", gut, "nein")[0], 1)
            self.assertIn("4 widgets", lauf("texte", gut)[1])
        skript = str(ROOT / "tools" / "ci" / "sperrbildschirm_pruefen.py")
        gestartet = subprocess.run([sys.executable, skript, "erwartung", str(self.RES), str(self.MANIFEST)], capture_output=True, text=True)
        self.assertEqual(gestartet.returncode, 0, gestartet.stderr)
