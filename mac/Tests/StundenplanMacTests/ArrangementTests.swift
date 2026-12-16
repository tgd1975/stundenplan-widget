import XCTest
@testable import StundenplanMac

/**
 * Anordnung und Kürzen ohne AppKit. Die erwarteten Abstände stammen aus `arrange()` in linux/stundenplan.py
 * (dieselben Größen durchgerechnet, Rand 24 statt 40/70 umgerechnet). Der Kern rechnet mit y nach unten wie die gemeinsamen
 * Fälle (`GemeinsamAnordnungTests`); die Umrechnung auf AppKit prüft `testWindowOriginsAreAppKitCoordinates`.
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
                    y: corner.y - area.minY - Arrangement.gap)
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
                    let frames = zip(corners, sizes).map { CGRect(x: $0.x, y: $0.y, width: $1.width, height: $1.height) }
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
        XCTAssertEqual(right[0], CGPoint(x: 1440 - 24 - 300, y: 24))
        XCTAssertEqual(right[1], CGPoint(x: 1440 - 24 - 300 - 324, y: 24))      // das nächste links davon
        let left = Arrangement.topLefts(.row, side: .left, columns: 2, sizes: Array(sizes.prefix(2)), area: area)
        XCTAssertEqual(left, [CGPoint(x: 24, y: 24), CGPoint(x: 24 + 324, y: 24)])
        let middle = Arrangement.topLefts(.row, side: .center, columns: 2, sizes: Array(sizes.prefix(2)), area: area)
        XCTAssertEqual(middle, [CGPoint(x: 720 - 312, y: 24), CGPoint(x: 720 - 312 + 324, y: 24)])   // Block 624 breit, mittig
    }

    /** Wird ein Widget höher, rücken die folgenden nach – nichts überlappt. */
    func testTallerWidgetPushesTheRest() {
        var heights: [CGFloat] = [200, 100, 150]
        func tops() -> [CGFloat] {
            Arrangement.topLefts(.column, side: .right, columns: 2, sizes: heights.map { CGSize(width: 300, height: $0) }, area: area)
                .map { $0.y }
        }
        XCTAssertEqual(tops(), [24, 248, 372])
        heights[0] = 260
        XCTAssertEqual(tops(), [24, 308, 432])
    }

    /** „Mitte“ rundet ab (gemeinsame Regel): (1920 − 1101) ÷ 2 = 409,5 → 409, nicht 410. */
    func testCenterRoundsDown() {
        let wide = CGRect(x: 0, y: 32, width: 1920, height: 1048)
        let three = Array(repeating: CGSize(width: 351, height: 300), count: 3)
        XCTAssertEqual(Arrangement.topLefts(.row, side: .center, columns: 2, sizes: three, area: wide).map { $0.x }, [409, 784, 1159])
        XCTAssertEqual(Arrangement.topLefts(.row, side: .center, columns: 2, sizes: three, area: wide).map { $0.y }, [56, 56, 56])
    }

    /** Rand und Abstand sind ein Parameter: 36 bei Maßstab 150 (Fälle der gemeinsamen Datei), sonst 24. */
    func testGapIsAParameter() {
        let one = [CGSize(width: 100, height: 50)]
        XCTAssertEqual(Arrangement.topLefts(.row, side: .left, columns: 1, sizes: one, area: area, gap: 36), [CGPoint(x: 36, y: 36)])
        XCTAssertEqual(Arrangement.topLefts(.row, side: .left, columns: 1, sizes: one, area: area), [CGPoint(x: 24, y: 24)])
    }

    /** AppKit zählt y nach oben: Der Ursprung eines Fensters ist seine linke untere Ecke, gemessen von unten am Hauptbildschirm. */
    func testWindowOriginsAreAppKitCoordinates() {
        // Hauptbildschirm 1440 × 900, Menüleiste 25 oben: Arbeitsbereich (y nach unten) beginnt bei 25
        let work = CGRect(x: 0, y: 25, width: 1440, height: 875)
        let origins = Arrangement.windowOrigins(.row, side: .right, columns: 2, sizes: [CGSize(width: 300, height: 200)], area: work,
                                                mainMaxY: 900)
        // Oberkante 25 + 24 von oben = 49 von oben = 851 von unten; das Fenster ist 200 hoch: Unterkante bei 651
        XCTAssertEqual(origins, [CGPoint(x: 1440 - 24 - 300, y: 651)])
        XCTAssertEqual(Arrangement.windowOrigins(.free, side: .right, columns: 2, sizes: [CGSize(width: 1, height: 1)], area: work,
                                                 mainMaxY: 900), [])
    }

    // ------------------------------------------------------------------ Kürzen

    func testEverythingFitsShowsAll() {
        XCTAssertEqual(Truncation.entriesThatFit(heights: [30, 30, 30], fixed: 60, spacing: 4, limit: 200), 3)
        XCTAssertEqual(Truncation.entriesThatFit(heights: [30, 30, 30], fixed: 60, spacing: 4, limit: 60 + 3 * 34), 3)
    }

    /** Nur ganze Einträge, dazu Platz für „+ N weitere“. */
    func testOnlyWholeEntriesAndRoomForTheNote() {
        let heights: [CGFloat] = [30, 50, 30, 30]
        // alle: 60 + 34 + 54 + 34 + 34 = 216 > 200 → Hinweis (4 + 15) dazu: 60 + 19 = 79; +34 = 113; +54 = 167; +34 = 201
        XCTAssertEqual(Truncation.entriesThatFit(heights: heights, fixed: 60, spacing: 4, limit: 201), 3)
        XCTAssertEqual(Truncation.entriesThatFit(heights: heights, fixed: 60, spacing: 4, limit: 200), 2)
        XCTAssertEqual(Truncation.entriesThatFit(heights: heights, fixed: 60, spacing: 4, limit: 112), 0)
        XCTAssertEqual(Truncation.entriesThatFit(heights: heights, fixed: 60, spacing: 4, limit: 10), 0)   // der Hinweis bleibt
        XCTAssertEqual(Truncation.note(3), "+ 3 weitere")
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
