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

    func testAddAndSwitchKid() throws {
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
    }

    /** Bereiche abhaken: feste Reihenfolge, mindestens einer, alle = leer; das Sammelwidget zeigt immer die Liste. */
    func testChooseSections() throws {
        let def = board.add(.combined)
        func heads() -> [String] { screen(def.id).rows.filter { $0.type == .section }.map { $0.title } }
        XCTAssertEqual(heads().count, Rules.sections.count)
        XCTAssertEqual(screen(def.id).rows[0].type, .section)
        board.toggleSection(def.id, "timetable")
        board.toggleSection(def.id, "homework")
        XCTAssertEqual(board.widget(def.id)?.sections, ["exams", "classreg", "absences", "messages"])
        XCTAssertEqual(heads(), ["Tests", "Klassenbucheinträge", "Abwesenheiten", "Mitteilungen"])
        board.toggleSection(def.id, "mensa")                      // unbekannt: nichts
        XCTAssertEqual(board.widget(def.id)?.sections, ["exams", "classreg", "absences", "messages"])
        for section in ["exams", "classreg", "absences", "messages"] { board.toggleSection(def.id, section) }
        XCTAssertEqual(board.widget(def.id)?.sections, ["messages"])  // der letzte bleibt
        XCTAssertEqual(heads(), ["Mitteilungen"])
        for section in ["timetable", "homework", "exams", "classreg", "absences"] { board.toggleSection(def.id, section) }
        XCTAssertEqual(board.widget(def.id)?.sections, [])        // alle gewählt = leer
        XCTAssertEqual(heads().count, Rules.sections.count)
    }

    /** Das Sammelwidget ist neu kompakt (eine Zeile je Stunde), der Stundenplan bleibt ausführlich; das Kompakt-Häkchen gilt. */
    func testCombinedIsCompactByDefault() throws {
        let combined = board.add(.combined)
        XCTAssertTrue(board.widget(combined.id)!.compact)
        XCTAssertTrue(screen(combined.id).rows.filter { $0.type == .lesson }.allSatisfy { $0.compact })
        XCTAssertFalse(board.widget(board.add(.timetable).id)!.compact)
        board.toggleCompact(combined.id)
        XCTAssertFalse(screen(combined.id).rows.filter { $0.type == .lesson }.contains { $0.compact })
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

    /** Entschuldigte und Gelesene ausblenden: je Widget gespeichert; ohne gespeicherten Wert gilt die Vorgabe (7 bzw. 14 Tage). */
    func testHideSettingsPerWidget() throws {
        let absences = board.add(.absences)
        XCTAssertEqual(absences.hideExcused, 7); XCTAssertEqual(absences.hideRead, 14)
        board.setHideExcused(absences.id, 0)
        XCTAssertEqual(store.loadConfig().widgets.first { $0.id == absences.id }!.hideExcused, 0)
        let messages = board.add(.messages)
        board.setHideRead(messages.id, 3)
        XCTAssertEqual(store.loadConfig().widgets.first { $0.id == messages.id }!.hideRead, 3)
        func read(_ json: String) throws -> WidgetDef { try JSONDecoder().decode(WidgetDef.self, from: Data(json.utf8)) }
        let old = try read(#"{"id":"w1","kind":"all"}"#)
        XCTAssertEqual(old.hideExcused, 7); XCTAssertEqual(old.hideRead, 14)
        let chosen = try read(#"{"id":"w1","kind":"all","hideExcused":0,"hideRead":3}"#)
        XCTAssertEqual(chosen.hideExcused, 0); XCTAssertEqual(chosen.hideRead, 3)
        XCTAssertEqual(try read(#"{"id":"w1","kind":"all","hideExcused":5}"#).hideExcused, 7)   // steht nicht zur Wahl
    }

    /** Die Vorgabe von Kompakt steckt im WidgetDef selbst: neu, ohne gespeicherten Wert gelesen und in der Demo gilt sie, ein gespeichertes Aus bleibt aus. */
    func testCompactDefaultOfWidgetDef() throws {
        XCTAssertTrue(WidgetDef(id: "a", kind: .combined).compact)
        XCTAssertFalse(WidgetDef(id: "b", kind: .timetable).compact)
        func read(_ json: String) throws -> WidgetDef { try JSONDecoder().decode(WidgetDef.self, from: Data(json.utf8)) }
        XCTAssertTrue(try read(#"{"id":"w","kind":"all"}"#).compact)                          // ohne Wert: Vorgabe der Art
        XCTAssertFalse(try read(#"{"id":"w","kind":"timetable"}"#).compact)
        XCTAssertFalse(try read(#"{"id":"w","kind":"all","compact":false}"#).compact)         // gespeichert aus bleibt aus
        XCTAssertTrue(try read(#"{"id":"w","kind":"timetable","compact":true}"#).compact)
        let demo = try DemoMode.store().loadConfig().widgets
        XCTAssertEqual(demo.filter { $0.compact }.map { $0.kind }, [WidgetKind.combined.key])
    }

    /** Genau ein Kind: ein neues Widget bekommt es fest, und jedes Widget zeigt es, auch eines mit „alle“ gespeichert. */
    func testSingleKidIsFixedForNewWidget() throws {
        let first = board.add(.timetable)
        XCTAssertEqual(first.kid, WidgetSpec.all)            // zwei Kinder: wie bisher
        let acc = account("demo", user: "eltern")
        var data = Demo.accounts(now)[0].data
        data.children = [data.children[0]]
        store.saveData(acc, data)
        XCTAssertEqual(board.add(.homework).kid, "demo:1234")
        XCTAssertEqual(board.widget(first.id)?.kid, WidgetSpec.all)      // gespeichert bleibt es, gezeigt wird das eine Kind
        let fixed = board.add(.timetable)
        XCTAssertEqual(fixed.kid, "demo:1234")
        XCTAssertFalse(screen(fixed.id).rows.isEmpty)
        XCTAssertEqual(screen(first.id).rows.map { $0.title }, screen(fixed.id).rows.map { $0.title })   // mit „alle“ dasselbe wie fest
        XCTAssertEqual(screen(first.id).kidName, screen(fixed.id).kidName)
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

    /** „Nächste Stunde“ am Schreibtisch: der Wechsel zur nächsten Stunde kommt aus der Uhrzeit, ohne neuen Abruf (die Uhr tickt alle 15 s). */
    func testNaechsteStundeWechseltMitDerUhrzeit() throws {
        let def = board.add(.next)
        XCTAssertEqual(board.widget(def.id)?.widgetKind, .next)
        XCTAssertEqual(WidgetKind.allCases.first, .timetable); XCTAssertEqual(WidgetKind.allCases[1], .next)
        func keys(_ time: DateTime) -> [String] { board.screen(board.widget(def.id)!, now: time).rows.map { $0.key } }
        XCTAssertEqual(keys(DateTime(2026, 12, 7, 7, 30)), ["next", "after"])               // vor der Schule
        XCTAssertEqual(keys(DateTime(2026, 12, 7, 8, 0)), ["now", "next", "after"])         // erste Stunde läuft
        XCTAssertEqual(keys(DateTime(2026, 12, 7, 9, 31)), ["pause", "next", "after"])      // Pause
        let schluss = board.screen(board.widget(def.id)!, now: DateTime(2026, 12, 7, 16, 0))
        XCTAssertEqual(schluss.rows.first?.type, .heading); XCTAssertEqual(schluss.rows.first?.title, Texte.naechsteSchluss)
        XCTAssertEqual(screen(def.id).title, Texte.bereichNaechsteStunde)
        XCTAssertEqual(screen(def.id).kidName, "Max Muster")   // Kind wie bei den anderen Widgets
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
        let main = (frame: CGRect(x: 0, y: 0, width: 1440, height: 900), visible: area)
        let second = (frame: CGRect(x: 1440, y: 0, width: 1920, height: 1080), visible: CGRect(x: 1440, y: 0, width: 1920, height: 1080))
        let there = CGPoint(x: 2000, y: 1000)
        XCTAssertEqual(Placement.visible(there, size: size, screens: [main, second]), there)
        XCTAssertEqual(Placement.visible(there, size: size, screens: [main]), CGPoint(x: 1140, y: 875))
        XCTAssertEqual(Placement.visible(CGPoint(x: -900, y: 40), size: size, screens: [main]), CGPoint(x: 0, y: 220))
    }

    /** Der Mittelpunkt entscheidet, nicht der Kopf: wie bei den gemeinsamen Fällen. */
    func testTheCenterDecidesWhichScreenAWindowIsOn() {
        let main = (frame: CGRect(x: 0, y: 0, width: 1440, height: 900), visible: area)
        let second = (frame: CGRect(x: 1440, y: 0, width: 1920, height: 1080), visible: CGRect(x: 1440, y: 0, width: 1920, height: 1080))
        // der Kopf liegt noch auf dem Hauptbildschirm, der Mittelpunkt schon auf dem zweiten: bleibt stehen
        let across = CGPoint(x: 1400, y: 500)
        XCTAssertEqual(Placement.visible(across, size: size, screens: [main, second]), across)
        // der Kopf liegt auf dem zweiten, der Mittelpunkt auf keinem (ohne zweiten Bildschirm): zurück auf den Hauptbildschirm
        XCTAssertEqual(Placement.visible(across, size: size, screens: [main]), CGPoint(x: 1140, y: 500))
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
