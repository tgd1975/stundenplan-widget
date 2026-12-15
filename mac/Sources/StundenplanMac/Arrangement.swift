import Foundation

/*
 * Anordnung der Widget-Fenster und Kürzen bei fester Höhe – ohne AppKit, damit beides unter Linux im
 * Docker getestet werden kann. Vorlage: arrange() und Out.fit() in linux/stundenplan.py; Regeln in docs/DESIGN.md,
 * „Größe und Bildschirme“, Fälle in gemeinsam/faelle/anordnung.json.
 * Der Kern rechnet wie die Fälle: y wächst nach unten, Ecken sind linke obere Ecken. `windowOrigins` setzt das Ergebnis auf die
 * Koordinaten von AppKit um (y nach oben, Ursprung eines Fensters unten links).
 */

/** Anordnung aller Widgets: frei (jedes, wo der Benutzer es hingezogen hat), Zeile, Spalte oder Block. */
enum LayoutKind: String, Codable, CaseIterable {
    case free = "frei"
    case row = "zeile"
    case column = "spalte"
    case block = "block"
}

/** Wo Zeile, Spalte oder Block am Bildschirm stehen. */
enum LayoutSide: String, Codable, CaseIterable {
    case right = "rechts"   // kennung (gespeicherter Wert in config.json; der Anzeigetext steht in Texte.seite*)
    case left = "links"   // kennung
    case center = "mitte"
}

enum Arrangement {
    /** Sichtbarer Abstand zwischen zwei Widgets und zum Rand des sichtbaren Bereichs, in Punkten. */
    static let gap: CGFloat = 24
    static let columnRange = 1...6

    /**
     * Linke obere Ecke jedes Widgets in der Reihenfolge von `sizes`, y nach unten. Bei „frei“ gibt es nichts zu berechnen
     * (leere Liste). Passt eine Zeile nicht in die Breite oder eine Spalte nicht in die Höhe von `area`
     * (Arbeitsbereich des Bildschirms, y nach unten), bricht sie um – sonst überlappten sich die Fenster. `gap` ist der Rand und
     * der Abstand der Widgets; der Mac rechnet in Punkten und nimmt immer 24, die gemeinsamen Fälle prüfen den Kern auch mit
     * anderen Maßstäben (Rand 24 × Maßstab).
     */
    static func topLefts(_ kind: LayoutKind, side: LayoutSide, columns: Int, sizes: [CGSize], area: CGRect,
                         gap: CGFloat = Arrangement.gap) -> [CGPoint] {
        if kind == .free || sizes.isEmpty { return [] }
        var cells: [CGPoint] = []   // Abstand vom Rand, an dem angeordnet wird, und von oben
        if kind == .column {
            var x: CGFloat = 0, y: CGFloat = 0, columnWidth: CGFloat = 0
            for size in sizes {
                if y > 0 && gap + y + size.height > area.height - gap {
                    x += columnWidth + gap
                    y = 0
                    columnWidth = 0
                }
                cells.append(CGPoint(x: x, y: y))
                y += size.height + gap
                columnWidth = max(columnWidth, size.width)
            }
        } else {
            let widest = sizes.map { $0.width }.max() ?? 0
            let fitting = max(1, Int(((area.width - 2 * gap + gap) / (widest + gap)).rounded(.down)))
            let wanted = kind == .row ? sizes.count : max(1, columns)
            let cols = max(1, min(wanted, fitting))
            let widths = (0..<min(cols, sizes.count)).map { c in
                stride(from: c, to: sizes.count, by: cols).map { sizes[$0].width }.max() ?? 0
            }
            let heights = stride(from: 0, to: sizes.count, by: cols).map { r in
                sizes[r..<min(r + cols, sizes.count)].map { $0.height }.max() ?? 0
            }
            for i in sizes.indices {
                let r = i / cols, c = i % cols
                cells.append(CGPoint(x: widths[..<c].reduce(0, +) + gap * CGFloat(c),
                                     y: heights[..<r].reduce(0, +) + gap * CGFloat(r)))
            }
        }
        let total = zip(cells, sizes).map { $0.x + $1.width }.max() ?? 0
        return zip(cells, sizes).map { cell, size in
            let left: CGFloat
            switch side {
            case .right: left = area.maxX - gap - cell.x - size.width
            case .left: left = area.minX + gap + cell.x
            case .center: left = area.minX + ((area.width - total) / 2).rounded(.down) + cell.x   // abgerundet, wie in den Fällen
            }
            return CGPoint(x: left.rounded(), y: (area.minY + gap + cell.y).rounded())
        }
    }

    /**
     * Wie `topLefts`, aber als Ursprung (linke untere Ecke) der Fenster in den Koordinaten von AppKit: `area` ist der Arbeitsbereich
     * mit y nach unten, `mainMaxY` die Oberkante des Hauptbildschirms in AppKit.
     */
    static func windowOrigins(_ kind: LayoutKind, side: LayoutSide, columns: Int, sizes: [CGSize], area: CGRect, mainMaxY: CGFloat,
                              gap: CGFloat = Arrangement.gap) -> [CGPoint] {
        let corners = topLefts(kind, side: side, columns: columns, sizes: sizes, area: area, gap: gap)
        return zip(corners, sizes).map { corner, size in
            CGPoint(x: corner.x, y: Monitors.appKitY(corner.y, mainMaxY: mainMaxY) - size.height)
        }
    }
}

/** Fenster mit fester Höhe: nur ganze Einträge, am Ende „+ N weitere“. */
enum Truncation {
    /** Höhe der Zeile „+ N weitere“. */
    static let noteHeight: CGFloat = 15

    /** Text der letzten Zeile. */
    static func note(_ hidden: Int) -> String { Texte.weitereN(hidden) }

    /**
     * Wie viele der ersten Einträge passen in `limit`? `fixed` ist die Höhe des Widgets ohne Einträge,
     * `spacing` der Abstand vor jedem Eintrag und vor der Zeile „+ N weitere“, die erscheint,
     * sobald nicht alle passen. Passt kein Eintrag, ist das Ergebnis 0 (der Hinweis bleibt trotzdem).
     */
    static func entriesThatFit(heights: [CGFloat], fixed: CGFloat, spacing: CGFloat, limit: CGFloat) -> Int {
        let all = heights.reduce(fixed) { $0 + spacing + $1 }
        if all <= limit { return heights.count }
        var total = fixed + spacing + noteHeight
        var kept = 0
        while kept < heights.count, total + spacing + heights[kept] <= limit {
            total += spacing + heights[kept]
            kept += 1
        }
        return kept
    }
}

extension WidgetDef {
    /** Kind in der Widget-Liste wie unter Linux: Übersicht und Mitteilungen zeigen „alle zusammen“, die übrigen „alle Kinder“. */
    func kidText(kidName: String?) -> String {
        if kid != WidgetSpec.all { return kidName ?? "" }
        return widgetKind == .overview || widgetKind == .messages ? Texte.einstKindAlleZusammenKlein : Texte.einstKindAlleKinderKlein
    }
}
