#if canImport(AppKit)
import AppKit
import SwiftUI

/*
 * Darstellung eines core-Screens (Vorlage: ios/Shared/WidgetViews.swift, große Fassung). Alle Zeilen
 * sind sichtbar, die Höhe ergibt sich aus dem Inhalt. Hintergrund und Akzent aus dem Design,
 * Textfarben vom System.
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

extension Accent {
    var color: Color? { self == .none ? nil : Color(rgb: rgb) }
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

private func secondaryUnless(_ accent: Accent) -> AnyShapeStyle {
    accent.color.map { AnyShapeStyle($0) } ?? AnyShapeStyle(HierarchicalShapeStyle.secondary)
}

struct WidgetView: View {
    let screen: Screen
    let kind: WidgetKind
    let width: CGFloat
    var onHitAreas: ([HitArea]) -> Void = { _ in }

    static let corner: CGFloat = 12

    @Environment(\.colorScheme) private var scheme

    private var palette: Palette { screen.theme.palette(dark: scheme == .dark) }
    private var accent: Color { Color(rgb: palette.accentRGB) }

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            VStack(alignment: .leading, spacing: 2) {
                header
                if !screen.kidName.isEmpty { kidRow }
                if !screen.theme.greeting.isEmpty {
                    Text(screen.theme.greeting).font(.system(size: 12, weight: .semibold)).foregroundStyle(accent)
                        .lineLimit(2).fixedSize(horizontal: false, vertical: true)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .hit(.header)
            Rectangle().fill(accent.opacity(screen.theme.isStandard ? 0.35 : 0.7)).frame(height: 1).padding(.vertical, 2)
            if kind == .combined { tabs }
            if screen.rows.isEmpty {
                Text(screen.empty).font(.system(size: 12))
                    .foregroundStyle(screen.emptyIsError ? AnyShapeStyle(Accent.red.color!) : AnyShapeStyle(HierarchicalShapeStyle.secondary))
                    .fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .hit(.empty)
            } else {
                ForEach(Array(screen.rows.enumerated()), id: \.offset) { _, row in
                    WidgetRow(row: row, accent: accent)
                }
            }
            if !screen.error.isEmpty {
                Text(screen.error).font(.system(size: 11)).foregroundStyle(Accent.red.color!)
                    .fixedSize(horizontal: false, vertical: true)
                    .hit(.error)
            }
            if !screen.status.isEmpty {
                Text(screen.status).font(.system(size: 10)).foregroundStyle(.secondary)
                    .frame(maxWidth: .infinity, alignment: .trailing)
            }
        }
        .padding(.horizontal, 12).padding(.top, 10).padding(.bottom, 8)
        .frame(width: width, alignment: .topLeading)
        .fixedSize(horizontal: false, vertical: true)
        .background(Color(rgb: palette.bgRGB), in: RoundedRectangle(cornerRadius: Self.corner, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: Self.corner, style: .continuous).strokeBorder(Color.primary.opacity(0.12)))
        .coordinateSpace(name: hitSpace)
        .onPreferenceChange(HitKey.self) { onHitAreas($0) }
    }

    private var header: some View {
        HStack(alignment: .center, spacing: 6) {
            Text(screen.title).font(.system(size: 16, weight: .semibold)).lineLimit(1).layoutPriority(1)
            Spacer(minLength: 4)
            Text(screen.date).font(.system(size: 12)).foregroundStyle(.secondary).lineLimit(1)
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
                Text(screen.kidName).font(.system(size: 12, weight: .semibold)).foregroundStyle(accent).lineLimit(1)
                if !screen.kidPos.isEmpty { Text(screen.kidPos).font(.system(size: 11)).foregroundStyle(.secondary) }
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

    private var tabs: some View {
        HStack(spacing: 4) {
            ForEach(Present.tabs.indices, id: \.self) { i in
                let section = Present.tabs[i].0
                let selected = section == screen.section
                Text(Present.tabs[i].1)
                    .font(.system(size: 11, weight: selected ? .bold : .regular))
                    .foregroundStyle(selected ? AnyShapeStyle(accent) : AnyShapeStyle(HierarchicalShapeStyle.secondary))
                    .lineLimit(1)
                    .padding(.horizontal, 7).padding(.vertical, 3)
                    .background(selected ? accent.opacity(0.15) : .clear, in: Capsule())
                    .hit(.tab(section))
            }
            Spacer(minLength: 0)
        }
    }
}

struct WidgetRow: View {
    let row: Row
    let accent: Color

    private var bar: some View {
        RoundedRectangle(cornerRadius: 1.5).fill(row.bar.color ?? .clear).frame(width: 3)
    }

    var body: some View {
        Group {
            if row.type == .lesson { lesson } else { item }
        }
        .opacity(row.faded ? 0.5 : 1)
        .padding(.vertical, 2)
        .background(row.current ? accent.opacity(0.14) : .clear, in: RoundedRectangle(cornerRadius: 5))
    }

    private var lesson: some View {
        HStack(alignment: .center, spacing: 6) {
            bar
            if let p = row.period {
                Text(p).font(.system(size: 12, weight: .bold).monospacedDigit()).foregroundStyle(.secondary)
                    .lineLimit(1).minimumScaleFactor(0.7).frame(width: 24, alignment: .leading)
            }
            VStack(alignment: .trailing, spacing: 0) {
                Text(row.start)
                Text(row.end)
            }
            .font(.system(size: 10.5).monospacedDigit()).foregroundStyle(.secondary)
            VStack(alignment: .leading, spacing: 1) {
                HStack(spacing: 5) {
                    Text(row.title).font(.system(size: 13, weight: .semibold)).strikethrough(row.strike).lineLimit(1)
                    if !row.pill.isEmpty {
                        Text(row.pill).font(.system(size: 9.5, weight: .semibold)).foregroundStyle(.white)
                            .padding(.horizontal, 5).padding(.vertical, 1)
                            .background(row.pillAccent.color ?? .gray, in: Capsule())
                            .lineLimit(1).fixedSize()
                    }
                }
                if !row.detail.isEmpty {
                    Text(row.detail).font(.system(size: 11)).foregroundStyle(secondaryUnless(row.detailAccent)).lineLimit(1)
                }
            }
            Spacer(minLength: 2)
            Text(row.right).font(.system(size: 11, weight: .medium)).foregroundStyle(secondaryUnless(row.rightAccent)).lineLimit(1)
        }
        .fixedSize(horizontal: false, vertical: true)
    }

    private var item: some View {
        HStack(alignment: .top, spacing: 6) {
            bar
            if !row.left.isEmpty {
                Text(row.left).font(.system(size: 11, weight: .semibold)).foregroundStyle(secondaryUnless(row.leftAccent))
                    .lineLimit(1).minimumScaleFactor(0.8).frame(width: 62, alignment: .leading).padding(.top, 1)
            }
            VStack(alignment: .leading, spacing: 1) {
                HStack(spacing: 5) {
                    Text(row.title).font(.system(size: 13, weight: .semibold)).lineLimit(1)
                    Spacer(minLength: 2)
                    if !row.right.isEmpty {
                        Text(row.right).font(.system(size: 11, weight: .medium)).foregroundStyle(secondaryUnless(row.rightAccent))
                            .lineLimit(1)
                    }
                }
                if !row.detail.isEmpty {
                    Text(row.detail).font(.system(size: 11)).foregroundStyle(.secondary).lineLimit(2)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
        }
        .fixedSize(horizontal: false, vertical: true)
    }
}
#endif
