import XCTest
@testable import StundenplanCore

/** TD-20, RFB-32: Farben, Paletten und Maße der Widgets von iPhone und Mac gegen docs/gestaltung/tokens.json. */
final class TokensTests: XCTestCase {
    private let doc: [String: Any] = {
        let url = Gemeinsam.root.appendingPathComponent("docs/gestaltung/tokens.json")
        let object = try? JSONSerialization.jsonObject(with: Data(contentsOf: url))
        return (object as? [String: Any]) ?? [:]
    }()

    private func rgb(_ hex: Any?) throws -> UInt32 {
        let text = try XCTUnwrap(hex as? String)
        return try XCTUnwrap(UInt32(text.dropFirst(), radix: 16), text)
    }

    /** Wert eines Tokens aus `color.tokens`, "light" oder "dark". */
    private func token(_ name: String, _ mode: String) throws -> UInt32 {
        let color = try XCTUnwrap(doc["color"] as? [String: Any])
        let all = try XCTUnwrap(color["tokens"] as? [[String: Any]])
        let entry = try XCTUnwrap(all.first { $0["name"] as? String == name }, name)
        if let value = entry["value"] as? [String: Any] { return try rgb(value[mode]) }
        return try rgb(entry["value"])
    }

    func testBaseTokensMatchTheFile() throws {
        for (mode, tokens) in [("light", Tokens.light), ("dark", Tokens.dark)] {
            XCTAssertEqual(tokens.bg, try token("bg", mode), "bg \(mode)")
            XCTAssertEqual(tokens.surface, try token("surface", mode), "surface \(mode)")
            XCTAssertEqual(tokens.ink, try token("ink", mode), "ink \(mode)")
            XCTAssertEqual(tokens.muted, try token("muted", mode), "muted \(mode)")
            XCTAssertEqual(tokens.faded, try token("faded", mode), "faded \(mode)")
            XCTAssertEqual(tokens.line, try token("line", mode), "line \(mode)")
            XCTAssertEqual(tokens.accent, try token("accent", mode), "accent \(mode)")
            XCTAssertEqual(tokens.now, try token("now", mode), "now \(mode)")
            XCTAssertEqual(tokens.cancel, try token("cancel", mode), "cancel \(mode)")
            XCTAssertEqual(tokens.change, try token("change", mode), "change \(mode)")
            XCTAssertEqual(tokens.exam, try token("exam", mode), "exam \(mode)")
            XCTAssertEqual(tokens.onStatus, try token("on-status", mode), "on-status \(mode)")
        }
        XCTAssertEqual(Tokens.tinte, try token("tinte", "light"))
        XCTAssertEqual(Tokens.onTinte, try token("on-tinte", "light"))
    }

    /** Alle Paletten (Jahreszeiten, Feste, Vorlagen): Hintergrund, Akzent und die laufende Stunde, wo es eine eigene gibt. */
    func testEveryPaletteMatchesTheFile() throws {
        var checked = Set<String>()
        for section in ["seasonal", "templates"] {
            let group = try XCTUnwrap(doc[section] as? [String: Any])
            let palettes = try XCTUnwrap(group["palettes"] as? [String: [String: Any]])
            for (key, entry) in palettes {
                let pair = try XCTUnwrap(Feste.palettes[key], key)
                for (mode, palette) in [("dark", pair.dark), ("light", pair.light)] {
                    let want = try XCTUnwrap(entry[mode] as? [String: Any], "\(key) \(mode)")
                    XCTAssertEqual(palette.bgRGB, try rgb(want["bg"]), "\(key) \(mode) bg")
                    XCTAssertEqual(palette.accentRGB, try rgb(want["accent"]), "\(key) \(mode) accent")
                    XCTAssertEqual(palette.nowRGB, try want["now"].map { try rgb($0) }, "\(key) \(mode) now")
                }
                checked.insert(key)
            }
        }
        XCTAssertEqual(checked, Set(Feste.palettes.keys))
    }

    /** Die laufende Stunde: eigene Farbe der Palette, sonst die des Grunddesigns – nie eine Mischung aus dem Akzent. */
    func testNowComesFromThePaletteOrTheBase() {
        XCTAssertEqual(Tokens.of(ThemeState(key: "winter"), dark: false).now, 0xD2E7F4)
        XCTAssertEqual(Tokens.of(ThemeState(key: "lava"), dark: true).now, 0x452217)
        XCTAssertEqual(Tokens.of(ThemeState(key: "weihnachten"), dark: false).now, Tokens.light.now)
        XCTAssertEqual(Tokens.of(ThemeState(key: "weihnachten"), dark: true).now, Tokens.dark.now)
        XCTAssertEqual(Tokens.of(ThemeState(key: "standard"), dark: false), Tokens.light)
        XCTAssertEqual(Tokens.of(ThemeState(key: "standard"), dark: true), Tokens.dark)
    }

    /** Text- und Statusfarben bleiben die des Grunddesigns; Goth ist auch am hellen Gerät dunkel. */
    func testDesignChangesOnlyBackgroundAccentAndNow() {
        let t = Tokens.of(ThemeState(key: "ozean"), dark: true)
        XCTAssertEqual([t.ink, t.muted, t.faded, t.line, t.cancel, t.change, t.exam, t.onStatus],
                       [Tokens.dark.ink, Tokens.dark.muted, Tokens.dark.faded, Tokens.dark.line, Tokens.dark.cancel,
                        Tokens.dark.change, Tokens.dark.exam, Tokens.dark.onStatus])
        XCTAssertEqual(t.bg, 0x0A2231)
        XCTAssertEqual(t.accent, 0x4FD8E8)
        let goth = Tokens.of(ThemeState(key: "goth"), dark: false)
        XCTAssertEqual(goth.ink, Tokens.dark.ink)
        XCTAssertEqual(goth.bg, 0x000000)
    }

    func testAccentMeanings() {
        let t = Tokens.of(ThemeState(key: "ozean"), dark: false)
        XCTAssertNil(t.color(.none))
        XCTAssertEqual(t.color(.red), Tokens.light.cancel)
        XCTAssertEqual(t.color(.orange), Tokens.light.change)
        XCTAssertEqual(t.color(.purple), Tokens.light.exam)
        XCTAssertEqual(t.color(.blue), t.accent)        // der Akzent des Designs
        XCTAssertEqual(t.color(.gray), Tokens.light.muted)
    }

    func testShapesMatchTheFile() throws {
        let radius = try XCTUnwrap((doc["radius"] as? [String: Any])?["tokens"] as? [[String: Any]])
        func px(_ name: String) throws -> Double {
            let entry = try XCTUnwrap(radius.first { $0["name"] as? String == name }, name)
            return try XCTUnwrap(Double((entry["value"] as? String ?? "").replacingOccurrences(of: "px", with: "")))
        }
        XCTAssertEqual(Shapes.barRadius, try px("radius-bar"))
        XCTAssertEqual(Shapes.rowRadius, try px("radius-row"))
        XCTAssertEqual(Shapes.pillRadius, try px("radius-pill"))
        let type = try XCTUnwrap((doc["type"] as? [String: Any])?["groups"] as? [[String: Any]])
        let styles = try XCTUnwrap(type.first { $0["name"] as? String == "Widget" }?["styles"] as? [[String: Any]])
        let pill = try XCTUnwrap(styles.first { $0["name"] as? String == "pill" })
        XCTAssertEqual(Shapes.pillFontSize, Double((pill["fontSize"] as? String ?? "").replacingOccurrences(of: "px", with: "")))
    }

    /** TD-80: Die Faktoren der Zeilensymbole für iPhone (Spalte 1) und Mac (Spalte 2) stehen im README der Gestaltung wie im Code. */
    func testZeilensymbolFaktorenStehenImReadme() throws {
        let url = Gemeinsam.root.appendingPathComponent("docs/gestaltung/README.md")
        let lines = try String(contentsOf: url, encoding: .utf8).components(separatedBy: "\n")
        for symbol in [Texte.symbolNachrichtDesTages, Texte.symbolMitteilung, Texte.symbolHausuebung, Texte.symbolTest] {
            let row = try XCTUnwrap(lines.first { $0.hasPrefix("| \(symbol) |") }, symbol)
            let cells = row.split(separator: "|", omittingEmptySubsequences: true).map { $0.trimmingCharacters(in: .whitespaces) }
            func factor(_ i: Int) throws -> Double { try XCTUnwrap(Double(cells[i].replacingOccurrences(of: ",", with: "."))) }
            XCTAssertEqual(Zeilensymbol.faktor(symbol, mac: false), try factor(1), "iPhone \(symbol)")
            XCTAssertEqual(Zeilensymbol.faktor(symbol, mac: true), try factor(2), "Mac \(symbol)")
        }
        XCTAssertEqual(Zeilensymbol.faktor(Texte.symbolNachrichtDesTages, mac: false), 1)
    }

    /** ✉ und ☐ sitzen in ihrer Schrift tiefer und werden angehoben; alle anderen Symbole bleiben auf der Mitte der Zeile. */
    func testZeilensymbolAnhebung() {
        XCTAssertEqual(Zeilensymbol.anhebung(Texte.symbolMitteilung), 0.15)
        XCTAssertEqual(Zeilensymbol.anhebung(Texte.symbolHausuebung), 0.1)
        XCTAssertEqual(Zeilensymbol.anhebung(Texte.symbolTest), 0)
        XCTAssertEqual(Zeilensymbol.anhebung(Texte.symbolNachrichtDesTages), 0)
        XCTAssertEqual(Zeilensymbol.anhebung(""), 0)
    }
}
