import Foundation
#if canImport(Security)
import Security
#endif

/** Fehler des Schlüsselspeichers. Die Meldung steht im Widget und enthält nie Passwort oder Namen. */
struct SecretError: Error, Equatable {
    let message: String
    let status: Int32
    /** Der Benutzer hat die Abfrage abgelehnt – dann nicht von selbst erneut fragen. */
    var denied = false
    /** Fester Text für die Diagnose (SI-7): nie der Systemtext, nie ein Name. */
    var fixed = SecretError.accessFailed

    static let readFailed = "Schlüsselbund: Lesen fehlgeschlagen"
    static let writeFailed = "Schlüsselbund: Speichern fehlgeschlagen"
    static let accessFailed = "Schlüsselbund: Zugriff fehlgeschlagen"
}

/** Ablage der Passwörter (SI-1). Im Programm immer Keychain, in Tests ersetzbar. */
protocol SecretStore {
    func set(_ password: String, for id: String) throws
    /** nil = kein Eintrag. Jeder andere Misserfolg wirft – nie ein leeres Passwort (SI-2). */
    func get(_ id: String) throws -> String?
    /** Ein fehlender Eintrag ist kein Fehler. */
    func remove(_ id: String) throws
}

/**
 * Anmelde-Schlüsselbund des Benutzers, ohne iCloud-Abgleich. Bewusst der dateibasierte
 * Schlüsselbund: Datenschutz-Schlüsselbund und Zugriffsgruppen brauchen Entitlements, die es ohne
 * Entwicklerkonto nicht gibt.
 */
struct Keychain: SecretStore {
    static let defaultService = "de.stundenplanwidget.mac.password"
    var service = Keychain.defaultService

#if canImport(Security)
    private func query(_ id: String) -> [String: Any] {
        [kSecClass as String: kSecClassGenericPassword,
         kSecAttrService as String: service,
         kSecAttrAccount as String: id]
    }

    private func error(_ status: OSStatus, fixed: String) -> SecretError {
        let text = SecCopyErrorMessageString(status, nil) as String? ?? "Fehler \(status)"
        let denied = status == errSecUserCanceled || status == errSecAuthFailed
        let help = denied
            ? "Zugriff abgelehnt. „Jetzt aktualisieren“ wählen und „Immer erlauben“."
            : "Schlüsselbund entsperren (Programm „Schlüsselbundverwaltung“) und „Jetzt aktualisieren“."
        return SecretError(message: "Schlüsselbund nicht verfügbar – \(help) (\(text))", status: status, denied: denied, fixed: fixed)
    }

    /**
     * Ändern mit SecItemUpdate, nur ein neuer Eintrag mit SecItemAdd: scheitert das Speichern, bleibt das alte Passwort
     * (RFB-14, SI-2).
     */
    func set(_ password: String, for id: String) throws {
        let attributes: [String: Any] = [kSecAttrLabel as String: "StundenplanWidget (WebUntis)",
                                         kSecValueData as String: Data(password.utf8)]
        var status = SecItemUpdate(query(id) as CFDictionary, attributes as CFDictionary)
        if status == errSecItemNotFound { status = SecItemAdd(query(id).merging(attributes) { $1 } as CFDictionary, nil) }
        if status != errSecSuccess { throw error(status, fixed: SecretError.writeFailed) }
    }

    func get(_ id: String) throws -> String? {
        var q = query(id)
        q[kSecReturnData as String] = true
        q[kSecMatchLimit as String] = kSecMatchLimitOne
        var out: CFTypeRef?
        let status = SecItemCopyMatching(q as CFDictionary, &out)
        if status == errSecItemNotFound { return nil }
        guard status == errSecSuccess, let data = out as? Data, let password = String(data: data, encoding: .utf8)
        else { throw error(status == errSecSuccess ? errSecDecode : status, fixed: SecretError.readFailed) }
        return password
    }

    func remove(_ id: String) throws {
        let status = SecItemDelete(query(id) as CFDictionary)
        if status != errSecSuccess && status != errSecItemNotFound { throw error(status, fixed: SecretError.accessFailed) }
    }
#else
    // Kein Mac (nur zum Übersetzen und Testen): kein Schlüsselspeicher, also gar nichts speichern (SI-2).
    private var unavailable: SecretError { SecretError(message: "Schlüsselbund nicht verfügbar.", status: -1) }
    func set(_ password: String, for id: String) throws { throw unavailable }
    func get(_ id: String) throws -> String? { throw unavailable }
    func remove(_ id: String) throws { throw unavailable }
#endif
}
