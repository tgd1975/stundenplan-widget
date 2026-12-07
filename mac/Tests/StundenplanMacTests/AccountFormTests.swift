import XCTest
@testable import StundenplanMac

final class AccountFormTests: StoreTestCase {
    private func form(_ server: String = "https://nessa.webuntis.com/WebUntis/?school=gym-musterstadt#/basic/login") -> AccountForm {
        var f = AccountForm()
        f.server = server
        f.user = "max"
        f.password = "geheim"
        return f
    }

    private let data = AccountData(children: [ChildData(child: Child(id: 1, name: "Max Muster", className: "8b"))], fetchedAt: 5)

    func testBrowserAddressFillsServerAndSchool() throws {
        var f = form()
        f.parseServerField()
        XCTAssertEqual(f.server, "nessa.webuntis.com")
        XCTAssertEqual(f.school, "gym-musterstadt")
        let acc = try f.save(store)
        XCTAssertEqual(acc.server, "nessa.webuntis.com")
        XCTAssertEqual(secrets.items[acc.id], "geheim")
        XCTAssertEqual(store.loadConfig().accounts, [acc])
    }

    /** SI-5: http:// wird auch aus der Eingabe heraus weder getestet noch gespeichert. */
    func testHttpIsNeitherTestedNorSaved() throws {
        var f = form("http://nessa.webuntis.com/WebUntis/?school=gym")
        var calls = 0
        XCTAssertThrowsError(try f.test(store) { _, _ in calls += 1; return AccountData() }) {
            XCTAssertTrue(AccountForm.message($0).contains("https://"))
        }
        XCTAssertThrowsError(try f.save(store))
        XCTAssertEqual(calls, 0)
        XCTAssertEqual(secrets.items, [:])
        XCTAssertEqual(try files(), [])
    }

    func testIncompleteInput() {
        var f = AccountForm()
        f.password = "x"
        XCTAssertThrowsError(try f.save(store)) { XCTAssertTrue(AccountForm.message($0).contains("ausfüllen")) }
    }

    /** Beim Ändern bleibt das Passwort, wenn das Feld leer ist; der Test nimmt das gespeicherte. */
    func testEditKeepsPassword() throws {
        var f = form()
        let acc = try f.save(store)
        var edit = AccountForm(acc)
        XCTAssertEqual(edit.password, "")
        XCTAssertEqual(secrets.reads, 0)
        var used = ""
        _ = try edit.test(store) { _, p in used = p; return AccountData() }
        XCTAssertEqual(used, "geheim")
        edit.className = "8b"
        try edit.save(store)
        XCTAssertEqual(secrets.items[acc.id], "geheim")
        XCTAssertEqual(store.loadConfig().accounts.map { $0.className }, ["8b"])
    }

    /** SI-2: Ist das gespeicherte Passwort nicht lesbar, wird nicht getestet. */
    func testNoConnectionTestWithoutReadablePassword() throws {
        var f = form()
        let acc = try f.save(store)
        secrets.failure = SecretError(message: "Schlüsselbund nicht verfügbar", status: -1)
        var calls = 0
        XCTAssertThrowsError(try AccountForm(acc).test(store) { _, _ in calls += 1; return AccountData() }) {
            XCTAssertEqual(AccountForm.message($0), "Schlüsselbund nicht verfügbar")
        }
        XCTAssertEqual(calls, 0)
    }

    func testTestedDataIsTakenOverOnlyForTheSameInput() throws {
        var f = form()
        f.parseServerField()
        let tested = try f.test(store) { [data] _, _ in data }
        let acc = try f.save(store, tested: tested)
        XCTAssertEqual(store.loadData(acc), data)

        var other = AccountForm(acc)
        other.password = "anders"
        try other.save(store, tested: tested)
        XCTAssertEqual(store.loadData(acc), AccountData())
        XCTAssertTrue(AccountForm.summary(data).contains("✓ Max Muster (8b): 0 Stunden"))
    }

    func testPickedSchool() {
        var f = AccountForm()
        f.pick(SchoolInfo(displayName: "Gymnasium", loginName: "gym-x", server: "nessa.webuntis.com",
                          serverUrl: "https://nessa.webuntis.com/WebUntis/?school=gym-x", address: ""))
        XCTAssertEqual([f.server, f.school], ["nessa.webuntis.com", "gym-x"])
    }
}
