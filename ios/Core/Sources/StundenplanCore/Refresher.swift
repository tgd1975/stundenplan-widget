import Foundation

/**
 * Abruf aller Zugänge nacheinander (eine Sitzung je Konto). Gleich für iPhone (App und Widgets) und Mac; wie weit die
 * Sperre reicht und wo sich der Abruf seinen Stand merkt, bestimmt der Speicher (`SessionLock`, `RunState`).
 * Entspricht UpdateJobService/Repository auf Android.
 */
final class Refresher {
    /** previous: die letzten Daten des Zugangs – bei einem Verbindungsfehler in einem Bereich bleiben sie stehen. */
    typealias Fetch = (_ acc: Account, _ password: String, _ previous: AccountData) throws -> AccountData

    /** Erfolglose Abrufe frühestens nach 5 Minuten erneut. */
    static let retryPause: TimeInterval = 300

    let store: AccountStore
    private let fetcher: Fetch
    /** Mindestalter der Daten in Minuten aus der Einstellung – die Widgets des iPhones laden etwas früher. */
    private let minAge: (Int) -> Int
    /** Ein automatischer Abruf wartet auf die Sperre, statt auszusetzen (Mac); sonst nur ein manueller. */
    private let patient: Bool
    private let lock = NSLock()
    private var denied: Set<String> = []     // Schlüsselbund-Abfrage abgelehnt: nicht von selbst erneut fragen
    private var woke: Set<String> = []
    private var running = false
    private var pendingForce = false

    init(store: AccountStore, patient: Bool = false, fetcher: @escaping Fetch = Refresher.webUntis,
         minAge: @escaping (Int) -> Int = { $0 }) {
        self.store = store
        self.patient = patient
        self.minAge = minAge
        self.fetcher = fetcher
    }

    static func webUntis(_ acc: Account, _ password: String, _ previous: AccountData) throws -> AccountData {
        try Untis.fetchAccount(acc.server, acc.school, acc.user, password, className: acc.className, previous: previous)
    }

    private func locked<T>(_ f: () -> T) -> T {
        lock.lock(); defer { lock.unlock() }
        return f()
    }

    var isLoading: Bool { locked { running } || store.runState.isLoading }

    /**
     * Muss der Zugang jetzt geladen werden? Nach „Passwort falsch“/„Schule nicht gefunden“ nie
     * automatisch (Kontosperre vermeiden), nur bei force („Jetzt aktualisieren“).
     */
    static func due(_ data: AccountData, minutes: Int, now: Date, lastAttempt: Date?, woke: Bool = false, force: Bool = false) -> Bool {
        if force { return true }
        if data.credentialsRejected { return false }
        if let last = lastAttempt {
            // Nach einem Fehler gilt die Pause von 5 min ab dem Versuch (ab dem letzten Erfolg wäre sie sofort um), wie Linux und Android
            if !data.error.isEmpty { return now.timeIntervalSince(last) >= retryPause }
            if now.timeIntervalSince(last) < 60 { return false }
        }
        if woke || data.fetchedAt <= 0 { return true }
        let nowMs = Int64(now.timeIntervalSince1970 * 1000)
        let otherDay = DateTime(millis: data.fetchedAt).day != DateTime(date: now).day
        // Fehler ohne bekannten Versuch: 5 min ab dem letzten Erfolg
        let age = data.error.isEmpty ? Int64(minutes) * 60_000 : Int64(retryPause) * 1000
        return nowMs - data.fetchedAt >= age || otherDay
    }

    /** Nach dem Aufwachen bzw. wenn wieder Netz da ist: ohne Wartezeit neu laden. */
    func wake(onlyFailed: Bool = false) {
        let accounts = store.basicConfig().complete.filter { !onlyFailed || !store.loadData($0).error.isEmpty }
        locked { for acc in accounts { woke.insert(acc.id) } }
        for acc in accounts { store.runState.setAttempt(acc.id, nil) }
    }

    /** Zugang geändert: beim nächsten Lauf wieder normal behandeln. */
    func reset(_ id: String) {
        store.runState.setAttempt(id, nil)
        locked { _ = denied.remove(id) }
    }

    /** Ein Zugang sofort (blockierend) laden und speichern. Fehler behalten die alten Daten. */
    @discardableResult
    func fetch(_ acc: Account) -> AccountData {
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
            fail(Texte.fehlerProgramm, 0)           // nie die Beschreibung des Fehlers (SI-7)
        }
        // Wurde der Zugang währenddessen geändert oder entfernt, Ergebnis verwerfen.
        guard store.revision(acc.id) == revision, store.basicConfig().account(acc.id)?.cacheKey == acc.cacheKey else { return result }
        store.saveData(acc, result)
        return result
    }

    /** Ein Zugang sofort laden, nachdem er gespeichert wurde: wartet auf einen laufenden Abruf (eine Sitzung je Konto). */
    @discardableResult
    func fetchNow(_ acc: Account) -> AccountData? {
        reset(acc.id)
        return store.sessionLock.run(wait: true) { fetch(acc) }
    }

    private func dueAccounts(force: Bool, now: Date) -> [Account] {
        let cfg = store.basicConfig()
        return cfg.complete.filter { acc in
            let (woken, refused) = locked { (woke.contains(acc.id), denied.contains(acc.id)) }
            if refused && !force { return false }
            return Refresher.due(store.loadData(acc), minutes: minAge(cfg.refreshMinutes), now: now,
                                 lastAttempt: store.runState.lastAttempt(acc.id), woke: woken, force: force)
        }
    }

    /** Ist ein Zugang fällig (ohne zu laden)? Die Widgets des iPhones fragen das, bevor sie den Abruf anstoßen. */
    func anyDue(now: Date = Date()) -> Bool { !dueAccounts(force: false, now: now).isEmpty }

    /**
     * Alle fälligen Zugänge laden (blockierend, nur außerhalb des Haupt-Threads). force = manuell:
     * alle, auch nach falschem Passwort. Läuft schon ein Abruf, folgt ein erzwungener danach.
     * changed wird beim Start und nach jedem Zugang aufgerufen. Liefert true, wenn geladen wurde.
     * Ein manueller Abruf wartet auf die Sperre; ein automatischer setzt aus, wenn schon einer läuft – bei den Widgets
     * des iPhones blockierten sonst bis zu acht Timelines, und der laufende lädt sie ohnehin neu (RFB-10).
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
        let fetched = store.sessionLock.run(wait: force || patient) { () -> Bool in
            var fetched = false
            var again = force
            repeat {
                let todo = dueAccounts(force: again, now: now)
                if !todo.isEmpty { store.runState.setLoading(true) }
                for acc in todo {
                    store.runState.setAttempt(acc.id, now)
                    locked {
                        woke.remove(acc.id)
                        if again { denied.remove(acc.id) }
                    }
                    changed()
                    fetch(acc)
                    fetched = true
                    changed()
                }
                store.runState.setLoading(false)
                again = locked {
                    let p = pendingForce
                    pendingForce = false
                    return p
                }
            } while again
            return fetched
        }
        locked { running = false }
        changed()
        return fetched ?? false
    }

    /**
     * Diagnose aller vollständigen Zugänge als Text im gemeinsamen Format (Diagnose im Datenkern, SI-7):
     * nur anonymisierte Antworten, nie Passwort, Token oder Sitzungsschlüssel. Blockierend, nur außerhalb
     * des Haupt-Threads. Wartet, bis ein laufender Abruf fertig ist; lässt sich die Sperre nicht herstellen, steht ein
     * fester Satz da.
     */
    func diagnose(now: DateTime = DateTime.now) -> String {
        let report = store.sessionLock.run(wait: true) { () -> String in
            let ids = IdTable()   // Ersatznummern der Kennungen für den ganzen Bericht (SI-7)
            let entries = store.basicConfig().complete.enumerated().map { i, acc -> DiagnoseAccount in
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
        return report ?? Texte.diagnoseFehler
    }
}
