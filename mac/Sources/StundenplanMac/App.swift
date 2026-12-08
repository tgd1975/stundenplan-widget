#if canImport(AppKit)
import AppKit

/**
 * Einstieg des Programms. Startargumente (nie mit Zugangsdaten, SI-3):
 *   --demo                       Beispieldaten, kein Netz, kein Schlüsselbund, eigener Ordner
 *   --bildschirmfotos <ordner>   alle Widget-Arten als PNG zeichnen und beenden
 *   --fenster-zaehlen <pid>      Widget-Fenster eines laufenden Programms zählen (CI)
 */
public enum StundenplanApp {
    public static func main(_ arguments: [String] = CommandLine.arguments) {
        func value(_ name: String) -> String? {
            guard let i = arguments.firstIndex(of: name), i + 1 < arguments.count else { return nil }
            return arguments[i + 1]
        }
        if let pid = value("--fenster-zaehlen").flatMap({ Int32($0) }) { exit(countWindows(of: pid)) }

        let app = NSApplication.shared
        app.setActivationPolicy(.accessory)    // kein Dock-Symbol (auch ohne Info.plist)
        do {
            if let dir = value("--bildschirmfotos") {
                try Screenshots.write(to: URL(fileURLWithPath: dir, isDirectory: true))
                exit(0)
            }
            let demo = arguments.contains("--demo")
            if !demo && showRunningInstance() { exit(0) }
            Untis.userAgent = "Mozilla/5.0 (Macintosh; macOS) StundenplanWidget/2.0"
            let store = try demo ? DemoMode.store() : Store()
            let controller = AppController(store: store, demo: demo)
            app.delegate = controller
            withExtendedLifetime(controller) { app.run() }
        } catch {
            FileHandle.standardError.write(Data((StartFehler.text(error) + "\n").utf8))   // nie die Beschreibung (SI-7)
            exit(1)
        }
    }

    /** Läuft das Programm schon, dessen Widgets nach vorn holen. */
    private static func showRunningInstance() -> Bool {
        guard let bundle = Bundle.main.bundleIdentifier else { return false }
        let me = ProcessInfo.processInfo.processIdentifier
        if !NSRunningApplication.runningApplications(withBundleIdentifier: bundle).contains(where: { $0.processIdentifier != me }) {
            return false
        }
        DistributedNotificationCenter.default().postNotificationName(AppController.showNotification, object: nil,
                                                                     userInfo: nil, deliverImmediately: true)
        return true
    }

    /** 0, wenn das Programm Fenster auf der Schreibtisch-Ebene (oder davor) zeigt. */
    private static func countWindows(of pid: Int32) -> Int32 {
        let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] ?? []
        let levels = list.filter { ($0[kCGWindowOwnerPID as String] as? Int32) == pid }
            .compactMap { $0[kCGWindowLayer as String] as? Int }
        let desktop = WidgetPanel.desktopLevel.rawValue
        let widgets = levels.filter { $0 == desktop || $0 == NSWindow.Level.floating.rawValue }
        print("Fenster-Ebenen von \(pid): \(levels.sorted()); Schreibtisch-Ebene \(desktop); Widgets: \(widgets.count)")
        return widgets.isEmpty ? 1 : 0
    }
}
#endif
