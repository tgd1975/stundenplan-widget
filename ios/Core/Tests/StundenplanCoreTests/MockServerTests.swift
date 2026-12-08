import XCTest
@testable import StundenplanCore
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

/**
 * Gegen tools/mock_untis.py (entspricht MockServerTest.kt bzw. AgainstMock in linux/test_stundenplan.py).
 * Läuft nur mit STUNDENPLAN_MOCK=http://127.0.0.1:8765.
 */
final class MockServerTests: XCTestCase {
    private let mock = ProcessInfo.processInfo.environment["STUNDENPLAN_MOCK"] ?? ""
    private let school = "gym-musterstadt"

    private func get(_ path: String) throws -> String {
        let (status, text) = try Untis.http("GET", mock + path, [:])
        XCTAssertEqual(status, 200)
        return text
    }

    /** Der Mock hat Weihnachtsferien (23.12.2026–6.1.2027); Stunden nur, wenn im Zeitraum ein Schultag liegt. */
    private func expectLessons(_ today: Day = DateTime.now.day) -> Bool {
        (0...13).map { today.plus($0) }.contains { d in
            d.weekday <= 5 && (d < Day(2026, 12, 23) || d > Day(2027, 1, 6))
        }
    }

    override func setUpWithError() throws {
        try XCTSkipIf(mock.isEmpty, "Mock-Server nicht angegeben (STUNDENPLAN_MOCK)")
        Untis.allowLocalHttp = true   // nur in den Tests: Mock-Server auf diesem Rechner (SI-5)
        _ = try get("/_config?examsRest=200")
    }

    func testStudentAccount() throws {
        let acc = try Untis.fetchAccount(mock, school, "max", "geheim")
        XCTAssertEqual(acc.children.count, 1)
        let cd = acc.children[0]
        XCTAssertEqual(cd.child.id, 1234); XCTAssertEqual(cd.child.name, "Max Muster")
        XCTAssertEqual(cd.errors, [:])
        XCTAssertTrue(cd.lessons.allSatisfy { !$0.periodFrom.isEmpty })
        if expectLessons() {
            XCTAssertFalse(cd.lessons.isEmpty)
            XCTAssertEqual(cd.child.classId, 71); XCTAssertEqual(cd.child.className, "8b")
        }
        XCTAssertEqual(cd.homework.count, 4); XCTAssertEqual(cd.homework.filter { $0.completed }.count, 1)
        XCTAssertEqual(cd.exams.count, 2); XCTAssertEqual(cd.exams[0].subject, "Mathematik")
        XCTAssertEqual(Set(cd.classreg.map { $0.kind }), ["absence", "late", "entry"])
        XCTAssertEqual(Set(acc.messages.map { $0.kind }), ["news", "message"])
        let news = acc.messages.first { $0.kind == "news" }!
        XCTAssertEqual(news.subject, "Schulfrei am Freitag")
        XCTAssertEqual(news.preview, "Wegen der Lehrerkonferenz ist am Freitag schulfrei.")
        XCTAssertEqual(acc.error, ""); XCTAssertEqual(acc.messagesError, ""); XCTAssertGreaterThan(acc.fetchedAt, 0)
        // REST mit Bearer-Token und Tenant-Id, User-Agent gesetzt
        let log = try JSON.parse(try get("/_log")).arrayValue ?? []
        let rest = log.filter { $0.s("path").contains("/api/rest/") && !$0.s("path").hasSuffix("app/data") }
        XCTAssertFalse(rest.isEmpty)
        for x in rest.suffix(4) {
            XCTAssertEqual(x.s("tenant"), "4711"); XCTAssertTrue(x.s("auth").hasPrefix("Bearer "))
            XCTAssertTrue(x.s("cookie").contains("JSESSIONID=")); XCTAssertTrue(x.s("ua").contains("StundenplanWidget"))
        }
    }

    func testParentAccountTwoChildren() throws {
        let acc = try Untis.fetchAccount(mock, school, "eltern", "geheim")
        XCTAssertEqual(acc.children.map { $0.child.name }, ["Max Muster", "Mia Muster"])
        let mia = acc.children[1]
        if expectLessons() {
            XCTAssertEqual(mia.child.classId, 52); XCTAssertEqual(mia.child.className, "5a")
            XCTAssertEqual(mia.homework.count, 2)            // nur Mias Klasse
        }
        XCTAssertEqual(mia.exams.map { $0.subject }, ["Deutsch"])
        XCTAssertEqual(mia.classreg.map { $0.kind }, ["entry"])
        XCTAssertTrue(mia.lessons.allSatisfy { $0.className == "5a" })
        XCTAssertEqual(mia.errors, [:])
    }

    func testExamFallbackToLegacy() throws {
        _ = try get("/_config?examsRest=403")
        defer { _ = try? get("/_config?examsRest=200") }
        let acc = try Untis.fetchAccount(mock, school, "eltern", "geheim")
        XCTAssertEqual(acc.children[1].exams.map { $0.subject }, ["Deutsch"])
        XCTAssertEqual(acc.children[0].exams.count, 2)
        XCTAssertNil(acc.children[0].errors["exams"])
        XCTAssertEqual(acc.children[0].exams.min { $0.date < $1.date }?.subject, "Mathematik")
    }

    func testClassregMethodMissing() throws {
        _ = try get("/_config?classreg=0")
        defer { _ = try? get("/_config?classreg=1") }
        let acc = try Untis.fetchAccount(mock, school, "eltern", "geheim")
        let max = acc.children[0]
        XCTAssertEqual(max.errors["classreg"], Rules.classregNotOffered)
        XCTAssertTrue(max.classreg.contains { $0.kind == "absence" })   // Abwesenheiten kommen trotzdem
        XCTAssertNil(max.errors["absences"])
    }

    func testBadLoginAndSchool() {
        XCTAssertThrowsError(try Untis.fetchAccount(mock, school, "eltern", "falsch")) { XCTAssertEqual(($0 as? UntisError)?.code, -8504) }
        XCTAssertThrowsError(try Untis.fetchAccount(mock, "nix", "eltern", "geheim")) { XCTAssertEqual(($0 as? UntisError)?.code, -8500) }
        XCTAssertThrowsError(try Untis.fetchAccount("http://127.0.0.1:1", school, "max", "geheim")) { XCTAssertEqual(($0 as? UntisError)?.code, 0) }
    }

    func testSchoolSearch() throws {
        XCTAssertEqual(try Untis.searchSchools("muster", extraUrls: ["\(mock)/schoolquery2"]).first?.loginName, "gym-musterstadt")
        XCTAssertThrowsError(try Untis.searchSchools("ab", extraUrls: ["\(mock)/schoolquery2"])) { XCTAssertEqual(($0 as? UntisError)?.code, -6003) }
    }

    /** Alle acht Widget-Arten mit echten (Mock-)Daten, entspricht test_cli_render_all_widgets. */
    func testRenderAllWidgets() throws {
        let acc = try Untis.fetchAccount(mock, school, "eltern", "geheim")
        let data = try JSONDecoder().decode(AccountData.self, from: try JSONEncoder().encode(acc))   // über den Zwischenspeicher
        XCTAssertEqual(data, acc)
        let accounts = [AccountView(id: "a1", user: "eltern", data: data)]
        let now = DateTime.now
        for kind in WidgetKind.allCases {
            for kid in ["alle", "mia", "1234", "a1:1235"] {
                let s = Present.screen(kind, accounts, [:], Display(), WidgetSpec(kid: kid), now)
                XCTAssertFalse(s.title.isEmpty, "\(kind)/\(kid)")
                XCTAssertTrue(!s.rows.isEmpty || !s.empty.isEmpty, "\(kind)/\(kid)")
                XCTAssertFalse(s.empty.contains("nicht gefunden"), "\(kind)/\(kid)")
                XCTAssertEqual(s.error, "", "\(kind)/\(kid)")
            }
        }
        XCTAssertEqual(Present.screen(.homework, accounts, [:], Display(), WidgetSpec(kid: "mia"), now).kidName, "Mia Muster")
        let ov = Present.screen(.overview, accounts, [:], Display(), WidgetSpec(), now)
        XCTAssertTrue(ov.rows.contains { $0.title.contains("Elternabend") }); XCTAssertTrue(ov.rows.contains { $0.title.contains("Schulfrei") })
        XCTAssertEqual(ov.kidName, "Max, Mia")
        let kids = Present.selectKids(Present.allKids(accounts, [:]), "alle")
        XCTAssertEqual(kids.map { $0.firstName }, ["Max", "Mia"])
        XCTAssertEqual(Present.selectKids(Present.allKids(accounts, [:]), "Muster").count, 2)
        let combined = Present.screen(.combined, accounts, [:], Display(), WidgetSpec(index: 1, section: "homework", layout: WidgetSpec.tabsLayout), now)
        XCTAssertEqual(combined.kidName, "Mia Muster"); XCTAssertEqual(combined.kidPos, "2/2"); XCTAssertEqual(combined.section, "homework")
    }
}
