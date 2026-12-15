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

ALLE = ["linux", "windows", "android", "ios", "mac", "swift", "docs"]


class TabelleTest(unittest.TestCase):
    def pruefen(self, faelle: dict):
        for datei, erwartet in faelle.items():
            with self.subTest(datei=datei):
                self.assertEqual(ci_betroffen.bereiche_fuer(datei), erwartet)

    def test_linux(self):
        self.pruefen({"linux/untis.py": ["linux"], "linux/test_stundenplan.py": ["linux"],
                      "linux/README.md": ["linux"]})
        # die Tests lesen die gemeinsamen Testfälle und die Farben der Gestaltung
        self.pruefen({"gemeinsam/faelle/regeln.json": ["linux", "windows", "android", "ios", "mac", "swift"],
                      "docs/gestaltung/tokens.json": ["linux", "windows", "android", "ios", "mac", "swift", "docs"]})

    def test_windows(self):
        self.pruefen({"windows/src/App.cs": ["windows"], "windows/tests/Test.cs": ["windows"]})
        # die Tests lesen die Testfälle der Diagnose
        self.pruefen({"gemeinsam/faelle/diagnose.json":
                      ["linux", "windows", "android", "ios", "mac", "swift"]})
        # und die Farben der Gestaltung und VORAB
        self.pruefen({"docs/gestaltung/tokens.json": ["linux", "windows", "android", "ios", "mac", "swift", "docs"],
                      "tools/versionen.py": ["windows", "android", "docs"]})

    def test_android(self):
        self.pruefen({"android/app/build.gradle.kts": ["android"], "android/.gitignore": ["android"],
                     "tools/android_bilder.sh": ["android"]})
        # Bau und Tests lesen LICENSE und tokens.json
        self.pruefen({"LICENSE": ["linux", "windows", "android", "ios", "mac", "swift"]})

    def test_ios(self):
        self.pruefen({"ios/App/App.swift": ["ios"], "ios/Shared/Store.swift": ["ios"],
                      "ios/Core/Tests/StundenplanCoreTests/RulesTests.swift": ["ios", "mac", "swift"],
                      "ios/Core/Sources/StundenplanCore/Untis.swift": ["ios", "mac", "swift"],
                      "gemeinsam/faelle/regeln.json": ["linux", "windows", "android", "ios", "mac", "swift"]})

    def test_mac(self):
        self.pruefen({"mac/Package.swift": ["mac", "swift"], "mac/Tests/StundenplanMacTests/StoreTests.swift": ["mac", "swift"],
                      "mac/Sources/StundenplanMac/Core": ["mac", "swift"], "mac/README.md": ["mac", "swift"]})
        # build.sh nimmt das App-Symbol der iPhone-App
        self.pruefen({"ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png": ["ios", "mac"]})

    def test_swift_laeuft_im_pull_request(self):
        # iPhone und Mac erst nach dem Merge, „swift“ (Kern und Mac unter Linux) schon im Pull Request
        self.assertNotIn("swift", ci_betroffen.APPLE)
        with mock.patch.object(ci_betroffen, "geaenderte_dateien", return_value=["ios/Core/Package.swift"]):
            ergebnis, _ = ci_betroffen.fuer_lauf("pull_request", "main", "a", "b")
        self.assertEqual([b for b, g in ergebnis.items() if g], ["swift"])

    def test_docs(self):
        self.pruefen({"docs/anleitung/linux.md": ["docs"], "docs/requirements.txt": ["docs"],
                      "mkdocs.yml": ["docs"], "tools/test_website.py": ["docs"],
                      "tools/website_bilder.py": ["docs"],
                      # die Website-Tests lesen README.md und die Vorlage für geprüfte Geräte
                      "README.md": ["docs"], ".github/ISSUE_TEMPLATE/geraet.yml": ["docs"]})

    def test_fest_konzepte_loesen_nichts_aus(self):
        # docs/feste/ ist von der Website ausgenommen (mkdocs.yml: exclude_docs); der genauere Eintrag gewinnt
        self.pruefen({"docs/feste/weihnachten.md": [], "docs/feste/bilder/x.png": [], "docs/feste.md": ["docs"],
                      "docs/entwicklung/releases.md": ["docs"]})

    def test_gemeinsam_betrifft_jede_plattform(self):
        # die gemeinsamen Testfälle, die fiktiven Daten und die Farben der Gestaltung lesen die Tests aller Plattformen
        plattformen = ["linux", "windows", "android", "ios", "mac", "swift"]
        self.pruefen({"gemeinsam/fiktiv.json": plattformen, "gemeinsam/faelle/regeln.json": plattformen,
                      "gemeinsam/faelle/webuntis/timetable.json": plattformen, "gemeinsam/README.md": plattformen,
                      "docs/gestaltung/tokens.json": plattformen + ["docs"]})

    def test_erzeuger_der_gemeinsamen_dateien_laeuft_unter_linux(self):
        self.pruefen({"tools/gemeinsam.py": ["linux"]})

    def test_gemeinsame_dateien(self):
        self.pruefen({"assets/decor/winter.png": ["linux", "windows", "android", "ios", "mac", "swift"],
                      "tools/mock_untis.py": ["linux", "windows", "android", "ios", "mac", "swift"]})

    def test_versionsrechnung_betrifft_die_website(self):
        self.pruefen({"tools/versionen.py": ["windows", "android", "docs"]})   # Windows liest VORAB, Android rechnet damit

    def test_alle(self):
        self.pruefen({".github/workflows/ci.yml": ALLE, ".github/workflows/neu.yml": ALLE,
                      "tools/ci_betroffen.py": ALLE, "tools/ci/lint_pruefen.py": ALLE})

    def test_keiner(self):
        self.pruefen({d: [] for d in (
            "TODO.md", "CLAUDE.md", "CONTRIBUTING.md", ".github/ISSUE_TEMPLATE/fehler.yml",
            ".gitignore", "tools/test_versionen.py", "tools/test_ci_betroffen.py",
            "tools/make_decor.py", "tools/make_ios_icon.py", "tools/make_logo.py",
            "konzepte/offen/lehrer.md", "konzepte/erledigt/ci-sparsam.md", "konzepte/bilder/neu.png", "docs/feste/fest.md",
            "probe/windows-widget/README.md", "probe/windows-widget/Quelle/Program.cs",
            ".claude/skills/pr/SKILL.md", ".claude/agents/umsetzer.md", "tools/pr_warten.py",
            "tools/test_pr_warten.py", "tools/test_ci_skripte.py", "tools/test_mac_signieren.py")})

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
        self.assertEqual(self.ja(basis, self.commit("TODO.md")), [])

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
                         ["linux=false", "windows=false", "android=false", "ios=false", "mac=false", "swift=false",
                          "docs=true"])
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
        self.assertEqual(ja, ["linux", "windows", "android", "swift", "docs"])
        self.assertIn("ios, mac", hinweis)
        self.assertEqual(self.ja("pull_request", "main", ["linux/untis.py"]), (["linux"], ""))
        self.assertEqual(self.ja("pull_request", "main", ["mac/Package.swift"])[0], ["swift"])
        self.assertEqual(self.ja("pull_request", "anderer-branch", ["mac/Package.swift"])[0], ["swift"])

    def test_merge_auf_main_nur_apple(self):
        self.assertEqual(self.ja("push", "main", [".github/workflows/ci.yml"])[0], ["ios", "mac"])
        self.assertEqual(self.ja("push", "main", ["mac/Package.swift", "linux/untis.py"])[0], ["mac"])   # swift lief im Pull Request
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


class DokuTest(unittest.TestCase):
    """Die Tabelle „Was im Pull Request läuft“ in docs/entwicklung/releases.md ist die von ci_betroffen.py."""

    # Name der Zeile in der Doku -> Schlüssel in TABELLE
    ZEILEN = {"Linux": "linux", "Windows": "windows", "Android (Build und Emulator)": "android", "iPhone": "ios",
              "Mac": "mac", "Swift (Linux)": "swift", "Dokumentation": "docs"}

    @staticmethod
    def zeilen() -> dict[str, set[str]]:
        """Je Zeile der Tabelle „Bereich | betroffen bei Änderungen an“ die Pfade in Code-Schreibweise."""
        text = (WURZEL / "docs/entwicklung/releases.md").read_text(encoding="utf-8")
        kopf = "| Bereich | betroffen bei Änderungen an |"
        assert text.count(kopf) == 1, "Tabelle „Bereich | betroffen bei Änderungen an“ nicht gefunden"
        zeilen = {}
        for zeile in text.split(kopf, 1)[1].split("\n\n", 1)[0].splitlines()[2:]:
            name, rest = (z.strip() for z in zeile.strip().strip("|").split("|", 1))
            zeilen[name] = set(re.findall(r"`([^`]+)`", rest))
        return zeilen

    def test_jeder_bereich_steht_in_der_doku(self):
        zeilen = self.zeilen()
        self.assertEqual(sorted(zeilen), sorted([*self.ZEILEN, "alle", "keiner"]))
        self.assertEqual(sorted(self.ZEILEN.values()), sorted(ci_betroffen.TABELLE))

    def test_doku_und_tabelle_sind_gleich(self):
        zeilen = self.zeilen()
        for name, bereich in self.ZEILEN.items():
            with self.subTest(bereich=bereich):
                self.assertEqual(zeilen[name], set(ci_betroffen.TABELLE[bereich]))
        self.assertEqual(zeilen["alle"], set(ci_betroffen.ALLE))
        # „keiner“: dazu kommt *.md im Wurzelverzeichnis
        self.assertEqual(zeilen["keiner"] - {"*.md"}, set(ci_betroffen.KEINER))
        self.assertIn("*.md", zeilen["keiner"])


class WorkflowTest(unittest.TestCase):
    def test_job_ci_wartet_auf_alle_jobs(self):
        # Pflichtprüfung ist nur „CI“: Ein Job, der in ihren needs fehlt, dürfte rot sein.
        text = (WURZEL / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        jobs = re.findall(r"^  ([a-z_-]+):$", text.split("\njobs:\n")[1], re.M)
        needs = re.search(r"\n  ergebnis:\n    name: [^\n]*'CI'[^\n]*\n    needs: \[([^\]]+)\]", text)[1]
        self.assertEqual(sorted(needs.split(", ")), sorted(j for j in jobs if j != "ergebnis"))

    def test_jeder_bereich_hat_seine_ausgabe_und_seinen_job(self):
        # „Betroffen?“ gibt jeden Bereich der Tabelle aus; jeder Job fragt nach genau einem
        text = (WURZEL / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        # Nach dem Merge auf main laufen die Jobs mit Abdeckungsmessung immer (Vergleichswert der Ratsche, GU-3)
        messen = r"(?: == 'true' \|\| steps\.nachmerge\.outputs\.messen == 'true')?"
        ausgaben = re.findall(r"^      (\w+): \$\{\{ steps\.bereiche\.outputs\.\1" + messen + r" \}\}$", text, re.M)
        self.assertEqual(ausgaben, list(ci_betroffen.TABELLE))
        mit_messung = re.findall(r"^      (\w+): \$\{\{ steps\.bereiche\.outputs\.\1 == 'true' \|\| steps\.nachmerge", text, re.M)
        self.assertEqual(mit_messung, ["linux", "windows", "android", "swift"])
        for bereich in ci_betroffen.TABELLE:
            self.assertIn(f"if: needs.betroffen.outputs.{bereich} == 'true'", text, bereich)

    def test_rechte_und_geheimnisse(self):
        # SI-8: ci.yml hat nur lesenden Zugriff; Geheimnisse (Signaturschlüssel) nutzen allein die Jobs „android“ und „mac“,
        # kein Job holt sich mehr Rechte, der Job „swift“ weder das eine noch das andere
        text = (WURZEL / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        kopf, jobs_text = text.split("\njobs:\n", 1)
        self.assertRegex(kopf, r"(?m)^permissions:\n  contents: read\n(?!  )")
        je_job = re.split(r"(?m)^  (?=[a-z_-]+:$)", jobs_text)[1:]
        self.assertEqual(len(je_job), len(re.findall(r"(?m)^  [a-z_-]+:$", jobs_text)))
        for block in je_job:
            name = block.split(":", 1)[0]
            with self.subTest(job=name):
                if name == "abdeckung":
                    # GU-3: allein dieser Job darf zusätzlich lesen, welche Artefakte es gibt, und das von main laden
                    # (actions: read), sonst nichts; er schreibt nichts, und Secrets hat er nicht
                    self.assertRegex(block, r"(?m)^    permissions:\n      contents: read\n      actions: read\n    steps:")
                else:
                    self.assertNotRegex(block, r"(?m)^    permissions:")
                if name not in ("android", "mac"):
                    self.assertNotIn("secrets.", block)
        android = next(b for b in je_job if b.startswith("android:"))
        self.assertIn("secrets.", android)
        # RFB-17: nur die vier Namen des Release-Workflows, nie die Repo-Secrets selbst (ANDROID_…), und nur im Release-Lauf
        self.assertEqual(set(re.findall(r"secrets\.(\w+)", android)),
                         {"signatur_keystore_base64", "signatur_keystore_passwort", "signatur_schluessel_name",
                          "signatur_schluessel_passwort"})
        self.assertRegex(android, r"if: inputs\.android_version != ''\n\s+env:\n\s+KEYSTORE_BASE64")
        # M-7: das Mac-Zertifikat nur unter den zwei Namen des Release-Workflows, nur im Schritt „Fest signieren“
        # und nur im Release-Lauf – der Bau davor und die Signierprobe sehen es nicht
        mac = next(b for b in je_job if b.startswith("mac:"))
        self.assertEqual(set(re.findall(r"secrets\.(\w+)", mac)),
                         {"signatur_mac_schluessel_pem", "signatur_mac_zertifikat_pem"})
        self.assertRegex(mac, r"if: inputs\.mac_version != ''\n\s+env:\n\s+MAC_SIGN_KEY_PEM: \$\{\{ secrets\.signatur_mac_schluessel_pem \}\}"
                              r"\n\s+MAC_SIGN_CERT_PEM: \$\{\{ secrets\.signatur_mac_zertifikat_pem \}\}")
        vor_dem_schritt = mac[:mac.index("- name: Fest signieren")]
        self.assertNotIn("secrets.", vor_dem_schritt)
        self.assertNotIn("MAC_SIGN", vor_dem_schritt)

    def test_abdeckung_vergleichswert_nur_von_main_und_ohne_token_im_pruefschritt(self):
        # GU-3 (SI-8): Der Vergleichswert der Ratsche kommt nur aus einem Push-Lauf von ci.yml auf main dieses Repositorys –
        # nie aus einem Pull Request oder Fork –, und der Schritt, der Code des Pull Requests ausführt, hat kein Token.
        text = (WURZEL / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        job = text.split("\n  abdeckung:\n", 1)[1].split("\n  # Je Lauf ein anderer Name", 1)[0]
        self.assertIn("workflows/ci.yml/runs?branch=main&event=push", job)
        schritte = re.split(r"(?m)^      - ", job)
        suche = next(x for x in schritte if x.startswith("name: Vergleichswert von main suchen"))
        auswerten = next(x for x in schritte if x.startswith("name: Zahlen auswerten und prüfen"))
        self.assertIn("GH_TOKEN: ${{ github.token }}", suche)
        for x in schritte:
            if x is not suche and "uses: actions/download-artifact" not in x:
                self.assertNotIn("github.token", x)
        self.assertNotIn("TOKEN", auswerten)
        # Der Lauf des Release-Workflows ruft ci.yml mit denselben zwei Rechten auf (ein aufgerufener Workflow darf nicht mehr haben)
        release = (WURZEL / ".github/workflows/release.yml").read_text(encoding="utf-8")
        build = release.split("\n  build:\n", 1)[1].split("\n    with:", 1)[0]
        self.assertIn("    permissions:\n      contents: read\n      actions: read\n    uses: ./.github/workflows/ci.yml", build)

    def test_linux_paket_nimmt_alle_module_ausser_tests_mit(self):
        # RF-7 und L6 legen neue Module in linux/ an: weder ci.yml noch install.sh dürfen sie einzeln aufzählen
        text = (WURZEL / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        schritt = text.split("- name: Linux-Paket", 1)[1].split("\n      - ", 1)[0]
        zeile = next(z.strip() for z in schritt.splitlines() if z.strip().startswith("find linux"))
        install = (WURZEL / "linux/install.sh").read_text(encoding="utf-8")
        schleife = install[install.index('for f in "$SRC"/*.py'):].split("\ndone", 1)[0] + "\ndone"
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "linux").mkdir()
            for name in ("untis.py", "feste.py", "stundenplan.py", "einstellungen.py", "texte.py", "neu.py",
                         "test_stundenplan.py", "test_neu.py", "README.md"):
                (d / "linux" / name).write_text("", encoding="utf-8")
            erwartet = {"untis.py", "feste.py", "stundenplan.py", "einstellungen.py", "texte.py", "neu.py"}
            (d / "paket").mkdir()
            subprocess.run(["bash", "-c", zeile.replace('"dist/$name/linux/"', "paket/")], cwd=d, check=True)
            self.assertEqual(erwartet, {p.name for p in (d / "paket").iterdir()})
            (d / "ziel").mkdir()
            subprocess.run(["sh", "-c", schleife], cwd=d, check=True, env={"SRC": str(d / "linux"), "DEST": str(d / "ziel"), "PATH": os.environ["PATH"]})
            self.assertEqual(erwartet, {p.name for p in (d / "ziel").iterdir()})

    def test_verweis_des_mac_auf_den_kern(self):
        # Der Job „Swift (Linux)“ prüft ihn in der CI; hier derselbe Stand im Arbeitsordner
        verweis = WURZEL / "mac/Sources/StundenplanMac/Core"
        self.assertTrue(verweis.is_symlink())
        self.assertEqual(verweis.resolve(), (WURZEL / "ios/Core/Sources/StundenplanCore").resolve())


if __name__ == "__main__":
    unittest.main()
