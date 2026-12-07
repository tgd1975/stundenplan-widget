import XCTest
@testable import StundenplanMac

final class BoardTests: StoreTestCase {
    private let now = DateTime(2026, 12, 7, 9, 41)    // Montag
    private var board: Board!

    override func setUpWithError() throws {
        try super.setUpWithError()
        let acc = account("demo", user: "eltern")
        try store.saveAccount(acc, password: "x")
        store.saveData(acc, Demo.accounts(now)[0].data)
        board = Board(store: store)
    }

    private func screen(_ id: String) -> Screen { board.screen(board.widget(id)!, now: now) }

    func testAddSwitchKidAndSection() throws {
        let def = board.add(.combined)
        XCTAssertEqual(def.width, 300)
        XCTAssertEqual(screen(def.id).kidName, "Max Muster")
        XCTAssertEqual(screen(def.id).kidPos, "1/2")
        board.switchKid(def.id, 1)
        XCTAssertEqual(screen(def.id).kidName, "Mia Muster")
        board.switchKid(def.id, 1)
        XCTAssertEqual(screen(def.id).kidName, "Max Muster")
        board.switchKid(def.id, -1)
        XCTAssertEqual(screen(def.id).kidName, "Mia Muster")
        board.setSection(def.id, "exams")
        XCTAssertEqual(screen(def.id).section, "exams")
        XCTAssertEqual(screen(def.id).rows.map { $0.title }, ["Deutsch"])
        board.setSection(def.id, "mensa")
        XCTAssertEqual(board.widget(def.id)?.section, "exams")
    }

    /** Reiter abhaken: feste Reihenfolge, mindestens einer, alle = leer; aktiver Reiter nur aus den gezeigten. */
    func testChooseTabs() throws {
        let def = board.add(.combined)
        XCTAssertEqual(screen(def.id).tabs, Rules.sections)
        board.toggleTab(def.id, "timetable")
        board.toggleTab(def.id, "homework")
        XCTAssertEqual(board.widget(def.id)?.tabs, ["exams", "classreg", "absences", "messages"])
        XCTAssertEqual(screen(def.id).tabs, ["exams", "classreg", "absences", "messages"])
        XCTAssertEqual(screen(def.id).section, "exams")          // gespeicherter Reiter ausgeblendet → erster
        board.setSection(def.id, "homework")                      // ausgeblendet: nicht wählbar
        XCTAssertEqual(screen(def.id).section, "exams")
        board.setSection(def.id, "messages")
        let m = screen(def.id)
        XCTAssertEqual(m.title, "Mitteilungen")
        XCTAssertEqual(m.rows.map { $0.title }, ["Schulfrei am Freitag", "Elternabend", "Wandertag"])
        for section in ["exams", "classreg", "absences", "messages"] { board.toggleTab(def.id, section) }
        XCTAssertEqual(board.widget(def.id)?.tabs, ["messages"])  // der letzte bleibt
        for section in ["timetable", "homework", "exams", "classreg", "absences"] { board.toggleTab(def.id, section) }
        XCTAssertEqual(board.widget(def.id)?.tabs, [])            // alle gewählt = leer
        XCTAssertEqual(screen(def.id).tabs, Rules.sections)
    }

    func testChosenKidAndPositionSurviveRestart() throws {
        let def = board.add(.timetable)
        board.setKid(def.id, "demo:1235")
        board.move(def.id, x: -300.5, y: 640)
        board.resize(def.id, width: 12_000)
        board.toggleTopMost(def.id)
        let again = Board(store: try Store(dir: dir, secrets: secrets))
        let saved = try XCTUnwrap(again.widget(def.id))
        XCTAssertEqual(saved.kid, "demo:1235")
        XCTAssertEqual([saved.x, saved.y], [-300.5, 640])
        XCTAssertEqual(saved.width, Config.maxWidth)
        XCTAssertTrue(saved.topMost)
        XCTAssertEqual(again.screen(saved, now: now).kidName, "Mia Muster")
        XCTAssertFalse(again.screen(saved, now: now).canSwitch)
        again.remove(def.id)
        XCTAssertNil(again.widget(def.id))
    }

    func testCurrentAccountAndWebLink() throws {
        let def = board.add(.overview)
        XCTAssertEqual(board.currentAccount(def)?.id, "demo")
        XCTAssertEqual(board.webUrl(board.currentAccount(def))?.absoluteString,
                       "https://nessa.webuntis.com/WebUntis/?school=gym-musterstadt")
        XCTAssertNil(board.webUrl(account(server: "http://schule.example")))   // SI-5
        XCTAssertNil(board.webUrl(nil))
    }

    func testAllKindsHaveContent() {
        for kind in WidgetKind.allCases {
            let s = screen(board.add(kind).id)
            XCTAssertFalse(s.title.isEmpty, kind.key)
            XCTAssertFalse(s.rows.isEmpty, kind.key)
            XCTAssertEqual(s.error, "", kind.key)
        }
    }

    func testTextsSpeakOfClicking() throws {
        try store.removeAccount("demo")
        let s = screen(board.add(.timetable).id)
        XCTAssertEqual(s.empty, "Klicken, um einen WebUntis-Zugang einzurichten.")
        XCTAssertEqual(s.action, .setup)
        XCTAssertEqual(Board.forMouse("Kind nicht gefunden – zum Einrichten tippen."), "Kind nicht gefunden – zum Einrichten klicken.")
    }
}

final class PlacementTests: XCTestCase {
    private let area = CGRect(x: 0, y: 0, width: 1440, height: 875)
    private let size = CGSize(width: 300, height: 220)

    func testNewWidgetsStartTopRightWithoutOverlap() {
        var frames: [CGRect] = []
        for i in 0..<9 {
            let p = Placement.freeSpot(size: size, area: area, avoiding: frames)
            let rect = CGRect(x: p.x, y: p.y - size.height, width: size.width, height: size.height)
            if i == 0 { XCTAssertEqual(p, CGPoint(x: 1440 - 16 - 300, y: 875 - 16)) }
            XCTAssertTrue(area.contains(rect), "\(i): \(rect)")
            XCTAssertFalse(frames.contains { $0.intersects(rect) }, "\(i): \(rect)")
            frames.append(rect)
        }
        XCTAssertEqual(frames[1].maxY, frames[0].maxY)      // erst nebeneinander
        XCTAssertLessThan(frames[1].minX, frames[0].minX)
        XCTAssertLessThan(frames[8].maxY, frames[0].minY)   // dann darunter
    }

    func testFullScreenStacksFromTheFirstPlace() {
        var frames = [area]
        var corners: [CGPoint] = []
        for _ in 0..<3 {
            let p = Placement.freeSpot(size: size, area: area, avoiding: frames)
            corners.append(p)
            frames.append(CGRect(x: p.x, y: p.y - size.height, width: size.width, height: size.height))
        }
        // am rechten Rand, jedes 24 Punkte tiefer als das vorige – nicht quer über die Mitte
        XCTAssertEqual(corners, [1, 2, 3].map { CGPoint(x: 1440 - 300, y: 875 - 16 - 24 * CGFloat($0)) })
    }

    func testPositionOutsideScreensMovesBack() {
        let second = CGRect(x: 1440, y: 0, width: 1920, height: 1080)
        let there = CGPoint(x: 2000, y: 1000)
        XCTAssertEqual(Placement.visible(there, size: size, screens: [area, second]), there)
        XCTAssertEqual(Placement.visible(there, size: size, screens: [area]), CGPoint(x: 1140, y: 875))
        XCTAssertEqual(Placement.visible(CGPoint(x: -900, y: 40), size: size, screens: [area]), CGPoint(x: 0, y: 220))
    }
}
