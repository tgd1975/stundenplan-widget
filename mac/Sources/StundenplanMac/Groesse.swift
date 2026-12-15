import Foundation

/*
 * Größe je Widget (`scale`) – ohne AppKit, damit die Regeln unter Linux im Docker getestet werden können.
 * Vorlage: norm_scale, scaled und window_scaled in linux/konfig.py; Regeln in docs/DESIGN.md, „Größe und Bildschirme“,
 * Fälle in gemeinsam/faelle/anordnung.json (Abschnitte groesse und fenster).
 */
enum Groesse {
    static let min = 70, max = 130, step = 5, standard = 100

    /** Größe aus einer Zahl: auf den nächsten 5er gerundet (ab .5 aufwärts), zwischen 70 und 130. */
    static func norm(_ value: Double) -> Int {
        if !value.isFinite { return standard }   // wie norm_scale: nan und inf ergeben 100
        let steps = (value / Double(step) + 0.5).rounded(.down) * Double(step)
        return Int(Swift.min(Double(max), Swift.max(Double(min), steps)))
    }

    /** Größe aus einem gelesenen JSON-Wert; alles, was keine Zahl ist (fehlt, Text, Wahrheitswert, Liste), ergibt 100. */
    static func norm(_ value: JSON?) -> Int {
        switch value {
        case .int(let n)?: return norm(Double(n))
        case .double(let d)?: return norm(d)
        default: return standard
        }
    }

    /** Eine Stufe größer beziehungsweise kleiner, in den Grenzen von 70 bis 130. */
    static func bigger(_ scale: Int) -> Int { norm(Double(scale + step)) }
    static func smaller(_ scale: Int) -> Int { norm(Double(scale - step)) }

    /** value × percent / 100 auf ganze Punkte, ab .5 aufwärts; bei negativen Werten gespiegelt. */
    static func scaled(_ value: Int, percent: Int) -> Int {
        let n = (Swift.abs(value) * percent + 50) / 100
        return value < 0 ? -n : n
    }

    /** Breite oder Höhe eines Fensters: Grundwert × Größe × Maßstab des Bildschirms, **einmal** gerundet (ab .5 aufwärts). */
    static func windowScaled(_ value: Int, scale: Int, percent: Int = 100) -> Int {
        let n = (Swift.abs(value) * scale * percent + 5000) / 10000
        return value < 0 ? -n : n
    }

    /**
     * Fenstergröße eines Widgets und der Faktor, mit dem sein fertig gesetzter Inhalt auf diese Größe wächst. Der Inhalt wird in
     * Standardmaßen gesetzt (Umbruch, Kürzen und „+ N weitere“ bleiben gleich) und dann als Ganzes skaliert. `baseHeight` ist die
     * Höhe des Inhalts (bei fester Höhe diese Höhe in Punkten). Bei 100 % bleibt das Fenster genau so groß wie der Inhalt.
     */
    static func windowSize(width: Int, baseHeight: CGFloat, fixedHeight: Bool, scale: Int) -> (size: CGSize, x: CGFloat, y: CGFloat) {
        let w = CGFloat(windowScaled(width, scale: scale))
        let h: CGFloat
        if scale == standard { h = baseHeight }
        else if fixedHeight { h = CGFloat(windowScaled(Int(baseHeight.rounded()), scale: scale)) }
        else { h = CGFloat(windowScaled(Int(baseHeight.rounded(.up)), scale: scale)) }
        return (CGSize(width: w, height: h), width > 0 ? w / CGFloat(width) : 1, baseHeight > 0 ? h / baseHeight : 1)
    }
}
