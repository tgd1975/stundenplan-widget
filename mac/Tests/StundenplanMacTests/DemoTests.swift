import XCTest
@testable import StundenplanMac

/** --demo und --bildschirmfotos: eigener Ordner, kein Schlüsselbund. */
final class DemoTests: XCTestCase {
    func testDemoUsesOwnFolderAndNoSecrets() throws {
        let store = try DemoMode.store(DateTime(2026, 12, 7, 9, 41))
        defer { try? FileManager.default.removeItem(at: store.dir) }
        XCTAssertTrue(store.dir.lastPathComponent.hasPrefix("StundenplanWidget-Demo-"))
        XCTAssertNotEqual(store.dir.standardizedFileURL, Store.defaultDir.standardizedFileURL)
        XCTAssertTrue(store.secrets is DemoMode.NoSecrets)
        XCTAssertThrowsError(try store.secrets.get("demo"))
        let cfg = store.loadConfig()
        XCTAssertEqual(cfg.widgets.map { $0.widgetKind }, WidgetKind.allCases)
        XCTAssertEqual(store.views(cfg).first?.data.children.count, 2)
    }
}
