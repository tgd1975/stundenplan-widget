#if canImport(AppKit)
import XCTest
@testable import StundenplanMac

/** Die Bildschirmwahl im Einstellungsfenster: was gespeichert wird und was nicht. Die Auswahl selbst: `MonitorChoiceTests`. */
final class SettingsModelScreenTests: StoreTestCase {
    private let two = [Monitor(width: 1920, height: 1080, x: 0, y: 0, primary: true, workArea: CGRect(x: 0, y: 25, width: 1920, height: 1055)),
                       Monitor(width: 2560, height: 1440, x: 1920, y: 0, primary: false, workArea: CGRect(x: 1920, y: 0, width: 2560, height: 1440))]

    private func model() -> SettingsModel {
        let model = SettingsModel(store: store, autostart: Autostart(directory: store.dir), demo: true)
        model.monitors = two     // statt der Bildschirme dieses Rechners
        return model
    }

    func testChoosingTheSecondScreenSavesKeyAndNumber() {
        let model = model()
        var notified = 0
        model.changed = { notified += 1 }
        model.chooseScreen("2560x1440+1920+0")
        XCTAssertEqual(store.loadConfig().screen, "2560x1440+1920+0")
        XCTAssertEqual(store.loadConfig().screenNr, 2)
        XCTAssertEqual(notified, 1)
    }

    func testChoosingTheMainScreenSavesAnEmptyKey() throws {
        try store.updateConfig { $0.screen = "2560x1440+1920+0"; $0.screenNr = 2 }
        let model = model()
        model.chooseScreen("")
        XCTAssertEqual(store.loadConfig().screen, "")
        XCTAssertEqual(store.loadConfig().screenNr, 0)   // der Hauptbildschirm hat keine Nummer in der Einstellung
    }

    func testAnUnknownOrUnchangedScreenChangesNothing() throws {
        let model = model()
        var notified = 0
        model.changed = { notified += 1 }
        model.chooseScreen("1x1+9+9")   // nicht in der Auswahl
        model.chooseScreen("")          // schon gewählt
        XCTAssertEqual(store.loadConfig().screen, "")
        XCTAssertEqual(notified, 0)
    }

    func testAMissingScreenStaysSelected() throws {
        try store.updateConfig { $0.screen = "2560x1440+1920+0"; $0.screenNr = 2 }
        let model = model()
        model.monitors = [two[0]]     // abgesteckt
        XCTAssertTrue(model.screenChoices.missing)
        XCTAssertEqual(store.loadConfig().screen, "2560x1440+1920+0")   // die Einstellung bleibt
    }
}
#endif
