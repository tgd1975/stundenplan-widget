import SwiftUI
import WidgetKit

/**
 * Vorschau aller acht Widgets in der App – mit den eigenen Daten oder (ohne Zugang) mit Beispieldaten.
 * Startargumente für Bildschirmfotos in der CI: -preview [medium|large] [-preview-kinds timetable,all,…]
 * [-preview-tabs classreg,absences,…] (Bereiche des Sammelwidgets, sonst alle) [-preview-layout list|tabs] (Darstellung, sonst Liste)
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

    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                Picker(Texte.iosVorschauGroesse, selection: $large) {
                    Text(Texte.iosVorschauGroesseMittel).tag(false)
                    Text(Texte.iosVorschauGroesseGross).tag(true)
                }
                .pickerStyle(.segmented)
                if demo {
                    Text(Texte.iosVorschauBeispieldaten)
                        .font(.footnote).foregroundStyle(.secondary).frame(maxWidth: .infinity, alignment: .leading)
                }
                ForEach(kinds, id: \.self) { kind in
                    VStack(alignment: .leading, spacing: 4) {
                        Text(kind.title).font(.footnote.weight(.semibold)).foregroundStyle(.secondary)
                        WidgetCard(kind: kind, family: large ? .systemLarge : .systemMedium, demo: demo)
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

/** Ein Widget in Originalgröße (iPhone 15/16: mittel 338 × 158, groß 338 × 354 Punkte). */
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
        let now = DateTime.now
        let accounts = demo ? Demo.accounts(now) : model.views
        let cfg = model.config
        let tabs = PreviewView.argument("-preview-tabs")?.split(separator: ",").map(String.init) ?? []
        let layout = PreviewView.argument("-preview-layout") ?? WidgetSpec.list
        let spec = WidgetSpec(kid: WidgetSpec.all, index: 0, section: "timetable", tabs: tabs, layout: layout)
        let s = Present.screen(kind, accounts, demo ? [:] : cfg.aliases, cfg.display, spec, now, look: look)
        ScreenView(screen: s, kind: kind, stateKey: "preview", family: family, interactive: false)
            .padding(14)
            .frame(width: 338, height: family == .systemLarge ? 354 : 158, alignment: .top)
            .clipped()
            .background(Color(rgb: Tokens.of(s.theme, dark: scheme == .dark).bg))
            .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
            .shadow(color: .black.opacity(0.15), radius: 6, y: 2)
            .frame(maxWidth: .infinity)
    }
}
