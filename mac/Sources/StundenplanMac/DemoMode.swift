import Foundation

/**
 * --demo und --bildschirmfotos: Beispieldaten in einem eigenen temporären Ordner – ohne Netz, ohne
 * Schlüsselbund, ohne den echten Datenordner anzufassen.
 */
enum DemoMode {
    /** Schlüsselspeicher, den es im Demo-Betrieb nicht gibt. */
    struct NoSecrets: SecretStore {
        private var error: SecretError { SecretError(message: "Im Demo-Betrieb gibt es keinen Schlüsselbund.", status: -1) }
        func set(_ password: String, for id: String) throws { throw error }
        func get(_ id: String) throws -> String? { throw error }
        func remove(_ id: String) throws { throw error }
    }

    /** Ein Eltern-Konto mit zwei Kindern und je ein Widget jeder Art. */
    static func store(_ now: DateTime = .now) throws -> Store {
        let dir = FileManager.default.temporaryDirectory
            .appendingPathComponent("StundenplanWidget-Demo-\(UUID().uuidString)", isDirectory: true)
        let store = try Store(dir: dir, secrets: NoSecrets())
        let account = Account(id: "demo", server: "demo.invalid", school: "gym-musterstadt", user: "eltern")
        try store.updateConfig { c in
            c.accounts = [account]
            c.widgets = WidgetKind.allCases.map { WidgetDef(id: $0.key, kind: $0) }
        }
        store.saveData(account, Demo.accounts(now)[0].data)
        return store
    }
}
