import XCTest
@testable import StundenplanMac
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif

final class StoreTests: StoreTestCase {
    /** SI-3: Das Passwort steht in keiner Datei, nur im Schlüsselspeicher. */
    func testPasswordOnlyInSecretStore() throws {
        let password = "GanzGeheim-4711"
        try store.saveAccount(account(), password: password)
        store.saveData(account(), AccountData(fetchedAt: 1))
        XCTAssertEqual(secrets.items, ["a1": password])
        XCTAssertEqual(try files(), ["config.json", "state-a1.json"])
        for name in try files() {
            let text = try String(contentsOf: dir.appendingPathComponent(name), encoding: .utf8)
            XCTAssertFalse(text.contains(password), name)
            XCTAssertFalse(text.contains(Data(password.utf8).base64EncodedString()), name)
        }
    }

    /** SI-6: Ordner 0700, Dateien 0600 – auch mit umask 022 und 000. */
    func testPrivatePermissions() throws {
        for mask in [mode_t(0o022), mode_t(0)] {
            let before = umask(mask)
            defer { umask(before) }
            try store.saveAccount(account(), password: "x")
            store.saveData(account(), AccountData(fetchedAt: 1))
            store.errors.log(UntisError(1, "x"))
            XCTAssertEqual(try mode(dir), 0o700)
            for name in try files() { XCTAssertEqual(try mode(dir.appendingPathComponent(name)), 0o600, name) }
        }
        XCTAssertEqual(try files(), ["config.json", "error.log", "state-a1.json"])   // keine Reste vom Schreiben
    }

    /** SI-6: zu offene Rechte werden beim Start nachgezogen. */
    func testPermissionsAreTightenedOnStart() throws {
        try store.saveAccount(account(), password: "x")
        let config = dir.appendingPathComponent("config.json")
        XCTAssertEqual(chmod(config.path, 0o644), 0)
        XCTAssertEqual(chmod(dir.path, 0o755), 0)
        _ = try Store(dir: dir, secrets: secrets)
        XCTAssertEqual(try mode(dir), 0o700)
        XCTAssertEqual(try mode(config), 0o600)
    }

    /** SI-6: Zugang entfernen löscht Passwort und Zwischenspeicher. */
    func testRemoveAccount() throws {
        try store.saveAccount(account(), password: "x")
        try store.saveAccount(account("b2", user: "eltern"), password: "y")
        store.saveData(account(), AccountData(fetchedAt: 1))
        try store.updateConfig { c in
            c.aliases = ["a1:1": "Max", "b2:2": "Mia"]
            c.birthdays = ["a1:1": "1.2."]
            var w = WidgetDef(id: "w1")
            w.kid = "a1:1"
            c.widgets = [w]
        }
        try store.removeAccount("a1")
        let cfg = store.loadConfig()
        XCTAssertEqual(cfg.accounts.map { $0.id }, ["b2"])
        XCTAssertEqual(cfg.aliases, ["b2:2": "Mia"])
        XCTAssertEqual(cfg.birthdays, [:])
        XCTAssertEqual(cfg.widgets.first?.kid, WidgetSpec.all)
        XCTAssertEqual(secrets.items, ["b2": "y"])
        XCTAssertEqual(try files(), ["config.json"])
    }

    /** SI-2: Schlägt der Schlüsselbund fehl, wird nichts gespeichert. */
    func testNothingSavedWithoutSecretStore() throws {
        secrets.failure = SecretError(message: "Schlüsselbund nicht verfügbar", status: -1)
        XCTAssertThrowsError(try store.saveAccount(account(), password: "x"))
        XCTAssertEqual(try files(), [])
        XCTAssertEqual(store.loadConfig().accounts, [])
    }

    func testNewAccountNeedsPassword() throws {
        XCTAssertThrowsError(try store.saveAccount(account(), password: nil))
        XCTAssertThrowsError(try store.saveAccount(account(), password: ""))
        XCTAssertEqual(store.loadConfig().accounts, [])
    }

    /** Neues Passwort: alter Stand samt „Passwort falsch“ gilt nicht mehr; ohne Passwort bleibt er. */
    func testNewPasswordDropsCache() throws {
        try store.saveAccount(account(), password: "falsch")
        store.saveData(account(), AccountData(fetchedAt: 1, error: "Passwort falsch", errorCode: -8504))
        let revision = store.revision("a1")
        try store.saveAccount(account(), password: nil)
        XCTAssertEqual(store.loadData(account()).errorCode, -8504)
        XCTAssertEqual(secrets.items["a1"], "falsch")
        try store.saveAccount(account(), password: "richtig")
        XCTAssertEqual(store.loadData(account()), AccountData())
        XCTAssertGreaterThan(store.revision("a1"), revision)
    }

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
        XCTAssertEqual([cfg.refreshMinutes, cfg.opacity, cfg.defaultWidth], [30, 40, 300])
        XCTAssertEqual(cfg.appearance, "auto")
    }

    /** SI-7: Auch bei fremden Fehlern (mit Pfad, Name, Adresse in Text und Zusatzangaben) bleibt nur Typ, Bereich, Nummer und Stelle. */
    func testErrorLogOfForeignErrorsHasNoUserInfo() throws {
        let info: [String: Any] = [NSLocalizedDescriptionKey: "Max Muster bei gym-musterstadt", NSFilePathErrorKey: "/Users/max/Library/x",
                                   NSURLErrorFailingURLStringErrorKey: "https://\(MockDaten.server)/WebUntis"]
        store.errors.log(NSError(domain: NSCocoaErrorDomain, code: 513, userInfo: info))
        let text = try String(contentsOf: dir.appendingPathComponent("error.log"), encoding: .utf8)
        XCTAssertTrue(text.contains("NSCocoaErrorDomain 513"), text)
        for word in ["Max", "Muster", "gym-musterstadt", "/Users", "max", MockDaten.server, "WebUntis"] {
            XCTAssertFalse(text.contains(word), "Protokoll enthält „\(word)“: \(text)")
        }
    }

    /** SI-7: Im Protokoll stehen Fehlertyp und Stelle, keine Texte. */
    func testErrorLogWithoutMessages() throws {
        store.errors.log(UntisError(-8504, "Max Muster: geheimer Text"))
        let text = try String(contentsOf: dir.appendingPathComponent("error.log"), encoding: .utf8)
        XCTAssertTrue(text.contains("UntisError"), text)
        XCTAssertTrue(text.contains("testErrorLogWithoutMessages"), text)
        XCTAssertFalse(text.contains("Max Muster"), text)
        XCTAssertFalse(text.contains("geheim"), text)
    }
}
