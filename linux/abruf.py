"""Abruf von WebUntis: Zwischenspeicher je Zugang, Wartezeiten, die Sperre „eine Sitzung zur Zeit“, Kinder.

Ein Abruf läuft nie zweimal zugleich (`session_lock`, flock auf refresh.lock; Grundsatz 3). Nach einem Fehler gilt
eine Wartezeit ab dem letzten Versuch (RFB-9), bei falschen Zugangsdaten wird gar nicht erst neu versucht.
"""
import contextlib
import dataclasses
import datetime as dt
import fcntl
import json
import time
from pathlib import Path
from typing import List

import konfig
import schluessel
import untis as u

RETRY_SECONDS = 5 * 60   # nach einem Fehler so lange bis zum nächsten Versuch


def remove_account(cfg: konfig.Config, acc: konfig.Account):
    """Zugang entfernen – ein Ablauf für Terminal und Fenster (RFB-13): erst das Passwort löschen (KeyringError, wenn es
    bleibt: dann bleibt auch der Zugang), danach Zwischenspeicher, Anzeigenamen und Geburtstage des Zugangs."""
    schluessel.delete_password(acc)
    state_file(acc).unlink(missing_ok=True)
    cfg.accounts = [a for a in cfg.accounts if a is not acc]
    for key in [k for k in (*cfg.aliases, *cfg.birthdays) if k.startswith(acc.id + ":")]:
        cfg.aliases.pop(key, None)
        cfg.birthdays.pop(key, None)


# =========================================================================== Zwischenspeicher
def state_file(acc: konfig.Account) -> Path:
    return konfig.pfade.cache_dir / f"state-{acc.id}.json"


def state_key(acc: konfig.Account) -> str:
    return f"{acc.server}|{acc.school}|{acc.user}|{acc.className}"


def load_state(acc: konfig.Account) -> u.AccountData:
    try:
        d = json.loads(state_file(acc).read_text("utf-8"))
        if d.get("key") == state_key(acc):
            return u.account_from_json(d.get("data") or {})
    except (OSError, ValueError, TypeError):
        pass
    return u.AccountData()


def load_attempt(acc: konfig.Account) -> float:
    """Zeit (Unix-Sekunden) des letzten Abrufversuchs, ob geglückt oder nicht; 0, wenn unbekannt (RFB-9)."""
    try:
        d = json.loads(state_file(acc).read_text("utf-8"))
        if d.get("key") == state_key(acc):
            return float(d.get("attemptedAt") or 0)
    except (OSError, ValueError, TypeError):
        pass
    return 0.0


def save_state(acc: konfig.Account, data: u.AccountData):
    konfig.write_private(state_file(acc), json.dumps({"key": state_key(acc), "data": u.account_to_json(data),
                                              "attemptedAt": time.time()}, ensure_ascii=False))


def refresh_account(acc: konfig.Account) -> u.AccountData:
    old = load_state(acc)
    try:
        new = u.fetch_account(acc.server, acc.school, acc.user, schluessel.require_password(acc), acc.className, previous=old)
    except u.UntisError as e:
        old.error, old.errorCode = str(e), e.code
        new = old
    except Exception as e:  # noqa: BLE001 – im Widget anzeigen statt abstürzen
        old.error, old.errorCode = f"{type(e).__name__}: {e}", 0
        new = old
    save_state(acc, new)
    return new


def account_needs_refresh(cfg: konfig.Config, acc: konfig.Account) -> bool:
    return needs_refresh(cfg, load_state(acc), load_attempt(acc))


def needs_refresh(cfg: konfig.Config, data: u.AccountData, attempted: float = 0.0) -> bool:
    """attempted: Zeit des letzten Versuchs. Nach einem Fehler gilt die Wartezeit von 5 min ab diesem Versuch – ab dem
    letzten Erfolg wäre sie sofort um, und jede Conky-Minute meldete sich neu an (RFB-9)."""
    if data.errorCode in (-8504, -8500):   # falsche Zugangsdaten: keine Kontosperre riskieren
        return False
    if data.error and attempted:
        return time.time() - attempted >= RETRY_SECONDS
    age = time.time() - (data.fetchedAt or 0)
    stale_day = data.fetchedAt and dt.date.fromtimestamp(data.fetchedAt) != dt.date.today()
    retry = RETRY_SECONDS if data.error else cfg.refreshMinutes * 60
    return age >= max(retry, 60) or bool(stale_day)


@contextlib.contextmanager
def session_lock(wait: bool = True):
    """Eine Sitzung bei WebUntis zur Zeit (Grundsatz 3): Abruf, Verbindungstest und Diagnose nehmen alle diese Sperre
    (flock auf refresh.lock; sie fällt mit dem Prozess weg, auch nach einem Absturz). wait=False: gibt False zurück,
    wenn ein anderer sie hält; sonst wartet der Aufruf. Der Rumpf läuft nur mit Sperre."""
    with konfig.open_lock(konfig.pfade.lock_file) as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except OSError:
            yield False
            return
        yield True


def lock_active() -> bool:
    """Läuft gerade ein Abruf (oder ein Verbindungstest)?"""
    with session_lock(wait=False) as got:
        return not got


def refresh_all(cfg: konfig.Config, force=False, only_stale=False):
    """Alle Zugänge neu laden – einer nach dem anderen und nie zwei Prozesse zugleich. Läuft schon ein Abruf, gibt ein
    Hintergrundlauf sofort auf (der andere lädt ohnehin); force (Befehl refresh, Knopf im Fenster) wartet auf ihn."""
    with session_lock(wait=force) as got:
        if not got:
            return
        for acc in cfg.accounts:
            if acc.complete and (not only_stale or account_needs_refresh(cfg, acc)):
                refresh_account(acc)


# =========================================================================== Kinder
@dataclasses.dataclass
class Kid:
    acc: konfig.Account
    data: u.ChildData
    name: str

    @property
    def key(self): return f"{self.acc.id}:{self.data.child.id}"


def all_kids(cfg: konfig.Config, states: dict) -> List[Kid]:
    kids = []
    for acc in cfg.accounts:
        for cd in states[acc.id].children:
            kids.append(Kid(acc, cd, cfg.aliases.get(f"{acc.id}:{cd.child.id}") or cd.child.name))
    return kids


def select_kids(kids: List[Kid], spec: str) -> List[Kid]:
    """'alle' / '' → alle; sonst Schüler-ID, Konto:ID oder Namensanfang (Vor- oder Nachname)."""
    spec = u.kid_for_widget([k.key for k in kids], spec)   # genau ein Kind: dieses, was auch gespeichert ist
    s = (spec or "").strip().lower()
    if s in ("", "alle", "all", "*"):
        return kids
    hits = [k for k in kids if s in (str(k.data.child.id), k.key.lower())]
    hits = hits or [k for k in kids if any(p.startswith(s) for p in k.name.lower().split()) or k.name.lower().startswith(s)]
    return hits


def load_states(cfg: konfig.Config, refresh_stale: bool):
    if refresh_stale and cfg.complete and any(account_needs_refresh(cfg, a) for a in cfg.accounts if a.complete):
        refresh_all(cfg, only_stale=True)
    return {a.id: load_state(a) for a in cfg.accounts}
