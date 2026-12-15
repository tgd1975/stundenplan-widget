#if canImport(AppKit)
import AppKit
import SwiftUI

/*
 * Darstellung eines core-Screens (Aufbau wie ios/Shared/WidgetViews.swift, große Fassung; Farben aus den Tokens
 * im Datenkern (`TokenColors`), Schriftgrößen und Maße nach docs/gestaltung/README.md). Alle Zeilen sind
 * sichtbar, die Höhe ergibt sich aus dem Inhalt. In „Jahreszeiten & Feste“ kommen Hintergrund, Akzent und die
 * laufende Stunde aus dem Design.
 *
 * Die View reagiert selbst auf nichts: Sie meldet, wo die anklickbaren Stellen liegen, und das
 * Fenster wertet die Maus aus (wie unter Windows: Klick, Ziehen, Doppelklick).
 */

enum HitTarget: Hashable {
    case previousKid, nextKid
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
    /** Bei fester Höhe: nur die ersten Einträge, dazu „+ N weitere“. nil = alle. */
    var shownRows: Int? = nil
    var onHitAreas: ([HitArea]) -> Void = { _ in }

    static let corner: CGFloat = 22
    static let padding: CGFloat = 12
    static let spacing: CGFloat = 4

    /** Bei fester Höhe die ersten Zeilen (ohne Überschrift allein am Ende) und wie viele Einträge fehlen. */
    private var fitted: (shown: [Row], hidden: Int, errors: [String]) { shownRows.map { Present.fit(screen.rows, $0, focus: screen.focus) } ?? (screen.rows, 0, []) }
    private var rows: [Row] { fitted.shown }
    /** Fehlerzeilen: erst die weggefallener Abschnitte, dann die der Zugänge – keine geht verloren. */
    private var errorText: String { Present.footerErrors(fitted.errors, screen.error).joined(separator: "\n") }

    @Environment(\.colorScheme) private var scheme

    private var tokens: TokenColors { TokenColors.of(screen.theme, dark: scheme == .dark) }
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
            if screen.rows.isEmpty {
                Text(screen.empty).font(.system(size: 14))
                    .foregroundStyle(tokens.muted)
                    .multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: .infinity)
                    .hit(.empty)
            } else {
                ForEach(Array(rows.enumerated()), id: \.offset) { _, row in
                    WidgetRow(row: row, tokens: tokens)
                }
                if rows.count < screen.rows.count && fitted.hidden > 0 {
                    Text(Truncation.note(fitted.hidden)).font(.system(size: 12)).foregroundStyle(tokens.muted)
                        .frame(height: Truncation.noteHeight, alignment: .leading)
                }
            }
            if !errorText.isEmpty {
                Text(errorText).font(.system(size: 12)).foregroundStyle(tokens.cancel)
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
            // Reicht der Platz nicht, bleibt das Datum ganz: Der Titel wird erst kleiner, dann mit „…“ gekürzt
            Text(screen.title).font(.system(size: 18, weight: .bold)).lineLimit(1)
                .minimumScaleFactor(0.75)
                .foregroundStyle(screen.theme.isVivid ? accent : tokens.ink)
                .layoutPriority(1)
            Text(screen.date).font(.system(size: 13)).foregroundStyle(tokens.muted).lineLimit(1).fixedSize()
            Spacer(minLength: 4)
            if let image = Decor.image(screen.theme.ornament) {
                Image(nsImage: image).resizable().interpolation(.high).scaledToFit().frame(width: 32, height: 32)
                    .accessibilityHidden(true)
            }
        }
    }

    /** ◀ Name 1/2 ▶ über die volle Breite: Pfeile in `accent` an den Rändern, Name und „1/2“ mittig. */
    private var kidRow: some View {
        HStack(spacing: 4) {
            if screen.canSwitch { arrow("chevron.left", Texte.a11yVorherigesKind, .previousKid) }
            Spacer(minLength: 0)
            HStack(spacing: 5) {
                Text(screen.kidName).font(.system(size: 14, weight: .bold)).lineLimit(1)
                if !screen.kidPos.isEmpty { Text(screen.kidPos).font(.system(size: 12)).foregroundStyle(tokens.muted) }
            }
            .modifier(NameHit(active: screen.canSwitch))
            Spacer(minLength: 0)
            if screen.canSwitch { arrow("chevron.right", Texte.a11yNaechstesKind, .nextKid) }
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
}

/**
 * Ein Widget in seiner Größe (`scale`, 70 bis 130 %): Der Inhalt wird in Standardmaßen gesetzt – Umbruch, Kürzen und „+ N weitere“
 * bleiben gleich – und dann als Ganzes auf die Fenstergröße gebracht (Schrift, Zeilenhöhe, Abstände, Rundung und Breite wachsen
 * gemeinsam). Die Fenstergröße ist einmal gerundet (`Groesse.windowSize`); bei 100 % ist alles wie ohne diese Hülle.
 */
struct ScaledWidget: View {
    let content: WidgetView
    let scale: Int
    /** Höhe des Inhalts in Standardmaßen. */
    let baseHeight: CGFloat
    let fixedHeight: Bool

    /** Misst die Höhe des Inhalts selbst (feste Höhe: die Vorgabe des Widgets). */
    init(content: WidgetView, scale: Int) {
        self.init(content: content, scale: scale, baseHeight: content.height ?? WidgetFit.height(of: content), fixedHeight: content.height != nil)
    }

    init(content: WidgetView, scale: Int, baseHeight: CGFloat, fixedHeight: Bool) {
        self.content = content
        self.scale = scale
        self.baseHeight = baseHeight
        self.fixedHeight = fixedHeight
    }

    var sizes: (size: CGSize, x: CGFloat, y: CGFloat) {
        Groesse.windowSize(width: Int(content.width.rounded()), baseHeight: baseHeight, fixedHeight: fixedHeight, scale: scale)
    }

    var body: some View {
        let sizes = self.sizes
        content
            .scaleEffect(x: sizes.x, y: sizes.y, anchor: .topLeading)
            .frame(width: sizes.size.width, height: sizes.size.height, alignment: .topLeading)
    }
}

struct WidgetRow: View {
    let row: Row
    let tokens: TokenColors

    /**
     * Vergangenes, Erledigtes und der Rest einer entfallenen Stunde in `faded` (RFE-3). Ein Status behält seine Farbe:
     * Balken, Pill und Raumänderung bleiben rot, orange, violett oder blau; nur Zeichen ohne Status werden `faded`.
     */
    private var dimmed: Bool { row.faded }
    private var ink: Color { dimmed ? tokens.faded : tokens.ink }
    private var muted: Color { dimmed ? tokens.faded : tokens.muted }

    private func tinted(_ accent: Accent) -> Color { tokens.color(accent) ?? muted }

    private var barColor: Color {
        if row.strike { return tokens.cancel }
        if row.barUsesAccent { return tokens.accent }   // ein Status (Änderung, Prüfung) vor „läuft“
        return tokens.color(row.bar) ?? .clear
    }

    private var bar: some View {
        RoundedRectangle(cornerRadius: CGFloat(Shapes.barRadius)).fill(barColor).frame(width: CGFloat(Shapes.barWidth))
    }

    var body: some View {
        Group {
            switch row.type {
            case .lesson: lesson
            case .next: next
            case .heading: heading
            case .item: item
            case .section: section
            case .more, .note: note
            }
        }
        .padding(.vertical, 2)
        .background(row.current ? tokens.now : .clear, in: RoundedRectangle(cornerRadius: CGFloat(Shapes.rowRadius)))
    }

    private var lesson: some View {
        HStack(alignment: .center, spacing: 6) {
            bar
            if let p = row.period {
                Text(p).font(.system(size: 15, weight: .bold).monospacedDigit()).foregroundStyle(muted)
                    .lineLimit(1).minimumScaleFactor(0.7).frame(width: 28, alignment: .leading)
            }
            VStack(alignment: .trailing, spacing: 0) {
                Text(row.start).lineLimit(1).fixedSize()   // kompakte Sicht: „08:00–08:45“ in einer Zeile
                if !row.end.isEmpty { Text(row.end) }
            }
            .font(.system(size: 12).monospacedDigit()).foregroundStyle(row.current ? tokens.accent : muted)
            VStack(alignment: .leading, spacing: 1) {
                HStack(spacing: 5) {
                    Text(row.title).font(.system(size: 15, weight: .bold)).strikethrough(row.strike)
                        .foregroundStyle(tokens.color(row.titleAccent) ?? ink).lineLimit(1)
                    if !row.pill.isEmpty {
                        Text(row.pill).font(.system(size: CGFloat(Shapes.pillFontSize), weight: .bold)).foregroundStyle(tokens.onStatus)
                            .padding(.horizontal, 6).padding(.vertical, 1)
                            .background(tinted(row.pillAccent), in: Capsule())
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

    /**
     * „Nächste Stunde“ (Aufbau wie auf dem iPhone): links das Wort (Jetzt, Pause, Dann, Danach), daneben das Fach – bei Entfall
     * durchgestrichen und rot – mit Lehrkraft und Raum, darunter Zeit und Änderung. ⇄ und ✗ stehen immer mit dem Wort (`Row.change`,
     * rechts „✗ Entfall“).
     */
    private var next: some View {
        HStack(alignment: .top, spacing: 6) {
            bar
            Text(row.left).font(.system(size: 12)).foregroundStyle(muted).frame(width: 46, alignment: .leading)
                .lineLimit(1).minimumScaleFactor(0.8).padding(.top, 2)
            VStack(alignment: .leading, spacing: 1) {
                HStack(spacing: 5) {
                    Text(row.title).font(.system(size: 15, weight: .bold)).strikethrough(row.strike)
                        .foregroundStyle(tokens.color(row.titleAccent) ?? ink).lineLimit(1)
                    if !row.detail.isEmpty { Text(row.detail).font(.system(size: 12)).foregroundStyle(muted).lineLimit(1) }
                    Spacer(minLength: 2)
                    if !row.right.isEmpty {
                        Text(row.right).font(.system(size: 14)).foregroundStyle(tinted(row.rightAccent)).lineLimit(1).fixedSize()
                    }
                }
                if !row.when.isEmpty || !row.change.isEmpty { timing }
            }
        }
        .fixedSize(horizontal: false, vertical: true)
    }

    /** Zeit („2. Stunde, bis 09:35“, „morgen 07:50“) und Änderung (orange) in einer Zeile. */
    private var timing: some View {
        let when = Text(row.when).foregroundColor(muted)
        let change = Text((row.when.isEmpty ? "" : " · ") + row.change).foregroundColor(tokens.change)
        return (row.change.isEmpty ? when : row.when.isEmpty ? change : when + change).font(.system(size: 12)).lineLimit(2)
    }

    /** Überschrift von „Nächste Stunde“ („Schluss für heute“, „Keine Stunden bis Mo 14.12.“): fett in `ink`. */
    private var heading: some View {
        Text(row.title).font(.system(size: 14, weight: .bold)).foregroundStyle(tokens.ink)
            .fixedSize(horizontal: false, vertical: true).padding(.top, 2).frame(maxWidth: .infinity, alignment: .leading)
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
                        // Textdarstellung (U+FE0E, kein Emoji) in fester Box, Größe je Symbol: alle gleich groß, Titel fluchten (TD-80)
                        Text(row.icon + "\u{FE0E}")
                            .font(.system(size: 14 * CGFloat(Zeilensymbol.faktor(row.icon, mac: true)), weight: .bold))
                            .foregroundStyle(tinted(row.iconAccent)).fixedSize()
                            .frame(width: 20, height: 17)
                            .offset(y: -14 * CGFloat(Zeilensymbol.anhebung(row.icon)))
                    }
                    Text(row.title).font(.system(size: 14, weight: .bold)).foregroundStyle(ink).lineLimit(1)
                    Spacer(minLength: 2)
                    if !row.right.isEmpty {
                        Text(row.right).font(.system(size: 12)).foregroundStyle(tinted(row.rightAccent)).lineLimit(1)
                    }
                }
                if !row.detail.isEmpty {
                    Text(row.detail).font(.system(size: 12)).foregroundStyle(muted).lineLimit(2)
                        .fixedSize(horizontal: false, vertical: true)
                        .padding(.leading, row.icon.isEmpty ? 0 : 25)   // unter dem Titel (Box 20 + Abstand 5), nicht unter dem Symbol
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
        return NSHostingView(rootView: WidgetRow(row: row, tokens: TokenColors.light).frame(width: inner)).fittingSize.height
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
        // ohne Einträge, aber mit der Zeile „+ N weitere“ gemessen
        let fixed = height(of: view(0)) - WidgetView.spacing - Truncation.noteHeight
        var kept = Truncation.entriesThatFit(heights: screen.rows.map { rowHeight($0, width: width) }, fixed: fixed,
                                             spacing: WidgetView.spacing, limit: limit)
        while kept > 0 && height(of: view(kept >= n ? nil : kept)) > limit { kept -= 1 }
        return kept >= n ? nil : kept
    }
}
#endif
