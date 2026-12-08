"""Tests für mac/signieren.sh und seinen Aufruf in mac/build.sh, ohne Mac: `security` und `codesign` sind
Attrappen, die ihre Aufrufe in eine Datei schreiben. Geprüft wird die Logik (welcher Zweig, Aufräumen,
nichts Geheimes in der Ausgabe) – nicht, ob macOS das Zertifikat annimmt; das zeigt erst der Release-Lauf.
Start: python3 -m unittest -v tools/test_mac_signieren.py"""
import base64
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKRIPT = ROOT / "mac" / "signieren.sh"
KENNUNG = "A" * 40
PASSWORT = "geheimes-passwort-xyz"
P12 = base64.b64encode(b"kein-echtes-p12-sondern-nur-bytes").decode()

SECURITY = """#!/bin/sh
echo "security $*" >> "$LOG"
case "$1" in
  create-keychain) : > "$4" ;;
  find-identity) printf '  1) %s "Stundenplan Widget Mac" (CSSMERR_TP_NOT_TRUSTED)\\n     1 identities found\\n' "$KENNUNG" ;;
  delete-keychain) rm -f "$2" ;;
esac
"""
CODESIGN = """#!/bin/sh
echo "codesign $*" >> "$LOG"
[ -z "${CODESIGN_FEHLER:-}" ]
"""


class SignierenTest(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.bin = self.d / "bin"
        self.bin.mkdir()
        for name, text in (("security", SECURITY), ("codesign", CODESIGN)):
            (self.bin / name).write_text(text)
            (self.bin / name).chmod(0o755)
        self.log = self.d / "log.txt"
        self.tmp = self.d / "tmp"
        self.tmp.mkdir()

    def laufen(self, **umgebung):
        env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "LOG": str(self.log), "KENNUNG": KENNUNG,
               "TMPDIR": str(self.tmp), "HOME": str(self.d)}
        env.update(umgebung)
        p = subprocess.run(["sh", str(SKRIPT), "/x/App.app"], env=env, capture_output=True, text=True)
        log = self.log.read_text().splitlines() if self.log.exists() else []
        return p, log

    def test_ohne_secrets_ad_hoc(self):
        p, log = self.laufen()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(log, ["codesign --force --sign - /x/App.app"])
        self.assertIn("ad hoc", p.stdout)

    def test_leere_secrets_sind_ad_hoc(self):
        # In Pull-Request-Läufen werden die Secrets leer eingesetzt
        p, log = self.laufen(MAC_SIGN_P12_BASE64="", MAC_SIGN_PASSWORD="")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(log, ["codesign --force --sign - /x/App.app"])

    def test_nur_ein_secret_scheitert(self):
        for env in ({"MAC_SIGN_P12_BASE64": P12}, {"MAC_SIGN_PASSWORD": PASSWORT}):
            p, log = self.laufen(**env)
            self.assertEqual(p.returncode, 1)
            self.assertEqual(log, [], "darf weder signieren noch Schlüsselbund anlegen")
            self.assertNotIn(PASSWORT, p.stdout + p.stderr)
            self.log.unlink(missing_ok=True)

    def test_festes_zertifikat(self):
        p, log = self.laufen(MAC_SIGN_P12_BASE64=P12, MAC_SIGN_PASSWORD=PASSWORT)
        self.assertEqual(p.returncode, 0, p.stderr)
        cmds = [z.split()[1] for z in log if z.startswith("security")]
        self.assertEqual(cmds, ["create-keychain", "set-keychain-settings", "unlock-keychain", "import",
                                "set-key-partition-list", "find-identity", "delete-keychain"])
        sign = [z for z in log if z.startswith("codesign")]
        self.assertEqual(len(sign), 1)
        self.assertIn(f"--sign {KENNUNG}", sign[0])
        self.assertIn("--keychain ", sign[0])
        self.assertNotIn("--sign -", sign[0])
        self.assertTrue(sign[0].endswith("/x/App.app"))
        # Signiert wird, bevor der Schlüsselbund verschwindet
        self.assertLess(log.index(sign[0]), log.index(next(z for z in log if "delete-keychain" in z)))
        self.assertIn(KENNUNG, p.stdout)

    def test_nichts_geheimes_in_der_ausgabe(self):
        p, _ = self.laufen(MAC_SIGN_P12_BASE64=P12, MAC_SIGN_PASSWORD=PASSWORT)
        self.assertNotIn(PASSWORT, p.stdout + p.stderr)
        self.assertNotIn(P12, p.stdout + p.stderr)

    def test_aufgeraeumt_auch_bei_fehler(self):
        p, log = self.laufen(MAC_SIGN_P12_BASE64=P12, MAC_SIGN_PASSWORD=PASSWORT, CODESIGN_FEHLER="1")
        self.assertNotEqual(p.returncode, 0)
        self.assertTrue(any("delete-keychain" in z for z in log), "Schlüsselbund muss gelöscht werden")
        self.assertEqual(list(self.tmp.iterdir()), [], "Arbeitsordner mit dem .p12 muss weg sein")

    def test_aufgeraeumt_nach_erfolg(self):
        self.laufen(MAC_SIGN_P12_BASE64=P12, MAC_SIGN_PASSWORD=PASSWORT)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_p12_wird_entschluesselt(self):
        # Das Zertifikat kommt unverändert aus dem base64-Secret beim Import an
        (self.bin / "security").write_text(SECURITY.replace(
            'case "$1" in', 'case "$1" in\n  import) cp "$2" "$LOG.p12" ;;'))
        p, _ = self.laufen(MAC_SIGN_P12_BASE64=P12, MAC_SIGN_PASSWORD=PASSWORT)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(Path(f"{self.log}.p12").read_bytes(), b"kein-echtes-p12-sondern-nur-bytes")

    def test_keine_oder_mehrere_identitaeten_scheitern(self):
        (self.bin / "security").write_text(SECURITY.replace("find-identity)", "find-identity) exit 0 ;;\n  x)"))
        p, log = self.laufen(MAC_SIGN_P12_BASE64=P12, MAC_SIGN_PASSWORD=PASSWORT)
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse(any(z.startswith("codesign") for z in log))
        self.assertTrue(any("delete-keychain" in z for z in log))


class BuildTest(unittest.TestCase):
    def test_build_ruft_signieren(self):
        text = (ROOT / "mac" / "build.sh").read_text()
        self.assertIn('sh "$here/signieren.sh" "$app"', text)
        self.assertNotIn("codesign", text.replace("signieren.sh", ""), "Signatur gehört allein in signieren.sh")
        # Signatur vor dem ZIP, sonst steckt im Paket die falsche
        self.assertLess(text.index("signieren.sh\" \"$app\""), text.index("ditto -c -k"))

    def test_shellcheck(self):
        if not shutil.which("shellcheck"):
            self.skipTest("shellcheck fehlt (läuft in der CI)")
        p = subprocess.run(["shellcheck", str(ROOT / "mac/build.sh"), str(SKRIPT)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)


class WorkflowTest(unittest.TestCase):
    """Die Secrets gibt es nur im Release-Lauf und nur unter eigenen Namen (RF-4, SI-8, SI-9)."""

    def test_secrets_nur_ueber_den_release_aufruf(self):
        release = (ROOT / ".github/workflows/release.yml").read_text()
        ci = (ROOT / ".github/workflows/ci.yml").read_text()
        self.assertNotRegex(release, r"(?m)^\s*secrets:\s*inherit")
        self.assertIn("signatur_mac_p12_base64: ${{ secrets.MAC_SIGN_P12_BASE64 }}", release)
        self.assertIn("signatur_mac_passwort: ${{ secrets.MAC_SIGN_PASSWORD }}", release)
        for name in ("MAC_SIGN_P12_BASE64", "MAC_SIGN_PASSWORD"):
            self.assertNotIn(f"secrets.{name}", ci, "ci.yml kennt die Secrets nur unter den Namen signatur_*")
        # nur der eine Schritt „Paket bauen“ bekommt sie
        self.assertEqual(ci.count("secrets.signatur_mac_p12_base64"), 1)
        self.assertEqual(ci.count("secrets.signatur_mac_passwort"), 1)
        schritt = ci[ci.index("- name: Paket bauen"):ci.index("- name: Paket prüfen")]
        self.assertIn("secrets.signatur_mac_p12_base64", schritt)
        self.assertIn("secrets.signatur_mac_passwort", schritt)


if __name__ == "__main__":
    unittest.main()
