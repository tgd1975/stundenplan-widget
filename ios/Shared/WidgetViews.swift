import AppIntents
import SwiftUI
import UIKit
import WidgetKit

/*
 * Darstellung eines core-Screens als SwiftUI-View – im Widget und in der Vorschau der App.
 * Alle Farben und Maße aus den Tokens im Datenkern (docs/gestaltung/tokens.json): Hintergrund, Akzent und laufende
 * Stunde aus dem Design, Text in ink, muted und faded, Status in cancel, change und exam – wie auf Android und am Mac.
 */

enum Links {
    static let settings = URL(string: "stundenplan://settings")!

    static func open(_ accountId: String) -> URL {
        accountId.isEmpty ? settings : URL(string: "stundenplan://open?account=\(Untis.formEncode(accountId))")!
    }
}

/** Was eine Widget-Größe an Zeilen fasst (Widgets können nicht scrollen). */
func maxRows(_ family: WidgetFamily, _ s: Screen, _ kind: WidgetKind) -> Int {
    Present.rowLimit(compact: family == .systemMedium || family == .systemSmall, kidRow: !s.kidName.isEmpty,
                     tabs: kind == .combined && !s.tabs.isEmpty,
                     errorLines: Present.footerErrors([], s.error).count,
                     oneLineLessons: Present.hasOneLineLessons(s.rows))
}

struct ScreenView: View {
    let screen: Screen
    let kind: WidgetKind
    let stateKey: String
    let family: WidgetFamily
    var interactive = true

    @Environment(\.colorScheme) private var scheme

    private var tokens: TokenColors { TokenColors.of(screen.theme, dark: scheme == .dark) }
    private var accent: Color { tokens.accent }
    private var compact: Bool { family == .systemMedium || family == .systemSmall }

    /**
     * Wie viele Zeilen passen, bestimmt die verfügbare Höhe: `ViewThatFits` nimmt die erste Fassung mit den meisten
     * Zeilen (höchstens `maxRows`), die samt „Stand“ in die Höhe passt; was fehlt, steht als „+ n weitere“. So bleibt
     * „Stand“ auch bei größerer Systemschrift oder kleinerer Fläche sichtbar (TD-78). Die Fassungen stehen einzeln da,
     * weil `ViewThatFits` kein `ForEach` auflöst: höchstens 14 Zeilen (so viele kompakte Stundenzeilen fasst ein großes
     * Widget, `Present.largeOneLine`; sonst höchstens neun, `maxRows`).
     */
    var body: some View {
        let limit = maxRows(family, screen, kind)
        ViewThatFits(in: .vertical) {
            content(limit)
            content(limit - 1)
            content(limit - 2)
            content(limit - 3)
            content(limit - 4)
            content(limit - 5)
            content(limit - 6)
            content(limit - 7)
            content(limit - 8)
            content(limit - 9)
            content(limit - 10)
            content(limit - 11)
            content(limit - 12)
            content(limit - 13)
        }
        // Links färben ihren Inhalt sonst in der Systemfarbe (blau)
        .tint(tokens.ink)
        .foregroundStyle(tokens.ink)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }

    /** Eine Fassung mit höchstens `limit` Zeilen (mindestens eine); ohne eigene Höhe, damit `ViewThatFits` messen kann. */
    private func content(_ limit: Int) -> some View {
        let (shown, more, dropped) = Present.fit(screen.rows, max(1, limit), focus: screen.focus)
        return VStack(alignment: .leading, spacing: compact ? 3 : 4) {
            header
            if !compact && !screen.kidName.isEmpty { kidRow }
            if kind == .combined && !screen.tabs.isEmpty { tabs }
            Rectangle().fill(tokens.line).frame(height: 1)
            if screen.rows.isEmpty {
                empty
            } else {
                ForEach(Array(shown.enumerated()), id: \.offset) { _, row in
                    Link(destination: Links.open(row.accountId)) { RowView(row: row, tokens: tokens, compact: compact) }
                }
                if !compact && more > 0 {
                    Text(Texte.weitereN(more)).font(.caption).foregroundStyle(tokens.muted)
                }
            }
            Spacer(minLength: 0)
            footer(more: compact ? more : 0, errors: Present.footerErrors(dropped, screen.error))
        }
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
                        .foregroundStyle(screen.theme.isVivid ? accent : tokens.ink)
                        .layoutPriority(2)
                    Text(screen.date).font(.caption).foregroundStyle(tokens.muted).lineLimit(1).fixedSize()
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
                Image(systemName: "arrow.clockwise").font(.caption.weight(.semibold)).foregroundStyle(tokens.muted)
                    .accessibilityLabel(Texte.a11yAktualisieren)
            }
        }
    }

    private var kidRow: some View { kidControls(short: false) }

    /**
     * ◀ Name 1/2 ▶. Groß über die volle Breite: Pfeile in `accent` an den Rändern, Name und „1/2“ mittig. Kompakt
     * (Kindwahl im Kopf kleiner Widgets, Plattformgrenze): dicht beieinander mit Vornamen.
     */
    private func kidControls(short: Bool) -> some View {
        let name = short && screen.canSwitch ? Rules.firstName(screen.kidName) : screen.kidName
        return HStack(spacing: short ? 2 : 6) {
            if screen.canSwitch {
                tap(SwitchKidIntent(key: stateKey, delta: -1)) {
                    Image(systemName: "chevron.left").font(.caption.weight(.bold)).foregroundStyle(accent)
                        .frame(width: 22, height: 18).contentShape(Rectangle()).accessibilityLabel(Texte.a11yVorherigesKind)
                }
            }
            if !short { Spacer(minLength: 0) }
            tap(SwitchKidIntent(key: stateKey, delta: 1)) {
                HStack(spacing: 4) {
                    Text(name).font(.caption.weight(.semibold)).lineLimit(1)
                    if !screen.kidPos.isEmpty { Text(screen.kidPos).font(.caption2).foregroundStyle(tokens.muted) }
                }
            }
            .disabled(!screen.canSwitch)
            if !short { Spacer(minLength: 0) }
            if screen.canSwitch {
                tap(SwitchKidIntent(key: stateKey, delta: 1)) {
                    Image(systemName: "chevron.right").font(.caption.weight(.bold)).foregroundStyle(accent)
                        .frame(width: 22, height: 18).contentShape(Rectangle()).accessibilityLabel(Texte.a11yNaechstesKind)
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
                        .foregroundStyle(selected ? accent : tokens.muted)
                        .padding(.horizontal, shown.count > 4 ? 4 : 6).padding(.vertical, 2)
                        .background(selected ? accent.opacity(0.14) : .clear, in: RoundedRectangle(cornerRadius: CGFloat(Shapes.rowRadius)))
                        .lineLimit(1).minimumScaleFactor(0.75)
                }
            }
            Spacer(minLength: 0)
        }
    }

    @ViewBuilder
    private var empty: some View {
        let text = Text(screen.empty).font(.caption).foregroundStyle(tokens.muted)
            .multilineTextAlignment(.leading)
        switch screen.action {
        case .refresh: tap(RefreshIntent()) { text }
        case .setup, .configure: Link(destination: Links.settings) { text }
        }
    }

    /** Fehlerzeilen (erst die weggefallener Abschnitte, dann die der Zugänge) – jede bleibt sichtbar, die Höhe regelt `ViewThatFits`. */
    private func footer(more: Int, errors: [String]) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            ForEach(Array(errors.enumerated()), id: \.offset) { _, line in
                Link(destination: Links.settings) {
                    Text(line).font(.caption2).foregroundStyle(tokens.cancel).lineLimit(compact ? 1 : 2)
                        .multilineTextAlignment(.leading)
                }
            }
            HStack(alignment: .bottom, spacing: 6) {
                if more > 0 {
                    Text(Texte.weitereN(more)).font(.caption).foregroundStyle(tokens.muted).lineLimit(1).fixedSize()
                }
                Spacer(minLength: 0)
                Text(screen.status).font(.caption2).foregroundStyle(tokens.muted).lineLimit(1)
            }
        }
    }
}

struct RowView: View {
    let row: Row
    let tokens: TokenColors
    let compact: Bool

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
        if row.current { return tokens.accent }
        return tokens.color(row.bar) ?? .clear
    }

    private var bar: some View {
        RoundedRectangle(cornerRadius: CGFloat(Shapes.barRadius)).fill(barColor).frame(width: CGFloat(Shapes.barWidth))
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
        // `Link` und `Button` richten mehrzeiligen Text mittig aus (TD-80); die Zeilen stehen linksbündig wie auf Android und Linux
        .multilineTextAlignment(.leading)
        .padding(.vertical, 1)
        .background(row.current ? tokens.now : .clear, in: RoundedRectangle(cornerRadius: CGFloat(Shapes.rowRadius)))
    }

    private var lesson: some View {
        HStack(alignment: .center, spacing: 6) {
            bar
            if let p = row.period {
                Text(p).font(.caption.weight(.bold).monospacedDigit()).foregroundStyle(muted)
                    .frame(width: 26, alignment: .trailing).lineLimit(1).minimumScaleFactor(0.7)
            }
            VStack(alignment: .trailing, spacing: 0) {
                Text(row.start).lineLimit(1).fixedSize()   // kompakte Sicht: „08:00–08:45“ in einer Zeile
                if !compact && !row.end.isEmpty { Text(row.end) }
            }
            .font(.system(size: 10).monospacedDigit()).foregroundStyle(row.current ? tokens.accent : muted)
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 4) {
                    Text(row.title).font(.caption.weight(.semibold)).strikethrough(row.strike)
                        .foregroundStyle(tokens.color(row.titleAccent) ?? ink).lineLimit(1)
                    if !row.pill.isEmpty {
                        Text(row.pill).font(.system(size: CGFloat(Shapes.pillFontSize), weight: .bold)).foregroundStyle(tokens.onStatus)
                            .padding(.horizontal, 6).padding(.vertical, 1)
                            .background(tinted(row.pillAccent), in: Capsule())
                            .lineLimit(1).fixedSize()
                    }
                }
                if !compact && !row.detail.isEmpty { lessonDetail }
            }
            if compact && !row.detail.isEmpty { lessonDetail.layoutPriority(-1) }
            Spacer(minLength: 2)
            Text(row.right).font(.caption2.weight(.medium)).foregroundStyle(tinted(row.rightAccent)).lineLimit(1)
        }
        .fixedSize(horizontal: false, vertical: true)
    }

    /** Abschnittsüberschrift der Liste (Sammel): `abschnitt` (13, Bold; `footnote` ist 13) in `accent`, mit etwas Luft darüber. */
    private var section: some View {
        Text(row.title).font(.footnote.weight(.bold)).foregroundStyle(tokens.accent).lineLimit(1).minimumScaleFactor(0.8)
            .padding(.top, 3)
    }

    /** „+ N weitere“ und Hinweise unter einer Überschrift: `klein` in `muted`, Fehler in `cancel`. */
    private var note: some View {
        Text(row.title).font(.caption).foregroundStyle(row.titleAccent == .red ? tokens.cancel : tokens.muted)
            .lineLimit(2).padding(.leading, 9)
    }

    private var lessonDetail: some View {
        Text(row.detail).font(.caption2).foregroundStyle(tinted(row.detailAccent)).lineLimit(1)
    }

    /** Schriftgröße des Symbols vor dem Titel: `caption` (12, wächst mit der Systemschrift), je Symbol mit dem Faktor aus `Zeilensymbol`, damit alle gleich groß wirken (TD-80). */
    @ScaledMetric(relativeTo: .caption) private var iconBase: CGFloat = 12
    /** Breite der festen Box des Symbols samt Abstand zum Titel: die Unterzeile beginnt darunter unter dem Titel, nicht unter dem Symbol. */
    private var iconColumn: CGFloat { iconBase * 1.3 + 4 }

    private var item: some View {
        HStack(alignment: .top, spacing: 6) {
            bar
            if !row.left.isEmpty {
                Text(row.left).font(.caption2.weight(.semibold)).foregroundStyle(tinted(row.leftAccent))
                    .frame(width: 58, alignment: .leading).lineLimit(1).minimumScaleFactor(0.8)
            }
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 4) {
                    if !row.icon.isEmpty {
                        // Textdarstellung (U+FE0E, kein Emoji); ✉ fällt in eine andere Schrift als ★ und wirkt kleiner (TD-80)
                        Text(row.icon + "\u{FE0E}")
                            .font(.system(size: iconBase * CGFloat(Zeilensymbol.faktor(row.icon, mac: false)), weight: .semibold))
                            .foregroundStyle(tinted(row.iconAccent)).fixedSize()
                            .frame(width: iconBase * 1.3, height: iconBase * 1.4)   // feste Box wie auf Android (20 dp): Titel fluchten, Zeilenhöhe bleibt
                            .offset(y: -iconBase * CGFloat(Zeilensymbol.anhebung(row.icon)))
                    }
                    Text(row.title).font(.caption.weight(.semibold)).foregroundStyle(ink).lineLimit(1)
                    Spacer(minLength: 2)
                    if !row.right.isEmpty {
                        Text(row.right).font(.caption2.weight(.medium)).foregroundStyle(tinted(row.rightAccent)).lineLimit(1)
                    }
                }
                if !compact && !row.detail.isEmpty {
                    Text(row.detail).font(.caption2).foregroundStyle(muted).lineLimit(2)
                        .padding(.leading, row.icon.isEmpty ? 0 : iconColumn)   // unter dem Titel, nicht unter dem Symbol
                }
            }
        }
        .fixedSize(horizontal: false, vertical: true)
    }
}
