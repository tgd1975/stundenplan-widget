import Foundation

/*
 * Design „Jahreszeiten & Feste“ – Port von linux/feste.py (Referenz, siehe docs/DESIGN.md) bzw. Feste.kt.
 *
 * Kalender:
 * - Chanukka: 25. Kislew im jüdischen Kalender, acht Tage (Dershowitz/Reingold, "Calendrical Calculations").
 * - Ramadan/Zuckerfest: arithmetischer islamischer Kalender; der tatsächliche Beginn hängt von der
 *   Mondsichtung ab und kann um 1–2 Tage abweichen → einstellbare Verschiebung (islamicOffset).
 */

/**
 * Farben eines Designs als "RRGGBB". Textfarben bleiben die des Grunddesigns (Lesbarkeit). `now` (laufende Stunde)
 * hat nur, wer sie im Entwurf eigens setzt; sonst gilt die des Grunddesigns.
 */
struct Palette: Equatable {
    let bg: String
    let accent: String
    let now: String?

    init(_ bg: String, _ accent: String, now: String? = nil) {
        self.bg = bg
        self.accent = accent
        self.now = now
    }

    var accentRGB: UInt32 { UInt32(accent, radix: 16) ?? 0 }
    var bgRGB: UInt32 { UInt32(bg, radix: 16) ?? 0 }
    var nowRGB: UInt32? { now.flatMap { UInt32($0, radix: 16) } }
}

struct ThemeState: Equatable {
    var key: String              // Schlüssel aus Feste.palettes
    var ornament: String = ""    // Bildname ohne Endung (assets/decor/<ornament>.png), "" = keins
    var candles: Int = 0         // Chanukka: Zahl der Lichter (1–8)

    var isStandard: Bool { key == "standard" }
    /// Farbvorlagen und Jahreszeiten färben auch Titel und laufende Stunde; Feste nur Akzent und Schmuck.
    var isVivid: Bool { Feste.colorThemes.contains { $0.key == key } || Feste.seasons.contains(key) }
    var isAlwaysDark: Bool { key == "goth" }   // schwarz, auch am hellen Gerät

    func palette(dark: Bool) -> Palette {
        let p = Feste.palettes[key] ?? Feste.palettes["standard"]!
        return dark ? p.dark : p.light
    }
}

struct ThemeSettings: Equatable, Codable {
    var theme: String = "standard"          // eines aus Feste.designs
    var festival: String = ""               // "" oder eines aus Feste.festivals (höchstens ein Fest)
    var islamicOffset: Int = 0              // −2 … +2 Tage

    init(theme: String = "standard", festival: String = "", islamicOffset: Int = 0) {
        self.theme = theme
        self.festival = festival
        self.islamicOffset = islamicOffset
    }

    private enum CodingKeys: String, CodingKey { case theme, festival, festivals, islamicOffset }

    /** Liest auch "festivals" älterer Versionen (bis 2.0.0-beta: Liste mehrerer Feste → das erste). */
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        theme = (try? c.decodeIfPresent(String.self, forKey: .theme)) ?? "standard"
        if let f = try? c.decodeIfPresent(String.self, forKey: .festival) {
            festival = f
        } else {
            festival = Feste.festivalFromList((try? c.decodeIfPresent([String].self, forKey: .festivals)) ?? [])
        }
        islamicOffset = (try? c.decodeIfPresent(Int.self, forKey: .islamicOffset)) ?? 0
    }

    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(theme, forKey: .theme)
        try c.encode(festival, forKey: .festival)
        try c.encode(islamicOffset, forKey: .islamicOffset)
    }
}

enum Feste {
    /** Wählbare Feste – höchstens eines. "ramadan" umfasst Ramadan und Zuckerfest. */
    static let festivals = ["weihnachten", "chanukka", "ramadan"]
    static let festivalNames = [
        "weihnachten": Texte.festWeihnachten, "chanukka": Texte.festChanukka,
        "ramadan": Texte.festRamadan,
    ]

    /** Auswahl älterer Versionen (Liste, mehrere Feste) → ein Fest: das erste der Liste,
     *  "zuckerfest" zählt als "ramadan". */
    static func festivalFromList(_ old: [String]) -> String {
        for raw in old {
            let f = raw == "zuckerfest" ? "ramadan" : raw
            if festivals.contains(f) { return f }
        }
        return ""
    }

    /** Bilder an den Tagen zwischen den Adventsonntagen, der Reihe nach ab dem 1. Advent (wie ADVENT_MOTIVE in feste.py). */
    static let adventMotive = ["tanne", "schneemann", "geschenk", "glocke", "kerze", "vanillekipferl", "strohstern", "kugel", "schlitten",
        "bratapfel", "faeustlinge"]

    /** Bilder im Ramadan, der Reihe nach ab dem 1. Ramadan (Tag 1 = Index 0), danach wieder von vorn (wie RAMADAN_MOTIVE in feste.py). */
    static let ramadanMotive = ["ramadan", "ramadan_laterne", "ramadan_datteln", "ramadan_kalender", "ramadan_girlande", "ramadan_kekse",
        "ramadan_fenster", "ramadan_pide", "ramadan_vollmond", "ramadan_tee", "ramadan_suppe", "ramadan_kaffee",
        "ramadan_laternen", "ramadan_sterne", "ramadan_lokum"]

    /** Bilder am 1., 2. und 3. Schawwal (wie ZUCKERFEST_MOTIVE in feste.py). */
    static let zuckerfestMotive = ["zuckerfest", "zuckerfest_suesses", "zuckerfest_geschenk"]

    /** Alle Schmuckbilder (assets/decor/<name>.png). */
    static let ornaments: [String] = {
        var out = ["winter", "fruehling", "sommer", "herbst", "weihnachten", "geburtstag", "neujahr"]
        out += (1...8).map { "chanukka\($0)" }
        out += (1...4).map { "advent\($0)" }
        out += ["krippe", "engel", "stern", "stiefel"]
        return out + adventMotive + ramadanMotive + zuckerfestMotive
    }()

    /** Farbvorlagen: feste Farben ohne Schmuckbild, wählbar statt "standard" oder "saisonal". */
    static let colorThemes: [(key: String, name: String)] = [
        ("weltraum", Texte.designWeltraum), ("ozean", Texte.designOzean), ("dschungel", Texte.designDschungel), ("einhorn", Texte.designEinhorn), ("lava", Texte.designLava), ("goth", Texte.designGoth),
    ]
    static let seasons = ["winter", "fruehling", "sommer", "herbst"]
    static var designs: [String] { ["standard", "saisonal"] + colorThemes.map { $0.key } }

    /**
     * Farben je Design: (dunkel, hell) – Hintergrund, Akzent und, wo es eine eigene gibt, die laufende Stunde (`now`).
     * Quelle: `seasonal.palettes` und `templates.palettes` in docs/gestaltung/tokens.json (ein Test vergleicht).
     */
    static let palettes: [String: (dark: Palette, light: Palette)] = [
        "standard": (Palette("151931", "8EA0FF"), Palette("FBFAF6", "2B45D4")),
        "winter": (Palette("122637", "DDF4FF", now: "283D4D"), Palette("E8F6FF", "0B628C", now: "D2E7F4")),
        "fruehling": (Palette("132818", "8BE8A2", now: "203D27"), Palette("EDFAEF", "14743F", now: "D7EDDD")),
        "sommer": (Palette("2A2406", "FFDA45", now: "41380D"), Palette("FFF8D6", "875800", now: "F3E8C1")),
        "herbst": (Palette("2C1D0A", "F5A443", now: "422C10"), Palette("FDF3E3", "96480A", now: "F3E2CD")),
        "weihnachten": (Palette("2A1B1F", "E9C46A"), Palette("FBF6EC", "B22234")),
        "chanukka": (Palette("172036", "A8CCFF"), Palette("F2F5FC", "1F4E9C")),
        "ramadan": (Palette("1A1D33", "E9C46A"), Palette("F7F4EC", "866A1E")),
        "zuckerfest": (Palette("211D36", "F2C94C"), Palette("FAF6FF", "7B3FB8")),
        "geburtstag": (Palette("2A1E2D", "FF8FAB"), Palette("FFF4F7", "C2185B")),
        "neujahr": (Palette("14202E", "7FE0D2"), Palette("F1F8F9", "0F766E")),
        "weltraum": (Palette("181140", "FFD45C", now: "362A44"), Palette("F5F2FF", "5B2FC0", now: "E6DEF9")),
        "ozean": (Palette("0A2231", "4FD8E8", now: "133A49"), Palette("ECFAFC", "006C7A", now: "D4ECEF")),
        "dschungel": (Palette("13230F", "A6E35A", now: "263C19"), Palette("F2F9E9", "3D6B12", now: "E0EBD4")),
        "einhorn": (Palette("2A1433", "FF8EE0", now: "462449"), Palette("FFF1FA", "A8158A", now: "F6DBEF")),
        "lava": (Palette("29130F", "FF8A4C", now: "452217"), Palette("FFF3EC", "B23A00", now: "F7E1D4")),
        "goth": (Palette("000000", "C9CED9", now: "1C1D1F"), Palette("000000", "C9CED9", now: "1C1D1F")),
    ]

    /** Python date.fromordinal / toordinal (R.D.: 1 = 1. Jänner 1). */
    private static let ordinal1970 = 719163
    static func fromOrdinal(_ rd: Int) -> Day { Day(epochDay: rd - ordinal1970) }
    static func toOrdinal(_ d: Day) -> Int { d.epochDay + ordinal1970 }

    // ------------------------------------------------------------------ Jüdischer Kalender
    private static let hebrewEpoch = -1373427   // R.D. des 1. Tischri 1

    private static func hebrewElapsedDays(_ y: Int) -> Int {
        let months = floorDiv(235 * y - 234, 19)
        let parts = 12084 + 13753 * months
        let days = 29 * months + floorDiv(parts, 25920)
        return floorMod(3 * (days + 1), 7) < 3 ? days + 1 : days
    }

    private static func hebrewNewYear(_ y: Int) -> Int {
        let ny0 = hebrewElapsedDays(y - 1), ny1 = hebrewElapsedDays(y), ny2 = hebrewElapsedDays(y + 1)
        let correction = ny2 - ny1 == 356 ? 2 : (ny1 - ny0 == 382 ? 1 : 0)
        return hebrewEpoch + ny1 + correction
    }

    private static func hebrewYearDays(_ y: Int) -> Int { hebrewNewYear(y + 1) - hebrewNewYear(y) }

    /** Erster Tag (25. Kislew) des Chanukka-Fests im Dezember (bzw. Ende November) dieses Jahres.
     *  Die erste Kerze brennt am Abend davor. */
    static func hanukkahFirstDay(_ gregYear: Int) -> Day {
        let y = gregYear + 3761                  // jüdisches Jahr, das im Herbst dieses Jahres beginnt
        let length = hebrewYearDays(y)
        let marheshvan = (length == 355 || length == 385) ? 30 : 29
        // 1. Tischri + 30 Tage Tischri + Marcheschwan + 24 Tage = 25. Kislew
        return fromOrdinal(hebrewNewYear(y) + 30 + marheshvan + 24)
    }

    // ------------------------------------------------------------------ Islamischer Kalender
    private static let islamicEpoch = 227015    // R.D. des 1. Muharram 1

    static func islamicToDate(_ year: Int, _ month: Int, _ day: Int) -> Day {
        let rd = day + 29 * (month - 1) + floorDiv(6 * month - 1, 11) + (year - 1) * 354 +
            floorDiv(3 + 11 * year, 30) + islamicEpoch - 1
        return fromOrdinal(rd)
    }

    /** Ein gregorianisches Jahr kann zwei Ramadan-Monate berühren. */
    private static func islamicYearsAround(_ gregYear: Int) -> [Int] {
        let approx = Int(Double(gregYear - 622) * 33 / 32.0) + 1
        return Array((approx - 2)..<(approx + 2))
    }

    /** (1. Ramadan, letzter Ramadan-Tag) für alle Ramadan-Monate, die dieses Jahr berühren. */
    static func ramadanRanges(_ gregYear: Int, _ offset: Int = 0) -> [(Day, Day)] {
        islamicYearsAround(gregYear).map { iy in
            (islamicToDate(iy, 9, 1).plus(offset), islamicToDate(iy, 10, 1).plus(offset - 1))
        }.filter { $0.0.year == gregYear || $0.1.year == gregYear }
    }

    /** Erster Tag des Zuckerfests (1. Schawwal) – gefeiert werden meist drei Tage. */
    static func eidAlFitrDays(_ gregYear: Int, _ offset: Int = 0) -> [Day] {
        islamicYearsAround(gregYear).map { islamicToDate($0, 10, 1).plus(offset) }.filter { $0.year == gregYear }
    }

    // ------------------------------------------------------------------ Christliche Zeiten

    /** n-ter Advent (1–4): der 4. Advent ist der Sonntag vor dem 25. Dezember. */
    static func adventSunday(_ year: Int, _ n: Int) -> Day {
        let xmas = Day(year, 12, 25)
        let w = xmas.weekday % 7
        let back = w == 0 ? 7 : w
        return xmas.minus(back).minus(7 * (4 - n))
    }

    /** Meteorologische Jahreszeit (Nordhalbkugel). */
    static func season(_ d: Day) -> String {
        switch d.month {
        case 12, 1, 2: return "winter"
        case 3, 4, 5: return "fruehling"
        case 6, 7, 8: return "sommer"
        default: return "herbst"
        }
    }

    // ------------------------------------------------------------------ Geburtstage

    /** "14.03." / "14.3" / "14.03.2014" → (Tag, Monat, Jahr oder 0), ungültig → nil. */
    static func parseBirthday(_ s: String?) -> (day: Int, month: Int, year: Int)? {
        let parts = (s ?? "").trimmed.replacingOccurrences(of: "-", with: ".").split(separator: ".").map { String($0).trimmed }
            .filter { !$0.isEmpty }
        guard parts.count >= 2, let d = Int(parts[0]), let m = Int(parts[1]) else { return nil }
        var y = 0
        if parts.count > 2 {
            guard let yy = Int(parts[2]) else { return nil }
            y = yy
        }
        guard Day.isValid(2000, m, d) else { return nil }   // 29.02. erlaubt
        return (d, m, y)
    }

    /** Namen der Kinder mit Geburtstag am Tag d. Am 28.02. feiern 29.02.-Kinder
     *  in Nicht-Schaltjahren mit. */
    static func birthdayToday(_ birthdays: [(String, String)], _ d: Day) -> [String] {
        var out: [String] = []
        for (name, spec) in birthdays {
            guard let b = parseBirthday(spec) else { continue }
            var hit = d.day == b.day && d.month == b.month
            if b.day == 29 && b.month == 2 && !Day.isLeap(d.year) { hit = d.day == 28 && d.month == 2 }
            if hit { out.append(name) }
        }
        return out
    }

    // ------------------------------------------------------------------ Aktives Design

    /** Aktives Design: Geburtstag > Silvester und Neujahr > gewähltes Fest > gewähltes Design. Feste gelten zu jedem Design. */
    static func themeFor(_ now: DateTime, _ settings: ThemeSettings, _ birthdays: [(String, String)] = []) -> ThemeState {
        let d = now.day
        let fest = settings.festival

        if !birthdayToday(birthdays, d).isEmpty { return ThemeState(key: "geburtstag", ornament: "geburtstag") }

        if (d.month == 12 && d.day == 31) || (d.month == 1 && d.day == 1) {   // Silvester und Neujahr: unabhängig vom Fest
            return ThemeState(key: "neujahr", ornament: "neujahr")
        }

        if fest == "weihnachten" {
            let ersterAdvent = adventSunday(d.year, 1)
            if d >= ersterAdvent && d < Day(d.year, 12, 24) {   // auch ein 1. Advent im November
                if let n = (1...4).first(where: { d == adventSunday(d.year, $0) }) {
                    return ThemeState(key: "weihnachten", ornament: "advent\(n)")   // Adventkranz nur am Adventsonntag
                }
                if d.month == 12 && d.day == 6 { return ThemeState(key: "weihnachten", ornament: "stiefel") }   // Nikolaus
                let tage = d.epochDay - ersterAdvent.epochDay
                return ThemeState(key: "weihnachten", ornament: adventMotive[tage % adventMotive.count])   // sonst jeden Tag ein anderes Bild
            }
            if (d.month == 12 && d.day >= 24) || (d.month == 1 && d.day <= 6) {
                // Krippe, Engel, Stern zu Dreikönig, sonst Christbaum
                let bild = d.month == 12 && d.day == 24 ? "krippe" : d.month == 12 && d.day == 26 ? "engel" : d.month == 1 && d.day == 6 ? "stern" : "weihnachten"
                return ThemeState(key: "weihnachten", ornament: bild)
            }
        }

        if fest == "chanukka" {
            for y in [d.year, d.year - 1] {
                let first = hanukkahFirstDay(y)
                let eve = first.minus(1)
                let lit = eve.days(to: d) + (now.hour >= 16 ? 1 : 0)
                if d >= eve && d <= first.plus(7) && lit >= 1 {
                    let n = min(8, lit)
                    return ThemeState(key: "chanukka", ornament: "chanukka\(n)", candles: n)
                }
            }
        }

        if fest == "ramadan" {
            let off = min(2, max(-2, settings.islamicOffset))
            for y in [d.year, d.year - 1] {
                for first in eidAlFitrDays(y, off) where d >= first && d <= first.plus(2) {
                    return ThemeState(key: "zuckerfest", ornament: zuckerfestMotive[first.days(to: d)])
                }
            }
            for y in [d.year, d.year - 1] {
                for (start, end) in ramadanRanges(y, off) where d >= start && d <= end {
                    return ThemeState(key: "ramadan", ornament: ramadanMotive[start.days(to: d) % ramadanMotive.count])   // jeden Tag ein anderes Bild
                }
            }
        }

        if settings.theme == "saisonal" {
            let s = season(d)
            return ThemeState(key: s, ornament: s)
        }
        return ThemeState(key: colorThemes.contains { $0.key == settings.theme } ? settings.theme : "standard")
    }

    /**
     * Nächster Zeitpunkt (heute), an dem sich das Design ohne Datumswechsel ändert: 16 Uhr während
     * Chanukka (ein weiteres Licht). Tageswechsel deckt Rules.nextChange ab. nil = keiner.
     */
    static func nextChange(_ now: DateTime, _ settings: ThemeSettings) -> DateTime? {
        if settings.festival != "chanukka" || now.hour >= 16 { return nil }
        let d = now.day
        for y in [d.year, d.year - 1] {
            let first = hanukkahFirstDay(y)
            if d >= first.minus(1) && d <= first.plus(7) { return d.at(16, 0) }
        }
        return nil
    }
}
