import Foundation

/**
 * Eingaben für einen Zugang: Adresse aus dem Browser zerlegen, Schule übernehmen, Verbindung
 * testen, speichern. Vorlage: ios/App/AccountEditView.swift.
 */
struct AccountForm {
    var id: String?                 // nil = neuer Zugang
    var server = ""
    var school = ""
    var user = ""
    var password = ""               // leer bei bestehendem Zugang = unverändert
    var className = ""

    init() {}

    /** Bestehender Zugang – das Passwort wird nicht angezeigt und dafür auch nicht gelesen. */
    init(_ account: Account) {
        id = account.id
        server = AccountForm.shortServer(account.server)
        school = account.school
        user = account.user
        className = account.className
    }

    static func shortServer(_ server: String) -> String {
        server.hasPrefix("https://") ? String(server.dropFirst(8)) : server
    }

    /** Eine komplette WebUntis-Adresse im Serverfeld liefert auch den Schulnamen. */
    mutating func parseServerField() {
        let raw = server.trimmed
        if raw.isEmpty { return }
        let s = Untis.schoolFromUrl(raw)
        if !s.isEmpty { school = s }
        let norm = Untis.normalizeServer(raw)
        if !norm.isEmpty { server = AccountForm.shortServer(norm) }   // „http://“ bleibt sichtbar und wird abgelehnt
    }

    mutating func pick(_ s: SchoolInfo) {
        server = AccountForm.shortServer(s.serverUrl.isEmpty ? s.server : Untis.normalizeServer(s.serverUrl))
        school = s.loginName
    }

    func account(_ newId: String) -> Account {
        Account(id: id ?? newId, server: server.trimmed, school: school.trimmed, user: user.trimmed, className: className.trimmed)
    }

    private func checked(_ newId: String) throws -> Account {
        let acc = account(newId)
        if !acc.isComplete { throw UntisError(0, "Bitte Server, Schulname und Benutzername ausfüllen.") }
        try ServerRule.check(acc.server)          // SI-5: vor Verbindungstest und Speichern
        return acc
    }

    /** Das eingegebene Passwort, sonst das gespeicherte – nie ein leeres (SI-2). */
    private func passwordFor(_ store: Store) throws -> String {
        if !password.isEmpty { return password }
        if let id, let stored = try store.secrets.get(id), !stored.isEmpty { return stored }
        throw UntisError(0, "Bitte das Passwort eingeben.")
    }

    /** Verbindung testen (blockierend). */
    func test(_ store: Store, fetch: Refresher.Fetch = Refresher.webUntis) throws -> Tested {
        var input = self
        input.parseServerField()
        let acc = try input.checked("test")
        let pw = try passwordFor(store)
        return Tested(key: acc.cacheKey, password: password, data: try fetch(acc, pw))
    }

    /** Ergebnis von „Verbindung testen“ – wird beim Speichern übernommen, wenn die Eingaben gleich sind. */
    struct Tested {
        let key: String
        let password: String
        let data: AccountData
    }

    @discardableResult
    mutating func save(_ store: Store, tested: Tested? = nil) throws -> Account {
        parseServerField()
        let acc = try checked(store.newId(store.loadConfig().accounts.map { $0.id }))
        let old = store.loadConfig().account(acc.id)
        let changed = old?.cacheKey != acc.cacheKey || !password.isEmpty
        try store.saveAccount(acc, password: password.isEmpty ? nil : password)
        if changed, let t = tested, t.key == acc.cacheKey, t.password == password, !t.data.children.isEmpty {
            store.saveData(acc, t.data)
        }
        id = acc.id
        return acc
    }

    /** Gefundene Kinder und welche Bereiche verfügbar sind. */
    static func summary(_ data: AccountData) -> String {
        var s = "Verbindung OK."
        for cd in data.children {
            let entries = cd.classreg.filter { $0.kind == "entry" }.count
            let absences = cd.classreg.count - entries
            s += "\n\n✓ \(cd.child.name) (\(cd.child.className.ifEmpty("Klasse ?"))): \(cd.lessons.count) Stunden, " +
                "\(cd.homework.count) Hausübungen, \(cd.exams.count) Tests, \(entries) Klassenbucheinträge, \(absences) Abwesenheiten"
            if !cd.errors.isEmpty {
                s += "\n   nicht verfügbar – " + cd.errors.sorted { $0.key < $1.key }
                    .map { "\(Rules.sectionTitles[$0.key] ?? $0.key): \($0.value)" }.joined(separator: "; ")
            }
        }
        s += "\n\n" + (data.messagesError.isEmpty ? "✓ \(data.messages.count) Mitteilungen/Nachrichten"
                                                 : "Mitteilungen nicht verfügbar – \(data.messagesError)")
        if !data.error.isEmpty { s += "\n\n⚠ " + data.error }
        return s
    }

    /** Meldung zu einem Fehler beim Suchen, Testen, Speichern oder Entfernen. */
    static func message(_ error: Error) -> String {
        if let e = error as? SecretError { return e.message }
        if let e = error as? UntisError { return e.message }
        return (error as NSError).localizedDescription
    }
}
