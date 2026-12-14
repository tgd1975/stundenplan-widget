"""linux/widgets.py: Widget-Dateien, Anordnung, Höhe, Neustart, Update.
Start: python3 -m unittest linux/test_widgets.py
"""
import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
import sys
import unittest
from pathlib import Path
from unittest import mock

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (OLD_CONKYRC, SERVER, sandbox)  # noqa: E402
import conky  # noqa: E402
import konfig  # noqa: E402
import stundenplan  # noqa: E402
import untis as u  # noqa: E402
import widgets  # noqa: E402


REAL_CONKY = shutil.which("conky")   # vor sandbox(), die PATH ersetzt


def lange_conkyrc(w: konfig.Widget) -> str:
    """Conky-Datei, wie sie bis 2.x entstand: alle Optionen im Befehl, keine Kommentarzeile dazu."""
    import shlex
    out = konfig.output_file(w.name)
    kurz = f" conky --name {w.name} --anzeige}}"
    lang = f" conky {conky.widget_options(w)} --name {w.name} --datei {shlex.quote(str(out))}}}"
    text = conky.conky_text(w).replace(conky.OPTIONS_COMMENT.format(options=conky.widget_options(w)), "")
    assert kurz in text
    return text.replace(kurz, lang)


def alte_conkyrc(w: konfig.Widget, kind: str) -> str:
    """Wie lange_conkyrc, dazu noch älter: das Kind in den Kommentaren am Anfang und als -k im Befehl."""
    import shlex
    k = shlex.quote(kind)
    lines = lange_conkyrc(w).split("\n")
    lines[0] += f" ({kind})"
    lines[1] = lines[1].replace(" --position", f" -k {k} --position", 1)
    return re.sub(r"(conky -w \S+)", lambda m: f"{m.group(1)} -k {k}", "\n".join(lines), count=1)


WORKAREA = "_NET_WORKAREA(CARDINAL) = 0, 32, 4480, 1408, 0, 32, 4480, 1408"   # GNOME, Leiste 32 px


class Jahreszeitwechsel(unittest.TestCase):
    """Eine neue Jahreszeit startet ein freies Widget neu."""

    def test_new_season_restarts_free_widget(self):   # Conky liest Farben nur beim Start
        w = konfig.Widget("uebersicht")
        cfg = konfig.Config(theme="saisonal", layout="frei", widgets=[w])
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(konfig, "load_config", return_value=cfg), \
                mock.patch.object(konfig, "pfade", konfig.pfade.mit(data_dir=Path(tmp))), mock.patch.object(konfig, "pfade", konfig.pfade.mit(autostart_dir=Path(tmp))), \
                mock.patch.object(widgets, "restart_widgets") as restart:
            with mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": "2027-02-28 23:00"}):
                widgets.write_widget(w)
                widgets.recolor_widget(cfg, w.name)
                restart.assert_not_called()
            with mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": "2027-03-01 07:00"}):
                widgets.recolor_widget(cfg, w.name)
                restart.assert_called_once_with([w.file])
                self.assertIn("own_window_colour = '132818'", w.file.read_text("utf-8"))


class Widgets(unittest.TestCase):
    """Mehrere Widgets: freier Platz statt übereinander, Übernahme alter Dateien, Neuladen nach dem Speichern."""

    def setUp(self):
        self.sb = sandbox()
        self.dir = self.sb.__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)
        self.env = mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""})   # kein echtes Conky
        self.env.start()
        self.addCleanup(self.env.stop)

    def fake_conky(self, files):
        """Laufende „Conkys“ für diese Dateien: melden Start (.bereit) und Ende (.ende); ein neu gestartetes
        hinterlässt .neu (conky -c DATEI). Gibt eine Funktion zum Warten auf eine Datei zurück."""
        bin_dir = Path(os.environ["PATH"].split(os.pathsep)[0])
        (bin_dir / "conky").write_text(f"#!{sys.executable}\nimport sys, time\n"
                                       "open(sys.argv[2] + '.neu', 'w').write(str(time.time()))\n")
        (bin_dir / "conky").chmod(0o755)
        code = ("import signal, sys, time\n"
                "signal.signal(signal.SIGTERM, lambda *a: (open(sys.argv[1] + '.ende', 'w').write(str(time.time())),"
                " sys.exit(0)))\n"
                "open(sys.argv[1] + '.bereit', 'w').close()\n"
                "time.sleep(10)\n")
        procs = [subprocess.Popen(["conky", "-c", code, str(f)], executable=sys.executable) for f in files]

        def stop():
            for pr in procs:
                pr.kill()
                pr.wait()
        self.addCleanup(stop)

        def wait_for(path):
            for _ in range(100):
                if Path(path).exists():
                    return True
                time.sleep(0.05)
            return False
        self.assertTrue(all(wait_for(f"{f}.bereit") for f in files))
        return wait_for

    def test_free_place_next_to_each_other(self):
        cfg = konfig.Config()
        a = widgets.add_widget(cfg, "uebersicht")
        b = widgets.add_widget(cfg, "stundenplan")
        c = widgets.add_widget(cfg, "tests", position="bottom_right")
        d = widgets.add_widget(cfg, "hausuebungen", position="top_left")
        self.assertEqual([40, 416, 792, 40], [a.gapX, b.gapX, c.gapX, d.gapX])
        self.assertIn("gap_x = 416,", b.file.read_text())
        self.assertTrue((konfig.pfade.autostart_dir / "stundenplan-widget-stundenplan.desktop").exists())
        self.assertEqual(["uebersicht", "stundenplan", "tests", "hausuebungen"],
                         [w.name for w in konfig.load_config().widgets])

    def test_change_corner_and_remove(self):
        cfg = konfig.Config()
        a = widgets.add_widget(cfg, "uebersicht")
        b = widgets.add_widget(cfg, "stundenplan", position="top_left")
        widgets.update_widget(cfg, b, position="bottom_right")
        self.assertEqual(416, b.gapX)                   # rechts ist der erste Platz belegt
        self.assertIn("alignment = 'bottom_right'", b.file.read_text())
        widgets.remove_widget(cfg, a)
        self.assertFalse(a.file.exists())
        self.assertEqual(["stundenplan"], [w.name for w in konfig.load_config().widgets])
        c = widgets.add_widget(cfg, "tests")
        self.assertEqual(40, c.gapX)                    # frei gewordener Platz wird wieder genutzt

    def test_adopt_old_files(self):
        """bis 2.0.0-beta: stundenplan.conkyrc aus install.sh und add-widget-Dateien, alle auf derselben Stelle."""
        konfig.widgets_dir().mkdir(parents=True)
        konfig.legacy_widget_file().write_text(OLD_CONKYRC)
        (konfig.widgets_dir() / "uebersicht.conkyrc").write_text(
            alte_conkyrc(konfig.Widget("uebersicht", kind="Mia Muster"), "Mia Muster"))
        konfig.pfade.autostart_dir.mkdir(parents=True)
        (konfig.pfade.autostart_dir / "stundenplan-widget.desktop").write_text("[Desktop Entry]\n")
        widgets.save_and_reload(konfig.Config())
        cfg = widgets.load_config_with_widgets()
        self.assertEqual([("stundenplan", "stundenplan", "alle", 40), ("uebersicht", "uebersicht", "Mia Muster", 416)],
                         [(w.name, w.widget, w.kind, w.gapX) for w in cfg.widgets])
        self.assertFalse(konfig.legacy_widget_file().exists())
        self.assertFalse((konfig.pfade.autostart_dir / "stundenplan-widget.desktop").exists())
        self.assertIn("gap_x = 416,", (konfig.widgets_dir() / "uebersicht.conkyrc").read_text())
        self.assertEqual(2, len(konfig.load_config().widgets))   # gespeichert, beim nächsten Mal nichts mehr zu tun

    def test_layouts(self):
        """Zeile, Spalte, Block: 24 px sichtbarer Abstand; Fenster = Inhalt + 32 px breit."""
        cfg = konfig.Config()
        ws = [konfig.Widget(n, width=320) for n in ("a", "b", "c")]
        cfg.widgets = ws
        h = {"a": 300, "b": 500, "c": 200}
        cfg.layout, cfg.layoutSide = "zeile", "rechts"
        widgets.arrange(cfg, h)
        self.assertEqual([("top_right", 40, 70), ("top_right", 416, 70), ("top_right", 792, 70)],
                         [(w.position, w.gapX, w.gapY) for w in ws])
        cfg.layout, cfg.layoutSide = "spalte", "links"
        widgets.arrange(cfg, h)
        self.assertEqual([("top_left", 40, 70), ("top_left", 40, 394), ("top_left", 40, 918)],
                         [(w.position, w.gapX, w.gapY) for w in ws])
        cfg.layout, cfg.layoutSide, cfg.layoutColumns = "block", "rechts", 2
        widgets.arrange(cfg, h)            # Zeile 1: a, b (höher: 500); Zeile 2: c
        self.assertEqual([(40, 70), (416, 70), (40, 594)], [(w.gapX, w.gapY) for w in ws])
        cfg.layout, cfg.layoutSide = "zeile", "mitte"
        widgets.arrange(cfg, h)            # Gesamtbreite 3 × 352 + 2 × 24 = 1104, Mitte bei 552
        self.assertEqual([376, 0, -376], [w.gapX for w in ws])   # positiv = nach links (Conky)
        cfg.layout, cfg.layoutSide = "spalte", "rechts"
        widgets.arrange(cfg, h, screen=(2560, 1000))   # c passt nicht mehr darunter: zweite Spalte
        self.assertEqual([(40, 70), (40, 394), (416, 70)], [(w.gapX, w.gapY) for w in ws])
        cfg.layout = "zeile"
        widgets.arrange(cfg, h, screen=(900, 1440))    # nur zwei passen nebeneinander
        self.assertEqual([(40, 70), (416, 70), (40, 594)], [(w.gapX, w.gapY) for w in ws])

    def test_layout_applies_and_follows_content(self):
        cfg = konfig.Config()
        a = widgets.add_widget(cfg, "uebersicht")
        b = widgets.add_widget(cfg, "tests", height=300)
        widgets.set_layout(cfg, "spalte", "rechts")
        ha = widgets.widget_height(cfg, {}, a, konfig.now())
        self.assertEqual(70 + ha + 24, b.gapY)
        self.assertIn(f"gap_y = {70 + ha + 24},", b.file.read_text())
        self.assertIn(f"minimum_height = {300 - conky.WINDOW_EXTRA_H},", b.file.read_text())   # RFB-21: Höhe minus Rand und Rahmen
        self.assertIn("--height 300", b.file.read_text())
        self.assertEqual(0, widgets.apply_layout(cfg))                          # unverändert: nichts neu schreiben
        gesehen = [(w.position, w.gapX, w.gapY) for w in cfg.widgets]
        dateien = [w.file.read_text() for w in cfg.widgets]
        with mock.patch.object(widgets, "restart_widgets") as neustart:
            self.assertEqual(0, widgets.set_layout(cfg, "frei"))
        neustart.assert_not_called()                                       # „frei“ lässt alles, wie es ist
        self.assertEqual(gesehen, [(w.position, w.gapX, w.gapY) for w in cfg.widgets])
        self.assertEqual(dateien, [w.file.read_text() for w in cfg.widgets])
        self.assertEqual(gesehen, [(w.position, w.gapX, w.gapY) for w in widgets.load_config_with_widgets().widgets])
        self.assertEqual("Frei (bleibt stehen)", widgets.LAYOUTS["frei"])

    def test_block_wraps_like_row(self):
        """Ein Block mit mehr Spalten, als in die Breite des Bildschirms passen, bricht um (wie die Zeile)."""
        cfg = konfig.Config(layout="block", layoutSide="rechts", layoutColumns=4)
        ws = cfg.widgets = [konfig.Widget(n, width=320) for n in ("a", "b", "c", "d", "e")]
        h = {w.name: 200 for w in ws}
        widgets.arrange(cfg, h, screen=(1200, 1440))   # (1200 − 48 + 24) # (352 + 24) = 3 Spalten
        self.assertEqual([(40, 70), (416, 70), (792, 70), (40, 294), (416, 294)], [(w.gapX, w.gapY) for w in ws])
        widgets.arrange(cfg, h, screen=(3000, 1440))   # alle vier nebeneinander
        self.assertEqual([(40, 70), (416, 70), (792, 70), (1168, 70), (40, 294)], [(w.gapX, w.gapY) for w in ws])
        widgets.arrange(cfg, h)                         # Bildschirm unbekannt: nicht kürzen
        self.assertEqual(1168, ws[3].gapX)

    def test_top_edge_follows_panel(self):
        """Conky rechnet gap_y vom Bildschirm: oben bleibt die Leiste des Desktops frei. Sichtbarer Rand 24 px."""
        self.assertEqual((24, 24), (widgets.RAND, widgets.SLOT_GAP))
        self.assertEqual(24, widgets.EDGE_GAP - widgets.CONKY_VERSATZ)               # gap 40 = 24 px Rand: Conky setzt 16 px weiter außen
        cfg = konfig.Config(layout="spalte", layoutSide="rechts")
        ws = cfg.widgets = [konfig.Widget(n, width=320) for n in ("a", "b")]
        widgets.arrange(cfg, {"a": 300, "b": 200}, top=56)
        self.assertEqual([56, 380], [w.gapY for w in ws])
        self.assertEqual("_NET_WORKAREA(CARDINAL) = 0, 32, 4480, 1408, 0, 32, 4480, 1408", WORKAREA)
        self.assertEqual(32, widgets.panel_height(WORKAREA, 0))
        self.assertEqual(0, widgets.panel_height(WORKAREA, 32))                 # Bildschirm beginnt erst dort: keine Leiste
        self.assertIsNone(widgets.panel_height(WORKAREA, 240))                  # Arbeitsfläche beginnt über dem Bildschirm
        self.assertIsNone(widgets.panel_height(WORKAREA.replace("32", "400"), 0))   # keine Leiste, sondern etwas anderes
        self.assertIsNone(widgets.panel_height("_NET_WORKAREA:  no such atom on any window.", 0))
        self.assertIsNone(widgets.panel_height("", 0))

        def run(cmd, **_kw):
            out = {"xrandr": "Monitors: 1\n 0: +*DP-3 2560/600x1440/340+0+0  DP-3\n", "xprop": WORKAREA + "\n"}
            return subprocess.CompletedProcess(cmd, 0, stdout=out[cmd[0]])
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(shutil, "which", return_value="/x"), \
                mock.patch.object(subprocess, "run", side_effect=run):
            self.assertEqual((2560, 1440, 0, 0), widgets.primary_monitor())
            self.assertEqual((2560, 1440), widgets.screen_size())
            self.assertEqual(32 + 24 + widgets.CONKY_VERSATZ, widgets.top_edge())    # Leiste + 24 px sichtbar (+ Versatz von Conky)
            self.assertEqual(widgets.EDGE_GAP + 32, widgets.default_gap_y("top_right"))
            self.assertEqual(widgets.EDGE_GAP, widgets.default_gap_y("bottom_left"))
        with mock.patch.dict(os.environ, {"DISPLAY": ""}):
            self.assertEqual(widgets.EDGE_TOP, widgets.top_edge())                   # 70

    def test_fixed_height_cuts_whole_entries(self):
        o = conky.Out("DejaVu Sans", 320, max_height=150)
        o.header("Tests", "Mo")
        for i in range(10):
            o.item("", "Mo", f"Fach {i}", "", f"Text {i}")
        o.add("${alignr}Stand 10:00")
        text = o.text()
        self.assertLessEqual(conky.text_height(text.split("\n")), 150)
        self.assertIn("weitere", text)
        n = int(text.split("+ ")[1].split()[0])
        self.assertEqual(10, n + sum(f"Fach {i}" in text for i in range(10)))   # nur ganze Einträge
        self.assertTrue(text.rstrip().endswith("Stand 10:00"))

    def test_upgrade_moves_overlapping_widgets_apart(self):
        cfg = konfig.Config(widgets=[konfig.Widget("a", gapX=40), konfig.Widget("b", gapX=380), konfig.Widget("c", gapX=720)])
        konfig.save_config(cfg)
        stundenplan.main(["upgrade"])
        self.assertEqual([40, 416, 792], [w.gapX for w in konfig.load_config().widgets])
        self.assertIn("gap_x = 792,", (konfig.widgets_dir() / "c.conkyrc").read_text())

    def test_widget_files_name_no_child(self):
        """RFB-12 (SI-6): Dateiname, Conky-Datei und Befehlszeile tragen nur die Kennung des Widgets; welches Kind es
        zeigt, steht in config.json und wird dort unter dem Namen des Widgets gelesen."""
        import shlex
        cfg = konfig.Config()
        w = widgets.add_widget(cfg, "tests", kind="D'Ang; rm -rf ~")
        self.assertEqual("tests", w.name)
        self.assertRegex(w.name, r"^[a-z0-9_-]+$")      # steht in Dateiname und Autostart-Zeile
        w2 = widgets.add_widget(cfg, "tests", kind="Mia")
        self.assertEqual("tests-2", w2.name)
        for x in (w, w2):
            text = x.file.read_text()
            for kind in ("D'Ang", "Mia", "rm -rf"):
                self.assertNotIn(kind, text)
                self.assertNotIn(kind, x.file.name)
            self.assertNotIn(" -k ", text)
            self.assertNotIn(x.kind, konfig.autostart_file(x.name).read_text())
            line = next(ln for ln in text.splitlines() if ln.startswith("${texeci "))
            args = shlex.split(line[line.index("python3"):line.index("}${catp ")])
            self.assertNotIn("-k", args)
            self.assertEqual(x.name, args[args.index("--name") + 1])
        self.assertEqual(["D'Ang; rm -rf ~", "Mia"], [x.kind for x in konfig.load_config().widgets])
        self.assertEqual("alle", widgets.read_conkyrc(w.name, w.file).kind)

    def test_conky_takes_the_child_from_the_settings(self):
        """Ohne -k nimmt `conky` das Kind des Widgets --name aus config.json."""
        with sandbox():
            cfg = konfig.Config(accounts=[konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")])
            w = widgets.add_widget(cfg, "tests", kind="Mia")
            seen = []
            with mock.patch.object(conky, "render", side_effect=lambda *a, **k: seen.append(a[3]) or ""):
                stundenplan.main(["conky", "-w", "tests", "--name", w.name])
                stundenplan.main(["conky", "-w", "tests", "--name", "fremd"])
                stundenplan.main(["conky", "-w", "tests", "-k", "Max", "--name", w.name])
            self.assertEqual(["Mia", "alle", "Max"], seen)

    def test_saving_draws_new_content_without_restart(self):
        """Namen, Design, frische Daten: das Widget liest seinen Inhalt aus einer Datei (catp) – kein Neustart, kein
        leeres Fenster."""
        cfg = konfig.Config()
        mine = widgets.add_widget(cfg, "uebersicht")
        text = mine.file.read_text()
        out = konfig.output_file(mine.name)
        self.assertIn(f"${{catp {out}}}", text)
        self.assertIn("update_interval = 2,", text)
        wait_for = self.fake_conky([mine.file])
        cfg.shortNames = True
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(widgets, "systemd_user", return_value=False):
            widgets.save_and_reload(cfg)
        self.assertIn("Noch nicht eingerichtet", out.read_text())   # Inhalt geschrieben …
        self.assertFalse(wait_for(f"{mine.file}.ende"))             # … und das Widget läuft weiter
        self.assertFalse(Path(f"{mine.file}.neu").exists())

    def test_new_colors_restart_seamlessly(self):
        """Hintergrund und Position liest Conky nur beim Start: erst steht das neue Fenster, dann geht das alte –
        und nur dieses Widget, fremde Conkys bleiben unberührt."""
        cfg = konfig.Config()
        mine = widgets.add_widget(cfg, "uebersicht")
        other = self.dir / "fremd.conkyrc"
        other.write_text("")
        wait_for = self.fake_conky([mine.file, other])
        mine.theme = "hell"
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(widgets, "systemd_user", return_value=False):
            widgets.save_and_reload(cfg)
        self.assertTrue(wait_for(f"{mine.file}.neu"))        # neuer gestartet: conky -c DATEI
        self.assertTrue(wait_for(f"{mine.file}.ende"))       # alter Prozess beendet …
        self.assertLess(float(Path(f"{mine.file}.neu").read_text()), float(Path(f"{mine.file}.ende").read_text()))
        self.assertFalse(Path(f"{other}.ende").exists())     # … aber erst danach; der fremde läuft

    @unittest.skipUnless(REAL_CONKY, "ohne Conky")
    def test_long_content_fits_the_buffer(self):
        """catp schneidet ab, was nicht in text_buffer_size passt: der Puffer reicht für ein langes Widget."""
        out = self.dir / "lang.txt"
        lines = [f"${{color1}}Zeile {i}${{font DejaVu Sans:size=9}} {'x' * 120}${{font}}${{color}}" for i in range(150)]
        out.write_text("\n".join(lines + ["ENDE"]))
        buf = conky.template_lines("text_buffer_size", "max_user_text")
        rc = self.dir / "lang.conkyrc"
        rc.write_text("conky.config = { out_to_x = false, out_to_console = true, total_run_times = 1,\n"
                      f"{buf}}}\nconky.text = [[\n${{catp {out}}}\n]]\n")
        self.assertGreater(out.stat().st_size, 16000)
        r = subprocess.run([REAL_CONKY, "-c", str(rc)], capture_output=True, text=True, timeout=30)
        self.assertIn("ENDE", r.stdout)

    def test_upgrade_restarts_widget_that_crashed_on_reload(self):
        """Ein Update ändert die Dateien laufender Widgets; stürzt ein Conky dabei ab, startet es trotzdem wieder."""
        cfg = konfig.Config()
        w = widgets.add_widget(cfg, "uebersicht")
        alive = {w.file: [4711]}
        started = []

        def launch(f):
            started.append(f)
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), \
                mock.patch.object(widgets, "conky_pids", side_effect=lambda fs: alive.pop(fs[0], [])), \
                mock.patch.object(widgets, "launch_conky", side_effect=launch), mock.patch.object(widgets, "SWAP_OVERLAP", 0), \
                mock.patch.object(widgets, "can_start_conky", return_value=True), \
                mock.patch.object(widgets, "restart_widgets", wraps=widgets.restart_widgets) as restart:
            stundenplan.main(["upgrade"])
            restart.assert_called_once()
            self.assertEqual([w.file], restart.call_args.kwargs["ensure"])
            for t in __import__("threading").enumerate():
                if t.name == "widgets-tauschen":
                    t.join()
        self.assertEqual([w.file], started)   # lief vorher, lief beim Neustart nicht mehr: gestartet

    def test_upgrade_reads_content_from_file(self):
        """Alte Dateien (execpi) lesen nach dem Update ihren Inhalt aus der Datei; eigene Zeilen bleiben."""
        cfg = konfig.Config()
        w = widgets.add_widget(cfg, "tests", kind="Max")
        new = w.file.read_text()
        old = alte_conkyrc(w, "Max")
        old = old.replace(next(ln for ln in old.splitlines(keepends=True) if "update_interval" in ln), conky.OLD_UPDATE)
        old = old.replace(conky.template_lines("text_buffer_size", "max_user_text"), conky.OLD_BUFFER)
        old = old.replace(conky.template_lines("disable_auto_reload"), "")   # Conky lud selbst neu und stürzte ab
        line = next(ln for ln in old.splitlines() if ln.startswith("${texeci "))
        old = old.replace(line, "${execpi 60 " + line[len("${texeci 60 "):line.index(" --datei ")] + "}")
        w.file.write_text(old)
        self.assertEqual(widgets.read_conkyrc(w.name, w.file).kind, "Max")
        self.assertFalse(widgets.render_widget_file(w.file))      # alt: neuer Inhalt nur mit Neustart
        self.assertTrue(conky.adopt_kind_free(w.file))          # das Kind steht danach nur noch in config.json
        self.assertTrue(conky.adopt_text_line(w.file))
        self.assertTrue(conky.adopt_buffer(w.file))
        self.assertTrue(conky.adopt_auto_reload(w.file))
        self.assertFalse(conky.adopt_interval(w.file, conky.refresh_interval(w)))   # ein bestimmtes Kind: wechselt nie, bleibt bei 60 s
        self.assertTrue(conky.adopt_short_command(w.file, w))
        self.assertEqual(new, w.file.read_text())
        self.assertFalse(conky.adopt_short_command(w.file, w))
        self.assertFalse(conky.adopt_buffer(w.file))
        self.assertFalse(conky.adopt_auto_reload(w.file))
        self.assertTrue(widgets.render_widget_file(w.file))
        self.assertTrue(konfig.output_file(w.name).exists())
        w.file.write_text(old.replace("execpi 60", "execpi 30"))   # von Hand geändert: bleibt
        self.assertFalse(conky.adopt_text_line(w.file))

    def test_upgrade_adjusts_interval_and_minimum_height(self):
        """RFB-19 und RFB-21: das Update bringt Dateien älterer Versionen auf Takt 20 s und die richtige Mindesthöhe."""
        with sandbox(), mock.patch.object(widgets, "restart_widgets"):
            cfg = konfig.Config()
            w = widgets.add_widget(cfg, "tests", height=300)
            frei = widgets.add_widget(cfg, "uebersicht")     # zeigt alles zusammen: wechselt nie, bleibt bei 60 s
            neu, neu_frei = w.file.read_text(), frei.file.read_text()
            alt = neu.replace("texeci 20 ", "texeci 60 ").replace(f"minimum_height = {300 - conky.WINDOW_EXTRA_H},",
                                                                  f"minimum_height = {300 - conky.WINDOW_EXTRA_W},")
            self.assertNotEqual(neu, alt)
            w.file.write_text(alt)
            stundenplan.main(["upgrade"])
            self.assertEqual(neu, w.file.read_text())
            self.assertEqual(neu_frei, frei.file.read_text())
            self.assertIn("texeci 60 ", frei.file.read_text())

    def test_desktop_shown_keeps_widgets(self):
        """„Desktop anzeigen“ (Super+D) minimiert normale Fenster: Widgets sind Docks unter allen Fenstern. Ein Update
        übernimmt das in alte Dateien, ein von Hand gesetzter Typ bleibt."""
        cfg = konfig.Config()
        w = widgets.add_widget(cfg, "uebersicht")
        text = w.file.read_text()
        self.assertIn("own_window_type = 'dock'", text)
        self.assertIn("below", text)
        w.file.write_text(text.replace(next(ln for ln in text.splitlines(keepends=True) if "own_window_type" in ln),
                                       conky.OLD_WINDOW_TYPE))
        self.assertTrue(conky.adopt_window_type(w.file))
        self.assertEqual(text, w.file.read_text())
        w.file.write_text(text.replace("'dock'", "'desktop'"))
        self.assertFalse(conky.adopt_window_type(w.file))
        self.assertIn("own_window_type = 'desktop'", w.file.read_text())

    def test_widget_gets_own_systemd_unit(self):
        """Ein Widget gehört nicht zum Programm, das es startet (Einstellungsfenster, Terminal): mit systemd startet
        Conky in einer eigenen Einheit, ohne systemd wie bisher direkt."""
        f = self.dir / "uebersicht.conkyrc"
        with mock.patch.object(widgets, "systemd_user", return_value=True):
            cmd = widgets.conky_command(f)
        self.assertEqual(["systemd-run", "--user", "--scope"], cmd[:3])
        self.assertEqual(["conky", "-c", str(f)], cmd[-3:])
        with mock.patch.object(widgets, "systemd_user", return_value=False):
            self.assertEqual(["conky", "-c", str(f)], widgets.conky_command(f))


class Befehl(unittest.TestCase):
    """Der Befehl in ${texeci …}: Conky schneidet ab, was über COMMAND_MAX hinausgeht, das Widget zeigte dann nichts Neues.
    Darum steht dort nur der Name des Widgets, alles andere liest das Skript aus den Einstellungen."""

    ALLES = dict(widget="sammel", theme="hell", height=1200, width=1200, rotate=3600, compact=True, overdue=True,
                 sections=["timetable", "homework", "exams", "classreg", "absences"],
                 font="Noto Sans Mono CJK SC Condensed ExtraLight", hideExcused=14, hideRead=14)

    def setUp(self):
        self.sb = sandbox()
        self.dir = self.sb.__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)
        self.env = mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""})   # kein echtes Conky
        self.env.start()
        self.addCleanup(self.env.stop)

    @staticmethod
    def befehl(text: str) -> str:
        return re.search(r"^\$\{texeci \d+ (.*?)\}\$\{catp ", text, re.M).group(1)

    def test_befehl_bleibt_unter_der_grenze(self):
        """Auch mit allen Optionen, langem Schriftnamen, langem Benutzernamen (32 Zeichen, mit Umlauten) und jeder Art."""
        home = Path("/home") / "max-müller-".ljust(32, "ü")
        self.assertEqual(32, len(home.name))
        skript = str(home / ".local/share/stundenplan-widget/stundenplan.py")
        with mock.patch.object(konfig, "pfade", konfig.Pfade.aus_umgebung({}, home)), \
                mock.patch.object(konfig, "SKRIPT", skript), mock.patch.object(konfig, "load_config", return_value=konfig.Config()):
            for b in konfig.BEREICHE:
                with self.subTest(b.name):
                    w = konfig.Widget("klassenbucheintraege-12", **{**self.ALLES, "widget": b.name})
                    befehl = self.befehl(conky.conky_text(w))
                    self.assertLessEqual(len(befehl.encode()), conky.COMMAND_MAX, befehl)
            w = konfig.Widget("sammel", **self.ALLES)
            self.assertGreater(len(self.befehl(lange_conkyrc(w)).encode()), conky.COMMAND_MAX)   # so wie bisher: zu lang

    @unittest.skipUnless(REAL_CONKY, "ohne Conky")
    def test_echtes_conky_uebergibt_den_befehl_ganz(self):
        """COMMAND_MAX stimmt für das installierte Conky: ein Befehl genau dieser Länge kommt vollständig an."""
        w = konfig.Widget("w", widget="tests")
        mit_leerem_pfad = f"python3 '' conky --name {w.name} --anzeige"
        ordner = self.dir / "lang"
        ordner.mkdir()
        fuellung = conky.COMMAND_MAX - len(mit_leerem_pfad) - len(f"{ordner}/.py".encode())
        self.assertGreater(fuellung, 0)
        skript = ordner / ("s" * fuellung + ".py")
        angekommen = self.dir / "argumente.txt"
        skript.write_text(f"import sys\nopen({str(angekommen)!r}, 'w').write(' '.join(sys.argv[1:]))\n")
        with mock.patch.object(konfig, "SKRIPT", str(skript)):
            text = conky.conky_text(w)
        self.assertEqual(conky.COMMAND_MAX, len(self.befehl(text).encode()))
        # ohne Fenster: in die Konsole, nach ein paar Durchläufen Ende
        text = text.replace("}\nconky.text", "    out_to_x = false, out_to_wayland = false, out_to_console = true,\n"
                                             "    total_run_times = 6, update_interval = 0.5,\n}\nconky.text")
        rc = self.dir / "w.conkyrc"
        rc.write_text(text)
        subprocess.run([REAL_CONKY, "-c", str(rc)], capture_output=True, timeout=30,
                       env={"PATH": f"{Path(sys.executable).parent}:/usr/bin:/bin", "HOME": str(self.dir)})
        self.assertEqual("conky --name w --anzeige", angekommen.read_text())

    def test_inhalt_kommt_aus_den_einstellungen(self):
        cfg = konfig.Config()
        w = widgets.add_widget(cfg, "sammel", kind="Mia", **{k: v for k, v in self.ALLES.items() if k != "widget"})
        with mock.patch.object(conky, "render", return_value="Inhalt") as render:
            self.assertTrue(widgets.render_widget_file(w.file))
        _, _, widget, kind, _, font, width, rotate, _ = render.call_args.args
        self.assertEqual(("all", "Mia", w.font, 1200, 3600), (widget, kind, font, width, rotate))
        self.assertEqual(dict(dark=False, height=1200, sections=w.sections, one_line=True, overdue=True,
                              hide_excused=14, hide_read=14, scale=100), render.call_args.kwargs)
        self.assertEqual("Inhalt", konfig.output_file(w.name).read_text())
        # eine von Hand in den Befehl geschriebene Option geht vor
        w.file.write_text(w.file.read_text().replace(" --anzeige}", " --width 500 -w tests --anzeige}"))
        with mock.patch.object(conky, "render", return_value="") as render:
            self.assertTrue(widgets.render_widget_file(w.file))
        self.assertEqual(("exams", 500), (render.call_args.args[2], render.call_args.args[6]))

    def test_ohne_eintrag_in_den_einstellungen_gelten_die_vorgaben(self):
        with mock.patch.object(conky, "render", return_value="") as render:
            self.assertEqual(0, stundenplan.main(["conky", "--name", "fremd"]))
        _, _, widget, kind, _, font, width, rotate, _ = render.call_args.args
        self.assertEqual(("timetable", "alle", "DejaVu Sans", 320, 20), (widget, kind, font, width, rotate))
        self.assertTrue(render.call_args.kwargs["dark"])

    def test_einstellungen_aus_der_datei_zurueckgelesen(self):
        """Fehlt config.json, übernimmt read_conkyrc die Widgets aus ihren Dateien – aus neuen und aus alten."""
        felder = ("widget", "width", "font", "rotate", "height", "theme", "sections", "compact", "overdue")
        w = konfig.Widget("sammel", **self.ALLES)
        for name, text in (("neu", conky.conky_text(w)), ("alt", lange_conkyrc(w))):
            with self.subTest(name):
                f = self.dir / f"{name}.conkyrc"
                f.write_text(text)
                gelesen = widgets.read_conkyrc("sammel", f)
                self.assertEqual([getattr(w, k) for k in felder], [getattr(gelesen, k) for k in felder])

    def test_update_kuerzt_den_befehl_vorhandener_widgets(self):
        cfg = konfig.Config()
        w = widgets.add_widget(cfg, "sammel", **{k: v for k, v in self.ALLES.items() if k != "widget"})
        von_hand = widgets.add_widget(cfg, "tests")
        neu = w.file.read_text()
        w.file.write_text(lange_conkyrc(w))
        geaendert = lange_conkyrc(von_hand).replace("--width 320", "--width 500")
        von_hand.file.write_text(geaendert)
        with mock.patch.object(widgets, "restart_widgets"):
            stundenplan.main(["upgrade"])
        self.assertEqual(neu, w.file.read_text())
        self.assertEqual(0o600, stat.S_IMODE(w.file.stat().st_mode))   # SI-6
        self.assertEqual(geaendert, von_hand.file.read_text())         # von Hand geändert: bleibt


class WidgetDateien(unittest.TestCase):
    """RF-3 (RFB-12, SI-6): private Widget-Dateien, Umbenennen beim Update, Anordnen unter der Sperre."""

    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")

    @staticmethod
    def mode(p: Path) -> int:
        return stat.S_IMODE(p.stat().st_mode)

    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))

    def test_layout_run_keeps_changes_made_in_the_window(self):
        """RFB-11: ein Conky-Lauf mit altem Stand überschreibt beim Merken der Positionen nichts."""
        with sandbox(), mock.patch.object(widgets, "restart_widgets"):
            cfg = konfig.Config(accounts=[self.ACC])
            widgets.add_widget(cfg, "uebersicht")
            widgets.add_widget(cfg, "tests")
            widgets.set_layout(cfg, "spalte", "rechts")
            stale = konfig.load_config()                      # der Lauf startet mit diesem Stand …
            window = konfig.load_config()                     # … dann ändert das Fenster Name und Zugang
            window.aliases = {"a1:1": "Neuer Name"}
            window.accounts.append(konfig.Account("a2", SERVER, "gym-musterstadt", "zweiter"))
            window.widgets[0].width = 400
            konfig.save_config(window)
            stale.widgets[1].gapY += 1                    # die Anordnung sieht eine Änderung und speichert
            widgets.apply_layout(stale, {a.id: u.AccountData() for a in stale.accounts}, fresh=True)
            now = konfig.load_config()
            self.assertEqual({"a1:1": "Neuer Name"}, now.aliases)
            self.assertEqual(["a1", "a2"], [a.id for a in now.accounts])
            self.assertEqual(400, now.widgets[0].width)

    # ---- Dateien und Namen (RFB-12)
    def test_widget_files_are_private(self):
        with sandbox(), mock.patch.object(widgets, "restart_widgets"):
            konfig.pfade.autostart_dir.mkdir(parents=True)
            konfig.pfade.autostart_dir.chmod(0o755)
            other = konfig.pfade.autostart_dir / "anderes.desktop"
            other.write_text("[Desktop Entry]\n")
            other.chmod(0o644)
            cfg = konfig.Config()
            w = widgets.add_widget(cfg, "hausuebungen", kind="Mia")
            self.assertEqual(0o700, self.mode(konfig.widgets_dir()))
            self.assertEqual(0o600, self.mode(w.file))
            self.assertEqual(0o600, self.mode(konfig.autostart_file(w.name)))
            self.assertEqual(0o755, self.mode(konfig.pfade.autostart_dir))     # fremder Ordner: nicht anfassen
            self.assertEqual(0o644, self.mode(other))
            widgets.render_widget_file(w.file)
            self.assertEqual(0o600, self.mode(konfig.output_file(w.name)))
            self.assertEqual(0o700, self.mode(konfig.pfade.cache_dir))

    def test_old_widget_files_are_tightened(self):
        with sandbox():
            konfig.widgets_dir().mkdir(parents=True)
            konfig.pfade.autostart_dir.mkdir(parents=True)
            old = konfig.widgets_dir() / "x.conkyrc"
            old.write_text("x")
            auto = konfig.pfade.autostart_dir / "stundenplan-widget-x.desktop"
            auto.write_text("x")
            other = konfig.pfade.autostart_dir / "anderes.desktop"
            other.write_text("x")
            for p in (konfig.widgets_dir(), old, auto, other):
                p.chmod(0o755 if p.is_dir() else 0o644)
            konfig.secure_existing()
            self.assertEqual([0o700, 0o600, 0o600, 0o644], [self.mode(p) for p in (konfig.widgets_dir(), old, auto, other)])

    def test_upgrade_renames_widgets_named_after_a_child(self):
        with sandbox(), mock.patch.object(widgets, "restart_widgets"):
            cfg = konfig.Config()
            w = widgets.add_widget(cfg, "hausuebungen", kind="Mia")
            keep = widgets.add_widget(cfg, "tests", kind="alle")
            widgets.add_widget(cfg, "uebersicht", kind="Max", name="mein-widget")
            # ein Widget, wie ältere Versionen es anlegten: Name mit Kind, Kind im Befehl
            for x, name in ((w, "hausuebungen-mia"),):
                x.file.unlink()
                konfig.autostart_file(x.name).unlink()
                x.name = name
                widgets.write_widget(x)
                x.file.write_text(alte_conkyrc(x, "Mia"))
            konfig.save_config(cfg)
            self.assertIn("-k Mia", w.file.read_text())
            stundenplan.main(["upgrade"])
            now = konfig.load_config()
            self.assertEqual(["hausuebungen", "tests", "mein-widget"], [x.name for x in now.widgets])
            self.assertEqual(["Mia", "alle", "Max"], [x.kind for x in now.widgets])
            names = sorted(p.name for p in konfig.widgets_dir().iterdir())
            self.assertEqual(["hausuebungen.conkyrc", "mein-widget.conkyrc", "tests.conkyrc"], names)
            text = (konfig.widgets_dir() / "hausuebungen.conkyrc").read_text()
            self.assertNotIn("Mia", text)
            self.assertNotIn("mia", text)
            self.assertIn("--name hausuebungen ", text)
            self.assertIn("Stundenplan hausuebungen'", text)
            self.assertTrue(konfig.autostart_file("hausuebungen").exists())
            self.assertFalse(konfig.autostart_file("hausuebungen-mia").exists())
            self.assertIn("hausuebungen.conkyrc", konfig.autostart_file("hausuebungen").read_text())
            self.assertEqual(0o600, self.mode(konfig.widgets_dir() / "hausuebungen.conkyrc"))
            self.assertEqual(keep.kind, "alle")
            stundenplan.main(["upgrade"])                                    # ein zweites Mal: nichts mehr zu tun
            self.assertEqual(["hausuebungen", "tests", "mein-widget"], [x.name for x in konfig.load_config().widgets])
