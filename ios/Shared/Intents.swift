import AppIntents
import WidgetKit

/*
 * App Intents: Einrichtung der Widgets (Kind und Bereiche des Sammelwidgets) und die Knöpfe im Widget
 * (◀ ▶, ⟳). Ab iOS 17 laufen die Knöpfe direkt im Widget, ohne die App zu öffnen.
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

/** „Entschuldigte ausblenden“ und „Gelesene ausblenden“: nach so vielen Tagen, 0 = nie (rawValue wie Rules.hideChoices). */
enum HideOption: Int, AppEnum {
    case days3 = 3, days7 = 7, days14 = 14, never = 0

    static var typeDisplayRepresentation: TypeDisplayRepresentation = "Ausblenden"
    static var caseDisplayRepresentations: [HideOption: DisplayRepresentation] = [
        .days3: "nach 3 Tagen", .days7: "nach 7 Tagen", .days14: "nach 14 Tagen", .never: "nie",
    ]
}

/** Gemeinsame Sicht auf alle Einrichtungs-Intents. */
protocol KidConfiguration: WidgetConfigurationIntent {
    var kidId: String { get }
    /** Gewählte Bereiche des Sammelwidgets in fester Reihenfolge; leer = alle (auch bei allen anderen Widgets). */
    var sectionKeys: [String] { get }
    /** Stundenplan (auch im Sammelwidget) in einer Zeile je Stunde. */
    var compactOn: Bool { get }
    /** Hausübungen (auch im Sammelwidget) mit den überfälligen. */
    var overdueOn: Bool { get }
    /** Entschuldigte Abwesenheiten (auch im Sammelwidget) nach so vielen Tagen ausblenden, 0 = nie. */
    var hideExcusedDays: Int { get }
    /** Gelesene Mitteilungen (auch im Sammelwidget) nach so vielen Tagen ausblenden, 0 = nie. */
    var hideReadDays: Int { get }
}

/** Widgets ohne diese Einstellung bekommen die Vorgabe. */
extension KidConfiguration {
    var hideExcusedDays: Int { Rules.hideExcusedDays }
    var hideReadDays: Int { Rules.hideReadDays }
}

struct KidConfigIntent: KidConfiguration {
    static var title: LocalizedStringResource = "Widget einrichten"
    static var description = IntentDescription("Welches Kind das Widget zeigt – „Alle“ wechselt mit ◀ ▶ zwischen den Kindern.")

    @Parameter(title: "Kind")
    var kid: KidEntity?

    init() {}

    var kidId: String { kid?.id ?? WidgetSpec.all }
    var sectionKeys: [String] { [] }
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
    var sectionKeys: [String] { [] }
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
    var sectionKeys: [String] { [] }
    var compactOn: Bool { false }
    var overdueOn: Bool { overdue }
}

struct AbsencesConfigIntent: KidConfiguration {
    static var title: LocalizedStringResource = "Abwesenheiten einrichten"
    static var description = IntentDescription("Welches Kind das Widget zeigt und wann entschuldigte Abwesenheiten verschwinden.")

    @Parameter(title: "Kind")
    var kid: KidEntity?

    /** Ältere Widgets ohne diesen Wert: nach 7 Tagen. */
    @Parameter(title: "Entschuldigte ausblenden", default: .days7)
    var hideExcused: HideOption

    init() {}

    var kidId: String { kid?.id ?? WidgetSpec.all }
    var sectionKeys: [String] { [] }
    var compactOn: Bool { false }
    var overdueOn: Bool { false }
    var hideExcusedDays: Int { hideExcused.rawValue }
}

struct MessagesConfigIntent: KidConfiguration {
    static var title: LocalizedStringResource = "Mitteilungen einrichten"
    static var description = IntentDescription("Welches Kind das Widget zeigt und wann gelesene Mitteilungen verschwinden.")

    @Parameter(title: "Kind")
    var kid: KidEntity?

    /** Ältere Widgets ohne diesen Wert: nach 14 Tagen. */
    @Parameter(title: "Gelesene ausblenden", default: .days14)
    var hideRead: HideOption

    init() {}

    var kidId: String { kid?.id ?? WidgetSpec.all }
    var sectionKeys: [String] { [] }
    var compactOn: Bool { false }
    var overdueOn: Bool { false }
    var hideReadDays: Int { hideRead.rawValue }
}

struct CombinedConfigIntent: KidConfiguration {
    static var title: LocalizedStringResource = "Sammelwidget einrichten"
    static var description = IntentDescription("Kind und Bereiche des Sammelwidgets – ohne Auswahl zeigt es alle Bereiche.")

    @Parameter(title: "Kind")
    var kid: KidEntity?

    /** Mehrfachwahl; ältere Widgets ohne diesen Wert zeigen alle Bereiche. */
    @Parameter(title: "Bereiche")
    var sections: [SectionOption]?

    /** Beim Sammelwidget vorgegeben (an); beim Stundenplan-Widget bleibt es aus. */
    @Parameter(title: "Kompakt – eine Zeile je Stunde", default: true)
    var compact: Bool

    @Parameter(title: "Überfällige Hausübungen zeigen (bis 7 Tage)", default: false)
    var overdue: Bool

    @Parameter(title: "Entschuldigte ausblenden", default: .days7)
    var hideExcused: HideOption

    @Parameter(title: "Gelesene ausblenden", default: .days14)
    var hideRead: HideOption

    init() {}

    var compactOn: Bool { compact }
    var overdueOn: Bool { overdue }
    var hideExcusedDays: Int { hideExcused.rawValue }
    var hideReadDays: Int { hideRead.rawValue }

    var kidId: String { kid?.id ?? WidgetSpec.all }

    /** Alle gewählt = leer (= alle). */
    var sectionKeys: [String] {
        let chosen = (sections ?? []).map { $0.rawValue }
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
