import SwiftUI
import WidgetKit

/**
 * Vorschau aller neun Widgets in der App – mit den eigenen Daten oder (ohne Zugang) mit Beispieldaten.
 * Startargumente für Bildschirmfotos in der CI: -preview [medium|large|lock] [-preview-kinds timetable,all,…]
 * (lock: die Formen am Sperrbildschirm – Rechteck, Kreis, Zeile – auf einem nachgemachten Hintergrundbild, nur „Nächste Stunde“,
 * Stundenplan, Tests und Hausübungen, SBE-5)
 * [-preview-sections classreg,absences,…] (Bereiche des Sammelwidgets, sonst alle)
 * [-preview-compact] (Stundenplan eine Zeile je Stunde; das Sammelwidget ist wie neu eingerichtet immer kompakt) [-preview-overdue] (Hausübungen mit überfälligen)
 * [-preview-zeit 2026-12-07T09:50] (feste Uhrzeit, sonst jetzt: für die laufende Stunde im Bild)
 */
struct PreviewView: View {
    @EnvironmentObject private var model: AppModel
    @State private var large = PreviewView.argument("-preview") == "large"

    static func argument(_ name: String) -> String? {
        let a = ProcessInfo.processInfo.arguments
        guard let i = a.firstIndex(of: name), i + 1 < a.count, !a[i + 1].hasPrefix("-") else { return nil }
        return a[i + 1]
    }

    private var kinds: [WidgetKind] {
        guard let list = Self.argument("-preview-kinds") else { return WidgetKind.allCases }
        return list.split(separator: ",").compactMap { WidgetKind.of(String($0)) }
    }

    private var demo: Bool { !model.config.isComplete }

    /** `-preview lock`: die Formen am Sperrbildschirm statt der Karten. */
    private var lock: Bool { Self.argument("-preview") == "lock" }

    /** `-preview-zeit JJJJ-MM-TTThh:mm` (Bildschirmfotos der CI); fehlt oder fehlerhaft: jetzt. */
    static var now: DateTime {
        guard let z = argument("-preview-zeit") else { return .now }
        let p = z.split(whereSeparator: { "-T:".contains($0) }).compactMap { Int($0) }
        return p.count == 5 ? DateTime(p[0], p[1], p[2], p[3], p[4]) : .now
    }

    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                if !lock {
                    Picker(Texte.iosVorschauGroesse, selection: $large) {
                        Text(Texte.iosVorschauGroesseMittel).tag(false)
                        Text(Texte.iosVorschauGroesseGross).tag(true)
                    }
                    .pickerStyle(.segmented)
                }
                if demo {
                    Text(Texte.iosVorschauBeispieldaten)
                        .font(.footnote).foregroundStyle(.secondary).frame(maxWidth: .infinity, alignment: .leading)
                }
                ForEach(lock ? kinds.filter { Lock.kinds.contains($0) } : kinds, id: \.self) { kind in
                    VStack(alignment: .leading, spacing: 4) {
                        Text(kind.title).font(.footnote.weight(.semibold)).foregroundStyle(.secondary)
                        if lock {
                            LockPreviewCard(kind: kind, demo: demo)
                        } else if kind == .next {
                            // „Nächste Stunde“ gibt es nur klein und mittel (auch in StandBy)
                            WidgetCard(kind: kind, family: .systemSmall, demo: demo)
                            WidgetCard(kind: kind, family: .systemMedium, demo: demo)
                        } else {
                            WidgetCard(kind: kind, family: large ? .systemLarge : .systemMedium, demo: demo)
                        }
                    }
                }
            }
            .padding()
        }
        .background(Color(.systemGroupedBackground))
        .navigationTitle(Texte.iosVorschauTitel)
        .navigationBarTitleDisplayMode(.inline)
    }
}

/** Ein Widget in Originalgröße (iPhone 15/16: klein 158 × 158, mittel 338 × 158, groß 338 × 354 Punkte). */
struct WidgetCard: View {
    @EnvironmentObject private var model: AppModel
    @Environment(\.colorScheme) private var scheme
    let kind: WidgetKind
    let family: WidgetFamily
    let demo: Bool

    /** -preview-theme saisonal: Design „Jahreszeiten & Feste“ mit Weihnachten (Bildschirmfotos in der CI). */
    private var look: Look {
        let a = ProcessInfo.processInfo.arguments
        if let i = a.firstIndex(of: "-preview-theme"), i + 1 < a.count, a[i + 1] == "saisonal" {
            return Look(theme: ThemeSettings(theme: "saisonal", festival: "weihnachten"), birthdays: [:])
        }
        if let i = a.firstIndex(of: "-preview-theme"), i + 1 < a.count, Feste.designs.contains(a[i + 1]) {
            return Look(theme: ThemeSettings(theme: a[i + 1]), birthdays: [:])
        }
        return model.config.look
    }

    var body: some View {
        let now = PreviewView.now
        let accounts = demo ? Demo.accounts(now) : model.views
        let cfg = model.config
        let sections = PreviewView.argument("-preview-sections")?.split(separator: ",").map(String.init) ?? []
        let args = ProcessInfo.processInfo.arguments
        let spec = WidgetSpec(kid: WidgetSpec.all, index: 0, sections: sections,
                              compact: args.contains("-preview-compact") || kind == .combined, overdue: args.contains("-preview-overdue"))
        let s = Present.screen(kind, accounts, demo ? [:] : cfg.aliases, cfg.display, spec, now, look: look)
        ScreenView(screen: s, kind: kind, stateKey: "preview", family: family, interactive: false)
            .padding(14)
            .frame(width: family == .systemSmall ? 158 : 338, height: family == .systemLarge ? 354 : 158, alignment: .top)
            .clipped()
            .background(Color(rgb: Tokens.of(s.theme, dark: scheme == .dark).bg))
            .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
            .shadow(color: .black.opacity(0.15), radius: 6, y: 2)
            .frame(maxWidth: .infinity)
    }
}

/**
 * Die Formen am Sperrbildschirm in Originalgröße (iPhone 15 Pro: Rechteck 172 × 76, Kreis 76 × 76 Punkte) auf einem nachgemachten
 * Hintergrundbild, hell und dunkel wie das System es tönt. Das ist keine Aufnahme des echten Sperrbildschirms: die Hintergrundfläche und
 * ihre Tönung sind nachgebaut, Inhalt und Anordnung der Formen kommen aus dem Datenkern (`Lock.card`) wie im Widget.
 */
struct LockPreviewCard: View {
    @EnvironmentObject private var model: AppModel
    @Environment(\.colorScheme) private var scheme
    let kind: WidgetKind
    let demo: Bool

    private var dark: Bool { scheme == .dark }
    /** Text des Systems am Sperrbildschirm: weiß auf dunklem, dunkel auf hellem Bild. */
    private var ink: Color { dark ? .white : Color(white: 0.1) }

    private func shape(_ view: some View, _ width: CGFloat, circle: Bool) -> some View {
        view
            .foregroundStyle(ink)
            .frame(width: width, height: 76)
            .background(ink.opacity(0.16), in: circle ? AnyShape(Circle()) : AnyShape(RoundedRectangle(cornerRadius: 20, style: .continuous)))
    }

    var body: some View {
        let now = PreviewView.now
        let accounts = demo ? Demo.accounts(now) : model.views
        let cfg = model.config
        let args = ProcessInfo.processInfo.arguments
        let spec = WidgetSpec(kid: WidgetSpec.all, index: 0, overdue: args.contains("-preview-overdue"))
        let card = Lock.card(kind, accounts, demo ? [:] : cfg.aliases, cfg.display, spec, now)
        VStack(spacing: 14) {
            if kind == .next { Text(card.inline).font(.headline).lineLimit(1).foregroundStyle(ink) }   // die Zeile über der Uhr
            HStack(spacing: 10) {
                shape(LockRectView(card: card).padding(.horizontal, 12).padding(.vertical, 8), 172, circle: false)
                if kind != .timetable { shape(LockCircleView(circle: card.circle), 76, circle: true) }
            }
        }
        .padding(.vertical, 16)
        .frame(maxWidth: .infinity)
        .background(LinearGradient(colors: dark ? [.indigo.opacity(0.7), .black] : [.orange.opacity(0.3), .brown.opacity(0.45)],
                                   startPoint: .top, endPoint: .bottom),
                    in: RoundedRectangle(cornerRadius: 22, style: .continuous))
    }
}
