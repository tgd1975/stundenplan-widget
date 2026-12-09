"""linux/feste.py: Jahreszeiten, Feste, Farbvorlagen.
Start: python3 -m unittest linux/test_feste.py
"""
import datetime as dt
import json
import unittest
from pathlib import Path

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import mock_daten  # noqa: E402
import feste  # noqa: E402
import konfig  # noqa: E402


GEBURT_MIA_PUNKT = ".".join(reversed(mock_daten.GEBURTSTAGE[1235].split("-")))   # "01.01.2015"


GEBURT_SCHALTTAG_PUNKT = ".".join(reversed(mock_daten.GEBURTSTAG_SCHALTTAG.split("-")))   # "29.02.2016"


GEBURT_SCHALTTAG_JAHR = int(mock_daten.GEBURTSTAG_SCHALTTAG[:4])


class Festivals(unittest.TestCase):

    XMAS, HANUKKAH, RAMADAN = (feste.ThemeSettings("saisonal", f) for f in ("weihnachten", "chanukka", "ramadan"))

    def at(self, s, settings, bdays=()):
        return feste.theme_for(dt.datetime.strptime(s, "%Y-%m-%d %H:%M"), settings, list(bdays))

    def test_festivals_with_every_design(self):   # Feste sind unabhängig vom Design, an anderen Tagen gilt das Design
        for key in ("standard", *feste.COLOR_THEMES):
            fest = feste.ThemeSettings(key, "weihnachten")
            self.assertEqual(("weihnachten", "krippe"), (lambda t: (t.key, t.ornament))(self.at("2026-12-24 10:00", fest)))
            self.assertEqual((key, ""), (lambda t: (t.key, t.ornament))(self.at("2026-11-09 10:00", fest)))
            self.assertEqual("geburtstag", self.at("2026-11-09 10:00", feste.ThemeSettings(key), [("Mia", "9.11.")]).key)
        self.assertEqual("standard", self.at("2026-12-24 10:00", feste.ThemeSettings("gibtsnicht")).key)

    def test_palettes_follow_tokens(self):
        """Jede Palette Wert für Wert gegen tokens.json: Hintergrund, Akzent und – wo tokens.json eine nennt – die Farbe der
        laufenden Stunde (sonst bleibt sie leer: es gilt die des Grunddesigns)."""
        tokens = json.loads((Path(__file__).resolve().parent.parent / "docs/gestaltung/tokens.json").read_text("utf-8"))
        templates = tokens["templates"]["palettes"]
        self.assertEqual(list(feste.COLOR_THEMES), list(templates))
        for key, t in templates.items():
            self.assertEqual(feste.COLOR_THEMES[key], t["name"])
        seen = []
        for group in ("seasonal", "templates"):
            for key, designs in tokens[group]["palettes"].items():
                seen.append(key)
                for palette, mode in zip(feste.PALETTES[key], ("dark", "light")):
                    t = designs[mode]
                    want = (t["bg"], t["accent"], t.get("now", ""))
                    self.assertEqual(want, tuple(f"#{c.lower()}" if c else "" for c in (palette.bg, palette.accent, palette.now)),
                                     (key, mode))
        self.assertEqual(sorted(seen), sorted(feste.PALETTES))   # keine Palette ohne Eintrag in tokens.json und umgekehrt
        for key in feste.SEASONS:
            self.assertTrue(all(p.now for p in feste.PALETTES[key]), key)   # Jahreszeiten haben eine laufende Stunde

    def test_hanukkah_dates(self):   # erster Tag (25. Kislew); bekannte Termine
        want = {2023: "2023-12-08", 2024: "2024-12-26", 2025: "2025-12-15", 2026: "2026-12-05",
                2027: "2027-12-25", 2028: "2028-12-13", 2029: "2029-12-02", 2030: "2030-12-21"}
        for y, d in want.items():
            self.assertEqual(d, feste.hanukkah_first_day(y).isoformat())

    def test_ramadan_eid_close_to_observed(self):   # tabellarisch: ±1 Tag zur Beobachtung
        observed = {2024: ("2024-03-11", "2024-04-10"), 2025: ("2025-03-01", "2025-03-30"), 2026: ("2026-02-18", "2026-03-20")}
        for y, (r, e) in observed.items():
            start = feste.ramadan_ranges(y)[0][0]
            eid = feste.eid_al_fitr_days(y)[0]
            self.assertLessEqual(abs((start - dt.date.fromisoformat(r)).days), 1)
            self.assertLessEqual(abs((eid - dt.date.fromisoformat(e)).days), 1)
        self.assertEqual(2, len(feste.ramadan_ranges(2030)))   # Jänner und Dezember 2030

    def test_hanukkah_all_day(self):
        """Tageswechsel um Mitternacht: Lichter n = min(8, Tage seit dem Tag des 1. Abends + 1), 0–24 Uhr, in mehreren Jahren."""
        for y in (2026, 2027, 2035):
            first = feste.hanukkah_first_day(y)
            eve = first - dt.timedelta(days=1)
            for k in range(-2, 12):
                d = eve + dt.timedelta(days=k)
                soll = 0 if k < 0 or k > 8 else min(8, k + 1)
                if soll and (d.month, d.day) in ((12, 31), (1, 1)):
                    soll = -1   # Silvester und Neujahr gehen vor
                for uhr in ("00:00", "07:30", "15:59", "16:00", "23:59"):
                    t = self.at(f"{d.isoformat()} {uhr}", self.HANUKKAH)
                    if soll == -1:
                        self.assertEqual("neujahr", t.key, f"{d} {uhr}")
                    elif soll:
                        self.assertEqual(("chanukka", f"chanukka{soll}", soll), (t.key, t.ornament, t.candles), f"{d} {uhr}")
                    else:
                        self.assertNotEqual("chanukka", t.key, f"{d} {uhr}")
        self.assertEqual([1, 2, 3, 4, 5, 6, 7, 8, 8], [self.at(f"2026-12-{t} 12:00", self.HANUKKAH).candles for t in range(4, 13)])   # 2026
        self.assertEqual([1, 2, 3, 4, 5, 6, 7], [self.at(f"2027-12-{t} 12:00", self.HANUKKAH).candles for t in range(24, 31)])   # 2027/28: 31.12. und 1.1. Feuerwerk
        self.assertEqual(["neujahr", "neujahr", "winter"], [self.at(t, self.HANUKKAH).key for t in ("2027-12-31 12:00", "2028-01-01 12:00", "2028-01-02 12:00")])
        self.assertEqual([1, 2, 3, 4, 5, 6], [self.at(f"2035-12-{t} 12:00", self.HANUKKAH).candles for t in range(25, 31)])   # 2035/36: danach Feuerwerk,
        self.assertEqual(["neujahr", "neujahr", "chanukka", "winter"], [self.at(t, self.HANUKKAH).key for t in ("2035-12-31 12:00", "2036-01-01 12:00", "2036-01-02 12:00", "2036-01-03 12:00")])
        self.assertEqual(8, self.at("2036-01-02 00:00", self.HANUKKAH).candles)   # am 2. Jänner 2036 der 8er

    def test_advent(self):
        self.assertEqual(dt.date(2026, 11, 29), feste.advent_sunday(2026, 1))
        self.assertEqual(dt.date(2026, 12, 20), feste.advent_sunday(2026, 4))

    def test_one_festival(self):
        self.assertEqual("standard", self.at("2026-12-24 10:00", feste.ThemeSettings()).key)
        self.assertEqual("winter", self.at("2026-12-24 10:00", feste.ThemeSettings("saisonal")).key)   # kein Fest gewählt
        h = self.at("2026-12-06 10:00", self.HANUKKAH)
        self.assertEqual(("chanukka", 3), (h.key, h.candles))   # ganztägig: der 6.12. zeigt das Licht des Abends (3.)
        self.assertEqual("winter", self.at("2026-12-03 23:59", self.HANUKKAH).key)   # davor nichts
        self.assertEqual(("chanukka1", 1), (self.at("2026-12-04 00:00", self.HANUKKAH).ornament, self.at("2026-12-04 15:00", self.HANUKKAH).candles))   # ab Mitternacht
        self.assertEqual("winter", self.at("2026-12-24 10:00", self.HANUKKAH).key)   # kein Weihnachten bei Chanukka
        self.assertEqual(("chanukka", 3), (self.at("2027-12-26 10:00", self.HANUKKAH).key, self.at("2027-12-26 10:00", self.HANUKKAH).candles))
        self.assertEqual("weihnachten", self.at("2027-12-26 10:00", self.XMAS).key)
        self.assertEqual("advent2", self.at("2026-12-06 10:00", self.XMAS).ornament)   # kein Chanukka bei Weihnachten
        self.assertEqual(["advent1", "strohstern", "advent2", "geschenk", "krippe", "weihnachten", "engel", "weihnachten"],   # Kranz nur am Adventsonntag, sonst ein Tagesbild, dann Krippe, Baum, Engel
                         [self.at(f"2026-{t} 10:00", self.XMAS).ornament for t in ("11-29", "12-05", "12-06", "12-23", "12-24", "12-25", "12-26", "12-28")])
        self.assertEqual(("weihnachten", "krippe"), (self.at("2026-12-06 10:00", self.XMAS).key, self.at("2028-12-24 10:00", self.XMAS).ornament))
        self.assertEqual("weihnachten", self.at("2027-12-30 10:00", self.XMAS).ornament)
        self.assertEqual("schneemann", self.at("2026-11-30 10:00", self.XMAS).ornament)   # 1. Advent im November, Tag danach
        self.assertEqual("herbst", self.at("2026-11-28 10:00", self.XMAS).key)
        for s in (self.XMAS, self.HANUKKAH, self.RAMADAN, feste.ThemeSettings("saisonal")):   # Silvester und Neujahr immer, vor dem Fest
            n = self.at("2031-01-01 10:00", s)                                               # (2031: Ramadan am 1.1.)
            self.assertEqual(("neujahr", "neujahr"), (n.key, n.ornament))
            self.assertEqual(["neujahr", "neujahr"], [self.at(t, s).key for t in ("2026-12-31 00:00", "2027-01-01 23:59")])
            self.assertNotEqual("neujahr", self.at("2027-01-02 00:00", s).key)   # am 2. Jänner gilt wieder das gewählte Fest
        self.assertEqual("chanukka", self.at("2027-12-30 10:00", self.HANUKKAH).key)   # 2027/28: 8. Licht am 1.1. weicht Neujahr
        self.assertEqual("neujahr", self.at("2027-01-01 10:00", feste.ThemeSettings()).key)   # auch zum Standard
        self.assertEqual(("weihnachten", "weihnachten"), (self.at("2027-01-02 10:00", self.XMAS).key, self.at("2027-01-02 10:00", self.XMAS).ornament))   # 2. Jänner: Weihnachten, kein Feuerwerk
        self.assertNotEqual("neujahr", self.at("2027-01-02 10:00", feste.ThemeSettings()).key)   # ohne Fest kein Feuerwerk mehr
        self.assertEqual(["neujahr", "chanukka"], [self.at(t, self.HANUKKAH).key for t in ("2036-01-01 10:00", "2036-01-02 10:00")])   # 2035/36: 8. Licht am 2.1. wieder da
        self.assertEqual(["weihnachten", "weihnachten", "stern"], [self.at(t, self.XMAS).ornament for t in ("2026-12-30 10:00", "2027-01-03 10:00", "2027-01-06 10:00")])
        self.assertEqual("weihnachten", self.at("2027-01-06 10:00", self.XMAS).key)
        self.assertEqual("winter", self.at("2027-01-07 10:00", self.XMAS).key)
        self.assertEqual("winter", self.at("2027-01-03 10:00", self.HANUKKAH).key)
        self.assertEqual("geburtstag", self.at("2027-01-01 10:00", self.XMAS, bdays=[("Mia Muster", GEBURT_MIA_PUNKT)]).key)
        self.assertEqual("zuckerfest", self.at("2027-03-10 10:00", self.RAMADAN).key)
        self.assertEqual("ramadan", self.at("2027-02-20 10:00", self.RAMADAN).key)
        self.assertEqual("ramadan", self.at("2031-01-03 10:00", self.RAMADAN).key)
        self.assertEqual("winter", self.at("2027-02-20 10:00", self.XMAS).key)
        self.assertEqual("winter", self.at("2030-12-24 10:00", self.RAMADAN).key)
        self.assertEqual(("herbst", "sommer"), (self.at("2027-10-01 10:00", self.XMAS).key, self.at("2027-07-01 10:00", self.XMAS).key))
        b = self.at("2026-12-06 10:00", self.HANUKKAH, bdays=[("Mia Muster", "06.12.")])
        self.assertEqual(("geburtstag", "geburtstag"), (b.key, b.ornament))

    def test_ramadan_daily_images(self):   # jeden Tag ein anderes Bild, der Reihe nach ab dem 1. Ramadan, nach 15 Tagen von vorn
        ornament = lambda t, s=self.RAMADAN: self.at(f"{t} 10:00", s).ornament
        self.assertEqual(["ramadan", "ramadan_laterne", "ramadan_lokum", "ramadan", "ramadan_laterne", "ramadan_lokum"],
                         [ornament(t) for t in ("2027-02-08", "2027-02-09", "2027-02-22", "2027-02-23", "2027-02-24", "2027-03-09")])   # Tag 1, 2, 15, 16, 17, 30
        self.assertEqual(list(feste.RAMADAN_MOTIVE), [ornament(f"2027-02-{8 + i:02d}") for i in range(15)])
        self.assertEqual("ramadan_tee", ornament("2027-02-17"))                       # Tag 10
        self.assertEqual(["zuckerfest", "zuckerfest_suesses", "zuckerfest_geschenk"], [ornament(f"2027-03-{t}") for t in (10, 11, 12)])
        self.assertEqual(["zuckerfest", "zuckerfest", "zuckerfest"], [self.at(f"2027-03-{t} 10:00", self.RAMADAN).key for t in (10, 11, 12)])
        self.assertEqual("fruehling", self.at("2027-03-13 10:00", self.RAMADAN).key)  # danach wieder das Design
        self.assertEqual("winter", self.at("2027-02-07 23:59", self.RAMADAN).key)     # Tageswechsel um Mitternacht
        self.assertEqual("ramadan", self.at("2027-02-08 00:00", self.RAMADAN).ornament)
        for off, (start, eid) in {1: ("2027-02-09", "2027-03-11"), -2: ("2027-02-06", "2027-03-08")}.items():
            fest = feste.ThemeSettings("saisonal", "ramadan", off)                    # Zählung ab dem verschobenen Beginn
            first = dt.date.fromisoformat(start)
            self.assertEqual(["ramadan", "ramadan_laterne", "ramadan_lokum"],
                             [ornament((first + dt.timedelta(days=n)).isoformat(), fest) for n in (0, 1, 14)])
            letzter = dt.date.fromisoformat(eid) - dt.timedelta(days=1)
            self.assertEqual(("ramadan", "ramadan_lokum"), (self.at(f"{letzter} 10:00", fest).key, ornament(letzter.isoformat(), fest)))   # Tag 30
            self.assertEqual(["zuckerfest", "zuckerfest_suesses", "zuckerfest_geschenk"],
                             [ornament((dt.date.fromisoformat(eid) + dt.timedelta(days=n)).isoformat(), fest) for n in range(3)])
        self.assertEqual("winter", self.at("2027-02-08 10:00", feste.ThemeSettings("saisonal", "ramadan", 1)).key)   # +1: erst am 9. Februar
        self.assertEqual("ramadan_datteln", ornament("2027-02-08", feste.ThemeSettings("saisonal", "ramadan", -2)))    # -2: schon Tag 3
        # Jahreswechsel im Ramadan 2030/31 (1. Ramadan am 26. Dezember): Feuerwerk geht vor, die Zählung läuft weiter
        self.assertEqual(["ramadan", "ramadan_laterne", "ramadan_girlande", "neujahr", "neujahr", "ramadan_pide", "ramadan_vollmond"],
                         [ornament(t) for t in ("2030-12-26", "2030-12-27", "2030-12-30", "2030-12-31", "2031-01-01", "2031-01-02", "2031-01-03")])
        self.assertEqual(["ramadan_lokum", "zuckerfest", "zuckerfest_geschenk", "winter"],
                         [ornament("2031-01-24"), ornament("2031-01-25"), ornament("2031-01-27"), self.at("2031-01-28 10:00", self.RAMADAN).key])
        b = self.at("2027-02-20 10:00", self.RAMADAN, bdays=[("Mia Muster", "20.02.")])   # Geburtstag geht vor
        self.assertEqual(("geburtstag", "geburtstag"), (b.key, b.ornament))

    def test_advent_daily_images(self):
        ornament = lambda t: self.at(f"{t} 10:00", self.XMAS).ornament
        self.assertEqual(["advent1", "schneemann", "advent2", "schlitten", "advent3", "vanillekipferl", "advent4", "schneemann", "geschenk"],
                         [ornament(t) for t in ("2026-11-29", "2026-11-30", "2026-12-06", "2026-12-07", "2026-12-13", "2026-12-15", "2026-12-20", "2026-12-22", "2026-12-23")])
        self.assertEqual("strohstern", ornament("2026-12-05"))
        self.assertEqual("stiefel", ornament("2027-12-06"))                       # Nikolaus (Montag), kein Adventsonntag
        self.assertEqual("advent2", ornament("2026-12-06"))                       # Nikolaus am Adventsonntag: Kranz
        self.assertEqual(("krippe", "bratapfel"), (ornament("2028-12-24"), ornament("2028-12-23")))   # 4. Advent = Heiligabend
        self.assertEqual("advent1", ornament("2028-12-03"))
        for y in (2026, 2027, 2028, 2029):                                        # jeden Tag ein anderes Bild
            first = feste.advent_sunday(y, 1)
            days = [first + dt.timedelta(days=i) for i in range((dt.date(y, 12, 23) - first).days + 1)]
            names = [self.at(f"{d.isoformat()} 10:00", self.XMAS).ornament for d in days]
            self.assertTrue(all(a != b for a, b in zip(names, names[1:])), (y, names))

    def test_festival_from_old_list(self):
        self.assertEqual("chanukka", feste.festival_from_list(["chanukka", "weihnachten"]))
        self.assertEqual("ramadan", feste.festival_from_list(["zuckerfest"]))
        self.assertEqual("", feste.festival_from_list([]))
        self.assertEqual("", feste.festival_from_list(["ostern"]))

    def test_birthday_formats(self):
        self.assertEqual((6, 12, 0), feste.parse_birthday("6.12"))
        self.assertIsNone(feste.parse_birthday("31.02."))
        hits = feste.birthday_today([("Mia", GEBURT_SCHALTTAG_PUNKT)], dt.date(2027, 2, 28))   # kein 29.02.: der Vortag
        self.assertEqual([("Mia", 2027 - GEBURT_SCHALTTAG_JAHR)], hits)

    def test_all_ornaments_exist(self):
        for n in ["winter", "fruehling", "sommer", "herbst", "weihnachten", "ramadan", "zuckerfest", "geburtstag", "neujahr"] + [f"chanukka{i}" for i in range(1, 9)] + [f"advent{i}" for i in range(1, 5)] + ["krippe", "engel", "stern", "stiefel"] + list(feste.ADVENT_MOTIVE) + list(feste.RAMADAN_MOTIVE) + list(feste.ZUCKERFEST_MOTIVE):
            self.assertIsNotNone(konfig.decor_path(n), n)
