"""linux/schluessel.py: Passwörter im Schlüsselbund (SI-1, SI-2, SI-11).
Start: python3 -m unittest linux/test_schluessel.py
"""
import hashlib
import json
import os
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

    def test_zweiter_prozess_legt_anderes_salz_fest(self):
        """Zwei Prozesse speichern zugleich zum ersten Mal: am Ende liegt der Eintrag unter dem Salz auf der Platte."""
        with sandbox():
            echt = schluessel._speichern
            fremd = "ab" * 16

            def speichern(kennung, password):
                echt(kennung, password)
                if not (konfig.pfade.config_dir / "schluessel.salz").exists():
                    konfig.write_private(konfig.pfade.config_dir / "schluessel.salz", fremd)   # der andere war schneller
            with mock.patch.object(schluessel, "_speichern", side_effect=speichern):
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
            self.assertEqual(3, len(nachher))   # je Zugriff ein Lesen der neuen Kennung, sonst nichts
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

    def test_passwort_bleibt_lesbar_wenn_loeschen_des_alten_scheitert(self):
        with sandbox():
            _alte_eintraege_anlegen((self.ACC, "alt-geheim"))
            os.environ["FAKE_KEYRING_CLEAR_FAIL"] = "1"
            self.assertEqual("alt-geheim", schluessel.load_password(self.ACC))   # das Passwort geht nicht verloren
            os.environ.pop("FAKE_KEYRING_CLEAR_FAIL")
            self.assertEqual("alt-geheim", schluessel.load_password(self.ACC))
            self.assertEqual("alt-geheim", schluessel.load_password(self.ACC))
            self.assertIn(_alter_eintrag(self.ACC), _keyring())   # der alte Eintrag steht noch, bis ihn etwas löscht
            schluessel.store_password(self.ACC, "neu")            # zum Beispiel ein neues Passwort: räumt ihn weg
            self.assertEqual(["neu"], list(_keyring().values()))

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
