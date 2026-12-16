"""Tests für tools/website_bilder.py mit gestelltem oxipng (die Bibliothek ist nur im `uv run`-Block).
Start: python3 -m unittest -v tools/test_website_bilder.py"""
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))


def oxipng_attrappe():
    m = types.ModuleType("oxipng")
    m.StripChunks = types.SimpleNamespace(safe=lambda: "safe")
    m.optimize = lambda quelle, ziel, **kw: Path(ziel).write_bytes(Path(quelle).read_bytes())
    m.optimize_from_memory = lambda daten, **kw: daten
    return m


PNG = b"\x89PNG\r\n\x1a\n" + b"bild"


class WebsiteBilderTest(unittest.TestCase):
    def setUp(self):
        with mock.patch.dict(sys.modules, {"oxipng": oxipng_attrappe()}):
            sys.modules.pop("website_bilder", None)
            import website_bilder
            self.wb = website_bilder
        self.addCleanup(sys.modules.pop, "website_bilder", None)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.quelle = Path(self.tmp.name) / "quelle"
        self.ziel = Path(self.tmp.name) / "ziel"
        self.quelle.mkdir()
        self.ziel.mkdir()
        for name in ("android-widgets-standard-hell.png", "android-widgets-standard-dunkel.png",
                     "android-widgets-chanukka-hell.png", "android-weiter-nichts.txt"):
            (self.quelle / name).write_bytes(PNG)
        for ort, wert in (("QUELLE", self.quelle), ("ZIEL", self.ziel)):
            p = mock.patch.object(self.wb, ort, wert)
            p.start()
            self.addCleanup(p.stop)

    def test_standard_kopiert_nur_dieses_design(self):
        with redirect_stdout(StringIO()):
            self.assertEqual(self.wb.main(["standard"]), 0)
        self.assertEqual(sorted(f.name for f in self.ziel.iterdir()),
                         ["android-widgets-standard-dunkel.png", "android-widgets-standard-hell.png"])

    def test_mehrere_designs(self):
        with redirect_stdout(StringIO()):
            self.wb.main(["standard", "chanukka"])
        self.assertEqual(len(list(self.ziel.iterdir())), 3)

    def test_ohne_bilder_meldet_den_fehler(self):
        with redirect_stdout(StringIO()) as aus:
            self.assertEqual(self.wb.main(["ramadan"]), 1)
        self.assertIn("tools/android_bilder.sh", aus.getvalue())

    def test_mac_namen(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow fehlt")
        mac = Path(self.tmp.name) / "mac"
        mac.mkdir()
        for quelle in self.wb.MAC:
            for aussehen in ("light", "dark"):
                Image.new("RGB", (1080, 2000), "white").save(mac / f"{quelle}-{aussehen}.png")
        with redirect_stdout(StringIO()):
            self.assertEqual(self.wb.mac(mac), 0)
        self.assertEqual(sorted(f.name for f in self.ziel.iterdir()),
                         sorted(f"{n}-standard-{a}.png" for n, _ in self.wb.MAC.values() for a in ("hell", "dunkel")))
        # auch die Reiter der Einstellungen gibt es hell und dunkel (TD-109)
        for n in ("mac-einstellung_widgets", "mac-einstellung_anordnung", "mac-einstellung_design"):
            self.assertTrue((self.ziel / f"{n}-standard-dunkel.png").is_file())
        with Image.open(self.ziel / "mac-einstellung_design-standard-hell.png") as bild:
            self.assertEqual(bild.size, (1080, 2000))   # ganz, ohne Ausschnitt

    def test_artefakt_nimmt_hell_und_dunkel_ohne_pillow_wenn_kein_ausschnitt(self):
        # ohne Pillow lauffähig: Bilder ohne Ausschnitt brauchen es nicht, nur der Import muss gehen
        pil = types.ModuleType("PIL")
        pil.Image = types.SimpleNamespace()
        ordner = Path(self.tmp.name) / "roh"
        ordner.mkdir()
        for q in ("a-light", "a-dark", "b-light", "b-dark"):
            (ordner / f"{q}.png").write_bytes(self.wb.PNG + b"x")
        tabelle = {"a": ("mac-eins", None), "b": ("mac-zwei", None)}
        with mock.patch.dict(sys.modules, {"PIL": pil}), redirect_stdout(StringIO()):
            self.assertEqual(self.wb.artefakt(ordner, tabelle), 0)
            self.assertEqual(self.wb.mac(ordner), 1)   # die echten Namen fehlen im Ordner
        self.assertEqual(sorted(f.name for f in self.ziel.iterdir()),
                         ["mac-eins-standard-dunkel.png", "mac-eins-standard-hell.png",
                          "mac-zwei-standard-dunkel.png", "mac-zwei-standard-hell.png"])

    def test_artefakt_meldet_fehlende_und_kaputte_bilder_und_schreibt_nichts(self):
        # ohne Pillow lauffähig (kein Ausschnitt): die eingecheckten Bilder bleiben, wenn eines fehlt oder kein PNG ist
        pil = types.ModuleType("PIL")
        pil.Image = types.SimpleNamespace()
        ordner = Path(self.tmp.name) / "roh2"
        ordner.mkdir()
        (ordner / "a-light.png").write_bytes(self.wb.PNG + b"x")
        with mock.patch.dict(sys.modules, {"PIL": pil}), redirect_stdout(StringIO()) as aus:
            self.assertEqual(self.wb.artefakt(ordner, {"a": ("mac-eins", None)}), 1)
            self.assertIn("Fehlt in", aus.getvalue())
            (ordner / "a-dark.png").write_bytes(b"kein PNG")
            self.assertEqual(self.wb.artefakt(ordner, {"a": ("mac-eins", None)}), 1)
            self.assertIn("Kein gültiges PNG: a-dark.png", aus.getvalue())
        self.assertEqual(list(self.ziel.iterdir()), [])

    def test_ios_ausschnitte_und_namen(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow fehlt")
        ios = Path(self.tmp.name) / "ios"
        ios.mkdir()
        for quelle in self.wb.IOS:
            for aussehen in ("light", "dark"):
                Image.new("RGB", (1206, 2622), "white").save(ios / f"{quelle}-{aussehen}.png")
        with redirect_stdout(StringIO()):
            self.assertEqual(self.wb.ios(ios), 0)
        self.assertEqual(sorted(f.name for f in self.ziel.iterdir()),
                         sorted(f"{n}-standard-{a}.png" for n, _ in self.wb.IOS.values() for a in ("hell", "dunkel")))
        with Image.open(self.ziel / "iphone-stundenplan-standard-hell.png") as bild:
            self.assertEqual(bild.size, (1158, 516))

    def test_windows_und_fertig_kopieren_nach_namen(self):
        windows = Path(self.tmp.name) / "windows"
        windows.mkdir()
        with redirect_stdout(StringIO()) as aus:
            self.assertEqual(self.wb.windows(windows), 1)   # nichts da: meldet, was fehlt
        self.assertIn("windows-stundenplan-standard-hell.png", aus.getvalue())
        self.assertIn("windows-menu-standard-hell.png", aus.getvalue())
        for n in [f"{n}.png" for n in [*self.wb.WINDOWS, *self.wb.WINDOWS_KARTEN]] + ["windows-andere.png"]:
            (windows / n).write_bytes(PNG)
        (windows / "roh").mkdir()
        (windows / "roh" / "menue.png").write_bytes(PNG)
        with redirect_stdout(StringIO()):
            self.assertEqual(self.wb.windows(windows), 0)
        # die Karten im Board heißen auf der Website nach dem Schema, nicht wie im Artefakt
        self.assertEqual(sorted(f.name for f in self.ziel.iterdir()),
                         sorted(f"{n}.png" for n in [*self.wb.WINDOWS, *self.wb.WINDOWS_KARTEN.values()]))
        self.assertIn("windows-karte_naechste_stunde_klein-standard-dunkel.png", [f.name for f in self.ziel.iterdir()])
        with redirect_stdout(StringIO()):
            self.assertEqual(self.wb.fertig(windows), 0)
        self.assertIn("windows-andere.png", [f.name for f in self.ziel.iterdir()])

    def test_ein_kaputtes_bild_wird_nicht_uebernommen(self):
        linux = Path(self.tmp.name) / "linux"
        linux.mkdir()
        for n in self.wb.LINUX:
            (linux / f"{n}.png").write_bytes(PNG)
        (linux / f"{self.wb.LINUX[0]}.png").write_bytes(b"<html>nicht gefunden</html>")
        with redirect_stdout(StringIO()) as aus:
            self.assertEqual(self.wb.linux(linux), 1)
        self.assertIn(self.wb.LINUX[0], aus.getvalue())
        self.assertEqual(list(self.ziel.iterdir()), [])

    def test_linux_schneidet_den_abschnitt_design_aus(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow fehlt")
        linux = Path(self.tmp.name) / "linux"
        linux.mkdir()
        for n in self.wb.LINUX:
            Image.new("RGB", (670, 750), "white").save(linux / f"{n}.png")
        with redirect_stdout(StringIO()):
            self.assertEqual(self.wb.linux(linux), 0)
        self.assertEqual(sorted(f.name for f in self.ziel.iterdir()), sorted(f"{n}.png" for n in self.wb.LINUX))
        with Image.open(self.ziel / "linux-einstellung_design-standard-hell.png") as bild:
            self.assertEqual(bild.size, (670, 250))
        with Image.open(self.ziel / "linux-einstellung_widgets-standard-hell.png") as bild:
            self.assertEqual(bild.size, (670, 750))

    def test_android_nimmt_nur_bilder_die_es_auf_der_website_gibt(self):
        android = Path(self.tmp.name) / "android"
        android.mkdir()
        for n in ("android-widgets-standard-hell.png", "android-neu-standard-hell.png"):
            (android / n).write_bytes(PNG)
        (self.ziel / "android-widgets-standard-hell.png").write_bytes(b"alt")
        with redirect_stdout(StringIO()):
            self.assertEqual(self.wb.android(android), 0)
        self.assertEqual([f.name for f in self.ziel.iterdir()], ["android-widgets-standard-hell.png"])
        self.assertEqual((self.ziel / "android-widgets-standard-hell.png").read_bytes(), PNG)

    def test_artefakte_ersetzt_was_da_ist_und_laesst_den_rest_liegen(self):
        ordner = Path(self.tmp.name) / "artefakte"
        win = ordner / "windows-bilder"
        win.mkdir(parents=True)
        for n in [*self.wb.WINDOWS, *self.wb.WINDOWS_KARTEN]:
            (win / f"{n}.png").write_bytes(PNG)
        for n in [*self.wb.WINDOWS, *self.wb.WINDOWS_KARTEN.values()]:
            (self.ziel / f"{n}.png").write_bytes(b"alt")
        lin = ordner / "linux-bilder"   # unvollständig: bleibt beim eingecheckten Stand
        lin.mkdir()
        (lin / f"{self.wb.LINUX[0]}.png").write_bytes(PNG)
        (self.ziel / f"{self.wb.LINUX[0]}.png").write_bytes(b"alt")
        with redirect_stdout(StringIO()) as aus:
            self.assertEqual(self.wb.artefakte(ordner), 0)   # nie ein Fehler: der Bau läuft weiter
        for n in [*self.wb.WINDOWS, *self.wb.WINDOWS_KARTEN.values()]:
            self.assertEqual((self.ziel / f"{n}.png").read_bytes(), PNG)
        self.assertEqual((self.ziel / f"{self.wb.LINUX[0]}.png").read_bytes(), b"alt")
        ausgabe = aus.getvalue()
        self.assertIn("Bilder windows-bilder: aus dem Artefakt", ausgabe)
        self.assertIn("::warning title=Bilder linux-bilder::", ausgabe)
        self.assertIn("::warning title=Bilder mac-bildschirmfotos::Artefakt fehlt", ausgabe)

    def test_artefakte_ohne_ordner_ist_kein_fehler(self):
        with redirect_stdout(StringIO()) as aus:
            self.assertEqual(self.wb.artefakte(Path(self.tmp.name) / "gibt-es-nicht"), 0)
        self.assertEqual(aus.getvalue().count("::warning"), len(self.wb.ARTEFAKTE))


if __name__ == "__main__":
    unittest.main()
