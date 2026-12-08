"""linux/schluessel.py: Passwörter im Schlüsselbund (SI-1, SI-2, SI-11).
Start: python3 -m unittest linux/test_schluessel.py
"""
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


class Eintragsname(unittest.TestCase):
    """Die Befehlszeile von secret-tool sehen alle Benutzer des Rechners: der Name des Eintrags nennt keinen Benutzer."""
    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")

    def test_label_ohne_benutzernamen(self):
        ok = subprocess.CompletedProcess([], 0, b"", b"")
        with mock.patch.object(schluessel, "_secret_tool", return_value=ok) as tool, mock.patch.object(schluessel, "_forget_legacy"):
            schluessel.store_password(self.ACC, "geheim")
        args = tool.call_args.args
        self.assertEqual("store", args[0])
        self.assertEqual("--label=" + texte.EINST_NAME, args[1])
        self.assertNotIn(self.ACC.user, args[1])
        self.assertEqual(("service", konfig.APP, "account", self.ACC.secret_key), args[2:])   # der Schlüssel bleibt
        self.assertEqual("geheim", tool.call_args.kwargs["data"])
        self.assertNotIn("geheim", args)

    def test_eintrag_mit_altem_namen_wird_gefunden(self):
        """Gefunden wird über die Attribute (service, account), nie über den Namen: ältere Einträge bleiben lesbar."""
        with sandbox():
            alt = {"|".join(["service", konfig.APP, "account", self.ACC.secret_key]): "alt-geheim"}
            Path(os.environ["FAKE_KEYRING"]).write_text(json.dumps(alt))
            self.assertEqual("alt-geheim", schluessel.load_password(self.ACC))
