#!/usr/bin/env python3
"""Sicherheit des Testpakets (GU-4; SI-5, SI-6, SI-8, SI-10): Ablauf, Skripte und Quelltext des Widget-Anbieters (Nachweis nach SI-12).

  python3 -m unittest -v windows/paket/test_paket.py
"""
import re
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent.parent
PAKET = WURZEL / "windows" / "paket"
WORKFLOW = WURZEL / ".github" / "workflows" / "windows-paket.yml"


def lies(pfad: Path) -> str:
    return pfad.read_text(encoding="utf-8-sig")


class AblaufTest(unittest.TestCase):
    def test_rechte_nur_lesen_und_keine_secrets(self):
        t = lies(WORKFLOW)
        self.assertRegex(t, r"(?m)^permissions:\n  contents: read\n")
        self.assertEqual(1, len(re.findall(r"(?m)^\s*permissions:", t)), "kein Job setzt eigene Rechte")
        self.assertNotIn("secrets.", t)
        self.assertNotIn("pull_request_target", t)

    def test_aktionen_mit_sha_und_ohne_gespeicherte_anmeldung(self):
        t = lies(WORKFLOW)
        verwendet = re.findall(r"uses:\s*(\S+)", t)
        self.assertTrue(verwendet)
        for u in verwendet:
            self.assertRegex(u, r"@[0-9a-f]{40}$", u)
        self.assertEqual(t.count("actions/checkout@"), t.count("persist-credentials: false"))

    def test_kein_privater_schluessel_im_artefakt(self):
        t = lies(WORKFLOW)
        for endung in ("*.pfx", "*.p12", "*.pvk", "*.key"):
            self.assertIn(endung, t)
        zert = lies(PAKET / "zertifikat.ps1")
        for text in (t, zert, lies(PAKET / "bauen.ps1")):
            self.assertNotIn("Export-PfxCertificate", text)
        self.assertIn("-KeyExportPolicy NonExportable", zert)
        self.assertIn("-Type CERT", zert)
        self.assertEqual([], [p.name for p in PAKET.rglob("*") if p.suffix.lower() in (".pfx", ".p12", ".pvk", ".key", ".pem")])

    def test_nur_ein_zertifikat_das_der_besitzer_selbst_vertraut(self):
        """Das Testzertifikat landet nur im Speicher „Vertrauenswürdige Personen“, nie unter den Stammzertifizierungsstellen."""
        for name in ("installieren.ps1", "pruefen.ps1"):
            self.assertIn("Cert:\\LocalMachine\\TrustedPeople", lies(PAKET / name))
            self.assertNotIn("\\Root", lies(PAKET / name))

    def test_publisher_passt_zum_zertifikat(self):
        import manifest
        self.assertEqual(re.search(r"\[string\]\$Betreff = '([^']+)'", lies(PAKET / "zertifikat.ps1")).group(1), "CN=Stundenplan Widget Testpaket")
        self.assertIn('default="CN=Stundenplan Widget Testpaket"', lies(PAKET / "manifest.py"))
        self.assertIn("CN=Stundenplan Widget Testpaket", lies(PAKET / "entfernen.ps1"))
        self.assertTrue(manifest.KLASSE)


class QuelltextTest(unittest.TestCase):
    def test_anbieter_hat_kein_eigenes_netzwerk(self):
        """Das Netz spricht allein der Client der App (UntisClient, nur https); der Anbieter und die Karten öffnen nichts selbst."""
        for datei in list((WURZEL / "windows" / "anbieter").glob("*.cs")) + [WURZEL / "windows/src/Karten.cs", WURZEL / "windows/src/KartenDienst.cs", WURZEL / "windows/src/KartenBild.cs"]:
            quelle = lies(datei)
            for verboten in ("HttpClient", "WebRequest", "WebClient", "Socket", "ServerCertificateValidationCallback", "AllowLocalHttp"):
                self.assertNotIn(verboten, quelle, datei.name)
            adressen = set(re.findall(r"http://[\w./-]+", quelle))
            self.assertLessEqual(adressen, {"http://adaptivecards.io/schemas/adaptive-card.json"}, datei.name)

    def test_anbieter_greift_nicht_auf_zugang_zu(self):
        """SI-1: Passwort, Sitzung und Schlüsselspeicher kennt der Anbieter nicht; sie bleiben in der App."""
        for datei in (WURZEL / "windows" / "anbieter").glob("*.cs"):
            quelle = lies(datei)
            for verboten in ("Password", "Secrets", "ProtectedData", "Session", "Cookie"):
                self.assertNotIn(verboten, quelle, datei.name)

    def test_zustand_der_karte_enthaelt_nie_zugangsdaten(self):
        quelle = lies(WURZEL / "windows/src/Karten.cs")
        speichern = re.search(r"public string Speichern\(\)(.*?)\n        }", quelle, re.S)
        self.assertIsNotNone(speichern)
        for verboten in ("Password", "Server", "School", "User", "Cookie"):
            self.assertNotIn(verboten, speichern.group(1))

    def test_nuget_mit_festen_versionen_und_lock_datei(self):
        csproj = lies(WURZEL / "windows" / "StundenplanWidget.csproj")
        for version in re.findall(r'<PackageReference [^>]*Version="([^"]*)"', csproj):
            self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        lock = lies(WURZEL / "windows" / "StundenplanWidget.paket.packages.lock.json")
        self.assertNotIn("windowsappsdk", lies(WURZEL / "windows" / "StundenplanWidget.packages.lock.json").lower(), "die ZIP bleibt ohne Windows App SDK")
        for paket in ("microsoft.windowsappsdk.widgets", "microsoft.windowsappsdk.base", "microsoft.windowsappsdk.foundation"):
            self.assertIn(paket, lock.lower())
        self.assertIn("RestoreLockedMode=true", lies(PAKET / "bauen.ps1"))

    def test_ausgeliefertes_programm_ohne_testschalter(self):
        csproj = lies(WURZEL / "windows" / "StundenplanWidget.csproj")
        konstanten = re.findall(r"<DefineConstants>([^<]*)</DefineConstants>", csproj)
        self.assertEqual(konstanten, ["$(DefineConstants);ANBIETER"])
        self.assertIn("<PropertyGroup Condition=\"'$(Paket)' == 'true'\">\n    <!-- Das Windows App SDK", csproj.replace("\r\n", "\n"), "nur das Paket hat den Anbieter")
        self.assertIn("-p:Paket=true", lies(PAKET / "bauen.ps1"))
        self.assertNotIn("AllowLocalHttp", csproj)
        self.assertIn("<DefineConstants>$(DefineConstants);ANBIETER</DefineConstants>", csproj)


if __name__ == "__main__":
    unittest.main()
