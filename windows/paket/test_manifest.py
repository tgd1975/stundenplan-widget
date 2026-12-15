#!/usr/bin/env python3
"""Tests für windows/paket/manifest.py: das Manifest passt zum Programm (Arten, Größen, Klasse) und enthält nichts Verbotenes.

  python3 -m unittest -v windows/paket/test_manifest.py
"""
import json
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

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


STORE = {"name": "12345Beispiel.Stundenplan", "publisher": "CN=00000000-1111-2222-3333-444444444444", "herausgeber": "Beispiel & Co",
         "anzeigename": "Stundenplan Beispiel", "produkt_id": "9N000000000"}


def lade(version="0.1.5.0", arch="x64", ident=None):
    text = manifest.manifest(version, arch, ident or manifest.identitaet("test"))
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


class IdentitaetTests(unittest.TestCase):
    """Die Paketidentität steht an einer Stelle (identitaet.json); Testpaket und Store-Paket unterscheiden sich nur dort (GU-5)."""

    def schreibe(self, d, inhalt):
        pfad = Path(d) / "identitaet.json"
        pfad.write_text(json.dumps(inhalt), encoding="utf-8")
        return pfad

    def test_testprofil_ist_benutzbar_und_wie_bisher(self):
        ident = manifest.identitaet("test")
        self.assertEqual(ident["name"], "StundenplanWidget.Testpaket")
        self.assertEqual(ident["publisher"], "CN=Stundenplan Widget Testpaket")
        self.assertEqual(ident["anzeigename"], "Stundenplan")

    def test_storeprofil_im_repo_hat_platzhalter_mit_klarer_meldung(self):
        """Solange die echten Werte aus Partner Center fehlen, bricht das Store-Paket mit einer Meldung ab – das Testpaket nie."""
        daten = json.loads(manifest.IDENTITAET.read_text(encoding="utf-8"))
        if any(manifest.PLATZHALTER in str(v) for v in daten["store"].values()):
            with self.assertRaises(manifest.IdentitaetFehler) as f:
                manifest.identitaet("store")
            meldung = str(f.exception)
            self.assertIn("identitaet.json", meldung)
            self.assertIn("docs/entwicklung/store.md", meldung)
            self.assertEqual(manifest.main(["--profil", "store", "--identitaet-pruefen"]), 3)
        self.assertEqual(manifest.main(["--profil", "test", "--identitaet-pruefen"]), 0)

    def test_storeprofil_mit_echten_werten(self):
        with tempfile.TemporaryDirectory() as d:
            pfad = self.schreibe(d, {"store": STORE})
            ident = manifest.identitaet("store", pfad)
            self.assertEqual(ident["produkt_id"], "9N000000000")
            text, w = lade("2.0.99.0", "arm64", ident)
            i = w.find("m:Identity", NS)
            self.assertEqual((i.get("Name"), i.get("Publisher"), i.get("Version"), i.get("ProcessorArchitecture")),
                             ("12345Beispiel.Stundenplan", "CN=00000000-1111-2222-3333-444444444444", "2.0.99.0", "arm64"))
            self.assertEqual(w.find("m:Properties/m:DisplayName", NS).text, "Stundenplan Beispiel")
            self.assertEqual(w.find("m:Properties/m:PublisherDisplayName", NS).text, "Beispiel & Co")   # richtig maskiert gelesen
            self.assertNotIn("Testpaket", text)

    def test_store_und_test_unterscheiden_sich_nur_in_der_identitaet(self):
        with tempfile.TemporaryDirectory() as d:
            store = manifest.identitaet("store", self.schreibe(d, {"store": STORE}))
        test = manifest.identitaet("test")
        text_t, _ = lade("2.0.99.0", "x64", test)
        text_s, _ = lade("2.0.99.0", "x64", store)
        ohne = lambda x: re.sub(r"<Identity [^>]*/>|<DisplayName>.*?</DisplayName>|<PublisherDisplayName>.*?</PublisherDisplayName>", "", x)
        text_t, text_s = ohne(text_t), ohne(text_s)
        self.assertEqual(text_t, text_s)

    def test_fehlende_oder_falsche_werte(self):
        with tempfile.TemporaryDirectory() as d:
            for aenderung, wort in (({"name": ""}, "name"), ({"publisher": "ohne-cn"}, "CN="), ({"produkt_id": "PLATZHALTER"}, "produkt_id"),
                                    ({"herausgeber": None}, "herausgeber")):
                pfad = self.schreibe(d, {"store": {**STORE, **aenderung}})
                with self.assertRaises(manifest.IdentitaetFehler, msg=str(aenderung)) as f:
                    manifest.identitaet("store", pfad)
                self.assertIn(wort, str(f.exception))
            with self.assertRaises(manifest.IdentitaetFehler):
                manifest.identitaet("store", self.schreibe(d, {"test": STORE}))
            with self.assertRaises(manifest.IdentitaetFehler):
                manifest.identitaet("unbekannt")

    def test_aufruf_store_schreibt_manifest_mit_store_identitaet(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(manifest, "IDENTITAET", self.schreibe(d, {"store": STORE})):
            ziel = Path(d) / "AppxManifest.xml"
            self.assertEqual(manifest.main(["--profil", "store", "--version", "2.0.99.0", "--arch", "x64", "--ausgabe", str(ziel)]), 0)
            self.assertEqual(ET.parse(ziel).getroot().find("m:Identity", NS).get("Name"), "12345Beispiel.Stundenplan")


if __name__ == "__main__":
    unittest.main()
