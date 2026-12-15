"""Tests für tools/versionen.py in einem Wegwerf-Git-Repo.  Start: python3 -m unittest -v tools/test_versionen.py"""
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import versionen  # noqa: E402

# Artefakte, die es im Wegwerf-Repo anfangs nicht gibt
SPAETER = ("ios", "mac")


class Repo:
    def __init__(self, pfad: Path):
        self.pfad = pfad
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "tag.gpgsign", "false")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.pfad, check=True, capture_output=True, text=True).stdout

    def commit(self, nachricht: str, *dateien: str):
        for d in dateien:
            p = self.pfad / d
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(p.read_text() + "x" if p.exists() else "x")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", nachricht)

    def tag(self, *namen):
        for n in namen:
            self.git("tag", n)


class VersionenTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alt = os.getcwd()
        os.chdir(self.tmp.name)
        self.r = Repo(Path(self.tmp.name))
        self.r.commit("feat: Anfang", "android/a.kt", "windows/src/a.cs", "linux/untis.py", "docs/index.md")
        self.vorab = versionen.VORAB
        versionen.VORAB = None   # Grundfall: stabile Releases; Vorabphase in VorabTest

    def tearDown(self):
        versionen.VORAB = self.vorab
        os.chdir(self.alt)
        self.tmp.cleanup()

    def release(self, v="2.0.0", android="2.0.0", windows="2.0.0", linux="2.0.0"):
        self.r.tag(f"v{v}", f"android-v{android}", f"windows-v{windows}", f"linux-v{linux}")

    def plan(self):
        return versionen.planen("HEAD")

    def test_erstes_release_ist_startversion(self):
        self.r.tag("v2.0.0-beta.1")
        self.r.commit("fix(android): Absturz", "android/a.kt")
        p = self.plan()
        self.assertEqual(p["release"]["neu"], "2.0.0")
        self.assertEqual({a["neu"] for s, a in p["artefakte"].items() if s not in SPAETER}, {"2.0.0"})
        self.assertIsNone(p["artefakte"]["ios"]["neu"])   # in diesem Repo gibt es ios/ nicht

    def test_ohne_artefakt_kein_release(self):
        self.release()
        self.r.commit("docs: Website", "docs/index.md", "tools/mock_untis.py", ".github/workflows/ci.yml")
        self.r.commit("test(windows): mehr Tests", "windows/tests/Test.cs", "android/app/src/test/T.kt")
        p = self.plan()
        self.assertIsNone(p["release"]["neu"])
        self.assertFalse(any(a["geaendert"] for a in p["artefakte"].values()))

    def test_patch(self):
        self.release(v="2.3.1", windows="2.1.4")
        self.r.commit("fix(windows): Fenster", "windows/src/a.cs")
        p = self.plan()
        self.assertEqual(p["release"]["neu"], "2.3.2")
        self.assertEqual(p["artefakte"]["windows"]["neu"], "2.1.5")
        self.assertEqual(p["artefakte"]["android"]["neu"], "2.0.0")
        self.assertFalse(p["artefakte"]["android"]["geaendert"])

    def test_jede_aenderung_mindestens_patch(self):
        self.release()
        self.r.commit("refactor(linux): aufgeräumt", "linux/untis.py")
        self.r.commit("docs(windows): Hinweis im Paket", "windows/README.md")
        p = self.plan()
        self.assertEqual(p["artefakte"]["linux"]["neu"], "2.0.1")
        self.assertEqual(p["artefakte"]["windows"]["neu"], "2.0.1")

    def test_minor_schlaegt_patch(self):
        self.release(v="2.4.7", android="2.2.3", windows="2.1.0")
        self.r.commit("fix(windows): x", "windows/src/a.cs")
        self.r.commit("feat(android): neues Widget", "android/a.kt")
        self.r.commit("fix(android): y", "android/a.kt")
        p = self.plan()
        self.assertEqual(p["artefakte"]["android"]["neu"], "2.3.0")
        self.assertEqual(p["artefakte"]["windows"]["neu"], "2.1.1")
        self.assertEqual(p["release"]["neu"], "2.5.0")

    def test_major_per_ausrufezeichen_und_fusszeile(self):
        self.release(v="2.4.7", linux="2.2.3")
        self.r.commit("feat(linux)!: Python 3.12 nötig", "linux/untis.py")
        self.r.commit("fix(android): neuer Schlüssel\n\nBREAKING CHANGE: Update nur nach Deinstallation",
                      "android/a.kt")
        p = self.plan()
        self.assertEqual(p["artefakte"]["linux"]["neu"], "3.0.0")
        self.assertEqual(p["artefakte"]["android"]["neu"], "3.0.0")
        self.assertEqual(p["release"]["neu"], "3.0.0")
        self.assertEqual(p["release"]["stufe"], "major")

    def test_gemeinsame_dateien(self):
        self.release()
        self.r.commit("feat: neues Fest", "assets/decor/neu.png")
        p = self.plan()
        self.assertEqual(p["artefakte"]["windows"]["neu"], "2.1.0")
        self.assertEqual(p["artefakte"]["linux"]["neu"], "2.1.0")
        # Android baut seine Schmuckbilder per Gradle aus assets/decor/
        self.assertEqual(p["artefakte"]["android"]["neu"], "2.1.0")
        self.assertTrue(p["artefakte"]["android"]["geaendert"])

    def test_merge_commits_zaehlen_nicht_doppelt(self):
        self.release()
        self.r.git("checkout", "-q", "-b", "zweig")
        self.r.commit("fix(linux): a", "linux/untis.py")
        self.r.git("checkout", "-q", "main")
        self.r.git("merge", "-q", "--no-ff", "-m", "Merge pull request #1 from x/zweig", "zweig")
        p = self.plan()
        self.assertEqual(len(p["artefakte"]["linux"]["commits"]), 1)
        self.assertEqual(p["release"]["neu"], "2.0.1")

    def test_pruefen_meldet_falsches_format(self):
        self.release()
        basis = self.r.git("rev-parse", "HEAD").strip()
        self.r.commit("Android: alter Stil", "android/a.kt")
        self.r.commit("feature(android): falscher Typ", "android/a.kt")
        self.r.commit("fix(android): richtig", "android/a.kt")
        with redirect_stdout(StringIO()) as aus:
            code = versionen.main(["pruefen", "--basis", basis, "--kopf", "HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("alter Stil", aus.getvalue())
        self.assertIn("unbekannter Typ", aus.getvalue())
        self.assertNotIn("richtig“", aus.getvalue())

    def test_tags_nur_fuer_neue_versionen(self):
        self.release(v="2.4.7", android="2.2.3")
        self.r.commit("fix(android): x", "android/a.kt")
        p = self.plan()
        self.assertTrue(p["artefakte"]["android"]["tag"])
        self.assertFalse(p["artefakte"]["windows"]["tag"])
        self.assertFalse(p["artefakte"]["linux"]["tag"])

    def test_notizen(self):
        self.release()
        self.r.commit("feat(android): Übersicht zeigt Mitteilungen", "android/a.kt")
        text = versionen.notizen(self.plan(), "o/r")
        self.assertIn("### Android 2.1.0", text)
        self.assertIn("Übersicht zeigt Mitteilungen", text)
        self.assertIn("compare/v2.0.0...v2.1.0", text)
        self.assertNotIn("### Windows", text)


class VorabTest(VersionenTest):
    """Vorabphase: X.Y.Z-beta.N."""

    def setUp(self):
        super().setUp()
        versionen.VORAB = "beta"

    def weiter(self, p):
        """Tags setzen wie der Release-Workflow."""
        for s, a in p["artefakte"].items():
            if a["tag"]:
                self.r.tag(f"{s}-v{a['neu']}")
        self.r.tag(f"v{p['release']['neu']}")

    # Die geerbten Tests des stabilen Falls gelten hier nicht.
    test_erstes_release_ist_startversion = test_patch = test_jede_aenderung_mindestens_patch = None
    test_minor_schlaegt_patch = test_major_per_ausrufezeichen_und_fusszeile = None
    test_gemeinsame_dateien = test_merge_commits_zaehlen_nicht_doppelt = test_notizen = None
    test_tags_nur_fuer_neue_versionen = None

    def test_naechste_beta_vor_der_ersten_stabilen(self):
        self.r.tag("v2.0.0-beta.1", "android-v2.0.0-beta.1", "windows-v2.0.0-beta.1", "linux-v2.0.0-beta.1")
        self.r.commit("fix(android): Absturz", "android/a.kt")
        p = self.plan()
        self.assertEqual(p["release"]["neu"], "2.0.0-beta.2")
        self.assertTrue(p["release"]["vorab"])
        self.assertEqual(p["artefakte"]["android"]["neu"], "2.0.0-beta.2")
        self.assertEqual(p["artefakte"]["windows"]["neu"], "2.0.0-beta.1")
        self.assertFalse(p["artefakte"]["windows"]["tag"])

    def test_betas_nach_stabilem_release_und_umstellen(self):
        self.release(v="2.3.0", android="2.3.0", windows="2.3.0", linux="2.3.0")
        self.r.commit("feat(android): Widget", "android/a.kt")
        p = self.plan()
        self.assertEqual((p["release"]["neu"], p["artefakte"]["android"]["neu"]), ("2.4.0-beta.1", "2.4.0-beta.1"))
        self.weiter(p)
        self.r.commit("fix(android): x", "android/a.kt")
        p = self.plan()
        self.assertEqual((p["release"]["neu"], p["artefakte"]["android"]["neu"]), ("2.4.0-beta.2", "2.4.0-beta.2"))
        self.weiter(p)
        self.r.commit("fix(windows): y", "windows/src/a.cs")
        p = self.plan()
        self.assertEqual(p["release"]["neu"], "2.4.0-beta.3")
        self.assertEqual(p["artefakte"]["windows"]["neu"], "2.3.1-beta.1")
        self.assertEqual(p["artefakte"]["android"]["neu"], "2.4.0-beta.2")
        self.assertFalse(p["artefakte"]["android"]["tag"])
        self.weiter(p)
        # Ohne neue Änderung kein weiteres Beta …
        self.assertIsNone(self.plan()["release"]["neu"])
        # … nach dem Umstellen auf stabil aber das stabile Release.
        versionen.VORAB = None
        p = self.plan()
        self.assertEqual(p["release"]["neu"], "2.4.0")
        self.assertFalse(p["release"]["vorab"])
        a = p["artefakte"]
        self.assertEqual((a["android"]["neu"], a["windows"]["neu"], a["linux"]["neu"]), ("2.4.0", "2.3.1", "2.3.0"))
        self.assertEqual((a["android"]["tag"], a["windows"]["tag"], a["linux"]["tag"]), (True, True, False))

    def test_neues_artefakt(self):
        # iPhone kam nach den ersten Betas dazu: solange es keine Dateien hat, keine Version, …
        self.r.tag("v2.0.0-beta.1", "android-v2.0.0-beta.1", "windows-v2.0.0-beta.1", "linux-v2.0.0-beta.1")
        self.r.commit("fix(android): Absturz", "android/a.kt")
        p = self.plan()
        self.assertIsNone(p["artefakte"]["ios"]["neu"])
        self.assertFalse(p["artefakte"]["ios"]["tag"])
        self.weiter(p)
        # … mit der ersten Änderung die erste Beta seiner Zielversion; Tests zählen nicht.
        self.r.commit("test(ios): Kern", "ios/Core/Tests/T.swift")
        self.assertIsNone(self.plan()["release"]["neu"])
        self.r.commit("feat(ios): iPhone-App", "ios/App/App.swift")
        p = self.plan()
        self.assertEqual((p["release"]["neu"], p["artefakte"]["ios"]["neu"]), ("2.0.0-beta.3", "2.0.0-beta.1"))
        self.assertTrue(p["artefakte"]["ios"]["tag"])

    def test_mac_nimmt_den_datenkern_mit(self):
        versionen.VORAB = None
        self.r.commit("feat(ios): iPhone-App", "ios/App/App.swift", "ios/Core/Sources/StundenplanCore/A.swift")
        self.release()
        self.r.tag("ios-v2.0.0")
        # Mit dem ersten Mac-Paket startet er bei der Zielversion; Tests und README zählen nicht.
        self.r.commit("test(mac): Speicher", "mac/Tests/T.swift", "mac/README.md")
        self.assertIsNone(self.plan()["release"]["neu"])
        self.r.commit("feat(mac): Paket", "mac/build.sh")
        a = self.plan()["artefakte"]
        self.assertEqual((a["mac"]["neu"], a["mac"]["tag"], a["ios"]["tag"]), ("2.1.0", True, False))
        self.r.tag("v2.1.0", "mac-v2.1.0")
        # Eine Änderung am Datenkern hebt iPhone und Mac, eine an der iPhone-Oberfläche nur das iPhone.
        self.r.commit("fix(ios): Rechenfehler", "ios/Core/Sources/StundenplanCore/A.swift")
        a = self.plan()["artefakte"]
        self.assertEqual((a["ios"]["neu"], a["mac"]["neu"]), ("2.0.1", "2.1.1"))
        self.r.tag("v2.1.1", "ios-v2.0.1", "mac-v2.1.1")
        self.r.commit("fix(ios): Abstand", "ios/App/App.swift")
        a = self.plan()["artefakte"]
        self.assertEqual((a["ios"]["tag"], a["mac"]["tag"]), (True, False))
        # … ein neues App-Symbol aber beide: der Mac baut es mit ein.
        self.r.commit("fix(ios): Symbol", "ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png")
        a = self.plan()["artefakte"]
        self.assertEqual((a["ios"]["tag"], a["mac"]["tag"]), (True, True))

    def test_ohne_stabiles_release_erste_stabile_ist_startversion(self):
        self.r.tag("v2.0.0-beta.1", "android-v2.0.0-beta.1", "windows-v2.0.0-beta.1", "linux-v2.0.0-beta.1")
        versionen.VORAB = None
        p = self.plan()
        self.assertEqual(p["release"]["neu"], "2.0.0")
        self.assertEqual({a["neu"] for s, a in p["artefakte"].items() if s not in SPAETER}, {"2.0.0"})
        self.assertIsNone(p["artefakte"]["ios"]["neu"])   # in diesem Repo gibt es ios/ nicht

    def test_beta_notizen(self):
        self.r.tag("v2.0.0-beta.1", "android-v2.0.0-beta.1", "windows-v2.0.0-beta.1", "linux-v2.0.0-beta.1")
        self.r.commit("fix(linux): Zeile", "linux/untis.py")
        text = versionen.notizen(self.plan(), "o/r")
        self.assertIn("Vorabversion", text)
        self.assertIn("### Linux 2.0.0-beta.2", text)
        self.assertIn("compare/v2.0.0-beta.1...v2.0.0-beta.2", text)


class WebsiteTest(unittest.TestCase):
    """„Was ist neu“: dieselbe Quelle wie die Release-Notizen, für Leser gefiltert."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alt = os.getcwd()
        os.chdir(self.tmp.name)
        self.r = Repo(Path(self.tmp.name))
        self.r.commit("feat: Anfang", "android/a.kt", "linux/untis.py")
        self.r.tag("v2.0.0-beta.1", "android-v2.0.0-beta.1", "linux-v2.0.0-beta.1")
        self.r.commit("feat(android): neues Widget (W-2)", "android/a.kt")
        self.r.commit("fix(android): nur TLS 1.2 zulassen (SI-5) (#41)", "android/a.kt")
        self.r.commit("perf(android): weniger laden (alle 30 Minuten)", "android/a.kt")
        self.r.commit("refactor(android): <intern>", "android/a.kt")
        self.r.commit("docs: Website", "docs/index.md")
        self.r.tag("v2.0.0", "android-v2.0.0")

    def tearDown(self):
        os.chdir(self.alt)
        self.tmp.cleanup()

    def test_neueste_zuerst_nur_neu_und_behoben(self):
        neu, erste = versionen.verlauf()
        self.assertEqual((neu["version"], neu["stabil"], erste["version"], erste["erste"]),
                         ("2.0.0", True, "2.0.0-beta.1", True))
        android = neu["artefakte"]["android"]
        self.assertEqual(android["neu"], ["Neues Widget"])
        self.assertEqual(android["behoben"], ["Nur TLS 1.2 zulassen", "Weniger laden (alle 30 Minuten)"])
        self.assertTrue(android["neue_version"])
        self.assertFalse(neu["artefakte"]["linux"]["neue_version"])
        self.assertNotIn("windows", neu["artefakte"])

    def test_seite(self):
        text = versionen.website(versionen.verlauf(), "https://example.invalid/r")
        self.assertLess(text.index("## Version 2.0.0 {"), text.index("## Version 2.0.0-beta.1 {"))
        self.assertIn('<span class="sw-marke">Stabil</span> ', text)
        self.assertIn('<span class="sw-marke sw-marke--beta">Beta</span> Vorabversion zum Ausprobieren', text)
        self.assertIn("[Herunterladen](https://example.invalid/r/releases/tag/v2.0.0)", text)
        self.assertIn('=== "Android"', text)
        self.assertIn("Keine Änderung. Es bleibt Version 2.0.0-beta.1.", text)
        for intern in ("SI-5", "W-2", "#41", "intern", "Website"):
            self.assertNotIn(intern, text)

    def test_das_wichtigste_auf_der_seite_und_in_den_notizen(self):
        self.assertNotIn("Das Wichtigste", versionen.website(versionen.verlauf(), "u"))
        ordner = Path(versionen.WICHTIGSTES)
        ordner.mkdir(parents=True)
        (ordner / "2.0.0.md").write_text("Es gibt ein neues Widget.\n", encoding="utf-8")
        (ordner / "2.0.1.md").write_text("Ein Fehler ist behoben.\n", encoding="utf-8")
        self.assertIn("**Das Wichtigste**\n\nEs gibt ein neues Widget.", versionen.website(versionen.verlauf(), "u"))
        vorab, versionen.VORAB = versionen.VORAB, None
        try:
            self.r.commit("fix(android): Absturz", "android/a.kt")
            self.assertIn("## Das Wichtigste\n\nEin Fehler ist behoben.", versionen.notizen(versionen.planen(), None))
        finally:
            versionen.VORAB = vorab

    def test_das_wichtigste_gilt_auch_fuer_eine_vorabversion(self):
        ordner = Path(versionen.WICHTIGSTES)
        ordner.mkdir(parents=True)
        self.r.commit("fix(android): Absturz", "android/a.kt")
        neu = versionen.planen()["release"]["neu"]
        (ordner / f"{neu}.md").write_text("Das ist neu in der Vorabversion.\n", encoding="utf-8")
        text = versionen.notizen(versionen.planen(), None)
        self.assertIn("Vorabversion: zum Ausprobieren", text)
        self.assertIn("## Das Wichtigste\n\nDas ist neu in der Vorabversion.", text)


class ReleaseBranchTest(unittest.TestCase):
    """Releases entstehen auf release; main enthält deren Merge-Commits und damit die Tags nicht."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alt = os.getcwd()
        os.chdir(self.tmp.name)
        self.r = Repo(Path(self.tmp.name))

    def tearDown(self):
        os.chdir(self.alt)
        self.tmp.cleanup()

    def freigeben(self, version: str):
        """Wie der Pull Request main → release: Merge-Commit auf release, Tags darauf."""
        self.r.git("switch", "-q", "release")
        self.r.git("merge", "-q", "--no-ff", "-m", "Merge main", "main")
        self.r.tag(f"v{version}", f"linux-v{version}")
        self.r.git("update-ref", "refs/remotes/origin/release", "HEAD")
        self.r.git("switch", "-q", "main")

    def test_tags_auf_release_zaehlen_auch_auf_main(self):
        self.r.commit("feat: Anfang", "linux/untis.py")
        self.r.git("branch", "release")
        self.r.commit("feat(linux): erstes Widget", "linux/untis.py")
        self.freigeben("2.0.0-beta.1")
        p = versionen.planen("main")
        self.assertIsNone(p["release"]["neu"])   # alles auf main ist schon veröffentlicht
        self.assertEqual(p["release"]["alt"], "2.0.0-beta.1")

        self.r.commit("fix(linux): Anzeige", "linux/untis.py")
        p = versionen.planen("main")
        self.assertEqual(p["release"]["neu"], "2.0.0-beta.2")
        self.assertEqual([c["text"] for c in p["artefakte"]["linux"]["commits"]], ["Anzeige"])
        # ohne den Branch release: main kennt das Release nicht
        self.assertIsNone(versionen.planen("main", nur_bis=True)["release"]["alt"])

        # der Release-Lauf rechnet auf release nur mit den Tags, die sein Stand enthält
        self.freigeben("2.0.0-beta.2")
        # release~1 ist das vorige Release: es sieht das neuere nicht
        self.assertEqual(versionen.planen("release~1", nur_bis=True)["release"]["alt"], "2.0.0-beta.1")
        self.assertEqual(versionen.planen("release", nur_bis=True)["release"]["alt"], "2.0.0-beta.2")


class ArtefaktTest(unittest.TestCase):
    """Die Formeln aus docs/entwicklung/releases.md („Wo die Version im Artefakt steht“)."""

    def code(self, text):
        return versionen.android_code(versionen.Version.lesen(text))

    def test_android_versioncode(self):
        self.assertEqual(self.code("2.0.0-beta.2"), 2000002)
        self.assertEqual(self.code("2.0.0"), 2000099)
        self.assertEqual(self.code("2.1.3-beta.12"), 2010312)
        self.assertEqual(self.code("10.99.99"), 10999999)

    def test_betas_ordnen_vor_der_stabilen_version(self):
        self.assertLess(self.code("2.0.0-beta.98"), self.code("2.0.0"))
        self.assertLess(self.code("2.0.0"), self.code("2.0.1-beta.1"))

    def test_grenzen(self):
        for zu_gross in ("2.100.0", "2.0.100", "2.0.0-beta.99"):
            with self.assertRaises(ValueError, msg=zu_gross):
                self.code(zu_gross)
        self.assertEqual(self.code("2.99.99-beta.98"), 2999998)

    def test_windows_nummer(self):
        nummer = lambda t: versionen.windows_nummer(versionen.Version.lesen(t))  # noqa: E731
        self.assertEqual(nummer("2.0.0"), "2.0.0.0")
        self.assertEqual(nummer("2.0.0-beta.7"), "2.0.0.7")
        self.assertEqual(nummer("2.1.4-beta.3"), "2.1.4.3")

    def test_werte_fuer_den_bau(self):
        self.assertEqual(versionen.artefakt_werte("android", "2.0.0-beta.2", "55"),
                         {"VERSION": "2.0.0-beta.2", "VERSION_CODE": "2000002"})
        self.assertEqual(versionen.artefakt_werte("android", "", "55"),
                         {"VERSION": "0.0.0-dev.55", "VERSION_CODE": "55"})
        self.assertEqual(versionen.artefakt_werte("windows", "2.0.0-beta.2", "55"),
                         {"VERSION": "2.0.0-beta.2", "ASSEMBLY_VERSION": "2.0.0.2"})
        self.assertEqual(versionen.artefakt_werte("windows", "", "55"),
                         {"VERSION": "0.0.0-dev.55", "ASSEMBLY_VERSION": ""})
        with self.assertRaises(ValueError):
            versionen.artefakt_werte("android", "zwei", "1")
        with self.assertRaises(ValueError):
            versionen.artefakt_werte("linux", "2.0.0", "1")

    def test_befehl_schreibt_github_env(self):
        with tempfile.TemporaryDirectory() as d:
            env = Path(d) / "env"
            os.environ["GITHUB_ENV"] = str(env)
            try:
                with redirect_stdout(StringIO()) as aus:
                    code = versionen.main(["artefakt", "android", "--version", "2.0.0", "--lauf", "9", "--github"])
            finally:
                del os.environ["GITHUB_ENV"]
            self.assertEqual(code, 0)
            self.assertEqual(env.read_text(), "VERSION=2.0.0\nVERSION_CODE=2000099\n")
            self.assertEqual(aus.getvalue(), "VERSION=2.0.0\nVERSION_CODE=2000099\n")
        with redirect_stdout(StringIO()):
            self.assertEqual(versionen.main(["artefakt", "android", "--version", "2.0.100"]), 1)


class MsixTest(unittest.TestCase):
    """Versionsnummer des MSIX für den Microsoft Store (GU-5): vier Zahlen, die vierte 0, die erste nicht 0, sortiert wie die Release-Versionen."""

    def nummer(self, text):
        return versionen.msix_nummer(versionen.Version.lesen(text))

    def test_abbildung(self):
        for version, erwartet in (("2.0.0-beta.1", "2.0.1.0"), ("2.0.0-beta.9", "2.0.9.0"), ("2.0.0-beta.10", "2.0.10.0"), ("2.0.0", "2.0.99.0"),
                                  ("2.0.1-beta.1", "2.0.101.0"), ("2.0.1", "2.0.199.0"), ("2.1.0-beta.3", "2.1.3.0"), ("3.0.0", "3.0.99.0"),
                                  ("2.0.654", "2.0.65499.0")):
            self.assertEqual(self.nummer(version), erwartet, version)

    def test_vierte_stelle_null_erste_nicht_null(self):
        for version in ("2.0.0-beta.9", "2.0.0", "10.20.30", "1.0.0-beta.98"):
            teile = self.nummer(version).split(".")
            self.assertEqual(len(teile), 4)
            self.assertEqual(teile[3], "0")
            self.assertGreater(int(teile[0]), 0)
            self.assertTrue(all(0 <= int(t) <= 65535 for t in teile))

    def test_ordnung_wie_die_versionen(self):
        """Jede spätere Version bekommt eine höhere Store-Nummer (der Store nimmt das höchste Paket)."""
        reihe = ["2.0.0-beta.1", "2.0.0-beta.2", "2.0.0-beta.98", "2.0.0", "2.0.1-beta.1", "2.0.1", "2.1.0-beta.1", "2.1.0", "3.0.0-beta.1", "3.0.0"]
        nummern = [tuple(int(t) for t in self.nummer(v).split(".")) for v in reihe]
        self.assertEqual(nummern, sorted(set(nummern)))

    def test_zu_grosse_versionen_brechen_ab(self):
        for version in ("2.0.655", "2.0.0-beta.99", "70000.0.0", "2.70000.0"):
            with self.assertRaises(ValueError, msg=version):
                self.nummer(version)
        with self.assertRaises(ValueError):
            versionen.msix_nummer(versionen.Version(0, 1, 0))

    def test_befehl(self):
        with redirect_stdout(StringIO()) as aus:
            self.assertEqual(versionen.main(["msix", "2.0.0-beta.9"]), 0)
        self.assertEqual(aus.getvalue().strip(), "2.0.9.0")
        with redirect_stdout(StringIO()) as aus:
            self.assertEqual(versionen.main(["msix", "kaputt", "--github"]), 1)
            self.assertEqual(versionen.main(["msix", "2.0.655", "--github"]), 1)
        self.assertIn("::error title=Version::", aus.getvalue())


class MsixPlanTest(VersionenTest):
    """Der Plan für den Release-Lauf nennt die Store-Nummer und ob Windows neu ist (nur dann gibt es eine Einreichung)."""

    def ausgabe(self):
        out = Path(self.tmp.name) / "ausgabe.txt"
        os.environ["GITHUB_OUTPUT"] = str(out)
        try:
            with redirect_stdout(StringIO()):
                self.assertEqual(versionen.main(["plan", "--github"]), 0)
        finally:
            del os.environ["GITHUB_OUTPUT"]
        return dict(z.split("=", 1) for z in out.read_text().splitlines() if "=" in z)

    def test_windows_neu(self):
        self.release()
        self.r.commit("fix(windows): Fehler", "windows/src/a.cs")
        a = self.ausgabe()
        self.assertEqual((a["windows"], a["windows_neu"], a["windows_msix"], a["windows_msix_alt"]), ("2.0.1", "true", "2.0.199.0", "2.0.99.0"))

    def test_windows_unveraendert_laedt_nichts_hoch(self):
        self.release()
        self.r.commit("fix(linux): Fehler", "linux/untis.py")
        a = self.ausgabe()
        self.assertEqual((a["windows"], a["windows_neu"], a["windows_msix"]), ("2.0.0", "false", "2.0.99.0"))


if __name__ == "__main__":
    unittest.main()
