import Foundation
import WidgetKit

/*
 * Was nur das iPhone hat: der gemeinsame Ordner von App und Widgets (App Group), das Schlüsselbund mit Zugriffsgruppe,
 * die Sperre über Prozesse und das Neuzeichnen der Widgets nach einem Abruf. Speicher, Abruf und Zugangsformular selbst
 * stehen im Datenkern (`ConfigStore`, `Refresher`, `AccountForm`) und sind dieselben wie am Mac.
 */
enum Phone {
    static let defaultGroup = "group.de.stundenplanwidget.app"

    /**
     * App-Group-Kennung. AltStore benennt sie beim Signieren mit einer kostenlosen Apple-ID um
     * und trägt die neue in ALTAppGroups (Info.plist) ein – in der App und im Widget.
     */
    static let group: String? = {
        var candidates: [String] = []
        if let g = Bundle.main.object(forInfoDictionaryKey: "ALTAppGroups") as? [String] { candidates += g }
        // Widget-Erweiterung: PlugIns/X.appex → Info.plist der App
        let appInfo = Bundle.main.bundleURL.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Info.plist")
        if Bundle.main.bundleURL.pathExtension == "appex", let d = NSDictionary(contentsOf: appInfo),
           let g = d["ALTAppGroups"] as? [String] {
            candidates += g
        }
        candidates.append(defaultGroup)
        return candidates.first { FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: $0) != nil }
    }()

    /** true = App und Widgets teilen sich die Daten (App Group verfügbar). */
    static var isShared: Bool { group != nil }

    private static let dir: URL = {
        if let g = group, let u = FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: g) { return u }
        // Ohne App Group (z. B. Simulator ohne Signatur): nur die App selbst sieht ihre Daten.
        return FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
    }()

    /**
     * Der Speicher von App und Widgets. Lässt sich der Ordner nicht anlegen, gibt es keinen Ausweichordner (SI-6): der
     * Speicher ist dann nicht verfügbar, liest nichts, schreibt nichts und nennt den Grund (`isAvailable`, Fehlertext
     * `Texte.einstSpeicherNichtVerfuegbar`).
     */
    static let store: ConfigStore<BasicConfig> = {
        let secrets = Keychain(groups: [group, nil])
        let lock = FileSessionLock(path: dir.appendingPathComponent("refresh.lock").path)
        let runState = FileRunState(url: dir.appendingPathComponent("runtime.json"))
        do {
            return try ConfigStore(dir: dir, secrets: secrets, sessionLock: lock, runState: runState, ownFolder: false)
        } catch {
            return ConfigStore(unavailable: dir, secrets: secrets, sessionLock: lock, runState: runState)
        }
    }()

    /**
     * Abruf für App und Widgets. Die Widgets laden etwas früher als die Einstellung sagt (höchstens 5 min Puffer, nie
     * unter 10 min), damit die Anzeige zum Ablauf frisch ist.
     */
    static let refresher = Refresher(store: store, minAge: { max(10, $0 - 5) })

    /** Abruf außerhalb des Haupt-Threads, danach (wenn geladen wurde) alle Widgets neu zeichnen. */
    @discardableResult
    static func refresh(force: Bool) async -> Bool {
        let fetched = await Task.detached(priority: .userInitiated) { refresher.run(force: force) }.value
        if fetched || force { WidgetCenter.shared.reloadAllTimelines() }
        return fetched
    }
}

typealias Config = BasicConfig
