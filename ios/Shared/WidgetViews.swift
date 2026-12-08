import AppIntents
import SwiftUI
import UIKit
import WidgetKit

/*
 * Darstellung eines core-Screens als SwiftUI-View – im Widget und in der Vorschau der App.
 * Farben: Hintergrund und Akzent aus dem Design (Feste.palettes, hell/dunkel), Textfarben vom
 * System, feste Akzentfarben für Entfall/Änderung/Test (wie auf Android und Windows).
 */

extension Color {
    init(rgb: UInt32) {
        self.init(red: Double((rgb >> 16) & 0xFF) / 255, green: Double((rgb >> 8) & 0xFF) / 255, blue: Double(rgb & 0xFF) / 255)
    }
}

extension Accent {
    var color: Color? { self == .none ? nil : Color(rgb: rgb) }
}

enum Links {
    static let settings = URL(string: "stundenplan://settings")!

    static func open(_ accountId: String) -> URL {
        accountId.isEmpty ? settings : URL(string: "stundenplan://open?account=\(Untis.formEncode(accountId))")!
    }
}

/** Was eine Widget-Größe an Zeilen fasst (Widgets können nicht scrollen). */
func maxRows(_ family: WidgetFamily, _ s: Screen, _ kind: WidgetKind) -> Int {
    let tabs = kind == .combined && !s.tabs.isEmpty ? 1 : 0
    let error = s.error.isEmpty ? 0 : 1
    switch family {
    case .systemMedium, .systemSmall:
        // kompakt: Kindwahl in der Kopfzeile, Einträge einzeilig
        return 4 - tabs - error
    default:
        let extra = (s.kidName.isEmpty ? 0 : 1) + tabs + error
        return max(3, 9 - extra)
    }
}

struct ScreenView: View {
    let screen: Screen
    let kind: WidgetKind
    let stateKey: String
    let family: WidgetFamily
    var interactive = true

    @Environment(\.colorScheme) private var scheme

    private var dark: Bool { scheme == .dark }
    private var palette: Palette { screen.theme.palette(dark: dark) }
    private var accent: Color { Color(rgb: palette.accentRGB) }
    private var compact: Bool { family == .systemMedium || family == .systemSmall }

    var background: Color { Color(rgb: palette.bgRGB) }

    var body: some View {
        let (shown, more) = Present.fit(screen.rows, maxRows(family, screen, kind))
        VStack(alignment: .leading, spacing: compact ? 3 : 4) {
            header
            if !compact && !screen.kidName.isEmpty { kidRow }
            if kind == .combined && !screen.tabs.isEmpty { tabs }
            Rectangle().fill(accent.opacity(0.7)).frame(height: 1)
            if screen.rows.isEmpty {
                empty
            } else {
                ForEach(Array(shown.enumerated()), id: \.offset) { _, row in
                    Link(destination: Links.open(row.accountId)) { RowView(row: row, accent: accent, compact: compact) }
                }
                if !compact && more > 0 {
                    Text("+ \(more) weitere").font(.caption2).foregroundStyle(.secondary)
                }
            }
            Spacer(minLength: 0)
            footer(more: compact ? more : 0)
        }
        // Links färben ihren Inhalt sonst in der Systemfarbe (blau)
        .tint(Color.primary)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        // Goth ist immer schwarz: die Textfarben des Systems dann auch am hellen Gerät wie im Dunkeln
        .environment(\.colorScheme, screen.theme.isAlwaysDark ? .dark : scheme)
    }

    // ------------------------------------------------------------------ Teile

    @ViewBuilder
    private func tap<Content: View>(_ intent: some AppIntent, @ViewBuilder _ content: () -> Content) -> some View {
        if interactive {
            Button(intent: intent) { content() }.buttonStyle(.plain)
        } else {
            content()
        }
    }

    private var header: some View {
        HStack(alignment: .firstTextBaseline, spacing: 6) {
            tap(RefreshIntent()) {
                HStack(alignment: .firstTextBaseline, spacing: 6) {
                    // Lange Titel („Klassenbucheinträge“) werden kleiner, statt das Datum abzuschneiden
                    Text(screen.title).font(compact ? .subheadline.weight(.semibold) : .headline).lineLimit(1)
                        .minimumScaleFactor(0.75)
                        .foregroundStyle(screen.theme.isVivid ? accent : Color.primary)
                        .layoutPriority(2)
                    Text(screen.date).font(.caption).foregroundStyle(.secondary).lineLimit(1).fixedSize()
                }
            }
            Spacer(minLength: 4)
            if compact && !screen.kidName.isEmpty { kidControls(short: true).layoutPriority(1) }
            if !screen.theme.ornament.isEmpty, let img = UIImage(named: screen.theme.ornament) {
                Image(uiImage: img).resizable().scaledToFit().frame(width: compact ? 20 : 26, height: compact ? 20 : 26)
                    .alignmentGuide(.firstTextBaseline) { $0[.bottom] - 4 }
                    .accessibilityHidden(true)
            }
            tap(RefreshIntent()) {
                Image(systemName: "arrow.clockwise").font(.caption.weight(.semibold)).foregroundStyle(.secondary)
                    .accessibilityLabel("Aktualisieren")
            }
        }
    }

    private var kidRow: some View {
        HStack(spacing: 6) {
            kidControls(short: false)
            Spacer(minLength: 0)
        }
    }

    /** ◀ Name 1/2 ▶ – kompakt mit Vornamen (bei der Übersicht mit mehreren Kindern: alle Vornamen). */
    private func kidControls(short: Bool) -> some View {
        let name = short && screen.canSwitch ? Rules.firstName(screen.kidName) : screen.kidName
        return HStack(spacing: short ? 2 : 6) {
            if screen.canSwitch {
                tap(SwitchKidIntent(key: stateKey, delta: -1)) {
                    Image(systemName: "chevron.left").font(.caption.weight(.bold)).foregroundStyle(accent)
                        .frame(width: 22, height: 18).contentShape(Rectangle()).accessibilityLabel("Vorheriges Kind")
                }
            }
            tap(SwitchKidIntent(key: stateKey, delta: 1)) {
                HStack(spacing: 4) {
                    Text(name).font(.caption.weight(.semibold)).lineLimit(1)
                    if !screen.kidPos.isEmpty { Text(screen.kidPos).font(.caption2).foregroundStyle(.secondary) }
                }
            }
            .disabled(!screen.canSwitch)
            if screen.canSwitch {
                tap(SwitchKidIntent(key: stateKey, delta: 1)) {
                    Image(systemName: "chevron.right").font(.caption.weight(.bold)).foregroundStyle(accent)
                        .frame(width: 22, height: 18).contentShape(Rectangle()).accessibilityLabel("Nächstes Kind")
                }
            }
        }
    }

    /** Nur die gewählten Reiter; bei vielen enger, damit sechs in ein mittleres Widget passen. */
    private var tabs: some View {
        let shown = Present.tabs.filter { screen.tabs.contains($0.0) }
        return HStack(spacing: shown.count > 4 ? 2 : 4) {
            ForEach(shown.indices, id: \.self) { i in
                let section = shown[i].0
                let label = shown[i].1
                let selected = section == screen.section
                tap(SelectSectionIntent(key: stateKey, section: section)) {
                    Text(label)
                        .font(.caption2.weight(selected ? .bold : .regular))
                        .foregroundStyle(selected ? AnyShapeStyle(accent) : AnyShapeStyle(HierarchicalShapeStyle.secondary))
                        .padding(.horizontal, shown.count > 4 ? 4 : 6).padding(.vertical, 2)
                        .background(selected ? accent.opacity(0.15) : .clear, in: Capsule())
                        .lineLimit(1).minimumScaleFactor(0.75)
                }
            }
            Spacer(minLength: 0)
        }
    }

    @ViewBuilder
    private var empty: some View {
        let text = Text(screen.empty).font(.caption).foregroundStyle(screen.emptyIsError ? AnyShapeStyle(Accent.red.color!) : AnyShapeStyle(HierarchicalShapeStyle.secondary))
            .multilineTextAlignment(.leading)
        switch screen.action {
        case .refresh: tap(RefreshIntent()) { text }
        case .setup, .configure: Link(destination: Links.settings) { text }
        }
    }

    private func footer(more: Int) -> some View {
        HStack(alignment: .bottom, spacing: 6) {
            if !screen.error.isEmpty {
                Link(destination: Links.settings) {
                    Text(screen.error).font(.caption2).foregroundStyle(Accent.red.color!).lineLimit(compact ? 1 : 2)
                }
            }
            if more > 0 {
                Text("+ \(more) weitere").font(.caption2).foregroundStyle(.secondary).lineLimit(1).fixedSize()
            }
            Spacer(minLength: 0)
            Text(screen.status).font(.caption2).foregroundStyle(.secondary).lineLimit(1)
        }
    }
}

struct RowView: View {
    let row: Row
    let accent: Color
    let compact: Bool

    private var bar: some View {
        RoundedRectangle(cornerRadius: 1.5).fill(row.bar.color ?? .clear).frame(width: 3)
    }

    var body: some View {
        Group {
            switch row.type {
            case .lesson: lesson
            case .item: item
            case .section: section
            case .more, .note: note
            }
        }
        .opacity(row.faded ? 0.5 : 1)
        .padding(.vertical, 1)
        .background(row.current ? accent.opacity(0.12) : .clear, in: RoundedRectangle(cornerRadius: 4))
        .foregroundStyle(.primary)
    }

    private var lesson: some View {
        HStack(alignment: .center, spacing: 6) {
            bar
            if let p = row.period {
                Text(p).font(.caption.weight(.bold).monospacedDigit()).frame(width: 26, alignment: .trailing).lineLimit(1)
                    .minimumScaleFactor(0.7)
            }
            VStack(alignment: .trailing, spacing: 0) {
                Text(row.start)
                if !compact { Text(row.end) }
            }
            .font(.system(size: 10).monospacedDigit()).foregroundStyle(.secondary)
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 4) {
                    Text(row.title).font(.caption.weight(.semibold)).strikethrough(row.strike).lineLimit(1)
                    if !row.pill.isEmpty {
                        Text(row.pill).font(.system(size: 9, weight: .semibold)).foregroundStyle(.white)
                            .padding(.horizontal, 4).padding(.vertical, 1)
                            .background(row.pillAccent.color ?? .gray, in: Capsule())
                            .lineLimit(1).fixedSize()
                    }
                }
                if !compact && !row.detail.isEmpty { lessonDetail }
            }
            if compact && !row.detail.isEmpty { lessonDetail.layoutPriority(-1) }
            Spacer(minLength: 2)
            Text(row.right).font(.caption2.weight(.medium))
                .foregroundStyle(row.rightAccent.color.map { AnyShapeStyle($0) } ?? AnyShapeStyle(HierarchicalShapeStyle.secondary)).lineLimit(1)
        }
        .fixedSize(horizontal: false, vertical: true)
    }

    /** Abschnittsüberschrift der Liste (Sammel): fett in `accent`, mit etwas Luft darüber. */
    private var section: some View {
        Text(row.title).font(.caption.weight(.bold)).foregroundStyle(accent).lineLimit(1).minimumScaleFactor(0.8)
            .padding(.top, 3)
    }

    /** „+ N weitere“ und Hinweise unter einer Überschrift: `klein` in `muted`, Fehler in `cancel`. */
    private var note: some View {
        Text(row.title).font(.caption2)
            .foregroundStyle(row.titleAccent == .red ? AnyShapeStyle(Accent.red.color!) : AnyShapeStyle(HierarchicalShapeStyle.secondary))
            .lineLimit(2).padding(.leading, 9)
    }

    private var lessonDetail: some View {
        Text(row.detail).font(.caption2)
            .foregroundStyle(row.detailAccent.color.map { AnyShapeStyle($0) } ?? AnyShapeStyle(HierarchicalShapeStyle.secondary))
            .lineLimit(1)
    }

    private var item: some View {
        HStack(alignment: .top, spacing: 6) {
            bar
            if !row.left.isEmpty {
                Text(row.left).font(.caption2.weight(.semibold))
                    .foregroundStyle(row.leftAccent.color.map { AnyShapeStyle($0) } ?? AnyShapeStyle(HierarchicalShapeStyle.secondary))
                    .frame(width: 58, alignment: .leading).lineLimit(1).minimumScaleFactor(0.8)
            }
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 4) {
                    if !row.icon.isEmpty {
                        Text(row.icon).font(.caption.weight(.semibold))
                            .foregroundStyle(row.iconAccent.color.map { AnyShapeStyle($0) } ?? AnyShapeStyle(HierarchicalShapeStyle.secondary))
                    }
                    Text(row.title).font(.caption.weight(.semibold)).lineLimit(1)
                    Spacer(minLength: 2)
                    if !row.right.isEmpty {
                        Text(row.right).font(.caption2.weight(.medium))
                            .foregroundStyle(row.rightAccent.color.map { AnyShapeStyle($0) } ?? AnyShapeStyle(HierarchicalShapeStyle.secondary)).lineLimit(1)
                    }
                }
                if !compact && !row.detail.isEmpty {
                    Text(row.detail).font(.caption2).foregroundStyle(.secondary).lineLimit(2)
                }
            }
        }
        .fixedSize(horizontal: false, vertical: true)
    }
}
