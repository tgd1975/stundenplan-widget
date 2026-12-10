import XCTest
@testable import StundenplanCore

final class AccountFormTests: StoreTestCase {
    private func form(_ server: String = "https://\(MockDaten.server)/WebUntis/?school=gym-musterstadt#/basic/login") -> AccountForm {
        var f = AccountForm()
        f.server = server
        f.user = "max"
        f.password = "geheim"
        return f
    }

    private let data = AccountData(children: [ChildData(child: Child(id: 1, name: "Max Muster", className: "8b"))], fetchedAt: 5)

    /** Die Demo-Daten der Bildschirmfotos (iPhone und Mac) nennen die fiktive Version aus gemeinsam/fiktiv.json: Bild und Anleitung stimmen überein. */
    func testDemoSummaryNamesTheFictionalServerVersion() {
        let data = Demo.accounts(DateTime(2026, 12, 7, 7, 30))[0].data
        XCTAssertEqual(data.serverVersion, MockDaten.webuntisVersion)
        XCTAssertTrue(AccountForm.summary(data).hasSuffix("WebUntis-Version: \(MockDaten.webuntisVersion)"), AccountForm.summary(data))
    }

    func testBrowserAddressFillsServerAndSchool() throws {
        var f = form()
        f.parseServerField()
        XCTAssertEqual(f.server, MockDaten.server)
        XCTAssertEqual(f.school, "gym-musterstadt")
        let acc = try f.save(store)
        XCTAssertEqual(acc.server, MockDaten.server)
        XCTAssertEqual(secrets.items[acc.id], "geheim")
        XCTAssertEqual(store.loadConfig().accounts, [acc])
    }

    /** SI-5: http:// wird auch aus der Eingabe heraus weder getestet noch gespeichert. */
    func testHttpIsNeitherTestedNorSaved() throws {
        var f = form("http://\(MockDaten.server)/WebUntis/?school=gym-musterstadt")
        var calls = 0
        XCTAssertThrowsError(try f.test(store) { _, _, _ in calls += 1; return AccountData() }) {
            XCTAssertTrue(AccountForm.message($0).contains("https://"))
        }
        XCTAssertThrowsError(try f.save(store))
        XCTAssertEqual(calls, 0)
        XCTAssertEqual(secrets.items, [:])
        XCTAssertEqual(try files(), [])
    }

    /** Ein bestehender Zugang mit leerem Passwortfeld behält sein Passwort; ein neuer ohne Passwort wird abgelehnt. */
    func testEmptyPasswordKeepsTheStoredOneAndNewNeedsOne() throws {
        var f = form()
        let acc = try f.save(store)
        var edit = AccountForm(acc)
        edit.user = "mia"
        edit.password = ""
        try edit.save(store)
        XCTAssertEqual(secrets.items[acc.id], "geheim")
        XCTAssertEqual(store.loadConfig().accounts.first?.user, "mia")
        var fresh = form()
        fresh.password = ""
        XCTAssertThrowsError(try fresh.save(store)) { XCTAssertEqual(AccountForm.message($0), Texte.einstPasswortFehlt) }
        XCTAssertEqual(store.loadConfig().accounts.count, 1)
    }

    /** Zugang entfernen: scheitert das Löschen im Schlüsselspeicher, bleibt der Zugang (und es wird gemeldet). */
    func testRemoveKeepsTheAccountWhenTheSecretStoreFails() throws {
        var f = form()
        let acc = try f.save(store)
        secrets.failure = SecretError(message: "Schlüsselbund nicht verfügbar", status: -1)
        XCTAssertThrowsError(try store.removeAccount(acc.id))
        secrets.failure = nil
        XCTAssertEqual(store.loadConfig().accounts, [acc])
        XCTAssertEqual(secrets.items[acc.id], "geheim")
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
        _ = try edit.test(store) { _, p, _ in used = p; return AccountData() }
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
        XCTAssertThrowsError(try AccountForm(acc).test(store) { _, _, _ in calls += 1; return AccountData() }) {
            XCTAssertEqual(AccountForm.message($0), "Schlüsselbund nicht verfügbar")
        }
        XCTAssertEqual(calls, 0)
    }

    func testTestedDataIsTakenOverOnlyForTheSameInput() throws {
        var f = form()
        f.parseServerField()
        let tested = try f.test(store) { [data] _, _, _ in data }
        let acc = try f.save(store, tested: tested)
        XCTAssertEqual(store.loadData(acc), data)

        var other = AccountForm(acc)
        other.password = "anders"
        try other.save(store, tested: tested)
        XCTAssertEqual(store.loadData(acc), AccountData())
        XCTAssertTrue(AccountForm.summary(data).contains("✓ Max Muster (8b): 0 Stunden"))
    }

    /** Das Fenster zeigt dieselbe Zeichenkette wie `Rules.connectionReport`; gesperrte Bereiche in der Reihenfolge der Bereiche. */
    func testSummaryIsTheSharedReport() {
        var kid = ChildData(child: Child(id: 1, name: "Max Muster", classId: 71, className: "8b"))
        kid.errors = ["absences": "A.", "homework": "H."]
        let data = AccountData(children: [kid])
        XCTAssertEqual(AccountForm.summary(data), Rules.connectionReport(data))
        XCTAssertTrue(AccountForm.summary(data).contains("\n   nicht verfügbar – Hausübungen: H.; Abwesenheiten: A.\n"))
    }

    /** Verbindungstest: bei genau 1 die Einzahl. */
    func testSummaryUsesSingularForOne() {
        var cd = ChildData(child: Child(id: 1235, name: "Mia Muster", className: "5a"))
        cd.lessons = [Lesson(date: 20261207, start: 800, end: 845)]
        cd.homework = [Homework(id: 1, subject: "D", dueDate: 20261208)]
        cd.exams = [Exam(id: 1, date: 20261208)]
        cd.classreg = [ClassregItem(kind: "entry", date: 20261207), ClassregItem(kind: "late", date: 20261207)]
        let text = AccountForm.summary(AccountData(children: [cd], messages: [Message(id: 1, kind: "message", date: 20261207)], fetchedAt: 5))
        XCTAssertTrue(text.contains("✓ Mia Muster (5a): 1 Stunde, 1 Hausübung, 1 Test, 1 Klassenbucheintrag, 1 Abwesenheit"), text)
        XCTAssertTrue(text.contains("✓ 1 Mitteilung/Nachricht"), text)
        XCTAssertTrue(AccountForm.summary(data).contains("0 Klassenbucheinträge, 0 Abwesenheiten"))
        XCTAssertTrue(AccountForm.summary(data).contains("✓ 0 Mitteilungen/Nachrichten"))
    }

    func testPickedSchool() {
        var f = AccountForm()
        f.pick(SchoolInfo(displayName: "Gymnasium Musterstadt", loginName: "gym-musterstadt", server: MockDaten.server,
                          serverUrl: "https://\(MockDaten.server)/WebUntis/?school=gym-musterstadt", address: ""))
        XCTAssertEqual([f.server, f.school], [MockDaten.server, "gym-musterstadt"])
    }
}
