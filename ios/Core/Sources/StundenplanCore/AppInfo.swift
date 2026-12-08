import Foundation

/*
 * Texte und Adressen der Info (iPhone und Mac), wie das Info-Fenster unter Linux
 * (linux/einstellungen.py: show_about, debug_info). Ein Ort, damit beide Apple-Plattformen
 * dasselbe zeigen.
 */
enum AppInfo {
    static let name = "Stundenplan-Widget"
    static let copyright = "© 2026 tgd1975"
    static let licenseName = "MIT-Lizenz"

    /** Beschreibung wie unter Linux, der Ort der Widgets je Plattform: "mac" (Schreibtisch) oder "iphone" (Home-Bildschirm). */
    static func about(platform: String) -> String {
        "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis "
            + (platform == "iphone" ? "als Widgets auf dem Home-Bildschirm." : "als Widgets auf dem Schreibtisch.")
    }
    static let unofficial = "Inoffizielles Projekt, nicht mit der Untis GmbH verbunden."
    static let noTracking = "Keine Werbung, kein Tracking, keine Server außer WebUntis."

    /** Zeile über dem Lizenztext: "© 2026 tgd1975 · MIT-Lizenz". */
    static var licenseLine: String { "\(copyright) · \(licenseName)" }
    static let licenseLink = "Lizenztext anzeigen"

    /** Erklärtexte unter "Fehlerbehandlung". */
    static let debugExplanation = "Für Fehlermeldungen: Versionen, ohne Namen, Schulen oder Zugänge."
    static func diagnoseExplanation(platform: String) -> String {
        "Die Diagnose zeichnet auf, wie WebUntis auf deine Zugänge antwortet. Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; Passwörter kommen nie hinein. "
            + (platform == "iphone" ? "Das Ergebnis lässt sich teilen, zum Beispiel an eine Fehlermeldung anhängen."
                                      : "Das Ergebnis lässt sich speichern und an eine Fehlermeldung anhängen.")
    }
    static let noAccountForDiagnosis = "Bitte zuerst einen Zugang hinzufügen."
    static let diagnosing = "Diagnose wird erstellt … (kann eine halbe Minute dauern)"
    static let copied = "Kopiert"
    static let diagnoseButton = "Diagnose erstellen …"
    /** Fester Text, wenn die Diagnose scheitert: nie Text oder Typ einer Ausnahme (SI-7), wie DIAGNOSE_FEHLER unter Linux. */
    static let diagnoseFailed = "Die Diagnose konnte nicht erstellt werden."

    static let website = URL(string: "https://tgd1975.github.io/stundenplan-widget/")!
    static let source = URL(string: "https://github.com/tgd1975/stundenplan-widget")!
    static let issues = URL(string: "https://github.com/tgd1975/stundenplan-widget/issues/new/choose")!

    /** Anleitung der Plattform: "mac" oder "iphone". */
    static func guide(_ platform: String) -> URL { website.appendingPathComponent("anleitung/\(platform)/") }

    /** Dateiname der Diagnose (Vorgabe im Speichern-Dialog und beim Teilen). */
    static let diagnoseFile = "stundenplan-diagnose.json"

    /** Version der App ("2.0.0"), "?" außerhalb eines Pakets. */
    static var version: String { Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "?" }

    /**
     * Für Fehlermeldungen: Versionen ohne Namen, Schulen oder Zugänge (SI-7).
     * `system` ist "macOS" oder "iOS".
     */
    static func debugInfo(system: String, appVersion: String = AppInfo.version,
                          osVersion: OperatingSystemVersion = ProcessInfo.processInfo.operatingSystemVersion) -> String {
        "\(name) \(appVersion)\n\(system) \(osVersion.majorVersion).\(osVersion.minorVersion).\(osVersion.patchVersion)"
    }

    /** Text der Lizenz (gleich LICENSE im Repository, ein Test prüft das). */
    static let licenseText = """
MIT License

Copyright (c) 2026 tgd1975

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
}
