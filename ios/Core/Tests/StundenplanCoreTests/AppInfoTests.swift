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
        XCTAssertTrue(AppInfo.licenseText.contains("Copyright (c) 2026 tgd1975"))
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

    /** Der Ort der Widgets steht im Text der Plattform (Texte.swift: iPhone Home-Bildschirm, Mac Schreibtisch). */
    func testDescriptionNamesThePlaceOfTheWidgets() {
        #if os(macOS)
        XCTAssertEqual(AppInfo.about, "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis als Widgets auf dem Schreibtisch.")
        #else
        XCTAssertEqual(AppInfo.about, "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis als Widgets auf dem Home-Bildschirm.")
        #endif
    }

    func testTexts() {
        XCTAssertEqual(AppInfo.licenseLine, "© 2026 tgd1975 · MIT-Lizenz")
        XCTAssertTrue(AppInfo.diagnoseExplanation.contains(
            "Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; Passwörter kommen nie hinein."))
        #if os(macOS)
        XCTAssertTrue(AppInfo.diagnoseExplanation.hasSuffix("Das Ergebnis lässt sich speichern und an eine Fehlermeldung anhängen."))
        #else
        XCTAssertTrue(AppInfo.diagnoseExplanation.hasSuffix("Das Ergebnis lässt sich teilen, zum Beispiel an eine Fehlermeldung anhängen."))
        #endif
        XCTAssertTrue(Diagnose.hint.hasPrefix("Enthalten sind Aufbau und Statuswerte der Serverantworten;"))
    }

    /** Die Info-Texte wie unter Linux (linux/einstellungen.py) – wörtlich. */
    func testInfoTextsAreThoseOfLinux() {
        XCTAssertEqual(AppInfo.unofficial, "stundenplan-widget ist ein eigenes Projekt und nicht von Untis. Untis und WebUntis sind Marken der Untis GmbH.")
        XCTAssertEqual(AppInfo.noTracking, "Keine Werbung, kein Tracking, keine Server außer WebUntis.")
        XCTAssertEqual(AppInfo.diagnosing, "Diagnose wird erstellt … (kann eine halbe Minute dauern)")
        XCTAssertEqual(AppInfo.noAccountForDiagnosis, "Bitte zuerst einen Zugang hinzufügen.")
        XCTAssertEqual(AppInfo.diagnoseButton, "Diagnose erstellen …")
        XCTAssertEqual(AppInfo.diagnoseFailed, "Die Diagnose konnte nicht erstellt werden.")
        XCTAssertEqual(AppInfo.copied, "Kopiert")
    }

    /** Die Oberflächen zeigen den festen Fehlertext und nie Text oder Typ einer Ausnahme (SI-7). Quelltext, weil UIKit/AppKit hier fehlen. */
    func testSurfacesUseTheFixedTexts() throws {
        func source(_ path: String) throws -> String {
            try XCTUnwrap(try? String(contentsOf: repoRoot.appendingPathComponent(path), encoding: .utf8), path)
        }
        let iphone = try source("ios/App/ContentView.swift"), mac = try source("mac/Sources/StundenplanMac/SettingsView.swift")
        for (name, text) in [("iPhone", iphone), ("Mac", mac)] {
            XCTAssertTrue(text.contains("diagnoseNote = AppInfo.diagnoseFailed"), name)
            XCTAssertTrue(text.contains("AppInfo.diagnoseButton"), name)
            XCTAssertFalse(text.contains("konnte nicht gespeichert werden") || text.contains("konnte nicht erstellt werden."), name)
            XCTAssertFalse(text.contains("diagnoseNote = error") && text.contains("localizedDescription"), name)
        }
        XCTAssertTrue(iphone.contains("2_000_000_000"), "„Kopiert“ springt nach 2 s zurück")
        XCTAssertFalse(iphone.contains("Text(\"Diagnose erstellen\")"))
    }

    /** Nur Versionen, keine Namen, Schulen oder Zugänge. */
    func testDebugInfoHasOnlyVersions() {
        let text = AppInfo.debugInfo(system: "macOS", appVersion: "2.0.0", osVersion: OperatingSystemVersion(majorVersion: 14, minorVersion: 5, patchVersion: 0))
        XCTAssertEqual(text, "Stundenplan-Widget 2.0.0\nmacOS 14.5.0")
    }

    /** Dasselbe Beispiel wie in linux/test_stundenplan.py (Info.BEISPIEL), Android und Windows. */
    func testDeviceLinkExample() {
        XCTAssertEqual(
            AppInfo.deviceLinkString(platform: "Linux (Conky)", device: "Müller Laptop X1", system: "Ubuntu 24.04.1 LTS, GNOME (wayland)", version: "2.0.0-beta.7"),
            "https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml&plattform=Linux%20%28Conky%29"
                + "&geraet=M%C3%BCller%20Laptop%20X1&system=Ubuntu%2024.04.1%20LTS%2C%20GNOME%20%28wayland%29&version=2.0.0-beta.7")
    }

    func testDeviceLinkEmptyValuesAndSpecialCharacters() {
        XCTAssertEqual(AppInfo.deviceLinkString(platform: "Android", device: "  ", system: "Android 15", version: " 2.0.0 "),
                       AppInfo.deviceTemplate + "&plattform=Android&system=Android%2015&version=2.0.0")
        XCTAssertEqual(AppInfo.deviceLinkString(platform: "iPhone oder iPad", device: "a&b=c+d/e%#'*~_.-", system: "", version: ""),
                       AppInfo.deviceTemplate + "&plattform=iPhone%20oder%20iPad&geraet=a%26b%3Dc%2Bd%2Fe%25%23%27%2A~_.-")
        XCTAssertEqual(AppInfo.deviceLinkString(platform: "Mac", device: "", system: "", version: ""), AppInfo.deviceTemplate + "&plattform=Mac")
        XCTAssertEqual(URL(string: AppInfo.deviceTemplate)?.scheme, "https")   // SI-5
    }

    func testDeviceLinkOfThisDevice() {
        XCTAssertTrue(AppInfo.deviceLink(system: "iOS").absoluteString.contains("&plattform=iPhone%20oder%20iPad"))
        XCTAssertTrue(AppInfo.deviceLink(system: "macOS").absoluteString.contains("&plattform=Mac&"))
        XCTAssertEqual(AppInfo.deviceLink(system: "macOS").scheme, "https")
    }

    /** SI-7: Rechner- und Benutzername stehen nie im Link; nur die vier Felder der Vorlage. */
    func testDeviceLinkWithoutHostOrUserName() {
        let link = AppInfo.deviceLink(system: "macOS").absoluteString.lowercased()
        let names = link.split(separator: "?")[1].split(separator: "&").map { String($0.split(separator: "=")[0]) }
        XCTAssertTrue(Set(names).isSubset(of: ["template", "plattform", "geraet", "system", "version"]))
        for name in [ProcessInfo.processInfo.hostName, NSUserName()] where name.count >= 4 {
            XCTAssertFalse(link.contains(name.lowercased()), name)
        }
    }

    func testDeviceModelAndSystem() {
        XCTAssertEqual(AppInfo.deviceModel(vendor: "samsung", product: "SM-S918B"), "samsung SM-S918B")
        XCTAssertEqual(AppInfo.deviceModel(vendor: "LENOVO", product: "LENOVO 20XW"), "LENOVO 20XW")
        XCTAssertEqual(AppInfo.deviceModel(vendor: "", product: "Pixel 7"), "Pixel 7")
        XCTAssertEqual(AppInfo.deviceModel(vendor: "Dell", product: ""), "Dell")
        XCTAssertEqual(AppInfo.systemShort(system: "iOS", osVersion: OperatingSystemVersion(majorVersion: 18, minorVersion: 2, patchVersion: 0)), "iOS 18.2")
        XCTAssertEqual(AppInfo.systemShort(system: "macOS", osVersion: OperatingSystemVersion(majorVersion: 15, minorVersion: 1, patchVersion: 1)), "macOS 15.1.1")
    }
}
