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
stundenplan-widget` – ohne Konto auf der Befehlszeile. Nur der Umzug selbst nennt den alten Schlüssel noch einmal, zum
Lesen und zum Löschen des alten Eintrags; einen anderen Weg dorthin gibt es nicht. Scheitert das Speichern unter der
Kennung, bekommt der Aufrufer einen KeyringError (es wird nicht mit dem alten Eintrag weitergemacht); scheitert das
Löschen, räumt jeder weitere Zugriff auf, bis kein alter Eintrag mehr da ist (SI-11).

Ein fehlendes Salz heißt „noch nichts gespeichert“: ohne Salz gehört kein Eintrag im Kennungsformat einem Zugang. Ein
unlesbares oder kaputtes Salz wird nie überschrieben (KeyringError): sonst blieben alle Passwörter unauffindbar im
Schlüsselbund liegen. Das erste Speichern ohne Salz räumt unter einer Sperre erst alle solchen Einträge weg, speichert dann
und schreibt zuletzt das Salz; das Entfernen eines Zugangs ohne Salz löscht sie ebenfalls (scheitert es, bleibt der Zugang).
"""
import contextlib
import fcntl
import hashlib
import hmac
import json
import os
import re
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


def _salz_fehler() -> "KeyringError":
    return KeyringError(texte.schluessel_fehlgeschlagen_voll(texte.SCHLUESSEL_VORGANG_ZUGRIFF),
                        texte.schluessel_fehlgeschlagen_kurz(texte.SCHLUESSEL_VORGANG_ZUGRIFF))   # fest: kein Pfad, kein Konto


def _salz_lesen() -> str:
    """Das Salz als Hex-Text; "" nur, wenn die Datei fehlt (dann liegt noch nichts unter einer Kennung). Jeder andere
    Lesefehler und ein ungültiger Inhalt ist ein KeyringError: das Salz wird nie still ersetzt."""
    try:
        salz = _salz_datei().read_text("utf-8").strip()
    except FileNotFoundError:
        return ""
    except (OSError, ValueError) as e:
        raise _salz_fehler() from e
    if not _KENNUNG.fullmatch(salz):   # wir schreiben immer 32 Hex-Zeichen (16 Byte)
        raise _salz_fehler()
    return salz


@contextlib.contextmanager
def _sperre():
    """Sperre für alles, was das Salz anlegt oder wegen eines fehlenden Salzes aufräumt: Widget und Einstellungsfenster
    legen nie zwei verschiedene Salze an und verlieren nie ein Passwort, das gerade gespeichert wird."""
    with konfig.open_lock(konfig.pfade.config_dir / "schluessel.lock") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _verwaiste_loeschen():
    """Alle Einträge im Kennungsformat löschen: ohne Salz gehört keiner mehr zu einem Zugang. KeyringError, wenn die
    Suche oder ein Löschen scheitert."""
    for kennung in _konten_im_dienst():
        if _KENNUNG.fullmatch(kennung):
            _loeschen(kennung)


_KENNUNG = re.compile("[0-9a-f]{32}")


def _kennung(acc: konfig.Account, salz: str) -> str:
    return hmac.new(bytes.fromhex(salz), acc.secret_key.encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def _konten_im_dienst() -> set:
    """Alle Werte des Attributs account unserer Einträge, aus der Ausgabe von `secret-tool search`; auf der Befehlszeile
    steht nur der Dienst. Die Ausgabe (mit den Passwörtern) wird nur zeilenweise auf `attribute.account =` gelesen und
    nirgends weitergegeben. libsecret schreibt die Attribute auf die Fehlerausgabe, andere Versionen auf die
    Standardausgabe – gelesen werden beide. Ein Fehler von `search` ist ein KeyringError (RFB-13: sonst gälte ein Zugang
    als aufgeräumt, obwohl sein Eintrag bleibt)."""
    r = _secret_tool("search", "--all", "service", konfig.APP)
    if r.returncode != 0:
        raise _keyring_failed(r, texte.SCHLUESSEL_VORGANG_LESEN)
    text = r.stdout.decode("utf-8", "replace") + "\n" + r.stderr.decode("utf-8", "replace")
    return {z.split("=", 1)[1].strip() for z in text.splitlines() if z.startswith("attribute.account =")}


def _alte_konten() -> set:
    """Konten (Benutzer@Schule@Server) der Einträge älterer Versionen."""
    return {k for k in _konten_im_dienst() if not _KENNUNG.fullmatch(k)}


def _loeschen(account: str):
    """`secret-tool clear`; „kein Eintrag da“ (Exit 1 ohne Meldung) ist kein Fehler (RFB-13)."""
    r = _secret_tool("clear", "service", konfig.APP, "account", account)
    if r.returncode != 0 and (r.stderr.strip() or r.returncode != 1):
        raise _keyring_failed(r, texte.SCHLUESSEL_VORGANG_LOESCHEN)


def _alten_eintrag_loeschen(acc: konfig.Account, alte: Optional[set] = None):
    """Der Umzug, Teil 2 – der einzige Aufruf, der den alten Schlüssel noch auf der Befehlszeile nennt."""
    if acc.secret_key in (_alte_konten() if alte is None else alte):
        _loeschen(acc.secret_key)


def _speichern(kennung: str, password: str):
    r = _secret_tool("store", "--label=" + SCHLUESSEL_NAME, "service", konfig.APP, "account", kennung, data=password)
    if r.returncode != 0:
        raise _keyring_failed(r, texte.SPEICHERN)


def _erstes_speichern(acc: konfig.Account, password: str):
    """Ohne Salz: unter der Sperre erst aufräumen (Suche und Löschen), dann speichern, zuletzt das Salz schreiben. Scheitert
    ein Schritt, ist kein neues Passwort im Schlüsselbund (SI-2), und das Salz bleibt ungeschrieben."""
    _konten_im_dienst()   # Probe: ohne Schlüsselbund bleibt nichts liegen, auch nicht die Sperrdatei im Ordner
    with _sperre():
        salz = _salz_lesen()
        if salz:   # ein anderer Prozess war schneller: sein Salz gilt
            _speichern(_kennung(acc, salz), password)
            return
        _verwaiste_loeschen()
        salz = secrets.token_hex(16)
        kennung = _kennung(acc, salz)
        _speichern(kennung, password)
        try:
            konfig.write_private(_salz_datei(), salz)
        except BaseException:
            try:
                _loeschen(kennung)   # ohne Salz wäre der Eintrag nicht mehr zu finden
            except KeyringError:
                pass
            raise


def store_password(acc: konfig.Account, password: str):
    salz = _salz_lesen()
    if salz:
        _speichern(_kennung(acc, salz), password)
    else:
        _erstes_speichern(acc, password)
    _alten_eintrag_loeschen(acc)   # sonst bliebe das alte Passwort unauffindbar im Schlüsselbund
    _forget_legacy(acc)


def load_password(acc: konfig.Account) -> str:
    """Passwort aus dem Schlüsselbund; "" wenn keins gespeichert ist. KeyringError, wenn er nicht erreichbar ist, das
    Salz unbrauchbar ist, der Umzug eines alten Eintrags scheitert oder dessen Löschen (dann beim nächsten Zugriff
    wieder)."""
    salz = _salz_lesen()
    r = _secret_tool("lookup", "service", konfig.APP, "account", _kennung(acc, salz)) if salz else None
    if r is not None and r.returncode != 0 and r.stderr.strip():   # nicht gefunden: Exit 1 ohne Meldung
        raise _keyring_failed(r, texte.SCHLUESSEL_VORGANG_LESEN)
    alte = _alte_konten()
    if r is not None and r.returncode == 0 and r.stdout:
        _alten_eintrag_loeschen(acc, alte)   # nach einem gescheiterten Umzug: aufräumen, bis nichts Altes mehr da ist
        return r.stdout.decode("utf-8").rstrip("\n")
    if acc.secret_key in alte:   # Eintrag einer älteren Version: umziehen
        alt = _secret_tool("lookup", "service", konfig.APP, "account", acc.secret_key)
        if alt.returncode == 0 and alt.stdout:
            password = alt.stdout.decode("utf-8").rstrip("\n")
            store_password(acc, password)   # scheitert es, bleibt der KeyringError: nicht mit dem alten Eintrag weitermachen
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
    Eintrag da“ ist kein Fehler, jeder andere Rückgabewert von `secret-tool clear` schon. Ohne Salz gehört kein Eintrag im
    Kennungsformat einem Zugang: sie werden alle gelöscht (unter der Sperre, ein gleichzeitiges Speichern geht nicht
    verloren)."""
    try:
        salz = _salz_lesen()
        alte = _alte_konten()   # vor dem Löschen: ohne Antwort der Suche bleibt alles, wie es war
        if salz:
            _loeschen(_kennung(acc, salz))
        else:
            with _sperre():
                salz = _salz_lesen()
                if salz:
                    _loeschen(_kennung(acc, salz))
                else:
                    _verwaiste_loeschen()
        _alten_eintrag_loeschen(acc, alte)   # noch nicht umgezogen: der alte Eintrag soll auch weg
    finally:
        _forget_legacy(acc)
