#!/usr/bin/env python3
"""stundenplan-widget für Linux.

Zeigt den heutigen Schultag aus WebUntis an – nach der letzten (nicht entfallenen)
Stunde den nächsten Schultag. Ausgabe für Conky oder als Text im Terminal.

Befehle:
  stundenplan.py setup     Schule, Zugangsdaten und Anzeige einrichten (interaktiv)
  stundenplan.py show      Angezeigten Tag im Terminal ausgeben
  stundenplan.py refresh   Daten sofort neu laden
  stundenplan.py conky     Ausgabe für Conky (${execpi 60 … conky})

Nur Python-Standardbibliothek (ab 3.8). Inoffiziell, nicht mit der Untis GmbH verbunden.
"""
import argparse
import base64
import dataclasses
import datetime as dt
import getpass
import json
import os
import shutil
import subprocess
import sys
import textwrap
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import List, Optional

APP = "stundenplan-widget"
CLIENT_ID = "StundenplanWidget"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) StundenplanWidget/1.0"
SEARCH_URLS = [
    "https://schoolsearch.webuntis.com/schoolquery2",
    "https://mobile.webuntis.com/ms/schoolquery2",
]
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / APP
CACHE_DIR = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / APP
CONFIG_FILE = CONFIG_DIR / "config.json"
SECRET_FILE = CONFIG_DIR / "password"
STATE_FILE = CACHE_DIR / "state.json"
LOCK_FILE = CACHE_DIR / "refresh.lock"

DAY_NAMES = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
DAY_SHORT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


# --------------------------------------------------------------------------- Modell
@dataclasses.dataclass
class Lesson:
    date: int                 # yyyymmdd
    start: int                # hmm
    end: int
    subject: str = ""
    subjectLong: str = ""
    teacher: str = ""
    teacherLong: str = ""
    teacherOrg: str = ""
    teacherChanged: bool = False
    room: str = ""
    roomLong: str = ""
    roomOrg: str = ""
    roomChanged: bool = False
    code: str = ""            # "", "cancelled", "irregular"
    lsType: str = ""          # "ls", "ex" (Prüfung) …
    info: str = ""
    periodFrom: str = ""
    periodTo: str = ""

    @property
    def cancelled(self): return self.code == "cancelled"
    @property
    def irregular(self): return self.code == "irregular"
    @property
    def exam(self): return self.lsType == "ex"
    @property
    def changed(self): return self.irregular or self.teacherChanged or self.roomChanged

    def merge_key(self):
        return (self.subject, self.teacher, self.teacherOrg, self.room, self.roomOrg, self.code,
                self.lsType, self.info, self.teacherChanged, self.roomChanged)


@dataclasses.dataclass
class DayView:
    date: dt.date
    is_today: bool
    title: str
    date_text: str
    lessons: List[Lesson]


@dataclasses.dataclass
class Config:
    server: str = ""
    school: str = ""
    user: str = ""
    className: str = ""
    shortNames: bool = False
    showTeacher: bool = True
    refreshMinutes: int = 30

    @property
    def complete(self): return bool(self.server and self.school and self.user)
    @property
    def cache_key(self): return f"{self.server}|{self.school}|{self.user}|{self.className}"
    @property
    def secret_key(self): return f"{self.user}@{self.school}@{normalize_server(self.server)}"


class UntisError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def minutes(hmm: int) -> int: return hmm // 100 * 60 + hmm % 100
def hhmm(hmm: int) -> str: return f"{hmm // 100:02d}:{hmm % 100:02d}"
def to_untis(d: dt.date) -> int: return d.year * 10000 + d.month * 100 + d.day
def from_untis(i: int) -> dt.date: return dt.date(i // 10000, i // 100 % 100, i % 100)


# --------------------------------------------------------------------------- Tageslogik
def apply_timegrid(lessons: List[Lesson], grid: list) -> List[Lesson]:
    """Ordnet Stundennummern zu. grid: [(tag 1=So…7=Sa, name, start, ende)]."""
    if not grid:
        return lessons
    for l in lessons:
        day = from_untis(l.date).isoweekday() % 7 + 1
        units = [u for u in grid if u[0] == day]
        f = next((u[1] for u in units if u[2] <= l.start < u[3]), "")
        t = next((u[1] for u in reversed(units) if u[2] < l.end <= u[3]), "")
        l.periodFrom, l.periodTo = f or t, t or f
    return lessons


def merge(lessons: List[Lesson]) -> List[Lesson]:
    """Doppelstunden zusammenfassen – auch über eine kurze Pause (≤ 25 min)."""
    out: List[Lesson] = []
    seen = set()
    for l in sorted(lessons, key=lambda x: (x.date, x.start, x.subject)):
        exact = (l.date, l.start, l.end, l.merge_key())
        if exact in seen:
            continue
        seen.add(exact)
        for r in out:
            gap = minutes(l.start) - minutes(r.end)
            if r.date == l.date and 0 <= gap <= 25 and r.merge_key() == l.merge_key():
                r.end = l.end
                r.periodTo = l.periodTo or r.periodTo
                break
        else:
            out.append(dataclasses.replace(l))
    return out


def pick_day(lessons: List[Lesson], now: dt.datetime) -> Optional[DayView]:
    """Heute, solange die letzte nicht entfallene Stunde läuft – sonst der nächste Schultag."""
    today = to_untis(now.date())
    now_min = now.hour * 60 + now.minute
    by_date = {}
    for l in lessons:
        if l.date >= today:
            by_date.setdefault(l.date, []).append(l)
    for date in sorted(by_date):
        day = by_date[date]
        if date == today:
            active = [minutes(l.end) for l in day if not l.cancelled]
            end = max(active) if active else max(minutes(l.end) for l in day)
            if now_min >= end:
                continue
        d = from_untis(date)
        diff = (d - now.date()).days
        title = "Heute" if diff == 0 else "Morgen" if diff == 1 else DAY_NAMES[d.weekday()]
        text = d.strftime("%d.%m.%Y") if diff > 6 else f"{DAY_SHORT[d.weekday()]}, {d:%d.%m.}"
        return DayView(d, diff == 0, title, text, merge(day))
    return None


# --------------------------------------------------------------------------- API
ERRORS = {
    -8500: "Schule nicht gefunden – Schulname prüfen.",
    -8504: "Benutzername oder Passwort falsch.",
    -8520: "Nicht angemeldet (Sitzung abgelaufen).",
    -8509: "Keine Berechtigung für diesen Stundenplan. Ggf. eine Klasse eintragen (setup).",
    -7004: "Datum liegt außerhalb des Schuljahres.",
    -8507: "Datum liegt außerhalb des Schuljahres.",
    -6003: "Zu viele Treffer – bitte genauer suchen.",
}


def normalize_server(server: str) -> str:
    s = (server or "").strip()
    if not s:
        return ""
    if "://" not in s:
        s = "https://" + s.lstrip("/")
    u = urllib.parse.urlsplit(s)
    return f"{u.scheme}://{u.netloc}" if u.netloc else ""


def school_from_url(url: str) -> str:
    q = urllib.parse.urlsplit(url if "://" in url else "https://" + url).query
    return (urllib.parse.parse_qs(q).get("school") or [""])[0].strip()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _post(url: str, body: dict, cookie: Optional[str] = None):
    host = urllib.parse.urlsplit(url).hostname or url
    headers = {"Content-Type": "application/json; charset=UTF-8", "Accept": "application/json",
               "User-Agent": USER_AGENT, "Cache-Control": "no-cache", "Pragma": "no-cache",
               "X-Requested-With": "XMLHttpRequest"}
    if cookie:
        headers["Cookie"] = cookie
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    try:
        with _opener.open(req, timeout=20) as r:
            text = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400:
            raise UntisError(0, f"Server leitet um (HTTP {e.code}) – Server und Schulname prüfen.")
        text = e.read().decode("utf-8", "replace")
        if not text.lstrip().startswith("{"):
            raise UntisError(0, f"HTTP-Fehler {e.code} von {host}")
    except (urllib.error.URLError, OSError) as e:
        reason = getattr(e, "reason", e)
        raise UntisError(0, f"Keine Verbindung zu {host} ({reason})")
    try:
        root = json.loads(text)
    except ValueError:
        root = None
    if not isinstance(root, dict):
        raise UntisError(0, "Unerwartete Antwort vom Server (kein JSON) – Server-Adresse prüfen.")
    err = root.get("error")
    if err:
        code = int(err.get("code") or 0)
        raise UntisError(code, ERRORS.get(code, f"WebUntis-Fehler {code}: {err.get('message', '')}"))
    return root.get("result")


def _names(arr):
    short, long_, org, changed = [], [], [], False
    for d in arr or []:
        if not isinstance(d, dict):
            continue
        n, ln = str(d.get("name") or ""), str(d.get("longname") or "")
        if n:
            short.append(n)
        if n or ln:
            long_.append(ln or n)
        if "orgid" in d or d.get("orgname"):
            changed = True
            if d.get("orgname"):
                org.append(str(d["orgname"]))
    return ", ".join(short), ", ".join(long_), ", ".join(org), changed


def parse_lesson(d: dict) -> Optional[Lesson]:
    if not isinstance(d, dict) or not d.get("date"):
        return None
    su, sul, _, _ = _names(d.get("su"))
    te, tel, teo, tec = _names(d.get("te"))
    ro, rol, roo, roc = _names(d.get("ro"))
    if not su:   # Veranstaltung ohne Fach
        su = sul = str(d.get("lstext") or d.get("activityType") or "")
    infos = []
    for k in ("substText", "lstext", "info"):
        v = str(d.get(k) or "").strip()
        if v and v != su and v not in infos:
            infos.append(v)
    return Lesson(int(d["date"]), int(d.get("startTime") or 0), int(d.get("endTime") or 0),
                  su, sul, te, tel, teo, tec, ro, rol, roo, roc,
                  str(d.get("code") or ""), str(d.get("lstype") or ""), " · ".join(infos))


class Client:
    def __init__(self, server: str, school: str):
        self.base = normalize_server(server)
        self.school = (school or "").strip()
        if not self.base:
            raise UntisError(0, "Kein Server eingetragen.")
        if not self.school:
            raise UntisError(0, "Kein Schulname eingetragen.")
        self.session = None
        self.person_id = self.person_type = 0

    def web_url(self):
        return f"{self.base}/WebUntis/?school={urllib.parse.quote(self.school)}"

    def _rpc(self, method, params=None):
        cookie = None
        if self.session:
            b64 = "_" + base64.b64encode(self.school.encode()).decode()
            cookie = f"JSESSIONID={self.session}; schoolname={urllib.parse.quote(b64, safe='')}"
        url = f"{self.base}/WebUntis/jsonrpc.do?school={urllib.parse.quote(self.school)}"
        return _post(url, {"id": CLIENT_ID, "method": method, "params": params or {}, "jsonrpc": "2.0"}, cookie)

    def login(self, user, password):
        if not user:
            raise UntisError(0, "Kein Benutzername eingetragen.")
        res = self._rpc("authenticate", {"user": user, "password": password or "", "client": CLIENT_ID})
        if not isinstance(res, dict) or not res.get("sessionId"):
            raise UntisError(0, "Anmeldung fehlgeschlagen (keine Sitzung erhalten).")
        self.session = res["sessionId"]
        self.person_id = int(res.get("personId") or 0)
        self.person_type = int(res.get("personType") or 0)

    def logout(self):
        if self.session:
            try:
                self._rpc("logout")
            except UntisError:
                pass
            self.session = None

    def timegrid(self):
        out = []
        for d in self._rpc("getTimegridUnits") or []:
            for u in d.get("timeUnits") or []:
                out.append((int(d.get("day") or 0), str(u.get("name") or ""),
                            int(u.get("startTime") or 0), int(u.get("endTime") or 0)))
        return out

    def find_class_id(self, name):
        for k in self._rpc("getKlassen") or []:
            if str(k.get("name", "")).strip().lower() == name.strip().lower():
                return int(k["id"])
        raise UntisError(0, f'Klasse "{name}" nicht gefunden.')

    def timetable(self, el_id, el_type, start: dt.date, end: dt.date):
        fields = ["id", "name", "longname"]
        opts = {"element": {"id": el_id, "type": el_type}, "startDate": to_untis(start), "endDate": to_untis(end),
                "showInfo": True, "showSubstText": True, "showLsText": True, "showBooking": True,
                "showStudentgroup": True, "klasseFields": fields, "roomFields": fields,
                "subjectFields": fields, "teacherFields": fields}
        res = self._rpc("getTimetable", {"options": opts}) or []
        return [l for l in (parse_lesson(x) for x in res) if l]

    def upcoming(self, el_id, el_type, today: dt.date):
        for span in (13, 6, 2, 0):
            try:
                return self.timetable(el_id, el_type, today, today + dt.timedelta(days=span))
            except UntisError as e:
                if e.code not in (-7004, -8507):
                    raise
        return []   # heute außerhalb des Schuljahres (Ferien)


def fetch(cfg: Config, password: str, today: Optional[dt.date] = None) -> List[Lesson]:
    today = today or dt.date.today()
    c = Client(cfg.server, cfg.school)
    c.login(cfg.user, password)
    try:
        el_id, el_type = c.person_id, c.person_type
        if cfg.className.strip():
            el_id, el_type = c.find_class_id(cfg.className), 1
        try:
            lessons = c.upcoming(el_id, el_type, today)
        except UntisError as e:
            if el_type != 1 and (e.code == -8509 or el_type != 5):
                raise UntisError(e.code, f"{e} (Kontotyp {el_type}: bei Eltern-Konten eine Klasse eintragen.)")
            raise
        try:
            grid = c.timegrid()
        except UntisError:
            grid = []
        return apply_timegrid(lessons, grid)
    finally:
        c.logout()


def search_schools(query: str):
    q = (query or "").strip()
    if len(q) < 3:
        raise UntisError(-6003, "Bitte mindestens 3 Zeichen eingeben.")
    body = {"id": f"wu_schulsuche-{int(time.time() * 1000)}", "method": "searchSchool",
            "params": [{"search": q.lower()}], "jsonrpc": "2.0"}
    urls = ([os.environ["STUNDENPLAN_WIDGET_SEARCH_URL"]] if os.environ.get("STUNDENPLAN_WIDGET_SEARCH_URL") else []) + SEARCH_URLS
    last = None
    for url in urls:
        try:
            res = _post(url, body) or {}
            return [s for s in res.get("schools") or [] if isinstance(s, dict)]
        except UntisError as e:
            if e.code != 0:
                raise
            last = e
    raise last or UntisError(0, "Schulsuche nicht erreichbar.")


# --------------------------------------------------------------------------- Speicher
def load_config() -> Config:
    try:
        d = json.loads(CONFIG_FILE.read_text("utf-8"))
        return Config(**{k: v for k, v in d.items() if k in {f.name for f in dataclasses.fields(Config)}})
    except (OSError, ValueError, TypeError):
        return Config()


def save_config(cfg: Config):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(dataclasses.asdict(cfg), indent=2, ensure_ascii=False), "utf-8")


def _secret_tool(*args, data: Optional[str] = None):
    if not shutil.which("secret-tool"):
        return None
    try:
        r = subprocess.run(["secret-tool", *args], input=(data or "").encode(), capture_output=True, timeout=15)
        return r
    except (OSError, subprocess.SubprocessError):
        return None


def store_password(cfg: Config, password: str) -> str:
    """Speichert das Passwort im Schlüsselbund (secret-tool), sonst in einer Datei (0600)."""
    r = _secret_tool("store", f"--label=Stundenplan-Widget ({cfg.user})", "service", APP, "account", cfg.secret_key,
                     data=password)
    if r is not None and r.returncode == 0:
        if SECRET_FILE.exists():
            SECRET_FILE.unlink()
        return "im Schlüsselbund (libsecret)"
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    fd = os.open(SECRET_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"key": cfg.secret_key, "password": password}, f)
    os.chmod(SECRET_FILE, 0o600)
    return f"in {SECRET_FILE} (unverschlüsselt, nur für deinen Benutzer lesbar)"


def load_password(cfg: Config) -> str:
    if SECRET_FILE.exists():
        try:
            d = json.loads(SECRET_FILE.read_text("utf-8"))
            if d.get("key") == cfg.secret_key:
                return d.get("password", "")
        except (OSError, ValueError):
            pass
    r = _secret_tool("lookup", "service", APP, "account", cfg.secret_key)
    if r is not None and r.returncode == 0:
        return r.stdout.decode("utf-8").rstrip("\n")
    return ""


def load_state(cfg: Config) -> dict:
    try:
        s = json.loads(STATE_FILE.read_text("utf-8"))
        if s.get("key") == cfg.cache_key:
            s["lessons"] = [Lesson(**l) for l in s.get("lessons", [])]
            return s
    except (OSError, ValueError, TypeError):
        pass
    return {"key": cfg.cache_key, "lessons": [], "fetchedAt": 0, "error": None, "errorCode": 0}


def save_state(state: dict):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out = dict(state, lessons=[dataclasses.asdict(l) for l in state["lessons"]])
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False), "utf-8")
    tmp.replace(STATE_FILE)


def refresh(cfg: Config) -> dict:
    state = load_state(cfg)
    try:
        state.update(lessons=fetch(cfg, load_password(cfg)), fetchedAt=time.time(), error=None, errorCode=0)
    except UntisError as e:
        state.update(error=str(e), errorCode=e.code)
    except Exception as e:  # noqa: BLE001 – Fehler im Widget anzeigen statt abstürzen
        state.update(error=f"{type(e).__name__}: {e}", errorCode=0)
    save_state(state)
    return state


def _lock_active() -> bool:
    try:
        return time.time() - LOCK_FILE.stat().st_mtime < 120
    except OSError:
        return False


def locked_refresh(cfg: Config, force=False) -> Optional[dict]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if _lock_active() and not force:
        return None
    LOCK_FILE.write_text(str(os.getpid()))
    try:
        return refresh(cfg)
    finally:
        try:
            LOCK_FILE.unlink()
        except OSError:
            pass


def now() -> dt.datetime:
    fake = os.environ.get("STUNDENPLAN_NOW")   # für Tests, z. B. "2026-11-30 10:40"
    return dt.datetime.strptime(fake, "%Y-%m-%d %H:%M") if fake else dt.datetime.now()


def needs_refresh(cfg: Config, state: dict) -> bool:
    if state.get("errorCode") in (-8504, -8500):   # falsche Zugangsdaten: keine Kontosperre riskieren
        return False
    age = time.time() - (state.get("fetchedAt") or 0)
    stale_day = state.get("fetchedAt") and dt.date.fromtimestamp(state["fetchedAt"]) != dt.date.today()
    retry = 5 * 60 if state.get("error") else cfg.refreshMinutes * 60
    return age >= max(retry, 60) or bool(stale_day)


# --------------------------------------------------------------------------- Ausgabe
def _cut(s: str, n: int) -> str:
    return s if len(s) <= n else s[: max(1, n - 1)].rstrip() + "…"


def _texts(cfg: Config, l: Lesson):
    subject = (l.subject or l.subjectLong) if cfg.shortNames else (l.subjectLong or l.subject)
    parts = []
    if cfg.showTeacher:
        t = (l.teacher or l.teacherLong) if cfg.shortNames else (l.teacherLong or l.teacher)
        if l.teacherChanged and l.teacherOrg:
            t = (t + " " if t else "") + "statt " + l.teacherOrg
        if t:
            parts.append(t)
    if l.roomChanged and l.roomOrg:
        parts.append("Raum statt " + l.roomOrg)
    if l.info:
        parts.append(l.info)
    tag = ("Entfall" if l.cancelled else "Prüfung" if l.exam else "Vertretung" if l.teacherChanged
           else "Raum" if l.roomChanged else "Änderung" if l.irregular else "")
    period = l.periodFrom if not l.periodTo or l.periodTo == l.periodFrom else f"{l.periodFrom}–{l.periodTo}"
    return subject, " · ".join(parts), tag, period, (l.room or l.roomLong)


def render_conky(cfg: Config, state: dict, t: dt.datetime, font="DejaVu Sans", width=320, loading=False) -> str:
    esc = lambda s: str(s).replace("$", "$$")          # noqa: E731
    bold = lambda size: f"${{font {font}:bold:size={size}}}"   # noqa: E731
    reg = lambda size: f"${{font {font}:size={size}}}"          # noqa: E731
    chars = max(14, (width - 120) // 7)
    view = pick_day(state["lessons"], t) if cfg.complete else None
    out = []
    title, date_text = ("Stundenplan", "") if view is None else (view.title, view.date_text)
    out.append(f"{bold(15)}${{color}}{esc(title)}${{font}}${{alignr}}{reg(10)}${{color1}}{esc(date_text)}${{font}}${{color}}")
    out.append("${voffset -4}${color1}${hr 1}${color}${voffset 2}")
    if not cfg.complete:
        out.append("${color1}Noch nicht eingerichtet. Im Terminal:")
        out.append("${color}  stundenplan.py setup")
    elif view is None:
        msg = "Keine Stunden in den nächsten zwei Wochen." if state.get("fetchedAt") else "Lade Stundenplan …"
        out.append("${color1}" + esc(msg))
    else:
        grid = any(l.periodFrom for l in view.lessons)
        xt, xs = (46, 94) if grid else (12, 60)
        now_min = t.hour * 60 + t.minute
        for l in view.lessons:
            subject, detail, tag, period, room = _texts(cfg, l)
            is_now = view.is_today and minutes(l.start) <= now_min < minutes(l.end)
            past = view.is_today and now_min >= minutes(l.end)
            faded = past or l.cancelled
            fg = "${color6}" if faded else "${color}"
            mu = "${color6}" if faded else "${color1}"
            bar = ("${color2}" if l.cancelled else "${color5}" if l.exam else "${color3}" if l.changed
                   else "${color4}" if is_now else "")
            marker = f"{bar}▍" if bar else " "
            room_col = "${color3}" if l.roomChanged and not l.cancelled else mu
            tm = "${color4}" if is_now else mu
            if l.cancelled:
                subject = "✗ " + subject
            line1 = (f"${{goto 0}}{marker}${{goto 10}}{bold(10)}{mu}{esc(period)}${{font}}" if grid else f"${{goto 0}}{marker}")
            line1 += (f"${{goto {xt}}}{reg(9)}{tm}{hhmm(l.start)}${{font}}"
                      f"${{goto {xs}}}{bold(10)}{'${color2}' if l.cancelled else fg}{esc(_cut(subject, chars))}${{font}}"
                      f"${{alignr}}{room_col}{esc(_cut(room, 10))}")
            tag_col = "${color2}" if l.cancelled else "${color5}" if l.exam else "${color3}"
            det_col = "${color3}" if l.changed and not l.cancelled and not past else mu
            line2 = (f"${{goto 0}}{marker}${{goto {xt}}}{reg(9)}{tm}{hhmm(l.end)}"
                     f"${{goto {xs}}}{det_col}{esc(_cut(detail, chars + 4 - (len(tag) + 3 if tag else 0)))}"
                     + (f"${{alignr}}{tag_col}{esc(tag)}" if tag else "") + "${font}")
            out.append(line1 + "${color}")
            out.append(line2 + "${color}${voffset 3}")
    if state.get("error") and not loading:
        for i, ln in enumerate(textwrap.wrap("⚠ " + state["error"], chars + 14)[:3]):
            out.append(f"{reg(9)}${{color2}}{esc(ln)}${{font}}${{color}}")
    status = "Aktualisiere …" if loading else ""
    if not status and state.get("fetchedAt"):
        f = dt.datetime.fromtimestamp(state["fetchedAt"])
        status = "Stand " + f.strftime("%H:%M" if f.date() == dt.date.today() else "%d.%m. %H:%M")
    if status:
        out.append(f"${{alignr}}{reg(8)}${{color1}}{esc(status)}${{font}}${{color}}")
    return "\n".join(out)


def render_text(cfg: Config, state: dict, t: dt.datetime) -> str:
    view = pick_day(state["lessons"], t) if cfg.complete else None
    if not cfg.complete:
        return "Noch nicht eingerichtet: stundenplan.py setup"
    lines = []
    if view is None:
        lines.append("Keine Stunden in den nächsten zwei Wochen." if state.get("fetchedAt") else "Noch keine Daten.")
    else:
        lines.append(f"{view.title} – {view.date_text}")
        for l in view.lessons:
            subject, detail, tag, period, room = _texts(cfg, l)
            mark = "✗" if l.cancelled else "!" if l.changed or l.exam else " "
            lines.append(f"{mark} {period:>4}  {hhmm(l.start)}–{hhmm(l.end)}  {subject:<20} {room:<8} {tag}")
            if detail:
                lines.append(f"{'':21}{detail}")
    if state.get("error"):
        lines.append("Fehler: " + state["error"])
    return "\n".join(lines)


# --------------------------------------------------------------------------- Befehle
def _ask(prompt: str, default: str = "") -> str:
    v = input(f"{prompt}{f' [{default}]' if default else ''}: ").strip()
    return v or default


def cmd_setup(_args):
    cfg = load_config()
    print("Einrichtung stundenplan-widget (WebUntis). Enter übernimmt den Wert in Klammern.\n")
    q = _ask("Schule suchen (Name oder Ort; leer lassen, um den Server selbst einzugeben)")
    if q:
        try:
            schools = search_schools(q)
        except UntisError as e:
            print(f"  {e}")
            schools = []
        for i, s in enumerate(schools[:20], 1):
            print(f"  {i:2}) {s.get('displayName', '')} – {s.get('address', '')}")
        if schools:
            pick = _ask("Nummer der Schule (leer = selbst eingeben)")
            if pick.isdigit() and 1 <= int(pick) <= len(schools):
                s = schools[int(pick) - 1]
                cfg.server = (normalize_server(s.get("serverUrl") or "") or s.get("server", "")).replace("https://", "")
                cfg.school = s.get("loginName", "")
    raw = _ask("Server (z. B. nessa.webuntis.com oder Adresse der WebUntis-Anmeldeseite)", cfg.server)
    if school_from_url(raw):
        cfg.school = school_from_url(raw)
    cfg.server = normalize_server(raw).replace("https://", "")
    cfg.school = _ask("Schulname (Login-Name der Schule)", cfg.school)
    cfg.user = _ask("Benutzername", cfg.user)
    pw = getpass.getpass("Passwort (Eingabe unsichtbar; leer = bisheriges behalten): ") or load_password(cfg)
    cfg.className = _ask("Klasse (optional, leer = eigener Stundenplan; '-' = löschen)", cfg.className)
    if cfg.className == "-":
        cfg.className = ""
    cfg.shortNames = _ask("Kürzel statt Namen anzeigen? (j/n)", "j" if cfg.shortNames else "n").lower().startswith("j")
    cfg.showTeacher = _ask("Lehrkraft anzeigen? (j/n)", "j" if cfg.showTeacher else "n").lower().startswith("j")
    mins = _ask("Aktualisieren alle … Minuten", str(cfg.refreshMinutes))
    cfg.refreshMinutes = max(5, int(mins)) if mins.isdigit() else 30
    print("\nTeste Verbindung …")
    try:
        lessons = fetch(cfg, pw)
        v = pick_day(lessons, now())
        print("  OK – " + (f"angezeigt wird {v.title} ({v.date_text}) mit {len(v.lessons)} Einträgen."
                           if v else "keine Stunden in den nächsten zwei Wochen."))
    except UntisError as e:
        print(f"  Fehler: {e}")
        if _ask("Trotzdem speichern? (j/n)", "n").lower() != "j":
            return 1
        lessons = None
    save_config(cfg)
    print("Passwort gespeichert " + store_password(cfg, pw) + ".")
    state = load_state(cfg)
    if lessons is not None:
        state.update(lessons=lessons, fetchedAt=time.time(), error=None, errorCode=0)
    else:
        state.update(lessons=[], fetchedAt=0, error=None, errorCode=0)
    save_state(state)
    print(f"Einstellungen: {CONFIG_FILE}\nFertig.")
    return 0


def cmd_show(_args):
    cfg = load_config()
    state = load_state(cfg)
    if cfg.complete and needs_refresh(cfg, state):
        state = locked_refresh(cfg) or state
    print(render_text(cfg, state, now()))
    return 0


def cmd_refresh(args):
    cfg = load_config()
    if not cfg.complete:
        print("Noch nicht eingerichtet: stundenplan.py setup", file=sys.stderr)
        return 1
    state = locked_refresh(cfg, force=True)
    if not args.quiet:
        print(state["error"] if state and state.get("error") else "OK")
    return 0 if state and not state.get("error") else 1


def cmd_conky(args):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    cfg = load_config()
    state = load_state(cfg)
    loading = _lock_active()
    if cfg.complete and not loading and needs_refresh(cfg, state):
        # im Hintergrund laden, damit Conky nicht hängt; die nächste Ausgabe zeigt den neuen Stand
        try:
            subprocess.Popen([sys.executable, os.path.abspath(__file__), "refresh", "--quiet"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            loading = True
        except OSError:
            pass
    print(render_conky(cfg, state, now(), font=args.font, width=args.width, loading=loading))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Heutiger bzw. nächster Schultag aus WebUntis (inoffiziell).")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup", help="interaktiv einrichten").set_defaults(fn=cmd_setup)
    sub.add_parser("show", help="Tag im Terminal anzeigen").set_defaults(fn=cmd_show)
    r = sub.add_parser("refresh", help="Daten sofort neu laden")
    r.add_argument("--quiet", action="store_true")
    r.set_defaults(fn=cmd_refresh)
    c = sub.add_parser("conky", help="Ausgabe für Conky")
    c.add_argument("--font", default="DejaVu Sans")
    c.add_argument("--width", type=int, default=320)
    c.set_defaults(fn=cmd_conky)
    args = p.parse_args(argv)
    try:
        return args.fn(args)
    except (KeyboardInterrupt, EOFError):
        print()
        return 130


if __name__ == "__main__":
    sys.exit(main())
