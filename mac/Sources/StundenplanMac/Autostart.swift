import Foundation

/**
 * „Beim Anmelden starten“ über einen LaunchAgent in ~/Library/LaunchAgents. Kein SMAppService:
 * dessen Verhalten bei Ad-hoc-Signatur lässt sich nicht prüfen.
 */
struct Autostart {
    static let label = "de.stundenplanwidget.mac"

    var directory: URL = FileManager.default.urls(for: .libraryDirectory, in: .userDomainMask)[0]
        .appendingPathComponent("LaunchAgents", isDirectory: true)
    var program: String = Bundle.main.executableURL?.path ?? CommandLine.arguments[0]

    var file: URL { directory.appendingPathComponent(Autostart.label + ".plist") }

    var isEnabled: Bool { FileManager.default.fileExists(atPath: file.path) }

    /** macOS startet frisch heruntergeladene Apps aus einem zufälligen, flüchtigen Ordner. */
    var isTranslocated: Bool { program.contains("/AppTranslocation/") }

    struct Translocated: LocalizedError {
        var errorDescription: String? {
            "Bitte StundenplanWidget zuerst in den Ordner „Programme“ ziehen und von dort öffnen."
        }
    }

    /** Programm, das beim Anmelden gestartet wird (nil = keiner eingetragen). */
    var registeredProgram: String? {
        guard let data = try? Data(contentsOf: file),
              let plist = try? PropertyListSerialization.propertyList(from: data, format: nil) as? [String: Any]
        else { return nil }
        return (plist["ProgramArguments"] as? [String])?.first
    }

    func set(_ on: Bool) throws {
        if !on {
            if isEnabled { try FileManager.default.removeItem(at: file) }
            return
        }
        if isTranslocated { throw Translocated() }
        let plist: [String: Any] = [
            "Label": Autostart.label,
            "ProgramArguments": [program],
            "RunAtLoad": true,
            "LimitLoadToSessionType": "Aqua",
        ]
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        try PropertyListSerialization.data(fromPropertyList: plist, format: .xml, options: 0).write(to: file, options: .atomic)
    }

    /** Beim Start: Wurde die App verschoben, zeigt der Eintrag wieder auf sie. */
    func updatePath() throws {
        if isEnabled && !isTranslocated && registeredProgram != program { try set(true) }
    }
}
