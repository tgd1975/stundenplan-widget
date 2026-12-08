import Foundation
import WidgetKit

/**
 * Abruf aller Zugänge – seriell, eine Sitzung pro Zugang, über App und Widgets hinweg nur einer
 * gleichzeitig (Store.exclusive). Entspricht UpdateJobService/Repository auf Android.
 */
enum Refresher {
    /**
     * Muss der Zugang neu geladen werden? Bei falschen Zugangsdaten (-8504/-8500) nie automatisch
     * (Kontosperre vermeiden) – nur bei force (manuelles Aktualisieren).
     */
    static func due(_ data: AccountData, minAgeMillis: Int64, force: Bool = false, now: Date = Date()) -> Bool {
        if force { return true }
        if data.credentialsRejected { return false }
        if data.fetchedAt <= 0 { return true }
        let nowMs = Int64(now.timeIntervalSince1970 * 1000)
        let otherDay = DateTime(millis: data.fetchedAt).day != DateTime(date: now).day
        return nowMs - data.fetchedAt >= minAgeMillis || otherDay
    }

    /** Mindestalter für den automatischen Abruf (Einstellung, höchstens 5 min Puffer darunter). */
    static func minAge(_ cfg: Config) -> Int64 { Int64(max(10, cfg.refreshMinutes - 5)) * 60_000 }

    static func anyDue(_ cfg: Config) -> Bool {
        cfg.complete.contains { due(Store.loadData($0), minAgeMillis: minAge(cfg)) }
    }

    /** Ein Zugang sofort (blockierend) laden und speichern. Fehler behalten die alten Daten. */
    @discardableResult
    static func fetch(_ acc: Account) -> AccountData {
        let old = Store.loadData(acc)
        let password = Store.password(acc.id)
        var new: AccountData
        do {
            new = try Untis.fetchAccount(acc.server, acc.school, acc.user, password, className: acc.className, previous: old)
        } catch let e as UntisError {
            new = old
            new.error = e.message
            new.errorCode = e.code
        } catch {
            new = old
            new.error = "Interner Fehler: \(error.localizedDescription)"
            new.errorCode = 0
        }
        // Wurde der Zugang währenddessen geändert oder entfernt, Ergebnis verwerfen.
        if let cur = Store.loadConfig().account(acc.id), cur.cacheKey == acc.cacheKey, Store.password(acc.id) == password {
            Store.saveData(acc, new)
        }
        return new
    }

    /** Ohne Netz nicht bei jeder Timeline erneut versuchen: automatisch höchstens alle 5 Minuten. */
    static let retryPause: TimeInterval = 300

    /**
     * Alle fälligen Zugänge laden (blockierend). force = manuell: alle, auch nach falschem Passwort.
     * Liefert true, wenn mindestens ein Zugang abgerufen wurde.
     */
    @discardableResult
    static func run(force: Bool) -> Bool {
        let work: () -> Bool = {
            let cfg = Store.loadConfig()
            if !force, Date().timeIntervalSince1970 - Store.lastAttempt < retryPause { return false }
            let todo = cfg.complete.filter { due(Store.loadData($0), minAgeMillis: minAge(cfg), force: force) }
            if todo.isEmpty { return false }
            Store.setLoading(true)
            defer { Store.setLoading(false) }
            for acc in todo { fetch(acc) }
            return true
        }
        // Manuell (force) wartet auf einen laufenden Abruf; eine Timeline der Widgets wartet nicht – höchstens acht
        // Widgets blockierten sonst, und der laufende Abruf lädt alle Timelines ohnehin neu (RFB-10).
        return (force ? Store.exclusive(work) : Store.tryExclusive(work)) ?? false
    }

    /** Abruf außerhalb des Haupt-Threads, danach (wenn geladen wurde) alle Widgets neu zeichnen. */
    @discardableResult
    static func refresh(force: Bool) async -> Bool {
        let fetched = await Task.detached(priority: .userInitiated) { run(force: force) }.value
        if fetched || force { WidgetCenter.shared.reloadAllTimelines() }
        return fetched
    }
}
