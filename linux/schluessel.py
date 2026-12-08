"""Passwörter im Schlüsselbund des Systems (SI-1, SI-2, SI-11): nur über `secret-tool` (libsecret: GNOME-Schlüsselbund,
KWallet, KeePassXC), nie im Klartext und nie auf der Befehlszeile. Ein Passwort einer älteren Version aus der Klartextdatei
wird beim Lesen in den Schlüsselbund übernommen, überschrieben und gelöscht.
"""
import json
import os
import shutil
import subprocess
from typing import Optional

import konfig
import untis as u
import texte


KEYRING_INSTALL = texte.SCHLUESSEL_INSTALLIEREN_BEFEHL
# Name des Eintrags im Schlüsselbund-Programm. Ohne Benutzernamen: die Befehlszeile von secret-tool ist für alle
# Benutzer des Rechners sichtbar (ps). Gefunden wird ein Eintrag über die Attribute (service, account), nie über den Namen.
SCHLUESSEL_NAME = texte.EINST_NAME   # „Stundenplan-Widget“; schluessel_eintrag_name (mit Benutzer) bleibt unbenutzt


class KeyringError(u.UntisError):
    """Schlüsselbund fehlt oder ist nicht erreichbar. Code 0: kein Anmeldefehler, später neu versuchen.
    fixed ist Pflicht: ein fester Text für die Diagnose, ohne Befehl, Konto (Benutzer, Schule, Server) und stderr."""
    def __init__(self, message: str, fixed: str):
        super().__init__(0, message, fixed)


def host_env() -> dict:
    """Umgebung ohne die Variablen eines Snaps. Aus einem Snap heraus (VS Code, ein Terminal im Snap) gestartet,
    sucht libsecret mit SNAP_NAME nur die Einträge dieses Snaps – unser Passwort fehlt dann scheinbar."""
    return {k: v for k, v in os.environ.items() if not k.startswith("SNAP")}


def _secret_tool(*args, data: Optional[str] = None) -> subprocess.CompletedProcess:
    if not shutil.which("secret-tool"):
        raise KeyringError(texte.schluessel_werkzeug_fehlt(KEYRING_INSTALL), texte.SCHLUESSEL_WERKZEUG_FEHLT_KURZ)
    try:
        return subprocess.run(["secret-tool", *args], input=(data or "").encode(), capture_output=True, timeout=15,
                              env=host_env())
    except (OSError, subprocess.SubprocessError) as e:
        raise KeyringError(texte.schluessel_nicht_erreichbar(str(e)),
                           texte.schluessel_nicht_erreichbar_kurz(type(e).__name__)) from e


def _keyring_failed(r: subprocess.CompletedProcess, what: str) -> KeyringError:
    detail = r.stderr.decode("utf-8", "replace").strip()
    return KeyringError(texte.schluessel_fehlgeschlagen_voll_detail(what, detail) if detail
                        else texte.schluessel_fehlgeschlagen_voll(what),
                        texte.schluessel_fehlgeschlagen_kurz(what))


def _legacy_entries() -> dict:
    try:
        d = json.loads(konfig.pfade.legacy_secret_file.read_text("utf-8"))
        return d if "key" not in d else {d["key"]: d.get("password", "")}   # Version 1: ein Eintrag
    except (OSError, ValueError):
        return {}


def _forget_legacy(acc: konfig.Account):
    entries = _legacy_entries()
    if entries.pop(acc.secret_key, None) is None:
        return
    size = konfig.pfade.legacy_secret_file.stat().st_size
    with open(konfig.pfade.legacy_secret_file, "r+b") as f:   # SI-11: Klartext erst überschreiben
        f.write(bytes(size))
        f.flush()
        os.fsync(f.fileno())
    if entries:
        konfig.write_private(konfig.pfade.legacy_secret_file, json.dumps(entries))
    else:
        konfig.pfade.legacy_secret_file.unlink(missing_ok=True)


def store_password(acc: konfig.Account, password: str):
    r = _secret_tool("store", "--label=" + SCHLUESSEL_NAME, "service", konfig.APP, "account", acc.secret_key,
                     data=password)
    if r.returncode != 0:
        raise _keyring_failed(r, texte.SPEICHERN)
    _forget_legacy(acc)


def load_password(acc: konfig.Account) -> str:
    """Passwort aus dem Schlüsselbund; "" wenn keins gespeichert ist. KeyringError, wenn er nicht erreichbar ist."""
    r = _secret_tool("lookup", "service", konfig.APP, "account", acc.secret_key)
    if r.returncode == 0 and r.stdout:
        return r.stdout.decode("utf-8").rstrip("\n")
    legacy = _legacy_entries().get(acc.secret_key)
    if legacy:
        store_password(acc, legacy)
        return legacy
    if r.returncode != 0 and r.stderr.strip():   # nicht gefunden: Exit 1 ohne Meldung
        raise _keyring_failed(r, texte.SCHLUESSEL_VORGANG_LESEN)
    return ""


def check_keyring():
    """KeyringError, wenn secret-tool fehlt oder kein Schlüsselbund-Dienst antwortet."""
    r = _secret_tool("lookup", "service", konfig.APP, "account", "-")
    if r.returncode != 0 and r.stderr.strip():
        raise _keyring_failed(r, texte.SCHLUESSEL_VORGANG_ZUGRIFF)


def require_password(acc: konfig.Account) -> str:
    pw = load_password(acc)
    if not pw:   # nicht mit leerem Passwort anmelden – das zählt als Fehlversuch
        raise KeyringError(texte.SCHLUESSEL_KEIN_PASSWORT, texte.SCHLUESSEL_KEIN_PASSWORT_KURZ)
    return pw


def delete_password(acc: konfig.Account):
    """Passwort aus dem Schlüsselbund löschen. KeyringError, wenn es nicht gelöscht werden konnte (RFB-13): „kein
    Eintrag da“ ist kein Fehler – secret-tool clear meldet auch dann Erfolg –, jeder andere Rückgabewert schon."""
    try:
        r = _secret_tool("clear", "service", konfig.APP, "account", acc.secret_key)
        if r.returncode != 0:
            raise _keyring_failed(r, texte.SCHLUESSEL_VORGANG_LOESCHEN)
    finally:
        _forget_legacy(acc)
