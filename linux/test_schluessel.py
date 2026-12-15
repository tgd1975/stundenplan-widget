"""linux/schluessel.py: Passwörter im Schlüsselbund (SI-1, SI-2, SI-11).
Start: python3 -m unittest linux/test_schluessel.py
"""
import contextlib
import hashlib
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import mock

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (SERVER, sandbox)  # noqa: E402
import abruf  # noqa: E402
import konfig  # noqa: E402
import schluessel  # noqa: E402
import texte  # noqa: E402


class Keyring(unittest.TestCase):

    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")

    def test_store_and_load(self):
        with sandbox():
            schluessel.store_password(self.ACC, "geheim")
            self.assertEqual("geheim", schluessel.load_password(self.ACC))
            self.assertFalse(konfig.pfade.legacy_secret_file.exists())
            schluessel.delete_password(self.ACC)
            self.assertEqual("", schluessel.load_password(self.ACC))

    def test_ohne_sandbox_kein_echter_schluesselbund(self):
        """Ein Test ohne sandbox() erreicht nur die Sperre aus test_hilfe, nie das echte secret-tool: ohne Salz im
        Testordner löschte delete_password sonst alle Einträge im Kennungsformat – auch das Passwort des Benutzers."""
        self.assertEqual(test_hilfe.SPERRE_DIR / "secret-tool", Path(shutil.which("secret-tool")))
        with self.assertRaises(schluessel.KeyringError):
            schluessel.delete_password(self.ACC)
        r = subprocess.run(["secret-tool", "search", "--all", "service", konfig.APP], capture_output=True, text=True)
        self.assertEqual((3, test_hilfe.SPERRE_MELDUNG), (r.returncode, r.stderr.strip()))

    def test_no_secret_tool_stores_nothing(self):
        with sandbox(with_secret_tool=False):
            with self.assertRaises(schluessel.KeyringError):
                schluessel.store_password(self.ACC, "geheim")
            with self.assertRaises(schluessel.KeyringError):
                schluessel.check_keyring()
            self.assertFalse(konfig.pfade.config_dir.exists())

    def test_keyring_without_snap_environment(self):
        """Aus einem Snap gestartet (VS Code) fände libsecret mit SNAP_NAME unser Passwort nicht."""
        with sandbox(), mock.patch.dict(os.environ, {"SNAP_NAME": "code", "SNAP": "/snap/code/1"}):
            tool = Path(os.environ["PATH"]) / "secret-tool"
            tool.write_text(tool.read_text().replace("import json, os, sys\n",
                                                     "import json, os, sys\nassert 'SNAP_NAME' not in os.environ\n"))
            schluessel.store_password(self.ACC, "geheim")
            self.assertEqual("geheim", schluessel.load_password(self.ACC))
            self.assertNotIn("SNAP_NAME", schluessel.host_env())
            self.assertEqual(os.environ["PATH"], schluessel.host_env()["PATH"])

    def test_keyring_down_stores_nothing(self):
        with sandbox():
            os.environ["FAKE_KEYRING_DOWN"] = "1"
            with self.assertRaises(schluessel.KeyringError):
                schluessel.store_password(self.ACC, "geheim")
            with self.assertRaises(schluessel.KeyringError):
                schluessel.load_password(self.ACC)
            self.assertFalse(konfig.pfade.config_dir.exists())

    def test_legacy_file_moves_into_keyring(self):
        other = konfig.Account("a2", SERVER, "gym-musterstadt", "max")
        with sandbox():
            konfig.pfade.config_dir.mkdir(parents=True)
            konfig.pfade.legacy_secret_file.write_text(json.dumps({self.ACC.secret_key: "alt", other.secret_key: "alt2"}))
            self.assertEqual("alt", schluessel.load_password(self.ACC))
            self.assertEqual({other.secret_key: "alt2"}, json.loads(konfig.pfade.legacy_secret_file.read_text()))
            self.assertEqual("alt2", schluessel.load_password(other))
            self.assertFalse(konfig.pfade.legacy_secret_file.exists())
            self.assertEqual("alt", schluessel.load_password(self.ACC))   # jetzt aus dem Schlüsselbund

    def test_legacy_file_stays_while_keyring_down(self):
        with sandbox():
            konfig.pfade.config_dir.mkdir(parents=True)
            konfig.pfade.legacy_secret_file.write_text(json.dumps({"key": self.ACC.secret_key, "password": "alt"}))
            os.environ["FAKE_KEYRING_DOWN"] = "1"
            with self.assertRaises(schluessel.KeyringError):
                schluessel.load_password(self.ACC)
            self.assertTrue(konfig.pfade.legacy_secret_file.exists())

    def test_refresh_without_password_does_not_log_in(self):
        with sandbox():
            data = abruf.refresh_account(self.ACC)   # Server nicht erreichbar: würde sonst einen Netzfehler melden
            self.assertIn("Kein Passwort im Schlüsselbund", data.error)
            self.assertEqual(0, data.errorCode)   # kein -8504: Abruf wird später erneut versucht
            self.assertTrue(abruf.needs_refresh(konfig.Config(), data) or data.fetchedAt == 0)


class Loeschen(unittest.TestCase):
    """RF-3 (RFB-13): ein Passwort, das bleibt, wird gemeldet."""

    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")

    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))

    # ---- Passwort wirklich löschen (RFB-13)
    def test_clear_failure_is_reported(self):
        with sandbox():
            schluessel.store_password(self.ACC, "geheim")
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            with self.assertRaises(schluessel.KeyringError):
                schluessel.delete_password(self.ACC)
            self.assertEqual("geheim", schluessel.load_password(self.ACC))   # das Passwort liegt noch da – und wir wissen es
            os.environ.pop("FAKE_KEYRING_CLEAR_FAIL")
            schluessel.delete_password(self.ACC)
            self.assertEqual("", schluessel.load_password(self.ACC))


def _aufrufe() -> list:
    """Alle Befehlszeilen, mit denen secret-tool im Test aufgerufen wurde."""
    log = Path(os.environ["FAKE_KEYRING_LOG"])
    return [json.loads(z) for z in log.read_text().splitlines()] if log.exists() else []


def _keyring() -> dict:
    f = Path(os.environ["FAKE_KEYRING"])
    return json.loads(f.read_text()) if f.exists() else {}


def _alter_eintrag(acc: konfig.Account) -> str:
    """So legte eine Version vor TD-71 den Eintrag an: das Attribut account trägt Benutzer@Schule@Server."""
    return "|".join(["service", konfig.APP, "account", acc.secret_key])


def _alte_eintraege_anlegen(*zugaenge):
    Path(os.environ["FAKE_KEYRING"]).write_text(json.dumps({_alter_eintrag(a): pw for a, pw in zugaenge}))


class Eintragsname(unittest.TestCase):
    """Die Befehlszeile von secret-tool sehen alle Benutzer des Rechners (ps, /proc/*/cmdline): weder Name des Eintrags
    noch Attribute nennen Benutzer, Schule oder Server (TD-71)."""
    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")
    GEHEIM = ("eltern", "gym-musterstadt", SERVER, "geheim")

    def _ohne_konto(self, aufrufe):
        for aufruf in aufrufe:
            for wort in self.GEHEIM:
                self.assertNotIn(wort, " ".join(aufruf))

    def test_neuer_eintrag_ohne_konto_auf_der_befehlszeile(self):
        with sandbox():
            schluessel.store_password(self.ACC, "geheim")
            schluessel.check_keyring()
            self.assertEqual("geheim", schluessel.load_password(self.ACC))
            self.assertEqual("geheim", schluessel.require_password(self.ACC))
            schluessel.delete_password(self.ACC)
            self.assertEqual("", schluessel.load_password(self.ACC))
            self.assertGreater(len(_aufrufe()), 6)
            self._ohne_konto(_aufrufe())   # kein Umzug, kein Eintrag älterer Version: nirgends das Konto
            for eintrag in _keyring():
                self._ohne_konto([[eintrag]])

    def test_store_label_und_attribute(self):
        with sandbox():
            schluessel.store_password(self.ACC, "geheim")
            store = [a for a in _aufrufe() if a[0] == "store"]
            self.assertEqual(1, len(store))
            self.assertEqual("--label=" + texte.EINST_NAME, store[0][1])
            self.assertEqual(["service", konfig.APP, "account"], store[0][2:5])
            self.assertRegex(store[0][5], r"^[0-9a-f]{32}$")
            self.assertEqual(6, len(store[0]))   # das Passwort steht nicht auf der Befehlszeile, nur auf der Standardeingabe
            self.assertEqual({"|".join(["service", konfig.APP, "account", store[0][5]]): "geheim"}, _keyring())

    def test_kennung_haengt_vom_salz_ab(self):
        """Ohne das Salz lässt sich die Kennung aus einem erratenen Benutzernamen nicht nachrechnen."""
        with sandbox():
            schluessel.store_password(self.ACC, "geheim")
            kennung = next(iter(_keyring())).split("|")[-1]
            datei = konfig.pfade.config_dir / "schluessel.salz"
            salz = datei.read_text().strip()
            self.assertRegex(salz, r"^[0-9a-f]{32}$")
            self.assertNotEqual(kennung, hashlib.sha256(self.ACC.secret_key.encode()).hexdigest()[:32])
            self.assertEqual(kennung, schluessel._kennung(self.ACC, salz))
            self.assertEqual(0o600, datei.stat().st_mode & 0o777)
            self.assertEqual(0o700, konfig.pfade.config_dir.stat().st_mode & 0o777)

    def test_zweiter_prozess_war_schneller_sein_salz_gilt(self):
        """Zwei Prozesse speichern zugleich zum ersten Mal: der Eintrag liegt unter dem Salz auf der Platte."""
        with sandbox():
            echt = schluessel._sperre
            fremd = "ab" * 16

            @contextlib.contextmanager
            def sperre():
                with echt():
                    konfig.write_private(konfig.pfade.config_dir / "schluessel.salz", fremd)   # der andere war schneller
                    yield
            with mock.patch.object(schluessel, "_sperre", sperre):
                schluessel.store_password(self.ACC, "geheim")
            self.assertEqual([schluessel._kennung(self.ACC, fremd)], [k.split("|")[-1] for k in _keyring()])
            self.assertEqual("geheim", schluessel.load_password(self.ACC))


class Umzug(unittest.TestCase):
    """TD-71: Einträge älterer Versionen (Attribut account = Benutzer@Schule@Server) ziehen beim ersten Zugriff um."""
    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")
    ANDERE = konfig.Account("a2", SERVER, "gym-musterstadt", "max")

    def test_umzug_behaelt_das_passwort_und_loescht_den_alten_eintrag(self):
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            self.assertEqual("alt-geheim", schluessel.load_password(self.ACC))
            self.assertEqual(["alt-geheim"], list(_keyring().values()))   # ein Eintrag, der neue
            self.assertNotIn(_alter_eintrag(self.ACC), _keyring())

    def test_alter_schluessel_steht_nur_im_umzug_auf_der_befehlszeile(self):
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            schluessel.load_password(self.ACC)
            umzug = [a for a in _aufrufe() if self.ACC.secret_key in " ".join(a)]
            self.assertEqual(["lookup", "clear"], [a[0] for a in umzug])   # genau das Lesen und das Löschen des alten
            vorher = len(_aufrufe())
            for _ in range(3):
                self.assertEqual("alt-geheim", schluessel.load_password(self.ACC))
            nachher = _aufrufe()[vorher:]
            self.assertEqual(["lookup"] * 3 + ["search"] * 3, sorted(a[0] for a in nachher))   # je Zugriff Lesen und Suchen
            for a in nachher:
                self.assertNotIn(self.ACC.secret_key, " ".join(a))

    def test_attribute_der_suche_auf_stdout_werden_auch_gelesen(self):
        """Andere libsecret-Versionen schreiben die Attribute auf die Standardausgabe statt auf die Fehlerausgabe."""
        text = b"[/1]\nlabel = x\nsecret = pw\nattribute.account = " + self.ACC.secret_key.encode() + b"\n"
        ok = subprocess.CompletedProcess([], 0, text, b"")
        with mock.patch.object(schluessel, "_secret_tool", return_value=ok):
            self.assertEqual({self.ACC.secret_key}, schluessel._alte_konten())

    def test_ohne_alten_eintrag_wird_der_alte_schluessel_nie_genannt(self):
        with sandbox():
            self.assertEqual("", schluessel.load_password(self.ACC))   # kein Passwort gespeichert
            self.assertEqual("", schluessel.load_password(self.ACC))
            schluessel.store_password(self.ACC, "neu")
            schluessel.delete_password(self.ACC)
            for a in _aufrufe():
                self.assertNotIn(self.ACC.secret_key, " ".join(a))
                self.assertNotIn(self.ACC.user, " ".join(a))

    def test_umzug_bei_gesperrtem_schluesselbund_aendert_nichts(self):
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            os.environ["FAKE_KEYRING_DOWN"] = "1"
            with self.assertRaises(schluessel.KeyringError):
                schluessel.load_password(self.ACC)
            os.environ.pop("FAKE_KEYRING_DOWN")
            self.assertIn(_alter_eintrag(self.ACC), _keyring())   # noch da, der nächste Zugriff holt den Umzug nach
            self.assertEqual("alt-geheim", schluessel.load_password(self.ACC))

    def test_loeschen_des_alten_scheitert_dann_wird_beim_naechsten_zugriff_aufgeraeumt(self):
        """SI-11: ein alter Eintrag bleibt nicht liegen, nur weil das Löschen einmal scheiterte."""
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            with self.assertRaises(schluessel.KeyringError):   # gemeldet, nicht verschluckt
                schluessel.load_password(self.ACC)
            self.assertIn(_alter_eintrag(self.ACC), _keyring())
            self.assertEqual(2, len(_keyring()))   # neuer Eintrag ist schon da, der alte noch
            with self.assertRaises(schluessel.KeyringError):   # und es wird erneut versucht
                schluessel.load_password(self.ACC)
            os.environ.pop("FAKE_KEYRING_CLEAR_FAIL")
            self.assertEqual("alt-geheim", schluessel.load_password(self.ACC))   # räumt auf
            self.assertEqual(["alt-geheim"], list(_keyring().values()))
            self.assertNotIn(_alter_eintrag(self.ACC), _keyring())

    def test_speichern_scheitert_beim_umzug_meldet_den_fehler(self):
        """SI-11: nicht mit dem alten Eintrag weitermachen; der alte Schlüssel steht je Versuch einmal auf der Befehlszeile."""
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            echt = schluessel._secret_tool

            def tool(*a, data=None):
                if a[0] == "store":
                    return subprocess.CompletedProcess([], 1, b"", b"nur lesbar")
                return echt(*a, data=data)
            with mock.patch.object(schluessel, "_secret_tool", side_effect=tool):
                for _ in range(2):
                    vorher = len(_aufrufe())
                    with self.assertRaises(schluessel.KeyringError):
                        schluessel.load_password(self.ACC)
                    mit_konto = [a[0] for a in _aufrufe()[vorher:] if self.ACC.secret_key in " ".join(a)]
                    self.assertEqual(["lookup"], mit_konto)   # nur das Lesen, kein Löschen, kein Wiederholen im Versuch
                with self.assertRaises(schluessel.KeyringError):   # keine Anmeldung mit dem alten Eintrag
                    schluessel.require_password(self.ACC)
            self.assertEqual({_alter_eintrag(self.ACC): "alt-geheim"}, _keyring())   # der alte Eintrag bleibt unberührt

    def test_neues_passwort_vor_dem_ersten_zugriff_raeumt_den_alten_eintrag_weg(self):
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            schluessel.store_password(self.ACC, "neu-geheim")
            self.assertEqual(["neu-geheim"], list(_keyring().values()))
            self.assertEqual("neu-geheim", schluessel.load_password(self.ACC))

    def test_loeschen_vor_dem_umzug_loescht_auch_den_alten_eintrag(self):
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            schluessel.delete_password(self.ACC)
            self.assertEqual({}, _keyring())
            self.assertEqual("", schluessel.load_password(self.ACC))

    def test_loeschen_scheitert_wird_gemeldet_auch_beim_alten_eintrag(self):
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            with self.assertRaises(schluessel.KeyringError):
                schluessel.delete_password(self.ACC)
            self.assertIn(_alter_eintrag(self.ACC), _keyring())

    def test_loeschen_ohne_eintrag_ist_kein_fehler(self):
        with sandbox():
            schluessel.store_password(self.ACC, "pw")
            schluessel.delete_password(self.ACC)
            schluessel.delete_password(self.ACC)   # libsecret 0.21: clear ohne Treffer endet mit Exit 1 und ohne Meldung
            schluessel.delete_password(self.ANDERE)

    def test_mehrere_zugaenge_ziehen_einzeln_um(self):
        """Mehrere Kinder und Schulen: jeder Zugang hat seinen Eintrag, auch bei gleichem Benutzer."""
        schule2 = konfig.Account("a3", SERVER, "andere-schule", "eltern")
        zugaenge = [(self.ACC, "pw-1"), (self.ANDERE, "pw-2"), (schule2, "pw-3")]
        with sandbox():
            _alte_eintraege_anlegen(*zugaenge)
            self.assertEqual("pw-2", schluessel.load_password(self.ANDERE))   # nur dieser zieht um
            self.assertEqual(3, len(_keyring()))
            self.assertIn(_alter_eintrag(self.ACC), _keyring())
            for acc, pw in zugaenge:
                self.assertEqual(pw, schluessel.load_password(acc))
            self.assertEqual(["pw-1", "pw-2", "pw-3"], sorted(_keyring().values()))
            self.assertTrue(all(_alter_eintrag(a) not in _keyring() for a, _ in zugaenge))
            schluessel.delete_password(self.ANDERE)   # löscht nur seinen Eintrag
            self.assertEqual("", schluessel.load_password(self.ANDERE))
            self.assertEqual("pw-1", schluessel.load_password(self.ACC))
            self.assertEqual("pw-3", schluessel.load_password(schule2))
            self.assertEqual(2, len(_keyring()))

    def test_mehrere_zugaenge_neu_angelegt(self):
        with sandbox():
            schluessel.store_password(self.ACC, "pw-1")
            schluessel.store_password(self.ANDERE, "pw-2")
            self.assertEqual(2, len(_keyring()))
            self.assertEqual("pw-1", schluessel.load_password(self.ACC))
            self.assertEqual("pw-2", schluessel.load_password(self.ANDERE))
            schluessel.store_password(self.ACC, "pw-1b")   # Passwort ändern: derselbe Eintrag
            self.assertEqual(2, len(_keyring()))
            self.assertEqual("pw-1b", schluessel.load_password(self.ACC))
            schluessel.delete_password(self.ACC)
            self.assertEqual(["pw-2"], list(_keyring().values()))

    def test_ohne_schluesselbund_bleibt_keine_salzdatei(self):
        with sandbox():
            os.environ["FAKE_KEYRING_DOWN"] = "1"
            with self.assertRaises(schluessel.KeyringError):
                schluessel.store_password(self.ACC, "geheim")
            with self.assertRaises(schluessel.KeyringError):
                schluessel.load_password(self.ACC)
            self.assertFalse(konfig.pfade.config_dir.exists())

    def test_geaenderter_benutzer_ist_ein_anderer_zugang(self):
        with sandbox():
            schluessel.store_password(self.ACC, "pw")
            neu = konfig.Account("a1", SERVER, "gym-musterstadt", "anderer")
            self.assertEqual("", schluessel.load_password(neu))
            schluessel.delete_password(self.ACC)   # wie die Einstellungen: der alte Zugang wird gelöscht
            self.assertEqual({}, _keyring())

    def test_loeschen_vor_dem_umzug_bei_gesperrtem_schluesselbund_meldet_einen_fehler(self):
        """RFB-13: ohne Antwort des Schlüsselbunds gilt ein alter Eintrag nicht als gelöscht."""
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            os.environ["FAKE_KEYRING_DOWN"] = "1"
            with self.assertRaises(schluessel.KeyringError):
                schluessel.delete_password(self.ACC)
            os.environ.pop("FAKE_KEYRING_DOWN")
            self.assertEqual({_alter_eintrag(self.ACC): "alt-geheim"}, _keyring())

    def test_fehler_der_suche_ist_ein_fehler_beim_lesen_und_loeschen(self):
        with sandbox():
            schluessel.store_password(self.ACC, "pw")
            echt = schluessel._secret_tool

            def tool(*a, data=None):
                if a[0] == "search":
                    return subprocess.CompletedProcess([], 1, b"", b"gesperrt")
                return echt(*a, data=data)
            with mock.patch.object(schluessel, "_secret_tool", side_effect=tool):
                with self.assertRaises(schluessel.KeyringError):
                    schluessel.load_password(self.ACC)
                with self.assertRaises(schluessel.KeyringError):
                    schluessel.delete_password(self.ACC)
            self.assertEqual(["pw"], list(_keyring().values()))


class Salz(unittest.TestCase):
    """SI-6: ein unlesbares oder kaputtes Salz wird nie überschrieben; ein neues räumt verwaiste Einträge weg."""
    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")
    ANDERE = konfig.Account("a2", SERVER, "gym-musterstadt", "max")

    def _datei(self):
        return konfig.pfade.config_dir / "schluessel.salz"

    def _kaputt(self, inhalt):
        """Legt ein Salz an und macht es kaputt; gibt zurück, was danach auf der Platte steht."""
        schluessel.store_password(self.ACC, "pw-a")
        self._datei().write_text(inhalt)

    def test_kaputtes_salz_wird_nicht_ueberschrieben(self):
        for inhalt in ("xyz", "", "  \n", "abc", "abab"):   # kein Hex, leer, leer, ungerade Länge, zu kurz
            with self.subTest(inhalt=inhalt), sandbox():
                self._kaputt(inhalt)
                vorher = dict(_keyring())
                for aufruf in (lambda: schluessel.load_password(self.ACC),
                               lambda: schluessel.require_password(self.ACC),
                               lambda: schluessel.store_password(self.ANDERE, "pw-b"),
                               lambda: schluessel.delete_password(self.ACC)):
                    with self.assertRaises(schluessel.KeyringError) as e:
                        aufruf()
                    for wort in ("eltern", "gym-musterstadt", SERVER, str(konfig.pfade.config_dir)):
                        self.assertNotIn(wort, str(e.exception) + e.exception.fixed)   # fester Text
                self.assertEqual(inhalt, self._datei().read_text())   # nicht überschrieben
                self.assertEqual(vorher, _keyring())   # nichts gespeichert, nichts gelöscht

    def test_unlesbares_salz_wird_nicht_ueberschrieben(self):
        with sandbox():
            schluessel.store_password(self.ACC, "pw-a")
            salz = self._datei().read_text()
            self._datei().chmod(0)
            try:
                if os.access(self._datei(), os.R_OK):
                    self.skipTest("Datei trotz Rechten 0 lesbar (root)")
                with self.assertRaises(schluessel.KeyringError):
                    schluessel.store_password(self.ANDERE, "pw-b")
                with self.assertRaises(schluessel.KeyringError):
                    schluessel.delete_password(self.ACC)
            finally:
                self._datei().chmod(0o600)
            self.assertEqual(salz, self._datei().read_text())
            self.assertEqual(["pw-a"], list(_keyring().values()))
            self.assertEqual("pw-a", schluessel.load_password(self.ACC))

    def test_neues_salz_raeumt_verwaiste_eintraege_weg(self):
        with sandbox():
            schluessel.store_password(self.ACC, "pw-a")
            alte_kennung = next(iter(_keyring())).split("|")[-1]
            self._datei().unlink()   # config.json bleibt, das Salz ist weg: der Eintrag gehört keinem Zugang mehr
            Path(os.environ["FAKE_KEYRING"]).write_text(json.dumps(
                {**_keyring(), **{_alter_eintrag(self.ANDERE): "alt-b"}}))
            schluessel.store_password(self.ANDERE, "pw-b")
            self.assertEqual(["pw-b"], list(_keyring().values()))   # der verwaiste und der alte Eintrag sind weg
            self.assertNotIn(alte_kennung, " ".join(_keyring()))
            self.assertEqual("pw-b", schluessel.load_password(self.ANDERE))
            self.assertEqual("", schluessel.load_password(self.ACC))   # muss neu eingegeben werden

    def test_neues_salz_ohne_antwort_beim_aufraeumen_bleibt_ungeschrieben(self):
        with sandbox():
            schluessel.store_password(self.ACC, "pw-a")
            self._datei().unlink()
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            with self.assertRaises(schluessel.KeyringError):
                schluessel.store_password(self.ANDERE, "pw-b")
            self.assertFalse(self._datei().exists())   # nicht halb angelegt: der nächste Versuch räumt auf
            os.environ.pop("FAKE_KEYRING_CLEAR_FAIL")
            schluessel.store_password(self.ANDERE, "pw-b")
            self.assertEqual(["pw-b"], list(_keyring().values()))

    def test_zweites_zugang_neben_dem_ersten_behaelt_beide(self):
        """Das Aufräumen trifft nur das Anlegen eines neuen Salzes, nie ein vorhandenes."""
        with sandbox():
            schluessel.store_password(self.ACC, "pw-a")
            schluessel.store_password(self.ANDERE, "pw-b")
            self.assertEqual(["pw-a", "pw-b"], sorted(_keyring().values()))

    def test_zugang_entfernen_ohne_salz_loescht_sein_passwort(self):
        """SI-6: ohne Salz gehört kein Eintrag im Kennungsformat einem Zugang; Entfernen meldet nur Erfolg, wenn er weg ist."""
        with sandbox():
            schluessel.store_password(self.ACC, "pw-a")
            schluessel.store_password(self.ANDERE, "pw-b")
            self._datei().unlink()
            schluessel.delete_password(self.ACC)
            schluessel.delete_password(self.ANDERE)   # der letzte Zugang
            self.assertEqual({}, _keyring())

    def test_zugang_entfernen_ohne_salz_meldet_einen_fehler_wenn_es_scheitert(self):
        with sandbox():
            schluessel.store_password(self.ACC, "pw-a")
            self._datei().unlink()
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            with self.assertRaises(schluessel.KeyringError):
                schluessel.delete_password(self.ACC)
            self.assertEqual(["pw-a"], list(_keyring().values()))   # der Eintrag ist noch da – und wir wissen es
            os.environ.pop("FAKE_KEYRING_CLEAR_FAIL")
            schluessel.delete_password(self.ACC)
            self.assertEqual({}, _keyring())

    def test_scheitert_das_aufraeumen_beim_ersten_speichern_bleibt_kein_passwort(self):
        """SI-2: erst aufräumen, dann speichern – scheitert die Suche, liegt nichts verwaist im Schlüsselbund."""
        with sandbox():
            echt = schluessel._secret_tool

            def tool(*a, data=None):
                if a[0] == "search":
                    return subprocess.CompletedProcess([], 1, b"", b"gesperrt")
                return echt(*a, data=data)
            with mock.patch.object(schluessel, "_secret_tool", side_effect=tool):
                with self.assertRaises(schluessel.KeyringError):
                    schluessel.store_password(self.ACC, "pw-a")
            self.assertEqual({}, _keyring())
            self.assertFalse(self._datei().exists())
            schluessel.store_password(self.ACC, "pw-a")   # der nächste Versuch klappt
            self.assertEqual("pw-a", schluessel.load_password(self.ACC))

    def test_scheitert_das_schreiben_des_salzes_bleibt_kein_passwort(self):
        with sandbox():
            with mock.patch.object(konfig, "write_private", side_effect=OSError("voll")):
                with self.assertRaises(OSError):
                    schluessel.store_password(self.ACC, "pw-a")
            self.assertEqual({}, _keyring())

    def test_gleichzeitiges_speichern_verliert_nichts(self):
        """Das Aufräumen ohne Salz läuft unter der Sperre: ein zweiter Prozess speichert danach unter dem neuen Salz."""
        with sandbox():
            schluessel.store_password(self.ACC, "pw-a")
            self._datei().unlink()
            schluessel.store_password(self.ANDERE, "pw-b")   # erstes Speichern räumt auf …
            schluessel.store_password(self.ACC, "pw-a2")      # … das zweite behält es
            self.assertEqual(["pw-a2", "pw-b"], sorted(_keyring().values()))

    def test_scheitert_auch_das_aufraeumen_nach_dem_salz_kommt_der_urspruengliche_fehler(self):
        """Das Salz lässt sich nicht schreiben und der eben gespeicherte Eintrag nicht löschen: gemeldet wird der erste Fehler
        (OSError), nicht still verschluckt und nicht durch den zweiten ersetzt; der Eintrag bleibt für die nächste Bereinigung."""
        with sandbox():
            echt = schluessel._secret_tool

            def tool(*a, data=None):
                if a[0] == "clear":
                    return subprocess.CompletedProcess([], 1, b"", b"gesperrt")
                return echt(*a, data=data)
            with mock.patch.object(konfig, "write_private", side_effect=OSError("voll")), \
                    mock.patch.object(schluessel, "_secret_tool", side_effect=tool):
                with self.assertRaises(OSError) as e:
                    schluessel.store_password(self.ACC, "pw-a")
            self.assertNotIsInstance(e.exception, schluessel.KeyringError)
            self.assertEqual(["pw-a"], list(_keyring().values()))
            self.assertFalse(self._datei().exists())
            schluessel.store_password(self.ANDERE, "pw-b")   # das nächste erste Speichern räumt den verwaisten Eintrag weg
            self.assertEqual(["pw-b"], list(_keyring().values()))

    def test_loeschen_ohne_salz_nimmt_das_salz_des_schnelleren_prozesses(self):
        """delete_password ohne Salz: legt ein anderer Prozess bis zur Sperre eins an, gilt es – es wird nur der eigene Eintrag
        gelöscht, nicht alles im Kennungsformat weggeräumt."""
        with sandbox():
            schluessel.store_password(self.ACC, "pw-a")
            schluessel.store_password(self.ANDERE, "pw-b")
            salz = self._datei().read_text()
            self._datei().unlink()
            echt = schluessel._sperre

            @contextlib.contextmanager
            def sperre():
                with echt():
                    konfig.write_private(self._datei(), salz)   # der andere war schneller
                    yield
            with mock.patch.object(schluessel, "_sperre", sperre):
                schluessel.delete_password(self.ACC)
            self.assertEqual(["pw-b"], list(_keyring().values()))
            self.assertEqual("pw-b", schluessel.load_password(self.ANDERE))

    def test_umzug_scheitert_beim_lesen_des_alten_eintrags(self):
        """Der Dienst lehnt das Lesen des alten Eintrags ab: KeyringError mit dem Vorgang „lesen“, der alte Eintrag bleibt, und es
        wird nichts unter einer neuen Kennung gespeichert (SI-2, SI-11)."""
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            echt = schluessel._secret_tool

            def tool(*a, data=None):
                if a[0] == "lookup" and self.ACC.secret_key in a:
                    return subprocess.CompletedProcess([], 1, b"", b"gesperrt")
                return echt(*a, data=data)
            with mock.patch.object(schluessel, "_secret_tool", side_effect=tool):
                with self.assertRaises(schluessel.KeyringError) as e:
                    schluessel.load_password(self.ACC)
            self.assertEqual(texte.schluessel_fehlgeschlagen_kurz(texte.SCHLUESSEL_VORGANG_LESEN), e.exception.fixed)
            self.assertEqual({_alter_eintrag(self.ACC): "alt-geheim"}, _keyring())
            self.assertFalse(self._datei().exists())

    def test_check_keyring_meldet_einen_dienst_der_nicht_antwortet(self):
        with sandbox():
            schluessel.check_keyring()   # antwortet (kein Eintrag, Exit 1 ohne Meldung): in Ordnung
            echt = schluessel._secret_tool

            def tool(*a, data=None):
                return subprocess.CompletedProcess([], 1, b"", b"Cannot autolaunch D-Bus")
            with mock.patch.object(schluessel, "_secret_tool", side_effect=tool):
                with self.assertRaises(schluessel.KeyringError) as e:
                    schluessel.check_keyring()
            self.assertEqual(texte.schluessel_fehlgeschlagen_kurz(texte.SCHLUESSEL_VORGANG_ZUGRIFF), e.exception.fixed)
            self.assertNotIn("D-Bus", e.exception.fixed)   # fester Text: kein stderr in der Diagnose
