#!/usr/bin/env python3
"""Der Prüfschritt zum Ablageort der Daten (GU-5): liest die Zusammenfassung von uebernahme.ps1 und scheitert bei Abweichung.

  python3 -m unittest -v windows/paket/test_ablageort.py
"""
import tempfile
import unittest
from pathlib import Path

import ablageort_pruefen as a

GUT = ("﻿System: Windows\nERGEBNIS: Programm lief mit Paketidentität: True; das Paket liest Dateien der ZIP unter %APPDATA%: True; "
       "liest das DPAPI-Geheimnis der ZIP: True; schreibt in den privaten Speicher: False; schreibt in den echten Ordner: True; "
       "verändert die ZIP-Datei: True\n"
       "ERGEBNIS NEUINSTALLATION: ohne Ordner der ZIP schreibt das Paket in den echten Ordner: False; ohne Ordner der ZIP schreibt das Paket in den "
       "privaten Speicher: True; nach dem Deinstallieren bleibt die Datei im echten Ordner: False; nach dem Deinstallieren bleibt die Datei im "
       "privaten Speicher: False; nach dem Deinstallieren bleibt der Ordner der ZIP mit seinen Dateien: True\n")


class AblageortTest(unittest.TestCase):
    def test_wie_dokumentiert(self):
        self.assertEqual(a.pruefe(GUT), [])

    def test_abweichung_scheitert(self):
        for alt, neu in (("das Paket in den privaten Speicher: True", "das Paket in den privaten Speicher: False"),
                         ("bleibt die Datei im echten Ordner: False", "bleibt die Datei im echten Ordner: True"),
                         ("schreibt in den privaten Speicher: False", "schreibt in den privaten Speicher: True"),
                         ("Programm lief mit Paketidentität: True", "Programm lief mit Paketidentität: False"),
                         ("liest das DPAPI-Geheimnis der ZIP: True", "liest das DPAPI-Geheimnis der ZIP: False")):
            f = a.pruefe(GUT.replace(alt, neu))
            self.assertEqual(len(f), 1, alt)
            self.assertIn("dokumentiert", f[0])

    def test_fehlende_messung_scheitert(self):
        self.assertTrue(a.pruefe("System: Windows\n"))
        self.assertTrue(a.pruefe(GUT.split("ERGEBNIS NEUINSTALLATION")[0]), "ohne die Zeile zur Neuinstallation")
        self.assertTrue(a.pruefe(GUT.replace("verändert die ZIP-Datei: True", "")))

    def test_ordner_ohne_befund_scheitert(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(a.main([t]), 1)
            (Path(t) / "uebernahme.txt").write_text(GUT, encoding="utf-8-sig")
            self.assertEqual(a.main([t]), 0)
            (Path(t) / "uebernahme.txt").write_text(GUT.replace("echten Ordner: True", "echten Ordner: False"), encoding="utf-8")
            self.assertEqual(a.main([t]), 1)


if __name__ == "__main__":
    unittest.main()
