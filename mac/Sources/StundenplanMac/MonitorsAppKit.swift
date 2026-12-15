#if canImport(AppKit)
import AppKit

/** Die Bildschirme von AppKit, umgerechnet in die Koordinaten der Regeln (siehe `Monitors`). */
extension Monitors {
    /** Alle Bildschirme, der Hauptbildschirm (mit der Menüleiste) zuerst. */
    static func current() -> [Monitor] {
        list(NSScreen.screens.map { (frame: $0.frame, visible: $0.visibleFrame) })
    }

    /** Oberkante des Hauptbildschirms in AppKit-Koordinaten. */
    static var mainMaxY: CGFloat { NSScreen.screens.first?.frame.maxY ?? 0 }

    /**
     * Der Bildschirm, auf dem angeordnet wird: der gewählte, sonst (nicht gewählt, abgesteckt) der Hauptbildschirm. Die Einstellung
     * bleibt unberührt, kommt der Bildschirm wieder, gilt er wieder.
     */
    static func chosen(_ config: Config) -> Monitor? {
        let mons = current()
        return choose(mons, stored: config.screen).map { mons[$0.index] }
    }
}
#endif
