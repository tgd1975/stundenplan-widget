import XCTest
#if canImport(Security)
import Security
#endif
@testable import StundenplanCore

/** Schlüsselbund, der nur antwortet, was der Test vorgibt, und jeden Aufruf mitschreibt. */
private final class FakeBackend: KeychainBackend {
    var updateStatus: [String?: Int32] = [:]
    var addStatus: [String?: Int32] = [:]
    var readResult: [String?: (Int32, Data?)] = [:]
    var deleteStatus: [String?: Int32] = [:]
    var calls: [String] = []

    func update(_ id: String, group: String?, password: String) -> Int32 {
        calls.append("update \(id) \(group ?? "-")")
        return updateStatus[group] ?? KeychainStatus.success
    }

    func add(_ id: String, group: String?, password: String) -> Int32 {
        calls.append("add \(id) \(group ?? "-")")
        return addStatus[group] ?? KeychainStatus.success
    }

    func read(_ id: String, group: String?) -> (status: Int32, data: Data?) {
        calls.append("read \(id) \(group ?? "-")")
        let r = readResult[group] ?? (KeychainStatus.itemNotFound, nil)
        return (status: r.0, data: r.1)
    }

    func delete(_ id: String, group: String?) -> Int32 {
        calls.append("delete \(id) \(group ?? "-")")
        return deleteStatus[group] ?? KeychainStatus.success
    }
}

/** SI-1, SI-2: jede Entscheidung des Schlüsselbunds, ohne Apple – gleich auf Mac, iPhone und im Linux-Lauf der CI. */
final class KeychainLogicTests: XCTestCase {
    private let backend = FakeBackend()

    private func logic(_ groups: [String?] = [nil], mac: Bool = false) -> KeychainLogic {
        KeychainLogic(backend: backend, groups: groups, systemText: mac ? { "Systemtext \($0)" } : nil)
    }

    // MARK: Speichern

    func testExistingItemIsUpdatedNotAddedOrDeleted() throws {
        try logic().set("neu", for: "a1")
        XCTAssertEqual(backend.calls, ["update a1 -"])   // RFB-14: nie löschen und neu anlegen
    }

    func testMissingItemIsAddedAfterUpdateFoundNothing() throws {
        backend.updateStatus[nil] = KeychainStatus.itemNotFound
        try logic().set("neu", for: "a1")
        XCTAssertEqual(backend.calls, ["update a1 -", "add a1 -"])
    }

    func testEmptyPasswordRemovesInsteadOfStoring() throws {
        try logic().set("", for: "a1")
        XCTAssertEqual(backend.calls, ["delete a1 -"])
    }

    func testFailedUpdateThrowsAndKeepsEverythingElse() {
        backend.updateStatus[nil] = -25308
        XCTAssertThrowsError(try logic().set("neu", for: "a1")) { e in
            let error = e as? SecretError
            XCTAssertEqual(error?.status, -25308)
            XCTAssertEqual(error?.fixed, SecretError.writeFailed)
            XCTAssertEqual(error?.denied, false)
        }
        XCTAssertEqual(backend.calls, ["update a1 -"])   // weder angelegt noch gelöscht
    }

    func testFailedAddThrowsWriteFailed() {
        backend.updateStatus[nil] = KeychainStatus.itemNotFound
        backend.addStatus[nil] = -34018
        XCTAssertThrowsError(try logic().set("neu", for: "a1")) { e in
            XCTAssertEqual((e as? SecretError)?.status, -34018)
            XCTAssertEqual((e as? SecretError)?.fixed, SecretError.writeFailed)
        }
    }

    func testNextGroupIsTriedAfterAFailureAndStopsAtFirstSuccess() throws {
        backend.updateStatus["gruppe"] = -34018
        try logic(["gruppe", nil, "dritte"]).set("neu", for: "a1")
        XCTAssertEqual(backend.calls, ["update a1 gruppe", "update a1 -"])
    }

    func testAllGroupsFailingReportsTheLastStatus() {
        backend.updateStatus["gruppe"] = -1
        backend.updateStatus[nil] = -2
        XCTAssertThrowsError(try logic(["gruppe", nil]).set("neu", for: "a1")) { e in
            XCTAssertEqual((e as? SecretError)?.status, -2)
        }
        XCTAssertEqual(backend.calls, ["update a1 gruppe", "update a1 -"])
    }

    // MARK: Lesen

    func testReadsThePassword() throws {
        backend.readResult[nil] = (KeychainStatus.success, Data("geheim ä€".utf8))
        XCTAssertEqual(try logic().get("a1"), "geheim ä€")
    }

    func testNoItemInAnyGroupIsNilNotAnError() throws {
        XCTAssertNil(try logic(["gruppe", nil]).get("a1"))
        XCTAssertEqual(backend.calls, ["read a1 gruppe", "read a1 -"])
    }

    func testFirstGroupWithAnItemWins() throws {
        backend.readResult["gruppe"] = (KeychainStatus.itemNotFound, nil)
        backend.readResult[nil] = (KeychainStatus.success, Data("aus der zweiten".utf8))
        XCTAssertEqual(try logic(["gruppe", nil]).get("a1"), "aus der zweiten")
    }

    func testReadFailureNeverBecomesAnEmptyPassword() {
        backend.readResult[nil] = (-25308, nil)   // gesperrt
        XCTAssertThrowsError(try logic().get("a1")) { e in
            let error = e as? SecretError
            XCTAssertEqual(error?.status, -25308)
            XCTAssertEqual(error?.fixed, SecretError.readFailed)
        }
    }

    func testSuccessWithoutDataIsADecodeError() {
        backend.readResult[nil] = (KeychainStatus.success, nil)
        XCTAssertThrowsError(try logic().get("a1")) { e in
            XCTAssertEqual((e as? SecretError)?.status, KeychainStatus.decode)
        }
    }

    func testDataThatIsNoTextIsADecodeError() {
        backend.readResult[nil] = (KeychainStatus.success, Data([0xFF, 0xFE, 0xFD]))
        XCTAssertThrowsError(try logic().get("a1")) { e in
            XCTAssertEqual((e as? SecretError)?.status, KeychainStatus.decode)
            XCTAssertEqual((e as? SecretError)?.fixed, SecretError.readFailed)
        }
    }

    func testTheFirstFailureIsReportedEvenIfALaterGroupHasNothing() {
        backend.readResult["gruppe"] = (-128, nil)
        backend.readResult[nil] = (KeychainStatus.itemNotFound, nil)
        XCTAssertThrowsError(try logic(["gruppe", nil]).get("a1")) { e in
            XCTAssertEqual((e as? SecretError)?.status, -128)
            XCTAssertEqual((e as? SecretError)?.denied, true)
        }
    }

    func testALaterGroupWithTheItemBeatsAnEarlierFailure() throws {
        backend.readResult["gruppe"] = (-25308, nil)
        backend.readResult[nil] = (KeychainStatus.success, Data("da".utf8))
        XCTAssertEqual(try logic(["gruppe", nil]).get("a1"), "da")
    }

    func testTheFirstOfSeveralFailuresIsKept() {
        backend.readResult["gruppe"] = (-1, nil)
        backend.readResult[nil] = (-2, nil)
        XCTAssertThrowsError(try logic(["gruppe", nil]).get("a1")) { e in
            XCTAssertEqual((e as? SecretError)?.status, -1)
        }
    }

    // MARK: Löschen

    func testRemoveAsksEveryGroupAndMissingIsNoError() throws {
        backend.deleteStatus["gruppe"] = KeychainStatus.itemNotFound
        try logic(["gruppe", nil]).remove("a1")
        XCTAssertEqual(backend.calls, ["delete a1 gruppe", "delete a1 -"])
    }

    func testRemoveFailureIsReportedAfterTryingAllGroups() {
        backend.deleteStatus["gruppe"] = -25308
        backend.deleteStatus[nil] = -25293
        XCTAssertThrowsError(try logic(["gruppe", nil]).remove("a1")) { e in
            XCTAssertEqual((e as? SecretError)?.status, -25308)   // der erste Fehler
            XCTAssertEqual((e as? SecretError)?.fixed, SecretError.accessFailed)
        }
        XCTAssertEqual(backend.calls, ["delete a1 gruppe", "delete a1 -"])
    }

    // MARK: Meldungen

    func testDeniedOnlyForCancelAndAuthFailure() {
        XCTAssertTrue(logic().error(KeychainStatus.userCanceled, fixed: "x").denied)
        XCTAssertTrue(logic().error(KeychainStatus.authFailed, fixed: "x").denied)
        XCTAssertFalse(logic().error(-25308, fixed: "x").denied)
        XCTAssertFalse(logic().error(KeychainStatus.decode, fixed: "x").denied)
    }

    #if !os(macOS)   // der Text des iPhones steht nur dort (Texte.swift)
    func testPhoneMessageHasOnlyTheNumber() {
        let e = logic().error(-34018, fixed: "fest")
        XCTAssertEqual(e.message, Texte.iosSchluesselNichtAngenommen("-34018"))
        XCTAssertEqual(e.fixed, "fest")
        XCTAssertEqual(e.status, -34018)
    }
    #endif

    func testMacMessageUsesTheSystemTextAndTheMatchingHelp() {
        let gesperrt = logic(mac: true).error(-25308, fixed: "f")
        XCTAssertEqual(gesperrt.message, Texte.schluesselNichtVerfuegbar(Texte.schluesselHilfeGesperrt, "Systemtext -25308"))
        let abgelehnt = logic(mac: true).error(KeychainStatus.userCanceled, fixed: "f")
        XCTAssertEqual(abgelehnt.message, Texte.schluesselNichtVerfuegbar(Texte.schluesselHilfeAbgelehnt, "Systemtext -128"))
        XCTAssertNotEqual(Texte.schluesselHilfeGesperrt, Texte.schluesselHilfeAbgelehnt)
    }

    func testMacMessageWithoutSystemTextShowsTheNumber() {
        let logic = KeychainLogic(backend: backend, systemText: { _ in nil })
        XCTAssertEqual(logic.error(-7, fixed: "f").message,
                       Texte.schluesselNichtVerfuegbar(Texte.schluesselHilfeGesperrt, "Fehler -7"))
    }

    func testFixedTextNeverContainsTheSystemTextOrTheNumber() {
        let e = logic(mac: true).error(-25308, fixed: SecretError.readFailed)
        XCTAssertFalse(e.fixed.contains("Systemtext"))
        XCTAssertFalse(e.fixed.contains("25308"))
    }

    // MARK: Ohne Schlüsselspeicher (SI-2: nichts speichern)

    func testNoSecretsStoresAndReturnsNothing() {
        let none = NoSecrets()
        XCTAssertThrowsError(try none.set("x", for: "a1"))
        XCTAssertThrowsError(try none.get("a1"))
        XCTAssertThrowsError(try none.remove("a1"))
    }

    #if !canImport(Security)
    func testWithoutAppleSystemNothingIsStored() {
        let keychain = Keychain()
        for call in [{ try keychain.set("x", for: "a1") }, { _ = try keychain.get("a1") }, { try keychain.remove("a1") }] {
            XCTAssertThrowsError(try call()) { e in
                XCTAssertEqual((e as? SecretError)?.message, SecretError.accessFailed)
            }
        }
    }
    #endif

    #if canImport(Security)
    func testStatusConstantsMatchTheSystem() {
        XCTAssertEqual(KeychainStatus.success, errSecSuccess)
        XCTAssertEqual(KeychainStatus.userCanceled, errSecUserCanceled)
        XCTAssertEqual(KeychainStatus.authFailed, errSecAuthFailed)
        XCTAssertEqual(KeychainStatus.itemNotFound, errSecItemNotFound)
        XCTAssertEqual(KeychainStatus.decode, errSecDecode)
    }
    #endif
}
