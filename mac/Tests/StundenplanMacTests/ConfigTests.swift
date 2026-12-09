import XCTest
@testable import StundenplanMac

/** Was nur der Mac in seiner Einstellungsdatei hat: Widget-Fenster, Anordnung, Aussehen. Speicher: Tests im Datenkern. */
final class ConfigTests: StoreTestCase {
    func testWidgetsAndSettingsRoundtrip() throws {
        try store.updateConfig { c in
            var w = WidgetDef(id: "w1", kind: .combined, width: 9999)
            w.kid = "a1:1234"
            w.section = "exams"
            w.tabs = ["exams", "quatsch", "classreg"]
            w.x = -120.5
            w.y = 300
            w.topMost = true
            c.widgets = [w, WidgetDef(id: "w2", kind: .overview, width: 1)]
            c.appearance = "dark"
            c.opacity = 70
            c.defaultWidth = 400
            c.refreshMinutes = 60
            c.theme = ThemeSettings(theme: "saisonal", festival: "chanukka", islamicOffset: -1)
        }
        let cfg = try Store(dir: dir, secrets: secrets).loadConfig()
        XCTAssertEqual(cfg.widgets[0].widgetKind, .combined)
        XCTAssertEqual(cfg.widgets[0].kid, "a1:1234")
        XCTAssertEqual(cfg.widgets[0].section, "exams")
        XCTAssertEqual(cfg.widgets[0].tabs, ["exams", "classreg"])
        XCTAssertEqual(cfg.widgets[0].x, -120.5)
        XCTAssertEqual(cfg.widgets[0].y, 300)
        XCTAssertTrue(cfg.widgets[0].topMost)
        XCTAssertEqual(cfg.widgets.map { $0.width }, [Config.maxWidth, Config.minWidth])
        XCTAssertNil(cfg.widgets[1].x)
        XCTAssertEqual([cfg.appearance, "\(cfg.opacity)", "\(cfg.defaultWidth)", "\(cfg.refreshMinutes)"], ["dark", "70", "400", "60"])
        XCTAssertEqual(cfg.theme, ThemeSettings(theme: "saisonal", festival: "chanukka", islamicOffset: -1))
    }

    func testUnknownValuesFallBack() throws {
        let json = #"{"accounts":[],"widgets":[{"id":"w","kind":"mensa","section":"x"}],"refreshMinutes":1,"opacity":5,"appearance":"neon"}"#
        try Data(json.utf8).write(to: dir.appendingPathComponent("config.json"))
        let cfg = store.loadConfig()
        XCTAssertEqual(cfg.widgets.first?.kind, "timetable")
        XCTAssertEqual(cfg.widgets.first?.section, "timetable")
        XCTAssertEqual(cfg.widgets.first?.tabs, [])               // ältere Einstellungen ohne tabs: alle Reiter
        XCTAssertEqual([cfg.refreshMinutes, cfg.opacity, cfg.defaultWidth], [5, 40, 300])
        XCTAssertEqual(cfg.appearance, "auto")
    }

    /** Zugang entfernen: Widgets, die sein Kind zeigten, zeigen wieder alle. */
    func testRemovingAnAccountResetsItsKidInWidgets() throws {
        try store.saveAccount(account(), password: "x")
        try store.saveAccount(account("b2", user: "eltern"), password: "y")
        try store.updateConfig { c in
            var w = WidgetDef(id: "w1")
            w.kid = "a1:1"
            var other = WidgetDef(id: "w2")
            other.kid = "b2:2"
            c.widgets = [w, other]
        }
        try store.removeAccount("a1")
        XCTAssertEqual(store.loadConfig().widgets.map { $0.kid }, [WidgetSpec.all, "b2:2"])
    }

    /** Die gemeinsamen und die Mac-Einstellungen stehen flach in derselben config.json. */
    func testSharedAndMacSettingsShareOneFlatFile() throws {
        try store.updateConfig { c in
            c.refreshMinutes = 45
            c.opacity = 70
            c.accounts = [account()]
        }
        let json = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: dir.appendingPathComponent("config.json"))) as? [String: Any])
        XCTAssertEqual(json["refreshMinutes"] as? Int, 45)
        XCTAssertEqual(json["opacity"] as? Int, 70)
        XCTAssertNotNil(json["accounts"])
        XCTAssertNil(json["basic"])
    }
}
