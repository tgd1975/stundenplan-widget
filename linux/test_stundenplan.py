"""Tests für linux/untis.py und linux/stundenplan.py.
Start: python3 -m unittest linux/test_stundenplan.py
Mit laufendem Mock-Server (tools/mock_untis.py) zusätzlich: STUNDENPLAN_MOCK=http://127.0.0.1:8765
"""
import argparse
import atexit
import contextlib
import decimal
import datetime as dt
import hashlib
import io
import json
import os
import re
import secrets
import shutil
import pwd
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from unittest import mock
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Schutz der echten Konfiguration: stundenplan.py rechnet seine Ordner beim Import aus den XDG-Variablen. Sie zeigen
# deshalb VOR dem Import auf einen eigenen, am Ende gelöschten Ordner – kein Test kommt an ~/.config, ~/.cache oder
# ~/.local/share des Benutzers.
TEST_HOME = Path(tempfile.mkdtemp(prefix="stundenplan-test-")).resolve()
atexit.register(shutil.rmtree, TEST_HOME, ignore_errors=True)
for _var, _sub in (("XDG_CONFIG_HOME", "config"), ("XDG_CACHE_HOME", "cache"), ("XDG_DATA_HOME", "data"),
                   ("XDG_RUNTIME_DIR", "run")):
    os.environ[_var] = str(TEST_HOME / _sub)
    (TEST_HOME / _sub).mkdir()

sys.path.insert(0, str(HERE))
import untis as u  # noqa: E402
import stundenplan as sp  # noqa: E402

for _dir in (sp.CONFIG_DIR, sp.CACHE_DIR, sp.DATA_DIR, sp.AUTOSTART_DIR):
    assert _dir.resolve().is_relative_to(TEST_HOME), f"Testlauf abgebrochen: {_dir} liegt nicht im Testordner"
import feste  # noqa: E402
import einstellungen as ui  # noqa: E402  – ohne GTK nur die Texte

sys.path.insert(0, str(HERE.parent / "tools"))
_argv, sys.argv = sys.argv, ["mock_untis"]   # das Modul liest beim Import einen Port aus sys.argv
import mock_untis as mock_daten  # noqa: E402  – nur die Konstanten: Namen, Kennungen, Geburtstage, unbekannte Klasse
sys.argv = _argv

SERVER = mock_daten.FIKTIVER_SERVER                         # fiktiver Server, nur dort geschrieben (SI-7)

GEBURT = mock_daten.GEBURTSTAGE[1234]                      # "2012-03-14"
GEBURT_ZAHL = int(GEBURT.replace("-", ""))                 # 20120314
GEBURT_PUNKT = ".".join(reversed(GEBURT.split("-")))       # "14.03.2012"
GEBURT_JAHR = int(GEBURT[:4])                              # 2012
GEBURT_MIA_PUNKT = ".".join(reversed(mock_daten.GEBURTSTAGE[1235].split("-")))   # "01.01.2015"
GEBURT_SCHALTTAG_PUNKT = ".".join(reversed(mock_daten.GEBURTSTAG_SCHALTTAG.split("-")))   # "29.02.2016"
GEBURT_SCHALTTAG_JAHR = int(mock_daten.GEBURTSTAG_SCHALTTAG[:4])
GEBURT_ELTERN = mock_daten.GEBURTSTAGE[900]

URL_ALLOWED_RELEASE = u.url_allowed   # die Regel des ausgelieferten Codes: nur https://


def _url_allowed_mock(url: str) -> bool:
    """Nur in den Tests: zusätzlich der Mock-Server auf diesem Rechner (SI-5). Im Programm gibt es das nicht."""
    p = urllib.parse.urlsplit(url)
    return URL_ALLOWED_RELEASE(url) or (p.scheme == "http" and p.hostname in ("127.0.0.1", "localhost"))


u.url_allowed = _url_allowed_mock

FIX = HERE.parent / "android" / "app" / "src" / "test" / "resources"
MOCK = os.environ.get("STUNDENPLAN_MOCK")
REAL_CONKY = shutil.which("conky")   # vor sandbox(), die PATH ersetzt


def lessons():
    tt = json.loads((FIX / "timetable.json").read_text("utf-8"))["result"]
    tg = json.loads((FIX / "timegrid.json").read_text("utf-8"))["result"]
    grid = [(d["day"], x["name"], x["startTime"], x["endTime"]) for d in tg for x in d["timeUnits"]]
    return u.apply_timegrid([u.parse_lesson(x) for x in tt], grid)


def alte_conkyrc(text: str, kind: str) -> str:
    """Conky-Datei, wie sie bis 2.x entstand: das Kind in den Kommentaren am Anfang und als -k im Befehl."""
    import shlex
    k = shlex.quote(kind)
    lines = text.split("\n")
    lines[0] += f" ({kind})"
    lines[1] = lines[1].replace(" --position", f" -k {k} --position", 1)
    return re.sub(r"(conky -w \S+)", lambda m: f"{m.group(1)} -k {k}", "\n".join(lines), count=1)


FAKE_SECRET_TOOL = """#!/usr/bin/env python3
import json, os, sys
f = os.environ["FAKE_KEYRING"]
if os.environ.get("FAKE_KEYRING_DOWN"):
    print("Cannot autolaunch D-Bus without X11 $DISPLAY", file=sys.stderr); sys.exit(1)
a = [x for x in sys.argv[1:] if not x.startswith("--")]
d = json.load(open(f)) if os.path.exists(f) else {}
k = "|".join(a[1:])
if a[0] == "store":
    d[k] = sys.stdin.read()
elif a[0] == "lookup":
    if k not in d: sys.exit(1)
    sys.stdout.write(d[k])
elif a[0] == "clear":
    if os.environ.get("FAKE_KEYRING_CLEAR_FAIL"):
        print("Schlüsselbund gesperrt", file=sys.stderr); sys.exit(1)
    d.pop(k, None)
json.dump(d, open(f, "w"))
"""


@contextlib.contextmanager
def sandbox(with_secret_tool=True):
    """Eigene Konfigurations- und Cache-Ordner; secret-tool durch einen Ersatz mit JSON-Datei ersetzt."""
    with tempfile.TemporaryDirectory() as d:
        old = {k: os.environ.get(k) for k in ("PATH", "FAKE_KEYRING", "FAKE_KEYRING_DOWN", "FAKE_KEYRING_CLEAR_FAIL")}
        saved = (sp.CONFIG_DIR, sp.CACHE_DIR, sp.CONFIG_FILE, sp.LEGACY_SECRET_FILE, sp.LOCK_FILE, sp.DATA_DIR,
                 sp.AUTOSTART_DIR)
        bin_dir = Path(d) / "bin"
        bin_dir.mkdir()
        if with_secret_tool:
            tool = bin_dir / "secret-tool"
            tool.write_text(FAKE_SECRET_TOOL.replace("/usr/bin/env python3", sys.executable))
            tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
        os.environ["PATH"] = str(bin_dir)
        os.environ["FAKE_KEYRING"] = str(Path(d) / "keyring.json")
        sp.CONFIG_DIR, sp.CACHE_DIR = Path(d) / "c" / sp.APP, Path(d) / "k" / sp.APP
        sp.CONFIG_FILE, sp.LEGACY_SECRET_FILE = sp.CONFIG_DIR / "config.json", sp.CONFIG_DIR / "password"
        sp.LOCK_FILE = sp.CACHE_DIR / "refresh.lock"
        sp.DATA_DIR, sp.AUTOSTART_DIR = Path(d) / "d" / sp.APP, Path(d) / "c" / "autostart"
        try:
            yield Path(d)
        finally:
            (sp.CONFIG_DIR, sp.CACHE_DIR, sp.CONFIG_FILE, sp.LEGACY_SECRET_FILE, sp.LOCK_FILE, sp.DATA_DIR,
             sp.AUTOSTART_DIR) = saved
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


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
                         "✓ 1 Mitteilung/Nachricht\n\n⚠ Dies ist ein Fehler", u.connection_report(data))
        self.assertEqual("Verbindung OK.\n\nMitteilungen nicht verfügbar – Keine Berechtigung.",
                         u.connection_report(u.AccountData([], [], messagesError="Keine Berechtigung.")))

    def test_gesperrte_bereiche_wie_die_reiter(self):
        """Zwei gesperrte Bereiche stehen in der Reihenfolge der Reiter, nicht des Eintragens; Unbekanntes danach."""
        cd = self.kind()
        cd.errors["absences"] = "A."
        cd.errors["zeug"] = "Z."
        cd.errors["homework"] = "H."
        text = u.connection_report(u.AccountData([cd], []))
        self.assertIn("\n   nicht verfügbar – Hausübungen: H.; Abwesenheiten: A.; zeug: Z.\n", text)

    def test_fenster_sagt_verbinde_und_meldet_fehler_ohne_praefix(self):
        """Status und Fehler im Einstellungsfenster wie auf den anderen Plattformen (GTK läuft hier nicht: Quelltext)."""
        src = (HERE / "einstellungen.py").read_text("utf-8")
        self.assertIn('self.say("Verbinde …", busy=True)', src)
        self.assertNotIn("Teste Verbindung", src)
        self.assertNotIn('self.say(f"Fehler: {err}"', src)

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
        self.assertIn(sp.CRASH_FEHLER, text)
        self.assertIn("ValueError in test_stundenplan.py:", text)   # Typ und Stelle (nur der Dateiname)
        for wort in ("Max", "Muster", "eltern", "gym-musterstadt", SERVER, "/home", ".config", "config.json"):
            self.assertNotIn(wort, text)

    def test_main_faengt_unerwartete_fehler(self):
        err = io.StringIO()
        with sandbox(), mock.patch.object(sp, "cmd_list_widgets", side_effect=lambda a: self._wirf()), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(1, sp.main(["list-widgets"]))
        self._pruefe(err.getvalue())

    def test_excepthook_gibt_nur_typ_und_stelle_aus(self):
        err = io.StringIO()
        try:
            self._wirf()
        except ValueError as e:
            with contextlib.redirect_stderr(err):
                sp.excepthook(type(e), e, e.__traceback__)
        self._pruefe(err.getvalue())

    def test_thread_wirft_nur_typ_und_stelle(self):
        """Fehler in Threads laufen über threading.excepthook (nicht sys.excepthook): hier der Thread „widgets-tauschen“."""
        err = io.StringIO()
        with mock.patch.object(threading, "excepthook", sp.thread_excepthook), contextlib.redirect_stderr(err):
            t = threading.Thread(target=self._wirf, name="widgets-tauschen")
            t.start()
            t.join()
        self._pruefe(err.getvalue())
        self.assertNotIn("widgets-tauschen", err.getvalue())

    def test_thread_mit_systemexit_bleibt_still(self):
        err = io.StringIO()
        with mock.patch.object(threading, "excepthook", sp.thread_excepthook), contextlib.redirect_stderr(err):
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
        with mock.patch.object(sys, "unraisablehook", sp.unraisablehook), contextlib.redirect_stderr(err):
            Aufraeumen()   # sofort freigegeben: __del__ wirft, der Haken bekommt es
        self._pruefe(err.getvalue())
        self.assertNotIn("Aufraeumen", err.getvalue())

    def test_einstellungsfenster_setzt_alle_haken(self):
        with mock.patch.object(sys, "excepthook", sys.excepthook), mock.patch.object(threading, "excepthook", threading.excepthook), \
                mock.patch.object(sys, "unraisablehook", sys.unraisablehook), mock.patch.object(ui, "Gtk", None), \
                mock.patch.object(ui, "open_terminal_setup", return_value=0):
            ui.main([])
            self.assertIs(sp.excepthook, sys.excepthook)
            self.assertIs(sp.thread_excepthook, threading.excepthook)
            self.assertIs(sp.unraisablehook, sys.unraisablehook)

    def test_programm_setzt_alle_haken_im_main_block(self):
        src = (HERE / "stundenplan.py").read_text("utf-8")
        self.assertIn('if __name__ == "__main__":\n    install_hooks()', src)

    def test_strg_c_bleibt_still(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            sp.excepthook(KeyboardInterrupt, KeyboardInterrupt(), None)
        self.assertEqual("", err.getvalue())


class Keyring(unittest.TestCase):
    ACC = sp.Account("a1", SERVER, "gym-musterstadt", "eltern")

    def test_store_and_load(self):
        with sandbox():
            sp.store_password(self.ACC, "geheim")
            self.assertEqual("geheim", sp.load_password(self.ACC))
            self.assertFalse(sp.LEGACY_SECRET_FILE.exists())
            sp.delete_password(self.ACC)
            self.assertEqual("", sp.load_password(self.ACC))

    def test_no_secret_tool_stores_nothing(self):
        with sandbox(with_secret_tool=False):
            with self.assertRaises(sp.KeyringError):
                sp.store_password(self.ACC, "geheim")
            with self.assertRaises(sp.KeyringError):
                sp.check_keyring()
            self.assertFalse(sp.CONFIG_DIR.exists())

    def test_keyring_without_snap_environment(self):
        """Aus einem Snap gestartet (VS Code) fände libsecret mit SNAP_NAME unser Passwort nicht."""
        with sandbox(), mock.patch.dict(os.environ, {"SNAP_NAME": "code", "SNAP": "/snap/code/1"}):
            tool = Path(os.environ["PATH"]) / "secret-tool"
            tool.write_text(tool.read_text().replace("import json, os, sys\n",
                                                     "import json, os, sys\nassert 'SNAP_NAME' not in os.environ\n"))
            sp.store_password(self.ACC, "geheim")
            self.assertEqual("geheim", sp.load_password(self.ACC))
            self.assertNotIn("SNAP_NAME", sp.host_env())
            self.assertEqual(os.environ["PATH"], sp.host_env()["PATH"])

    def test_keyring_down_stores_nothing(self):
        with sandbox():
            os.environ["FAKE_KEYRING_DOWN"] = "1"
            with self.assertRaises(sp.KeyringError):
                sp.store_password(self.ACC, "geheim")
            with self.assertRaises(sp.KeyringError):
                sp.load_password(self.ACC)
            self.assertFalse(sp.CONFIG_DIR.exists())

    def test_legacy_file_moves_into_keyring(self):
        other = sp.Account("a2", SERVER, "gym-musterstadt", "max")
        with sandbox():
            sp.CONFIG_DIR.mkdir(parents=True)
            sp.LEGACY_SECRET_FILE.write_text(json.dumps({self.ACC.secret_key: "alt", other.secret_key: "alt2"}))
            self.assertEqual("alt", sp.load_password(self.ACC))
            self.assertEqual({other.secret_key: "alt2"}, json.loads(sp.LEGACY_SECRET_FILE.read_text()))
            self.assertEqual("alt2", sp.load_password(other))
            self.assertFalse(sp.LEGACY_SECRET_FILE.exists())
            self.assertEqual("alt", sp.load_password(self.ACC))   # jetzt aus dem Schlüsselbund

    def test_legacy_file_stays_while_keyring_down(self):
        with sandbox():
            sp.CONFIG_DIR.mkdir(parents=True)
            sp.LEGACY_SECRET_FILE.write_text(json.dumps({"key": self.ACC.secret_key, "password": "alt"}))
            os.environ["FAKE_KEYRING_DOWN"] = "1"
            with self.assertRaises(sp.KeyringError):
                sp.load_password(self.ACC)
            self.assertTrue(sp.LEGACY_SECRET_FILE.exists())

    def test_refresh_without_password_does_not_log_in(self):
        with sandbox():
            data = sp.refresh_account(self.ACC)   # Server nicht erreichbar: würde sonst einen Netzfehler melden
            self.assertIn("Kein Passwort im Schlüsselbund", data.error)
            self.assertEqual(0, data.errorCode)   # kein -8504: Abruf wird später erneut versucht
            self.assertTrue(sp.needs_refresh(sp.Config(), data) or data.fetchedAt == 0)


class DayLogic(unittest.TestCase):
    L = lessons()

    def at(self, *a):
        return u.pick_day(self.L, dt.datetime(*a))

    def test_morning_today(self):
        v = self.at(2026, 11, 30, 7, 0)
        self.assertTrue(v.is_today); self.assertEqual(5, len(v.lessons))

    def test_switch_after_last_lesson(self):
        self.assertTrue(self.at(2026, 11, 30, 15, 29).is_today)
        self.assertEqual(("Morgen", "Di, 01.12."), (self.at(2026, 11, 30, 15, 30).title, self.at(2026, 11, 30, 15, 30).date_text))

    def test_cancelled_last_lesson_ignored(self):
        self.assertEqual("Morgen", self.at(2026, 12, 3, 11, 20).title)

    def test_friday_to_monday(self):
        self.assertEqual("Montag", self.at(2026, 12, 4, 12, 25).title)

    def test_merge_and_changes(self):
        mo = self.at(2026, 11, 30, 7, 0).lessons
        self.assertEqual(("1", "2", 800, 930), (mo[0].periodFrom, mo[0].periodTo, mo[0].start, mo[0].end))
        self.assertEqual((71, "8b"), (mo[0].classId, mo[0].className))
        self.assertTrue(mo[1].cancelled and mo[2].roomChanged)


class Parsing(unittest.TestCase):
    def test_dates_and_times(self):
        for v in (20261207, "20261207", "2026-12-07", "2026-12-07T08:00", "2026-12-07T08:00:00+01:00"):
            self.assertEqual(20261207, u.parse_date(v), v)
        self.assertEqual(0, u.parse_date(None))
        for v, want in ((745, 745), ("0745", 745), ("07:45", 745), ("2026-12-07T07:45", 745)):
            self.assertEqual(want, u.parse_time(v))

    def test_html(self):
        self.assertEqual("Wegen der Lehrerkonferenz ist frei.", u.strip_html("<p>Wegen der <b>Lehrerkonferenz</b> ist frei.</p>"))

    def test_anonymize(self):
        a = u.anonymize({"status": "CANCELLED", "displayName": "Max Muster", "date": "2026-12-07", "id": 5, "items": list(range(5))})
        self.assertEqual("CANCELLED", a["status"]); self.assertTrue(a["displayName"].startswith("<Text"))
        self.assertEqual("2026-12-07", a["date"]); self.assertEqual(1, a["id"]); self.assertEqual(4, len(a["items"]))

    def test_overview_order(self):
        today = dt.date(2026, 12, 7)
        cd = u.ChildData(u.Child(1, "Max Muster"))
        cd.lessons = [u.Lesson(20261207, 800, 845, "M", "Mathe", code="cancelled", periodFrom="1", periodTo="1"),
                      u.Lesson(20261207, 845, 930, "D", "Deutsch")]
        cd.exams = [u.Exam(1, 20261209, 800, 930, "Mathe", "Schularbeit")]
        cd.homework = [u.Homework(1, "Englisch", 20261208, text="Vokabeln"),
                       u.Homework(2, "Bio", 20261208, completed=True)]
        cd.classreg = [u.ClassregItem("entry", 20261204, title="Hausübung vergessen", subject="Deutsch")]
        msgs = [u.Message(1, "message", 20261206, subject="Elternabend", unread=True),
                u.Message(2, "message", 20261201, subject="alt", unread=False)]
        items = u.overview([cd], msgs, dt.datetime(2026, 12, 7, 7, 0))
        kinds = [i.kind for i in items]
        self.assertEqual(["message", "cancel", "homework", "exam", "entry"], kinds)
        self.assertEqual("Klassenbucheintrag", items[-1].title)
        self.assertIn("1. Std", items[1].title)

    def test_classreg_view_separates_entries_and_absences(self):
        today = dt.date(2026, 12, 7)
        cr = [u.ClassregItem("entry", 20261201), u.ClassregItem("absence", 20261204, 800),
              u.ClassregItem("late", 20261204, 1000), u.ClassregItem("entry", 20261001)]
        self.assertEqual([20261201], [c.date for c in u.classreg_view(cr, today)])
        self.assertEqual([1000, 800], [c.start for c in u.classreg_view(cr, today, entries=False)])

    def test_messages_view(self):
        today = dt.date(2026, 11, 30)
        ms = [u.Message(30, "message", 20261121, 800, "Wandertag"), u.Message(1, "news", 20261130, subject="Schulfrei"),
              u.Message(31, "message", 20261129, 1015, "Elternabend", unread=True),
              u.Message(31, "message", 20261129, 1015, "Elternabend", unread=True),   # aus dem zweiten Zugang
              u.Message(20, "message", 20261001, 800, "Alt und gelesen"),
              u.Message(19, "message", 20260901, 800, "Alt, ungelesen", unread=True)]
        self.assertEqual(["Schulfrei", "Elternabend", "Wandertag", "Alt, ungelesen"],
                         [m.subject for m in u.messages_view(ms, today)])


NOW = dt.datetime(2026, 11, 30, 9, 0)


def demo(max_errors=None, messages_error="", second_account=False):
    """Eltern-Zugang mit Max (Eintrag, offene Abwesenheit) und Mia (nichts); Mitteilungen wie im Android-Test."""
    max_ = u.ChildData(u.Child(1234, "Max Muster", 71, "8b"), errors=dict(max_errors or {}))
    max_.classreg = [u.ClassregItem("entry", 20261126, title="Hausübung vergessen", text="Mathe-HÜ fehlt",
                                    subject="Deutsch"),
                     u.ClassregItem("absence", 20261125, 800, 1310, title="Krankheit", status="offen", excused=False)]
    mia = u.ChildData(u.Child(1235, "Mia Muster", 52, "5a"))
    msgs = [u.Message(1, "news", 20261130, subject="Schulfrei", preview="Lehrerkonferenz"),
            u.Message(31, "message", 20261129, 1015, "Elternabend", "Schmidt", "Liebe Eltern", unread=True),
            u.Message(30, "message", 20261121, 800, "Wandertag", "Direktion", "Schuhe"),
            u.Message(20, "message", 20261001, 800, "Alt und gelesen", "Direktion"),
            u.Message(19, "message", 20260901, 800, "Alt, ungelesen", "Direktion", unread=True)]
    cfg = sp.Config(accounts=[sp.Account("a1", SERVER, "gym-musterstadt", "eltern")])
    states = {"a1": u.AccountData([max_, mia], msgs, messagesError=messages_error)}
    if second_account:
        cfg.accounts.append(sp.Account("a2", SERVER, "gym-musterstadt", "max"))
        states["a2"] = u.AccountData([], [], messagesError="Keine Berechtigung.")
    return cfg, states


class Sections(unittest.TestCase):
    """Klassenbucheinträge, Abwesenheiten und Mitteilungen als eigene Widgets; Bereiche des Sammel-Widgets."""

    def plain(self, widget, kid="alle", tabs=None, **kw):
        cfg, states = demo(**kw)
        return sp.render_plain(cfg, states, widget, kid, NOW, tabs).replace("\n", " ")   # Hinweise sind umbrochen

    def test_classreg_and_absences_separate(self):
        c = self.plain("classreg", "max")
        self.assertIn("Klassenbucheinträge", c); self.assertIn("Hausübung vergessen", c); self.assertIn("Deutsch", c)
        self.assertNotIn("Abwesend", c)
        a = self.plain("absences", "max")
        self.assertIn("Abwesenheiten", a); self.assertIn("Abwesend: Krankheit", a); self.assertIn("offen", a)
        self.assertIn("08:00–13:10", a); self.assertNotIn("Hausübung vergessen", a)
        cfg, states = demo()
        raw = sp.render(cfg, states, "absences", "max", NOW)
        self.assertIn("${color2}▍", raw)                  # nicht entschuldigt: rot
        self.assertIn("Keine Abwesenheiten in den letzten 30 Tagen.", self.plain("absences", "mia"))
        self.assertIn("Keine Klassenbucheinträge in den letzten 30 Tagen.", self.plain("classreg", "mia"))
        # Fehler nur im betroffenen Bereich
        err = {"absences": "Keine Berechtigung."}
        self.assertIn("⚠ Abwesenheiten: Keine Berechtigung.", self.plain("absences", "max", max_errors=err))
        self.assertNotIn("⚠", self.plain("classreg", "max", max_errors=err))

    def test_classreg_not_offered_is_no_error(self):
        """-32601 bei getClassregEvents: ruhiger Hinweis statt ⚠ und ohne „keine Einträge“."""
        err = {"classreg": u.CLASSREG_NOT_OFFERED}
        for widget in ("classreg", "all"):
            c = self.plain(widget, "max", max_errors=err)
            self.assertIn(u.CLASSREG_NOT_OFFERED, c)
            self.assertNotIn("⚠", c)
            self.assertNotIn("Keine Klassenbucheinträge", c)

    def test_combined_chosen_tabs(self):
        self.assertEqual(["classreg", "absences", "messages"],
                         sp.shown_tabs(["messages", "absences", "classreg", "quatsch"]))
        self.assertEqual(list(u.SECTIONS), sp.shown_tabs([]))
        self.assertEqual(list(u.SECTIONS), sp.shown_tabs(["quatsch"]))
        self.assertEqual(["classreg", "absences"], sp.parse_tabs("abwesenheiten, klassenbuch"))
        s = self.plain("all", "max", tabs=["messages", "absences", "classreg"])
        self.assertLess(s.index("Klassenbucheinträge"), s.index("Abwesenheiten"))
        self.assertLess(s.index("Abwesenheiten"), s.index("Mitteilungen"))
        for gone in ("Stundenplan", "Hausübungen", "Tests"):
            self.assertNotIn(gone, s)
        self.assertIn("Elternabend", s); self.assertIn("Abwesend: Krankheit", s)
        full = self.plain("all", "max")                  # alte Konfiguration ohne Bereiche: alle
        for title in ("Stundenplan", "Hausübungen", "Tests", "Klassenbucheinträge", "Abwesenheiten", "Mitteilungen"):
            self.assertIn(title, full)
        e = self.plain("all", "max", tabs=["messages"], messages_error="Keine Berechtigung.")
        self.assertIn("⚠ Mitteilungen: Keine Berechtigung.", e)

    def test_list_cut_rule(self):
        """Sammelwidget als Liste: Stundenplan ganz, sonst höchstens 3 und „+ N weitere“ – dasselbe Beispiel in Kotlin,
        Swift und C#."""
        self.assertEqual((8, 0), u.list_cut("timetable", 8))
        self.assertEqual((3, 2), u.list_cut("homework", 5))
        self.assertEqual((3, 0), u.list_cut("exams", 3))
        self.assertEqual((2, 0), u.list_cut("classreg", 2))
        self.assertEqual((3, 1), u.list_cut("messages", 4))
        self.assertEqual((0, 0), u.list_cut("absences", 0))
        self.assertEqual("+ 2 weitere", u.more_text(2))

    def test_combined_list_cuts_with_more_line(self):
        s = self.plain("all", "max")                    # Mitteilungen: 4 Einträge, drei gezeigt
        self.assertIn("+ 1 weitere", s)
        self.assertEqual(1, s.count("weitere"))          # Max hat sonst höchstens drei Einträge je Bereich
        self.assertNotIn("Alt, ungelesen", s)
        self.assertIn("Alt, ungelesen", self.plain("messages"))   # eigenes Widget zeigt alles

    def test_combined_fixed_height_folds_headings(self):
        """Feste Höhe im Sammelwidget: Überschrift fällt mit ihrem letzten Eintrag weg, am Ende EINE Zeile
        „+ N weitere“, die auch die schon auf drei gekürzten Einträge zählt."""
        import re
        cfg, states = demo()

        def lines(height):
            txt = sp.render(cfg, states, "all", "max", NOW, rotate=10 ** 9, height=height)
            txt = re.sub(r"\$\{[^}]*\}", "", txt)
            return [ln for ln in txt.splitlines() if ln.strip()]
        voll = lines(0)
        self.assertIn("+ 1 weitere", voll)               # Mitteilungen: 4 Einträge, drei gezeigt
        z = lines(330)                                   # nur der erste Eintrag der Klassenbucheinträge passt
        self.assertEqual(1, sum("weitere" in ln for ln in z))
        self.assertEqual("+ 5 weitere", z[-1])           # 4 weggelassen + 1 schon gekürzt, am Ende
        self.assertIn("Klassenbucheinträge", z)
        self.assertNotIn("Abwesenheiten", z); self.assertNotIn("Mitteilungen", z)   # Überschriften fallen mit weg
        self.assertIn("Hausübung vergessen", " ".join(z))
        self.assertNotIn("Krankheit", " ".join(z))
        k = lines(250)                                   # kein Eintrag passt: auch Klassenbuch ohne Überschrift
        self.assertEqual("+ 6 weitere", k[-1])
        self.assertNotIn("Klassenbucheinträge", k)
        self.assertIn("Hausübungen", k)                  # Bereich ohne Einträge behält Überschrift und Hinweis

    def test_messages_widget(self):
        cfg, states = demo()
        s = sp.render_plain(cfg, states, "messages", "alle", NOW)
        titles = ["Schulfrei", "Elternabend", "Wandertag", "Alt, ungelesen"]
        self.assertEqual(sorted(titles, key=s.index), titles)
        self.assertNotIn("Alt und gelesen", s)
        self.assertIn("★ Schulfrei", s); self.assertIn("✉ Elternabend", s)
        self.assertNotIn("Max", s)                       # alle zusammen: keine Kinderzeile, kein Wechsel
        self.assertNotIn("1/2", s)
        raw = sp.render(cfg, states, "messages", "alle", NOW)
        line = {t: next(ln for ln in raw.splitlines() if t in ln) for t in titles}
        self.assertIn("${color4}▍", line["Schulfrei"]); self.assertIn("${color4}▍", line["Elternabend"])
        self.assertNotIn("▍", line["Wandertag"])         # gelesen: ohne Balken, Symbol grau
        self.assertIn("${color1}✉", line["Wandertag"])
        self.assertIn("gestern", line["Elternabend"]); self.assertIn("Schmidt", line["Elternabend"])
        self.assertIn("Mia", sp.render_plain(cfg, states, "messages", "mia", NOW))
        e = self.plain("messages", messages_error="Keine Berechtigung.")
        self.assertIn("⚠ Mitteilungen: Keine Berechtigung.", e)
        cfg, states = demo(second_account=True)
        states["a1"].messages = []
        e = sp.render_plain(cfg, states, "messages", "alle", NOW).replace("\n", " ")
        self.assertIn("⚠ Mitteilungen: max: Keine Berechtigung.", e)
        self.assertNotIn("Keine Mitteilungen", e)       # Fehler statt Leertext
        states["a2"].error = "Netzfehler"                # Zugang mit allgemeinem Fehler zählt nicht
        e = sp.render_plain(cfg, states, "messages", "alle", NOW).replace("\n", " ")
        self.assertNotIn("⚠ Mitteilungen", e); self.assertIn("Keine Mitteilungen in den letzten 30 Tagen.", e)
        self.assertIn("⚠ max: Netzfehler", e)

    def test_sammel_tabs_in_conky_file(self):
        with sandbox():
            with mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""}):
                cfg = sp.Config()
                w = sp.add_widget(cfg, "sammel", tabs=["messages", "classreg"])
                self.assertIn("--bereiche classreg,messages --name", w.file.read_text())
                self.assertEqual(["classreg", "messages"], sp._read_conkyrc(w.name, w.file).tabs)
                self.assertEqual(["classreg", "messages"], sp.load_config().widgets[0].tabs)
                sp.update_widget(cfg, w, tabs=[])
                self.assertNotIn("--bereiche", w.file.read_text())
                t = sp.add_widget(cfg, "tests", tabs=["classreg"])   # nur beim Sammel-Widget
                self.assertNotIn("--bereiche", t.file.read_text())
                with contextlib.redirect_stdout(io.StringIO()):
                    sp.main(["add-widget", "sammel", "--bereiche", "abwesenheiten,mitteilungen", "--name", "s2"])
                self.assertEqual(["absences", "messages"],
                                 next(x for x in sp.load_config().widgets if x.name == "s2").tabs)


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

    def test_color_theme_in_conky_file(self):
        w = sp.Widget("uebersicht")
        with mock.patch.object(sp, "load_config", return_value=sp.Config(theme="ozean")):
            self.assertIn("own_window_colour = '0A2231'", sp.conky_text(w))
            self.assertIn("color4 = '4FD8E8'", sp.conky_text(w))
            w.theme = "hell"
            self.assertIn("own_window_colour = 'ECFAFC'", sp.conky_text(w))
        with mock.patch.object(sp, "load_config", return_value=sp.Config(theme="goth")):   # auch "hell" bleibt schwarz
            self.assertIn("own_window_colour = '000000'", sp.conky_text(w))
            self.assertIn("default_color = 'EAEDF3'", sp.conky_text(w))

    def test_season_in_conky_file(self):
        w = sp.Widget("uebersicht")
        with mock.patch.object(sp, "load_config", return_value=sp.Config(theme="saisonal")):
            for day, bg, accent in (("2027-01-18", "122637", "DDF4FF"), ("2027-07-05", "2A2406", "FFDA45")):
                with mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": f"{day} 09:55"}):
                    self.assertIn(f"own_window_colour = '{bg}'", sp.conky_text(w))
                    self.assertIn(f"color4 = '{accent}'", sp.conky_text(w))

    def test_new_season_restarts_free_widget(self):   # Conky liest Farben nur beim Start
        w = sp.Widget("uebersicht")
        cfg = sp.Config(theme="saisonal", layout="frei", widgets=[w])
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(sp, "load_config", return_value=cfg), \
                mock.patch.object(sp, "DATA_DIR", Path(tmp)), mock.patch.object(sp, "AUTOSTART_DIR", Path(tmp)), \
                mock.patch.object(sp, "restart_widgets") as restart:
            with mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": "2027-02-28 23:00"}):
                sp.write_widget(w)
                sp.recolor_widget(cfg, w.name)
                restart.assert_not_called()
            with mock.patch.dict("os.environ", {"STUNDENPLAN_NOW": "2027-03-01 07:00"}):
                sp.recolor_widget(cfg, w.name)
                restart.assert_called_once_with([w.file])
                self.assertIn("own_window_colour = '132818'", w.file.read_text("utf-8"))

    def test_palettes_follow_tokens(self):
        tokens = json.loads((Path(__file__).resolve().parent.parent / "docs/gestaltung/tokens.json").read_text("utf-8"))
        templates = tokens["templates"]["palettes"]
        self.assertEqual(list(feste.COLOR_THEMES), list(templates))
        for key, t in templates.items():
            self.assertEqual(feste.COLOR_THEMES[key], t["name"])
            for palette, mode in zip(feste.PALETTES[key], ("dark", "light")):
                self.assertEqual((t[mode]["bg"], t[mode]["accent"]), (f"#{palette.bg.lower()}", f"#{palette.accent.lower()}"))
        for key in feste.SEASONS:
            for palette, mode in zip(feste.PALETTES[key], ("dark", "light")):
                t = tokens["seasonal"]["palettes"][key][mode]
                self.assertEqual((t["bg"], t["accent"]), (f"#{palette.bg.lower()}", f"#{palette.accent.lower()}"))
        for key in ("weihnachten", "chanukka", "ramadan", "zuckerfest", "geburtstag", "neujahr"):   # Feste (Standard: TD-18)
            for palette, mode in zip(feste.PALETTES[key], ("dark", "light")):
                t = tokens["seasonal"]["palettes"][key][mode]
                self.assertEqual((t["bg"], t["accent"]), (f"#{palette.bg.lower()}", f"#{palette.accent.lower()}"), (key, mode))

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

    def test_advent(self):
        self.assertEqual(dt.date(2026, 11, 29), feste.advent_sunday(2026, 1))
        self.assertEqual(dt.date(2026, 12, 20), feste.advent_sunday(2026, 4))

    def test_one_festival(self):
        self.assertEqual("standard", self.at("2026-12-24 10:00", feste.ThemeSettings()).key)
        self.assertEqual("winter", self.at("2026-12-24 10:00", feste.ThemeSettings("saisonal")).key)   # kein Fest gewählt
        h = self.at("2026-12-06 10:00", self.HANUKKAH)
        self.assertEqual(("chanukka", 2), (h.key, h.candles))
        self.assertEqual("winter", self.at("2026-12-04 15:00", self.HANUKKAH).key)   # Chanukka erst ab dem Abend
        self.assertEqual(1, self.at("2026-12-04 17:00", self.HANUKKAH).candles)
        self.assertEqual("winter", self.at("2026-12-24 10:00", self.HANUKKAH).key)   # kein Weihnachten bei Chanukka
        self.assertEqual(("chanukka", 2), (self.at("2027-12-26 10:00", self.HANUKKAH).key, self.at("2027-12-26 10:00", self.HANUKKAH).candles))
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

    def test_config_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp, "config.json")
            f.write_text(json.dumps({"accounts": [], "theme": "saisonal", "festivals": ["zuckerfest", "ramadan"]}), "utf-8")
            with mock.patch.object(sp, "CONFIG_FILE", f):
                cfg = sp.load_config()
            self.assertEqual("ramadan", cfg.festival)
            self.assertFalse(hasattr(cfg, "festivals"))

    def test_birthday_formats(self):
        self.assertEqual((6, 12, 0), feste.parse_birthday("6.12"))
        self.assertIsNone(feste.parse_birthday("31.02."))
        hits = feste.birthday_today([("Mia", GEBURT_SCHALTTAG_PUNKT)], dt.date(2027, 2, 28))   # kein 29.02.: der Vortag
        self.assertEqual([("Mia", 2027 - GEBURT_SCHALTTAG_JAHR)], hits)

    def test_all_ornaments_exist(self):
        for n in ["winter", "fruehling", "sommer", "herbst", "weihnachten", "ramadan", "zuckerfest", "geburtstag", "neujahr"] + [f"chanukka{i}" for i in range(1, 9)] + [f"advent{i}" for i in range(1, 5)] + ["krippe", "engel", "stern", "stiefel"] + list(feste.ADVENT_MOTIVE) + list(feste.RAMADAN_MOTIVE) + list(feste.ZUCKERFEST_MOTIVE):
            self.assertIsNotNone(sp.decor_path(n), n)


class HttpsOnly(unittest.TestCase):
    """SI-5: http:// wird abgelehnt – im ausgelieferten Code ohne jede Ausnahme (RFB-15)."""

    def setUp(self):
        patcher = mock.patch.object(u, "url_allowed", URL_ALLOWED_RELEASE)   # die Regel ohne den Ersatz der Tests
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_http_server_rejected(self):
        for server in (f"http://{SERVER}", f"HTTP://{SERVER}", f"ftp://{SERVER}",
                       f"http://127.0.0.1@{SERVER}", "http://10.0.2.2:8765", "http://127.0.0.1:8765",
                       "http://localhost:8765"):
            with self.assertRaises(u.UntisError, msg=server) as e:
                u.Session(server, "gym-musterstadt")
            self.assertIn("https://", str(e.exception))
            with self.assertRaises(u.UntisError, msg=server):
                u._http("POST", server + "/x", {}, b"")

    def test_no_switch_for_local_http(self):
        self.assertFalse(hasattr(u, "ALLOW_LOCAL_HTTP"))
        self.assertEqual(f"https://{SERVER}", u.Session(SERVER, "gym-musterstadt").base)

class TerminalSetup(unittest.TestCase):
    """SI-2: Scheitert das Speichern, bleibt der Zugang beim Ändern, wie er war."""

    def test_change_only_when_saved(self):
        for saved, user in ((False, "alt"), (True, "neu")):
            cfg = sp.Config(accounts=[sp.Account(id="a1", server=SERVER, school="demo", user="alt")])
            written = []

            def setup_account(acc):
                acc.user = "neu"
                return saved

            with mock.patch.object(sp, "check_keyring"), mock.patch.object(sp, "load_config", return_value=cfg), \
                    mock.patch.object(sp, "save_config", side_effect=lambda c: written.append(c.accounts[0].user)), \
                    mock.patch.object(sp, "setup_account", side_effect=setup_account), \
                    mock.patch.object(sp, "_ask", side_effect=["ä", "1", "q"]), \
                    contextlib.redirect_stdout(io.StringIO()):
                sp.cmd_setup(None)
            self.assertEqual([user, user], written)


class PrivateFiles(unittest.TestCase):
    """SI-6: Ordner 0700, Dateien 0600, unabhängig von der umask."""

    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o000))

    def mode(self, p: Path) -> int:
        return stat.S_IMODE(p.stat().st_mode)

    def test_new_files(self):
        acc = sp.Account("a1", SERVER, "gym-musterstadt", "eltern")
        with sandbox():
            sp.save_config(sp.Config(accounts=[acc]))
            sp.save_state(acc, u.AccountData())
            sp.refresh_all(sp.Config())
            self.assertEqual([0o700, 0o700], [self.mode(sp.CONFIG_DIR), self.mode(sp.CACHE_DIR)])
            self.assertEqual([0o600, 0o600], [self.mode(sp.CONFIG_FILE), self.mode(sp.state_file(acc))])
            sp.write_private(sp.LOCK_FILE, "1")
            self.assertEqual(0o600, self.mode(sp.LOCK_FILE))

    def test_lock_files(self):
        with sandbox(), mock.patch.object(sp, "restart_widgets"):
            cfg = sp.Config()
            sp.add_widget(cfg, "uebersicht")
            sp.set_layout(cfg, "spalte", "rechts")
            sp._swap([], sp.CACHE_DIR / "tausch.lock")
            for name in ("layout.lock", "tausch.lock"):
                self.assertEqual(0o600, self.mode(sp.CACHE_DIR / name), name)

    def test_existing_files_are_tightened(self):
        with sandbox():
            for p in (sp.CONFIG_FILE, sp.CACHE_DIR / "state-a1.json"):
                p.parent.mkdir(parents=True)
                p.write_text("{}")
                self.assertEqual(0o666, self.mode(p))
            with contextlib.redirect_stdout(io.StringIO()):
                sp.main(["list-widgets"])
            self.assertEqual([0o700, 0o600], [self.mode(sp.CONFIG_DIR), self.mode(sp.CONFIG_FILE)])
            self.assertEqual([0o700, 0o600], [self.mode(sp.CACHE_DIR), self.mode(sp.CACHE_DIR / "state-a1.json")])

    def test_rechtefehler_nennt_weder_pfad_noch_text(self):
        """SI-7: Die Meldung auf der Konsole ist fest – kein Pfad mit dem Benutzernamen, kein Text der Ausnahme."""
        with sandbox():
            sp.CONFIG_DIR.mkdir(parents=True)
            (sp.CONFIG_DIR / "max-gym-musterstadt.json").write_text("{}")
            err = io.StringIO()
            with mock.patch.object(Path, "chmod", side_effect=PermissionError(1, "Operation not permitted: max")), \
                    contextlib.redirect_stderr(err):
                sp.secure_existing()
            self.assertIn(sp.SECURE_FEHLER, err.getvalue())
            for wort in ("max", "gym-musterstadt", str(sp.CONFIG_DIR), "Operation"):
                self.assertNotIn(wort, err.getvalue().replace("Dateien", ""))


FAKE_CURL = """#!/bin/sh
out="" proto="" tls=""
while [ $# -gt 0 ]; do
  case "$1" in -o) out=$2; shift 2;; --proto) proto=$2; shift 2;; --tlsv1.2) tls=1; shift;; -*) shift;; *) url=$1; shift;; esac
done
# ohne diese Optionen folgte curl auch einer Weiterleitung auf http:// (SI-5)
[ "$proto" = "=https" ] && [ -n "$tls" ] || exit 2
case "$url" in *api.github.com*) f=$FAKE_SITE/release.json;; *) f=$FAKE_SITE/${url##*/};; esac
[ -f "$f" ] || exit 22
if [ -n "$out" ]; then cat "$f" > "$out"; else cat "$f"; fi
"""


class Installer(unittest.TestCase):
    """SI-9: get.sh installiert nur mit bestandener Prüfsumme."""

    def run_get(self, sums="richtig", sha256sum=True, curl=True, apt=False):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            bin_dir, site = d / "bin", d / "site"
            bin_dir.mkdir()
            site.mkdir()
            tools = ["sh", "cat", "grep", "head", "sed", "mktemp", "rm", "tar", "gzip", "id"]
            for t in tools + (["sha256sum"] if sha256sum else []):
                (bin_dir / t).symlink_to(shutil.which(t))
            (bin_dir / "python3").symlink_to(sys.executable)
            scripts = [("conky", "#!/bin/sh\n"), ("secret-tool", "#!/bin/sh\n"),
                       ("wget", f"#!/bin/sh\necho \"$@\" >> '{d}/wget'\n")]
            if curl:
                scripts.append(("curl", FAKE_CURL))
            if apt:
                # apt-get legt curl an, wenn es verlangt wird
                (d / "curl").write_text(FAKE_CURL)
                (d / "curl").chmod(0o755)
                scripts += [("sudo", '#!/bin/sh\nexec "$@"\n'),
                            ("apt-get", f"#!/bin/sh\ncase \" $* \" in *' curl '*) "
                                        f"{shutil.which('cp')} '{d}/curl' '{bin_dir}/curl';; esac\n")]
            for name, body in scripts:
                (bin_dir / name).write_text(body)
                (bin_dir / name).chmod(0o755)
            pkg = "stundenplan-widget-linux-9.9.9"
            (d / pkg / "linux").mkdir(parents=True)
            (d / pkg / "linux" / "install.sh").write_text(f"echo installiert > '{d}/installiert'\n")
            subprocess.run(["tar", "-C", d, "-czf", site / f"{pkg}.tar.gz", pkg], check=True)
            (site / "release.json").write_text(
                f'{{"browser_download_url": "https://example.invalid/dl/{pkg}.tar.gz"}}\n')
            if sums:
                digest = hashlib.sha256((site / f"{pkg}.tar.gz").read_bytes()).hexdigest()
                (site / "SHA256SUMS.txt").write_text(f"{digest if sums == 'richtig' else '0' * 64}  {pkg}.tar.gz\n")
            r = subprocess.run([shutil.which("sh"), HERE / "get.sh"], capture_output=True, text=True,
                               env={"PATH": str(bin_dir), "FAKE_SITE": str(site), "HOME": str(d)},
                               start_new_session=True, stdin=subprocess.DEVNULL)
            self.assertFalse((d / "wget").exists(), "get.sh darf nie mit wget laden (SI-5)")
            return r.returncode, r.stdout + r.stderr, (d / "installiert").exists()

    def test_with_matching_checksum(self):
        code, out, installed = self.run_get()
        self.assertEqual((0, True), (code, installed), out)

    def test_aborts_without_checksum(self):
        for kwargs, message in ((dict(sums=None), "ließ sich nicht laden"), (dict(sums="falsch"), "stimmt nicht"),
                                (dict(sha256sum=False), "sha256sum fehlt")):
            code, out, installed = self.run_get(**kwargs)
            self.assertEqual((1, False), (code, installed), out)
            self.assertIn(message, out)

    def test_installs_curl_instead_of_loading_with_wget(self):
        code, out, installed = self.run_get(curl=False, apt=True)
        self.assertEqual((0, True), (code, installed), out)
        code, out, installed = self.run_get(curl=False)
        self.assertEqual((1, False), (code, installed), out)
        self.assertIn("curl", out)


OLD_CONKYRC = """conky.config = {
    alignment = 'top_right',
    gap_x = 40,
    gap_y = 70,
    minimum_width = 320,
}
conky.text = [[
${execpi 60 python3 '/x/stundenplan.py' conky --font 'DejaVu Sans' --width 320}
]]
"""


WORKAREA = "_NET_WORKAREA(CARDINAL) = 0, 32, 4480, 1408, 0, 32, 4480, 1408"   # GNOME, Leiste 32 px


class Widgets(unittest.TestCase):
    """Mehrere Widgets: freier Platz statt übereinander, Übernahme alter Dateien, Neuladen nach dem Speichern."""

    def setUp(self):
        self.sb = sandbox()
        self.dir = self.sb.__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)
        self.env = mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""})   # kein echtes Conky
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_free_place_next_to_each_other(self):
        cfg = sp.Config()
        a = sp.add_widget(cfg, "uebersicht")
        b = sp.add_widget(cfg, "stundenplan")
        c = sp.add_widget(cfg, "tests", position="bottom_right")
        d = sp.add_widget(cfg, "hausuebungen", position="top_left")
        self.assertEqual([40, 416, 792, 40], [a.gapX, b.gapX, c.gapX, d.gapX])
        self.assertIn("gap_x = 416,", b.file.read_text())
        self.assertTrue((sp.AUTOSTART_DIR / "stundenplan-widget-stundenplan.desktop").exists())
        self.assertEqual(["uebersicht", "stundenplan", "tests", "hausuebungen"],
                         [w.name for w in sp.load_config().widgets])

    def test_change_corner_and_remove(self):
        cfg = sp.Config()
        a = sp.add_widget(cfg, "uebersicht")
        b = sp.add_widget(cfg, "stundenplan", position="top_left")
        sp.update_widget(cfg, b, position="bottom_right")
        self.assertEqual(416, b.gapX)                   # rechts ist der erste Platz belegt
        self.assertIn("alignment = 'bottom_right'", b.file.read_text())
        sp.remove_widget(cfg, a)
        self.assertFalse(a.file.exists())
        self.assertEqual(["stundenplan"], [w.name for w in sp.load_config().widgets])
        c = sp.add_widget(cfg, "tests")
        self.assertEqual(40, c.gapX)                    # frei gewordener Platz wird wieder genutzt

    def test_adopt_old_files(self):
        """bis 2.0.0-beta: stundenplan.conkyrc aus install.sh und add-widget-Dateien, alle auf derselben Stelle."""
        sp.widgets_dir().mkdir(parents=True)
        sp.legacy_widget_file().write_text(OLD_CONKYRC)
        (sp.widgets_dir() / "uebersicht.conkyrc").write_text(
            alte_conkyrc(sp.conky_text(sp.Widget("uebersicht", kind="Mia Muster")), "Mia Muster"))
        sp.AUTOSTART_DIR.mkdir(parents=True)
        (sp.AUTOSTART_DIR / "stundenplan-widget.desktop").write_text("[Desktop Entry]\n")
        sp.save_config(sp.Config())
        cfg = sp.load_config_with_widgets()
        self.assertEqual([("stundenplan", "stundenplan", "alle", 40), ("uebersicht", "uebersicht", "Mia Muster", 416)],
                         [(w.name, w.widget, w.kind, w.gapX) for w in cfg.widgets])
        self.assertFalse(sp.legacy_widget_file().exists())
        self.assertFalse((sp.AUTOSTART_DIR / "stundenplan-widget.desktop").exists())
        self.assertIn("gap_x = 416,", (sp.widgets_dir() / "uebersicht.conkyrc").read_text())
        self.assertEqual(2, len(sp.load_config().widgets))   # gespeichert, beim nächsten Mal nichts mehr zu tun

    def test_layouts(self):
        """Zeile, Spalte, Block: 24 px sichtbarer Abstand; Fenster = Inhalt + 32 px breit."""
        cfg = sp.Config()
        ws = [sp.Widget(n, width=320) for n in ("a", "b", "c")]
        cfg.widgets = ws
        h = {"a": 300, "b": 500, "c": 200}
        cfg.layout, cfg.layoutSide = "zeile", "rechts"
        sp.arrange(cfg, h)
        self.assertEqual([("top_right", 40, 70), ("top_right", 416, 70), ("top_right", 792, 70)],
                         [(w.position, w.gapX, w.gapY) for w in ws])
        cfg.layout, cfg.layoutSide = "spalte", "links"
        sp.arrange(cfg, h)
        self.assertEqual([("top_left", 40, 70), ("top_left", 40, 394), ("top_left", 40, 918)],
                         [(w.position, w.gapX, w.gapY) for w in ws])
        cfg.layout, cfg.layoutSide, cfg.layoutColumns = "block", "rechts", 2
        sp.arrange(cfg, h)            # Zeile 1: a, b (höher: 500); Zeile 2: c
        self.assertEqual([(40, 70), (416, 70), (40, 594)], [(w.gapX, w.gapY) for w in ws])
        cfg.layout, cfg.layoutSide = "zeile", "mitte"
        sp.arrange(cfg, h)            # Gesamtbreite 3 × 352 + 2 × 24 = 1104, Mitte bei 552
        self.assertEqual([376, 0, -376], [w.gapX for w in ws])   # positiv = nach links (Conky)
        cfg.layout, cfg.layoutSide = "spalte", "rechts"
        sp.arrange(cfg, h, screen=(2560, 1000))   # c passt nicht mehr darunter: zweite Spalte
        self.assertEqual([(40, 70), (40, 394), (416, 70)], [(w.gapX, w.gapY) for w in ws])
        cfg.layout = "zeile"
        sp.arrange(cfg, h, screen=(900, 1440))    # nur zwei passen nebeneinander
        self.assertEqual([(40, 70), (416, 70), (40, 594)], [(w.gapX, w.gapY) for w in ws])

    def test_layout_applies_and_follows_content(self):
        cfg = sp.Config()
        a = sp.add_widget(cfg, "uebersicht")
        b = sp.add_widget(cfg, "tests", height=300)
        sp.set_layout(cfg, "spalte", "rechts")
        ha = sp.widget_height(cfg, {}, a, sp.now())
        self.assertEqual(70 + ha + 24, b.gapY)
        self.assertIn(f"gap_y = {70 + ha + 24},", b.file.read_text())
        self.assertIn("minimum_height = 268,", b.file.read_text())        # 300 − 32
        self.assertIn("--height 300", b.file.read_text())
        self.assertEqual(0, sp.apply_layout(cfg))                          # unverändert: nichts neu schreiben
        gesehen = [(w.position, w.gapX, w.gapY) for w in cfg.widgets]
        dateien = [w.file.read_text() for w in cfg.widgets]
        with mock.patch.object(sp, "restart_widgets") as neustart:
            self.assertEqual(0, sp.set_layout(cfg, "frei"))
        neustart.assert_not_called()                                       # „frei“ lässt alles, wie es ist
        self.assertEqual(gesehen, [(w.position, w.gapX, w.gapY) for w in cfg.widgets])
        self.assertEqual(dateien, [w.file.read_text() for w in cfg.widgets])
        self.assertEqual(gesehen, [(w.position, w.gapX, w.gapY) for w in sp.load_config_with_widgets().widgets])
        self.assertEqual("Frei (bleibt stehen)", sp.LAYOUTS["frei"])

    def test_block_wraps_like_row(self):
        """Ein Block mit mehr Spalten, als in die Breite des Bildschirms passen, bricht um (wie die Zeile)."""
        cfg = sp.Config(layout="block", layoutSide="rechts", layoutColumns=4)
        ws = cfg.widgets = [sp.Widget(n, width=320) for n in ("a", "b", "c", "d", "e")]
        h = {w.name: 200 for w in ws}
        sp.arrange(cfg, h, screen=(1200, 1440))   # (1200 − 48 + 24) # (352 + 24) = 3 Spalten
        self.assertEqual([(40, 70), (416, 70), (792, 70), (40, 294), (416, 294)], [(w.gapX, w.gapY) for w in ws])
        sp.arrange(cfg, h, screen=(3000, 1440))   # alle vier nebeneinander
        self.assertEqual([(40, 70), (416, 70), (792, 70), (1168, 70), (40, 294)], [(w.gapX, w.gapY) for w in ws])
        sp.arrange(cfg, h)                         # Bildschirm unbekannt: nicht kürzen
        self.assertEqual(1168, ws[3].gapX)

    def test_top_edge_follows_panel(self):
        """Conky rechnet gap_y vom Bildschirm: oben bleibt die Leiste des Desktops frei. Sichtbarer Rand 24 px."""
        self.assertEqual((24, 24), (sp.RAND, sp.SLOT_GAP))
        self.assertEqual(24, sp.EDGE_GAP - sp.CONKY_VERSATZ)               # gap 40 = 24 px Rand: Conky setzt 16 px weiter außen
        cfg = sp.Config(layout="spalte", layoutSide="rechts")
        ws = cfg.widgets = [sp.Widget(n, width=320) for n in ("a", "b")]
        sp.arrange(cfg, {"a": 300, "b": 200}, top=56)
        self.assertEqual([56, 380], [w.gapY for w in ws])
        self.assertEqual("_NET_WORKAREA(CARDINAL) = 0, 32, 4480, 1408, 0, 32, 4480, 1408", WORKAREA)
        self.assertEqual(32, sp.panel_height(WORKAREA, 0))
        self.assertEqual(0, sp.panel_height(WORKAREA, 32))                 # Bildschirm beginnt erst dort: keine Leiste
        self.assertIsNone(sp.panel_height(WORKAREA, 240))                  # Arbeitsfläche beginnt über dem Bildschirm
        self.assertIsNone(sp.panel_height(WORKAREA.replace("32", "400"), 0))   # keine Leiste, sondern etwas anderes
        self.assertIsNone(sp.panel_height("_NET_WORKAREA:  no such atom on any window.", 0))
        self.assertIsNone(sp.panel_height("", 0))

        def run(cmd, **_kw):
            out = {"xrandr": "Monitors: 1\n 0: +*DP-3 2560/600x1440/340+0+0  DP-3\n", "xprop": WORKAREA + "\n"}
            return subprocess.CompletedProcess(cmd, 0, stdout=out[cmd[0]])
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(sp.shutil, "which", return_value="/x"), \
                mock.patch.object(sp.subprocess, "run", side_effect=run):
            self.assertEqual((2560, 1440, 0, 0), sp.primary_monitor())
            self.assertEqual((2560, 1440), sp.screen_size())
            self.assertEqual(32 + 24 + sp.CONKY_VERSATZ, sp.top_edge())    # Leiste + 24 px sichtbar (+ Versatz von Conky)
            self.assertEqual(sp.EDGE_GAP + 32, sp.default_gap_y("top_right"))
            self.assertEqual(sp.EDGE_GAP, sp.default_gap_y("bottom_left"))
        with mock.patch.dict(os.environ, {"DISPLAY": ""}):
            self.assertEqual(sp.EDGE_TOP, sp.top_edge())                   # 70

    def test_fixed_height_cuts_whole_entries(self):
        o = sp.Out("DejaVu Sans", 320, max_height=150)
        o.header("Tests", "Mo")
        for i in range(10):
            o.item("", "Mo", f"Fach {i}", "", f"Text {i}")
        o.add("${alignr}Stand 10:00")
        text = o.text()
        self.assertLessEqual(sp.text_height(text.split("\n")), 150)
        self.assertIn("weitere", text)
        n = int(text.split("+ ")[1].split()[0])
        self.assertEqual(10, n + sum(f"Fach {i}" in text for i in range(10)))   # nur ganze Einträge
        self.assertTrue(text.rstrip().endswith("Stand 10:00"))

    def test_upgrade_moves_overlapping_widgets_apart(self):
        cfg = sp.Config(widgets=[sp.Widget("a", gapX=40), sp.Widget("b", gapX=380), sp.Widget("c", gapX=720)])
        sp.save_config(cfg, reload=False)
        sp.main(["upgrade"])
        self.assertEqual([40, 416, 792], [w.gapX for w in sp.load_config().widgets])
        self.assertIn("gap_x = 792,", (sp.widgets_dir() / "c.conkyrc").read_text())

    def test_widget_files_name_no_child(self):
        """RFB-12 (SI-6): Dateiname, Conky-Datei und Befehlszeile tragen nur die Kennung des Widgets; welches Kind es
        zeigt, steht in config.json und wird dort unter dem Namen des Widgets gelesen."""
        import shlex
        cfg = sp.Config()
        w = sp.add_widget(cfg, "tests", kind="D'Ang; rm -rf ~")
        self.assertEqual("tests", w.name)
        self.assertRegex(w.name, r"^[a-z0-9_-]+$")      # steht in Dateiname und Autostart-Zeile
        w2 = sp.add_widget(cfg, "tests", kind="Mia")
        self.assertEqual("tests-2", w2.name)
        for x in (w, w2):
            text = x.file.read_text()
            for kind in ("D'Ang", "Mia", "rm -rf"):
                self.assertNotIn(kind, text)
                self.assertNotIn(kind, x.file.name)
            self.assertNotIn(" -k ", text)
            self.assertNotIn(x.kind, sp._autostart_file(x.name).read_text())
            line = next(ln for ln in text.splitlines() if "texeci" in ln)
            args = shlex.split(line[line.index("python3"):line.index("}${catp ")])
            self.assertNotIn("-k", args)
            self.assertEqual(x.name, args[args.index("--name") + 1])
        self.assertEqual(["D'Ang; rm -rf ~", "Mia"], [x.kind for x in sp.load_config().widgets])
        self.assertEqual("alle", sp._read_conkyrc(w.name, w.file).kind)

    def test_conky_takes_the_child_from_the_settings(self):
        """Ohne -k nimmt `conky` das Kind des Widgets --name aus config.json."""
        with sandbox():
            cfg = sp.Config(accounts=[sp.Account("a1", SERVER, "gym-musterstadt", "eltern")])
            w = sp.add_widget(cfg, "tests", kind="Mia")
            seen = []
            with mock.patch.object(sp, "render", side_effect=lambda *a, **k: seen.append(a[3]) or ""):
                sp.main(["conky", "-w", "tests", "--name", w.name])
                sp.main(["conky", "-w", "tests", "--name", "fremd"])
                sp.main(["conky", "-w", "tests", "-k", "Max", "--name", w.name])
            self.assertEqual(["Mia", "alle", "Max"], seen)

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

    def test_saving_draws_new_content_without_restart(self):
        """Namen, Design, frische Daten: das Widget liest seinen Inhalt aus einer Datei (catp) – kein Neustart, kein
        leeres Fenster."""
        cfg = sp.Config()
        mine = sp.add_widget(cfg, "uebersicht")
        text = mine.file.read_text()
        out = sp.output_file(mine.name)
        self.assertIn(f"${{catp {out}}}", text)
        self.assertIn("update_interval = 2,", text)
        wait_for = self.fake_conky([mine.file])
        cfg.shortNames = True
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(sp, "systemd_user", return_value=False):
            sp.save_config(cfg)
        self.assertIn("Noch nicht eingerichtet", out.read_text())   # Inhalt geschrieben …
        self.assertFalse(wait_for(f"{mine.file}.ende"))             # … und das Widget läuft weiter
        self.assertFalse(Path(f"{mine.file}.neu").exists())

    def test_new_colors_restart_seamlessly(self):
        """Hintergrund und Position liest Conky nur beim Start: erst steht das neue Fenster, dann geht das alte –
        und nur dieses Widget, fremde Conkys bleiben unberührt."""
        cfg = sp.Config()
        mine = sp.add_widget(cfg, "uebersicht")
        other = self.dir / "fremd.conkyrc"
        other.write_text("")
        wait_for = self.fake_conky([mine.file, other])
        mine.theme = "hell"
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), mock.patch.object(sp, "systemd_user", return_value=False):
            sp.save_config(cfg)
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
        buf = sp._template_lines("text_buffer_size", "max_user_text")
        rc = self.dir / "lang.conkyrc"
        rc.write_text("conky.config = { out_to_x = false, out_to_console = true, total_run_times = 1,\n"
                      f"{buf}}}\nconky.text = [[\n${{catp {out}}}\n]]\n")
        self.assertGreater(out.stat().st_size, 16000)
        r = subprocess.run([REAL_CONKY, "-c", str(rc)], capture_output=True, text=True, timeout=30)
        self.assertIn("ENDE", r.stdout)

    def test_upgrade_restarts_widget_that_crashed_on_reload(self):
        """Ein Update ändert die Dateien laufender Widgets; stürzt ein Conky dabei ab, startet es trotzdem wieder."""
        cfg = sp.Config()
        w = sp.add_widget(cfg, "uebersicht")
        alive = {w.file: [4711]}
        started = []

        def launch(f):
            started.append(f)
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}), \
                mock.patch.object(sp, "_conky_pids", side_effect=lambda fs: alive.pop(fs[0], [])), \
                mock.patch.object(sp, "launch_conky", side_effect=launch), mock.patch.object(sp, "SWAP_OVERLAP", 0), \
                mock.patch.object(sp, "can_start_conky", return_value=True), \
                mock.patch.object(sp, "restart_widgets", wraps=sp.restart_widgets) as restart:
            sp.main(["upgrade"])
            restart.assert_called_once()
            self.assertEqual([w.file], restart.call_args.kwargs["ensure"])
            for t in __import__("threading").enumerate():
                if t.name == "widgets-tauschen":
                    t.join()
        self.assertEqual([w.file], started)   # lief vorher, lief beim Neustart nicht mehr: gestartet

    def test_upgrade_reads_content_from_file(self):
        """Alte Dateien (execpi) lesen nach dem Update ihren Inhalt aus der Datei; eigene Zeilen bleiben."""
        cfg = sp.Config()
        w = sp.add_widget(cfg, "tests", kind="Max")
        new = w.file.read_text()
        old = new.replace(next(ln for ln in new.splitlines(keepends=True) if "update_interval" in ln), sp.OLD_UPDATE)
        old = old.replace(sp._template_lines("text_buffer_size", "max_user_text"), sp.OLD_BUFFER)
        old = old.replace(sp._template_lines("disable_auto_reload"), "")   # Conky lud selbst neu und stürzte ab
        line = next(ln for ln in old.splitlines() if "texeci" in ln)
        old = old.replace(line, "${execpi 60 " + line[len("${texeci 60 "):line.index(" --datei ")] + "}")
        old = alte_conkyrc(old, "Max")
        w.file.write_text(old)
        self.assertEqual(sp._read_conkyrc(w.name, w.file).kind, "Max")
        self.assertFalse(sp.render_widget_file(w.file))      # alt: neuer Inhalt nur mit Neustart
        self.assertTrue(sp.adopt_kind_free(w.file))          # das Kind steht danach nur noch in config.json
        self.assertTrue(sp.adopt_text_line(w.file))
        self.assertTrue(sp.adopt_buffer(w.file))
        self.assertTrue(sp.adopt_auto_reload(w.file))
        self.assertEqual(new, w.file.read_text())
        self.assertFalse(sp.adopt_buffer(w.file))
        self.assertFalse(sp.adopt_auto_reload(w.file))
        self.assertTrue(sp.render_widget_file(w.file))
        self.assertTrue(sp.output_file(w.name).exists())
        w.file.write_text(old.replace("execpi 60", "execpi 30"))   # von Hand geändert: bleibt
        self.assertFalse(sp.adopt_text_line(w.file))

    def test_desktop_shown_keeps_widgets(self):
        """„Desktop anzeigen“ (Super+D) minimiert normale Fenster: Widgets sind Docks unter allen Fenstern. Ein Update
        übernimmt das in alte Dateien, ein von Hand gesetzter Typ bleibt."""
        cfg = sp.Config()
        w = sp.add_widget(cfg, "uebersicht")
        text = w.file.read_text()
        self.assertIn("own_window_type = 'dock'", text)
        self.assertIn("below", text)
        w.file.write_text(text.replace(next(ln for ln in text.splitlines(keepends=True) if "own_window_type" in ln),
                                       sp.OLD_WINDOW_TYPE))
        self.assertTrue(sp.adopt_window_type(w.file))
        self.assertEqual(text, w.file.read_text())
        w.file.write_text(text.replace("'dock'", "'desktop'"))
        self.assertFalse(sp.adopt_window_type(w.file))
        self.assertIn("own_window_type = 'desktop'", w.file.read_text())

    def test_widget_gets_own_systemd_unit(self):
        """Ein Widget gehört nicht zum Programm, das es startet (Einstellungsfenster, Terminal): mit systemd startet
        Conky in einer eigenen Einheit, ohne systemd wie bisher direkt."""
        f = self.dir / "uebersicht.conkyrc"
        with mock.patch.object(sp, "systemd_user", return_value=True):
            cmd = sp.conky_command(f)
        self.assertEqual(["systemd-run", "--user", "--scope"], cmd[:3])
        self.assertEqual(["conky", "-c", str(f)], cmd[-3:])
        with mock.patch.object(sp, "systemd_user", return_value=False):
            self.assertEqual(["conky", "-c", str(f)], sp.conky_command(f))


class SettingsApp(unittest.TestCase):
    def test_compiles(self):
        compile((HERE / "einstellungen.py").read_text("utf-8"), "einstellungen.py", "exec")

    def test_install_creates_menu_entry_and_adopts_widgets(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            bin_dir = d / "bin"
            bin_dir.mkdir()
            for t in ("sh", "mkdir", "cp", "chmod", "cat", "dirname", "rm"):
                (bin_dir / t).symlink_to(shutil.which(t))
            (bin_dir / "python3").symlink_to(sys.executable)
            (bin_dir / "git").write_text("#!/bin/sh\necho linux-v2.1.0-3-gabc1234\n")   # Installation aus git
            (bin_dir / "git").chmod(0o755)
            (bin_dir / "secret-tool").write_text("#!/bin/sh\nexit 1\n")
            (bin_dir / "secret-tool").chmod(0o755)
            data = d / ".local" / "share" / "stundenplan-widget"
            data.mkdir(parents=True)
            (data / "stundenplan.conkyrc").write_text(OLD_CONKYRC)
            (d / ".config" / "stundenplan-widget").mkdir(parents=True)
            (d / ".config" / "stundenplan-widget" / "config.json").write_text('{"accounts": []}')
            r = subprocess.run([shutil.which("sh"), HERE / "install.sh"], capture_output=True, text=True,
                               env={"PATH": str(bin_dir), "HOME": str(d)}, stdin=subprocess.DEVNULL)
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            desktop = (d / ".local/share/applications/de.stundenplanwidget.Einstellungen.desktop").read_text()
            self.assertIn(f'Exec=python3 "{data}/einstellungen.py"', desktop)
            self.assertEqual("2.1.0-3-gabc1234", (data / "VERSION").read_text().strip())   # für „Info zu …“
            self.assertTrue((d / ".local/share/icons/hicolor/scalable/apps/stundenplan-widget.svg").exists())
            self.assertTrue((data / "einstellungen.py").exists())
            self.assertFalse((data / "stundenplan.conkyrc").exists())
            self.assertTrue((data / "widgets" / "stundenplan.conkyrc").exists())
            cfg = json.loads((d / ".config" / "stundenplan-widget" / "config.json").read_text())
            self.assertEqual(["stundenplan"], [w["name"] for w in cfg["widgets"]])


def _tief(n, blatt):
    """n verschachtelte Objekte {"k": {"k": … blatt}}."""
    v = blatt
    for _ in range(n):
        v = {"k": v}
    return v


def dumps_exakt(obj, **kw) -> str:
    """json.dumps, das Decimal-Zahlen (Eingaben der Testfälle) in ihrer Schreibweise als JSON-Zahl schreibt."""
    marken = []
    token = "Z" + secrets.token_hex(8)

    def default(o):
        if isinstance(o, decimal.Decimal):
            marken.append(getattr(o, "text", None) or str(o))
            return f"{token}:{len(marken) - 1}"
        raise TypeError(f"{type(o).__name__} ist nicht JSON-fähig")
    return re.sub(f'"{token}:([0-9]+)"', lambda m: marken[int(m.group(1))], json.dumps(obj, default=default, **kw))


class Z(decimal.Decimal):
    """Eine JSON-Zahl in genau dieser Schreibweise (1234e0000000, 1.234e3 …) – exakt, nie über double."""
    def __new__(cls, text):
        z = super().__new__(cls, text)
        z.text = text
        return z


def _tief_liste(n, blatt):
    """n verschachtelte Listen [[… blatt]] (je Ebene ein Eintrag)."""
    v = blatt
    for _ in range(n):
        v = [v]
    return v


# Gemeinsame Testfälle der Diagnose (SI-7) für alle Plattformen: (Name, Regel, Eingabe = Antworten eines Berichts).
# Erwartet wird u.anonymize je Antwort mit gemeinsamer Ersatznummern-Tabelle. Die Datei
# android/app/src/test/resources/diagnose/anonymisieren.json entsteht daraus:
#   STUNDENPLAN_FAELLE_SCHREIBEN=1 python3 -m unittest linux/test_stundenplan.py -k TestfaelleDatei
# Der Test vergleicht die Datei mit dieser Liste – nach einer Änderung neu schreiben und die Diff durchsehen.
DIAGNOSE_FAELLE = [
    ("text_wird_platzhalter", "Text", [{"displayName": "Max Muster", "note": "Müller, Größe ß", "x": "a"}]),
    ("text_leer_true_false_bleiben", "Text", [{"a": "", "b": "true", "c": "false", "d": "True", "e": "nein"}]),
    ("text_zeichen_nach_codepunkten", "Text", [{"note": "Hallo 😀", "umlaut": "äöü"}]),
    ("text_zeichen_zerlegt_flagge_familie", "Text", [{"zerlegt": "e\u0301", "vorn": "\u00e9", "flagge": "\U0001F1E6\U0001F1F9",
                                                       "familie": "\U0001F468\u200d\U0001F469\u200d\U0001F467",
                                                       "nbsp": "a\u00a0b", "null": "\u0000"}]),
    ("text_in_liste_ohne_schluessel", "Text", [["Max", "Mia", "2026-12-07"], "Einzeltext", ""]),
    ("zahlen_bool_null_bleiben", "Werte", [{"a": 5, "b": 0, "c": -3, "d": 1.5, "e": 20261207, "f": True, "g": False,
                                            "h": None, "unread": True, "personType": 12, "status": 200}]),
    ("oberste_ebene_skalare", "Werte", [5, None, True, "Text", ""]),
    ("leere_strukturen", "Werte", [{}, [], {"a": {}, "b": []}]),
    ("liste_kuerzen_auf_drei", "Liste", [{"items": [1, 2, 3, 4, 5], "drei": [1, 2, 3], "zwei": ["a", "b"], "leer": []}]),
    ("liste_oberste_ebene", "Liste", [[{"n": "x"}, {"n": "y"}, {"n": "z"}, {"n": "w"}]]),
    ("liste_verschachtelt", "Liste", [{"a": [[1, 2, 3, 4], [5], [6], [7]]}]),
    ("tiefe_12_bleibt", "Tiefe", [_tief(12, "Text"), _tief(12, 7)]),
    ("tiefe_listen_12_bleibt", "Tiefe", [_tief_liste(12, "Text"), _tief_liste(12, 5)]),
    ("tiefe_listen_13_und_14", "Tiefe", [_tief_liste(13, "Text"), _tief_liste(14, 5), {"a": _tief_liste(13, 1)}]),
    ("tiefe_13_wird_punkte", "Tiefe", [_tief(13, "Text"), _tief(13, {"a": 1}), _tief(14, [1, 2])]),
    ("datumsformen_bleiben", "Datum", [{"a": "2026-12-07", "b": "2026-12-07T08:00", "c": "2026-12-07T08:00:00",
                                         "d": "2026-12-07T08:00:00+01:00", "e": "2026-12-07T08:00:00.123Z",
                                         "f": "2026-12-07 08:00", "g": "07:45", "h": "7:45", "i": "07:45:30",
                                         "j": "2026-12-07T08:00:00-0530", "k": "2026-12-07T08:00:00.123456789"}]),
    ("datumsformen_nur_ascii_und_ganz", "Datum", [{"a": "20261207", "b": "2026-12-07x", "c": "2026-12-07\n",
                                                    "d": "12-07-2026", "e": "07.12.2026", "f": "٢٠٢٦-١٢-٠٧",
                                                    "g": "2026-12-7", "h": " 07:45", "i": "07:45\n",
                                                    "j": "2026-12-07 0664123456789", "k": "2026-12-07T0800", "o": "2026-12-07T08:00:00.0664123456789",
                                                    "l": "2026-12-07T08:00:00.", "m": "2026-12-07T08:00:00:00",
                                                    "n": "2026-12-07T8:00"}]),
    ("behaltener_schluessel_gueltig", "Schlüssel", [{"status": "CANCELLED", "type": "STUDENT", "code": "a-b_c-d_e",
                                                      "messageKey": "not_allowed", "role": "PARENT",
                                                      "activityType": "Unterricht", "lstype": "ls", "layout": "ABC123"}]),
    ("behaltener_schluessel_laenge", "Schlüssel", [{"status": "A" * 40, "type": "A" * 41, "code": "x"}]),
    ("behaltener_schluessel_ungueltig", "Schlüssel", [{"type": "Max Muster", "status": "Müller", "code": "a/b",
                                                        "messageKey": "Fehler: Max", "role": "ab\n", "layout": "a b",
                                                        "excuseStatus": "entschuldigt (Mia)", "icons": "<b>"}]),
    ("behaltener_schluessel_punkt_doppelpunkt", "Schlüssel", [{"type": "Max.Muster", "status": SERVER,
                                                                "code": "a:b", "messageKey": "app.error.not_allowed",
                                                                "role": "10.0.0.1", "layout": "ok_1-2"}]),
    ("behaltener_schluessel_leer_und_datum", "Schlüssel", [{"type": "", "status": "2026-12-07", "code": "07:45",
                                                             "role": "true", "layout": "false"}]),
    ("schluessel_nicht_in_liste", "Schlüssel", [{"name": "STUDENT", "kind": "CANCELLED", "Type": "STUDENT",
                                                  "types": "STUDENT"}]),
    ("liste_unter_behaltenem_schluessel", "Schlüssel", [{"roles": ["STUDENT", "PARENT"],
                                                          "permissions": ["READ", "Max Muster", "a b", "WRITE", "X"],
                                                          "availableTimetables": ["MY_TIMETABLE", "CLASS", "", "A", "B"],
                                                          "icons": []}]),
    ("behaltener_schluessel_mit_objekt", "Schlüssel", [{"roles": {"a": "STUDENT"}, "type": {"type": "STUDENT", "n": "Max"},
                                                         "views": [{"type": "X Y"}, {"type": "XY"}]}]),
    ("kennung_id_und_endungen", "Kennung", [{"id": 1234, "personId": 900, "klasseId": 71, "studentid": 1235,
                                              "elementId": 5, "userId": 36, "someID": 71, "Id": 900, "ID": 1234,
                                              "paid": 5, "lessonid": 7}]),
    ("kennung_kein_id_schluessel", "Kennung", [{"identity": 1234, "idx": 1234, "Idee": 1234,
                                                 "valuei": 1234, "ID_": 1234, "i": 1234, "klasse": 71, "personType": 5}]),
    ("kennung_als_text_wird_text", "Kennung", [{"id": "4711", "personId": "abc", "klasseId": None, "studentid": True,
                                                 "userId": False, "tenantId": ""}]),
    ("kennung_null_und_negativ_bleiben", "Kennung", [{"personId": 0, "klasseId": -1, "id": 0, "studentid": -1, "x": 0,
                                                       "studentIds": [0, 7, -1, 8], "elementId": -0.5, "userId": 0.0}]),
    ("kennung_zahlenliste", "Kennung", [{"studentId": [1234, 1235, 1234, 4711, 4712], "klasseId": [71, 52]}]),
    ("kennung_plural_endungen", "Kennung", [{"studentIds": [1234, 1235], "ids": [1234], "klasseIds": 71, "someIDs": [900],
                                             "Ids": 71, "IDs": 1235, "idsx": 5, "hids": 4711}]),
    ("kennung_liste_verschachtelt", "Kennung", [{"classId": [[10, 20], [30], [40]], "personId": [5, "a", None, 10]}]),
    ("kennung_objekte_in_liste", "Kennung", [{"students": [{"id": 1234, "n": "Max"}, {"id": 1235, "n": "Mia"},
                                                           {"id": 1234}, {"id": 9999}], "lessonId": [{"id": 1234}]}]),
    ("kennung_ziffern_schluessel", "Kennung", [{"123": {"name": "Max"}, "456": {"name": "Mia"}, "abc": 1, "12a": 2,
                                                 "-5": 4, "": 3}]),
    ("kennung_ziffern_schluessel_und_wert", "Kennung", [{"studentId": 123, "map": {"123": {"personId": 456}, "456": 7}}]),
    ("kennung_gleich_in_zwei_antworten", "Kennung", [{"personId": 1234, "klasseId": 71},
                                                      {"user": {"id": 71, "students": [{"id": 1234}, {"id": 1235}]}},
                                                      {"studentid": 1235, "elementId": 5555}]),
    ("kennung_reihenfolge_ersten_auftretens", "Kennung", [{"tenant": {"id": 4711}, "user": {"personId": 900},
                                                            "children": [{"id": 1235}, {"id": 1234}], "klasseId": 900}]),
    ("kennung_reihenfolge_im_objekt", "Kennung", [{"b": {"id": 20}, "a": {"id": 10}, "c": {"id": 20}, "d": {"id": 30}}]),
    ("kennung_hinter_dem_kuerzen_unnummeriert", "Kennung", [{"studentId": [10, 20, 30, 40, 50], "klasseId": 60}]),
    ("kennung_ziffernschluessel_vor_wert", "Kennung", [{"900": {"id": 901, "x": "y"}, "klasseId": 900}]),
    ("kennung_tiefe_nicht_nummeriert", "Kennung", [_tief(13, 1), {"personId": 1234, "x": _tief(13, {"id": 77})}]),
    ("kennung_dezimal_numerisch", "Kennung", [{"personId": 1234.0, "klasseId": 1234, "id": 1.5, "studentid": 1.5,
                                                "userId": 1e3, "elementId": 1000, "lessonId": 0.25}]),
    ("kennung_dezimal_gleich_ganzzahl", "Kennung", [{"personId": 1234.0, "klasseId": 1234}]),
    ("kennung_dezimal_allein", "Kennung", [{"id": 1.5}]),
    ("kennung_schreibweisen_gleich", "Kennung", [{"personId": Z("1234e0000000"), "klasseId": 1234, "id": Z("1.234e3"),
                                                   "x": {"personId": Z("12340e-1")}, "lessonId": Z("1234E0"),
                                                   "studentId": [Z("1234.000"), Z("0.1234e4"), Z("123400e-2")]}]),
    ("kennung_schreibweisen_ziffernschluessel", "Kennung", [{"1234": 1, "01234": 2, "studentId": Z("1234e0"),
                                                              "1200": 3, "12": {"id": Z("1.2e3")}, "personId": Z("12e2")}]),
    ("kennung_exponent_ausserhalb_double", "Kennung", [{"id": Z("123456789e400")}, {"id": Z("1e-400")},
                                                        {"id": Z("0e5")},
                                                        {"id": Z("123456789e400"), "klasseId": Z("1.23456789e408")}]),
    ("kennung_exponent_riesig", "Kennung", [{"id": Z("1e999999999"), "klasseId": Z("10e999999998"),
                                              "personId": Z("1e-999999999")}]),
    ("kennung_400_stellen", "Kennung", [{"id": int("7" * 400), "personId": int("7" * 400), "klasseId": int("7" * 399 + "8"),
                                          "7" * 400: {"a": 1}, "0" + "7" * 400: {"b": 2}, "7" * 399 + "8": {"c": 3}}]),
    ("kennung_dezimal_nicht_gleich", "Kennung", [{"id": Z("1.5"), "personId": Z("1.50000000000000000001"),
                                                   "klasseId": Z("1.50"), "studentid": Z("15e-1")}]),
    ("kennung_null_in_schreibweisen", "Kennung", [{"id": Z("0e5"), "personId": Z("0.0"), "klasseId": Z("-0"),
                                                    "userId": Z("0e-999999999")}]),
    ("kennung_sehr_gross", "Kennung", [{"personId": 12345678901234567890, "klasseId": 12345678901234567890,
                                         "12345678901234567890": {"id": 18446744073709551616},
                                         "99999999999999999999999999999999": 1}]),
    ("kennung_ziffernschluessel_ascii_und_nullen", "Kennung", [{"7": "a", "007": "b", "8": "c", "+12": 1, "1.5": 2, " 12": 3,
                                                                 "12 ": 4, "١٢": 5, "１２": 6, "1e3": 7, "-3": 8,
                                                                 "personId": 7}]),
    ("kennung_ziffernschluessel_nullen_zuerst", "Kennung", [{"0": {"x": 1}, "00": {"x": 2}, "5": {"x": 3}, "005": {"x": 4}}]),
    ("geburt_text", "Geburt", [{"birthDate": GEBURT, "birthdate": GEBURT_PUNKT, "dateOfBirth": "x",
                                 "Birthday": "", "BIRTH": GEBURT + "T00:00:00"}]),
    ("geburt_zahl", "Geburt", [{"birthDate": GEBURT_ZAHL, "birth": 0, "birthYear": GEBURT_JAHR, "geburt": GEBURT_ZAHL}]),
    ("geburt_null_bool_liste_objekt", "Geburt", [{"birthDate": None, "birthFlag": True, "birthOther": False,
                                                   "birthList": [GEBURT, GEBURT_ZAHL, None],
                                                   "birthObject": {"year": GEBURT_JAHR, "d": "x"}}]),
    ("geburt_vor_kennung_und_schluessel", "Geburt", [{"birthId": 1234, "birthstatus": "STUDENT", "x": {"birth": 5}}]),
    ("beispiel_antwort_app_data", "Beispiel", [{
        "tenant": {"id": "4711", "displayName": "Gymnasium Musterstadt", "name": "gym-musterstadt"},
        "currentSchoolYear": {"id": 12, "name": "2026/2027", "dateRange": {"start": "2026-09-07", "end": "2027-07-09"}},
        "user": {"id": 77, "name": "eltern", "locale": "de", "email": None, "roles": ["PARENT"],
                 "permissions": {"views": ["TIMETABLE", "EXAMS", "MESSAGES", "ABSENCES"]},
                 "person": {"id": 900, "displayName": "Eltern Muster", "birthDate": GEBURT_ELTERN},
                 "students": [{"id": 1234, "displayName": "Max Muster"}, {"id": 1235, "displayName": "Mia Muster"}]},
        "holidays": []}]),
    ("beispiel_antwort_klassenbuch", "Beispiel", [[
        {"studentid": 1234, "surname": "Muster", "forname": "Max", "date": 20261204, "subject": "Deutsch",
         "text": "", "reason": "Hausübung vergessen", "unread": False, "birthDate": GEBURT},
        {"studentid": 1235, "surname": "Muster", "forname": "Mia", "date": 20261203, "subject": "Sport",
         "text": "", "reason": "Turnsachen vergessen", "unread": True}]]),
    ("objektschluessel_bleiben_ausser_ziffern", "Schlüssel", [{"Eltern Muster": 1, "u1234": 5, "Max Muster": {"personId": 1234},
                                                               "1234": {"id": 1235}, "Mia": "Mia Muster"}]),
]


def _fehler(fn) -> str:
    """Der Fehlertext der Diagnose (`<Code>: <fester Text>`) des Fehlers, den fn auslöst."""
    try:
        fn()
    except u.UntisError as e:
        return e.report()
    except Exception as e:  # noqa: BLE001
        return sp.report_foreign_error(e)
    raise AssertionError("kein Fehler")


def _rpc_antwort(antwort, methode="getKlassen"):
    with mock.patch.object(u, "_http", return_value=(200, antwort if isinstance(antwort, str) else json.dumps(antwort))):
        return _fehler(lambda: u.Session(f"https://{SERVER}", "x").rpc(methode))


def _legacy_fehler(err):
    with mock.patch.object(u, "_http", return_value=(200, json.dumps({"data": {"error": err}}))):
        return _fehler(lambda: u.Session(f"https://{SERVER}", "x").legacy("api/exams", {}))


def _verbindung(grund):
    with mock.patch.object(u._opener, "open", side_effect=urllib.error.URLError(grund)):
        return _fehler(lambda: u._http("GET", f"https://{SERVER}/x", {}))


def _schluesselbund(was):
    acc = sp.Account("a1", SERVER, "gym-musterstadt", "max")
    prozess = subprocess.CompletedProcess([], 1, b"", b"Fehler mit gym-musterstadt und max")
    if was == "nicht_erreichbar":
        with mock.patch.object(sp.subprocess, "run", side_effect=subprocess.TimeoutExpired(["secret-tool", acc.secret_key], 15)), \
                mock.patch.object(sp.shutil, "which", return_value="/usr/bin/secret-tool"):
            return _fehler(lambda: sp.load_password(acc))
    if was == "werkzeug_fehlt":
        with mock.patch.object(sp.shutil, "which", return_value=None):
            return _fehler(lambda: sp.load_password(acc))
    if was == "kein_passwort":
        with mock.patch.object(sp, "load_password", return_value=""):
            return _fehler(lambda: sp.require_password(acc))
    wort = {"lesen": "Lesen", "speichern": "Speichern", "zugriff": "Zugriff"}[was]
    return _fehler(lambda: (_ for _ in ()).throw(sp._keyring_failed(prozess, wort)))


def fehlertexte_aus_code() -> list:
    """Die festen Fehlertexte der Diagnose je Fehlerart: Vorlage von Hand (<…> = Platzhalter), Beispiel aus dem Code."""
    kein_json = _rpc_antwort("<html>Max Muster</html>")
    eintraege = [
        ("verbindung", "0: Keine Verbindung (<Typname>)", _verbindung(ConnectionRefusedError("Host 10.0.0.1"))),
        ("zertifikat", "0: Keine Verbindung (<Typname>)", _verbindung(ssl.SSLCertVerificationError(f"Host {SERVER}"))),
        ("zeitueberschreitung", "0: Keine Verbindung (<Typname>)", _verbindung(TimeoutError("timed out"))),
        ("http_status", "<Status>: HTTP-Fehler <Status>", _fehler(lambda: (_ for _ in ()).throw(u.http_error(500, "", "exams")))),
        ("http_status_mit_errorcode", "<Status>: HTTP-Fehler <Status> (<errorCode>)",
         _fehler(lambda: (_ for _ in ()).throw(u.http_error(500, json.dumps({"errorCode": "ERR_X"}), "exams")))),
        ("http_status_errorcode_ungueltig", "<Status>: HTTP-Fehler <Status>",
         _fehler(lambda: (_ for _ in ()).throw(u.http_error(500, json.dumps({"errorCode": "Max Muster"}), "exams")))),
        ("http_403", "403: Keine Berechtigung (von der Schule nicht freigegeben).",
         _fehler(lambda: (_ for _ in ()).throw(u.http_error(403, "", "exams")))),
        ("http_404", "404: Von diesem WebUntis-Server nicht angeboten.",
         _fehler(lambda: (_ for _ in ()).throw(u.http_error(404, "", "exams")))),
        ("http_umleitung", "<Status>: Server leitet um (HTTP <Status>) – Server und Schulname prüfen.",
         _fehler(lambda: (_ for _ in ()).throw(u.http_error(302, "", "exams")))),
        ("rpc_code_bekannt", "-8504: Benutzername oder Passwort falsch.",
         _rpc_antwort({"error": {"code": -8504, "message": "Max Muster"}})),
        ("rpc_code_unbekannt", "<Code>: WebUntis-Fehler", _rpc_antwort({"error": {"code": -9999, "message": "Max Muster"}})),
        ("messagekey_gueltig", "-1: WebUntis meldet einen Fehler (<messageKey>)",
         _legacy_fehler({"data": {"messageKey": "not_allowed"}, "message": "Max Muster"})),
        ("messagekey_ungueltig", "-1: WebUntis meldet einen Fehler",
         _legacy_fehler({"data": {"messageKey": "app.error: Max Muster"}})),
        ("fehler_kein_objekt", "-1: WebUntis meldet einen Fehler", _legacy_fehler("Max Muster")),
        ("klasse_nicht_gefunden", "0: Klasse nicht gefunden.",
         _fehler(lambda: _klasse_suchen(mock_daten.KLASSE_UNBEKANNT))),
        ("kein_token", "<Status>: REST-Zugang nicht möglich (kein Token).",
         _kein_token()),
        ("keine_sitzung", "0: Anmeldung fehlgeschlagen (keine Sitzung erhalten).",
         _anmeldung_ohne_sitzung()),
        ("kein_json", "0: Unerwartete Antwort – kein JSON.", kein_json),
        ("unerwartete_antwort", "0: Unerwartete Antwort.", _rpc_antwort([1, 2])),
        ("https_erforderlich", "0: " + u.HTTPS_ONLY,
         _fehler(lambda: u.Session(f"http://{SERVER}", "x"))),
        ("klassenbuch_nicht_freigegeben", "-32601: " + u.CLASSREG_NOT_OFFERED, "-32601: " + u.CLASSREG_NOT_OFFERED),
        ("schluesselbund_nicht_erreichbar", "0: Schlüsselbund nicht erreichbar (<Typname>)", _schluesselbund("nicht_erreichbar")),
        ("schluesselbund_lesen", "0: Schlüsselbund: Lesen fehlgeschlagen", _schluesselbund("lesen")),
        ("schluesselbund_speichern", "0: Schlüsselbund: Speichern fehlgeschlagen", _schluesselbund("speichern")),
        ("schluesselbund_zugriff", "0: Schlüsselbund: Zugriff fehlgeschlagen", _schluesselbund("zugriff")),
        ("schluesselbund_werkzeug_fehlt", "0: Schlüsselbund-Werkzeug fehlt", _schluesselbund("werkzeug_fehlt")),
        ("kein_passwort", "0: Kein Passwort im Schlüsselbund", _schluesselbund("kein_passwort")),
        ("fremde_ausnahme", "0: <Typname>", sp.report_foreign_error(RuntimeError("Pfad /home/max"))),
    ]
    return [{"art": a, "vorlage": v, "beispiel": b} for a, v, b in eintraege]


def _klasse_suchen(name):
    with mock.patch.object(u.Session, "rpc", return_value=[{"id": 1, "name": "5a"}]):
        u.Session(f"https://{SERVER}", "x").find_class_id(name)


def _kein_token():
    with mock.patch.object(u, "_http", return_value=(200, "<html>Max Muster</html>")):
        return _fehler(lambda: u.Session(f"https://{SERVER}", "x")._ensure_token())


def _anmeldung_ohne_sitzung():
    with mock.patch.object(u.Session, "rpc", return_value={"personId": 1}):
        return _fehler(lambda: u.Session(f"https://{SERVER}", "x").login("benutzer", "pw"))


def diagnose_faelle_json() -> str:
    """Die Testfälle samt erwarteter Ausgabe, wie sie in der Datei stehen (Erzeugen und Prüfen teilen sich das)."""
    faelle = []
    for name, regel, eingabe in DIAGNOSE_FAELLE:
        ids: dict = {}
        faelle.append({"name": name, "regel": regel, "eingabe": eingabe,
                       "erwartet": [u.anonymize(x, ids=ids) for x in eingabe]})
    doc = {"beschreibung": "Gemeinsame Testfälle der Diagnose (SI-7). faelle: je Fall ist eingabe die Liste der "
                           "Antworten eines Berichts (in dieser Reihenfolge, alle mit derselben Ersatznummern-Tabelle, "
                           "jeder Fall beginnt mit einer leeren Tabelle); erwartet[i] ist anonymize(eingabe[i]) mit "
                           "Schlüssel \"\" (leerer Text, nicht null) und Tiefe 0. Zeichen in <Text, N Zeichen> sind "
                           "Unicode-Codepunkte (nicht UTF-16-Einheiten, nicht Grapheme). Zahlen werden numerisch "
                           "verglichen und können beliebig groß sein: jede JSON-Zahl > 0 unter einem Kennungsschlüssel "
                           "wird zur Ersatznummer, in jeder Schreibweise (Exponent, Nachkommastellen, führende Nullen "
                           "im Exponenten) und Größe, auch außerhalb von double und Int64; Zahlen <= 0 bleiben. "
                           "Gleiche Nummer genau dann, wenn der Wert mathematisch gleich ist, ohne Rundung "
                           "(1234 = 1234.0 = 1234e0 = 1234e0000000 = 1.234e3 = 12340e-1 = Schlüssel \"1234\" = "
                           "\"01234\"; 1.5 ist nicht 1.50000000000000000001). Intern vergleichen als (Ziffern ohne "
                           "führende und nachgestellte Nullen, Exponent), nie als ausgeschriebene Zahl (1e999999999). "
                           "Die Zahlen der Fälle exakt lesen (nicht über double). Zahlen, die nicht ersetzt werden, bleiben "
                           "Zahlen (als Wert vergleichen, 0e5 = 0.0 = 0). Zahlen außerhalb von Kennungen jenseits von "
                           "double sind nicht festgelegt. "
                           "Ziffern-Schlüssel "
                           "und Zahlen teilen sich die Nummer; Ziffern nur ASCII 0-9, führende Nullen zählen nicht "
                           "(\"007\" = 7; kommen zwei Schlüssel auf dieselbe Nummer, gewinnt wie bei einem Dictionary "
                           "der spätere). Alle anderen Objektschlüssel (auch Namen wie \"Eltern Muster\" oder \"u1234\") bleiben "
                           "unverändert; ihre Werte folgen den Regeln. Die Reihenfolge der Schlüssel im Objekt zählt für die Nummerierung. Die "
                           "Ausgabe wird als JSON verglichen (1.5 = 1.5, 0.0 darf als 0 gelesen werden). fehlertexte: "
                           "die festen Fehlertexte im Bericht (error, sectionErrors, messagesError), Form "
                           "<Code>: <fester Text>; <Platzhalter> in vorlage stehen für den Wert (Typname = Name der "
                           "Ausnahmeklasse der Plattform, Status/Code = Zahl, errorCode/messageKey nur wenn "
                           "[A-Za-z0-9_-]{1,40}), alles andere Wort für Wort; beispiel ist die Ausgabe der Python-"
                           "Referenz. Die Ports prüfen ihre eigenen Fehler gegen die Vorlagen. what im Bericht ist "
                           "rpc:<Methode> oder der feste Pfad ohne Query. Quelle: linux/untis.py anonymize; erzeugt "
                           "von linux/test_stundenplan.py (DIAGNOSE_FAELLE, fehlertexte_aus_code).",
           "version": 1, "faelle": faelle,
           "fehlertexte": fehlertexte_aus_code()}
    return dumps_exakt(doc, indent=1, ensure_ascii=False) + "\n"


class Diagnose(unittest.TestCase):
    """SI-7: der Bericht der Diagnose enthält keine Namen, Texte, Kennungen und Zugangswerte."""
    FAELLE = FIX / "diagnose" / "anonymisieren.json"

    def test_testfaelle_datei_stimmt(self):
        soll = diagnose_faelle_json()
        if os.environ.get("STUNDENPLAN_FAELLE_SCHREIBEN"):
            self.FAELLE.parent.mkdir(parents=True, exist_ok=True)
            self.FAELLE.write_text(soll, "utf-8")
        self.assertEqual(soll, self.FAELLE.read_text("utf-8"),
                         "Testfälle veraltet: STUNDENPLAN_FAELLE_SCHREIBEN=1 setzen und neu schreiben")

    def test_regeln_von_hand(self):
        """Unabhängig von der erzeugten Datei: die Regeln, so wie sie entschieden sind."""
        a = u.anonymize
        self.assertEqual("<Text, 10 Zeichen>", a("Max Muster", "name"))
        self.assertEqual("STUDENT", a("STUDENT", "type"))
        self.assertEqual("<Text, 10 Zeichen>", a("Max Muster", "type"))
        self.assertEqual("<Text, 41 Zeichen>", a("A" * 41, "status"))
        self.assertEqual(["STUDENT", "<Text, 3 Zeichen>"], a(["STUDENT", "a b"], "roles"))
        ids: dict = {}
        self.assertEqual({"personId": 1, "studentId": [2, 3, 1], "x": 7, "4": {}},
                         a({"personId": 1234, "studentId": [7, 8, 1234], "x": 7, "5": {}}, ids=ids))
        self.assertEqual({"studentIds": [1, 2], "klasseId": 0, "personId": -1, "n": 7},
                         a({"studentIds": [30, 40], "klasseId": 0, "personId": -1, "n": 7}, ids={}))
        self.assertEqual({"klasseId": 1, "z": {"1": 5}}, a({"klasseId": 1234, "z": {"1234": 5}}, ids={}))
        self.assertEqual({"birthDate": "<Datum>", "Birth": "<Datum>", "x": None},
                         a({"birthDate": GEBURT_ZAHL, "Birth": GEBURT, "x": None}))
        self.assertIs(True, a(True, "personId"))
        self.assertEqual({"1": 1}, a({"9" * 5000: 1}))   # Ziffern-Schlüssel beliebiger Länge brechen nichts ab
        self.assertEqual({"personId": 1, "klasseId": 1}, a({"personId": 1234.0, "klasseId": 1234}))
        self.assertEqual({"personId": "inf"}, a({"personId": float("inf")}))   # nicht endlich: Text, nie Infinity
        self.assertEqual("…", a({"a": 1}, "k", 13))

    def test_zahlen_exakt_aus_der_antwort(self):
        """Die Aufzeichnung liest Zahlen exakt: Exponent, außerhalb von double, 400 Stellen – ohne Rundung und Absturz."""
        antwort = ('{"result": {"personId": 123456789e400, "klasseId": 1234e0000000, "id": 1234, "userId": 1.234e3, '
                   '"x": ' + "9" * 400 + ', "y": NaN, "elementId": ' + "9" * 400 + '}}')
        with mock.patch.object(u, "_http", return_value=(200, antwort)):
            s = u.Session(f"https://{SERVER}", "x")
            s.trace = []
            s.rpc("authenticate")
        ids: dict = {}
        out = u.anonymize(s.trace[0][2], ids=ids)
        self.assertEqual({"personId": 1, "klasseId": 2, "id": 2, "userId": 2, "x": int("9" * 400), "y": "<Text, 3 Zeichen>",
                          "elementId": 3}, out)
        self.assertEqual(out, json.loads(json.dumps(out, allow_nan=False)))
        self.assertEqual(1, u.anonymize({"id": float(10 ** 20)}, ids={})["id"])
        self.assertEqual(1, u.anonymize({"id": decimal.Decimal("1e999999999")}, ids={})["id"])
        self.assertEqual({"id": 1}, u.anonymize({"id": 10 ** 400}, ids={}))   # kein OverflowError wie bei math.isfinite

    def test_dumps_exakt(self):
        text = dumps_exakt({"a": Z("1e999999999"), "b": [Z("0.1"), 2], "c": "Z0:0"}, indent=1)
        self.assertEqual({"a": decimal.Decimal("1E+999999999"), "b": [decimal.Decimal("0.1"), 2], "c": "Z0:0"},
                         json.loads(text, parse_float=decimal.Decimal))

    def test_zahlen_ausser_kennungen_sind_gueltiges_json(self):
        """Nicht ersetzte Zahlen jenseits von double (nur hier, nicht in der gemeinsamen Datei): Text, nie Infinity/NaN."""
        a = u.anonymize({"x": decimal.Decimal("1e400"), "y": decimal.Decimal("1e-400"), "z": float("inf"),
                         "w": float("nan"), "id": decimal.Decimal("-1e400"), "v": decimal.Decimal("1.5"),
                         "n": decimal.Decimal("0e5"), "k": decimal.Decimal("-0.5"), "personId": decimal.Decimal("-1e-400")},
                        ids={})
        self.assertEqual({"x": "1E+400", "y": "1E-400", "z": "inf", "w": "nan", "id": "-1E+400", "v": 1.5, "n": 0.0,
                          "k": -0.5, "personId": "-1E-400"}, a)
        self.assertEqual(a, json.loads(json.dumps(a, allow_nan=False)))

    def test_fehler_beim_anonymisieren_bricht_die_diagnose_nicht_ab(self):
        konten = [sp.Account("a1", SERVER, "gym-musterstadt", "max"),
                  sp.Account("a2", SERVER, "gym-musterstadt", "eltern")]

        def abruf(server, school, user, pw, klasse, trace=None):
            trace.append(("rpc:x", 200, {"id": 1}))
            return u.AccountData()
        echt = u.anonymize
        n = []

        def anonym(*a, **k):
            n.append(1)
            if len(n) == 1:
                raise ValueError("Max Muster")
            return echt(*a, **k)
        with mock.patch.object(u, "fetch_account", side_effect=abruf), mock.patch.object(u, "anonymize", side_effect=anonym):
            bericht, konsole = self._bericht(konten)
        r = json.loads(bericht)
        self.assertEqual(("0: ValueError", []), (r["accounts"][0]["error"], r["accounts"][0]["calls"]))
        self.assertIsNone(r["accounts"][1]["error"])
        self.assertEqual({"id": 1}, r["accounts"][1]["calls"][0]["body"])
        for text in (bericht, konsole):
            self.assertNotIn("Muster", text)

    def test_fehlertexte_sind_fest(self):
        """Der feste Text eines Fehlers nennt weder Host noch Klasse noch Text vom Server."""
        geheim = "Gymnasium Musterstadt Max Muster 8b"
        cases = []
        with mock.patch.object(u, "_http", return_value=(200, json.dumps({"error": {"code": -9999, "message": geheim}}))):
            s = u.Session(f"https://{SERVER}", "x")
            with self.assertRaises(u.UntisError) as e:
                s.rpc("getKlassen")
            cases.append(e.exception)
        with mock.patch.object(u, "_http", return_value=(200, json.dumps({"data": {"error": {"data": {"messageKey": "app_error_x"}}}}))):
            with self.assertRaises(u.UntisError) as e:
                u.Session(f"https://{SERVER}", "x").legacy("api/exams", {})
            cases.append(e.exception)
            self.assertEqual("-1: WebUntis meldet einen Fehler (app_error_x)", e.exception.report())
        with mock.patch.object(u, "_http", return_value=(200, json.dumps({"data": {"error": {"data": {"messageKey": geheim}, "message": geheim}}}))):
            with self.assertRaises(u.UntisError) as e:
                u.Session(f"https://{SERVER}", "x").legacy("api/exams", {})
            cases.append(e.exception)
            self.assertEqual("-1: WebUntis meldet einen Fehler", e.exception.report())
        cases.append(u.http_error(500, json.dumps({"errorCode": geheim}), "exams"))
        cases.append(u.http_error(500, json.dumps({"errorCode": "ERR_X"}), "exams"))
        self.assertEqual("500: HTTP-Fehler 500 (ERR_X)", cases[-1].report())
        cases.append(u.http_error(500, json.dumps({"errorCode": "ERR.X"}), "exams"))   # Punkt: kein Aufzählungswert
        self.assertEqual("500: HTTP-Fehler 500", cases[-1].report())
        cases.append(u.http_error(500, json.dumps([1]), "exams"))
        cases.append(u.http_error(302, "", "exams"))
        with mock.patch.object(u, "_http", return_value=(200, "<html>Max Muster</html>")):
            with self.assertRaises(u.UntisError) as e:
                u.Session(f"https://{SERVER}", "x").rpc("getKlassen")
            cases.append(e.exception)
        with mock.patch.object(u.Session, "rpc", return_value=[{"id": 1, "name": "5a"}]):
            with self.assertRaises(u.UntisError) as e:
                u.Session(f"https://{SERVER}", "x").find_class_id(mock_daten.KLASSE_UNBEKANNT)
            cases.append(e.exception)
            self.assertEqual("0: Klasse nicht gefunden.", e.exception.report())
            self.assertIn(mock_daten.KLASSE_UNBEKANNT, str(e.exception))   # die Anzeige im Widget bleibt ausführlich
        err = urllib.error.URLError(ssl.SSLCertVerificationError(f"Hostname mismatch, certificate is not valid for {SERVER}"))
        with mock.patch.object(u._opener, "open", side_effect=err):
            with self.assertRaises(u.UntisError) as e:
                u._http("GET", f"https://{SERVER}/x", {})
            cases.append(e.exception)
            self.assertEqual("0: Keine Verbindung (SSLCertVerificationError)", e.exception.report())
            self.assertIn(SERVER, str(e.exception))
        for c in cases:
            self.assertTrue(c.report().startswith(f"{c.code}: "), c.report())
            for wort in ("Gymnasium", "Max", "8b", SERVER, "Muster"):
                self.assertNotIn(wort, c.report())

    def _bericht(self, accounts, passwort="geheim", vorbereiten=None, speichern=True):
        """cmd_diagnose mit diesen Zugängen; liefert (Text des Berichts, Ausgabe auf der Konsole).
        vorbereiten(Ordner) läuft nach dem Speichern der Passwörter, innerhalb der Sandbox."""
        with sandbox() as d:
            cfg = sp.Config(accounts=accounts)
            sp.save_config(cfg)
            if speichern:
                for a in accounts:
                    sp.store_password(a, passwort)
            if vorbereiten:
                vorbereiten(d)
            ziel = d / "bericht.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                sp.cmd_diagnose(argparse.Namespace(out=str(ziel)))
            # der zufällige Name des Testordners soll kurze Suchwörter („8b“, „max“) nicht zufällig treffen
            return ziel.read_text("utf-8"), buf.getvalue().replace(str(ziel), "<Datei>")

    KONTO = (SERVER, "gym-musterstadt", "max")
    TABU = ("max", "gym-musterstadt", SERVER, "secret-tool", "Musterstadt")

    def _ohne_konto(self, bericht, konsole, fehler):
        self.assertEqual(fehler, json.loads(bericht)["accounts"][0]["error"])
        for text in (bericht, konsole):
            for wort in self.TABU:
                self.assertNotIn(wort, text)

    def test_schluesselbund_zeitueberschreitung_lesen(self):
        echt = subprocess.run

        def lauf(cmd, *a, **k):
            if cmd[:2] == ["secret-tool", "lookup"]:
                raise subprocess.TimeoutExpired(cmd, 15)   # die Meldung nennt den Befehl samt Konto
            return echt(cmd, *a, **k)
        with mock.patch.object(sp.subprocess, "run", side_effect=lauf):
            bericht, konsole = self._bericht([sp.Account("a1", *self.KONTO)])
        self._ohne_konto(bericht, konsole, "0: Schlüsselbund nicht erreichbar (TimeoutExpired)")

    def test_schluesselbund_zeitueberschreitung_speichern_altdaten(self):
        """Das Passwort steht noch in der alten Klartextdatei und soll in den Schlüsselbund: Speichern hängt."""
        acc = sp.Account("a1", *self.KONTO)
        echt = subprocess.run

        def lauf(cmd, *a, **k):
            if cmd[:2] == ["secret-tool", "store"]:
                raise subprocess.TimeoutExpired(cmd, 15)
            return echt(cmd, *a, **k)

        def altdaten(d):
            sp.LEGACY_SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
            sp.LEGACY_SECRET_FILE.write_text(json.dumps({acc.secret_key: "geheim"}))
        with mock.patch.object(sp.subprocess, "run", side_effect=lauf):
            bericht, konsole = self._bericht([acc], vorbereiten=altdaten, speichern=False)
        self._ohne_konto(bericht, konsole, "0: Schlüsselbund nicht erreichbar (TimeoutExpired)")

    def test_schluesselbund_meldet_fehler_ohne_stderr(self):
        def ersatz(d):
            tool = Path(os.environ["PATH"]) / "secret-tool"
            tool.write_text("#!/bin/sh\necho \"gym-musterstadt max $*\" >&2\nexit 2\n")
            tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
        bericht, konsole = self._bericht([sp.Account("a1", *self.KONTO)], vorbereiten=ersatz)
        self._ohne_konto(bericht, konsole, "0: Schlüsselbund: Lesen fehlgeschlagen")

    def test_schluesselbund_nicht_erreichbar_fake(self):
        def aus(d):
            os.environ["FAKE_KEYRING_DOWN"] = "1"
        bericht, konsole = self._bericht([sp.Account("a1", *self.KONTO)], vorbereiten=aus)
        self._ohne_konto(bericht, konsole, "0: Schlüsselbund: Lesen fehlgeschlagen")

    def test_schluesselbund_werkzeug_fehlt(self):
        with mock.patch.object(sp.shutil, "which", return_value=None):
            with sandbox() as d:
                sp.save_config(sp.Config(accounts=[sp.Account("a1", *self.KONTO)]))
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    sp.cmd_diagnose(argparse.Namespace(out=str(d / "b.json")))
                bericht = (d / "b.json").read_text("utf-8")
                konsole = buf.getvalue().replace(str(d / "b.json"), "<Datei>")   # Zufallsname des Ordners
        self._ohne_konto(bericht, konsole, "0: Schlüsselbund-Werkzeug fehlt")

    def test_fehlertexte_vorlagen_passen_zu_beispielen(self):
        """Die Vorlagen der Datei (<Platzhalter>) und die Beispiele aus dem Code gehören zusammen."""
        for e in fehlertexte_aus_code():
            muster = "".join(".+" if t.startswith("<") and t.endswith(">") else re.escape(t)
                             for t in re.split(r"(<[A-Za-z]+>)", e["vorlage"]))
            self.assertTrue(re.fullmatch(muster, e["beispiel"]), e)
            self.assertTrue(re.match(r"^-?\d+: \S", e["beispiel"]), e)

    def test_verbindungsfehler_ohne_host(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()   # niemand lauscht mehr: Verbindung abgelehnt
        bericht, konsole = self._bericht([sp.Account("a1", f"http://127.0.0.1:{port}", "gym-musterstadt", "max")])
        r = json.loads(bericht)
        self.assertEqual("0: Keine Verbindung (ConnectionRefusedError)", r["accounts"][0]["error"])
        for text in (bericht, konsole):
            for wort in ("127.0.0.1", str(port), "gym-musterstadt", "max", "Errno"):
                self.assertNotIn(wort, text)

    def test_zertifikatsfehler_ohne_host(self):
        err = urllib.error.URLError(ssl.SSLCertVerificationError(f"certificate verify failed: Hostname mismatch, certificate is not valid for '{SERVER}'"))
        with mock.patch.object(u._opener, "open", side_effect=err):
            bericht, konsole = self._bericht([sp.Account("a1", SERVER, "gym-musterstadt", "max")])
        self.assertEqual("0: Keine Verbindung (SSLCertVerificationError)", json.loads(bericht)["accounts"][0]["error"])
        for text in (bericht, konsole):
            for wort in ("example", "Hostname", "certificate", "gym-musterstadt", "max"):
                self.assertNotIn(wort, text)

    def test_fremde_ausnahme_nur_typname(self):
        with mock.patch.object(u, "fetch_account", side_effect=RuntimeError("Pfad /home/max/geheim")):
            bericht, konsole = self._bericht([sp.Account("a1", SERVER, "s", "max")])
        self.assertEqual("0: RuntimeError", json.loads(bericht)["accounts"][0]["error"])
        for text in (bericht, konsole):
            self.assertNotIn("geheim", text)

    def test_serverfehler_ohne_servertext(self):
        antwort = json.dumps({"error": {"code": -9999, "message": "Max Muster in 8b gesperrt"}})
        with mock.patch.object(u, "_http", return_value=(200, antwort)):
            bericht, konsole = self._bericht([sp.Account("a1", SERVER, "gym-musterstadt", "max")])
        r = json.loads(bericht)
        self.assertEqual("-9999: WebUntis-Fehler", r["accounts"][0]["error"])
        for text in (bericht, konsole):
            for wort in ("Muster", "8b", "gesperrt", "gym-musterstadt", "max"):
                self.assertNotIn(wort, text)


    def test_fenster_ruft_ohne_ausgabe_und_ohne_fremden_text(self):
        """Das Einstellungsfenster ruft write_diagnose; es gibt keine Zeile aus und kein Text einer Ausnahme gelangt in
        die Oberfläche (fester Text, SI-7)."""
        with sandbox() as d:
            cfg = sp.Config(accounts=[sp.Account("a1", *self.KONTO)])
            sp.save_config(cfg)
            sp.store_password(cfg.accounts[0], "geheim")
            ziel = d / "b.json"
            zeilen = []
            with mock.patch.object(u, "fetch_account", side_effect=RuntimeError("Pfad /home/max/geheim")):
                sp.write_diagnose(sp.load_config(), ziel, say=zeilen.append)
            self.assertEqual("0: RuntimeError", json.loads(ziel.read_text("utf-8"))["accounts"][0]["error"])
            self.assertEqual(1, len(zeilen))
            with self.assertRaises(OSError):   # nicht beschreibbar: das Fenster zeigt DIAGNOSE_FEHLER, nie den Text
                sp.write_diagnose(sp.load_config(), d / "fehlt" / "b.json", say=zeilen.append)
        for text in (sp.DIAGNOSE_VORHER, sp.DIAGNOSE_NACHHER, sp.DIAGNOSE_OHNE_ZUGANG, sp.DIAGNOSE_LAEUFT,
                     sp.DIAGNOSE_FEHLER):
            for wort in ("max", "Muster", "geheim", "/home"):
                self.assertNotIn(wort, text)
        self.assertIn("Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; "
                      "Passwörter kommen nie hinein.", sp.DIAGNOSE_VORHER)
        self.assertEqual("Diagnose wird erstellt … (kann eine halbe Minute dauern)", sp.DIAGNOSE_LAEUFT)
        self.assertEqual("Bitte zuerst einen Zugang hinzufügen.", sp.DIAGNOSE_OHNE_ZUGANG)

    def test_fenster_meldung_nur_feste_texte(self):
        """Was das Fenster anzeigt: bei einem Fehler genau der feste Satz, bei Erfolg nur der Dateiname ohne Pfad."""
        boese = RuntimeError(f"/home/max/geheim gym-musterstadt {SERVER}")
        text, fehler = ui.diagnose_meldung(None, boese)
        self.assertEqual((sp.DIAGNOSE_FEHLER, True), (text, fehler))
        for err in (OSError(13, "Keine Berechtigung", "/home/max/geheim/b.json"), boese, u.UntisError(1, f"gym-musterstadt {SERVER}", "fest")):
            self.assertEqual((sp.DIAGNOSE_FEHLER, True), ui.diagnose_meldung("b.json", err))
        text, fehler = ui.diagnose_meldung("/home/max/geheim/b.json", None)
        self.assertFalse(fehler)
        self.assertTrue(text.startswith("Gespeichert: b.json. "))
        for wort in ("/home", "max", "geheim"):
            self.assertNotIn(wort, text)

    def test_fenster_ruft_write_diagnose_mit_stummem_say(self):
        with sandbox() as d:
            with mock.patch.object(sp, "write_diagnose") as w, mock.patch.object(sp, "load_config"):
                self.assertEqual("b.json", ui.diagnose_schreiben(d / "x" / "b.json"))
            say = w.call_args.kwargs["say"]
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertIsNone(say("Zugang 1: 3 Anfragen aufgezeichnet, Fehler: geheim"))
            self.assertEqual("", out.getvalue() + err.getvalue())

    def test_ohne_passwort_keine_anmeldung(self):
        """SI-2: ohne Passwort im Schlüsselbund meldet sich die Diagnose nicht an."""
        with sandbox() as d:
            cfg = sp.Config(accounts=[sp.Account("a1", *self.KONTO)])
            sp.save_config(cfg)   # kein store_password
            ziel = d / "b.json"
            with mock.patch.object(u, "fetch_account") as f:
                sp.write_diagnose(sp.load_config(), ziel, say=lambda _z: None)
            self.assertEqual(0, f.call_count)
            self.assertEqual("0: Kein Passwort im Schlüsselbund",
                             json.loads(ziel.read_text("utf-8"))["accounts"][0]["error"])


class Schutz(unittest.TestCase):
    """Die Tests laufen nie gegen die echte Konfiguration des Benutzers."""

    def test_ordner_liegen_im_testordner(self):
        for d in (sp.CONFIG_DIR, sp.CACHE_DIR, sp.DATA_DIR, sp.AUTOSTART_DIR):
            self.assertTrue(d.resolve().is_relative_to(TEST_HOME), d)

    def test_nicht_die_echten_ordner(self):
        echt = Path(pwd.getpwuid(os.getuid()).pw_dir)   # nicht $HOME: das kann ein Test umbiegen
        for d in (sp.CONFIG_DIR, sp.CACHE_DIR, sp.DATA_DIR):
            self.assertNotIn(d.resolve(), (echt / ".config" / sp.APP, echt / ".cache" / sp.APP,
                                           echt / ".local" / "share" / sp.APP))

    def test_bilder_ohne_eigene_ordner_brechen_ab(self):
        # einstellungen.py --bild liest und schreibt die Konfiguration: ohne eigene Ordner läuft es nicht an
        # Der Heimatordner ist hier ein Ordner im Testordner: der echte Pfad wird nie berührt.
        heim = TEST_HOME / "heim"
        with mock.patch.object(Path, "home", return_value=heim), \
                mock.patch.object(sp, "CONFIG_DIR", heim / ".config" / sp.APP), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(ui.main(["--bild", "x.png"]), 2)
        self.assertIn("eigene", err.getvalue())
        self.assertFalse((heim / ".config").exists())

    def test_bilder_mit_eigenen_ordnern_laufen_an(self):
        self.assertFalse(ui.echte_ordner())


class Info(unittest.TestCase):
    """Texte der Info und Farben des Einstellungsfensters (ohne Fenster; GTK nur, wo es da ist)."""

    def test_lizenztext_gleich_datei(self):
        self.assertEqual((HERE.parent / "LICENSE").read_text("utf-8"), ui.LIZENZ)

    def test_texte_und_links(self):
        self.assertEqual("Inoffizielles Projekt, nicht mit der Untis GmbH verbunden.", ui.INFO_INOFFIZIELL)
        self.assertEqual("Keine Werbung, kein Tracking, keine Server außer WebUntis.", ui.INFO_VERSPRECHEN)
        self.assertEqual("© 2026 tgd1975 · MIT-Lizenz", ui.INFO_COPYRIGHT)
        links = ui.info_links()
        self.assertEqual(["Website", "Anleitung für Linux", "Quelltext", "Problem melden", "Auf meinem Gerät geprüft"],
                         [t for t, _ in links])
        self.assertTrue(all(url.startswith("https://") for _, url in links))
        self.assertTrue(links[-1][1].startswith(sp.GERAET_VORLAGE + "&plattform=Linux%20%28Conky%29"))

    def test_geraet_link_ohne_rechner_und_benutzername(self):
        """SI-7: Rechner- und Benutzername stehen nie im Link, weder roh noch kodiert."""
        import getpass, socket, urllib.parse
        link = sp.geraet_link_hier()
        felder = [t.split("=", 1)[0] for t in link.split("?", 1)[1].split("&")]
        reihe = ["template", "plattform", "geraet", "system", "version"]
        self.assertEqual(felder, [f for f in reihe if f in felder])   # nur diese, in dieser Reihenfolge
        self.assertTrue(set(felder) <= set(reihe))
        erlaubt = (sp.geraet_dmi() + " " + sp.system_text()).lower()
        for name in (socket.gethostname(), getpass.getuser()):
            if len(name) >= 4 and name.lower() not in erlaubt:
                self.assertNotIn(name.lower(), link.lower())
                self.assertNotIn(urllib.parse.quote(name, safe="").lower(), link.lower())

    def test_geraet_link_ohne_release_ohne_version(self):
        from unittest import mock
        with mock.patch.object(sp, "app_version", return_value="Entwicklungsstand"):
            self.assertNotIn("version=", sp.geraet_link_hier())
        with mock.patch.object(sp, "app_version", return_value="2.0.0-beta.7"):
            self.assertTrue(sp.geraet_link_hier().endswith("&version=2.0.0-beta.7"))

    # dasselbe Beispiel in allen Tests der Plattformen (Android AboutTest, Swift AppInfoTests, Windows Test.cs)
    BEISPIEL = ("https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml&plattform=Linux%20%28Conky%29"
                "&geraet=M%C3%BCller%20Laptop%20X1&system=Ubuntu%2024.04.1%20LTS%2C%20GNOME%20%28wayland%29&version=2.0.0-beta.7")

    def test_geraet_link_beispiel(self):
        self.assertEqual(self.BEISPIEL, sp.geraet_link("Linux (Conky)", "Müller Laptop X1", "Ubuntu 24.04.1 LTS, GNOME (wayland)", "2.0.0-beta.7"))

    def test_geraet_link_leere_werte_und_sonderzeichen(self):
        self.assertEqual(sp.GERAET_VORLAGE + "&plattform=Android&system=Android%2015&version=2.0.0",
                         sp.geraet_link("Android", "  ", "Android 15", " 2.0.0 "))
        self.assertEqual(sp.GERAET_VORLAGE + "&plattform=iPhone%20oder%20iPad&geraet=a%26b%3Dc%2Bd%2Fe%25%23%27%2A~_.-",
                         sp.geraet_link("iPhone oder iPad", "a&b=c+d/e%#'*~_.-", "", ""))
        self.assertTrue(sp.geraet_link("Mac", "Mac14,2", "macOS 15.1", "2.0.0").startswith("https://"))   # SI-5
        self.assertEqual(sp.GERAET_VORLAGE + "&plattform=Mac", sp.geraet_link("Mac", "", "", ""))

    def test_geraet_modell(self):
        self.assertEqual("samsung SM-S918B", sp.geraet_modell("samsung", "SM-S918B"))
        self.assertEqual("LENOVO 20XW", sp.geraet_modell("LENOVO", "LENOVO 20XW"))
        self.assertEqual("Pixel 7", sp.geraet_modell("", "Pixel 7"))
        self.assertEqual("Dell", sp.geraet_modell("Dell", ""))
        self.assertEqual("", sp.geraet_modell("", ""))

    def test_geraet_und_system_aus_dateien(self):
        with tempfile.TemporaryDirectory() as t:
            dmi = Path(t) / "dmi"; dmi.mkdir()
            (dmi / "sys_vendor").write_text("LENOVO\n"); (dmi / "product_name").write_text("83DJ\n")
            self.assertEqual("LENOVO 83DJ", sp.geraet_dmi(str(dmi)))
            self.assertEqual("", sp.geraet_dmi(str(Path(t) / "fehlt")))
            osr = Path(t) / "os-release"
            osr.write_text('NAME="Ubuntu"\nPRETTY_NAME="Ubuntu 24.04.1 LTS"\n')
            self.assertEqual("Ubuntu 24.04.1 LTS, GNOME (wayland)", sp.system_text(str(osr), "ubuntu:GNOME", "wayland"))
            self.assertEqual("Ubuntu 24.04.1 LTS, KDE", sp.system_text(str(osr), "KDE", ""))
            self.assertEqual("Ubuntu 24.04.1 LTS", sp.system_text(str(osr), "", ""))
            self.assertEqual("GNOME (x11)", sp.system_text(str(Path(t) / "fehlt"), "GNOME", "x11"))
            self.assertEqual("", sp.system_text(str(Path(t) / "fehlt"), "", ""))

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


@unittest.skipUnless(MOCK, "Mock-Server nicht angegeben")
class AgainstMock(unittest.TestCase):
    def setUp(self):
        urllib.request.urlopen(MOCK + "/_config?examsRest=200").read()

    def test_student_account(self):
        acc = u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim")
        self.assertEqual(1, len(acc.children))
        cd = acc.children[0]
        self.assertEqual((1234, "Max Muster", 71, "8b"), (cd.child.id, cd.child.name, cd.child.classId, cd.child.className))
        self.assertEqual({}, cd.errors)
        self.assertTrue(cd.lessons and all(l.periodFrom for l in cd.lessons))
        self.assertEqual(4, len(cd.homework)); self.assertEqual(1, sum(h.completed for h in cd.homework))
        self.assertEqual(2, len(cd.exams)); self.assertEqual("Mathematik", cd.exams[0].subject)
        self.assertEqual({"absence", "late", "entry"}, {c.kind for c in cd.classreg})   # zwei Abrufe, eine Liste
        self.assertEqual({"news", "message"}, {m.kind for m in acc.messages})
        self.assertEqual("Schulfrei am Freitag", next(m for m in acc.messages if m.kind == "news").subject)
        log = json.loads(urllib.request.urlopen(MOCK + "/_log").read())
        rest = [x for x in log if "/api/rest/" in x["path"] and not x["path"].endswith("app/data")]
        self.assertTrue(rest and all(x["tenant"] == "4711" and x["auth"].startswith("Bearer ") for x in rest[-4:]))

    def test_ferien_nur_auf_wunsch(self):
        # Standard: keine Ferien, auch an einem Tag mitten in den Weihnachtsferien des Mocks (RFB-43)
        weihnachten = dt.date(2026, 12, 24)
        lessons = lambda: u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim", today=weihnachten).children[0].lessons
        self.assertTrue(lessons())
        urllib.request.urlopen(MOCK + "/_config?ferien=1").read()
        try:
            self.assertEqual([], lessons())
        finally:
            urllib.request.urlopen(MOCK + "/_config?ferien=0").read()
        self.assertTrue(lessons())

    def test_parent_account_two_children(self):
        acc = u.fetch_account(MOCK, "gym-musterstadt", "eltern", "geheim")
        names = [c.child.name for c in acc.children]
        self.assertEqual(["Max Muster", "Mia Muster"], names)
        mia = acc.children[1]
        self.assertEqual((52, "5a"), (mia.child.classId, mia.child.className))
        self.assertEqual(2, len(mia.homework))            # nur Mias Klasse
        self.assertEqual(["Deutsch"], [e.subject for e in mia.exams])
        self.assertEqual(["entry"], [c.kind for c in mia.classreg])
        self.assertTrue(all(l.className == "5a" for l in mia.lessons))

    def test_exam_fallback_to_legacy(self):
        urllib.request.urlopen(MOCK + "/_config?examsRest=403").read()
        try:
            acc = u.fetch_account(MOCK, "gym-musterstadt", "eltern", "geheim")
        finally:
            urllib.request.urlopen(MOCK + "/_config?examsRest=200").read()
        self.assertEqual(["Deutsch"], [e.subject for e in acc.children[1].exams])
        self.assertEqual(2, len(acc.children[0].exams))
        self.assertNotIn("exams", acc.children[0].errors)

    def test_classreg_method_missing(self):
        urllib.request.urlopen(MOCK + "/_config?classreg=0").read()
        try:
            acc = u.fetch_account(MOCK, "gym-musterstadt", "eltern", "geheim")
        finally:
            urllib.request.urlopen(MOCK + "/_config?classreg=1").read()
        self.assertEqual(u.CLASSREG_NOT_OFFERED, acc.children[0].errors["classreg"])
        self.assertNotIn("absences", acc.children[0].errors)    # Abwesenheiten kommen trotzdem

    def test_bad_login(self):
        with self.assertRaises(u.UntisError) as e:
            u.fetch_account(MOCK, "gym-musterstadt", "eltern", "falsch")
        self.assertEqual(-8504, e.exception.code)

    def test_school_search(self):
        r = u.search_schools("muster", [MOCK + "/schoolquery2"])
        self.assertEqual("gym-musterstadt", r[0]["loginName"])

    def test_diagnose_ohne_mock_inhalte(self):
        """Zwei Zugänge am Mock-Server: kein Name, kein Text, keine Kennung, kein Passwort im Bericht."""
        konten = [sp.Account("a1", MOCK, "gym-musterstadt", "eltern"), sp.Account("a2", MOCK, "gym-musterstadt", "max")]
        echte = []   # die echten Sitzungskennungen und Token dieses Laufs (SI-4): dürfen nirgends im Bericht stehen
        login, token = u.Session.login, u.Session._ensure_token

        def login_merken(sess, *a, **k):
            login(sess, *a, **k)
            echte.append(sess.session_id)

        def token_merken(sess):
            token(sess)
            echte.append(sess.token)
        with mock.patch.object(u.Session, "login", login_merken), mock.patch.object(u.Session, "_ensure_token", token_merken):
            bericht, konsole = Diagnose._bericht(self, konten)
        self.assertGreaterEqual(len([x for x in echte if x and len(x) >= 16]), 4)   # je Zugang Sitzung und Token
        for geheim in echte:
            self.assertNotIn(geheim, bericht)
            self.assertNotIn(geheim, konsole)
        r = json.loads(bericht)
        erlaubt = (re.compile(r"<Text, \d+ Zeichen>"), re.compile(r"<Datum>"), u.DATE_RE,
                   re.compile(r"… \d+ Einträge insgesamt"), u.ENUM_RE)
        zahlen_unter_id, schluessel = [], []

        def lauf(v, k=""):
            if isinstance(v, dict):
                for kk, x in v.items():
                    schluessel.append(kk)
                    lauf(x, kk)
            elif isinstance(v, list):
                for x in v:
                    lauf(x, k)
            elif isinstance(v, str):
                self.assertTrue(v == "" or any(p.fullmatch(v) for p in erlaubt), (k, v))
                if k in u.KEEP_STRING_KEYS:
                    self.assertTrue(v == "" or u.ENUM_RE.fullmatch(v) or u.DATE_RE.fullmatch(v) or v.startswith("<"), (k, v))
            elif isinstance(v, int) and not isinstance(v, bool) and v > 0 and u.is_id_key(k):   # 0 und -1 bleiben
                zahlen_unter_id.append(v)
        for acc in r["accounts"]:
            self.assertIsNone(acc["error"])
            lauf([c["body"] for c in acc["calls"]])   # "what" ist der feste Pfad, nicht Teil der Antwort
        self.assertTrue(zahlen_unter_id)
        self.assertEqual(list(range(1, max(zahlen_unter_id) + 1)), sorted(set(zahlen_unter_id)))   # lückenlos ab 1
        for echt in ("1234", "1235", "900", "71", "52", "4711"):
            self.assertNotIn(echt, schluessel)
        self.assertFalse(set(zahlen_unter_id) & {1234, 1235, 900, 4711})
        for wort in ("Muster", "Max", "Mia", "Mathematik", "Deutsch", "Elternabend", "Schulfrei", "Müller", "geheim",
                     "eltern", "max", "JSESSIONID", "Bearer", "token", "gym-musterstadt", MOCK, "127.0.0.1"):
            self.assertNotIn(wort, bericht.replace(r"\u", ""), wort)
            self.assertNotIn(wort, konsole, wort)
        # gleiche Kennung = gleiche Nummer über beide Zugänge: Max (1234) ist beim Elternkonto das erste Kind und
        # beim Schülerkonto die eigene personId
        def antwort(acc, was):
            return next(c["body"] for c in acc["calls"] if c["what"] == was)
        kind = antwort(r["accounts"][0], "api/rest/view/v1/timetable/menu")["dependents"][0]["resource"]["id"]
        self.assertEqual(kind, antwort(r["accounts"][1], "rpc:authenticate")["personId"])

    def test_diagnose_unbekannte_klasse_ohne_klassenname(self):
        """Eine eingetragene, unbekannte Klasse steht weder im Bericht noch in der Konsole (im Widget schon)."""
        konto = sp.Account("a1", MOCK, "gym-musterstadt", "max", mock_daten.KLASSE_UNBEKANNT)
        fehler = u.UntisError(403, "Keine Berechtigung (von der Schule nicht freigegeben).")
        with mock.patch.object(u.Session, "upcoming", side_effect=fehler):
            acc = u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim", mock_daten.KLASSE_UNBEKANNT)
            self.assertIn(mock_daten.KLASSE_UNBEKANNT, acc.children[0].errors["timetable"])    # Anzeige: ausführlich
            bericht, konsole = Diagnose._bericht(self, [konto])
        r = json.loads(bericht)
        self.assertEqual([{"timetable": "0: Klasse nicht gefunden."}], [{k: v for k, v in e.items() if k == "timetable"}
                                                                       for e in r["accounts"][0]["sectionErrors"]])
        for text in (bericht, konsole):
            self.assertNotIn(mock_daten.KLASSE_UNBEKANNT, text)

    def test_cli_render_all_widgets(self):
        with sandbox():
            cfg = sp.Config(accounts=[sp.Account("a1", MOCK, "gym-musterstadt", "eltern")])
            sp.save_config(cfg)
            sp.store_password(cfg.accounts[0], "geheim")
            sp.refresh_all(sp.load_config(), force=True)
            states = {a.id: sp.load_state(a) for a in cfg.accounts}
            self.assertEqual(2, len(states["a1"].children))
            now = dt.datetime.now()
            for w in ("timetable", "homework", "exams", "classreg", "absences", "messages", "all", "overview"):
                for kid in ("alle", "mia", "1234"):
                    out = sp.render(cfg, states, w, kid, now)
                    self.assertTrue(out.strip(), (w, kid))
                    self.assertNotIn("Kein passendes Kind", out)
            self.assertIn("Mia Muster", sp.render(cfg, states, "homework", "mia", now))
            self.assertIn("Elternabend", sp.render_plain(cfg, states, "messages", "alle", now))
            self.assertIn("Klassenbucheinträge", sp.render_plain(cfg, states, "all", "1234", now, ["classreg"]))
            ov = sp.render_plain(cfg, states, "overview", "alle", now)
            self.assertIn("Elternabend", ov); self.assertIn("Schulfrei", ov)
            self.assertEqual(["Max", "Mia"], [k.name.split()[0] for k in sp.select_kids(sp.all_kids(cfg, states), "alle")])
            self.assertEqual(2, len(sp.select_kids(sp.all_kids(cfg, states), "Muster")))


@unittest.skipUnless(MOCK, "Mock-Server nicht angegeben")
class AbrufRobust(unittest.TestCase):
    """Sollverhalten des Abrufs (Konzept review.md, Inhalt 2, RF-2) gegen den Mock; Fälle über /_config?fehler=…
    (Kopf von tools/mock_untis.py). Dieselben Fälle prüfen Android, iPhone/Mac und Windows."""
    HEUTE = dt.date(2026, 12, 7)   # ein Montag vor den Ferien des Mocks: der Stundenplan hängt nicht vom Tag des Laufs ab
    REST = "rest/view/v1/"

    def setUp(self):
        self.config("reset=1")
        self.addCleanup(self.config, "reset=1")

    @staticmethod
    def config(query):
        urllib.request.urlopen(f"{MOCK}/_config?{query}").read()

    @staticmethod
    def log():
        return json.loads(urllib.request.urlopen(MOCK + "/_log").read())

    def abruf(self, user="eltern", **kw):
        self.config("heute=20261207")
        n = len(self.log())
        try:
            return u.fetch_account(MOCK, "gym-musterstadt", user, "geheim", today=self.HEUTE, **kw)
        finally:
            self.verlauf = self.log()[n:]

    def anmeldungen(self):
        return [x["method"] for x in self.verlauf if x["method"] in ("authenticate", "logout")]

    # -------------------------------------------------------------- 401
    def test_401_einmal_je_sitzung_abmelden_und_neu_anmelden(self):
        self.config(f"fehler={self.REST}exams:401:1")
        acc = self.abruf()
        self.assertEqual(["authenticate", "logout", "authenticate", "logout"], self.anmeldungen())
        self.assertEqual([{}, {}], [c.errors for c in acc.children])
        self.assertEqual(2, len(acc.children[0].exams))

    def test_401_danach_ist_es_ein_fehler_des_bereichs(self):
        self.config(f"fehler={self.REST}exams:401")
        acc = self.abruf()
        self.assertEqual(2, self.anmeldungen().count("authenticate"))   # nicht je Kind und Bereich eine weitere
        for cd in acc.children:
            self.assertTrue(cd.errors["exams"].startswith("HTTP-Fehler 401"), cd.errors)
            self.assertEqual(["exams"], list(cd.errors))
            self.assertTrue(cd.homework)
        self.assertEqual("", acc.error)

    def test_neuanmeldung_gescheitert_ist_ein_fehler_des_zugangs(self):
        self.config(f"fehler={self.REST}exams:401:1,authenticate:rpc-8504:-1:1")
        with self.assertRaises(u.UntisError) as e:
            self.abruf()
        self.assertEqual((-8504, True), (e.exception.code, e.exception.account))
        self.assertEqual(["authenticate", "logout", "authenticate"], self.anmeldungen())

    def test_neuanmeldung_gescheitert_stoppt_die_automatische_wiederholung(self):
        konto = sp.Account("a1", MOCK, "gym-musterstadt", "eltern")
        with sandbox():
            sp.store_password(konto, "geheim")
            gut = sp.refresh_account(konto)
            self.assertEqual(2, len(gut.children))
            self.config(f"fehler={self.REST}exams:401:1,authenticate:rpc-8504:-1:1")
            data = sp.refresh_account(konto)
            self.assertEqual(-8504, data.errorCode)
            self.assertEqual(2, len(data.children))                 # die alten Daten bleiben
            self.assertFalse(sp.needs_refresh(sp.Config(), data))   # und es wird nicht von selbst erneut angemeldet

    # -------------------------------------------------------------- Kinderliste
    def test_kinderliste_ohne_antwort_ist_ein_fehler_des_zugangs(self):
        for art in ("abbruch", "503"):
            self.config("reset=1")
            self.config(f"fehler={self.REST}timetable/menu:{art}")
            with self.assertRaises(u.UntisError) as e:
                self.abruf()
            self.assertTrue(e.exception.connection and not e.exception.account, art)
            self.assertEqual(["authenticate", "logout"], self.anmeldungen())

    def test_kinderliste_ohne_antwort_laesst_die_alten_daten_stehen(self):
        konto = sp.Account("a1", MOCK, "gym-musterstadt", "eltern")
        with sandbox():
            sp.store_password(konto, "geheim")
            sp.refresh_account(konto)
            self.config(f"fehler={self.REST}timetable/menu:abbruch")
            data = sp.refresh_account(konto)
            self.assertIn("Keine Verbindung", data.error)
            self.assertEqual(["Max Muster", "Mia Muster"], [c.child.name for c in data.children])
            self.assertTrue(data.children[0].homework)
            self.assertTrue(sp.needs_refresh(sp.Config(), data) or data.fetchedAt)   # später wieder (5 min)

    def test_kinderliste_401_nach_der_neuanmeldung_ist_ein_fehler_des_zugangs(self):
        for fehler in (f"{self.REST}timetable/menu:401", f"{self.REST}timetable/menu:401,{self.REST}app/data:401"):
            self.config("reset=1")
            self.config(f"fehler={fehler}")
            with self.assertRaises(u.UntisError) as e:
                self.abruf()
            self.assertEqual((401, True), (e.exception.code, e.exception.account), fehler)
            self.assertEqual(["authenticate", "logout", "authenticate", "logout"], self.anmeldungen())   # nur eine Neuanmeldung

    def test_kinderliste_401_laesst_die_alten_daten_stehen(self):
        konto = sp.Account("a1", MOCK, "gym-musterstadt", "eltern")
        with sandbox():
            sp.store_password(konto, "geheim")
            sp.refresh_account(konto)
            self.config(f"fehler={self.REST}timetable/menu:401,{self.REST}app/data:401")
            data = sp.refresh_account(konto)
            self.assertEqual(401, data.errorCode)
            self.assertEqual(["Max Muster", "Mia Muster"], [c.child.name for c in data.children])   # nicht leer, nicht überschrieben
            self.assertTrue(data.children[0].homework)

    def test_kinderliste_abgesagt_faellt_auf_die_naechste_quelle_zurueck(self):
        self.config(f"fehler={self.REST}timetable/menu:403")
        acc = self.abruf()
        self.assertEqual(["Max Muster", "Mia Muster"], [c.child.name for c in acc.children])

    # -------------------------------------------------------------- unerwartete Antworten
    def test_bereich_mit_unerwarteter_antwort(self):
        self.config(f"fehler={self.REST[:-1]}/classreg/homework/list:kaputt")
        acc = self.abruf()
        for cd in acc.children:
            self.assertEqual({"homework": u.UNEXPECTED}, cd.errors)
            self.assertEqual({"homework": "0: " + u.UNEXPECTED}, cd.errorsReport)
            self.assertTrue(cd.lessons and cd.exams)
        self.assertEqual("", acc.error)

    def test_bereich_mit_html_statt_json(self):
        self.config(f"fehler={self.REST}exams:keinjson")
        acc = self.abruf()
        self.assertEqual(["exams"], list(acc.children[0].errors))
        self.assertTrue(acc.children[0].errors["exams"].startswith("Unerwartete Antwort"))
        self.assertTrue(acc.children[0].homework)

    def test_bereich_mit_text_statt_liste_im_rpc(self):
        self.config("fehler=getClassregEvents:kaputt")
        acc = self.abruf()
        self.assertEqual(["classreg"], list(acc.children[0].errors))
        self.assertTrue(acc.children[0].lessons)

    def test_ausnahme_beim_auslesen_ist_ein_fehler_des_bereichs(self):
        with mock.patch.object(u, "parse_exam_rest", side_effect=KeyError("x")):
            acc = self.abruf()
        for cd in acc.children:
            self.assertEqual({"exams": u.UNEXPECTED}, cd.errors)
            self.assertTrue(cd.homework and cd.lessons)

    def test_unmoegliche_tage_zaehlen_nicht(self):
        self.config("ungueltigesDatum=1")
        acc = self.abruf("max")
        cd = acc.children[0]
        self.assertEqual({}, cd.errors)
        self.assertEqual(4, len(cd.homework))
        self.assertFalse([l for l in cd.lessons if l.date == 20261345])
        self.assertEqual([0, 0, 0, 0], [u.parse_date(x) for x in ("2026-02-30", 20261345, "20261301", float("nan"))])
        self.assertEqual(20240229, u.parse_date("2024-02-29"))   # Schalttag

    def test_http_ausnahmen_sind_verbindungsfehler(self):
        import http.client
        for ausnahme in (http.client.IncompleteRead(b""), http.client.BadStatusLine("x"), http.client.LineTooLong("x")):
            with mock.patch.object(u._opener, "open", side_effect=ausnahme):
                with self.assertRaises(u.UntisError) as e:
                    u._http("GET", "https://x.example/", {})
            self.assertTrue(e.exception.connection, ausnahme)
        with mock.patch.object(u._opener, "open", side_effect=http.client.InvalidURL("x")):
            with self.assertRaises(u.UntisError) as e:
                u._http("GET", "https://x.example/", {})
        self.assertEqual(("Ungültige Server-Adresse.", False), (str(e.exception), e.exception.connection))

    # -------------------------------------------------------------- Verbindungsfehler im Bereich
    def test_verbindungsfehler_im_bereich_behaelt_die_letzten_daten(self):
        gut = self.abruf()
        for ziel, art, bereich in ((f"{self.REST}exams", "abbruch", "exams"), (f"{self.REST[:-1]}/classreg/homework/list", "503", "homework"),
                                   ("getTimetable", "503", "timetable"), (f"{self.REST[:-1]}/classreg/homework/list", "502", "homework")):
            self.config("reset=1")
            self.config(f"fehler={ziel}:{art}")
            acc = self.abruf(previous=gut)
            for neu, alt in zip(acc.children, gut.children):
                self.assertEqual(alt.__dict__[{"exams": "exams", "homework": "homework", "timetable": "lessons"}[bereich]],
                                 neu.__dict__[{"exams": "exams", "homework": "homework", "timetable": "lessons"}[bereich]], ziel)
                self.assertEqual([bereich], list(neu.errors), ziel)
                self.assertEqual((alt.child.classId, alt.child.className), (neu.child.classId, neu.child.className))
            self.assertEqual(gut.children[0].lessons[:1], acc.children[0].lessons[:1])
            self.assertTrue(acc.children[0].errors[bereich].startswith(("Keine Verbindung", "HTTP-Fehler 50")))
            self.assertEqual("", acc.error)
            # ohne letzte Daten: leer, dazu der Fehler (wie bisher)
            leer = self.abruf()
            self.assertEqual([], leer.children[0].__dict__[{"exams": "exams", "homework": "homework", "timetable": "lessons"}[bereich]])

    def test_klassenbuch_und_abwesenheiten_bleiben_getrennt_erhalten(self):
        gut = self.abruf()
        self.config("fehler=classreg/absences:abbruch")
        acc = self.abruf(previous=gut)
        self.assertEqual(sorted(c.kind for c in gut.children[0].classreg), sorted(c.kind for c in acc.children[0].classreg))
        self.assertEqual(["absences"], list(acc.children[0].errors))
        self.config("reset=1")
        self.config("fehler=getClassregEvents:abbruch")
        acc = self.abruf(previous=gut)
        self.assertEqual(sorted(c.kind for c in gut.children[0].classreg), sorted(c.kind for c in acc.children[0].classreg))
        self.assertEqual(["classreg"], list(acc.children[0].errors))

    def test_absage_des_servers_leert_den_bereich_wie_bisher(self):
        gut = self.abruf()
        self.config("fehler=classreg/absences:403")
        acc = self.abruf(previous=gut)
        cd = acc.children[0]
        self.assertEqual(["absences"], list(cd.errors))
        self.assertEqual(["entry", "entry"], [c.kind for c in cd.classreg])   # die Abwesenheiten sind weg, nicht erhalten

    # -------------------------------------------------------------- Mitteilungen
    def test_mitteilungen_gescheitert_nachrichten_des_tages_kommen(self):
        self.config("messagesRest=403")
        acc = self.abruf("max")
        self.assertEqual("Keine Berechtigung (von der Schule nicht freigegeben).", acc.messagesError)
        self.assertEqual(["news"], [m.kind for m in acc.messages])

    def test_nachrichten_des_tages_fehlen_ist_kein_fehler(self):
        self.config("news=404")
        acc = self.abruf("max")
        self.assertEqual("", acc.messagesError)
        self.assertEqual(["message", "message"], [m.kind for m in acc.messages])

    def test_beide_quellen_gescheitert(self):
        self.config("messagesRest=403&news=403")
        acc = self.abruf("max")
        self.assertNotEqual("", acc.messagesError)
        self.assertEqual([], acc.messages)

    def test_mitteilungen_ohne_antwort_behalten_die_letzten(self):
        gut = self.abruf("max")
        self.config(f"fehler={self.REST}messages:abbruch")
        acc = self.abruf("max", previous=gut)
        self.assertTrue(acc.messagesError.startswith("Keine Verbindung"))
        self.assertEqual([m.subject for m in gut.messages if m.kind == "message"],
                         [m.subject for m in acc.messages if m.kind == "message"])
        self.assertEqual(["news"], [m.kind for m in acc.messages if m.kind == "news"])   # frisch, nicht von gestern

    # -------------------------------------------------------------- Namen
    def test_leerer_name_wird_kind_mit_nummer(self):
        self.config("namenLeer=1")
        acc = self.abruf()
        self.assertEqual(["Kind 1234", "Kind 1235"], [c.child.name for c in acc.children])
        self.assertEqual("Kind", u.first_name(acc.children[0].child.name))
        self.assertEqual(("", "Max", "Max"), (u.first_name(""), u.first_name("Max Muster"), u.first_name("  Max  ")))
        # die Übersicht stürzt auch bei einem leeren Namen nicht ab
        kinder = [u.ChildData(u.Child(1, "")), u.ChildData(u.Child(2, "  "))]
        self.assertEqual([], u.overview(kinder, [], dt.datetime(2026, 12, 7, 8, 0)))

    # -------------------------------------------------------------- Rückfälle
    def test_hausuebungen_rueckfall_bei_400_403_404_405(self):
        for status in (400, 403, 404, 405):
            self.config(f"homeworkRest={status}")
            acc = self.abruf("max")
            self.assertEqual({}, acc.children[0].errors, status)
            self.assertEqual(4, len(acc.children[0].homework), status)
            self.assertTrue([x for x in self.verlauf if x["path"].endswith("api/homeworks/lessons")], status)

    def test_hausuebungen_ohne_rueckfall_bei_5xx(self):
        self.config("homeworkRest=500")
        acc = self.abruf("max")
        self.assertTrue(acc.children[0].errors["homework"].startswith("HTTP-Fehler 500"))
        self.assertFalse([x for x in self.verlauf if x["path"].endswith("api/homeworks/lessons")])

    def test_zeitraum_wird_bei_7004_und_8507_kleiner(self):
        spans = lambda: [x["span"] for x in self.verlauf if x["method"] == "getTimetable"]
        self.config("fehler=getTimetable:rpc-7004:1")
        acc = self.abruf("max")
        self.assertEqual([13, 6], spans())
        self.assertTrue(acc.children[0].lessons)
        self.config("reset=1")
        self.config("fehler=getTimetable:rpc-8507:2")
        acc = self.abruf("max")
        self.assertEqual([13, 6, 2], spans())
        self.assertTrue(acc.children[0].lessons)
        self.config("reset=1")
        self.config("fehler=getTimetable:rpc-7004")
        acc = self.abruf("max")
        self.assertEqual([13, 6, 2, 0], spans())
        self.assertEqual(([], {}), (acc.children[0].lessons, acc.children[0].errors))   # Ferien: kein Fehler

    def test_klassenbuch_ohne_element_bei_32602(self):
        self.config("classregElement=0")
        acc = self.abruf("max")
        self.assertEqual([True, False], [x["element"] for x in self.verlauf if x["method"] == "getClassregEvents"])
        self.assertEqual(2, len([c for c in acc.children[0].classreg if c.kind == "entry"]))
        self.assertEqual({}, acc.children[0].errors)

    def test_geloeschte_tests_bleiben_weg(self):
        self.config("examsDeleted=1")
        acc = self.abruf("max")
        self.assertEqual(2, len(acc.children[0].exams))
        self.assertNotIn("Gelöscht", [e.name for e in acc.children[0].exams])

    def test_klassenbucheintraege_vor_abwesenheiten(self):
        self.abruf("max")
        wege = [x["method"] if x["method"] == "getClassregEvents" else x["path"] for x in self.verlauf]
        self.assertLess(wege.index("getClassregEvents"), next(i for i, w in enumerate(wege) if w.endswith("absences/students")))


class SitzungUndSpeichern(unittest.TestCase):
    """RF-3 (RFB-7 bis RFB-13): eine Sitzung je Konto, atomares Speichern, Passwort wirklich löschen, private Dateien."""

    ACC = sp.Account("a1", SERVER, "gym-musterstadt", "eltern")

    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))

    @staticmethod
    def mode(p: Path) -> int:
        return stat.S_IMODE(p.stat().st_mode)

    # ---- Sperre (RFB-8)
    def test_background_run_gives_up_while_another_runs(self):
        cfg = sp.Config(accounts=[self.ACC])
        with sandbox(), mock.patch.object(sp, "refresh_account") as refresh:
            with sp.session_lock() as got:
                self.assertTrue(got)
                self.assertTrue(sp._lock_active())
                sp.refresh_all(cfg)                    # läuft schon einer: aufgeben, nichts löschen
                sp.refresh_all(cfg, only_stale=True)
                refresh.assert_not_called()
                self.assertTrue(sp.LOCK_FILE.exists())  # die Sperre des anderen bleibt
                self.assertTrue(sp._lock_active())
            self.assertFalse(sp._lock_active())
            sp.refresh_all(cfg)
            refresh.assert_called_once()

    def test_force_waits_for_the_running_fetch(self):
        cfg = sp.Config(accounts=[self.ACC])
        order = []
        with sandbox(), mock.patch.object(sp, "refresh_account", side_effect=lambda a: order.append("force")):
            holder_has_it, release = threading.Event(), threading.Event()

            def holder():
                with sp.session_lock():
                    holder_has_it.set()
                    release.wait(5)
                    order.append("holder fertig")
            t = threading.Thread(target=holder)
            t.start()
            holder_has_it.wait(5)
            f = threading.Thread(target=lambda: sp.refresh_all(cfg, force=True))
            f.start()
            time.sleep(0.3)
            self.assertEqual([], order)                 # force wartet, übergeht die Sperre nicht
            release.set()
            t.join(5)
            f.join(5)
            self.assertEqual(["holder fertig", "force"], order)
            self.assertFalse(sp._lock_active())          # und räumt nichts Fremdes weg

    def test_four_starts_run_one_after_the_other(self):
        """Vorher liefen von vier gleichzeitigen Abrufen bis zu vier parallel (RFB-8)."""
        cfg = sp.Config(accounts=[self.ACC])
        for force in (False, True):
            active, peak, runs = [0], [0], [0]
            lock = threading.Lock()

            def refresh(_acc):
                with lock:
                    active[0] += 1
                    peak[0] = max(peak[0], active[0])
                    runs[0] += 1
                time.sleep(0.15)
                with lock:
                    active[0] -= 1
            with sandbox(), mock.patch.object(sp, "refresh_account", side_effect=refresh):
                ts = [threading.Thread(target=sp.refresh_all, args=(cfg, force)) for _ in range(4)]
                for t in ts:
                    t.start()
                for t in ts:
                    t.join(10)
            self.assertEqual(1, peak[0], force)
            self.assertEqual(4 if force else 1, runs[0] if force else min(runs[0], 1), force)

    def test_connection_test_and_diagnose_run_under_the_lock(self):
        """RFB-7: Verbindungstest und Diagnose melden sich nie neben einem Abruf an."""
        seen = []

        def fetch(*_a, **_k):
            seen.append(sp._lock_active())
            return u.AccountData()
        cfg = sp.Config(accounts=[self.ACC])
        with sandbox(), mock.patch.object(u, "fetch_account", side_effect=fetch), \
                mock.patch.object(sp, "require_password", return_value="x"), \
                contextlib.redirect_stdout(io.StringIO()):
            sp._test_account(self.ACC, "x")
            sp.write_diagnose(cfg, sp.CACHE_DIR / "d.json", say=lambda _z: None) if False else None
            with sp.session_lock():
                pass
            sp.save_config(cfg)
            sp.cmd_diagnose(argparse.Namespace(out=str(sp.CACHE_DIR / "d.json")))
            ui.diagnose_schreiben(sp.CACHE_DIR / "d2.json")
        self.assertEqual([True, True, True], seen)

    def test_connection_test_waits_for_a_running_fetch(self):
        with sandbox(), mock.patch.object(u, "fetch_account", return_value=u.AccountData()) as fetch, \
                contextlib.redirect_stdout(io.StringIO()):
            holder_has_it, release = threading.Event(), threading.Event()

            def holder():
                with sp.session_lock():
                    holder_has_it.set()
                    release.wait(5)
            t = threading.Thread(target=holder)
            t.start()
            holder_has_it.wait(5)
            test = threading.Thread(target=sp._test_account, args=(self.ACC, "x"))
            test.start()
            time.sleep(0.3)
            fetch.assert_not_called()
            release.set()
            t.join(5)
            test.join(5)
            fetch.assert_called_once()

    # ---- Zeit des letzten Versuchs (RFB-9)
    def test_failed_fetch_waits_five_minutes_from_the_attempt(self):
        cfg = sp.Config(refreshMinutes=30)
        long_ago = time.time() - 3 * 3600
        data = u.AccountData(fetchedAt=long_ago, error="Netz weg", errorCode=0)
        self.assertTrue(sp.needs_refresh(cfg, data))                       # ohne Versuchszeit wie bisher
        self.assertFalse(sp.needs_refresh(cfg, data, time.time() - 30))    # gerade versucht: warten
        self.assertFalse(sp.needs_refresh(cfg, data, time.time() - 240))
        self.assertTrue(sp.needs_refresh(cfg, data, time.time() - 301))
        yesterday = time.time() - 26 * 3600                                 # auch ein Fehler von gestern wartet
        self.assertFalse(sp.needs_refresh(cfg, u.AccountData(fetchedAt=yesterday, error="x"), time.time() - 60))

    def test_failure_is_remembered_next_to_the_data(self):
        cfg = sp.Config(accounts=[self.ACC])
        with sandbox():
            sp.save_config(cfg)
            os.environ["FAKE_KEYRING_DOWN"] = "1"            # Schlüsselbund gesperrt: jede Minute dieselbe Frage?
            self.assertTrue(sp.account_needs_refresh(cfg, self.ACC))
            sp.refresh_all(cfg, only_stale=True)
            self.assertTrue(sp.load_state(self.ACC).error)
            self.assertGreater(sp.load_attempt(self.ACC), time.time() - 5)
            self.assertFalse(sp.account_needs_refresh(cfg, self.ACC))      # erst nach 5 min wieder
            self.assertEqual(0, sp.load_attempt(sp.Account("a1", SERVER, "gym-musterstadt", "anderer")))

    # ---- atomares Speichern (RFB-11)
    def test_write_is_atomic(self):
        with sandbox():
            f = sp.CONFIG_DIR / "x.json"
            sp.write_private(f, "alt")
            with mock.patch.object(os, "replace", side_effect=OSError("voll")):
                with self.assertRaises(OSError):
                    sp.write_private(f, "neu")
            self.assertEqual("alt", f.read_text())             # das Original bleibt ganz
            self.assertEqual(["x.json"], sorted(p.name for p in sp.CONFIG_DIR.iterdir()))   # keine Zwischendatei
            sp.write_private(f, "neu")
            self.assertEqual(["x.json"], sorted(p.name for p in sp.CONFIG_DIR.iterdir()))
            self.assertEqual(0o600, self.mode(f))

    def test_readers_never_see_half_a_file(self):
        with sandbox():
            cfg = sp.Config(accounts=[self.ACC], aliases={f"a1:{i}": "x" * 40 for i in range(200)})
            sp.save_config(cfg)
            stop, bad = threading.Event(), []

            def reader():
                while not stop.is_set():
                    if not sp.load_config().accounts:   # leere oder halbe Datei: Config() ohne Zugänge
                        bad.append(1)
            ts = [threading.Thread(target=reader) for _ in range(3)]
            for t in ts:
                t.start()
            for _ in range(150):
                sp.save_config(cfg, reload=False)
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
                        sp.save_state(self.ACC, u.AccountData(fetchedAt=1))
                except Exception as e:  # noqa: BLE001
                    errors.append(e)
            ts = [threading.Thread(target=writer) for _ in range(4)]
            for t in ts:
                t.start()
            for t in ts:
                t.join(10)
            self.assertEqual([], errors)
            self.assertEqual(1, sp.load_state(self.ACC).fetchedAt)

    def test_layout_run_keeps_changes_made_in_the_window(self):
        """RFB-11: ein Conky-Lauf mit altem Stand überschreibt beim Merken der Positionen nichts."""
        with sandbox(), mock.patch.object(sp, "restart_widgets"):
            cfg = sp.Config(accounts=[self.ACC])
            sp.add_widget(cfg, "uebersicht")
            sp.add_widget(cfg, "tests")
            sp.set_layout(cfg, "spalte", "rechts")
            stale = sp.load_config()                      # der Lauf startet mit diesem Stand …
            window = sp.load_config()                     # … dann ändert das Fenster Name und Zugang
            window.aliases = {"a1:1": "Neuer Name"}
            window.accounts.append(sp.Account("a2", SERVER, "gym-musterstadt", "zweiter"))
            window.widgets[0].width = 400
            sp.save_config(window, reload=False)
            stale.widgets[1].gapY += 1                    # die Anordnung sieht eine Änderung und speichert
            sp.apply_layout(stale, {a.id: u.AccountData() for a in stale.accounts}, fresh=True)
            now = sp.load_config()
            self.assertEqual({"a1:1": "Neuer Name"}, now.aliases)
            self.assertEqual(["a1", "a2"], [a.id for a in now.accounts])
            self.assertEqual(400, now.widgets[0].width)

    # ---- Passwort wirklich löschen (RFB-13)
    def test_clear_failure_is_reported(self):
        with sandbox():
            sp.store_password(self.ACC, "geheim")
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            with self.assertRaises(sp.KeyringError):
                sp.delete_password(self.ACC)
            self.assertEqual("geheim", sp.load_password(self.ACC))   # das Passwort liegt noch da – und wir wissen es
            os.environ.pop("FAKE_KEYRING_CLEAR_FAIL")
            sp.delete_password(self.ACC)
            self.assertEqual("", sp.load_password(self.ACC))

    def test_account_stays_when_password_stays(self):
        other = sp.Account("a2", SERVER, "gym-musterstadt", "max")
        with sandbox():
            cfg = sp.Config(accounts=[self.ACC, other], aliases={"a1:5": "Mia", "a2:6": "Max"},
                            birthdays={"a1:5": "01.01.", "a2:6": "02.02."})
            sp.save_config(cfg)
            sp.store_password(self.ACC, "geheim")
            sp.save_state(self.ACC, u.AccountData(fetchedAt=1))
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            with self.assertRaises(sp.KeyringError):
                sp.remove_account(cfg, self.ACC)
            self.assertEqual(["a1", "a2"], [a.id for a in cfg.accounts])
            self.assertTrue(sp.state_file(self.ACC).exists())
            self.assertEqual({"a1:5": "Mia", "a2:6": "Max"}, cfg.aliases)
            os.environ.pop("FAKE_KEYRING_CLEAR_FAIL")
            sp.remove_account(cfg, self.ACC)
            self.assertEqual(["a2"], [a.id for a in cfg.accounts])
            self.assertFalse(sp.state_file(self.ACC).exists())
            self.assertEqual({"a2:6": "Max"}, cfg.aliases)           # Anzeigename und Geburtstag gehen mit
            self.assertEqual({"a2:6": "02.02."}, cfg.birthdays)
            self.assertEqual("", sp.load_password(self.ACC))

    def test_terminal_remove_keeps_account_when_password_stays(self):
        with sandbox():
            cfg = sp.Config(accounts=[self.ACC])
            sp.save_config(cfg)
            sp.store_password(self.ACC, "geheim")
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            with mock.patch.object(sp, "_ask", side_effect=["e", "1", "q"]), mock.patch.object(sp, "_yes", return_value=True), \
                    contextlib.redirect_stdout(io.StringIO()) as out:
                sp.cmd_setup(None)
            self.assertEqual(["a1"], [a.id for a in sp.load_config().accounts])
            self.assertIn("Zugang bleibt", out.getvalue())

    def test_terminal_change_of_user_deletes_the_old_password(self):
        with sandbox():
            cfg = sp.Config(accounts=[self.ACC])
            sp.save_config(cfg)
            sp.store_password(self.ACC, "alt")

            def setup_account(acc):
                acc.user = "neu"
                sp.store_password(acc, "neu-pw")
                return True
            with mock.patch.object(sp, "setup_account", side_effect=setup_account), \
                    mock.patch.object(sp, "_ask", side_effect=["ä", "1", "q"]), \
                    contextlib.redirect_stdout(io.StringIO()):
                sp.cmd_setup(None)
            self.assertEqual("", sp.load_password(self.ACC))                                   # das alte ist weg
            self.assertEqual("neu-pw", sp.load_password(sp.Account("a1", SERVER, "gym-musterstadt", "neu")))

    # ---- Dateien und Namen (RFB-12)
    def test_widget_files_are_private(self):
        with sandbox(), mock.patch.object(sp, "restart_widgets"):
            sp.AUTOSTART_DIR.mkdir(parents=True)
            sp.AUTOSTART_DIR.chmod(0o755)
            other = sp.AUTOSTART_DIR / "anderes.desktop"
            other.write_text("[Desktop Entry]\n")
            other.chmod(0o644)
            cfg = sp.Config()
            w = sp.add_widget(cfg, "hausuebungen", kind="Mia")
            self.assertEqual(0o700, self.mode(sp.widgets_dir()))
            self.assertEqual(0o600, self.mode(w.file))
            self.assertEqual(0o600, self.mode(sp._autostart_file(w.name)))
            self.assertEqual(0o755, self.mode(sp.AUTOSTART_DIR))     # fremder Ordner: nicht anfassen
            self.assertEqual(0o644, self.mode(other))
            sp.render_widget_file(w.file)
            self.assertEqual(0o600, self.mode(sp.output_file(w.name)))
            self.assertEqual(0o700, self.mode(sp.CACHE_DIR))

    def test_old_widget_files_are_tightened(self):
        with sandbox():
            sp.widgets_dir().mkdir(parents=True)
            sp.AUTOSTART_DIR.mkdir(parents=True)
            old = sp.widgets_dir() / "x.conkyrc"
            old.write_text("x")
            auto = sp.AUTOSTART_DIR / "stundenplan-widget-x.desktop"
            auto.write_text("x")
            other = sp.AUTOSTART_DIR / "anderes.desktop"
            other.write_text("x")
            for p in (sp.widgets_dir(), old, auto, other):
                p.chmod(0o755 if p.is_dir() else 0o644)
            sp.secure_existing()
            self.assertEqual([0o700, 0o600, 0o600, 0o644], [self.mode(p) for p in (sp.widgets_dir(), old, auto, other)])

    def test_upgrade_renames_widgets_named_after_a_child(self):
        with sandbox(), mock.patch.object(sp, "restart_widgets"):
            cfg = sp.Config()
            w = sp.add_widget(cfg, "hausuebungen", kind="Mia")
            keep = sp.add_widget(cfg, "tests", kind="alle")
            eigen = sp.add_widget(cfg, "uebersicht", kind="Max", name="mein-widget")
            # ein Widget, wie ältere Versionen es anlegten: Name mit Kind, Kind im Befehl
            for x, name in ((w, "hausuebungen-mia"),):
                x.file.unlink()
                sp._autostart_file(x.name).unlink()
                x.name = name
                sp.write_widget(x)
                x.file.write_text(alte_conkyrc(x.file.read_text(), "Mia"))
            sp.save_config(cfg, reload=False)
            self.assertIn("-k Mia", w.file.read_text())
            sp.main(["upgrade"])
            now = sp.load_config()
            self.assertEqual(["hausuebungen", "tests", "mein-widget"], [x.name for x in now.widgets])
            self.assertEqual(["Mia", "alle", "Max"], [x.kind for x in now.widgets])
            names = sorted(p.name for p in sp.widgets_dir().iterdir())
            self.assertEqual(["hausuebungen.conkyrc", "mein-widget.conkyrc", "tests.conkyrc"], names)
            text = (sp.widgets_dir() / "hausuebungen.conkyrc").read_text()
            self.assertNotIn("Mia", text)
            self.assertNotIn("mia", text)
            self.assertIn("--name hausuebungen ", text)
            self.assertIn("Stundenplan hausuebungen'", text)
            self.assertTrue(sp._autostart_file("hausuebungen").exists())
            self.assertFalse(sp._autostart_file("hausuebungen-mia").exists())
            self.assertIn("hausuebungen.conkyrc", sp._autostart_file("hausuebungen").read_text())
            self.assertEqual(0o600, self.mode(sp.widgets_dir() / "hausuebungen.conkyrc"))
            self.assertEqual(keep.kind, "alle")
            sp.main(["upgrade"])                                    # ein zweites Mal: nichts mehr zu tun
            self.assertEqual(["hausuebungen", "tests", "mein-widget"], [x.name for x in sp.load_config().widgets])


if __name__ == "__main__":
    unittest.main()
