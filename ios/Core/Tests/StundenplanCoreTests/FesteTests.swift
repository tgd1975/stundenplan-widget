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

    func testHanukkahDates() {   // erster Tag (25. Kislew); bekannte Termine
        let want = [2023: "2023-12-08", 2024: "2024-12-26", 2025: "2025-12-15", 2026: "2026-12-05",
                    2027: "2027-12-25", 2028: "2028-12-13", 2029: "2029-12-02", 2030: "2030-12-21"]
        for (y, d) in want { XCTAssertEqual(Feste.hanukkahFirstDay(y).description, d) }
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

    func testAdvent() {
        XCTAssertEqual(Feste.adventSunday(2026, 1), Day(2026, 11, 29))
        XCTAssertEqual(Feste.adventSunday(2026, 4), Day(2026, 12, 20))
        XCTAssertEqual(Feste.adventSunday(2027, 4), Day(2027, 12, 19))   // 25.12.2027 ist ein Samstag
        XCTAssertEqual(Feste.adventSunday(2022, 4), Day(2022, 12, 18))   // 25.12.2022 ist ein Sonntag
    }

    func testOneFestival() {   // Geburtstag > gewähltes Fest > Jahreszeit
        XCTAssertEqual(at("2026-12-24 10:00", ThemeSettings()).key, "standard")
        XCTAssertEqual(at("2026-12-24 10:00", ThemeSettings(theme: "saisonal")).key, "winter")   // kein Fest gewählt
        XCTAssertEqual(at("2026-12-06 10:00", hanu).key, "chanukka"); XCTAssertEqual(at("2026-12-06 10:00", hanu).candles, 2)
        XCTAssertEqual(at("2026-12-04 15:00", hanu).key, "winter")          // Chanukka erst ab dem Abend
        XCTAssertEqual(at("2026-12-04 17:00", hanu).candles, 1)
        XCTAssertEqual(at("2026-12-04 17:00", hanu).ornament, "chanukka1")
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

    func testAdventAndChristmas() {   // nur Farben und Bild, kein Text
        let x = xmas
        XCTAssertEqual(["11-29", "12-05", "12-06", "12-23", "12-24", "12-25", "12-26", "12-28"].map { at("2026-\($0) 10:00", x).ornament },   // Kranz nur am Adventsonntag, sonst Tagesbild, dann Krippe, Baum, Engel
                       ["advent1", "strohstern", "advent2", "geschenk", "krippe", "weihnachten", "engel", "weihnachten"])
        XCTAssertEqual(at("2026-12-06 10:00", x).key, "weihnachten"); XCTAssertEqual(at("2028-12-24 10:00", x).ornament, "krippe")
        XCTAssertEqual(["2026-12-30", "2027-01-03", "2027-01-06"].map { at("\($0) 10:00", x).ornament }, ["weihnachten", "weihnachten", "stern"])   // dazwischen Silvester und Neujahr
        XCTAssertEqual(at("2027-01-07 10:00", x).key, "winter")
        XCTAssertEqual(at("2026-11-28 10:00", x).key, "herbst")
        XCTAssertEqual(at("2026-11-30 10:00", x).ornament, "schneemann")   // 1. Advent im November, Tag danach
    }

    func testAdventDailyImages() {
        let x = xmas
        XCTAssertEqual(["2026-11-29", "2026-11-30", "2026-12-06", "2026-12-07", "2026-12-13", "2026-12-15", "2026-12-20", "2026-12-22", "2026-12-23"].map { at("\($0) 10:00", x).ornament },
                       ["advent1", "schneemann", "advent2", "schlitten", "advent3", "vanillekipferl", "advent4", "schneemann", "geschenk"])
        XCTAssertEqual(at("2026-12-05 10:00", x).ornament, "strohstern")
        XCTAssertEqual(at("2027-12-06 10:00", x).ornament, "stiefel")   // Nikolaus (Montag), kein Adventsonntag
        XCTAssertEqual(at("2026-12-06 10:00", x).ornament, "advent2")   // Nikolaus am Adventsonntag: Kranz
        XCTAssertEqual(at("2028-12-24 10:00", x).ornament, "krippe")    // 4. Advent = Heiligabend
        XCTAssertEqual(at("2028-12-23 10:00", x).ornament, "stechpalme")
        XCTAssertEqual(at("2028-12-03 10:00", x).ornament, "advent1")
        for y in 2026...2029 {   // jeden Tag ein anderes Bild
            let first = Feste.adventSunday(y, 1)
            let n = Day(y, 12, 23).epochDay - first.epochDay
            let names = (0...n).map { at("\(first.plus($0)) 10:00", x).ornament }
            for i in 1..<names.count { XCTAssertNotEqual(names[i], names[i - 1], "\(y) \(names)") }
        }
    }

    func testNewYearWithoutFestival() {   // Geburtstag > Silvester und Neujahr > gewähltes Fest > Jahreszeit
        for s in [xmas, hanu, ram, ThemeSettings(theme: "saisonal")] {
            let n = at("2031-01-01 10:00", s)   // 2031: Ramadan am 1.1.
            XCTAssertEqual(n.key, "neujahr"); XCTAssertEqual(n.ornament, "neujahr")
            XCTAssertEqual(["2026-12-31 00:00", "2027-01-01 23:59"].map { at($0, s).key }, ["neujahr", "neujahr"])
            XCTAssertNotEqual(at("2027-01-02 00:00", s).key, "neujahr")   // am 2. Jänner gilt wieder das gewählte Fest
        }
        XCTAssertEqual(at("2027-01-01 10:00", ThemeSettings()).key, "neujahr")   // auch zum Standard
        XCTAssertEqual(at("2027-01-02 10:00", xmas).key, "weihnachten"); XCTAssertEqual(at("2027-01-02 10:00", xmas).ornament, "weihnachten")   // 2. Jänner: Weihnachten, kein Feuerwerk
        XCTAssertNotEqual(at("2027-01-02 10:00", ThemeSettings()).key, "neujahr")   // ohne Fest kein Feuerwerk mehr
        XCTAssertEqual(["2036-01-01 10:00", "2036-01-02 10:00"].map { at($0, hanu).key }, ["neujahr", "chanukka"])   // 2035/36: 8. Licht am 2.1. wieder da
        XCTAssertEqual(at("2027-01-03 10:00", hanu).key, "winter")
        XCTAssertEqual(at("2027-12-30 10:00", hanu).key, "chanukka")   // 2027/28: 8. Licht am 1.1. weicht Neujahr
        XCTAssertEqual(at("2027-01-01 10:00", xmas, [("Mia Muster", MockDaten.geburtstag(1235))]).key, "geburtstag")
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

    func testNextChangeAt16DuringHanukkah() {
        XCTAssertEqual(Feste.nextChange(DateTime(2026, 12, 4, 9, 0), hanu), DateTime(2026, 12, 4, 16, 0))
        XCTAssertNil(Feste.nextChange(DateTime(2026, 12, 4, 17, 0), hanu))
        XCTAssertNil(Feste.nextChange(DateTime(2026, 11, 20, 9, 0), hanu))
        XCTAssertNil(Feste.nextChange(DateTime(2026, 12, 4, 9, 0), xmas))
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
        XCTAssertEqual(ThemeState(key: "standard").palette(dark: true).accentRGB, 0x5CA0FF)
        XCTAssertEqual(ThemeState(key: "standard").palette(dark: false).bgRGB, 0xFCFCFE)
    }

    /** Die App bündelt assets/decor (alle PNGs) (ios/project.yml) – alle Namen müssen dort liegen. */
    func testAllOrnamentsExist() {
        for n in Feste.ornaments {
            XCTAssertTrue(FileManager.default.fileExists(atPath: repoRoot.appendingPathComponent("assets/decor/\(n).png").path), n)
        }
    }
}
