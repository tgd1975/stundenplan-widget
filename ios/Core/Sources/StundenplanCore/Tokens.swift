import Foundation

/**
 * Die Farben des Entwurfs (docs/gestaltung/tokens.json, Abschnitt `color`), hell und dunkel, als 0xRRGGBB. iPhone-Widgets
 * und Mac-Widgets nehmen alle Farben von hier; ein Test vergleicht jeden Wert mit der Datei.
 */
struct Tokens: Equatable {
    var bg, surface, ink, muted, faded, line, accent, now, cancel, change, exam, onStatus: UInt32

    static let light = Tokens(bg: 0xFBFAF6, surface: 0xFFFFFF, ink: 0x191C32, muted: 0x596079, faded: 0x868CA5, line: 0xE2E4EE,
                              accent: 0x2B45D4, now: 0xFFF2A8, cancel: 0xC42A22, change: 0xA35000, exam: 0x7A3BDB,
                              onStatus: 0xFFFFFF)
    static let dark = Tokens(bg: 0x151931, surface: 0x1D2240, ink: 0xECEEF8, muted: 0xA2A8C6, faded: 0x666C90, line: 0x2D3358,
                             accent: 0x8EA0FF, now: 0x403A1A, cancel: 0xFF7B72, change: 0xFFAE57, exam: 0xC3A2FF,
                             onStatus: 0x151931)

    /** Flächen in der Markenfarbe, in beiden Designs gleich: App-Symbol, Hauptknöpfe; Text darauf in `onTinte`. */
    static let tinte: UInt32 = 0x2B45D4
    static let onTinte: UInt32 = 0xFFFFFF

    /**
     * Die Tokens eines Designs: Hintergrund, Akzent und – wo die Palette eine eigene setzt – die laufende Stunde kommen
     * aus der Palette, alles andere bleibt das des Grunddesigns. `alwaysDark` (Goth) gilt auch am hellen Gerät dunkel.
     */
    static func of(_ theme: ThemeState, dark: Bool) -> Tokens {
        let dark = dark || theme.isAlwaysDark
        var t = dark ? Tokens.dark : Tokens.light
        let palette = theme.palette(dark: dark)
        t.bg = palette.bgRGB
        t.accent = palette.accentRGB
        if let now = palette.nowRGB { t.now = now }
        return t
    }

    /** Bedeutung aus dem Datenkern → Farbe; nil = keine. */
    func color(_ accent: Accent) -> UInt32? {
        switch accent {
        case .none: return nil
        case .red: return cancel
        case .orange: return change
        case .purple: return exam
        case .blue: return self.accent
        case .gray: return muted
        }
    }
}

/** Maße des Entwurfs (docs/gestaltung/tokens.json, `radius` und `spacing`), in Punkten. */
enum Shapes {
    static let barWidth: Double = 4
    static let barRadius: Double = 2
    static let rowRadius: Double = 10
    static let pillRadius: Double = 999
    static let pillFontSize: Double = 10
}

/**
 * Zeilensymbole (★ ✉ ☐ ✎) vor dem Titel, in der Textdarstellung (U+FE0E). Die Systemschrift zeichnet sie unterschiedlich
 * groß; damit sie gleich groß wirken, bekommt jedes einen Faktor auf die Schriftgröße des ★ (gemessen an den Bildern der CI:
 * größte Kantenlänge des Zeichens gleich der des ★). Die Faktoren je Plattform stehen in docs/gestaltung/README.md.
 */
enum Zeilensymbol {
    /** Schriftgrößenfaktor des Symbols; alles, was hier fehlt, bleibt bei 1. `mac`: die Mac-Fassung (14 pt, Bold) statt der Widgets (12 pt, SemiBold). */
    static func faktor(_ symbol: String, mac: Bool) -> Double {
        switch symbol {
        case Texte.symbolMitteilung: return mac ? 1.5 : 1.65
        case Texte.symbolHausuebung: return mac ? 1.4 : 1.5
        case Texte.symbolTest: return mac ? 1.05 : 1.1
        default: return 1
        }
    }

    /** Verschiebung nach oben in Anteilen der Schriftgröße: ✉ und ☐ sitzen in ihrer Schrift tiefer als die Mitte der Titelzeile. */
    static func anhebung(_ symbol: String) -> Double {
        switch symbol {
        case Texte.symbolMitteilung: return 0.15
        case Texte.symbolHausuebung: return 0.1
        default: return 0
        }
    }
}
