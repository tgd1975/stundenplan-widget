"""linux/einstellungen.py: Texte und Farben des Fensters, Installation des Menüeintrags.
Start: python3 -m unittest linux/test_einstellungen.py
"""
import json
import unittest

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (HERE)  # noqa: E402
import diagnose  # noqa: E402
import einstellungen as ui  # noqa: E402


class SettingsApp(unittest.TestCase):

    def test_compiles(self):
        compile((HERE / "einstellungen.py").read_text("utf-8"), "einstellungen.py", "exec")


class Reiter(unittest.TestCase):
    """Fünf Reiter in der Reihenfolge der Konzeption (ANE-2), mit den Texten aus gemeinsam/texte.json."""

    def test_reihenfolge_und_namen(self):
        self.assertEqual(["zugaenge", "widgets", "anordnung", "darstellung", "allgemein"], [k for k, _, _ in ui.SEITEN])
        self.assertEqual(["Zugänge", "Widgets", "Anordnung", "Darstellung", "Allgemein"], [t for _, t, _ in ui.SEITEN])


class Info(unittest.TestCase):
    """Texte der Info und Farben des Einstellungsfensters (ohne Fenster; GTK nur, wo es da ist)."""

    def test_lizenztext_gleich_datei(self):
        self.assertEqual((HERE.parent / "LICENSE").read_text("utf-8"), ui.LIZENZ)

    def test_texte_und_links(self):
        self.assertEqual("stundenplan-widget ist ein eigenes Projekt und nicht von Untis. Untis und WebUntis sind Marken der Untis GmbH.", ui.INFO_INOFFIZIELL)
        self.assertEqual("Keine Werbung, kein Tracking, keine Server außer WebUntis.", ui.INFO_VERSPRECHEN)
        self.assertEqual("© 2026 tgd1975 · MIT-Lizenz", ui.INFO_COPYRIGHT)
        links = ui.info_links()
        self.assertEqual(["Website", "Anleitung für Linux", "Quelltext", "Problem melden", "Auf meinem Gerät geprüft"],
                         [t for t, _ in links])
        self.assertTrue(all(url.startswith("https://") for _, url in links))
        self.assertTrue(links[-1][1].startswith(diagnose.GERAET_VORLAGE + "&plattform=Linux%20%28Conky%29"))

    @unittest.skipUnless(ui.Gtk, "GTK 4 und libadwaita fehlen")
    def test_farben_hell_tinte_dunkel_accent(self):
        """Gefüllte Flächen (Schalter, Häkchen, Auswahlpunkte): hell tinte #2B45D4, dunkel accent #8EA0FF."""
        tokens = json.loads((HERE.parent / "docs" / "gestaltung" / "tokens.json").read_text("utf-8"))
        farben = {k["name"]: k["value"] for k in tokens["color"]["tokens"]}
        hell, dunkel = ui.brand_css(False), ui.brand_css(True)
        self.assertIn("--accent-bg-color: #2b45d4;", hell)
        self.assertIn("--accent-color: #2b45d4;", hell)
        self.assertIn("--accent-bg-color: #8ea0ff;", dunkel)
        self.assertIn("--accent-color: #8ea0ff;", dunkel)
        self.assertIn("--accent-fg-color: #151931;", dunkel)   # on-status dunkel: Text auf der hellen Fläche
        self.assertIn("@define-color accent_bg_color #8ea0ff;", dunkel)   # libadwaita < 1.6
        self.assertNotIn("#2b45d4", dunkel)
        self.assertEqual(("#2b45d4", "#8ea0ff"), (farben["accent"]["light"].lower(), farben["accent"]["dark"].lower()))
        self.assertEqual("#151931", farben["on-status"]["dark"].lower())
