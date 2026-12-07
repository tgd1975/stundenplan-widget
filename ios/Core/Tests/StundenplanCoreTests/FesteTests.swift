import XCTest
@testable import StundenplanCore

/** Entspricht class Festivals in linux/test_stundenplan.py bzw. FesteTest.kt. */
final class FesteTests: XCTestCase {
    private let all = ThemeSettings(theme: "saisonal", festivals: Set(Feste.festivals))

    private func at(_ s: String, _ settings: ThemeSettings? = nil, _ bdays: [(String, String)] = []) -> ThemeState {
        Feste.themeFor(DateTime.parse(s)!, settings ?? all, bdays)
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
        XCTAssertEqual(Feste.ramadanRanges(2030).count, 2)   // Januar und Dezember 2030
        XCTAssertEqual(Feste.ramadanRanges(2026, 1)[0].0, Feste.ramadanRanges(2026)[0].0.plus(1))
    }

    func testAdvent() {
        XCTAssertEqual(Feste.adventSunday(2026, 1), Day(2026, 11, 29))
        XCTAssertEqual(Feste.adventSunday(2026, 4), Day(2026, 12, 20))
        XCTAssertEqual(Feste.adventSunday(2027, 4), Day(2027, 12, 19))   // 25.12.2027 ist ein Samstag
        XCTAssertEqual(Feste.adventSunday(2022, 4), Day(2022, 12, 18))   // 25.12.2022 ist ein Sonntag
    }

    func testPriorities() {
        XCTAssertEqual(at("2026-12-24 10:00", ThemeSettings()).key, "standard")
        XCTAssertEqual(at("2026-12-06 10:00").key, "chanukka"); XCTAssertEqual(at("2026-12-06 10:00").candles, 2)
        XCTAssertEqual(at("2026-12-04 15:00").key, "weihnachten")          // Chanukka erst ab dem Abend
        XCTAssertEqual(at("2026-12-04 17:00").candles, 1)
        XCTAssertEqual(at("2026-12-04 17:00").ornament, "chanukka1")
        XCTAssertEqual(at("2026-12-04 17:00").greeting, "Chag Chanukka sameach – 1. Licht")
        XCTAssertEqual(at("2026-12-12 20:00").candles, 8)                    // letzter Tag, nicht mehr als 8
        XCTAssertEqual(at("2027-12-25 10:00").key, "weihnachten")           // Weihnachtstage vor Chanukka
        XCTAssertEqual(at("2027-12-29 10:00").key, "chanukka")
        XCTAssertEqual(at("2027-03-10 10:00").key, "zuckerfest")
        XCTAssertEqual(at("2027-02-20 10:00").key, "ramadan")
        XCTAssertEqual(at("2027-02-20 10:00", ThemeSettings(theme: "saisonal", festivals: ["weihnachten"])).key, "winter")
        XCTAssertEqual(at("2027-10-01 10:00").key, "herbst"); XCTAssertEqual(at("2027-07-01 10:00").key, "sommer")
        let b = at("2026-12-06 10:00", nil, [("Mia Muster", "06.12.2015")])
        XCTAssertEqual(b.key, "geburtstag"); XCTAssertEqual(b.greeting, "Alles Gute zum 11. Geburtstag, Mia!")
        let two = at("2026-12-06 10:00", nil, [("Mia Muster", "6.12.2015"), ("Max Muster", "06.12.")])
        XCTAssertEqual(two.greeting, "Alles Gute zum Geburtstag, Mia und Max!")
    }

    func testAdventGreetings() {
        let x = ThemeSettings(theme: "saisonal", festivals: ["weihnachten"])
        XCTAssertEqual(at("2026-12-06 10:00", x).greeting, "2. Advent")
        XCTAssertEqual(at("2026-12-28 10:00", x).greeting, "Schöne Feiertage")
        XCTAssertEqual(at("2027-01-02 10:00", x).greeting, "Frohes neues Jahr!")
        XCTAssertEqual(at("2027-01-05 10:00", x).key, "weihnachten"); XCTAssertEqual(at("2027-01-05 10:00", x).greeting, "")
        XCTAssertEqual(at("2027-01-07 10:00", x).key, "winter")
        XCTAssertEqual(at("2026-11-28 10:00", x).key, "herbst")
    }

    func testBirthdayFormats() {
        XCTAssertTrue(Feste.parseBirthday("6.12")! == (6, 12, 0))
        XCTAssertTrue(Feste.parseBirthday("14.03.2014")! == (14, 3, 2014))
        XCTAssertNil(Feste.parseBirthday("31.02."))
        XCTAssertNil(Feste.parseBirthday(""))
        let leo = Feste.birthdayToday([("Leo", "29.02.2016")], Day(2027, 2, 28))
        XCTAssertEqual(leo.map { $0.0 }, ["Leo"]); XCTAssertEqual(leo.map { $0.1 }, [11])
        XCTAssertTrue(Feste.birthdayToday([("Leo", "29.02.2016")], Day(2028, 2, 28)).isEmpty)
    }

    func testNextChangeAt16DuringHanukkah() {
        XCTAssertEqual(Feste.nextChange(DateTime(2026, 12, 4, 9, 0), all), DateTime(2026, 12, 4, 16, 0))
        XCTAssertNil(Feste.nextChange(DateTime(2026, 12, 4, 17, 0), all))
        XCTAssertNil(Feste.nextChange(DateTime(2026, 11, 20, 9, 0), all))
        XCTAssertNil(Feste.nextChange(DateTime(2026, 12, 4, 9, 0), ThemeSettings(theme: "saisonal", festivals: ["weihnachten"])))
    }

    func testPalettesComplete() {
        for k in ["standard", "winter", "fruehling", "sommer", "herbst", "weihnachten", "chanukka", "ramadan", "zuckerfest", "geburtstag"] {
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
