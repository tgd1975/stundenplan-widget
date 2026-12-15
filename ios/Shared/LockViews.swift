import SwiftUI
import WidgetKit

/*
 * Die Formen am Sperrbildschirm (GU-9, SB-5): Rechteck, Kreis und Zeile über der Uhr, aus dem `LockCard` des Datenkerns (Lock.swift).
 * Das System färbt sie einfarbig und tönt sie passend zum Hintergrundbild; deshalb gibt es hier keine Farbe aus den Tokens, und
 * Änderungen tragen ein Zeichen und ein Wort (⇄, ✗). Gleich in Widget und Vorschau der App.
 */

extension WidgetFamily {
    /** Die Formen am Sperrbildschirm (und, auf dem iPad, dort ebenso). */
    var isLock: Bool { self == .accessoryRectangular || self == .accessoryCircular || self == .accessoryInline }
}

struct LockView: View {
    let card: LockCard
    let family: WidgetFamily

    var body: some View {
        switch family {
        case .accessoryCircular: LockCircleView(circle: card.circle)
        case .accessoryInline: Text(card.inline).lineLimit(1)
        default: LockRectView(card: card)
        }
    }
}

/**
 * Das Rechteck (172 × 76 Punkte auf dem iPhone 15 Pro): bei mehreren Kindern zuerst der Vorname, dann die Zeilen. Wie viele Zeilen in
 * welcher Schrift passen, bestimmt `ViewThatFits` von groß nach klein; erst ganz zuletzt fallen die Hinweiszeilen (Stand, Fehler) weg.
 */
struct LockRectView: View {
    let card: LockCard

    var body: some View {
        ViewThatFits(in: .vertical) {
            content(.footnote, notes: true)
            content(.caption, notes: true)
            content(.caption2, notes: true)
            content(.caption2, notes: false)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }

    private func content(_ font: Font, notes: Bool) -> some View {
        let lines = notes ? card.lines : card.lines.filter { !$0.note }
        return VStack(alignment: .leading, spacing: 0) {
            if !card.name.isEmpty {
                Text(card.name).font(.caption2.weight(.semibold)).foregroundStyle(HierarchicalShapeStyle.secondary).lineLimit(1)
            }
            ForEach(Array(lines.enumerated()), id: \.offset) { _, line in
                Text(line.text).font(font).fontWeight(line.bold ? .semibold : .regular)
                    .foregroundStyle(line.note ? HierarchicalShapeStyle.secondary : HierarchicalShapeStyle.primary)
                    .lineLimit(1).minimumScaleFactor(0.7)
            }
        }
    }
}

/** Der Kreis (76 Punkte): oben ein Wort, in der Mitte das Große, unten ein Wort. */
struct LockCircleView: View {
    let circle: LockCircle

    var body: some View {
        VStack(spacing: 0) {
            if !circle.top.isEmpty { Text(circle.top).font(.system(size: 10)).lineLimit(1).minimumScaleFactor(0.7) }
            Text(circle.middle).font(.system(size: 22, weight: .bold, design: .rounded)).lineLimit(1).minimumScaleFactor(0.5)
            if !circle.bottom.isEmpty { Text(circle.bottom).font(.system(size: 10)).lineLimit(1).minimumScaleFactor(0.7) }
        }
        .padding(.horizontal, 6)
    }
}
