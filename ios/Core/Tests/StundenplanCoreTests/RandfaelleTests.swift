import XCTest
@testable import StundenplanCore

/** Randfälle des Datenkerns (GU-11): beschädigte Antworten, Grenzen und Vorgaben – jeweils mit festem Ergebnis. */
final class RandfaelleTests: XCTestCase {
    // MARK: JSON lesen

    func testMalformedJSONIsRefused() {
        for text in ["", "{", "{\"a\"", "{\"a\":", "{\"a\":1", "{\"a\":1 \"b\":2}", "{\"a\" 1}", "{1:2}", "[", "[1", "[1 2]",
                     "[1,", "\"abc", "\"\\x\"", "\"\\u12\"", "tru", "1 2", "{\"a\":1}x", "nul", "[1,]x"] {
            XCTAssertThrowsError(try JSON.parse(text), text)
        }
    }

    func testNestingBeyondTheLimitIsRefused() {
        let tief = String(repeating: "[", count: JSONReader.maxDepth + 5) + String(repeating: "]", count: JSONReader.maxDepth + 5)
        XCTAssertThrowsError(try JSON.parse(tief))
        let tiefObjekt = String(repeating: "{\"a\":", count: JSONReader.maxDepth + 5) + "1" + String(repeating: "}", count: JSONReader.maxDepth + 5)
        XCTAssertThrowsError(try JSON.parse(tiefObjekt))
        let erlaubt = String(repeating: "[", count: 50) + String(repeating: "]", count: 50)
        XCTAssertNoThrow(try JSON.parse(erlaubt))
    }

    func testSurrogatePairsBecomeOneCharacter() throws {
        XCTAssertEqual(try JSON.parse("\"\\ud83d\\ude00\""), .string("\u{1F600}"))
        // ein einzelnes oberes Halbzeichen, danach etwas anderes: Ersatzzeichen, der Rest bleibt
        XCTAssertEqual(try JSON.parse("\"\\ud83dx\""), .string("\u{FFFD}x"))
        XCTAssertEqual(try JSON.parse("\"\\ud83d\\u0041\""), .string("\u{FFFD}A"))
    }

    func testEmptyContainersAndLiterals() throws {
        XCTAssertEqual(try JSON.parse("[]").arrayValue?.count, 0)
        XCTAssertEqual(try JSON.parse("{}").objectValue?.count, 0)
        let literal: JSON = ["a": [1, true, nil, "x"]]
        XCTAssertEqual(try JSON.parse(literal.serialized), literal)
    }

    // MARK: Werte umwandeln

    func testAsStrKeepsFractionsAndDropsZeros() {
        XCTAssertEqual(asStr(.double(1.5)), "1.5")
        XCTAssertEqual(asStr(.double(3.0)), "3")
        XCTAssertEqual(asStr(.double(1e300)), String(1e300))
        XCTAssertEqual(asStr(.bool(true)), "true")
        XCTAssertEqual(asStr(.bool(false)), "false")
        XCTAssertEqual(asStr(nil), "")
        XCTAssertEqual(asStr(.null), "")
        XCTAssertEqual(asStr(.array([.int(1)])), "[1]")
    }

    func testAsLongFromTextAndLimits() {
        XCTAssertEqual(asLong(.string(" 42 ")), 42)
        XCTAssertEqual(asLong(.string("3.7")), 3)
        XCTAssertEqual(asLong(.string("1e30")), 0)
        XCTAssertEqual(asLong(.string("abc")), 0)
        XCTAssertEqual(asLong(.double(.infinity)), 0)
        XCTAssertEqual(asLong(.double(2.9)), 2)
        XCTAssertEqual(asLong(.bool(true)), 1)
        XCTAssertEqual(asLong(.array([])), 0)
        XCTAssertEqual(asLong(nil), 0)
    }

    // MARK: Einstellungen

    func testBasicConfigDerivedValues() {
        var cfg = BasicConfig()
        XCTAssertFalse(cfg.isComplete)
        cfg.accounts = [Account(id: "a1", server: "s.example", school: "x", user: ""), Account(id: "a2", server: "s.example", school: "x", user: "max")]
        XCTAssertEqual(cfg.complete.map { $0.id }, ["a2"])
        XCTAssertTrue(cfg.isComplete)
        cfg.shortNames = true
        cfg.showTeacher = false
        cfg.birthdays = ["a2:1": "05.03."]
        cfg.theme.theme = "standard"
        XCTAssertEqual(cfg.display, Display(shortNames: true, showTeacher: false))
        XCTAssertEqual(cfg.look, Look(theme: cfg.theme, birthdays: ["a2:1": "05.03."]))
        XCTAssertNil(cfg.account(nil))
        XCTAssertNil(cfg.account("gibt-es-nicht"))
        XCTAssertEqual(cfg.account("a2")?.user, "max")
    }

    // MARK: Nächste Stunde: leere Vorgaben

    func testEmptyNextRowAndViewHaveNothingToShow() {
        let row = NextRow(key: "pause")
        XCTAssertEqual([row.label, row.subject, row.teacher, row.room, row.sign, row.change, row.when], Array(repeating: "", count: 7))
        XCTAssertFalse(row.strike)
        XCTAssertEqual(row.roomAccent, .none)
        XCTAssertEqual([row.date, row.start, row.end], [0, 0, 0])
        let view = NextView(state: .none)
        XCTAssertTrue(view.rows.isEmpty)
        XCTAssertEqual(view.stand, "")
        XCTAssertFalse(view.standOld)
        XCTAssertEqual(view.head, "")
    }

    // MARK: Dateien

    func testUnreadableStoreErrorsHaveTheirFixedTexts() {
        XCTAssertEqual(UnreadableStoreError().errorDescription, Texte.einstUnlesbarJetzt)
        XCTAssertEqual(StoreUnavailableError().errorDescription, Texte.einstSpeicherNichtVerfuegbar)
    }

    func testSetAsideGivesUpAfterTwentyCopies() throws {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent("apple-test-\(UUID().uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: dir) }
        let file = dir.appendingPathComponent("config.json")
        for n in 1...20 { try Data("kopie".utf8).write(to: SafeFile.asideURL(file, number: n)) }
        try Data("kaputt".utf8).write(to: file)
        XCTAssertNil(SafeFile.setAside(file))
        XCTAssertEqual(try String(contentsOf: file, encoding: .utf8), "kaputt")   // nichts überschrieben
        XCTAssertEqual(SafeFile.asideFiles(of: file).count, 20)
    }
}
