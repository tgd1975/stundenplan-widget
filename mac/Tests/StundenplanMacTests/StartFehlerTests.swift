import XCTest
@testable import StundenplanMac

/** Fehler beim Start (stderr, Konsole): nur ein fester Satz und der Typ, nie die Beschreibung (SI-7). */
final class StartFehlerTests: XCTestCase {
    private struct Eigen: Error, CustomStringConvertible { var description: String { "Max Muster eltern@gym-musterstadt \(MockDaten.server) /Users/max" } }

    func testNamesOnlyTheType() {
        let text = StartFehler.text(Eigen())
        XCTAssertEqual(text, "StundenplanWidget: Unerwarteter Fehler (Eigen)")
        for word in ["Max", "Muster", "eltern", "gym-musterstadt", MockDaten.server, "/Users"] { XCTAssertFalse(text.contains(word), word) }
    }

    func testNSErrorDescriptionIsNotUsed() {
        let e = NSError(domain: NSCocoaErrorDomain, code: 4, userInfo: [NSLocalizedDescriptionKey: "Datei /Users/max/x fehlt bei \(MockDaten.server)"])
        let text = StartFehler.text(e)
        XCTAssertFalse(text.contains("/Users"))
        XCTAssertFalse(text.contains(MockDaten.server))
    }

    func testAppUsesIt() throws {
        let app = try String(contentsOfFile: URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/StundenplanMac/App.swift").path, encoding: .utf8)
        XCTAssertTrue(app.contains("StartFehler.text(error)"))
        XCTAssertFalse(app.contains("localizedDescription"))
    }
}
