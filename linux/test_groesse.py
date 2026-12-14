"""Größe je Widget und Anordnung auf einem wählbaren Bildschirm: linux/bildschirm.py, die Größe in conky.py und widgets.py.
Start: python3 -m unittest linux/test_groesse.py   (kein Mock-Server nötig; xrandr kommt aus festen Ausgaben)

Die Fälle, die auch Mac und Windows bestehen müssen, stehen in gemeinsam/faelle/anordnung.json (test_gemeinsam.py).
"""
import os
import re
import shutil
import stat
import subprocess
import unittest
from unittest import mock

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import sandbox  # noqa: E402
import bildschirm  # noqa: E402
import conky  # noqa: E402
import einstellungen as ui  # noqa: E402
import konfig  # noqa: E402
import texte  # noqa: E402
import widgets  # noqa: E402

# feste Ausgaben von `xrandr --listmonitors`
MONITOR = bildschirm.Monitor(0, 1920, 1080, 0, 0, True)
EIN_BILDSCHIRM = "Monitors: 1\n 0: +*DP-3 2560/600x1440/340+0+0  DP-3\n"
ZWEI = ("Monitors: 2\n 0: +*DP-3 2560/600x1440/340+0+0  DP-3\n"
        " 1: +HDMI-1 1920/527x1080/296+2560+0  HDMI-1\n")
DREI_GLEICHE = ("Monitors: 3\n 0: +*DP-1 1920/527x1080/296+0+0  DP-1\n 1: +DP-2 1920/527x1080/296+1920+0  DP-2\n"
                " 2: +DP-3 1920/527x1080/296+3840+0  DP-3\n")
LINKS_VOM_HAUPT = "Monitors: 2\n 0: +*DP-1 1920/527x1080/296+1920+0  DP-1\n 1: +HDMI-1 1920/527x1080/296+0+0  HDMI-1\n"
OHNE_STERN = "Monitors: 2\n 0: +DP-1 1920/527x1080/296+0+0  DP-1\n 1: +DP-2 1920/527x1080/296+1920+0  DP-2\n"
WORKAREA = "_NET_WORKAREA(CARDINAL) = 0, 32, 4480, 1408, 0, 32, 4480, 1408"   # Leiste 32 px


class Bildschirme(unittest.TestCase):
    def test_xrandr_lesen(self):
        m = bildschirm.parse_monitors(ZWEI)
        self.assertEqual([(0, 2560, 1440, 0, 0, True), (1, 1920, 1080, 2560, 0, False)],
                         [(x.index, x.width, x.height, x.x, x.y, x.primary) for x in m])
        self.assertEqual([], bildschirm.parse_monitors(""))
        self.assertEqual([], bildschirm.parse_monitors("Can't open display"))
        self.assertEqual(2, len(bildschirm.parse_monitors(LINKS_VOM_HAUPT)))
        self.assertEqual(-1920, bildschirm.parse_monitors(" 0: +*A 1920/1x1080/1+-1920+-10  A")[0].x)

    def test_hauptbildschirm(self):
        m = bildschirm.parse_monitors(OHNE_STERN)
        self.assertEqual(0, bildschirm.main_monitor(m).index)   # kein primärer: der erste
        m = bildschirm.parse_monitors(LINKS_VOM_HAUPT)
        self.assertEqual(0, bildschirm.main_monitor(m).index)
        self.assertIsNone(bildschirm.main_monitor([]))

    def test_schluessel_und_lage(self):
        m = bildschirm.parse_monitors(LINKS_VOM_HAUPT)
        haupt, links = m
        self.assertEqual("1920x1080-1920+0", bildschirm.key(links, haupt))
        self.assertEqual(bildschirm.LINKS, bildschirm.position(links, haupt))
        self.assertEqual(bildschirm.RECHTS, bildschirm.position(bildschirm.parse_monitors(ZWEI)[1], bildschirm.parse_monitors(ZWEI)[0]))
        g = bildschirm.parse_monitors(DREI_GLEICHE)
        self.assertEqual(["1920x1080+1920+0", "1920x1080+3840+0"], [bildschirm.key(x, g[0]) for x in g[1:]])   # unterscheidbar
        self.assertNotEqual(bildschirm.key(g[1], g[0]), bildschirm.key(g[2], g[0]))

    def test_beschreibung(self):
        m = bildschirm.parse_monitors(ZWEI)
        self.assertEqual("Bildschirm 2 · 1920 × 1080 · rechts vom Hauptbildschirm", bildschirm.describe(m, m[1]))
        m = bildschirm.parse_monitors(LINKS_VOM_HAUPT)
        self.assertEqual("Bildschirm 2 · 1920 × 1080 · links vom Hauptbildschirm", bildschirm.describe(m, m[1]))
        self.assertEqual(["über dem Hauptbildschirm", "unter dem Hauptbildschirm"],
                         [bildschirm.POSITION_TEXT[bildschirm.OBEN], bildschirm.POSITION_TEXT[bildschirm.UNTEN]])

    def test_wahl_fehlender_bildschirm(self):
        m = bildschirm.parse_monitors(ZWEI)
        self.assertEqual((0, True), (bildschirm.choose(m, "")[0].index, bildschirm.choose(m, "")[1]))
        mon, gefunden = bildschirm.choose(m, "1920x1080+2560+0")
        self.assertEqual((1, True), (mon.index, gefunden))
        mon, gefunden = bildschirm.choose(m, "800x600+0+0")   # nicht da: der Hauptbildschirm, aber „gefunden“ ist falsch
        self.assertEqual((0, False), (mon.index, gefunden))
        self.assertEqual((None, True), bildschirm.choose([], ""))

    def test_monitors_ohne_xrandr_oder_sitzung(self):
        with mock.patch.dict(os.environ, {"DISPLAY": ""}):
            self.assertEqual([], bildschirm.monitors())
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(shutil, "which", return_value=None):
            self.assertEqual([], bildschirm.monitors())

        def run(cmd, **_kw):
            return subprocess.CompletedProcess(cmd, 0, stdout=ZWEI)
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(shutil, "which", return_value="/x"), \
                mock.patch.object(subprocess, "run", side_effect=run):
            self.assertEqual(2, len(bildschirm.monitors()))
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(shutil, "which", return_value="/x"), \
                mock.patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("xrandr", 3)):
            self.assertEqual([], bildschirm.monitors())


class Groesse(unittest.TestCase):
    def test_runden_und_normieren(self):
        self.assertEqual([4, 5, 7], [konfig.scaled(5, p) for p in (80, 100, 130)])   # 4 (genau), 5, 6,5 → 7
        self.assertEqual(5, konfig.scaled(5, 90))                                    # 4,5 → 5
        self.assertEqual(-5, konfig.scaled(-5, 90))                                  # Beträge: voffset 5 und −5 bleiben gleich
        self.assertEqual([85, 90, 70, 130, 100], [konfig.norm_scale(v) for v in (87, 88, 5, 500, None)])

    def test_config_liest_fehlende_und_falsche_groesse(self):
        cfg = konfig.config_from_dict({"widgets": [{"name": "a"}, {"name": "b", "scale": 87}, {"name": "c", "scale": "x"}]})
        self.assertEqual([100, 85, 100], [w.scale for w in cfg.widgets])
        self.assertEqual(("", 0), (cfg.screen, cfg.screenNr))
        cfg = konfig.config_from_dict({"screen": 5, "screenNr": "x"})
        self.assertEqual(("", 0), (cfg.screen, cfg.screenNr))

    def test_schrift_in_ganzen_pt(self):
        self.assertEqual(["10", "8", "13"], [conky.font_size(10, p) for p in (100, 80, 130)])
        self.assertEqual("1", conky.font_size(1, 70))   # nie 0
        self.assertEqual("6", conky.font_size(8, 70))

    def test_text_umrechnen(self):
        text = ("${goto 10}${font DejaVu Sans:size=9}Mo${font}${alignr}${voffset 3}${voffset -3}${execbar 16,3 echo 100}"
                "${hr 1}${font DejaVu Sans:bold:size=14}Titel${font}${image /a b/x.png -p 300,0 -s 40x40}${color1}")
        self.assertEqual(text, conky.scale_text(text, 100))
        self.assertEqual("${goto 8}${font DejaVu Sans:size=7}Mo${font}${alignr}${voffset 2}${voffset -2}${execbar 13,2 echo 100}"
                         "${hr 1}${font DejaVu Sans:bold:size=11}Titel${font}${image /a b/x.png -p 240,0 -s 32x32}${color1}",
                         conky.scale_text(text, 80))
        # ein Text mit „$${goto 5}“ ist kein Befehl (esc verdoppelt das Dollarzeichen)
        self.assertEqual("$${goto 5}${goto 8}", conky.scale_text("$${goto 5}${goto 10}", 80))

    def test_rahmen_waechst_mit(self):
        self.assertEqual((32, 34), conky.window_extra(100))
        self.assertEqual((24, 26), conky.window_extra(70))   # Innenrand 14 → 10, der Rahmen (4 und 6) bleibt
        self.assertEqual((40, 42), conky.window_extra(130))
        self.assertEqual(352, conky.outer_width(konfig.Widget("a")))
        self.assertEqual(256 + 26, conky.outer_width(konfig.Widget("a", scale=80)))

    def test_conky_datei(self):
        with sandbox():
            alt = conky.conky_text(konfig.Widget("a", height=300))
            self.assertIn("    border_inner_margin = 14,\n", alt)
            self.assertIn("font = 'DejaVu Sans:size=10',", alt)
            self.assertIn("    minimum_width = 320,\n    maximum_width = 320,\n    minimum_height = 266,\n", alt)
            self.assertNotIn("xinerama_head", alt)          # Hauptbildschirm: die Datei bleibt, wie sie war
            self.assertNotIn("--groesse", alt)
            klein = conky.conky_text(konfig.Widget("a", height=300, scale=80))
            self.assertIn("    border_inner_margin = 11,\n", klein)   # 14 × 0,8 = 11,2
            self.assertIn("font = 'DejaVu Sans:size=8',", klein)
            self.assertIn("    minimum_width = 256,\n    maximum_width = 256,\n    minimum_height = 212,\n", klein)   # 240 − (2 × 11 + 6)
            self.assertIn("--groesse 80", klein)
            zweiter = conky.conky_text(konfig.Widget("a"), head=1)
            self.assertIn("    xinerama_head = 1,", zweiter)
            self.assertEqual(conky.conky_text(konfig.Widget("a")), conky.conky_text(konfig.Widget("a"), head=0))

    def test_inhalt_umbruch_bleibt_gleich(self):
        """Mit 80 % ist alles kleiner, aber dieselben Zeilen mit demselben Text: nur Maße und Schrift ändern sich."""
        with sandbox():
            cfg = konfig.Config()
            for scale in (70, 80, 130):
                alt = conky.render(cfg, {}, "overview", "alle", konfig.now())
                neu = conky.render(cfg, {}, "overview", "alle", konfig.now(), scale=scale)
                nackt = lambda t: re.sub(r"\$\{[^}]*\}", "", t)   # noqa: E731
                self.assertEqual(nackt(alt), nackt(neu))
                self.assertEqual(len(alt.split("\n")), len(neu.split("\n")))
                self.assertNotEqual(alt, neu)

    def test_hoehe_folgt_der_groesse(self):
        with sandbox():
            cfg = konfig.Config()
            h = {s: widgets.widget_height(cfg, {}, konfig.Widget("a", widget="uebersicht", scale=s), konfig.now()) for s in (70, 100, 130)}
            self.assertLess(h[70], h[100])
            self.assertLess(h[100], h[130])
            self.assertEqual({70: konfig.scaled(300, 70), 100: 300, 130: konfig.scaled(300, 130)},
                             {s: widgets.widget_height(cfg, {}, konfig.Widget("a", height=300, scale=s), konfig.now())
                              for s in (70, 100, 130)})   # die feste Höhe ist ein Ausgangswert wie die Breite


class Anordnen(unittest.TestCase):
    """Anordnung auf einem gewählten Bildschirm, mit festen Ausgaben von xrandr und xprop."""

    def setUp(self):
        self.sb = sandbox()
        self.dir = self.sb.__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)
        self.xrandr = ZWEI
        self.env = mock.patch.dict(os.environ, {"DISPLAY": ":0", "WAYLAND_DISPLAY": ""})
        self.env.start()
        self.addCleanup(self.env.stop)

        def run(cmd, **_kw):
            return subprocess.CompletedProcess(cmd, 0, stdout={"xrandr": self.xrandr, "xprop": WORKAREA + "\n"}[cmd[0]])
        for p in (mock.patch.object(shutil, "which", return_value="/x"), mock.patch.object(subprocess, "run", side_effect=run),
                  mock.patch.object(widgets, "restart_widgets"), mock.patch.object(widgets, "can_start_conky", return_value=False)):
            p.start()
            self.addCleanup(p.stop)

    def widgets3(self, **cfg):
        c = konfig.Config(**cfg)
        c.widgets = [konfig.Widget(n, width=320, height=300) for n in ("a", "b", "c")]
        return c

    def test_gewaehlter_bildschirm_bekommt_die_widgets(self):
        cfg = self.widgets3(layout="zeile", layoutSide="links", screen="1920x1080+2560+0", screenNr=2)
        konfig.save_config(cfg)
        changed = widgets.arrange_files(cfg)
        self.assertEqual(3, len(changed))
        self.assertEqual([40, 416, 792], [w.gapX for w in cfg.widgets])
        self.assertEqual(widgets.EDGE_GAP + 32, cfg.widgets[0].gapY)   # die Leiste (y = 32) gilt auch dem zweiten, der ebenfalls bei 0 beginnt
        for w in cfg.widgets:
            self.assertIn("xinerama_head = 1,", w.file.read_text())
        self.assertEqual(("1920x1080+2560+0", 2), (konfig.load_config().screen, konfig.load_config().screenNr))

    def test_hauptbildschirm_ist_die_vorgabe(self):
        cfg = self.widgets3(layout="zeile", layoutSide="links")
        konfig.save_config(cfg)
        widgets.arrange_files(cfg)
        for w in cfg.widgets:
            self.assertNotIn("xinerama_head", w.file.read_text())
        self.assertEqual(32 + widgets.EDGE_GAP, cfg.widgets[0].gapY)   # Leiste des Hauptbildschirms

    def test_abgesteckt_und_wieder_angesteckt(self):
        cfg = self.widgets3(layout="spalte", layoutSide="rechts", screen="1920x1080+2560+0", screenNr=2)
        konfig.save_config(cfg)
        widgets.arrange_files(cfg)
        auf_zweitem = [(w.gapX, w.gapY) for w in cfg.widgets]
        self.assertTrue(all("xinerama_head = 1," in w.file.read_text() for w in cfg.widgets))
        self.xrandr = EIN_BILDSCHIRM   # Bildschirm abgesteckt: die Widgets kommen auf den Hauptbildschirm …
        changed = widgets.arrange_files(cfg, fresh=True)
        self.assertEqual(3, len(changed))
        self.assertTrue(all("xinerama_head" not in w.file.read_text() for w in cfg.widgets))
        self.assertEqual("1920x1080+2560+0", konfig.load_config().screen)   # … und die Einstellung bleibt
        self.assertEqual(0, len(widgets.arrange_files(cfg, fresh=True)))     # nichts mehr zu tun
        self.xrandr = ZWEI              # … und kommen zurück
        changed = widgets.arrange_files(cfg, fresh=True)
        self.assertEqual(3, len(changed))
        self.assertTrue(all("xinerama_head = 1," in w.file.read_text() for w in cfg.widgets))
        self.assertEqual(auf_zweitem, [(w.gapX, w.gapY) for w in cfg.widgets])

    def test_frei_laesst_die_plaetze_und_folgt_dem_bildschirm(self):
        cfg = widgets.load_config_with_widgets()
        a = widgets.add_widget(cfg, "uebersicht")
        b = widgets.add_widget(cfg, "stundenplan")
        plaetze = [(w.position, w.gapX, w.gapY) for w in (a, b)]
        cfg.screen, cfg.screenNr = "1920x1080+2560+0", 2
        widgets.save_and_reload(cfg)   # „frei“: kein Neuanordnen, nur der Bildschirm ändert sich
        self.assertEqual(plaetze, [(w.position, w.gapX, w.gapY) for w in (a, b)])
        self.assertTrue(all("xinerama_head = 1," in w.file.read_text() for w in (a, b)))
        self.xrandr = EIN_BILDSCHIRM    # abgesteckt: Hauptbildschirm, die Plätze bleiben
        widgets.save_and_reload(cfg)
        self.assertTrue(all("xinerama_head" not in w.file.read_text() for w in (a, b)))
        self.assertEqual(plaetze, [(w.position, w.gapX, w.gapY) for w in (a, b)])

    def test_neues_widget_auf_dem_gewaehlten_bildschirm(self):
        self.xrandr = LINKS_VOM_HAUPT
        cfg = konfig.Config(screen="1920x1080-1920+0", screenNr=2)
        konfig.save_config(cfg)
        w = widgets.add_widget(cfg, "tests", position="top_right")
        self.assertIn("xinerama_head = 1,", w.file.read_text())
        # die Leiste (y = 32) gilt für beide Bildschirme, die oben bei 0 beginnen
        self.assertEqual(widgets.EDGE_GAP + 32, w.gapY)

    def test_skalierung_des_bildschirms_wirkt_auf_rand_und_abstand(self):
        cfg = self.widgets3(layout="zeile", layoutSide="links")
        widgets.arrange(cfg, {"a": 300, "b": 300, "c": 300}, (2560, 1440), top=widgets.top_edge_for(
            bildschirm.Monitor(0, 2560, 1440, 0, 0, True, 150, 0)), percent=150)
        self.assertEqual([36 + 16, 36 + 16 + 352 + 36, 36 + 16 + 2 * (352 + 36)], [w.gapX for w in cfg.widgets])
        self.assertEqual(36 + 16, cfg.widgets[0].gapY)

    def test_spalte_bricht_am_sichtbaren_rand_um(self):
        """Der Umbruch richtet sich nach dem sichtbaren Rand (24 px), nicht nach gap_y (mit Versatz von Conky): 1920 × 1080,
        Leiste 32 px, drei Fenster 300, 300 und 345 hoch stehen in einer Spalte, wie im Kern unter Windows."""
        cfg = self.widgets3(layout="spalte", layoutSide="rechts")
        mon = bildschirm.Monitor(0, 1920, 1080, 0, 0, True, 100, 32)
        widgets.arrange(cfg, {"a": 300, "b": 300, "c": 345}, (1920, 1080), widgets.top_edge_for(mon))
        self.assertEqual([widgets.edge_gap()] * 3, [w.gapX for w in cfg.widgets])           # eine Spalte
        self.assertEqual([32 + 40, 32 + 40 + 324, 32 + 40 + 648], [w.gapY for w in cfg.widgets])
        widgets.arrange(cfg, {"a": 300, "b": 300, "c": 360}, (1920, 1080), widgets.top_edge_for(mon))
        self.assertEqual(widgets.edge_gap(), cfg.widgets[0].gapX)                              # 360: eine zweite Spalte
        self.assertEqual(widgets.edge_gap() + 352 + 24, cfg.widgets[2].gapX)

    def test_leiste_unten(self):
        self.assertEqual((0, 0, 48), widgets.side_insets("_NET_WORKAREA(CARDINAL) = 0, 0, 1920, 1032", MONITOR))
        self.assertEqual((64, 0, 0), widgets.side_insets("_NET_WORKAREA(CARDINAL) = 64, 0, 1856, 1080", MONITOR))
        self.assertEqual((0, 40, 0), widgets.side_insets("_NET_WORKAREA(CARDINAL) = 0, 0, 1880, 1080", MONITOR))
        self.assertEqual((0, 0, 0), widgets.side_insets(WORKAREA, MONITOR))   # der Bildschirm endet über der Arbeitsfläche
        self.assertEqual((0, 0, 0), widgets.side_insets("_NET_WORKAREA(CARDINAL) = 0, 0, 1920, 100", MONITOR))   # keine Leiste
        self.assertEqual((0, 0, 0), widgets.side_insets("", MONITOR))
        zweiter = bildschirm.Monitor(1, 1920, 1080, 1920, 0)       # nicht an der Kante der Arbeitsfläche: 0, nicht negativ
        self.assertEqual((0, 0, 0), widgets.side_insets("_NET_WORKAREA(CARDINAL) = 64, 0, 3776, 1080", zweiter))

    def test_fenster_gehoert_zu_einem_bildschirm(self):
        mons = bildschirm.parse_monitors(ZWEI)
        self.assertEqual(0, bildschirm.of_window(mons, 100, 100, 352, 300).index)
        self.assertEqual(1, bildschirm.of_window(mons, 2700, 100, 352, 300).index)
        self.assertEqual(0, bildschirm.of_window(mons, 9000, 100, 352, 300).index)   # auf keinem: Hauptbildschirm
        self.assertIsNone(bildschirm.of_window([], 0, 0, 10, 10))

    def test_groesse_aendern(self):
        cfg = widgets.load_config_with_widgets()
        a = widgets.add_widget(cfg, "uebersicht")
        b = widgets.add_widget(cfg, "stundenplan")
        self.assertEqual([40, 416], [a.gapX, b.gapX])
        widgets.update_widget(cfg, a, scale=80)
        self.assertEqual(80, konfig.load_config().widgets[0].scale)
        self.assertIn("--groesse 80", a.file.read_text())
        self.assertIn("minimum_width = 256,", a.file.read_text())
        self.assertEqual(40 + 256 + 28 + 24 > 0, True)
        widgets.update_widget(cfg, a, scale=87)   # auf den nächsten 5er gerundet
        self.assertEqual(85, a.scale)
        widgets.update_widget(cfg, a, scale=100)
        self.assertNotIn("--groesse", a.file.read_text())
        self.assertEqual(widgets.read_conkyrc("a", a.file).scale, 100)
        widgets.update_widget(cfg, a, scale=130)
        self.assertEqual(130, widgets.read_conkyrc("a", a.file).scale)   # aus der Datei wiederherstellbar

    def test_groesse_im_layout(self):
        """Die Fenster verschiedener Größe liegen im Layout dicht nebeneinander: Breite = Breite × Größe + Rahmen."""
        cfg = self.widgets3(layout="zeile", layoutSide="links")
        cfg.widgets[0].scale = 80
        widgets.arrange(cfg, {"a": 300, "b": 300, "c": 300})
        self.assertEqual([40, 40 + 256 + 26 + 24, 40 + 256 + 26 + 24 + 352 + 24], [w.gapX for w in cfg.widgets])

    def test_groesse_wird_geloescht_wenn_sie_sich_aendert(self):
        cfg = widgets.load_config_with_widgets()
        a = widgets.add_widget(cfg, "uebersicht")
        konfig.write_private(konfig.pfade.cache_dir / widgets.HEIGHTS_FILE_NAME, '{"uebersicht": {"korrektur": 40, "geschaetzt": 99}}')
        widgets.update_widget(cfg, a, scale=90)
        self.assertEqual({}, widgets.height_corrections())
        datei = konfig.pfade.cache_dir / widgets.HEIGHTS_FILE_NAME
        self.assertEqual(0o600, stat.S_IMODE(datei.stat().st_mode))     # SI-6: auch die neu geschriebene Datei bleibt privat
        self.assertEqual(0o700, stat.S_IMODE(datei.parent.stat().st_mode))

    def test_texte(self):
        self.assertEqual("85 %", texte.einst_groesse_prozent(85))
        self.assertEqual("Bildschirm 3 (nicht angeschlossen)", texte.einst_bildschirm_fehlt(3))


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(ui.Gtk, "GTK 4 und libadwaita fehlen")
class Auswahl(unittest.TestCase):
    """Die Auswahl „Bildschirm“ im Einstellungsfenster (ohne Fenster: screen_choices braucht nur die Einstellung)."""

    def choices(self, xrandr, screen="", nr=0):
        cfg = konfig.Config(screen=screen, screenNr=nr)
        with mock.patch.object(bildschirm, "monitors", return_value=bildschirm.parse_monitors(xrandr)):
            return ui.MainWindow.screen_choices(mock.Mock(cfg=cfg))

    def test_haupt_und_weitere(self):
        choices, fehlt = self.choices(ZWEI)
        self.assertFalse(fehlt)
        self.assertEqual([("", 0, "Hauptbildschirm"),
                          ("1920x1080+2560+0", 2, "Bildschirm 2 · 1920 × 1080 · rechts vom Hauptbildschirm")], choices)

    def test_fehlender_bleibt_stehen(self):
        choices, fehlt = self.choices(EIN_BILDSCHIRM, "1920x1080+2560+0", 2)
        self.assertTrue(fehlt)
        self.assertEqual([("", 0, "Hauptbildschirm"), ("1920x1080+2560+0", 2, "Bildschirm 2 (nicht angeschlossen)")], choices)

    def test_gespeicherter_da(self):
        _, fehlt = self.choices(ZWEI, "1920x1080+2560+0", 2)
        self.assertFalse(fehlt)
