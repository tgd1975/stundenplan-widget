"""Einstellungen und Dateien des Programms: Pfade, Zugänge, Widgets, Datei-Rechte, Einstellungsdatei.

Unterste Schicht von stundenplan-widget (Linux): importiert nur untis, feste und texte. Alle anderen Module
(schluessel, abruf, conky, widgets, diagnose, stundenplan, einstellungen) bauen darauf auf.

Pfade stehen in einem Objekt (`pfade`), das ein Test durch ein anderes ersetzt (`mock.patch.object(konfig, "pfade", …)`);
sie werden nirgends beim Import in Konstanten kopiert. Geschrieben wird atomar und privat (`write_private`, SI-6).
"""
import dataclasses
import datetime as dt
import json
import math
import os
import sys
import threading
from pathlib import Path
from typing import List, Optional

import untis as u
import feste
import texte

APP = "stundenplan-widget"


@dataclasses.dataclass(frozen=True)
class Pfade:
    """Alle Ordner und Dateien des Programms. `aus_umgebung` rechnet sie aus den XDG-Variablen; ein Test setzt mit
    `konfig.pfade.mit(...)` oder `Pfade.aus_umgebung(...)` eigene und kommt so nie an die echte Installation."""
    config_dir: Path
    cache_dir: Path
    data_dir: Path
    autostart_dir: Path
    config_file: Path
    legacy_secret_file: Path   # Klartextdatei älterer Versionen, schluessel.py übernimmt und löscht sie
    lock_file: Path

    @classmethod
    def aus_ordnern(cls, config_dir: Path, cache_dir: Path, data_dir: Path, autostart_dir: Path) -> "Pfade":
        """Die Dateien liegen immer gleich in den vier Ordnern."""
        return cls(config_dir=config_dir, cache_dir=cache_dir, data_dir=data_dir, autostart_dir=autostart_dir,
                   config_file=config_dir / "config.json", legacy_secret_file=config_dir / "password",
                   lock_file=cache_dir / "refresh.lock")

    @classmethod
    def aus_umgebung(cls, env=None, home: Optional[Path] = None) -> "Pfade":
        env = os.environ if env is None else env
        home = home or Path.home()
        config_home = Path(env.get("XDG_CONFIG_HOME") or home / ".config")
        return cls.aus_ordnern(config_home / APP, Path(env.get("XDG_CACHE_HOME") or home / ".cache") / APP,
                               Path(env.get("XDG_DATA_HOME") or home / ".local" / "share") / APP, config_home / "autostart")

    def mit(self, **felder) -> "Pfade":
        """Kopie mit anderen Werten (Tests)."""
        return dataclasses.replace(self, **felder)


pfade = Pfade.aus_umgebung()

# Gespeicherte Werte (config.json, Conky-Dateien, Kommandozeile): Kennungen, keine Texte. Die Namen, die Nutzer sehen,
# stehen in texte.py (EINST_HINTERGRUND_DUNKEL, SEITE_RECHTS …).
THEME_DUNKEL, THEME_HELL = "dunkel", "hell"   # kennung
SCALE_MIN, SCALE_MAX, SCALE_STEP, SCALE_DEFAULT = 70, 130, 5, 100   # Größe eines Widgets in Prozent (DESIGN.md, „Größe und Bildschirme“)
SIDE_RECHTS, SIDE_LINKS, SIDE_MITTE = "rechts", "links", "mitte"   # kennung
WINDOW_TITLE = "Stundenplan {}"   # Titel des Conky-Fensters (own_window_title, xwininfo)


def scaled(value: int, percent: int) -> int:
    """value × percent / 100 auf ganze Pixel, ab .5 aufwärts (bei negativen Werten ihr Betrag: voffset 4 und −4 bleiben
    gleich groß). Dieselbe Regel auf allen Plattformen (gemeinsam/faelle/anordnung.json, Abschnitt groesse)."""
    n = (abs(int(value)) * int(percent) + 50) // 100
    return -n if value < 0 else n


def window_scaled(value: int, scale: int, percent: int = 100) -> int:
    """Breite oder Höhe eines Fensters: Grundwert × Größe des Widgets (`scale`) × Maßstab des Bildschirms (`percent`), **einmal**
    auf ganze Pixel gerundet (ab .5 aufwärts) – nicht erst mit der Größe und dann noch einmal mit dem Maßstab (352 × 130 % ×
    150 % ergibt 686, zweimal gerundet 687). Gemeinsam auf allen Plattformen (anordnung.json, Abschnitt fenster)."""
    n = (abs(int(value)) * int(scale) * int(percent) + 5000) // 10000
    return -n if value < 0 else n


def norm_scale(value) -> int:
    """Größe eines Widgets: ganze Prozent, auf den nächsten 5er gerundet (ab .5 aufwärts), zwischen 70 und 130. Alles, was
    keine Zahl ist (fehlt, Text, Wahrheitswert), ergibt die Vorgabe 100."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return SCALE_DEFAULT
    try:
        steps = math.floor(value / SCALE_STEP + 0.5) * SCALE_STEP   # Kommazahlen werden gerundet, nicht abgeschnitten
    except (ValueError, OverflowError):   # nan, inf
        return SCALE_DEFAULT
    return max(SCALE_MIN, min(SCALE_MAX, steps))


@dataclasses.dataclass(frozen=True)
class Bereich:
    """Alles, was zu einer Art von Widget gehört – an einer Stelle (RFB-37)."""
    art: str          # interner Typ; in der Auswahl der Bereiche und im Zwischenspeicher
    name: str         # Name in Befehlen, Dateinamen und config.json
    titel: str        # Titel des Widgets in Listen und Meldungen
    kopf: str         # Überschrift im Widget (beim Sammel-Widget die der Übersicht)
    info: str         # Untertitel der Auswahl „Inhalt“ im Einstellungsfenster
    zusammen: bool = False   # zeigt alle gewählten Kinder bzw. Zugänge zugleich, ohne Wechsel


BEREICHE = (   # in der Reihenfolge der Auswahl im Einstellungsfenster
    Bereich("overview", "uebersicht", texte.BEREICH_UEBERSICHT, texte.BEREICH_UEBERSICHT, texte.WIDGETART_UEBERSICHT_INFO, True),
    Bereich("timetable", "stundenplan", texte.BEREICH_STUNDENPLAN, texte.BEREICH_STUNDENPLAN, texte.WIDGETART_STUNDENPLAN_INFO),
    Bereich("next", "naechste", texte.BEREICH_NAECHSTE_STUNDE, texte.BEREICH_NAECHSTE_STUNDE, texte.WIDGETART_NAECHSTE_STUNDE_INFO),
    Bereich("homework", "hausuebungen", texte.BEREICH_HAUSUEBUNGEN, texte.BEREICH_HAUSUEBUNGEN, texte.WIDGETART_HAUSUEBUNGEN_INFO),
    Bereich("exams", "tests", texte.BEREICH_TESTS, texte.BEREICH_TESTS, texte.WIDGETART_TESTS_INFO),
    Bereich("classreg", "klassenbuch", texte.BEREICH_KLASSENBUCH, texte.BEREICH_KLASSENBUCH, texte.WIDGETART_KLASSENBUCH_INFO),
    Bereich("absences", "abwesenheiten", texte.BEREICH_ABWESENHEITEN, texte.BEREICH_ABWESENHEITEN, texte.WIDGETART_ABWESENHEITEN_INFO),
    Bereich("messages", "mitteilungen", texte.BEREICH_MITTEILUNGEN, texte.BEREICH_MITTEILUNGEN, texte.WIDGETART_MITTEILUNGEN_INFO, True),
    Bereich("all", "sammel", texte.WIDGET_SAMMEL, texte.BEREICH_UEBERSICHT, texte.WIDGETART_SAMMEL_INFO),
)
BEREICH_NACH_ART = {b.art: b for b in BEREICHE}
BEREICH_NACH_NAME = {b.name: b for b in BEREICHE}
WIDGET_NAMES = {b.art: b.name for b in BEREICHE}   # Art → Name
ALL_TOGETHER = tuple(b.art for b in BEREICHE if b.zusammen)
_ALIASSE = {"hausübungen": "homework", "hausaufgaben": "homework", "pruefungen": "exams", "prüfungen": "exams",
            "klassenbucheintraege": "classreg", "eintraege": "classreg", "alles": "all", "übersicht": "overview"}
WIDGETS = {**{b.name: b.art for b in BEREICHE}, **{b.art: b.art for b in BEREICHE}, **_ALIASSE}   # Name oder Alias → Art


def parse_sections(text) -> List[str]:
    """Bereiche des Sammel-Widgets aus "klassenbuch,abwesenheiten" oder einer Liste (Namen wie bei -w)."""
    parts = text.split(",") if isinstance(text, str) else (text or [])
    keys = {WIDGETS.get(str(x).strip().lower(), str(x).strip()) for x in parts}
    return [s for s in u.SECTIONS if s in keys]


def norm_sections(sections) -> List[str]:
    """Zum Speichern: bekannte Bereiche in fester Reihenfolge; alle gewählt = leer (kommen neue dazu, sind sie dabei)."""
    t = parse_sections(sections)
    return [] if len(t) == len(u.SECTIONS) else t


def shown_sections(sections) -> List[str]:
    """Bereiche des Sammel-Widgets in fester Reihenfolge; unbekannte fallen weg, keiner = alle."""
    return parse_sections(sections) or list(u.SECTIONS)
HERE = Path(os.path.dirname(os.path.abspath(__file__)))
SKRIPT = str(HERE / "stundenplan.py")   # der Einstieg: Conky und Hintergrundläufe rufen ihn auf
DECOR_DIRS = [HERE / "decor", HERE.parent / "assets" / "decor"]   # installiert bzw. im Repo


def app_version() -> str:
    """Version aus der Datei VERSION, die install.sh neben das Programm legt (Paket oder git describe)."""
    try:
        return HERE.joinpath("VERSION").read_text("utf-8").strip() or texte.VERSION_ENTWICKLUNGSSTAND
    except OSError:
        return texte.VERSION_ENTWICKLUNGSSTAND


def decor_path(name: str) -> Optional[Path]:
    for d in DECOR_DIRS:
        p = d / f"{name}.png"
        if name and p.exists():
            return p
    return None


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


def compact_default(widget: str) -> bool:
    """Vorgabe von „Kompakt“ für ein neues Widget: beim Sammel-Widget an, beim Stundenplan aus."""
    return widget == "sammel"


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
    sections: List[str] = dataclasses.field(default_factory=list)   # Sammel: gezeigte Bereiche (u.SECTIONS); leer = alle
    compact: bool = False                # Stundenplan und Sammel: „Kompakt – eine Zeile je Stunde“ (u.compact_line); Vorgabe: compact_default
    overdue: bool = False                # Hausübungen und Sammel: auch überfällige zeigen (u.homework_view)
    hideExcused: int = u.HIDE_EXCUSED_DAYS   # Abwesenheiten und Sammel: entschuldigte nach … Tagen ausblenden, 0 = nie
    hideRead: int = u.HIDE_READ_DAYS         # Mitteilungen und Sammel: gelesene nach … Tagen ausblenden, 0 = nie
    scale: int = SCALE_DEFAULT               # Größe in Prozent (70 bis 130 in 5er-Schritten): Schrift, Zeilen, Abstände und Breite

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
    screen: str = ""                                           # Bildschirm der Anordnung: Schlüssel (bildschirm.py), "" = Hauptbildschirm
    screenNr: int = 0                                          # Nummer des Bildschirms beim Speichern (nur ein Hinweis, wenn er fehlt)
    # Keine Felder (stehen nicht in config.json), nur für den, der die Einstellungen gelesen hat:
    nicht_speichern = False   # die Datei war nicht zu lesen: save_config schreibt dann nichts
    meldung = ""              # Text für den Nutzer, wenn read_config etwas zur Seite gelegt hat (Fenster zeigt ihn)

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
    for top in (pfade.config_dir, pfade.cache_dir, widgets_dir()):
        if top.is_dir():
            for p in (top, *top.rglob("*")):
                tighten(p)
    top = pfade.autostart_dir
    if top.is_dir():
        for p in top.glob("stundenplan-widget-*.desktop"):
            tighten(p)


UNLESBAR_BEISEITE = texte.EINST_UNLESBAR_BEISEITE
UNLESBAR_JETZT = texte.EINST_UNLESBAR_JETZT


def aside_file(datei: Path) -> Optional[Path]:
    """Eine unlesbare Datei zur Seite legen: config.json → config.unlesbar.json, config.unlesbar-2.json … – eine frühere
    Kopie wird nie überschrieben (os.link scheitert, wenn das Ziel da ist). None, wenn es nicht gelingt."""
    n = 1
    while n < 1000:
        ziel = datei.with_name(f"{datei.stem}.unlesbar{'' if n == 1 else f'-{n}'}{datei.suffix}")
        try:
            os.link(datei, ziel)   # dieselbe Datei, Rechte 0600 bleiben (SI-6)
        except FileExistsError:
            n += 1
            continue
        except OSError:
            return None
        try:
            datei.unlink()
        except OSError:
            ziel.unlink(missing_ok=True)
            return None
        return ziel
    return None


def config_from_dict(d: dict) -> Config:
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
        cfg.widgets = [Widget(**{"compact": compact_default(w.get("widget", "")), **{k: v for k, v in w.items() if k in w_fields}})
                       for w in d["widgets"] if w.get("name")]
        for w in cfg.widgets:
            w.sections = norm_sections(w.sections)
            w.hideExcused = u.hide_days(w.hideExcused, u.HIDE_EXCUSED_DAYS)
            w.hideRead = u.hide_days(w.hideRead, u.HIDE_READ_DAYS)
            w.scale = norm_scale(w.scale)
    cfg.screen = cfg.screen if isinstance(cfg.screen, str) else ""
    cfg.screenNr = cfg.screenNr if isinstance(cfg.screenNr, int) and not isinstance(cfg.screenNr, bool) else 0
    return cfg


def read_config() -> tuple:
    """(Einstellungen, Meldung). Keine Datei: leere Einstellungen (erster Start). Eine kaputte Datei (kein JSON, falsche
    Form) wird zur Seite gelegt und nie überschrieben (RFB-11); eine, die gerade nicht zu lesen ist (OSError), bleibt
    unberührt, und die Einstellungen lassen sich dann nicht speichern (nicht_speichern)."""
    datei = pfade.config_file
    try:
        raw = datei.read_bytes()
    except FileNotFoundError:
        return Config(), ""
    except OSError:
        cfg = Config()
        cfg.nicht_speichern = True
        return cfg, UNLESBAR_JETZT
    try:
        d = json.loads(raw.decode("utf-8"))
        if not isinstance(d, dict):
            raise ValueError
        return config_from_dict(d), ""
    except (ValueError, TypeError, AttributeError, KeyError):
        cfg = Config()
        if aside_file(datei):
            return cfg, UNLESBAR_BEISEITE
        cfg.nicht_speichern = True   # konnte nicht zur Seite gelegt werden: dann erst recht nicht überschreiben
        return cfg, UNLESBAR_JETZT


def load_config() -> Config:
    """Wie read_config; eine Meldung geht auf stderr (fester Text ohne Pfad, SI-7) und steht in cfg.meldung."""
    cfg, meldung = read_config()
    cfg.meldung = meldung
    if meldung:
        print(meldung, file=sys.stderr)
    return cfg


def save_config(cfg: Config):
    """Einstellungen atomar und privat schreiben (SI-6). Mehr nicht: Widgets neu zeichnen und starten tut
    widgets.save_and_reload. Einstellungen, die nicht gelesen werden konnten, werden nie geschrieben."""
    if cfg.nicht_speichern:
        print(UNLESBAR_JETZT, file=sys.stderr)
        return
    write_private(pfade.config_file, json.dumps(dataclasses.asdict(cfg), indent=2, ensure_ascii=False))


def now() -> dt.datetime:
    fake = os.environ.get("STUNDENPLAN_NOW")   # für Tests, z. B. "2026-11-30 10:40"
    return dt.datetime.strptime(fake, "%Y-%m-%d %H:%M") if fake else dt.datetime.now()


def widgets_dir() -> Path:
    return pfade.data_dir / "widgets"


def output_file(name: str) -> Path:
    """Fertiger Inhalt eines Widgets: das Skript schreibt ihn, Conky liest ihn alle 2 s (catp). So zeigt ein Widget
    neuen Inhalt ohne Neustart und ohne leeres Fenster."""
    return pfade.cache_dir / "anzeige" / f"{name}.txt"


def legacy_widget_file() -> Path:
    """Einzelnes Widget aus install.sh bis 2.0.0-beta; wird beim Übernehmen zu einem normalen Widget."""
    return pfade.data_dir / "stundenplan.conkyrc"


def autostart_file(name: str) -> Path:
    return pfade.autostart_dir / f"stundenplan-widget-{name}.desktop"
