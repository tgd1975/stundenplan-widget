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

    static let readFailed = Texte.schluesselFehlgeschlagenKurz(Texte.schluesselVorgangLesen)
    static let writeFailed = Texte.schluesselFehlgeschlagenKurz(Texte.schluesselVorgangSpeichern)
    static let accessFailed = Texte.schluesselFehlgeschlagenKurz(Texte.schluesselVorgangZugriff)
}

/** Ablage der Passwörter (SI-1). Im Programm immer Keychain, in Tests ersetzbar. */
protocol SecretStore {
    func set(_ password: String, for id: String) throws
    /** nil = kein Eintrag. Jeder andere Misserfolg wirft – nie ein leeres Passwort (SI-2). */
    func get(_ id: String) throws -> String?
    /** Ein fehlender Eintrag ist kein Fehler. */
    func remove(_ id: String) throws
}

/** Schlüsselspeicher, den es im Demo-Betrieb nicht gibt: gar nichts speichern (SI-2). */
struct NoSecrets: SecretStore {
    private var error: SecretError { SecretError(message: Texte.macDemoKeinSchluesselbund, status: -1) }
    func set(_ password: String, for id: String) throws { throw error }
    func get(_ id: String) throws -> String? { throw error }
    func remove(_ id: String) throws { throw error }
}

/**
 * Schlüsselbund des Benutzers, ohne iCloud-Abgleich (SI-1).
 *
 * Mac: der dateibasierte Anmelde-Schlüsselbund; Datenschutz-Schlüsselbund und Zugriffsgruppen brauchen
 * Entitlements, die es ohne Entwicklerkonto nicht gibt.
 * iPhone: Zugriffsgruppe = App Group, damit die Widgets selbst laden können; nach dem ersten Entsperren lesbar.
 */
struct Keychain: SecretStore {
    static let defaultService: String = {
        #if os(macOS)
        return "de.stundenplanwidget.mac.password"
        #else
        return "de.stundenplanwidget.app.password"
        #endif
    }()

    var service = Keychain.defaultService
    /** Zugriffsgruppen in der Reihenfolge der Versuche; nil = keine Gruppe (nur für dieses Programm). */
    var groups: [String?] = [nil]

#if canImport(Security)
    private func query(_ id: String, group: String?) -> [String: Any] {
        var q: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: service,
                                kSecAttrAccount as String: id]
        if let g = group { q[kSecAttrAccessGroup as String] = g }
        return q
    }

    private func error(_ status: OSStatus, fixed: String) -> SecretError {
        #if os(macOS)
        let text = SecCopyErrorMessageString(status, nil) as String? ?? "Fehler \(status)"
        let denied = status == errSecUserCanceled || status == errSecAuthFailed
        let help = denied ? Texte.schluesselHilfeAbgelehnt : Texte.schluesselHilfeGesperrt
        return SecretError(message: Texte.schluesselNichtVerfuegbar(help, text), status: status, denied: denied, fixed: fixed)
        #else
        let denied = status == errSecUserCanceled || status == errSecAuthFailed
        return SecretError(message: Texte.iosSchluesselNichtAngenommen(String(status)), status: status, denied: denied, fixed: fixed)
        #endif
    }

    /**
     * Ändern mit SecItemUpdate, nur ein neuer Eintrag mit SecItemAdd: scheitert das Speichern, bleibt das alte Passwort
     * (RFB-14, SI-2). Ein leeres Passwort bekommt keinen Eintrag.
     */
    func set(_ password: String, for id: String) throws {
        if password.isEmpty { try remove(id); return }
        var attributes: [String: Any] = [kSecValueData as String: Data(password.utf8)]
        #if os(macOS)
        attributes[kSecAttrLabel as String] = Texte.schluesselEintragName
        #else
        // Widgets laden auch bei gesperrtem Gerät (nach dem ersten Entsperren), nie über iCloud
        attributes[kSecAttrAccessible as String] = kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
        #endif
        var status = errSecSuccess
        for group in groups {
            let q = query(id, group: group)
            status = SecItemUpdate(q as CFDictionary, attributes as CFDictionary)
            if status == errSecItemNotFound { status = SecItemAdd(q.merging(attributes) { $1 } as CFDictionary, nil) }
            if status == errSecSuccess { return }
        }
        throw error(status, fixed: SecretError.writeFailed)
    }

    func get(_ id: String) throws -> String? {
        var failure: OSStatus?
        for group in groups {
            var q = query(id, group: group)
            q[kSecReturnData as String] = true
            q[kSecMatchLimit as String] = kSecMatchLimitOne
            var out: CFTypeRef?
            let status = SecItemCopyMatching(q as CFDictionary, &out)
            if status == errSecItemNotFound { continue }
            guard status == errSecSuccess, let data = out as? Data, let password = String(data: data, encoding: .utf8)
            else { failure = failure ?? (status == errSecSuccess ? errSecDecode : status); continue }
            return password
        }
        if let status = failure { throw error(status, fixed: SecretError.readFailed) }
        return nil
    }

    func remove(_ id: String) throws {
        var failure: OSStatus?
        for group in groups {
            let status = SecItemDelete(query(id, group: group) as CFDictionary)
            if status != errSecSuccess && status != errSecItemNotFound { failure = failure ?? status }
        }
        if let status = failure { throw error(status, fixed: SecretError.accessFailed) }
    }
#else
    // Kein Apple-System (nur zum Übersetzen und Testen): kein Schlüsselspeicher, also gar nichts speichern (SI-2).
    private var unavailable: SecretError { SecretError(message: SecretError.accessFailed, status: -1) }
    func set(_ password: String, for id: String) throws { throw unavailable }
    func get(_ id: String) throws -> String? { throw unavailable }
    func remove(_ id: String) throws { throw unavailable }
#endif
}
