"""Befehle und Terminal-Dialog von linux/stundenplan.py.
Start: python3 -m unittest linux/test_stundenplan.py   (mit laufendem Mock-Server zusätzlich STUNDENPLAN_MOCK=http://127.0.0.1:8765, siehe Skill lokal-testen)
"""
import contextlib
import datetime as dt
import io
import os
import threading
import sys
import unittest
import urllib.request
import subprocess
import tempfile
from pathlib import Path
from unittest import mock

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (HERE, MOCK, SERVER, sandbox)  # noqa: E402
import abruf  # noqa: E402
import conky  # noqa: E402
import konfig  # noqa: E402
import schluessel  # noqa: E402
import stundenplan  # noqa: E402
import untis as u  # noqa: E402
import einstellungen as ui  # noqa: E402
import widgets  # noqa: E402


class Verbindungstest(unittest.TestCase):
    """Zusammenfassung im Verbindungstest: bei genau 1 die Einzahl."""

    @staticmethod
    def kind(lessons=0, homework=0, exams=0, entries=0, absences=0):
        cd = u.ChildData(u.Child(1235, "Mia Muster", 52, "5a"))
        cd.lessons = [object()] * lessons
        cd.homework = [object()] * homework
        cd.exams = [object()] * exams
        cd.classreg = [u.ClassregItem("entry", 0) for _ in range(entries)] + \
                      [u.ClassregItem("absence", 0) for _ in range(absences)]
        return cd

    def test_mehrzahl_und_null(self):
        self.assertEqual("Mia Muster (5a): 0 Stunden, 2 Hausübungen, 3 Tests, 0 Klassenbucheinträge, 2 Abwesenheiten",
                         u.child_summary(self.kind(0, 2, 3, 0, 2)))

    def test_einzahl_bei_genau_eins(self):
        self.assertEqual("Mia Muster (5a): 1 Stunde, 1 Hausübung, 1 Test, 1 Klassenbucheintrag, 1 Abwesenheit",
                         u.child_summary(self.kind(1, 1, 1, 1, 1)))

    def test_mitteilungen(self):
        self.assertEqual(["0 Mitteilungen/Nachrichten", "1 Mitteilung/Nachricht", "2 Mitteilungen/Nachrichten"],
                         [u.messages_summary(n) for n in (0, 1, 2)])

    def test_fenstertext_wie_auf_den_anderen_plattformen(self):
        """Verbindungstest im Einstellungsfenster: Kopfzeile, Kind, gesperrter Bereich, Mitteilungen, Fehler."""
        cd = self.kind(2, 1, 0, 1, 0)
        cd.errors["absences"] = "Keine Berechtigung (von der Schule nicht freigegeben)."
        data = u.AccountData([cd], [object()], error="Dies ist ein Fehler")
        self.assertEqual("Verbindung OK.\n\n"
                         "✓ Mia Muster (5a): 2 Stunden, 1 Hausübung, 0 Tests, 1 Klassenbucheintrag, 0 Abwesenheiten\n"
                         "   nicht verfügbar – Abwesenheiten: Keine Berechtigung (von der Schule nicht freigegeben).\n\n"
                         "✓ 1 Mitteilung/Nachricht\n\nWebUntis-Version: unbekannt\n\n⚠ Dies ist ein Fehler", u.connection_report(data))
        self.assertEqual("Verbindung OK.\n\nMitteilungen nicht verfügbar – Keine Berechtigung.\n\nWebUntis-Version: 2027.5.4",
                         u.connection_report(u.AccountData([], [], messagesError="Keine Berechtigung.", serverVersion="2027.5.4")))

    def test_gesperrte_bereiche_in_der_reihenfolge_der_bereiche(self):
        """Zwei gesperrte Bereiche stehen in der Reihenfolge der Bereiche (wie im Sammelwidget), nicht des Eintragens; Unbekanntes danach."""
        cd = self.kind()
        cd.errors["absences"] = "A."
        cd.errors["zeug"] = "Z."
        cd.errors["homework"] = "H."
        text = u.connection_report(u.AccountData([cd], []))
        self.assertIn("\n   nicht verfügbar – Hausübungen: H.; Abwesenheiten: A.; zeug: Z.\n", text)

    def test_klasse_unbekannt(self):
        cd = self.kind()
        cd.child.className = ""
        self.assertIn("(Klasse ?)", u.child_summary(cd))


class Abstuerze(unittest.TestCase):
    """SI-7: Ein unerwarteter Fehler zeigt auf stderr (Journal) nur Typ und Stelle – keine Meldung, keinen Pfad."""

    GEHEIM = f"Max Muster eltern@gym-musterstadt {SERVER} /home/max/.config/stundenplan-widget/config.json"

    def _wirf(self):
        raise ValueError(self.GEHEIM)

    def _pruefe(self, text):
        self.assertIn(stundenplan.CRASH_FEHLER, text)
        self.assertIn("ValueError in test_stundenplan.py:", text)   # Typ und Stelle (nur der Dateiname)
        for wort in ("Max", "Muster", "eltern", "gym-musterstadt", SERVER, "/home", ".config", "config.json"):
            self.assertNotIn(wort, text)

    def test_main_faengt_unerwartete_fehler(self):
        err = io.StringIO()
        with sandbox(), mock.patch.object(stundenplan, "cmd_list_widgets", side_effect=lambda a: self._wirf()), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(1, stundenplan.main(["list-widgets"]))
        self._pruefe(err.getvalue())

    def test_excepthook_gibt_nur_typ_und_stelle_aus(self):
        err = io.StringIO()
        try:
            self._wirf()
        except ValueError as e:
            with contextlib.redirect_stderr(err):
                stundenplan.excepthook(type(e), e, e.__traceback__)
        self._pruefe(err.getvalue())

    def test_thread_wirft_nur_typ_und_stelle(self):
        """Fehler in Threads laufen über threading.excepthook (nicht sys.excepthook): hier der Thread „widgets-tauschen“."""
        err = io.StringIO()
        with mock.patch.object(threading, "excepthook", stundenplan.thread_excepthook), contextlib.redirect_stderr(err):
            t = threading.Thread(target=self._wirf, name="widgets-tauschen")
            t.start()
            t.join()
        self._pruefe(err.getvalue())
        self.assertNotIn("widgets-tauschen", err.getvalue())

    def test_thread_mit_systemexit_bleibt_still(self):
        err = io.StringIO()
        with mock.patch.object(threading, "excepthook", stundenplan.thread_excepthook), contextlib.redirect_stderr(err):
            t = threading.Thread(target=lambda: sys.exit(0))
            t.start()
            t.join()
        self.assertEqual("", err.getvalue())

    def test_unraisable_nur_typ_und_stelle(self):
        """Eine Ausnahme in __del__ gibt sonst Meldung, Objekt und Pfad aus."""
        gehoert = self

        class Aufraeumen:
            def __del__(self):
                gehoert._wirf()

        err = io.StringIO()
        with mock.patch.object(sys, "unraisablehook", stundenplan.unraisablehook), contextlib.redirect_stderr(err):
            Aufraeumen()   # sofort freigegeben: __del__ wirft, der Haken bekommt es
        self._pruefe(err.getvalue())
        self.assertNotIn("Aufraeumen", err.getvalue())

    def test_einstellungsfenster_setzt_alle_haken(self):
        with mock.patch.object(sys, "excepthook", sys.excepthook), mock.patch.object(threading, "excepthook", threading.excepthook), \
                mock.patch.object(sys, "unraisablehook", sys.unraisablehook), mock.patch.object(ui, "Gtk", None), \
                mock.patch.object(ui, "open_terminal_setup", return_value=0):
            ui.main([])
            self.assertIs(stundenplan.excepthook, sys.excepthook)
            self.assertIs(stundenplan.thread_excepthook, threading.excepthook)
            self.assertIs(stundenplan.unraisablehook, sys.unraisablehook)

    def test_aufruf_als_programm_haengt_die_haken_ein(self):
        """Der Block `if __name__ == "__main__": install_hooks()` echt, in einem eigenen Prozess: ein Fehler außerhalb von
        main() (hier in secure_existing) ergibt nur die feste Meldung – Typ und Stelle, nichts aus der Ausnahme (SI-7)."""
        wrapper = (
            "import runpy, sys\n"
            f"sys.path.insert(0, {str(HERE)!r})\n"
            "import konfig\n"
            f"def kaputt():\n    raise ValueError({self.GEHEIM!r})\n"
            "konfig.secure_existing = kaputt\n"
            f"sys.argv = ['stundenplan.py', 'list-widgets']\n"
            f"runpy.run_path({str(HERE / 'stundenplan.py')!r}, run_name='__main__')\n")
        with tempfile.TemporaryDirectory() as d:
            env = {"PATH": os.environ.get("PATH", ""), "HOME": d, "XDG_CONFIG_HOME": d + "/c",
                   "XDG_CACHE_HOME": d + "/k", "XDG_DATA_HOME": d + "/d"}
            r = subprocess.run([sys.executable, "-I", "-c", wrapper], env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual([], list(Path(d).rglob("config.json")))   # nichts geschrieben
        self.assertEqual(1, r.returncode)
        self.assertIn(stundenplan.CRASH_FEHLER, r.stderr)
        self.assertIn("ValueError in ", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        for wort in ("Max", "Muster", "eltern", "gym-musterstadt", SERVER, "/home", ".config", "config.json"):
            self.assertNotIn(wort, r.stderr + r.stdout)

    def test_strg_c_bleibt_still(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            stundenplan.excepthook(KeyboardInterrupt, KeyboardInterrupt(), None)
        self.assertEqual("", err.getvalue())


class TerminalSetup(unittest.TestCase):
    """SI-2: Scheitert das Speichern, bleibt der Zugang beim Ändern, wie er war."""

    def test_change_only_when_saved(self):
        for saved, user in ((False, "alt"), (True, "neu")):
            cfg = konfig.Config(accounts=[konfig.Account(id="a1", server=SERVER, school="demo", user="alt")])
            written = []

            def setup_account(acc):
                acc.user = "neu"
                return saved

            # sandbox(): delete_password ohne Salz löschte sonst alle Einträge im echten Schlüsselbund
            with sandbox(), mock.patch.object(schluessel, "check_keyring"), \
                    mock.patch.object(konfig, "load_config", return_value=cfg), \
                    mock.patch.object(konfig, "save_config", side_effect=lambda c: written.append(c.accounts[0].user)), \
                    mock.patch.object(stundenplan, "setup_account", side_effect=setup_account), \
                    mock.patch.object(stundenplan, "_ask", side_effect=["ä", "1", "q"]), \
                    mock.patch.object(schluessel, "delete_password") as geloescht, \
                    contextlib.redirect_stdout(io.StringIO()):
                stundenplan.cmd_setup(None)
            self.assertEqual([user, user], written)
            self.assertEqual(["alt"] if saved else [], [c.args[0].user for c in geloescht.call_args_list])


class BefehleGegenMock(unittest.TestCase):
    """Befehle gegen den Mock-Server."""

    def setUp(self):
        urllib.request.urlopen(MOCK + "/_config?examsRest=200").read()

    def test_befehle_bei_gerade_nicht_lesbarer_einstellungsdatei(self):
        """RFB-11: ist config.json gerade nicht lesbar (cfg.widgets bleibt None), brechen die Befehle sauber ab und
        schreiben nichts – upgrade (von install.sh) mit Ende 0, damit die Installation nicht scheitert."""
        argumente = (["upgrade"], ["upgrade", "--first-widget", "--start"], ["list-widgets"], ["remove-widget", "x"],
                     ["anordnen", "spalte"], ["add-widget", "tests"])
        for argv in argumente:
            with self.subTest(argv), sandbox():
                konfig.write_private(konfig.pfade.config_file, '{"accounts": []}')
                err = io.StringIO()
                with mock.patch.object(Path, "read_bytes", side_effect=PermissionError("gesperrt")), \
                        mock.patch.object(widgets, "restart_widgets") as neu, mock.patch.object(widgets, "start_widget") as start, \
                        contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                    rc = stundenplan.main(argv)
                self.assertEqual(0 if argv[0] == "upgrade" else 1, rc)
                self.assertNotIn(stundenplan.CRASH_FEHLER, err.getvalue())   # kein TypeError aus widgets=None
                self.assertIn(konfig.UNLESBAR_JETZT, err.getvalue())
                neu.assert_not_called()
                start.assert_not_called()
                self.assertEqual('{"accounts": []}', konfig.pfade.config_file.read_text("utf-8"))   # nichts überschrieben
                self.assertEqual([], [p for p in konfig.pfade.config_dir.rglob("*") if p != konfig.pfade.config_file])
                self.assertEqual([], list(konfig.pfade.autostart_dir.glob("*")) if konfig.pfade.autostart_dir.exists() else [])

    def test_cli_render_all_widgets(self):
        with sandbox():
            cfg = konfig.Config(accounts=[konfig.Account("a1", MOCK, "gym-musterstadt", "eltern")])
            widgets.save_and_reload(cfg)
            schluessel.store_password(cfg.accounts[0], "geheim")
            abruf.refresh_all(konfig.load_config(), force=True)
            states = {a.id: abruf.load_state(a) for a in cfg.accounts}
            self.assertEqual(2, len(states["a1"].children))
            now = dt.datetime.now()
            for w in ("timetable", "homework", "exams", "classreg", "absences", "messages", "all", "overview"):
                for kid in ("alle", "mia", "1234"):
                    out = conky.render(cfg, states, w, kid, now)
                    self.assertTrue(out.strip(), (w, kid))
                    self.assertNotIn("Kein passendes Kind", out)
            self.assertIn("Mia Muster", conky.render(cfg, states, "homework", "mia", now))
            self.assertIn("Elternabend", conky.render_plain(cfg, states, "messages", "alle", now))
            self.assertIn("Klassenbucheinträge", conky.render_plain(cfg, states, "all", "1234", now, ["classreg"]))
            ov = conky.render_plain(cfg, states, "overview", "alle", now)
            self.assertIn("Elternabend", ov); self.assertIn("Schulfrei", ov)
            self.assertEqual(["Max", "Mia"], [k.name.split()[0] for k in abruf.select_kids(abruf.all_kids(cfg, states), "alle")])
            self.assertEqual(2, len(abruf.select_kids(abruf.all_kids(cfg, states), "Muster")))
            ein = abruf.all_kids(cfg, states)[:1]   # genau ein Kind: jedes Widget zeigt es, auch mit „alle“ oder einem fremden Kind
            for spec in ("alle", ein[0].key, "a9:9", "Unbekannt"):
                self.assertEqual([ein[0].key], [k.key for k in abruf.select_kids(ein, spec)], spec)


class ZugangEntfernen(unittest.TestCase):
    """RF-3 (RFB-13): Zugang im Terminal entfernen oder ändern."""

    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")

    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))

    def test_account_stays_when_password_stays(self):
        other = konfig.Account("a2", SERVER, "gym-musterstadt", "max")
        with sandbox():
            cfg = konfig.Config(accounts=[self.ACC, other], aliases={"a1:5": "Mia", "a2:6": "Max"},
                            birthdays={"a1:5": "01.01.", "a2:6": "02.02."})
            widgets.save_and_reload(cfg)
            schluessel.store_password(self.ACC, "geheim")
            abruf.save_state(self.ACC, u.AccountData(fetchedAt=1))
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            with self.assertRaises(schluessel.KeyringError):
                abruf.remove_account(cfg, self.ACC)
            self.assertEqual(["a1", "a2"], [a.id for a in cfg.accounts])
            self.assertTrue(abruf.state_file(self.ACC).exists())
            self.assertEqual({"a1:5": "Mia", "a2:6": "Max"}, cfg.aliases)
            os.environ.pop("FAKE_KEYRING_CLEAR_FAIL")
            abruf.remove_account(cfg, self.ACC)
            self.assertEqual(["a2"], [a.id for a in cfg.accounts])
            self.assertFalse(abruf.state_file(self.ACC).exists())
            self.assertEqual({"a2:6": "Max"}, cfg.aliases)           # Anzeigename und Geburtstag gehen mit
            self.assertEqual({"a2:6": "02.02."}, cfg.birthdays)
            self.assertEqual("", schluessel.load_password(self.ACC))

    def test_terminal_remove_keeps_account_when_password_stays(self):
        with sandbox():
            cfg = konfig.Config(accounts=[self.ACC])
            widgets.save_and_reload(cfg)
            schluessel.store_password(self.ACC, "geheim")
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            with mock.patch.object(stundenplan, "_ask", side_effect=["e", "1", "q"]), mock.patch.object(stundenplan, "_yes", return_value=True), \
                    contextlib.redirect_stdout(io.StringIO()) as out:
                stundenplan.cmd_setup(None)
            self.assertEqual(["a1"], [a.id for a in konfig.load_config().accounts])
            self.assertIn("Zugang bleibt", out.getvalue())

    def test_terminal_change_of_user_deletes_the_old_password(self):
        with sandbox():
            cfg = konfig.Config(accounts=[self.ACC])
            widgets.save_and_reload(cfg)
            schluessel.store_password(self.ACC, "alt")

            def setup_account(acc):
                acc.user = "neu"
                schluessel.store_password(acc, "neu-pw")
                return True
            with mock.patch.object(stundenplan, "setup_account", side_effect=setup_account), \
                    mock.patch.object(stundenplan, "_ask", side_effect=["ä", "1", "q"]), \
                    contextlib.redirect_stdout(io.StringIO()):
                stundenplan.cmd_setup(None)
            self.assertEqual("", schluessel.load_password(self.ACC))                                   # das alte ist weg
            self.assertEqual("neu-pw", schluessel.load_password(konfig.Account("a1", SERVER, "gym-musterstadt", "neu")))


@unittest.skipUnless(MOCK, "braucht den Mock-Server (STUNDENPLAN_MOCK)")
class SetupDialog(unittest.TestCase):
    """Der Terminal-Dialog „Zugang einrichten“ (GU-11): was eingegeben wird, was gespeichert wird und was nie gespeichert wird."""

    ADRESSE = (MOCK or "") + "/WebUntis/?school=gym-musterstadt"

    def dialog(self, eingaben, passwoerter=(), ja=None, acc=None):
        """setup_account mit Eingaben aus der Liste; gibt (Ergebnis, Zugang, Ausgabe) zurück."""
        acc = acc or konfig.Account(id="a1")
        antworten, kennwoerter = iter(eingaben), iter(passwoerter)
        with mock.patch("builtins.input", side_effect=lambda prompt="": next(antworten)), \
                mock.patch.object(stundenplan.getpass, "getpass", side_effect=lambda prompt="": next(kennwoerter)), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            ergebnis = stundenplan.setup_account(acc)
        return ergebnis, acc, out.getvalue()

    def test_eingabe_mit_standard_pflichtfeld_und_ja_nein(self):
        with mock.patch("builtins.input", side_effect=["", "  x ", "", "J", "nein", "  "]):
            self.assertEqual("x", stundenplan._ask("Frage", required=True))   # Pflichtfeld: fragt noch einmal
            self.assertEqual("std", stundenplan._ask("Frage", "std"))         # Enter übernimmt den Standard
            self.assertTrue(stundenplan._yes("Ja?", False))
            self.assertFalse(stundenplan._yes("Ja?", True))
            self.assertTrue(stundenplan._yes("Ja?", True))                    # leere Antwort: der Standard

    def test_adresse_erkennen(self):
        for text in ("https://nessa.webuntis.com/WebUntis/?school=x", "NESSA.WEBUNTIS.COM"):
            self.assertTrue(stundenplan.looks_like_address(text), text)
        self.assertFalse(stundenplan.looks_like_address("Gymnasium Musterstadt"))

    def test_zugang_einrichten_speichert_passwort_nur_im_schluesselbund(self):
        with sandbox():
            ergebnis, acc, ausgabe = self.dialog([self.ADRESSE, "eltern"], ["geheim"])
            self.assertTrue(ergebnis, ausgabe)
            self.assertEqual(("gym-musterstadt", "eltern"), (acc.school, acc.user))
            self.assertEqual("geheim", schluessel.load_password(acc))
            self.assertEqual(["Max Muster", "Mia Muster"], [c.child.name for c in abruf.load_state(acc).children])
            self.assertNotIn("geheim", ausgabe)                                  # das Passwort steht nie auf dem Bildschirm
            self.assertNotIn("geheim", konfig.pfade.config_dir.joinpath("schluessel.salz").read_text())

    def test_falsches_passwort_noch_einmal_dann_gespeichert(self):
        with sandbox():
            ergebnis, acc, ausgabe = self.dialog([self.ADRESSE, "eltern", "j", ""], ["falsch", "geheim"])   # nach „j“ fragt er den Benutzer wieder (Enter: derselbe)
            self.assertTrue(ergebnis, ausgabe)
            self.assertEqual("geheim", schluessel.load_password(acc))

    def test_abbrechen_nach_fehlschlag_speichert_nichts(self):
        with sandbox():
            ergebnis, acc, _ = self.dialog([self.ADRESSE, "eltern", "n", "n"], ["falsch"])
            self.assertFalse(ergebnis)
            self.assertEqual("", schluessel.load_password(acc))                  # SI-2: kein Passwort im Schlüsselbund
            self.assertFalse(abruf.state_file(acc).exists())

    def test_trotz_fehlschlag_speichern_legt_keine_daten_an(self):
        with sandbox():
            ergebnis, acc, _ = self.dialog([self.ADRESSE, "eltern", "n", "j"], ["falsch"])
            self.assertTrue(ergebnis)
            self.assertEqual("falsch", schluessel.load_password(acc))
            self.assertFalse(abruf.state_file(acc).exists())                      # nichts abgerufen, nichts zwischengespeichert

    def test_schluesselbund_ohne_antwort_speichert_nichts_und_bricht_ab(self):
        with sandbox():
            os.environ["FAKE_KEYRING_DOWN"] = "1"
            ergebnis, acc, ausgabe = self.dialog([self.ADRESSE, "eltern"], ["geheim"])
            self.assertFalse(ergebnis)
            self.assertFalse(konfig.pfade.config_dir.exists())
            self.assertFalse(abruf.state_file(acc).exists())

    def test_speichern_scheitert_nichts_gespeichert_gemeldet(self):
        with sandbox():
            with mock.patch.object(schluessel, "store_password", side_effect=schluessel.KeyringError("gesperrt", "fest")):
                ergebnis, acc, ausgabe = self.dialog([self.ADRESSE, "eltern"], ["geheim"])
            self.assertFalse(ergebnis)
            self.assertIn("gesperrt", ausgabe)
            self.assertIn(stundenplan.texte.SETUP_NICHTS_GESPEICHERT, ausgabe)
            self.assertFalse(abruf.state_file(acc).exists())

    def test_gesperrter_stundenplan_fragt_nach_der_klasse(self):
        kind = u.Child(1, "Max Muster")
        gesperrt = u.AccountData(children=[u.ChildData(kind, errors={"timetable": "Keine Berechtigung."})])
        gut = u.AccountData(children=[u.ChildData(kind)])
        klassen = []

        def pruefen(acc, pw):
            klassen.append(acc.className)
            return gut if acc.className else gesperrt
        with sandbox(), mock.patch.object(stundenplan, "test_account", side_effect=pruefen):
            ergebnis, acc, _ = self.dialog([self.ADRESSE, "max", "8b"], ["geheim"])
            self.assertTrue(ergebnis)
            self.assertEqual("8b", acc.className)
            self.assertEqual(["", "8b"], klassen)                                  # erst ohne Klasse, dann mit
            self.assertEqual([[]], [list(c.errors) for c in abruf.load_state(acc).children])   # gespeichert wird der zweite Abruf

    def test_klasse_mit_keine_wird_nicht_eingetragen(self):
        kind = u.Child(1, "Max Muster")
        gesperrt = u.AccountData(children=[u.ChildData(kind, errors={"timetable": "Keine Berechtigung."})])
        with sandbox(), mock.patch.object(stundenplan, "test_account", return_value=gesperrt) as pruefen:
            ergebnis, acc, _ = self.dialog([self.ADRESSE, "max", "keine"], ["geheim"])
            self.assertTrue(ergebnis)
            self.assertEqual("", acc.className)
            self.assertEqual(1, pruefen.call_count)                                # ohne Klasse kein zweiter Abruf

    def test_schule_suchen_waehlen_und_nicht_gefunden(self):
        treffer = {"displayName": "Gymnasium Musterstadt", "address": "Musterstadt", "loginName": "gym-musterstadt",
                   "serverUrl": "https://mock.test", "server": "mock.test"}
        acc = konfig.Account(id="a1")
        antworten = iter(["ab", "xyz", "muster", "1"])
        suche = [u.UntisError(-6003, "zu kurz"), [], [treffer] * 22]
        with mock.patch("builtins.input", side_effect=lambda p="": next(antworten)), contextlib.redirect_stdout(io.StringIO()) as out, \
                mock.patch.object(u, "search_schools", side_effect=suche):
            self.assertTrue(stundenplan._pick_school(acc))
        ausgabe = out.getvalue()
        self.assertIn("zu kurz", ausgabe)
        self.assertIn(stundenplan.texte.SCHULE_KEINE_GEFUNDEN, ausgabe)
        self.assertIn(stundenplan.texte.schulen_weitere(2), ausgabe)              # nur 20 von 22 stehen in der Liste
        self.assertEqual(("mock.test", "gym-musterstadt"), (acc.server, acc.school))

    def test_adresse_mit_http_wird_abgelehnt(self):
        acc = konfig.Account(id="a1")
        antworten = iter(["http://nessa.webuntis.com/WebUntis/?school=x", "https://nessa.webuntis.com/WebUntis/?school=gym-x"])
        with mock.patch.object(u, "url_allowed", test_hilfe.URL_ALLOWED_RELEASE), \
                mock.patch("builtins.input", side_effect=lambda p="": next(antworten)), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertTrue(stundenplan._pick_school(acc))
        self.assertIn(u.HTTPS_ONLY, out.getvalue())
        self.assertEqual(("nessa.webuntis.com", "gym-x"), (acc.server, acc.school))

    def test_unveraendert_bleibt_der_zugang_ohne_neue_schule(self):
        acc = konfig.Account(id="a1", server="a.test", school="gym", user="u")
        with mock.patch("builtins.input", side_effect=[""]), contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(stundenplan._pick_school(acc))
        self.assertEqual(("a.test", "gym"), (acc.server, acc.school))

    # ---------------------------------------------------------------- Design, Geburtstage, Menü
    def test_design_fest_ramadan_und_geburtstage(self):
        from feste import DESIGNS, FESTIVALS
        with sandbox():
            acc = konfig.Account(id="a1", server=SERVER, school="gym", user="eltern")
            abruf.save_state(acc, u.AccountData(children=[u.ChildData(u.Child(5, "Mia")), u.ChildData(u.Child(6, "Max")),
                                                          u.ChildData(u.Child(7, "Eva"))]))
            cfg = konfig.Config(accounts=[acc], birthdays={"a1:7": "01.02."})
            antworten = iter([str(DESIGNS.index("weltraum") + 1), str(FESTIVALS.index("ramadan") + 1), "−1",
                              "05.06.", "gibt es nicht", "-"])
            with mock.patch("builtins.input", side_effect=lambda p="": next(antworten)), contextlib.redirect_stdout(io.StringIO()) as out:
                stundenplan.setup_design(cfg)
            self.assertEqual(("weltraum", "ramadan", -1), (cfg.theme, cfg.festival, cfg.islamicOffset))
            self.assertEqual({"a1:5": "05.06."}, cfg.birthdays)                   # Mia neu, Max ungültig, Eva entfernt
            self.assertIn(stundenplan.texte.SETUP_FORMAT_UNBEKANNT, out.getvalue())

    def test_design_unbekannte_auswahl_heisst_standard_und_kein_fest(self):
        cfg = konfig.Config(theme="weltraum", festival="chanukka")
        antworten = iter(["99", "0"])
        with mock.patch("builtins.input", side_effect=lambda p="": next(antworten)), contextlib.redirect_stdout(io.StringIO()):
            stundenplan.setup_design(cfg)
        self.assertEqual(("standard", ""), (cfg.theme, cfg.festival))

    def test_erstes_einrichten_legt_den_zugang_an(self):
        with sandbox():
            def einrichten(acc):
                acc.server, acc.school, acc.user = SERVER, "gym", "eltern"
                return True
            with mock.patch.object(schluessel, "check_keyring"), mock.patch.object(stundenplan, "setup_account", side_effect=einrichten), \
                    mock.patch.object(widgets, "save_and_reload") as speichern, contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(0, stundenplan.cmd_setup(None))
            self.assertEqual(1, len(speichern.call_args.args[0].accounts))
            self.assertIn(stundenplan.texte.SETUP_FERTIG_ERSTES, out.getvalue())

    def test_erstes_einrichten_ohne_schluesselbund_bricht_ab(self):
        with sandbox(), mock.patch.object(schluessel, "check_keyring", side_effect=schluessel.KeyringError("weg", "fest")), \
                mock.patch.object(widgets, "save_and_reload") as speichern, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(1, stundenplan.cmd_setup(None))
        speichern.assert_not_called()
        self.assertIn(stundenplan.texte.SETUP_KEIN_SCHLUESSELBUND, err.getvalue())

    def test_menue_neu_anzeige_und_kinder(self):
        acc = konfig.Account(id="a1", server=SERVER, school="gym", user="eltern")
        cfg = konfig.Config(accounts=[acc])
        with sandbox():
            abruf.save_state(acc, u.AccountData(children=[u.ChildData(u.Child(5, "Mia Muster"))]))
            neu = konfig.Account(id="a2", server=SERVER, school="gym", user="max")
            eingaben = iter(["a", "20", "k", "Mimi", "n", "q"])

            def ask(prompt, default="", required=False):
                return next(eingaben)
            with mock.patch.object(schluessel, "check_keyring"), mock.patch.object(konfig, "load_config", return_value=cfg), \
                    mock.patch.object(widgets, "save_and_reload"), mock.patch.object(stundenplan, "_ask", side_effect=ask), \
                    mock.patch.object(stundenplan, "_yes", side_effect=[True, False]), \
                    mock.patch.object(stundenplan, "setup_account", side_effect=lambda a: setattr(a, "user", "x") or True), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(0, stundenplan.cmd_setup(None))
            self.assertEqual((True, False, 20), (cfg.shortNames, cfg.showTeacher, cfg.refreshMinutes))
            self.assertEqual({"a1:5": "Mimi"}, cfg.aliases)
            self.assertEqual(["a1", cfg.accounts[1].id], [a.id for a in cfg.accounts])   # „n“ hat einen zweiten Zugang angelegt
