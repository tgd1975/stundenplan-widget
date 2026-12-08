"""Tests für mac/signieren.sh und seinen Aufruf in mac/build.sh, ohne Mac: `security`, `codesign` und
`ditto` sind Attrappen, die ihre Aufrufe in eine Datei schreiben. Geprüft wird die Logik (welcher Zweig,
Aufräumen, nichts Geheimes in der Ausgabe, die Verdrahtung der Workflows) – nicht, ob macOS das Zertifikat
annimmt; das zeigt die Signierprobe auf dem macOS-Runner (tools/ci/mac_signierprobe.sh).
Start: python3 -m unittest -v tools/test_mac_signieren.py"""
import os
import shutil
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKRIPT = ROOT / "mac" / "signieren.sh"
KENNUNG = "A" * 40
SCHLUESSEL = "-----BEGIN PRIVATE KEY-----\nSCHLUESSEL-GEHEIM-xyz\n-----END PRIVATE KEY-----"
ZERTIFIKAT = "-----BEGIN CERTIFICATE-----\nZERTIFIKAT-abc\n-----END CERTIFICATE-----"
SECRETS = {"MAC_SIGN_KEY_PEM": SCHLUESSEL, "MAC_SIGN_CERT_PEM": ZERTIFIKAT}

SECURITY = """#!/bin/sh
echo "security $*" >> "$LOG"
case "$1" in
  create-keychain) : > "$4" ;;
  import)
    datei=$2; typ=""; form=""
    while [ $# -gt 0 ]; do
      case "$1" in -t) typ=$2 ;; -f) form=$2 ;; esac
      shift
    done
    cp "$datei" "$LOG.import.$typ"
    if [ -n "${IMPORT_OPENSSL_FEHLER:-}" ] && [ "$typ" = priv ] && [ "$form" = openssl ]; then exit 1; fi
    if [ -n "${IMPORT_PRIV_FEHLER:-}" ] && [ "$typ" = priv ]; then exit 1; fi ;;
  find-identity) [ -n "${KEINE_IDENTITAET:-}" ] || printf '  1) %s "Probe" (CSSMERR_TP_NOT_TRUSTED)\\n     1 identities found\\n' "$KENNUNG" ;;
  list-keychains) case " $* " in *" -s "*) ;; *) [ -n "${LISTE_LEER:-}" ] || printf '    "/Users/x/login.keychain-db"\\n    "/Users/x/Library/Mit Leerzeichen.keychain-db"\\n' ;; esac ;;
  delete-keychain) rm -f "$2" ;;
esac
"""
CODESIGN = """#!/bin/sh
echo "codesign $*" >> "$LOG"
[ -z "${CODESIGN_WARTEN:-}" ] || { : > "$LOG.gestartet"; sleep "$CODESIGN_WARTEN"; }
[ -z "${CODESIGN_FEHLER:-}" ]
"""
DITTO = """#!/bin/sh
echo "ditto $*" >> "$LOG"
for ziel; do :; done
echo neu > "$ziel"
"""


class Attrappen(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.bin = self.d / "bin"
        self.bin.mkdir()
        for name, text in (("security", SECURITY), ("codesign", CODESIGN), ("ditto", DITTO)):
            (self.bin / name).write_text(text)
            (self.bin / name).chmod(0o755)
        self.log = self.d / "log.txt"
        self.tmp = self.d / "tmp"
        self.tmp.mkdir()

    def umgebung(self, **mehr):
        env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "LOG": str(self.log), "KENNUNG": KENNUNG,
               "TMPDIR": str(self.tmp), "HOME": str(self.d)}
        env.update(mehr)
        return env

    def lesen(self):
        return self.log.read_text().splitlines() if self.log.exists() else []


class SignierenTest(Attrappen):
    def suchliste_zurueck(self, log):
        """Die Suchliste der Schlüsselbunde steht am Ende wieder wie am Anfang (S2): erst der eigene Schlüsselbund
        davor, dann die alte Liste allein; ein Pfad mit Leerzeichen bleibt ein Pfad."""
        listen = [z for z in log if z.startswith("security list-keychains") and " -s " in z]
        self.assertEqual(len(listen), 2, listen)
        self.assertIn("signieren.keychain-db /Users/x/login.keychain-db /Users/x/Library/Mit Leerzeichen.keychain-db",
                      listen[0])
        self.assertTrue(listen[1].endswith("-s /Users/x/login.keychain-db /Users/x/Library/Mit Leerzeichen.keychain-db"),
                        listen[1])
        self.assertLess(log.index(listen[1]), log.index(next(z for z in log if "delete-keychain" in z)))

    def laufen(self, **umgebung):
        p = subprocess.run(["sh", str(SKRIPT), "/x/App.app"], env=self.umgebung(**umgebung),
                           capture_output=True, text=True)
        return p, self.lesen()

    def test_ohne_secrets_ad_hoc(self):
        p, log = self.laufen()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(log, ["codesign --force --sign - /x/App.app"])
        self.assertIn("ad hoc", p.stdout)

    def test_leere_secrets_sind_ad_hoc(self):
        # In Läufen ohne hinterlegte Secrets werden sie leer eingesetzt
        p, log = self.laufen(MAC_SIGN_KEY_PEM="", MAC_SIGN_CERT_PEM="")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(log, ["codesign --force --sign - /x/App.app"])

    def test_nur_ein_secret_scheitert(self):
        for name, wert in SECRETS.items():
            p, log = self.laufen(**{name: wert})
            self.assertEqual(p.returncode, 1)
            self.assertEqual(log, [], "darf weder signieren noch Schlüsselbund anlegen")
            self.assertNotIn("GEHEIM", p.stdout + p.stderr)
            self.log.unlink(missing_ok=True)

    def test_festes_zertifikat(self):
        p, log = self.laufen(**SECRETS)
        self.assertEqual(p.returncode, 0, p.stderr)
        cmds = [z.split()[1] for z in log if z.startswith("security")]
        self.assertEqual(cmds, ["create-keychain", "list-keychains", "list-keychains", "set-keychain-settings", "unlock-keychain",
                                "import", "import", "set-key-partition-list", "find-identity", "list-keychains",
                                "delete-keychain"])
        importe = [z for z in log if z.startswith("security import")]
        self.assertIn("-t priv -f openssl -T /usr/bin/codesign", importe[0])
        self.assertIn("-t cert -f openssl", importe[1])
        self.assertTrue(all(" -P " not in z for z in importe), "kein Passwort mehr auf der Befehlszeile")
        sign = [z for z in log if z.startswith("codesign")]
        self.assertEqual(len(sign), 1)
        self.assertIn(f"--sign {KENNUNG}", sign[0])
        self.assertIn("--keychain ", sign[0])
        self.assertTrue(sign[0].endswith("/x/App.app"))
        # Signiert wird, bevor der Schlüsselbund verschwindet
        self.assertLess(log.index(sign[0]), log.index(next(z for z in log if "delete-keychain" in z)))
        self.assertIn(KENNUNG, p.stdout)
        self.suchliste_zurueck(log)

    def test_pem_kommt_unveraendert_an(self):
        self.laufen(**SECRETS)
        self.assertEqual(Path(f"{self.log}.import.priv").read_text().strip(), SCHLUESSEL)
        self.assertEqual(Path(f"{self.log}.import.cert").read_text().strip(), ZERTIFIKAT)

    def test_pkcs8_als_zweiter_versuch(self):
        p, log = self.laufen(IMPORT_OPENSSL_FEHLER="1", **SECRETS)
        self.assertEqual(p.returncode, 0, p.stderr)
        privat = [z for z in log if z.startswith("security import") and "-t priv" in z]
        self.assertEqual(len(privat), 2)
        self.assertIn("-f openssl", privat[0])
        self.assertIn("-f pkcs8", privat[1])

    def test_schluessel_in_keiner_form_angenommen(self):
        # Auch die Umwandlungen mit openssl scheitern an dem Attrappen-Schlüssel; das Skript bricht ab und räumt auf
        p, log = self.laufen(IMPORT_PRIV_FEHLER="1", **SECRETS)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("keiner Form", p.stderr)
        self.assertFalse(any(z.startswith("codesign") for z in log))
        self.assertTrue(any("delete-keychain" in z for z in log))
        self.suchliste_zurueck(log)
        self.assertEqual(list(self.tmp.iterdir()), [])
        for geheim in ("GEHEIM", "PRIVATE KEY"):
            self.assertNotIn(geheim, p.stdout + p.stderr)

    def test_nichts_geheimes_in_der_ausgabe(self):
        p, _ = self.laufen(**SECRETS)
        for geheim in ("GEHEIM", "ZERTIFIKAT-abc", "PRIVATE KEY"):
            self.assertNotIn(geheim, p.stdout + p.stderr)

    def test_aufgeraeumt_nach_erfolg(self):
        self.laufen(**SECRETS)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_aufgeraeumt_auch_bei_fehler(self):
        p, log = self.laufen(CODESIGN_FEHLER="1", **SECRETS)
        self.assertNotEqual(p.returncode, 0)
        self.assertTrue(any("delete-keychain" in z for z in log), "Schlüsselbund muss gelöscht werden")
        self.suchliste_zurueck(log)
        self.assertEqual(list(self.tmp.iterdir()), [], "Arbeitsordner mit dem Schlüssel muss weg sein")

    def test_aufgeraeumt_bei_abbruch_von_aussen(self):
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            with self.subTest(signal=sig.name):
                self.log.unlink(missing_ok=True)
                Path(f"{self.log}.gestartet").unlink(missing_ok=True)
                prozess = subprocess.Popen(["sh", str(SKRIPT), "/x/App.app"],
                                           env=self.umgebung(CODESIGN_WARTEN="1", **SECRETS),
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                           start_new_session=True)
                for _ in range(100):
                    if Path(f"{self.log}.gestartet").exists():
                        break
                    time.sleep(0.05)
                else:
                    prozess.kill()
                    self.fail("codesign-Attrappe nicht gestartet")
                prozess.send_signal(sig)
                prozess.wait(timeout=10)
                self.assertNotEqual(prozess.returncode, 0)
                self.assertTrue(any("delete-keychain" in z for z in self.lesen()))
                self.suchliste_zurueck(self.lesen())
                self.assertEqual(list(self.tmp.iterdir()), [])
                time.sleep(1)  # die Attrappe schläft noch; nicht in den nächsten Durchlauf hineinlaufen

    def test_keine_identitaet_scheitert_und_raeumt_auf(self):
        p, log = self.laufen(KEINE_IDENTITAET="1", **SECRETS)
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse(any(z.startswith("codesign") for z in log))
        self.assertTrue(any("delete-keychain" in z for z in log))
        self.suchliste_zurueck(log)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_leere_suchliste_bricht_vor_dem_aendern_ab(self):
        # S3: ohne die alte Liste ließe sie sich nicht zurückstellen – dann gar nicht erst ändern
        p, log = self.laufen(LISTE_LEER="1", **SECRETS)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("Suchliste", p.stderr)
        self.assertFalse(any(" -s " in z for z in log if z.startswith("security list-keychains")), log)
        self.assertFalse(any(z.startswith("codesign") for z in log))
        self.assertTrue(any("delete-keychain" in z for z in log))
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_openssl_nur_das_des_systems(self):
        # S1: auf dem Runner steht ein anderes OpenSSL (Homebrew 1.1.1) im PATH; umgewandelt wird mit /usr/bin/openssl
        for name in ("mac/signieren.sh", "tools/ci/mac_signierprobe.sh"):
            text = (ROOT / name).read_text()
            self.assertIn("openssl=/usr/bin/openssl", text, name)
            for nr, zeile in enumerate(text.splitlines(), 1):
                code = zeile.split("#", 1)[0]
                self.assertNotRegex(code, r"(^|[\s{|;(])openssl\s+(rsa|pkcs8|x509|req|version)\b", f"{name}:{nr}: {zeile}")


class BuildTest(Attrappen):
    def test_build_ruft_signieren_vor_dem_zip(self):
        text = (ROOT / "mac" / "build.sh").read_text()
        self.assertIn('sh "$here/signieren.sh" "$app"', text)
        self.assertNotIn("codesign", text.replace("signieren.sh", "").replace("codesign-", ""),
                         "Signatur gehört allein in signieren.sh")
        self.assertLess(text.index('signieren.sh" "$app"'), text.index("ditto -c -k"))

    def nur_signieren(self, mit_app=True, **umgebung):
        mac = self.d / "repo" / "mac"
        mac.mkdir(parents=True)
        for name in ("build.sh", "signieren.sh"):
            shutil.copy(ROOT / "mac" / name, mac / name)
        if mit_app:
            (mac / "dist" / "StundenplanWidget.app").mkdir(parents=True)
            (mac / "dist" / "StundenplanWidget-macOS-1.2.3-beta.4.zip").write_text("alt")
        p = subprocess.run(["sh", str(mac / "build.sh"), "--nur-signieren"], capture_output=True, text=True,
                           env=self.umgebung(VERSION="1.2.3-beta.4", **umgebung))
        return p, mac

    def test_nur_signieren_signiert_und_packt_neu(self):
        p, mac = self.nur_signieren(**SECRETS)
        self.assertEqual(p.returncode, 0, p.stderr)
        log = self.lesen()
        sign = [z for z in log if z.startswith("codesign")]
        self.assertEqual(len(sign), 1)
        self.assertIn(f"--sign {KENNUNG}", sign[0])
        self.assertTrue(sign[0].endswith(str(mac / "dist" / "StundenplanWidget.app")))
        zip_ = mac / "dist" / "StundenplanWidget-macOS-1.2.3-beta.4.zip"
        self.assertEqual(zip_.read_text().strip(), "neu", "ZIP wird nach der Signatur neu gepackt")
        self.assertLess(log.index(sign[0]), next(i for i, z in enumerate(log) if z.startswith("ditto")))
        self.assertFalse(any(z.startswith(("swift", "lipo")) for z in log), "baut nichts neu")

    def test_nur_signieren_ohne_app_scheitert(self):
        p, _ = self.nur_signieren(mit_app=False, **SECRETS)
        self.assertEqual(p.returncode, 1)
        self.assertIn("--paket", p.stderr)
        self.assertEqual(self.lesen(), [])

    def test_shellcheck(self):
        if not shutil.which("shellcheck"):
            self.skipTest("shellcheck fehlt (läuft in der CI)")
        dateien = [str(ROOT / "mac/build.sh"), str(SKRIPT), str(ROOT / "tools/ci/mac_signierprobe.sh")]
        p = subprocess.run(["shellcheck", *dateien], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)


class WorkflowTest(unittest.TestCase):
    """Die Secrets gibt es nur im Release-Lauf, nur unter eigenen Namen und nur in einem Schritt (RF-4, SI-8)."""

    def test_verdrahtung(self):
        release = (ROOT / ".github/workflows/release.yml").read_text()
        ci = (ROOT / ".github/workflows/ci.yml").read_text()
        self.assertNotRegex(release, r"(?m)^\s*secrets:\s*inherit")
        self.assertIn("signatur_mac_schluessel_pem: ${{ secrets.MAC_SIGN_KEY_PEM }}", release)
        self.assertIn("signatur_mac_zertifikat_pem: ${{ secrets.MAC_SIGN_CERT_PEM }}", release)
        self.assertNotRegex(ci, r"secrets\.MAC_SIGN")
        self.assertEqual(ci.count("secrets.signatur_mac_schluessel_pem"), 1)
        self.assertEqual(ci.count("secrets.signatur_mac_zertifikat_pem"), 1)
        # Bauen und Probe laufen ohne Secrets; das Zertifikat sieht erst der eigene Schritt danach
        bauen = ci[ci.index("- name: Paket bauen"):ci.index("- name: Signierprobe")]
        self.assertNotIn("secrets.", bauen)
        self.assertNotIn("MAC_SIGN", bauen)
        self.assertLess(ci.index("- name: Fest signieren"), ci.index("- name: Paket prüfen"))
        self.assertIn("tools/ci/mac_signierprobe.sh", ci)
        self.assertNotRegex(ci[ci.index("- name: Signierprobe"):ci.index("- name: Fest signieren")], r"secrets\.")


if __name__ == "__main__":
    unittest.main()
