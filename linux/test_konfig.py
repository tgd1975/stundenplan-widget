"""linux/konfig.py: Pfade, Einstellungsdatei, private Dateien (SI-6), Schutz der echten Installation.
Start: python3 -m unittest linux/test_konfig.py
"""
import contextlib
import io
import json
import os
import pwd
import stat
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (SERVER, TEST_HOME, sandbox)  # noqa: E402
import abruf  # noqa: E402
import konfig  # noqa: E402
import stundenplan  # noqa: E402
import untis as u  # noqa: E402
import einstellungen as ui  # noqa: E402
import widgets  # noqa: E402


class Einstellungen(unittest.TestCase):
    """Einstellungsdatei: Übernahme älterer Formate."""

    def test_config_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp, "config.json")
            f.write_text(json.dumps({"accounts": [], "theme": "saisonal", "festivals": ["zuckerfest", "ramadan"]}), "utf-8")
            with mock.patch.object(konfig, "pfade", konfig.pfade.mit(config_file=f)):
                cfg = konfig.load_config()
            self.assertEqual("ramadan", cfg.festival)
            self.assertFalse(hasattr(cfg, "festivals"))


class PrivateFiles(unittest.TestCase):
    """SI-6: Ordner 0700, Dateien 0600, unabhängig von der umask."""

    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o000))

    def mode(self, p: Path) -> int:
        return stat.S_IMODE(p.stat().st_mode)

    def test_new_files(self):
        acc = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")
        with sandbox():
            widgets.save_and_reload(konfig.Config(accounts=[acc]))
            abruf.save_state(acc, u.AccountData())
            abruf.refresh_all(konfig.Config())
            self.assertEqual([0o700, 0o700], [self.mode(konfig.pfade.config_dir), self.mode(konfig.pfade.cache_dir)])
            self.assertEqual([0o600, 0o600], [self.mode(konfig.pfade.config_file), self.mode(abruf.state_file(acc))])
            konfig.write_private(konfig.pfade.lock_file, "1")
            self.assertEqual(0o600, self.mode(konfig.pfade.lock_file))

    def test_lock_files(self):
        with sandbox(), mock.patch.object(widgets, "restart_widgets"):
            cfg = konfig.Config()
            widgets.add_widget(cfg, "uebersicht")
            widgets.set_layout(cfg, "spalte", "rechts")
            widgets._swap([], konfig.pfade.cache_dir / "tausch.lock")
            for name in ("layout.lock", "tausch.lock"):
                self.assertEqual(0o600, self.mode(konfig.pfade.cache_dir / name), name)

    def test_existing_files_are_tightened(self):
        with sandbox():
            for p in (konfig.pfade.config_file, konfig.pfade.cache_dir / "state-a1.json"):
                p.parent.mkdir(parents=True)
                p.write_text("{}")
                self.assertEqual(0o666, self.mode(p))
            with contextlib.redirect_stdout(io.StringIO()):
                stundenplan.main(["list-widgets"])
            self.assertEqual([0o700, 0o600], [self.mode(konfig.pfade.config_dir), self.mode(konfig.pfade.config_file)])
            self.assertEqual([0o700, 0o600], [self.mode(konfig.pfade.cache_dir), self.mode(konfig.pfade.cache_dir / "state-a1.json")])

    def test_rechtefehler_nennt_weder_pfad_noch_text(self):
        """SI-7: Die Meldung auf der Konsole ist fest – kein Pfad mit dem Benutzernamen, kein Text der Ausnahme."""
        with sandbox():
            konfig.pfade.config_dir.mkdir(parents=True)
            (konfig.pfade.config_dir / "max-gym-musterstadt.json").write_text("{}")
            err = io.StringIO()
            with mock.patch.object(Path, "chmod", side_effect=PermissionError(1, "Operation not permitted: max")), \
                    contextlib.redirect_stderr(err):
                konfig.secure_existing()
            self.assertIn(konfig.SECURE_FEHLER, err.getvalue())
            for wort in ("max", "gym-musterstadt", str(konfig.pfade.config_dir), "Operation"):
                self.assertNotIn(wort, err.getvalue().replace("Dateien", ""))


class Schutz(unittest.TestCase):
    """Die Tests laufen nie gegen die echte Konfiguration des Benutzers."""

    def test_ordner_liegen_im_testordner(self):
        for d in (konfig.pfade.config_dir, konfig.pfade.cache_dir, konfig.pfade.data_dir, konfig.pfade.autostart_dir):
            self.assertTrue(d.resolve().is_relative_to(TEST_HOME), d)

    def test_nicht_die_echten_ordner(self):
        echt = Path(pwd.getpwuid(os.getuid()).pw_dir)   # nicht $HOME: das kann ein Test umbiegen
        for d in (konfig.pfade.config_dir, konfig.pfade.cache_dir, konfig.pfade.data_dir):
            self.assertNotIn(d.resolve(), (echt / ".config" / konfig.APP, echt / ".cache" / konfig.APP,
                                           echt / ".local" / "share" / konfig.APP))

    def test_bilder_ohne_eigene_ordner_brechen_ab(self):
        # einstellungen.py --bild liest und schreibt die Konfiguration: ohne eigene Ordner läuft es nicht an
        # Der Heimatordner ist hier ein Ordner im Testordner: der echte Pfad wird nie berührt.
        heim = TEST_HOME / "heim"
        with mock.patch.object(Path, "home", return_value=heim), \
                mock.patch.object(konfig, "pfade", konfig.pfade.mit(config_dir=heim / ".config" / konfig.APP)), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(ui.main(["--bild", "x.png"]), 2)
        self.assertIn("eigene", err.getvalue())
        self.assertFalse((heim / ".config").exists())

    def test_bilder_mit_eigenen_ordnern_laufen_an(self):
        self.assertFalse(ui.echte_ordner())


class Schreiben(unittest.TestCase):
    """RF-3 (RFB-11): atomares Schreiben, kein Leser sieht eine halbe Datei."""

    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")

    @staticmethod
    def mode(p: Path) -> int:
        return stat.S_IMODE(p.stat().st_mode)

    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))

    # ---- atomares Speichern (RFB-11)
    def test_write_is_atomic(self):
        with sandbox():
            f = konfig.pfade.config_dir / "x.json"
            konfig.write_private(f, "alt")
            with mock.patch.object(os, "replace", side_effect=OSError("voll")):
                with self.assertRaises(OSError):
                    konfig.write_private(f, "neu")
            self.assertEqual("alt", f.read_text())             # das Original bleibt ganz
            self.assertEqual(["x.json"], sorted(p.name for p in konfig.pfade.config_dir.iterdir()))   # keine Zwischendatei
            konfig.write_private(f, "neu")
            self.assertEqual(["x.json"], sorted(p.name for p in konfig.pfade.config_dir.iterdir()))
            self.assertEqual(0o600, self.mode(f))

    def test_readers_never_see_half_a_file(self):
        with sandbox():
            cfg = konfig.Config(accounts=[self.ACC], aliases={f"a1:{i}": "x" * 40 for i in range(200)})
            widgets.save_and_reload(cfg)
            stop, bad = threading.Event(), []

            def reader():
                while not stop.is_set():
                    if not konfig.load_config().accounts:   # leere oder halbe Datei: Config() ohne Zugänge
                        bad.append(1)
            ts = [threading.Thread(target=reader) for _ in range(3)]
            for t in ts:
                t.start()
            for _ in range(150):
                konfig.save_config(cfg)
            stop.set()
            for t in ts:
                t.join(5)
            self.assertEqual([], bad)

    def test_two_writers_do_not_collide_in_the_state_file(self):
        with sandbox():
            errors = []

            def writer():
                try:
                    for _ in range(60):
                        abruf.save_state(self.ACC, u.AccountData(fetchedAt=1))
                except Exception as e:  # noqa: BLE001
                    errors.append(e)
            ts = [threading.Thread(target=writer) for _ in range(4)]
            for t in ts:
                t.start()
            for t in ts:
                t.join(10)
            self.assertEqual([], errors)
            self.assertEqual(1, abruf.load_state(self.ACC).fetchedAt)


class Pfade(unittest.TestCase):
    """Pfade stehen in einem Objekt, das ein Test ersetzt – nie in Konstanten, die beim Import festliegen."""

    def test_aus_umgebung(self):
        p = konfig.Pfade.aus_umgebung({"XDG_CONFIG_HOME": "/c", "XDG_CACHE_HOME": "/k", "XDG_DATA_HOME": "/d"}, Path("/h"))
        self.assertEqual(Path("/c/stundenplan-widget/config.json"), p.config_file)
        self.assertEqual(Path("/c/stundenplan-widget/password"), p.legacy_secret_file)
        self.assertEqual(Path("/k/stundenplan-widget/refresh.lock"), p.lock_file)
        self.assertEqual(Path("/d/stundenplan-widget"), p.data_dir)
        self.assertEqual(Path("/c/autostart"), p.autostart_dir)

    def test_ohne_umgebung_unter_home(self):
        p = konfig.Pfade.aus_umgebung({}, Path("/h"))
        self.assertEqual((Path("/h/.config/stundenplan-widget"), Path("/h/.cache/stundenplan-widget"),
                          Path("/h/.local/share/stundenplan-widget"), Path("/h/.config/autostart")),
                         (p.config_dir, p.cache_dir, p.data_dir, p.autostart_dir))

    def test_mit_ersetzt_nur_das_genannte(self):
        p = konfig.pfade.mit(data_dir=Path("/x"))
        self.assertEqual((Path("/x"), konfig.pfade.config_file), (p.data_dir, p.config_file))
        with self.assertRaises(Exception):   # unveränderlich: ein Test ersetzt das ganze Objekt, nie ein Feld
            p.data_dir = Path("/y")

    def test_sandbox_ersetzt_das_objekt(self):
        echt = konfig.pfade
        with sandbox() as d:
            self.assertIsNot(echt, konfig.pfade)
            self.assertTrue(konfig.pfade.config_file.is_relative_to(d))
            self.assertEqual(konfig.pfade.config_dir / "config.json", konfig.pfade.config_file)
        self.assertIs(echt, konfig.pfade)


class Unlesbar(unittest.TestCase):
    """RFB-11: eine kaputte config.json wird nie überschrieben; eine gerade nicht lesbare nicht angefasst."""

    def test_keine_datei_ist_der_erste_start(self):
        with sandbox():
            cfg, meldung = konfig.read_config()
            self.assertEqual(("", [], False), (meldung, cfg.accounts, cfg.nicht_speichern))
            self.assertFalse(konfig.pfade.config_dir.exists())   # lesen legt nichts an

    def test_kaputte_datei_kommt_zur_seite_und_wird_gemeldet(self):
        with sandbox():
            konfig.write_private(konfig.pfade.config_file, '{"accounts": [')
            cfg, meldung = konfig.read_config()
            self.assertEqual(konfig.UNLESBAR_BEISEITE, meldung)
            self.assertIn("config.unlesbar.json", meldung)
            self.assertFalse(cfg.nicht_speichern)   # der Platz ist frei: Neues darf gespeichert werden
            self.assertFalse(konfig.pfade.config_file.exists())
            beiseite = konfig.pfade.config_dir / "config.unlesbar.json"
            self.assertEqual('{"accounts": [', beiseite.read_text("utf-8"))
            self.assertEqual(0o600, stat.S_IMODE(beiseite.stat().st_mode))   # SI-6
            konfig.save_config(konfig.Config(accounts=[konfig.Account("a1", SERVER, "s", "u")]))
            self.assertEqual('{"accounts": [', beiseite.read_text("utf-8"))   # die gesicherte Kopie bleibt

    def test_zweite_kaputte_datei_ueberschreibt_die_erste_kopie_nicht(self):
        with sandbox():
            konfig.write_private(konfig.pfade.config_file, "eins")
            konfig.read_config()
            konfig.write_private(konfig.pfade.config_file, "zwei")
            konfig.read_config()
            konfig.write_private(konfig.pfade.config_file, "drei")
            konfig.read_config()
            ordner = konfig.pfade.config_dir
            self.assertEqual(["eins", "zwei", "drei"],
                             [(ordner / n).read_text("utf-8") for n in
                              ("config.unlesbar.json", "config.unlesbar-2.json", "config.unlesbar-3.json")])

    def test_json_in_falscher_form_gilt_als_kaputt(self):
        for text in ("[]", "42", "null", '{"accounts": [1, 2]}', '{"widgets": [5]}', '{"layout": {}, "theme": 3, "accounts": "x"}'):
            with self.subTest(text), sandbox():
                konfig.write_private(konfig.pfade.config_file, text)
                cfg, meldung = konfig.read_config()
                if meldung:
                    self.assertEqual(konfig.UNLESBAR_BEISEITE, meldung)
                    self.assertTrue((konfig.pfade.config_dir / "config.unlesbar.json").exists())

    def test_kein_utf8_gilt_als_kaputt(self):
        with sandbox():
            konfig.pfade.config_dir.mkdir(parents=True)
            konfig.pfade.config_file.write_bytes(b"\xff\xfe{")
            self.assertEqual(konfig.UNLESBAR_BEISEITE, konfig.read_config()[1])

    def test_gerade_nicht_lesbar_bleibt_unberuehrt_und_wird_nicht_gespeichert(self):
        with sandbox():
            konfig.write_private(konfig.pfade.config_file, '{"accounts": []}')
            with mock.patch.object(Path, "read_bytes", side_effect=PermissionError("gesperrt")):
                cfg, meldung = konfig.read_config()
            self.assertEqual((konfig.UNLESBAR_JETZT, True), (meldung, cfg.nicht_speichern))
            self.assertEqual('{"accounts": []}', konfig.pfade.config_file.read_text("utf-8"))   # nicht beiseite gelegt
            cfg.accounts.append(konfig.Account("a1", SERVER, "s", "u"))
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                konfig.save_config(cfg)
                widgets.save_and_reload(cfg)
            self.assertEqual('{"accounts": []}', konfig.pfade.config_file.read_text("utf-8"))   # nichts überschrieben
            self.assertIn(konfig.UNLESBAR_JETZT, err.getvalue())
            self.assertEqual([], list(konfig.pfade.config_dir.glob("config.unlesbar*")))

    def test_konnte_nicht_beiseite_gelegt_werden_dann_nicht_ueberschreiben(self):
        with sandbox():
            konfig.write_private(konfig.pfade.config_file, "kaputt")
            with mock.patch.object(konfig.os, "link", side_effect=PermissionError("nein")):
                cfg, meldung = konfig.read_config()
            self.assertEqual((konfig.UNLESBAR_JETZT, True), (meldung, cfg.nicht_speichern))
            with contextlib.redirect_stderr(io.StringIO()):
                konfig.save_config(cfg)
            self.assertEqual("kaputt", konfig.pfade.config_file.read_text("utf-8"))

    def test_load_config_meldet_auf_stderr_ohne_pfad(self):
        with sandbox():
            konfig.write_private(konfig.pfade.config_file, "kaputt")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                cfg = konfig.load_config()
            self.assertEqual(konfig.UNLESBAR_BEISEITE + "\n", err.getvalue())
            self.assertEqual(konfig.UNLESBAR_BEISEITE, cfg.meldung)
            self.assertNotIn(str(konfig.pfade.config_dir), err.getvalue())   # SI-7: kein Pfad (Benutzername)

    def test_widgets_werden_bei_unlesbarer_datei_nicht_uebernommen(self):
        with sandbox():
            konfig.pfade.config_file.parent.mkdir(parents=True)
            konfig.pfade.config_file.mkdir()   # ein Ordner: lesen scheitert mit OSError
            konfig.pfade.data_dir.mkdir(parents=True)
            (konfig.pfade.data_dir / "stundenplan.conkyrc").write_text("alt")
            with contextlib.redirect_stderr(io.StringIO()):
                cfg = widgets.load_config_with_widgets()
            self.assertTrue(cfg.nicht_speichern)
            self.assertTrue((konfig.pfade.data_dir / "stundenplan.conkyrc").exists())   # nichts umgezogen


class Randfaelle(unittest.TestCase):
    """Daten und Dateien am Rand (GU-11): Zahlen ohne Wert, alte Formate, Dateien, die verschwinden oder sich nicht anfassen lassen."""

    def test_groesse_ohne_zahlenwert_ist_100(self):
        for wert in (float("nan"), float("inf"), float("-inf"), None, "120", True):
            self.assertEqual(konfig.SCALE_DEFAULT, konfig.norm_scale(wert), repr(wert))
        self.assertEqual((70, 130, 105), (konfig.norm_scale(1), konfig.norm_scale(999), konfig.norm_scale(104.5)))

    def test_einstellungen_der_version_1_und_unbekanntes_design(self):
        cfg = konfig.config_from_dict({"server": "a.test", "school": "gym", "user": "eltern", "refreshMinutes": 10,
                                       "shortNames": True, "theme": "gibt-es-nicht"})
        self.assertEqual([("1", "a.test", "gym", "eltern")], [(a.id, a.server, a.school, a.user) for a in cfg.accounts])
        self.assertEqual((10, True, "standard"), (cfg.refreshMinutes, cfg.shortNames, cfg.theme))

    def test_unlesbare_datei_zur_seite_legen_scheitert_ohne_verlust(self):
        with sandbox():
            konfig.pfade.config_dir.mkdir(parents=True)
            datei = konfig.pfade.config_dir / "config.json"
            datei.write_text("{kaputt")
            echt = Path.unlink

            def unlink(self, *a, **k):
                if self == datei:
                    raise OSError("gesperrt")
                return echt(self, *a, **k)
            with mock.patch.object(Path, "unlink", autospec=True, side_effect=unlink):
                self.assertIsNone(konfig.aside_file(datei))
            self.assertEqual("{kaputt", datei.read_text())                              # das Original bleibt
            self.assertEqual([datei.name], sorted(p.name for p in datei.parent.iterdir() if p.is_file()
                                                  and p.name.startswith("config")))   # und keine halbe Kopie daneben
            with mock.patch.object(os, "link", side_effect=OSError("nicht erlaubt")):
                self.assertIsNone(konfig.aside_file(datei))

    def test_rechte_nachziehen_ueberspringt_verschwundene_dateien_und_nennt_nie_den_pfad(self):
        with sandbox():
            konfig.pfade.config_dir.mkdir(parents=True)
            (konfig.pfade.config_dir / "config.json").write_text("{}")
            with mock.patch.object(Path, "chmod", side_effect=FileNotFoundError()), contextlib.redirect_stderr(io.StringIO()) as err:
                konfig.secure_existing()
            self.assertEqual("", err.getvalue())
            with mock.patch.object(Path, "chmod", side_effect=PermissionError("/home/mia-muster/geheim")), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                konfig.secure_existing()
            self.assertIn(konfig.SECURE_FEHLER, err.getvalue())
            self.assertNotIn("mia-muster", err.getvalue())                                  # SI-7: kein Pfad, kein Benutzername

    def test_ausschnitt_mit_negativen_raendern_wird_auf_null_gesetzt(self):
        import bildschirm
        m = bildschirm.with_inset(bildschirm.Monitor(0, 1920, 1080, 0, 0), -5, -1, 3, -2)
        self.assertEqual((0, 0, 3, 0), (m.inset_top, m.inset_bottom, m.inset_left, m.inset_right))
