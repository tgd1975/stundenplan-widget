import XCTest
@testable import StundenplanCore
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

/**
 * Diagnose (SI-7): dieselben Regeln wie `anonymize` und `cmd_diagnose` in linux/. Die gemeinsamen Testfälle und
 * die festen Fehlertexte stehen in android/app/src/test/resources/diagnose/anonymisieren.json und werden hier
 * gelesen, nicht abgeschrieben. Der Teil gegen tools/mock_untis.py läuft nur mit
 * STUNDENPLAN_MOCK=http://127.0.0.1:<Port>.
 */
final class DiagnoseTests: XCTestCase {
    // ------------------------------------------------------------------ gemeinsame Datei

    static let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
        .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()

    private func shared() throws -> DiagNode {
        let file = Self.root.appendingPathComponent("android/app/src/test/resources/diagnose/anonymisieren.json")
        let text = try XCTUnwrap(try? String(contentsOf: file, encoding: .utf8), "nicht gefunden: \(file.path)")
        return try XCTUnwrap(DiagNode.parse(text), "kein JSON: \(file.path)")
    }

    private func strings(_ n: DiagNode?) -> [String: String] {
        guard case .object(let members)? = n else { return [:] }
        return members.reduce(into: [:]) { if case .string(let s) = $1.value { $0[$1.key] = s } }
    }

    /** Gleich als JSON: Zahlen numerisch (1234.0 = 1234, 0.0 = 0), Objekte mit derselben Reihenfolge. */
    private func same(_ a: DiagNode, _ b: DiagNode) -> Bool {
        switch (a, b) {
        case (.number(let x), .number(let y)):
            if let dx = Diagnose.DecimalValue(x), let dy = Diagnose.DecimalValue(y) { return dx.key == dy.key }
            return x == y
        case (.array(let x), .array(let y)): return x.count == y.count && zip(x, y).allSatisfy { same($0, $1) }
        case (.object(let x), .object(let y)):
            return x.count == y.count && zip(x, y).allSatisfy { $0.key == $1.key && same($0.value, $1.value) }
        default: return a == b
        }
    }

    func testSharedCases() throws {
        guard case .array(let cases)? = try shared()["faelle"] else { return XCTFail("faelle fehlt") }
        XCTAssertGreaterThanOrEqual(cases.count, 61)
        for c in cases {
            let name = strings(c)["name"] ?? "?"
            guard case .array(let input)? = c["eingabe"], case .array(let expected)? = c["erwartet"] else {
                XCTFail("\(name): eingabe/erwartet fehlt")
                continue
            }
            XCTAssertEqual(input.count, expected.count, name)
            let ids = IdTable()   // jeder Fall beginnt mit einer leeren Tabelle, alle Antworten eines Falls teilen sie
            for (i, x) in input.enumerated() where i < expected.count {
                let actual = Diagnose.anonymize(x, ids: ids)
                XCTAssertTrue(same(actual, expected[i]), "\(name)[\(i)]:\n erwartet \(Diagnose.pretty(expected[i], 0))\n erhalten \(Diagnose.pretty(actual, 0))")
            }
        }
    }

    /** Die Datei beschreibt die Regeln; ein Fall, der nicht abgedeckt ist, würde hier nicht auffallen – daher eine Mindestmenge. */
    func testSharedFileCoversTheRules() throws {
        guard case .array(let cases)? = try shared()["faelle"] else { return XCTFail("faelle fehlt") }
        let rules = Set(cases.compactMap { strings($0)["regel"] })
        for rule in ["Text", "Werte", "Liste", "Tiefe", "Datum", "Schlüssel", "Kennung", "Geburt", "Beispiel"] {
            XCTAssertTrue(rules.contains(rule), "Regel „\(rule)“ fehlt in der Datei")
        }
    }

    // ------------------------------------------------------------------ feste Fehlertexte

    private struct SomeError: Error {}

    /** Die Fehler dieser Schicht, je `art` der Datei (Schlüsselbund-Fehler prüft der Mac). */
    private func produced() -> [String: String] {
        Untis.allowLocalHttp = false
        var noJson = "", http = ""
        do { _ = try Untis.json("<html>nicht json</html>", "x") } catch let e as UntisError { noJson = e.report } catch {}
        do { _ = try Untis.http("GET", "http://\(MockDaten.server)/", [:]) } catch let e as UntisError { http = e.report } catch {}
        return [
            "verbindung": Untis.connectionError(URLError(.cannotConnectToHost), host: MockDaten.server).report,
            "zertifikat": Untis.connectionError(URLError(.serverCertificateUntrusted), host: MockDaten.server).report,
            "zeitueberschreitung": Untis.connectionError(URLError(.timedOut), host: MockDaten.server).report,
            "http_status": Untis.httpError(500, "", "x").report,
            "http_status_mit_errorcode": Untis.httpError(500, #"{"errorCode":"ERR_X"}"#, "x").report,
            "http_status_errorcode_ungueltig": Untis.httpError(500, #"{"errorCode":"Max Muster: nicht erlaubt"}"#, "x").report,
            "http_403": Untis.httpError(403, "", "x").report,
            "http_404": Untis.httpError(404, "", "x").report,
            "http_umleitung": Untis.httpError(302, "", "x").report,
            "rpc_code_bekannt": Untis.rpcError(["code": -8504, "message": "Max Muster"]).report,
            "rpc_code_unbekannt": Untis.rpcError(["code": -9999, "message": "Max Muster"]).report,
            "messagekey_gueltig": Untis.legacyError(["data": ["messageKey": "not_allowed"]]).report,
            "messagekey_ungueltig": Untis.legacyError(["data": ["messageKey": "Max Muster: nicht erlaubt"]]).report,
            "fehler_kein_objekt": Untis.legacyError("Max Muster").report,
            "klasse_nicht_gefunden": Untis.classNotFound("8b").report,
            "kein_token": Untis.noToken(200).report,
            "keine_sitzung": Untis.noSession.report,
            "kein_json": noJson,
            "unerwartete_antwort": Untis.unexpectedResponse("x").report,
            "https_erforderlich": http,
            "klassenbuch_nicht_freigegeben": UntisError(-32601, Rules.classregNotOffered).report,
            "kein_passwort": Untis.noPassword.report,
            "fremde_ausnahme": Diagnose.foreignReport(SomeError()),
        ]
    }

    /** Nur auf anderen Plattformen: Schlüsselbund-Fehler des Macs (siehe DiagnoseMacTests), secret-tool unter Linux. */
    static let macOnly: Set<String> = ["schluesselbund_lesen", "schluesselbund_speichern", "schluesselbund_zugriff"]
    static let linuxOnly: Set<String> = ["schluesselbund_nicht_erreichbar", "schluesselbund_werkzeug_fehlt"]

    /** Die Vorlage als Muster: <Typname> ein Name, <Status>/<Code> eine Zahl, <errorCode>/<messageKey> ein Aufzählungswert. */
    static func pattern(_ template: String) -> NSRegularExpression {
        var p = NSRegularExpression.escapedPattern(for: template)
        for (placeholder, rx) in [("<Typname>", "[A-Za-z0-9_]+"), ("<Status>", "[0-9]+"), ("<Code>", "-?[0-9]+"),
                                  ("<errorCode>", "[A-Za-z0-9_-]{1,40}"), ("<messageKey>", "[A-Za-z0-9_-]{1,40}")] {
            p = p.replacingOccurrences(of: NSRegularExpression.escapedPattern(for: placeholder), with: rx)
        }
        return try! NSRegularExpression(pattern: "\\A" + p + "\\z")
    }

    func testFixedErrorTexts() throws {
        guard case .array(let entries)? = try shared()["fehlertexte"] else { return XCTFail("fehlertexte fehlt") }
        XCTAssertGreaterThanOrEqual(entries.count, 28)
        let mine = produced()
        var seen = Set<String>()
        for e in entries {
            let f = strings(e)
            guard let art = f["art"], let template = f["vorlage"], let example = f["beispiel"] else { XCTFail("Eintrag unvollständig"); continue }
            seen.insert(art)
            if Self.macOnly.contains(art) || Self.linuxOnly.contains(art) { continue }
            guard let text = mine[art] else { XCTFail("Fehlertext „\(art)“ wird nicht erzeugt"); continue }
            XCTAssertNotNil(Self.pattern(template).firstMatch(in: text, range: NSRange(text.startIndex..., in: text)),
                            "\(art): „\(text)“ passt nicht zu „\(template)“")
            // ohne Typname ist der Text Wort für Wort der der Referenz
            if !template.contains("<Typname>") || art == "verbindung" || art == "zertifikat" || art == "zeitueberschreitung" {
                XCTAssertEqual(text, example, art)
            }
        }
        XCTAssertEqual(Set(mine.keys).subtracting(seen), [], "Fehlertexte, die die Datei nicht kennt")
    }

    /** Eine Konstante aus tools/mock_untis.py (Testwerte stammen nur von dort). */
    private func mockConstant(_ name: String) throws -> String {
        let source = try XCTUnwrap(try? String(contentsOf: Self.root.appendingPathComponent("tools/mock_untis.py"), encoding: .utf8))
        let line = try XCTUnwrap(source.split(separator: "\n").first { $0.hasPrefix(name + " ") }.map(String.init), "\(name) fehlt im Mock")
        return try XCTUnwrap(line.split(separator: "\"").dropFirst().first.map(String.init))
    }

    /** Nichts vom Zugang oder vom Server im Text: weder Servername noch Klasse noch Servermeldung. */
    func testErrorsCarryNoValuesFromTheAccountOrTheServer() throws {
        let unknownClass = try mockConstant("KLASSE_UNBEKANNT")
        let e1 = Untis.classNotFound(unknownClass)
        XCTAssertFalse(e1.report.contains(unknownClass))
        XCTAssertTrue(e1.message.contains(unknownClass), "im Widget bleibt die Meldung mit Klasse")
        let e2 = Untis.connectionError(URLError(.timedOut), host: MockDaten.server)
        XCTAssertFalse(e2.report.contains("schule"))
        let e3 = Untis.rpcError(["code": -1, "message": "Max Muster, Klasse 8b"])
        XCTAssertEqual(e3.report, "-1: WebUntis-Fehler")
        let e4 = Untis.httpError(500, #"{"errorCode":"mit Leerzeichen und Namen"}"#, "x")
        XCTAssertEqual(e4.report, "500: HTTP-Fehler 500")
        XCTAssertEqual(Diagnose.typeName(SomeError()), "SomeError")
    }

    /**
     * Jede Zahl > 0 unter einem Kennungsschlüssel wird eine Ersatznummer – in jeder Schreibweise und Größe, nie der
     * Rohtext –, gleiche Nummer genau bei mathematisch gleichem Wert.
     */
    func testIdsInAnyNotationBecomeReplacementNumbers() throws {
        let big = String(repeating: "9", count: 310)
        let table = IdTable()
        func alias(_ raw: String) -> Int {
            guard case .number(let v) = Diagnose.anonymize(.number(raw), key: "klasseId", ids: table), let n = Int(v) else { return -1 }
            return n
        }
        // gleicher Wert, verschiedene Schreibweisen: eine Nummer
        let first = alias("1234")
        XCTAssertEqual(first, 1)
        for raw in ["1234.0", "1234e0000000", "1.234e3", "12340e-1", "1234E+0", "0.1234e4", "1234.000e00"] {
            XCTAssertEqual(alias(raw), first, raw)
        }
        let half = alias("1.5")
        XCTAssertEqual(half, 2)
        XCTAssertEqual(alias("1.50"), half)
        XCTAssertNotEqual(alias("1.50000000000000000001"), half, "1.5 ≠ 1.50000000000000000001")
        XCTAssertEqual(alias("1e0000002"), alias("100"))
        XCTAssertEqual(alias("71.0e-0000000"), alias("71"))
        XCTAssertEqual(alias("5e-0"), alias("5"))
        // riesig und winzig: eigene Nummern, nichts bleibt stehen
        let extremes = [alias("123456789e400"), alias(big), alias("1e99999999999999999999"), alias("1e-99999999999999999999"),
                        alias("1e99999999999999999998")]
        XCTAssertTrue(extremes.allSatisfy { $0 > 0 })
        XCTAssertEqual(Set(extremes).count, extremes.count, "verschiedene Werte, verschiedene Nummern")
        XCTAssertEqual(alias("1e99999999999999999999"), extremes[2])
        XCTAssertEqual(alias("0.1e100000000000000000000"), extremes[2], "gleicher Wert über den Exponenten")
        // null und negativ bleiben stehen und verbrauchen keine Nummer
        for z in ["0", "-1", "0e5", "-1e400", "-0.0"] {
            XCTAssertEqual(Diagnose.anonymize(.number(z), key: "id", ids: table), .number(z), "\(z) bleibt")
        }
        // ein Rohtext kommt nie in den Bericht
        let input = try XCTUnwrap(DiagNode.parse("{\"studentIds\": [1234e0000000, 1e0000002, \(big)], \"personId\": 71.0e-0000000}"))
        let report = Diagnose.pretty(Diagnose.anonymize(input, ids: IdTable()), 0)
        for raw in ["1234e0000000", "e0000002", big, "71.0"] {
            XCTAssertFalse(report.contains(raw), "Rohtext „\(raw.prefix(20))“ im Bericht")
        }
        // Ziffern-Schlüssel teilen die Nummern mit den Zahlen („01234“ = 1234)
        let keys = try XCTUnwrap(DiagNode.parse(#"{"1234": 1, "0001234": 2, "personId": 1234.0, "99": 3}"#))
        XCTAssertEqual(Diagnose.pretty(Diagnose.anonymize(keys), 0), "{\n \"1\": 2,\n \"personId\": 1,\n \"2\": 3\n}")
    }

    // ------------------------------------------------------------------ weitere Regeln

    /** Geburtstage und Kennungen aus tools/mock_untis.py kommen nicht in den Bericht (H2, H4). */
    func testBirthdaysAndIdsOfTheMockDoNotSurvive() throws {
        let file = Self.root.appendingPathComponent("tools/mock_untis.py")
        let source = try XCTUnwrap(try? String(contentsOf: file, encoding: .utf8))
        let rx = try NSRegularExpression(pattern: #"([0-9]+): "([0-9]{4}-[0-9]{2}-[0-9]{2})""#)
        let line = try XCTUnwrap(source.split(separator: "\n").first { $0.hasPrefix("GEBURTSTAGE") }.map(String.init))
        let found = rx.matches(in: line, range: NSRange(line.startIndex..., in: line)).map { m -> (String, String) in
            (String(line[Range(m.range(at: 1), in: line)!]), String(line[Range(m.range(at: 2), in: line)!]))
        }
        XCTAssertEqual(found.count, 3, "Geburtstage im Mock")
        for (id, date) in found {
            let input = try XCTUnwrap(DiagNode.parse(#"{"birthDate":"\#(date)","children":[{"birthday":"\#(date)","studentId":\#(id),"klasseId":71}]}"#))
            let out = Diagnose.pretty(Diagnose.anonymize(input), 0)
            XCTAssertFalse(out.contains(date), "Geburtsdatum im Bericht")
            XCTAssertFalse(out.contains(id), "Kennung im Bericht")
            XCTAssertEqual(out.components(separatedBy: "<Datum>").count - 1, 2, "beide Schlüssel mit „birth“ werden zu <Datum>")
        }
    }

    /** Dieselbe Tabelle über die Zugänge eines Berichts: gleiche Kennung, gleiche Nummer. */
    func testIdTableIsSharedAcrossAccounts() {
        let ids = IdTable()
        let a = DiagnoseTrace(ids: ids), b = DiagnoseTrace(ids: ids), alone = DiagnoseTrace()
        a.recordBody("x", 200, #"{"personId":1234,"klasseId":71}"#)
        b.recordBody("y", 200, #"{"studentId":71,"personId":900}"#)
        alone.recordBody("y", 200, #"{"studentId":71,"personId":900}"#)
        XCTAssertEqual(Diagnose.pretty(b.calls[0].body, 0), "{\n \"studentId\": 2,\n \"personId\": 3\n}")
        XCTAssertEqual(Diagnose.pretty(alone.calls[0].body, 0), "{\n \"studentId\": 1,\n \"personId\": 2\n}")
    }

    func testTraceKeepsOnlyAnonymizedData() {
        let t = DiagnoseTrace()
        t.recordBody("x", 200, #"{"name":"Max Muster","id":7}"#)
        t.recordFailure("y", 500, "Max Muster: Fehler")
        t.recordRpc("authenticate", 200, #"{"result":{"sessionId":"abcdef","personId":1234},"id":"x"}"#)
        t.recordRpc("logout", 200, #"{"error":{"code":-8520,"message":"Max Muster"}}"#)
        XCTAssertEqual(t.calls.map { $0.what }, ["x", "y", "rpc:authenticate", "rpc:logout"])
        XCTAssertEqual(Diagnose.pretty(t.calls[0].body, 0), "{\n \"name\": \"<Text, 10 Zeichen>\",\n \"id\": 1\n}")
        XCTAssertEqual(t.calls[1].body, .string("<Text, 18 Zeichen>"))
        XCTAssertEqual(Diagnose.pretty(t.calls[2].body, 0), "{\n \"sessionId\": \"<Text, 6 Zeichen>\",\n \"personId\": 2\n}")
        XCTAssertEqual(Diagnose.pretty(t.calls[3].body, 0), "{\n \"code\": -8520,\n \"message\": \"<Text, 10 Zeichen>\"\n}")
    }

    func testReportLayoutMatchesReference() {
        let ok = DiagnoseAccount(index: 1, error: nil, children: 2, sectionErrors: [["homework": "403: Keine Berechtigung (von der Schule nicht freigegeben)."], [:]],
                                 messagesError: "", calls: [
            .init(what: "rpc:authenticate", status: 200, body: .object([.init(key: "personId", value: .number("1")),
                                                                         .init(key: "sessionId", value: .string("<Text, 32 Zeichen>"))])),
            .init(what: "api/x/y", status: 403, body: .array([.string("a"), .string("…")])),
            .init(what: "e", status: 200, body: .object([])),
            .init(what: "l", status: 200, body: .array([])),
        ])
        let bad = Diagnose.failed(index: 2, error: "-8504: Benutzername oder Passwort falsch.")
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
             "homework": "403: Keine Berechtigung (von der Schule nicht freigegeben)."
            },
            {}
           ],
           "messagesError": "",
           "calls": [
            {
             "what": "rpc:authenticate",
             "status": 200,
             "body": {
              "personId": 1,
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
        // Kennungen des Mocks (Schüler 1234 und 1235) sind Ersatznummern
        let numbers = try NSRegularExpression(pattern: "(?<![0-9])(1234|1235)(?![0-9])")
        XCTAssertNil(numbers.firstMatch(in: report, range: NSRange(report.startIndex..., in: report)), "Kennung im Bericht", file: file, line: line)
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
        XCTAssertEqual(acc.sectionErrors?.first?["classreg"], "-32601: Klassenbucheinträge gibt die Schule für Apps nicht frei.")
        let bad = Diagnose.run(index: 2, server: mock, school: school, user: "max", password: "falsches-passwort-xyz")
        XCTAssertEqual(bad.error, "-8504: Benutzername oder Passwort falsch.")
        XCTAssertNil(bad.children)
        let report = Diagnose.report(accounts: [acc, bad])
        try assertClean(report)
        XCTAssertFalse(report.contains("falsches-passwort-xyz"))
    }

    /** Eine Klasse, die es nicht gibt (KLASSE_UNBEKANNT im Mock): der Bericht nennt sie nicht. */
    func testUnknownClassIsReportedWithoutItsName() throws {
        try mockSetUp()
        let source = try XCTUnwrap(try? String(contentsOf: Self.root.appendingPathComponent("tools/mock_untis.py"), encoding: .utf8))
        let line = try XCTUnwrap(source.split(separator: "\n").first { $0.hasPrefix("KLASSE_UNBEKANNT") }.map(String.init))
        let name = try XCTUnwrap(line.split(separator: "\"").dropFirst().first.map(String.init))
        let s = try Session(mock, school)
        try s.login("max", "geheim")
        defer { s.logout() }
        XCTAssertNoThrow(try s.findClassId("8b"))
        do {
            _ = try s.findClassId(name)
            XCTFail("die Klasse darf es nicht geben")
        } catch let e as UntisError {
            XCTAssertEqual(e.report, "0: Klasse nicht gefunden.")
            XCTAssertTrue(e.message.contains(name), "im Widget steht die Klasse")
            XCTAssertFalse(e.report.contains(name))
        }
    }

    /** Ohne Passwort keine Anmeldung (SI-2): fester Text, keine Aufzeichnung. */
    func testNoPasswordMeansNoLogin() {
        let acc = Diagnose.run(index: 1, server: "https://\(MockDaten.server)", school: "x", user: "u", password: "")
        XCTAssertEqual(acc.error, "0: Kein Passwort im Schlüsselbund")
        XCTAssertTrue(acc.calls.isEmpty)
    }

    func testHttpIsRefusedAndNothingIsRecorded() {
        Untis.allowLocalHttp = false
        let acc = Diagnose.run(index: 1, server: "http://\(MockDaten.server)", school: "x", user: "u", password: "p")
        XCTAssertEqual(acc.error, "0: Nur https:// ist erlaubt – über http:// ginge das Passwort unverschlüsselt durchs Netz. Server-Adresse ohne „http://“ eingeben.")
        XCTAssertTrue(acc.calls.isEmpty)
    }
}
