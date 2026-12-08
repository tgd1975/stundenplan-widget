import XCTest
@testable import StundenplanCore
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

/**
 * Sollverhalten des Abrufs (Konzept review.md, Inhalt 2, RF-2) gegen tools/mock_untis.py; die Fälle schaltet
 * /_config?fehler=… ein (Kopf des Mocks). Dieselben Fälle prüfen Linux (AbrufRobust), Android und Windows.
 * Läuft nur mit STUNDENPLAN_MOCK=http://127.0.0.1:8765.
 */
final class AbrufTests: XCTestCase {
    private let mock = ProcessInfo.processInfo.environment["STUNDENPLAN_MOCK"] ?? ""
    private let school = "gym-musterstadt"
    private let heute = Day(2026, 12, 7)   // ein Montag vor den Ferien des Mocks: nichts hängt vom Tag des Laufs ab
    private let rest = "rest/view/v1/"
    private var verlauf: [JSON] = []

    private func get(_ path: String) throws -> String { try Untis.http("GET", mock + path, [:]).1 }
    private func config(_ query: String) { _ = try? get("/_config?\(query)") }
    private func log() -> [JSON] { ((try? JSON.parse((try? get("/_log")) ?? "[]")) ?? []).arrayValue ?? [] }

    override func setUpWithError() throws {
        try XCTSkipIf(mock.isEmpty, "Mock-Server nicht angegeben (STUNDENPLAN_MOCK)")
        Untis.allowLocalHttp = true   // nur in den Tests: Mock-Server auf diesem Rechner (SI-5)
        config("reset=1")
    }

    override func tearDown() { if !mock.isEmpty { config("reset=1") } }

    @discardableResult
    private func abruf(_ user: String = "eltern", previous: AccountData? = nil) throws -> AccountData {
        config("heute=20261207")
        let n = log().count
        defer { verlauf = Array(log().dropFirst(n)) }
        return try Untis.fetchAccount(mock, school, user, "geheim", today: heute, previous: previous)
    }

    private func untisFehler(_ block: () throws -> Void) -> UntisError? {
        do { try block() } catch let e as UntisError { return e } catch {}
        return nil
    }

    private var anmeldungen: [String] { verlauf.map { $0.s("method") }.filter { $0 == "authenticate" || $0 == "logout" } }
    private func methoden(_ name: String) -> [JSON] { verlauf.filter { $0.s("method") == name } }
    private func pfade(_ ende: String) -> [JSON] { verlauf.filter { $0.s("path").hasSuffix(ende) } }

    // ------------------------------------------------------------------ 401

    func testNeuanmeldungEinmalJeSitzungAbmeldenUndNeuAnmelden() throws {
        config("fehler=\(rest)exams:401:1")
        let acc = try abruf()
        XCTAssertEqual(anmeldungen, ["authenticate", "logout", "authenticate", "logout"])
        XCTAssertEqual(acc.children.map { $0.errors }, [[:], [:]])
        XCTAssertEqual(acc.children[0].exams.count, 2)
    }

    func testDanachIst401EinFehlerDesBereichs() throws {
        config("fehler=\(rest)exams:401")
        let acc = try abruf()
        XCTAssertEqual(anmeldungen.filter { $0 == "authenticate" }.count, 2)   // nicht je Kind und Bereich eine weitere
        for cd in acc.children {
            XCTAssertTrue(cd.errors["exams"]?.hasPrefix("HTTP-Fehler 401") ?? false, "\(cd.errors)")
            XCTAssertEqual(Array(cd.errors.keys), ["exams"])
            XCTAssertFalse(cd.homework.isEmpty)
        }
        XCTAssertEqual(acc.error, "")
    }

    func testNeuanmeldungGescheitertIstEinFehlerDesZugangs() throws {
        config("fehler=\(rest)exams:401:1,authenticate:rpc-8504:-1:1")
        let e = untisFehler { try self.abruf() }
        XCTAssertEqual(e?.code, -8504)
        XCTAssertEqual(e?.account, true)
        XCTAssertEqual(anmeldungen, ["authenticate", "logout", "authenticate"])
    }

    // ------------------------------------------------------------------ Kinderliste

    func testKinderlisteOhneAntwortIstEinFehlerDesZugangs() throws {
        for art in ["abbruch", "503"] {
            config("reset=1")
            config("fehler=\(rest)timetable/menu:\(art)")
            let e = untisFehler { try self.abruf() }
            XCTAssertEqual(e?.connection, true, art)
            XCTAssertEqual(e?.account, false, art)
            XCTAssertEqual(anmeldungen, ["authenticate", "logout"], art)
        }
    }

    func testKinderliste401NachDerNeuanmeldungIstEinFehlerDesZugangs() throws {
        for fehler in ["\(rest)timetable/menu:401", "\(rest)timetable/menu:401,\(rest)app/data:401"] {
            config("reset=1")
            config("fehler=\(fehler)")
            let e = untisFehler { try self.abruf() }
            XCTAssertEqual(e?.code, 401, fehler)
            XCTAssertEqual(e?.account, true, fehler)
            XCTAssertEqual(anmeldungen, ["authenticate", "logout", "authenticate", "logout"], fehler)   // nur eine Neuanmeldung
        }
    }

    func testKinderlisteAbgesagtFaelltAufDieNaechsteQuelleZurueck() throws {
        config("fehler=\(rest)timetable/menu:403")
        XCTAssertEqual(try abruf().children.map { $0.child.name }, ["Max Muster", "Mia Muster"])
    }

    // ------------------------------------------------------------------ unerwartete Antworten

    func testBereichMitUnerwarteterAntwort() throws {
        config("fehler=rest/view/v1/classreg/homework/list:kaputt")
        let acc = try abruf()
        for cd in acc.children {
            XCTAssertEqual(cd.errors, ["homework": Untis.unexpectedText])
            XCTAssertEqual(cd.errorsReport, ["homework": "0: \(Untis.unexpectedText)"])
            XCTAssertTrue(!cd.lessons.isEmpty && !cd.exams.isEmpty)
        }
        XCTAssertEqual(acc.error, "")
    }

    func testBereichMitHtmlStattJson() throws {
        config("fehler=\(rest)exams:keinjson")
        let cd = try abruf().children[0]
        XCTAssertEqual(Array(cd.errors.keys), ["exams"])
        XCTAssertTrue(cd.errors["exams"]?.hasPrefix("Unerwartete Antwort") ?? false)
        XCTAssertFalse(cd.homework.isEmpty)
    }

    func testBereichMitTextStattListeImRpc() throws {
        config("fehler=getClassregEvents:kaputt")
        let cd = try abruf().children[0]
        XCTAssertEqual(Array(cd.errors.keys), ["classreg"])
        XCTAssertFalse(cd.lessons.isEmpty)
    }

    func testAusnahmeBeimAuslesenIstEinFehlerDesBereichs() throws {
        struct Boese: Error {}
        let (wert, fehler) = try Untis.guarded { () throws -> Int in throw Boese() }
        XCTAssertNil(wert)
        XCTAssertEqual(fehler?.message, Untis.unexpectedText)
        XCTAssertEqual(fehler?.report, "0: \(Untis.unexpectedText)")
        // ein Fehler des Zugangs geht weiter
        XCTAssertThrowsError(try Untis.guarded { () throws -> Int in throw UntisError(-8504, "x", account: true) })
    }

    func testUnmoeglicheTageZaehlenNicht() throws {
        config("ungueltigesDatum=1")
        let cd = try abruf("max").children[0]
        XCTAssertEqual(cd.errors, [:])
        XCTAssertEqual(cd.homework.count, 4)
        XCTAssertFalse(cd.lessons.contains { $0.date == 20261345 })
        let werte: [JSON] = ["2026-02-30", 20261345, "20261301", .double(.nan)]
        XCTAssertEqual(werte.map { Parse.date($0) }, [0, 0, 0, 0])
        XCTAssertEqual(Parse.date("2024-02-29"), 20240229)   // Schalttag
    }

    /** RFB-6: Zahlen ohne Grenzprüfung beendeten das Programm (Int64(d) ab 9,2·10¹⁸, NaN, Infinity). */
    func testGrosseZahlenBeendenDasProgrammNicht() throws {
        for d in [1e19, -1e19, Double.infinity, -Double.infinity, Double.nan, 1e300] {
            XCTAssertEqual(Parse.date(.double(d)), 0)
            _ = Parse.time(.double(d))
        }
        XCTAssertEqual(Parse.date(try JSON.parse("1e999")), 0)
        XCTAssertEqual(Parse.time(try JSON.parse("1e999")), 0)
        XCTAssertEqual(Parse.date(try JSON.parse("9223372036854775807")), 0)
        XCTAssertEqual(Parse.time(.double(745.9)), 745)
    }

    func testTiefVerschachteltesJsonIstEinFehlerKeinAbsturz() {
        let tief = String(repeating: "[", count: 100_000) + String(repeating: "]", count: 100_000)
        XCTAssertThrowsError(try JSON.parse(tief))
        let ok = String(repeating: "[", count: 500) + String(repeating: "]", count: 500)
        XCTAssertNoThrow(try JSON.parse(ok))
    }

    // ------------------------------------------------------------------ Verbindungsfehler im Bereich

    func testVerbindungsfehlerImBereichBehaeltDieLetztenDaten() throws {
        let gut = try abruf()
        let faelle = [("\(rest)exams", "abbruch", "exams"), ("rest/view/v1/classreg/homework/list", "503", "homework"),
                      ("getTimetable", "503", "timetable"), ("rest/view/v1/classreg/homework/list", "502", "homework")]
        for (ziel, art, bereich) in faelle {
            config("reset=1")
            config("fehler=\(ziel):\(art)")
            let acc = try abruf(previous: gut)
            for (neu, alt) in zip(acc.children, gut.children) {
                switch bereich {
                case "exams": XCTAssertEqual(neu.exams, alt.exams, ziel)
                case "homework": XCTAssertEqual(neu.homework, alt.homework, ziel)
                default: XCTAssertEqual(neu.lessons, alt.lessons, ziel)
                }
                XCTAssertEqual(Array(neu.errors.keys), [bereich], ziel)
                XCTAssertEqual(neu.child.classId, alt.child.classId)
                XCTAssertEqual(neu.child.className, alt.child.className)
            }
            let text = acc.children[0].errors[bereich] ?? ""
            XCTAssertTrue(text.hasPrefix("Keine Verbindung") || text.hasPrefix("HTTP-Fehler 50"), text)
            XCTAssertEqual(acc.error, "")
            // ohne letzte Daten: leer, dazu der Fehler (wie bisher)
            let leer = try abruf().children[0]
            switch bereich {
            case "exams": XCTAssertTrue(leer.exams.isEmpty)
            case "homework": XCTAssertTrue(leer.homework.isEmpty)
            default: XCTAssertTrue(leer.lessons.isEmpty)
            }
        }
    }

    func testKlassenbuchUndAbwesenheitenBleibenGetrenntErhalten() throws {
        let gut = try abruf()
        let arten = { (a: AccountData) in a.children[0].classreg.map { $0.kind }.sorted() }
        config("fehler=classreg/absences:abbruch")
        var acc = try abruf(previous: gut)
        XCTAssertEqual(arten(acc), arten(gut))
        XCTAssertEqual(Array(acc.children[0].errors.keys), ["absences"])
        config("reset=1")
        config("fehler=getClassregEvents:abbruch")
        acc = try abruf(previous: gut)
        XCTAssertEqual(arten(acc), arten(gut))
        XCTAssertEqual(Array(acc.children[0].errors.keys), ["classreg"])
    }

    func testAbsageDesServersLeertDenBereichWieBisher() throws {
        let gut = try abruf()
        config("fehler=classreg/absences:403")
        let cd = try abruf(previous: gut).children[0]
        XCTAssertEqual(Array(cd.errors.keys), ["absences"])
        XCTAssertEqual(cd.classreg.map { $0.kind }, ["entry", "entry"])   // die Abwesenheiten sind weg, nicht erhalten
    }

    // ------------------------------------------------------------------ Mitteilungen

    func testMitteilungenGescheitertNachrichtenDesTagesKommen() throws {
        config("messagesRest=403")
        let acc = try abruf("max")
        XCTAssertEqual(acc.messagesError, "Keine Berechtigung (von der Schule nicht freigegeben).")
        XCTAssertEqual(acc.messages.map { $0.kind }, ["news"])
    }

    func testNachrichtenDesTagesFehlenIstKeinFehler() throws {
        config("news=404")
        let acc = try abruf("max")
        XCTAssertEqual(acc.messagesError, "")
        XCTAssertEqual(acc.messages.map { $0.kind }, ["message", "message"])
    }

    func testBeideQuellenGescheitert() throws {
        config("messagesRest=403&news=403")
        let acc = try abruf("max")
        XCTAssertNotEqual(acc.messagesError, "")
        XCTAssertEqual(acc.messages, [])
    }

    func testMitteilungenOhneAntwortBehaltenDieLetzten() throws {
        let gut = try abruf("max")
        config("fehler=\(rest)messages:abbruch")
        let acc = try abruf("max", previous: gut)
        XCTAssertTrue(acc.messagesError.hasPrefix("Keine Verbindung"))
        XCTAssertEqual(acc.messages.filter { $0.kind == "message" }.map { $0.subject },
                       gut.messages.filter { $0.kind == "message" }.map { $0.subject })
        XCTAssertEqual(acc.messages.filter { $0.kind == "news" }.count, 1)   // frisch, nicht von gestern
    }

    // ------------------------------------------------------------------ Namen

    func testLeererNameWirdKindMitNummer() throws {
        config("namenLeer=1")
        let acc = try abruf()
        XCTAssertEqual(acc.children.map { $0.child.name }, ["Kind 1234", "Kind 1235"])
        XCTAssertEqual(Rules.firstName(acc.children[0].child.name), "Kind")
        XCTAssertEqual([Rules.firstName(""), Rules.firstName("Max Muster"), Rules.firstName("  Max  ")], ["", "Max", "Max"])
        // die Übersicht stürzt auch bei einem leeren Namen nicht ab
        let kinder = [ChildData(child: Child(id: 1, name: "")), ChildData(child: Child(id: 2, name: "  "))]
        XCTAssertEqual(Rules.overview(kinder, [], DateTime(Day(2026, 12, 7), 8, 0)), [])
    }

    // ------------------------------------------------------------------ Rückfälle

    func testHausuebungenRueckfallBei400403404405() throws {
        for status in [400, 403, 404, 405] {
            config("homeworkRest=\(status)")
            let cd = try abruf("max").children[0]
            XCTAssertEqual(cd.errors, [:], "\(status)")
            XCTAssertEqual(cd.homework.count, 4, "\(status)")
            XCTAssertFalse(pfade("api/homeworks/lessons").isEmpty, "\(status)")
        }
    }

    func testHausuebungenOhneRueckfallBei5xx() throws {
        config("homeworkRest=500")
        let cd = try abruf("max").children[0]
        XCTAssertTrue(cd.errors["homework"]?.hasPrefix("HTTP-Fehler 500") ?? false)
        XCTAssertTrue(pfade("api/homeworks/lessons").isEmpty)
    }

    func testZeitraumWirdBei7004Und8507Kleiner() throws {
        let spans = { self.methoden("getTimetable").map { $0.i("span") } }
        config("fehler=getTimetable:rpc-7004:1")
        XCTAssertFalse(try abruf("max").children[0].lessons.isEmpty)
        XCTAssertEqual(spans(), [13, 6])
        config("reset=1"); config("fehler=getTimetable:rpc-8507:2")
        XCTAssertFalse(try abruf("max").children[0].lessons.isEmpty)
        XCTAssertEqual(spans(), [13, 6, 2])
        config("reset=1"); config("fehler=getTimetable:rpc-7004")
        let cd = try abruf("max").children[0]
        XCTAssertEqual(spans(), [13, 6, 2, 0])
        XCTAssertTrue(cd.lessons.isEmpty && cd.errors.isEmpty)   // Ferien: kein Fehler
    }

    func testKlassenbuchOhneElementBei32602() throws {
        config("classregElement=0")
        let cd = try abruf("max").children[0]
        XCTAssertEqual(methoden("getClassregEvents").map { truthy($0["element"]) }, [true, false])
        XCTAssertEqual(cd.classreg.filter { $0.kind == "entry" }.count, 2)
        XCTAssertEqual(cd.errors, [:])
    }

    func testGeloeschteTestsBleibenWeg() throws {
        config("examsDeleted=1")
        let cd = try abruf("max").children[0]
        XCTAssertEqual(cd.exams.count, 2)
        XCTAssertFalse(cd.exams.contains { $0.name == "Gelöscht" })
    }

    func testKlassenbucheintraegeVorAbwesenheiten() throws {
        try abruf("max")
        let wege = verlauf.map { $0.s("method") == "getClassregEvents" ? "getClassregEvents" : $0.s("path") }
        XCTAssertLessThan(wege.firstIndex(of: "getClassregEvents") ?? Int.max, wege.firstIndex { $0.hasSuffix("absences/students") } ?? -1)
    }
}
