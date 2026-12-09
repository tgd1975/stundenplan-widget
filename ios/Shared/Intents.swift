import AppIntents
import WidgetKit

/*
 * App Intents: Einrichtung der Widgets (Kind, Darstellung und Bereiche des Sammelwidgets) und die Knöpfe im Widget
 * (◀ ▶, Reiter, ⟳). Ab iOS 17 laufen die Knöpfe direkt im Widget, ohne die App zu öffnen.
 */

// texte-ausnahme-anfang: App Intents lesen Titel und Beschreibungen als Zeichenketten im Quelltext (Übersetzungszeit); Wortlaute stehen auch in gemeinsam/texte.json (ios_intent_*, einst_*)
// ---------------------------------------------------------------------- Kindwahl

struct KidEntity: AppEntity, Identifiable, Hashable {
    static var typeDisplayRepresentation: TypeDisplayRepresentation = "Kind"
    static var defaultQuery = KidQuery()

    var id: String
    var name: String

    var displayRepresentation: DisplayRepresentation { DisplayRepresentation(title: "\(name)") }

    static let all = KidEntity(id: WidgetSpec.all, name: "Alle")

    /** Alle Kinder aller Zugänge (aus dem Zwischenspeicher), vorneweg „Alle“ – bei genau einem Kind nur dieses (Rules.kidChoiceShown). */
    static func choices() -> [KidEntity] {
        let cfg = Phone.store.loadConfig()
        let accounts = Phone.store.views(cfg)
        let multi = accounts.count > 1
        let kids = Present.allKids(accounts, cfg.aliases).map { k in
            KidEntity(id: k.key, name: multi ? "\(k.name) (\(k.user))" : k.name)
        }
        return Rules.kidChoiceShown(kids.map { $0.id }) ? [all] + kids : kids
    }
}

struct KidQuery: EntityQuery {
    func entities(for identifiers: [String]) async throws -> [KidEntity] {
        let known = KidEntity.choices() + [KidEntity.all]   // „Alle“ eines schon eingerichteten Widgets bleibt gültig
        // Unbekannte (z. B. Zugang entfernt) behalten, damit das Widget „nicht gefunden“ zeigen kann
        return identifiers.map { id in known.first { $0.id == id } ?? KidEntity(id: id, name: "Unbekanntes Kind") }
    }

    func suggestedEntities() async throws -> [KidEntity] { KidEntity.choices() }

    /** Ein neues Widget bekommt bei genau einem Kind dieses fest (Rules.kidForWidget), sonst „Alle“. */
    func defaultResult() async -> KidEntity? {
        let choices = KidEntity.choices()
        return choices.first { $0.id == Rules.kidForWidget(choices.map { $0.id }.filter { $0 != WidgetSpec.all }) } ?? KidEntity.all
    }
}

/** Bereiche wie Rules.sections (rawValue = Schlüssel). */
enum SectionOption: String, AppEnum {
    case timetable, homework, exams, classreg, absences, messages

    static var typeDisplayRepresentation: TypeDisplayRepresentation = "Bereich"
    static var caseDisplayRepresentations: [SectionOption: DisplayRepresentation] = [
        .timetable: "Stundenplan", .homework: "Hausübungen", .exams: "Tests", .classreg: "Klassenbucheinträge",
        .absences: "Abwesenheiten", .messages: "Mitteilungen",
    ]
}

/** Darstellung des Sammelwidgets (rawValue = WidgetSpec.layout). */
enum LayoutOption: String, AppEnum {
    case list, tabs

    static var typeDisplayRepresentation: TypeDisplayRepresentation = "Darstellung"
    static var caseDisplayRepresentations: [LayoutOption: DisplayRepresentation] = [
        .list: "Liste", .tabs: "Reiter",
    ]
}

/** Gemeinsame Sicht auf beide Einrichtungs-Intents. */
protocol KidConfiguration: WidgetConfigurationIntent {
    var kidId: String { get }
    /** Gewählte Reiter des Sammelwidgets in fester Reihenfolge; leer = alle (auch bei allen anderen Widgets). */
    var tabKeys: [String] { get }
    /** Darstellung des Sammelwidgets ("list" oder "tabs"); fehlt sie, gilt die Liste. */
    var layoutKey: String { get }
    /** Stundenplan (auch im Sammelwidget) in einer Zeile je Stunde. */
    var compactOn: Bool { get }
    /** Hausübungen (auch im Sammelwidget) mit den überfälligen. */
    var overdueOn: Bool { get }
}

struct KidConfigIntent: KidConfiguration {
    static var title: LocalizedStringResource = "Widget einrichten"
    static var description = IntentDescription("Welches Kind das Widget zeigt – „Alle“ wechselt mit ◀ ▶ zwischen den Kindern.")

    @Parameter(title: "Kind")
    var kid: KidEntity?

    init() {}

    var kidId: String { kid?.id ?? WidgetSpec.all }
    var tabKeys: [String] { [] }
    var layoutKey: String { WidgetSpec.list }
    var compactOn: Bool { false }
    var overdueOn: Bool { false }
}

struct TimetableConfigIntent: KidConfiguration {
    static var title: LocalizedStringResource = "Stundenplan einrichten"
    static var description = IntentDescription("Welches Kind das Widget zeigt und ob jede Stunde nur eine Zeile braucht.")

    @Parameter(title: "Kind")
    var kid: KidEntity?

    @Parameter(title: "Kompakt – eine Zeile je Stunde", default: false)
    var compact: Bool

    init() {}

    var kidId: String { kid?.id ?? WidgetSpec.all }
    var tabKeys: [String] { [] }
    var layoutKey: String { WidgetSpec.list }
    var compactOn: Bool { compact }
    var overdueOn: Bool { false }
}

struct HomeworkConfigIntent: KidConfiguration {
    static var title: LocalizedStringResource = "Hausübungen einrichten"
    static var description = IntentDescription("Welches Kind das Widget zeigt und ob überfällige Hausübungen dazugehören.")

    @Parameter(title: "Kind")
    var kid: KidEntity?

    @Parameter(title: "Überfällige Hausübungen zeigen (bis 7 Tage)", default: false)
    var overdue: Bool

    init() {}

    var kidId: String { kid?.id ?? WidgetSpec.all }
    var tabKeys: [String] { [] }
    var layoutKey: String { WidgetSpec.list }
    var compactOn: Bool { false }
    var overdueOn: Bool { overdue }
}

struct CombinedConfigIntent: KidConfiguration {
    static var title: LocalizedStringResource = "Sammelwidget einrichten"
    static var description = IntentDescription("Kind, Darstellung (Liste oder Reiter) und Bereiche des Sammelwidgets – ohne Auswahl zeigt es alle Bereiche.")

    @Parameter(title: "Kind")
    var kid: KidEntity?

    /** Liste (Vorgabe, auch für ältere Widgets ohne diesen Wert) oder Reiter. */
    @Parameter(title: "Darstellung", default: .list)
    var layout: LayoutOption

    /** Mehrfachwahl; ältere Widgets ohne diesen Wert zeigen alle Bereiche. */
    @Parameter(title: "Bereiche")
    var tabs: [SectionOption]?

    @Parameter(title: "Kompakt – eine Zeile je Stunde", default: false)
    var compact: Bool

    @Parameter(title: "Überfällige Hausübungen zeigen (bis 7 Tage)", default: false)
    var overdue: Bool

    init() {}

    var compactOn: Bool { compact }
    var overdueOn: Bool { overdue }

    var kidId: String { kid?.id ?? WidgetSpec.all }
    var layoutKey: String { layout.rawValue }

    /** Alle gewählt = leer (= alle). */
    var tabKeys: [String] {
        let chosen = (tabs ?? []).map { $0.rawValue }
        let keys = Rules.sections.filter { chosen.contains($0) }
        return keys == Rules.sections ? [] : keys
    }
}

// ---------------------------------------------------------------------- Knöpfe im Widget

/** ◀ ▶: anderes Kind (bei „Alle“). */
struct SwitchKidIntent: AppIntent {
    static var title: LocalizedStringResource = "Kind wechseln"
    static var isDiscoverable = false

    @Parameter(title: "Widget")
    var key: String

    @Parameter(title: "Richtung")
    var delta: Int

    init() {}

    init(key: String, delta: Int) {
        self.key = key
        self.delta = delta
    }

    func perform() async throws -> some IntentResult {
        Phone.store.updateWidgetState(key) { $0.index += delta }
        return .result()
    }
}

/** Reiter des Sammelwidgets. */
struct SelectSectionIntent: AppIntent {
    static var title: LocalizedStringResource = "Bereich wählen"
    static var isDiscoverable = false

    @Parameter(title: "Widget")
    var key: String

    @Parameter(title: "Bereich")
    var section: String

    init() {}

    init(key: String, section: String) {
        self.key = key
        self.section = section
    }

    func perform() async throws -> some IntentResult {
        Phone.store.updateWidgetState(key) { $0.section = section }
        return .result()
    }
}

/** ⟳: alle Zugänge jetzt laden (auch nach „Passwort falsch“). */
struct RefreshIntent: AppIntent {
    static var title: LocalizedStringResource = "Stundenplan aktualisieren"
    static var description = IntentDescription("Lädt Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten und Mitteilungen aller Zugänge neu.")

    init() {}

    func perform() async throws -> some IntentResult {
        await Phone.refresh(force: true)
        return .result()
    }
}
// texte-ausnahme-ende
