import XCTest
@testable import StundenplanCore
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif

/** RF-3: eine Sitzung je Konto (RFB-7), unlesbare Einstellungen nie überschreiben (RFB-11). */
final class SitzungSpeichernTests: StoreTestCase {
    // ---- RFB-7: der Verbindungstest wartet auf einen laufenden Abruf

    func testConnectionTestWaitsForTheRunningFetch() throws {
        Untis.allowLocalHttp = true
        try store.saveAccount(account(server: "http://127.0.0.1:1"), password: "geheim")
        let inside = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0), done = DispatchSemaphore(value: 0)
        let refresher = Refresher(store: store) { _, _, _ in
            inside.signal()
            release.wait()
            return AccountData(fetchedAt: 1)
        }
        let runner = Thread { refresher.run(force: true) }
        runner.start()
        inside.wait()                     // ein Abruf läuft und hält die Sperre
        var form = AccountForm()
        form.server = "http://127.0.0.1:1"
        form.school = "gym-musterstadt"
        form.user = "max"
        form.password = "geheim"
        let tested = NSLock()
        var testRan = false
        Thread {
            _ = try? form.test(self.store) { _, _, _ in tested.lock(); testRan = true; tested.unlock(); return AccountData() }
            done.signal()
        }.start()
        Thread.sleep(forTimeInterval: 0.3)
        tested.lock(); XCTAssertFalse(testRan, "der Verbindungstest meldet sich neben dem Abruf an"); tested.unlock()
        release.signal()
        XCTAssertEqual(done.wait(timeout: .now() + 5), .success)
        tested.lock(); XCTAssertTrue(testRan); tested.unlock()
    }

    func testDiagnosisWaitsForTheSameLock() throws {
        let done = DispatchSemaphore(value: 0), inside = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0)
        let refresher = Refresher(store: store)
        let lock = store.sessionLock
        Thread { _ = lock.run { inside.signal(); release.wait() } }.start()     // ein Abruf oder Test läuft
        inside.wait()
        Thread { _ = refresher.diagnose(); done.signal() }.start()
        XCTAssertEqual(done.wait(timeout: .now() + 0.3), .timedOut)
        release.signal()
        XCTAssertEqual(done.wait(timeout: .now() + 5), .success)
    }

    // ---- RFB-11: unlesbare Datei nie überschreiben

    func testCorruptConfigIsSetAsideNotOverwritten() throws {
        try store.saveAccount(account(), password: "x")
        let config = dir.appendingPathComponent("config.json")
        try Data("{ halb geschrieben".utf8).write(to: config)
        XCTAssertNil(store.setAsideNote)
        XCTAssertEqual(store.loadConfig().accounts, [])                  // gilt als leer, aber …
        let aside = dir.appendingPathComponent("config.unlesbar.json")
        XCTAssertEqual(try String(contentsOf: aside, encoding: .utf8), "{ halb geschrieben")   // … die Datei liegt zur Seite
        XCTAssertNotNil(store.setAsideNote)                              // und wird gemeldet
        XCTAssertFalse(FileManager.default.fileExists(atPath: config.path))
        try store.saveAccount(account("b2", user: "eltern"), password: "y")   // danach geht Speichern wieder
        XCTAssertEqual(try String(contentsOf: aside, encoding: .utf8), "{ halb geschrieben")   // die Kopie bleibt
        try Data("noch einmal kaputt".utf8).write(to: config)
        _ = store.loadConfig()
        XCTAssertEqual(try String(contentsOf: dir.appendingPathComponent("config.unlesbar-2.json"), encoding: .utf8), "noch einmal kaputt")
        XCTAssertEqual(try String(contentsOf: aside, encoding: .utf8), "{ halb geschrieben")   // nie überschrieben
    }

    func testUnavailableConfigIsLeftAlone() throws {
        if geteuid() == 0 { throw XCTSkip("als root ist jede Datei lesbar") }
        try store.saveAccount(account(), password: "x")
        let config = dir.appendingPathComponent("config.json")
        let before = try Data(contentsOf: config)
        XCTAssertEqual(chmod(config.path, 0), 0)
        defer { chmod(config.path, 0o600) }
        XCTAssertThrowsError(try store.saveAccount(account("b2", user: "eltern"), password: "y")) {
            XCTAssertTrue($0 is UnreadableStoreError)
        }
        XCTAssertEqual(chmod(config.path, 0o600), 0)
        XCTAssertEqual(try Data(contentsOf: config), before)             // unverändert, nicht zur Seite gelegt
        XCTAssertNil(store.setAsideNote)
        XCTAssertEqual(store.loadConfig().accounts.map { $0.id }, ["a1"])
    }

    func testMissingConfigStartsEmptyWithoutNote() throws {
        XCTAssertEqual(store.loadConfig().accounts, [])
        XCTAssertNil(store.setAsideNote)
        try store.saveAccount(account(), password: "x")
        XCTAssertEqual(store.loadConfig().accounts.map { $0.id }, ["a1"])
        XCTAssertEqual(try files(), ["config.json"])                     // keine Zwischendatei bleibt liegen
    }
}
