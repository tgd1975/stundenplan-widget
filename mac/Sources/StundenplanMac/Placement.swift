import Foundation

/**
 * Wo Widget-Fenster liegen. Koordinaten wie bei AppKit: Ursprung unten links, y wächst nach oben;
 * gespeichert wird die linke obere Ecke.
 */
enum Placement {
    static let gap = Arrangement.gap
    private static let step: CGFloat = 20
    private static let shift: CGFloat = 24

    /**
     * Platz für ein neues Widget: oben von rechts nach links, sonst unter vorhandenen Widgets. Zu jedem
     * vorhandenen Widget bleibt der volle Abstand (`gap`); neben einem Widget sitzt das neue bündig mit
     * genau diesem Abstand, nicht erst auf dem nächsten Rasterschritt.
     */
    static func freeSpot(size: CGSize, area: CGRect, avoiding frames: [CGRect]) -> CGPoint {
        let tops = ([area.maxY - gap] + frames.map { $0.minY - gap }).sorted(by: >)
        let right = area.maxX - gap - size.width
        for top in tops {
            if top - size.height < area.minY { continue }
            // rechter Rand, bündig links neben jedem Widget und ein Raster dazwischen
            var xs = [right] + frames.map { $0.minX - gap - size.width }
            var x = right
            while x >= area.minX {
                xs.append(x)
                x -= step
            }
            for x in Set(xs).sorted(by: >) where x >= area.minX && x <= area.maxX - size.width {
                let rect = CGRect(x: x, y: top - size.height, width: size.width, height: size.height)
                if !frames.contains(where: { overlaps($0.insetBy(dx: -gap, dy: -gap), rect) }) {
                    return CGPoint(x: x, y: top)
                }
            }
        }
        return stacked(size: size, area: area, over: frames)
    }

    /** Echte Überlappung; Rechtecke, die sich nur an einer Kante berühren, überlappen nicht. */
    private static func overlaps(_ a: CGRect, _ b: CGRect) -> Bool {
        a.minX < b.maxX - 0.001 && b.minX < a.maxX - 0.001 && a.minY < b.maxY - 0.001 && b.minY < a.maxY - 0.001
    }

    /**
     * Nichts frei: auf dem ersten Platz stapeln, jedes Widget 24 Punkte tiefer (und so weit nach
     * rechts, wie der Bildschirm reicht) – jeder Kopf bleibt sichtbar und greifbar.
     */
    private static func stacked(size: CGSize, area: CGRect, over frames: [CGRect]) -> CGPoint {
        let first = CGPoint(x: area.maxX - gap - size.width, y: area.maxY - gap)
        var spot = first
        for k in 1...20 {
            spot = CGPoint(x: max(area.minX, min(first.x + CGFloat(k) * shift, area.maxX - size.width)),
                           y: first.y - CGFloat(k) * shift)
            if !frames.contains(where: { abs($0.maxY - spot.y) < shift / 2 && abs($0.minX - spot.x) < shift }) { break }
        }
        return spot
    }

    /**
     * Gespeicherte Ecke (AppKit-Koordinaten), solange der Mittelpunkt des Widgets auf einem Bildschirm liegt – dieselbe Regel wie
     * bei den gemeinsamen Fällen (`Monitors.ofWindow`). Sonst (Bildschirm abgesteckt, andere Auflösung) in den Arbeitsbereich des
     * Hauptbildschirms gerückt. `screens`: `frame` und `visibleFrame` aller Bildschirme, der Hauptbildschirm zuerst.
     */
    static func visible(_ topLeft: CGPoint, size: CGSize, screens: [(frame: CGRect, visible: CGRect)]) -> CGPoint {
        let mons = Monitors.list(screens)
        guard let first = screens.first, let main = Monitors.mainIndex(mons) else { return topLeft }
        let top = first.frame.maxY
        let y = Int(Monitors.appKitY(topLeft.y, mainMaxY: top).rounded())
        if Monitors.containing(mons, x: Int(topLeft.x.rounded()), y: y, width: Int(size.width), height: Int(size.height)) != nil {
            return topLeft
        }
        let area = mons[main].appKitWorkArea(mainMaxY: top)
        let x = min(max(topLeft.x, area.minX), max(area.minX, area.maxX - size.width))
        let newY = max(min(topLeft.y, area.maxY), min(area.maxY, area.minY + size.height))
        return CGPoint(x: x, y: newY)
    }
}
