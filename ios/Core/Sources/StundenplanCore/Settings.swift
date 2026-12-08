import Foundation

/**
 * Die Einstellungen, die iPhone und Mac teilen (wie Config auf Android): Zugänge, Darstellung der Daten,
 * Abrufintervall, Anzeigenamen, Geburtstage, Design. Die Mac-Fassung hängt ihre Widget-Fenster an (`StoreConfig`).
 */
struct BasicConfig: Codable, Equatable {
    var accounts: [Account] = []
    var shortNames = false
    var showTeacher = true
    var refreshMinutes = BasicConfig.standardRefresh
    var aliases: [String: String] = [:]     // "zugang:schülerId" → Anzeigename
    var birthdays: [String: String] = [:]   // "zugang:schülerId" → Geburtstag (Tag und Monat, auf Wunsch mit Jahr)
    var theme = ThemeSettings()             // Design, ein Fest, Verschiebung

    /** Abrufintervall wie unter Linux frei von 5 bis 240 Minuten (RFB-28); das iPhone bietet eine Auswahl darin an. */
    static let minRefresh = 5, maxRefresh = 240, standardRefresh = 30
    static func clampRefresh(_ minutes: Int) -> Int { min(maxRefresh, max(minRefresh, minutes)) }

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
        refreshMinutes = BasicConfig.clampRefresh((try? c.decodeIfPresent(Int.self, forKey: .refreshMinutes)) ?? BasicConfig.standardRefresh)
        aliases = (try? c.decodeIfPresent([String: String].self, forKey: .aliases)) ?? [:]
        birthdays = (try? c.decodeIfPresent([String: String].self, forKey: .birthdays)) ?? [:]
        var t = (try? c.decodeIfPresent(ThemeSettings.self, forKey: .theme)) ?? ThemeSettings()
        t.theme = Feste.designs.contains(t.theme) ? t.theme : "standard"
        if !Feste.festivals.contains(t.festival) { t.festival = "" }
        t.islamicOffset = min(2, max(-2, t.islamicOffset))
        theme = t
    }

    /** Einen Zugang samt seinen Anzeigenamen und Geburtstagen entfernen. */
    mutating func removeAccount(_ id: String) {
        accounts.removeAll { $0.id == id }
        aliases = aliases.filter { !$0.key.hasPrefix("\(id):") }
        birthdays = birthdays.filter { !$0.key.hasPrefix("\(id):") }
    }
}

/** Eine Einstellungsdatei, die auf `BasicConfig` aufbaut (iPhone: sie selbst, Mac: mit Widget-Fenstern). */
protocol StoreConfig: Codable, Equatable {
    init()
    var basic: BasicConfig { get set }
    /** Ein Zugang wurde entfernt: was sonst noch auf ihn zeigt (zum Beispiel das Kind eines Widgets) zurücksetzen. */
    mutating func accountRemoved(_ id: String)
}

extension StoreConfig {
    mutating func accountRemoved(_ id: String) {}
}

extension BasicConfig: StoreConfig {
    var basic: BasicConfig {
        get { self }
        set { self = newValue }
    }
}
