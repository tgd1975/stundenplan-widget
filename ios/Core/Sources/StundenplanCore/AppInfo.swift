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

    /** Text des Links, der die Vorlage „Auf meinem Gerät geprüft“ schon ausgefüllt öffnet. */
    static let deviceLinkText = "Auf meinem Gerät geprüft"
    static let deviceTemplate = "https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml"

    /**
     * Adresse der Issue-Vorlage geraet.yml, schon ausgefüllt (wie geraet_link in linux/stundenplan.py; die Namen sind die
     * ids der Felder). Werte getrimmt, UTF-8, jedes Byte außer A-Z a-z 0-9 - . _ ~ als %XX; ein leerer Wert fällt weg.
     * Nie Rechner-, Benutzername, Seriennummer oder Zugang (SI-7).
     */
    static func deviceLinkString(platform: String, device: String, system: String, version: String) -> String {
        let unreserved = CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")
        var text = deviceTemplate
        for (name, raw) in [("plattform", platform), ("geraet", device), ("system", system), ("version", version)] {
            let value = raw.trimmingCharacters(in: .whitespacesAndNewlines)
            if value.isEmpty { continue }
            text += "&\(name)=\(value.addingPercentEncoding(withAllowedCharacters: unreserved) ?? "")"
        }
        return text
    }

    /** Hersteller und Modell zu einem Gerätenamen; steht der Hersteller schon am Anfang des Modells, nicht doppelt. */
    static func deviceModel(vendor: String, product: String) -> String {
        let v = vendor.trimmingCharacters(in: .whitespacesAndNewlines), p = product.trimmingCharacters(in: .whitespacesAndNewlines)
        if v.isEmpty || p.lowercased().hasPrefix(v.lowercased()) { return p }
        return "\(v) \(p)".trimmingCharacters(in: .whitespaces)
    }

    /** Betriebssystem für die Vorlage: "iOS 18.2" oder "macOS 15.1"; die Patch-Nummer nur, wenn sie nicht 0 ist. */
    static func systemShort(system: String, osVersion: OperatingSystemVersion = ProcessInfo.processInfo.operatingSystemVersion) -> String {
        let patch = osVersion.patchVersion > 0 ? ".\(osVersion.patchVersion)" : ""
        return "\(system) \(osVersion.majorVersion).\(osVersion.minorVersion)\(patch)"
    }

    /** Modellkennung des Geräts ("iPhone15,2", "Mac14,2"); leer, wenn das System sie nicht nennt. */
    static func deviceIdentifier() -> String {
#if os(macOS)
        var size = 0
        guard sysctlbyname("hw.model", nil, &size, nil, 0) == 0, size > 0 else { return "" }
        var buffer = [CChar](repeating: 0, count: size)
        guard sysctlbyname("hw.model", &buffer, &size, nil, 0) == 0 else { return "" }
        return String(cString: buffer)
#elseif canImport(Darwin)
        var info = utsname()
        uname(&info)
        return withUnsafeBytes(of: &info.machine) { raw in
            String(cString: raw.bindMemory(to: CChar.self).baseAddress!)
        }
#else
        return ""
#endif
    }

    /** Die Vorlage für dieses Gerät; `system` ist "macOS" oder "iOS". */
    static func deviceLink(system: String) -> URL {
        let platform = system == "macOS" ? "Mac" : "iPhone oder iPad"
        let v = version == "?" ? "" : version
        return URL(string: deviceLinkString(platform: platform, device: deviceIdentifier(), system: systemShort(system: system), version: v))!
    }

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
