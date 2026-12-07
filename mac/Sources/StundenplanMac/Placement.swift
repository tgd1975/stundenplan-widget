import Foundation

/**
 * Wo Widget-Fenster liegen. Koordinaten wie bei AppKit: Ursprung unten links, y wächst nach oben;
 * gespeichert wird die linke obere Ecke.
 */
enum Placement {
    static let gap: CGFloat = 16
    private static let step: CGFloat = 20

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
        // nichts frei: versetzt übereinander
        let offset = CGFloat(frames.count % 10) * 24
        return CGPoint(x: max(area.minX, area.maxX - gap - size.width - offset), y: area.maxY - gap - offset)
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
