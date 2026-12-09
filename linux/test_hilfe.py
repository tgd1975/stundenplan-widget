"""Gemeinsame Hilfen der Tests von linux/ (kein Test selbst).

Jede Testdatei beginnt mit `import test_hilfe`: das legt zuerst eigene Ordner für Einstellungen, Zwischenspeicher und Daten an
(XDG-Variablen auf einen am Ende gelöschten Ordner), erst danach lesen die Module ihre Pfade. So kommt kein Test an die echte
Installation des Benutzers (~/.config, ~/.cache, ~/.local/share). `sandbox()` gibt jedem Test noch eigene Pfade und einen
Ersatz für secret-tool.
"""
import atexit
import shutil
import sys
import tempfile
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Schutz der echten Konfiguration: konfig.py rechnet seine Ordner beim Import aus den XDG-Variablen. Sie zeigen
# deshalb VOR dem Import auf einen eigenen, am Ende gelöschten Ordner – kein Test kommt an ~/.config, ~/.cache oder
# ~/.local/share des Benutzers.
TEST_HOME = Path(tempfile.mkdtemp(prefix="stundenplan-test-")).resolve()
atexit.register(shutil.rmtree, TEST_HOME, ignore_errors=True)
for _var, _sub in (("XDG_CONFIG_HOME", "config"), ("XDG_CACHE_HOME", "cache"), ("XDG_DATA_HOME", "data"),
                   ("XDG_RUNTIME_DIR", "run")):
    os.environ[_var] = str(TEST_HOME / _sub)
    (TEST_HOME / _sub).mkdir()

# Schutz des echten Schlüsselbunds: ohne sandbox() findet das Programm statt secret-tool nur diese Sperre. Sonst löschte
# ein Test ohne Salz im Testordner alle Einträge im Kennungsformat – auch das Passwort des Benutzers, auf dessen Rechner die
# Tests laufen. Auch Unterprozesse, die PATH erben, kommen nicht am Ersatz vorbei.
SPERRE_DIR = TEST_HOME / "sperre"
SPERRE_DIR.mkdir()
SPERRE_MELDUNG = "Test ohne sandbox(): der echte Schlüsselbund ist gesperrt"
(SPERRE_DIR / "secret-tool").write_text(f"#!/bin/sh\necho '{SPERRE_MELDUNG}' >&2\nexit 3\n")
(SPERRE_DIR / "secret-tool").chmod(0o700)
os.environ["PATH"] = str(SPERRE_DIR) + os.pathsep + os.environ.get("PATH", "")

sys.path.insert(0, str(HERE))
import argparse  # noqa: E402
import contextlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import stat  # noqa: E402
import types  # noqa: E402
import unittest  # noqa: E402
import urllib.parse  # noqa: E402
from unittest import mock  # noqa: E402

import konfig  # noqa: E402
import schluessel  # noqa: E402
import stundenplan  # noqa: E402
import diagnose  # noqa: E402
import untis as u  # noqa: E402
import widgets  # noqa: E402

for _dir in (konfig.pfade.config_dir, konfig.pfade.cache_dir, konfig.pfade.data_dir, konfig.pfade.autostart_dir):
    assert _dir.resolve().is_relative_to(TEST_HOME), f"Testlauf abgebrochen: {_dir} liegt nicht im Testordner"

sys.path.insert(0, str(HERE.parent / "tools"))
# Fiktive Werte: Namen, Geburtstage, Server und unbekannte Klasse stehen in gemeinsam/fiktiv.json (alle Plattformen)
_fiktiv = json.loads((HERE.parent / "gemeinsam" / "fiktiv.json").read_text("utf-8"))
mock_daten = types.SimpleNamespace(
    GEBURTSTAGE={int(k): v["geburtstag"] for k, v in {**_fiktiv["schueler"], **_fiktiv["eltern"]}.items()},
    GEBURTSTAG_SCHALTTAG=_fiktiv["geburtstag_schalttag"], FIKTIVER_SERVER=_fiktiv["server"],
    KLASSE_UNBEKANNT=_fiktiv["klasse_unbekannt"])

SERVER = mock_daten.FIKTIVER_SERVER                         # fiktiver Server, nur dort geschrieben (SI-7)


GEBURT = mock_daten.GEBURTSTAGE[1234]                      # "2012-03-14"


GEBURT_ZAHL = int(GEBURT.replace("-", ""))                 # 20120314


URL_ALLOWED_RELEASE = u.url_allowed   # die Regel des ausgelieferten Codes: nur https://


def _url_allowed_mock(url: str) -> bool:
    """Nur in den Tests: zusätzlich der Mock-Server auf diesem Rechner (SI-5). Im Programm gibt es das nicht."""
    p = urllib.parse.urlsplit(url)
    return URL_ALLOWED_RELEASE(url) or (p.scheme == "http" and p.hostname in ("127.0.0.1", "localhost"))


u.url_allowed = _url_allowed_mock


FIX = HERE.parent / "gemeinsam" / "faelle"


MOCK = os.environ.get("STUNDENPLAN_MOCK")


def lessons():
    tt = json.loads((FIX / "webuntis" / "timetable.json").read_text("utf-8"))["result"]
    tg = json.loads((FIX / "webuntis" / "timegrid.json").read_text("utf-8"))["result"]
    grid = [(d["day"], x["name"], x["startTime"], x["endTime"]) for d in tg for x in d["timeUnits"]]
    return u.apply_timegrid([u.parse_lesson(x) for x in tt], grid)


FAKE_SECRET_TOOL = """#!/usr/bin/env python3
import json, os, sys
f = os.environ["FAKE_KEYRING"]
if os.environ.get("FAKE_KEYRING_DOWN"):
    print("Cannot autolaunch D-Bus without X11 $DISPLAY", file=sys.stderr); sys.exit(1)
if os.environ.get("FAKE_KEYRING_LOG"):   # jeder Aufruf mit seiner Befehlszeile: was ein anderer Benutzer in ps sähe
    with open(os.environ["FAKE_KEYRING_LOG"], "a") as log:
        log.write(json.dumps(sys.argv[1:]) + "\\n")
a = [x for x in sys.argv[1:] if not x.startswith("--")]
d = json.load(open(f)) if os.path.exists(f) else {}
k = "|".join(a[1:])
if a[0] == "store":
    d[k] = sys.stdin.read()
elif a[0] == "lookup":
    if k not in d: sys.exit(1)
    sys.stdout.write(d[k])
elif a[0] == "search":   # wie libsecret: ein Block je Treffer, Attribute zeilenweise; ohne Treffer Exit 0 und keine Ausgabe
    want = list(zip(a[1::2], a[2::2]))
    for key, pw in d.items():
        have = key.split("|")
        if all(w in list(zip(have[0::2], have[1::2])) for w in want):
            print("[/1]\\nlabel = Stundenplan-Widget\\nsecret = " + pw + "\\nschema = org.freedesktop.Secret.Generic")
            for n, v in zip(have[0::2], have[1::2]):   # libsecret 0.21: die Attribute stehen auf stderr
                print("attribute." + n + " = " + v, file=sys.stderr)
    sys.exit(0)
elif a[0] == "clear":
    if os.environ.get("FAKE_KEYRING_CLEAR_FAIL"):
        print("Schlüsselbund gesperrt", file=sys.stderr); sys.exit(1)
    if d.pop(k, None) is None:   # libsecret 0.21: ohne Treffer Exit 1 und keine Meldung
        sys.exit(1)
json.dump(d, open(f, "w"))
"""


@contextlib.contextmanager
def sandbox(with_secret_tool=True):
    """Eigene Konfigurations- und Cache-Ordner; secret-tool durch einen Ersatz mit JSON-Datei ersetzt."""
    with tempfile.TemporaryDirectory() as d:
        old = {k: os.environ.get(k) for k in ("PATH", "FAKE_KEYRING", "FAKE_KEYRING_LOG", "FAKE_KEYRING_DOWN", "FAKE_KEYRING_CLEAR_FAIL")}
        bin_dir = Path(d) / "bin"
        bin_dir.mkdir()
        if with_secret_tool:
            tool = bin_dir / "secret-tool"
            tool.write_text(FAKE_SECRET_TOOL.replace("/usr/bin/env python3", sys.executable))
            tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
        os.environ["PATH"] = str(bin_dir)
        os.environ["FAKE_KEYRING"] = str(Path(d) / "keyring.json")
        os.environ["FAKE_KEYRING_LOG"] = str(Path(d) / "keyring-aufrufe.log")
        alt = konfig.pfade
        konfig.pfade = konfig.Pfade.aus_ordnern(Path(d) / "c" / konfig.APP, Path(d) / "k" / konfig.APP,
                                                Path(d) / "d" / konfig.APP, Path(d) / "c" / "autostart")
        try:
            yield Path(d)
        finally:
            konfig.pfade = alt
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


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


def _fehler(fn) -> str:
    """Der Fehlertext der Diagnose (`<Code>: <fester Text>`) des Fehlers, den fn auslöst."""
    try:
        fn()
    except u.UntisError as e:
        return e.report()
    except Exception as e:  # noqa: BLE001
        return diagnose.report_foreign_error(e)
    raise AssertionError("kein Fehler")


def _rpc_antwort(antwort, methode="getKlassen"):
    with mock.patch.object(u, "_http", return_value=(200, antwort if isinstance(antwort, str) else json.dumps(antwort))):
        return _fehler(lambda: u.Session(f"https://{SERVER}", "x").rpc(methode))


if __name__ == "__main__":
    unittest.main()


def diagnose_bericht(accounts, passwort="geheim", vorbereiten=None, speichern=True):
    """cmd_diagnose mit diesen Zugängen; liefert (Text des Berichts, Ausgabe auf der Konsole).
    vorbereiten(Ordner) läuft nach dem Speichern der Passwörter, innerhalb der Sandbox."""
    with sandbox() as d:
        cfg = konfig.Config(accounts=accounts)
        widgets.save_and_reload(cfg)
        if speichern:
            for a in accounts:
                schluessel.store_password(a, passwort)
        if vorbereiten:
            vorbereiten(d)
        ziel = d / "bericht.json"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            stundenplan.cmd_diagnose(argparse.Namespace(out=str(ziel)))
        # der zufällige Name des Testordners soll kurze Suchwörter („8b“, „max“) nicht zufällig treffen
        return ziel.read_text("utf-8"), buf.getvalue().replace(str(ziel), "<Datei>")
