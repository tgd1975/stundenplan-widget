import SwiftUI
import WidgetKit

/*
 * Die acht Widgets (wie auf Android): Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten,
 * Mitteilungen, Sammel, Übersicht.
 *
 * Aktualisierung: Jede Timeline lädt zuerst fällige Zugänge (Einstellung „Aktualisieren alle …“),
 * dann liegen Einträge zu jedem Stundenbeginn/-ende, um Mitternacht und (Chanukka) um 16 Uhr bereit –
 * das Neuzeichnen braucht kein Netz. iOS entscheidet selbst, wie oft es Timelines tatsächlich anfordert.
 */

struct Entry: TimelineEntry {
    let date: Date
    let screen: Screen
    let kind: WidgetKind
    let stateKey: String
}

/**
 * Schlüssel für den Widget-Zustand (Kind-Position, aktiver Reiter). Alle Reiter → "timetable" wie früher der
 * Startreiter, damit bestehende Widgets ihren Zustand behalten; sonst die gewählten Reiter.
 */
func stateKey(_ kind: WidgetKind, _ kidId: String, _ tabs: [String]) -> String {
    "\(kind.key)|\(kidId)|" + (tabs.isEmpty ? "timetable" : tabs.joined(separator: ","))
}

struct Provider<Intent: KidConfiguration>: AppIntentTimelineProvider {
    let kind: WidgetKind

    func placeholder(in context: Context) -> Entry { demo(WidgetSpec(), key: "demo") }

    func snapshot(for configuration: Intent, in context: Context) async -> Entry {
        let cfg = Store.loadConfig()
        if context.isPreview && !cfg.isComplete {
            return demo(WidgetSpec(kid: WidgetSpec.all, tabs: configuration.tabKeys, layout: configuration.layoutKey), key: "demo")
        }
        return entries(configuration, cfg, from: Date())[0]
    }

    func timeline(for configuration: Intent, in context: Context) async -> Timeline<Entry> {
        var cfg = Store.loadConfig()
        if cfg.isComplete && Refresher.anyDue(cfg) {
            // andere Widgets bekommen die neuen Daten über reloadAllTimelines (nur wenn wirklich geladen wurde)
            await Refresher.refresh(force: false)
            cfg = Store.loadConfig()
        }
        let now = Date()
        let next = now.addingTimeInterval(Double(max(15, cfg.refreshMinutes)) * 60)
        return Timeline(entries: entries(configuration, cfg, from: now), policy: .after(next))
    }

    private func demo(_ spec: WidgetSpec, key: String) -> Entry {
        let now = DateTime.now
        let s = Present.screen(kind, Demo.accounts(now), [:], Display(), spec, now)
        return Entry(date: Date(), screen: s, kind: kind, stateKey: key)
    }

    /** Einträge ab jetzt bis morgen: zu jedem Stundenwechsel, um Mitternacht und um 16 Uhr (Chanukka). */
    private func entries(_ c: Intent, _ cfg: Config, from now: Date) -> [Entry] {
        let key = stateKey(kind, c.kidId, c.tabKeys)
        let st = Store.widgetState(key)
        // ohne gespeicherten Reiter: der erste gezeigte (Present.section)
        let spec = WidgetSpec(kid: c.kidId, index: st.index, section: st.section ?? "", tabs: c.tabKeys, layout: c.layoutKey)
        let accounts = Store.views(cfg)
        let lessons = accounts.flatMap { $0.data.children.flatMap { $0.lessons } }
        let loading = Store.isLoading
        var times = [now]
        var t = DateTime(date: now)
        let horizon = now.addingTimeInterval(26 * 3600)
        while times.count < 48 {
            var next = Rules.nextChange(lessons, t)
            if let f = Feste.nextChange(t, cfg.theme), f < next { next = f }
            let d = next.date()
            if d > horizon || d <= times.last! { break }
            times.append(d)
            t = next
        }
        return times.enumerated().map { i, d in
            Entry(date: d, screen: Present.screen(kind, accounts, cfg.aliases, cfg.display, spec, DateTime(date: d),
                                                  loading: i == 0 && loading, look: cfg.look),
                  kind: kind, stateKey: key)
        }
    }
}

struct EntryView: View {
    let entry: Entry

    @Environment(\.widgetFamily) private var family
    @Environment(\.colorScheme) private var scheme

    var body: some View {
        ScreenView(screen: entry.screen, kind: entry.kind, stateKey: entry.stateKey, family: family)
            .containerBackground(for: .widget) { Color(rgb: entry.screen.theme.palette(dark: scheme == .dark).bgRGB) }
            .widgetURL(Links.settings)
    }
}

private let families: [WidgetFamily] = [.systemMedium, .systemLarge, .systemExtraLarge]

struct TimetableWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "timetable", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .timetable)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName("Stundenplan")
        .description("Heutiger Schultag – nach der letzten Stunde der nächste. Änderungen farbig.")
        .supportedFamilies(families)
    }
}

struct HomeworkWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "homework", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .homework)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName("Hausübungen")
        .description("Offene Hausübungen nach Fälligkeit, erledigte ausgegraut.")
        .supportedFamilies(families)
    }
}

struct ExamsWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "exams", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .exams)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName("Tests")
        .description("Tests und Schularbeiten der nächsten sechs Wochen.")
        .supportedFamilies(families)
    }
}

struct ClassregWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "classreg", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .classreg)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName("Klassenbucheinträge")
        .description("Klassenbucheinträge der letzten 30 Tage.")
        .supportedFamilies(families)
    }
}

struct AbsencesWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "absences", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .absences)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName("Abwesenheiten")
        .description("Abwesenheiten und Verspätungen der letzten 30 Tage.")
        .supportedFamilies(families)
    }
}

/** Mitteilungen gehören zum Zugang: ein Kind wählt dessen Zugang, „Alle“ zeigt alle Zugänge zusammen. */
struct MessagesWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "messages", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .messages)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName("Mitteilungen")
        .description("Nachrichten des Tages und Mitteilungen – ungelesene immer, gelesene der letzten 30 Tage.")
        .supportedFamilies(families)
    }
}

struct CombinedWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "all", intent: CombinedConfigIntent.self, provider: Provider<CombinedConfigIntent>(kind: .combined)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName("Sammel")
        .description("Mehrere Bereiche an einem Platz, als Liste oder mit Reitern – du wählst, welche.")
        .supportedFamilies(families)
    }
}

struct OverviewWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "overview", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .overview)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName("Übersicht")
        .description("Das Wichtigste auf einen Blick: Nachrichten, Änderungen, Tests, fällige Hausübungen, Klassenbucheinträge, Abwesenheiten.")
        .supportedFamilies(families)
    }
}

@main
struct StundenplanWidgets: WidgetBundle {
    var body: some Widget {
        TimetableWidget()
        HomeworkWidget()
        ExamsWidget()
        ClassregWidget()
        AbsencesWidget()
        MessagesWidget()
        CombinedWidget()
        OverviewWidget()
    }
}
