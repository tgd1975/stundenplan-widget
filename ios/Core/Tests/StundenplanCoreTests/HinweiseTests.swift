import XCTest
@testable import StundenplanCore

/** Hinweise nach RFE-2: überall dieselben wie auf Android und Windows. */
final class HinweiseTests: XCTestCase {
    func testKeineBerechtigungMitHinweisZurKlasse() {
        XCTAssertEqual(Untis.rpcText(-8509), "Keine Berechtigung. Ggf. beim Zugang eine Klasse eintragen.")
        // in der Schulsuche und im festen Text des Berichts ohne Hinweis
        XCTAssertEqual(Untis.rpcErrors[-8509], "Keine Berechtigung.")
        let err = Untis.rpcError(.object(["code": .int(-8509)]))
        XCTAssertEqual(err.message, "Keine Berechtigung. Ggf. beim Zugang eine Klasse eintragen.")
        XCTAssertEqual(err.fixed, "Keine Berechtigung.")
    }

    func testKeinJsonMitHinweisZurServerAdresse() {
        XCTAssertThrowsError(try Untis.json("<html>", "rpc:getTimetable")) {
            let e = $0 as? UntisError
            XCTAssertEqual(e?.message, "Unerwartete Antwort (rpc:getTimetable) – kein JSON. Server-Adresse prüfen.")
            XCTAssertEqual(e?.fixed, "Unerwartete Antwort – kein JSON.")
        }
    }
}
