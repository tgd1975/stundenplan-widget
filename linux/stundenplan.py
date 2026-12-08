#!/usr/bin/env python3
"""stundenplan-widget für Linux (Conky).

Widgets: stundenplan, hausuebungen, tests, klassenbuch (Klassenbucheinträge), abwesenheiten, mitteilungen,
sammel (Bereiche nach Wahl untereinander), uebersicht (das Wichtigste).
Mehrere Zugänge (Schüler- und Eltern-Konten) und mehrere Kinder.

Einstellungen im Fenster: einstellungen.py (im App-Menü „Stundenplan-Widget“).

Befehle:
  stundenplan.py setup                      Zugänge und Anzeige einrichten (im Terminal)
  stundenplan.py kinder                     gefundene Kinder auflisten
  stundenplan.py show [-w ART] [-k KIND]     Widget-Inhalt im Terminal ausgeben
  stundenplan.py refresh                    Daten sofort neu laden
  stundenplan.py add-widget ART [-k KIND] [--position top_left]   Conky-Widget anlegen (freier Platz) und starten
  stundenplan.py list-widgets | remove-widget NAME
  stundenplan.py conky -w ART -k KIND        Ausgabe für Conky (${execpi 60 …})
  stundenplan.py diagnose                   anonymisierte Serverantworten zur Fehlersuche speichern

Nur Python-Standardbibliothek (ab 3.10). Inoffiziell, nicht mit der Untis GmbH verbunden.
"""
import argparse
import contextlib
import dataclasses
import datetime as dt
import fcntl
import getpass
import json
import os
import secrets
import shutil
import subprocess
import sys
import textwrap
import threading
import traceback
import time
import urllib.parse
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import untis as u  # noqa: E402
import feste  # noqa: E402
import texte  # noqa: E402

APP = "stundenplan-widget"
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / APP
CACHE_DIR = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / APP
DATA_DIR = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / APP
AUTOSTART_DIR = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart"
CONFIG_FILE = CONFIG_DIR / "config.json"
LEGACY_SECRET_FILE = CONFIG_DIR / "password"
LOCK_FILE = CACHE_DIR / "refresh.lock"
RETRY_SECONDS = 5 * 60   # nach einem Fehler so lange bis zum nächsten Versuch

# Gespeicherte Werte (config.json, Conky-Dateien, Kommandozeile): Kennungen, keine Texte. Die Namen, die Nutzer sehen,
# stehen in texte.py (EINST_HINTERGRUND_DUNKEL, SEITE_RECHTS …).
THEME_DUNKEL, THEME_HELL = "dunkel", "hell"   # kennung
SIDE_RECHTS, SIDE_LINKS, SIDE_MITTE = "rechts", "links", "mitte"   # kennung
WINDOW_TITLE = "Stundenplan {}"   # Titel des Conky-Fensters (own_window_title, xwininfo)

WIDGETS = {  # Name → interner Typ
    "stundenplan": "timetable", "timetable": "timetable",
    "hausuebungen": "homework", "hausübungen": "homework", "hausaufgaben": "homework", "homework": "homework",
    "tests": "exams", "pruefungen": "exams", "prüfungen": "exams", "exams": "exams",
    "klassenbuch": "classreg", "klassenbucheintraege": "classreg", "eintraege": "classreg", "classreg": "classreg",
    "abwesenheiten": "absences", "absences": "absences",
    "mitteilungen": "messages", "messages": "messages",
    "sammel": "all", "alles": "all", "all": "all",
    "uebersicht": "overview", "übersicht": "overview", "overview": "overview",
}
WIDGET_NAMES = {"timetable": "stundenplan", "homework": "hausuebungen", "exams": "tests",
                "classreg": "klassenbuch", "absences": "abwesenheiten", "messages": "mitteilungen",
                "all": "sammel", "overview": "uebersicht"}


def parse_tabs(text) -> List[str]:
    """Bereiche des Sammel-Widgets aus "klassenbuch,abwesenheiten" oder einer Liste (Namen wie bei -w)."""
    parts = text.split(",") if isinstance(text, str) else (text or [])
    keys = {WIDGETS.get(str(x).strip().lower(), str(x).strip()) for x in parts}
    return [s for s in u.SECTIONS if s in keys]


def norm_tabs(tabs) -> List[str]:
    """Zum Speichern: bekannte Bereiche in fester Reihenfolge; alle gewählt = leer (kommen neue dazu, sind sie dabei)."""
    t = parse_tabs(tabs)
    return [] if len(t) == len(u.SECTIONS) else t


def shown_tabs(tabs) -> List[str]:
    """Bereiche des Sammel-Widgets in fester Reihenfolge; unbekannte fallen weg, keiner = alle."""
    return parse_tabs(tabs) or list(u.SECTIONS)
HERE = Path(os.path.dirname(os.path.abspath(__file__)))
DECOR_DIRS = [HERE / "decor", HERE.parent / "assets" / "decor"]   # installiert bzw. im Repo


WEBSITE = "https://tgd1975.github.io/stundenplan-widget/"
ISSUES = "https://github.com/tgd1975/stundenplan-widget/issues/new/choose"
GERAET_LINK_TEXT = texte.GERAET_LINK_TEXT
GERAET_VORLAGE = "https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml"
PLATTFORM_LINUX = texte.PLATTFORM_LINUX   # die Plattformen wie im Platzhalter von .github/ISSUE_TEMPLATE/geraet.yml
PLATTFORMEN = (texte.PLATTFORM_WINDOWS, texte.PLATTFORM_MAC, texte.PLATTFORM_ANDROID, texte.PLATTFORM_IOS, PLATTFORM_LINUX)


def geraet_link(plattform: str, geraet: str, system: str, version: str) -> str:
    """Adresse der Issue-Vorlage geraet.yml, schon ausgefüllt (Referenz für alle Plattformen; Feldnamen = id in
    geraet.yml). Werte: getrimmt, UTF-8, jedes Byte außer A-Z a-z 0-9 - . _ ~ als %XX (Leerzeichen %20); ein leerer
    Wert fällt weg, das Feld bleibt leer. Nie Rechner-, Benutzername, Seriennummer oder Zugang (SI-7)."""
    felder = (("plattform", plattform), ("geraet", geraet), ("system", system), ("version", version))
    teile = [f"{name}={urllib.parse.quote(wert.strip(), safe='')}" for name, wert in felder if wert.strip()]
    return GERAET_VORLAGE + "".join("&" + t for t in teile)


def geraet_modell(hersteller: str, produkt: str) -> str:
    """Hersteller und Modell zu einem Gerätenamen; steht der Hersteller schon am Anfang des Modells, nicht doppelt."""
    h, p = (hersteller or "").strip(), (produkt or "").strip()
    if not h or p.lower().startswith(h.lower()):
        return p
    return f"{h} {p}".strip()


def geraet_dmi(ordner: str = "/sys/class/dmi/id") -> str:
    """Gerätemodell aus der Firmware (sys_vendor + product_name); fehlt etwas, ist es leer."""
    def lies(name):
        try:
            return (Path(ordner) / name).read_text("utf-8", "replace").strip()
        except OSError:
            return ""
    return geraet_modell(lies("sys_vendor"), lies("product_name"))


def system_text(os_release: str = "/etc/os-release", desktop: Optional[str] = None, sitzung: Optional[str] = None) -> str:
    """Betriebssystem für die Meldung: „Ubuntu 24.04.1 LTS, GNOME (wayland)“ – Name aus PRETTY_NAME, Sitzung wenn bekannt."""
    name = ""
    try:
        for zeile in Path(os_release).read_text("utf-8", "replace").splitlines():
            if zeile.startswith("PRETTY_NAME="):
                name = zeile.split("=", 1)[1].strip().strip("\"'")
                break
    except OSError:
        pass
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "") if desktop is None else desktop
    sitzung = os.environ.get("XDG_SESSION_TYPE", "") if sitzung is None else sitzung
    desktop = desktop.split(":")[-1]   # „ubuntu:GNOME“ → „GNOME“
    sitz = (desktop.strip() + (f" ({sitzung.strip()})" if sitzung.strip() else "")).strip()
    return ", ".join(t for t in (name, sitz) if t)


def geraet_link_hier() -> str:
    version = app_version()
    # „Entwicklungsstand“ (ohne VERSION-Datei) ist keine Version: das Feld bleibt dann leer
    return geraet_link(PLATTFORM_LINUX, geraet_dmi(), system_text(), version if version[:1].isdigit() else "")


def app_version() -> str:
    """Version aus der Datei VERSION, die install.sh neben das Programm legt (Paket oder git describe)."""
    try:
        return Path(__file__).with_name("VERSION").read_text("utf-8").strip() or texte.VERSION_ENTWICKLUNGSSTAND
    except OSError:
        return texte.VERSION_ENTWICKLUNGSSTAND


def decor_path(name: str) -> Optional[Path]:
    for d in DECOR_DIRS:
        p = d / f"{name}.png"
        if name and p.exists():
            return p
    return None


ICONS = {"news": "★", "message": "✉", "cancel": "✗", "change": "⇄", "exam": "✎",
         "homework": "☐", "absence": "⚑", "entry": "☰"}


# =========================================================================== Konfiguration
@dataclasses.dataclass
class Account:
    id: str
    server: str = ""
    school: str = ""
    user: str = ""
    className: str = ""       # optional: Klassenplan statt Schülerplan (falls dieser gesperrt ist)

    @property
    def complete(self): return bool(self.server and self.school and self.user)
    @property
    def secret_key(self): return f"{self.user}@{self.school}@{u.normalize_server(self.server)}"
    @property
    def label(self): return f"{self.user} @ {self.school}"


@dataclasses.dataclass
class Widget:
    """Ein Conky-Fenster. Die .conkyrc-Datei wird daraus erzeugt (write_widget)."""
    name: str
    widget: str = "uebersicht"           # Art, siehe WIDGET_NAMES
    kind: str = "alle"
    position: str = "top_right"
    gapX: int = 40
    gapY: int = 70
    width: int = 320
    theme: str = THEME_DUNKEL            # THEME_DUNKEL oder THEME_HELL (Conky-Hintergrund)
    font: str = "DejaVu Sans"
    rotate: int = 20
    height: int = 0                      # Fensterhöhe in px; 0: so hoch wie der Inhalt
    tabs: List[str] = dataclasses.field(default_factory=list)   # Sammel: gezeigte Bereiche (u.SECTIONS); leer = alle

    @property
    def file(self) -> Path: return widgets_dir() / f"{self.name}.conkyrc"


@dataclasses.dataclass
class Config:
    accounts: List[Account] = dataclasses.field(default_factory=list)
    shortNames: bool = False
    showTeacher: bool = True
    refreshMinutes: int = 30
    aliases: dict = dataclasses.field(default_factory=dict)   # "konto:schülerId" → Anzeigename
    theme: str = "standard"                                    # eines aus feste.DESIGNS
    festival: str = ""                                         # "" oder eines aus feste.FESTIVALS
    islamicOffset: int = 0                                     # Ramadan/Zuckerfest verschieben (−2 … +2 Tage)
    birthdays: dict = dataclasses.field(default_factory=dict)  # "konto:schülerId" → "TT.MM." oder "TT.MM.JJJJ"
    widgets: Optional[List[Widget]] = None                     # None: Widget-Dateien noch nicht übernommen
    layout: str = "frei"                                       # frei, zeile, spalte, block (siehe LAYOUTS)
    layoutSide: str = SIDE_RECHTS                              # rechts, links, mitte
    layoutColumns: int = 2                                     # Spalten bei „block“

    def theme_settings(self) -> feste.ThemeSettings:
        return feste.ThemeSettings(self.theme, self.festival if self.festival in feste.FESTIVALS else "", self.islamicOffset)

    @property
    def complete(self): return any(a.complete for a in self.accounts)


# =========================================================================== Dateirechte
# SI-6: Einstellungen und Zwischenspeicher kann nur der eigene Benutzer lesen – unabhängig von der umask.
def private_dir(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    d.chmod(0o700)


def write_private(path: Path, text: str, private_parent: bool = True):
    """Ganz oder gar nicht: erst in eine eigene Zwischendatei (Prozess und Thread im Namen – zwei Schreiber stoßen
    nie zusammen), dann atomar ersetzen. Ein anderer Prozess liest nie eine leere oder halbe Datei (RFB-11)."""
    if private_parent:
        private_dir(path.parent)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)   # ein fremder Ordner (autostart): Rechte nicht anfassen
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            os.fchmod(fd, 0o600)
            f.write(text)
            f.flush()
            os.fsync(fd)
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def open_lock(path: Path):
    """Sperrdatei für flock öffnen: 0600 unabhängig von der umask (SI-6)."""
    private_dir(path.parent)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT, 0o600)
    os.fchmod(fd, 0o600)
    return os.fdopen(fd, "w")


SECURE_FEHLER = texte.FEHLER_DATEIRECHTE


def secure_existing():
    """Rechte von Dateien älterer Versionen nachziehen: Einstellungen, Zwischenspeicher, die Conky-Dateien der Widgets
    und deren Autostart-Einträge (aus dem fremden Ordner autostart nur unsere Dateien)."""
    def tighten(p: Path):
        try:
            if not p.is_symlink() or p == top:
                p.chmod(0o700 if p.is_dir() else 0o600)
        except FileNotFoundError:
            pass   # inzwischen gelöscht (Zwischendatei)
        except OSError:
            print(SECURE_FEHLER, file=sys.stderr)   # fest: kein Pfad (Benutzername), kein Text der Ausnahme (SI-7)
    for top in (CONFIG_DIR, CACHE_DIR, widgets_dir()):
        if top.is_dir():
            for p in (top, *top.rglob("*")):
                tighten(p)
    top = AUTOSTART_DIR
    if top.is_dir():
        for p in top.glob("stundenplan-widget-*.desktop"):
            tighten(p)


def load_config() -> Config:
    try:
        d = json.loads(CONFIG_FILE.read_text("utf-8"))
    except (OSError, ValueError):
        return Config()
    if "accounts" not in d and d.get("server"):   # Format von Version 1 (ein Zugang) übernehmen
        d = {"accounts": [{"id": "1", "server": d.get("server", ""), "school": d.get("school", ""),
                           "user": d.get("user", ""), "className": d.get("className", "")}],
             **{k: d[k] for k in ("shortNames", "showTeacher", "refreshMinutes") if k in d}}
    if "festival" not in d and "festivals" in d:   # bis 2.0.0-beta: Liste mit mehreren Festen
        d["festival"] = feste.festival_from_list(d.get("festivals"))
    acc_fields = {f.name for f in dataclasses.fields(Account)}
    cfg = Config(**{k: v for k, v in d.items() if k in {f.name for f in dataclasses.fields(Config)} and k != "accounts"})
    cfg.accounts = [Account(**{k: v for k, v in a.items() if k in acc_fields}) for a in d.get("accounts") or []]
    if cfg.theme not in feste.DESIGNS:
        cfg.theme = "standard"
    if isinstance(d.get("widgets"), list):
        w_fields = {f.name for f in dataclasses.fields(Widget)}
        cfg.widgets = [Widget(**{k: v for k, v in w.items() if k in w_fields}) for w in d["widgets"] if w.get("name")]
        for w in cfg.widgets:
            w.tabs = norm_tabs(w.tabs)
    return cfg


def save_config(cfg: Config, reload=True):
    write_private(CONFIG_FILE, json.dumps(dataclasses.asdict(cfg), indent=2, ensure_ascii=False))
    if reload:
        changed = []
        for w in cfg.widgets or []:   # eine Farbvorlage steht in der Conky-Datei (Hintergrund, Akzent)
            if w.file.exists() and w.file.read_text("utf-8") != conky_text(w):
                write_widget(w)
                changed.append(w.file)
        stale = _render_all()   # Namen, Design … zeigen die Widgets so sofort, ohne Neustart
        restart_widgets(changed + stale + _arrange_files(cfg))   # nur, was Conky erst beim Start liest


# =========================================================================== Passwörter
# Nur im Schlüsselbund (libsecret: GNOME-Schlüsselbund, KWallet, KeePassXC) – nie im Klartext.
# LEGACY_SECRET_FILE: Klartextdatei älterer Versionen, wird beim Lesen in den Schlüsselbund übernommen und gelöscht.
KEYRING_INSTALL = texte.SCHLUESSEL_INSTALLIEREN_BEFEHL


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
        d = json.loads(LEGACY_SECRET_FILE.read_text("utf-8"))
        return d if "key" not in d else {d["key"]: d.get("password", "")}   # Version 1: ein Eintrag
    except (OSError, ValueError):
        return {}


def _forget_legacy(acc: Account):
    entries = _legacy_entries()
    if entries.pop(acc.secret_key, None) is None:
        return
    size = LEGACY_SECRET_FILE.stat().st_size
    with open(LEGACY_SECRET_FILE, "r+b") as f:   # SI-11: Klartext erst überschreiben
        f.write(bytes(size))
        f.flush()
        os.fsync(f.fileno())
    if entries:
        write_private(LEGACY_SECRET_FILE, json.dumps(entries))
    else:
        LEGACY_SECRET_FILE.unlink(missing_ok=True)


def store_password(acc: Account, password: str):
    r = _secret_tool("store", "--label=" + texte.schluessel_eintrag_name(acc.user), "service", APP, "account", acc.secret_key,
                     data=password)
    if r.returncode != 0:
        raise _keyring_failed(r, texte.SPEICHERN)
    _forget_legacy(acc)


def load_password(acc: Account) -> str:
    """Passwort aus dem Schlüsselbund; "" wenn keins gespeichert ist. KeyringError, wenn er nicht erreichbar ist."""
    r = _secret_tool("lookup", "service", APP, "account", acc.secret_key)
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
    r = _secret_tool("lookup", "service", APP, "account", "-")
    if r.returncode != 0 and r.stderr.strip():
        raise _keyring_failed(r, texte.SCHLUESSEL_VORGANG_ZUGRIFF)


def require_password(acc: Account) -> str:
    pw = load_password(acc)
    if not pw:   # nicht mit leerem Passwort anmelden – das zählt als Fehlversuch
        raise KeyringError(texte.SCHLUESSEL_KEIN_PASSWORT, texte.SCHLUESSEL_KEIN_PASSWORT_KURZ)
    return pw


def delete_password(acc: Account):
    """Passwort aus dem Schlüsselbund löschen. KeyringError, wenn es nicht gelöscht werden konnte (RFB-13): „kein
    Eintrag da“ ist kein Fehler – secret-tool clear meldet auch dann Erfolg –, jeder andere Rückgabewert schon."""
    try:
        r = _secret_tool("clear", "service", APP, "account", acc.secret_key)
        if r.returncode != 0:
            raise _keyring_failed(r, texte.SCHLUESSEL_VORGANG_LOESCHEN)
    finally:
        _forget_legacy(acc)


def remove_account(cfg: Config, acc: Account):
    """Zugang entfernen – ein Ablauf für Terminal und Fenster (RFB-13): erst das Passwort löschen (KeyringError, wenn es
    bleibt: dann bleibt auch der Zugang), danach Zwischenspeicher, Anzeigenamen und Geburtstage des Zugangs."""
    delete_password(acc)
    state_file(acc).unlink(missing_ok=True)
    cfg.accounts = [a for a in cfg.accounts if a is not acc]
    for key in [k for k in (*cfg.aliases, *cfg.birthdays) if k.startswith(acc.id + ":")]:
        cfg.aliases.pop(key, None)
        cfg.birthdays.pop(key, None)


# =========================================================================== Zwischenspeicher
def state_file(acc: Account) -> Path:
    return CACHE_DIR / f"state-{acc.id}.json"


def state_key(acc: Account) -> str:
    return f"{acc.server}|{acc.school}|{acc.user}|{acc.className}"


def load_state(acc: Account) -> u.AccountData:
    try:
        d = json.loads(state_file(acc).read_text("utf-8"))
        if d.get("key") == state_key(acc):
            return u.account_from_json(d.get("data") or {})
    except (OSError, ValueError, TypeError):
        pass
    return u.AccountData()


def load_attempt(acc: Account) -> float:
    """Zeit (Unix-Sekunden) des letzten Abrufversuchs, ob geglückt oder nicht; 0, wenn unbekannt (RFB-9)."""
    try:
        d = json.loads(state_file(acc).read_text("utf-8"))
        if d.get("key") == state_key(acc):
            return float(d.get("attemptedAt") or 0)
    except (OSError, ValueError, TypeError):
        pass
    return 0.0


def save_state(acc: Account, data: u.AccountData):
    write_private(state_file(acc), json.dumps({"key": state_key(acc), "data": u.account_to_json(data),
                                              "attemptedAt": time.time()}, ensure_ascii=False))


def refresh_account(acc: Account) -> u.AccountData:
    old = load_state(acc)
    try:
        new = u.fetch_account(acc.server, acc.school, acc.user, require_password(acc), acc.className, previous=old)
    except u.UntisError as e:
        old.error, old.errorCode = str(e), e.code
        new = old
    except Exception as e:  # noqa: BLE001 – im Widget anzeigen statt abstürzen
        old.error, old.errorCode = f"{type(e).__name__}: {e}", 0
        new = old
    save_state(acc, new)
    return new


def account_needs_refresh(cfg: Config, acc: Account) -> bool:
    return needs_refresh(cfg, load_state(acc), load_attempt(acc))


def needs_refresh(cfg: Config, data: u.AccountData, attempted: float = 0.0) -> bool:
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
    with open_lock(LOCK_FILE) as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except OSError:
            yield False
            return
        yield True


def _lock_active() -> bool:
    """Läuft gerade ein Abruf (oder ein Verbindungstest)?"""
    with session_lock(wait=False) as got:
        return not got


def refresh_all(cfg: Config, force=False, only_stale=False):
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
    acc: Account
    data: u.ChildData
    name: str

    @property
    def key(self): return f"{self.acc.id}:{self.data.child.id}"


def all_kids(cfg: Config, states: dict) -> List[Kid]:
    kids = []
    for acc in cfg.accounts:
        for cd in states[acc.id].children:
            kids.append(Kid(acc, cd, cfg.aliases.get(f"{acc.id}:{cd.child.id}") or cd.child.name))
    return kids


def select_kids(kids: List[Kid], spec: str) -> List[Kid]:
    """'alle' / '' → alle; sonst Schüler-ID, Konto:ID oder Namensanfang (Vor- oder Nachname)."""
    s = (spec or "").strip().lower()
    if s in ("", "alle", "all", "*"):
        return kids
    hits = [k for k in kids if s in (str(k.data.child.id), k.key.lower())]
    hits = hits or [k for k in kids if any(p.startswith(s) for p in k.name.lower().split()) or k.name.lower().startswith(s)]
    return hits


# =========================================================================== Ausgabe (Conky)
class Out:
    """Baut Conky-Text; esc() schützt '$' in Daten."""

    def __init__(self, font: str, width: int, theme: Optional[feste.ThemeState] = None, dark: bool = True,
                 max_height: int = 0):
        self.font, self.width, self.lines = font, width, []
        self.groups: List[Optional[int]] = []   # je Zeile: Nummer des Eintrags (kürzbar) oder None (bleibt)
        self.group: Optional[int] = None
        self.entries = 0
        self.cur_sect = 0                       # Sammelwidget: Nummer des Abschnitts
        self.heads: dict = {}                   # Zeilennummer einer Abschnittsüberschrift -> Abschnitt
        self.group_sect: dict = {}              # Eintrag -> Abschnitt
        self.more_n: dict = {}                  # Zeilennummer einer Zeile „+ N weitere“ (Kürzung) -> N
        self.max_height = max_height            # Höhe des Inhalts in px; 0: beliebig
        self.chars = max(14, (width - 110) // 7)
        self.theme = theme or feste.ThemeState("standard")
        self.dark = dark or self.theme.key in feste.ALWAYS_DARK
        self.accent = "${color #" + self.theme.palette(dark).accent + "}" if self.theme.key != "standard" else "${color4}"

    @staticmethod
    def esc(s) -> str:
        return str(s).replace("$", "$$")

    def b(self, size): return f"${{font {self.font}:bold:size={size}}}"
    def r(self, size): return f"${{font {self.font}:size={size}}}"
    def add(self, s):
        self.lines.append(s)
        self.groups.append(self.group)

    def entry(self):
        """Nächste Zeilen gehören zu einem neuen Eintrag – bei fester Höhe fallen ganze Einträge weg."""
        self.entries += 1
        self.group = self.entries
        self.group_sect[self.group] = self.cur_sect

    def end_entries(self):
        self.group = None

    def header(self, title: str, right: str, sub: str = ""):
        img = decor_path(self.theme.ornament)
        pad = ""
        if img:
            size = 40
            self.add(f"${{image {img} -p {self.width - size},0 -s {size}x{size}}}${{voffset -14}}")
            pad = f" {size + 8}"
        title_color = self.accent if self.theme.key in feste.VIVID else "${color}"
        self.add(f"{self.b(14)}{title_color}{self.esc(title)}${{font}}${{alignr{pad}}}{self.r(10)}${{color1}}{self.esc(right)}${{font}}${{color}}")
        if sub:
            self.add(f"{self.r(9)}${{color1}}{self.esc(sub)}${{font}}${{color}}")
        hr_col = self.accent if self.theme.key != "standard" else "${color1}"
        self.add(f"${{voffset -4}}{hr_col}${{hr 1}}${{color}}${{voffset 2}}")

    def section(self, title: str):
        self.cur_sect += 1
        self.heads[len(self.lines)] = self.cur_sect
        self.add(f"${{voffset 4}}{self.b(10)}{self.accent}{self.esc(title)}${{font}}${{color}}")

    def more(self, n: int):
        """Zeile „+ N weitere“ unter einer gekürzten Liste (Sammelwidget); n = 0: nichts."""
        if n > 0:
            self.more_n[len(self.lines)] = n
            self.note(u.more_text(n))

    def note(self, text: str, color="${color1}"):
        for ln in textwrap.wrap(text, self.chars + 10)[:3]:
            self.add(f"{self.r(9)}{color}{self.esc(ln)}${{font}}${{color}}")

    def item(self, marker_col: str, left: str, title: str, right: str, detail: str, title_col="${color}",
             right_col="${color1}", detail_col="${color1}", left_col="${color1}", faded=False, icon="",
             icon_col="${color1}"):
        """Zwei Zeilen: [Markierung] links | [Symbol] Titel …… rechts / Detail."""
        self.entry()
        cut = u._cut
        if faded:
            title_col = left_col = right_col = detail_col = "${color6}" if title_col != "${color2}" else title_col
        marker = f"{marker_col}▍" if marker_col else " "
        sym = f"{icon_col}{self.esc(icon)} " if icon else ""
        self.add(f"${{goto 0}}{marker}${{goto 10}}{self.r(9)}{left_col}{self.esc(left)}${{font}}"
                 f"${{goto 74}}{self.b(10)}{sym}{title_col}{self.esc(cut(title, self.chars - (2 if icon else 0)))}${{font}}"
                 f"${{alignr}}{right_col}{self.esc(cut(right, 14))}${{color}}")
        if detail:
            self.add(f"${{goto 0}}{marker}${{goto 74}}{self.r(9)}{detail_col}{self.esc(cut(detail, self.chars + 8))}${{font}}${{color}}${{voffset 2}}")
        else:
            self.add("${voffset -6}")
        self.end_entries()

    def fit(self):
        """Bei fester Höhe: letzte Einträge weglassen, bis alles hineinpasst, dafür „+ N weitere“.
        Im Sammelwidget fällt eine Überschrift mit ihrem letzten Eintrag weg, die Zeilen „+ N weitere“ der
        einzelnen Bereiche gehen in eine einzige Zeile am Ende ein, die alles zählt, was fehlt."""
        if not self.max_height or text_height(self.lines) <= self.max_height:
            return
        sectioned = bool(self.heads)
        more = f"{self.r(9)}${{color1}}+ {{n}} weitere${{font}}${{color}}"
        sect_groups: dict = {}
        for g, sc in self.group_sect.items():
            sect_groups.setdefault(sc, set()).add(g)
        already = sum(self.more_n.values()) if sectioned else 0

        def kept(dropped):
            out = []
            for i, (ln, g) in enumerate(zip(self.lines, self.groups)):
                if g in dropped:
                    continue
                if sectioned and i in self.more_n:
                    continue
                if sectioned and i in self.heads and sect_groups.get(self.heads[i]) \
                        and sect_groups[self.heads[i]] <= dropped:
                    continue
                out.append((i, ln, g))
            return out

        dropped = set()
        while any(g is not None and g not in dropped for g in self.groups):
            dropped.add(max(g for g in self.groups if g is not None and g not in dropped))
            if text_height([ln for _, ln, _ in kept(dropped)]) + line_height(more) <= self.max_height:
                break
        rest = kept(dropped)
        total = len(dropped) + already
        if sectioned:
            last = len(self.lines) - 1
        else:
            last = max((i for i, g in enumerate(self.groups) if g is not None and g not in dropped), default=None)
            if last is None:   # kein Eintrag passt: Hinweis nach der letzten festen Zeile vor den Einträgen
                last = next((i - 1 for i, g in enumerate(self.groups) if g is not None), len(self.lines) - 1)
        lines, groups, put = [], [], False
        for i, ln, g in rest:
            if i > last and not put:
                lines.append(more.replace("{n}", str(total)))
                groups.append(None)
                put = True
            lines.append(ln)
            groups.append(g)
        if not put:
            lines.append(more.replace("{n}", str(total)))
            groups.append(None)
        self.lines, self.groups = lines, groups

    def text(self):
        self.fit()
        return "\n".join(self.lines)


# Zeilenhöhe in Conky: größte Schrift der Zeile (am Anfang gilt die Standardschrift, size=10) plus voffset.
# Geeicht an laufenden Widgets: Fensterhöhe = Summe der Zeilen + WINDOW_EXTRA_H (Rand 2 × 14 und Rahmen).
def line_height(line: str) -> int:
    import re
    sizes = [int(x) for x in re.findall(r"\$\{font [^}]*size=(\d+)\}", line)]
    starts_with_font = re.match(r"(\$\{(goto|voffset|image|color)[^}]*\})*\$\{font [^}]*size=", line)
    size = max(sizes + ([] if starts_with_font else [10]))
    return round(size * 96 / 72 * 1.17) + 1 + sum(int(v) for v in re.findall(r"\$\{voffset (-?\d+)\}", line))


def text_height(lines: List[str]) -> int:
    return sum(line_height(ln) for ln in lines)


def _subject(cfg: Config, l: u.Lesson):
    return (l.subject or l.subjectLong) if cfg.shortNames else (l.subjectLong or l.subject)


def render_timetable(o: Out, cfg: Config, kid: Kid, now: dt.datetime, compact=False):
    view = u.pick_day(kid.data.lessons, now)
    if view is None:
        o.note(texte.LEER_STUNDENPLAN if kid.data.lessons or not kid.data.errors.get("timetable") else "")
        return None
    now_min = now.hour * 60 + now.minute
    grid = any(l.periodFrom for l in view.lessons)
    xt, xs = (46, 94) if grid else (12, 60)
    for l in view.lessons:
        subject = _subject(cfg, l)
        tag = u.lesson_tag(l)
        is_now = view.is_today and u.minutes(l.start) <= now_min < u.minutes(l.end)
        past = view.is_today and now_min >= u.minutes(l.end)
        faded = past or l.cancelled
        fg, mu = ("${color6}", "${color6}") if faded else ("${color}", "${color1}")
        bar = ("${color2}" if l.cancelled else "${color5}" if l.exam else "${color3}" if l.changed
               else "${color4}" if is_now else "")
        marker = f"{bar}▍" if bar else " "
        tm = "${color4}" if is_now else mu
        period = l.periodFrom if not l.periodTo or l.periodTo == l.periodFrom else texte.von_bis(l.periodFrom, l.periodTo)
        room = l.room or l.roomLong
        room_col = "${color3}" if l.roomChanged and not l.cancelled else mu
        if l.cancelled:
            subject = texte.stunde_entfall_fach(subject)
        line1 = (f"${{goto 0}}{marker}${{goto 10}}{o.b(10)}{mu}{o.esc(period)}${{font}}" if grid else f"${{goto 0}}{marker}")
        line1 += (f"${{goto {xt}}}{o.r(9)}{tm}{u.hhmm(l.start)}${{font}}"
                  f"${{goto {xs}}}{o.b(10)}{'${color2}' if l.cancelled else fg}{o.esc(u._cut(subject, o.chars))}${{font}}"
                  f"${{alignr}}{room_col}{o.esc(u._cut(room, 10))}")
        o.entry()
        if compact:
            o.add(line1 + (f" {o.r(8)}${{color2}}{o.esc(tag)}${{font}}" if tag and l.cancelled else "") + "${color}")
            o.end_entries()
            continue
        parts = []
        if cfg.showTeacher:
            t = (l.teacher or l.teacherLong) if cfg.shortNames else (l.teacherLong or l.teacher)
            if l.teacherChanged and l.teacherOrg:
                t = (t + " " if t else "") + texte.stunde_lehrkraft_statt(l.teacherOrg)
            if t:
                parts.append(t)
        if l.roomChanged and l.roomOrg and l.roomOrg != l.room:
            parts.append(texte.stunde_raum_statt(l.roomOrg))
        if l.info:
            parts.append(l.info)
        detail = " · ".join(parts)
        tag_col = "${color2}" if l.cancelled else "${color5}" if l.exam else "${color3}"
        det_col = "${color3}" if l.changed and not l.cancelled and not past else mu
        short_tag = texte.STUNDE_MARKE_RAUM_KURZ if tag == texte.TAG_RAUMAENDERUNG else tag
        line2 = (f"${{goto 0}}{marker}${{goto {xt}}}{o.r(9)}{tm}{u.hhmm(l.end)}"
                 f"${{goto {xs}}}{det_col}{o.esc(u._cut(detail, o.chars + 4 - (len(short_tag) + 3 if short_tag else 0)))}"
                 + (f"${{alignr}}{tag_col}{o.esc(short_tag)}" if short_tag else "") + "${font}")
        o.add(line1 + "${color}")
        o.add(line2 + "${color}${voffset 3}")
        o.end_entries()
    return view


def cut(section: str, items: list, compact: bool):
    """Einträge eines Bereichs und wie viele weitere wegfallen: im Sammelwidget nach u.list_cut, sonst bis 12."""
    shown, more = u.list_cut(section, len(items)) if compact else (min(len(items), 12), 0)
    return items[:shown], more


def render_homework(o: Out, kid: Kid, today: dt.date, compact=False):
    items = u.homework_view(kid.data.homework, today)
    if not items:
        o.note(texte.LEER_HAUSUEBUNGEN)
    items, more = cut("homework", items, compact)
    for h in items:
        soon = not h.completed and h.dueDate <= u.to_untis(today + dt.timedelta(days=1))
        o.item("${color3}" if soon else "", u.day_label(h.dueDate, today), texte.hausuebung_erledigt(h.subject) if h.completed else h.subject,
               "", texte.hausuebung_text_mit_bemerkung(h.text, h.remark) if h.remark else h.text,
               left_col="${color3}" if soon else "${color1}", faded=h.completed)
    o.more(more)


def render_exams(o: Out, kid: Kid, today: dt.date, compact=False):
    items = u.exams_view(kid.data.exams, today)
    if not items:
        o.note(texte.LEER_TESTS)
    items, more = cut("exams", items, compact)
    for e in items:
        soon = e.date <= u.to_untis(today + dt.timedelta(days=3))
        right = u.hhmm(e.start) if e.start else ""
        o.item("${color5}" if soon else "", u.day_label(e.date, today), f"{e.subject}", right,
               " · ".join(x for x in (e.kind, e.text or e.name, e.rooms) if x),
               left_col="${color5}" if soon else "${color1}")
    o.more(more)


def render_classreg(o: Out, kid: Kid, today: dt.date, compact=False):
    """Klassenbucheinträge der letzten 30 Tage."""
    if kid.data.errors.get("classreg") == u.CLASSREG_NOT_OFFERED:
        o.note(u.CLASSREG_NOT_OFFERED)   # kein Fehler, und „keine Einträge“ wüssten wir nicht
        return
    items = u.classreg_view(kid.data.classreg, today)
    if not items:
        o.note(texte.LEER_KLASSENBUCH)
    items, more = cut("classreg", items, compact)
    for c in items:
        o.item("", u.day_label(c.date, today), c.title or texte.KLASSENBUCH_EINTRAG_STANDARD, c.subject, c.text)
    o.more(more)


def render_absences(o: Out, kid: Kid, today: dt.date, compact=False):
    """Abwesenheiten und Verspätungen der letzten 30 Tage; nicht entschuldigte in Rot."""
    items = u.classreg_view(kid.data.classreg, today, entries=False)
    if not items:
        o.note(texte.LEER_ABWESENHEITEN)
    items, more = cut("absences", items, compact)
    for c in items:
        col = "${color2}" if c.excused is False else "${color1}"
        time_txt = texte.von_bis(u.hhmm(c.start), u.hhmm(c.end)) if c.start else ""
        art = texte.ABWESENHEIT_VERSPAETUNG if c.kind == "late" else texte.ABWESENHEIT_ABWESEND
        o.item(col if c.excused is False else "", u.day_label(c.date, today),
               texte.abwesenheit_mit_titel(art, c.title) if c.title and c.title != texte.ABWESENHEIT_VERSPAETUNG else art,
               c.status, " · ".join(x for x in (time_txt, c.text) if x), right_col=col)
    o.more(more)


def render_messages(o: Out, messages: List[u.Message], today: dt.date, compact=False, error=""):
    """Nachrichten des Tages (★) und Mitteilungen (✉); Nachrichten und Ungelesenes mit Balken in Blau (color4).
    error (Fehler beim Laden): ohne Zeilen statt des Leertexts, sonst über der Liste."""
    items = u.messages_view(messages, today)
    for line in error.splitlines():
        o.note(line, "${color2}")
    if not items and not error:
        o.note(texte.LEER_MITTEILUNGEN)
    items, more = cut("messages", items, compact)
    for m in items:
        news = m.kind == "news"
        col = "${color4}" if news or m.unread else ""
        o.item(col, u.day_label(m.date, today), m.subject or (texte.MITTEILUNG_NACHRICHT_DES_TAGES if news else texte.MITTEILUNG_STANDARD),
               m.sender, m.preview, left_col=col or "${color1}", icon=ICONS.get(m.kind, "✉"),
               icon_col=col or "${color1}")
    o.more(more)


def messages_error(accounts: List[Account], states: dict, multi: bool) -> str:
    """Fehler beim Laden der Mitteilungen (gilt je Zugang); Zugänge mit allgemeinem Fehler zählen nicht."""
    bad = [a for a in accounts if not states[a.id].error and states[a.id].messagesError][:2]
    return "\n".join(texte.fehler_mitteilungen_zeile_konto(a.user, states[a.id].messagesError) if multi
                     else texte.fehler_mitteilungen_zeile(states[a.id].messagesError) for a in bad)


SECTION_RENDER = {"homework": render_homework, "exams": render_exams, "classreg": render_classreg,
                  "absences": render_absences}


def render_overview(o: Out, items: List[u.OverviewItem], today: dt.date):
    if not items:
        o.note(texte.LEER_UEBERSICHT)
    colors = {"news": "${color4}", "message": "${color4}", "cancel": "${color2}", "change": "${color3}",
              "exam": "${color5}", "homework": "${color3}", "absence": "${color2}", "entry": "${color1}"}
    for it in items:
        col = colors.get(it.kind, "${color1}")
        title = f"{ICONS.get(it.kind, '•')} {it.title}"
        o.item(col, u._cut(it.child, 7), title, "", it.detail, left_col=col)


def mit_hinweis(satz: str, hinweis: str) -> str:
    """Hauptsatz und Bedienhinweis der Plattform mit einem Leerzeichen; ein leerer Hinweis fällt weg."""
    return f"{satz} {hinweis}" if hinweis else satz


def tag_datum(today: dt.date) -> str:
    """Kopfzeile rechts: „Mo, 07.12.“"""
    return texte.kopf_wochentag_datum(u.DAY_SHORT[today.weekday()], f"{today:%d.%m.}")


def theme_for(cfg: Config, kids: List[Kid], now: dt.datetime) -> feste.ThemeState:
    bdays = [(k.name, cfg.birthdays.get(k.key, "")) for k in kids]
    return feste.theme_for(now, cfg.theme_settings(), bdays)


ALL_TOGETHER = ("overview", "messages")   # zeigen alle gewählten Kinder bzw. Zugänge zugleich, ohne Wechsel


def render(cfg: Config, states: dict, widget: str, child_spec: str, now: dt.datetime, font="DejaVu Sans",
           width=320, rotate=20, loading=False, dark=True, height=0, tabs=None) -> str:
    """Conky-Text eines Widgets. tabs: Bereiche des Sammel-Widgets (leer = alle)."""
    today = now.date()
    sel = select_kids(all_kids(cfg, states), child_spec) if cfg.complete else []
    if widget not in ALL_TOGETHER and len(sel) > 1:   # wechselnde Anzeige: Design des gerade gezeigten Kindes
        sel = [sel[int(time.time() // max(5, rotate)) % len(sel)]]
    o = Out(font, width, theme_for(cfg, sel, now), dark or cfg.theme in feste.ALWAYS_DARK, max(0, height - WINDOW_EXTRA_H) if height else 0)
    titles = {"homework": texte.BEREICH_HAUSUEBUNGEN, "exams": texte.BEREICH_TESTS,
              "classreg": texte.BEREICH_KLASSENBUCH, "absences": texte.BEREICH_ABWESENHEITEN,
              "messages": texte.BEREICH_MITTEILUNGEN, "overview": texte.BEREICH_UEBERSICHT,
              "all": texte.BEREICH_UEBERSICHT, "timetable": texte.BEREICH_STUNDENPLAN}
    is_all = (child_spec or "").strip().lower() in ("", "alle", "all", "*")
    if not cfg.complete:
        o.header(titles[widget], "")
        o.note(mit_hinweis(texte.LEER_NICHT_EINGERICHTET, texte.HINWEIS_NICHT_EINGERICHTET))
        return o.text()
    kids = select_kids(all_kids(cfg, states), child_spec)
    acc_errors = [texte.fehler_konto_zeile(a.user, states[a.id].error) for a in cfg.accounts if states[a.id].error]

    if widget == "overview":
        msgs = [m for a in cfg.accounts for m in states[a.id].messages] if is_all else \
               [m for k in kids for m in states[k.acc.id].messages]
        items = u.overview([k.data for k in kids], list({(m.kind, m.id): m for m in msgs}.values()), now)
        names = ", ".join(u.first_name(k.name) for k in kids) if 0 < len(kids) <= 3 else ""
        o.header(texte.BEREICH_UEBERSICHT, tag_datum(today), names)
        render_overview(o, items, today)
    elif widget == "messages":
        # Mitteilungen gehören zum Zugang: alle gezeigten Zugänge zusammen, ohne Wechsel
        accs = cfg.accounts if is_all else list({k.acc.id: k.acc for k in kids}.values())
        o.header(texte.BEREICH_MITTEILUNGEN, tag_datum(today),
                 "" if is_all else ", ".join(u.first_name(k.name) for k in kids[:3]))
        msgs = [m for a in accs for m in states[a.id].messages]
        msg_error = messages_error(accs, states, len(cfg.accounts) > 1)
        if not accs or not (msgs or msg_error or any(states[a.id].children for a in accs)):
            o.note(mit_hinweis(texte.LEER_KEIN_KIND, texte.HINWEIS_KIND)
                   if not accs and any(s.children for s in states.values())
                   else mit_hinweis(texte.LEER_KEINE_DATEN, texte.HINWEIS_ZUM_LADEN))
        else:
            render_messages(o, msgs, today, error=msg_error)
    else:
        if not kids:
            o.header(titles[widget], "")
            o.note(mit_hinweis(texte.LEER_KEIN_KIND, texte.HINWEIS_KIND)
                   if states and any(s.children for s in states.values())
                   else mit_hinweis(texte.LEER_KEINE_DATEN, texte.HINWEIS_ZUM_LADEN))
        else:
            idx = int(time.time() // max(5, rotate)) % len(kids) if len(kids) > 1 else 0
            kid = kids[idx]
            pos = "  " + texte.kopf_kind_nummer(idx + 1, len(kids)) if len(kids) > 1 else ""
            sub = kid.name + pos
            if widget == "timetable":
                view = u.pick_day(kid.data.lessons, now)
                o.header(view.title if view else texte.BEREICH_STUNDENPLAN, view.date_text if view else "", sub)
                render_timetable(o, cfg, kid, now)
            elif widget == "all":
                o.header(u.first_name(kid.name) + pos, tag_datum(today))
                for s in shown_tabs(tabs):   # gewählte Bereiche untereinander: Stundenplan ganz, sonst u.list_cut
                    if s == "timetable":
                        view = u.pick_day(kid.data.lessons, now)
                        o.section(texte.sammel_stundenplan_titel(view.title, view.date_text) if view
                                  else texte.BEREICH_STUNDENPLAN)
                        render_timetable(o, cfg, kid, now, compact=True)
                    elif s == "messages":   # Mitteilungen des Zugangs des gezeigten Kindes
                        o.section(u.SECTION_TITLES[s])
                        render_messages(o, states[kid.acc.id].messages, today, compact=True)
                    else:
                        o.section(u.SECTION_TITLES[s])
                        SECTION_RENDER[s](o, kid, today, compact=True)
            else:
                o.header(titles[widget], tag_datum(today), sub)
                SECTION_RENDER[widget](o, kid, today)
            for s in shown_tabs(tabs) if widget == "all" else [widget]:
                e = states[kid.acc.id].messagesError if s == "messages" else kid.data.errors.get(s)
                if e and e != u.CLASSREG_NOT_OFFERED:   # steht schon als Hinweis im Bereich
                    o.note(texte.fehler_bereich_zeile(u.SECTION_TITLES[s], e), "${color2}")
    for e in acc_errors[:2]:
        o.note(e, "${color2}")
    fetched = [states[a.id].fetchedAt for a in cfg.accounts if states[a.id].fetchedAt]
    status = texte.STATUS_AKTUALISIERE if loading else ""
    if not status and fetched:
        f = dt.datetime.fromtimestamp(min(fetched))
        status = texte.status_stand(f.strftime("%H:%M" if f.date() == dt.date.today() else "%d.%m. %H:%M"))
    if status:
        o.add(f"${{alignr}}{o.r(8)}${{color1}}{o.esc(status)}${{font}}${{color}}")
    o.add(" ")   # Luft unten, sonst schneidet Conky die letzte Zeile an
    return o.text()


# =========================================================================== Ausgabe (Terminal)
def render_plain(cfg: Config, states: dict, widget: str, child_spec: str, now: dt.datetime, tabs=None) -> str:
    """Einfache Textfassung – nutzt die Conky-Ausgabe und entfernt die Formatierung."""
    import re
    kids = select_kids(all_kids(cfg, states), child_spec)
    if widget not in ALL_TOGETHER and len(kids) > 1:   # im Terminal alle Kinder nacheinander statt im Wechsel
        return "\n\n".join(render_plain(cfg, states, widget, k.key, now, tabs) for k in kids)
    txt = render(cfg, states, widget, child_spec, now, rotate=10 ** 9, tabs=tabs)
    txt = re.sub(r"\$\{image [^}]*\}", "", txt)
    txt = re.sub(r"\$\{goto 74\}", "   ", txt)
    txt = re.sub(r"\$\{alignr\}", "   ", txt)
    txt = re.sub(r"\$\{hr 1\}", "─" * 40, txt)
    txt = re.sub(r"\$\{[^}]*\}", "", txt).replace("$$", "$").replace("▍", "▌")
    return "\n".join(ln.rstrip() for ln in txt.splitlines() if ln.strip())


# =========================================================================== Befehle
# Dialog nach CLI-Brauch: in eckigen Klammern steht, was Enter übernimmt; Pflichtfelder fragen nach.
def _ask(prompt: str, default: str = "", required: bool = False) -> str:
    while True:
        v = input(f"{prompt}{f' [{default}]' if default else ''}: ").strip()
        if v or default or not required:
            return v or default


def _yes(prompt: str, default: bool) -> bool:
    v = input(f"{prompt} [{texte.SETUP_JA_NEIN_STANDARD_JA if default else texte.SETUP_JA_NEIN_STANDARD_NEIN}]: ").strip().lower()
    return v.startswith("j") if v else default


def _looks_like_address(text: str) -> bool:
    return "://" in text or "webuntis." in text.lower()


def _pick_school(acc: Account) -> bool:
    """Schule suchen oder Adresse übernehmen. False: Enter beim Ändern – alles bleibt."""
    while True:
        q = _ask(texte.SETUP_FRAGE_SCHULE, acc.school, required=True)
        if acc.complete and q == acc.school:
            return False
        if _looks_like_address(q):
            server = u.normalize_server(q)
            if server and not u.url_allowed(server):
                print(f"  {u.HTTPS_ONLY}")
                continue
            acc.server = server.replace("https://", "")
            acc.school = u.school_from_url(q) or _ask(texte.SETUP_FRAGE_LOGINNAME, required=True)
            return True
        try:
            schools = u.search_schools(q)
        except u.UntisError as e:
            print(f"  {e}")
            continue
        if not schools:
            print("  " + texte.SCHULE_KEINE_GEFUNDEN)
            continue
        for i, s in enumerate(schools[:20], 1):
            print("  " + texte.setup_schule_zeile(f"{i:2}", s.get("displayName", ""), s.get("address", "")))
        if len(schools) > 20:
            print("      " + texte.schulen_weitere(len(schools) - 20))
        print("   " + texte.SETUP_NICHT_DABEI)
        pick = _ask(texte.SETUP_FRAGE_NUMMER, "1")
        if pick.isdigit() and 1 <= int(pick) <= min(len(schools), 20):
            s = schools[int(pick) - 1]
            acc.server = (u.normalize_server(s.get("serverUrl") or "") or s.get("server", "")).replace("https://", "")
            acc.school = s.get("loginName", "")
            print("  " + texte.setup_schule_gewaehlt(s.get("displayName", "")))
            return True


def _test_account(acc: Account, pw: str):
    print("\n" + texte.SETUP_TESTE_VERBINDUNG)
    with session_lock():   # nicht neben einem Abruf: sonst hat das Konto zwei Sitzungen (RFB-7)
        data = u.fetch_account(acc.server, acc.school, acc.user, pw, acc.className)
    for cd in data.children:
        err = ", ".join(texte.setup_bereichsfehler_eintrag(u.SECTION_TITLES[k], v) for k, v in cd.errors.items())
        print("  " + texte.test_haken(u.child_summary(cd)))
        if err:
            print("    " + texte.test_nicht_verfuegbar(err))
    if data.messagesError:
        print("  " + texte.test_mitteilungen_nicht_verfuegbar(data.messagesError))
    else:
        print("  " + texte.test_haken(u.messages_summary(len(data.messages))))
    if data.error:
        print("  " + texte.fehler_zeile(data.error))
    return data


def setup_account(acc: Account) -> bool:
    _pick_school(acc)
    while True:
        acc.user = _ask(texte.SETUP_FRAGE_BENUTZER, acc.user, required=True)
        try:
            old = load_password(acc) if acc.complete else ""
        except KeyringError as e:
            print(f"  {e}")
            return False
        while True:
            pw = getpass.getpass((texte.SETUP_FRAGE_PASSWORT_UNVERAENDERT if old else texte.PASSWORT) + ": ") or old
            if pw:
                break
        try:
            data = _test_account(acc, pw)
        except u.UntisError as e:
            print("  " + texte.fehler_mit_text(e))
            if _yes(texte.SETUP_NOCHMAL, True):
                continue
            if not _yes(texte.SETUP_TROTZDEM_SPEICHERN, False):
                return False
            data = None
        break
    # Klasse nur, wenn der Schülerplan gesperrt ist: dann zeigt das Widget den Klassenplan.
    if data is not None and any("timetable" in cd.errors for cd in data.children):
        print("\n" + texte.SETUP_PLAN_GESPERRT)
        k = _ask(texte.SETUP_FRAGE_KLASSE, acc.className or texte.SETUP_WERT_KEINE)
        acc.className = "" if k.lower() in (texte.SETUP_WERT_KEINE, "-") else k
        if acc.className:
            try:
                data = _test_account(acc, pw)
            except u.UntisError as e:
                print("  " + texte.fehler_mit_text(e))
    try:
        store_password(acc, pw)
    except KeyringError as e:
        print(f"  {e}\n  {texte.SETUP_NICHTS_GESPEICHERT}")
        return False
    print(texte.SETUP_PASSWORT_GESPEICHERT)
    if data is not None:
        save_state(acc, data)
    return True


def setup_design(cfg: Config):
    names = {"standard": texte.DESIGN_STANDARD, "saisonal": texte.DESIGN_SAISONAL, **feste.COLOR_THEMES}
    print("\n" + texte.SETUP_DESIGN_UEBERSCHRIFT)
    for i, key in enumerate(feste.DESIGNS, 1):
        print(f"  {i}) {names[key]}")
    cur = feste.DESIGNS.index(cfg.theme) + 1 if cfg.theme in feste.DESIGNS else 1
    pick = _ask(texte.SETUP_FRAGE_AUSWAHL, str(cur)).strip()
    cfg.theme = feste.DESIGNS[int(pick) - 1] if pick.isdigit() and 1 <= int(pick) <= len(feste.DESIGNS) else "standard"
    print("\n" + texte.SETUP_FEST_FRAGE)
    print("  " + texte.SETUP_FEST_KEINES)
    for i, f in enumerate(feste.FESTIVALS, 1):
        print(f"  {i}) {feste.FESTIVAL_NAMES[f]}")
    cur = str(feste.FESTIVALS.index(cfg.festival) + 1) if cfg.festival in feste.FESTIVALS else "0"
    pick = _ask(texte.SETUP_FRAGE_AUSWAHL, cur).strip()
    cfg.festival = feste.FESTIVALS[int(pick) - 1] if pick.isdigit() and 1 <= int(pick) <= len(feste.FESTIVALS) else ""
    if cfg.festival == "ramadan":
        print(texte.SETUP_RAMADAN_HINWEIS)
        v = _ask(texte.SETUP_FRAGE_VERSCHIEBUNG, str(cfg.islamicOffset))
        try:
            cfg.islamicOffset = max(-2, min(2, int(v.replace("−", "-"))))
        except ValueError:
            pass
    print("\n" + texte.SETUP_GEBURTSTAGE_UEBERSCHRIFT)
    for a in cfg.accounts:
        for cd in load_state(a).children:
            key = f"{a.id}:{cd.child.id}"
            name = cfg.aliases.get(key, cd.child.name)
            v = _ask(f"  {name}", cfg.birthdays.get(key, texte.SETUP_WERT_KEINER))
            if v.lower() in (texte.SETUP_WERT_KEINER, "-"):
                cfg.birthdays.pop(key, None)
            elif feste.parse_birthday(v):
                cfg.birthdays[key] = v
            else:
                print("    " + texte.SETUP_FORMAT_UNBEKANNT)


def cmd_setup(_args):
    try:
        check_keyring()
    except KeyringError as e:
        print(f"{e}\n{texte.SETUP_KEIN_SCHLUESSELBUND}", file=sys.stderr)
        return 1
    cfg = load_config()
    if not cfg.accounts:
        print(texte.SETUP_TITEL + "\n")
        acc = Account(id=secrets.token_hex(3))
        if setup_account(acc):
            cfg.accounts.append(acc)
            save_config(cfg)
            print("\n" + texte.SETUP_FERTIG_ERSTES)
        return 0
    while True:
        print("\n" + texte.SETUP_ZUGAENGE_UEBERSCHRIFT)
        for i, a in enumerate(cfg.accounts, 1):
            kids = ", ".join(c.child.name for c in load_state(a).children) or texte.ZUGANG_KEINE_DATEN
            print("  " + texte.setup_zugang_zeile(str(i), a.label, kids))
        print(f"\n  {texte.SETUP_MENUE_HINZUFUEGEN}   {texte.SETUP_MENUE_AENDERN}   {texte.SETUP_MENUE_ENTFERNEN}\n"
              f"  {texte.SETUP_MENUE_ANZEIGE}     {texte.SETUP_MENUE_KINDER}   {texte.SETUP_MENUE_DESIGN}\n"
              f"  {texte.SETUP_MENUE_FERTIG}")
        c = _ask(texte.SETUP_FRAGE_AUSWAHL, "q").lower()
        if c == "q":
            break
        if c == "n":
            acc = Account(id=secrets.token_hex(3))
            if setup_account(acc):
                cfg.accounts.append(acc)
        elif c in ("ä", "ae", "e") and cfg.accounts:
            n = _ask(texte.SETUP_FRAGE_ZUGANG_NUMMER, "1")
            if n.isdigit() and 1 <= int(n) <= len(cfg.accounts):
                acc = cfg.accounts[int(n) - 1]
                if c == "e":
                    if _yes(texte.setup_zugang_entfernen_frage(acc.label), False):
                        try:
                            remove_account(cfg, acc)
                        except KeyringError as e:   # das Passwort bleibt, also bleibt der Zugang (RFB-13)
                            print("  " + texte.passwort_nicht_entfernt(e))
                else:
                    # auf einer Kopie: ohne gespeichertes Passwort bleibt der Zugang, wie er war (SI-2)
                    changed = dataclasses.replace(acc)
                    if setup_account(changed):
                        cfg.accounts[int(n) - 1] = changed
                        if changed.secret_key != acc.secret_key:   # anderer Benutzer oder Schule: altes Passwort weg
                            try:
                                delete_password(acc)
                            except KeyringError as e:
                                print("  " + texte.passwort_altes_nicht_entfernt(e))
        elif c == "a":
            cfg.shortNames = _yes(texte.SETUP_FRAGE_KUERZEL, cfg.shortNames)
            cfg.showTeacher = _yes(texte.SETUP_FRAGE_LEHRKRAFT, cfg.showTeacher)
            mins = _ask(texte.SETUP_FRAGE_MINUTEN, str(cfg.refreshMinutes))
            cfg.refreshMinutes = max(5, int(mins)) if mins.isdigit() else 30
        elif c == "d":
            setup_design(cfg)
        elif c == "k":
            for a in cfg.accounts:
                for cd in load_state(a).children:
                    key = f"{a.id}:{cd.child.id}"
                    v = _ask(texte.setup_frage_anzeigename(cd.child.name), cfg.aliases.get(key, cd.child.name))
                    if v and v != cd.child.name:
                        cfg.aliases[key] = v
                    else:
                        cfg.aliases.pop(key, None)
        save_config(cfg)
    save_config(cfg)
    print(texte.setup_einstellungen_datei(CONFIG_FILE))
    return 0


def _states(cfg: Config, refresh_stale: bool):
    if refresh_stale and cfg.complete and any(account_needs_refresh(cfg, a) for a in cfg.accounts if a.complete):
        refresh_all(cfg, only_stale=True)
    return {a.id: load_state(a) for a in cfg.accounts}


def now() -> dt.datetime:
    fake = os.environ.get("STUNDENPLAN_NOW")   # für Tests, z. B. "2026-11-30 10:40"
    return dt.datetime.strptime(fake, "%Y-%m-%d %H:%M") if fake else dt.datetime.now()


def cmd_kinder(_args):
    cfg = load_config()
    states = _states(cfg, True)
    kids = all_kids(cfg, states)
    if not kids:
        print(texte.CLI_KEINE_KINDER)
        return 1
    for k in kids:
        print("  " + texte.cli_kind_zeile(f"{k.name:<24}", f"{k.data.child.className or '?':<6}",
                                         f"{k.data.child.id:<8}", k.acc.label))
    print("\n" + texte.CLI_KIND_HINWEIS)
    return 0


def cmd_show(args):
    cfg = load_config()
    print(render_plain(cfg, _states(cfg, True), WIDGETS[args.widget], args.kind, now(), args.bereiche))
    return 0


def cmd_refresh(args):
    cfg = load_config()
    if not cfg.complete:
        print(texte.CLI_NICHT_EINGERICHTET, file=sys.stderr)
        return 1
    refresh_all(cfg, force=True)
    redraw_widgets()
    bad = 0
    for a in cfg.accounts:
        s = load_state(a)
        if not args.quiet:
            print(texte.cli_refresh_zeile(a.label, s.error or texte.CLI_OK))
        bad += bool(s.error)
    return 1 if bad else 0


def cmd_conky(args, layout=True):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    cfg = load_config()
    kind = args.kind if args.kind is not None else next((w.kind for w in cfg.widgets or [] if w.name == args.name),
                                                        "alle")
    states = {a.id: load_state(a) for a in cfg.accounts}
    loading = _lock_active()
    if cfg.complete and not loading and any(account_needs_refresh(cfg, a) for a in cfg.accounts if a.complete):
        # im Hintergrund laden, damit Conky nicht hängt
        try:
            subprocess.Popen([sys.executable, os.path.abspath(__file__), "refresh", "--quiet", "--stale"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            loading = True
        except OSError:
            pass
    text = render(cfg, states, WIDGETS[args.widget], kind, now(), args.font, args.width, args.rotate, loading,
                  dark=not args.hell, height=args.height, tabs=args.bereiche)
    if args.datei:
        write_output(Path(args.datei), text)
    else:
        print(text, flush=True)
    if args.name and not args.height and cfg.layout != "frei":
        try:
            learn_height(args.name, text_height(text.split("\n")) + WINDOW_EXTRA_H)
        except OSError:
            pass
    if layout and cfg.layout == "frei" and cfg.theme == "saisonal":
        try:   # neue Jahreszeit: Hintergrund und Akzent stehen in der Conky-Datei (sonst über apply_layout)
            recolor_widget(cfg, args.name)
        except Exception:  # noqa: BLE001 – die Anzeige geht vor
            pass
    if layout and cfg.layout != "frei" and cfg.widgets:
        try:   # Inhalt kann höher oder niedriger geworden sein: Widgets nachrücken (nur bei Änderung)
            apply_layout(cfg, states, fresh=True)
        except Exception:  # noqa: BLE001 – die Anzeige geht vor
            pass
    return 0


# ----------------------------------------------------------------------------- Widgets verwalten
CONKY_TEMPLATE = """-- stundenplan-widget: {title}
-- Angelegt mit: stundenplan.py add-widget {widget} --position {pos} --name {name}
-- Welches Kind es zeigt, steht in config.json (SI-6): hier nur die Kennung des Widgets.
conky.config = {{
    disable_auto_reload = true,   -- Conky lädt die geänderte Datei sonst selbst neu und stürzt dabei ab und zu ab (xcb)
    alignment = '{pos}',
    gap_x = {gx},
    gap_y = {gy},
    minimum_width = {width},
    maximum_width = {width},
    minimum_height = {minh},
    own_window = true,
    own_window_type = 'dock',     -- „Desktop anzeigen“ (Super+D) minimiert nur normale Fenster
    own_window_class = 'Conky',
    own_window_title = '{window_title}',
    own_window_hints = 'undecorated,below,sticky,skip_taskbar,skip_pager',
    own_window_argb_visual = true,
    own_window_argb_value = 220,
    own_window_colour = '{bg}',
    -- Wayland (KDE Plasma, Sway, Hyprland): out_to_wayland = true, out_to_x = false,
    border_inner_margin = 14,
    double_buffer = true,
    draw_shades = false,
    use_xft = true,
    override_utf8_locale = true,
    font = '{font}:size=10',
    update_interval = 2,          -- zeigt nur den fertigen Inhalt; gerechnet wird im Hintergrund
    text_buffer_size = 32768,     -- catp schneidet ab, was nicht in beide Puffer passt (execpi tat das nicht)
    max_user_text = 65536,
    default_color = '{fg}',
    color1 = '{muted}',   -- gedämpft
    color2 = '{red}',     -- Entfall, unentschuldigt
    color3 = '{orange}',  -- Änderung, bald fällig
    color4 = '{blue}',    -- laufende Stunde, Überschriften
    color5 = '{purple}',  -- Tests
    color6 = '{faded}',   -- vergangen, erledigt
}}
conky.text = [[
${{texeci 60 python3 '{script}' conky -w {widget} --rotate {rotate} --font '{font}' --width {width}{hell}{height}{tabs} --name {name} --datei {out_q}}}${{catp {out}}}
]]
"""
THEMES = {THEME_DUNKEL: dict(bg="20242E", fg="EAEDF3", muted="969FB2", red="FF6E6E", orange="FFB250", blue="5CA0FF",
                         purple="BE8CFF", faded="5E6575"),
          THEME_HELL: dict(bg="FCFCFE", fg="1C212D", muted="697182", red="CD2D23", orange="D66E00", blue="1A73E8",
                       purple="8246D2", faded="B9BEC8")}


def widgets_dir() -> Path:
    return DATA_DIR / "widgets"


def output_file(name: str) -> Path:
    """Fertiger Inhalt eines Widgets: das Skript schreibt ihn, Conky liest ihn alle 2 s (catp). So zeigt ein Widget
    neuen Inhalt ohne Neustart und ohne leeres Fenster."""
    return CACHE_DIR / "anzeige" / f"{name}.txt"


def _write_whole(path: Path, text: str):
    """In einem Zug (umbenennen): ein startendes Conky liest nie eine leere oder halbe Datei. 0600 (SI-6)."""
    write_private(path, text)


def write_output(path: Path, text: str):
    """Ganz oder gar nicht: Conky liest nie eine halb geschriebene Datei."""
    write_private(path, text)


def legacy_widget_file() -> Path:
    """Einzelnes Widget aus install.sh bis 2.0.0-beta; wird beim Übernehmen zu einem normalen Widget."""
    return DATA_DIR / "stundenplan.conkyrc"


def _autostart_file(name: str) -> Path:
    return AUTOSTART_DIR / f"stundenplan-widget-{name}.desktop"


POSITIONS = {"top_right": texte.POSITION_OBEN_RECHTS, "top_left": texte.POSITION_OBEN_LINKS,
             "top_middle": texte.POSITION_OBEN_MITTE, "bottom_right": texte.POSITION_UNTEN_RECHTS,
             "bottom_left": texte.POSITION_UNTEN_LINKS, "bottom_middle": texte.POSITION_UNTEN_MITTE,
             "middle_right": texte.POSITION_MITTE_RECHTS, "middle_left": texte.POSITION_MITTE_LINKS,
             "middle_middle": texte.POSITION_MITTE}
RAND, SLOT_GAP = 24, 24   # sichtbarer Abstand der Widgets zum Rand und zueinander (wie unter Windows und auf dem Mac)
CONKY_VERSATZ = 16        # Conky setzt das Fenster so weit außerhalb des gap_x/gap_y (Außenrand): gemessen 15 bis 16 px
EDGE_GAP = RAND + CONKY_VERSATZ   # gap_x und gap_y zum Rand, damit der sichtbare Abstand RAND beträgt
EDGE_TOP = 70                     # gap_y oben, wenn die Höhe der Leiste unbekannt ist (siehe top_edge)
MAX_PANEL = 150                   # höher ist keine Leiste: dann passt die Arbeitsfläche nicht zum Bildschirm
WINDOW_EXTRA_W, WINDOW_EXTRA_H = 32, 34      # Conky-Fenster minus Inhalt (Rand 2 × 14, Rahmen); gemessen
LAYOUTS = {"frei": texte.ANORDNUNG_FREI, "zeile": texte.ANORDNUNG_ZEILE,
           "spalte": texte.ANORDNUNG_SPALTE, "block": texte.ANORDNUNG_BLOCK}
SIDES = {SIDE_RECHTS: texte.SEITE_RECHTS, SIDE_LINKS: texte.SEITE_LINKS, SIDE_MITTE: texte.SEITE_MITTE}


def _side(position: str) -> str:
    return position.rsplit("_", 1)[-1]   # right, left oder middle


def _slots(w: Widget) -> range:
    """Waagrechter Bereich, den ein Widget auf seiner Seite belegt (gap_x bis gap_x + Breite)."""
    return range(w.gapX, w.gapX + w.width + WINDOW_EXTRA_W + SLOT_GAP)


def free_gap_x(widgets: List[Widget], position: str, width: int, ignore: Optional[Widget] = None) -> int:
    """Erster freier Platz auf der Seite von position. Widgets einer Seite stehen nebeneinander, nie übereinander:
    ihre Höhe hängt vom Inhalt ab und ist vorher nicht bekannt."""
    taken = [_slots(w) for w in widgets if w is not ignore and _side(w.position) == _side(position)]
    x = 0 if _side(position) == "middle" else EDGE_GAP
    span = width + WINDOW_EXTRA_W + SLOT_GAP
    while any(x < r.stop and r.start < x + span for r in taken):
        x = max(r.stop for r in taken if x < r.stop and r.start < x + span)
    return x


def default_gap_y(position: str) -> int:
    return top_edge() if position.startswith("top") else (EDGE_GAP if position.startswith("bottom") else 0)


def move_to_free_place(widgets: List[Widget], w: Widget):
    w.gapX = free_gap_x(widgets, w.position, w.width, ignore=w)
    w.gapY = default_gap_y(w.position)


def place(widgets: List[Widget], w: Widget):
    """w auf einen freien Platz seiner Seite setzen, falls es ein früheres Widget überdeckt."""
    earlier = widgets[:next(i for i, o in enumerate(widgets) if o is w)]
    if any(_side(o.position) == _side(w.position) and w.gapX < _slots(o).stop and o.gapX < _slots(w).stop
           for o in earlier):
        move_to_free_place(earlier, w)


def widget_height(cfg: Config, states: dict, w: Widget, now: dt.datetime) -> int:
    """Fensterhöhe in px: fest, oder aus dem Inhalt berechnet – bei wechselnden Kindern die größte."""
    if w.height:
        return w.height
    widget = WIDGETS.get(w.widget, "overview")
    specs = [w.kind]
    if widget not in ALL_TOGETHER and cfg.complete:
        kids = select_kids(all_kids(cfg, states), w.kind)
        if len(kids) > 1:
            specs = [k.key for k in kids]
    return max(text_height(render(cfg, states, widget, spec, now, w.font, w.width, rotate=10 ** 9,
                                  dark=w.theme != THEME_HELL, tabs=w.tabs).split("\n")) for spec in specs) + WINDOW_EXTRA_H \
        + height_corrections().get(w.name, 0)


HEIGHTS_FILE_NAME = "hoehen.json"   # im Zwischenspeicher: je Widget Korrektur und zuletzt geschätzte Höhe


def height_corrections() -> dict:
    try:
        d = json.loads((CACHE_DIR / HEIGHTS_FILE_NAME).read_text("utf-8"))
        return {k: int(v.get("korrektur", 0)) for k, v in d.items() if isinstance(v, dict)}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def measure_window(name: str) -> int:
    """Höhe des Conky-Fensters „Stundenplan NAME“ in px (xwininfo; auch unter XWayland), 0 wenn unbekannt."""
    import re
    if not shutil.which("xwininfo") or not os.environ.get("DISPLAY"):
        return 0
    try:
        out = subprocess.run(["xwininfo", "-name", WINDOW_TITLE.format(name)], capture_output=True, text=True,
                             timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return 0
    m = re.search(r"Height: (\d+)", out)
    return int(m.group(1)) if m else 0


def learn_height(name: str, printed_height: int):
    """Schätzung mit dem echten Fenster vergleichen. Das Fenster zeigt noch die vorige Ausgabe, darum wird deren
    Schätzung gemerkt. Die Korrektur wächst nur (höchstens 60 px) – sonst sprängen wechselnde Kinder hin und her."""
    f = CACHE_DIR / HEIGHTS_FILE_NAME
    measured = measure_window(name)   # vor der Sperre: xwininfo kann dauern
    with open_lock(CACHE_DIR / "hoehen.lock") as lock:   # lesen, ändern, schreiben: ein Widget nach dem anderen (RFB-11)
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            d = json.loads(f.read_text("utf-8"))
            d = d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            d = {}
        e = d.get(name) if isinstance(d.get(name), dict) else {}
        before = int(e.get("geschaetzt", 0))
        if measured > 40 and before:   # 16 × 16: gerade gestartet, noch nichts gezeichnet
            e["korrektur"] = max(int(e.get("korrektur", 0)), min(60, measured - before))
        e["geschaetzt"] = printed_height
        d[name] = e
        write_private(f, json.dumps(d))


def primary_monitor() -> Optional[tuple]:
    """(Breite, Höhe, x, y) des Hauptbildschirms (an ihm richtet Conky die Widgets aus), None wenn unbekannt."""
    import re
    if not shutil.which("xrandr") or not os.environ.get("DISPLAY"):
        return None
    try:
        out = subprocess.run(["xrandr", "--listmonitors"], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    mons = re.findall(r"^\s*\d+: \+(\*?)\S+ (\d+)/\d+x(\d+)/\d+\+(-?\d+)\+(-?\d+)", out, re.M)
    mon = next((m for m in mons if m[0]), mons[0] if mons else None)
    return tuple(int(v) for v in mon[1:]) if mon else None


def screen_size() -> Optional[tuple]:
    """Breite und Höhe des Hauptbildschirms, None wenn unbekannt."""
    mon = primary_monitor()
    return mon[:2] if mon else None


def panel_height(workarea: str, monitor_y: int) -> Optional[int]:
    """Höhe der Leiste oben aus _NET_WORKAREA (Ausgabe von xprop: x, y, Breite, Höhe der ersten Arbeitsfläche) und
    der oberen Kante des Hauptbildschirms. None, wenn der Wert fehlt oder nicht zu einer Leiste passt, 0 ohne Leiste."""
    import re
    nums = [int(n) for n in re.findall(r"-?\d+", workarea.partition("=")[2])]
    if len(nums) < 4:
        return None
    inset = nums[1] - monitor_y
    return inset if 0 <= inset <= MAX_PANEL else None


def top_edge() -> int:
    """gap_y oben. Conky rechnet es vom Bildschirm, nicht von der Arbeitsfläche (die Leiste des Desktops würde
    überdeckt; gemessen mit Conky 1.22): Leistenhöhe + EDGE_GAP, sichtbar 24 px unter der Leiste. Ist die Höhe nicht zu
    ermitteln oder meldet der Desktop keine Leiste (Wayland-Compositor ohne Angaben an XWayland), bleibt es bei EDGE_TOP."""
    mon = primary_monitor()
    if mon and shutil.which("xprop"):
        try:
            out = subprocess.run(["xprop", "-root", "_NET_WORKAREA"], capture_output=True, text=True,
                                 timeout=3).stdout
        except (OSError, subprocess.SubprocessError):
            out = ""
        inset = panel_height(out, mon[3])
        if inset:
            return inset + EDGE_GAP
    return EDGE_TOP


def arrange(cfg: Config, heights: dict, screen: Optional[tuple] = None, top: Optional[int] = None):
    """Position aller Widgets nach cfg.layout. Conky rechnet je Ecke vom Rand aus; bei „mitte“ von der
    Bildschirmmitte, dabei schiebt ein positives gap_x nach links. Passt eine Zeile oder ein Block nicht in die Breite
    oder eine Spalte nicht in die Höhe des Bildschirms, bricht sie um – sonst schöbe Conky die Fenster übereinander.
    top: Abstand zur oberen Bildschirmkante (Leiste + Rand, siehe top_edge), sonst EDGE_TOP."""
    ws = cfg.widgets or []
    if cfg.layout == "frei" or not ws:
        return
    top = EDGE_TOP if top is None else top
    side = cfg.layoutSide if cfg.layoutSide in SIDES else SIDE_RECHTS
    corner = {SIDE_RECHTS: "top_right", SIDE_LINKS: "top_left", SIDE_MITTE: "top_middle"}[side]
    sw, sh = screen or (0, 0)
    outer = [w.width + WINDOW_EXTRA_W for w in ws]
    hs = [heights[w.name] for w in ws]
    cells = []   # (x, y): Abstand der Zelle vom Rand, an dem angeordnet wird, und von oben
    if cfg.layout == "spalte":
        x = y = col_w = 0
        for i in range(len(ws)):
            if y and sh and top + y + hs[i] > sh - EDGE_GAP:
                x, y, col_w = x + col_w + SLOT_GAP, 0, 0
            cells.append((x, y))
            y += hs[i] + SLOT_GAP
            col_w = max(col_w, outer[i])
    else:
        cols = len(ws) if cfg.layout == "zeile" else max(1, cfg.layoutColumns)
        if sw:   # Zeile und Block: höchstens so viele Spalten, wie in die Breite passen
            cols = max(1, min(cols, (sw - 2 * EDGE_GAP + SLOT_GAP) // (max(outer) + SLOT_GAP)))
        col_w = [max(outer[i] for i in range(c, len(ws), cols)) for c in range(min(cols, len(ws)))]
        row_h = [max(hs[r:r + cols]) for r in range(0, len(ws), cols)]
        for i in range(len(ws)):
            r, c = divmod(i, cols)
            cells.append((sum(col_w[:c]) + SLOT_GAP * c, sum(row_h[:r]) + SLOT_GAP * r))
    total_w = max(x + outer[i] for i, (x, _) in enumerate(cells))
    for i, w in enumerate(ws):
        x, y = cells[i]
        w.gapX = -(-total_w // 2 + x + outer[i] // 2) if side == SIDE_MITTE else EDGE_GAP + x
        w.gapY = top + y
        w.position = corner


def apply_layout(cfg: Config, states: Optional[dict] = None, now_: Optional[dt.datetime] = None,
                 fresh: bool = False) -> int:
    """Widgets nach der Anordnung setzen; geänderte Dateien schreiben, laufende Widgets neu laden.
    Gibt die Zahl der geänderten Widgets zurück. Ein Prozess zur Zeit (Sperre), mehrere Conkys rufen es auf.
    fresh: die Einstellungen unter der Sperre neu laden (ein Conky-Lauf hat seine beim Start gelesen)."""
    changed = _arrange_files(cfg, states, now_, fresh)
    restart_widgets(changed)
    return len(changed)


def _arrange_files(cfg: Config, states: Optional[dict] = None, now_: Optional[dt.datetime] = None,
                   fresh: bool = False) -> List[Path]:
    """Wie apply_layout, ohne Neustart: gibt die geänderten Dateien zurück."""
    if cfg.layout == "frei" or not cfg.widgets:
        return []
    with open_lock(CACHE_DIR / "layout.lock") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return []
        work = cfg
        if fresh:   # Änderungen aus dem Fenster seit dem Start dieses Laufs nicht überschreiben (RFB-11)
            now_cfg = load_config()
            if now_cfg.widgets is not None:
                work = now_cfg
        if not work.widgets or work.layout == "frei":
            return []
        if states is None or work is not cfg:
            states = {a.id: (states or {}).get(a.id) or load_state(a) for a in work.accounts}
        t = now_ or now()
        arrange(work, {w.name: widget_height(work, states, w, t) for w in work.widgets}, screen_size(), top_edge())
        changed = []
        for w in work.widgets:
            try:
                same = w.file.read_text("utf-8") == conky_text(w)
            except OSError:
                same = False
            if not same:
                write_widget(w)
                changed.append(w.file)
        if changed:
            save_config(work, reload=False)   # Positionen merken (für den Wechsel zurück zu „frei“)
        if work is not cfg:   # neue Plätze auch in den Einstellungen des Aufrufers
            mine = {w.name: w for w in cfg.widgets}
            for w in work.widgets:
                if w.name in mine:
                    mine[w.name].position, mine[w.name].gapX, mine[w.name].gapY = w.position, w.gapX, w.gapY
        return changed


def recolor_widget(cfg: Config, name: str):
    """Das eine Widget neu schreiben und starten, wenn seine Conky-Datei nicht mehr zu den Farben passt."""
    for w in cfg.widgets or []:
        if w.name == name and w.file.exists() and w.file.read_text("utf-8") != conky_text(w):
            write_widget(w)
            restart_widgets([w.file])


def widget_title(w: Widget) -> str:
    return {"stundenplan": texte.BEREICH_STUNDENPLAN, "hausuebungen": texte.BEREICH_HAUSUEBUNGEN,
            "tests": texte.BEREICH_TESTS, "klassenbuch": texte.BEREICH_KLASSENBUCH,
            "abwesenheiten": texte.BEREICH_ABWESENHEITEN, "mitteilungen": texte.BEREICH_MITTEILUNGEN,
            "sammel": texte.WIDGET_SAMMEL, "uebersicht": texte.BEREICH_UEBERSICHT}.get(w.widget, w.widget)


def conky_text(w: Widget) -> str:
    import shlex
    design = load_config().theme
    colors = dict(THEMES[THEME_DUNKEL] if design in feste.ALWAYS_DARK else THEMES.get(w.theme, THEMES[THEME_DUNKEL]))
    look = feste.season(now().date()) if design == "saisonal" else design
    if look in feste.VIVID:
        palette = feste.PALETTES[look][1 if w.theme == THEME_HELL else 0]
        colors.update(bg=palette.bg, blue=palette.accent)
    return CONKY_TEMPLATE.format(title=w.widget,
                                 widget=w.widget, pos=w.position, name=w.name,
                                 minh=max(0, w.height - WINDOW_EXTRA_W) if w.height else 0,
                                 height=f" --height {w.height}" if w.height else "",
                                 tabs=f" --bereiche {','.join(norm_tabs(w.tabs))}"
                                 if w.widget == "sammel" and norm_tabs(w.tabs) else "",
                                 gx=w.gapX, gy=w.gapY, width=w.width, font=w.font, rotate=w.rotate,
                                 script=os.path.abspath(__file__), hell=" --hell" if w.theme == THEME_HELL else "", window_title=WINDOW_TITLE.format(w.name),
                                 out=output_file(w.name), out_q=shlex.quote(str(output_file(w.name))), **colors)


def _conky_pids(files: List[Path]) -> List[int]:
    """Laufende Conky-Prozesse, die eine dieser Dateien zeigen (aus /proc, ohne pkill)."""
    wanted = {str(f) for f in files}
    pids = []
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            argv = (proc / "cmdline").read_bytes().decode("utf-8", "replace").split("\0")
        except OSError:
            continue
        if argv and os.path.basename(argv[0]) == "conky" and any(a in wanted for a in argv[1:]):
            pids.append(int(proc.name))
    return pids


def _signal(files: List[Path], sig) -> int:
    n = 0
    for pid in _conky_pids(files):
        try:
            os.kill(pid, sig)
            n += 1
        except OSError:
            pass
    return n


def all_widget_files() -> List[Path]:
    d = widgets_dir()
    return (sorted(d.glob("*.conkyrc")) if d.exists() else []) + [legacy_widget_file()]


SWAP_OVERLAP = 0.6   # s, die altes und neues Fenster gemeinsam stehen: das neue hat dann schon gezeichnet


def restart_widgets(files: List[Path], wait: bool = False, ensure: List[Path] = ()) -> int:
    """Laufende Widgets neu starten, damit sie Position und Farben zeigen – Conky liest sie nur beim Start (SIGUSR1
    baut das Fenster ebenso neu auf). Für neuen Inhalt reicht redraw_widgets. Nahtlos: erst steht das neue Fenster
    mit seinem Inhalt, dann geht das alte – alle zugleich und im Hintergrund, das Einstellungsfenster hängt nicht.
    Ohne grafische Sitzung bleiben die Widgets, wie sie sind. ensure: diese starten auch, wenn sie gerade nicht laufen.
    """
    if not can_start_conky():
        return 0
    running = [f for f in dict.fromkeys(files) if _conky_pids([f])]
    running += [f for f in dict.fromkeys(ensure) if f not in running and f.exists()]
    if running:
        t = threading.Thread(target=_swap, args=(running, CACHE_DIR / "tausch.lock"), name="widgets-tauschen")
        t.start()   # kein Daemon: ein Befehl endet erst, wenn getauscht ist
        if wait:
            t.join()
    return len(running)


def _swap(files: List[Path], lock_file: Path):
    import signal
    with open_lock(lock_file) as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)   # nacheinander: ein zweiter Tausch sieht das neue Fenster als das alte
        old = {f: set(_conky_pids([f])) for f in files}
        for f in files:
            launch_conky(f)
        for _ in range(40):   # bis zu 2 s, bis jedes neue Conky läuft
            if all(set(_conky_pids([f])) - old[f] for f in files):
                break
            time.sleep(0.05)
        time.sleep(SWAP_OVERLAP)
        for pids in old.values():
            for pid in pids:
                try:
                    os.kill(pid, signal.SIGTERM)
                except OSError:
                    pass


def render_widget_file(f: Path) -> bool:
    """Inhalt eines Widgets in seine Datei schreiben (ohne Anordnen). False bei einer Datei ohne catp – alt oder von
    Hand angepasst: die zeigt neuen Inhalt erst nach einem Neustart."""
    import re
    import shlex
    try:
        m = re.search(r"\$\{texeci \d+ python3 '[^']*' conky (.*?)\}\$\{catp ", f.read_text("utf-8", "replace"))
        if not m:
            return False
        p = argparse.ArgumentParser(add_help=False, exit_on_error=False)
        _widget_args(p, kind_default=None)
        _conky_args(p)
        cmd_conky(p.parse_args(shlex.split(m.group(1))), layout=False)
        return True
    except (OSError, ValueError, argparse.ArgumentError, SystemExit):
        return False


def _render_all() -> List[Path]:
    """Alle Widgets neu zeichnen; gibt die Dateien zurück, die dafür neu starten müssen (ohne catp)."""
    return [f for f in all_widget_files() if f.exists() and not render_widget_file(f)]


def redraw_widgets() -> int:
    """Neuen Inhalt (frische Daten, Namen, Design) zeigen, ohne Widgets neu zu starten; nur wenn sich Höhen und damit
    Positionen ändern, starten die betroffenen nahtlos neu."""
    stale = _render_all()
    return restart_widgets(stale + _arrange_files(load_config()))


def reload_widgets() -> int:
    """Alle laufenden Widgets nahtlos neu starten – nach einem Update, das die Conky-Dateien ändert."""
    _render_all()
    return restart_widgets(all_widget_files())


def stop_widget(f: Path):
    import signal
    _signal([f], signal.SIGTERM)


def systemd_user() -> bool:
    """Läuft ein systemd-Benutzerdienst, in dem Widgets eine eigene Einheit bekommen können?"""
    run = os.environ.get("XDG_RUNTIME_DIR", "")
    return bool(shutil.which("systemd-run") and run and Path(run, "systemd").is_dir())


def conky_command(f: Path) -> List[str]:
    """Conky in einer eigenen systemd-Einheit (Scope). Sonst gehört das Widget zur Einheit des Programms, das es
    startet – Einstellungsfenster, Terminal, Editor –, und GNOME rechnet seine Fenster diesem Programm zu: Beenden
    über das Dock schließt dann auch die Widgets. Ohne systemd wie bisher in einer eigenen Sitzung."""
    cmd = ["conky", "-c", str(f)]
    if systemd_user():
        return ["systemd-run", "--user", "--scope", "--quiet", "--collect",
                "--description=" + texte.systemd_beschreibung(f.stem), *cmd]
    return cmd


def launch_conky(f: Path):
    subprocess.Popen(conky_command(f), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, env=host_env())


def can_start_conky() -> bool:
    return bool(shutil.which("conky") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")))


def start_widget(w: Widget) -> bool:
    stop_widget(w.file)
    if not can_start_conky():
        return False
    render_widget_file(w.file)   # das erste Bild zeigt schon den Inhalt
    launch_conky(w.file)
    return True


def write_widget(w: Widget):
    _write_whole(w.file, conky_text(w))   # Ordner 0700, Datei 0600 (SI-6)
    write_autostart(w)


def write_autostart(w: Widget):
    write_private(_autostart_file(w.name),
                  "[Desktop Entry]\nType=Application\n"
                  f"Name={texte.autostart_name(w.name)}\nComment={texte.AUTOSTART_BESCHREIBUNG}\n"
                  f"Exec=sh -c \"sleep 8; exec conky -c '{w.file}'\"\nX-GNOME-Autostart-enabled=true\n",
                  private_parent=False)   # ~/.config/autostart gehört auch anderen Programmen


def delete_widget(w: Widget):
    stop_widget(w.file)
    w.file.unlink(missing_ok=True)
    output_file(w.name).unlink(missing_ok=True)
    _autostart_file(w.name).unlink(missing_ok=True)


def _read_conkyrc(name: str, f: Path) -> Widget:
    import re
    import shlex
    t = f.read_text("utf-8", "replace")

    def val(pattern, default, conv=str):
        m = re.search(pattern, t)
        try:
            return conv(m.group(1)) if m else default
        except ValueError:
            return default
    m = re.search(r"\$\{(?:execpi|texeci) \d+ (.*?)\}(?:\$\{catp [^}]*\})?\s*$", t, re.M)
    try:
        cmd = shlex.split(m.group(1)) if m else []
    except ValueError:
        cmd = []
    opt = {a: cmd[i + 1] for i, a in enumerate(cmd[:-1]) if a.startswith("-")}

    def num(key, default):
        return int(opt[key]) if opt.get(key, "").isdigit() else default
    w = Widget(name=name, widget=WIDGET_NAMES.get(WIDGETS.get(opt.get("-w", ""), ""), "stundenplan"),
               kind=opt.get("-k", "alle"), position=val(r"alignment = '(\w+)'", "top_right"),
               gapX=val(r"gap_x = (\d+)", 40, int), gapY=val(r"gap_y = (\d+)", 70, int),
               width=num("--width", 320), font=opt.get("--font", "DejaVu Sans"), rotate=num("--rotate", 20),
               theme=THEME_HELL if "--hell" in cmd else THEME_DUNKEL, tabs=norm_tabs(opt.get("--bereiche", "")))
    if w.position not in POSITIONS:
        w.position = "top_right"
    return w


def unique_name(widgets: List[Widget], base: str) -> str:
    names = {w.name for w in widgets}
    if base not in names:
        return base
    return next(f"{base}-{i}" for i in range(2, 1000) if f"{base}-{i}" not in names)


def adopt_widgets(cfg: Config) -> bool:
    """Widget-Dateien älterer Versionen in die Einstellungen übernehmen und übereinanderliegende auseinanderrücken.
    True, wenn sich etwas geändert hat (Einstellungen dann speichern)."""
    if cfg.widgets is not None:
        return False
    cfg.widgets = []
    d = widgets_dir()
    changed = []
    for f in sorted(d.glob("*.conkyrc")) if d.exists() else []:
        cfg.widgets.append(_read_conkyrc(f.stem, f))
    legacy = legacy_widget_file()
    if legacy.exists():
        was_running = bool(_conky_pids([legacy]))
        w = _read_conkyrc(unique_name(cfg.widgets, "stundenplan"), legacy)
        cfg.widgets.insert(0, w)
        stop_widget(legacy)
        legacy.unlink()
        (AUTOSTART_DIR / "stundenplan-widget.desktop").unlink(missing_ok=True)
        changed.append((w, was_running))
    for w in cfg.widgets:
        before = (w.gapX, w.gapY)
        place(cfg.widgets, w)
        if (w.gapX, w.gapY) != before and all(w is not c for c, _ in changed):
            changed.append((w, bool(_conky_pids([w.file]))))
    for w, running in changed:
        write_widget(w)
        if running:
            start_widget(w)
    return True


def load_config_with_widgets() -> Config:
    cfg = load_config()
    if adopt_widgets(cfg) and (CONFIG_FILE.exists() or cfg.widgets):
        save_config(cfg, reload=False)
    return cfg


def _name_base(text: str, fallback: str = "") -> str:
    """Name eines Widgets für Dateinamen und Autostart-Zeile: nur a–z, 0–9, _ und -."""
    import re
    return re.sub(r"[^a-z0-9_-]+", "_", text.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
                  .replace("ß", "ss")).strip("_-") or fallback


def add_widget(cfg: Config, widget: str = "uebersicht", kind: str = "alle", position: str = "top_right",
               name: str = "", **opts) -> Widget:
    """Neues Widget auf dem ersten freien Platz; schreibt Datei und Autostart, speichert die Einstellungen."""
    if cfg.widgets is None:
        adopt_widgets(cfg)
    base = _name_base(name or widget, widget)   # ohne das Kind: Name steht in Dateinamen und Prozessliste (SI-6)
    w = Widget(name=base if name else unique_name(cfg.widgets, base), widget=widget, kind=kind, position=position,
               **opts)
    w.tabs = norm_tabs(w.tabs)
    cfg.widgets = [o for o in cfg.widgets if o.name != w.name]
    if "gapX" not in opts:
        move_to_free_place(cfg.widgets, w)
    cfg.widgets.append(w)
    write_widget(w)
    save_config(cfg, reload=False)
    apply_layout(cfg)
    return w


def update_widget(cfg: Config, w: Widget, **changes) -> Widget:
    """Art, Kind, Ecke, Höhe oder Design eines Widgets ändern; bei neuer Ecke auf einen freien Platz."""
    old_pos, old_width = w.position, w.width
    for k, v in changes.items():
        setattr(w, k, v)
    w.tabs = norm_tabs(w.tabs)
    if cfg.layout == "frei" and (w.position != old_pos or w.width != old_width):
        move_to_free_place(cfg.widgets, w)
    save_config(cfg, reload=False)
    if cfg.layout == "frei":
        write_widget(w)
        restart_widgets([w.file])   # Conky liest Position, Farben und Höhe nur beim Start
    else:
        apply_layout(cfg)           # schreibt jede geänderte Datei, auch die von w, und startet sie neu
    return w


def remove_widget(cfg: Config, w: Widget):
    delete_widget(w)
    cfg.widgets = [o for o in cfg.widgets or [] if o is not w]
    save_config(cfg, reload=False)
    apply_layout(cfg)


def move_widget(cfg: Config, w: Widget, delta: int):
    """Reihenfolge ändern (Zeile, Spalte und Block ordnen in dieser Reihenfolge an)."""
    ws = cfg.widgets or []
    i = ws.index(w)
    j = max(0, min(len(ws) - 1, i + delta))
    ws.insert(j, ws.pop(i))
    save_config(cfg, reload=False)
    apply_layout(cfg)


def set_layout(cfg: Config, layout: str, side: str = "", columns: int = 0) -> int:
    """Anordnung wählen und gleich anwenden. „frei“ lässt alle Widgets, wo sie sind: Position und Platz stehen in
    ihren Dateien und in den Einstellungen, es muss nichts neu gestartet werden."""
    cfg.layout = layout if layout in LAYOUTS else "frei"
    cfg.layoutSide = side if side in SIDES else cfg.layoutSide
    cfg.layoutColumns = max(1, columns) if columns else cfg.layoutColumns
    save_config(cfg, reload=False)
    return apply_layout(cfg) if cfg.layout != "frei" else 0


def cmd_add_widget(args):
    cfg = load_config_with_widgets()
    widget = WIDGET_NAMES[WIDGETS[args.widget]]
    opts = dict(width=args.width, font=args.font, rotate=args.rotate, theme=args.theme, height=max(0, args.height),
                tabs=parse_tabs(args.bereiche))
    if args.gap:
        opts.update(gapX=args.gap[0], gapY=args.gap[1])
    w = add_widget(cfg, widget, args.kind, args.position, args.name or "", **opts)
    print(f"{texte.cli_widget_angelegt(w.file)}\n{texte.cli_autostart(_autostart_file(w.name))}")
    if start_widget(w):
        print(texte.CLI_GESTARTET)
    return 0


def cmd_layout(args):
    cfg = load_config_with_widgets()
    set_layout(cfg, args.layout, args.seite, args.spalten)
    side = f", {SIDES[cfg.layoutSide]}" if cfg.layout != "frei" else ""
    cols = f", {texte.cli_anordnung_spalten(cfg.layoutColumns)}" if cfg.layout == "block" else ""
    print(texte.cli_anordnung(f"{LAYOUTS[cfg.layout]}{side}{cols}"))
    return 0


def cmd_list_widgets(_args):
    cfg = load_config_with_widgets()
    if not cfg.widgets:
        print(texte.CLI_KEINE_WIDGETS)
    for w in cfg.widgets:
        running = texte.WIDGET_LAEUFT if _conky_pids([w.file]) else texte.WIDGET_AUS
        height = texte.cli_hoehe_px(w.height) if w.height else texte.CLI_HOEHE_DYNAMISCH
        print(f"  {w.name:<24} {widget_title(w):<14} {w.kind:<10} {POSITIONS.get(w.position, w.position):<13} "
              f"{height:<10} {running}")
    return 0


def cmd_remove_widget(args):
    cfg = load_config_with_widgets()
    w = next((o for o in cfg.widgets if o.name == args.name), None)
    if not w:
        print(texte.cli_kein_widget(args.name), file=sys.stderr)
        return 1
    remove_widget(cfg, w)
    print(texte.cli_entfernt(args.name))
    return 0


OLD_WINDOW_TYPE = "    own_window_type = 'normal',\n"   # Vorgabe bis 2.0.0-beta: verschwand mit „Desktop anzeigen“


def adopt_window_type(f: Path) -> bool:
    """Den Fenstertyp der Vorlage in eine vorhandene Datei übernehmen – nur die alte Vorgabezeile, ein von Hand
    gesetzter Typ bleibt."""
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    if OLD_WINDOW_TYPE not in text:
        return False
    new = next(ln for ln in CONKY_TEMPLATE.splitlines(keepends=True) if "own_window_type" in ln)
    f.write_text(text.replace(OLD_WINDOW_TYPE, new), "utf-8")
    return True


OLD_TEXT_LINE = r"^\$\{execpi 60 (python3 '[^']*' conky .*)\}$"   # bis 2.x: rechnete bei jedem Start, Fenster 1–2 s leer
OLD_UPDATE = "    update_interval = 30,\n"
OLD_BUFFER = "    text_buffer_size = 4096,\n"   # zu klein für catp: lange Widgets fehlten unten


def adopt_text_line(f: Path) -> bool:
    """Inhalt aus einer Datei (catp) statt direkt vom Skript (execpi) – nur die alte Vorgabezeile, eigene Zeilen
    bleiben."""
    import re
    import shlex
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    m = re.search(OLD_TEXT_LINE, text, re.M)
    if not m:
        return False
    out = output_file(f.stem)
    line = f"${{texeci 60 {m.group(1)} --datei {shlex.quote(str(out))}}}${{catp {out}}}"
    text = text[:m.start()] + line + text[m.end():]
    f.write_text(text.replace(OLD_UPDATE, _template_lines("update_interval")), "utf-8")
    return True


def _template_lines(*keys: str) -> str:
    """Die Zeilen der Vorlage mit diesen Schlüsseln (mit Zeilenende)."""
    return "".join(ln for ln in CONKY_TEMPLATE.splitlines(keepends=True) if ln.split("=")[0].strip() in keys)


AUTO_RELOAD_KEY = "disable_auto_reload"


def adopt_auto_reload(f: Path) -> bool:
    """Ohne Selbst-Neuladen: Conky stürzte dabei ab und zu ab, ein Widget fehlte dann bis zum nächsten Start. Eine
    Datei, die den Schlüssel schon nennt (auch von Hand), bleibt."""
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    head = "conky.config = {\n"
    if AUTO_RELOAD_KEY in text or head not in text:
        return False
    _write_whole(f, text.replace(head, head + _template_lines(AUTO_RELOAD_KEY), 1))
    return True


def adopt_buffer(f: Path) -> bool:
    """Puffer für den ganzen Inhalt (catp) – nur die alte Vorgabezeile, eine von Hand geänderte bleibt."""
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    if OLD_BUFFER not in text or "max_user_text" in text:
        return False
    f.write_text(text.replace(OLD_BUFFER, _template_lines("text_buffer_size", "max_user_text")), "utf-8")
    return True


KIND_OPT = r" -k (?:'[^']*'|\S+)"   # die Option -k mit ihrem Wert (shlex.quote: einfache Anführungszeichen)


def adopt_kind_free(f: Path) -> bool:
    """Das Kind (Vorname, aus dem Fenster Konto und Schüler-ID) aus der Conky-Datei nehmen: Das Widget liest es unter
    seinem Namen aus config.json (RFB-12, SI-6). Betrifft die Befehlszeile und die Kommentare am Anfang."""
    import re
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    new = []
    for ln in text.split("\n"):
        if ln.startswith("-- stundenplan-widget: "):
            ln = re.sub(r" \(.*\)$", "", ln)
        elif ln.startswith("-- Angelegt mit: "):
            ln = re.sub(KIND_OPT, "", ln)
        elif re.match(r"^\$\{(?:texeci|execpi) \d+ python3 '[^']*' conky ", ln):
            ln = re.sub(KIND_OPT, "", ln, count=1)
        new.append(ln)
    if "\n".join(new) == text:
        return False
    _write_whole(f, "\n".join(new))
    return True


def kind_free_names(cfg: Config) -> tuple:
    """Widgets, deren Name noch das Kind trägt („hausuebungen-mia“), unter einer Kennung ohne Kind neu anlegen: Datei,
    Autostart-Eintrag, Ausgabe und gemerkte Höhe ziehen um, die Vorgaben der Datei bleiben. Gibt (Anzahl der
    umbenannten, neue Dateien der Widgets, die liefen – sie starten danach wieder) zurück."""
    import re
    running, count = [], 0
    for w in cfg.widgets or []:
        if w.kind in ("alle", "") or not has_kind_name(w):
            continue
        old_name, old_file = w.name, w.file
        was_running = bool(_conky_pids([old_file]))
        try:
            text = old_file.read_text("utf-8")
        except OSError:
            text = ""
        stop_widget(old_file)
        w.name = unique_name([o for o in cfg.widgets if o is not w], _name_base(w.widget, "widget"))
        if text:
            text = re.sub(f"--name {re.escape(old_name)}(?=\\s|$)", f"--name {w.name}",
                          text.replace(f"own_window_title = '{WINDOW_TITLE.format(old_name)}'",
                                       f"own_window_title = '{WINDOW_TITLE.format(w.name)}'")
                          .replace(str(output_file(old_name)), str(output_file(w.name))), flags=re.M)
            _write_whole(w.file, text)
            write_autostart(w)
            adopt_kind_free(w.file)
        else:
            write_widget(w)
        old_file.unlink(missing_ok=True)
        output_file(old_name).unlink(missing_ok=True)
        _autostart_file(old_name).unlink(missing_ok=True)
        _rename_height(old_name, w.name)
        count += 1
        if was_running:
            running.append(w.file)
    return count, running


def has_kind_name(w: Widget) -> bool:
    """Trägt der Name das Kind – so, wie add_widget ihn bis 2.x bildete (Art, Bindestrich, Kind, ggf. Zähler)?"""
    import re
    base = _name_base(f"{w.widget}-{w.kind}")
    return bool(re.fullmatch(re.escape(base) + r"(-\d+)?", w.name))


def _rename_height(old: str, new: str):
    f = CACHE_DIR / HEIGHTS_FILE_NAME
    try:
        d = json.loads(f.read_text("utf-8"))
        if isinstance(d, dict) and old in d:
            d[new] = d.pop(old)
            write_private(f, json.dumps(d))
    except (OSError, ValueError):
        pass


def cmd_upgrade(args):
    """Nach dem Installieren: alte Widget-Dateien übernehmen, fehlende schreiben, laufende neu laden oder starten.
    Vorhandene Dateien bleiben, wie sie sind – sie können von Hand angepasst sein (z. B. out_to_wayland)."""
    cfg = load_config_with_widgets()
    # Ein laufendes Conky lädt seine geänderte Datei selbst neu und kann dabei abstürzen: was lief, läuft danach wieder
    was_running = [w.file for w in cfg.widgets if _conky_pids([w.file])]
    renamed, restart = kind_free_names(cfg)   # Name und Befehlszeile ohne Vornamen (SI-6)
    if renamed:
        save_config(cfg, reload=False)
        was_running = [f for f in was_running if f.exists()] + restart
    moved = []
    if cfg.layout == "frei":   # bis 2.0.0-beta.6 ohne Rand gerechnet: Nachbarn überlappten um 8 px
        for w in cfg.widgets:
            before = (w.gapX, w.gapY)
            place(cfg.widgets, w)
            if (w.gapX, w.gapY) != before:
                moved.append(w)
        if moved:
            save_config(cfg, reload=False)
    for w in cfg.widgets:
        if not w.file.exists() or w in moved:
            write_widget(w)
        else:
            adopt_kind_free(w.file)
            adopt_auto_reload(w.file)   # zuerst: danach lädt Conky bei den übrigen Änderungen nicht mehr selbst neu
            adopt_window_type(w.file)
            adopt_text_line(w.file)
            adopt_buffer(w.file)
    if args.first_widget and cfg.complete and not cfg.widgets:
        w = add_widget(cfg, "uebersicht")
        print(texte.cli_widget_angelegt(w.name))
    if args.start:
        for w in cfg.widgets:
            start_widget(w)
    else:
        _render_all()
        restart_widgets(all_widget_files(), ensure=was_running)
    return 0


def report_foreign_error(e: Exception) -> str:
    """Fehlertext der Diagnose für eine fremde Ausnahme: nur der Name des Typs (SI-7)."""
    return f"0: {type(e).__name__}"


DIAGNOSE_VORHER = texte.DIAGNOSE_VORHER
DIAGNOSE_NACHHER = texte.DIAGNOSE_NACHHER
DIAGNOSE_DATEI = "stundenplan-diagnose.json"
DIAGNOSE_OHNE_ZUGANG = texte.DIAGNOSE_OHNE_ZUGANG
DIAGNOSE_LAEUFT = texte.DIAGNOSE_LAEUFT
DIAGNOSE_FEHLER = texte.DIAGNOSE_FEHLER   # fest: nie Text einer Ausnahme (SI-7)


def write_diagnose(cfg: Config, out: Path, say=print):
    """Alle vollständigen Zugänge abrufen, die Antworten anonymisieren und in out speichern. say meldet je Zugang eine
    Zeile (das Fenster gibt keine aus: nichts davon gehört in die Oberfläche)."""
    report = {"version": 2, "created": dt.datetime.now().isoformat(timespec="minutes"), "accounts": []}
    ids: dict = {}   # Kennung → Ersatznummer, für den ganzen Bericht (SI-7)
    for i, acc in enumerate(a for a in cfg.accounts if a.complete):
        trace: list = []
        entry = {"account": i + 1, "error": None}
        try:
            data = u.fetch_account(acc.server, acc.school, acc.user, require_password(acc), acc.className, trace=trace)
            entry["children"] = len(data.children)
            entry["sectionErrors"] = [cd.errorsReport for cd in data.children]
            entry["messagesError"] = data.messagesErrorReport
        except u.UntisError as e:
            entry["error"] = e.report()   # fester Text: nichts vom Zugang oder vom Server
        except Exception as e:  # noqa: BLE001 – fremde Meldungen können Pfade, Namen oder Adressen enthalten
            entry["error"] = report_foreign_error(e)
        try:
            entry["calls"] = [{"what": w, "status": st, "body": u.anonymize(body, ids=ids)} for w, st, body in trace]
        except Exception as e:  # noqa: BLE001 – kein Inhalt in die Meldung; die übrigen Zugänge laufen weiter
            entry["calls"] = []
            entry["error"] = entry["error"] or report_foreign_error(e)
        report["accounts"].append(entry)
        say(texte.diagnose_zugang_zeile_fehler(i + 1, len(trace), entry["error"]) if entry["error"]
            else texte.diagnose_zugang_zeile(i + 1, len(trace)))
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False), "utf-8")


def cmd_diagnose(args):
    cfg = load_config()
    if not cfg.complete:
        print(texte.CLI_NICHT_EINGERICHTET, file=sys.stderr)
        return 1
    out = Path(args.out).expanduser()
    with session_lock():   # wartet auf einen laufenden Abruf (RFB-7)
        write_diagnose(cfg, out)
    print(f"\n{texte.diagnose_gespeichert(out)}\n{DIAGNOSE_NACHHER}")
    return 0


BEREICHE_HELP = ("nur sammel: Bereiche mit Komma, z. B. stundenplan,klassenbuch,abwesenheiten,mitteilungen "
                 "(dazu hausuebungen, tests; leer = alle)")


def _widget_args(sp, default="stundenplan", kind_default="alle"):
    sp.add_argument("-w", "--widget", default=default, choices=sorted(WIDGETS), metavar="ART",
                    help="stundenplan, hausuebungen, tests, klassenbuch, abwesenheiten, mitteilungen, sammel, "
                         "uebersicht")
    sp.add_argument("-k", "--kind", default=kind_default, help="Vorname, ID oder 'alle' (wechselt automatisch)")
    sp.add_argument("--bereiche", default="", help=BEREICHE_HELP)


def _conky_args(c):
    c.add_argument("--font", default="DejaVu Sans")
    c.add_argument("--width", type=int, default=320)
    c.add_argument("--rotate", type=int, default=20, help="Sekunden je Kind bei -k alle")
    c.add_argument("--hell", action="store_true", help="helles Conky-Design (für die Akzentfarben)")
    c.add_argument("--height", type=int, default=0, help="feste Fensterhöhe in px (kürzt den Inhalt)")
    c.add_argument("--name", default="", help=argparse.SUPPRESS)   # Widget-Name, zum Messen des Fensters
    c.add_argument("--datei", default="", help=argparse.SUPPRESS)  # Inhalt in diese Datei statt auf stdout


CRASH_FEHLER = texte.FEHLER_PROGRAMM


def crash_text(exc_type, tb=None) -> str:
    """Fester Text für einen unerwarteten Fehler auf stderr (Journal, .xsession-errors; SI-7): der Typ der Ausnahme und
    die Stelle im Programm (Dateiname ohne Ordner, Zeile, Funktion) – nie ihre Meldung (sie kann Namen, Server oder
    Pfade mit dem Benutzernamen enthalten) und keine Pfade."""
    where = ""
    frames = traceback.extract_tb(tb) if tb is not None else []
    if frames:
        f = frames[-1]
        where = f" in {os.path.basename(f.filename)}:{f.lineno} ({f.name})"
    return f"{CRASH_FEHLER} {exc_type.__name__}{where}"


def excepthook(exc_type, exc, tb):
    """sys.excepthook: statt des Tracebacks mit Meldung und Pfaden nur crash_text."""
    if issubclass(exc_type, KeyboardInterrupt):
        return
    try:
        print(crash_text(exc_type, tb), file=sys.stderr)
    except Exception:  # noqa: BLE001 – im Fehlerfall nichts mehr ausgeben, was Daten enthalten könnte
        pass


def thread_excepthook(args):
    """threading.excepthook: Fehler in Threads (zum Beispiel „widgets-tauschen“) gehen nicht über sys.excepthook."""
    if args.exc_type is SystemExit:
        return
    excepthook(args.exc_type, args.exc_value, args.exc_traceback)


def unraisablehook(unraisable):
    """sys.unraisablehook: Ausnahmen in __del__ und ähnlichen Stellen; nur Typ und Stelle, nie err_msg, Objekt oder Meldung."""
    exc_type = unraisable.exc_type
    if exc_type is None:
        return
    excepthook(exc_type, unraisable.exc_value, unraisable.exc_traceback)


def install_hooks():
    """Alle Wege, auf denen Python einen Traceback mit Meldung und Pfaden auf stderr schreibt (Journal; SI-7)."""
    sys.excepthook = excepthook
    threading.excepthook = thread_excepthook
    sys.unraisablehook = unraisablehook


def main(argv=None):
    p = argparse.ArgumentParser(description="WebUntis-Widgets (inoffiziell): Stundenplan, Hausübungen, Tests, "
                                            "Klassenbucheinträge, Abwesenheiten, Mitteilungen.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup", help="Zugänge und Anzeige einrichten").set_defaults(fn=cmd_setup)
    sub.add_parser("kinder", help="gefundene Kinder auflisten").set_defaults(fn=cmd_kinder)

    s = sub.add_parser("show", help="Widget-Inhalt im Terminal")
    _widget_args(s)
    s.set_defaults(fn=cmd_show)
    r = sub.add_parser("refresh", help="Daten sofort neu laden")
    r.add_argument("--quiet", action="store_true")
    r.add_argument("--stale", action="store_true", help=argparse.SUPPRESS)
    r.set_defaults(fn=lambda a: (refresh_all(load_config(), only_stale=True), 0)[1] if a.stale else cmd_refresh(a))
    c = sub.add_parser("conky", help="Ausgabe für Conky")
    _widget_args(c, kind_default=None)   # ohne -k: das Kind des Widgets --name aus config.json
    _conky_args(c)
    c.set_defaults(fn=cmd_conky)
    a = sub.add_parser("add-widget", help="Conky-Widget anlegen (mit Autostart) und starten")
    a.add_argument("widget", choices=sorted(WIDGETS), metavar="ART")
    a.add_argument("-k", "--kind", default="alle")
    a.add_argument("--bereiche", default="", help=BEREICHE_HELP)
    a.add_argument("--position", default="top_right", choices=list(POSITIONS))
    a.add_argument("--gap", type=int, nargs=2, metavar=("X", "Y"), help="Abstand zum Rand (sonst erster freier Platz)")
    a.add_argument("--width", type=int, default=320)
    a.add_argument("--font", default="DejaVu Sans")
    a.add_argument("--rotate", type=int, default=20)
    a.add_argument("--theme", default=THEME_DUNKEL, choices=sorted(THEMES))
    a.add_argument("--name")
    a.add_argument("--height", type=int, default=0, help=texte.EINST_HOEHE_INHALT)
    a.set_defaults(fn=cmd_add_widget)
    an = sub.add_parser("anordnen", help="alle Widgets anordnen: frei, zeile, spalte, block")
    an.add_argument("layout", choices=list(LAYOUTS))
    an.add_argument("--seite", choices=list(SIDES), default="")
    an.add_argument("--spalten", type=int, default=0, help="Spalten bei block")
    an.set_defaults(fn=cmd_layout)
    sub.add_parser("list-widgets", help="angelegte Widgets").set_defaults(fn=cmd_list_widgets)
    rm = sub.add_parser("remove-widget", help=texte.EINST_WIDGET_ENTFERNEN)
    rm.add_argument("name")
    rm.set_defaults(fn=cmd_remove_widget)
    up = sub.add_parser("upgrade", help=argparse.SUPPRESS)   # von install.sh
    up.add_argument("--first-widget", action="store_true")
    up.add_argument("--start", action="store_true")
    up.set_defaults(fn=cmd_upgrade)
    dg = sub.add_parser("diagnose", help="anonymisierte Serverantworten speichern")
    dg.add_argument("--out", default="~/" + DIAGNOSE_DATEI)
    dg.set_defaults(fn=cmd_diagnose)
    args = p.parse_args(argv)
    secure_existing()
    try:
        return args.fn(args)
    except (KeyboardInterrupt, EOFError):
        print()
        return 130
    except Exception as e:  # noqa: BLE001 – kein Traceback mit Meldung und Pfaden in Journal oder Terminal (SI-7)
        print(crash_text(type(e), e.__traceback__), file=sys.stderr)
        return 1


if __name__ == "__main__":
    install_hooks()
    sys.exit(main())
