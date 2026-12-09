import XCTest
@testable import StundenplanCore

/** SI-5: nur HTTPS – beim Speichern und vor jedem Abruf. */
final class HttpsTests: StoreTestCase {
    func testHttpIsRejected() throws {
        for server in ["http://\(MockDaten.server)", "HTTP://\(MockDaten.server)/WebUntis/?school=x", "ftp://\(MockDaten.server)",
                       "http://127.0.0.1:8765", ""] {
            XCTAssertThrowsError(try ServerRule.check(server), server)
            XCTAssertThrowsError(try store.saveAccount(account(server: server), password: "x"), server)
        }
        XCTAssertEqual(secrets.items, [:])
        XCTAssertEqual(try files(), [])
    }

    func testHttpsIsAccepted() throws {
        XCTAssertNoThrow(try ServerRule.check(MockDaten.server))
        XCTAssertNoThrow(try ServerRule.check("https://\(MockDaten.server)/WebUntis/?school=x"))
    }

    /** Der Mock auf dem eigenen Rechner nur mit dem Schalter, den nur Tests setzen. */
    func testMockOnlyWithTestSwitch() throws {
        XCTAssertThrowsError(try ServerRule.check("http://127.0.0.1:8765"))
        Untis.allowLocalHttp = true
        XCTAssertNoThrow(try ServerRule.check("http://127.0.0.1:8765"))
        XCTAssertThrowsError(try ServerRule.check("http://\(MockDaten.server)"))
    }

    /** Auch eine von Hand geänderte config.json führt nicht zu einer Anmeldung über http. */
    func testNoFetchOverHttp() throws {
        try store.updateConfig { $0.accounts = [self.account(server: "http://\(MockDaten.server)")] }
        secrets.items = ["a1": "x"]
        var calls = 0
        let refresher = Refresher(store: store) { _, _, _ in calls += 1; return AccountData() }
        refresher.run(force: true)
        XCTAssertEqual(calls, 0)
        XCTAssertEqual(secrets.reads, 0)
        XCTAssertTrue(store.loadData(account(server: "http://\(MockDaten.server)")).error.contains("https://"))
    }
}
