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
func maxRows(_ family: WidgetFamily, _ s: Screen) -> Int {
    Present.rowLimit(compact: family == .systemMedium || family == .systemSmall, kidRow: !s.kidName.isEmpty,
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
    /** Klein (auch in StandBy): nur „Nächste Stunde“, mit dem Kopf ohne Datum, der Kindwahl in einer eigenen Zeile und ohne Links (ein Tippen öffnet die App). */
    private var small: Bool { family == .systemSmall }

    /**
     * Wie viele Zeilen passen, bestimmt die verfügbare Höhe: `ViewThatFits` nimmt die erste Fassung mit den meisten
     * Zeilen (höchstens `maxRows`), die samt „Stand“ in die Höhe passt; was fehlt, steht als „+ n weitere“. So bleibt
     * „Stand“ auch bei größerer Systemschrift oder kleinerer Fläche sichtbar (TD-78). Die Fassungen stehen einzeln da,
     * weil `ViewThatFits` kein `ForEach` auflöst: höchstens 14 Zeilen (so viele kompakte Stundenzeilen fasst ein großes
     * Widget, `Present.largeOneLine`; sonst höchstens neun, `maxRows`).
     */
    var body: some View {
        let limit = maxRows(family, screen)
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
        let shown: [Row]
        let more: Int
        let dropped: [String]
        if kind == .next {
            shown = Present.fitNext(screen.rows, small: small, limit: limit)   // „Nächste Stunde“: keine „+ N weitere“
            more = 0
            dropped = []
        } else {
            let fitted = Present.fit(screen.rows, max(1, limit), focus: screen.focus)
            shown = fitted.shown
            more = fitted.hidden
            dropped = fitted.errors
        }
        return VStack(alignment: .leading, spacing: compact ? 3 : 4) {
            header
            if (!compact || small) && !screen.kidName.isEmpty { kidRow }
            Rectangle().fill(tokens.line).frame(height: 1)
            if screen.rows.isEmpty {
                empty
            } else {
                ForEach(Array(shown.enumerated()), id: \.offset) { _, row in
                    rowLink(row)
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

    /** Eine Zeile als Link auf WebUntis des Zugangs; im kleinen Widget gibt es keine Links, dort öffnet ein Tippen die App. */
    @ViewBuilder
    private func rowLink(_ row: Row) -> some View {
        if small {
            RowView(row: row, tokens: tokens, compact: compact, small: true)
        } else {
            Link(destination: Links.open(row.accountId)) { RowView(row: row, tokens: tokens, compact: compact) }
        }
    }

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
                    if !small { Text(screen.date).font(.caption).foregroundStyle(tokens.muted).lineLimit(1).fixedSize() }
                }
            }
            Spacer(minLength: 4)
            if compact && !small && !screen.kidName.isEmpty { kidControls(short: true).layoutPriority(1) }
            // Klein: das Schmuckbild steht in der Kindzeile; neben dem Titel ließe es für „Nächste Stunde“ keinen Platz
            if !small { ornament(size: compact ? 20 : 26) }
            tap(RefreshIntent()) {
                Image(systemName: "arrow.clockwise").font(.caption.weight(.semibold)).foregroundStyle(tokens.muted)
                    .accessibilityLabel(Texte.a11yAktualisieren)
            }
        }
    }

    /** Das Schmuckbild der Farbvorlage (Fest, Jahreszeit), falls sie eines hat. */
    @ViewBuilder
    private func ornament(size: CGFloat) -> some View {
        if !screen.theme.ornament.isEmpty, let img = UIImage(named: screen.theme.ornament) {
            Image(uiImage: img).resizable().scaledToFit().frame(width: size, height: size)
                .alignmentGuide(.firstTextBaseline) { $0[.bottom] - 4 }
                .accessibilityHidden(true)
        }
    }

    /** Klein: ◀ Name 1/2 ▶ links, das Schmuckbild rechts (Kopf und Schmuckbild zusammen kürzten den Titel); sonst die Kindwahl allein. */
    @ViewBuilder
    private var kidRow: some View {
        if small {
            HStack(spacing: 4) {
                kidControls(short: true)
                Spacer(minLength: 0)
                ornament(size: 18)
            }
        } else {
            kidControls(short: false)
        }
    }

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
                // Klein: der Stand nur, wenn die Daten vom Vortag sind (`Screen.statusOld`, „Stand gestern 16:30“)
                if !small || screen.statusOld { Text(screen.status).font(.caption2).foregroundStyle(tokens.muted).lineLimit(1) }
            }
        }
    }
}

struct RowView: View {
    let row: Row
    let tokens: TokenColors
    let compact: Bool
    /** Klein (systemSmall): „Nächste Stunde“ ohne Beschriftungsspalte und ohne Lehrkraft (`nextSmall`). */
    var small = false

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
            case .next: if small { nextSmall } else { nextLine }
            case .heading: heading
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

    /**
     * „Nächste Stunde“: links das Wort (Jetzt, Pause, Dann, Danach), daneben das Fach – bei Entfall durchgestrichen und rot – mit
     * Lehrkraft und Raum, darunter Zeit und Änderung. ⇄ und ✗ stehen immer mit dem Wort (`Row.change`, rechts „✗ Entfall“).
     */
    private var nextLine: some View {
        HStack(alignment: .top, spacing: 6) {
            bar
            Text(row.left).font(.caption2).foregroundStyle(muted).frame(width: 40, alignment: .leading)
                .lineLimit(1).minimumScaleFactor(0.8).padding(.top, 1)
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 4) {
                    Text(row.title).font(.caption.weight(.semibold)).strikethrough(row.strike)
                        .foregroundStyle(tokens.color(row.titleAccent) ?? ink).lineLimit(1)
                    if !row.detail.isEmpty { Text(row.detail).font(.caption2).foregroundStyle(muted).lineLimit(1).layoutPriority(-1) }
                    Spacer(minLength: 2)
                    if !row.right.isEmpty {
                        Text(row.right).font(.caption2.weight(.medium)).foregroundStyle(tinted(row.rightAccent)).lineLimit(1).fixedSize()
                    }
                }
                if !row.when.isEmpty || !row.change.isEmpty { timing }
            }
        }
        .fixedSize(horizontal: false, vertical: true)
    }

    /**
     * „Nächste Stunde“ in Klein (wie Android klein): Zeile 1 Fach (fett, nie gekürzt, bei Entfall durchgestrichen und rot) mit dem
     * Raum rechts, Zeile 2 das Wort und die Zeit oder Änderung („Jetzt · bis 10:35“, „Dann · ⇄ Raum 203 statt 101“, „Dann · ✗ Entfall“;
     * Zeichen und Wort stehen ganz, notfalls auf zwei Zeilen), keine Lehrkraft. Die Pause ist eine Zeile: „Pause bis 09:50“.
     */
    @ViewBuilder
    private var nextSmall: some View {
        if row.key == "pause" {
            HStack(alignment: .top, spacing: 6) {
                bar
                Text(row.left + " " + row.title).font(.caption.weight(.semibold)).foregroundStyle(muted).lineLimit(1)
            }
            .fixedSize(horizontal: false, vertical: true)
        } else {
            HStack(alignment: .top, spacing: 6) {
                bar
                VStack(alignment: .leading, spacing: 0) {
                    HStack(spacing: 4) {
                        Text(row.title).font(.caption.weight(.semibold)).strikethrough(row.strike)
                            .foregroundStyle(tokens.color(row.titleAccent) ?? ink).lineLimit(1).minimumScaleFactor(0.7)
                            .layoutPriority(1)
                        Spacer(minLength: 2)
                        if !row.strike && !row.right.isEmpty {
                            Text(row.right).font(.caption2.weight(.medium)).foregroundStyle(tinted(row.rightAccent)).lineLimit(1).fixedSize()
                        }
                    }
                    smallDetail
                }
            }
            .fixedSize(horizontal: false, vertical: true)
        }
    }

    /** Zeile 2 in Klein: Wort (muted), Zeit (muted), Änderung oder „✗ Entfall“ (orange bzw. rot), durch „ · “ getrennt. */
    private var smallDetail: some View {
        let label = Text(row.left).foregroundColor(muted)
        let time = row.whenShort.isEmpty ? Text("") : Text(" · " + row.whenShort).foregroundColor(muted)
        let status: Text
        if row.strike { status = Text(" · " + row.right).foregroundColor(tokens.cancel) }
        else if !row.change.isEmpty { status = Text(" · " + row.change).foregroundColor(tokens.change) }
        else { status = Text("") }
        return (label + time + status).font(.caption2).lineLimit(2)
    }

    /** Zeit („2. Stunde, bis 09:35“, „morgen 07:50“) und Änderung (orange) in einer Zeile. */
    private var timing: some View {
        let when = Text(row.when).foregroundColor(muted)
        let change = Text((row.when.isEmpty ? "" : " · ") + row.change).foregroundColor(tokens.change)
        return (row.change.isEmpty ? when : row.when.isEmpty ? change : when + change).font(.caption2).lineLimit(2)
    }

    /** Überschrift von „Nächste Stunde“ („Schluss für heute“, „Keine Stunden bis Mo 14.12.“): fett in `ink`. */
    private var heading: some View {
        // Klein: kleinere Schrift, bis zu drei Zeilen und nie gekürzt – das Datum („Keine Stunden bis Mo 14.12.“) muss ganz stehen
        Text(row.title).font(small ? .caption.weight(.bold) : .footnote.weight(.bold)).foregroundStyle(tokens.ink)
            .lineLimit(small ? 3 : 2).fixedSize(horizontal: false, vertical: true).padding(.top, 2)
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
