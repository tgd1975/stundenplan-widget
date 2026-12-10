import XCTest
@testable import StundenplanCore

final class RefresherTests: StoreTestCase {
    private var calls: [String] = []
    private var answer: () throws -> AccountData = { AccountData() }

    private func refresher() -> Refresher {
        Refresher(store: store) { [unowned self] _, password, _ in
            calls.append(password)
            return try answer()
        }
    }

    private func success(_ now: Date) -> AccountData { AccountData(fetchedAt: Int64(now.timeIntervalSince1970 * 1000)) }

    /** SI-2: Fehler beim Lesen des Schlüsselbunds → keine Anmeldung, Meldung im Widget. */
    func testNoFetchWhenSecretStoreFails() throws {
        try store.saveAccount(account(), password: "x")
        secrets.failure = SecretError(message: "Schlüsselbund nicht verfügbar – gesperrt", status: -25308)
        XCTAssertTrue(refresher().run(force: true))
        XCTAssertEqual(calls, [])
        XCTAssertTrue(store.loadData(account()).error.hasPrefix("Schlüsselbund nicht verfügbar"))
    }

    /** SI-2: kein gespeichertes Passwort → keine Anmeldung mit leerem Passwort. */
    func testNoFetchWithoutPassword() throws {
        try store.saveAccount(account(), password: "x")
        for stored in [nil, ""] {
            secrets.items["a1"] = stored
            refresher().run(force: true)
            XCTAssertEqual(calls, [])
            XCTAssertTrue(store.loadData(account()).error.contains("Kein Passwort"))
        }
    }

    /** Abgelehnte Schlüsselbund-Abfrage: nicht von selbst erneut fragen. */
    func testDeniedKeychainIsNotAskedAgain() throws {
        try store.saveAccount(account(), password: "x")
        secrets.failure = SecretError(message: "Schlüsselbund nicht verfügbar – abgelehnt", status: -128, denied: true)
        let r = refresher()
        let start = Date()
        XCTAssertTrue(r.run(force: false, now: start))
        XCTAssertFalse(r.run(force: false, now: start.addingTimeInterval(86_400)))
        r.wake()
        XCTAssertFalse(r.run(force: false, now: start.addingTimeInterval(86_401)))
        XCTAssertEqual(secrets.reads, 1)
        secrets.failure = nil
        XCTAssertTrue(r.run(force: true, now: start.addingTimeInterval(86_402)))
        XCTAssertEqual(calls, ["x"])
    }

    func testDueRules() {
        let now = DateTime(2026, 12, 7, 12, 0).date()
        let ms = Int64(now.timeIntervalSince1970 * 1000)
        func due(_ d: AccountData, _ last: TimeInterval? = nil, woke: Bool = false, force: Bool = false) -> Bool {
            Refresher.due(d, minutes: 30, now: now, lastAttempt: last.map { now.addingTimeInterval(-$0) }, woke: woke, force: force)
        }
        XCTAssertTrue(due(AccountData()))
        XCTAssertFalse(due(AccountData(fetchedAt: ms - 29 * 60_000)))
        XCTAssertTrue(due(AccountData(fetchedAt: ms - 30 * 60_000)))
        XCTAssertTrue(due(AccountData(fetchedAt: ms - 13 * 3_600_000)))            // gestern
        XCTAssertTrue(due(AccountData(fetchedAt: ms - 120_000), woke: true))
        // erfolglos: frühestens nach 5 Minuten
        let failed = AccountData(error: "Keine Verbindung")
        XCTAssertFalse(due(failed, 299))
        XCTAssertTrue(due(failed, 300))
        // fetchedAt jünger als das Intervall: die Pause zählt ab dem Versuch, ohne bekannten Versuch ab dem letzten Erfolg
        let recent = AccountData(fetchedAt: ms - 60_000, error: "Keine Verbindung")
        XCTAssertFalse(due(recent, 299))
        XCTAssertTrue(due(recent, 300))
        XCTAssertFalse(due(AccountData(fetchedAt: ms - 299_000, error: "Keine Verbindung")))
        XCTAssertTrue(due(AccountData(fetchedAt: ms - 301_000, error: "Keine Verbindung")))
        for code in [-8504, -8500] {
            let rejected = AccountData(error: "x", errorCode: code)
            XCTAssertFalse(due(rejected, 86_400, woke: true), "\(code)")
            XCTAssertTrue(due(rejected, force: true), "\(code)")
        }
    }

    /** SI-7: Ein unerwarteter Fehler zeigt im Widget einen festen Satz; im Protokoll stehen weder Text noch Zugang. */
    func testUnexpectedErrorLeavesNoNamesInTheLog() throws {
        struct Fremd: Error, CustomStringConvertible { var description: String { "Max Muster eltern@gym-musterstadt \(MockDaten.server)" } }
        try store.saveAccount(account(user: "eltern"), password: "x")
        answer = { throw Fremd() }
        refresher().run(force: true)
        XCTAssertEqual(store.loadData(account(user: "eltern")).error, Texte.fehlerProgramm)
        let log = try String(contentsOf: dir.appendingPathComponent("error.log"), encoding: .utf8)
        XCTAssertTrue(log.contains("Fremd"), log)
        for word in ["Max", "Muster", "eltern", "gym-musterstadt", MockDaten.server] {
            XCTAssertFalse(log.contains(word), "Protokoll enthält „\(word)“: \(log)")
        }
    }

    /** Nach „Passwort falsch“ (-8504/-8500) kein automatischer Abruf, die alten Daten bleiben stehen (Kontosperre vermeiden). */
    func testRejectedCredentialsStopAutomaticFetchesAndKeepOldData() throws {
        for code in [-8504, -8500] {
            calls = []
            try store.saveAccount(account(), password: "x")
            let old = AccountData(children: [ChildData(child: Child(id: 1, name: "Max"))], fetchedAt: 1, error: "falsch", errorCode: code)
            store.saveData(account(), old)
            let r = refresher()
            let later = Date().addingTimeInterval(86_400)
            XCTAssertFalse(r.anyDue(now: later), "\(code)")
            XCTAssertFalse(r.run(force: false, now: later), "\(code)")
            XCTAssertEqual(calls, [], "\(code)")
            answer = { throw UntisError(code, "falsch") }
            XCTAssertTrue(r.run(force: true, now: later), "\(code)")      // nur von Hand
            XCTAssertEqual(calls, ["x"], "\(code)")
            XCTAssertEqual(store.loadData(account()).children.count, 1, "\(code)")
            XCTAssertEqual(store.loadData(account()).errorCode, code)
        }
    }

    /** Die Widgets des iPhones laden früher als das Intervall und fragen vorher, ob etwas fällig ist. */
    func testMinAgeShortensTheInterval() throws {
        try store.saveAccount(account(), password: "x")
        let now = DateTime(2026, 12, 7, 12, 0).date()      // feste Uhrzeit: kurz nach Mitternacht wäre die Meldung „anderer Tag“ fällig
        store.saveData(account(), success(now.addingTimeInterval(-26 * 60)))      // 26 Minuten alt, Intervall 30
        XCTAssertFalse(Refresher(store: store).anyDue(now: now))
        XCTAssertTrue(Refresher(store: store, minAge: { $0 - 5 }).anyDue(now: now))
    }

    func testErrorsKeepOldDataAndRetryAfterPause() throws {
        try store.saveAccount(account(), password: "x")
        let r = refresher()
        let start = Date()
        answer = { AccountData(children: [ChildData(child: Child(id: 1, name: "Max"))], fetchedAt: 1) }
        r.run(force: true, now: start)
        answer = { throw UntisError(0, "Keine Verbindung") }
        r.run(force: true, now: start)
        XCTAssertEqual(store.loadData(account()).children.count, 1)
        XCTAssertEqual(store.loadData(account()).error, "Keine Verbindung")
        XCTAssertFalse(r.run(force: false, now: start.addingTimeInterval(299)))
        XCTAssertTrue(r.run(force: false, now: start.addingTimeInterval(300)))
        // wieder Netz: sofort
        r.wake(onlyFailed: true)
        XCTAssertTrue(r.run(force: false, now: start.addingTimeInterval(301)))
        XCTAssertEqual(calls.count, 4)
    }

    func testChangedAccountDiscardsRunningResult() throws {
        try store.saveAccount(account(), password: "alt")
        let r = refresher()
        answer = { [unowned self] in
            try store.saveAccount(account(), password: "neu")
            return AccountData(fetchedAt: 99)
        }
        r.run(force: true)
        XCTAssertEqual(store.loadData(account()), AccountData())
    }

    func testForceDuringRunFollowsAfterwards() throws {
        try store.saveAccount(account(), password: "x")
        let r = refresher()
        answer = { [unowned self] in
            if calls.count == 1 {
                XCTAssertTrue(r.isLoading)
                XCTAssertFalse(r.run(force: true))
            }
            return success(Date())
        }
        r.run(force: false)
        XCTAssertEqual(calls.count, 2)
        XCTAssertFalse(r.isLoading)
    }
}

/** Gegen tools/mock_untis.py; läuft nur mit STUNDENPLAN_MOCK=http://127.0.0.1:8765. */
final class MockRefreshTests: StoreTestCase {
    private var mock = ""

    override func setUpWithError() throws {
        mock = ProcessInfo.processInfo.environment["STUNDENPLAN_MOCK"] ?? ""
        try XCTSkipIf(mock.isEmpty, "Mock-Server nicht angegeben (STUNDENPLAN_MOCK)")
        try super.setUpWithError()
        Untis.allowLocalHttp = true     // nur in den Tests (SI-5)
    }

    func testStudentAndParentAccount() throws {
        try store.saveAccount(account(server: mock, user: "max"), password: "geheim")
        try store.saveAccount(account("b2", server: mock, user: "eltern"), password: "geheim")
        XCTAssertTrue(Refresher(store: store).run(force: false))
        let views = store.views(store.loadConfig())
        XCTAssertEqual(views.map { $0.data.error }, ["", ""])
        XCTAssertEqual(views.map { $0.data.children.map { $0.child.name } }, [["Max Muster"], ["Max Muster", "Mia Muster"]])
        XCTAssertFalse(views[0].data.children[0].exams.isEmpty)
    }

    func testWrongPasswordStopsAutomaticRetries() throws {
        let acc = account(server: mock)
        try store.saveAccount(acc, password: "falsch")
        let r = Refresher(store: store)
        let start = Date()
        XCTAssertTrue(r.run(force: false, now: start))
        XCTAssertEqual(store.loadData(acc).errorCode, -8504)
        r.wake()
        XCTAssertFalse(r.run(force: false, now: start.addingTimeInterval(86_400)))
        // auch nach einem Neustart
        XCTAssertFalse(Refresher(store: store).run(force: false, now: start.addingTimeInterval(86_400)))
        try store.saveAccount(acc, password: "geheim")
        r.reset(acc.id)
        XCTAssertTrue(r.run(force: false, now: start.addingTimeInterval(86_401)))
        XCTAssertEqual(store.loadData(acc).error, "")
    }
}
