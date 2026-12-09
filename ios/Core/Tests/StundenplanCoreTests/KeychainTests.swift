#if canImport(Security)
import XCTest
import Security
@testable import StundenplanCore

/** SI-1: echter Schlüsselbund des Macs, mit eigenem Dienstnamen, der danach wieder leer ist. */
final class KeychainTests: XCTestCase {
    private let keychain = Keychain(service: "de.stundenplanwidget.mac.password.test-\(UUID().uuidString)")

    override func setUp() {
        super.setUp()
        // In der CI kann niemand eine Abfrage beantworten: lieber ein Fehler als ein hängender Test.
        SecKeychainSetUserInteractionAllowed(false)
    }

    override func tearDownWithError() throws {
        try? keychain.remove("a1")
        SecKeychainSetUserInteractionAllowed(true)
    }

    func testWriteReadReplaceRemove() throws {
        XCTAssertNil(try keychain.get("a1"))
        try keychain.set("geheim", for: "a1")
        XCTAssertEqual(try keychain.get("a1"), "geheim")
        try keychain.set("neu mit Umlaut ä€", for: "a1")
        XCTAssertEqual(try keychain.get("a1"), "neu mit Umlaut ä€")
        try keychain.remove("a1")
        XCTAssertNil(try keychain.get("a1"))
        try keychain.remove("a1")   // fehlender Eintrag ist kein Fehler
    }

    /** RFB-14: Ändern ist ein SecItemUpdate – derselbe Eintrag, nicht gelöscht und neu angelegt (sonst wäre bei einem
     *  Fehler das alte Passwort weg). */
    func testReplaceUpdatesTheSameItem() throws {
        try keychain.set("alt", for: "a1")
        func created() throws -> Date {
            let query: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: keychain.service,
                                        kSecAttrAccount as String: "a1", kSecReturnAttributes as String: true]
            var out: CFTypeRef?
            XCTAssertEqual(SecItemCopyMatching(query as CFDictionary, &out), errSecSuccess)
            return try XCTUnwrap((out as? [String: Any])?[kSecAttrCreationDate as String] as? Date)
        }
        let first = try created()
        Thread.sleep(forTimeInterval: 1.2)
        try keychain.set("neu", for: "a1")
        XCTAssertEqual(try keychain.get("a1"), "neu")
        XCTAssertEqual(try created(), first)
    }

    /** SI-1: nicht mit iCloud abgeglichen. */
    func testItemIsNotSynchronized() throws {
        try keychain.set("geheim", for: "a1")
        let query: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: keychain.service,
                                    kSecReturnAttributes as String: true]
        var out: CFTypeRef?
        XCTAssertEqual(SecItemCopyMatching(query as CFDictionary, &out), errSecSuccess)
        let attributes = try XCTUnwrap(out as? [String: Any])
        XCTAssertNotEqual(attributes[kSecAttrSynchronizable as String] as? Bool, true)
    }
}
#endif
