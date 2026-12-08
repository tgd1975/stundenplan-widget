import XCTest
#if canImport(StundenplanMac)
@testable import StundenplanMac
#else
@testable import StundenplanCore
#endif

/** Schlüsselspeicher nur im Arbeitsspeicher des Tests; Fehler lassen sich einschalten. */
final class MemorySecrets: SecretStore {
    var items: [String: String] = [:]
    var failure: SecretError?
    var reads = 0

    func set(_ password: String, for id: String) throws {
        if let f = failure { throw f }
        items[id] = password
    }

    func get(_ id: String) throws -> String? {
        reads += 1
        if let f = failure { throw f }
        return items[id]
    }

    func remove(_ id: String) throws {
        if let f = failure { throw f }
        items[id] = nil
    }
}

/** Jeder Test mit eigenem Datenordner, der danach verschwindet. */
class StoreTestCase: XCTestCase {
    var dir: URL!
    var secrets: MemorySecrets!
    var store: Store!

    override func setUpWithError() throws {
        Untis.allowLocalHttp = false
        dir = FileManager.default.temporaryDirectory.appendingPathComponent("apple-test-\(UUID().uuidString)", isDirectory: true)
        secrets = MemorySecrets()
        store = try Store(dir: dir, secrets: secrets)
    }

    override func tearDownWithError() throws {
        Untis.allowLocalHttp = false
        if let dir = dir { try? FileManager.default.removeItem(at: dir) }   // fehlt, wenn setUp übersprungen wurde (kein Mock)
    }

    func account(_ id: String = "a1", server: String = MockDaten.server, user: String = "max") -> Account {
        Account(id: id, server: server, school: "gym-musterstadt", user: user)
    }

    func files() throws -> [String] { try FileManager.default.contentsOfDirectory(atPath: dir.path).sorted() }

    func mode(_ url: URL) throws -> Int {
        let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
        return try XCTUnwrap(attributes[.posixPermissions] as? NSNumber).intValue
    }
}
