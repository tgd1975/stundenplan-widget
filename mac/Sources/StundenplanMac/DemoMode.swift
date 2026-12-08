import Foundation

/**
 * --demo und --bildschirmfotos: Beispieldaten in einem eigenen temporären Ordner – ohne Netz, ohne
 * Schlüsselbund, ohne den echten Datenordner anzufassen.
 */
enum DemoMode {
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
