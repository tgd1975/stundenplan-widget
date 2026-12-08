"""Passwörter im Schlüsselbund des Systems (SI-1, SI-2, SI-11): nur über `secret-tool` (libsecret: GNOME-Schlüsselbund,
KWallet, KeePassXC), nie im Klartext und nie auf der Befehlszeile. Ein Passwort einer älteren Version aus der Klartextdatei
wird beim Lesen in den Schlüsselbund übernommen, überschrieben und gelöscht.

Die Befehlszeile von `secret-tool` sehen alle Benutzer des Rechners (`ps`, /proc/*/cmdline). Der Eintrag wird deshalb über
eine Kennung gefunden, aus der man weder Benutzer noch Schule noch Server lesen kann: HMAC-SHA-256 über
Benutzer@Schule@Server mit einem Zufallswert („Salz“), der nur in `config/schluessel.salz` (0600) liegt. Das Salz
verschlüsselt nichts und schützt kein Passwort; es verhindert nur, dass jemand mit einem erratenen Benutzernamen die
Kennung nachrechnet.

Einträge älterer Versionen (Attribut `account` = Benutzer@Schule@Server) ziehen beim ersten Zugriff um: Passwort unter
die neue Kennung, alter Eintrag gelöscht. Ob es einen alten Eintrag gibt, zeigt `secret-tool search --all service
stundenplan-widget` – ohne Konto auf der Befehlszeile. Nur der Umzug selbst nennt den alten Schlüssel noch einmal (zum
Lesen und Löschen) – einen anderen Weg zu dem alten Eintrag gibt es nicht.
"""
import fcntl
import hashlib
import hmac
import json
import os
import secrets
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


# ---- Kennung des Eintrags (config/schluessel.salz) und Einträge älterer Versionen
def _salz_datei():
    return konfig.pfade.config_dir / "schluessel.salz"


def _salz_lesen() -> str:
    """Das Salz als Hex-Text; "" solange keins angelegt ist (dann liegt auch noch nichts unter einer Kennung)."""
    try:
        salz = _salz_datei().read_text("utf-8").strip()
        bytes.fromhex(salz)
        return salz
    except (OSError, ValueError):
        return ""


def _salz_festlegen(vorschlag: str) -> str:
    """Das Salz anlegen, wenn es noch keins gibt; gibt das gültige zurück. Unter einer Sperre: Widget und
    Einstellungsfenster legen nie zwei verschiedene an."""
    with konfig.open_lock(konfig.pfade.config_dir / "schluessel.lock") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        salz = _salz_lesen()
        if not salz:
            salz = vorschlag
            konfig.write_private(_salz_datei(), salz)
        return salz


def _kennung(acc: konfig.Account, salz: str) -> str:
    return hmac.new(bytes.fromhex(salz), acc.secret_key.encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def _alte_konten() -> set:
    """Konten der Einträge älterer Versionen (Attribut account = Benutzer@Schule@Server), aus der Ausgabe von
    `secret-tool search`; auf der Befehlszeile steht nur der Dienst. libsecret schreibt die Attribute auf die Fehlerausgabe
    (stderr), andere Versionen auf die Standardausgabe – gelesen werden beide. Nicht lesbar: keine (der Zugriff meldet es)."""
    try:
        r = _secret_tool("search", "--all", "service", konfig.APP)
    except KeyringError:
        return set()
    if r.returncode != 0:
        return set()
    text = r.stdout.decode("utf-8", "replace") + "\n" + r.stderr.decode("utf-8", "replace")
    return {z.split("=", 1)[1].strip() for z in text.splitlines() if z.startswith("attribute.account =")}


def _loeschen(account: str):
    """`secret-tool clear`; „kein Eintrag da“ (Exit 1 ohne Meldung) ist kein Fehler (RFB-13)."""
    r = _secret_tool("clear", "service", konfig.APP, "account", account)
    if r.returncode != 0 and (r.stderr.strip() or r.returncode != 1):
        raise _keyring_failed(r, texte.SCHLUESSEL_VORGANG_LOESCHEN)


def _alten_eintrag_loeschen(acc: konfig.Account):
    """Der Umzug, Teil 2 – der einzige Aufruf, der den alten Schlüssel noch auf der Befehlszeile nennt."""
    if acc.secret_key in _alte_konten():
        _loeschen(acc.secret_key)


def _speichern(kennung: str, password: str):
    r = _secret_tool("store", "--label=" + SCHLUESSEL_NAME, "service", konfig.APP, "account", kennung, data=password)
    if r.returncode != 0:
        raise _keyring_failed(r, texte.SPEICHERN)


def store_password(acc: konfig.Account, password: str):
    salz = _salz_lesen()
    vorschlag = salz or secrets.token_hex(16)   # erst nach dem Speichern festgehalten: ohne Schlüsselbund bleibt nichts liegen
    kennung = _kennung(acc, vorschlag)
    _speichern(kennung, password)
    salz = _salz_festlegen(vorschlag)
    if salz != vorschlag:   # ein zweiter Prozess war schneller und hat ein anderes Salz festgelegt: dorthin
        _speichern(_kennung(acc, salz), password)
        _loeschen(kennung)
    _alten_eintrag_loeschen(acc)   # sonst bliebe das alte Passwort unauffindbar im Schlüsselbund
    _forget_legacy(acc)


def load_password(acc: konfig.Account) -> str:
    """Passwort aus dem Schlüsselbund; "" wenn keins gespeichert ist. KeyringError, wenn er nicht erreichbar ist."""
    salz = _salz_lesen()
    if salz:
        r = _secret_tool("lookup", "service", konfig.APP, "account", _kennung(acc, salz))
        if r.returncode == 0 and r.stdout:
            return r.stdout.decode("utf-8").rstrip("\n")
        if r.returncode != 0 and r.stderr.strip():   # nicht gefunden: Exit 1 ohne Meldung
            raise _keyring_failed(r, texte.SCHLUESSEL_VORGANG_LESEN)
    if acc.secret_key in _alte_konten():   # Eintrag einer älteren Version: umziehen
        alt = _secret_tool("lookup", "service", konfig.APP, "account", acc.secret_key)
        if alt.returncode == 0 and alt.stdout:
            password = alt.stdout.decode("utf-8").rstrip("\n")
            try:
                store_password(acc, password)
            except KeyringError:
                pass   # der alte Eintrag gilt weiter; der nächste Zugriff versucht den Umzug noch einmal
            return password
        if alt.returncode != 0 and alt.stderr.strip():
            raise _keyring_failed(alt, texte.SCHLUESSEL_VORGANG_LESEN)
    if not salz:   # ohne Salz kam keine Anfrage an den Schlüsselbund: der Dienst muss antworten (nicht „kein Passwort“)
        check_keyring()
    legacy = _legacy_entries().get(acc.secret_key)
    if legacy:
        store_password(acc, legacy)
        return legacy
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
    Eintrag da“ ist kein Fehler, jeder andere Rückgabewert von `secret-tool clear` schon."""
    try:
        salz = _salz_lesen()
        if salz:
            _loeschen(_kennung(acc, salz))
        _alten_eintrag_loeschen(acc)   # noch nicht umgezogen: der alte Eintrag soll auch weg
    finally:
        _forget_legacy(acc)
