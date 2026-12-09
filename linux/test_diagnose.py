"""linux/diagnose.py: Diagnose ohne Namen und Texte (SI-7), Angaben für den Fehlerbericht.
Start: python3 -m unittest linux/test_diagnose.py   (mit laufendem Mock-Server zusätzlich STUNDENPLAN_MOCK=http://127.0.0.1:8765, siehe Skill lokal-testen)
"""
import argparse
import contextlib
import decimal
import io
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import stat
import subprocess
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (FIX, GEBURT, GEBURT_ZAHL, MOCK, SERVER, _fehler, _rpc_antwort, diagnose_bericht, mock_daten, sandbox)  # noqa: E402
import diagnose  # noqa: E402
import konfig  # noqa: E402
import schluessel  # noqa: E402
import stundenplan  # noqa: E402
import untis as u  # noqa: E402
import einstellungen as ui  # noqa: E402
import widgets  # noqa: E402


GEBURT_PUNKT = ".".join(reversed(GEBURT.split("-")))       # "14.03.2012"


GEBURT_JAHR = int(GEBURT[:4])                              # 2012


GEBURT_ELTERN = mock_daten.GEBURTSTAGE[900]


def _tief(n, blatt):
    """n verschachtelte Objekte {"k": {"k": … blatt}}."""
    v = blatt
    for _ in range(n):
        v = {"k": v}
    return v


def dumps_exakt(obj, **kw) -> str:
    """json.dumps, das Decimal-Zahlen (Eingaben der Testfälle) in ihrer Schreibweise als JSON-Zahl schreibt."""
    marken = []
    token = "Z" + secrets.token_hex(8)

    def default(o):
        if isinstance(o, decimal.Decimal):
            marken.append(getattr(o, "text", None) or str(o))
            return f"{token}:{len(marken) - 1}"
        raise TypeError(f"{type(o).__name__} ist nicht JSON-fähig")
    return re.sub(f'"{token}:([0-9]+)"', lambda m: marken[int(m.group(1))], json.dumps(obj, default=default, **kw))


class Z(decimal.Decimal):
    """Eine JSON-Zahl in genau dieser Schreibweise (1234e0000000, 1.234e3 …) – exakt, nie über double."""
    def __new__(cls, text):
        z = super().__new__(cls, text)
        z.text = text
        return z


def _tief_liste(n, blatt):
    """n verschachtelte Listen [[… blatt]] (je Ebene ein Eintrag)."""
    v = blatt
    for _ in range(n):
        v = [v]
    return v


# Gemeinsame Testfälle der Diagnose (SI-7) für alle Plattformen: (Name, Regel, Eingabe = Antworten eines Berichts).
# Erwartet wird u.anonymize je Antwort mit gemeinsamer Ersatznummern-Tabelle. Die Datei
# gemeinsam/faelle/diagnose.json entsteht daraus:
#   STUNDENPLAN_FAELLE_SCHREIBEN=1 python3 -m unittest linux/test_diagnose.py -k testfaelle
# Der Test vergleicht die Datei mit dieser Liste – nach einer Änderung neu schreiben und die Diff durchsehen.
DIAGNOSE_FAELLE = [
    ("text_wird_platzhalter", "Text", [{"displayName": "Max Muster", "note": "Müller, Größe ß", "x": "a"}]),
    ("text_leer_true_false_bleiben", "Text", [{"a": "", "b": "true", "c": "false", "d": "True", "e": "nein"}]),
    ("text_zeichen_nach_codepunkten", "Text", [{"note": "Hallo 😀", "umlaut": "äöü"}]),
    ("text_zeichen_zerlegt_flagge_familie", "Text", [{"zerlegt": "e\u0301", "vorn": "\u00e9", "flagge": "\U0001F1E6\U0001F1F9",
                                                       "familie": "\U0001F468\u200d\U0001F469\u200d\U0001F467",
                                                       "nbsp": "a\u00a0b", "null": "\u0000"}]),
    ("text_in_liste_ohne_schluessel", "Text", [["Max", "Mia", "2026-12-07"], "Einzeltext", ""]),
    ("zahlen_bool_null_bleiben", "Werte", [{"a": 5, "b": 0, "c": -3, "d": 1.5, "e": 20261207, "f": True, "g": False,
                                            "h": None, "unread": True, "personType": 12, "status": 200}]),
    ("oberste_ebene_skalare", "Werte", [5, None, True, "Text", ""]),
    ("leere_strukturen", "Werte", [{}, [], {"a": {}, "b": []}]),
    ("liste_kuerzen_auf_drei", "Liste", [{"items": [1, 2, 3, 4, 5], "drei": [1, 2, 3], "zwei": ["a", "b"], "leer": []}]),
    ("liste_oberste_ebene", "Liste", [[{"n": "x"}, {"n": "y"}, {"n": "z"}, {"n": "w"}]]),
    ("liste_verschachtelt", "Liste", [{"a": [[1, 2, 3, 4], [5], [6], [7]]}]),
    ("tiefe_12_bleibt", "Tiefe", [_tief(12, "Text"), _tief(12, 7)]),
    ("tiefe_listen_12_bleibt", "Tiefe", [_tief_liste(12, "Text"), _tief_liste(12, 5)]),
    ("tiefe_listen_13_und_14", "Tiefe", [_tief_liste(13, "Text"), _tief_liste(14, 5), {"a": _tief_liste(13, 1)}]),
    ("tiefe_13_wird_punkte", "Tiefe", [_tief(13, "Text"), _tief(13, {"a": 1}), _tief(14, [1, 2])]),
    ("datumsformen_bleiben", "Datum", [{"a": "2026-12-07", "b": "2026-12-07T08:00", "c": "2026-12-07T08:00:00",
                                         "d": "2026-12-07T08:00:00+01:00", "e": "2026-12-07T08:00:00.123Z",
                                         "f": "2026-12-07 08:00", "g": "07:45", "h": "7:45", "i": "07:45:30",
                                         "j": "2026-12-07T08:00:00-0530", "k": "2026-12-07T08:00:00.123456789"}]),
    ("datumsformen_nur_ascii_und_ganz", "Datum", [{"a": "20261207", "b": "2026-12-07x", "c": "2026-12-07\n",
                                                    "d": "12-07-2026", "e": "07.12.2026", "f": "٢٠٢٦-١٢-٠٧",
                                                    "g": "2026-12-7", "h": " 07:45", "i": "07:45\n",
                                                    "j": "2026-12-07 0664123456789", "k": "2026-12-07T0800", "o": "2026-12-07T08:00:00.0664123456789",
                                                    "l": "2026-12-07T08:00:00.", "m": "2026-12-07T08:00:00:00",
                                                    "n": "2026-12-07T8:00"}]),
    ("behaltener_schluessel_gueltig", "Schlüssel", [{"status": "CANCELLED", "type": "STUDENT", "code": "a-b_c-d_e",
                                                      "messageKey": "not_allowed", "role": "PARENT",
                                                      "activityType": "Unterricht", "lstype": "ls", "layout": "ABC123"}]),
    ("behaltener_schluessel_laenge", "Schlüssel", [{"status": "A" * 40, "type": "A" * 41, "code": "x"}]),
    ("behaltener_schluessel_ungueltig", "Schlüssel", [{"type": "Max Muster", "status": "Müller", "code": "a/b",
                                                        "messageKey": "Fehler: Max", "role": "ab\n", "layout": "a b",
                                                        "excuseStatus": "entschuldigt (Mia)", "icons": "<b>"}]),
    ("behaltener_schluessel_punkt_doppelpunkt", "Schlüssel", [{"type": "Max.Muster", "status": SERVER,
                                                                "code": "a:b", "messageKey": "app.error.not_allowed",
                                                                "role": "10.0.0.1", "layout": "ok_1-2"}]),
    ("behaltener_schluessel_leer_und_datum", "Schlüssel", [{"type": "", "status": "2026-12-07", "code": "07:45",
                                                             "role": "true", "layout": "false"}]),
    ("schluessel_nicht_in_liste", "Schlüssel", [{"name": "STUDENT", "kind": "CANCELLED", "Type": "STUDENT",
                                                  "types": "STUDENT"}]),
    ("liste_unter_behaltenem_schluessel", "Schlüssel", [{"roles": ["STUDENT", "PARENT"],
                                                          "permissions": ["READ", "Max Muster", "a b", "WRITE", "X"],
                                                          "availableTimetables": ["MY_TIMETABLE", "CLASS", "", "A", "B"],
                                                          "icons": []}]),
    ("behaltener_schluessel_mit_objekt", "Schlüssel", [{"roles": {"a": "STUDENT"}, "type": {"type": "STUDENT", "n": "Max"},
                                                         "views": [{"type": "X Y"}, {"type": "XY"}]}]),
    ("kennung_id_und_endungen", "Kennung", [{"id": 1234, "personId": 900, "klasseId": 71, "studentid": 1235,
                                              "elementId": 5, "userId": 36, "someID": 71, "Id": 900, "ID": 1234,
                                              "paid": 5, "lessonid": 7}]),
    ("kennung_kein_id_schluessel", "Kennung", [{"identity": 1234, "idx": 1234, "Idee": 1234,
                                                 "valuei": 1234, "ID_": 1234, "i": 1234, "klasse": 71, "personType": 5}]),
    ("kennung_als_text_wird_text", "Kennung", [{"id": "4711", "personId": "abc", "klasseId": None, "studentid": True,
                                                 "userId": False, "tenantId": ""}]),
    ("kennung_null_und_negativ_bleiben", "Kennung", [{"personId": 0, "klasseId": -1, "id": 0, "studentid": -1, "x": 0,
                                                       "studentIds": [0, 7, -1, 8], "elementId": -0.5, "userId": 0.0}]),
    ("kennung_zahlenliste", "Kennung", [{"studentId": [1234, 1235, 1234, 4711, 4712], "klasseId": [71, 52]}]),
    ("kennung_plural_endungen", "Kennung", [{"studentIds": [1234, 1235], "ids": [1234], "klasseIds": 71, "someIDs": [900],
                                             "Ids": 71, "IDs": 1235, "idsx": 5, "hids": 4711}]),
    ("kennung_liste_verschachtelt", "Kennung", [{"classId": [[10, 20], [30], [40]], "personId": [5, "a", None, 10]}]),
    ("kennung_objekte_in_liste", "Kennung", [{"students": [{"id": 1234, "n": "Max"}, {"id": 1235, "n": "Mia"},
                                                           {"id": 1234}, {"id": 9999}], "lessonId": [{"id": 1234}]}]),
    ("kennung_ziffern_schluessel", "Kennung", [{"123": {"name": "Max"}, "456": {"name": "Mia"}, "abc": 1, "12a": 2,
                                                 "-5": 4, "": 3}]),
    ("kennung_ziffern_schluessel_und_wert", "Kennung", [{"studentId": 123, "map": {"123": {"personId": 456}, "456": 7}}]),
    ("kennung_gleich_in_zwei_antworten", "Kennung", [{"personId": 1234, "klasseId": 71},
                                                      {"user": {"id": 71, "students": [{"id": 1234}, {"id": 1235}]}},
                                                      {"studentid": 1235, "elementId": 5555}]),
    ("kennung_reihenfolge_ersten_auftretens", "Kennung", [{"tenant": {"id": 4711}, "user": {"personId": 900},
                                                            "children": [{"id": 1235}, {"id": 1234}], "klasseId": 900}]),
    ("kennung_reihenfolge_im_objekt", "Kennung", [{"b": {"id": 20}, "a": {"id": 10}, "c": {"id": 20}, "d": {"id": 30}}]),
    ("kennung_hinter_dem_kuerzen_unnummeriert", "Kennung", [{"studentId": [10, 20, 30, 40, 50], "klasseId": 60}]),
    ("kennung_ziffernschluessel_vor_wert", "Kennung", [{"900": {"id": 901, "x": "y"}, "klasseId": 900}]),
    ("kennung_tiefe_nicht_nummeriert", "Kennung", [_tief(13, 1), {"personId": 1234, "x": _tief(13, {"id": 77})}]),
    ("kennung_dezimal_numerisch", "Kennung", [{"personId": 1234.0, "klasseId": 1234, "id": 1.5, "studentid": 1.5,
                                                "userId": 1e3, "elementId": 1000, "lessonId": 0.25}]),
    ("kennung_dezimal_gleich_ganzzahl", "Kennung", [{"personId": 1234.0, "klasseId": 1234}]),
    ("kennung_dezimal_allein", "Kennung", [{"id": 1.5}]),
    ("kennung_schreibweisen_gleich", "Kennung", [{"personId": Z("1234e0000000"), "klasseId": 1234, "id": Z("1.234e3"),
                                                   "x": {"personId": Z("12340e-1")}, "lessonId": Z("1234E0"),
                                                   "studentId": [Z("1234.000"), Z("0.1234e4"), Z("123400e-2")]}]),
    ("kennung_schreibweisen_ziffernschluessel", "Kennung", [{"1234": 1, "01234": 2, "studentId": Z("1234e0"),
                                                              "1200": 3, "12": {"id": Z("1.2e3")}, "personId": Z("12e2")}]),
    ("kennung_exponent_ausserhalb_double", "Kennung", [{"id": Z("123456789e400")}, {"id": Z("1e-400")},
                                                        {"id": Z("0e5")},
                                                        {"id": Z("123456789e400"), "klasseId": Z("1.23456789e408")}]),
    ("kennung_exponent_riesig", "Kennung", [{"id": Z("1e999999999"), "klasseId": Z("10e999999998"),
                                              "personId": Z("1e-999999999")}]),
    ("kennung_400_stellen", "Kennung", [{"id": int("7" * 400), "personId": int("7" * 400), "klasseId": int("7" * 399 + "8"),
                                          "7" * 400: {"a": 1}, "0" + "7" * 400: {"b": 2}, "7" * 399 + "8": {"c": 3}}]),
    ("kennung_dezimal_nicht_gleich", "Kennung", [{"id": Z("1.5"), "personId": Z("1.50000000000000000001"),
                                                   "klasseId": Z("1.50"), "studentid": Z("15e-1")}]),
    ("kennung_null_in_schreibweisen", "Kennung", [{"id": Z("0e5"), "personId": Z("0.0"), "klasseId": Z("-0"),
                                                    "userId": Z("0e-999999999")}]),
    ("kennung_sehr_gross", "Kennung", [{"personId": 12345678901234567890, "klasseId": 12345678901234567890,
                                         "12345678901234567890": {"id": 18446744073709551616},
                                         "99999999999999999999999999999999": 1}]),
    ("kennung_ziffernschluessel_ascii_und_nullen", "Kennung", [{"7": "a", "007": "b", "8": "c", "+12": 1, "1.5": 2, " 12": 3,
                                                                 "12 ": 4, "١٢": 5, "１２": 6, "1e3": 7, "-3": 8,
                                                                 "personId": 7}]),
    ("kennung_ziffernschluessel_nullen_zuerst", "Kennung", [{"0": {"x": 1}, "00": {"x": 2}, "5": {"x": 3}, "005": {"x": 4}}]),
    ("geburt_text", "Geburt", [{"birthDate": GEBURT, "birthdate": GEBURT_PUNKT, "dateOfBirth": "x",
                                 "Birthday": "", "BIRTH": GEBURT + "T00:00:00"}]),
    ("geburt_zahl", "Geburt", [{"birthDate": GEBURT_ZAHL, "birth": 0, "birthYear": GEBURT_JAHR, "geburt": GEBURT_ZAHL}]),
    ("geburt_null_bool_liste_objekt", "Geburt", [{"birthDate": None, "birthFlag": True, "birthOther": False,
                                                   "birthList": [GEBURT, GEBURT_ZAHL, None],
                                                   "birthObject": {"year": GEBURT_JAHR, "d": "x"}}]),
    ("geburt_vor_kennung_und_schluessel", "Geburt", [{"birthId": 1234, "birthstatus": "STUDENT", "x": {"birth": 5}}]),
    ("beispiel_antwort_app_data", "Beispiel", [{
        "tenant": {"id": "4711", "displayName": "Gymnasium Musterstadt", "name": "gym-musterstadt"},
        "currentSchoolYear": {"id": 12, "name": "2026/2027", "dateRange": {"start": "2026-09-07", "end": "2027-07-09"}},
        "user": {"id": 77, "name": "eltern", "locale": "de", "email": None, "roles": ["PARENT"],
                 "permissions": {"views": ["TIMETABLE", "EXAMS", "MESSAGES", "ABSENCES"]},
                 "person": {"id": 900, "displayName": "Eltern Muster", "birthDate": GEBURT_ELTERN},
                 "students": [{"id": 1234, "displayName": "Max Muster"}, {"id": 1235, "displayName": "Mia Muster"}]},
        "holidays": []}]),
    ("beispiel_antwort_klassenbuch", "Beispiel", [[
        {"studentid": 1234, "surname": "Muster", "forname": "Max", "date": 20261204, "subject": "Deutsch",
         "text": "", "reason": "Hausübung vergessen", "unread": False, "birthDate": GEBURT},
        {"studentid": 1235, "surname": "Muster", "forname": "Mia", "date": 20261203, "subject": "Sport",
         "text": "", "reason": "Turnsachen vergessen", "unread": True}]]),
    ("objektschluessel_bleiben_ausser_ziffern", "Schlüssel", [{"Eltern Muster": 1, "u1234": 5, "Max Muster": {"personId": 1234},
                                                               "1234": {"id": 1235}, "Mia": "Mia Muster"}]),
]


def _legacy_fehler(err):
    with mock.patch.object(u, "_http", return_value=(200, json.dumps({"data": {"error": err}}))):
        return _fehler(lambda: u.Session(f"https://{SERVER}", "x").legacy("api/exams", {}))


def _verbindung(grund):
    with mock.patch.object(u._opener, "open", side_effect=urllib.error.URLError(grund)):
        return _fehler(lambda: u._http("GET", f"https://{SERVER}/x", {}))


def _schluesselbund(was):
    acc = konfig.Account("a1", SERVER, "gym-musterstadt", "max")
    prozess = subprocess.CompletedProcess([], 1, b"", b"Fehler mit gym-musterstadt und max")
    if was == "nicht_erreichbar":
        with mock.patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired(["secret-tool", acc.secret_key], 15)), \
                mock.patch.object(shutil, "which", return_value="/usr/bin/secret-tool"):
            return _fehler(lambda: schluessel.load_password(acc))
    if was == "werkzeug_fehlt":
        with mock.patch.object(shutil, "which", return_value=None):
            return _fehler(lambda: schluessel.load_password(acc))
    if was == "kein_passwort":
        with mock.patch.object(schluessel, "load_password", return_value=""):
            return _fehler(lambda: schluessel.require_password(acc))
    wort = {"lesen": "Lesen", "speichern": "Speichern", "zugriff": "Zugriff"}[was]
    return _fehler(lambda: (_ for _ in ()).throw(schluessel._keyring_failed(prozess, wort)))


def fehlertexte_aus_code() -> list:
    """Die festen Fehlertexte der Diagnose je Fehlerart: Vorlage von Hand (<…> = Platzhalter), Beispiel aus dem Code."""
    kein_json = _rpc_antwort("<html>Max Muster</html>")
    eintraege = [
        ("verbindung", "0: Keine Verbindung (<Typname>)", _verbindung(ConnectionRefusedError("Host 10.0.0.1"))),
        ("zertifikat", "0: Keine Verbindung (<Typname>)", _verbindung(ssl.SSLCertVerificationError(f"Host {SERVER}"))),
        ("zeitueberschreitung", "0: Keine Verbindung (<Typname>)", _verbindung(TimeoutError("timed out"))),
        ("http_status", "<Status>: HTTP-Fehler <Status>", _fehler(lambda: (_ for _ in ()).throw(u.http_error(500, "", "exams")))),
        ("http_status_mit_errorcode", "<Status>: HTTP-Fehler <Status> (<errorCode>)",
         _fehler(lambda: (_ for _ in ()).throw(u.http_error(500, json.dumps({"errorCode": "ERR_X"}), "exams")))),
        ("http_status_errorcode_ungueltig", "<Status>: HTTP-Fehler <Status>",
         _fehler(lambda: (_ for _ in ()).throw(u.http_error(500, json.dumps({"errorCode": "Max Muster"}), "exams")))),
        ("http_403", "403: Keine Berechtigung (von der Schule nicht freigegeben).",
         _fehler(lambda: (_ for _ in ()).throw(u.http_error(403, "", "exams")))),
        ("http_404", "404: Von diesem WebUntis-Server nicht angeboten.",
         _fehler(lambda: (_ for _ in ()).throw(u.http_error(404, "", "exams")))),
        ("http_umleitung", "<Status>: Server leitet um (HTTP <Status>) – Server und Schulname prüfen.",
         _fehler(lambda: (_ for _ in ()).throw(u.http_error(302, "", "exams")))),
        ("rpc_code_bekannt", "-8504: Benutzername oder Passwort falsch.",
         _rpc_antwort({"error": {"code": -8504, "message": "Max Muster"}})),
        ("rpc_code_unbekannt", "<Code>: WebUntis-Fehler", _rpc_antwort({"error": {"code": -9999, "message": "Max Muster"}})),
        ("messagekey_gueltig", "-1: WebUntis meldet einen Fehler (<messageKey>)",
         _legacy_fehler({"data": {"messageKey": "not_allowed"}, "message": "Max Muster"})),
        ("messagekey_ungueltig", "-1: WebUntis meldet einen Fehler",
         _legacy_fehler({"data": {"messageKey": "app.error: Max Muster"}})),
        ("fehler_kein_objekt", "-1: WebUntis meldet einen Fehler", _legacy_fehler("Max Muster")),
        ("klasse_nicht_gefunden", "0: Klasse nicht gefunden.",
         _fehler(lambda: _klasse_suchen(mock_daten.KLASSE_UNBEKANNT))),
        ("kein_token", "<Status>: REST-Zugang nicht möglich (kein Token).",
         _kein_token()),
        ("keine_sitzung", "0: Anmeldung fehlgeschlagen (keine Sitzung erhalten).",
         _anmeldung_ohne_sitzung()),
        ("kein_json", "0: Unerwartete Antwort – kein JSON.", kein_json),
        ("unerwartete_antwort", "0: Unerwartete Antwort.", _rpc_antwort([1, 2])),
        ("https_erforderlich", "0: " + u.HTTPS_ONLY,
         _fehler(lambda: u.Session(f"http://{SERVER}", "x"))),
        ("klassenbuch_nicht_freigegeben", "-32601: " + u.CLASSREG_NOT_OFFERED, "-32601: " + u.CLASSREG_NOT_OFFERED),
        ("schluesselbund_nicht_erreichbar", "0: Schlüsselbund nicht erreichbar (<Typname>)", _schluesselbund("nicht_erreichbar")),
        ("schluesselbund_lesen", "0: Schlüsselbund: Lesen fehlgeschlagen", _schluesselbund("lesen")),
        ("schluesselbund_speichern", "0: Schlüsselbund: Speichern fehlgeschlagen", _schluesselbund("speichern")),
        ("schluesselbund_zugriff", "0: Schlüsselbund: Zugriff fehlgeschlagen", _schluesselbund("zugriff")),
        ("schluesselbund_werkzeug_fehlt", "0: Schlüsselbund-Werkzeug fehlt", _schluesselbund("werkzeug_fehlt")),
        ("kein_passwort", "0: Kein Passwort im Schlüsselbund", _schluesselbund("kein_passwort")),
        ("fremde_ausnahme", "0: <Typname>", diagnose.report_foreign_error(RuntimeError("Pfad /home/max"))),
    ]
    return [{"art": a, "vorlage": v, "beispiel": b} for a, v, b in eintraege]


def _klasse_suchen(name):
    with mock.patch.object(u.Session, "rpc", return_value=[{"id": 1, "name": "5a"}]):
        u.Session(f"https://{SERVER}", "x").find_class_id(name)


def _kein_token():
    with mock.patch.object(u, "_http", return_value=(200, "<html>Max Muster</html>")):
        return _fehler(lambda: u.Session(f"https://{SERVER}", "x")._ensure_token())


def _anmeldung_ohne_sitzung():
    with mock.patch.object(u.Session, "rpc", return_value={"personId": 1}):
        return _fehler(lambda: u.Session(f"https://{SERVER}", "x").login("benutzer", "pw"))


def diagnose_faelle_json() -> str:
    """Die Testfälle samt erwarteter Ausgabe, wie sie in der Datei stehen (Erzeugen und Prüfen teilen sich das)."""
    faelle = []
    for name, regel, eingabe in DIAGNOSE_FAELLE:
        ids: dict = {}
        faelle.append({"name": name, "regel": regel, "eingabe": eingabe,
                       "erwartet": [u.anonymize(x, ids=ids) for x in eingabe]})
    doc = {"beschreibung": "Gemeinsame Testfälle der Diagnose (SI-7). faelle: je Fall ist eingabe die Liste der "
                           "Antworten eines Berichts (in dieser Reihenfolge, alle mit derselben Ersatznummern-Tabelle, "
                           "jeder Fall beginnt mit einer leeren Tabelle); erwartet[i] ist anonymize(eingabe[i]) mit "
                           "Schlüssel \"\" (leerer Text, nicht null) und Tiefe 0. Zeichen in <Text, N Zeichen> sind "
                           "Unicode-Codepunkte (nicht UTF-16-Einheiten, nicht Grapheme). Zahlen werden numerisch "
                           "verglichen und können beliebig groß sein: jede JSON-Zahl > 0 unter einem Kennungsschlüssel "
                           "wird zur Ersatznummer, in jeder Schreibweise (Exponent, Nachkommastellen, führende Nullen "
                           "im Exponenten) und Größe, auch außerhalb von double und Int64; Zahlen <= 0 bleiben. "
                           "Gleiche Nummer genau dann, wenn der Wert mathematisch gleich ist, ohne Rundung "
                           "(1234 = 1234.0 = 1234e0 = 1234e0000000 = 1.234e3 = 12340e-1 = Schlüssel \"1234\" = "
                           "\"01234\"; 1.5 ist nicht 1.50000000000000000001). Intern vergleichen als (Ziffern ohne "
                           "führende und nachgestellte Nullen, Exponent), nie als ausgeschriebene Zahl (1e999999999). "
                           "Die Zahlen der Fälle exakt lesen (nicht über double). Zahlen, die nicht ersetzt werden, bleiben "
                           "Zahlen (als Wert vergleichen, 0e5 = 0.0 = 0). Zahlen außerhalb von Kennungen jenseits von "
                           "double sind nicht festgelegt. "
                           "Ziffern-Schlüssel "
                           "und Zahlen teilen sich die Nummer; Ziffern nur ASCII 0-9, führende Nullen zählen nicht "
                           "(\"007\" = 7; kommen zwei Schlüssel auf dieselbe Nummer, gewinnt wie bei einem Dictionary "
                           "der spätere). Alle anderen Objektschlüssel (auch Namen wie \"Eltern Muster\" oder \"u1234\") bleiben "
                           "unverändert; ihre Werte folgen den Regeln. Die Reihenfolge der Schlüssel im Objekt zählt für die Nummerierung. Die "
                           "Ausgabe wird als JSON verglichen (1.5 = 1.5, 0.0 darf als 0 gelesen werden). fehlertexte: "
                           "die festen Fehlertexte im Bericht (error, sectionErrors, messagesError), Form "
                           "<Code>: <fester Text>; <Platzhalter> in vorlage stehen für den Wert (Typname = Name der "
                           "Ausnahmeklasse der Plattform, Status/Code = Zahl, errorCode/messageKey nur wenn "
                           "[A-Za-z0-9_-]{1,40}), alles andere Wort für Wort; beispiel ist die Ausgabe der Python-"
                           "Referenz. Die Ports prüfen ihre eigenen Fehler gegen die Vorlagen. what im Bericht ist "
                           "rpc:<Methode> oder der feste Pfad ohne Query. Quelle: linux/untis.py anonymize; erzeugt "
                           "von linux/test_diagnose.py (DIAGNOSE_FAELLE, fehlertexte_aus_code).",
           "version": 1, "faelle": faelle,
           "fehlertexte": fehlertexte_aus_code()}
    return dumps_exakt(doc, indent=1, ensure_ascii=False) + "\n"


class Anonymisieren(unittest.TestCase):   # Regeln, Auslesen, Übersicht: gemeinsame Fälle in test_gemeinsam.py

    def test_anonymize(self):
        a = u.anonymize({"status": "CANCELLED", "displayName": "Max Muster", "date": "2026-12-07", "id": 5, "items": list(range(5))})
        self.assertEqual("CANCELLED", a["status"]); self.assertTrue(a["displayName"].startswith("<Text"))
        self.assertEqual("2026-12-07", a["date"]); self.assertEqual(1, a["id"]); self.assertEqual(4, len(a["items"]))


class Diagnose(unittest.TestCase):
    """SI-7: der Bericht der Diagnose enthält keine Namen, Texte, Kennungen und Zugangswerte."""

    FAELLE = FIX / "diagnose.json"

    def _bericht(self, accounts, passwort="geheim", vorbereiten=None, speichern=True):
        return diagnose_bericht(accounts, passwort, vorbereiten, speichern)

    KONTO = (SERVER, "gym-musterstadt", "max")

    TABU = ("max", "gym-musterstadt", SERVER, "secret-tool", "Musterstadt")

    def _ohne_konto(self, bericht, konsole, fehler):
        self.assertEqual(fehler, json.loads(bericht)["accounts"][0]["error"])
        for text in (bericht, konsole):
            for wort in self.TABU:
                self.assertNotIn(wort, text)

    def test_testfaelle_datei_stimmt(self):
        soll = diagnose_faelle_json()
        if os.environ.get("STUNDENPLAN_FAELLE_SCHREIBEN"):
            self.FAELLE.parent.mkdir(parents=True, exist_ok=True)
            self.FAELLE.write_text(soll, "utf-8")
        self.assertEqual(soll, self.FAELLE.read_text("utf-8"),
                         "Testfälle veraltet: STUNDENPLAN_FAELLE_SCHREIBEN=1 setzen und neu schreiben")

    def test_regeln_von_hand(self):
        """Unabhängig von der erzeugten Datei: die Regeln, so wie sie entschieden sind."""
        a = u.anonymize
        self.assertEqual("<Text, 10 Zeichen>", a("Max Muster", "name"))
        self.assertEqual("STUDENT", a("STUDENT", "type"))
        self.assertEqual("<Text, 10 Zeichen>", a("Max Muster", "type"))
        self.assertEqual("<Text, 41 Zeichen>", a("A" * 41, "status"))
        self.assertEqual(["STUDENT", "<Text, 3 Zeichen>"], a(["STUDENT", "a b"], "roles"))
        ids: dict = {}
        self.assertEqual({"personId": 1, "studentId": [2, 3, 1], "x": 7, "4": {}},
                         a({"personId": 1234, "studentId": [7, 8, 1234], "x": 7, "5": {}}, ids=ids))
        self.assertEqual({"studentIds": [1, 2], "klasseId": 0, "personId": -1, "n": 7},
                         a({"studentIds": [30, 40], "klasseId": 0, "personId": -1, "n": 7}, ids={}))
        self.assertEqual({"klasseId": 1, "z": {"1": 5}}, a({"klasseId": 1234, "z": {"1234": 5}}, ids={}))
        self.assertEqual({"birthDate": "<Datum>", "Birth": "<Datum>", "x": None},
                         a({"birthDate": GEBURT_ZAHL, "Birth": GEBURT, "x": None}))
        self.assertIs(True, a(True, "personId"))
        self.assertEqual({"1": 1}, a({"9" * 5000: 1}))   # Ziffern-Schlüssel beliebiger Länge brechen nichts ab
        self.assertEqual({"personId": 1, "klasseId": 1}, a({"personId": 1234.0, "klasseId": 1234}))
        self.assertEqual({"personId": "inf"}, a({"personId": float("inf")}))   # nicht endlich: Text, nie Infinity
        self.assertEqual("…", a({"a": 1}, "k", 13))

    def test_zahlen_exakt_aus_der_antwort(self):
        """Die Aufzeichnung liest Zahlen exakt: Exponent, außerhalb von double, 400 Stellen – ohne Rundung und Absturz."""
        antwort = ('{"result": {"personId": 123456789e400, "klasseId": 1234e0000000, "id": 1234, "userId": 1.234e3, '
                   '"x": ' + "9" * 400 + ', "y": NaN, "elementId": ' + "9" * 400 + '}}')
        with mock.patch.object(u, "_http", return_value=(200, antwort)):
            s = u.Session(f"https://{SERVER}", "x")
            s.trace = []
            s.rpc("authenticate")
        ids: dict = {}
        out = u.anonymize(s.trace[0][2], ids=ids)
        self.assertEqual({"personId": 1, "klasseId": 2, "id": 2, "userId": 2, "x": int("9" * 400), "y": "<Text, 3 Zeichen>",
                          "elementId": 3}, out)
        self.assertEqual(out, json.loads(json.dumps(out, allow_nan=False)))
        self.assertEqual(1, u.anonymize({"id": float(10 ** 20)}, ids={})["id"])
        self.assertEqual(1, u.anonymize({"id": decimal.Decimal("1e999999999")}, ids={})["id"])
        self.assertEqual({"id": 1}, u.anonymize({"id": 10 ** 400}, ids={}))   # kein OverflowError wie bei math.isfinite

    def test_dumps_exakt(self):
        text = dumps_exakt({"a": Z("1e999999999"), "b": [Z("0.1"), 2], "c": "Z0:0"}, indent=1)
        self.assertEqual({"a": decimal.Decimal("1E+999999999"), "b": [decimal.Decimal("0.1"), 2], "c": "Z0:0"},
                         json.loads(text, parse_float=decimal.Decimal))

    def test_zahlen_ausser_kennungen_sind_gueltiges_json(self):
        """Nicht ersetzte Zahlen jenseits von double (nur hier, nicht in der gemeinsamen Datei): Text, nie Infinity/NaN."""
        a = u.anonymize({"x": decimal.Decimal("1e400"), "y": decimal.Decimal("1e-400"), "z": float("inf"),
                         "w": float("nan"), "id": decimal.Decimal("-1e400"), "v": decimal.Decimal("1.5"),
                         "n": decimal.Decimal("0e5"), "k": decimal.Decimal("-0.5"), "personId": decimal.Decimal("-1e-400")},
                        ids={})
        self.assertEqual({"x": "1E+400", "y": "1E-400", "z": "inf", "w": "nan", "id": "-1E+400", "v": 1.5, "n": 0.0,
                          "k": -0.5, "personId": "-1E-400"}, a)
        self.assertEqual(a, json.loads(json.dumps(a, allow_nan=False)))

    def test_fehler_beim_anonymisieren_bricht_die_diagnose_nicht_ab(self):
        konten = [konfig.Account("a1", SERVER, "gym-musterstadt", "max"),
                  konfig.Account("a2", SERVER, "gym-musterstadt", "eltern")]

        def abruf(server, school, user, pw, klasse, trace=None):
            trace.append(("rpc:x", 200, {"id": 1}))
            return u.AccountData()
        echt = u.anonymize
        n = []

        def anonym(*a, **k):
            n.append(1)
            if len(n) == 1:
                raise ValueError("Max Muster")
            return echt(*a, **k)
        with mock.patch.object(u, "fetch_account", side_effect=abruf), mock.patch.object(u, "anonymize", side_effect=anonym):
            bericht, konsole = self._bericht(konten)
        r = json.loads(bericht)
        self.assertEqual(("0: ValueError", []), (r["accounts"][0]["error"], r["accounts"][0]["calls"]))
        self.assertIsNone(r["accounts"][1]["error"])
        self.assertEqual({"id": 1}, r["accounts"][1]["calls"][0]["body"])
        for text in (bericht, konsole):
            self.assertNotIn("Muster", text)

    def test_fehlertexte_sind_fest(self):
        """Der feste Text eines Fehlers nennt weder Host noch Klasse noch Text vom Server."""
        geheim = "Gymnasium Musterstadt Max Muster 8b"
        cases = []
        with mock.patch.object(u, "_http", return_value=(200, json.dumps({"error": {"code": -9999, "message": geheim}}))):
            s = u.Session(f"https://{SERVER}", "x")
            with self.assertRaises(u.UntisError) as e:
                s.rpc("getKlassen")
            cases.append(e.exception)
        with mock.patch.object(u, "_http", return_value=(200, json.dumps({"data": {"error": {"data": {"messageKey": "app_error_x"}}}}))):
            with self.assertRaises(u.UntisError) as e:
                u.Session(f"https://{SERVER}", "x").legacy("api/exams", {})
            cases.append(e.exception)
            self.assertEqual("-1: WebUntis meldet einen Fehler (app_error_x)", e.exception.report())
        with mock.patch.object(u, "_http", return_value=(200, json.dumps({"data": {"error": {"data": {"messageKey": geheim}, "message": geheim}}}))):
            with self.assertRaises(u.UntisError) as e:
                u.Session(f"https://{SERVER}", "x").legacy("api/exams", {})
            cases.append(e.exception)
            self.assertEqual("-1: WebUntis meldet einen Fehler", e.exception.report())
        cases.append(u.http_error(500, json.dumps({"errorCode": geheim}), "exams"))
        cases.append(u.http_error(500, json.dumps({"errorCode": "ERR_X"}), "exams"))
        self.assertEqual("500: HTTP-Fehler 500 (ERR_X)", cases[-1].report())
        cases.append(u.http_error(500, json.dumps({"errorCode": "ERR.X"}), "exams"))   # Punkt: kein Aufzählungswert
        self.assertEqual("500: HTTP-Fehler 500", cases[-1].report())
        cases.append(u.http_error(500, json.dumps([1]), "exams"))
        cases.append(u.http_error(302, "", "exams"))
        with mock.patch.object(u, "_http", return_value=(200, "<html>Max Muster</html>")):
            with self.assertRaises(u.UntisError) as e:
                u.Session(f"https://{SERVER}", "x").rpc("getKlassen")
            cases.append(e.exception)
        with mock.patch.object(u.Session, "rpc", return_value=[{"id": 1, "name": "5a"}]):
            with self.assertRaises(u.UntisError) as e:
                u.Session(f"https://{SERVER}", "x").find_class_id(mock_daten.KLASSE_UNBEKANNT)
            cases.append(e.exception)
            self.assertEqual("0: Klasse nicht gefunden.", e.exception.report())
            self.assertIn(mock_daten.KLASSE_UNBEKANNT, str(e.exception))   # die Anzeige im Widget bleibt ausführlich
        err = urllib.error.URLError(ssl.SSLCertVerificationError(f"Hostname mismatch, certificate is not valid for {SERVER}"))
        with mock.patch.object(u._opener, "open", side_effect=err):
            with self.assertRaises(u.UntisError) as e:
                u._http("GET", f"https://{SERVER}/x", {})
            cases.append(e.exception)
            self.assertEqual("0: Keine Verbindung (SSLCertVerificationError)", e.exception.report())
            self.assertIn(SERVER, str(e.exception))
        for c in cases:
            self.assertTrue(c.report().startswith(f"{c.code}: "), c.report())
            for wort in ("Gymnasium", "Max", "8b", SERVER, "Muster"):
                self.assertNotIn(wort, c.report())

    def test_schluesselbund_zeitueberschreitung_lesen(self):
        echt = subprocess.run

        def lauf(cmd, *a, **k):
            if cmd[:2] == ["secret-tool", "lookup"]:
                raise subprocess.TimeoutExpired(cmd, 15)   # die Meldung nennt den Befehl samt Konto
            return echt(cmd, *a, **k)
        with mock.patch.object(subprocess, "run", side_effect=lauf):
            bericht, konsole = self._bericht([konfig.Account("a1", *self.KONTO)])
        self._ohne_konto(bericht, konsole, "0: Schlüsselbund nicht erreichbar (TimeoutExpired)")

    def test_schluesselbund_zeitueberschreitung_speichern_altdaten(self):
        """Das Passwort steht noch in der alten Klartextdatei und soll in den Schlüsselbund: Speichern hängt."""
        acc = konfig.Account("a1", *self.KONTO)
        echt = subprocess.run

        def lauf(cmd, *a, **k):
            if cmd[:2] == ["secret-tool", "store"]:
                raise subprocess.TimeoutExpired(cmd, 15)
            return echt(cmd, *a, **k)

        def altdaten(d):
            konfig.pfade.legacy_secret_file.parent.mkdir(parents=True, exist_ok=True)
            konfig.pfade.legacy_secret_file.write_text(json.dumps({acc.secret_key: "geheim"}))
        with mock.patch.object(subprocess, "run", side_effect=lauf):
            bericht, konsole = self._bericht([acc], vorbereiten=altdaten, speichern=False)
        self._ohne_konto(bericht, konsole, "0: Schlüsselbund nicht erreichbar (TimeoutExpired)")

    def test_schluesselbund_meldet_fehler_ohne_stderr(self):
        def ersatz(d):
            tool = Path(os.environ["PATH"]) / "secret-tool"
            tool.write_text("#!/bin/sh\necho \"gym-musterstadt max $*\" >&2\nexit 2\n")
            tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
        bericht, konsole = self._bericht([konfig.Account("a1", *self.KONTO)], vorbereiten=ersatz)
        self._ohne_konto(bericht, konsole, "0: Schlüsselbund: Lesen fehlgeschlagen")

    def test_schluesselbund_nicht_erreichbar_fake(self):
        def aus(d):
            os.environ["FAKE_KEYRING_DOWN"] = "1"
        bericht, konsole = self._bericht([konfig.Account("a1", *self.KONTO)], vorbereiten=aus)
        self._ohne_konto(bericht, konsole, "0: Schlüsselbund: Lesen fehlgeschlagen")

    def test_schluesselbund_werkzeug_fehlt(self):
        with mock.patch.object(shutil, "which", return_value=None):
            with sandbox() as d:
                widgets.save_and_reload(konfig.Config(accounts=[konfig.Account("a1", *self.KONTO)]))
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    stundenplan.cmd_diagnose(argparse.Namespace(out=str(d / "b.json")))
                bericht = (d / "b.json").read_text("utf-8")
                konsole = buf.getvalue().replace(str(d / "b.json"), "<Datei>")   # Zufallsname des Ordners
        self._ohne_konto(bericht, konsole, "0: Schlüsselbund-Werkzeug fehlt")

    def test_fehlertexte_vorlagen_passen_zu_beispielen(self):
        """Die Vorlagen der Datei (<Platzhalter>) und die Beispiele aus dem Code gehören zusammen."""
        for e in fehlertexte_aus_code():
            muster = "".join(".+" if t.startswith("<") and t.endswith(">") else re.escape(t)
                             for t in re.split(r"(<[A-Za-z]+>)", e["vorlage"]))
            self.assertTrue(re.fullmatch(muster, e["beispiel"]), e)
            self.assertTrue(re.match(r"^-?\d+: \S", e["beispiel"]), e)

    def test_verbindungsfehler_ohne_host(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()   # niemand lauscht mehr: Verbindung abgelehnt
        bericht, konsole = self._bericht([konfig.Account("a1", f"http://127.0.0.1:{port}", "gym-musterstadt", "max")])
        r = json.loads(bericht)
        self.assertEqual("0: Keine Verbindung (ConnectionRefusedError)", r["accounts"][0]["error"])
        for text in (bericht, konsole):
            for wort in ("127.0.0.1", str(port), "gym-musterstadt", "max", "Errno"):
                self.assertNotIn(wort, text)

    def test_zertifikatsfehler_ohne_host(self):
        err = urllib.error.URLError(ssl.SSLCertVerificationError(f"certificate verify failed: Hostname mismatch, certificate is not valid for '{SERVER}'"))
        with mock.patch.object(u._opener, "open", side_effect=err):
            bericht, konsole = self._bericht([konfig.Account("a1", SERVER, "gym-musterstadt", "max")])
        self.assertEqual("0: Keine Verbindung (SSLCertVerificationError)", json.loads(bericht)["accounts"][0]["error"])
        for text in (bericht, konsole):
            for wort in ("example", "Hostname", "certificate", "gym-musterstadt", "max"):
                self.assertNotIn(wort, text)

    def test_fremde_ausnahme_nur_typname(self):
        with mock.patch.object(u, "fetch_account", side_effect=RuntimeError("Pfad /home/max/geheim")):
            bericht, konsole = self._bericht([konfig.Account("a1", SERVER, "s", "max")])
        self.assertEqual("0: RuntimeError", json.loads(bericht)["accounts"][0]["error"])
        for text in (bericht, konsole):
            self.assertNotIn("geheim", text)

    def test_serverfehler_ohne_servertext(self):
        antwort = json.dumps({"error": {"code": -9999, "message": "Max Muster in 8b gesperrt"}})
        with mock.patch.object(u, "_http", return_value=(200, antwort)):
            bericht, konsole = self._bericht([konfig.Account("a1", SERVER, "gym-musterstadt", "max")])
        r = json.loads(bericht)
        self.assertEqual("-9999: WebUntis-Fehler", r["accounts"][0]["error"])
        for text in (bericht, konsole):
            for wort in ("Muster", "8b", "gesperrt", "gym-musterstadt", "max"):
                self.assertNotIn(wort, text)

    def test_fenster_ruft_ohne_ausgabe_und_ohne_fremden_text(self):
        """Das Einstellungsfenster ruft write_diagnose; es gibt keine Zeile aus und kein Text einer Ausnahme gelangt in
        die Oberfläche (fester Text, SI-7)."""
        with sandbox() as d:
            cfg = konfig.Config(accounts=[konfig.Account("a1", *self.KONTO)])
            widgets.save_and_reload(cfg)
            schluessel.store_password(cfg.accounts[0], "geheim")
            ziel = d / "b.json"
            zeilen = []
            with mock.patch.object(u, "fetch_account", side_effect=RuntimeError("Pfad /home/max/geheim")):
                diagnose.write_diagnose(konfig.load_config(), ziel, say=zeilen.append)
            self.assertEqual("0: RuntimeError", json.loads(ziel.read_text("utf-8"))["accounts"][0]["error"])
            self.assertEqual(1, len(zeilen))
            with self.assertRaises(OSError):   # nicht beschreibbar: das Fenster zeigt DIAGNOSE_FEHLER, nie den Text
                diagnose.write_diagnose(konfig.load_config(), d / "fehlt" / "b.json", say=zeilen.append)
        for text in (diagnose.DIAGNOSE_VORHER, diagnose.DIAGNOSE_NACHHER, diagnose.DIAGNOSE_OHNE_ZUGANG, diagnose.DIAGNOSE_LAEUFT,
                     diagnose.DIAGNOSE_FEHLER):
            for wort in ("max", "Muster", "geheim", "/home"):
                self.assertNotIn(wort, text)
        self.assertIn("Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; "
                      "Passwörter kommen nie hinein.", diagnose.DIAGNOSE_VORHER)
        self.assertEqual("Diagnose wird erstellt … (kann eine halbe Minute dauern)", diagnose.DIAGNOSE_LAEUFT)
        self.assertEqual("Bitte zuerst einen Zugang hinzufügen.", diagnose.DIAGNOSE_OHNE_ZUGANG)

    def test_fenster_meldung_nur_feste_texte(self):
        """Was das Fenster anzeigt: bei einem Fehler genau der feste Satz, bei Erfolg nur der Dateiname ohne Pfad."""
        boese = RuntimeError(f"/home/max/geheim gym-musterstadt {SERVER}")
        text, fehler = ui.diagnose_meldung(None, boese)
        self.assertEqual((diagnose.DIAGNOSE_FEHLER, True), (text, fehler))
        for err in (OSError(13, "Keine Berechtigung", "/home/max/geheim/b.json"), boese, u.UntisError(1, f"gym-musterstadt {SERVER}", "fest")):
            self.assertEqual((diagnose.DIAGNOSE_FEHLER, True), ui.diagnose_meldung("b.json", err))
        text, fehler = ui.diagnose_meldung("/home/max/geheim/b.json", None)
        self.assertFalse(fehler)
        self.assertTrue(text.startswith("Gespeichert: b.json. "))
        for wort in ("/home", "max", "geheim"):
            self.assertNotIn(wort, text)

    def test_fenster_ruft_write_diagnose_mit_stummem_say(self):
        with sandbox() as d:
            with mock.patch.object(diagnose, "write_diagnose") as w, mock.patch.object(konfig, "load_config"):
                self.assertEqual("b.json", ui.diagnose_schreiben(d / "x" / "b.json"))
            say = w.call_args.kwargs["say"]
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertIsNone(say("Zugang 1: 3 Anfragen aufgezeichnet, Fehler: geheim"))
            self.assertEqual("", out.getvalue() + err.getvalue())

    def test_ohne_passwort_keine_anmeldung(self):
        """SI-2: ohne Passwort im Schlüsselbund meldet sich die Diagnose nicht an."""
        with sandbox() as d:
            cfg = konfig.Config(accounts=[konfig.Account("a1", *self.KONTO)])
            widgets.save_and_reload(cfg)   # kein store_password
            ziel = d / "b.json"
            with mock.patch.object(u, "fetch_account") as f:
                diagnose.write_diagnose(konfig.load_config(), ziel, say=lambda _z: None)
            self.assertEqual(0, f.call_count)
            self.assertEqual("0: Kein Passwort im Schlüsselbund",
                             json.loads(ziel.read_text("utf-8"))["accounts"][0]["error"])


class Geraet(unittest.TestCase):
    """Angaben für den Fehlerbericht: Gerät, System, Link."""

    def test_geraet_link_ohne_rechner_und_benutzername(self):
        """SI-7: Rechner- und Benutzername stehen nie im Link, weder roh noch kodiert."""
        import getpass, socket, urllib.parse
        link = diagnose.geraet_link_hier()
        felder = [t.split("=", 1)[0] for t in link.split("?", 1)[1].split("&")]
        reihe = ["template", "plattform", "geraet", "system", "version"]
        self.assertEqual(felder, [f for f in reihe if f in felder])   # nur diese, in dieser Reihenfolge
        self.assertTrue(set(felder) <= set(reihe))
        erlaubt = (diagnose.geraet_dmi() + " " + diagnose.system_text()).lower()
        for name in (socket.gethostname(), getpass.getuser()):
            if len(name) >= 4 and name.lower() not in erlaubt:
                self.assertNotIn(name.lower(), link.lower())
                self.assertNotIn(urllib.parse.quote(name, safe="").lower(), link.lower())

    def test_geraet_link_ohne_release_ohne_version(self):
        from unittest import mock
        with mock.patch.object(konfig, "app_version", return_value="Entwicklungsstand"):
            self.assertNotIn("version=", diagnose.geraet_link_hier())
        with mock.patch.object(konfig, "app_version", return_value="2.0.0-beta.7"):
            self.assertTrue(diagnose.geraet_link_hier().endswith("&version=2.0.0-beta.7"))

    # dasselbe Beispiel in allen Tests der Plattformen (Android AboutTest, Swift AppInfoTests, Windows Test.cs)
    BEISPIEL = ("https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml&plattform=Linux%20%28Conky%29"
                "&geraet=M%C3%BCller%20Laptop%20X1&system=Ubuntu%2024.04.1%20LTS%2C%20GNOME%20%28wayland%29&version=2.0.0-beta.7")

    def test_geraet_link_beispiel(self):
        self.assertEqual(self.BEISPIEL, diagnose.geraet_link("Linux (Conky)", "Müller Laptop X1", "Ubuntu 24.04.1 LTS, GNOME (wayland)", "2.0.0-beta.7"))

    def test_geraet_link_leere_werte_und_sonderzeichen(self):
        self.assertEqual(diagnose.GERAET_VORLAGE + "&plattform=Android&system=Android%2015&version=2.0.0",
                         diagnose.geraet_link("Android", "  ", "Android 15", " 2.0.0 "))
        self.assertEqual(diagnose.GERAET_VORLAGE + "&plattform=iPhone%20oder%20iPad&geraet=a%26b%3Dc%2Bd%2Fe%25%23%27%2A~_.-",
                         diagnose.geraet_link("iPhone oder iPad", "a&b=c+d/e%#'*~_.-", "", ""))
        self.assertTrue(diagnose.geraet_link("Mac", "Mac14,2", "macOS 15.1", "2.0.0").startswith("https://"))   # SI-5
        self.assertEqual(diagnose.GERAET_VORLAGE + "&plattform=Mac", diagnose.geraet_link("Mac", "", "", ""))

    def test_geraet_modell(self):
        self.assertEqual("samsung SM-S918B", diagnose.geraet_modell("samsung", "SM-S918B"))
        self.assertEqual("LENOVO 20XW", diagnose.geraet_modell("LENOVO", "LENOVO 20XW"))
        self.assertEqual("Pixel 7", diagnose.geraet_modell("", "Pixel 7"))
        self.assertEqual("Dell", diagnose.geraet_modell("Dell", ""))
        self.assertEqual("", diagnose.geraet_modell("", ""))

    def test_geraet_und_system_aus_dateien(self):
        with tempfile.TemporaryDirectory() as t:
            dmi = Path(t) / "dmi"; dmi.mkdir()
            (dmi / "sys_vendor").write_text("LENOVO\n"); (dmi / "product_name").write_text("83DJ\n")
            self.assertEqual("LENOVO 83DJ", diagnose.geraet_dmi(str(dmi)))
            self.assertEqual("", diagnose.geraet_dmi(str(Path(t) / "fehlt")))
            osr = Path(t) / "os-release"
            osr.write_text('NAME="Ubuntu"\nPRETTY_NAME="Ubuntu 24.04.1 LTS"\n')
            self.assertEqual("Ubuntu 24.04.1 LTS, GNOME (wayland)", diagnose.system_text(str(osr), "ubuntu:GNOME", "wayland"))
            self.assertEqual("Ubuntu 24.04.1 LTS, KDE", diagnose.system_text(str(osr), "KDE", ""))
            self.assertEqual("Ubuntu 24.04.1 LTS", diagnose.system_text(str(osr), "", ""))
            self.assertEqual("GNOME (x11)", diagnose.system_text(str(Path(t) / "fehlt"), "GNOME", "x11"))
            self.assertEqual("", diagnose.system_text(str(Path(t) / "fehlt"), "", ""))


class DiagnoseGegenMock(unittest.TestCase):
    """Die Diagnose gegen den Mock-Server (SI-7)."""

    def setUp(self):
        urllib.request.urlopen(MOCK + "/_config?examsRest=200").read()

    def test_diagnose_ohne_mock_inhalte(self):
        """Zwei Zugänge am Mock-Server: kein Name, kein Text, keine Kennung, kein Passwort im Bericht."""
        konten = [konfig.Account("a1", MOCK, "gym-musterstadt", "eltern"), konfig.Account("a2", MOCK, "gym-musterstadt", "max")]
        echte = []   # die echten Sitzungskennungen und Token dieses Laufs (SI-4): dürfen nirgends im Bericht stehen
        login, token = u.Session.login, u.Session._ensure_token

        def login_merken(sess, *a, **k):
            login(sess, *a, **k)
            echte.append(sess.session_id)

        def token_merken(sess):
            token(sess)
            echte.append(sess.token)
        with mock.patch.object(u.Session, "login", login_merken), mock.patch.object(u.Session, "_ensure_token", token_merken):
            bericht, konsole = diagnose_bericht(konten)
        self.assertGreaterEqual(len([x for x in echte if x and len(x) >= 16]), 4)   # je Zugang Sitzung und Token
        for geheim in echte:
            self.assertNotIn(geheim, bericht)
            self.assertNotIn(geheim, konsole)
        r = json.loads(bericht)
        erlaubt = (re.compile(r"<Text, \d+ Zeichen>"), re.compile(r"<Datum>"), u.DATE_RE,
                   re.compile(r"… \d+ Einträge insgesamt"), u.ENUM_RE)
        zahlen_unter_id, schluessel = [], []

        def lauf(v, k=""):
            if isinstance(v, dict):
                for kk, x in v.items():
                    schluessel.append(kk)
                    lauf(x, kk)
            elif isinstance(v, list):
                for x in v:
                    lauf(x, k)
            elif isinstance(v, str):
                self.assertTrue(v == "" or any(p.fullmatch(v) for p in erlaubt), (k, v))
                if k in u.KEEP_STRING_KEYS:
                    self.assertTrue(v == "" or u.ENUM_RE.fullmatch(v) or u.DATE_RE.fullmatch(v) or v.startswith("<"), (k, v))
            elif isinstance(v, int) and not isinstance(v, bool) and v > 0 and u.is_id_key(k):   # 0 und -1 bleiben
                zahlen_unter_id.append(v)
        for acc in r["accounts"]:
            self.assertIsNone(acc["error"])
            lauf([c["body"] for c in acc["calls"]])   # "what" ist der feste Pfad, nicht Teil der Antwort
        self.assertTrue(zahlen_unter_id)
        self.assertEqual(list(range(1, max(zahlen_unter_id) + 1)), sorted(set(zahlen_unter_id)))   # lückenlos ab 1
        for echt in ("1234", "1235", "900", "71", "52", "4711"):
            self.assertNotIn(echt, schluessel)
        self.assertFalse(set(zahlen_unter_id) & {1234, 1235, 900, 4711})
        for wort in ("Muster", "Max", "Mia", "Mathematik", "Deutsch", "Elternabend", "Schulfrei", "Müller", "geheim",
                     "eltern", "max", "JSESSIONID", "Bearer", "token", "gym-musterstadt", MOCK, "127.0.0.1"):
            self.assertNotIn(wort, bericht.replace(r"\u", ""), wort)
            self.assertNotIn(wort, konsole, wort)
        # gleiche Kennung = gleiche Nummer über beide Zugänge: Max (1234) ist beim Elternkonto das erste Kind und
        # beim Schülerkonto die eigene personId
        def antwort(acc, was):
            return next(c["body"] for c in acc["calls"] if c["what"] == was)
        kind = antwort(r["accounts"][0], "api/rest/view/v1/timetable/menu")["dependents"][0]["resource"]["id"]
        self.assertEqual(kind, antwort(r["accounts"][1], "rpc:authenticate")["personId"])

    def test_diagnose_nennt_die_webuntis_version(self):
        """Die Version der Schule (nur Ziffern und Punkte) steht je Zugang im Bericht; unbekannt ist ""."""
        konto = konfig.Account("a1", MOCK, "gym-musterstadt", "max")
        r = json.loads(diagnose_bericht([konto])[0])
        self.assertEqual("2027.5.4", r["accounts"][0]["serverVersion"])
        with mock.patch.object(u.Session, "server_version", return_value=""):
            r = json.loads(diagnose_bericht([konto])[0])
        self.assertEqual("", r["accounts"][0]["serverVersion"])

    def test_diagnose_unbekannte_klasse_ohne_klassenname(self):
        """Eine eingetragene, unbekannte Klasse steht weder im Bericht noch in der Konsole (im Widget schon)."""
        konto = konfig.Account("a1", MOCK, "gym-musterstadt", "max", mock_daten.KLASSE_UNBEKANNT)
        fehler = u.UntisError(403, "Keine Berechtigung (von der Schule nicht freigegeben).")
        with mock.patch.object(u.Session, "upcoming", side_effect=fehler):
            acc = u.fetch_account(MOCK, "gym-musterstadt", "max", "geheim", mock_daten.KLASSE_UNBEKANNT)
            self.assertIn(mock_daten.KLASSE_UNBEKANNT, acc.children[0].errors["timetable"])    # Anzeige: ausführlich
            bericht, konsole = diagnose_bericht([konto])
        r = json.loads(bericht)
        self.assertEqual([{"timetable": "0: Klasse nicht gefunden."}], [{k: v for k, v in e.items() if k == "timetable"}
                                                                       for e in r["accounts"][0]["sectionErrors"]])
        for text in (bericht, konsole):
            self.assertNotIn(mock_daten.KLASSE_UNBEKANNT, text)
