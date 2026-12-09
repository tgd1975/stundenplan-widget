import XCTest
@testable import StundenplanCore

/** Entspricht class Festivals in linux/test_stundenplan.py bzw. FesteTest.kt. */
final class FesteTests: XCTestCase {
    private let xmas = ThemeSettings(theme: "saisonal", festival: "weihnachten")
    private let hanu = ThemeSettings(theme: "saisonal", festival: "chanukka")
    private let ram = ThemeSettings(theme: "saisonal", festival: "ramadan")

    private func at(_ s: String, _ settings: ThemeSettings, _ bdays: [(String, String)] = []) -> ThemeState {
        Feste.themeFor(DateTime.parse(s)!, settings, bdays)
    }

    func testOrdinalLikePython() {
        XCTAssertEqual(Feste.fromOrdinal(1), Day(1, 1, 1))
        XCTAssertEqual(Feste.toOrdinal(Feste.fromOrdinal(738_000)), 738_000)
    }

    func testRamadanEidCloseToObserved() {   // tabellarisch: ±1 Tag zur Beobachtung
        let observed = [2024: ("2024-03-11", "2024-04-10"), 2025: ("2025-03-01", "2025-03-30"), 2026: ("2026-02-18", "2026-03-20")]
        for (y, re) in observed {
            let start = Feste.ramadanRanges(y)[0].0
            let eid = Feste.eidAlFitrDays(y)[0]
            XCTAssertLessThanOrEqual(abs(Day.parse(re.0)!.days(to: start)), 1)
            XCTAssertLessThanOrEqual(abs(Day.parse(re.1)!.days(to: eid)), 1)
        }
        XCTAssertEqual(Feste.ramadanRanges(2030).count, 2)   // Jänner und Dezember 2030
        XCTAssertEqual(Feste.ramadanRanges(2026, 1)[0].0, Feste.ramadanRanges(2026)[0].0.plus(1))
    }

    func testOneFestival() {   // Geburtstag > gewähltes Fest > Jahreszeit
        XCTAssertEqual(at("2026-12-24 10:00", ThemeSettings()).key, "standard")
        XCTAssertEqual(at("2026-12-24 10:00", ThemeSettings(theme: "saisonal")).key, "winter")   // kein Fest gewählt
        XCTAssertEqual(at("2026-12-06 10:00", hanu).key, "chanukka"); XCTAssertEqual(at("2026-12-06 10:00", hanu).candles, 3)   // ganztägig
        XCTAssertEqual(at("2026-12-03 23:59", hanu).key, "winter")          // davor nichts
        XCTAssertEqual(at("2026-12-04 00:00", hanu).candles, 1)             // ab Mitternacht
        XCTAssertEqual(at("2026-12-04 15:00", hanu).ornament, "chanukka1")
        XCTAssertEqual(at("2026-12-12 20:00", hanu).candles, 8)                    // letzter Tag, nicht mehr als 8
        XCTAssertEqual(at("2026-12-24 10:00", hanu).key, "winter")          // kein Weihnachten bei Chanukka
        XCTAssertEqual(at("2027-12-25 10:00", hanu).key, "chanukka")
        XCTAssertEqual(at("2027-12-25 10:00", xmas).key, "weihnachten")
        XCTAssertEqual(at("2026-12-06 10:00", xmas).ornament, "advent2")  // kein Chanukka bei Weihnachten
        XCTAssertEqual(at("2027-03-10 10:00", ram).key, "zuckerfest")
        XCTAssertEqual(at("2027-02-20 10:00", ram).key, "ramadan")
        XCTAssertEqual(at("2031-01-03 10:00", ram).key, "ramadan")
        XCTAssertEqual(at("2030-12-24 10:00", ram).key, "winter")
        XCTAssertEqual(at("2027-02-20 10:00", xmas).key, "winter")
        XCTAssertEqual(at("2027-10-01 10:00", xmas).key, "herbst"); XCTAssertEqual(at("2027-07-01 10:00", xmas).key, "sommer")
        let b = at("2026-12-06 10:00", hanu, [("Mia Muster", "06.12.")])
        XCTAssertEqual(b.key, "geburtstag"); XCTAssertEqual(b.ornament, "geburtstag")
        let two = at("2026-12-06 10:00", hanu, [("Mia Muster", "6.12."), ("Max Muster", "06.12.")])
        XCTAssertEqual(two.key, "geburtstag")
    }

    func testFestivalFromOldList() throws {
        XCTAssertEqual(Feste.festivalFromList(["chanukka", "weihnachten"]), "chanukka")
        XCTAssertEqual(Feste.festivalFromList(["zuckerfest"]), "ramadan")
        XCTAssertEqual(Feste.festivalFromList([]), "")
        XCTAssertEqual(Feste.festivalFromList(["ostern"]), "")
        // gespeicherte Einstellungen bis 2.0.0-beta: "festivals" als Liste
        let old = try JSONDecoder().decode(ThemeSettings.self, from: Data(#"{"theme":"saisonal","festivals":["zuckerfest"],"islamicOffset":1}"#.utf8))
        XCTAssertEqual(old, ThemeSettings(theme: "saisonal", festival: "ramadan", islamicOffset: 1))
        let round = try JSONDecoder().decode(ThemeSettings.self, from: JSONEncoder().encode(hanu))
        XCTAssertEqual(round, hanu)
    }

    func testBirthdayFormats() {
        XCTAssertTrue(Feste.parseBirthday("6.12")! == (6, 12, 0))
        XCTAssertTrue(Feste.parseBirthday(MockDaten.geburtstag(1234))! == (14, 3, 2012))   // Max, aus dem Mock
        XCTAssertNil(Feste.parseBirthday("31.02."))
        XCTAssertNil(Feste.parseBirthday(""))
        // Schalttag: Name aus STUDENTS, Datum aus tools/mock_untis.py (fiktiv, SI-7)
        let mia = Feste.birthdayToday([("Mia", MockDaten.schalttag)], Day(2027, 2, 28))
        XCTAssertEqual(mia, ["Mia"])
        XCTAssertTrue(Feste.birthdayToday([("Mia", MockDaten.schalttag)], Day(2028, 2, 28)).isEmpty)
        XCTAssertEqual(Feste.birthdayToday([("Mia", MockDaten.schalttag)], Day(2028, 2, 29)), ["Mia"])
    }

    /// Tageswechsel um Mitternacht: Lichter = min(8, Tage seit dem Tag des 1. Abends + 1), 0–24 Uhr; Silvester und Neujahr gehen vor.
    func testHanukkahAllDay() {
        for y in [2026, 2027, 2035] {
            let eve = Feste.hanukkahFirstDay(y).minus(1)
            for k in -2...11 {
                let d = eve.plus(k)
                let neujahr = (d.month == 12 && d.day == 31) || (d.month == 1 && d.day == 1)
                let soll = (k < 0 || k > 8) ? 0 : min(8, k + 1)
                for uhr in ["00:00", "07:30", "15:59", "16:00", "23:59"] {
                    let t = at("\(d) \(uhr)", hanu)
                    if soll > 0 && neujahr { XCTAssertEqual(t.key, "neujahr", "\(d) \(uhr)") }
                    else if soll > 0 { XCTAssertEqual(t.ornament, "chanukka\(soll)", "\(d) \(uhr)"); XCTAssertEqual(t.candles, soll) }
                    else { XCTAssertNotEqual(t.key, "chanukka", "\(d) \(uhr)") }
                }
            }
        }
        func lichter(_ tage: [String]) -> [Int] { tage.map { at("\($0) 12:00", hanu).candles } }
        XCTAssertEqual(lichter((4...12).map { "2026-12-" + ($0 < 10 ? "0\($0)" : "\($0)") }), [1, 2, 3, 4, 5, 6, 7, 8, 8])
        XCTAssertEqual(lichter((24...30).map { "2027-12-\($0)" }), [1, 2, 3, 4, 5, 6, 7])   // 2027/28: dann Feuerwerk
        XCTAssertEqual(["2027-12-31", "2028-01-01", "2028-01-02"].map { at("\($0) 12:00", hanu).key }, ["neujahr", "neujahr", "winter"])
        XCTAssertEqual(lichter((25...30).map { "2035-12-\($0)" }), [1, 2, 3, 4, 5, 6])   // 2035/36
        XCTAssertEqual(["2035-12-31", "2036-01-01", "2036-01-02", "2036-01-03"].map { at("\($0) 12:00", hanu).key }, ["neujahr", "neujahr", "chanukka", "winter"])
        XCTAssertEqual(at("2036-01-02 00:00", hanu).candles, 8)
    }

    func testFestivalsApplyToEveryDesign() {   // an anderen Tagen gilt das Design
        for key in ["standard"] + Feste.colorThemes.map({ $0.key }) {
            let fest = ThemeSettings(theme: key, festival: "weihnachten")
            XCTAssertEqual(at("2026-12-24 10:00", fest).key, "weihnachten")
            XCTAssertEqual(at("2026-12-24 10:00", fest).ornament, "krippe")
            XCTAssertEqual(at("2026-11-09 10:00", fest).key, key)
            XCTAssertEqual(at("2026-11-09 10:00", fest).ornament, "")
            XCTAssertNotNil(Feste.palettes[key], key)
        }
        XCTAssertEqual(at("2026-11-09 10:00", ThemeSettings(theme: "gibtsnicht")).key, "standard")
    }

    func testPalettesComplete() {
        for k in ["standard", "winter", "fruehling", "sommer", "herbst", "weihnachten", "chanukka", "ramadan", "zuckerfest", "geburtstag", "neujahr"] {
            XCTAssertNotNil(Feste.palettes[k], k)
        }
        XCTAssertEqual(ThemeState(key: "standard").palette(dark: true).accentRGB, 0x8EA0FF)   // TD-20: Heft & Marker
        XCTAssertEqual(ThemeState(key: "standard").palette(dark: false).bgRGB, 0xFBFAF6)
    }

    /** Die App bündelt assets/decor (alle PNGs) (ios/project.yml) – alle Namen müssen dort liegen. */
    func testAllOrnamentsExist() {
        for n in Feste.ornaments {
            XCTAssertTrue(FileManager.default.fileExists(atPath: repoRoot.appendingPathComponent("assets/decor/\(n).png").path), n)
        }
    }
}
