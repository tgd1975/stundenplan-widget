"""Tests für tools/gemeinsam.py (GU-11).  Start: python3 -m unittest -v tools/test_gemeinsam.py

Geprüft wird, was die Erzeugung zusammenhält: die Schreibweise der Dateien, das Weglassen der Standardwerte, die
Bildschirme der Eingabe und der Ablauf von „erzeugen“ und „prüfen“. Die Erwartungen selbst (Regeln, Parser, Feste,
Anordnung) rechnet die Referenz; ob sie zu den Dateien im Repo passen, sagt `--pruefen`.
"""
import contextlib
import dataclasses
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))
import gemeinsam as g  # noqa: E402


@dataclasses.dataclass
class Beispiel:
    pflicht: str
    zahl: int = 0
    text: str = ""
    flag: bool = False
    liste: list = dataclasses.field(default_factory=list)
    kind: object = None


class Kompakt(unittest.TestCase):
    def test_standardwerte_fehlen_der_rest_bleibt(self):
        self.assertEqual(g.kompakt(Beispiel("a")), {"pflicht": "a"})
        self.assertEqual(g.kompakt(Beispiel("a", zahl=3, text="x", flag=True, liste=[1])),
                         {"pflicht": "a", "zahl": 3, "text": "x", "flag": True, "liste": [1]})

    def test_pflichtfeld_steht_auch_leer_da(self):
        self.assertEqual(g.kompakt(Beispiel("")), {"pflicht": ""})

    def test_anderer_typ_ist_nicht_der_standardwert(self):
        # 0 ist als Zahl der Standard, 0.0 und False sind es nicht: wer liest, soll den Unterschied sehen
        self.assertEqual(g.kompakt(Beispiel("a", zahl=0.0)), {"pflicht": "a", "zahl": 0.0})
        self.assertEqual(g.kompakt(Beispiel("a", flag=0)), {"pflicht": "a", "flag": 0})
        self.assertIs(type(g.kompakt(Beispiel("a", zahl=0.0))["zahl"]), float)

    def test_verschachtelt_in_listen_tupeln_und_woerterbuechern(self):
        wert = {"a": [Beispiel("x"), (Beispiel("y", zahl=1),)], "b": {"c": Beispiel("z")}}
        self.assertEqual(g.kompakt(wert), {"a": [{"pflicht": "x"}, [{"pflicht": "y", "zahl": 1}]], "b": {"c": {"pflicht": "z"}}})

    def test_die_klasse_selbst_und_einfache_werte_bleiben(self):
        self.assertIs(g.kompakt(Beispiel), Beispiel)
        self.assertEqual(g.kompakt("text"), "text")
        self.assertEqual(g.kompakt(None), None)


class Schreiben(unittest.TestCase):
    def test_ein_eintrag_je_zeile_und_lesbar_als_json(self):
        doc = {"version": 1, "faelle": [{"a": 1}, {"b": "ä"}], "leer": [], "text": "x"}
        text = g.schreiben(doc)
        self.assertEqual(json.loads(text), doc)
        self.assertTrue(text.endswith("}\n"))
        self.assertIn('  {"a": 1},\n  {"b": "ä"}\n', text)   # kein ä, ein Fall je Zeile
        self.assertIn(' "leer": [],', text)                    # eine leere Liste bleibt in einer Zeile

    def test_lange_eintraege_werden_eingerueckt(self):
        lang = {"schluessel": "x" * 160}
        text = g.schreiben({"faelle": [lang]})
        self.assertEqual(json.loads(text), {"faelle": [lang]})
        self.assertGreater(text.count("\n"), 5)

    def test_gleiche_eingabe_gleiche_datei(self):
        self.assertEqual(g.schreiben({"a": [{"x": 1}]}), g.schreiben({"a": [{"x": 1}]}))


class Bildschirme(unittest.TestCase):
    def test_arbeitsbereich_aus_den_leisten(self):
        m = g.mon(1920, 1080, 100, 50, oben=30, unten=40, links=60, rechts=10)
        self.assertEqual(m["arbeitsbereich"], [160, 80, 1850, 1010])

    def test_monitore_rechnen_die_leisten_zurueck(self):
        eingabe = [g.mon(1920, 1080, 0, 0, haupt=True, oben=30, unten=40, links=60, rechts=10, skalierung=125)]
        (m,) = g.monitore(eingabe)
        self.assertEqual((m.index, m.width, m.height, m.primary, m.scale), (0, 1920, 1080, True, 125))
        self.assertEqual((m.inset_top, m.inset_bottom, m.inset_left, m.inset_right), (30, 40, 60, 10))

    def test_ohne_bildschirm_gibt_es_keinen_wirksamen(self):
        self.assertEqual(g.bildschirm_ergebnis([], ""), {"liste": [], "wirksam": None})

    def test_zwei_bildschirme_haupt_hat_keinen_schluessel(self):
        ergebnis = g.bildschirm_ergebnis([g.mon(1920, 1080, 0, 0, haupt=True), g.mon(1280, 1024, 1920, 0)], "")
        self.assertEqual(ergebnis["wirksam"], {"nummer": 1, "gefunden": True})
        haupt, zweiter = ergebnis["liste"]
        self.assertEqual((haupt["schluessel"], haupt["lage"]), ("", ""))
        self.assertEqual((zweiter["schluessel"], zweiter["lage"]), ("1280x1024+1920+0", "rechts"))

    def test_gespeicherter_bildschirm_wird_gefunden(self):
        eingabe = [g.mon(1920, 1080, 0, 0, haupt=True), g.mon(1280, 1024, 1920, 0)]
        self.assertEqual(g.bildschirm_ergebnis(eingabe, "1280x1024+1920+0")["wirksam"], {"nummer": 2, "gefunden": True})
        # ein nicht mehr angeschlossener fällt auf den Hauptbildschirm zurück und meldet es
        weg = g.bildschirm_ergebnis(eingabe, "800x600+9999+0")["wirksam"]
        self.assertEqual(weg, {"nummer": 1, "gefunden": False})


class Eingaben(unittest.TestCase):
    """Die vier Erzeuger rechnen ohne Zufall und ohne die Uhr: zweimal gerechnet gibt dasselbe, und es ist etwas drin."""

    def test_erzeuger_sind_stabil_und_nicht_leer(self):
        erwartet = {g.regeln: ["next_lesson", "homework_view", "overview"], g.auslesen: ["parse_date", "parse_lesson"],
                    g.feste_tage: ["kalender", "verlaeufe"], g.anordnung: ["groesse", "fenster", "anordnung"]}
        for funktion, schluessel in erwartet.items():
            with self.subTest(funktion.__name__):
                doc = funktion()
                self.assertEqual(g.schreiben(doc), g.schreiben(funktion()))
                self.assertEqual(doc["version"], 1)
                for s in schluessel:
                    self.assertTrue(doc[s], s)

    def test_jeder_fall_hat_ein_ergebnis(self):
        for fall in g.regeln()["next_lesson"]:
            self.assertTrue(fall["ergebnis"], fall["name"])

    def test_webuntis_stunden_kommen_aus_den_rohantworten(self):
        stunden = g.webuntis_stunden()
        self.assertTrue(stunden)
        self.assertTrue(all(s.start < s.end for s in stunden))

    def test_tage_und_zeiten(self):
        self.assertEqual(str(g.tag("2026-12-07")), "2026-12-07")
        self.assertEqual(g.jetzt("2026-12-07T12:30:00").hour, 12)
        self.assertEqual(g.to_int(g.tag("2026-12-07")), 20261207)


class Erzeugen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.wurzel = Path(self.tmp.name)
        self.datei = self.wurzel / "gemeinsam" / "faelle" / "x.json"
        self.inhalt = b'{"a": 1}\n'
        p1 = mock.patch.object(g, "WURZEL", self.wurzel)
        p2 = mock.patch.object(g, "erzeuger", lambda: {self.datei: lambda: self.inhalt})
        p3 = mock.patch.object(g, "FAELLE", self.wurzel / "gemeinsam" / "faelle")
        p4 = mock.patch.object(g.gemeinsam_texte, "pruefen", lambda w: self.kopien)
        self.kopien: list = []
        for p in (p1, p2, p3, p4):
            p.start()
            self.addCleanup(p.stop)

    def lauf(self, *argv):
        ausgabe = io.StringIO()
        with contextlib.redirect_stdout(ausgabe):
            code = g.main(list(argv))
        return code, ausgabe.getvalue()

    def test_erzeugen_schreibt_die_fehlende_datei_und_legt_den_ordner_an(self):
        code, text = self.lauf()
        self.assertEqual(code, 0)
        self.assertEqual(self.datei.read_bytes(), self.inhalt)
        self.assertIn("gemeinsam/faelle/x.json", text)

    def test_zweiter_lauf_aendert_nichts(self):
        self.lauf()
        code, text = self.lauf()
        self.assertEqual(code, 0)
        self.assertIn("1 Dateien waren aktuell", text)

    def test_pruefen_meldet_fehlende_und_veraltete_dateien_und_schreibt_nichts(self):
        code, text = self.lauf("--pruefen")
        self.assertEqual(code, 1)
        self.assertIn("Nicht aktuell", text)
        self.assertFalse(self.datei.exists())
        self.datei.parent.mkdir(parents=True)
        self.datei.write_bytes(b"alt\n")
        code, _ = self.lauf("--pruefen")
        self.assertEqual(code, 1)
        self.assertEqual(self.datei.read_bytes(), b"alt\n")

    def test_pruefen_ist_gruen_wenn_alles_passt(self):
        self.lauf()
        code, text = self.lauf("--pruefen")
        self.assertEqual(code, 0)
        self.assertIn("1 Dateien passen zum Code", text)

    def test_pruefen_meldet_texte_die_noch_im_code_stehen(self):
        self.lauf()
        self.kopien = ["linux/x.py: „Hallo“ steht noch als Zeichenkette im Code", "anderes Problem"]
        code, text = self.lauf("--pruefen")
        self.assertEqual(code, 1)
        self.assertIn("steht noch als Zeichenkette", text)
        self.assertNotIn("anderes Problem", text)


class Repo(unittest.TestCase):
    def test_die_erzeugten_dateien_im_repo_sind_aktuell(self):
        """Was die CI mit `python3 tools/gemeinsam.py --pruefen` prüft, hier mit Messung."""
        ausgabe = io.StringIO()
        with contextlib.redirect_stdout(ausgabe):
            code = g.main(["--pruefen"])
        self.assertEqual(code, 0, ausgabe.getvalue())

    def test_erzeuger_nennt_die_vier_faelle_und_die_texte(self):
        soll = g.erzeuger()
        namen = {p.name for p in soll}
        self.assertTrue({"regeln.json", "auslesen.json", "feste.json", "anordnung.json", "texte.py"} <= namen, namen)
        for pfad in soll:
            self.assertTrue(pfad.exists(), pfad)


if __name__ == "__main__":
    unittest.main()
