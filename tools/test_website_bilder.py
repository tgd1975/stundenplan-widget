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
            (self.quelle / name).write_bytes(b"bild")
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

    def test_mac_ausschnitt_und_namen(self):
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
        with Image.open(self.ziel / "mac-einstellung_design-standard-hell.png") as bild:
            self.assertEqual(bild.size, (1080, 490))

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
        for n in ("windows-stundenplan-standard-hell.png", "windows-stundenplan-standard-dunkel.png", "windows-andere.png"):
            (windows / n).write_bytes(b"bild")
        with redirect_stdout(StringIO()):
            self.assertEqual(self.wb.windows(windows), 0)
            self.assertEqual(self.wb.fertig(windows), 0)
        self.assertEqual(sorted(f.name for f in self.ziel.iterdir()),
                         ["windows-andere.png", "windows-stundenplan-standard-dunkel.png", "windows-stundenplan-standard-hell.png"])


if __name__ == "__main__":
    unittest.main()
