import XCTest
@testable import StundenplanCore

/** Repo-Wurzel (für assets/decor und die Quelltexte, die einzelne Tests lesen). */
let repoRoot = Gemeinsam.root

/** Rohantwort aus gemeinsam/faelle/webuntis/ (gemeinsam mit allen Plattformen). */
func fixture(_ name: String) -> JSON {
    try! JSON.parse(Gemeinsam.text("faelle/webuntis/\(name)"))
}

/** Stundenplan aus den Fixtures (wie RulesTest.lessons auf Android). */
let fixtureLessons: [Lesson] = {
    let raw = fixture("timetable.json").arr("result").values.compactMap { Parse.lesson($0) }
    var grid: [TimeUnit] = []
    for d in fixture("timegrid.json").arr("result").objects {
        for u in d.arr("timeUnits").objects {
            grid.append(TimeUnit(day: d.i("day"), name: u.s("name"), start: u.i("startTime"), end: u.i("endTime")))
        }
    }
    return Rules.applyTimegrid(raw, grid)
}()

/** Entspricht DayLogic und Parsing in linux/test_stundenplan.py (gleiche Fixtures) bzw. RulesTest.kt. */
final class RulesTests: XCTestCase {
    /** Verbindungstest: bei genau 1 die Einzahl, sonst die Mehrzahl (wie child_summary in linux/untis.py). */
    func testConnectionSummarySingular() {
        func kid(_ l: Int, _ h: Int, _ e: Int, _ entries: Int, _ abs: Int) -> ChildData {
            ChildData(child: Child(id: 1235, name: "Mia Muster", classId: 52, className: "5a"),
                      lessons: (0..<l).map { _ in Lesson(date: 20261207, start: 800, end: 845) },
                      homework: (0..<h).map { Homework(id: Int64($0), subject: "D", dueDate: 20261208) },
                      exams: (0..<e).map { Exam(id: Int64($0), date: 20261208) },
                      classreg: (0..<entries).map { _ in ClassregItem(kind: "entry", date: 20261207) }
                          + (0..<abs).map { _ in ClassregItem(kind: "absence", date: 20261207) })
        }
        XCTAssertEqual(Rules.childSummary(kid(1, 1, 1, 1, 1)), "Mia Muster (5a): 1 Stunde, 1 Hausübung, 1 Test, 1 Klassenbucheintrag, 1 Abwesenheit")
        XCTAssertEqual(Rules.childSummary(kid(0, 2, 3, 0, 2)), "Mia Muster (5a): 0 Stunden, 2 Hausübungen, 3 Tests, 0 Klassenbucheinträge, 2 Abwesenheiten")
        // ohne Klasse steht „Klasse ?“ (wie test_klasse_unbekannt unter Linux)
        XCTAssertTrue(Rules.childSummary(ChildData(child: Child(id: 1, name: "Max Muster"))).hasPrefix("Max Muster (Klasse ?): 0 Stunden"))
        XCTAssertEqual([0, 1, 2].map { Rules.messagesSummary($0) }, ["0 Mitteilungen/Nachrichten", "1 Mitteilung/Nachricht", "2 Mitteilungen/Nachrichten"])
    }

    /** Ganzer Text des Verbindungstests, Zeichen für Zeichen wie linux/test_stundenplan.py test_fenstertext_wie_auf_den_anderen_plattformen. */
    func testConnectionReportLooksLikeOnTheOtherPlatforms() {
        var kid = ChildData(child: Child(id: 1235, name: "Mia Muster", classId: 52, className: "5a"),
                            lessons: [Lesson(date: 20261207, start: 800, end: 845), Lesson(date: 20261207, start: 845, end: 930)],
                            homework: [Homework(id: 1, subject: "D", dueDate: 20261208)],
                            classreg: [ClassregItem(kind: "entry", date: 20261207)])
        kid.errors["absences"] = "Keine Berechtigung (von der Schule nicht freigegeben)."
        let data = AccountData(children: [kid], messages: [Message(id: 1, kind: "message", date: 20261207)], error: "Dies ist ein Fehler")
        XCTAssertEqual(Rules.connectionReport(data),
                       "Verbindung OK.\n\n"
                       + "✓ Mia Muster (5a): 2 Stunden, 1 Hausübung, 0 Tests, 1 Klassenbucheintrag, 0 Abwesenheiten\n"
                       + "   nicht verfügbar – Abwesenheiten: Keine Berechtigung (von der Schule nicht freigegeben).\n\n"
                       + "✓ 1 Mitteilung/Nachricht\n\nWebUntis-Version: unbekannt\n\n⚠ Dies ist ein Fehler")
        XCTAssertEqual(Rules.connectionReport(AccountData(messagesError: "Keine Berechtigung.", serverVersion: "2027.5.4")),
                       "Verbindung OK.\n\nMitteilungen nicht verfügbar – Keine Berechtigung.\n\nWebUntis-Version: 2027.5.4")
    }

    /** Gesperrte Bereiche stehen in der Reihenfolge der Bereiche (nicht alphabetisch); Unbekanntes danach. */
    func testLockedSectionsFollowTheSectionOrder() {
        var kid = ChildData(child: Child(id: 1, name: "Max Muster", classId: 71, className: "8b"))
        kid.errors = ["absences": "A.", "zeug": "Z.", "homework": "H."]
        XCTAssertTrue(Rules.connectionReport(AccountData(children: [kid])).contains("\n   nicht verfügbar – Hausübungen: H.; Abwesenheiten: A.; zeug: Z.\n"))
    }

    // ------------------------------------------------------------------ Datum

    func testDayArithmetic() {
        XCTAssertEqual(Day(1970, 1, 1).epochDay, 0)
        XCTAssertEqual(Day(epochDay: Day(2026, 12, 7).epochDay), Day(2026, 12, 7))
        XCTAssertEqual(Day(2026, 12, 7).weekday, 1)            // Montag
        XCTAssertEqual(Day(2026, 12, 6).weekday, 7)            // Sonntag
        XCTAssertEqual(Day(2026, 12, 31).plus(1), Day(2027, 1, 1))
        XCTAssertEqual(Day(2028, 3, 1).minus(1), Day(2028, 2, 29))
        XCTAssertEqual(Day(1, 1, 1).epochDay, -719162)
        XCTAssertEqual(Day(2026, 11, 30).days(to: Day(2026, 12, 7)), 7)
    }

    // ------------------------------------------------------------------ Tageslogik

    func testNextChangeIsNextBoundary() {
        XCTAssertEqual(Rules.nextChange(fixtureLessons, DateTime(2026, 11, 30, 9, 0)), DateTime(2026, 11, 30, 9, 30))
        XCTAssertEqual(Rules.nextChange(fixtureLessons, DateTime(2026, 11, 30, 16, 0)), DateTime(2026, 12, 1, 0, 0))
    }

    func testMostCommonClass() {
        XCTAssertTrue(Rules.mostCommonClass(fixtureLessons) == (71, "8b"))
        XCTAssertTrue(Rules.mostCommonClass([]) == (0, ""))
    }

    // ------------------------------------------------------------------ JSON und Parser

    func testJSONReader() throws {
        let j = try JSON.parse(#"{"a":[1,2.5,"xä😀",true,null],"b":{"c":12345678901234}}"#)
        XCTAssertEqual(j.arr("a")?.count, 5)
        XCTAssertEqual(j["a"]?.arrayValue?[2], .string("xä😀"))
        XCTAssertEqual(j.obj("b")?.l("c"), 12345678901234)
        XCTAssertEqual(try JSON.parse("\"tok\""), .string("tok"))
        XCTAssertThrowsError(try JSON.parse("<html>"))
        XCTAssertEqual(try JSON.parse(j.serialized), j)
        XCTAssertEqual(asStr(.double(3.0)), "3")
        XCTAssertEqual(asLong(.string(" 42 ")), 42)
        XCTAssertFalse(truthy(.string(""))); XCTAssertFalse(truthy(.array([]))); XCTAssertTrue(truthy(.int(1)))
    }

    func testCut() {
        XCTAssertEqual(Rules.cut("abcdef", 4), "abc…"); XCTAssertEqual(Rules.cut("ab", 4), "ab")
    }

    // ------------------------------------------------------------------ Listen und Übersicht

    func testCacheRoundTrip() throws {
        let acc = AccountData(
            children: [ChildData(child: Child(id: 1234, name: "Max Muster", classId: 71, className: "8b"), lessons: Array(fixtureLessons.prefix(3)),
                                 homework: [Homework(id: 1, subject: "M", dueDate: 20261208, date: 20261201, text: "Text", remark: "Bem.", completed: true)],
                                 exams: [Exam(id: 2, date: 20261209, start: 800, end: 930, subject: "Mathe", kind: "SA", name: "SA Mathe", text: "Brüche", rooms: "101", teachers: "MUE")],
                                 classreg: [ClassregItem(kind: "absence", date: 20261201, start: 800, end: 845, endDate: 20261201, title: "Krankheit", status: "offen", excused: false),
                                            ClassregItem(kind: "entry", date: 20261202, title: "Mitarbeit")],
                                 errors: ["homework": "Keine Berechtigung"])],
            messages: [Message(id: 31, kind: "message", date: 20261205, time: 1015, subject: "Elternabend", sender: "Schmidt", preview: "Liebe Eltern", unread: true)],
            messagesError: "", fetchedAt: 1_765_000_000_000, error: "Fehler", errorCode: -8504)
        let data = try JSONEncoder().encode(acc)
        XCTAssertEqual(try JSONDecoder().decode(AccountData.self, from: data), acc)
        XCTAssertTrue(acc.credentialsRejected)
    }

    /** SI-5: http:// wird abgelehnt. */
    func testHttpIsRejected() throws {
        let before = Untis.allowLocalHttp
        defer { Untis.allowLocalHttp = before }
        for local in [false, true] {   // auch mit Mock-Schalter nur der eigene Rechner
            Untis.allowLocalHttp = local
            for server in ["http://\(MockDaten.server)", "HTTP://\(MockDaten.server)", "ftp://\(MockDaten.server)",
                           "http://127.0.0.1@\(MockDaten.server)", "http://10.0.2.2:8765"] {
                XCTAssertThrowsError(try Session(server, "gym-musterstadt"), server) {
                    XCTAssertTrue((($0 as? UntisError)?.message ?? "").contains("https://"), server)
                }
                XCTAssertThrowsError(try Untis.http("POST", server + "/x", [:]), server)
                XCTAssertEqual(Untis.webUrl(server, "gym-musterstadt"), "", server)
            }
        }
        Untis.allowLocalHttp = false
        XCTAssertThrowsError(try Session("http://127.0.0.1:8765", "gym-musterstadt"))
        XCTAssertEqual(try Session(MockDaten.server, "gym-musterstadt").base, "https://\(MockDaten.server)")
    }

    /** SI-5 (RFB-15): Die Ausnahme für den Mock-Server steht nur in Debug-Builds, nie im ausgelieferten Programm. */
    func testMockSwitchExistsOnlyInDebugBuilds() throws {
        let source = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/StundenplanCore/Untis.swift")
        let lines = try String(contentsOf: source, encoding: .utf8).components(separatedBy: "\n")
        var inDebug = false
        var found = 0
        for line in lines {
            let t = line.trimmingCharacters(in: .whitespaces)
            if t == "#if DEBUG" { inDebug = true } else if t == "#else" || t == "#endif" { inDebug = false }
            // Kommentare dürfen den Namen nennen, Code nicht
            if t.contains("allowLocalHttp") && !t.hasPrefix("*") && !t.hasPrefix("//") && !t.hasPrefix("/*") {
                found += 1
                XCTAssertTrue(inDebug, "allowLocalHttp außerhalb von #if DEBUG: \(t)")
            }
        }
        XCTAssertGreaterThan(found, 0)
    }

    /** SI-6: Der iPhone-Speicher hat keinen Ausweichordner (temporärer Ordner) und kein `try!` beim Anlegen. */
    func testPhoneStoreHasNoFallbackFolder() throws {
        let shared = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Shared")
        let names = try FileManager.default.contentsOfDirectory(atPath: shared.path).filter { $0.hasSuffix(".swift") }
        XCTAssertTrue(names.contains("Phone.swift"))
        for name in names {
            let lines = try String(contentsOf: shared.appendingPathComponent(name), encoding: .utf8).components(separatedBy: "\n")
            for line in lines {
                let t = line.trimmingCharacters(in: .whitespaces)
                if t.hasPrefix("*") || t.hasPrefix("//") || t.hasPrefix("/*") { continue }
                XCTAssertFalse(t.contains("temporaryDirectory"), "\(name): Ausweichordner: \(t)")
                XCTAssertFalse(t.contains("try! makeStore") || t.contains("try! ConfigStore"), "\(name): \(t)")
            }
        }
    }

    /** SI-2: ohne Passwort wird nicht angemeldet. */
    func testNoLoginWithoutPassword() throws {
        XCTAssertThrowsError(try Session(MockDaten.server, "gym-musterstadt").login("max", "")) {
            XCTAssertTrue((($0 as? UntisError)?.message ?? "").contains("Kein Passwort"))
        }
    }

    func testUrlParsing() {
        XCTAssertEqual(Untis.normalizeServer("https://\(MockDaten.server)/WebUntis/?school=x#/basic/login"), "https://\(MockDaten.server)")
        XCTAssertEqual(Untis.normalizeServer(MockDaten.server), "https://\(MockDaten.server)")
        XCTAssertEqual(Untis.normalizeServer("http://127.0.0.1:8765/"), "http://127.0.0.1:8765")
        XCTAssertEqual(Untis.normalizeServer("  "), "")
        let coded = MockDaten.schuleBindestrich.replacingOccurrences(of: " ", with: "+").replacingOccurrences(of: "-", with: "%2D")   // wie ein Browser Leerzeichen und Strich schreibt
        XCTAssertEqual(Untis.schoolFromUrl("https://\(MockDaten.server)/WebUntis/?school=\(coded)#/basic/login"), MockDaten.schuleBindestrich)
        XCTAssertEqual(Untis.schoolFromUrl(MockDaten.server), "")
        XCTAssertEqual(Untis.webUrl(MockDaten.server2, MockDaten.schuleLeerzeichen),
                       "https://\(MockDaten.server2)/WebUntis/?school=\(MockDaten.schuleLeerzeichen.replacingOccurrences(of: " ", with: "%20"))")
        XCTAssertEqual(Untis.formEncode("_Z3ltLW11c3Rlcg=="), "_Z3ltLW11c3Rlcg%3D%3D")
    }

}

final class SaveAfterSecretTests: XCTestCase {
    private struct Entry: Identifiable, Equatable { let id: String; var user: String }
    private struct Refused: Error {}

    /** SI-2: Lehnt der Schlüsselspeicher das Passwort ab, wird kein Zugang angelegt oder geändert. */
    func testNothingChangesWhenSecretStoreRefuses() {
        var list = [Entry(id: "a1", user: "alt")]
        for entry in [Entry(id: "a1", user: "neu"), Entry(id: "b2", user: "neu")] {
            XCTAssertThrowsError(try list.put(entry) { throw Refused() })
        }
        XCTAssertEqual(list, [Entry(id: "a1", user: "alt")])
    }

    func testReplacesOrAppendsAfterStoring() {
        var list = [Entry(id: "a1", user: "alt")]
        var stored = 0
        list.put(Entry(id: "a1", user: "neu")) { stored += 1 }
        list.put(Entry(id: "b2", user: "zwei")) { stored += 1 }
        XCTAssertEqual(list, [Entry(id: "a1", user: "neu"), Entry(id: "b2", user: "zwei")])
        XCTAssertEqual(stored, 2)
    }
}
