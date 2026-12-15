"""Tests für tools/ci/store_einreichen.py: ohne Secrets überspringen, mit Secrets fehlerlos oder laut, nie Zugangsdaten in der Ausgabe (SI-8).
Start: python3 -m unittest -v tools/test_store_einreichen.py"""
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "ci"))
import store_einreichen as se  # noqa: E402

TENANT = "11111111-2222-3333-4444-555555555555"
CLIENT = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
GEHEIM = "geheimer~Wert.der.nie.im.Protokoll.steht"
VOLL = {"MSSTORE_TENANT_ID": TENANT, "MSSTORE_CLIENT_ID": CLIENT, "MSSTORE_CLIENT_SECRET": GEHEIM, "MSSTORE_SELLER_ID": "123456789"}
IDENT = lambda profil: {"produkt_id": "9N0000000000"}   # noqa: E731


class Ablauf:
    """Ersatz für subprocess.run: merkt sich die Aufrufe und liefert die gewünschten Rückgabecodes."""

    def __init__(self, codes=(0, 0, 0), zeitueberschreitung=False):
        self.aufrufe, self.codes, self.zeit = [], list(codes), zeitueberschreitung

    def __call__(self, befehl, timeout=None):
        self.aufrufe.append(befehl)
        if self.zeit:
            raise subprocess.TimeoutExpired(befehl, timeout)
        return SimpleNamespace(returncode=self.codes.pop(0))


class StoreEinreichenTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bundle = Path(self.tmp.name) / "StundenplanWidget-Windows-Store-2.0.0-beta.10.msixbundle"
        self.bundle.write_bytes(b"x")

    def tearDown(self):
        self.tmp.cleanup()

    def lauf(self, umgebung, ablauf=None, bundle=None, **kw):
        ablauf = ablauf or Ablauf()
        kw.setdefault("identitaet", IDENT)
        kw.setdefault("suchen", lambda n: "/pfad/" + n)
        with redirect_stdout(StringIO()) as aus:
            code = se.einreichen(bundle or self.bundle, umgebung, ausfuehren=ablauf, **kw)
        return code, aus.getvalue(), ablauf

    def test_ohne_secrets_wird_uebersprungen_mit_meldung(self):
        code, aus, ablauf = self.lauf({})
        self.assertEqual(code, 0)
        self.assertEqual(ablauf.aufrufe, [])
        self.assertIn("::notice", aus)
        for name in se.SECRETS:
            self.assertIn(name, aus)
        self.assertIn("übersprungen", aus)

    def test_ein_fehlendes_secret_reicht_zum_ueberspringen(self):
        for name in se.SECRETS:
            umgebung = {k: v for k, v in VOLL.items() if k != name}
            code, aus, ablauf = self.lauf(umgebung)
            self.assertEqual((code, ablauf.aufrufe), (0, []), name)
            self.assertIn(name, aus)
            self.assertNotIn(GEHEIM, aus)
        code, aus, ablauf = self.lauf({**VOLL, "MSSTORE_SELLER_ID": "  "})   # nur Leerraum zählt als fehlend
        self.assertEqual((code, ablauf.aufrufe), (0, []))

    def test_ohne_secrets_auch_ohne_paket_kein_fehler(self):
        """Ohne Secrets wird nichts angefasst, auch kein Paket verlangt: der Release läuft durch."""
        code, _, ablauf = self.lauf({}, bundle=Path(self.tmp.name) / "gibt-es-nicht.msixbundle")
        self.assertEqual((code, ablauf.aufrufe), (0, []))

    def test_alles_da_reconfigure_dann_publish(self):
        code, aus, ablauf = self.lauf(VOLL)
        self.assertEqual(code, 0)
        self.assertEqual([a[:2] for a in ablauf.aufrufe], [["msstore", "reconfigure"], ["msstore", "settings"], ["msstore", "publish"]])
        reconf, telemetrie, publish = ablauf.aufrufe
        self.assertEqual(telemetrie, ["msstore", "settings", "--enableTelemetry", "false"], "Telemetrie aus: nach der Einrichtung, vor dem Upload")
        self.assertEqual(reconf[reconf.index("--tenantId") + 1], TENANT)
        self.assertEqual(reconf[reconf.index("--clientSecret") + 1], GEHEIM)
        self.assertEqual(reconf[reconf.index("--sellerId") + 1], "123456789")
        self.assertEqual(publish, ["msstore", "publish", str(self.bundle), "--appId", "9N0000000000"])
        self.assertIn("eingereicht", aus)

    def test_zugangsdaten_stehen_nie_in_der_ausgabe(self):
        for ablauf in (Ablauf(), Ablauf((1, 0, 0)), Ablauf((0, 1, 0)), Ablauf((0, 0, 1)), Ablauf(zeitueberschreitung=True)):
            _, aus, _ = self.lauf(VOLL, ablauf)
            for wert in (GEHEIM, TENANT, CLIENT, "123456789"):
                self.assertNotIn(wert, aus)

    def test_scheitert_laut_wenn_die_cli_scheitert(self):
        code, aus, ablauf = self.lauf(VOLL, Ablauf((3,)))
        self.assertEqual(code, 1)
        self.assertEqual(len(ablauf.aufrufe), 1, "nach einem fehlgeschlagenen reconfigure wird nichts hochgeladen")
        self.assertIn("::error", aus)
        self.assertIn("Code 3", aus)
        code, aus, _ = self.lauf(VOLL, Ablauf((0, 0, 5)))
        self.assertEqual(code, 1)
        self.assertIn("msstore publish ist gescheitert", aus)

    def test_zeitueberschreitung_ist_ein_fehler(self):
        code, aus, _ = self.lauf(VOLL, Ablauf(zeitueberschreitung=True))
        self.assertEqual(code, 1)
        self.assertIn("nicht geantwortet", aus)

    def test_mit_secrets_aber_ohne_paket_ist_ein_fehler(self):
        code, aus, ablauf = self.lauf(VOLL, bundle=Path(self.tmp.name) / "fehlt.msixbundle")
        self.assertEqual((code, ablauf.aufrufe), (1, []))
        self.assertIn("fehlt", aus)

    def test_ohne_installierte_cli_ein_fehler(self):
        code, aus, ablauf = self.lauf(VOLL, suchen=lambda n: None)
        self.assertEqual((code, ablauf.aufrufe), (1, []))
        self.assertIn("nicht installiert", aus)

    def test_platzhalter_in_der_identitaet_ist_ein_fehler_mit_den_secrets(self):
        import manifest

        def platzhalter(profil):
            raise manifest.IdentitaetFehler("Die Paketidentität ... noch nicht eingetragen")
        code, aus, ablauf = self.lauf(VOLL, identitaet=platzhalter)
        self.assertEqual((code, ablauf.aufrufe), (1, []))
        self.assertIn("noch nicht eingetragen", aus)

    def test_ungueltige_guid_wird_ohne_den_wert_gemeldet(self):
        for name in ("MSSTORE_TENANT_ID", "MSSTORE_CLIENT_ID"):
            code, aus, ablauf = self.lauf({**VOLL, name: "keine-guid-sondern-geheim"})
            self.assertEqual((code, ablauf.aufrufe), (1, []), name)
            self.assertIn(name, aus)
            self.assertNotIn("keine-guid-sondern-geheim", aus)

    def test_trockenlauf_ruft_die_cli_nie_auf(self):
        code, aus, ablauf = self.lauf(VOLL, trocken=True)
        self.assertEqual((code, ablauf.aufrufe), (0, []))
        self.assertIn("Trockenlauf", aus)
        code, aus, ablauf = self.lauf({}, trocken=True)   # ohne Secrets: dieselbe Meldung wie sonst
        self.assertEqual((code, ablauf.aufrufe), (0, []))

    def test_zusammenfassung_wird_geschrieben(self):
        import os
        datei = Path(self.tmp.name) / "zusammenfassung.md"
        os.environ["GITHUB_STEP_SUMMARY"] = str(datei)
        try:
            self.lauf({})
            self.lauf(VOLL)
        finally:
            del os.environ["GITHUB_STEP_SUMMARY"]
        text = datei.read_text(encoding="utf-8")
        self.assertIn("fehlen die Secrets", text)
        self.assertIn("eingereicht", text)
        self.assertNotIn(GEHEIM, text)

    def test_main_mit_echter_identitaet_ist_ohne_secrets_ein_erfolg(self):
        with redirect_stdout(StringIO()) as aus:
            env = {k: "" for k in se.SECRETS}
            import os
            alt = dict(os.environ)
            os.environ.update(env)
            try:
                code = se.main(["--bundle", str(self.bundle)])
            finally:
                os.environ.clear()
                os.environ.update(alt)
        self.assertEqual(code, 0)
        self.assertIn("übersprungen", aus.getvalue())


if __name__ == "__main__":
    unittest.main()
