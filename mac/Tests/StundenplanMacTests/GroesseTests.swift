import XCTest
@testable import StundenplanMac

/** Größe je Widget und Bildschirmwahl am Mac: Rechnung, Einstellungen, Menü und Auswahl. Die gemeinsamen Fälle: `GemeinsamAnordnungTests`. */
final class GroesseTests: XCTestCase {
    func testStepsStayInTheRange() {
        XCTAssertEqual(Groesse.bigger(100), 105)
        XCTAssertEqual(Groesse.smaller(100), 95)
        XCTAssertEqual(Groesse.bigger(130), 130)
        XCTAssertEqual(Groesse.smaller(70), 70)
        XCTAssertEqual(Groesse.norm(.double(.nan)), 100)
        XCTAssertEqual(Groesse.norm(Double.nan), 100)
        XCTAssertEqual(Groesse.norm(Double.infinity), 100)
        XCTAssertEqual(Groesse.norm(-Double.infinity), 100)
        XCTAssertEqual(Groesse.norm(.string("85")), 100)   // Text ist keine Zahl
    }

    func testWindowSizeAt100PercentIsTheContent() {
        let w = Groesse.windowSize(width: 300, baseHeight: 183.5, fixedHeight: false, scale: 100)
        XCTAssertEqual(w.size, CGSize(width: 300, height: 183.5))   // nichts wird gerundet: wie vor der Größe
        XCTAssertEqual([w.x, w.y], [1, 1])
    }

    func testWindowSizeIsRoundedOnceAndTheContentFillsIt() {
        let w = Groesse.windowSize(width: 300, baseHeight: 183.5, fixedHeight: false, scale: 80)
        XCTAssertEqual(w.size, CGSize(width: 240, height: 147))   // 184 × 0,8 = 147,2: der Inhalt wird auf ganze Punkte aufgerundet
        XCTAssertEqual(w.x, 0.8, accuracy: 1e-9)
        XCTAssertEqual(w.y, 147 / 183.5, accuracy: 1e-9)
        let fixed = Groesse.windowSize(width: 340, baseHeight: 420, fixedHeight: true, scale: 130)
        XCTAssertEqual(fixed.size, CGSize(width: 442, height: 546))
        XCTAssertEqual([fixed.x, fixed.y], [442.0 / 340, 546.0 / 420])
        XCTAssertEqual(Groesse.windowSize(width: 0, baseHeight: 0, fixedHeight: false, scale: 80).x, 1)   // nie durch 0 teilen
    }

    func testPointsMirrorNegatives() {
        XCTAssertEqual(Groesse.scaled(-5, percent: 80), -4)
        XCTAssertEqual(Groesse.scaled(5, percent: 80), 4)
        XCTAssertEqual(Groesse.windowScaled(-352, scale: 130, percent: 150), -686)
    }
}

/** `scale`, `screen` und `screenNr` in der Einstellungsdatei, im Menü und beim Wählen. */
final class GroesseConfigTests: StoreTestCase {
    private func load(_ widgets: String, extra: String = "") throws -> Config {
        try Data(#"{"widgets":[\#(widgets)]\#(extra)}"#.utf8).write(to: dir.appendingPathComponent("config.json"))
        return store.loadConfig()
    }

    func testScaleDefaultsTo100AndIsNormalizedOnReading() throws {
        let cfg = try load(#"{"id":"a"},{"id":"b","scale":87},{"id":"c","scale":"abc"},{"id":"d","scale":true},{"id":"e","scale":9999},{"id":"f","scale":82.5},{"id":"g","scale":null}"#)
        XCTAssertEqual(cfg.widgets.map { $0.scale }, [100, 85, 100, 100, 130, 85, 100])
        XCTAssertEqual(WidgetDef(id: "n").scale, 100)
    }

    func testScaleAndScreenRoundtrip() throws {
        try store.updateConfig { c in
            c.widgets = [WidgetDef(id: "a"), WidgetDef(id: "b")]
            c.setScale("b", 83)
            c.setScale("zz", 70)   // unbekanntes Widget: nichts
            c.screen = "2560x1440+1920+0"
            c.screenNr = 2
        }
        let c = store.loadConfig()
        XCTAssertEqual(c.widgets.map { $0.scale }, [100, 85])
        XCTAssertEqual([c.screen, String(c.screenNr)], ["2560x1440+1920+0", "2"])
        let json = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: dir.appendingPathComponent("config.json"))) as? [String: Any])
        XCTAssertEqual(json["screen"] as? String, "2560x1440+1920+0")
        XCTAssertEqual(((json["widgets"] as? [[String: Any]])?[1])?["scale"] as? Int, 85)
    }

    func testOlderConfigHasNoScreenAndHomeScreenIsTheDefault() throws {
        let c = try load(#"{"id":"a"}"#, extra: #","layout":"zeile""#)
        XCTAssertEqual([c.screen, String(c.screenNr)], ["", "0"])
        let bad = try load(#"{"id":"a"}"#, extra: #","screen":5,"screenNr":-3"#)
        XCTAssertEqual([bad.screen, String(bad.screenNr)], ["", "0"])   // kein Text: Hauptbildschirm
    }

    func testBoardChangesTheSizeInSteps() throws {
        let acc = account("demo", user: "eltern")
        try store.saveAccount(acc, password: "x")
        let board = Board(store: store)
        let id = board.add(.timetable).id
        func scale() -> Int { board.widget(id)!.scale }
        board.biggerScale(id)
        board.biggerScale(id)
        XCTAssertEqual(scale(), 110)
        board.smallerScale(id)
        XCTAssertEqual(scale(), 105)
        board.setScale(id, 1)
        XCTAssertEqual(scale(), 70)
        board.smallerScale(id)
        XCTAssertEqual(scale(), 70)
        board.resetScale(id)
        XCTAssertEqual(scale(), 100)
    }
}

/** Auswahl „Bildschirm“ im Reiter Anordnung. */
final class MonitorChoiceTests: XCTestCase {
    private func monitor(_ w: Int, _ h: Int, _ x: Int, _ y: Int, primary: Bool = false) -> Monitor {
        Monitor(width: w, height: h, x: x, y: y, primary: primary, workArea: CGRect(x: x, y: y, width: w, height: h))
    }

    private let two = [Monitor(width: 1920, height: 1080, x: 0, y: 0, primary: true, workArea: CGRect(x: 0, y: 25, width: 1920, height: 1055)),
                       Monitor(width: 2560, height: 1440, x: 1920, y: 0, primary: false, workArea: CGRect(x: 1920, y: 0, width: 2560, height: 1440))]

    func testMainScreenAndTheOthersWithTheirDescription() {
        let state = Monitors.choices(two, stored: "", storedNumber: 0)
        XCTAssertEqual(state.choices.map { $0.key }, ["", "2560x1440+1920+0"])
        XCTAssertEqual(state.choices.map { $0.text }, ["Hauptbildschirm", "Bildschirm 2 · 2560 × 1440 · rechts vom Hauptbildschirm"])
        XCTAssertEqual(state.choices.map { $0.number }, [0, 2])
        XCTAssertFalse(state.missing)
    }

    func testAMissingScreenStaysSelectableAndKeepsItsNumber() {
        let state = Monitors.choices([two[0]], stored: "2560x1440+1920+0", storedNumber: 2)
        XCTAssertTrue(state.missing)
        XCTAssertEqual(state.choices.last, ScreenChoice(key: "2560x1440+1920+0", number: 2, text: "Bildschirm 2 (nicht angeschlossen)"))
        XCTAssertEqual(Monitors.choices([two[0]], stored: "x", storedNumber: 0).choices.last?.number, 2)   // keine Nummer gemerkt: die nächste
        XCTAssertEqual(Monitors.choose([two[0]], stored: "2560x1440+1920+0")?.index, 0)   // es gilt der Hauptbildschirm
        XCTAssertEqual(Monitors.choose([two[0]], stored: "2560x1440+1920+0")?.found, false)
    }

    func testNoScreensAtAll() {
        XCTAssertNil(Monitors.choose([], stored: ""))
        XCTAssertEqual(Monitors.choices([], stored: "", storedNumber: 0).choices.map { $0.key }, [""])
        XCTAssertEqual(Monitors.describe([], 0), "")
        XCTAssertEqual(Monitors.list([]), [])
        XCTAssertNil(Monitors.mainIndex([]))
    }

    func testPositionFollowsTheLargerOffsetAndHorizontalWinsATie() {
        let main = monitor(1920, 1080, 0, 0, primary: true)
        XCTAssertEqual(Monitors.side(monitor(1920, 1080, 0, 1080), main: main), .below)
        XCTAssertEqual(Monitors.side(monitor(1920, 1080, 0, -1080), main: main), .above)
        XCTAssertEqual(Monitors.side(monitor(1920, 1080, 1920, 1080), main: main), .right)   // gleicher Versatz: waagrecht
        XCTAssertEqual(Monitors.key(monitor(1920, 1080, -1920, 0), main: main), "1920x1080-1920+0")
        XCTAssertEqual(Monitors.describe([main, monitor(1920, 1080, 0, -1080)], 1), "Bildschirm 2 · 1920 × 1080 · über dem Hauptbildschirm")
        XCTAssertEqual(Monitors.describe([main, monitor(1920, 1080, -1920, 0)], 1), "Bildschirm 2 · 1920 × 1080 · links vom Hauptbildschirm")
        XCTAssertEqual(Monitors.describe([main, monitor(1920, 1080, 0, 1080)], 1), "Bildschirm 2 · 1920 × 1080 · unter dem Hauptbildschirm")
    }

    func testFirstScreenIsTheMainOneWhenNoneIsMarked() {
        let plain = [monitor(1920, 1080, 0, 0), monitor(1920, 1080, 1920, 0)]
        XCTAssertEqual(Monitors.mainIndex(plain), 0)
        XCTAssertEqual(Monitors.ordered([monitor(1, 1, 0, 0), monitor(1, 1, 5, 0, primary: true)]), [1, 0])
    }

    func testListTurnsTheYAxisAround() {
        // Hauptbildschirm 1440 × 900 mit Menüleiste (25) und Dock unten (60); zweiter links, 100 Punkte höher als der Hauptbildschirm
        let screens: [(frame: CGRect, visible: CGRect)] = [
            (CGRect(x: 0, y: 0, width: 1440, height: 900), CGRect(x: 0, y: 60, width: 1440, height: 815)),
            (CGRect(x: -1920, y: 100, width: 1920, height: 1080), CGRect(x: -1920, y: 100, width: 1920, height: 1080)),
        ]
        let mons = Monitors.list(screens)
        XCTAssertEqual(mons.map { [$0.width, $0.height, $0.x, $0.y] }, [[1440, 900, 0, 0], [1920, 1080, -1920, -280]])   // 900 − 1180
        XCTAssertEqual(mons[0].workArea, CGRect(x: 0, y: 25, width: 1440, height: 815))
        XCTAssertEqual(mons[1].workArea, CGRect(x: -1920, y: -280, width: 1920, height: 1080))
        XCTAssertEqual(mons[0].appKitWorkArea(mainMaxY: 900), screens[0].visible)
        XCTAssertEqual(mons[1].appKitWorkArea(mainMaxY: 900), screens[1].visible)
        XCTAssertEqual(mons.map { $0.primary }, [true, false])
        XCTAssertEqual(Monitors.appKitY(Monitors.appKitY(37, mainMaxY: 900), mainMaxY: 900), 37)
        XCTAssertEqual(Monitors.key(mons[1], main: mons[0]), "1920x1080-1920-280")
    }
}
