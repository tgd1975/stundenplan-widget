import XCTest
@testable import StundenplanCore

final class EntryTimesTests: XCTestCase {
    private let now = DateTime(2026, 12, 7, 7, 30).date()

    private var lessons: [Lesson] { Demo.accounts(DateTime(2026, 12, 7, 7, 30)).flatMap { $0.data.children.flatMap { $0.lessons } } }

    func testStartsNowAndIncreases() {
        let times = EntryTimes.times(lessons: lessons, from: now)
        XCTAssertEqual(times.first, now)
        XCTAssertGreaterThan(times.count, 3)
        XCTAssertLessThanOrEqual(times.count, 48)
        for (a, b) in zip(times, times.dropFirst()) { XCTAssertLessThan(a, b) }
        XCTAssertLessThanOrEqual(times.last!, now.addingTimeInterval(26 * 3600))
    }

    func testLimitAndHorizon() {
        XCTAssertEqual(EntryTimes.times(lessons: lessons, from: now, limit: 3).count, 3)
        XCTAssertEqual(EntryTimes.times(lessons: lessons, from: now, hours: 0).count, 1)
    }

    /** „Nächste Stunde“: ein Eintrag je Wechsel der Anzeige, über die Stunden aller Kinder, bis Mitternacht und darüber hinaus bis zum Horizont. */
    func testNextLessonTimes() {
        let kids = Demo.accounts(DateTime(2026, 12, 7, 7, 30)).flatMap { $0.data.children.map { $0.lessons } }
        let times = EntryTimes.nextLessonTimes(kids: kids, from: now)
        XCTAssertEqual(times.first, now)
        for (a, b) in zip(times, times.dropFirst()) { XCTAssertLessThan(a, b) }
        // erste Stunde des ersten Kindes (08:00) und Mitternacht sind dabei
        XCTAssertTrue(times.contains(DateTime(2026, 12, 7, 8, 0).date()))
        XCTAssertTrue(times.contains(DateTime(2026, 12, 8, 0, 0).date()))
        // jeder Eintrag ändert, was das Widget zeigt (kein Eintrag ohne Wechsel in der Mitte einer Doppelstunde)
        for kid in kids {
            let views = times.map { NextLesson.view(kid, DateTime(date: $0)) }
            XCTAssertGreaterThan(Set(views.map { "\($0.state)|\($0.head)|\($0.rows.map { $0.key + $0.subject + $0.when })" }).count, 1)
        }
        XCTAssertEqual(EntryTimes.nextLessonTimes(kids: [], from: now, hours: 1).count, 1)
        XCTAssertEqual(EntryTimes.nextLessonTimes(kids: [], from: now).count, 2)   // nur Mitternacht
    }
}
