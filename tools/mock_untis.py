#!/usr/bin/env python3
"""Nachgebauter WebUntis-Server (JSON-RPC + Schulsuche) mit fiktiven Daten – nur für Tests.

Start: python3 tools/mock_untis.py 8765   (Login: Schule gym-musterstadt, max / geheim)
"""
import json, sys, datetime, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
SESSIONS = set()
LOG = []

GRID = [("1", 800, 845), ("2", 845, 930), ("3", 950, 1035), ("4", 1035, 1120),
        ("5", 1140, 1225), ("6", 1225, 1310), ("7", 1400, 1445), ("8", 1445, 1530)]
SU = {"M": "Mathematik", "D": "Deutsch", "E": "Englisch", "BIO": "Biologie", "SP": "Sport",
      "GE": "Geschichte", "PH": "Physik", "KU": "Kunst", "INF": "Informatik", "MU": "Musik"}
TE = {"MUE": "Müller", "SCH": "Schmidt", "WEB": "Weber", "BEC": "Becker", "HOF": "Hoffmann"}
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
IDS = {}
def eid(kind, name):
    return IDS.setdefault((kind, name), len(IDS) + 10)

def lessons_for(day: datetime.date):
    out = []
    for (a, b, su, te, ro, extra) in PLAN.get(day.weekday(), []):
        for p in range(a, b + 1):   # WebUntis delivers one entry per period
            name, st, et = GRID[p]
            l = {"id": hash((day, p, su)) & 0xffffff, "date": int(day.strftime("%Y%m%d")),
                 "startTime": st, "endTime": et, "lstype": "ls", "activityType": "Unterricht",
                 "kl": [{"id": 71, "name": "8b", "longname": "Klasse 8b"}],
                 "su": [{"id": eid("su", su), "name": su, "longname": SU[su]}],
                 "te": [{"id": eid("te", te), "name": te, "longname": TE[te]}],
                 "ro": [{"id": eid("ro", ro), "name": ro, "longname": "Raum " + ro}]}
            for k in ("code", "substText", "lstext", "info"):
                if k in extra: l[k] = extra[k]
            if "ro_org" in extra:
                l["ro"][0].update({"orgid": eid("ro", extra["ro_org"]), "orgname": extra["ro_org"]})
            if "te_org" in extra:
                l["te"][0].update({"orgid": eid("te", extra["te_org"]), "orgname": extra["te_org"]})
            out.append(l)
    return out

def to_date(i):
    return datetime.date(i // 10000, i // 100 % 100, i % 100)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, obj, cookie=None):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json;charset=UTF-8")
        if cookie: self.send_header("Set-Cookie", f"JSESSIONID={cookie}; Path=/WebUntis; HttpOnly")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        n = int(self.headers.get("Content-Length", 0)); req = json.loads(self.rfile.read(n) or b"{}")
        m = req.get("method"); rid = req.get("id")
        LOG.append({"path": u.path, "school": q.get("school", [None])[0], "method": m,
                    "cookie": self.headers.get("Cookie"), "ua": self.headers.get("User-Agent")})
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
        if not u.path.endswith("/WebUntis/jsonrpc.do"):
            self.send_response(404); self.end_headers(); return
        if q.get("school", [""])[0] != "gym-musterstadt":
            return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -8500, "message": "invalid schoolname"}})
        if m == "authenticate":
            p = req.get("params", {})
            if p.get("user") == "max" and p.get("password") == "geheim":
                sid = uuid.uuid4().hex.upper(); SESSIONS.add(sid)
                return self._send({"jsonrpc": "2.0", "id": rid, "result": {"sessionId": sid, "personType": 5, "personId": 1234, "klasseId": 71}}, cookie=sid)
            return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -8504, "message": "bad credentials"}})
        ck = self.headers.get("Cookie", "")
        sid = next((c.split("=", 1)[1] for c in ck.replace(" ", "").split(";") if c.startswith("JSESSIONID=")), None)
        if sid not in SESSIONS:
            return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -8520, "message": "not authenticated"}})
        if m == "logout":
            SESSIONS.discard(sid); return self._send({"jsonrpc": "2.0", "id": rid, "result": None})
        if m == "getTimegridUnits":
            return self._send({"jsonrpc": "2.0", "id": rid, "result": [
                {"day": d, "timeUnits": [{"name": n, "startTime": s, "endTime": e} for n, s, e in GRID]} for d in range(2, 7)]})
        if m == "getTimetable":
            o = req["params"]["options"]
            el = o["element"]
            if el.get("type") != 5 or el.get("id") != 1234:
                return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -8509, "message": "no right for timetable"}})
            d0, d1 = to_date(o["startDate"]), to_date(o["endDate"])
            out, d = [], d0
            while d <= d1:
                if not (datetime.date(2026, 12, 23) <= d <= datetime.date(2027, 1, 6)):  # Weihnachtsferien
                    out += lessons_for(d)
                d += datetime.timedelta(days=1)
            return self._send({"jsonrpc": "2.0", "id": rid, "result": out})
        return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "method not found"}})
    def do_GET(self):
        if self.path == "/_log":
            return self._send(LOG)
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(b"<html>mock</html>")

if __name__ == "__main__":
    print("mock on", PORT, flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
