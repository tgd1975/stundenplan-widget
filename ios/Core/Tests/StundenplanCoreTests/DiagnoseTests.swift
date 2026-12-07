import XCTest
@testable import StundenplanCore
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

/**
 * Diagnose (SI-7): dieselben Regeln wie `untis.anonymize` und `cmd_diagnose` in linux/. Die erwarteten
 * Texte stammen aus der Python-Referenz. Der Teil gegen tools/mock_untis.py läuft nur mit
 * STUNDENPLAN_MOCK=http://127.0.0.1:<Port>.
 */
final class DiagnoseTests: XCTestCase {
    private func anon(_ json: String) throws -> String { Diagnose.anonymize(try JSON.parse(json)).serialized }

    // ------------------------------------------------------------------ Regeln

    func testAnonymizeMatchesReference() throws {
        var deep = "\"x\""
        for _ in 0..<14 { deep = "{\"k\":\(deep)}" }
        let input = """
        {"name":"Max Muster","type":"STUDENT","date":"2026-12-07","dt":"2026-12-07T08:00:00+01:00","time":"8:05",
         "list":[1,2,3,4,5],"names":["Anna","Bob","Cem","Dora"],
         "nested":{"roles":["PARENT","STUDENT"],"x":null,"b":true,"flag":"true","e":"","n":1.5},
         "umlaut":"äöü€","sub":{"status":"x"},"datum":"07.12.2026","emoji":"a😀","tief":\(deep)}
        """
        let expected = #"{"date":"2026-12-07","datum":"<Text, 10 Zeichen>","dt":"2026-12-07T08:00:00+01:00","emoji":"<Text, 2 Zeichen>","list":[1,2,3,"… 5 Einträge insgesamt"],"name":"<Text, 10 Zeichen>","names":["<Text, 4 Zeichen>","<Text, 3 Zeichen>","<Text, 3 Zeichen>","… 4 Einträge insgesamt"],"nested":{"b":true,"e":"","flag":"true","n":1.5,"roles":["PARENT","STUDENT"],"x":null},"sub":{"status":"x"},"tief":{"k":{"k":{"k":{"k":{"k":{"k":{"k":{"k":{"k":{"k":{"k":{"k":"…"}}}}}}}}}}}},"time":"8:05","type":"STUDENT","umlaut":"<Text, 4 Zeichen>"}"#
        XCTAssertEqual(try anon(input), expected)
    }

    func testTextsAreReplacedKeepKeysAreKept() throws {
        XCTAssertEqual(try anon(#"{"subject":"Mathematik","lessonType":"Unterricht","code":"cancelled"}"#),
                       #"{"code":"cancelled","lessonType":"Unterricht","subject":"<Text, 10 Zeichen>"}"#)
        // Ein behaltener Schlüssel gilt auch für die Einträge einer Liste darunter
        XCTAssertEqual(try anon(#"{"roles":["A"],"other":["A"]}"#), #"{"other":["<Text, 1 Zeichen>"],"roles":["A"]}"#)
    }

    func testReportLayoutMatchesReference() {
        let ok = DiagnoseAccount(index: 1, error: nil, children: 2, sectionErrors: [["homework": "Keine Berechtigung"], [:]],
                                 messagesError: "", calls: [
            .init(what: "rpc:authenticate", status: 200, body: .object(["personId": 1234, "sessionId": "<Text, 32 Zeichen>"])),
            .init(what: "api/x/y", status: 403, body: ["a", "…"]),
            .init(what: "e", status: 200, body: [:]),
            .init(what: "l", status: 200, body: []),
        ])
        let bad = Diagnose.failed(index: 2, code: -8504, message: "Benutzername oder Passwort falsch.")
        let text = Diagnose.report(accounts: [ok, bad], created: DateTime(2026, 12, 7, 21, 30))
        let expected = """
        {
         "version": 2,
         "created": "2026-12-07T21:30",
         "accounts": [
          {
           "account": 1,
           "error": null,
           "children": 2,
           "sectionErrors": [
            {
             "homework": "Keine Berechtigung"
            },
            {}
           ],
           "messagesError": "",
           "calls": [
            {
             "what": "rpc:authenticate",
             "status": 200,
             "body": {
              "personId": 1234,
              "sessionId": "<Text, 32 Zeichen>"
             }
            },
            {
             "what": "api/x/y",
             "status": 403,
             "body": [
              "a",
              "…"
             ]
            },
            {
             "what": "e",
             "status": 200,
             "body": {}
            },
            {
             "what": "l",
             "status": 200,
             "body": []
            }
           ]
          },
          {
           "account": 2,
           "error": "-8504: Benutzername oder Passwort falsch.",
           "calls": []
          }
         ]
        }
        """
        XCTAssertEqual(text, expected)
        XCTAssertNotNil(try? JSON.parse(text), "Bericht ist gültiges JSON")
    }

    func testTraceKeepsOnlyAnonymizedData() {
        let t = DiagnoseTrace()
        t.record("x", 200, .object(["name": "Max Muster", "id": 7]))
        XCTAssertEqual(t.calls.count, 1)
        XCTAssertEqual(t.calls[0].body.serialized, #"{"id":7,"name":"<Text, 10 Zeichen>"}"#)
    }

    // ------------------------------------------------------------------ gegen den Mock-Server

    private let mock = ProcessInfo.processInfo.environment["STUNDENPLAN_MOCK"] ?? ""
    private let school = "gym-musterstadt"

    private func get(_ path: String) throws -> String {
        let (status, text) = try Untis.http("GET", mock + path, [:])
        XCTAssertEqual(status, 200)
        return text
    }

    private func mockSetUp() throws {
        try XCTSkipIf(mock.isEmpty, "Mock-Server nicht angegeben (STUNDENPLAN_MOCK)")
        Untis.allowLocalHttp = true   // nur in den Tests: Mock-Server auf diesem Rechner (SI-5)
        _ = try get("/_config?examsRest=200&classreg=1")
    }

    /** Namen, Texte und Geheimnisse aus tools/mock_untis.py, die nicht im Bericht stehen dürfen. */
    private let forbidden = [
        "Max", "Mia", "Muster", "Müller", "Schmidt", "Weber", "Becker", "Hoffmann",
        "Mathematik", "Deutsch", "Englisch", "Biologie", "Geschichte", "Physik", "Informatik",
        "Schulfrei", "Lehrerkonferenz", "Elternabend", "Wandertag", "Bus verpasst", "Klassenarbeit",
        "Entfall wegen Fortbildung", "Hausaufgaben", "Diktat", "Musterstr", "Musterstadt",
        "geheim", "gym-musterstadt", "Bearer", "JSESSIONID",
    ]

    private func assertClean(_ report: String, file: StaticString = #filePath, line: UInt = #line) throws {
        for word in forbidden {
            XCTAssertFalse(report.contains(word), "Bericht enthält „\(word)“", file: file, line: line)
        }
        // Sitzungsschlüssel und Token, wie der Mock sie gesehen hat (Cookie bzw. Authorization)
        let log = try JSON.parse(try get("/_log")).arrayValue ?? []
        var secrets = Set<String>()
        for x in log {
            let cookie = x.s("cookie")
            if let r = cookie.range(of: "JSESSIONID=") {
                secrets.insert(String(cookie[r.upperBound...].prefix { $0 != ";" }))
            }
            let auth = x.s("auth")
            if auth.hasPrefix("Bearer ") { secrets.insert(String(auth.dropFirst(7))) }
        }
        XCTAssertFalse(secrets.isEmpty, "der Mock hat Sitzung und Token gesehen")
        for secret in secrets where secret.count >= 8 {
            XCTAssertFalse(report.contains(secret), "Bericht enthält einen Sitzungsschlüssel oder ein Token", file: file, line: line)
        }
    }

    func testParentAccountReportHasNoNamesTextsOrSecrets() throws {
        try mockSetUp()
        let acc = Diagnose.run(index: 1, server: mock, school: school, user: "eltern", password: "geheim")
        XCTAssertNil(acc.error)
        XCTAssertEqual(acc.children, 2)
        XCTAssertEqual(acc.sectionErrors?.count, 2)
        let calls = acc.calls.map { $0.what }
        XCTAssertTrue(calls.contains("rpc:authenticate"))
        XCTAssertTrue(calls.contains("api/rest/view/v1/timetable/menu"))
        XCTAssertTrue(calls.contains("rpc:logout"))
        let report = Diagnose.report(accounts: [acc], created: DateTime(2026, 12, 7, 12, 0))
        try assertClean(report)
        // Aufbau bleibt auswertbar: Antwort der Anmeldung mit Platzhalter statt Sitzungsschlüssel
        let root = try JSON.parse(report)
        XCTAssertEqual(root.i("version"), 2)
        let auth = root.arr("accounts")?[0].arr("calls")?.first { $0.s("what") == "rpc:authenticate" }
        XCTAssertEqual(auth?.obj("body")?.s("sessionId").hasPrefix("<Text, "), true)
        XCTAssertEqual(auth?.i("status"), 200)
    }

    func testStudentAccountReportHasNoNamesTextsOrSecrets() throws {
        try mockSetUp()
        let acc = Diagnose.run(index: 1, server: mock, school: school, user: "max", password: "geheim", className: "8b")
        XCTAssertNil(acc.error)
        XCTAssertEqual(acc.children, 1)
        try assertClean(Diagnose.report(accounts: [acc]))
    }

    func testSectionNotOfferedAndBadPasswordAreReportedWithoutSecrets() throws {
        try mockSetUp()
        defer { _ = try? get("/_config?examsRest=200&classreg=1") }
        _ = try get("/_config?examsRest=403&classreg=0")
        let acc = Diagnose.run(index: 1, server: mock, school: school, user: "max", password: "geheim")
        XCTAssertNil(acc.error)
        XCTAssertTrue((acc.sectionErrors ?? []).contains { $0["classreg"] != nil }, "Bereich nicht freigegeben steht als Fehler")
        let bad = Diagnose.run(index: 2, server: mock, school: school, user: "max", password: "falsches-passwort-xyz")
        XCTAssertTrue(bad.error?.hasPrefix("-8504:") == true, bad.error ?? "kein Fehler")
        XCTAssertNil(bad.children)
        let report = Diagnose.report(accounts: [acc, bad])
        try assertClean(report)
        XCTAssertFalse(report.contains("falsches-passwort-xyz"))
    }

    func testHttpIsRefusedAndNothingIsRecorded() {
        Untis.allowLocalHttp = false
        let acc = Diagnose.run(index: 1, server: "http://schule.example", school: "x", user: "u", password: "p")
        XCTAssertNotNil(acc.error)
        XCTAssertTrue(acc.calls.isEmpty)
    }
}
