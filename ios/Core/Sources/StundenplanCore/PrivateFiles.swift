import Foundation
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif

/**
 * Dateien nur für den Benutzer (SI-6): Ordner 0700, Dateien 0600, unabhängig von der umask. Auf dem iPhone
 * zusätzlich der Dateischutz „bis zum ersten Entsperren“, damit die Widgets auch bei gesperrtem Gerät lesen, und
 * kein Backup.
 */
enum PrivateFiles {
    /**
     * iPhone: Die Dateien des Speichers (Benutzer, Schule, Server, Stundenplan) kommen in kein Backup – weder ins
     * iCloud-Backup noch in eines am Computer –, wie unter Android (`allowBackup="false"`). Am Mac bleiben sie in der
     * Sicherung (Time Machine); die geht nicht in die iCloud. Veränderbar nur für Tests.
     */
    #if os(iOS)
    static var excludeFromBackup = true
    #else
    static var excludeFromBackup = false
    #endif

    /** Datei aus dem Backup nehmen (wenn `excludeFromBackup`). Scheitert das, wird geworfen – nichts still sichern. */
    static func markNoBackup(_ url: URL) throws {
        #if canImport(Darwin)
        guard excludeFromBackup else { return }
        var target = url
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try target.setResourceValues(values)
        #endif
    }

    /**
     * Beim Start: eine vorhandene Datei markieren, wenn sie es noch nicht ist. Scheitert das, bleibt der Speicher
     * benutzbar – das nächste Schreiben ersetzt die Datei durch eine markierte, der nächste Start versucht es wieder.
     */
    static func markExisting(_ url: URL) {
        #if canImport(Darwin)
        guard excludeFromBackup else { return }
        if (try? url.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup) == true { return }
        try? markNoBackup(url)
        #endif
    }

    /** Zwischendatei von `write` (`.<Datei des Speichers>.<UUID>`). */
    static func isTempFile(_ name: String) -> Bool {
        guard name.hasPrefix("."), let dot = name.lastIndex(of: "."), dot > name.startIndex else { return false }
        let base = String(name[name.index(after: name.startIndex)..<dot])
        return isStoreFile(base) && UUID(uuidString: String(name[name.index(after: dot)...])) != nil
    }

    /** Älter als das ist eine Zwischendatei liegen geblieben (Prozess beendet) – nie die eines laufenden Schreibens. */
    static let tempMaxAge: TimeInterval = 600

    /**
     * Die Dateien, die der Speicher selbst anlegt – nur an ihnen werden Rechte gesetzt, nie an fremden Dateien oder
     * Unterordnern (im Ordner der App Group liegt zum Beispiel `Library/`).
     */
    static func isStoreFile(_ name: String) -> Bool {
        ["config.json", "widgets.json", "runtime.json", "refresh.lock", "error.log"].contains(name)
            || (name.hasPrefix("config.unlesbar") && name.hasSuffix(".json"))
            || (name.hasPrefix("state-") && name.hasSuffix(".json"))
    }

    /**
     * ownFolder = true (Mac): ein Ordner nur für den Speicher, er bekommt 0700. ownFolder = false (iPhone): der Ordner
     * gehört dem System (Wurzel der App Group) und bleibt, wie er ist; den Schutz davor übernimmt die Sandbox.
     * Dateien des Speichers bekommen in beiden Fällen 0600.
     */
    static func prepare(_ dir: URL, ownFolder: Bool = true) throws {
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        if ownFolder { try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: dir.path) }
        for name in (try? FileManager.default.contentsOfDirectory(atPath: dir.path)) ?? [] {
            let path = dir.appendingPathComponent(name).path
            // nur gewöhnliche Dateien (attributesOfItem folgt keinem Link)
            let attributes = try? FileManager.default.attributesOfItem(atPath: path)
            guard attributes?[.type] as? FileAttributeType == .typeRegular else { continue }
            if isStoreFile(name) {
                chmod(path, 0o600)
                markExisting(URL(fileURLWithPath: path))
            } else if isTempFile(name), let changed = attributes?[.modificationDate] as? Date,
                      Date().timeIntervalSince(changed) > tempMaxAge {
                // liegen gebliebene Zwischendatei: mit Inhalt, aber ohne Namen des Speichers – weg damit
                unlink(path)
            }
        }
    }

    /** Erst vollständig in eine neue Datei mit 0600 (iPhone: ohne Backup) schreiben, dann umbenennen. */
    static func write(_ data: Data, to url: URL) throws {
        let tmp = url.deletingLastPathComponent().appendingPathComponent(".\(url.lastPathComponent).\(UUID().uuidString)")
        let fd = open(tmp.path, O_WRONLY | O_CREAT | O_EXCL, 0o600)
        if fd < 0 { throw posix() }
        do {
            let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
            if fchmod(fd, 0o600) != 0 { throw posix() }
            try markNoBackup(tmp)   // vor dem ersten Byte: die Daten stehen nie in einer Datei ohne Markierung
            try handle.write(contentsOf: data)
            try handle.close()
            #if os(iOS)
            try FileManager.default.setAttributes([.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication],
                                                  ofItemAtPath: tmp.path)
            #endif
            if rename(tmp.path, url.path) != 0 { throw posix() }
        } catch {
            unlink(tmp.path)
            throw error
        }
    }

    private static func posix() -> Error { NSError(domain: NSPOSIXErrorDomain, code: Int(errno)) }
}

/** error.log im selben Ordner: nur Fehlertyp und Stelle, nie Namen, Texte oder Serverantworten (SI-7). */
struct ErrorLog {
    let url: URL
    static let maxBytes = 100_000

    func log(_ error: Error, _ place: StaticString = #function) {
        let ns = error as NSError
        let line = "\(ISO8601DateFormatter().string(from: Date())) \(type(of: error)) \(ns.domain) \(ns.code) in \(place)\n"
        var data = (try? Data(contentsOf: url)) ?? Data()
        if data.count > Self.maxBytes { data = Data() }
        data.append(Data(line.utf8))
        try? PrivateFiles.write(data, to: url)
    }
}
