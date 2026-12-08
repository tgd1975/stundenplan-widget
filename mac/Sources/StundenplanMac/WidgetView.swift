#if canImport(AppKit)
import AppKit
import SwiftUI

/*
 * Darstellung eines core-Screens (Aufbau wie ios/Shared/WidgetViews.swift, große Fassung; Farben,
 * Schriftgrößen und Maße nach docs/gestaltung/README.md). Alle Zeilen sind sichtbar, die Höhe ergibt
 * sich aus dem Inhalt. In „Jahreszeiten & Feste“ kommen Hintergrund und Akzent aus dem Design.
 *
 * Die View reagiert selbst auf nichts: Sie meldet, wo die anklickbaren Stellen liegen, und das
 * Fenster wertet die Maus aus (wie unter Windows: Klick, Ziehen, Doppelklick).
 */

enum HitTarget: Hashable {
    case previousKid, nextKid
    case tab(String)
    case empty, error
    case header          // nur fürs Mausrad
}

struct HitArea: Equatable {
    let target: HitTarget
    let frame: CGRect    // Ursprung oben links im Widget
}

private struct HitKey: PreferenceKey {
    static var defaultValue: [HitArea] = []
    static func reduce(value: inout [HitArea], nextValue: () -> [HitArea]) { value += nextValue() }
}

private let hitSpace = "widget"

private extension View {
    func hit(_ target: HitTarget) -> some View {
        background(GeometryReader { g in
            Color.clear.preference(key: HitKey.self, value: [HitArea(target: target, frame: g.frame(in: .named(hitSpace)))])
        })
    }
}

extension Color {
    init(rgb: UInt32) {
        self.init(red: Double((rgb >> 16) & 0xFF) / 255, green: Double((rgb >> 8) & 0xFF) / 255, blue: Double(rgb & 0xFF) / 255)
    }
}

/** Farben aus docs/gestaltung/tokens.json, hell und dunkel. */
struct Tokens {
    var bg: Color
    let ink, muted, faded, line: Color
    var accent: Color
    var now: Color
    let cancel, change, exam, onStatus: Color

    static let light = Tokens(bg: Color(rgb: 0xFBFAF6), ink: Color(rgb: 0x191C32), muted: Color(rgb: 0x596079),
                              faded: Color(rgb: 0x868CA5), line: Color(rgb: 0xE2E4EE), accent: Color(rgb: 0x2B45D4),
                              now: Color(rgb: 0xFFF2A8), cancel: Color(rgb: 0xC42A22), change: Color(rgb: 0xA35000),
                              exam: Color(rgb: 0x7A3BDB), onStatus: Color(rgb: 0xFFFFFF))
    static let dark = Tokens(bg: Color(rgb: 0x151931), ink: Color(rgb: 0xECEEF8), muted: Color(rgb: 0xA2A8C6),
                             faded: Color(rgb: 0x666C90), line: Color(rgb: 0x2D3358), accent: Color(rgb: 0x8EA0FF),
                             now: Color(rgb: 0x403A1A), cancel: Color(rgb: 0xFF7B72), change: Color(rgb: 0xFFAE57),
                             exam: Color(rgb: 0xC3A2FF), onStatus: Color(rgb: 0x151931))

    static func of(_ theme: ThemeState, dark: Bool) -> Tokens {
        let dark = dark || theme.isAlwaysDark
        var t = dark ? Tokens.dark : Tokens.light
        if !theme.isStandard {
            let palette = theme.palette(dark: dark)
            t.bg = Color(rgb: palette.bgRGB)
            t.accent = Color(rgb: palette.accentRGB)
            if theme.isVivid { t.now = t.accent.opacity(dark ? 0.13 : 0.10) }   // laufende Stunde in der Farbe des Designs
        }
        return t
    }

    /** Bedeutung aus dem Datenkern → Farbe. */
    func color(_ accent: Accent) -> Color? {
        switch accent {
        case .none: return nil
        case .red: return cancel
        case .orange: return change
        case .purple: return exam
        case .blue: return self.accent
        case .gray: return muted
        }
    }
}

/** Schmuckbilder: im Programm aus Contents/Resources/decor, ohne Bundle aus dem Repository. */
enum Decor {
    static var directories: [URL] {
        let here = URL(fileURLWithPath: FileManager.default.currentDirectoryPath, isDirectory: true)
        return [Bundle.main.resourceURL?.appendingPathComponent("decor"),
                here.appendingPathComponent("assets/decor"),
                here.appendingPathComponent("../assets/decor")].compactMap { $0 }
    }

    static func image(_ name: String) -> NSImage? {
        if name.isEmpty { return nil }
        for dir in directories {
            if let image = NSImage(contentsOf: dir.appendingPathComponent(name + ".png")) { return image }
        }
        return nil
    }
}

struct WidgetView: View {
    let screen: Screen
    let kind: WidgetKind
    let width: CGFloat
    /** Feste Höhe in Punkten (das Fenster ist genau so hoch), nil = so hoch wie der Inhalt. */
    var height: CGFloat? = nil
    /** Bei fester Höhe: nur die ersten Einträge, dazu „… und N weitere“. nil = alle. */
    var shownRows: Int? = nil
    var onHitAreas: ([HitArea]) -> Void = { _ in }

    static let corner: CGFloat = 22
    static let padding: CGFloat = 12
    static let spacing: CGFloat = 4

    /** Bei fester Höhe die ersten Zeilen (ohne Überschrift allein am Ende) und wie viele Einträge fehlen. */
    private var fitted: (shown: [Row], hidden: Int) { shownRows.map { Present.fit(screen.rows, $0) } ?? (screen.rows, 0) }
    private var rows: [Row] { fitted.shown }

    @Environment(\.colorScheme) private var scheme

    private var tokens: Tokens { Tokens.of(screen.theme, dark: scheme == .dark) }
    private var accent: Color { tokens.accent }

    var body: some View {
        VStack(alignment: .leading, spacing: Self.spacing) {
            VStack(alignment: .leading, spacing: 2) {
                header
                if !screen.kidName.isEmpty { kidRow }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .hit(.header)
            Rectangle().fill(tokens.line).frame(height: 1).padding(.vertical, 2)
            if kind == .combined && !screen.tabs.isEmpty { tabs }
            if screen.rows.isEmpty {
                Text(screen.empty).font(.system(size: 14))
                    .foregroundStyle(screen.emptyIsError ? tokens.cancel : tokens.muted)
                    .multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: .infinity)
                    .hit(.empty)
            } else {
                ForEach(Array(rows.enumerated()), id: \.offset) { _, row in
                    WidgetRow(row: row, tokens: tokens)
                }
                if rows.count < screen.rows.count && fitted.hidden > 0 {
                    Text(Truncation.note(fitted.hidden)).font(.system(size: 11)).foregroundStyle(tokens.muted)
                        .frame(height: Truncation.noteHeight, alignment: .leading)
                }
            }
            if !screen.error.isEmpty {
                Text(screen.error).font(.system(size: 12)).foregroundStyle(tokens.cancel)
                    .fixedSize(horizontal: false, vertical: true)
                    .hit(.error)
            }
            if !screen.status.isEmpty {
                Text(screen.status).font(.system(size: 11)).foregroundStyle(tokens.muted)
                    .frame(maxWidth: .infinity, alignment: .trailing)
            }
        }
        .padding(Self.padding)
        .foregroundStyle(tokens.ink)
        .frame(width: width, height: height, alignment: .topLeading)
        .fixedSize(horizontal: false, vertical: height == nil)
        .background(tokens.bg, in: RoundedRectangle(cornerRadius: Self.corner, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: Self.corner, style: .continuous).strokeBorder(tokens.line))
        .coordinateSpace(name: hitSpace)
        .onPreferenceChange(HitKey.self) { onHitAreas($0) }
    }

    private var header: some View {
        HStack(alignment: .center, spacing: 6) {
            Text(screen.title).font(.system(size: 18, weight: .bold)).lineLimit(1).layoutPriority(1)
                .foregroundStyle(screen.theme.isVivid ? accent : tokens.ink)
            Spacer(minLength: 4)
            Text(screen.date).font(.system(size: 13)).foregroundStyle(tokens.muted).lineLimit(1)
            if let image = Decor.image(screen.theme.ornament) {
                Image(nsImage: image).resizable().interpolation(.high).scaledToFit().frame(width: 32, height: 32)
                    .accessibilityHidden(true)
            }
        }
    }

    /** ◀ Name 1/2 ▶ – bei der Übersicht die Vornamen der Kinder. */
    private var kidRow: some View {
        HStack(spacing: 4) {
            if screen.canSwitch { arrow("chevron.left", "Vorheriges Kind", .previousKid) }
            HStack(spacing: 5) {
                Text(screen.kidName).font(.system(size: 14, weight: .bold)).lineLimit(1)
                if !screen.kidPos.isEmpty { Text(screen.kidPos).font(.system(size: 12)).foregroundStyle(tokens.muted) }
            }
            .modifier(NameHit(active: screen.canSwitch))
            if screen.canSwitch { arrow("chevron.right", "Nächstes Kind", .nextKid) }
        }
    }

    private struct NameHit: ViewModifier {
        let active: Bool
        func body(content: Content) -> some View {
            if active { content.hit(.nextKid) } else { content }
        }
    }

    private func arrow(_ symbol: String, _ label: String, _ target: HitTarget) -> some View {
        Image(systemName: symbol).font(.system(size: 11, weight: .bold)).foregroundStyle(accent)
            .frame(width: 20, height: 18).accessibilityLabel(label).hit(target)
    }

    /** Nur die gewählten Reiter; bei vielen enger, damit sie in ein schmales Widget passen. */
    private var tabs: some View {
        let shown = Present.tabs.filter { screen.tabs.contains($0.0) }
        return HStack(spacing: 4) {
            ForEach(shown.indices, id: \.self) { i in
                let section = shown[i].0
                let selected = section == screen.section
                Text(shown[i].1)
                    .font(.system(size: 12, weight: selected ? .bold : .regular))
                    .foregroundStyle(selected ? accent : tokens.muted)
                    .lineLimit(1).minimumScaleFactor(0.75)
                    .padding(.horizontal, shown.count > 4 ? 4 : 7).padding(.vertical, 3)
                    .background(selected ? accent.opacity(0.14) : .clear, in: RoundedRectangle(cornerRadius: 10))
                    .hit(.tab(section))
            }
            Spacer(minLength: 0)
        }
    }
}

struct WidgetRow: View {
    let row: Row
    let tokens: Tokens

    /** Vergangenes und Erledigtes ganz zurückgenommen; ein Entfall behält seinen Rotstift. */
    private var dimmed: Bool { row.faded }
    private var ink: Color { dimmed ? tokens.faded : tokens.ink }
    private var muted: Color { dimmed ? tokens.faded : tokens.muted }

    private func tinted(_ accent: Accent) -> Color {
        dimmed ? tokens.faded : (tokens.color(accent) ?? tokens.muted)
    }

    private var barColor: Color {
        if row.strike { return tokens.cancel }
        if row.current { return tokens.accent }
        if dimmed { return row.bar == .none ? .clear : tokens.faded }
        return tokens.color(row.bar) ?? .clear
    }

    private var bar: some View {
        RoundedRectangle(cornerRadius: 2).fill(barColor).frame(width: 4)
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
        .padding(.vertical, 2)
        .background(row.current ? tokens.now : .clear, in: RoundedRectangle(cornerRadius: 10))
    }

    private var lesson: some View {
        HStack(alignment: .center, spacing: 6) {
            bar
            if let p = row.period {
                Text(p).font(.system(size: 15, weight: .bold).monospacedDigit()).foregroundStyle(muted)
                    .lineLimit(1).minimumScaleFactor(0.7).frame(width: 28, alignment: .leading)
            }
            VStack(alignment: .trailing, spacing: 0) {
                Text(row.start)
                Text(row.end)
            }
            .font(.system(size: 12).monospacedDigit()).foregroundStyle(row.current ? tokens.accent : muted)
            VStack(alignment: .leading, spacing: 1) {
                HStack(spacing: 5) {
                    Text(row.title).font(.system(size: 15, weight: .bold)).strikethrough(row.strike)
                        .foregroundStyle(row.strike ? tokens.cancel : ink).lineLimit(1)
                    if !row.pill.isEmpty {
                        Text(row.pill).font(.system(size: 10, weight: .bold)).foregroundStyle(tokens.onStatus)
                            .padding(.horizontal, 6).padding(.vertical, 1)
                            .background(row.strike ? tokens.cancel : tinted(row.pillAccent), in: Capsule())
                            .lineLimit(1).fixedSize()
                    }
                }
                if !row.detail.isEmpty {
                    Text(row.detail).font(.system(size: 12)).foregroundStyle(tinted(row.detailAccent)).lineLimit(1)
                }
            }
            Spacer(minLength: 2)
            Text(row.right).font(.system(size: 14)).foregroundStyle(tinted(row.rightAccent)).lineLimit(1)
        }
        .fixedSize(horizontal: false, vertical: true)
    }

    /** Abschnittsüberschrift der Liste (Sammel): fett in `accent`, mit Luft darüber. */
    private var section: some View {
        Text(row.title).font(.system(size: 13, weight: .bold)).foregroundStyle(tokens.accent).lineLimit(1)
            .padding(.top, 6).frame(maxWidth: .infinity, alignment: .leading)
    }

    /** „+ N weitere“ und Hinweise unter einer Überschrift: in `muted`, Fehler in `cancel`. */
    private var note: some View {
        Text(row.title).font(.system(size: 12)).foregroundStyle(row.titleAccent == .red ? tokens.cancel : tokens.muted)
            .fixedSize(horizontal: false, vertical: true).padding(.leading, 10).frame(maxWidth: .infinity, alignment: .leading)
    }

    private var item: some View {
        HStack(alignment: .top, spacing: 6) {
            bar
            if !row.left.isEmpty {
                Text(row.left).font(.system(size: 12, weight: .semibold)).foregroundStyle(tinted(row.leftAccent))
                    .lineLimit(1).minimumScaleFactor(0.8).frame(width: 66, alignment: .leading).padding(.top, 1)
            }
            VStack(alignment: .leading, spacing: 1) {
                HStack(spacing: 5) {
                    if !row.icon.isEmpty {
                        Text(row.icon).font(.system(size: 14, weight: .bold)).foregroundStyle(tinted(row.iconAccent))
                    }
                    Text(row.title).font(.system(size: 14, weight: .bold)).foregroundStyle(ink).lineLimit(2)
                        .fixedSize(horizontal: false, vertical: true)
                    Spacer(minLength: 2)
                    if !row.right.isEmpty {
                        Text(row.right).font(.system(size: 12)).foregroundStyle(tinted(row.rightAccent)).lineLimit(1)
                    }
                }
                if !row.detail.isEmpty {
                    Text(row.detail).font(.system(size: 12)).foregroundStyle(muted).lineLimit(2)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
        }
        .fixedSize(horizontal: false, vertical: true)
    }
}

/** Messen für die feste Höhe: wie viele ganze Einträge passen (Rechnung in `Truncation`, ohne AppKit testbar). */
enum WidgetFit {
    /** Höhe einer Zeile bei der Breite des Widgets. */
    static func rowHeight(_ row: Row, width: CGFloat) -> CGFloat {
        let inner = width - 2 * WidgetView.padding
        return NSHostingView(rootView: WidgetRow(row: row, tokens: .light).frame(width: inner)).fittingSize.height
    }

    static func height(of view: WidgetView) -> CGFloat { NSHostingView(rootView: view).fittingSize.height }

    /**
     * Anzahl der Einträge, die in `limit` Punkte passen, oder nil, wenn alle passen. Erst gerechnet aus den
     * Höhen der einzelnen Zeilen, dann am echten Bild gegengeprüft.
     */
    static func rowsThatFit(_ screen: Screen, kind: WidgetKind, width: CGFloat, limit: CGFloat) -> Int? {
        let n = screen.rows.count
        if n == 0 { return nil }
        func view(_ shown: Int?) -> WidgetView { WidgetView(screen: screen, kind: kind, width: width, shownRows: shown) }
        // ohne Einträge, aber mit der Zeile „… und N weitere“ gemessen
        let fixed = height(of: view(0)) - WidgetView.spacing - Truncation.noteHeight
        var kept = Truncation.entriesThatFit(heights: screen.rows.map { rowHeight($0, width: width) }, fixed: fixed,
                                             spacing: WidgetView.spacing, limit: limit)
        while kept > 0 && height(of: view(kept >= n ? nil : kept)) > limit { kept -= 1 }
        return kept >= n ? nil : kept
    }
}
#endif
