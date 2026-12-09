import XCTest
@testable import StundenplanCore

/** RF-3: eine Sitzung je Konto (Sperre über Prozesse), unlesbare Dateien nie überschreiben. */
final class SafeFileTests: XCTestCase {
    private var dir: URL!

    override func setUpWithError() throws {
        dir = FileManager.default.temporaryDirectory.appendingPathComponent("sw-safefile-\(UUID().uuidString)")
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
    }

    override func tearDownWithError() throws { try? FileManager.default.removeItem(at: dir) }

    // ---- Sperre

    func testLockRunsAndReleases() {
        let path = dir.appendingPathComponent("refresh.lock").path
        XCTAssertEqual(FileLock.run(path, wait: false) { 42 }, 42)
        XCTAssertEqual(FileLock.run(path, wait: false) { 43 }, 43)   // wieder frei
    }

    /** RFB-10: ein Widget (nicht blockierend) überspringt den Abruf, wenn schon einer läuft. */
    func testNonBlockingSkipsWhileAnotherRuns() {
        let path = dir.appendingPathComponent("refresh.lock").path
        let inside = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0)
        let holder = Thread {
            _ = FileLock.run(path, wait: true) { inside.signal(); release.wait() }
        }
        holder.start()
        inside.wait()
        var ran = false
        XCTAssertNil(FileLock.run(path, wait: false) { ran = true })
        XCTAssertFalse(ran)
        release.signal()
        while holder.isExecuting { Thread.sleep(forTimeInterval: 0.01) }
        XCTAssertEqual(FileLock.run(path, wait: false) { 1 }, 1)
    }

    /** RFB-7: Verbindungstest und Diagnose (blockierend) warten auf den laufenden Abruf. */
    func testBlockingWaitsForTheRunningFetch() {
        let path = dir.appendingPathComponent("refresh.lock").path
        let inside = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0), done = DispatchSemaphore(value: 0)
        var order: [String] = []
        let orderLock = NSLock()
        func add(_ s: String) { orderLock.lock(); order.append(s); orderLock.unlock() }
        Thread { _ = FileLock.run(path, wait: true) { inside.signal(); release.wait(); add("abruf") } }.start()
        inside.wait()
        Thread { _ = FileLock.run(path, wait: true) { add("test") }; done.signal() }.start()
        Thread.sleep(forTimeInterval: 0.3)
        orderLock.lock(); XCTAssertEqual(order, []); orderLock.unlock()   // der Test wartet
        release.signal()
        XCTAssertEqual(done.wait(timeout: .now() + 5), .success)
        orderLock.lock(); XCTAssertEqual(order, ["abruf", "test"]); orderLock.unlock()
    }

    func testNoLockWithoutLockFile() {
        // Sperrdatei nicht zu öffnen: nicht ohne Sperre abrufen
        var ran = false
        XCTAssertNil(FileLock.run(dir.appendingPathComponent("gibt-es-nicht/refresh.lock").path, wait: true) { ran = true })
        XCTAssertFalse(ran)
    }

    // ---- unlesbare Dateien

    private struct Doc: Codable, Equatable { var accounts: [String] }

    func testMissingValueCorrupt() throws {
        let url = dir.appendingPathComponent("config.json")
        guard case .missing = SafeFile.load(Doc.self, from: url) else { return XCTFail("missing") }
        try JSONEncoder().encode(Doc(accounts: ["a1"])).write(to: url)
        guard case .value(let d) = SafeFile.load(Doc.self, from: url) else { return XCTFail("value") }
        XCTAssertEqual(d, Doc(accounts: ["a1"]))
        try Data("{ halb".utf8).write(to: url)
        guard case .corrupt = SafeFile.load(Doc.self, from: url) else { return XCTFail("corrupt") }
    }

    func testUnreadableFileIsUnavailableNotCorrupt() throws {
        if geteuid() == 0 { throw XCTSkip("als root ist jede Datei lesbar") }
        let url = dir.appendingPathComponent("config.json")
        try Data("{}".utf8).write(to: url)
        chmod(url.path, 0)
        defer { chmod(url.path, 0o600) }
        guard case .unavailable = SafeFile.load(Doc.self, from: url) else { return XCTFail("unavailable") }
    }

    /** RFB-11: eine beschädigte Datei wird zur Seite gelegt, nie überschrieben – auch nicht beim zweiten Mal. */
    func testSetAsideNeverOverwrites() throws {
        let url = dir.appendingPathComponent("config.json")
        try Data("eins".utf8).write(to: url)
        let first = try XCTUnwrap(SafeFile.setAside(url))
        XCTAssertFalse(FileManager.default.fileExists(atPath: url.path))
        XCTAssertEqual(first.lastPathComponent, "config.unlesbar.json")
        try Data("zwei".utf8).write(to: url)
        let second = try XCTUnwrap(SafeFile.setAside(url))
        XCTAssertEqual(second.lastPathComponent, "config.unlesbar-2.json")
        XCTAssertEqual(try String(contentsOf: first, encoding: .utf8), "eins")
        XCTAssertEqual(try String(contentsOf: second, encoding: .utf8), "zwei")
        XCTAssertEqual(SafeFile.asideFiles(of: url).map { $0.lastPathComponent }, ["config.unlesbar.json", "config.unlesbar-2.json"])
    }
}
