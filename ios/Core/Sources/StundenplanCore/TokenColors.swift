#if canImport(SwiftUI)
import SwiftUI

/** Die Tokens als SwiftUI-Farben – eine Stelle für iPhone-Widgets und Mac-Widgets. */
extension Color {
    init(rgb: UInt32) {
        self.init(red: Double((rgb >> 16) & 0xFF) / 255, green: Double((rgb >> 8) & 0xFF) / 255, blue: Double(rgb & 0xFF) / 255)
    }
}

struct TokenColors {
    let tokens: Tokens
    let bg, ink, muted, faded, line, accent, now, cancel, change, exam, onStatus: Color

    init(_ t: Tokens) {
        tokens = t
        bg = Color(rgb: t.bg)
        ink = Color(rgb: t.ink)
        muted = Color(rgb: t.muted)
        faded = Color(rgb: t.faded)
        line = Color(rgb: t.line)
        accent = Color(rgb: t.accent)
        now = Color(rgb: t.now)
        cancel = Color(rgb: t.cancel)
        change = Color(rgb: t.change)
        exam = Color(rgb: t.exam)
        onStatus = Color(rgb: t.onStatus)
    }

    static let light = TokenColors(.light)
    static let dark = TokenColors(.dark)

    static func of(_ theme: ThemeState, dark: Bool) -> TokenColors { TokenColors(Tokens.of(theme, dark: dark)) }

    /** Bedeutung aus dem Datenkern → Farbe. */
    func color(_ accent: Accent) -> Color? { tokens.color(accent).map { Color(rgb: $0) } }
}
#endif
