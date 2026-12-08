import XCTest
@testable import StundenplanMac

/** Diagnose des Mac (SI-7): Passwort, Namen und Texte stehen nicht im Bericht. Die Regeln selbst prüft ios/Core/Tests. */
final class DiagnoseMacTests: StoreTestCase {
    private func report(_ r: Refresher? = nil) -> String {
        (r ?? Refresher(store: store)).diagnose(now: DateTime(2026, 12, 7, 12, 0))
    }

    func testSecretStoreFailureIsReportedWithoutLogin() throws {
        try store.saveAccount(account(), password: "sehr-geheim-123")
        secrets.failure = SecretError(message: "Schlüsselbund nicht verfügbar – gesperrt (Max Muster)", status: -25308,
                                      fixed: SecretError.readFailed)
        let text = report()
        // fester Text: nichts vom Systemtext der Meldung
        XCTAssertTrue(text.contains("\"error\": \"0: Schlüsselbund: Lesen fehlgeschlagen\""), text)
        XCTAssertFalse(text.contains("gesperrt"))
        XCTAssertFalse(text.contains("Max Muster"))
        XCTAssertTrue(text.contains("\"calls\": []"))
        XCTAssertFalse(text.contains("sehr-geheim-123"))
        XCTAssertFalse(text.contains("gym-musterstadt"))
    }

    func testNoPasswordMeansNoLogin() throws {
        try store.saveAccount(account(), password: "x")
        secrets.items["a1"] = nil
        let text = report()
        XCTAssertTrue(text.contains("\"error\": \"0: Kein Passwort im Schlüsselbund\""), text)
        XCTAssertTrue(text.contains("\"calls\": []"))
    }

    /** SI-5: kein http:// – auch nicht für die Diagnose. */
    func testHttpServerIsRefused() throws {
        var acc = account()
        acc.server = "http://\(MockDaten.server)"
        try store.updateConfig { $0.accounts = [acc] }
        secrets.items["a1"] = "x"
        let text = report()
        XCTAssertTrue(text.contains("Nur https://"), text)
        XCTAssertTrue(text.contains("\"calls\": []"))
    }

    /** Die festen Texte des Schlüsselbunds sind die der gemeinsamen Datei (anonymisieren.json, fehlertexte). */
    func testKeychainTextsAreThoseOfTheSharedFile() throws {
        let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent()
        let file = root.appendingPathComponent("android/app/src/test/resources/diagnose/anonymisieren.json")
        let text = try XCTUnwrap(try? String(contentsOf: file, encoding: .utf8), "nicht gefunden: \(file.path)")
        guard case .array(let entries)? = DiagNode.parse(text)?["fehlertexte"] else { return XCTFail("fehlertexte fehlt") }
        var templates: [String: String] = [:]
        for e in entries {
            if case .string(let art)? = e["art"], case .string(let vorlage)? = e["vorlage"] { templates[art] = vorlage }
        }
        XCTAssertEqual(templates["schluesselbund_lesen"], "0: " + SecretError.readFailed)
        XCTAssertEqual(templates["schluesselbund_speichern"], "0: " + SecretError.writeFailed)
        XCTAssertEqual(templates["schluesselbund_zugriff"], "0: " + SecretError.accessFailed)
        XCTAssertEqual(templates["kein_passwort"], Untis.noPassword.report)
    }

    func testNoAccountGivesEmptyReport() {
        let text = report()
        XCTAssertTrue(text.contains("\"version\": 2"))
        XCTAssertTrue(text.contains("\"accounts\": []"))
    }
}

/** Gegen tools/mock_untis.py; läuft nur mit STUNDENPLAN_MOCK=http://127.0.0.1:<Port>. */
final class MockDiagnoseTests: StoreTestCase {
    private var mock = ""

    override func setUpWithError() throws {
        mock = ProcessInfo.processInfo.environment["STUNDENPLAN_MOCK"] ?? ""
        try XCTSkipIf(mock.isEmpty, "Mock-Server nicht angegeben (STUNDENPLAN_MOCK)")
        try super.setUpWithError()
        Untis.allowLocalHttp = true     // nur in den Tests (SI-5)
    }

    func testReportOfTwoAccountsHasNoNamesTextsOrPassword() throws {
        try store.saveAccount(account(server: mock, user: "max"), password: "geheim")
        try store.saveAccount(account("b2", server: mock, user: "eltern"), password: "geheim")
        let text = Refresher(store: store).diagnose(now: DateTime(2026, 12, 7, 12, 0))
        let root = try JSON.parse(text)
        XCTAssertEqual(root.i("version"), 2)
        XCTAssertEqual(root.arr("accounts")?.count, 2)
        XCTAssertEqual(root.arr("accounts")?.map { $0.i("children") }, [1, 2])
        for word in ["Max", "Mia", "Muster", "Müller", "Schmidt", "Mathematik", "Schulfrei", "Elternabend", "Wandertag",
                     "geheim", "gym-musterstadt", "JSESSIONID", "Bearer", "eltern", "127.0.0.1"] {
            XCTAssertFalse(text.contains(word), "Bericht enthält „\(word)“")
        }
        // nichts davon landet im Speicher des Programms
        XCTAssertEqual(store.loadData(account(server: mock, user: "max")), AccountData())
    }
}
