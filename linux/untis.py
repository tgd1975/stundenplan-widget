"""stundenplan-widget – gemeinsamer Datenkern (Referenzimplementierung).

Holt aus WebUntis Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten
und Mitteilungen – für Schülerkonten und für Eltern-Konten mit mehreren Kindern – und
baut daraus die Übersicht. Die Fassungen für Android (Kotlin), iPhone und Mac (Swift) und
Windows (C#) setzen dieselben Regeln um; Änderungen an der Logik bitte dort nachziehen.
Die Texte stehen in texte.py (erzeugt aus gemeinsam/texte.json, nicht von Hand ändern).

Schnittstellen:
- JSON-RPC  /WebUntis/jsonrpc.do              Anmeldung, Stundenplan, Zeitraster, Klassenbucheinträge
- REST      /WebUntis/api/rest/view/v1/...    Kinder, Hausübungen, Tests, Mitteilungen (Bearer-Token)
- alt       /WebUntis/api/...                 Rückfall für Hausübungen/Tests, Abwesenheiten, Nachrichten des Tages

Nur Python-Standardbibliothek. Ein eigenes Projekt, nicht von Untis.
"""
import base64
import collections
import dataclasses
import datetime as dt
import decimal
import html
import http.client
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, List, Optional, Tuple

import texte

CLIENT_ID = "StundenplanWidget"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) StundenplanWidget/2.0"
SEARCH_URLS = ["https://schoolsearch.webuntis.com/schoolquery2", "https://mobile.webuntis.com/ms/schoolquery2"]

DAY_NAMES = list(texte.WOCHENTAGE)
DAY_SHORT = list(texte.WOCHENTAGE_KURZ)

# Bereiche (Teile des Sammel-Widgets, Schlüssel in ChildData.errors). Begriffe wie in WebUntis:
# Klassenbucheinträge und Abwesenheiten sind getrennt; "messages" gilt für den Zugang, nicht ein Kind.
SECTIONS = ("timetable", "homework", "exams", "classreg", "absences", "messages")
SECTION_TITLES = {"timetable": texte.BEREICH_STUNDENPLAN, "homework": texte.BEREICH_HAUSUEBUNGEN,
                  "exams": texte.BEREICH_TESTS, "classreg": texte.BEREICH_KLASSENBUCH,
                  "absences": texte.BEREICH_ABWESENHEITEN, "messages": texte.BEREICH_MITTEILUNGEN}

# Sammelwidget als Liste: der Stundenplan vollständig, jeder andere Bereich höchstens LIST_LIMIT Einträge, dann
# „+ N weitere“. Dieselbe Regel in Kotlin, Swift und C# (Rules.listCut / Rules.moreText), geprüft am selben Beispiel.
LIST_LIMIT = 3


def list_cut(section: str, count: int) -> Tuple[int, int]:
    """(gezeigt, weitere) für einen Bereich mit count Einträgen in der Liste des Sammelwidgets."""
    count = max(0, count)
    if section == "timetable":
        return count, 0
    shown = min(count, LIST_LIMIT)
    return shown, count - shown


def more_text(more: int) -> str:
    return texte.weitere_n(more)


# Zeiträume (Tage relativ zu heute)
TIMETABLE_DAYS = 13
HOMEWORK_FROM, HOMEWORK_TO = -7, 28
EXAMS_TO = 42
CLASSREG_FROM = -60


# =========================================================================== Modell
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
    classId: int = 0
    className: str = ""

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
class Homework:
    id: int
    subject: str
    dueDate: int              # yyyymmdd
    date: int = 0             # aufgegeben am
    text: str = ""
    remark: str = ""
    completed: bool = False


@dataclasses.dataclass
class Exam:
    id: int
    date: int
    start: int = 0
    end: int = 0
    subject: str = ""
    kind: str = ""            # z. B. "Schularbeit", "Test"
    name: str = ""
    text: str = ""
    rooms: str = ""
    teachers: str = ""


@dataclasses.dataclass
class ClassregItem:
    kind: str                 # "absence", "late", "entry"
    date: int
    start: int = 0
    end: int = 0
    endDate: int = 0
    title: str = ""           # Grund / Kategorie
    text: str = ""
    subject: str = ""
    status: str = ""          # "entschuldigt", "offen", … (nur Abwesenheiten)
    excused: Optional[bool] = None


@dataclasses.dataclass
class Message:
    id: int
    kind: str                 # "message" (Mitteilung) oder "news" (Nachricht des Tages)
    date: int = 0
    time: int = 0
    subject: str = ""
    sender: str = ""
    preview: str = ""
    unread: bool = False


@dataclasses.dataclass
class Child:
    id: int                   # Schüler-ID in WebUntis
    name: str
    classId: int = 0
    className: str = ""


@dataclasses.dataclass
class ChildData:
    child: Child
    lessons: List[Lesson] = dataclasses.field(default_factory=list)
    homework: List[Homework] = dataclasses.field(default_factory=list)
    exams: List[Exam] = dataclasses.field(default_factory=list)
    classreg: List[ClassregItem] = dataclasses.field(default_factory=list)
    errors: Dict[str, str] = dataclasses.field(default_factory=dict)   # Bereich → Fehlermeldung (Anzeige)
    errorsReport: Dict[str, str] = dataclasses.field(default_factory=dict)   # Bereich → fester Text für die Diagnose


@dataclasses.dataclass
class AccountData:
    children: List[ChildData] = dataclasses.field(default_factory=list)
    messages: List[Message] = dataclasses.field(default_factory=list)
    messagesError: str = ""
    messagesErrorReport: str = ""   # fester Text für die Diagnose
    fetchedAt: float = 0
    error: str = ""           # Kontofehler (Anmeldung, Netz)
    errorCode: int = 0
    serverVersion: str = ""   # WebUntis-Version der Schule („2027.5.4“), leer = unbekannt


ENUM_RE = re.compile(r"[A-Za-z0-9_-]{1,40}")   # ein Aufzählungswert: ohne Leerzeichen, höchstens 40 Zeichen


def enum_or(v, default: str = "") -> str:
    """Den Wert nur zurückgeben, wenn er ein Aufzählungswert ist (SI-7: nie freier Text vom Server)."""
    return v if isinstance(v, str) and ENUM_RE.fullmatch(v) else default


def webuntis_fehlertext(code, meldung) -> str:
    """Anzeigetext eines unbekannten WebUntis-Fehlers; ohne Meldung des Servers ohne Doppelpunkt."""
    return texte.fehler_webuntis_code(code, meldung) if meldung else texte.fehler_webuntis_code_ohne_meldung(code)


class UntisError(Exception):
    """message wird im Widget angezeigt, fixed steht in der Diagnose (SI-7): ein fester Text ohne Werte aus
    dem Zugang (Server, Schule, Benutzer, Klasse) und ohne Text vom Server. Enthält message nichts
    Veränderliches, bleibt fixed leer und gilt als message; sonst muss fixed angegeben werden."""

    def __init__(self, code: int, message: str, fixed: Optional[str] = None, connection: bool = False,
                 account: bool = False, unexpected: bool = False):
        super().__init__(message)
        self.code = code
        self.fixed = message if fixed is None else fixed
        self.connection = connection   # keine Antwort, Zeitüberschreitung oder 5xx: die letzten Daten bleiben (RFE-1)
        self.account = account         # Fehler des ganzen Zugangs (Anmeldung), nicht eines Bereichs
        self.unexpected = unexpected   # die Antwort ließ sich nicht lesen (Aufbau anders als erwartet), kein Netz-/Rechtefehler

    def report(self) -> str:
        return f"{self.code}: {self.fixed}"


# =========================================================================== Hilfen
def minutes(hmm: int) -> int: return hmm // 100 * 60 + hmm % 100
def hhmm(hmm: int) -> str: return f"{hmm // 100:02d}:{hmm % 100:02d}"
def to_untis(d: dt.date) -> int: return d.year * 10000 + d.month * 100 + d.day
def from_untis(i: int) -> dt.date: return dt.date(i // 10000, i // 100 % 100, i % 100)


def valid_date(i: int) -> bool:
    """Ist yyyymmdd ein Tag im Kalender? (20261345 nicht – damit rechnet nichts weiter.)"""
    try:
        from_untis(i)
        return True
    except ValueError:
        return False


def parse_date(v) -> int:
    """Beliebige WebUntis-Datumsangabe → yyyymmdd (0 = unbekannt, auch ein Tag, den es nicht gibt).
    Akzeptiert 20261207, "20261207", "2026-12-07", "2026-12-07T08:00[:00][Z|+01:00]"."""
    if v is None or v == "":
        return 0
    if isinstance(v, (int, float)):
        try:
            n = int(v)
        except (ValueError, OverflowError):   # NaN, Infinity
            return 0
        return n if 19000101 <= n <= 29991231 and valid_date(n) else 0
    s = str(v).strip()
    m = re.match(r"^(\d{4})-?(\d{2})-?(\d{2})", s)
    n = int(m.group(1) + m.group(2) + m.group(3)) if m else 0
    return n if valid_date(n) else 0


def parse_time(v) -> int:
    """Uhrzeit → hmm (z. B. 745). Akzeptiert 745, "0745", "07:45", "2026-12-07T07:45"."""
    if v is None or v == "":
        return 0
    if isinstance(v, (int, float)):
        try:
            return int(v)
        except (ValueError, OverflowError):   # NaN, Infinity
            return 0
    s = str(v)
    m = re.search(r"T(\d{2}):(\d{2})", s) or re.match(r"^(\d{1,2}):(\d{2})", s)
    if m:
        return int(m.group(1)) * 100 + int(m.group(2))
    return int(s) if s.isdigit() else 0


def strip_html(s: str) -> str:
    s = re.sub(r"<br\s*/?>|</p>|</div>|</li>", "\n", s or "", flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"[ \t]+", " ", html.unescape(s)).strip()


def day_label(d: int, today: dt.date) -> str:
    """'heute', 'morgen', 'gestern' oder 'Mo 07.12.'."""
    if not d:
        return ""
    day = from_untis(d)
    diff = (day - today).days
    if diff == 0:
        return texte.RELATIV_HEUTE
    if diff == 1:
        return texte.RELATIV_MORGEN
    if diff == -1:
        return texte.RELATIV_GESTERN
    return f"{DAY_SHORT[day.weekday()]} {day:%d.%m.}"


def first_name(name: str) -> str:
    """Der erste Teil eines Namens; bei leerem Namen ""."""
    parts = (name or "").split()
    return parts[0] if parts else ""


UNEXPECTED = texte.FEHLER_UNERWARTET_KURZ   # fester Text für jede Antwort, aus der sich nichts lesen lässt


def unexpected() -> "UntisError":
    return UntisError(0, UNEXPECTED, unexpected=True)


def with_version(err: "UntisError", version: str) -> "UntisError":
    """Eine unerwartete Antwort nennt die WebUntis-Version, mit der sie nicht geprüft ist (Anzeige). Der feste Text der
    Diagnose bleibt wie er ist (SI-7: nichts vom Server); ohne bekannte Version und bei jedem anderen Fehler bleibt
    alles beim Alten."""
    if not err.unexpected or not version:
        return err
    out = UntisError(err.code, texte.fehler_unerwartet_version(version), err.fixed, err.connection, err.account,
                     unexpected=True)
    return out


def guarded(fn, *args):
    """Ein Bereich in einem Aufruf: (Ergebnis, None) oder (None, Fehler des Bereichs). Fehler des Zugangs (account)
    gehen weiter; jede andere Ausnahme beim Auslesen ist ein Fehler des Bereichs mit festem Text (RFB-3)."""
    try:
        return fn(*args), None
    except UntisError as e:
        if e.account:
            raise
        return None, e
    except Exception:  # noqa: BLE001 – eine unerwartete Antwort darf nicht den ganzen Zugang beenden
        return None, unexpected()


def name_of(obj, *keys) -> str:
    if isinstance(obj, dict):
        for k in keys:
            if obj.get(k):
                return str(obj[k])
    return str(obj) if isinstance(obj, str) else ""


def join_names(arr, *keys) -> str:
    return ", ".join(n for n in (name_of(x, *keys) for x in (arr or [])) if n)


def normalize_server(server: str) -> str:
    s = (server or "").strip()
    if not s:
        return ""
    if "://" not in s:
        s = "https://" + s.lstrip("/")
    u = urllib.parse.urlsplit(s)
    return f"{u.scheme}://{u.netloc}" if u.netloc else ""


# SI-5 (docs/entwicklung/sicherheit.md): nur HTTPS. Einzige Ausnahme ist der Mock-Server
# tools/mock_untis.py auf dem eigenen Rechner – und die gibt es nur in den Tests: sie ersetzen url_allowed.
# Im ausgelieferten Code gibt es dafür keinen Schalter, keine Einstellung und keine Umgebungsvariable (RFB-15).
HTTPS_ONLY = texte.FEHLER_NUR_HTTPS


def url_allowed(url: str) -> bool:
    p = urllib.parse.urlsplit(url)
    return p.scheme == "https"


def school_from_url(url: str) -> str:
    q = urllib.parse.urlsplit(url if "://" in url else "https://" + url).query
    return (urllib.parse.parse_qs(q).get("school") or [""])[0].strip()


# =========================================================================== Stundenplan-Logik
def apply_timegrid(lessons: List[Lesson], grid: list) -> List[Lesson]:
    """Stundennummern zuordnen. grid: [(tag 1=So…7=Sa, name, start, ende)]."""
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


@dataclasses.dataclass
class DayView:
    date: dt.date
    is_today: bool
    title: str
    date_text: str
    lessons: List[Lesson]


def pick_day(lessons: List[Lesson], now: dt.datetime) -> Optional[DayView]:
    """Heute, solange die letzte nicht entfallene Stunde läuft – sonst der nächste Schultag."""
    today = to_untis(now.date())
    now_min = now.hour * 60 + now.minute
    by_date: Dict[int, List[Lesson]] = {}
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
        title = texte.TAGTITEL_HEUTE if diff == 0 else texte.TAGTITEL_MORGEN if diff == 1 else DAY_NAMES[d.weekday()]
        text = d.strftime("%d.%m.%Y") if diff > 6 else f"{DAY_SHORT[d.weekday()]}, {d:%d.%m.}"
        return DayView(d, diff == 0, title, text, merge(day))
    return None


def lesson_focus(lessons: List[Lesson], now: dt.datetime) -> int:
    """Welche Stunde bei knappem Platz oben stehen soll (Index in `DayView.lessons`): am heutigen Tag die laufende, in einer
    Pause die nächste, vor Beginn die erste; nach der letzten Stunde und an jedem anderen Tag die erste (alles wie sonst)."""
    today, now_min = to_untis(now.date()), now.hour * 60 + now.minute
    for i, l in enumerate(lessons):
        if l.date == today and now_min < minutes(l.end):
            return i   # die erste, die noch nicht zu Ende ist: laufend, sonst die nächste
    return 0


def first_visible(lessons: List[Lesson], now: dt.datetime, capacity: int) -> int:
    """Erste gezeigte Stunde, wenn nur `capacity` Stunden passen: `lesson_focus` oben, aber nie weiter, als dass die letzte
    Stunde noch unten steht (wie ein Scrollen bis zum Ende der Liste); passt alles, 0."""
    n = len(lessons)
    if capacity <= 0 or n <= capacity:
        return 0
    return min(lesson_focus(lessons, now), n - capacity)


def lesson_tag(l: Lesson) -> str:
    return (texte.TAG_ENTFALL if l.cancelled else texte.TAG_PRUEFUNG if l.exam
            else texte.TAG_VERTRETUNG if l.teacherChanged else texte.TAG_RAUMAENDERUNG if l.roomChanged
            else texte.TAG_AENDERUNG if l.irregular else "")


def lesson_subject(l: Lesson, short_names: bool) -> str:
    """Fach einer Stunde: kurz („M“) oder lang („Mathematik“), jeweils mit dem anderen als Ersatz."""
    return (l.subject or l.subjectLong) if short_names else (l.subjectLong or l.subject)


@dataclasses.dataclass
class CompactLine:
    """Die eine Zeile einer Stunde in der kompakten Sicht (Einstellung „Kompakt – eine Zeile je Stunde“, docs/gestaltung):
    Nummer, Uhrzeit „von–bis“ nebeneinander, Fach, Raum, bei einer Änderung die Status-Pill. Die zweite Zeile (Lehrkraft,
    „statt …“, Info) fällt weg. Farben als Name des Tokens: "" (keine), cancel, change, exam, accent."""
    period: str = ""          # Stundennummer, auch „1.–2.“; "" = keine (der Stundenplan hat kein Raster)
    time: str = ""            # „08:00–08:45“
    subject: str = ""
    subject_accent: str = ""  # cancel bei Entfall (Fach durchgestrichen)
    strike: bool = False      # Entfall: Fach durchgestrichen
    room: str = ""
    room_accent: str = ""     # change bei geändertem Raum, außer bei Entfall
    pill: str = ""            # Entfall, Vertretung, Raum (kurz), Prüfung, Änderung – oder ""
    pill_accent: str = ""     # cancel, exam oder change
    bar: str = ""             # Statusbalken: cancel, exam, change, accent (laufende Stunde) oder ""
    current: bool = False     # laufende Stunde (Hervorhebung)
    faded: bool = False       # vergangen oder entfallen: der Rest der Zeile in faded


def compact_line(l: Lesson, now: dt.datetime, short_names: bool = False, grid: bool = True) -> CompactLine:
    """Kompakte Zeile einer Stunde (nach `merge`). grid: hat der Tag Stundennummern – sonst entfällt die Spalte.
    Laufend und vergangen gibt es nur am heutigen Tag."""
    now_min = now.hour * 60 + now.minute
    today = l.date == to_untis(now.date())
    current = today and minutes(l.start) <= now_min < minutes(l.end)
    past = today and now_min >= minutes(l.end)
    tag = lesson_tag(l)
    if not grid:
        period = ""
    elif not l.periodTo or l.periodTo == l.periodFrom:
        period = l.periodFrom
    else:
        period = texte.von_bis(l.periodFrom, l.periodTo)
    return CompactLine(
        period=period, time=texte.von_bis(hhmm(l.start), hhmm(l.end)), subject=lesson_subject(l, short_names),
        subject_accent="cancel" if l.cancelled else "", strike=l.cancelled,
        room=l.room or l.roomLong, room_accent="change" if l.roomChanged and not l.cancelled else "",
        pill=texte.STUNDE_MARKE_RAUM_KURZ if tag == texte.TAG_RAUMAENDERUNG else tag,
        pill_accent="cancel" if l.cancelled else "exam" if l.exam else "change" if tag else "",
        bar="cancel" if l.cancelled else "exam" if l.exam else "change" if l.changed else "accent" if current else "",
        current=current, faded=past or l.cancelled)


# =========================================================================== Nächste Stunde
@dataclasses.dataclass
class NextRow:
    """Eine Zeile des Widgets „Nächste Stunde“ (docs/DESIGN.md, Abschnitt „Nächste Stunde“). key: now (Jetzt), pause,
    next (Dann), after (Danach); label ist ihr Text. Farben als Name des Tokens: "" (keine), change."""
    key: str
    label: str = ""
    subject: str = ""        # leer bei der Pause
    teacher: str = ""
    room: str = ""
    room_accent: str = ""    # change bei geändertem Raum, außer bei Entfall
    strike: bool = False     # Entfall: Fach durchgestrichen und rot
    sign: str = ""           # ✗ bei Entfall, ⇄ bei einer Änderung – immer mit dem Wort in `change` (Grundsatz 3)
    change: str = ""         # „Entfall“, „Raum 112 statt 105“, „Vertretung statt MUE“, „Änderung“ (mehrere mit „, “)
    when: str = ""           # „2. Stunde, bis 09:35“, „bis 09:50“, „1. Stunde 07:50“, „morgen 07:50“ – oder ""
    date: int = 0            # yyyymmdd der Stunde (bei der Pause: heute)
    start: int = 0           # hmm: Beginn der Stunde, bei der Pause das Ende (der Beginn der nächsten Stunde)
    end: int = 0             # hmm: Ende der Stunde, bei der Pause 0


@dataclasses.dataclass
class NextView:
    """Was „Nächste Stunde“ zeigt. state: before (vor der Schule), now (in einer Stunde), pause, after (nach der letzten
    Stunde), none (kein Unterricht heute). head: Überschrift bei after und none, sonst "". stand: „Stand 09:12“ (leer ohne
    Abruf), stand_old: ab dem Vortag (die kleinen Formen zeigen es nur dann)."""
    state: str
    head: str = ""
    rows: List[NextRow] = dataclasses.field(default_factory=list)
    stand: str = ""
    stand_old: bool = False


def stand_text(fetched: Optional[dt.datetime], now: dt.datetime) -> Tuple[str, bool]:
    """Der Stand-Text aller Widgets: („Stand 09:12“, ab_dem_Vortag). Heute nur die Uhrzeit, gestern „Stand gestern 16:30“,
    früher „Stand 12.12. 16:30“ (Tage nach dem Kalendertag von `now`, nicht nach 24 Stunden); ohne Abruf ("", False)."""
    if fetched is None:
        return "", False
    diff = (now.date() - fetched.date()).days
    if diff <= 0:
        return texte.status_stand(f"{fetched:%H:%M}"), False
    if diff == 1:
        return texte.status_stand_gestern(f"{fetched:%H:%M}"), True
    return texte.status_stand(f"{fetched:%d.%m. %H:%M}"), True


def _lesson_period(l: Lesson) -> str:
    if not l.periodFrom:
        return ""
    return l.periodFrom if not l.periodTo or l.periodTo == l.periodFrom else texte.von_bis(l.periodFrom, l.periodTo)


def _lesson_change(l: Lesson) -> Tuple[str, str]:
    """(Zeichen, Wort) einer Stunde: Entfall, sonst die Änderungen (Raum, Lehrkraft, sonst „Änderung“); ohne: ("", "")."""
    if l.cancelled:
        return texte.SYMBOL_ENTFALL, texte.TAG_ENTFALL
    parts = []
    if l.roomChanged:
        parts.append(texte.naechste_raum_statt(l.room or l.roomLong, l.roomOrg)
                     if l.roomOrg and l.roomOrg != (l.room or l.roomLong) and (l.room or l.roomLong)
                     else texte.TAG_RAUMAENDERUNG)
    if l.teacherChanged:
        parts.append(texte.naechste_vertretung_statt(l.teacherOrg) if l.teacherOrg else texte.TAG_VERTRETUNG)
    if not parts and l.irregular:
        parts.append(texte.TAG_AENDERUNG)
    return (texte.SYMBOL_AENDERUNG, ", ".join(parts)) if parts else ("", "")


def next_lesson(lessons: List[Lesson], now: dt.datetime, short_names: bool = False,
                fetched: Optional[dt.datetime] = None) -> NextView:
    """Das Widget „Nächste Stunde“: Jetzt, Pause, Dann und Danach aus den Stunden und der Uhrzeit, ohne neuen Abruf.
    Nur Tage mit mindestens einer stattfindenden Stunde zählen als Schultag; der heutige endet mit der letzten
    stattfindenden Stunde (wie `pick_day`). Dann ist die nächste Stunde in der Zeit, auch wenn sie entfällt; Danach die
    folgende desselben Tages – entfällt Dann, die nächste, die stattfindet. fetched: Zeitpunkt des letzten Abrufs."""
    today, now_min = to_untis(now.date()), now.hour * 60 + now.minute
    by_date: Dict[int, List[Lesson]] = {}
    for l in merge([x for x in lessons if x.date >= today]):
        by_date.setdefault(l.date, []).append(l)
    days = [d for d in sorted(by_date) if any(not l.cancelled for l in by_date[d])]
    today_lessons = by_date.get(today, []) if today in days else []
    active = [l for l in today_lessons if not l.cancelled]
    over = bool(active) and now_min >= max(minutes(l.end) for l in active)
    ahead: List[Lesson] = []   # was noch nicht begonnen hat, in der Zeit
    for d in days:
        if d == today and over:
            continue
        ahead += [l for l in by_date[d] if d > today or minutes(l.start) > now_min]
    stand, old = stand_text(fetched, now)

    def row(key: str, label: str, l: Lesson, when: str = "") -> NextRow:
        sign, change = _lesson_change(l)
        teacher = (l.teacher or l.teacherLong) if short_names else (l.teacherLong or l.teacher)
        return NextRow(key, label, lesson_subject(l, short_names), teacher, l.room or l.roomLong,
                       "change" if l.roomChanged and not l.cancelled else "", l.cancelled, sign, change, when, l.date,
                       l.start, l.end)

    def when_ahead(l: Lesson, before: bool) -> str:
        """Wann eine kommende Stunde beginnt, wo das nicht aus dem Zusammenhang folgt: an einem anderen Tag und vor der
        Schule."""
        nr = _lesson_period(l)
        if l.date != today:
            return texte.naechste_tag_beginn(day_label(l.date, now.date()), hhmm(l.start))
        if before:
            return texte.naechste_stunde_beginn(nr, hhmm(l.start)) if nr else hhmm(l.start)
        return ""

    def following(before: bool = False) -> List[NextRow]:
        if not ahead:
            return []
        first = ahead[0]
        out = [row("next", texte.NAECHSTE_DANN, first, when_ahead(first, before))]
        rest = [l for l in ahead[1:] if l.date == first.date]
        second = next((l for l in rest if not l.cancelled), None) if first.cancelled else (rest[0] if rest else None)
        if second:
            out.append(row("after", texte.NAECHSTE_DANACH, second, when_ahead(second, before)))
        return out

    if not today_lessons or over:
        if today_lessons:   # heute war Schule, nun ist sie aus
            return NextView("after", texte.NAECHSTE_SCHLUSS, following(), stand, old)
        if ahead:
            return NextView("none", texte.naechste_keine_stunden_bis(day_label(ahead[0].date, now.date())), following(),
                            stand, old)
        return NextView("none", texte.LEER_STUNDENPLAN, [], stand, old)
    current = next((l for l in active if minutes(l.start) <= now_min < minutes(l.end)), None)
    if current:
        nr = _lesson_period(current)
        until = hhmm(current.end)
        when = texte.naechste_stunde_bis(nr, until) if nr else texte.naechste_bis(until)
        return NextView("now", "", [row("now", texte.NAECHSTE_JETZT, current, when)] + following(), stand, old)
    if now_min < min(minutes(l.start) for l in active):
        return NextView("before", "", following(True), stand, old)
    resume = next(l for l in ahead if not l.cancelled)   # heute läuft noch eine, sonst wäre der Tag aus
    pause = NextRow("pause", texte.NAECHSTE_PAUSE, when=texte.naechste_bis(hhmm(resume.start)), date=today,
                    start=resume.start)
    return NextView("pause", "", [pause] + following(), stand, old)


def next_change(lessons: List[Lesson], now: dt.datetime) -> dt.datetime:
    """Wann sich `next_lesson` das nächste Mal ändert, ohne neue Daten (für Wecker und Timeline-Einträge anderer
    Plattformen): der erste Beginn oder das Ende einer Stunde von heute, nach dem die Zeilen anders sind, sonst
    Mitternacht („heute“ und „morgen“ und „Stand gestern“ wechseln dann). Ein Wechsel gilt ab der vollen Minute."""
    today = now.date()
    midnight = dt.datetime.combine(today + dt.timedelta(days=1), dt.time())
    base = next_lesson(lessons, now)
    marks = sorted({dt.datetime.combine(today, dt.time(h // 100, h % 100)) for l in lessons if l.date == to_untis(today)
                    for h in (l.start, l.end)})
    for at in marks:
        if at > now.replace(second=0, microsecond=0) and at < midnight:
            v = next_lesson(lessons, at)
            if (v.state, v.head, v.rows) != (base.state, base.head, base.rows):
                return at
    return midnight


# =========================================================================== Kind einer Widget-Einstellung
def kid_choice_shown(kid_keys: List[str]) -> bool:
    """Zeigt die Einstellung eines Widgets die Auswahl des Kindes? Nicht bei genau einem Kind über alle Zugänge
    (Schlüssel „konto:schülerId“); bei keinem (noch keine Daten) und bei mehreren schon."""
    return len(kid_keys) != 1


def kid_for_widget(kid_keys: List[str], stored: Optional[str] = None) -> str:
    """Kind eines Widgets: gibt es über alle Zugänge genau ein Kind, ist es dieses – bei jedem Widget, auch wenn „alle“ oder
    ein anderes Kind gespeichert ist (gilt beim Anlegen und bei jeder Anzeige). Sonst das gespeicherte (stored), ohne
    „alle“."""
    if len(kid_keys) == 1:
        return kid_keys[0]
    return stored if stored is not None else "alle"


# =========================================================================== Listen für die Widgets
HOMEWORK_OVERDUE_DAYS = -HOMEWORK_FROM   # so weit zurück zeigt die Einstellung „Überfällige Hausübungen zeigen“ (= der Abruf)


def homework_overdue(h: Homework, today: dt.date) -> bool:
    """Überfällig: nicht erledigt und der Termin liegt vor heute. WebUntis hat dafür kein eigenes Feld (nur `completed`
    und `dueDate`, docs/entwicklung/schnittstellen.md); „überfällig“ ist abgeleitet."""
    return not h.completed and h.dueDate < to_untis(today)


def homework_view(hw: List[Homework], today: dt.date, overdue: bool = False) -> List[Homework]:
    """Offene Hausübungen ab heute (nach Fälligkeit), danach erledigte der nächsten Tage. overdue (Einstellung des
    Widgets): zuerst die überfälligen der letzten HOMEWORK_OVERDUE_DAYS Tage (nicht erledigt, Termin vor heute)."""
    t = to_untis(today)
    first = to_untis(today - dt.timedelta(days=HOMEWORK_OVERDUE_DAYS))
    late = sorted((h for h in hw if overdue and homework_overdue(h, today) and h.dueDate >= first),
                  key=lambda h: (h.dueDate, h.subject))
    open_ = sorted((h for h in hw if not h.completed and h.dueDate >= t), key=lambda h: (h.dueDate, h.subject))
    done = sorted((h for h in hw if h.completed and h.dueDate >= t), key=lambda h: (h.dueDate, h.subject))
    return late + open_ + done


def exams_view(exams: List[Exam], today: dt.date) -> List[Exam]:
    t = to_untis(today)
    return sorted((e for e in exams if e.date >= t), key=lambda e: (e.date, e.start))


def school_week_end(today: dt.date) -> dt.date:
    """Letzter Tag von „dieser Woche“ (Sonntag). Am Samstag und Sonntag zählt schon die kommende Woche."""
    wd = today.weekday()   # Montag = 0
    return today + dt.timedelta(days=6 - wd if wd < 5 else 6 - wd + 7)


def school_friday(today: dt.date) -> dt.date:
    """Der Freitag von „bis Freitag“: der dieser Woche; am Samstag und Sonntag der der kommenden Woche."""
    wd = today.weekday()
    return today + dt.timedelta(days=4 - wd if wd < 5 else 4 - wd + 7)


def exams_week(exams: List[Exam], today: dt.date) -> Tuple[Optional[Exam], int]:
    """Tests in kleiner Größe (Sperrbildschirm, kleine Karte): der nächste Test (wie `exams_view`) und die Zahl der Tests
    dieser Woche, vom heutigen Tag bis Sonntag (`school_week_end`), der nächste mitgezählt. Es zählen Kalendertage: Ferien
    und Feiertage haben keine Sonderregel (liegt nichts in der Woche, ist die Zahl 0)."""
    view = exams_view(exams, today)
    end = to_untis(school_week_end(today))
    return (view[0] if view else None), sum(1 for e in view if e.date <= end)


def homework_soon(hw: List[Homework], today: dt.date, overdue: bool = False) -> Tuple[List[Homework], int]:
    """Hausübungen in kleiner Größe: die noch offenen, die bis morgen fällig sind (wie `homework_view`, mit den überfälligen
    zuerst, wenn overdue), und die Zahl der offenen, die danach bis Freitag (`school_friday`) fällig werden. Erledigte
    zählen nicht. Es zählen Kalendertage, Ferien haben keine Sonderregel. Ist Freitag schon morgen oder vorbei, ist die
    Zahl bis Freitag 0."""
    offen = [h for h in homework_view(hw, today, overdue) if not h.completed]
    morgen, freitag = to_untis(today + dt.timedelta(days=1)), to_untis(school_friday(today))
    return [h for h in offen if h.dueDate <= morgen], sum(1 for h in offen if morgen < h.dueDate <= freitag)


def homework_due_soon(h: Homework, today: dt.date) -> bool:
    """Hausübung, die noch offen und bis morgen fällig ist (orange hervorgehoben)."""
    return not h.completed and h.dueDate <= to_untis(today + dt.timedelta(days=1))


def homework_accent(h: Homework, today: dt.date) -> str:
    """Farbe einer Hausübung in der Liste: überfällig cancel (rot), bis morgen fällig change (orange), sonst keine."""
    return "cancel" if homework_overdue(h, today) else "change" if homework_due_soon(h, today) else ""


def exam_due_soon(e: Exam, today: dt.date) -> bool:
    """Test in den nächsten drei Tagen (violett hervorgehoben)."""
    return e.date <= to_untis(today + dt.timedelta(days=3))


def unique_messages(messages: List[Message]) -> List[Message]:
    """Dieselbe Mitteilung aus zwei Zugängen (Art und Nummer gleich) nur einmal; die Reihenfolge bleibt."""
    return list({(m.kind, m.id): m for m in messages}.values())


# Einstellungen je Widget „Entschuldigte ausblenden“ und „Gelesene ausblenden“: nach so vielen Tagen, 0 = nie
HIDE_CHOICES = (3, 7, 14, 0)
HIDE_EXCUSED_DAYS = 7     # Vorgabe bei Abwesenheiten, auch wenn die Einstellung fehlt
HIDE_READ_DAYS = 14       # Vorgabe bei Mitteilungen, auch wenn die Einstellung fehlt


def hide_days(value, default: int) -> int:
    """Gespeicherter Wert einer Einstellung „… ausblenden“; fehlt er oder steht er nicht zur Wahl, gilt die Vorgabe."""
    return value if type(value) is int and value in HIDE_CHOICES else default


def classreg_view(items: List[ClassregItem], today: dt.date, days: int = 30, entries: bool = True,
                  hide_excused: int = 0) -> List[ClassregItem]:
    """Klassenbucheinträge (entries=True) oder Abwesenheiten/Verspätungen der letzten days Tage, neueste zuerst.
    hide_excused (Einstellung des Widgets, 0 = nie): entschuldigte Abwesenheiten und Verspätungen, deren Datum vor
    heute − hide_excused Tagen liegt, fallen weg. Offene, solche ohne Angabe und Klassenbucheinträge bleiben."""
    t = to_untis(today - dt.timedelta(days=days))
    old = to_untis(today - dt.timedelta(days=hide_excused)) if hide_excused and not entries else 0
    return sorted((c for c in items if c.date >= t and (c.kind == "entry") == entries
                   and not (c.excused is True and c.date < old)), key=lambda c: (-c.date, -c.start))


def messages_view(messages: List[Message], today: dt.date, days: int = 30, hide_read: int = 0) -> List[Message]:
    """Nachrichten des Tages zuerst, dann Mitteilungen neueste zuerst: ungelesene immer, gelesene der letzten
    days Tage. Doppelte (gleiche Art und ID, z. B. aus zwei Zugängen derselben Schule) nur einmal.
    hide_read (Einstellung des Widgets, 0 = nie): gelesene Mitteilungen, deren Datum vor heute − hide_read Tagen
    liegt, fallen weg (WebUntis nennt kein Lesedatum). Ungelesene und Nachrichten des Tages bleiben."""
    t = to_untis(today - dt.timedelta(days=days))
    old = to_untis(today - dt.timedelta(days=hide_read)) if hide_read else 0
    seen, out = set(), []
    for m in messages:
        hidden = m.kind == "message" and not m.unread and m.date < old
        if (m.kind == "news" or m.unread or m.date >= t) and not hidden and (m.kind, m.id) not in seen:
            seen.add((m.kind, m.id))
            out.append(m)
    return sorted(out, key=lambda m: (0 if m.kind == "news" else 1, -m.date, -m.time))


@dataclasses.dataclass
class OverviewItem:
    date: int
    time: int
    prio: int                 # 0 = am wichtigsten
    kind: str                 # "news", "message", "cancel", "change", "exam", "homework", "absence", "entry"
    title: str
    detail: str = ""
    child: str = ""


def overview(data: List[ChildData], messages: List[Message], now: dt.datetime, limit: int = 12) -> List[OverviewItem]:
    """Das Wichtigste aller angegebenen Kinder in einer Liste.

    - Nachrichten des Tages (heute) und ungelesene Mitteilungen
    - Stundenplanänderungen heute (noch nicht vorbei) bis +3 Tage
    - Tests heute bis +14 Tage
    - offene Hausübungen, fällig heute bis +3 Tage
    - Klassenbucheinträge und Abwesenheiten der letzten 7 Tage
    Sortierung: Datum der Sache (Vergangenes zuletzt), dann Priorität."""
    today = now.date()
    t = to_untis(today)
    now_min = now.hour * 60 + now.minute
    multi = len(data) > 1
    out: List[OverviewItem] = []
    for m in messages:
        if m.kind == "news" and m.date in (0, t):
            out.append(OverviewItem(t, 0, 0, "news", m.subject, _cut(m.preview, 120)))
        elif m.kind == "message" and m.unread:
            out.append(OverviewItem(t, 0, 1, "message", m.subject, texte.uebersicht_von_absender(m.sender) if m.sender else ""))
    for cd in data:
        who = first_name(cd.child.name) if multi else ""
        horizon = to_untis(today + dt.timedelta(days=3))
        for l in merge(cd.lessons):
            if not (t <= l.date <= horizon) or not (l.cancelled or l.changed):
                continue
            if l.date == t and minutes(l.end) <= now_min:
                continue
            per = (texte.uebersicht_stunde_eine(l.periodFrom) if l.periodFrom == l.periodTo or not l.periodTo
                   else texte.uebersicht_stunde_bereich(l.periodFrom, l.periodTo)) if l.periodFrom else hhmm(l.start)
            detail = lesson_tag(l)
            if l.teacherChanged and l.teacherOrg:
                detail += " " + texte.uebersicht_vertretung_statt(l.teacherLong or l.teacher, l.teacherOrg)
            elif l.roomChanged and l.room:
                detail += " " + (texte.uebersicht_raum_statt(l.room, l.roomOrg) if l.roomOrg and l.roomOrg != l.room
                                 else texte.uebersicht_raum(l.room))
            out.append(OverviewItem(l.date, l.start, 2 if l.cancelled else 3, "cancel" if l.cancelled else "change",
                                    f"{day_label(l.date, today)} {per} {l.subjectLong or l.subject}", detail, who))
        for e in exams_view(cd.exams, today):
            if e.date > to_untis(today + dt.timedelta(days=14)):
                break
            out.append(OverviewItem(e.date, e.start, 2, "exam", f"{e.kind or texte.UEBERSICHT_TEST_VORGABE} {e.subject}".strip(),
                                    f"{day_label(e.date, today)}" + (f", {hhmm(e.start)}" if e.start else "")
                                    + (f" · {e.text}" if e.text else ""), who))
        for h in cd.homework:
            if h.completed or not (t <= h.dueDate <= to_untis(today + dt.timedelta(days=3))):
                continue
            out.append(OverviewItem(h.dueDate, 0, 3, "homework", texte.uebersicht_hausuebung_titel(h.subject).strip(),
                                    texte.uebersicht_hausuebung_detail(day_label(h.dueDate, today), h.text), who))
        for c in cd.classreg:
            if c.date < to_untis(today - dt.timedelta(days=7)):
                continue
            title = {"absence": texte.ABWESENHEIT_ABWESEND,
                     "late": texte.UEBERSICHT_VERSPAETET}.get(c.kind, texte.UEBERSICHT_KLASSENBUCHEINTRAG)
            detail = texte.uebersicht_eintrag_detail(day_label(c.date, today), c.title) \
                + (" " + texte.uebersicht_fach_klammer(c.subject) if c.subject else "")
            if c.kind != "entry" and c.status:
                detail += " " + texte.uebersicht_status(c.status)
            out.append(OverviewItem(c.date, c.start, 4, "entry" if c.kind == "entry" else "absence", title, detail, who))
    # Zukünftiges/Heutiges nach Datum aufsteigend, Vergangenes (Klassenbucheinträge, Abwesenheiten) danach,
    # neueste zuerst
    out.sort(key=lambda i: (0, i.date, i.prio, i.time) if i.date >= t else (1, -i.date, i.prio, i.time))
    return out[:limit]


def _cut(s: str, n: int) -> str:
    s = (s or "").replace("\n", " ")
    return s if len(s) <= n else s[: max(1, n - 1)].rstrip() + "…"


# =========================================================================== HTTP
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def child_summary(cd: "ChildData") -> str:
    """Zeile des Verbindungstests je Kind: Zahl der gefundenen Einträge je Bereich, bei 1 in der Einzahl."""
    entries = sum(c.kind == "entry" for c in cd.classreg)
    zaehlungen = ", ".join((texte.zaehl_stunden(len(cd.lessons)), texte.zaehl_hausuebungen(len(cd.homework)),
                            texte.zaehl_tests(len(cd.exams)), texte.zaehl_klassenbucheintraege(entries),
                            texte.zaehl_abwesenheiten(len(cd.classreg) - entries)))
    return texte.test_kind_zeile(cd.child.name, cd.child.className or texte.TEST_KLASSE_UNBEKANNT, zaehlungen)


def messages_summary(n: int) -> str:
    return texte.zaehl_mitteilungen(n)


def connection_report(data: "AccountData") -> str:
    """Ergebnis des Verbindungstests im Einstellungsfenster, auf allen Plattformen gleich aufgebaut: „Verbindung OK.“,
    je Kind eine Zeile (mit „nicht verfügbar – …“ für gesperrte Bereiche), die Mitteilungen, ein Fehler des Zugangs.
    Bereichsfehler und Servertexte sind Bildschirmtext (SI-7 gilt für Dateien und Protokolle)."""
    text = texte.TEST_VERBINDUNG_OK
    for cd in data.children:
        text += "\n\n" + texte.test_haken(child_summary(cd))
        errors = [texte.setup_bereichsfehler_eintrag(SECTION_TITLES.get(k, k), cd.errors[k])
                  for k in SECTION_TITLES if k in cd.errors]
        errors += [texte.setup_bereichsfehler_eintrag(k, v) for k, v in cd.errors.items() if k not in SECTION_TITLES]
        if errors:
            text += "\n   " + texte.test_nicht_verfuegbar("; ".join(errors))
    text += "\n\n" + (texte.test_mitteilungen_nicht_verfuegbar(data.messagesError) if data.messagesError
                       else texte.test_haken(messages_summary(len(data.messages))))
    text += "\n\n" + (texte.test_webuntis_version(data.serverVersion) if data.serverVersion
                       else texte.TEST_WEBUNTIS_VERSION_UNBEKANNT)
    if data.error:
        text += "\n\n" + texte.fehler_zeile(data.error)
    return text


# Klassenbucheinträge holt zuerst der Web-Abruf (api/classreg/classregevents); getClassregEvents (JSON-RPC) ist nur der
# Rückfall. Antwortet auch der mit -32601 („method not found“), ist das kein Fehler: die Schule gibt die Einträge für
# Apps nur nicht frei – ob es welche gibt, lässt sich so nicht sagen.
CLASSREG_NOT_OFFERED = texte.FEHLER_KLASSENBUCH_NICHT_FREIGEGEBEN

# Die Version steht in den Adressen der Skripte der Startseite (…/WebUntis/static/2027.5.4/…); nur Ziffern und Punkte
# werden übernommen (SI-7: nie freier Text vom Server).
VERSION_RE = re.compile(r"static/([0-9]{4}\.[0-9]{1,4}\.[0-9]{1,4})\b")

RPC_ERRORS = {   # feste Texte (auch für Diagnose und Bericht)
    -8500: texte.RPC_8500,
    -8504: texte.RPC_8504,
    -8520: texte.RPC_8520,
    -8509: texte.RPC_8509,
    -7004: texte.RPC_7004,
    -8507: texte.RPC_8507,
    -6003: texte.RPC_6003,
}
# Was der Nutzer liest: wie die festen Texte, bei -8509 mit dem Hinweis auf die Klasse (RFE-2)
RPC_ERRORS_ANZEIGE = {**RPC_ERRORS, -8509: f"{texte.RPC_8509} {texte.HINWEIS_KLASSE_EINTRAGEN}"}


def _http(method: str, url: str, headers: dict, body: Optional[bytes] = None):
    """Liefert (status, text). Weiterleitungen werden nicht verfolgt (3xx kommt als Status zurück)."""
    if not url_allowed(url):
        raise UntisError(0, HTTPS_ONLY)
    host = urllib.parse.urlsplit(url).hostname or url
    h = {"User-Agent": USER_AGENT, "Cache-Control": "no-cache", "Pragma": "no-cache",
         "X-Requested-With": "XMLHttpRequest"}
    h.update(headers)
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with _opener.open(req, timeout=20) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            text = e.read().decode("utf-8", "replace")
        except OSError:
            text = ""
        finally:
            e.close()   # RFB-21: sonst bleibt die Verbindung bis zur Müllabfuhr offen
        return e.code, text
    except (http.client.InvalidURL, ValueError):
        raise UntisError(0, texte.FEHLER_SERVER_ADRESSE_UNGUELTIG)
    except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
        reason = getattr(e, "reason", e)
        raise UntisError(0, texte.fehler_keine_verbindung(host, reason),
                         texte.fehler_keine_verbindung_kurz(
                             type(reason if isinstance(reason, BaseException) else e).__name__),
                         connection=True)


def _json(text: str, what: str):
    try:
        return json.loads(text)
    except ValueError:
        raise UntisError(0, f"{texte.fehler_kein_json(what)} {texte.HINWEIS_SERVER_PRUEFEN}",   # RFE-2
                         texte.FEHLER_KEIN_JSON_KURZ, unexpected=True)


def json_exakt(text: str):
    """JSON lesen, ohne Zahlen zu runden: Dezimalzahlen und Exponentschreibweise als decimal.Decimal (exakt, auch
    außerhalb von double), Ganzzahlen als int. NaN/Infinity (kein JSON) werden zu Text. Für die Diagnose."""
    return json.loads(text, parse_float=decimal.Decimal, parse_constant=str)


def http_error(status: int, text: str, what: str) -> UntisError:
    code = ""
    try:
        code = json.loads(text).get("errorCode", "")
    except (ValueError, AttributeError):
        pass
    if status == 403:
        return UntisError(403, texte.FEHLER_HTTP_403)
    if status == 404:
        return UntisError(404, texte.FEHLER_HTTP_404)
    if 300 <= status < 400:
        return UntisError(status, texte.fehler_http_umleitung(status))
    kurz = enum_or(code)
    return UntisError(status, texte.fehler_http_mit_code(status, what, code) if code else texte.fehler_http(status, what),
                      texte.fehler_http_mit_code_kurz(status, kurz) if kurz else texte.fehler_http_kurz(status),
                      connection=status >= 500)


def search_schools(query: str, extra_urls: Optional[List[str]] = None) -> List[dict]:
    q = (query or "").strip()
    if len(q) < 3:
        raise UntisError(-6003, texte.FEHLER_SUCHE_ZU_KURZ)
    body = json.dumps({"id": f"wu_schulsuche-{int(time.time() * 1000)}", "method": "searchSchool",
                       "params": [{"search": q.lower()}], "jsonrpc": "2.0"}).encode()
    last = None
    for url in (extra_urls or []) + SEARCH_URLS:
        try:
            status, text = _http("POST", url, {"Content-Type": "application/json", "Accept": "application/json"}, body)
            root = _json(text, "Schulsuche")
            if root.get("error"):
                code = int(root["error"].get("code") or 0)
                raise UntisError(code or -1, RPC_ERRORS.get(code, root["error"].get("message", texte.FEHLER_WEBUNTIS_STANDARD)),
                                 RPC_ERRORS.get(code, texte.FEHLER_WEBUNTIS_KURZ))
            if status >= 400:
                raise http_error(status, text, "Schulsuche")
            return [s for s in (root.get("result") or {}).get("schools") or [] if isinstance(s, dict)]
        except UntisError as e:
            if e.code not in (0,) and not (300 <= e.code < 600):
                raise
            last = e
    raise last or UntisError(0, texte.FEHLER_SUCHE_NICHT_ERREICHBAR)


# =========================================================================== Sitzung
class Session:
    """Eine Anmeldung (JSON-RPC) plus Bearer-Token für die REST-Schnittstelle.
    Wichtig: WebUntis lässt pro Konto nur eine Sitzung zu – deshalb wird die JSON-RPC-Sitzung
    (JSESSIONID) auch für REST verwendet, statt sich ein zweites Mal anzumelden."""

    def __init__(self, server: str, school: str):
        self.base = normalize_server(server)
        self.school = (school or "").strip()
        if not self.base:
            raise UntisError(0, texte.FEHLER_KEIN_SERVER)
        if not url_allowed(self.base):
            raise UntisError(0, HTTPS_ONLY)
        if not self.school:
            raise UntisError(0, texte.FEHLER_KEIN_SCHULNAME)
        self.session_id: Optional[str] = None
        self.person_id = self.person_type = 0
        self.token: Optional[str] = None
        self.tenant_id: Optional[str] = None
        self.app: Optional[dict] = None
        self._user = self._password = ""
        self._relogged = False   # höchstens eine Neuanmeldung je Sitzung (401)
        self.trace: Optional[list] = None   # für "diagnose": [(was, status, json)]

    # ---------------------------------------------------------------- JSON-RPC
    def web_url(self):
        return f"{self.base}/WebUntis/?school={urllib.parse.quote(self.school)}"

    def _cookie(self):
        if not self.session_id:
            return {}
        b64 = "_" + base64.b64encode(self.school.encode()).decode()
        return {"Cookie": f"JSESSIONID={self.session_id}; schoolname={urllib.parse.quote(b64, safe='')}"}

    def rpc(self, method: str, params=None):
        url = f"{self.base}/WebUntis/jsonrpc.do?school={urllib.parse.quote(self.school)}"
        body = json.dumps({"id": CLIENT_ID, "method": method, "params": params if params is not None else {},
                           "jsonrpc": "2.0"}).encode()
        status, text = _http("POST", url, {"Content-Type": "application/json; charset=UTF-8",
                                           "Accept": "application/json", **self._cookie()}, body)
        if 300 <= status < 400:
            raise http_error(status, text, method)
        try:
            root = _json(text, method)
        except UntisError:
            if status >= 500:   # Seite des Servers statt JSON
                raise http_error(status, text, method)
            raise
        if not isinstance(root, dict):
            raise UntisError(0, texte.fehler_unerwartet(method), texte.FEHLER_UNERWARTET_KURZ, unexpected=True)
        if status >= 500 and "result" not in root and "error" not in root:
            raise http_error(status, text, method)
        self._record(f"rpc:{method}", status, root.get("result", root.get("error")), text,
                     lambda r: r.get("result", r.get("error")) if isinstance(r, dict) else r)
        err = root.get("error")
        if err:
            code = int(err.get("code") or 0)
            raise UntisError(code, RPC_ERRORS_ANZEIGE.get(code) or webuntis_fehlertext(code, err.get("message", "")),
                             RPC_ERRORS.get(code, texte.FEHLER_WEBUNTIS_KURZ))
        return root.get("result")

    def server_version(self) -> str:
        """WebUntis-Version der Schule aus der Startseite (ein GET ohne Cookie); „“ = unbekannt. Scheitert der Abruf
        oder steht keine Version darin, ist das kein Fehler."""
        try:
            status, text = _http("GET", self.web_url(), {"Accept": "text/html"})
        except UntisError:
            return ""
        m = VERSION_RE.search(text) if status == 200 else None
        return m.group(1) if m else ""

    def login(self, user: str, password: str):
        if not user:
            raise UntisError(0, texte.FEHLER_KEIN_BENUTZER)
        if not password:   # SI-2: nie mit leerem Passwort anmelden – das zählt beim Server als Fehlversuch
            raise UntisError(0, texte.SCHLUESSEL_KEIN_PASSWORT, texte.SCHLUESSEL_KEIN_PASSWORT_KURZ)
        self._user, self._password = user, password
        res = self.rpc("authenticate", {"user": user, "password": password, "client": CLIENT_ID})
        if not isinstance(res, dict) or not res.get("sessionId"):
            raise UntisError(0, texte.FEHLER_ANMELDUNG)
        self.session_id = res["sessionId"]
        self.person_id = int(res.get("personId") or 0)
        self.person_type = int(res.get("personType") or 0)
        self.token = None

    def logout(self):
        if self.session_id:
            try:
                self.rpc("logout")
            except UntisError:
                pass
        self.session_id = None
        self.token = None

    # ---------------------------------------------------------------- REST
    def _ensure_token(self):
        if self.token:
            return
        status, text = _http("GET", f"{self.base}/WebUntis/api/token/new", {"Accept": "*/*", **self._cookie()})
        tok = text.strip()
        if status != 200 or not tok or tok.startswith("<"):
            raise UntisError(status or 0, texte.FEHLER_REST_TOKEN)
        self.token = tok

    def _ensure_app(self):
        if self.app is None:
            self.app = self.rest("GET", "api/rest/view/v1/app/data", tenant=False)
            self.tenant_id = str(((self.app or {}).get("tenant") or {}).get("id") or "") or None

    def _relogin(self):
        """Sitzung verloren (REST antwortet 401): einmal je Sitzung abmelden und neu anmelden (RFB-1). Scheitert die
        Anmeldung (Passwort geändert, Schule), ist das ein Fehler des Zugangs – kein Bereich versucht es noch einmal."""
        self._relogged = True
        self.logout()
        try:
            self.login(self._user, self._password)
        except UntisError as e:
            e.account = True
            raise

    def rest(self, method: str, path: str, params: Optional[dict] = None, body=None, tenant=True):
        """Aufruf der REST-Schnittstelle. path relativ zu /WebUntis/, z. B. 'api/rest/view/v1/exams'."""
        self._ensure_token()
        if tenant:
            self._ensure_app()
        url = f"{self.base}/WebUntis/{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json, text/plain, */*", **self._cookie()}
        if tenant and self.tenant_id:
            headers["Tenant-Id"] = self.tenant_id
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode()
        status, text = _http(method, url, headers, data)
        if status == 401 and not self._relogged:
            self._relogin()
            return self.rest(method, path, params, body, tenant)
        if status >= 300:
            self._record(path, status, text[:500])
            raise http_error(status, text, path.rsplit("/", 1)[-1])
        result = _json(text, path)
        self._record(path, status, result, text)
        return result

    def legacy(self, path: str, params: dict):
        """Ältere Endpunkte unter /WebUntis/api/… (Sitzungs-Cookie). Liefert das Feld 'data'."""
        url = f"{self.base}/WebUntis/{path}?" + urllib.parse.urlencode(params)
        headers = {"Accept": "application/json", **self._cookie()}
        status, text = _http("GET", url, headers)
        if status >= 300:
            self._record(path, status, text[:500])
            raise http_error(status, text, path.rsplit("/", 1)[-1])
        root = _json(text, path)
        self._record(path, status, root, text)
        if isinstance(root, dict) and isinstance(root.get("data"), dict):
            err = root["data"].get("error")
            if err:
                data_ = err.get("data") if isinstance(err, dict) else None
                mkey = data_.get("messageKey") if isinstance(data_, dict) else None
                key = enum_or(mkey)
                raise UntisError(-1, texte.fehler_webuntis_meldet(mkey or err),
                                 texte.fehler_webuntis_meldet_schluessel_kurz(key) if key
                                 else texte.FEHLER_WEBUNTIS_MELDET_KURZ)
            return root["data"]
        raise UntisError(0, texte.fehler_unerwartet(path), texte.FEHLER_UNERWARTET_KURZ, unexpected=True)

    def _record(self, what, status, payload, text=None, pick=None):
        """Für "diagnose": die Antwort aufzeichnen – aus dem Text noch einmal exakt gelesen (Kennungen dürfen nicht
        gerundet werden), sonst wie übergeben."""
        if self.trace is None:
            return
        if text is not None:
            try:
                exakt = json_exakt(text)
                payload = pick(exakt) if pick else exakt
            except ValueError:
                pass
        self.trace.append((what, status, payload))

    # ---------------------------------------------------------------- Kinder
    @staticmethod
    def _zugangsfehler(e: "UntisError"):
        """Fehler, die die Kinderliste nicht überspringen darf: kein Netz, 5xx, Anmeldung – und ein 401, das auch nach der
        einen Neuanmeldung bleibt (sonst wäre die Liste leer und der Zwischenspeicher überschrieben)."""
        if e.code == 401:
            e.account = True
        if e.connection or e.account:
            raise e

    def children(self) -> List[Child]:
        """Schülerkonto: das Kind selbst. Eltern-Konto: alle verknüpften Kinder."""
        kids: List[Child] = []
        # Kein Weg ist Pflicht: fehlt einer (403, 404, unerwartete Antwort), gilt der nächste. Kein Netz, 5xx und ein
        # Fehler der Anmeldung dagegen sind ein Fehler des Zugangs – sonst wäre die Kinderliste leer und der
        # Zwischenspeicher überschrieben (RFB-2).
        try:
            menu = self.rest("GET", "api/rest/view/v1/timetable/menu") or {}
            for dep in menu.get("dependents") or []:
                r = dep.get("resource") or {}
                if str(dep.get("type", "")).upper() == "STUDENT" and r.get("id"):
                    kids.append(Child(int(r["id"]), name_of(r, "displayName", "longName", "shortName") or texte.kind_name_vorgabe(r['id'])))
            mine = menu.get("myTimetable") or {}
            if not kids and str(mine.get("type", "")).upper() == "STUDENT" and (mine.get("resource") or {}).get("id"):
                r = mine["resource"]
                kids.append(Child(int(r["id"]), name_of(r, "displayName", "longName", "shortName") or texte.kind_name_vorgabe(r['id'])))
        except UntisError as e:
            self._zugangsfehler(e)
        except Exception:  # noqa: BLE001 – unerwartete Antwort: der nächste Weg
            kids = []
        if not kids:
            try:
                self._ensure_app()
                for s in ((self.app or {}).get("user") or {}).get("students") or []:
                    sid = s.get("id") or s.get("personId") or s.get("studentId")
                    if sid:
                        kids.append(Child(int(sid), name_of(s, "displayName", "name", "longName") or texte.kind_name_vorgabe(sid)))
            except UntisError as e:
                self._zugangsfehler(e)
            except Exception:  # noqa: BLE001
                kids = []
        if not kids and self.person_type == 5:
            name = ""
            try:
                self._ensure_app()
                name = name_of(((self.app or {}).get("user") or {}).get("person"), "displayName")
            except UntisError as e:
                self._zugangsfehler(e)
            except Exception:  # noqa: BLE001
                name = ""
            kids.append(Child(self.person_id, name or self._user))
        return kids

    # ---------------------------------------------------------------- Stundenplan
    def timegrid(self):
        out = []
        for d in self.rpc("getTimegridUnits") or []:
            for u in d.get("timeUnits") or []:
                out.append((int(d.get("day") or 0), str(u.get("name") or ""),
                            int(u.get("startTime") or 0), int(u.get("endTime") or 0)))
        return out

    def find_class_id(self, name: str) -> int:
        for k in self.rpc("getKlassen") or []:
            if str(k.get("name", "")).strip().lower() == name.strip().lower():
                return int(k["id"])
        raise UntisError(0, texte.fehler_klasse_nicht_gefunden(name), texte.FEHLER_KLASSE_NICHT_GEFUNDEN_KURZ)

    def timetable(self, el_id: int, el_type: int, start: dt.date, end: dt.date) -> List[Lesson]:
        fields = ["id", "name", "longname"]
        opts = {"element": {"id": el_id, "type": el_type}, "startDate": to_untis(start), "endDate": to_untis(end),
                "showInfo": True, "showSubstText": True, "showLsText": True, "showBooking": True,
                "showStudentgroup": True, "klasseFields": fields, "roomFields": fields,
                "subjectFields": fields, "teacherFields": fields}
        res = self.rpc("getTimetable", {"options": opts}) or []
        if not isinstance(res, list):
            raise unexpected()
        return [l for l in (parse_lesson(x) for x in res) if l]

    def upcoming(self, el_id: int, el_type: int, today: dt.date) -> List[Lesson]:
        for span in (TIMETABLE_DAYS, 6, 2, 0):
            try:
                return self.timetable(el_id, el_type, today, today + dt.timedelta(days=span))
            except UntisError as e:
                if e.code not in (-7004, -8507):
                    raise
        return []

    # ---------------------------------------------------------------- Hausübungen
    def homework(self, child: Child, today: dt.date) -> List[Homework]:
        start, end = today + dt.timedelta(days=HOMEWORK_FROM), today + dt.timedelta(days=HOMEWORK_TO)
        try:
            res = self.rest("POST", "api/rest/view/v1/classreg/homework/list", body={
                "classId": child.classId or None, "teacherId": None, "subjectId": None,
                "dateRange": {"start": start.isoformat(), "end": end.isoformat()}, "dateRangeType": "WEEK"})
            if res and not isinstance(res, dict):
                raise unexpected()
            return [h for h in (parse_homework(x) for x in (res or {}).get("homeworkList") or []) if h]
        except UntisError as e:
            if e.code not in (400, 403, 404, 405):
                raise
        data = self.legacy("api/homeworks/lessons", {"startDate": to_untis(start), "endDate": to_untis(end)})
        subjects = {l.get("id"): name_of(l, "subject", "name") for l in data.get("lessons") or [] if isinstance(l, dict)}
        out = []
        for x in data.get("homeworks") or []:
            h = parse_homework(x)
            if h:
                h.subject = h.subject or subjects.get(x.get("lessonId"), "")
                out.append(h)
        return out

    # ---------------------------------------------------------------- Tests
    def exams(self, child: Child, today: dt.date) -> List[Exam]:
        start, end = today, today + dt.timedelta(days=EXAMS_TO)
        try:
            res = self.rest("GET", "api/rest/view/v1/exams",
                            {"start": start.isoformat(), "end": end.isoformat(), "withDeleted": "false"})
            if res and not isinstance(res, dict):
                raise unexpected()
            out = []
            for x in (res or {}).get("exams") or []:
                if x.get("deleted"):
                    continue
                ids = [s.get("id") for s in x.get("students") or [] if isinstance(s, dict)]
                classes = [c.get("id") for c in x.get("classes") or [] if isinstance(c, dict)]
                if ids and child.id not in ids:
                    continue
                if not ids and classes and child.classId and child.classId not in classes:
                    continue
                out.append(parse_exam_rest(x))
            return out
        except UntisError as e:
            if e.code not in (400, 403, 404, 405):
                raise
        data = self.legacy("api/exams", {"startDate": to_untis(start), "endDate": to_untis(end),
                                         "klasseId": child.classId or -1, "withGrades": "false"})
        out = []
        for x in data.get("exams") or []:
            ids = [s.get("id") for s in x.get("assignedStudents") or [] if isinstance(s, dict)]
            if ids and child.id not in ids:
                continue
            out.append(parse_exam_legacy(x))
        return out

    # ---------------------------------------------------------------- Abwesenheiten, Klassenbucheinträge
    def absences(self, child: Child, today: dt.date) -> List[ClassregItem]:
        """Abwesenheiten und Verspätungen (eigener Bereich "absences")."""
        start = today + dt.timedelta(days=CLASSREG_FROM)
        data = self.legacy("api/classreg/absences/students",
                           {"startDate": to_untis(start), "endDate": to_untis(today),
                            "studentId": child.id, "excuseStatusId": -1})
        return [a for a in (parse_absence(x) for x in data.get("absences") or []) if a]

    def classreg(self, child: Child, today: dt.date) -> List[ClassregItem]:
        """Klassenbucheinträge (Bereich "classreg"): zuerst der Web-Abruf der Weboberfläche; scheitert er mit 400, 403,
        404 oder 405, der JSON-RPC-Rückfall getClassregEvents. „Nicht freigegeben“ nur, wenn auch der -32601 meldet."""
        start = today + dt.timedelta(days=CLASSREG_FROM)
        try:
            data = self.legacy("api/classreg/classregevents", {"startDate": to_untis(start), "endDate": to_untis(today),
                                                               "studentId": child.id})
            rows = data.get("rows")
            if rows and not isinstance(rows, list):
                raise unexpected()
            return [c for c in (parse_classreg_row(x, child) for x in rows or []) if c]
        except UntisError as e:
            if e.code not in (400, 403, 404, 405):
                raise
        params = {"startDate": to_untis(start), "endDate": to_untis(today), "element": {"id": child.id, "type": 5}}
        try:
            try:
                res = self.rpc("getClassregEvents", params)
            except UntisError as e:
                if e.code not in (-32602, -32600):
                    raise
                res = self.rpc("getClassregEvents", {"startDate": to_untis(start), "endDate": to_untis(today)})
        except UntisError as e:
            if e.code == -32601:
                raise UntisError(e.code, CLASSREG_NOT_OFFERED) from e
            raise
        if res and not isinstance(res, list):
            raise unexpected()
        out: List[ClassregItem] = []
        for x in res or []:
            if isinstance(x, dict) and (not x.get("studentid") or int(x["studentid"]) == child.id):
                out.append(ClassregItem("entry", parse_date(x.get("date")), title=str(x.get("reason") or ""),
                                        text=str(x.get("text") or ""), subject=str(x.get("subject") or "")))
        return out

    # ---------------------------------------------------------------- Mitteilungen
    def messages(self, today: dt.date, previous: Optional[List[Message]] = None) -> Tuple[List[Message], Optional[UntisError]]:
        """(Nachrichten des Tages und Mitteilungen, Fehler der Mitteilungen). Scheitern die Mitteilungen, kommen die
        Nachrichten des Tages trotzdem (RFB-4); bei einem Verbindungsfehler bleiben die letzten Mitteilungen
        (previous, RFE-1). Die Nachrichten des Tages gelten nur für heute und bleiben nie stehen; fehlen sie, ist das
        kein Fehler – nicht jede Schule bietet sie an."""
        out: List[Message] = []

        def news():
            data = self.legacy("api/public/news/newsWidgetData", {"date": to_untis(today)})
            return [Message(int(x.get("id") or 0), "news", to_untis(today), 0, strip_html(str(x.get("subject") or "")),
                            "", strip_html(str(x.get("text") or ""))) for x in data.get("messagesOfDay") or []]

        def mitteilungen():
            res = self.rest("GET", "api/rest/view/v1/messages") or {}
            if not isinstance(res, dict):
                raise unexpected()
            return [Message(int(x.get("id") or 0), "message", parse_date(x.get("sentDateTime")),
                            parse_time(x.get("sentDateTime")), str(x.get("subject") or ""),
                            name_of(x.get("sender"), "displayName"), strip_html(str(x.get("contentPreview") or "")),
                            not bool(x.get("isMessageRead"))) for x in res.get("incomingMessages") or []]
        out += guarded(news)[0] or []
        found, error = guarded(mitteilungen)
        out += found or ((previous or []) if error and error.connection else [])
        return out, error


# =========================================================================== Parser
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
    date = parse_date(d.get("date")) if isinstance(d, dict) else 0
    if not date:   # fehlt oder gibt es nicht (20261345)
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
    kl = next((k for k in d.get("kl") or [] if isinstance(k, dict)), {})
    return Lesson(date, int(d.get("startTime") or 0), int(d.get("endTime") or 0),
                  su, sul, te, tel, teo, tec, ro, rol, roo, roc,
                  str(d.get("code") or ""), str(d.get("lstype") or ""), " · ".join(infos),
                  classId=int(kl.get("id") or 0), className=str(kl.get("name") or ""))


def parse_homework(x: dict) -> Optional[Homework]:
    if not isinstance(x, dict):
        return None
    due = parse_date(x.get("dueDate"))
    if not due:
        return None
    subject = x.get("subject")
    subj = name_of(subject, "name", "longName", "displayName", "nameShort") if isinstance(subject, dict) else str(subject or "")
    return Homework(int(x.get("id") or 0), subj, due, parse_date(x.get("date")),
                    strip_html(str(x.get("homework") or x.get("text") or "")), strip_html(str(x.get("remark") or "")),
                    bool(x.get("completed")))


def parse_exam_rest(x: dict) -> Exam:
    return Exam(int(x.get("examId") or x.get("id") or 0), parse_date(x.get("examStart")),
                parse_time(x.get("examStart")), parse_time(x.get("examEnd")),
                name_of(x.get("subject"), "longName", "displayName", "shortName"),
                name_of(x.get("examType"), "longName", "displayName", "shortName"),
                str(x.get("examName") or ""), strip_html(str(x.get("examText") or "")),
                join_names(x.get("rooms"), "shortName", "displayName"),
                join_names(x.get("teachers"), "displayName", "shortName"))


def parse_exam_legacy(x: dict) -> Exam:
    return Exam(int(x.get("id") or 0), parse_date(x.get("examDate")), parse_time(x.get("startTime")),
                parse_time(x.get("endTime")), str(x.get("subject") or ""), str(x.get("examType") or ""),
                str(x.get("name") or ""), strip_html(str(x.get("text") or "")),
                ", ".join(map(str, x.get("rooms") or [])), ", ".join(map(str, x.get("teachers") or [])))


def parse_classreg_row(x, child: Child) -> Optional[ClassregItem]:
    """Eine Zeile von api/classreg/classregevents: Datum ← createDate, Grund ← eventReasonName (leer: categoryName),
    Text ← text, Fach ← subjectName. Eine Zeile mit anderer studentId gehört einem anderen Kind; fehlt sie, bleibt
    die Zeile. Nicht angezeigt wird, wer sie angelegt und wer sie bestätigt hat."""
    if not isinstance(x, dict):
        return None
    try:
        sid = int(x.get("studentId") or 0)
    except (TypeError, ValueError):
        sid = 0
    if sid and sid != child.id:
        return None
    return ClassregItem("entry", parse_date(x.get("createDate")),
                        title=str(x.get("eventReasonName") or x.get("categoryName") or ""),
                        text=str(x.get("text") or ""), subject=str(x.get("subjectName") or ""))


def parse_absence(x: dict) -> Optional[ClassregItem]:
    if not isinstance(x, dict):
        return None
    reason = str(x.get("reason") or "")
    late = "versp" in reason.lower() or "late" in reason.lower()
    excused = x.get("isExcused")
    status = str(x.get("excuseStatus") or (texte.ABWESENHEIT_ENTSCHULDIGT if excused
                                                        else texte.ABWESENHEIT_OFFEN if excused is False else ""))
    return ClassregItem("late" if late else "absence", parse_date(x.get("startDate")), parse_time(x.get("startTime")),
                        parse_time(x.get("endTime")), parse_date(x.get("endDate")), reason or texte.ABWESENHEIT_VORGABE,
                        strip_html(str(x.get("text") or "")), "", status, excused if isinstance(excused, bool) else None)


# =========================================================================== Abruf
def most_common_class(lessons: List[Lesson]):
    c = collections.Counter((l.classId, l.className) for l in lessons if l.classId)
    return c.most_common(1)[0][0] if c else (0, "")


def fetch_account(server: str, school: str, user: str, password: str, class_name: str = "",
                  today: Optional[dt.date] = None, trace: Optional[list] = None,
                  previous: Optional[AccountData] = None) -> AccountData:
    """Alles für ein Konto holen. Fehler einzelner Bereiche landen in ChildData.errors, jede unerwartete Antwort
    als „Unerwartete Antwort.“ (RFB-3). Anmeldefehler und Fehler des ganzen Zugangs (keine Antwort bei der
    Kinderliste, Neuanmeldung gescheitert) werden als UntisError geworfen; der Aufrufer behält dann seine alten Daten.
    previous: die letzten Daten – bei einem Verbindungsfehler (keine Antwort, Zeitüberschreitung, 5xx) bleiben die
    letzten Daten dieses Bereichs stehen, dazu der Fehler (RFE-1). Eine Absage des Servers (403, nicht freigegeben)
    leert den Bereich wie bisher."""
    today = today or dt.date.today()
    s = Session(server, school)
    s.trace = trace
    s.login(user, password)
    acc = AccountData(fetchedAt=time.time())
    try:
        acc.serverVersion = s.server_version()
        kids = s.children()
        grid = guarded(s.timegrid)[0] or []
        for kid in kids:
            cd = ChildData(kid)
            old = next((c for c in previous.children if c.child.id == kid.id), None) if previous else None

            def run(section, fn, last):
                """Bereich abrufen; bei einem Verbindungsfehler die letzten Daten (last) behalten."""
                value, err = guarded(fn)
                if err is None:
                    return value
                err = with_version(err, acc.serverVersion)
                cd.errors[section], cd.errorsReport[section] = str(err), err.report()
                return last() if err.connection and old else []

            def timetable():
                try:
                    lessons = s.upcoming(kid.id, 5, today)
                except UntisError as e:
                    if e.account or not class_name.strip():
                        raise
                    lessons = s.upcoming(s.find_class_id(class_name), 1, today)
                lessons = apply_timegrid(lessons, grid)
                if lessons:
                    kid.classId, kid.className = most_common_class(lessons)
                return lessons

            def old_timetable():
                kid.classId, kid.className = old.child.classId, old.child.className
                return old.lessons
            cd.lessons = run("timetable", timetable, old_timetable)
            cd.homework = run("homework", lambda: s.homework(kid, today), lambda: old.homework)
            cd.exams = run("exams", lambda: s.exams(kid, today), lambda: old.exams)
            # Klassenbucheinträge und Abwesenheiten: zwei Abrufe mit eigenem Fehler, eine Liste (Zwischenspeicher)
            cd.classreg += run("classreg", lambda: s.classreg(kid, today), lambda: [c for c in old.classreg if c.kind == "entry"])
            cd.classreg += run("absences", lambda: s.absences(kid, today), lambda: [c for c in old.classreg if c.kind != "entry"])
            acc.children.append(cd)
        acc.messages, err = s.messages(today, [m for m in previous.messages if m.kind == "message"] if previous else None)
        if err:
            err = with_version(err, acc.serverVersion)
            acc.messagesError, acc.messagesErrorReport = str(err), err.report()
        if not kids:
            acc.error = texte.FEHLER_KEINE_SCHUELER
    finally:
        s.logout()
    return acc


# =========================================================================== (De)Serialisierung
def account_to_json(a: AccountData) -> dict:
    return dataclasses.asdict(a)


def account_from_json(d: dict) -> AccountData:
    def mk(cls, x):
        names = {f.name for f in dataclasses.fields(cls)}
        return cls(**{k: v for k, v in (x or {}).items() if k in names})
    acc = mk(AccountData, {k: v for k, v in d.items() if k not in ("children", "messages")})
    acc.messages = [mk(Message, m) for m in d.get("messages") or []]
    for c in d.get("children") or []:
        cd = ChildData(mk(Child, c.get("child")))
        cd.lessons = [mk(Lesson, x) for x in c.get("lessons") or []]
        cd.homework = [mk(Homework, x) for x in c.get("homework") or []]
        cd.exams = [mk(Exam, x) for x in c.get("exams") or []]
        cd.classreg = [mk(ClassregItem, x) for x in c.get("classreg") or []]
        cd.errors = dict(c.get("errors") or {})
        cd.errorsReport = dict(c.get("errorsReport") or {})
        acc.children.append(cd)
    return acc


# =========================================================================== Diagnose
# Regeln der Diagnose (SI-7), auf allen Plattformen gleich; Testfälle: gemeinsam/faelle/diagnose.json
# (erzeugt und geprüft von linux/test_diagnose.py).
#  1. Texte werden zu "<Text, N Zeichen>"; behalten werden nur "", "true", "false", Datums- und Zeitformen (DATE_RE)
#     und Aufzählungswerte unter KEEP_STRING_KEYS (ENUM_RE: nur A-Z a-z 0-9 _ -, 1 bis 40 Zeichen, also kein
#     Punkt, kein Doppelpunkt, kein Leerzeichen). Die Zeichenzahl zählt Unicode-Codepunkte.
#  2. Zahlen größer als 0 unter "id" oder unter Schlüsseln, die auf Id, id, ID, Ids, ids oder IDs enden (auch jede
#     Zahl einer Liste darunter), und Objektschlüssel aus nur Ziffern werden durch Ersatznummern 1, 2, 3 …
#     ersetzt, in der Reihenfolge des ersten Auftretens (Schlüssel vor seinem Wert), gleiche Zahl = gleiche Nummer
#     im ganzen Bericht. Zahlen bis 0 (0, -1 = "nicht gesetzt") bleiben und verbrauchen keine Nummer. Jede JSON-Zahl
#     > 0 zählt, in jeder Schreibweise (Exponent, Nachkommastellen, führende Nullen) und Größe, auch außerhalb von
#     double und Int64. Gleiche Nummer genau bei mathematisch gleichem Wert, ohne Rundung: 1234 = 1234.0 = 1234e0
#     = 1.234e3 = 12340e-1 = Schlüssel "1234" = "01234"; 1.5 ist nicht 1.50000000000000000001. Verglichen wird
#     (Ziffern ohne führende und nachgestellte Nullen, Exponent) – nie die ausgeschriebene Zahl (1e999999999).
#     Als Ziffern-Schlüssel gelten nur ASCII-Ziffern. Die Antworten werden dafür exakt gelesen (json_exakt).
#     Zahlen, die nicht ersetzt werden, bleiben Zahlen; jenseits von double (1e400) ist ihre Form nicht festgelegt –
#     die Python-Referenz schreibt dann den Text des Wertes, nie Infinity oder NaN (kein JSON).
#  3. Werte (Text, Zahl, Liste, Objekt) unter Schlüsseln mit "birth" (ohne Groß/klein) werden "<Datum>";
#     null, true und false bleiben.
#  4. Listen: die ersten 3 Einträge, dann "… N Einträge insgesamt"; mehr als 12 Ebenen tief: "…".
KEEP_STRING_KEYS = {"type", "status", "code", "lstype", "cellState", "roles", "errorCode", "dateRangeType",
                    "availableTimetables", "icons", "excuseStatus", "resourceType", "lessonType", "activityType",
                    "views", "permissions", "messageKey", "role", "timetableType", "layout"}
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}([T ][0-9]{2}:[0-9]{2}(:[0-9]{2}(\.[0-9]{1,9})?)?)?(Z|[+-][0-9]{2}:?[0-9]{2})?"
                     r"|[0-9]{1,2}:[0-9]{2}(:[0-9]{2})?")
DIGITS_RE = re.compile(r"[0-9]+")


def is_id_key(key: str) -> bool:
    return key == "id" or key.endswith(("Id", "id", "ID", "Ids", "ids", "IDs"))


def anonymize(v, key: str = "", depth: int = 0, ids: Optional[dict] = None):
    """Struktur und Aufzählungswerte behalten, Texte, Namen und Kennungen ersetzen, Listen auf 3 Einträge kürzen –
    damit lässt sich die Antwort auswerten, ohne persönliche Daten. ids: Zuordnung Kennung → Ersatznummer; für
    einen ganzen Bericht dieselbe übergeben (sonst beginnt jeder Aufruf bei 1)."""
    if ids is None:
        ids = {}

    def alias(n):
        """Ersatznummer; die Tabelle führt die Kennung als (Ziffern ohne führende und nachgestellte Nullen,
        Exponent): exakt, beliebig groß, nie ausgeschrieben."""
        if isinstance(n, str):   # Ziffern-Schlüssel
            ziffern, exp = n.lstrip("0"), 0
        else:
            d = n if isinstance(n, decimal.Decimal) else decimal.Decimal(repr(n) if isinstance(n, float) else n)
            t = d.as_tuple()
            ziffern, exp = "".join(map(str, t.digits)).lstrip("0"), t.exponent
        kurz = ziffern.rstrip("0")
        schluessel = (kurz, exp + len(ziffern) - len(kurz)) if kurz else ("", 0)
        return ids.setdefault(schluessel, len(ids) + 1)

    def ist_kennung(n):
        """Eine endliche Zahl > 0 (ohne Umwandlung in double: int und Decimal beliebig groß)."""
        if isinstance(n, decimal.Decimal):
            return n.is_finite() and n > 0
        if isinstance(n, float):
            return math.isfinite(n) and n > 0
        return n > 0

    if depth > 12:
        return "…"
    if "birth" in key.lower() and v is not None and not isinstance(v, bool):
        return "<Datum>"
    if isinstance(v, dict):
        out = {}
        for k, x in v.items():
            nk = str(alias(k)) if DIGITS_RE.fullmatch(k) else k
            out[nk] = anonymize(x, k, depth + 1, ids)
        return out
    if isinstance(v, list):
        items = [anonymize(x, key, depth + 1, ids) for x in v[:3]]
        return items + ([f"… {len(v)} Einträge insgesamt"] if len(v) > 3 else [])
    if isinstance(v, str):
        if (key in KEEP_STRING_KEYS and ENUM_RE.fullmatch(v)) or DATE_RE.fullmatch(v) or v in ("", "true", "false"):
            return v
        return f"<Text, {len(v)} Zeichen>"
    if isinstance(v, (int, float, decimal.Decimal)) and not isinstance(v, bool) and is_id_key(key) and ist_kennung(v):
        return alias(v)
    if isinstance(v, decimal.Decimal):   # keine Kennung: wieder eine gewöhnliche Zahl (endlich → float, sonst Text)
        f = float(v) if v.is_finite() else math.inf
        return f if math.isfinite(f) and (f != 0 or v.is_zero()) else str(v)
    if isinstance(v, float) and not math.isfinite(v):
        return str(v)   # nie Infinity/NaN im Bericht
    return v
