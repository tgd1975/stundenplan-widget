import Foundation

/**
 * Wo Widget-Fenster liegen. Koordinaten wie bei AppKit: Ursprung unten links, y wächst nach oben;
 * gespeichert wird die linke obere Ecke.
 */
enum Placement {
    static let gap = Arrangement.gap
    private static let step: CGFloat = 20
    private static let shift: CGFloat = 24

    /** Platz für ein neues Widget: oben von rechts nach links, sonst unter vorhandenen Widgets. */
    static func freeSpot(size: CGSize, area: CGRect, avoiding frames: [CGRect]) -> CGPoint {
        let tops = ([area.maxY - gap] + frames.map { $0.minY - gap }).sorted(by: >)
        for top in tops {
            if top - size.height < area.minY { continue }
            var x = area.maxX - gap - size.width
            while x >= area.minX {
                let rect = CGRect(x: x, y: top - size.height, width: size.width, height: size.height)
                if !frames.contains(where: { $0.insetBy(dx: -gap / 2, dy: -gap / 2).intersects(rect) }) {
                    return CGPoint(x: x, y: top)
                }
                x -= step
            }
        }
        return stacked(size: size, area: area, over: frames)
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
     * Gespeicherte Ecke, solange der Kopf des Widgets auf einem Bildschirm liegt – sonst (Bildschirm
     * abgesteckt, andere Auflösung) in den sichtbaren Bereich des ersten Bildschirms gerückt.
     */
    static func visible(_ topLeft: CGPoint, size: CGSize, screens: [CGRect]) -> CGPoint {
        let grip = CGPoint(x: topLeft.x + 40, y: topLeft.y - 10)
        guard let main = screens.first, !screens.contains(where: { $0.contains(grip) }) else { return topLeft }
        let x = min(max(topLeft.x, main.minX), max(main.minX, main.maxX - size.width))
        let y = max(min(topLeft.y, main.maxY), min(main.maxY, main.minY + size.height))
        return CGPoint(x: x, y: y)
    }
}
