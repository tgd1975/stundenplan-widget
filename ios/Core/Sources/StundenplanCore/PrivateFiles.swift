import Foundation
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif

/**
 * Dateien nur für den Benutzer (SI-6): Ordner 0700, Dateien 0600, unabhängig von der umask. Auf dem iPhone
 * zusätzlich der Dateischutz „bis zum ersten Entsperren“, damit die Widgets auch bei gesperrtem Gerät lesen.
 */
enum PrivateFiles {
    /** strict = false (iPhone): ein Ordner, dessen Rechte sich nicht setzen lassen (App Group), verhindert den Start nicht. */
    static func prepare(_ dir: URL, strict: Bool = true) throws {
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        do { try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: dir.path) } catch { if strict { throw error } }
        for name in (try? FileManager.default.contentsOfDirectory(atPath: dir.path)) ?? [] {
            chmod(dir.appendingPathComponent(name).path, 0o600)
        }
    }

    /** Erst vollständig in eine neue Datei mit 0600 schreiben, dann umbenennen. */
    static func write(_ data: Data, to url: URL) throws {
        let tmp = url.deletingLastPathComponent().appendingPathComponent(".\(url.lastPathComponent).\(UUID().uuidString)")
        let fd = open(tmp.path, O_WRONLY | O_CREAT | O_EXCL, 0o600)
        if fd < 0 { throw posix() }
        do {
            let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
            if fchmod(fd, 0o600) != 0 { throw posix() }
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
