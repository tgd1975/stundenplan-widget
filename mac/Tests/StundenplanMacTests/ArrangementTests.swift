import XCTest
@testable import StundenplanMac

/**
 * Anordnung und Kürzen ohne AppKit. Die erwarteten Abstände stammen aus `arrange()` in linux/stundenplan.py
 * (dieselben Größen durchgerechnet, Rand 24 statt 40/70 umgerechnet).
 */
final class ArrangementTests: XCTestCase {
    private let area = CGRect(x: 0, y: 0, width: 1440, height: 875)
    private let sizes = [CGSize(width: 300, height: 200), CGSize(width: 300, height: 100), CGSize(width: 340, height: 300),
                         CGSize(width: 300, height: 150), CGSize(width: 300, height: 400)]

    /** Abstand der linken oberen Ecke vom Rand der Seite „rechts“ bzw. „links“ und von oben (wie in Linux). */
    private func offsets(_ kind: LayoutKind, side: LayoutSide = .right, columns: Int = 2, area: CGRect? = nil) -> [CGPoint] {
        let area = area ?? self.area
        let corners = Arrangement.topLefts(kind, side: side, columns: columns, sizes: sizes, area: area)
        return zip(corners, sizes).map { corner, size in
            CGPoint(x: side == .right ? area.maxX - Arrangement.gap - corner.x - size.width : corner.x - area.minX - Arrangement.gap,
                    y: area.maxY - Arrangement.gap - corner.y)
        }
    }

    func testFreeHasNothingToArrange() {
        XCTAssertEqual(Arrangement.topLefts(.free, side: .right, columns: 2, sizes: sizes, area: area), [])
        XCTAssertEqual(Arrangement.topLefts(.row, side: .right, columns: 2, sizes: [], area: area), [])
    }

    func testColumnWrapsAtTheHeightOfTheArea() {
        XCTAssertEqual(offsets(.column), [(0, 0), (0, 224), (0, 348), (0, 672), (364, 0)].map { CGPoint(x: $0.0, y: $0.1) })
    }

    func testRowWrapsAtTheWidthOfTheArea() {
        XCTAssertEqual(offsets(.row), [(0, 0), (324, 0), (648, 0), (0, 324), (324, 324)].map { CGPoint(x: $0.0, y: $0.1) })
        // schmaler Bildschirm: nur noch zwei nebeneinander
        let narrow = CGRect(x: 0, y: 0, width: 1000, height: 875)
        XCTAssertEqual(offsets(.row, area: narrow), [(0, 0), (364, 0), (0, 224), (364, 224), (0, 548)].map { CGPoint(x: $0.0, y: $0.1) })
    }

    func testBlockUsesColumnsAndTheWidestInEach() {
        XCTAssertEqual(offsets(.block), [(0, 0), (364, 0), (0, 224), (364, 224), (0, 548)].map { CGPoint(x: $0.0, y: $0.1) })
        XCTAssertEqual(offsets(.block, side: .left, columns: 3),
                       [(0, 0), (324, 0), (648, 0), (0, 324), (324, 324)].map { CGPoint(x: $0.0, y: $0.1) })
    }

    func testNoOverlapAndInsideTheAreaForAllLayouts() {
        for kind in [LayoutKind.row, .column, .block] {
            for side in LayoutSide.allCases {
                for columns in [1, 2, 4] {
                    let corners = Arrangement.topLefts(kind, side: side, columns: columns, sizes: sizes, area: area)
                    let frames = zip(corners, sizes).map { CGRect(x: $0.x, y: $0.y - $1.height, width: $1.width, height: $1.height) }
                    for (i, a) in frames.enumerated() {
                        // Zeilen und Blöcke brechen nach der Breite um, Spalten nach der Höhe
                        XCTAssertTrue(a.minX >= area.minX && a.maxX <= area.maxX, "\(kind) \(side) \(columns): \(a)")
                        if kind == .column { XCTAssertTrue(a.minY >= area.minY && a.maxY <= area.maxY, "\(a)") }
                        for b in frames[(i + 1)...] {
                            // mindestens 24 Punkte Luft: um 24 verbreitert darf es sich nicht schneiden
                            XCTAssertFalse(a.insetBy(dx: -Arrangement.gap + 1, dy: -Arrangement.gap + 1).intersects(b), "\(kind) \(a) \(b)")
                        }
                    }
                }
            }
        }
    }

    func testSidesStartAtTheEdgeOrCenterTheBlock() {
        let right = Arrangement.topLefts(.row, side: .right, columns: 2, sizes: Array(sizes.prefix(2)), area: area)
        XCTAssertEqual(right[0], CGPoint(x: 1440 - 24 - 300, y: 875 - 24))
        XCTAssertEqual(right[1], CGPoint(x: 1440 - 24 - 300 - 324, y: 875 - 24))      // das nächste links davon
        let left = Arrangement.topLefts(.row, side: .left, columns: 2, sizes: Array(sizes.prefix(2)), area: area)
        XCTAssertEqual(left, [CGPoint(x: 24, y: 851), CGPoint(x: 24 + 324, y: 851)])
        let middle = Arrangement.topLefts(.row, side: .center, columns: 2, sizes: Array(sizes.prefix(2)), area: area)
        XCTAssertEqual(middle, [CGPoint(x: 720 - 312, y: 851), CGPoint(x: 720 - 312 + 324, y: 851)])   // Block 624 breit, mittig
    }

    /** Wird ein Widget höher, rücken die folgenden nach – nichts überlappt. */
    func testTallerWidgetPushesTheRest() {
        var heights: [CGFloat] = [200, 100, 150]
        func tops() -> [CGFloat] {
            Arrangement.topLefts(.column, side: .right, columns: 2, sizes: heights.map { CGSize(width: 300, height: $0) }, area: area)
                .map { $0.y }
        }
        XCTAssertEqual(tops(), [851, 627, 503])
        heights[0] = 260
        XCTAssertEqual(tops(), [851, 567, 443])
    }

    // ------------------------------------------------------------------ Kürzen

    func testEverythingFitsShowsAll() {
        XCTAssertEqual(Truncation.entriesThatFit(heights: [30, 30, 30], fixed: 60, spacing: 4, limit: 200), 3)
        XCTAssertEqual(Truncation.entriesThatFit(heights: [30, 30, 30], fixed: 60, spacing: 4, limit: 60 + 3 * 34), 3)
    }

    /** Nur ganze Einträge, dazu Platz für „… und N weitere“. */
    func testOnlyWholeEntriesAndRoomForTheNote() {
        let heights: [CGFloat] = [30, 50, 30, 30]
        // alle: 60 + 34 + 54 + 34 + 34 = 216 > 200 → Hinweis (4 + 14) dazu: 60 + 18 = 78; +34 = 112; +54 = 166; +34 = 200
        XCTAssertEqual(Truncation.entriesThatFit(heights: heights, fixed: 60, spacing: 4, limit: 200), 3)
        XCTAssertEqual(Truncation.entriesThatFit(heights: heights, fixed: 60, spacing: 4, limit: 199), 2)
        XCTAssertEqual(Truncation.entriesThatFit(heights: heights, fixed: 60, spacing: 4, limit: 111), 0)
        XCTAssertEqual(Truncation.entriesThatFit(heights: heights, fixed: 60, spacing: 4, limit: 10), 0)   // der Hinweis bleibt
        XCTAssertEqual(Truncation.note(3), "… und 3 weitere")
    }

    /** Ein hoher Eintrag in der Mitte hält die späteren nicht auf: gezeigt wird nur ein Anfang der Liste. */
    func testKeepsAPrefix() {
        XCTAssertEqual(Truncation.entriesThatFit(heights: [30, 300, 10], fixed: 60, spacing: 4, limit: 200), 1)
    }
}

final class WidgetListTextTests: XCTestCase {
    func testKidTextLikeLinux() {
        XCTAssertEqual(WidgetDef(id: "a", kind: .timetable).kidText(kidName: nil), "alle Kinder")
        XCTAssertEqual(WidgetDef(id: "b", kind: .combined).kidText(kidName: nil), "alle Kinder")
        XCTAssertEqual(WidgetDef(id: "c", kind: .overview).kidText(kidName: nil), "alle zusammen")
        XCTAssertEqual(WidgetDef(id: "d", kind: .messages).kidText(kidName: nil), "alle zusammen")
        var one = WidgetDef(id: "e", kind: .overview)
        one.kid = "u:7"
        XCTAssertEqual(one.kidText(kidName: "Mia"), "Mia")
        XCTAssertEqual(one.kidText(kidName: nil), "")
    }
}
