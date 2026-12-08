import Foundation
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif

/*
 * Sperre über Prozesse und sicheres Lesen von Einstellungen (RF-3: RFB-7, RFB-10, RFB-11). Nur Foundation, damit es
 * unter Linux getestet werden kann; iPhone (App und Widgets) und Mac benutzen dasselbe.
 */

/** Eine Sitzung je Konto: Abruf, Verbindungstest und Diagnose laufen unter derselben flock-Sperre. */
enum FileLock {
    /**
     * Führt f unter der Sperre auf path aus. wait = false: nil, wenn ein anderer sie hält (der Aufrufer überspringt dann
     * seinen Abruf, der laufende lädt ohnehin neu). nil auch, wenn sich die Sperrdatei nicht öffnen lässt: dann wird
     * nicht ohne Sperre abgerufen.
     */
    static func run<T>(_ path: String, wait: Bool, _ f: () -> T) -> T? {
        let fd = open(path, O_CREAT | O_RDWR, 0o600)
        if fd < 0 { return nil }
        defer { close(fd) }
        if flock(fd, wait ? LOCK_EX : (LOCK_EX | LOCK_NB)) != 0 { return nil }
        defer { flock(fd, LOCK_UN) }
        return f()
    }
}

/** Ergebnis beim Lesen einer JSON-Datei. */
enum Loaded<T> {
    /** Es gibt die Datei nicht (erster Start). */
    case missing
    case value(T)
    /** Die Datei ist da, aber kein gültiges JSON dieser Form (beschädigt). */
    case corrupt
    /** Die Datei ist da, ließ sich aber nicht lesen (zum Beispiel Dateischutz vor dem ersten Entsperren). */
    case unavailable
}

enum SafeFile {
    static func load<T: Decodable>(_ type: T.Type, from url: URL) -> Loaded<T> {
        guard FileManager.default.fileExists(atPath: url.path) else { return .missing }
        guard let data = try? Data(contentsOf: url) else { return .unavailable }
        guard let value = try? JSONDecoder().decode(type, from: data) else { return .corrupt }
        return .value(value)
    }

    /** Name der zur Seite gelegten Kopie: config.unlesbar.json, config.unlesbar-2.json … */
    static func asideURL(_ url: URL, number: Int) -> URL {
        let base = url.deletingPathExtension().lastPathComponent
        let suffix = number <= 1 ? ".unlesbar" : ".unlesbar-\(number)"
        return url.deletingLastPathComponent().appendingPathComponent(base + suffix).appendingPathExtension(url.pathExtension)
    }

    /** Die zur Seite gelegten Kopien von url. */
    static func asideFiles(of url: URL) -> [URL] {
        (1...20).map { asideURL(url, number: $0) }.filter { FileManager.default.fileExists(atPath: $0.path) }
    }

    /** Legt eine unlesbare Datei zur Seite, ohne eine frühere Kopie zu überschreiben. Gibt das Ziel zurück, nil bei Misserfolg. */
    @discardableResult
    static func setAside(_ url: URL) -> URL? {
        for n in 1...20 {
            let target = asideURL(url, number: n)
            if FileManager.default.fileExists(atPath: target.path) { continue }
            return (try? FileManager.default.moveItem(at: url, to: target)) == nil ? nil : target
        }
        return nil
    }

    /** Meldung für den Benutzer, wenn die Einstellungen nicht lesbar waren und zur Seite gelegt wurden. */
    static let unreadableNote = "Die Einstellungen waren nicht lesbar. Die Datei wurde zur Seite gelegt (config.unlesbar.json) "
        + "und nichts überschrieben. Bitte die Zugänge neu eingeben."
    static let unavailableNote = "Die Einstellungen lassen sich gerade nicht lesen (zum Beispiel vor dem ersten Entsperren des Geräts). "
        + "Es wurde nichts gespeichert."
}

/** Speichern ist nicht möglich, weil die vorhandene Datei nicht gelesen werden konnte: sie wird nicht überschrieben. */
struct UnreadableStoreError: LocalizedError {
    var errorDescription: String? { SafeFile.unavailableNote }
}
struct WriteFailedError: LocalizedError {
    var errorDescription: String? { "Die Einstellungen konnten nicht gespeichert werden (Speicher voll oder gesperrt)." }
}
