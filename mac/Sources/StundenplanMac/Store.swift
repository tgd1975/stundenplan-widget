import Foundation

/*
 * Einstellungen, Widget-Fenster und Zwischenspeicher als JSON-Dateien in
 * ~/Library/Application Support/StundenplanWidget, Passwörter im Schlüsselbund.
 * Vorlage: ios/Shared/Store.swift und windows/src/Config.cs.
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

/** Ein Widget-Fenster. */
struct WidgetDef: Codable, Equatable, Identifiable {
    var id: String
    var kind: String = WidgetKind.timetable.key
    var kid: String = WidgetSpec.all        // "alle" oder "zugang:schülerId"
    var section: String = "timetable"       // Sammel: aktiver Reiter (Darstellung „Reiter“)
    var tabs: [String] = []                 // Sammel: gezeigte Bereiche, leer = alle
    var layout: String = WidgetSpec.list    // Sammel: Darstellung, "list" (Vorgabe) oder "tabs"
    var x: Double? = nil                    // linke obere Ecke in Bildschirmkoordinaten, nil = noch kein Platz
    var y: Double? = nil
    var width: Int = Config.standardWidth
    var height: Int = 0                     // fest in Punkten (kürzt ganze Einträge), 0 = so hoch wie der Inhalt
    var topMost = false

    var widgetKind: WidgetKind { WidgetKind.of(kind) ?? .timetable }

    init(id: String, kind: WidgetKind = .timetable, width: Int = Config.standardWidth) {
        self.id = id
        self.kind = kind.key
        self.width = Config.clampWidth(width)
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        id = try c.decode(String.self, forKey: .id)
        kind = WidgetKind.of(try? c.decodeIfPresent(String.self, forKey: .kind))?.key ?? WidgetKind.timetable.key
        kid = (try? c.decodeIfPresent(String.self, forKey: .kid)) ?? WidgetSpec.all
        let s = (try? c.decodeIfPresent(String.self, forKey: .section)) ?? ""
        section = Rules.sections.contains(s) ? s : "timetable"
        // ältere Einstellungen ohne layout: Liste
        let l = (try? c.decodeIfPresent(String.self, forKey: .layout)) ?? WidgetSpec.list
        layout = l == WidgetSpec.tabsLayout ? l : WidgetSpec.list
        // ältere Einstellungen ohne tabs: alle Bereiche
        let t = (try? c.decodeIfPresent([String].self, forKey: .tabs)) ?? []
        tabs = Rules.sections.filter { t.contains($0) }
        x = try? c.decodeIfPresent(Double.self, forKey: .x)
        y = try? c.decodeIfPresent(Double.self, forKey: .y)
        width = Config.clampWidth((try? c.decodeIfPresent(Int.self, forKey: .width)) ?? Config.standardWidth)
        height = Config.clampHeight((try? c.decodeIfPresent(Int.self, forKey: .height)) ?? 0)
        topMost = (try? c.decodeIfPresent(Bool.self, forKey: .topMost)) ?? false
    }
}

struct Config: Codable, Equatable {
    var accounts: [Account] = []
    var widgets: [WidgetDef] = []
    var shortNames = false
    var showTeacher = true
    var refreshMinutes = 30
    var aliases: [String: String] = [:]     // "zugang:schülerId" → Anzeigename
    var birthdays: [String: String] = [:]   // "zugang:schülerId" → "TT.MM." oder "TT.MM.JJJJ"
    var theme = ThemeSettings()             // Design, ein Fest, Verschiebung
    var appearance = "auto"                 // "auto" (wie macOS), "dark", "light"
    var opacity = 92                        // Prozent
    var defaultWidth = Config.standardWidth
    var layout = LayoutKind.free            // Anordnung aller Widgets; frei = jedes, wo es hingezogen wurde
    var layoutSide = LayoutSide.right
    var layoutColumns = 2                   // Spalten bei „Block“

    static let refreshChoices = [15, 30, 60, 120, 240]
    static let minWidth = 220, maxWidth = 700, standardWidth = 300
    static func clampWidth(_ w: Int) -> Int { min(maxWidth, max(minWidth, w)) }
    /** 0 = nach Inhalt, sonst 120 bis 1600 Punkte. */
    static let minHeight = 120, maxHeight = 1600, standardFixedHeight = 420
    static func clampHeight(_ h: Int) -> Int { h <= 0 ? 0 : min(maxHeight, max(minHeight, h)) }

    var complete: [Account] { accounts.filter { $0.isComplete } }
    var isComplete: Bool { !complete.isEmpty }
    var display: Display { Display(shortNames: shortNames, showTeacher: showTeacher) }
    var look: Look { Look(theme: theme, birthdays: birthdays) }
    func account(_ id: String?) -> Account? { accounts.first { $0.id == id } }

    /** Reihenfolge ändern (Zeile, Spalte und Block ordnen in dieser Reihenfolge an). */
    mutating func moveWidget(_ id: String, by delta: Int) {
        guard let i = widgets.firstIndex(where: { $0.id == id }) else { return }
        let j = min(max(0, i + delta), widgets.count - 1)
        widgets.insert(widgets.remove(at: i), at: j)
    }

    /** `height` 0 = nach Inhalt. */
    mutating func setHeight(_ id: String, _ height: Int) {
        if let i = widgets.firstIndex(where: { $0.id == id }) { widgets[i].height = Config.clampHeight(height) }
    }

    init() {}

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        accounts = (try? c.decodeIfPresent([Account].self, forKey: .accounts)) ?? []
        widgets = (try? c.decodeIfPresent([WidgetDef].self, forKey: .widgets)) ?? []
        shortNames = (try? c.decodeIfPresent(Bool.self, forKey: .shortNames)) ?? false
        showTeacher = (try? c.decodeIfPresent(Bool.self, forKey: .showTeacher)) ?? true
        let r = (try? c.decodeIfPresent(Int.self, forKey: .refreshMinutes)) ?? 30
        refreshMinutes = Config.refreshChoices.contains(r) ? r : 30
        aliases = (try? c.decodeIfPresent([String: String].self, forKey: .aliases)) ?? [:]
        birthdays = (try? c.decodeIfPresent([String: String].self, forKey: .birthdays)) ?? [:]
        var t = (try? c.decodeIfPresent(ThemeSettings.self, forKey: .theme)) ?? ThemeSettings()
        t.theme = Feste.designs.contains(t.theme) ? t.theme : "standard"
        if !Feste.festivals.contains(t.festival) { t.festival = "" }
        t.islamicOffset = min(2, max(-2, t.islamicOffset))
        theme = t
        let a = (try? c.decodeIfPresent(String.self, forKey: .appearance)) ?? "auto"
        appearance = ["dark", "light"].contains(a) ? a : "auto"
        opacity = min(100, max(40, (try? c.decodeIfPresent(Int.self, forKey: .opacity)) ?? 92))
        defaultWidth = Config.clampWidth((try? c.decodeIfPresent(Int.self, forKey: .defaultWidth)) ?? Config.standardWidth)
        // ältere Einstellungen ohne Anordnung: frei, die Positionen bleiben
        layout = LayoutKind(rawValue: (try? c.decodeIfPresent(String.self, forKey: .layout)) ?? "") ?? .free
        layoutSide = LayoutSide(rawValue: (try? c.decodeIfPresent(String.self, forKey: .layoutSide)) ?? "") ?? .right
        let columns = (try? c.decodeIfPresent(Int.self, forKey: .layoutColumns)) ?? 2
        layoutColumns = min(Arrangement.columnRange.upperBound, max(Arrangement.columnRange.lowerBound, columns))
    }
}

/** Server-Adresse vor Speichern, Verbindungstest und Abruf prüfen (SI-5, Regel im Datenkern). */
enum ServerRule {
    static func check(_ server: String) throws {
        let address = Untis.normalizeServer(server)
        if address.isEmpty { throw UntisError(0, "Ungültige Server-Adresse.") }
        if !Untis.urlAllowed(address) { throw UntisError(0, Untis.httpsOnly) }
    }
}

final class Store {
    let dir: URL
    let secrets: SecretStore
    let errors: ErrorLog
    private let lock = NSRecursiveLock()
    /** Eine Sitzung je Konto: Abruf, Verbindungstest und Diagnose laufen nie gleichzeitig (RFB-7). */
    let sessionLock = NSLock()
    private var revisions: [String: Int] = [:]

    static var defaultDir: URL {
        FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("StundenplanWidget", isDirectory: true)
    }

    init(dir: URL = Store.defaultDir, secrets: SecretStore = Keychain()) throws {
        self.dir = dir
        self.secrets = secrets
        errors = ErrorLog(url: dir.appendingPathComponent("error.log"))
        try PrivateFiles.prepare(dir)
    }

    private func locked<T>(_ f: () throws -> T) rethrows -> T {
        lock.lock(); defer { lock.unlock() }
        return try f()
    }

    private func file(_ name: String) -> URL { dir.appendingPathComponent(name) }

    private func read<T: Decodable>(_ type: T.Type, _ name: String) -> T? {
        guard let d = try? Data(contentsOf: file(name)) else { return nil }
        return try? JSONDecoder().decode(type, from: d)
    }

    private func write<T: Encodable>(_ value: T, _ name: String) throws {
        try PrivateFiles.write(try JSONEncoder().encode(value), to: file(name))
    }

    // ------------------------------------------------------------------ Einstellungen

    /**
     * Die Einstellungen. Eine beschädigte config.json wird zur Seite gelegt (config.unlesbar.json) und nie überschrieben;
     * eine, die sich gerade nicht lesen lässt, bleibt, wie sie ist (RFB-11). Ohne gültige Datei gilt Config().
     */
    private func readConfig() -> (config: Config, writable: Bool) {
        switch SafeFile.load(Config.self, from: file("config.json")) {
        case .value(let c): return (c, true)
        case .missing: return (Config(), true)
        case .corrupt:
            SafeFile.setAside(file("config.json"))
            return (Config(), true)
        case .unavailable: return (Config(), false)
        }
    }

    func loadConfig() -> Config {
        locked { readConfig().config }
    }

    /** Die Einstellungen waren nicht lesbar und liegen zur Seite: dem Benutzer sagen (bis wieder ein Zugang da ist). */
    var setAsideNote: String? {
        SafeFile.asideFiles(of: file("config.json")).isEmpty ? nil : SafeFile.unreadableNote
    }

    func updateConfig(_ f: (inout Config) -> Void) throws {
        try locked {
            let current = readConfig()
            guard current.writable else { throw UnreadableStoreError() }
            var c = current.config
            f(&c)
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

    /** Zählt bei jeder Änderung eines Zugangs hoch – ein laufender Abruf verwirft dann sein Ergebnis. */
    func revision(_ id: String) -> Int { locked { revisions[id] ?? 0 } }

    /**
     * Neuen Zugang anlegen oder bestehenden ersetzen (gleiche id). password nil = unverändert.
     * Erst der Schlüsselbund: Schlägt er fehl, wird nichts gespeichert (SI-2).
     */
    func saveAccount(_ acc: Account, password: String?) throws {
        try ServerRule.check(acc.server)
        try locked {
            let old = loadConfig().account(acc.id)
            if old == nil && (password ?? "").isEmpty { throw UntisError(0, "Bitte das Passwort eingeben.") }
            if let p = password, !p.isEmpty { try secrets.set(p, for: acc.id) }
            // Neue Zugangsdaten: alter Stand und alter Fehler („Passwort falsch“) gelten nicht mehr.
            if old?.cacheKey != acc.cacheKey || !(password ?? "").isEmpty { deleteData(acc.id) }
            revisions[acc.id, default: 0] += 1
            try updateConfig { c in
                if let i = c.accounts.firstIndex(where: { $0.id == acc.id }) { c.accounts[i] = acc } else { c.accounts.append(acc) }
            }
        }
    }

    /** Passwort, Einstellungen und Zwischenspeicher eines Zugangs löschen (SI-6). */
    func removeAccount(_ id: String) throws {
        try locked {
            try secrets.remove(id)
            revisions[id, default: 0] += 1
            deleteData(id)
            try updateConfig { c in
                c.accounts.removeAll { $0.id == id }
                c.aliases = c.aliases.filter { !$0.key.hasPrefix("\(id):") }
                c.birthdays = c.birthdays.filter { !$0.key.hasPrefix("\(id):") }
                for i in c.widgets.indices where c.widgets[i].kid.hasPrefix("\(id):") { c.widgets[i].kid = WidgetSpec.all }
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

    func saveData(_ acc: Account, _ data: AccountData) {
        locked {
            do { try write(Cached(key: acc.cacheKey, data: data), "state-\(acc.id).json") } catch { errors.log(error) }
        }
    }

    func deleteData(_ id: String) {
        locked { try? FileManager.default.removeItem(at: file("state-\(id).json")) }
    }

    /** Alle vollständigen Zugänge mit ihren Daten (für die Widgets). */
    func views(_ cfg: Config) -> [AccountView] {
        cfg.complete.map { AccountView(id: $0.id, user: $0.user, data: loadData($0)) }
    }
}
