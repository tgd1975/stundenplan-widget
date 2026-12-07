#if canImport(Security)
import XCTest
import Security
@testable import StundenplanMac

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
