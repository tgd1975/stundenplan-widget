import SwiftUI
import WidgetKit

/*
 * Die neun Widgets (wie auf Android): Stundenplan, Nächste Stunde, Hausübungen, Tests, Klassenbucheinträge,
 * Abwesenheiten, Mitteilungen, Sammel, Übersicht.
 *
 * Aktualisierung: Jede Timeline lädt zuerst fällige Zugänge (Einstellung „Aktualisieren alle …“),
 * dann liegen Einträge zu jedem Stundenbeginn/-ende und um Mitternacht bereit –
 * das Neuzeichnen braucht kein Netz. „Nächste Stunde“ plant einen Eintrag je Wechsel der Anzeige (`NextLesson.change`). iOS entscheidet selbst, wie oft es Timelines tatsächlich anfordert.
 */

struct Entry: TimelineEntry {
    let date: Date
    let screen: Screen
    let kind: WidgetKind
    let stateKey: String
}

/** Schlüssel für den Widget-Zustand (Kind-Position): Art, Kind und gewählte Bereiche (leer = alle). */
func stateKey(_ kind: WidgetKind, _ kidId: String, _ sections: [String]) -> String {
    "\(kind.key)|\(kidId)|" + (sections.isEmpty ? "alle" : sections.joined(separator: ","))
}

struct Provider<Intent: KidConfiguration>: AppIntentTimelineProvider {
    let kind: WidgetKind

    func placeholder(in context: Context) -> Entry { demo(WidgetSpec(), key: "demo") }

    func snapshot(for configuration: Intent, in context: Context) async -> Entry {
        let cfg = Phone.store.loadConfig()
        if context.isPreview && !cfg.isComplete {
            return demo(WidgetSpec(kid: WidgetSpec.all, sections: configuration.sectionKeys, compact: configuration.compactOn, overdue: configuration.overdueOn,
                                   hideExcused: configuration.hideExcusedDays, hideRead: configuration.hideReadDays), key: "demo")
        }
        return entries(configuration, cfg, from: Date())[0]
    }

    func timeline(for configuration: Intent, in context: Context) async -> Timeline<Entry> {
        var cfg = Phone.store.loadConfig()
        if cfg.isComplete && Phone.refresher.anyDue() {
            // andere Widgets bekommen die neuen Daten über reloadAllTimelines (nur wenn wirklich geladen wurde)
            await Phone.refresh(force: false)
            cfg = Phone.store.loadConfig()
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

    /** Einträge ab jetzt bis morgen: zu jedem Stundenwechsel und um Mitternacht. */
    private func entries(_ c: Intent, _ cfg: Config, from now: Date) -> [Entry] {
        let key = stateKey(kind, c.kidId, c.sectionKeys)
        let st = Phone.store.widgetState(key)
        let spec = WidgetSpec(kid: c.kidId, index: st.index, sections: c.sectionKeys, compact: c.compactOn, overdue: c.overdueOn,
                              hideExcused: c.hideExcusedDays, hideRead: c.hideReadDays)
        let accounts = Phone.store.views(cfg)
        let lessons = accounts.flatMap { $0.data.children.flatMap { $0.lessons } }
        let loading = Phone.store.runState.isLoading
        let times: [Date]
        if kind == .next {
            // ein Eintrag je Stundenwechsel der Kinder, die das Widget zeigen kann (◀ ▶ wechselt zwischen ihnen), ohne Abruf
            let shown = Present.selectKids(Present.allKids(accounts, cfg.aliases), c.kidId)
            times = EntryTimes.nextLessonTimes(kids: shown.map { $0.data.lessons }, from: now)
        } else {
            times = EntryTimes.times(lessons: lessons, from: now)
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
            .containerBackground(for: .widget) { Color(rgb: Tokens.of(entry.screen.theme, dark: scheme == .dark).bg) }
            .widgetURL(Links.settings)
    }
}

private let families: [WidgetFamily] = [.systemMedium, .systemLarge, .systemExtraLarge]

struct TimetableWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "timetable", intent: TimetableConfigIntent.self, provider: Provider<TimetableConfigIntent>(kind: .timetable)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName(Texte.bereichStundenplan)
        .description(Texte.widgetartStundenplanInfo)
        .supportedFamilies(families)
    }
}

struct HomeworkWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "homework", intent: HomeworkConfigIntent.self, provider: Provider<HomeworkConfigIntent>(kind: .homework)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName(Texte.bereichHausuebungen)
        .description(Texte.widgetartHausuebungenInfo)
        .supportedFamilies(families)
    }
}

struct ExamsWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "exams", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .exams)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName(Texte.bereichTests)
        .description(Texte.widgetartTestsInfo)
        .supportedFamilies(families)
    }
}

struct ClassregWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "classreg", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .classreg)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName(Texte.bereichKlassenbuch)
        .description(Texte.widgetartKlassenbuchInfo)
        .supportedFamilies(families)
    }
}

struct AbsencesWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "absences", intent: AbsencesConfigIntent.self, provider: Provider<AbsencesConfigIntent>(kind: .absences)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName(Texte.bereichAbwesenheiten)
        .description(Texte.widgetartAbwesenheitenInfo)
        .supportedFamilies(families)
    }
}

/**
 * „Nächste Stunde“: Klein (auch in StandBy) und Mittel, ein Eintrag je Stundenwechsel. Kind wie bei den anderen Widgets; ein Tippen
 * öffnet die App.
 */
struct NextWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "next", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .next)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName(Texte.bereichNaechsteStunde)
        .description(Texte.widgetartNaechsteStundeInfo)
        .supportedFamilies([.systemSmall, .systemMedium])
    }
}

/** Mitteilungen gehören zum Zugang: ein Kind wählt dessen Zugang, „Alle“ zeigt alle Zugänge zusammen. */
struct MessagesWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "messages", intent: MessagesConfigIntent.self, provider: Provider<MessagesConfigIntent>(kind: .messages)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName(Texte.bereichMitteilungen)
        .description(Texte.widgetartMitteilungenInfo)
        .supportedFamilies(families)
    }
}

struct CombinedWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "all", intent: CombinedConfigIntent.self, provider: Provider<CombinedConfigIntent>(kind: .combined)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName(Texte.widgetSammel)
        .description(Texte.widgetartSammelInfo)
        .supportedFamilies(families)
    }
}

struct OverviewWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "overview", intent: KidConfigIntent.self, provider: Provider<KidConfigIntent>(kind: .overview)) {
            EntryView(entry: $0)
        }
        .configurationDisplayName(Texte.bereichUebersicht)
        .description(Texte.widgetartUebersichtInfo)
        .supportedFamilies(families)
    }
}

@main
struct StundenplanWidgets: WidgetBundle {
    var body: some Widget {
        TimetableWidget()
        NextWidget()
        HomeworkWidget()
        ExamsWidget()
        ClassregWidget()
        AbsencesWidget()
        MessagesWidget()
        CombinedWidget()
        OverviewWidget()
    }
}
