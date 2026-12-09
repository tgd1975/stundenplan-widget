import Foundation

/*
 * Einstellungen und Widget-Fenster des Macs. Speicher, Zugänge, Zwischenspeicher und Abruf sind dieselben wie auf dem
 * iPhone (`ConfigStore` im Datenkern); hier steht, was nur der Mac hat: die Widget-Fenster und ihre Anordnung.
 * Dateien in ~/Library/Application Support/StundenplanWidget, Passwörter im Schlüsselbund.
 */

/** Ein Widget-Fenster. */
struct WidgetDef: Codable, Equatable, Identifiable {
    var id: String
    var kind: String = WidgetKind.timetable.key
    var kid: String = WidgetSpec.all        // "alle" oder "zugang:schülerId"
    var section: String = "timetable"       // Sammel: aktiver Reiter (Darstellung „Reiter“)
    var tabs: [String] = []                 // Sammel: gezeigte Bereiche, leer = alle
    var layout: String = WidgetSpec.list    // Sammel: Darstellung, "list" (Vorgabe) oder "tabs"
    var compact = false                     // Stundenplan, Sammel: eine Zeile je Stunde
    var overdue = false                     // Hausübungen, Sammel: auch überfällige (bis 7 Tage)
    var kidPending = false                  // angelegt, bevor Kinder bekannt waren: beim ersten Abruf mit genau einem Kind dieses fest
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
        compact = (try? c.decodeIfPresent(Bool.self, forKey: .compact)) ?? false
        overdue = (try? c.decodeIfPresent(Bool.self, forKey: .overdue)) ?? false
        kidPending = (try? c.decodeIfPresent(Bool.self, forKey: .kidPending)) ?? false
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

/**
 * Die Einstellungen des Macs: die gemeinsamen (`BasicConfig`, flach in derselben Datei) und die der Widget-Fenster.
 * Zugriff auf die gemeinsamen Felder wie auf eigene (`config.accounts`, `config.refreshMinutes` …).
 */
@dynamicMemberLookup
struct Config: StoreConfig {
    var basic = BasicConfig()
    var widgets: [WidgetDef] = []
    var appearance = "auto"                 // "auto" (wie macOS), "dark", "light"
    var opacity = 92                        // Prozent
    var defaultWidth = Config.standardWidth
    var layout = LayoutKind.free            // Anordnung aller Widgets; frei = jedes, wo es hingezogen wurde
    var layoutSide = LayoutSide.right
    var layoutColumns = 2                   // Spalten bei „Block“

    static let minWidth = 220, maxWidth = 700, standardWidth = 300
    static func clampWidth(_ w: Int) -> Int { min(maxWidth, max(minWidth, w)) }
    /** 0 = nach Inhalt, sonst 120 bis 1600 Punkte. */
    static let minHeight = 120, maxHeight = 1600, standardFixedHeight = 420
    static func clampHeight(_ h: Int) -> Int { h <= 0 ? 0 : min(maxHeight, max(minHeight, h)) }

    subscript<T>(dynamicMember path: KeyPath<BasicConfig, T>) -> T { basic[keyPath: path] }

    subscript<T>(dynamicMember path: WritableKeyPath<BasicConfig, T>) -> T {
        get { basic[keyPath: path] }
        set { basic[keyPath: path] = newValue }
    }

    func account(_ id: String?) -> Account? { basic.account(id) }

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

    /** Ein Zugang wurde entfernt: Widgets, die sein Kind zeigten, zeigen wieder alle. */
    mutating func accountRemoved(_ id: String) {
        for i in widgets.indices where widgets[i].kid.hasPrefix("\(id):") { widgets[i].kid = WidgetSpec.all }
    }

    init() {}

    private enum CodingKeys: String, CodingKey {
        case widgets, appearance, opacity, defaultWidth, layout, layoutSide, layoutColumns
    }

    init(from decoder: Decoder) throws {
        basic = try BasicConfig(from: decoder)
        let c = try decoder.container(keyedBy: CodingKeys.self)
        widgets = (try? c.decodeIfPresent([WidgetDef].self, forKey: .widgets)) ?? []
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

    func encode(to encoder: Encoder) throws {
        try basic.encode(to: encoder)
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(widgets, forKey: .widgets)
        try c.encode(appearance, forKey: .appearance)
        try c.encode(opacity, forKey: .opacity)
        try c.encode(defaultWidth, forKey: .defaultWidth)
        try c.encode(layout, forKey: .layout)
        try c.encode(layoutSide, forKey: .layoutSide)
        try c.encode(layoutColumns, forKey: .layoutColumns)
    }
}

/** Speicher des Macs: eine Sitzung je Konto innerhalb des Prozesses, Stand des Abrufs im Arbeitsspeicher. */
typealias Store = ConfigStore<Config>

extension ConfigStore where C == Config {
    static var defaultDir: URL {
        FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("StundenplanWidget", isDirectory: true)
    }

    convenience init() throws {
        try self.init(dir: Self.defaultDir)
    }
}
