"""linux/abruf.py: Sperre, Wartezeiten, Zwischenspeicher (RF-3).
Start: python3 -m unittest linux/test_abruf.py
"""
import argparse
import contextlib
import io
import os
import threading
import time
import unittest
from unittest import mock

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (SERVER, sandbox)  # noqa: E402
import abruf  # noqa: E402
import diagnose  # noqa: E402
import konfig  # noqa: E402
import schluessel  # noqa: E402
import stundenplan  # noqa: E402
import untis as u  # noqa: E402
import einstellungen as ui  # noqa: E402
import widgets  # noqa: E402


class SitzungUndSpeichern(unittest.TestCase):
    """RF-3 (RFB-7 bis RFB-13): eine Sitzung je Konto, atomares Speichern, Passwort wirklich löschen, private Dateien."""

    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")

    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))

    # ---- Sperre (RFB-8)
    def test_background_run_gives_up_while_another_runs(self):
        cfg = konfig.Config(accounts=[self.ACC])
        with sandbox(), mock.patch.object(abruf, "refresh_account") as refresh:
            with abruf.session_lock() as got:
                self.assertTrue(got)
                self.assertTrue(abruf.lock_active())
                abruf.refresh_all(cfg)                    # läuft schon einer: aufgeben, nichts löschen
                abruf.refresh_all(cfg, only_stale=True)
                refresh.assert_not_called()
                self.assertTrue(konfig.pfade.lock_file.exists())  # die Sperre des anderen bleibt
                self.assertTrue(abruf.lock_active())
            self.assertFalse(abruf.lock_active())
            abruf.refresh_all(cfg)
            refresh.assert_called_once()

    def test_force_waits_for_the_running_fetch(self):
        cfg = konfig.Config(accounts=[self.ACC])
        order = []
        with sandbox(), mock.patch.object(abruf, "refresh_account", side_effect=lambda a: order.append("force")):
            holder_has_it, release = threading.Event(), threading.Event()

            def holder():
                with abruf.session_lock():
                    holder_has_it.set()
                    release.wait(5)
                    order.append("holder fertig")
            t = threading.Thread(target=holder)
            t.start()
            holder_has_it.wait(5)
            f = threading.Thread(target=lambda: abruf.refresh_all(cfg, force=True))
            f.start()
            time.sleep(0.3)
            self.assertEqual([], order)                 # force wartet, übergeht die Sperre nicht
            release.set()
            t.join(5)
            f.join(5)
            self.assertEqual(["holder fertig", "force"], order)
            self.assertFalse(abruf.lock_active())          # und räumt nichts Fremdes weg

    def test_four_starts_run_one_after_the_other(self):
        """Vorher liefen von vier gleichzeitigen Abrufen bis zu vier parallel (RFB-8)."""
        cfg = konfig.Config(accounts=[self.ACC])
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
            with sandbox(), mock.patch.object(abruf, "refresh_account", side_effect=refresh):
                ts = [threading.Thread(target=abruf.refresh_all, args=(cfg, force)) for _ in range(4)]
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
            seen.append(abruf.lock_active())
            return u.AccountData()
        cfg = konfig.Config(accounts=[self.ACC])
        with sandbox(), mock.patch.object(u, "fetch_account", side_effect=fetch), \
                mock.patch.object(schluessel, "require_password", return_value="x"), \
                contextlib.redirect_stdout(io.StringIO()):
            stundenplan.test_account(self.ACC, "x")
            diagnose.write_diagnose(cfg, konfig.pfade.cache_dir / "d.json", say=lambda _z: None) if False else None
            with abruf.session_lock():
                pass
            widgets.save_and_reload(cfg)
            stundenplan.cmd_diagnose(argparse.Namespace(out=str(konfig.pfade.cache_dir / "d.json")))
            ui.diagnose_schreiben(konfig.pfade.cache_dir / "d2.json")
        self.assertEqual([True, True, True], seen)

    def test_connection_test_waits_for_a_running_fetch(self):
        with sandbox(), mock.patch.object(u, "fetch_account", return_value=u.AccountData()) as fetch, \
                contextlib.redirect_stdout(io.StringIO()):
            holder_has_it, release = threading.Event(), threading.Event()

            def holder():
                with abruf.session_lock():
                    holder_has_it.set()
                    release.wait(5)
            t = threading.Thread(target=holder)
            t.start()
            holder_has_it.wait(5)
            test = threading.Thread(target=stundenplan.test_account, args=(self.ACC, "x"))
            test.start()
            time.sleep(0.3)
            fetch.assert_not_called()
            release.set()
            t.join(5)
            test.join(5)
            fetch.assert_called_once()

    # ---- Zeit des letzten Versuchs (RFB-9)
    def test_failed_fetch_waits_five_minutes_from_the_attempt(self):
        cfg = konfig.Config(refreshMinutes=30)
        long_ago = time.time() - 3 * 3600
        data = u.AccountData(fetchedAt=long_ago, error="Netz weg", errorCode=0)
        self.assertTrue(abruf.needs_refresh(cfg, data))                       # ohne Versuchszeit wie bisher
        self.assertFalse(abruf.needs_refresh(cfg, data, time.time() - 30))    # gerade versucht: warten
        self.assertFalse(abruf.needs_refresh(cfg, data, time.time() - 240))
        self.assertTrue(abruf.needs_refresh(cfg, data, time.time() - 301))
        yesterday = time.time() - 26 * 3600                                 # auch ein Fehler von gestern wartet
        self.assertFalse(abruf.needs_refresh(cfg, u.AccountData(fetchedAt=yesterday, error="x"), time.time() - 60))

    def test_failure_is_remembered_next_to_the_data(self):
        cfg = konfig.Config(accounts=[self.ACC])
        with sandbox():
            widgets.save_and_reload(cfg)
            os.environ["FAKE_KEYRING_DOWN"] = "1"            # Schlüsselbund gesperrt: jede Minute dieselbe Frage?
            self.assertTrue(abruf.account_needs_refresh(cfg, self.ACC))
            abruf.refresh_all(cfg, only_stale=True)
            self.assertTrue(abruf.load_state(self.ACC).error)
            self.assertGreater(abruf.load_attempt(self.ACC), time.time() - 5)
            self.assertFalse(abruf.account_needs_refresh(cfg, self.ACC))      # erst nach 5 min wieder
            self.assertEqual(0, abruf.load_attempt(konfig.Account("a1", SERVER, "gym-musterstadt", "anderer")))


class FehlerUndLaden(unittest.TestCase):
    """refresh_account zeigt jede unerwartete Ausnahme an, statt den Hintergrundlauf zu beenden; load_states ruft nur bei veralteten
    Daten ab (GU-11)."""

    ACC = konfig.Account("a1", SERVER, "gym-musterstadt", "eltern")

    def test_unerwartete_ausnahme_wird_angezeigt_und_die_alten_daten_bleiben(self):
        with sandbox():
            alt = u.AccountData(fetchedAt=time.time() - 7200, children=[u.ChildData(u.Child(1234, "Max"))])
            abruf.save_state(self.ACC, alt)
            with mock.patch.object(abruf.schluessel, "require_password", return_value="geheim"), \
                    mock.patch.object(u, "fetch_account", side_effect=ValueError("kaputte Antwort")):
                neu = abruf.refresh_account(self.ACC)
            self.assertEqual(("ValueError: kaputte Antwort", 0), (neu.error, neu.errorCode))
            self.assertEqual(["Max"], [c.child.name for c in neu.children])   # nicht überschrieben
            self.assertEqual("ValueError: kaputte Antwort", abruf.load_state(self.ACC).error)   # und gespeichert
            self.assertGreater(abruf.load_attempt(self.ACC), 0)

    def test_load_states_ruft_nur_bei_veralteten_daten_ab(self):
        cfg = konfig.Config(accounts=[self.ACC])
        with sandbox():
            with mock.patch.object(abruf, "refresh_all") as alle:
                zustaende = abruf.load_states(cfg, refresh_stale=True)   # nie abgerufen: veraltet
                alle.assert_called_once_with(cfg, only_stale=True)
                self.assertEqual(["a1"], list(zustaende))
                alle.reset_mock()
                abruf.load_states(cfg, refresh_stale=False)
                alle.assert_not_called()
                abruf.save_state(self.ACC, u.AccountData(fetchedAt=time.time()))
                abruf.load_states(cfg, refresh_stale=True)               # eben abgerufen: nichts zu tun
                alle.assert_not_called()
