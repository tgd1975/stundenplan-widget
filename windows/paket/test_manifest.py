#!/usr/bin/env python3
"""Tests für windows/paket/manifest.py: das Manifest passt zum Programm (Arten, Größen, Klasse) und enthält nichts Verbotenes.

  python3 -m unittest -v windows/paket/test_manifest.py
"""
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

HIER = Path(__file__).resolve().parent
WURZEL = HIER.parent.parent
sys.path.insert(0, str(HIER))
import manifest  # noqa: E402

NS = {
    "m": "http://schemas.microsoft.com/appx/manifest/foundation/windows10",
    "uap": "http://schemas.microsoft.com/appx/manifest/uap/windows10",
    "uap3": "http://schemas.microsoft.com/appx/manifest/uap/windows10/3",
    "com": "http://schemas.microsoft.com/appx/manifest/com/windows10",
}
KARTEN_CS = (WURZEL / "windows/src/Karten.cs").read_text(encoding="utf-8-sig")
ANBIETER_CS = (WURZEL / "windows/anbieter/Anbieter.cs").read_text(encoding="utf-8-sig")
PROGRAM_CS = (WURZEL / "windows/src/Program.cs").read_text(encoding="utf-8-sig")
GROESSEN = {"Klein": "small", "Mittel": "medium", "Gross": "large"}


def csharp_arten():
    """Die Tabelle Karten.Arten aus dem C#-Quelltext: (Id, Art, Größen)."""
    treffer = re.findall(r'new KartenArt\("(\w+)", "(\w+)", ([^)]*)\)', KARTEN_CS)
    return [(i, k, tuple(GROESSEN[g.strip()] for g in gr.split(","))) for i, k, gr in treffer]


def lade(version="0.1.5.0", arch="x64"):
    text = manifest.manifest(version, arch, "StundenplanWidget.Testpaket", "CN=Stundenplan Widget Testpaket", "Stundenplan Widget Testpaket")
    return text, ET.fromstring(text)


class ManifestTests(unittest.TestCase):
    def test_wohlgeformt_und_identitaet(self):
        _, w = lade("1.2.3.4", "arm64")
        ident = w.find("m:Identity", NS)
        self.assertEqual(ident.get("Version"), "1.2.3.4")
        self.assertEqual(ident.get("ProcessorArchitecture"), "arm64")
        self.assertEqual(ident.get("Publisher"), "CN=Stundenplan Widget Testpaket")

    def test_arten_und_groessen_wie_im_programm(self):
        """Das Manifest bietet genau die Arten und Größen an, die Karten.Arten kennt (SBE-5: „klein“ nur, wo erlaubt)."""
        _, w = lade()
        defs = w.findall(".//m:Definition", NS)
        im_manifest = [(d.get("Id"), tuple(s.get("Name") for s in d.findall(".//m:Size", NS))) for d in defs]
        im_code = [(i, g) for i, _, g in csharp_arten()]
        self.assertEqual(im_manifest, im_code)
        self.assertEqual(len(im_manifest), 9)

    def test_arten_der_tabelle_stimmen(self):
        self.assertEqual([(a[0], a[1], a[2]) for a in manifest.ARTEN_KURZ()], csharp_arten())

    def test_klein_nur_fuer_vier_arten(self):
        """Am Sperrbildschirm erscheinen Widgets mit der Größe „klein“: Klassenbuch, Abwesenheiten, Mitteilungen, Übersicht, Sammel nie."""
        mit_klein = {i for i, _, g in csharp_arten() if "small" in g}
        self.assertEqual(mit_klein, {"NaechsteStunde", "Stundenplan", "Tests", "Hausuebungen"})
        self.assertTrue(all("small" not in g for i, _, g in csharp_arten() if i in {"Klassenbuch", "Abwesenheiten", "Mitteilungen", "Uebersicht", "Sammel"}))

    def test_klasse_wie_im_programm(self):
        _, w = lade()
        self.assertIn(f'public const string Klasse = "{manifest.KLASSE}"', ANBIETER_CS)
        self.assertEqual(w.find(".//com:Class", NS).get("Id"), manifest.KLASSE)
        self.assertEqual(w.find(".//m:CreateInstance", NS).get("ClassId"), manifest.KLASSE)

    def test_com_start_wie_im_programm(self):
        _, w = lade()
        server = w.find(".//com:ExeServer", NS)
        self.assertIn(f'ComArgument = "{manifest.ARGUMENT}"', PROGRAM_CS)
        self.assertEqual(server.get("Arguments"), manifest.ARGUMENT)
        self.assertEqual(server.get("Executable"), "StundenplanWidget.exe")
        self.assertEqual(w.find(".//m:Application", NS).get("Executable"), "StundenplanWidget.exe")

    def test_alle_widgets_anpassbar_und_mehrfach(self):
        _, w = lade()
        for d in w.findall(".//m:Definition", NS):
            self.assertEqual(d.get("IsCustomizable"), "true", d.get("Id"))
            self.assertEqual(d.get("AllowMultiple"), "true", d.get("Id"))

    def test_texte_aus_der_gemeinsamen_datei(self):
        """Namen und Beschreibungen kommen aus gemeinsam/texte.json, nichts ist leer, nichts steht doppelt."""
        _, w = lade()
        namen = [d.get("DisplayName") for d in w.findall(".//m:Definition", NS)]
        beschreibungen = [d.get("Description") for d in w.findall(".//m:Definition", NS)]
        self.assertTrue(all(namen) and all(beschreibungen))
        self.assertEqual(len(set(namen)), len(namen))
        self.assertIn("Stundenplan", namen)
        self.assertIn("Nächste Stunde", namen)

    def test_bilder_stimmen_mit_der_liste(self):
        text, _ = lade()
        genannt = set(re.findall(r'Path="Assets\\([^"]+)"', text)) | set(re.findall(r"<Logo>Assets\\([^<]+)</Logo>", text))
        genannt |= set(re.findall(r'Logo="Assets\\([^"]+)"', text))
        self.assertEqual(genannt, set(manifest.bilder()))
        # Die Tests zeichnen genau diese Dateien (windows/tests/KartenBilder.cs, „Bilder des Pakets“)
        quelle = (WURZEL / "windows/tests/KartenBilder.cs").read_text(encoding="utf-8-sig")
        for stamm in ("StoreLogo.png", "Square44x44Logo.png", "Square150x150Logo.png", '"Symbol_"', '"Vorschau_"', '"_dunkel"', '"_hell"'):
            self.assertIn(stamm, quelle)

    def test_bilder_pruefen(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(manifest.fehlende_bilder(Path(d))), len(manifest.bilder()))
            for b in manifest.bilder():
                (Path(d) / b).write_bytes(b"png")
            self.assertEqual(manifest.fehlende_bilder(Path(d)), [])
            self.assertEqual(manifest.main(["--bilder-pruefen", d]), 0)
            (Path(d) / "StoreLogo.png").unlink()
            self.assertEqual(manifest.main(["--bilder-pruefen", d]), 1)

    def test_nur_https_und_kein_schluessel(self):
        """SI-5, SI-8: keine Adresse mit http:// im Manifest (außer den Namensräumen), nichts, was nach Zugang aussieht."""
        text, _ = lade()
        ohne = re.sub(r"http://schemas\.microsoft\.com/\S+", "", text)
        self.assertNotIn("http://", ohne)
        for verboten in ("PRIVATE KEY", "password", "Passwort", "token"):
            self.assertNotIn(verboten.lower(), text.lower().replace("kein passwort", ""))
        self.assertIn('<rescap:Capability Name="runFullTrust" />', text)
        # nur diese eine eingeschränkte Fähigkeit, kein Netzwerk-/Internet-Recht über das Manifest hinaus
        self.assertEqual(re.findall(r'<(?:rescap:)?Capability Name="([^"]+)"', text), ["runFullTrust"])

    def test_laufzeit_eintraege_wie_in_der_probe(self):
        _, w = lade()
        self.assertEqual(
            sorted(e.get("Category") for e in w.findall("m:Extensions/m:Extension", NS)),
            ["windows.activatableClass.inProcessServer", "windows.activatableClass.proxyStub"],
        )

    def test_aufruf_schreibt_datei(self):
        with tempfile.TemporaryDirectory() as d:
            ziel = Path(d) / "AppxManifest.xml"
            self.assertEqual(manifest.main(["--version", "0.1.7.0", "--arch", "x64", "--ausgabe", str(ziel)]), 0)
            ET.parse(ziel)
            self.assertEqual(manifest.main(["--version", "0.1", "--arch", "x64", "--ausgabe", str(ziel)]), 2)


if __name__ == "__main__":
    unittest.main()
