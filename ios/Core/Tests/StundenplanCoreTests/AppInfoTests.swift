import XCTest
@testable import StundenplanCore

final class AppInfoTests: XCTestCase {
    /** Der angezeigte Lizenztext ist der der Datei LICENSE im Repository. */
    func testLicenseTextEqualsLicenseFile() throws {
        let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
        let file = root.appendingPathComponent("LICENSE")
        let text = try XCTUnwrap(try? String(contentsOf: file, encoding: .utf8), "LICENSE nicht gefunden: \(file.path)")
        XCTAssertEqual(AppInfo.licenseText, text.trimmingCharacters(in: .newlines))
        XCTAssertTrue(AppInfo.licenseText.hasPrefix("MIT License"))
        XCTAssertTrue(AppInfo.licenseText.contains(AppInfo.copyright.replacingOccurrences(of: "©", with: "Copyright (c)")))
    }

    func testLinks() {
        XCTAssertEqual(AppInfo.website.absoluteString, "https://tgd1975.github.io/stundenplan-widget/")
        XCTAssertEqual(AppInfo.guide("mac").absoluteString, "https://tgd1975.github.io/stundenplan-widget/anleitung/mac/")
        XCTAssertEqual(AppInfo.guide("iphone").absoluteString, "https://tgd1975.github.io/stundenplan-widget/anleitung/iphone/")
        XCTAssertEqual(AppInfo.source.absoluteString, "https://github.com/tgd1975/stundenplan-widget")
        XCTAssertEqual(AppInfo.issues.absoluteString, "https://github.com/tgd1975/stundenplan-widget/issues/new/choose")
        for url in [AppInfo.website, AppInfo.source, AppInfo.issues, AppInfo.guide("mac")] {
            XCTAssertEqual(url.scheme, "https")   // SI-5
        }
    }

    func testDescriptionNamesThePlaceOfTheWidgets() {
        XCTAssertEqual(AppInfo.about(platform: "iphone"),
                       "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis als Widgets auf dem Home-Bildschirm.")
        XCTAssertEqual(AppInfo.about(platform: "mac"),
                       "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis als Widgets auf dem Schreibtisch.")
    }

    func testTexts() {
        XCTAssertEqual(AppInfo.licenseLine, "© 2026 tgd1975 · MIT-Lizenz")
        XCTAssertTrue(AppInfo.diagnoseExplanation(platform: "mac").contains(
            "Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; Passwörter kommen nie hinein."))
        XCTAssertTrue(AppInfo.diagnoseExplanation(platform: "iphone").hasSuffix("Das Ergebnis lässt sich teilen, zum Beispiel an eine Fehlermeldung anhängen."))
        XCTAssertTrue(AppInfo.diagnoseExplanation(platform: "mac").hasSuffix("Das Ergebnis lässt sich speichern und an eine Fehlermeldung anhängen."))
        XCTAssertTrue(Diagnose.hint.hasPrefix("Enthalten sind Aufbau und Statuswerte der Serverantworten;"))
    }

    /** Nur Versionen, keine Namen, Schulen oder Zugänge. */
    func testDebugInfoHasOnlyVersions() {
        let text = AppInfo.debugInfo(system: "macOS", appVersion: "2.0.0", osVersion: OperatingSystemVersion(majorVersion: 14, minorVersion: 5, patchVersion: 0))
        XCTAssertEqual(text, "Stundenplan-Widget 2.0.0\nmacOS 14.5.0")
    }
}
