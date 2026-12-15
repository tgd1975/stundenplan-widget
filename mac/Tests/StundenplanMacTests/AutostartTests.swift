import XCTest
@testable import StundenplanMac

final class AutostartTests: XCTestCase {
    private var dir: URL!

    override func setUp() {
        super.setUp()
        dir = FileManager.default.temporaryDirectory.appendingPathComponent("mac-test-\(UUID().uuidString)/LaunchAgents")
    }

    override func tearDownWithError() throws {
        try? FileManager.default.removeItem(at: dir.deletingLastPathComponent())
    }

    private func autostart(_ program: String) -> Autostart { Autostart(directory: dir, program: program) }

    func testEnableAndDisable() throws {
        let a = autostart("/Applications/StundenplanWidget.app/Contents/MacOS/StundenplanWidget")
        XCTAssertFalse(a.isEnabled)
        try a.set(false)
        try a.set(true)
        XCTAssertTrue(a.isEnabled)
        XCTAssertEqual(a.file.lastPathComponent, "de.stundenplanwidget.mac.plist")
        let plist = try XCTUnwrap(try PropertyListSerialization.propertyList(from: Data(contentsOf: a.file), format: nil) as? [String: Any])
        XCTAssertEqual(plist["Label"] as? String, "de.stundenplanwidget.mac")
        XCTAssertEqual(plist["ProgramArguments"] as? [String], [a.program])
        XCTAssertEqual(plist["RunAtLoad"] as? Bool, true)
        try a.set(false)
        XCTAssertFalse(a.isEnabled)
    }

    func testMovedAppUpdatesPathOnlyWhenEnabled() throws {
        let moved = autostart("/Users/x/Neu/StundenplanWidget")
        try moved.updatePath()
        XCTAssertFalse(moved.isEnabled)
        try autostart("/Users/x/Alt/StundenplanWidget").set(true)
        try moved.updatePath()
        XCTAssertEqual(moved.registeredProgram, "/Users/x/Neu/StundenplanWidget")
    }

    func testTranslocatedAppIsNotRegistered() throws {
        let a = autostart("/private/var/folders/x/AppTranslocation/123/d/StundenplanWidget.app/Contents/MacOS/StundenplanWidget")
        XCTAssertThrowsError(try a.set(true)) { error in
            XCTAssertEqual((error as? LocalizedError)?.errorDescription, Texte.macAutostartVerschieben)
        }
        XCTAssertFalse(a.isEnabled)
    }

    #if os(macOS)   // unter Linux gibt es keinen Bibliotheksordner
    /** Ohne Angaben: der Ordner der Anmeldeobjekte des Benutzers und das laufende Programm – es wird nichts geschrieben. */
    func testDefaultsPointToTheUsersLaunchAgentsAndTheRunningProgram() {
        let a = Autostart()
        XCTAssertEqual(a.directory.lastPathComponent, "LaunchAgents")
        XCTAssertFalse(a.program.isEmpty)
        XCTAssertEqual(a.file.deletingLastPathComponent().path, a.directory.path)
    }
    #endif
}
