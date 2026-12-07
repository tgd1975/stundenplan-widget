import XCTest
@testable import StundenplanMac

/** SI-5: nur HTTPS – beim Speichern und vor jedem Abruf. */
final class HttpsTests: StoreTestCase {
    func testHttpIsRejected() throws {
        for server in ["http://schule.example", "HTTP://schule.example/WebUntis/?school=x", "ftp://schule.example",
                       "http://127.0.0.1:8765", ""] {
            XCTAssertThrowsError(try ServerRule.check(server), server)
            XCTAssertThrowsError(try store.saveAccount(account(server: server), password: "x"), server)
        }
        XCTAssertEqual(secrets.items, [:])
        XCTAssertEqual(try files(), [])
    }

    func testHttpsIsAccepted() throws {
        XCTAssertNoThrow(try ServerRule.check("schule.example"))
        XCTAssertNoThrow(try ServerRule.check("https://schule.example/WebUntis/?school=x"))
    }

    /** Der Mock auf dem eigenen Rechner nur mit dem Schalter, den nur Tests setzen. */
    func testMockOnlyWithTestSwitch() throws {
        XCTAssertThrowsError(try ServerRule.check("http://127.0.0.1:8765"))
        Untis.allowLocalHttp = true
        XCTAssertNoThrow(try ServerRule.check("http://127.0.0.1:8765"))
        XCTAssertThrowsError(try ServerRule.check("http://schule.example"))
    }

    /** Auch eine von Hand geänderte config.json führt nicht zu einer Anmeldung über http. */
    func testNoFetchOverHttp() throws {
        try store.updateConfig { $0.accounts = [self.account(server: "http://schule.example")] }
        secrets.items = ["a1": "x"]
        var calls = 0
        let refresher = Refresher(store: store) { _, _ in calls += 1; return AccountData() }
        refresher.run(force: true)
        XCTAssertEqual(calls, 0)
        XCTAssertEqual(secrets.reads, 0)
        XCTAssertTrue(store.loadData(account(server: "http://schule.example")).error.contains("https://"))
    }
}
