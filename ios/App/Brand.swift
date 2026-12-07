import SwiftUI
import UIKit

/*
 * Farben der Einstellungen aus docs/gestaltung/tokens.json (hell und dunkel). Bedienelemente und Hintergründe
 * bleiben die des Systems; die Schalter tragen die Tinte, Links und Knöpfe den Akzent, Fehler den Rotstift.
 * Wie das Einstellungsfenster unter Linux (Commit ca2a8de).
 */
enum Brand {
    private static func dynamic(light: UInt32, dark: UInt32) -> Color {
        Color(uiColor: UIColor { traits in UIColor(rgb: traits.userInterfaceStyle == .dark ? dark : light) })
    }

    /** `tinte`: in beiden Designs gleich – Fläche der Schalter. */
    static let ink = Color(rgb: 0x2B45D4)
    /** `accent`: Links, Knöpfe und Pfeile; im dunklen Design heller, damit Text lesbar bleibt. */
    static let accent = dynamic(light: 0x2B45D4, dark: 0x8EA0FF)
    /** `cancel`: Fehler. */
    static let cancel = dynamic(light: 0xC42A22, dark: 0xFF7B72)
}

private extension UIColor {
    convenience init(rgb: UInt32) {
        self.init(red: CGFloat((rgb >> 16) & 0xFF) / 255, green: CGFloat((rgb >> 8) & 0xFF) / 255,
                  blue: CGFloat(rgb & 0xFF) / 255, alpha: 1)
    }
}
