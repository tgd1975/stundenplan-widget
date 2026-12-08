import Foundation
import Security

/*
 * Gemeinsamer Speicher von App und Widgets: Einstellungen, Zwischenspeicher je Zugang, Zustand
 * der Widgets (Kind-Position, Reiter). Alles als JSON-Dateien im App-Group-Container, Passwörter
 * im Schlüsselbund (Zugriffsgruppe = App Group, damit die Widgets selbst laden können).
 */

/** Ein WebUntis-Zugang (Schüler- oder Eltern-Konto). Das Passwort liegt im Schlüsselbund. */
struct Account: Codable, Equatable, Identifiable {
    var id: String
    var server = ""
    var school = ""
    var user = ""
    var className = ""     // optional: Klassenplan, falls der Schülerplan gesperrt ist

    var isComplete: Bool { !server.isBlank && !school.isBlank && !user.isBlank }
    var cacheKey: String { "\(server)|\(school)|\(user)|\(className)" }
    var label: String { "\(user) @ \(school)" }

    init(id: String, server: String = "", school: String = "", user: String = "", className: String = "") {
        self.id = id
        self.server = server
        self.school = school
        self.user = user
        self.className = className
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        id = try c.decode(String.self, forKey: .id)
        server = try c.decodeIfPresent(String.self, forKey: .server) ?? ""
        school = try c.decodeIfPresent(String.self, forKey: .school) ?? ""
        user = try c.decodeIfPresent(String.self, forKey: .user) ?? ""
        className = try c.decodeIfPresent(String.self, forKey: .className) ?? ""
    }
}

/** Einstellungen (wie Config auf Android). */
struct Config: Codable, Equatable {
    var accounts: [Account] = []
    var shortNames = false
    var showTeacher = true
    var refreshMinutes = 30
    var aliases: [String: String] = [:]     // "konto:schülerId" → Anzeigename
    var theme = ThemeSettings()             // Design, ein Fest, Verschiebung
    var birthdays: [String: String] = [:]   // "konto:schülerId" → "TT.MM." oder "TT.MM.JJJJ"

    static let refreshChoices = [15, 30, 60, 120, 240]

    var complete: [Account] { accounts.filter { $0.isComplete } }
    var isComplete: Bool { !complete.isEmpty }
    var display: Display { Display(shortNames: shortNames, showTeacher: showTeacher) }
    var look: Look { Look(theme: theme, birthdays: birthdays) }
    func account(_ id: String?) -> Account? { accounts.first { $0.id == id } }

    init() {}

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        accounts = (try? c.decodeIfPresent([Account].self, forKey: .accounts)) ?? []
        shortNames = (try? c.decodeIfPresent(Bool.self, forKey: .shortNames)) ?? false
        showTeacher = (try? c.decodeIfPresent(Bool.self, forKey: .showTeacher)) ?? true
        refreshMinutes = (try? c.decodeIfPresent(Int.self, forKey: .refreshMinutes)) ?? 30
        aliases = (try? c.decodeIfPresent([String: String].self, forKey: .aliases)) ?? [:]
        var t = (try? c.decodeIfPresent(ThemeSettings.self, forKey: .theme)) ?? ThemeSettings()
        t.theme = Feste.designs.contains(t.theme) ? t.theme : "standard"
        if !Feste.festivals.contains(t.festival) { t.festival = "" }
        t.islamicOffset = min(2, max(-2, t.islamicOffset))
        theme = t
        birthdays = (try? c.decodeIfPresent([String: String].self, forKey: .birthdays)) ?? [:]
    }
}

/** Zustand eines Widgets, das ◀ ▶ oder Reiter hat (WidgetKit kennt keine Widget-IDs: Schlüssel = Art|Kind|Reiter). */
struct WidgetState: Codable, Equatable {
    var index = 0
    var section: String?
}

enum Store {
    // ------------------------------------------------------------------ Ablageort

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

    static let dir: URL = {
        if let g = group, let u = FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: g) { return u }
        // Ohne App Group (z. B. Simulator ohne Signatur): nur die App selbst sieht ihre Daten.
        let u = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        try? FileManager.default.createDirectory(at: u, withIntermediateDirectories: true)
        return u
    }()

    private static func file(_ name: String) -> URL { dir.appendingPathComponent(name) }

    private static func read<T: Decodable>(_ type: T.Type, _ name: String) -> T? {
        guard let d = try? Data(contentsOf: file(name)) else { return nil }
        return try? JSONDecoder().decode(type, from: d)
    }

    /** Atomar (Zwischendatei, dann Umbenennen); ein Fehler wird geworfen, nicht verschluckt (RFB-11). */
    private static func write<T: Encodable>(_ value: T, _ name: String) throws {
        let d = try JSONEncoder().encode(value)
        do { try d.write(to: file(name), options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication]) }
        catch { throw WriteFailedError() }
    }

    private static let lock = NSLock()

    // ------------------------------------------------------------------ Einstellungen

    /**
     * Die Einstellungen. Eine beschädigte config.json wird zur Seite gelegt (config.unlesbar.json) und nie überschrieben;
     * eine, die sich gerade nicht lesen lässt (Dateischutz vor dem ersten Entsperren), bleibt, wie sie ist (RFB-11).
     * Ohne gültige Datei gilt Config(); gespeichert wird dann nur über updateConfig, das in dem Fall nichts schreibt.
     */
    private static func readConfig() -> (config: Config, writable: Bool) {
        switch SafeFile.load(Config.self, from: file("config.json")) {
        case .value(let c): return (c, true)
        case .missing: return (Config(), true)
        case .corrupt:
            SafeFile.setAside(file("config.json"))
            return (Config(), true)
        case .unavailable: return (Config(), false)
        }
    }

    static func loadConfig() -> Config {
        lock.lock(); defer { lock.unlock() }
        return readConfig().config
    }

    /** Die Einstellungen waren nicht lesbar und liegen zur Seite: dem Benutzer sagen (bis wieder ein Zugang da ist). */
    static var setAsideNote: String? {
        SafeFile.asideFiles(of: file("config.json")).isEmpty ? nil : SafeFile.unreadableNote
    }

    static func saveConfig(_ c: Config) throws {
        lock.lock(); defer { lock.unlock() }
        guard readConfig().writable else { throw UnreadableStoreError() }
        try write(c, "config.json")
    }

    static func updateConfig(_ f: (inout Config) throws -> Void) throws {
        lock.lock(); defer { lock.unlock() }
        let current = readConfig()
        guard current.writable else { throw UnreadableStoreError() }
        var c = current.config
        try f(&c)
        try write(c, "config.json")
    }

    static func newAccountId(_ cfg: Config) -> String {
        let used = Set(cfg.accounts.map { $0.id })
        while true {
            let id = String(format: "%06x", Int.random(in: 0..<0x1000000))
            if !used.contains(id) { return id }
        }
    }

    /**
     * Neuen Zugang anlegen oder bestehenden ersetzen (gleiche id).
     * Erst der Schlüsselbund: Schlägt er fehl, wird nichts gespeichert (SI-2).
     */
    static func saveAccount(_ acc: Account, password: String) throws {
        try updateConfig { c in
            try c.accounts.put(acc, afterStoring: { try Keychain.set(password, for: acc.id) })
        }
    }

    static func removeAccount(_ id: String) throws {
        try updateConfig { c in
            c.accounts.removeAll { $0.id == id }
            c.aliases = c.aliases.filter { !$0.key.hasPrefix("\(id):") }
            c.birthdays = c.birthdays.filter { !$0.key.hasPrefix("\(id):") }
        }
        Keychain.remove(id)
        deleteData(id)
    }

    static func password(_ id: String) -> String { Keychain.get(id) ?? "" }

    // ------------------------------------------------------------------ Zwischenspeicher je Zugang

    private struct Cached: Codable {
        var key: String
        var data: AccountData
    }

    static func loadData(_ acc: Account) -> AccountData {
        guard let c = read(Cached.self, "state-\(acc.id).json"), c.key == acc.cacheKey else { return AccountData() }
        return c.data
    }

    /** Zwischenspeicher: geht ein Schreiben schief, bleibt der alte Stand (und der nächste Abruf lädt neu). */
    static func saveData(_ acc: Account, _ data: AccountData) { try? write(Cached(key: acc.cacheKey, data: data), "state-\(acc.id).json") }

    static func deleteData(_ id: String) { try? FileManager.default.removeItem(at: file("state-\(id).json")) }

    /** Alle vollständigen Zugänge mit ihren Daten (für die Widgets). */
    static func views(_ cfg: Config) -> [AccountView] {
        cfg.complete.map { AccountView(id: $0.id, user: $0.user, data: loadData($0)) }
    }

    // ------------------------------------------------------------------ Widget-Zustand

    static func widgetState(_ key: String) -> WidgetState {
        lock.lock(); defer { lock.unlock() }
        return (read([String: WidgetState].self, "widgets.json") ?? [:])[key] ?? WidgetState()
    }

    static func updateWidgetState(_ key: String, _ f: (inout WidgetState) -> Void) {
        lock.lock(); defer { lock.unlock() }
        var all = read([String: WidgetState].self, "widgets.json") ?? [:]
        var s = all[key] ?? WidgetState()
        f(&s)
        all[key] = s
        try? write(all, "widgets.json")
    }

    // ------------------------------------------------------------------ Laden-Anzeige

    private struct Runtime: Codable {
        var loadingSince: Double = 0
        var lastAttempt: Double = 0     // Beginn des letzten Abrufs (auch erfolglos)
    }

    /** Beim Einschalten beginnt ein Abruf (merkt sich den Zeitpunkt), beim Ausschalten endet er. */
    static func setLoading(_ on: Bool) {
        var r = read(Runtime.self, "runtime.json") ?? Runtime()
        let now = Date().timeIntervalSince1970
        r.loadingSince = on ? now : 0
        if on { r.lastAttempt = now }
        try? write(r, "runtime.json")
    }

    static var isLoading: Bool {
        let since = read(Runtime.self, "runtime.json")?.loadingSince ?? 0
        return since > 0 && Date().timeIntervalSince1970 - since < 180
    }

    static var lastAttempt: Double { read(Runtime.self, "runtime.json")?.lastAttempt ?? 0 }

    // ------------------------------------------------------------------ Sperre über Prozesse (App + Widgets)

    /**
     * Führt f aus, während keine andere App-/Widget-Instanz abruft (WebUntis: eine Sitzung je Konto) – Abruf,
     * Verbindungstest und Diagnose. Wartet auf die Sperre. nil nur, wenn sich die Sperrdatei nicht öffnen lässt:
     * dann wird nicht ohne Sperre abgerufen (RFB-7, RFB-10).
     */
    static func exclusive<T>(_ f: () -> T) -> T? { FileLock.run(file("refresh.lock").path, wait: true, f) }

    /** Wie exclusive, wartet aber nicht: nil, wenn schon ein Abruf läuft (Widgets – der laufende lädt die Timelines neu). */
    static func tryExclusive<T>(_ f: () -> T) -> T? { FileLock.run(file("refresh.lock").path, wait: false, f) }
}

struct KeychainError: LocalizedError {
    let status: OSStatus
    var errorDescription: String? {
        "Der Schlüsselbund hat das Passwort nicht angenommen (Fehler \(status)). "
            + "iPhone neu starten und den Zugang noch einmal speichern."
    }
}

/** Passwörter im Schlüsselbund – geteilt über die App Group, sonst nur für die App. */
enum Keychain {
    private static let service = "de.stundenplanwidget.app.password"

    private static func query(_ id: String, group: String?) -> [String: Any] {
        var q: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: service,
                                kSecAttrAccount as String: id]
        if let g = group { q[kSecAttrAccessGroup as String] = g }
        return q
    }

    /**
     * Ändern mit SecItemUpdate, nur ein neuer Eintrag mit SecItemAdd: scheitert das Speichern, bleibt das alte Passwort
     * (RFB-14, SI-2). Ein leeres Passwort bekommt keinen Eintrag.
     */
    static func set(_ password: String, for id: String) throws {
        if password.isEmpty { remove(id); return }
        var status = errSecSuccess
        for group in [Store.group, nil] {
            let q = query(id, group: group)
            // Widgets laden auch bei gesperrtem Gerät (nach dem ersten Entsperren)
            let attributes: [String: Any] = [kSecValueData as String: Data(password.utf8),
                                             kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly]
            status = SecItemUpdate(q as CFDictionary, attributes as CFDictionary)
            if status == errSecItemNotFound { status = SecItemAdd(q.merging(attributes) { $1 } as CFDictionary, nil) }
            if status == errSecSuccess { return }
        }
        throw KeychainError(status: status)
    }

    static func get(_ id: String) -> String? {
        for group in [Store.group, nil] {
            var q = query(id, group: group)
            q[kSecReturnData as String] = true
            q[kSecMatchLimit as String] = kSecMatchLimitOne
            var out: AnyObject?
            if SecItemCopyMatching(q as CFDictionary, &out) == errSecSuccess, let d = out as? Data {
                return String(decoding: d, as: UTF8.self)
            }
        }
        return nil
    }

    static func remove(_ id: String) {
        for group in [Store.group, nil] { SecItemDelete(query(id, group: group) as CFDictionary) }
    }
}
