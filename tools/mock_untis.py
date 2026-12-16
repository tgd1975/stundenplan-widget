#!/usr/bin/env python3
"""Nachgebauter WebUntis-Server (JSON-RPC + Schulsuche) mit fiktiven Daten – nur für Tests.

Start: python3 tools/mock_untis.py 8765     (oder --port 8765)
  --warten  startet den Server im Hintergrund und kehrt erst zurück, wenn er antwortet (Exit 0; nach 10 s ohne Antwort
            Exit 1) – für Skripte und die CI: python3 tools/mock_untis.py --port 8765 --warten > mock.log 2>&1
Schule gym-musterstadt; Schülerkonto max / geheim, Elternkonto eltern / geheim (Kinder Max 8b, Mia 5a).
REST-Exams auf 403 schalten (Fallback testen): GET /_config?examsRest=403
Klassenbucheinträge: zuerst der Web-Abruf api/classreg/classregevents (wie die Weboberfläche), dann der Rückfall
getClassregEvents (JSON-RPC). Web-Abruf abweisen (Rückfall auf JSON-RPC): GET /_config?classregWeb=404 (auch 400, 403,
405); JSON-RPC-Methode abschalten wie bei manchen Schulen (-32601): GET /_config?classreg=0 – beides zusammen ist
„Klassenbuch nicht freigegeben“. Die Startseite /WebUntis/ nennt die Version 2027.5.4 in den Adressen ihrer Skripte;
startseite=0 antwortet 404, startseite=2 ohne Version, startseite=3 leitet mit 302 auf eine Seite mit Version um
(http://127.0.0.1:<Port>/WebUntis/static/2027.5.4/): ein Client, der Weiterleitungen nicht verfolgt, ruft sie nie ab.
Weihnachtsferien (23.12.2026 bis 6.1.2027, ohne Stunden) nur auf Wunsch: GET /_config?ferien=1 (Standard:
keine Ferien, damit kein Test vom Tag abhängt, an dem er läuft). Zurück mit ferien=0.
Für Bildschirmfotos der Website: GET /_config?bilder=1&heute=20261109 – „heute“ ist dann dieser Tag,
Max hat an diesem Schultag (sonst am nächsten) Entfall, Vertretung, Raumänderung und Prüfung, die
anderen Tage sind ohne Änderungen und ohne Ferien, nichts fällt auf ein Wochenende. Zurück mit
bilder=0&heute=0.
„Nächste Stunde“ (konzepte/erledigt/sperrbildschirm.md): alle Zustände lassen sich mit diesen Daten zeigen, die Uhr stellt
man am Client (Linux: STUNDENPLAN_NOW="2026-12-14 09:40", sonst faketime). Montag hat Entfall (3. Stunde) und eine
Raumänderung (4.), Dienstag eine Vertretung, mit bilder=1 hat „heute“ Entfall, Vertretung, Raumänderung und Prüfung;
Wochenende und (ferien=1) die Weihnachtsferien geben „Keine Stunden bis …“.

Fehlerfälle für die Tests des Abrufs (Konzept review.md, RF-2); alles über /_config, zurück mit reset=1:
  fehler=<Ziel>:<Art>[:<Anzahl>[:<nach>]][,…]  Störung für Anfragen, deren Pfad <Ziel> enthält oder deren
      JSON-RPC-Methode <Ziel> heißt (zum Beispiel rest/view/v1/exams, getTimetable, authenticate, logout).
      Art: eine Zahl = HTTP-Status ohne Inhalt (401, 403, 503 …) | rpc-7004 = JSON-RPC-Fehler mit diesem Code |
      abbruch = Verbindung ohne Antwort schließen | kaputt = 200 mit einem Text statt eines Objekts |
      keinjson = 200 mit einer HTML-Seite. Anzahl: wie oft (Standard: immer); nach: so viele passende Anfragen
      zuerst normal beantworten (zum Beispiel authenticate:rpc-8504:-1:1 = die erste Anmeldung klappt, die
      weiteren nicht). Beispiel: fehler=rest/view/v1/exams:401:1
  homeworkRest=<Status>  Hausübungen per REST (Rückfall auf die alte Schnittstelle bei 400, 403, 404, 405)
  messagesRest=<Status>, news=<Status>  die beiden Quellen der Mitteilungen
  examsDeleted=1  ein gelöschter Test in der Antwort | namenLeer=1  Kinder ohne Namen im Menü
  classregFremd=1  der Web-Abruf liefert zusätzlich eine Zeile eines anderen Kindes und eine ohne studentId
  classregElement=0  getClassregEvents mit Element antwortet -32602 (nur ohne Element klappt es)
  ungueltigesDatum=1  ein Stundenplaneintrag am 20261345 und eine Hausübung fällig am 2026-02-30
  ueberfaellig=1  zwei überfällige Hausübungen (nicht erledigt, fällig vor 2 und 4 Tagen) und eine, die vor mehr als
      7 Tagen fällig war – für die Einstellung „Überfällige Hausübungen zeigen“; WebUntis kennt dafür kein eigenes Feld,
      „überfällig“ ist abgeleitet (docs/entwicklung/schnittstellen.md)
  /_log nennt je getTimetable-Aufruf "span" (Tage von bis), je getClassregEvents "element" (mit Element) und je Abruf
  von api/classreg/classregevents "von" und "bis" (Tage vor „heute“ des Mocks: −60 … 0 heißt von=60, bis=0).
"""
import json, sys, datetime, uuid, base64, time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

def _argumente(argv):
    """(Port, warten) aus der Kommandozeile: `8765`, `--port 8765` und `--warten`."""
    port, warten, rest = 8765, False, list(argv)
    while rest:
        a = rest.pop(0)
        if a == "--warten":
            warten = True
        elif a == "--port" and rest:
            port = int(rest.pop(0))
        elif a.isdigit():
            port = int(a)
    return port, warten


PORT, WARTEN = _argumente(sys.argv[1:])
LOG = []
FAULTS = []   # Störungen aus /_config?fehler=… (siehe Kopf)

GRID = [("1", 800, 845), ("2", 845, 930), ("3", 950, 1035), ("4", 1035, 1120),
        ("5", 1140, 1225), ("6", 1225, 1310), ("7", 1400, 1445), ("8", 1445, 1530)]
# Namen, Klassen und Fächer stehen in gemeinsam/fiktiv.json (alle Plattformen lesen dieselbe Datei, SI-7)
FIKTIV = json.loads((Path(__file__).resolve().parent.parent / "gemeinsam" / "fiktiv.json").read_text("utf-8"))
# weekday (0=Mon) -> list of (periodIdx from, periodIdx to, subject, teacher, room, extra)
PLAN = {
    0: [(0, 1, "M", "MUE", "101", {}), (2, 2, "D", "SCH", "101", {"code": "cancelled", "substText": "Entfall wegen Fortbildung"}),
        (3, 3, "E", "WEB", "203", {"ro_org": "101", "code": "irregular"}), (4, 5, "BIO", "BEC", "BIO1", {}),
        (6, 7, "SP", "HOF", "TH", {})],
    1: [(0, 0, "GE", "SCH", "105", {}), (1, 2, "PH", "BEC", "PH2", {"te_org": "WEB", "code": "irregular", "substText": "Vertretung"}),
        (3, 4, "KU", "HOF", "KU1", {}), (5, 5, "M", "MUE", "101", {"lstext": "Hausaufgaben S. 42 mitbringen"})],
    2: [(0, 1, "INF", "WEB", "PC1", {}), (2, 3, "E", "WEB", "203", {}), (4, 4, "MU", "HOF", "MU1", {})],
    3: [(0, 1, "D", "SCH", "101", {}), (2, 2, "M", "MUE", "101", {}), (3, 3, "BIO", "BEC", "BIO1", {}),
        (4, 5, "SP", "HOF", "TH", {"code": "cancelled"})],
    4: [(0, 0, "E", "WEB", "203", {}), (1, 2, "M", "MUE", "101", {"info": "Klassenarbeit"}), (3, 4, "GE", "SCH", "105", {})],
}
PLAN_MIA = {
    0: [(0, 1, "D", "SCH", "012", {}), (2, 3, "M", "HOF", "012", {}), (4, 4, "MU", "HOF", "MU1", {"code": "cancelled"})],
    1: [(0, 0, "E", "WEB", "012", {}), (1, 2, "BIO", "BEC", "BIO1", {}), (3, 4, "SP", "HOF", "TH", {})],
    2: [(0, 1, "M", "HOF", "012", {"ro_org": "012", "code": "irregular"}), (2, 3, "KU", "BEC", "KU1", {})],
    3: [(0, 0, "GE", "SCH", "012", {}), (1, 2, "D", "SCH", "012", {}), (3, 3, "E", "WEB", "012", {})],
    4: [(0, 1, "SP", "HOF", "TH", {}), (2, 3, "M", "HOF", "012", {"info": "Test"})],
}
# Bildschirmfotos (bilder=1): jede Art von Änderung an einem Tag
PLAN_BILDER = [(0, 0, "M", "MUE", "101", {}), (1, 1, "D", "SCH", "101", {}), (2, 2, "E", "WEB", "203", {}),
               (3, 3, "GE", "SCH", "105", {"code": "cancelled", "substText": "Fortbildung"}),
               (4, 4, "PH", "BEC", "PH2", {"te_org": "WEB", "code": "irregular"}),
               (5, 5, "BIO", "BEC", "BIO1", {"ro_org": "101", "code": "irregular"}),
               (6, 6, "M", "MUE", "101", {"lstype": "ex", "info": "Schularbeit"})]
STUDENTS = {int(k): {"name": v["name"], "short": v["kuerzel"], "klasse": (v["klasse_id"], v["klasse"]),
                     "plan": "mia" if k == "1235" else None} for k, v in FIKTIV["schueler"].items()}
SU = FIKTIV["faecher"]    # Fächer und Lehrer: gemeinsam/fiktiv.json
TE = FIKTIV["lehrer"]
USERS = {"max": {"pw": "geheim", "personType": 5, "personId": 1234, "roles": ["STUDENT"], "children": [1234]},
         "eltern": {"pw": "geheim", "personType": 12, "personId": 900, "roles": ["PARENT"], "children": [1234, 1235]}}
SESSIONS = {}   # sid -> user
TOKENS = {}     # token -> user
VERSION = FIKTIV["webuntis_version"]   # fiktive Version auf der Startseite (gemeinsam/fiktiv.json)
CONFIG = {"examsRest": 200, "classreg": 1, "classregWeb": 200, "startseite": 1, "ferien": 0}
DEFAULTS = dict(CONFIG)
IDS = {}
def eid(kind, name):
    return IDS.setdefault((kind, name), len(IDS) + 10)

def kname(c):
    """Name eines Kindes im Menü und in app/data; mit namenLeer=1 leer."""
    return "" if CONFIG.get("namenLeer") else STUDENTS[c]["name"]


def lessons_for(day: datetime.date, student: int = 1234):
    out = []
    plan = PLAN_MIA if STUDENTS.get(student, {}).get("plan") == "mia" else PLAN
    kid, kname = STUDENTS.get(student, STUDENTS[1234])["klasse"]
    stunden = plan.get(day.weekday(), [])
    if CONFIG.get("bilder"):
        stunden = [s[:5] + ({},) for s in stunden]
        if day == tag(0) and student == 1234:
            stunden = PLAN_BILDER
    for (a, b, su, te, ro, extra) in stunden:
        for p in range(a, b + 1):   # WebUntis delivers one entry per period
            name, st, et = GRID[p]
            l = {"id": hash((day, p, su, student)) & 0xffffff, "date": int(day.strftime("%Y%m%d")),
                 "startTime": st, "endTime": et, "lstype": "ls", "activityType": "Unterricht",
                 "kl": [{"id": kid, "name": kname, "longname": "Klasse " + kname}],
                 "su": [{"id": eid("su", su), "name": su, "longname": SU[su]}],
                 "te": [{"id": eid("te", te), "name": te, "longname": TE[te]}],
                 "ro": [{"id": eid("ro", ro), "name": ro, "longname": "Raum " + ro}]}
            for k in ("code", "substText", "lstext", "info", "lstype"):
                if k in extra: l[k] = extra[k]
            if "ro_org" in extra:
                l["ro"][0].update({"orgid": eid("ro", extra["ro_org"]), "orgname": extra["ro_org"]})
            if "te_org" in extra:
                l["te"][0].update({"orgid": eid("te", extra["te_org"]), "orgname": extra["te_org"]})
            out.append(l)
    return out

def to_date(i):
    return datetime.date(i // 10000, i // 100 % 100, i % 100)

FERIEN = (datetime.date(2026, 12, 23), datetime.date(2027, 1, 6))   # Weihnachtsferien; Stunden fallen nur bei /_config?ferien=1 aus

def TODAY():
    return to_date(CONFIG["heute"]) if CONFIG.get("heute") else datetime.date.today()
def tag(versatz):
    """Heute + versatz Tage; für Bildschirmfotos nie ein Wochenende (Vergangenes davor, sonst danach)."""
    d = TODAY() + datetime.timedelta(days=versatz)
    if CONFIG.get("bilder"):
        if versatz > 0 and FERIEN[0] <= TODAY() <= FERIEN[1]:   # in den Ferien ist erst danach wieder etwas fällig
            d = FERIEN[1] + datetime.timedelta(days=versatz)
        while d.weekday() > 4:
            d += datetime.timedelta(days=-1 if versatz < 0 else 1)
    return d
def iso(d): return d.isoformat()
def ui(d): return int(d.strftime("%Y%m%d"))


def homework_items(student):
    t = TODAY()
    kid = STUDENTS[student]["klasse"][0]
    base = [("M", "Arbeitsblatt Bruchrechnen, Aufgaben 1–6", 1, False), ("E", "Vocabulary Unit 4 lernen", 3, False),
            ("D", "Aufsatz „Mein Hobby“ fertig schreiben", -1, True), ("BIO", "Skizze Pflanzenzelle", 6, False)]
    if student == 1235:
        base = [("D", "Lesetagebuch S. 12–15", 1, False), ("M", "Rechenpäckchen Seite 40", 2, True)]
    if CONFIG.get("bilder"):   # eine erledigte Hausübung ist nur zu sehen, solange sie noch fällig ist
        base = [(su, text, abs(due) + 1 if done else due, done) for su, text, due, done in base]
    out = []
    if CONFIG.get("ungueltigesDatum"):
        base = base + [("M", "Datum gibt es nicht", 0, False)]
    if CONFIG.get("ueberfaellig"):
        base = base + [("D", "Gedicht auswendig lernen", -2, False), ("E", "Vocabulary Unit 3 wiederholen", -4, False),
                       ("M", "Altes Arbeitsblatt", -12, False)]
    for i, (su, text, due, done) in enumerate(base):
        out.append({"id": student * 100 + i, "lessonId": 5000 + i, "date": iso(t - datetime.timedelta(days=2)),
                    "dueDate": "2026-02-30" if text == "Datum gibt es nicht" else iso(tag(due)), "homework": text, "remark": "",
                    "completed": done, "createdByUser": "MUE", "attachments": [], "classId": kid,
                    "subject": {"id": eid("su", su), "name": SU[su], "nameShort": su}})
    return out


def exam_items(student):
    t = TODAY()
    rows = [("M", "Schularbeit", "SA", "Bruchrechnen, Dezimalzahlen", 3, 800, 930), ("E", "Test", "T", "Unit 3–4", 10, 950, 1035)]
    if student == 1235:
        rows = [("D", "Test", "T", "Diktat", 5, 845, 930)]
    if CONFIG.get("bilder"):   # in der Übersicht (14 Tage) nur ein Test, damit alle Zeichen Platz haben
        rows = [r[:4] + (3 if i == 0 and student == 1234 else 20 + i,) + r[5:] for i, r in enumerate(rows)]
    out = []
    for i, (su, tname, tshort, text, days, st, et) in enumerate(rows):
        d = tag(days)
        st_s, et_s = f"{st // 100:02d}:{st % 100:02d}", f"{et // 100:02d}:{et % 100:02d}"
        out.append({"examId": student * 10 + i, "examName": f"{tname} {SU[su]}", "examText": text,
                    "examStart": f"{iso(d)}T{st_s}", "examEnd": f"{iso(d)}T{et_s}", "examDuration": 90,
                    "examType": {"id": 1 + i, "shortName": tshort, "longName": tname, "displayName": tname, "gradingScaleId": 1},
                    "subject": {"id": eid("su", su), "shortName": su, "longName": SU[su], "displayName": SU[su]},
                    "classes": [{"id": STUDENTS[student]["klasse"][0], "shortName": STUDENTS[student]["klasse"][1],
                                 "longName": STUDENTS[student]["klasse"][1], "displayName": STUDENTS[student]["klasse"][1]}],
                    "teachers": [{"id": 1, "shortName": "MUE", "longName": "Müller", "displayName": "Müller"}],
                    "rooms": [{"id": 2, "shortName": "101", "longName": "Raum 101", "displayName": "101"}],
                    "studentgroup": None, "students": [{"id": student, "displayName": STUDENTS[student]["name"], "klasse": STUDENTS[student]["klasse"][1]}],
                    "invigilators": [], "lessonId": 1, "deleted": False,
                    "_old": {"id": student * 10 + i, "examType": tname, "name": f"{tname} {SU[su]}", "studentClass": [STUDENTS[student]["klasse"][1]],
                             "assignedStudents": [{"id": student, "displayName": STUDENTS[student]["name"],
                                                   "klasse": {"id": STUDENTS[student]["klasse"][0], "name": STUDENTS[student]["klasse"][1]}}],
                             "examDate": ui(d), "startTime": st, "endTime": et, "subject": SU[su], "teachers": ["MUE"], "rooms": ["101"], "text": text}})
    return out


def absence_items(student):
    t = TODAY()
    if student == 1235:
        return []
    # die entschuldigte Verspätung liegt innerhalb der 7 Tage, nach denen „Entschuldigte ausblenden“ sie ausblendet
    d1, d2 = tag(-5), tag(-6)
    return [{"id": 1, "startDate": ui(d1), "endDate": ui(d1), "startTime": 800, "endTime": 1310, "reason": "Krankheit",
             "text": "", "excuseStatus": "offen", "isExcused": False, "studentName": STUDENTS[student]["name"], "interruptions": []},
            {"id": 2, "startDate": ui(d2), "endDate": ui(d2), "startTime": 800, "endTime": 845, "reason": "Verspätung",
             "text": "Bus verpasst", "excuseStatus": "entschuldigt", "isExcused": True, "studentName": STUDENTS[student]["name"], "interruptions": []}]


def classreg_rows(student):
    """(Tage zurück, Fach, Grund, Text) der Klassenbucheinträge eines Kindes."""
    if student == 1235:
        return [(1, "Sport", "Turnsachen vergessen", "")]
    return [(2, "Deutsch", "Hausübung vergessen", ""), (6, "Mathematik", "Mitarbeit", "Sehr gute Mitarbeit bei der Gruppenarbeit")]


def classreg_events(student):
    """Zeilen von JSON-RPC getClassregEvents."""
    first, last = STUDENTS[student]["name"].split()[0], STUDENTS[student]["name"].split()[-1]
    return [{"studentid": student, "surname": last, "forname": first, "date": ui(tag(-d)),
             "subject": su, "reason": r, "text": tx} for d, su, r, tx in classreg_rows(student)]


def classreg_web_rows(student):
    """Zeilen von api/classreg/classregevents (Feldnamen aus dem Skript der Weboberfläche; das Format von createDate
    und createTime ist nicht belegt: die erste Zeile mit Zahlen, die zweite mit ISO-Text, die Auswertung liest beides).
    Die zweite Zeile hat nur eine Kategorie, keinen Grund."""
    rows = []
    for i, (d, su, r, tx) in enumerate(classreg_rows(student)):
        day = tag(-d)
        rows.append({"id": 500 + student + i, "studentId": student, "elementName": STUDENTS[student]["name"],
                     "createDate": ui(day) if i == 0 else iso(day), "createTime": 1105 if i == 0 else "08:15",
                     "subjectName": su, "text": tx, "creatorName": "Schmidt",
                     "eventReasonName": r if i == 0 else "", "categoryName": "Verhalten" if i == 0 else r,
                     "confirmedByUserName": ""})
    if CONFIG.get("classregFremd"):   # eine Zeile eines anderen Kindes (muss wegfallen), eine ohne studentId (bleibt)
        other = 1235 if student == 1234 else 1234
        rows.append(dict(rows[0], id=900, studentId=other, eventReasonName="Fremdes Kind"))
        rows.append({k: v for k, v in dict(rows[0], id=901, eventReasonName="Ohne Kennung").items() if k != "studentId"})
    return rows


def make_jwt(user):
    enc = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")
    return enc({"alg": "none"}) + "." + enc({"exp": int(time.time()) + 900, "sub": user}) + ".sig"


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, obj, cookie=None, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json;charset=UTF-8")
        if cookie: self.send_header("Set-Cookie", f"JSESSIONID={cookie}; Path=/WebUntis; HttpOnly")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def _session_user(self):
        ck = self.headers.get("Cookie", "")
        sid = next((c.split("=", 1)[1] for c in ck.replace(" ", "").split(";") if c.startswith("JSESSIONID=")), None)
        return SESSIONS.get(sid), sid

    def _rest_user(self, need_tenant=True):
        auth = self.headers.get("Authorization", "")
        user = TOKENS.get(auth[7:]) if auth.startswith("Bearer ") else None
        if not user:
            self._send({"errorCode": "UNAUTHORIZED"}, status=401); return None
        if need_tenant and self.headers.get("Tenant-Id") != "4711":
            self._send({"errorCode": "VALIDATION_ERROR", "errorMessage": "Tenant-Id missing"}, status=400); return None
        return user

    def _log(self, path, method):
        LOG.append({"path": path, "method": method, "cookie": self.headers.get("Cookie"),
                    "auth": self.headers.get("Authorization"), "tenant": self.headers.get("Tenant-Id"),
                    "ua": self.headers.get("User-Agent")})

    def _stoerung(self, path, method, rid=None):
        """Beantwortet die Anfrage mit der ersten passenden Störung (/_config?fehler=…); True, wenn das geschehen ist."""
        for f in FAULTS:
            if f["ziel"] not in path and f["ziel"] != method:
                continue
            f["gesehen"] += 1
            if f["gesehen"] <= f["nach"] or (f["anzahl"] >= 0 and f["verbraucht"] >= f["anzahl"]):
                continue
            f["verbraucht"] += 1
            art = f["art"]
            if art == "abbruch":
                self.close_connection = True
            elif art == "kaputt":
                self._send("kaputt")
            elif art == "keinjson":
                body = b"<html>kaputt</html>"
                self.send_response(200); self.send_header("Content-Type", "text/html")
                self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
            elif art.startswith("rpc"):
                self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": int(art[3:]), "message": "Störung"}})
            else:
                self._send({"errorCode": "UNAUTHORIZED" if art == "401" else "SERVER_ERROR"}, status=int(art))
            return True
        return False

    # ------------------------------------------------------------------ GET
    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        self._log(u.path, "GET")
        if u.path == "/_log":
            return self._send(LOG)
        if u.path == "/_config":
            if q.pop("reset", "0") == "1":
                CONFIG.clear(); CONFIG.update(DEFAULTS); FAULTS.clear()
            for k, v in q.items():
                if k == "fehler":
                    for spec in v.split(","):
                        ziel, art, *rest = spec.split(":")
                        zahlen = [int(x) for x in rest] + [-1, 0][len(rest):]
                        FAULTS.append({"ziel": ziel, "art": art, "anzahl": zahlen[0], "nach": zahlen[1],
                                       "gesehen": 0, "verbraucht": 0})
                else:
                    CONFIG[k] = int(v)
            return self._send(CONFIG)
        if self._stoerung(u.path, None): return
        if u.path == "/WebUntis/api/token/new":
            user, _ = self._session_user()
            if not user:
                self.send_response(302); self.send_header("Location", "/WebUntis/"); self.end_headers(); return
            tok = make_jwt(user); TOKENS[tok] = user
            body = tok.encode(); self.send_response(200); self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
        if u.path == "/WebUntis/api/rest/view/v1/app/data":
            user = self._rest_user(need_tenant=False)
            if not user: return
            uinfo = USERS[user]
            person = ({"id": uinfo["personId"], "displayName": kname(uinfo["personId"]), "imageUrl": None}
                      if uinfo["personType"] == 5 else {"id": 900, "displayName": "Eltern Muster", "imageUrl": None})
            data = {"tenant": {"id": "4711", "displayName": "Gymnasium Musterstadt", "name": "gym-musterstadt"},
                    "currentSchoolYear": {"id": 12, "name": "2026/2027", "dateRange": {"start": "2026-09-07", "end": "2027-07-09"}},
                    "user": {"id": 77, "name": user, "locale": "de", "email": None, "roles": uinfo["roles"],
                             "permissions": {"views": []}, "person": person,
                             "students": [{"id": c, "displayName": kname(c)} for c in uinfo["children"]] if uinfo["personType"] != 5 else []},
                    "permissions": [], "settings": [], "holidays": []}
            return self._send(data)
        if u.path == "/WebUntis/api/rest/view/v1/timetable/menu":
            user = self._rest_user()
            if not user: return
            uinfo = USERS[user]
            res = lambda c: {"type": "STUDENT", "resource": {"id": c, "shortName": "" if CONFIG.get("namenLeer") else STUDENTS[c]["short"],
                                                             "longName": kname(c), "displayName": kname(c)}, "imageUrl": None}
            if uinfo["personType"] == 5:
                return self._send({"myTimetable": res(uinfo["personId"]), "dependents": [], "availableTimetables": ["MY_TIMETABLE", "CLASS"]})
            return self._send({"myTimetable": None, "dependents": [res(c) for c in uinfo["children"]], "availableTimetables": ["MY_TIMETABLE"]})
        if u.path == "/WebUntis/api/rest/view/v1/exams":
            user = self._rest_user()
            if not user: return
            if CONFIG["examsRest"] != 200:
                return self._send({"errorCode": "FORBIDDEN"}, status=CONFIG["examsRest"])
            ex = [dict((k, v) for k, v in e.items() if k != "_old") for c in USERS[user]["children"] for e in exam_items(c)]
            if CONFIG.get("examsDeleted"):   # ein gelöschter Test, sonst wie der erste
                ex.append(dict(ex[0], examId=999, examName="Gelöscht", deleted=True))
            return self._send({"withDeleted": False, "exams": ex})
        if u.path == "/WebUntis/api/exams":   # alte Variante
            user, _ = self._session_user()
            if not user: return self._send({"errorCode": "UNAUTHORIZED"}, status=401)
            kl = int(q.get("klasseId", "-1"))
            ex = [e["_old"] for c in USERS[user]["children"] for e in exam_items(c)
                  if kl in (-1, STUDENTS[c]["klasse"][0])]
            return self._send({"data": {"exams": ex}})
        if u.path == "/WebUntis/api/homeworks/lessons":   # alte Variante
            user, _ = self._session_user()
            if not user: return self._send({"errorCode": "UNAUTHORIZED"}, status=401)
            hws = [h for c in USERS[user]["children"] for h in homework_items(c)]
            return self._send({"data": {"records": [], "teachers": [],
                                        "homeworks": [{"id": h["id"], "lessonId": h["lessonId"], "date": int(h["date"].replace("-", "")),
                                                       "dueDate": int(h["dueDate"].replace("-", "")), "text": h["homework"],
                                                       "remark": h["remark"], "completed": h["completed"], "attachments": []} for h in hws],
                                        "lessons": [{"id": h["lessonId"], "subject": h["subject"]["name"], "lessonType": "Unterricht"} for h in hws]}})
        if u.path == "/WebUntis/api/classreg/absences/students":
            user, _ = self._session_user()
            if not user: return self._send({"errorCode": "UNAUTHORIZED"}, status=401)
            sid = int(q.get("studentId", "0"))
            if sid not in USERS[user]["children"]:
                return self._send({"errorCode": "FORBIDDEN"}, status=403)
            return self._send({"data": {"absences": absence_items(sid), "absenceReasons": [], "excuseStatuses": []}})
        if u.path == "/WebUntis/api/classreg/classregevents":
            user, _ = self._session_user()
            if not user: return self._send({"errorCode": "UNAUTHORIZED"}, status=401)
            if CONFIG["classregWeb"] != 200:
                return self._send({"errorCode": "FORBIDDEN"}, status=CONFIG["classregWeb"])
            try:
                LOG[-1]["von"] = (TODAY() - to_date(int(q["startDate"]))).days
                LOG[-1]["bis"] = (TODAY() - to_date(int(q["endDate"]))).days
            except (KeyError, ValueError, TypeError):
                pass
            sid = int(q.get("studentId", "0"))
            if sid not in USERS[user]["children"]:
                return self._send({"errorCode": "FORBIDDEN"}, status=403)
            return self._send({"data": {"rows": classreg_web_rows(sid)}})
        if u.path in ("/WebUntis", "/WebUntis/") or u.path.startswith("/WebUntis/static/"):
            # Startseite: die Version steht in den Adressen der Skripte; startseite=3 leitet auf eine Seite mit Version um
            if CONFIG["startseite"] == 0:
                return self._send({"errorCode": "NOT_FOUND"}, status=404)
            if CONFIG["startseite"] == 3 and not u.path.startswith("/WebUntis/static/"):
                self.send_response(302); self.send_header("Location", f"http://127.0.0.1:{PORT}/WebUntis/static/{VERSION}/")
                self.send_header("Content-Length", "0"); self.end_headers(); return
            skript = f'<script src="https://content.webuntis.example/WebUntis/static/{VERSION}/app.js"></script>' if CONFIG["startseite"] in (1, 3) else ""
            body = f"<html><head>{skript}</head><body>mock</body></html>".encode()
            self.send_response(200); self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
        if u.path == "/WebUntis/api/rest/view/v1/messages":
            user = self._rest_user()
            if not user: return
            if CONFIG.get("messagesRest", 200) != 200:
                return self._send({"errorCode": "FORBIDDEN"}, status=CONFIG["messagesRest"])
            t = TODAY()
            return self._send({"incomingMessages": [
                {"id": 31, "subject": "Elternabend am Donnerstag", "contentPreview": "Liebe Eltern, …", "sentDateTime": f"{iso(t - datetime.timedelta(days=1))}T10:15",
                 "isMessageRead": False, "hasAttachments": False, "isReply": False, "isReplyAllowed": True, "allowMessageDeletion": False,
                 "sender": {"userId": 5, "displayName": "Schmidt", "className": None, "imageUrl": None}},
                {"id": 30, "subject": "Wandertag", "contentPreview": "Der Wandertag …", "sentDateTime": f"{iso(t - datetime.timedelta(days=9))}T08:00",
                 "isMessageRead": True, "hasAttachments": True, "isReply": False, "isReplyAllowed": False, "allowMessageDeletion": False,
                 "sender": {"userId": 6, "displayName": "Direktion", "className": None, "imageUrl": None}}],
                "readConfirmationMessages": []})
        if u.path == "/WebUntis/api/public/news/newsWidgetData":
            user, _ = self._session_user()
            if not user: return self._send({"errorCode": "UNAUTHORIZED"}, status=401)
            if CONFIG.get("news", 200) != 200:
                return self._send({"errorCode": "FORBIDDEN"}, status=CONFIG["news"])
            return self._send({"data": {"messagesOfDay": [{"id": 1, "subject": "Schulfrei am Freitag",
                                                           "text": "<p>Wegen der <b>Lehrerkonferenz</b> ist am Freitag schulfrei.</p>",
                                                           "isExpanded": False, "attachments": []}], "systemMessage": None, "rssUrl": ""}})
        if u.path.startswith("/WebUntis/api/"):
            return self._send({"errorCode": "NOT_FOUND"}, status=404)
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(b"<html>mock</html>")

    # ------------------------------------------------------------------ POST
    def do_POST(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        n = int(self.headers.get("Content-Length", 0)); raw = self.rfile.read(n) or b"{}"
        try:
            req = json.loads(raw)
        except ValueError:
            req = {}
        m = req.get("method") if isinstance(req, dict) else None
        rid = req.get("id") if isinstance(req, dict) else None
        self._log(u.path, m or "POST")
        LOG[-1]["school"] = q.get("school", [None])[0]
        params = req.get("params") if isinstance(req, dict) else None
        if m == "getTimetable" and isinstance(params, dict):
            o = params.get("options") or {}
            try:
                LOG[-1]["span"] = (to_date(o["endDate"]) - to_date(o["startDate"])).days
            except (KeyError, ValueError, TypeError):
                pass
        if m == "getClassregEvents" and isinstance(params, dict):
            LOG[-1]["element"] = bool((params.get("options") or params).get("element"))
        if self._stoerung(u.path, m, rid): return
        if u.path.endswith("/schoolquery2"):
            s = (req.get("params") or [{}])[0].get("search", "")
            if len(s) < 3:
                return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -6003, "message": "too many results"}})
            schools = [{"server": "127.0.0.1:%d" % PORT, "useMobileServiceUrlAndroid": False, "address": "Musterstr. 1, 12345 Musterstadt",
                        "displayName": "Gymnasium Musterstadt", "loginName": "gym-musterstadt", "schoolId": 4711, "tenantId": "4711",
                        "serverUrl": "http://127.0.0.1:%d/WebUntis/?school=gym-musterstadt" % PORT, "mobileServiceUrl": None},
                       {"server": "demo.webuntis.com", "address": "Am Ring 5, 54321 Beispielhausen", "displayName": "Realschule Beispielhausen",
                        "loginName": "rs-beispiel", "schoolId": 4712, "tenantId": "4712",
                        "serverUrl": "https://demo.webuntis.com/WebUntis/?school=rs-beispiel"}]
            res = [x for x in schools if s.lower() in (x["displayName"] + x["loginName"]).lower()]
            return self._send({"jsonrpc": "2.0", "id": rid, "result": {"size": len(res), "schools": res}})
        if u.path == "/WebUntis/api/rest/view/v1/classreg/homework/list":
            user = self._rest_user()
            if not user: return
            if CONFIG.get("homeworkRest", 200) != 200:
                return self._send({"errorCode": "FORBIDDEN"}, status=CONFIG["homeworkRest"])
            cid = req.get("classId")
            hws = [h for c in USERS[user]["children"] for h in homework_items(c) if cid in (None, STUDENTS[c]["klasse"][0])]
            return self._send({"homeworkList": [dict((k, v) for k, v in h.items() if k != "classId") for h in hws]})
        if not u.path.endswith("/WebUntis/jsonrpc.do"):
            return self._send({"errorCode": "NOT_FOUND"}, status=404)
        if q.get("school", [""])[0] != "gym-musterstadt":
            return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -8500, "message": "invalid schoolname"}})
        if m == "authenticate":
            p = req.get("params", {})
            uinfo = USERS.get(p.get("user"))
            if uinfo and p.get("password") == uinfo["pw"]:
                sid = uuid.uuid4().hex.upper(); SESSIONS[sid] = p["user"]
                return self._send({"jsonrpc": "2.0", "id": rid, "result": {"sessionId": sid, "personType": uinfo["personType"],
                                                                           "personId": uinfo["personId"], "klasseId": 71 if uinfo["personType"] == 5 else 0}}, cookie=sid)
            return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -8504, "message": "bad credentials"}})
        user, sid = self._session_user()
        if not user:
            return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -8520, "message": "not authenticated"}})
        uinfo = USERS[user]
        if m == "logout":
            SESSIONS.pop(sid, None); return self._send({"jsonrpc": "2.0", "id": rid, "result": None})
        if m == "getTimegridUnits":
            return self._send({"jsonrpc": "2.0", "id": rid, "result": [
                {"day": d, "timeUnits": [{"name": n, "startTime": s, "endTime": e} for n, s, e in GRID]} for d in range(2, 7)]})
        if m == "getKlassen":
            return self._send({"jsonrpc": "2.0", "id": rid, "result": [{"id": 71, "name": "8b", "longName": "Klasse 8b"}, {"id": 52, "name": "5a", "longName": "Klasse 5a"}]})
        if m == "getClassregEvents" and not CONFIG["classreg"]:
            return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "method not found"}})
        if m == "getClassregEvents":
            p = req.get("params") or {}
            el = (p.get("options") or p).get("element") or {}
            if el and CONFIG.get("classregElement", 1) == 0:
                return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": "invalid params"}})
            kids = [el["id"]] if el.get("id") else uinfo["children"]
            if any(k not in uinfo["children"] for k in kids):
                return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -8509, "message": "no right"}})
            return self._send({"jsonrpc": "2.0", "id": rid, "result": [e for k in kids for e in classreg_events(k)]})
        if m == "getTimetable":
            o = req["params"]["options"]
            el = o["element"]
            student = None
            if el.get("type") == 5 and el.get("id") in uinfo["children"]:
                student = el["id"]
            elif el.get("type") == 1 and el.get("id") in (71, 52):
                student = 1234 if el["id"] == 71 else 1235
            if student is None:
                return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -8509, "message": "no right for timetable"}})
            d0, d1 = to_date(o["startDate"]), to_date(o["endDate"])
            out, d = [], d0
            while d <= d1:
                if CONFIG.get("bilder") or not (CONFIG.get("ferien") and FERIEN[0] <= d <= FERIEN[1]):
                    out += lessons_for(d, student)
                d += datetime.timedelta(days=1)
            if CONFIG.get("ungueltigesDatum"):   # ein Tag, den es nicht gibt
                out.append(dict(lessons_for(d0, student)[0], date=20261345) if lessons_for(d0, student) else
                           {"date": 20261345, "startTime": 800, "endTime": 845, "su": [{"name": "M"}]})
            return self._send({"jsonrpc": "2.0", "id": rid, "result": out})
        return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "method not found"}})


def _im_hintergrund_starten():
    """--warten: den Server als eigenen Prozess starten und warten, bis er antwortet."""
    import subprocess, urllib.request
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--port", str(PORT)], start_new_session=True)
    ende = time.time() + 10
    while time.time() < ende:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=1).read()
            return 0
        except OSError:
            time.sleep(0.25)
    print(f"Mock-Server antwortet auf Port {PORT} nicht", file=sys.stderr)
    return 1


if __name__ == "__main__":
    if WARTEN:
        sys.exit(_im_hintergrund_starten())
    print("mock on", PORT, flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
