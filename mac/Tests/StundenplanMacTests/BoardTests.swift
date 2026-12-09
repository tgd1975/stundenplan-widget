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
        board.setLayout(def.id, WidgetSpec.tabsLayout)   // den aktiven Reiter gibt es nur in der Darstellung „Reiter“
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
        board.setLayout(def.id, WidgetSpec.tabsLayout)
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

    /** Darstellung des Sammelwidgets: Liste ist die Vorgabe, Reiter die Alternative; beides bleibt gespeichert. */
    func testChooseLayout() throws {
        let def = board.add(.combined)
        XCTAssertEqual(board.widget(def.id)?.layout, WidgetSpec.list)
        let list = screen(def.id)
        XCTAssertTrue(list.tabs.isEmpty); XCTAssertEqual(list.section, "")
        XCTAssertEqual(list.rows[0].type, .section)
        XCTAssertEqual(list.rows.filter { $0.type == .section }.count, Rules.sections.count)
        board.setLayout(def.id, WidgetSpec.tabsLayout)
        XCTAssertEqual(store.loadConfig().widgets.first { $0.id == def.id }?.layout, "tabs")
        XCTAssertEqual(screen(def.id).tabs, Rules.sections)
        board.setLayout(def.id, "quatsch")
        XCTAssertEqual(board.widget(def.id)?.layout, WidgetSpec.list)
    }

    /** Kompakt und Überfällige: je Widget gespeichert, ältere Einstellungen ohne die Felder bleiben aus. */
    func testCompactAndOverduePerWidget() throws {
        let timetable = board.add(.timetable)
        let homework = board.add(.homework)
        XCTAssertFalse(board.widget(timetable.id)!.compact)
        XCTAssertFalse(screen(timetable.id).rows.contains { $0.compact })
        board.toggleCompact(timetable.id)
        XCTAssertTrue(store.loadConfig().widgets.first { $0.id == timetable.id }!.compact)
        XCTAssertTrue(screen(timetable.id).rows.contains { $0.compact })
        let before = screen(homework.id).rows.count
        board.toggleOverdue(homework.id)
        XCTAssertTrue(board.widget(homework.id)!.overdue)
        XCTAssertEqual(screen(homework.id).rows.count, before + 1)   // die überfällige Hausübung aus den Beispieldaten
        let old = try JSONDecoder().decode(WidgetDef.self, from: Data(#"{"id":"w1","kind":"timetable"}"#.utf8))
        XCTAssertFalse(old.compact); XCTAssertFalse(old.overdue)
    }

    /** Genau ein Kind: ein neues Widget bekommt es fest, ein eingerichtetes mit „alle“ bleibt so. */
    func testSingleKidIsFixedForNewWidget() throws {
        let first = board.add(.timetable)
        XCTAssertEqual(first.kid, WidgetSpec.all)            // zwei Kinder: wie bisher
        let acc = account("demo", user: "eltern")
        var data = Demo.accounts(now)[0].data
        data.children = [data.children[0]]
        store.saveData(acc, data)
        XCTAssertEqual(board.add(.homework).kid, "demo:1234")
        XCTAssertEqual(board.widget(first.id)?.kid, WidgetSpec.all)
    }

    /** Erster Start, bevor Kinder bekannt sind: das Widget bleibt offen und bekommt beim ersten Abruf mit einem Kind dieses fest. */
    func testFirstStartWidgetGetsTheSingleKidOnFirstFetch() throws {
        let acc = account("demo", user: "eltern")
        var data = Demo.accounts(now)[0].data
        let both = data.children
        data.children = []
        store.saveData(acc, data)
        let first = board.add(.timetable)
        XCTAssertTrue(first.kidPending)                          // noch keine Kinder: offen
        XCTAssertEqual(first.kid, WidgetSpec.all)
        XCTAssertFalse(board.resolvePendingKids())               // der Abruf hat noch keine geliefert
        XCTAssertEqual(board.widget(first.id)?.kidPending, true)

        data.children = [both[0]]
        store.saveData(acc, data)
        XCTAssertTrue(board.resolvePendingKids())
        XCTAssertEqual(board.widget(first.id)?.kid, "demo:1234")
        XCTAssertEqual(board.widget(first.id)?.kidPending, false)
        XCTAssertFalse(board.resolvePendingKids())               // nichts mehr offen

        // mehrere Kinder: „alle“ bleibt, das Widget ist nicht mehr offen
        data.children = []
        store.saveData(acc, data)
        let second = board.add(.homework)
        data.children = both
        store.saveData(acc, data)
        XCTAssertTrue(board.resolvePendingKids())
        XCTAssertEqual(board.widget(second.id)?.kid, WidgetSpec.all)
        XCTAssertEqual(board.widget(second.id)?.kidPending, false)

        // vom Nutzer gewählt: die Regel des ersten Starts gilt nicht mehr
        data.children = []
        store.saveData(acc, data)
        let third = board.add(.exams)
        board.setKid(third.id, WidgetSpec.all)
        data.children = [both[0]]
        store.saveData(acc, data)
        XCTAssertFalse(board.resolvePendingKids())
        XCTAssertEqual(board.widget(third.id)?.kid, WidgetSpec.all)

        // ältere Einstellungen ohne das Feld: nicht offen
        let old = try JSONDecoder().decode(WidgetDef.self, from: Data(#"{"id":"x","kind":"timetable"}"#.utf8))
        XCTAssertFalse(old.kidPending)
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
                       "https://\(MockDaten.server)/WebUntis/?school=gym-musterstadt")
        XCTAssertNil(board.webUrl(account(server: "http://\(MockDaten.server)")))   // SI-5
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
        XCTAssertEqual(s.empty, Texte.leerNichtEingerichtet + " " + Texte.hinweisNichtEingerichtet)   // wie Android: Hauptsatz + Hinweis
        XCTAssertEqual(s.action, .setup)
        #if os(macOS)
        // Am Mac wird geklickt (RFB-26): das Verb kommt aus texte.json, nicht aus einer Ersetzung im Code
        XCTAssertEqual(s.empty, "Noch nicht eingerichtet: klicken, um einen WebUntis-Zugang einzurichten.")
        XCTAssertEqual(Texte.hinweisKind, "Zum Einrichten klicken.")
        #endif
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
            if i == 0 { XCTAssertEqual(p, CGPoint(x: 1440 - 24 - 300, y: 875 - 24)) }
            XCTAssertTrue(area.contains(rect), "\(i): \(rect)")
            XCTAssertFalse(frames.contains { $0.intersects(rect) }, "\(i): \(rect)")
            frames.append(rect)
        }
        XCTAssertEqual(frames[1].maxY, frames[0].maxY)      // erst nebeneinander
        XCTAssertLessThan(frames[1].minX, frames[0].minX)
        XCTAssertEqual(frames[0].minX - frames[1].maxX, 24) // bündig, mit dem vollen Abstand
        XCTAssertEqual(frames[1].minX - frames[2].maxX, 24)
        XCTAssertLessThan(frames[8].maxY, frames[0].minY)   // dann darunter
    }

    /** Zu jedem Widget bleiben 24 Punkte in allen Richtungen, auch wenn der Platz nicht auf dem Raster liegt. */
    func testKeepsTheFullGapToEveryWidgetAndSitsFlush() {
        let other = CGRect(x: 1000, y: 700, width: 333, height: 151)   // x so, dass kein Rasterschritt trifft
        let p = Placement.freeSpot(size: size, area: area, avoiding: [other])
        XCTAssertEqual(p.x, other.minX - 24 - size.width)
        XCTAssertEqual(p.y, 875 - 24)
        // dasselbe Widget in voller Breite: das neue steht darunter, 24 Punkte unter dessen Unterkante
        let wide = CGRect(x: 24, y: 500, width: 1392, height: 351)
        let q = Placement.freeSpot(size: size, area: area, avoiding: [wide])
        XCTAssertEqual(q.y, wide.minY - 24)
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
        XCTAssertEqual(corners, [1, 2, 3].map { CGPoint(x: 1440 - 300, y: 875 - 24 - 24 * CGFloat($0)) })
    }

    func testPositionOutsideScreensMovesBack() {
        let second = CGRect(x: 1440, y: 0, width: 1920, height: 1080)
        let there = CGPoint(x: 2000, y: 1000)
        XCTAssertEqual(Placement.visible(there, size: size, screens: [area, second]), there)
        XCTAssertEqual(Placement.visible(there, size: size, screens: [area]), CGPoint(x: 1140, y: 875))
        XCTAssertEqual(Placement.visible(CGPoint(x: -900, y: 40), size: size, screens: [area]), CGPoint(x: 0, y: 220))
    }
}

/** Anordnung, Reihenfolge und Höhe in den Einstellungen. */
final class ArrangementConfigTests: StoreTestCase {
    /** Einstellungen aus einer früheren Version: ohne Anordnung = frei, Positionen und Breiten bleiben. */
    func testOldConfigIsFreeAndKeepsPositions() throws {
        let old = """
        {"accounts":[],"widgets":[{"id":"w1","kind":"timetable","kid":"alle","section":"timetable","tabs":[],
        "x":812.5,"y":640,"width":340,"topMost":true}],"defaultWidth":300}
        """
        try Data(old.utf8).write(to: dir.appendingPathComponent("config.json"))
        let c = store.loadConfig()
        XCTAssertEqual(c.layout, .free)
        XCTAssertEqual(c.layoutSide, .right)
        XCTAssertEqual(c.layoutColumns, 2)
        XCTAssertEqual(c.widgets.count, 1)
        XCTAssertEqual(c.widgets[0].x, 812.5)
        XCTAssertEqual(c.widgets[0].y, 640)
        XCTAssertEqual(c.widgets[0].width, 340)
        XCTAssertEqual(c.widgets[0].height, 0)
        XCTAssertTrue(c.widgets[0].topMost)
    }

    func testLayoutAndHeightRoundTripAndAreClamped() throws {
        try store.updateConfig { c in
            c.layout = .block
            c.layoutSide = .center
            c.layoutColumns = 3
            c.widgets = [WidgetDef(id: "a"), WidgetDef(id: "b")]
            c.setHeight("b", 420)
        }
        var c = store.loadConfig()
        XCTAssertEqual(c.layout, .block)
        XCTAssertEqual(c.layoutSide, .center)
        XCTAssertEqual(c.layoutColumns, 3)
        XCTAssertEqual(c.widgets.map { $0.height }, [0, 420])
        c.setHeight("a", 5000)
        c.setHeight("b", 3)
        XCTAssertEqual(c.widgets.map { $0.height }, [Config.maxHeight, Config.minHeight])
        c.setHeight("b", 0)
        XCTAssertEqual(c.widgets[1].height, 0)
        // Unsinn in der Datei fällt auf die Vorgaben zurück
        let bad = #"{"layout":"diagonal","layoutSide":"oben","layoutColumns":99,"widgets":[{"id":"x","height":-4}]}"#
        try Data(bad.utf8).write(to: dir.appendingPathComponent("config.json"))
        c = store.loadConfig()
        XCTAssertEqual(c.layout, .free)
        XCTAssertEqual(c.layoutSide, .right)
        XCTAssertEqual(c.layoutColumns, 6)
        XCTAssertEqual(c.widgets[0].height, 0)
    }

    func testMoveWidgetChangesTheOrder() {
        var c = Config()
        c.widgets = ["a", "b", "c"].map { WidgetDef(id: $0) }
        c.moveWidget("c", by: -1)
        XCTAssertEqual(c.widgets.map { $0.id }, ["a", "c", "b"])
        c.moveWidget("a", by: 5)
        XCTAssertEqual(c.widgets.map { $0.id }, ["c", "b", "a"])
        c.moveWidget("c", by: -1)
        XCTAssertEqual(c.widgets.map { $0.id }, ["c", "b", "a"])
        c.moveWidget("gibt-es-nicht", by: 1)
        XCTAssertEqual(c.widgets.map { $0.id }, ["c", "b", "a"])
    }

    /** Ziehen in Zeile, Spalte oder Block: alle bleiben, wo sie stehen, die Anordnung steht auf „frei“. */
    func testFreezeKeepsPositionsAndSetsFree() throws {
        let board = Board(store: store)
        try store.updateConfig { c in
            c.layout = .column
            c.widgets = [WidgetDef(id: "a"), WidgetDef(id: "b"), WidgetDef(id: "c")]
        }
        board.freeze(["a": CGPoint(x: 100, y: 800), "b": CGPoint(x: 100, y: 500), "c": CGPoint(x: 700, y: 300)])
        let c = store.loadConfig()
        XCTAssertEqual(c.layout, .free)
        XCTAssertEqual(c.widgets.map { $0.x }, [100, 100, 700])
        XCTAssertEqual(c.widgets.map { $0.y }, [800, 500, 300])
    }
}
