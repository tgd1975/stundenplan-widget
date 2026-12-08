import Foundation

/**
 * Abruf aller Zugänge nacheinander (eine Sitzung je Konto). Ein Prozess, deshalb ohne Dateisperre.
 * Regeln wie ios/Shared/Refresher.swift bzw. windows/src/App.cs.
 */
final class Refresher {
    /** previous: die letzten Daten des Zugangs – bei einem Verbindungsfehler in einem Bereich bleiben sie stehen. */
    typealias Fetch = (_ acc: Account, _ password: String, _ previous: AccountData) throws -> AccountData

    /** Erfolglose Abrufe frühestens nach 5 Minuten erneut. */
    static let retryPause: TimeInterval = 300

    let store: Store
    private let fetcher: Fetch
    private let lock = NSLock()
    /** Eine Sitzung je Konto: Abruf, Verbindungstest und Diagnose laufen nie gleichzeitig (die Sperre gehört dem Store). */
    private var sessionLock: NSLock { store.sessionLock }
    private var lastAttempt: [String: Date] = [:]
    private var denied: Set<String> = []     // Schlüsselbund-Abfrage abgelehnt: nicht von selbst erneut fragen
    private var woke: Set<String> = []
    private var running = false
    private var pendingForce = false

    init(store: Store, fetcher: @escaping Fetch = Refresher.webUntis) {
        self.store = store
        self.fetcher = fetcher
    }

    static func webUntis(_ acc: Account, _ password: String, _ previous: AccountData) throws -> AccountData {
        try Untis.fetchAccount(acc.server, acc.school, acc.user, password, className: acc.className, previous: previous)
    }

    private func locked<T>(_ f: () -> T) -> T {
        lock.lock(); defer { lock.unlock() }
        return f()
    }

    var isLoading: Bool { locked { running } }

    /**
     * Muss der Zugang jetzt geladen werden? Nach „Passwort falsch“/„Schule nicht gefunden“ nie
     * automatisch (Kontosperre vermeiden), nur bei force („Jetzt aktualisieren“).
     */
    static func due(_ data: AccountData, minutes: Int, now: Date, lastAttempt: Date?, woke: Bool = false, force: Bool = false) -> Bool {
        if force { return true }
        if data.credentialsRejected { return false }
        if let last = lastAttempt {
            let pause = data.error.isEmpty ? 60 : retryPause
            if now.timeIntervalSince(last) < pause { return false }
        }
        if woke || data.fetchedAt <= 0 { return true }
        let nowMs = Int64(now.timeIntervalSince1970 * 1000)
        let otherDay = DateTime(millis: data.fetchedAt).day != DateTime(date: now).day
        return nowMs - data.fetchedAt >= Int64(minutes) * 60_000 || otherDay
    }

    /** Nach dem Aufwachen bzw. wenn wieder Netz da ist: ohne Wartezeit neu laden. */
    func wake(onlyFailed: Bool = false) {
        let accounts = store.loadConfig().complete.filter { !onlyFailed || !store.loadData($0).error.isEmpty }
        locked {
            for acc in accounts {
                woke.insert(acc.id)
                lastAttempt[acc.id] = nil
            }
        }
    }

    /** Zugang geändert: beim nächsten Lauf wieder normal behandeln. */
    func reset(_ id: String) {
        locked {
            lastAttempt[id] = nil
            denied.remove(id)
        }
    }

    /** Ein Zugang sofort (blockierend) laden und speichern. Fehler behalten die alten Daten. */
    func fetch(_ acc: Account) {
        let revision = store.revision(acc.id)
        var result = store.loadData(acc)
        func fail(_ message: String, _ code: Int) {
            result.error = message
            result.errorCode = code
        }
        do {
            try ServerRule.check(acc.server)                                   // SI-5
            // SI-2: ohne lesbares Passwort keine Anmeldung.
            guard let password = try store.secrets.get(acc.id), !password.isEmpty else {
                throw Untis.noPassword
            }
            result = try fetcher(acc, password, result)
        } catch let e as SecretError {
            if e.denied { locked { _ = denied.insert(acc.id) } }
            fail(e.message, 0)
        } catch let e as UntisError {
            fail(e.message, e.code)
        } catch {
            store.errors.log(error)
            fail("Interner Fehler beim Laden.", 0)
        }
        // Wurde der Zugang währenddessen geändert oder entfernt, Ergebnis verwerfen.
        guard store.revision(acc.id) == revision, store.loadConfig().account(acc.id)?.cacheKey == acc.cacheKey else { return }
        store.saveData(acc, result)
    }

    private func dueAccounts(force: Bool, now: Date) -> [Account] {
        let cfg = store.loadConfig()
        return cfg.complete.filter { acc in
            let (last, woken, refused) = locked { (lastAttempt[acc.id], woke.contains(acc.id), denied.contains(acc.id)) }
            if refused && !force { return false }
            return Refresher.due(store.loadData(acc), minutes: cfg.refreshMinutes, now: now, lastAttempt: last,
                                 woke: woken, force: force)
        }
    }

    /**
     * Alle fälligen Zugänge laden (blockierend, nur außerhalb des Haupt-Threads). force = manuell:
     * alle, auch nach falschem Passwort. Läuft schon ein Abruf, folgt ein erzwungener danach.
     * changed wird beim Start und nach jedem Zugang aufgerufen. Liefert true, wenn geladen wurde.
     */
    @discardableResult
    func run(force: Bool, now: Date = Date(), changed: () -> Void = {}) -> Bool {
        let free: Bool = locked {
            if running {
                if force { pendingForce = true }
                return false
            }
            running = true
            return true
        }
        if !free { return false }
        sessionLock.lock()
        var fetched = false
        var again = force
        repeat {
            let todo = dueAccounts(force: again, now: now)
            for acc in todo {
                locked {
                    lastAttempt[acc.id] = now
                    woke.remove(acc.id)
                    if again { denied.remove(acc.id) }
                }
                changed()
                fetch(acc)
                fetched = true
                changed()
            }
            again = locked {
                let p = pendingForce
                pendingForce = false
                return p
            }
        } while again
        sessionLock.unlock()
        locked { running = false }
        changed()
        return fetched
    }

    /**
     * Diagnose aller vollständigen Zugänge als Text im gemeinsamen Format (Diagnose im Datenkern, SI-7):
     * nur anonymisierte Antworten, nie Passwort, Token oder Sitzungsschlüssel. Blockierend, nur außerhalb
     * des Haupt-Threads. Wartet, bis ein laufender Abruf fertig ist.
     */
    func diagnose(now: DateTime = DateTime.now) -> String {
        sessionLock.lock()
        defer { sessionLock.unlock() }
        let ids = IdTable()   // Ersatznummern der Kennungen für den ganzen Bericht (SI-7)
        let entries = store.loadConfig().complete.enumerated().map { i, acc -> DiagnoseAccount in
            let number = i + 1
            do {
                try ServerRule.check(acc.server)                                   // SI-5
                // SI-2: ohne lesbares Passwort keine Anmeldung.
                guard let password = try store.secrets.get(acc.id), !password.isEmpty else {
                    return Diagnose.failed(index: number, error: Untis.noPassword.report)
                }
                return Diagnose.run(index: number, server: acc.server, school: acc.school, user: acc.user,
                                    password: password, className: acc.className, ids: ids)
            } catch let e as SecretError {
                return Diagnose.failed(index: number, error: "0: \(e.fixed)")
            } catch let e as UntisError {
                return Diagnose.failed(index: number, error: e.report)
            } catch {
                store.errors.log(error)
                return Diagnose.failed(index: number, error: Diagnose.foreignReport(error))
            }
        }
        return Diagnose.report(accounts: entries, created: now)
    }
}
