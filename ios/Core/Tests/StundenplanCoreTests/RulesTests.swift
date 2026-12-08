import XCTest
@testable import StundenplanCore

/** Repo-Wurzel (für die gemeinsamen Fixtures in android/app/src/test/resources und assets/decor). */
let repoRoot = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
    .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()

func fixture(_ name: String) -> JSON {
    let url = repoRoot.appendingPathComponent("android/app/src/test/resources/\(name)")
    return try! JSON.parse(String(contentsOf: url, encoding: .utf8))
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
                       + "✓ 1 Mitteilung/Nachricht\n\n⚠ Dies ist ein Fehler")
        XCTAssertEqual(Rules.connectionReport(AccountData(messagesError: "Keine Berechtigung.")),
                       "Verbindung OK.\n\nMitteilungen nicht verfügbar – Keine Berechtigung.")
    }

    /** Gesperrte Bereiche stehen in der Reihenfolge der Reiter (nicht alphabetisch); Unbekanntes danach. */
    func testLockedSectionsFollowTheTabs() {
        var kid = ChildData(child: Child(id: 1, name: "Max Muster", classId: 71, className: "8b"))
        kid.errors = ["absences": "A.", "zeug": "Z.", "homework": "H."]
        XCTAssertTrue(Rules.connectionReport(AccountData(children: [kid])).contains("\n   nicht verfügbar – Hausübungen: H.; Abwesenheiten: A.; zeug: Z.\n"))
    }

    private func at(_ y: Int, _ m: Int, _ d: Int, _ h: Int, _ min: Int) -> DayView? {
        Rules.pickDay(fixtureLessons, DateTime(y, m, d, h, min))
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

    func testMorningShowsToday() {
        let v = at(2026, 11, 30, 7, 0)!
        XCTAssertTrue(v.isToday); XCTAssertEqual(v.title, "Heute"); XCTAssertEqual(v.lessons.count, 5)
    }

    func testSwitchesAfterLastLesson() {
        XCTAssertTrue(at(2026, 11, 30, 15, 29)!.isToday)
        let v = at(2026, 11, 30, 15, 30)!
        XCTAssertEqual(v.title, "Morgen"); XCTAssertEqual(v.date, Day(2026, 12, 1))
        XCTAssertEqual(v.dateText, "Di, 01.12.")
    }

    func testCancelledLastLessonDoesNotCount() {
        XCTAssertTrue(at(2026, 12, 3, 11, 19)!.isToday)
        XCTAssertEqual(at(2026, 12, 3, 11, 20)!.title, "Morgen")
    }

    func testFridayAfternoonShowsMonday() {
        let v = at(2026, 12, 4, 12, 25)!
        XCTAssertEqual(v.title, "Montag"); XCTAssertEqual(v.date, Day(2026, 12, 7))
        XCTAssertEqual(at(2026, 12, 5, 9, 0)!.title, "Montag")
    }

    func testNothingAfterRange() { XCTAssertNil(at(2026, 12, 13, 9, 0)) }

    func testMergesDoubleLessonsAndMarksChanges() {
        let mo = at(2026, 11, 30, 7, 0)!.lessons
        XCTAssertEqual(mo[0].periodFrom, "1"); XCTAssertEqual(mo[0].periodTo, "2")
        XCTAssertEqual(mo[0].start, 800); XCTAssertEqual(mo[0].end, 930)
        XCTAssertEqual(mo[0].classId, 71); XCTAssertEqual(mo[0].className, "8b")
        XCTAssertTrue(mo[1].cancelled); XCTAssertTrue(mo[1].info.contains("Fortbildung"))
        XCTAssertTrue(mo[2].roomChanged); XCTAssertEqual(mo[2].roomOrg, "101")
        let di = at(2026, 12, 1, 7, 0)!.lessons
        // Physik 2.+3. Stunde über die große Pause zusammengefasst
        XCTAssertEqual(di[1].subjectLong, "Physik"); XCTAssertEqual(di[1].start, 845); XCTAssertEqual(di[1].end, 1035)
        XCTAssertTrue(di[1].teacherChanged); XCTAssertEqual(di[1].teacherOrg, "WEB")
        // Mittagspause (50 min) trennt dagegen
        XCTAssertEqual(Rules.merge([Lesson(date: 20261130, start: 1225, end: 1310, subject: "M"),
                                    Lesson(date: 20261130, start: 1400, end: 1445, subject: "M")]).count, 2)
    }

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

    func testDatesAndTimes() {
        for v: JSON in [20261207, "20261207", "2026-12-07", "2026-12-07T08:00", "2026-12-07T08:00:00+01:00"] {
            XCTAssertEqual(Parse.date(v), 20261207, "\(v)")
        }
        XCTAssertEqual(Parse.date(nil), 0); XCTAssertEqual(Parse.date(.null), 0); XCTAssertEqual(Parse.date(12), 0)
        for (v, want) in [(JSON.int(745), 745), ("0745", 745), ("07:45", 745), ("2026-12-07T07:45", 745)] {
            XCTAssertEqual(Parse.time(v), want)
        }
        XCTAssertEqual(Parse.time("abc"), 0)
    }

    func testHtml() {
        XCTAssertEqual(Parse.stripHtml("<p>Wegen der <b>Lehrerkonferenz</b> ist frei.</p>"), "Wegen der Lehrerkonferenz ist frei.")
        XCTAssertEqual(Parse.stripHtml("a &amp; b<br/>&Auml;pfel &ndash;   x"), "a & b\nÄpfel – x")
        XCTAssertEqual(Parse.stripHtml("&unknown; &lt;b&gt;"), "&unknown; <b>")
        XCTAssertEqual(Parse.stripHtml("&#228;&#xE4;"), "ää")
    }

    func testParseNullsLikePython() throws {
        let h = Parse.homework(try JSON.parse(#"{"id":3,"dueDate":"2026-12-08","homework":null,"text":"Lesen","remark":null,"subject":{"name":null,"longName":"Deutsch"}}"#))!
        XCTAssertEqual(h.text, "Lesen"); XCTAssertEqual(h.remark, ""); XCTAssertEqual(h.subject, "Deutsch"); XCTAssertEqual(h.dueDate, 20261208)
        XCTAssertNil(Parse.homework(try JSON.parse(#"{"id":4,"dueDate":null}"#)))
        let a = Parse.absence(try JSON.parse(#"{"startDate":20261201,"reason":"Verspätung","isExcused":false,"excuseStatus":null}"#))!
        XCTAssertEqual(a.kind, "late"); XCTAssertEqual(a.status, "offen"); XCTAssertEqual(a.excused, false)
        let b = Parse.absence(try JSON.parse(#"{"startDate":20261201,"reason":"","isExcused":null}"#))!
        XCTAssertEqual(b.kind, "absence"); XCTAssertEqual(b.title, "Abwesenheit"); XCTAssertEqual(b.status, ""); XCTAssertNil(b.excused)
        let e = Parse.examRest(try JSON.parse(#"""
            {"examId":7,"examStart":"2026-12-09T08:00","examEnd":"2026-12-09T09:30",
             "subject":{"longName":"Mathematik"},"examType":{"displayName":"Schularbeit"},"rooms":[{"shortName":"101"},{"displayName":"PH2"}],
             "teachers":[{"displayName":"Müller"}],"examText":"<b>Brüche</b>"}
            """#))
        XCTAssertEqual(e, Exam(id: 7, date: 20261209, start: 800, end: 930, subject: "Mathematik", kind: "Schularbeit", name: "",
                               text: "Brüche", rooms: "101, PH2", teachers: "Müller"))
        let l = Parse.examLegacy(try JSON.parse(#"{"id":8,"examDate":20261210,"startTime":950,"endTime":1035,"subject":"Deutsch","examType":"Test","rooms":["012"],"teachers":["SCH","HOF"]}"#))
        XCTAssertEqual(l, Exam(id: 8, date: 20261210, start: 950, end: 1035, subject: "Deutsch", kind: "Test", name: "", text: "",
                               rooms: "012", teachers: "SCH, HOF"))
    }

    func testLessonWithoutSubjectUsesText() throws {
        let l = Parse.lesson(try JSON.parse(#"{"date":20261207,"startTime":800,"endTime":845,"lstext":"Wandertag","su":[],"code":null}"#))!
        XCTAssertEqual(l.subject, "Wandertag"); XCTAssertEqual(l.info, ""); XCTAssertEqual(l.code, "")
        XCTAssertNil(Parse.lesson(try JSON.parse(#"{"date":0}"#)))
    }

    func testDayLabels() {
        let today = Day(2026, 12, 7)
        XCTAssertEqual(Rules.dayLabel(20261207, today), "heute"); XCTAssertEqual(Rules.dayLabel(20261208, today), "morgen")
        XCTAssertEqual(Rules.dayLabel(20261206, today), "gestern"); XCTAssertEqual(Rules.dayLabel(20261209, today), "Mi 09.12.")
        XCTAssertEqual(Rules.dayLabel(0, today), "")
        XCTAssertEqual(Rules.cut("abcdef", 4), "abc…"); XCTAssertEqual(Rules.cut("ab", 4), "ab")
    }

    // ------------------------------------------------------------------ Listen und Übersicht

    func testListViewsOrder() {
        let today = Day(2026, 12, 7)
        let hw = [Homework(id: 1, subject: "M", dueDate: 20261210), Homework(id: 2, subject: "D", dueDate: 20261208, completed: true),
                  Homework(id: 3, subject: "E", dueDate: 20261208), Homework(id: 4, subject: "BIO", dueDate: 20261201)]
        XCTAssertEqual(Rules.homeworkView(hw, today).map { $0.id }, [3, 1, 2])
        let ex = [Exam(id: 1, date: 20261210, start: 950), Exam(id: 2, date: 20261210, start: 800), Exam(id: 3, date: 20261204)]
        XCTAssertEqual(Rules.examsView(ex, today).map { $0.id }, [2, 1])
        let cr = [ClassregItem(kind: "entry", date: 20261201), ClassregItem(kind: "absence", date: 20261204, start: 800),
                  ClassregItem(kind: "late", date: 20261204, start: 1000), ClassregItem(kind: "entry", date: 20261001)]
        XCTAssertEqual(Rules.classregView(cr, today).map { $0.date }, [20261201])
        XCTAssertEqual(Rules.classregView(cr, today, entries: false).map { $0.start }, [1000, 800])
    }

    func testMessagesView() {
        let today = Day(2026, 12, 7)
        let msgs = [Message(id: 2, kind: "message", date: 20261201, time: 800, subject: "gelesen"),
                    Message(id: 3, kind: "message", date: 20261201, time: 1000, subject: "später"),
                    Message(id: 1, kind: "news", date: 20260101, subject: "Nachricht"),
                    Message(id: 4, kind: "message", date: 20261001, subject: "alt, gelesen"),
                    Message(id: 5, kind: "message", date: 20260901, subject: "alt, ungelesen", unread: true),
                    Message(id: 3, kind: "message", date: 20261201, time: 1000, subject: "doppelt")]
        XCTAssertEqual(Rules.messagesView(msgs, today).map { $0.subject }, ["Nachricht", "später", "gelesen", "alt, ungelesen"])
    }

    func testOverviewOrder() {
        let cd = ChildData(child: Child(id: 1, name: "Max Muster"),
            lessons: [Lesson(date: 20261207, start: 800, end: 845, subject: "M", subjectLong: "Mathe", code: "cancelled", periodFrom: "1", periodTo: "1"),
                      Lesson(date: 20261207, start: 845, end: 930, subject: "D", subjectLong: "Deutsch")],
            homework: [Homework(id: 1, subject: "Englisch", dueDate: 20261208, text: "Vokabeln"),
                       Homework(id: 2, subject: "Bio", dueDate: 20261208, completed: true)],
            exams: [Exam(id: 1, date: 20261209, start: 800, end: 930, subject: "Mathe", kind: "Schularbeit")],
            classreg: [ClassregItem(kind: "entry", date: 20261204, title: "Hausübung vergessen", subject: "Deutsch")])
        let msgs = [Message(id: 1, kind: "message", date: 20261206, subject: "Elternabend", unread: true),
                    Message(id: 2, kind: "message", date: 20261201, subject: "alt", unread: false)]
        let items = Rules.overview([cd], msgs, DateTime(2026, 12, 7, 7, 0))
        XCTAssertEqual(items.map { $0.kind }, ["message", "cancel", "homework", "exam", "entry"])
        XCTAssertEqual(items.last?.title, "Klassenbucheintrag")
        XCTAssertTrue(items[1].title.contains("1. Std"))
        XCTAssertEqual(items[1].child, "")
        // nach Stundenende ist der Entfall heute vorbei
        XCTAssertFalse(Rules.overview([cd], msgs, DateTime(2026, 12, 7, 8, 45)).contains { $0.kind == "cancel" })
    }

    func testOverviewWithSeveralChildrenNamesThem() {
        let a = ChildData(child: Child(id: 1, name: "Max Muster"), homework: [Homework(id: 1, subject: "Englisch", dueDate: 20261208, text: "Vokabeln")])
        let b = ChildData(child: Child(id: 2, name: "Mia Muster"), exams: [Exam(id: 1, date: 20261208, start: 800, end: 0, subject: "Deutsch", kind: "")])
        let items = Rules.overview([a, b], [Message(id: 5, kind: "news", date: 0, subject: "Schulfrei", preview: "x")], DateTime(2026, 12, 7, 7, 0))
        XCTAssertEqual(items.map { $0.kind }, ["news", "exam", "homework"])
        XCTAssertEqual(items.map { $0.child }, ["", "Mia", "Max"])
        XCTAssertEqual(items[1].title, "Test Deutsch"); XCTAssertEqual(items[1].detail, "morgen, 08:00")
    }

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

    /** Sammelwidget als Liste – dasselbe Beispiel wie list_cut in linux/test_stundenplan.py. */
    func testListCutRule() {
        XCTAssertTrue(Rules.listCut("timetable", 8) == (8, 0))
        XCTAssertTrue(Rules.listCut("homework", 5) == (3, 2))
        XCTAssertTrue(Rules.listCut("exams", 3) == (3, 0))
        XCTAssertTrue(Rules.listCut("classreg", 2) == (2, 0))
        XCTAssertTrue(Rules.listCut("messages", 4) == (3, 1))
        XCTAssertTrue(Rules.listCut("absences", 0) == (0, 0))
        XCTAssertEqual(Rules.moreText(2), "+ 2 weitere")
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
