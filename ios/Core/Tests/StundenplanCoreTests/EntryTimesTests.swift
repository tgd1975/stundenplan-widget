import XCTest
@testable import StundenplanCore

final class EntryTimesTests: XCTestCase {
    private let now = DateTime(2026, 12, 7, 7, 30).date()

    private var lessons: [Lesson] { Demo.accounts(DateTime(2026, 12, 7, 7, 30)).flatMap { $0.data.children.flatMap { $0.lessons } } }

    func testStartsNowAndIncreases() {
        let times = EntryTimes.times(lessons: lessons, theme: ThemeSettings(), from: now)
        XCTAssertEqual(times.first, now)
        XCTAssertGreaterThan(times.count, 3)
        XCTAssertLessThanOrEqual(times.count, 48)
        for (a, b) in zip(times, times.dropFirst()) { XCTAssertLessThan(a, b) }
        XCTAssertLessThanOrEqual(times.last!, now.addingTimeInterval(26 * 3600))
    }

    func testLimitAndHorizon() {
        XCTAssertEqual(EntryTimes.times(lessons: lessons, theme: ThemeSettings(), from: now, limit: 3).count, 3)
        XCTAssertEqual(EntryTimes.times(lessons: lessons, theme: ThemeSettings(), from: now, hours: 0).count, 1)
    }
}
