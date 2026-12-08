import Foundation

/**
 * Eine Sitzung je Konto (RFB-7): Abruf, Verbindungstest und Diagnose laufen nie gleichzeitig. Das Programm wählt,
 * wie weit die Sperre reicht – im Mac-Programm genügt ein Prozess, auf dem iPhone müssen App und Widgets
 * einander ausschließen (Datei).
 */
protocol SessionLock {
    /**
     * Führt f unter der Sperre aus. wait = false: nil, wenn ein anderer sie hält (der Aufrufer überspringt dann seinen
     * Abruf, der laufende lädt ohnehin neu). nil auch, wenn sich die Sperre nicht herstellen lässt: dann wird nicht
     * ohne Sperre abgerufen (RFB-10).
     */
    func run<T>(wait: Bool, _ f: () -> T) -> T?
}

extension SessionLock {
    func run<T>(_ f: () -> T) -> T? { run(wait: true, f) }
}

/** Sperre innerhalb eines Prozesses. */
final class ProcessLock: SessionLock {
    private let lock = NSLock()

    func run<T>(wait: Bool, _ f: () -> T) -> T? {
        if wait { lock.lock() } else if !lock.try() { return nil }
        defer { lock.unlock() }
        return f()
    }
}

/** Sperre über Prozesse (flock auf eine Datei im Datenordner): App und Widgets. */
struct FileSessionLock: SessionLock {
    let path: String

    func run<T>(wait: Bool, _ f: () -> T) -> T? { FileLock.run(path, wait: wait, f) }
}

/**
 * Was der Abruf sich merkt: wann zuletzt je Zugang versucht wurde (auch erfolglos) und ob gerade geladen wird.
 * Im Mac-Programm im Arbeitsspeicher, auf dem iPhone in einer Datei, weil jede Timeline der Widgets einen neuen
 * Prozess starten kann und die App die „Aktualisiere …“-Anzeige der Widgets setzt.
 */
protocol RunState: AnyObject {
    func lastAttempt(_ id: String) -> Date?
    func setAttempt(_ id: String, _ date: Date?)
    var isLoading: Bool { get }
    func setLoading(_ on: Bool)
}

/** Eine Anzeige „Aktualisiere …“ gilt höchstens so lange (ein abgestürzter Abruf hängt sie sonst fest). */
let loadingMaxSeconds: TimeInterval = 180

final class MemoryRunState: RunState {
    private let lock = NSLock()
    private var attempts: [String: Date] = [:]
    private var loadingSince: Date?

    func lastAttempt(_ id: String) -> Date? { lock.lock(); defer { lock.unlock() }; return attempts[id] }

    func setAttempt(_ id: String, _ date: Date?) { lock.lock(); defer { lock.unlock() }; attempts[id] = date }

    var isLoading: Bool {
        lock.lock(); defer { lock.unlock() }
        return loadingSince.map { Date().timeIntervalSince($0) < loadingMaxSeconds } ?? false
    }

    func setLoading(_ on: Bool) { lock.lock(); defer { lock.unlock() }; loadingSince = on ? Date() : nil }
}

/** runtime.json im Datenordner. */
final class FileRunState: RunState {
    private struct Runtime: Codable {
        var loadingSince: Double = 0
        var attempts: [String: Double] = [:]
    }

    private let url: URL
    private let lock = NSLock()

    init(url: URL) { self.url = url }

    private func read() -> Runtime {
        guard let d = try? Data(contentsOf: url) else { return Runtime() }
        return (try? JSONDecoder().decode(Runtime.self, from: d)) ?? Runtime()
    }

    private func update(_ f: (inout Runtime) -> Void) {
        lock.lock(); defer { lock.unlock() }
        var r = read()
        f(&r)
        if let d = try? JSONEncoder().encode(r) { try? PrivateFiles.write(d, to: url) }
    }

    func lastAttempt(_ id: String) -> Date? {
        lock.lock(); defer { lock.unlock() }
        return read().attempts[id].map { Date(timeIntervalSince1970: $0) }
    }

    func setAttempt(_ id: String, _ date: Date?) {
        update { $0.attempts[id] = date?.timeIntervalSince1970 }
    }

    var isLoading: Bool {
        lock.lock(); defer { lock.unlock() }
        let since = read().loadingSince
        return since > 0 && Date().timeIntervalSince1970 - since < loadingMaxSeconds
    }

    func setLoading(_ on: Bool) { update { $0.loadingSince = on ? Date().timeIntervalSince1970 : 0 } }
}
