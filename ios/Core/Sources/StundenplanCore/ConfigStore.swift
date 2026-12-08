import Foundation

/*
 * Einstellungen, Zwischenspeicher je Zugang und Zustand der Widgets als JSON-Dateien in einem Ordner, Passwörter im
 * Schlüsselspeicher. iPhone (App und Widgets, Ordner = App Group) und Mac (Application Support) benutzen dasselbe;
 * sie unterscheiden sich nur in der Einstellungsdatei (`StoreConfig`), im Ordner, im Schlüsselspeicher und in der Sperre.
 */

/** Zustand eines Widgets, das ◀ ▶ oder Reiter hat (WidgetKit kennt keine Widget-IDs: Schlüssel = Art|Kind|Reiter). */
struct WidgetState: Codable, Equatable {
    var index = 0
    var section: String?
}

/** Was Abruf und Zugangsformular vom Speicher brauchen – unabhängig von der Einstellungsdatei der Plattform. */
protocol AccountStore: AnyObject {
    var secrets: SecretStore { get }
    var errors: ErrorLog { get }
    var sessionLock: SessionLock { get }
    var runState: RunState { get }

    func basicConfig() -> BasicConfig
    /** Zählt bei jeder Änderung eines Zugangs hoch – ein laufender Abruf verwirft dann sein Ergebnis. */
    func revision(_ id: String) -> Int
    func loadData(_ acc: Account) -> AccountData
    func saveData(_ acc: Account, _ data: AccountData)
    func newId(_ used: [String]) -> String
    /** password nil = unverändert. */
    func saveAccount(_ acc: Account, password: String?) throws
}

final class ConfigStore<C: StoreConfig>: AccountStore {
    let dir: URL
    let secrets: SecretStore
    let errors: ErrorLog
    let sessionLock: SessionLock
    let runState: RunState
    /** false: der Ordner ließ sich nicht anlegen – der Speicher liest nichts und schreibt nichts (SI-6, kein Ausweichordner). */
    let isAvailable: Bool
    private let lock = NSRecursiveLock()
    private var revisions: [String: Int] = [:]

    init(dir: URL, secrets: SecretStore = Keychain(), sessionLock: SessionLock = ProcessLock(),
         runState: RunState = MemoryRunState(), ownFolder: Bool = true) throws {
        self.dir = dir
        isAvailable = true
        self.secrets = secrets
        self.sessionLock = sessionLock
        self.runState = runState
        errors = ErrorLog(url: dir.appendingPathComponent("error.log"))
        try PrivateFiles.prepare(dir, ownFolder: ownFolder)
    }

    /**
     * Ein Speicher, der nichts tut: für den Fall, dass sich der Ordner nicht anlegen lässt. Nichts wird gelesen, nichts
     * in einen anderen Ordner geschrieben, `saveAccount`, `removeAccount` und `updateConfig` melden den Grund.
     */
    init(unavailable dir: URL, secrets: SecretStore, sessionLock: SessionLock = ProcessLock(),
         runState: RunState = MemoryRunState()) {
        self.dir = dir
        isAvailable = false
        self.secrets = secrets
        self.sessionLock = sessionLock
        self.runState = runState
        errors = ErrorLog(url: dir.appendingPathComponent("error.log"))
    }

    private func locked<T>(_ f: () throws -> T) rethrows -> T {
        lock.lock(); defer { lock.unlock() }
        return try f()
    }

    func file(_ name: String) -> URL { dir.appendingPathComponent(name) }

    private func read<T: Decodable>(_ type: T.Type, _ name: String) -> T? {
        guard let d = try? Data(contentsOf: file(name)) else { return nil }
        return try? JSONDecoder().decode(type, from: d)
    }

    /** Atomar (Zwischendatei, dann Umbenennen); ein Fehler wird geworfen, nicht verschluckt (RFB-11). */
    private func write<T: Encodable>(_ value: T, _ name: String) throws {
        let data = try JSONEncoder().encode(value)
        do { try PrivateFiles.write(data, to: file(name)) } catch { throw WriteFailedError() }
    }

    // ------------------------------------------------------------------ Einstellungen

    /**
     * Die Einstellungen. Eine beschädigte config.json wird zur Seite gelegt (config.unlesbar.json) und nie überschrieben;
     * eine, die sich gerade nicht lesen lässt (zum Beispiel Dateischutz vor dem ersten Entsperren), bleibt, wie sie ist
     * (RFB-11). Ohne gültige Datei gilt C(); gespeichert wird dann nur über updateConfig, das in dem Fall nichts schreibt.
     */
    private func readConfig() -> (config: C, writable: Bool) {
        switch SafeFile.load(C.self, from: file("config.json")) {
        case .value(let c): return (c, true)
        case .missing: return (C(), true)
        case .corrupt:
            SafeFile.setAside(file("config.json"))
            return (C(), true)
        case .unavailable: return (C(), false)
        }
    }

    func loadConfig() -> C {
        locked { readConfig().config }
    }

    func basicConfig() -> BasicConfig { loadConfig().basic }

    /** Die Einstellungen waren nicht lesbar und liegen zur Seite: dem Benutzer sagen (bis wieder ein Zugang da ist). */
    var setAsideNote: String? {
        SafeFile.asideFiles(of: file("config.json")).isEmpty ? nil : Texte.einstUnlesbarBeiseite
    }

    func updateConfig(_ f: (inout C) throws -> Void) throws {
        guard isAvailable else { throw StoreUnavailableError() }
        try locked {
            let current = readConfig()
            guard current.writable else { throw UnreadableStoreError() }
            var c = current.config
            try f(&c)
            try write(c, "config.json")
        }
    }

    func newId(_ used: [String]) -> String {
        while true {
            let id = String(format: "%06x", Int.random(in: 0..<0x1000000))
            if !used.contains(id) { return id }
        }
    }

    // ------------------------------------------------------------------ Zugänge

    func revision(_ id: String) -> Int { locked { revisions[id] ?? 0 } }

    /**
     * Neuen Zugang anlegen oder bestehenden ersetzen (gleiche id). password nil = unverändert.
     * Erst der Schlüsselspeicher: Schlägt er fehl, wird nichts gespeichert (SI-2).
     */
    func saveAccount(_ acc: Account, password: String?) throws {
        try ServerRule.check(acc.server)
        guard isAvailable else { throw StoreUnavailableError() }
        try locked {
            let old = loadConfig().basic.account(acc.id)
            if old == nil && (password ?? "").isEmpty { throw UntisError(0, Texte.einstPasswortFehlt) }
            if let p = password, !p.isEmpty { try secrets.set(p, for: acc.id) }
            // Neue Zugangsdaten: alter Stand und alter Fehler („Passwort falsch“) gelten nicht mehr.
            if old?.cacheKey != acc.cacheKey || !(password ?? "").isEmpty { deleteData(acc.id) }
            revisions[acc.id, default: 0] += 1
            try updateConfig { c in
                if let i = c.basic.accounts.firstIndex(where: { $0.id == acc.id }) { c.basic.accounts[i] = acc }
                else { c.basic.accounts.append(acc) }
            }
        }
    }

    /** Passwort, Einstellungen und Zwischenspeicher eines Zugangs löschen (SI-6). */
    func removeAccount(_ id: String) throws {
        guard isAvailable else { throw StoreUnavailableError() }
        try locked {
            try secrets.remove(id)
            revisions[id, default: 0] += 1
            deleteData(id)
            try updateConfig { c in
                c.basic.removeAccount(id)
                c.accountRemoved(id)
            }
        }
    }

    // ------------------------------------------------------------------ Zwischenspeicher je Zugang

    private struct Cached: Codable {
        var key: String
        var data: AccountData
    }

    func loadData(_ acc: Account) -> AccountData {
        locked {
            guard let c = read(Cached.self, "state-\(acc.id).json"), c.key == acc.cacheKey else { return AccountData() }
            return c.data
        }
    }

    /** Zwischenspeicher: geht ein Schreiben schief, bleibt der alte Stand (und der nächste Abruf lädt neu). */
    func saveData(_ acc: Account, _ data: AccountData) {
        locked {
            do { try write(Cached(key: acc.cacheKey, data: data), "state-\(acc.id).json") } catch { errors.log(error) }
        }
    }

    func deleteData(_ id: String) {
        locked { try? FileManager.default.removeItem(at: file("state-\(id).json")) }
    }

    /** Alle vollständigen Zugänge mit ihren Daten (für die Widgets). */
    func views(_ cfg: C) -> [AccountView] {
        cfg.basic.complete.map { AccountView(id: $0.id, user: $0.user, data: loadData($0)) }
    }

    // ------------------------------------------------------------------ Widget-Zustand (iPhone)

    func widgetState(_ key: String) -> WidgetState {
        locked { (read([String: WidgetState].self, "widgets.json") ?? [:])[key] ?? WidgetState() }
    }

    func updateWidgetState(_ key: String, _ f: (inout WidgetState) -> Void) {
        locked {
            var all = read([String: WidgetState].self, "widgets.json") ?? [:]
            var s = all[key] ?? WidgetState()
            f(&s)
            all[key] = s
            do { try write(all, "widgets.json") } catch { errors.log(error) }
        }
    }
}
