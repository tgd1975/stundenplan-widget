import SwiftUI
import UIKit

/*
 * Farben der Einstellungen aus den Tokens im Datenkern (docs/gestaltung/tokens.json, hell und dunkel). Bedienelemente und Hintergründe
 * bleiben die des Systems; Schalter, Links und Knöpfe tragen den Akzent (hell gleich `tinte`, dunkel heller,
 * weil `tinte` auf dunklem Grund nur 2,4:1 hat), Fehler den Rotstift.
 * Wie das Einstellungsfenster unter Linux (Commit ca2a8de).
 */
enum Brand {
    private static func dynamic(light: UInt32, dark: UInt32) -> Color {
        Color(uiColor: UIColor { traits in UIColor(rgb: traits.userInterfaceStyle == .dark ? dark : light) })
    }

    /** `accent`: Schalter, Links, Knöpfe und Pfeile; hell #2B45D4 (= `tinte`), dunkel #8EA0FF. */
    static let accent = dynamic(light: Tokens.light.accent, dark: Tokens.dark.accent)
    /** `cancel`: Fehler. */
    static let cancel = dynamic(light: Tokens.light.cancel, dark: Tokens.dark.cancel)
}

private extension UIColor {
    convenience init(rgb: UInt32) {
        self.init(red: CGFloat((rgb >> 16) & 0xFF) / 255, green: CGFloat((rgb >> 8) & 0xFF) / 255,
                  blue: CGFloat(rgb & 0xFF) / 255, alpha: 1)
    }
}
