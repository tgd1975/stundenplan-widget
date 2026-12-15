"""linux/untis.py: Abruf, Fehlertexte, nur https (SI-5), gegen den Mock-Server.
Start: python3 -m unittest linux/test_untis.py   (mit laufendem Mock-Server zusätzlich STUNDENPLAN_MOCK=http://127.0.0.1:8765, siehe Skill lokal-testen)
"""
import dataclasses
import datetime as dt
import io
import json
import unittest
import urllib.error
import urllib.request
from unittest import mock

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (MOCK, SERVER, URL_ALLOWED_RELEASE, _rpc_antwort, sandbox)  # noqa: E402
import abruf  # noqa: E402
import konfig  # noqa: E402
import schluessel  # noqa: E402
import texte  # noqa: E402
import untis as u  # noqa: E402


def _angezeigt(fn) -> str:
    """Der Text, den der Nutzer liest (nicht der feste Text der Diagnose)."""
    try:
        fn()
    except u.UntisError as e:
        return str(e)
    raise AssertionError("kein Fehler")


class HttpsOnly(unittest.TestCase):
    """SI-5: http:// wird abgelehnt – im ausgelieferten Code ohne jede Ausnahme (RFB-15)."""

    def setUp(self):
        patcher = mock.patch.object(u, "url_allowed", URL_ALLOWED_RELEASE)   # die Regel ohne den Ersatz der Tests
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_http_server_rejected(self):
        for server in (f"http://{SERVER}", f"HTTP://{SERVER}", f"ftp://{SERVER}",
                       f"http://127.0.0.1@{SERVER}", "http://10.0.2.2:8765", "http://127.0.0.1:8765",
                       "http://localhost:8765"):
            with self.assertRaises(u.UntisError, msg=server) as e:
                u.Session(server, "gym-musterstadt")
            self.assertIn("https://", str(e.exception))
            with self.assertRaises(u.UntisError, msg=server):
                u._http("POST", server + "/x", {}, b"")

    def test_no_switch_for_local_http(self):
        self.assertFalse(hasattr(u, "ALLOW_LOCAL_HTTP"))
        self.assertEqual(f"https://{SERVER}", u.Session(SERVER, "gym-musterstadt").base)


class Hinweise(unittest.TestCase):
    """RFE-2: Hinweis nach dem Hauptsatz bei -8509 und „kein JSON“; die Diagnose bleibt beim festen Text."""

    def test_keine_berechtigung_nennt_die_klasse(self):
        antwort = {"error": {"code": -8509, "message": "Max Muster"}}
        with mock.patch.object(u, "_http", return_value=(200, json.dumps(antwort))):
            text = _angezeigt(lambda: u.Session(f"https://{SERVER}", "x").rpc("getKlassen"))
        self.assertEqual(f"{texte.RPC_8509} Ggf. beim Zugang eine Klasse eintragen.", text)
        self.assertEqual("-8509: " + texte.RPC_8509, _rpc_antwort(antwort))

    def test_kein_json_nennt_die_server_adresse(self):
        with mock.patch.object(u, "_http", return_value=(200, "<html>Max Muster</html>")):
            text = _angezeigt(lambda: u.Session(f"https://{SERVER}", "x").rpc("getKlassen"))
        self.assertTrue(text.endswith(" Server-Adresse prüfen."), text)
        self.assertNotIn("Max Muster", text)
        self.assertEqual("0: Unerwartete Antwort – kein JSON.", _rpc_antwort("<html>Max Muster</html>"))


class Woche(unittest.TestCase):
    def test_woche_und_freitag(self):
        """„Diese Woche“ endet am Sonntag, „bis Freitag“ am Freitag; ab Samstag zählt die kommende Woche (docs/DESIGN.md)."""
        for tag, sonntag, freitag in ((7, 13, 11), (10, 13, 11), (11, 13, 11), (12, 20, 18), (13, 20, 18), (14, 20, 18)):
            with self.subTest(tag=tag):
                heute = dt.date(2026, 12, tag)
                self.assertEqual((dt.date(2026, 12, sonntag), dt.date(2026, 12, freitag)),
                                 (u.school_week_end(heute), u.school_friday(heute)))


class AgainstMock(unittest.TestCase):

    def setUp(self):
        urllib.request.urlopen(MOCK + "/_config?examsRest=200").read()

    def test_student_account(self):
        acc = u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim")
        self.assertEqual(1, len(acc.children))
        cd = acc.children[0]
        self.assertEqual((1234, "Max Muster", 71, "8b"), (cd.child.id, cd.child.name, cd.child.classId, cd.child.className))
        self.assertEqual({}, cd.errors)
        self.assertTrue(cd.lessons and all(l.periodFrom for l in cd.lessons))
        self.assertEqual(4, len(cd.homework)); self.assertEqual(1, sum(h.completed for h in cd.homework))
        self.assertEqual(2, len(cd.exams)); self.assertEqual("Mathematik", cd.exams[0].subject)
        self.assertEqual({"absence", "late", "entry"}, {c.kind for c in cd.classreg})   # zwei Abrufe, eine Liste
        self.assertEqual({"news", "message"}, {m.kind for m in acc.messages})
        self.assertEqual("Schulfrei am Freitag", next(m for m in acc.messages if m.kind == "news").subject)
        log = json.loads(urllib.request.urlopen(MOCK + "/_log").read())
        rest = [x for x in log if "/api/rest/" in x["path"] and not x["path"].endswith("app/data")]
        self.assertTrue(rest and all(x["tenant"] == "4711" and x["auth"].startswith("Bearer ") for x in rest[-4:]))

    def test_ferien_nur_auf_wunsch(self):
        # Standard: keine Ferien, auch an einem Tag mitten in den Weihnachtsferien des Mocks (RFB-43)
        weihnachten = dt.date(2026, 12, 24)
        lessons = lambda: u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim", today=weihnachten).children[0].lessons
        self.assertTrue(lessons())
        urllib.request.urlopen(MOCK + "/_config?ferien=1").read()
        try:
            self.assertEqual([], lessons())
        finally:
            urllib.request.urlopen(MOCK + "/_config?ferien=0").read()
        self.assertTrue(lessons())

    def test_parent_account_two_children(self):
        acc = u.fetch_account(MOCK, "gym-musterstadt", "eltern", "geheim")
        names = [c.child.name for c in acc.children]
        self.assertEqual(["Max Muster", "Mia Muster"], names)
        mia = acc.children[1]
        self.assertEqual((52, "5a"), (mia.child.classId, mia.child.className))
        self.assertEqual(2, len(mia.homework))            # nur Mias Klasse
        self.assertEqual(["Deutsch"], [e.subject for e in mia.exams])
        self.assertEqual(["entry"], [c.kind for c in mia.classreg])
        self.assertTrue(all(l.className == "5a" for l in mia.lessons))

    def test_exam_fallback_to_legacy(self):
        urllib.request.urlopen(MOCK + "/_config?examsRest=403").read()
        try:
            acc = u.fetch_account(MOCK, "gym-musterstadt", "eltern", "geheim")
        finally:
            urllib.request.urlopen(MOCK + "/_config?examsRest=200").read()
        self.assertEqual(["Deutsch"], [e.subject for e in acc.children[1].exams])
        self.assertEqual(2, len(acc.children[0].exams))
        self.assertNotIn("exams", acc.children[0].errors)

    def test_classreg_method_missing(self):
        """Web-Abruf abgewiesen und JSON-RPC -32601: erst dann „nicht freigegeben“."""
        urllib.request.urlopen(MOCK + "/_config?classregWeb=404&classreg=0").read()
        try:
            acc = u.fetch_account(MOCK, "gym-musterstadt", "eltern", "geheim")
        finally:
            urllib.request.urlopen(MOCK + "/_config?classregWeb=200&classreg=1").read()
        self.assertEqual(u.CLASSREG_NOT_OFFERED, acc.children[0].errors["classreg"])
        self.assertNotIn("absences", acc.children[0].errors)    # Abwesenheiten kommen trotzdem

    def test_classreg_ueber_den_web_abruf(self):
        """Ohne JSON-RPC (-32601) kommen die Einträge über api/classreg/classregevents – kein „nicht freigegeben“."""
        urllib.request.urlopen(MOCK + "/_config?classreg=0").read()
        try:
            acc = u.fetch_account(MOCK, "gym-musterstadt", "eltern", "geheim")
        finally:
            urllib.request.urlopen(MOCK + "/_config?classreg=1").read()
        max_, mia = acc.children
        self.assertEqual({}, max_.errors)
        eintraege = [c for c in max_.classreg if c.kind == "entry"]
        self.assertEqual([("Hausübung vergessen", "Deutsch", ""), ("Mitarbeit", "Mathematik", "Sehr gute Mitarbeit bei der Gruppenarbeit")],
                         [(c.title, c.subject, c.text) for c in eintraege])   # Zahl- und ISO-Format, Grund oder Kategorie
        self.assertTrue(all(c.date > 20200101 for c in eintraege))
        self.assertEqual([("Turnsachen vergessen", "Sport")], [(c.title, c.subject) for c in mia.classreg if c.kind == "entry"])

    def test_classreg_nur_zeilen_des_kindes(self):
        urllib.request.urlopen(MOCK + "/_config?classregFremd=1").read()
        try:
            acc = u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim")
        finally:
            urllib.request.urlopen(MOCK + "/_config?classregFremd=0").read()
        titel = [c.title for c in acc.children[0].classreg if c.kind == "entry"]
        self.assertEqual(["Hausübung vergessen", "Mitarbeit", "Ohne Kennung"], titel)   # fremdes Kind weg, ohne studentId bleibt

    def test_server_version_aus_der_startseite(self):
        acc = u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim")
        self.assertEqual("2027.5.4", acc.serverVersion)
        self.assertEqual("2027.5.4", u.account_from_json(u.account_to_json(acc)).serverVersion)   # Zwischenspeicher
        for startseite in (0, 2):   # 404 und eine Seite ohne Version: unbekannt, kein Fehler
            urllib.request.urlopen(MOCK + f"/_config?startseite={startseite}").read()
            try:
                acc = u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim")
            finally:
                urllib.request.urlopen(MOCK + "/_config?startseite=1").read()
            self.assertEqual(("", ""), (acc.serverVersion, acc.error))
            self.assertEqual({}, acc.children[0].errors)

    def test_startseite_mit_weiterleitung_wird_nicht_verfolgt(self):
        """SI-5: eine 302 (hier auf http://, mit Version) heißt „unbekannt“; kein Fehler, ein Abruf, nie das Ziel."""
        urllib.request.urlopen(MOCK + "/_config?startseite=3").read()
        n = len(json.loads(urllib.request.urlopen(MOCK + "/_log").read()))
        try:
            acc = u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim")
        finally:
            urllib.request.urlopen(MOCK + "/_config?startseite=1").read()
        verlauf = json.loads(urllib.request.urlopen(MOCK + "/_log").read())[n:]
        self.assertEqual(("", ""), (acc.serverVersion, acc.error))
        self.assertEqual({}, acc.children[0].errors)
        self.assertEqual(1, len([x for x in verlauf if x["path"] in ("/WebUntis", "/WebUntis/")]))
        self.assertEqual([], [x for x in verlauf if x["path"].startswith("/WebUntis/static/")])

    def test_version_nur_aus_ziffern(self):
        for html, erwartet in (('<script src="https://c.example/WebUntis/static/2027.5.4/a.js">', "2027.5.4"),
                               ('static/2026.11.12/x static/2027.1.1/y', "2026.11.12"),
                               ('static/abc.1.2/', ""), ('static/2027.5/', ""), ("", ""),
                               ('static/2027.5.4"><script>alert(1)</script>', "2027.5.4")):
            with mock.patch.object(u, "_http", return_value=(200, html)):
                self.assertEqual(erwartet, u.Session(f"https://{SERVER}", "x").server_version(), html)
        with mock.patch.object(u, "_http", return_value=(404, 'static/2027.5.4/')):
            self.assertEqual("", u.Session(f"https://{SERVER}", "x").server_version())
        with mock.patch.object(u, "_http", side_effect=u.UntisError(0, "weg", connection=True)):
            self.assertEqual("", u.Session(f"https://{SERVER}", "x").server_version())

    def test_bad_login(self):
        with self.assertRaises(u.UntisError) as e:
            u.fetch_account(MOCK, "gym-musterstadt", "eltern", "falsch")
        self.assertEqual(-8504, e.exception.code)

    def test_school_search(self):
        with mock.patch.object(u, "SEARCH_URLS", []):   # RFB-21: bei einer Fehlantwort nie auf die echte Schulsuche ausweichen
            r = u.search_schools("muster", [MOCK + "/schoolquery2"])
        self.assertEqual("gym-musterstadt", r[0]["loginName"])


VERSION_UNGEPRUEFT = "Unerwartete Antwort – mit WebUntis 2027.5.4 nicht geprüft."   # fester Text (gemeinsam/texte.json)


class AbrufRobust(unittest.TestCase):
    """Sollverhalten des Abrufs (Konzept review.md, Inhalt 2, RF-2) gegen den Mock; Fälle über /_config?fehler=…
    (Kopf von tools/mock_untis.py). Dieselben Fälle prüfen Android, iPhone/Mac und Windows."""

    HEUTE = dt.date(2026, 12, 7)   # ein Montag vor den Ferien des Mocks: der Stundenplan hängt nicht vom Tag des Laufs ab

    REST = "rest/view/v1/"

    def setUp(self):
        self.config("reset=1")
        self.addCleanup(self.config, "reset=1")

    @staticmethod
    def config(query):
        urllib.request.urlopen(f"{MOCK}/_config?{query}").read()

    @staticmethod
    def log():
        return json.loads(urllib.request.urlopen(MOCK + "/_log").read())

    def abruf(self, user="eltern", **kw):
        self.config("heute=20261207")
        n = len(self.log())
        try:
            return u.fetch_account(MOCK, "gym-musterstadt", user, "geheim", today=self.HEUTE, **kw)
        finally:
            self.verlauf = self.log()[n:]

    def anmeldungen(self):
        return [x["method"] for x in self.verlauf if x["method"] in ("authenticate", "logout")]

    # -------------------------------------------------------------- 401
    def test_401_einmal_je_sitzung_abmelden_und_neu_anmelden(self):
        self.config(f"fehler={self.REST}exams:401:1")
        acc = self.abruf()
        self.assertEqual(["authenticate", "logout", "authenticate", "logout"], self.anmeldungen())
        self.assertEqual([{}, {}], [c.errors for c in acc.children])
        self.assertEqual(2, len(acc.children[0].exams))

    def test_401_danach_ist_es_ein_fehler_des_bereichs(self):
        self.config(f"fehler={self.REST}exams:401")
        acc = self.abruf()
        self.assertEqual(2, self.anmeldungen().count("authenticate"))   # nicht je Kind und Bereich eine weitere
        for cd in acc.children:
            self.assertTrue(cd.errors["exams"].startswith("HTTP-Fehler 401"), cd.errors)
            self.assertEqual(["exams"], list(cd.errors))
            self.assertTrue(cd.homework)
        self.assertEqual("", acc.error)

    def test_neuanmeldung_gescheitert_ist_ein_fehler_des_zugangs(self):
        self.config(f"fehler={self.REST}exams:401:1,authenticate:rpc-8504:-1:1")
        with self.assertRaises(u.UntisError) as e:
            self.abruf()
        self.assertEqual((-8504, True), (e.exception.code, e.exception.account))
        self.assertEqual(["authenticate", "logout", "authenticate"], self.anmeldungen())

    def test_neuanmeldung_gescheitert_stoppt_die_automatische_wiederholung(self):
        konto = konfig.Account("a1", MOCK, "gym-musterstadt", "eltern")
        with sandbox():
            schluessel.store_password(konto, "geheim")
            gut = abruf.refresh_account(konto)
            self.assertEqual(2, len(gut.children))
            self.config(f"fehler={self.REST}exams:401:1,authenticate:rpc-8504:-1:1")
            data = abruf.refresh_account(konto)
            self.assertEqual(-8504, data.errorCode)
            self.assertEqual(2, len(data.children))                 # die alten Daten bleiben
            self.assertFalse(abruf.needs_refresh(konfig.Config(), data))   # und es wird nicht von selbst erneut angemeldet

    # -------------------------------------------------------------- Kinderliste
    def test_kinderliste_ohne_antwort_ist_ein_fehler_des_zugangs(self):
        for art in ("abbruch", "503"):
            self.config("reset=1")
            self.config(f"fehler={self.REST}timetable/menu:{art}")
            with self.assertRaises(u.UntisError) as e:
                self.abruf()
            self.assertTrue(e.exception.connection and not e.exception.account, art)
            self.assertEqual(["authenticate", "logout"], self.anmeldungen())

    def test_kinderliste_ohne_antwort_laesst_die_alten_daten_stehen(self):
        konto = konfig.Account("a1", MOCK, "gym-musterstadt", "eltern")
        with sandbox():
            schluessel.store_password(konto, "geheim")
            abruf.refresh_account(konto)
            self.config(f"fehler={self.REST}timetable/menu:abbruch")
            data = abruf.refresh_account(konto)
            self.assertIn("Keine Verbindung", data.error)
            self.assertEqual(["Max Muster", "Mia Muster"], [c.child.name for c in data.children])
            self.assertTrue(data.children[0].homework)
            self.assertTrue(abruf.needs_refresh(konfig.Config(), data) or data.fetchedAt)   # später wieder (5 min)

    def test_kinderliste_401_nach_der_neuanmeldung_ist_ein_fehler_des_zugangs(self):
        for fehler in (f"{self.REST}timetable/menu:401", f"{self.REST}timetable/menu:401,{self.REST}app/data:401"):
            self.config("reset=1")
            self.config(f"fehler={fehler}")
            with self.assertRaises(u.UntisError) as e:
                self.abruf()
            self.assertEqual((401, True), (e.exception.code, e.exception.account), fehler)
            self.assertEqual(["authenticate", "logout", "authenticate", "logout"], self.anmeldungen())   # nur eine Neuanmeldung

    def test_kinderliste_401_laesst_die_alten_daten_stehen(self):
        konto = konfig.Account("a1", MOCK, "gym-musterstadt", "eltern")
        with sandbox():
            schluessel.store_password(konto, "geheim")
            abruf.refresh_account(konto)
            self.config(f"fehler={self.REST}timetable/menu:401,{self.REST}app/data:401")
            data = abruf.refresh_account(konto)
            self.assertEqual(401, data.errorCode)
            self.assertEqual(["Max Muster", "Mia Muster"], [c.child.name for c in data.children])   # nicht leer, nicht überschrieben
            self.assertTrue(data.children[0].homework)

    def test_kinderliste_abgesagt_faellt_auf_die_naechste_quelle_zurueck(self):
        self.config(f"fehler={self.REST}timetable/menu:403")
        acc = self.abruf()
        self.assertEqual(["Max Muster", "Mia Muster"], [c.child.name for c in acc.children])

    # -------------------------------------------------------------- unerwartete Antworten
    def test_bereich_mit_unerwarteter_antwort(self):
        self.config(f"fehler={self.REST[:-1]}/classreg/homework/list:kaputt")
        acc = self.abruf()
        for cd in acc.children:
            self.assertEqual({"homework": VERSION_UNGEPRUEFT}, cd.errors)   # Anzeige: mit der Version der Schule
            self.assertEqual({"homework": "0: " + u.UNEXPECTED}, cd.errorsReport)   # Diagnose: fester Text (SI-7)
            self.assertTrue(cd.lessons and cd.exams)
        self.assertEqual("", acc.error)

    def test_unerwartete_antwort_ohne_bekannte_version_ohne_hinweis(self):
        self.config("startseite=0")
        self.config(f"fehler={self.REST[:-1]}/classreg/homework/list:kaputt")
        acc = self.abruf()
        self.assertEqual({"homework": u.UNEXPECTED}, acc.children[0].errors)
        self.assertEqual("", acc.serverVersion)

    def test_nur_unerwartete_antworten_nennen_die_version(self):
        """Verbindungsfehler und 403 bleiben, wie sie sind."""
        self.config(f"fehler={self.REST}messages:403,classreg/absences:503")
        acc = self.abruf("max")
        self.assertEqual(["absences"], list(acc.children[0].errors))
        self.assertNotIn("nicht geprüft", acc.children[0].errors["absences"])
        self.assertTrue(acc.messagesError and "nicht geprüft" not in acc.messagesError)

    def test_bereich_mit_html_statt_json(self):
        """Eine geänderte Schulversion liefert typisch HTML statt JSON: auch das nennt die Version (Anzeige), die Diagnose
        behält den festen Text „kein JSON“."""
        self.config(f"fehler={self.REST}exams:keinjson")
        acc = self.abruf()
        self.assertEqual(["exams"], list(acc.children[0].errors))
        self.assertEqual(VERSION_UNGEPRUEFT, acc.children[0].errors["exams"])
        self.assertEqual("0: " + u.texte.FEHLER_KEIN_JSON_KURZ, acc.children[0].errorsReport["exams"])
        self.assertTrue(acc.children[0].homework)

    def test_html_statt_json_ohne_bekannte_version_bleibt_der_alte_text(self):
        self.config("startseite=0")
        self.config(f"fehler={self.REST}exams:keinjson")
        acc = self.abruf()
        self.assertTrue(acc.children[0].errors["exams"].startswith("Unerwartete Antwort ("))
        self.assertIn("kein JSON", acc.children[0].errors["exams"])
        self.assertNotIn("nicht geprüft", acc.children[0].errors["exams"])

    def test_html_statt_json_im_klassenbuch_nennt_die_version(self):
        self.config("fehler=classreg/classregevents:keinjson")
        acc = self.abruf()
        self.assertEqual(VERSION_UNGEPRUEFT, acc.children[0].errors["classreg"])
        self.assertEqual([], [x for x in self.verlauf if x["method"] == "getClassregEvents"])   # keine Absage: kein Rückfall

    def test_bereich_mit_text_statt_liste_im_rpc(self):
        self.config("classregWeb=404&fehler=getClassregEvents:kaputt")
        acc = self.abruf()
        self.assertEqual(["classreg"], list(acc.children[0].errors))
        self.assertTrue(acc.children[0].lessons)

    def test_bereich_mit_text_statt_zeilen_im_web_abruf(self):
        self.config("fehler=classreg/classregevents:kaputt")
        acc = self.abruf()
        self.assertEqual(["classreg"], list(acc.children[0].errors))
        self.assertEqual(VERSION_UNGEPRUEFT, acc.children[0].errors["classreg"])
        self.assertEqual([], [x for x in self.verlauf if x["method"] == "getClassregEvents"])   # keine Absage: kein Rückfall
        self.assertTrue(acc.children[0].lessons)

    def test_ausnahme_beim_auslesen_ist_ein_fehler_des_bereichs(self):
        with mock.patch.object(u, "parse_exam_rest", side_effect=KeyError("x")):
            acc = self.abruf()
        for cd in acc.children:
            self.assertEqual({"exams": VERSION_UNGEPRUEFT}, cd.errors)
            self.assertTrue(cd.homework and cd.lessons)

    def test_unmoegliche_tage_zaehlen_nicht(self):
        self.config("ungueltigesDatum=1")
        acc = self.abruf("max")
        cd = acc.children[0]
        self.assertEqual({}, cd.errors)
        self.assertEqual(4, len(cd.homework))
        self.assertFalse([l for l in cd.lessons if l.date == 20261345])
        self.assertEqual([0, 0, 0, 0], [u.parse_date(x) for x in ("2026-02-30", 20261345, "20261301", float("nan"))])
        self.assertEqual(20240229, u.parse_date("2024-02-29"))   # Schalttag

    def test_ueberfaellige_hausuebungen_sind_abgeleitet_auf_beiden_wegen(self):
        """WebUntis kennt neben `completed` kein Feld „überfällig“ (weder REST noch alte Schnittstelle): überfällig ist nicht
        erledigt und fällig vor heute (u.homework_overdue); der Mock liefert dafür nur completed und dueDate."""
        self.config("ueberfaellig=1")
        for rest in (200, 403):   # REST und der Rückfall auf api/homeworks/lessons
            with self.subTest(rest=rest):
                self.config(f"homeworkRest={rest}")
                hw = self.abruf("max").children[0].homework
                self.assertEqual(4 + 3, len(hw))
                self.assertEqual({"completed", "dueDate", "date", "id", "subject", "text", "remark"},
                                 {f.name for f in dataclasses.fields(hw[0])})
                spaet = [h.text for h in u.homework_view(hw, self.HEUTE, True) if u.homework_overdue(h, self.HEUTE)]
                self.assertEqual(["Vocabulary Unit 3 wiederholen", "Gedicht auswendig lernen"], spaet)   # nach Termin, nicht die alte
                self.assertEqual([], [h for h in u.homework_view(hw, self.HEUTE) if u.homework_overdue(h, self.HEUTE)])
        self.config("reset=1")

    def test_http_ausnahmen_sind_verbindungsfehler(self):
        import http.client
        for ausnahme in (http.client.IncompleteRead(b""), http.client.BadStatusLine("x"), http.client.LineTooLong("x")):
            with mock.patch.object(u._opener, "open", side_effect=ausnahme):
                with self.assertRaises(u.UntisError) as e:
                    u._http("GET", "https://x.example/", {})
            self.assertTrue(e.exception.connection, ausnahme)
        with mock.patch.object(u._opener, "open", side_effect=http.client.InvalidURL("x")):
            with self.assertRaises(u.UntisError) as e:
                u._http("GET", "https://x.example/", {})
        self.assertEqual(("Ungültige Server-Adresse.", False), (str(e.exception), e.exception.connection))

    # -------------------------------------------------------------- Verbindungsfehler im Bereich
    def test_verbindungsfehler_im_bereich_behaelt_die_letzten_daten(self):
        gut = self.abruf()
        for ziel, art, bereich in ((f"{self.REST}exams", "abbruch", "exams"), (f"{self.REST[:-1]}/classreg/homework/list", "503", "homework"),
                                   ("getTimetable", "503", "timetable"), (f"{self.REST[:-1]}/classreg/homework/list", "502", "homework")):
            self.config("reset=1")
            self.config(f"fehler={ziel}:{art}")
            acc = self.abruf(previous=gut)
            for neu, alt in zip(acc.children, gut.children):
                self.assertEqual(alt.__dict__[{"exams": "exams", "homework": "homework", "timetable": "lessons"}[bereich]],
                                 neu.__dict__[{"exams": "exams", "homework": "homework", "timetable": "lessons"}[bereich]], ziel)
                self.assertEqual([bereich], list(neu.errors), ziel)
                self.assertEqual((alt.child.classId, alt.child.className), (neu.child.classId, neu.child.className))
            self.assertEqual(gut.children[0].lessons[:1], acc.children[0].lessons[:1])
            self.assertTrue(acc.children[0].errors[bereich].startswith(("Keine Verbindung", "HTTP-Fehler 50")))
            self.assertEqual("", acc.error)
            # ohne letzte Daten: leer, dazu der Fehler (wie bisher)
            leer = self.abruf()
            self.assertEqual([], leer.children[0].__dict__[{"exams": "exams", "homework": "homework", "timetable": "lessons"}[bereich]])

    def test_klassenbuch_und_abwesenheiten_bleiben_getrennt_erhalten(self):
        gut = self.abruf()
        self.config("fehler=classreg/absences:abbruch")
        acc = self.abruf(previous=gut)
        self.assertEqual(sorted(c.kind for c in gut.children[0].classreg), sorted(c.kind for c in acc.children[0].classreg))
        self.assertEqual(["absences"], list(acc.children[0].errors))
        self.config("reset=1")
        self.config("fehler=classreg/classregevents:abbruch")
        acc = self.abruf(previous=gut)
        self.assertEqual(sorted(c.kind for c in gut.children[0].classreg), sorted(c.kind for c in acc.children[0].classreg))
        self.assertEqual(["classreg"], list(acc.children[0].errors))

    def test_verbindungsfehler_im_rpc_rueckfall_bleibt_ein_verbindungsfehler(self):
        """Web-Abruf abgewiesen (404), der Rückfall bricht ab: kein „nicht freigegeben“, die letzten Einträge bleiben."""
        gut = self.abruf()
        self.config("classregWeb=404&fehler=getClassregEvents:abbruch")
        acc = self.abruf(previous=gut)
        self.assertEqual(["classreg"], list(acc.children[0].errors))
        self.assertTrue(acc.children[0].errors["classreg"].startswith("Keine Verbindung"))
        self.assertNotEqual(u.CLASSREG_NOT_OFFERED, acc.children[0].errors["classreg"])
        self.assertEqual(sorted(c.kind for c in gut.children[0].classreg), sorted(c.kind for c in acc.children[0].classreg))

    def test_web_abruf_fragt_60_tage_bis_heute(self):
        self.abruf()
        abrufe = [x for x in self.verlauf if x["path"] == "/WebUntis/api/classreg/classregevents"]
        self.assertEqual(2, len(abrufe))   # je Kind einer
        self.assertEqual([(60, 0)] * 2, [(x["von"], x["bis"]) for x in abrufe])

    def test_absage_des_servers_leert_den_bereich_wie_bisher(self):
        gut = self.abruf()
        self.config("fehler=classreg/absences:403")
        acc = self.abruf(previous=gut)
        cd = acc.children[0]
        self.assertEqual(["absences"], list(cd.errors))
        self.assertEqual(["entry", "entry"], [c.kind for c in cd.classreg])   # die Abwesenheiten sind weg, nicht erhalten

    # -------------------------------------------------------------- Mitteilungen
    def test_mitteilungen_gescheitert_nachrichten_des_tages_kommen(self):
        self.config("messagesRest=403")
        acc = self.abruf("max")
        self.assertEqual("Keine Berechtigung (von der Schule nicht freigegeben).", acc.messagesError)
        self.assertEqual(["news"], [m.kind for m in acc.messages])

    def test_nachrichten_des_tages_fehlen_ist_kein_fehler(self):
        self.config("news=404")
        acc = self.abruf("max")
        self.assertEqual("", acc.messagesError)
        self.assertEqual(["message", "message"], [m.kind for m in acc.messages])

    def test_beide_quellen_gescheitert(self):
        self.config("messagesRest=403&news=403")
        acc = self.abruf("max")
        self.assertNotEqual("", acc.messagesError)
        self.assertEqual([], acc.messages)

    def test_mitteilungen_ohne_antwort_behalten_die_letzten(self):
        gut = self.abruf("max")
        self.config(f"fehler={self.REST}messages:abbruch")
        acc = self.abruf("max", previous=gut)
        self.assertTrue(acc.messagesError.startswith("Keine Verbindung"))
        self.assertEqual([m.subject for m in gut.messages if m.kind == "message"],
                         [m.subject for m in acc.messages if m.kind == "message"])
        self.assertEqual(["news"], [m.kind for m in acc.messages if m.kind == "news"])   # frisch, nicht von gestern

    # -------------------------------------------------------------- Namen
    def test_leerer_name_wird_kind_mit_nummer(self):
        self.config("namenLeer=1")
        acc = self.abruf()
        self.assertEqual(["Kind 1234", "Kind 1235"], [c.child.name for c in acc.children])
        self.assertEqual("Kind", u.first_name(acc.children[0].child.name))
        self.assertEqual(("", "Max", "Max"), (u.first_name(""), u.first_name("Max Muster"), u.first_name("  Max  ")))
        # die Übersicht stürzt auch bei einem leeren Namen nicht ab
        kinder = [u.ChildData(u.Child(1, "")), u.ChildData(u.Child(2, "  "))]
        self.assertEqual([], u.overview(kinder, [], dt.datetime(2026, 12, 7, 8, 0)))

    # -------------------------------------------------------------- Rückfälle
    def test_hausuebungen_rueckfall_bei_400_403_404_405(self):
        for status in (400, 403, 404, 405):
            self.config(f"homeworkRest={status}")
            acc = self.abruf("max")
            self.assertEqual({}, acc.children[0].errors, status)
            self.assertEqual(4, len(acc.children[0].homework), status)
            self.assertTrue([x for x in self.verlauf if x["path"].endswith("api/homeworks/lessons")], status)

    def test_hausuebungen_ohne_rueckfall_bei_5xx(self):
        self.config("homeworkRest=500")
        acc = self.abruf("max")
        self.assertTrue(acc.children[0].errors["homework"].startswith("HTTP-Fehler 500"))
        self.assertFalse([x for x in self.verlauf if x["path"].endswith("api/homeworks/lessons")])

    def test_zeitraum_wird_bei_7004_und_8507_kleiner(self):
        spans = lambda: [x["span"] for x in self.verlauf if x["method"] == "getTimetable"]
        self.config("fehler=getTimetable:rpc-7004:1")
        acc = self.abruf("max")
        self.assertEqual([13, 6], spans())
        self.assertTrue(acc.children[0].lessons)
        self.config("reset=1")
        self.config("fehler=getTimetable:rpc-8507:2")
        acc = self.abruf("max")
        self.assertEqual([13, 6, 2], spans())
        self.assertTrue(acc.children[0].lessons)
        self.config("reset=1")
        self.config("fehler=getTimetable:rpc-7004")
        acc = self.abruf("max")
        self.assertEqual([13, 6, 2, 0], spans())
        self.assertEqual(([], {}), (acc.children[0].lessons, acc.children[0].errors))   # Ferien: kein Fehler

    def test_klassenbuch_ohne_element_bei_32602(self):
        self.config("classregWeb=404&classregElement=0")
        acc = self.abruf("max")
        self.assertEqual([True, False], [x["element"] for x in self.verlauf if x["method"] == "getClassregEvents"])
        self.assertEqual(2, len([c for c in acc.children[0].classreg if c.kind == "entry"]))
        self.assertEqual({}, acc.children[0].errors)

    def test_geloeschte_tests_bleiben_weg(self):
        self.config("examsDeleted=1")
        acc = self.abruf("max")
        self.assertEqual(2, len(acc.children[0].exams))
        self.assertNotIn("Gelöscht", [e.name for e in acc.children[0].exams])

    def test_klassenbucheintraege_vor_abwesenheiten(self):
        self.abruf("max")
        wege = [x["path"] for x in self.verlauf]
        self.assertLess(next(i for i, w in enumerate(wege) if w.endswith("classreg/classregevents")),
                        next(i for i, w in enumerate(wege) if w.endswith("absences/students")))

    def test_web_abruf_zuerst_json_rpc_nur_als_rueckfall(self):
        self.abruf("max")
        self.assertEqual([], [x for x in self.verlauf if x["method"] == "getClassregEvents"])
        web = [x for x in self.verlauf if x["path"].endswith("classreg/classregevents")]
        self.assertEqual(1, len(web))
        self.assertTrue(web[0]["cookie"] and not web[0]["auth"])   # Sitzungs-Cookie wie bei den Abwesenheiten
        start = [x for x in self.verlauf if x["path"] == "/WebUntis/"]
        self.assertEqual(1, len(start))
        self.assertEqual((None, None), (start[0]["cookie"], start[0]["auth"]))   # die Startseite geht ohne Cookie und Token (SI-4)
        for status in (400, 403, 404, 405):   # abgewiesen: Rückfall auf JSON-RPC
            self.config(f"reset=1&classregWeb={status}")
            acc = self.abruf("max")
            self.assertEqual(2, len([c for c in acc.children[0].classreg if c.kind == "entry"]), status)
            self.assertEqual({}, acc.children[0].errors, status)
            self.assertIn("getClassregEvents", [x["method"] for x in self.verlauf], status)

    def test_web_abruf_mit_verbindungsfehler_bleibt_ein_verbindungsfehler(self):
        gut = self.abruf("max")
        self.config("fehler=classreg/classregevents:503")
        acc = self.abruf("max", previous=gut)
        self.assertEqual(["classreg"], list(acc.children[0].errors))
        self.assertEqual(sorted(c.kind for c in gut.children[0].classreg), sorted(c.kind for c in acc.children[0].classreg))
        self.assertEqual([], [x for x in self.verlauf if x["method"] == "getClassregEvents"])   # kein Rückfall bei 503


class Grundregeln(unittest.TestCase):
    """RFB-21, SI-2 und RFB-34: kleine Regeln der Referenz."""

    def test_login_lehnt_ein_leeres_passwort_selbst_ab(self):
        """Verteidigung in der Tiefe (SI-2): ein leeres Passwort zählt beim Server als Fehlversuch – nie senden."""
        for leer in ("", None):
            with self.subTest(leer), mock.patch.object(u, "_http", side_effect=AssertionError("kein Netz")):
                with self.assertRaises(u.UntisError) as e:
                    u.Session(f"https://{SERVER}", "x").login("eltern", leer)
                self.assertEqual((0, texte.SCHLUESSEL_KEIN_PASSWORT, texte.SCHLUESSEL_KEIN_PASSWORT_KURZ),
                                 (e.exception.code, str(e.exception), e.exception.fixed))

    def test_http_fehler_wird_geschlossen(self):
        fp = io.BytesIO(b'{"error": 1}')
        fehler = urllib.error.HTTPError("https://x/", 500, "x", {}, fp)
        with mock.patch.object(u._opener, "open", side_effect=fehler):
            self.assertEqual((500, '{"error": 1}'), u._http("GET", "https://x/", {}))
        self.assertTrue(fp.closed)

    def test_schulsuche_faellt_bei_einer_fehlantwort_nicht_auf_den_echten_host(self):
        gesehen = []

        def antwort(methode, url, kopf, body=None):
            gesehen.append(url)
            return 200, "<html>kein JSON</html>"
        with mock.patch.object(u, "_http", side_effect=antwort), mock.patch.object(u, "SEARCH_URLS", []):
            with self.assertRaises(u.UntisError):
                u.search_schools("muster", ["https://mock.test/schoolquery2"])
        self.assertEqual(["https://mock.test/schoolquery2"], gesehen)

    def test_bald_faellig(self):
        heute = dt.date(2026, 12, 7)
        self.assertTrue(u.homework_due_soon(u.Homework(1, "M", 20261208), heute))      # morgen
        self.assertFalse(u.homework_due_soon(u.Homework(1, "M", 20261209), heute))     # übermorgen
        self.assertFalse(u.homework_due_soon(u.Homework(1, "M", 20261207, completed=True), heute))   # erledigt
        self.assertTrue(u.exam_due_soon(u.Exam(1, 20261210, 800, 930, "M", "Test"), heute))   # in drei Tagen
        self.assertFalse(u.exam_due_soon(u.Exam(1, 20261211, 800, 930, "M", "Test"), heute))

    def test_mitteilungen_aus_zwei_zugaengen_nur_einmal(self):
        a, b = u.Message(31, "message", 20261129, subject="Elternabend"), u.Message(31, "message", 20261129, subject="Elternabend")
        neu = u.Message(31, "news", 20261129, subject="Schulfrei")   # gleiche Nummer, andere Art: bleibt
        self.assertEqual([b, neu], u.unique_messages([a, neu, b]))


class Randfaelle(unittest.TestCase):
    """Eingaben und Antworten am Rand (GU-11): jede Behauptung steht im Test – was der Nutzer liest, was die Diagnose festhält,
    was nie die Leitung erreicht. Ohne Mock-Server: die Netzschicht ist ersetzt."""

    def sitzung(self, **ersatz):
        s = u.Session("https://webuntis.test", "gym-test")
        for name, wert in ersatz.items():
            setattr(s, name, wert if callable(wert) else (lambda *a, _w=wert, **k: _w))
        return s

    # ---------------------------------------------------------------- kleine Funktionen
    def test_uhrzeit_aus_nan_und_unendlich_ist_null(self):
        self.assertEqual(0, u.parse_time(float("nan")))
        self.assertEqual(0, u.parse_time(float("inf")))
        self.assertEqual(745, u.parse_time(745.0))

    def test_server_und_schule_aus_der_adresse(self):
        self.assertEqual("", u.normalize_server(""))
        self.assertEqual("", u.normalize_server(None))
        self.assertEqual("gym test", u.school_from_url("nessa.webuntis.com/WebUntis/?school=gym%20test&x=1"))
        self.assertEqual("", u.school_from_url("https://nessa.webuntis.com/WebUntis/"))

    def test_leerer_stundenraster_aendert_nichts(self):
        lessons = [object()]
        self.assertIs(lessons, u.apply_timegrid(lessons, []))

    def test_namenslisten_ueberspringen_fremdes(self):
        self.assertEqual(("a", "A", "", False), u._names([1, "x", {"name": "a", "longname": "A"}]))

    def test_klassenbuchzeile_mit_unlesbarer_schueler_nummer_bleibt(self):
        kind = u.Child(1234, "Max")
        zeile = {"createDate": "2026-12-07", "text": "t", "eventReasonName": "g", "studentId": "abc"}
        self.assertIsNotNone(u.parse_classreg_row(zeile, kind))
        self.assertIsNone(u.parse_classreg_row({**zeile, "studentId": 1235}, kind))   # anderes Kind
        self.assertIsNone(u.parse_classreg_row("text", kind))

    def test_http_fehler_ohne_lesbaren_koerper_hat_keinen_text(self):
        class Kaputt(io.BytesIO):
            def read(self, *a):
                raise OSError("Verbindung weg")
        fehler = urllib.error.HTTPError("https://x/", 502, "x", {}, Kaputt())
        with mock.patch.object(u._opener, "open", side_effect=fehler):
            self.assertEqual((502, ""), u._http("GET", "https://x/", {}))

    # ---------------------------------------------------------------- Schulsuche
    def _suche(self, antworten):
        gesehen = []

        def http(methode, url, kopf, body=None):
            gesehen.append(url)
            return antworten[len(gesehen) - 1]
        return http, gesehen

    def test_schulsuche_zu_kurz_ruft_nichts_auf(self):
        with mock.patch.object(u, "_http", side_effect=AssertionError("kein Aufruf")):
            with self.assertRaises(u.UntisError) as e:
                u.search_schools(" ab ")
        self.assertEqual((-6003, texte.FEHLER_SUCHE_ZU_KURZ), (e.exception.code, str(e.exception)))

    def test_schulsuche_fehler_des_servers_nennen_den_festen_text_nie_die_meldung(self):
        for code, text in ((-8500, u.RPC_ERRORS[-8500]), (-6003, u.RPC_ERRORS.get(-6003))):
            http, gesehen = self._suche([(200, json.dumps({"error": {"code": code, "message": "Max Muster"}}))])
            with mock.patch.object(u, "_http", side_effect=http), mock.patch.object(u, "SEARCH_URLS", []):
                with self.assertRaises(u.UntisError) as e:
                    u.search_schools("muster", ["https://eins.test/s"])
            self.assertEqual(code, e.exception.code)
            self.assertNotIn("Max Muster", e.exception.fixed)
            if text:
                self.assertEqual(text, e.exception.fixed)
            self.assertEqual(["https://eins.test/s"], gesehen)   # ein Fehler des Servers: kein weiterer Versuch

    def test_schulsuche_fehler_ohne_code_hat_den_code_minus_eins(self):
        http, _ = self._suche([(200, json.dumps({"error": {"message": "irgendwas"}}))])
        with mock.patch.object(u, "_http", side_effect=http), mock.patch.object(u, "SEARCH_URLS", []):
            with self.assertRaises(u.UntisError) as e:
                u.search_schools("muster", ["https://eins.test/s"])
        self.assertEqual((-1, "irgendwas", texte.FEHLER_WEBUNTIS_KURZ), (e.exception.code, str(e.exception), e.exception.fixed))

    def test_schulsuche_nimmt_die_naechste_adresse_bei_5xx_und_meldet_zuletzt_den_letzten_fehler(self):
        gut = (200, json.dumps({"result": {"schools": [{"loginName": "gym-test"}, "kein Objekt"]}}))
        http, gesehen = self._suche([(503, "{}"), gut])
        with mock.patch.object(u, "_http", side_effect=http), mock.patch.object(u, "SEARCH_URLS", []):
            self.assertEqual([{"loginName": "gym-test"}], u.search_schools("muster", ["https://a.test/s", "https://b.test/s"]))
        self.assertEqual(["https://a.test/s", "https://b.test/s"], gesehen)
        http, _ = self._suche([(503, "{}"), (404, "{}")])
        with mock.patch.object(u, "_http", side_effect=http), mock.patch.object(u, "SEARCH_URLS", []):
            with self.assertRaises(u.UntisError) as e:
                u.search_schools("muster", ["https://a.test/s", "https://b.test/s"])
        self.assertEqual(404, e.exception.code)
        with mock.patch.object(u, "SEARCH_URLS", []):   # keine Adresse: fester Text, kein Absturz
            with self.assertRaises(u.UntisError) as e:
                u.search_schools("muster")
        self.assertEqual(texte.FEHLER_SUCHE_NICHT_ERREICHBAR, str(e.exception))

    # ---------------------------------------------------------------- Sitzung und Anmeldung
    def test_ohne_server_schule_benutzer_oder_passwort_geht_nichts_ueber_die_leitung(self):
        with mock.patch.object(u, "_http", side_effect=AssertionError("kein Aufruf")):
            for server, schule, text in (("", "s", texte.FEHLER_KEIN_SERVER), ("webuntis.test", " ", texte.FEHLER_KEIN_SCHULNAME)):
                with self.assertRaises(u.UntisError) as e:
                    u.Session(server, schule)
                self.assertEqual(text, str(e.exception))
            s = u.Session("webuntis.test", "gym-test")
            with self.assertRaises(u.UntisError) as e:
                s.login("", "geheim")
            self.assertEqual(texte.FEHLER_KEIN_BENUTZER, str(e.exception))
            with self.assertRaises(u.UntisError) as e:   # SI-2: ein leeres Passwort wäre beim Server ein Fehlversuch
                s.login("eltern", "")
            self.assertEqual(texte.SCHLUESSEL_KEIN_PASSWORT, str(e.exception))

    def test_antwort_mit_umleitung_oder_html_vom_server(self):
        s = u.Session("https://webuntis.test", "gym-test")
        with mock.patch.object(u, "_http", return_value=(302, "")):
            with self.assertRaises(u.UntisError) as e:
                s.rpc("getKlassen")
            self.assertEqual(302, e.exception.code)
        with mock.patch.object(u, "_http", return_value=(502, "<html>Bad Gateway</html>")):
            with self.assertRaises(u.UntisError) as e:
                s.rpc("getKlassen")
            self.assertEqual((502, True), (e.exception.code, e.exception.connection))   # die letzten Daten bleiben
        with mock.patch.object(u, "_http", return_value=(200, "<html>Wartung</html>")):
            with self.assertRaises(u.UntisError) as e:
                s.rpc("getKlassen")
            self.assertFalse(e.exception.connection)

    def test_abmelden_scheitert_still_und_vergisst_die_sitzung(self):
        s = self.sitzung(rpc=mock.Mock(side_effect=u.UntisError(0, "weg", connection=True)))
        s.session_id, s.token = "abc", "t"
        s.logout()
        self.assertEqual((None, None), (s.session_id, s.token))

    def test_ohne_sitzungsnummer_scheitert_die_anmeldung(self):
        s = self.sitzung(rpc={"personId": 1})
        with self.assertRaises(u.UntisError) as e:
            s.login("eltern", "geheim")
        self.assertEqual(texte.FEHLER_ANMELDUNG, str(e.exception))

    def test_aufzeichnung_mit_unlesbarem_text_behaelt_die_nutzlast(self):
        s = self.sitzung()
        s.trace = []
        s._record("x", 200, "gerundet", "{kaputt")
        self.assertEqual([("x", 200, "gerundet")], s.trace)

    def test_klasse_per_name_finden_und_nicht_finden(self):
        s = self.sitzung(rpc=[{"id": 52, "name": "5a"}, {"id": 71, "name": " 8B "}])
        self.assertEqual(71, s.find_class_id("8b"))
        with self.assertRaises(u.UntisError) as e:
            s.find_class_id("9z")
        self.assertEqual(texte.FEHLER_KLASSE_NICHT_GEFUNDEN_KURZ, e.exception.fixed)

    # ---------------------------------------------------------------- Kinderliste
    def test_kinderliste_menu_unlesbar_dann_app_dann_das_eigene_konto(self):
        """Jeder Weg darf scheitern, ohne dass die Liste leer bleibt: unlesbares Menü → app/data → bei einem Schülerkonto das Konto selbst."""
        def rest(methode, pfad, *a, **k):
            if pfad.endswith("timetable/menu"):
                return "kein Objekt"   # .get auf Text: AttributeError, kein UntisError
            return {"user": {"students": [{"id": 7, "displayName": "Eva"}, {"name": "ohne Nummer"}, {"personId": 8}]}, "tenant": {"id": 1}}
        s = self.sitzung(rest=rest)
        s.person_type, s.person_id = 12, 900
        self.assertEqual([(7, "Eva"), (8, texte.kind_name_vorgabe(8))], [(k.id, k.name) for k in s.children()])
        s = self.sitzung(rest=rest)
        s.person_type, s.person_id, s._user = 5, 1234, "max"
        s.app = {"user": {"person": {"displayName": "Max Muster"}}}
        s.rest = lambda *a, **k: (_ for _ in ()).throw(ValueError("kaputt"))
        self.assertEqual([(1234, "Max Muster")], [(k.id, k.name) for k in s.children()])

    def test_kinderliste_schuelerkonto_ohne_lesbare_app_heisst_wie_der_benutzer(self):
        s = self.sitzung()
        s.person_type, s.person_id, s._user = 5, 1234, "max"
        s.rest = lambda *a, **k: (_ for _ in ()).throw(ValueError("kaputt"))
        self.assertEqual([(1234, "max")], [(k.id, k.name) for k in s.children()])

    def test_kinderliste_ohne_netz_bleibt_ein_fehler_des_zugangs_auf_jedem_weg(self):
        """Keine Antwort auf dem zweiten oder dritten Weg darf nicht als „keine Kinder“ gelten (der Zwischenspeicher bliebe sonst leer)."""
        def rest(methode, pfad, *a, **k):
            if pfad.endswith("timetable/menu"):
                return {}
            raise u.UntisError(0, "Keine Verbindung", connection=True)
        s = self.sitzung(rest=rest)
        s.person_type = 12
        with self.assertRaises(u.UntisError) as e:
            s.children()
        self.assertTrue(e.exception.connection)
        s = self.sitzung(rest=rest)
        s.person_type, s.app = 5, None
        with self.assertRaises(u.UntisError):
            s.children()

    def test_kinderliste_schuelerkonto_netz_faellt_erst_im_dritten_weg_aus(self):
        """Das Menü ist leer, app/data fehlt (404, der nächste Weg gilt) und fällt beim letzten Versuch aus: ein Fehler des Zugangs, kein
        Kind mit dem Namen des Benutzers – der Zwischenspeicher bliebe sonst auf einem erfundenen Kind stehen."""
        antworten = iter([{}, u.UntisError(404, "weg"), u.UntisError(0, "Keine Verbindung", connection=True)])

        def rest(*a, **k):
            r = next(antworten)
            if isinstance(r, Exception):
                raise r
            return r
        s = self.sitzung(rest=rest)
        s.person_type, s.person_id, s._user = 5, 1234, "max"
        with self.assertRaises(u.UntisError) as e:
            s.children()
        self.assertTrue(e.exception.connection)

    # ---------------------------------------------------------------- unerwartete Formen der Antworten
    def test_antworten_in_falscher_form_sind_unerwartet_nie_eine_liste_von_nichts(self):
        heute, kind = dt.date(2026, 12, 7), u.Child(1234, "Max")
        s = self.sitzung(rpc="Text statt Liste", rest=["Liste statt Objekt"], legacy={"rows": "Text statt Liste"})
        for name, aufruf in (("timetable", lambda: s.timetable(1, 5, heute, heute)),
                             ("exams", lambda: s.exams(kind, heute)),
                             ("classreg-web", lambda: s.classreg(kind, heute)),
                             ("messages", lambda: guarded_raise(s.messages, heute))):
            with self.assertRaises(u.UntisError, msg=name) as e:
                aufruf()
            self.assertTrue(e.exception.unexpected, name)
            self.assertEqual(texte.FEHLER_UNERWARTET_KURZ, e.exception.fixed, name)

    def test_klassenbuch_rueckfall_mit_text_statt_liste_ist_unerwartet(self):
        def legacy(*a, **k):
            raise u.UntisError(404, "weg")
        s = self.sitzung(legacy=legacy, rpc="Text statt Liste")
        with self.assertRaises(u.UntisError) as e:
            s.classreg(u.Child(1234, "Max"), dt.date(2026, 12, 7))
        self.assertTrue(e.exception.unexpected)

    def test_tests_fremder_kinder_bleiben_weg_auch_im_rueckfall(self):
        heute, kind = dt.date(2026, 12, 7), u.Child(1234, "Max", classId=71)
        rest = {"exams": [
            {"id": 1, "deleted": True},
            {"id": 2, "students": [{"id": 9999}], "date": 20261210, "startTime": 800, "endTime": 900, "subject": {"name": "M"}},
            {"id": 3, "classes": [{"id": 52}], "date": 20261210, "startTime": 800, "endTime": 900, "subject": {"name": "M"}},
        ]}
        s = self.sitzung(rest=rest)
        self.assertEqual([], s.exams(kind, heute))
        legacy = {"exams": [{"id": 4, "assignedStudents": [{"id": 9999}], "examDate": 20261210, "startTime": 800, "endTime": 900, "subject": "M"}]}

        def rest_weg(*a, **k):
            raise u.UntisError(403, "weg")
        s = self.sitzung(rest=rest_weg, legacy=legacy)
        self.assertEqual([], s.exams(kind, heute))

    def test_uebersicht_zeigt_tests_nur_in_den_naechsten_14_tagen(self):
        jetzt = dt.datetime(2026, 12, 7, 8, 0)
        nah, fern = u.Exam(1, 20261210, 800, 850, "Mathematik", "Test"), u.Exam(2, 20261230, 800, 850, "Deutsch", "Test")
        kinder = [u.ChildData(u.Child(1, "Max Muster"), exams=[nah, fern])]
        titel = [i.title for i in u.overview(kinder, [], jetzt) if i.kind == "exam"]
        self.assertEqual(1, len(titel))
        self.assertIn("Mathematik", titel[0])

    def test_zugang_ohne_kinder_meldet_keine_schueler(self):
        s = self.sitzung(rpc={"sessionId": "x", "personId": 900, "personType": 12})
        with mock.patch.object(u, "Session", return_value=s), \
                mock.patch.object(s, "server_version", return_value=""), mock.patch.object(s, "children", return_value=[]), \
                mock.patch.object(s, "timegrid", return_value=[]), \
                mock.patch.object(s, "messages", return_value=([], None)), mock.patch.object(s, "login"):
            acc = u.fetch_account("https://webuntis.test", "gym-test", "eltern", "geheim", today=dt.date(2026, 12, 7))
        self.assertEqual((texte.FEHLER_KEINE_SCHUELER, []), (acc.error, acc.children))


def guarded_raise(fn, *args):
    """Wie guarded, aber der Fehler des Bereichs wird geworfen: Nachrichten melden ihn als zweiten Wert."""
    ergebnis, fehler = fn(*args)
    if fehler:
        raise fehler
    return ergebnis
