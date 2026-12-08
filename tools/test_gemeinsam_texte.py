"""Tests für tools/gemeinsam_texte.py.  Start: python3 -m unittest -v tools/test_gemeinsam_texte.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))
import gemeinsam_texte as gt  # noqa: E402

# Ein Beispiel für jede Art: Zeichenkette, Platzhalter (Zeichenkette und Zahl), Einzahl/Mehrzahl, Liste, Fassung je
# Plattform (auch mit Gruppen), Zeichen, die in einer Zielsprache Sonderfälle sind.
BEISPIEL = {
    "_hinweis": "Anmerkungen werden nicht erzeugt",
    "noch_keine_daten": "Noch keine Daten.",
    "unerwartete_antwort_bei": "Unerwartete Antwort ({wo}).",
    "hausuebungen_anzahl": {"eins": "{n} Hausübung", "mehr": "{n} Hausübungen"},
    "mehrzahl_ohne_zahl": {"eins": "ein Eintrag", "mehr": "mehrere Einträge"},
    "wochentage": ["Montag", "Dienstag"],
    "hinweis_kind": {"linux": "", "android+iphone": "Zum Einrichten tippen.", "mac": "Zum Einrichten klicken.",
                     "windows": "Rechtsklick → „Kind“."},
    "nur_linux": {"linux": "Nur hier"},
    "zeichen": "Er sagte \"Hallo\" \\ $x 'a' & <b> 100 % \n zweite Zeile",
    "zwei_platzhalter": "{n_aktuell}/{n_gesamt} {name}: {fehler}",
    "nur_platzhalter": "{wo}",
    "at_anfang": "@Anfang",
    "fehler_zeile": "⚠ {fehler}",
    "weitere_n": "+ {n} weitere",
    "keine_berechtigung": "Keine Berechtigung (von der Schule nicht freigegeben).",
    "symbol_haken": "✓",
    "kurz_ja": "Ja",
}


def mit_beispiel(dateien=()):
    """Temporäre Wurzel mit texte.json; `dateien` legt leere Zieldateien an."""
    t = tempfile.TemporaryDirectory()
    w = Path(t.name)
    (w / "gemeinsam").mkdir()
    (w / "gemeinsam" / "texte.json").write_text(json.dumps(BEISPIEL, ensure_ascii=False), encoding="utf-8")
    for d in dateien:
        (w / d).parent.mkdir(parents=True, exist_ok=True)
        (w / d).write_text("", encoding="utf-8")
    return t, w


class LesenTest(unittest.TestCase):
    def test_beispiel_ist_gueltig(self):
        texte = gt.pruefe_inhalt(BEISPIEL)
        self.assertNotIn("_hinweis", texte)
        self.assertEqual(len(texte), len(BEISPIEL) - 1)

    def test_echte_datei_ist_gueltig(self):
        texte = gt.lade()
        self.assertGreater(len(texte), 300)

    def fehler(self, roh, teil):
        with self.assertRaises(gt.TexteFehler) as c:
            gt.pruefe_inhalt(roh)
        self.assertIn(teil, str(c.exception))

    def test_ungueltige_dateien(self):
        self.fehler({"Gross": "x"}, "Schlüssel")
        self.fehler({"a": 5}, "Wert muss")
        self.fehler({"a": "Text {"}, "geschweifte Klammer")
        self.fehler({"a": "Text {Name}"}, "geschweifte Klammer")
        self.fehler({"a": {"linux": "x", "windows+linux": "y"}}, "doppelt")
        self.fehler({"a": {"alle": "x", "linux": "y"}}, "„alle“")
        self.fehler({"a": {"amiga": "x"}}, "unbekannte Plattform")
        self.fehler({"a": {"eins": "x"}}, "unbekannte Plattform")
        self.fehler({"a": ["{n} x"]}, "Platzhalter in Listen")
        self.fehler({"a": " Rand"}, "Leerzeichen am Rand")
        self.fehler({"a_b": "x", "a__b": "y"}, "Bezeichner")
        self.fehler({"a": "{in}"}, "reserviertes Wort")

    def test_fassung_je_plattform(self):
        w = BEISPIEL["hinweis_kind"]
        self.assertEqual(gt.fassung(w, "linux"), "")
        self.assertEqual(gt.fassung(w, "iphone"), "Zum Einrichten tippen.")
        self.assertEqual(gt.fassung(w, "android"), "Zum Einrichten tippen.")
        self.assertEqual(gt.fassung(w, "mac"), "Zum Einrichten klicken.")
        self.assertIsNone(gt.fassung(BEISPIEL["nur_linux"], "windows"))
        self.assertEqual(gt.fassung("alle fünf", "windows"), "alle fünf")

    def test_parameter(self):
        self.assertEqual(gt.parameter("{b} {a} {b}"), ["b", "a"])
        self.assertEqual(gt.parameter({"eins": "ein", "mehr": "viele"}), ["n"])
        self.assertEqual(gt.parameter({"eins": "{n} a", "mehr": "{wo}: {n} b"}), ["n", "wo"])
        self.assertTrue(gt.ist_zahl("n") and gt.ist_zahl("n_aktuell") and not gt.ist_zahl("name"))


class ErzeugerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.texte = gt.pruefe_inhalt(BEISPIEL)
        cls.ausgabe = gt.erzeuge(cls.texte)

    def test_kopfzeile_in_jeder_datei(self):
        for pfad, inhalt in self.ausgabe.items():
            self.assertIn("Erzeugt aus gemeinsam/texte.json – nicht von Hand ändern", inhalt, pfad)

    def test_python_beispiel_laeuft(self):
        code = self.ausgabe["linux/texte.py"]
        ns = {}
        exec(compile(code, "texte.py", "exec"), ns)
        self.assertEqual(ns["NOCH_KEINE_DATEN"], "Noch keine Daten.")
        self.assertEqual(ns["unerwartete_antwort_bei"]("Stundenplan"), "Unerwartete Antwort (Stundenplan).")
        self.assertEqual(ns["hausuebungen_anzahl"](1), "1 Hausübung")
        self.assertEqual(ns["hausuebungen_anzahl"](0), "0 Hausübungen")
        self.assertEqual(ns["hausuebungen_anzahl"](2), "2 Hausübungen")
        self.assertEqual(ns["mehrzahl_ohne_zahl"](1), "ein Eintrag")
        self.assertEqual(ns["mehrzahl_ohne_zahl"](3), "mehrere Einträge")
        self.assertEqual(ns["WOCHENTAGE"], ("Montag", "Dienstag"))
        self.assertEqual(ns["HINWEIS_KIND"], "")
        self.assertEqual(ns["NUR_LINUX"], "Nur hier")
        self.assertEqual(ns["ZEICHEN"], BEISPIEL["zeichen"])
        self.assertEqual(ns["zwei_platzhalter"](1, 2, "x", "y"), "1/2 x: y")
        self.assertEqual(ns["nur_platzhalter"]("w"), "w")
        self.assertEqual(ns["AT_ANFANG"], "@Anfang")

    def test_python_geschweifte_klammern_im_text(self):
        # Ein Text ohne Platzhalter darf keine Klammern haben (geprüft); mit Platzhalter wird verdoppelt, was nötig ist.
        code = gt.erzeuge_python({"a": "Zahl {n}"})
        self.assertIn('f"Zahl {n}"', code)

    def test_kotlin(self):
        k = self.ausgabe["android/core/src/main/kotlin/de/stundenplanwidget/app/core/Texte.kt"]
        self.assertIn("package de.stundenplanwidget.app.core", k)
        self.assertIn('const val nochKeineDaten = "Noch keine Daten."', k)
        self.assertIn('fun unerwarteteAntwortBei(wo: String): String = "Unerwartete Antwort (${wo})."', k)
        self.assertIn('fun hausuebungenAnzahl(n: Int): String = if (n == 1) "${n} Hausübung" else "${n} Hausübungen"', k)
        self.assertIn('fun mehrzahlOhneZahl(n: Int): String = if (n == 1) "ein Eintrag" else "mehrere Einträge"', k)
        self.assertIn('val wochentage = listOf("Montag", "Dienstag")', k)
        self.assertIn('const val hinweisKind = "Zum Einrichten tippen."', k)
        self.assertNotIn("nurLinux", k)
        self.assertIn('"Er sagte \\"Hallo\\" \\\\ \\$x \'a\' & <b> 100 % \\n zweite Zeile"', k)
        self.assertIn("fun zweiPlatzhalter(n_aktuell: Int, n_gesamt: Int, name: String, fehler: String)", k)

    def test_xml(self):
        x = self.ausgabe["android/app/src/main/res/values/texte.xml"]
        self.assertIn('<?xml version="1.0" encoding="utf-8"?>', x)
        self.assertIn('<string name="noch_keine_daten">Noch keine Daten.</string>', x)
        self.assertIn('<string name="unerwartete_antwort_bei">Unerwartete Antwort (%1$s).</string>', x)
        self.assertIn('<plurals name="hausuebungen_anzahl">', x)
        self.assertIn('<item quantity="one">%1$d Hausübung</item>', x)
        self.assertIn('<item quantity="other">%1$d Hausübungen</item>', x)
        self.assertIn('<string-array name="wochentage">', x)
        self.assertIn("<item>Dienstag</item>", x)
        self.assertIn('<string name="zeichen" formatted="false">Er sagte \\"Hallo\\" \\\\ $x \\\'a\\\' &amp; &lt;b&gt; 100 % \\n zweite Zeile</string>', x)
        self.assertIn('<string name="zwei_platzhalter">%1$d/%2$d %3$s: %4$s</string>', x)
        self.assertIn('<string name="at_anfang">\\@Anfang</string>', x)
        self.assertNotIn("nur_linux", x)
        # gültiges XML
        import xml.etree.ElementTree as ET
        ET.fromstring(x.split("\n", 1)[1])

    def test_xml_prozent_mit_platzhalter(self):
        x = gt.erzeuge_xml({"a": "{n} % von {name}"})
        self.assertIn("%1$d %% von %2$s", x)

    def test_swift_gleich_auf_iphone_und_mac(self):
        s = self.ausgabe["ios/Core/Sources/StundenplanCore/Texte.swift"]
        self.assertIn("enum Texte {", s)
        self.assertIn('    static let nochKeineDaten = "Noch keine Daten."', s)
        self.assertIn('    static func unerwarteteAntwortBei(_ wo: String) -> String {\n        "Unerwartete Antwort (\\(wo))."\n    }', s)
        self.assertIn('n == 1 ? "\\(n) Hausübung" : "\\(n) Hausübungen"', s)
        self.assertIn('static let wochentage = ["Montag", "Dienstag"]', s)
        self.assertIn('"Er sagte \\"Hallo\\" \\\\ $x \'a\' & <b> 100 % \\n zweite Zeile"', s)
        self.assertNotIn("nurLinux", s)

    def test_swift_fassung_je_geraet(self):
        s = self.ausgabe["ios/Core/Sources/StundenplanCore/Texte.swift"]
        # Mac: eigene Fassung; iPhone und Android teilen sich eine
        self.assertIn('#if os(macOS)\n    static let hinweisKind = "Zum Einrichten klicken."\n'
                      '    #else\n    static let hinweisKind = "Zum Einrichten tippen."\n    #endif', s)
        nur = gt.erzeuge_swift({"a": {"mac": "m"}, "b": {"iphone": "i"}})
        self.assertIn('#if !os(iOS)\n    static let a = "m"\n    #endif', nur)
        self.assertIn('#if !os(macOS)\n    static let b = "i"\n    #endif', nur)

    def test_csharp5(self):
        c = self.ausgabe["windows/src/Texte.cs"]
        self.assertTrue(c.startswith("﻿"))
        self.assertIn("namespace StundenplanWidget", c)
        self.assertIn('public const string NochKeineDaten = "Noch keine Daten.";', c)
        self.assertIn('public static string UnerwarteteAntwortBei(string wo)', c)
        self.assertIn('return "Unerwartete Antwort (" + wo + ").";', c)
        self.assertIn('return n == 1 ? n.ToString() + " Hausübung" : n.ToString() + " Hausübungen";', c)
        self.assertIn('public static readonly string[] Wochentage = new string[] { "Montag", "Dienstag" };', c)
        self.assertIn('public const string HinweisKind = "Rechtsklick → „Kind“.";', c)
        self.assertIn('n_aktuell.ToString() + "/" + n_gesamt.ToString() + " " + name + ": " + fehler', c)
        self.assertIn('return wo;', c)
        self.assertFalse([z for z in c.splitlines() if not z.startswith("//") and '$"' in z])
        self.assertNotIn("NurLinux", c)
        self.assertIn('"Er sagte \\"Hallo\\" \\\\ $x \'a\' & <b> 100 % \\n zweite Zeile"', c)
        self.assertIn("\r\n", c)

    def test_erzeugen_ist_stabil(self):
        self.assertEqual(gt.erzeuge(self.texte), self.ausgabe)


class DateienTest(unittest.TestCase):
    def test_schreibt_nur_vorhandene_dateien(self):
        t, w = mit_beispiel(["linux/texte.py"])
        with t:
            geaendert = gt.erzeugen(w)
            self.assertEqual(geaendert, ["linux/texte.py"])
            self.assertFalse((w / "windows/src/Texte.cs").exists())
            self.assertFalse((w / "android/app/src/main/res/values/texte.xml").exists())
            self.assertEqual(gt.erzeugen(w), [])   # zweiter Lauf ändert nichts

    def test_ohne_zieldatei_wird_nichts_angelegt(self):
        t, w = mit_beispiel()
        with t:
            self.assertEqual(gt.erzeugen(w), [])
            self.assertEqual(gt.plattformen_mit_datei(w), [])
            self.assertEqual(gt.pruefen(w), [])

    def test_anlegen_je_plattform(self):
        t, w = mit_beispiel()
        with t:
            self.assertEqual(sorted(gt.erzeugen(w, "android")),
                             ["android/app/src/main/res/values/texte.xml",
                              "android/core/src/main/kotlin/de/stundenplanwidget/app/core/Texte.kt"])
            self.assertEqual(gt.plattformen_mit_datei(w), ["android"])
            self.assertEqual(gt.erzeugen(w, "mac"), ["ios/Core/Sources/StundenplanCore/Texte.swift"])
            self.assertEqual(gt.pruefen(w), [])

    def test_pruefen_meldet_geaenderte_datei(self):
        t, w = mit_beispiel()
        with t:
            gt.erzeugen(w, "linux")
            datei = w / "linux/texte.py"
            datei.write_text(datei.read_text(encoding="utf-8").replace("Noch keine Daten.", "Keine Daten."),
                             encoding="utf-8")
            probleme = gt.pruefen(w)
            self.assertEqual(len(probleme), 1)
            self.assertIn("linux/texte.py: passt nicht zu gemeinsam/texte.json", probleme[0])

    def test_pruefen_sucht_kopien_nur_mit_erzeugter_datei(self):
        t, w = mit_beispiel()
        with t:
            (w / "linux").mkdir()
            (w / "linux/stundenplan.py").write_text('def f():\n    return "Noch keine Daten."\n', encoding="utf-8")
            (w / "windows/src").mkdir(parents=True)
            (w / "windows/src/App.cs").write_text('var s = "Noch keine Daten.";\n', encoding="utf-8")
            self.assertEqual(gt.pruefen(w), [])                     # noch keine erzeugte Datei: keine Suche
            gt.erzeugen(w, "linux")
            probleme = gt.pruefen(w)
            self.assertEqual(len(probleme), 1)                      # Linux hat eine, Windows nicht
            self.assertIn("linux/stundenplan.py:2: noch_keine_daten", probleme[0])
            self.assertFalse(any("windows" in p for p in probleme))
            gt.erzeugen(w, "windows")
            self.assertTrue(any("windows/src/App.cs:1" in p for p in gt.pruefen(w)))

    def test_kopien_mit_platzhalter_und_ohne_tests(self):
        t, w = mit_beispiel()
        with t:
            (w / "linux").mkdir()
            (w / "linux/a.py").write_text('x = f"Unerwartete Antwort ({wo})."\ny = "Unerwartete Antwort (Test)."\n',
                                          encoding="utf-8")
            (w / "linux/test_a.py").write_text('z = "Noch keine Daten."\n', encoding="utf-8")
            (w / "linux/texte.py").write_text('z = "Noch keine Daten."\n', encoding="utf-8")   # erzeugte Datei zählt nicht
            treffer = gt.kopien(w, "linux")
            self.assertEqual(len(treffer), 2)                       # der f-String ist auch ein Literal mit dem Wortlaut
            self.assertIn("linux/a.py:1", treffer[0])
            self.assertIn("linux/a.py:2", treffer[1])

    def test_kennung_zeile_ist_ausgenommen(self):
        t, w = mit_beispiel()
        with t:
            (w / "linux").mkdir()
            (w / "linux/a.py").write_text('A = "Noch keine Daten."   # kennung\nB = "Noch keine Daten."\n',
                                          encoding="utf-8")
            (w / "windows/src").mkdir(parents=True)
            (w / "windows/src/A.cs").write_text('string a = "Noch keine Daten.";   // kennung\n', encoding="utf-8")
            self.assertEqual(len(gt.kopien(w, "linux")), 1)
            self.assertIn("linux/a.py:2", gt.kopien(w, "linux")[0])
            self.assertEqual(gt.kopien(w, "windows"), [])

    def test_kopien_in_kotlin_swift_csharp_und_xml(self):
        t, w = mit_beispiel()
        with t:
            for pfad, inhalt in {
                "android/app/src/main/java/x/A.kt": 'val s = "Noch keine Daten."\n',
                "android/app/src/main/res/layout/a.xml": '<TextView android:text="Noch keine Daten." />\n',
                "ios/App/A.swift": 'let s = "Noch keine Daten."\n',
                "mac/Sources/StundenplanMac/B.swift": '// "Noch keine Daten."\nlet s = "Etwas anderes"\n',
                "windows/src/A.cs": 'string s = "Noch keine Daten.";\n',
            }.items():
                (w / pfad).parent.mkdir(parents=True, exist_ok=True)
                (w / pfad).write_text(inhalt, encoding="utf-8")
            self.assertEqual(len(gt.kopien(w, "android")), 2)
            self.assertEqual(len(gt.kopien(w, "apple")), 1)
            self.assertEqual(len(gt.kopien(w, "windows")), 1)
            self.assertEqual(len(gt.kopien(w, "linux")), 0)

    def test_kopien_ausnahme_zwischen_markierungen(self):
        t, w = mit_beispiel()
        with t:
            (w / "ios").mkdir()
            (w / "ios/A.swift").write_text(
                '// texte-ausnahme-anfang: App Intents lesen Titel zur Übersetzungszeit\n'
                'let a = "Noch keine Daten."\n'
                '// texte-ausnahme-ende\n'
                'let b = "Noch keine Daten."\n', encoding="utf-8")
            treffer = gt.kopien(w, "apple")
            self.assertEqual(len(treffer), 1)
            self.assertIn("ios/A.swift:4", treffer[0])
            (w / "ios/A.swift").write_text('// texte-ausnahme-anfang\nlet a = 1\n', encoding="utf-8")
            with self.assertRaises(gt.TexteFehler):
                gt.kopien(w, "apple")

    def test_ungueltige_texte_json_ist_ein_befund(self):
        t, w = mit_beispiel()
        with t:
            (w / "gemeinsam/texte.json").write_text("{", encoding="utf-8")
            self.assertEqual(len(gt.pruefen(w)), 1)

    def test_echtes_repo_in_ordnung(self):
        self.assertEqual(gt.pruefen(WURZEL), [])


class VerkettungenTest(unittest.TestCase):
    """Texte, die der Code aus Teilen zusammensetzt (TD-76): Bruchstücke, Interpolation, Verkettung."""

    # Je Sprache: (Datei, [(Zeile, Fund?)]). Fund = der Code setzt einen Text aus Teilen zusammen (oder schreibt ihn hin).
    FAELLE = {
        "linux": ("linux/a.py", [
            ('a = "⚠ " + fehler', True),
            ('b = f"+ {n} weitere"', True),
            ('c = "+ " + str(n) + " weitere"', True),
            ('d = f"Keine Berechtigung ({wo})"', True),
            ('e = "Keine Berechtigung" + " (von der Schule nicht freigegeben)."', True),
            ('f = "%s: %s" % (a, b)', False),
            ('g = f"{a}: {b}"', False),
            ('h = "https://" + host', False),
            ('i = "weitere" + "Zeilen"', False),
            ('j = datei + ".json"', False),
            ('k = "✓"', True),            # Zeichen eines Textes `symbol_…`: auch kurze Texte werden gesucht
            ('m = "Ja"', False),          # andere kurze Texte nicht
            ('n = "✔" + "→" + "•"', False),   # andere einzelne Zeichen auch nicht
        ]),
        "android": ("android/core/src/main/kotlin/A.kt", [
            ('val a = "⚠ " + fehler', True),
            ('val b = "+ ${n} weitere"', True),
            ('val c = "+ $n weitere"', True),
            ('val d = "+ " + n + " weitere"', True),
            ('val e = "Keine Berechtigung (" + wo + ")"', True),
            ('val f = "$a: $b"', False),
            ('val g = "https://" + host', False),
            ('val h = "weitere"', False),
            ('val i = "\\$ 5 Euro"', False),
            ('val j = name + ".json"', False),
            ('val k = ICONS[kind] ?: "✓"', True),
        ]),
        "apple": ("ios/Core/A.swift", [
            ('let a = "\\n\\n⚠ " + fehler', True),
            ('let b = "+ \\(n) weitere"', True),
            ('let c = "+ " + String(n) + " weitere"', True),
            ('let d = "Keine Berechtigung (\\(wo))"', True),
            ('let e = "\\(a): \\(b)"', False),
            ('let f = "https://" + host', False),
            ('let g = "weitere"', False),
            ('let h = name + ".json"', False),
            ('let i = icons[kind] ?? "✓"', True),
        ]),
        "windows": ("windows/src/A.cs", [
            ('string a = "⚠ " + fehler;', True),
            ('string b = "+ " + n + " weitere";', True),
            ('string c = string.Format("+ {0} weitere", n);', True),
            ('string d = "Keine Berechtigung (" + wo + ")";', True),
            ('string e = a + ": " + b;', False),
            ('string f = "https://" + host;', False),
            ('string g = "weitere";', False),
            ('string h = name + ".json";', False),
            ('string i = "✓";', True),
            ('string j = "Ja"; string k = "→";', False),
        ]),
    }

    def pruefe(self, ziel):
        datei, faelle = self.FAELLE[ziel]
        t, w = mit_beispiel()
        with t:
            (w / datei).parent.mkdir(parents=True, exist_ok=True)
            (w / datei).write_text("\n".join(z for z, _ in faelle) + "\n", encoding="utf-8")
            treffer = gt.kopien(w, ziel)
        gefunden = {int(x.split(":")[1]) for x in treffer}
        erwartet = {i for i, (_, fund) in enumerate(faelle, 1) if fund}
        self.assertEqual(gefunden, erwartet, "\n".join(treffer))

    def test_python(self):
        self.pruefe("linux")

    def test_kotlin(self):
        self.pruefe("android")

    def test_swift(self):
        self.pruefe("apple")

    def test_csharp(self):
        self.pruefe("windows")

    def test_android_xml(self):
        t, w = mit_beispiel()
        with t:
            (w / "android/app/src/main/res/layout").mkdir(parents=True)
            (w / "android/app/src/main/res/layout/a.xml").write_text(
                '<TextView android:text="Mehr: + %1$d weitere Zeilen" />\n<TextView android:text="Etwas anderes" />\n', encoding="utf-8")
            treffer = gt.kopien(w, "android")
            self.assertEqual(len(treffer), 1)
            self.assertIn("a.xml:1: weitere_n (Bruchstück)", treffer[0])

    def test_text_nennt_den_gefundenen_text(self):
        t, w = mit_beispiel()
        with t:
            (w / "ios").mkdir()
            (w / "ios/A.swift").write_text('let a = "\\n\\n⚠ " + e\n', encoding="utf-8")
            self.assertEqual(gt.kopien(w, "apple"), ["ios/A.swift:1: fehler_zeile (Bruchstück) – „⚠“"])

    def test_pruefen_meldet_zusammensetzung_mit_eigenem_text(self):
        t, w = mit_beispiel()
        with t:
            gt.erzeugen(w, "linux")
            (w / "linux/a.py").write_text('a = "⚠ " + e\nb = "Noch keine Daten."\n', encoding="utf-8")
            probleme = gt.pruefen(w)
            self.assertEqual(len(probleme), 2)
            self.assertIn("linux/a.py:1: fehler_zeile (Bruchstück)", probleme[0])
            self.assertIn("zusammensetzt", probleme[0])
            self.assertIn("steht noch als Zeichenkette", probleme[1])

    def test_ausnahme_und_kennung_gelten_auch_fuer_bruchstuecke(self):
        t, w = mit_beispiel()
        with t:
            (w / "windows/src").mkdir(parents=True)
            (w / "windows/src/A.cs").write_text(
                '// texte-ausnahme-anfang: Attribut verlangt eine Konstante\n'
                'string a = "+ " + n + " weitere";\n'
                '// texte-ausnahme-ende\n'
                'string b = "+ " + n + " weitere";\n'
                'string c = "⚠ " + e;   // kennung\n'
                'string d = "⚠ " + e;\n', encoding="utf-8")
            treffer = gt.kopien(w, "windows")
            self.assertEqual([x.split(":")[1] for x in treffer], ["4", "6"])

    def test_f_string_ist_ein_literal(self):
        t, w = mit_beispiel()
        with t:
            (w / "linux").mkdir()
            (w / "linux/a.py").write_text('x = f"Unerwartete Antwort ({wo})."\n', encoding="utf-8")
            self.assertEqual(len(gt.kopien(w, "linux")), 1)


if __name__ == "__main__":
    unittest.main()
