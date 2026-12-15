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

/** Statuswerte des Apple-Schlüsselbunds (OSStatus). `KeychainTests` prüft auf Apple, dass sie den System-Konstanten gleichen. */
enum KeychainStatus {
    static let success: Int32 = 0
    static let userCanceled: Int32 = -128
    static let authFailed: Int32 = -25293
    static let itemNotFound: Int32 = -25300
    static let decode: Int32 = -26275
}

/** Die Aufrufe, die nur Apple kennt (SecItem…). Alles andere entscheidet `KeychainLogic` und ist ohne Apple prüfbar. */
protocol KeychainBackend {
    /** Wie SecItemUpdate: ändert einen vorhandenen Eintrag. */
    func update(_ id: String, group: String?, password: String) -> Int32
    /** Wie SecItemAdd: legt einen neuen Eintrag an. */
    func add(_ id: String, group: String?, password: String) -> Int32
    /** Wie SecItemCopyMatching: `data` nur bei Erfolg und nur, wenn das System Daten geliefert hat. */
    func read(_ id: String, group: String?) -> (status: Int32, data: Data?)
    /** Wie SecItemDelete. */
    func delete(_ id: String, group: String?) -> Int32
}

/**
 * Die Entscheidungen des Schlüsselbunds (SI-1, SI-2): Ändern vor Anlegen, Zugriffsgruppen der Reihe nach, nie ein
 * leeres Passwort als Ersatz für einen Fehler, feste Texte für die Diagnose. Ohne Apple-Aufrufe, damit jeder Zweig in
 * der CI geprüft wird.
 */
struct KeychainLogic {
    let backend: KeychainBackend
    /** Zugriffsgruppen in der Reihenfolge der Versuche; nil = keine Gruppe (nur für dieses Programm). */
    var groups: [String?] = [nil]
    /** Mac: Text des Systems zu einem Status; iPhone: nil (dort steht nur die Nummer in der Meldung). */
    var systemText: ((Int32) -> String?)?

    func error(_ status: Int32, fixed: String) -> SecretError {
        let denied = status == KeychainStatus.userCanceled || status == KeychainStatus.authFailed
        return SecretError(message: message(status, denied: denied), status: status, denied: denied, fixed: fixed)
    }

    /// Meldung für den Nutzer: iPhone nur mit der Nummer, Mac mit dem Text des Systems. Die Texte gibt es je Plattform
    /// nur dort (Texte.swift), darum die Übersetzungsbedingungen; unter Linux (Tests) gibt es beide Fassungen.
    private func message(_ status: Int32, denied: Bool) -> String {
        #if os(iOS)
        return Texte.iosSchluesselNichtAngenommen(String(status))
        #elseif os(macOS)
        return macMessage(status, denied: denied)
        #else
        return systemText == nil ? Texte.iosSchluesselNichtAngenommen(String(status)) : macMessage(status, denied: denied)
        #endif
    }

    #if !os(iOS)
    private func macMessage(_ status: Int32, denied: Bool) -> String {
        let text = systemText?(status) ?? "Fehler \(status)"
        let help = denied ? Texte.schluesselHilfeAbgelehnt : Texte.schluesselHilfeGesperrt
        return Texte.schluesselNichtVerfuegbar(help, text)
    }
    #endif

    /**
     * Ändern mit „update“, nur ein neuer Eintrag mit „add“: scheitert das Speichern, bleibt das alte Passwort
     * (RFB-14, SI-2). Ein leeres Passwort bekommt keinen Eintrag.
     */
    func set(_ password: String, for id: String) throws {
        if password.isEmpty { try remove(id); return }
        var status = KeychainStatus.success
        for group in groups {
            status = backend.update(id, group: group, password: password)
            if status == KeychainStatus.itemNotFound { status = backend.add(id, group: group, password: password) }
            if status == KeychainStatus.success { return }
        }
        throw error(status, fixed: SecretError.writeFailed)
    }

    func get(_ id: String) throws -> String? {
        var failure: Int32?
        for group in groups {
            let (status, data) = backend.read(id, group: group)
            if status == KeychainStatus.itemNotFound { continue }
            guard status == KeychainStatus.success, let data, let password = String(data: data, encoding: .utf8)
            else { failure = failure ?? (status == KeychainStatus.success ? KeychainStatus.decode : status); continue }
            return password
        }
        if let status = failure { throw error(status, fixed: SecretError.readFailed) }
        return nil
    }

    func remove(_ id: String) throws {
        var failure: Int32?
        for group in groups {
            let status = backend.delete(id, group: group)
            if status != KeychainStatus.success && status != KeychainStatus.itemNotFound { failure = failure ?? status }
        }
        if let status = failure { throw error(status, fixed: SecretError.accessFailed) }
    }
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
    /** Die SecItem-Aufrufe, ohne eigene Entscheidung: Status und Daten gehen unverändert an `KeychainLogic`. */
    private struct SecItemBackend: KeychainBackend {
        let service: String

        private func query(_ id: String, group: String?) -> [String: Any] {
            var q: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: service,
                                    kSecAttrAccount as String: id]
            if let g = group { q[kSecAttrAccessGroup as String] = g }
            return q
        }

        private func attributes(_ password: String) -> [String: Any] {
            var a: [String: Any] = [kSecValueData as String: Data(password.utf8)]
            #if os(macOS)
            a[kSecAttrLabel as String] = Texte.schluesselEintragName
            #else
            // Widgets laden auch bei gesperrtem Gerät (nach dem ersten Entsperren), nie über iCloud
            a[kSecAttrAccessible as String] = kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
            #endif
            return a
        }

        func update(_ id: String, group: String?, password: String) -> Int32 {
            SecItemUpdate(query(id, group: group) as CFDictionary, attributes(password) as CFDictionary)
        }

        func add(_ id: String, group: String?, password: String) -> Int32 {
            SecItemAdd(query(id, group: group).merging(attributes(password)) { $1 } as CFDictionary, nil)
        }

        func read(_ id: String, group: String?) -> (status: Int32, data: Data?) {
            var q = query(id, group: group)
            q[kSecReturnData as String] = true
            q[kSecMatchLimit as String] = kSecMatchLimitOne
            var out: CFTypeRef?
            let status = SecItemCopyMatching(q as CFDictionary, &out)
            return (status, out as? Data)
        }

        func delete(_ id: String, group: String?) -> Int32 {
            SecItemDelete(query(id, group: group) as CFDictionary)
        }
    }

    private var logic: KeychainLogic {
        #if os(macOS)
        let text: ((Int32) -> String?)? = { SecCopyErrorMessageString($0, nil) as String? }
        #else
        let text: ((Int32) -> String?)? = nil
        #endif
        return KeychainLogic(backend: SecItemBackend(service: service), groups: groups, systemText: text)
    }

    func set(_ password: String, for id: String) throws { try logic.set(password, for: id) }
    func get(_ id: String) throws -> String? { try logic.get(id) }
    func remove(_ id: String) throws { try logic.remove(id) }
#else
    // Kein Apple-System (nur zum Übersetzen und Testen): kein Schlüsselspeicher, also gar nichts speichern (SI-2).
    private var unavailable: SecretError { SecretError(message: SecretError.accessFailed, status: -1) }
    func set(_ password: String, for id: String) throws { throw unavailable }
    func get(_ id: String) throws -> String? { throw unavailable }
    func remove(_ id: String) throws { throw unavailable }
#endif
}
