import XCTest
@testable import StundenplanCore
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif

final class StoreTests: StoreTestCase {
    /** SI-3: Das Passwort steht in keiner Datei, nur im Schlüsselspeicher. */
    func testPasswordOnlyInSecretStore() throws {
        let password = "GanzGeheim-4711"
        try store.saveAccount(account(), password: password)
        store.saveData(account(), AccountData(fetchedAt: 1))
        XCTAssertEqual(secrets.items, ["a1": password])
        XCTAssertEqual(try files(), ["config.json", "state-a1.json"])
        for name in try files() {
            let text = try String(contentsOf: dir.appendingPathComponent(name), encoding: .utf8)
            XCTAssertFalse(text.contains(password), name)
            XCTAssertFalse(text.contains(Data(password.utf8).base64EncodedString()), name)
        }
    }

    /** SI-6: Ordner 0700, Dateien 0600 – auch mit umask 022 und 000. */
    func testPrivatePermissions() throws {
        for mask in [mode_t(0o022), mode_t(0)] {
            let before = umask(mask)
            defer { umask(before) }
            try store.saveAccount(account(), password: "x")
            store.saveData(account(), AccountData(fetchedAt: 1))
            store.errors.log(UntisError(1, "x"))
            XCTAssertEqual(try mode(dir), 0o700)
            for name in try files() { XCTAssertEqual(try mode(dir.appendingPathComponent(name)), 0o600, name) }
        }
        XCTAssertEqual(try files(), ["config.json", "error.log", "state-a1.json"])   // keine Reste vom Schreiben
    }

    /** SI-6: zu offene Rechte werden beim Start nachgezogen. */
    func testPermissionsAreTightenedOnStart() throws {
        try store.saveAccount(account(), password: "x")
        let config = dir.appendingPathComponent("config.json")
        XCTAssertEqual(chmod(config.path, 0o644), 0)
        XCTAssertEqual(chmod(dir.path, 0o755), 0)
        _ = try Store(dir: dir, secrets: secrets)
        XCTAssertEqual(try mode(dir), 0o700)
        XCTAssertEqual(try mode(config), 0o600)
    }

    /** SI-6: Rechte nur an den Dateien des Speichers – ein Unterordner (Library/ der App Group) und fremde Dateien bleiben. */
    func testSubfolderAndForeignFilesStayUntouched() throws {
        for ownFolder in [true, false] {
            let folder = FileManager.default.temporaryDirectory.appendingPathComponent("apple-test-\(UUID().uuidString)", isDirectory: true)
            defer { try? FileManager.default.removeItem(at: folder) }
            let library = folder.appendingPathComponent("Library", isDirectory: true)
            let foreign = folder.appendingPathComponent("fremd.txt")
            let config = folder.appendingPathComponent("config.json")
            try FileManager.default.createDirectory(at: library, withIntermediateDirectories: true)
            try Data("x".utf8).write(to: foreign)
            try Data("{}".utf8).write(to: config)
            XCTAssertEqual(chmod(folder.path, 0o755), 0)
            XCTAssertEqual(chmod(library.path, 0o755), 0)
            XCTAssertEqual(chmod(foreign.path, 0o644), 0)
            XCTAssertEqual(chmod(config.path, 0o644), 0)
            _ = try Store(dir: folder, secrets: secrets, ownFolder: ownFolder)
            XCTAssertEqual(try mode(config), 0o600)
            XCTAssertEqual(try mode(library), 0o755, "Unterordner bleibt betretbar")
            XCTAssertEqual(try mode(foreign), 0o644, "fremde Datei bleibt unangetastet")
            XCTAssertEqual(try mode(folder), ownFolder ? 0o700 : 0o755)
        }
    }

    /**
     * iPhone: Die Dateien des Speichers kommen in kein Backup (iCloud) – neu geschriebene, schon vorhandene und
     * zur Seite gelegte; fremde Dateien bleiben unangetastet. Auf Linux gibt es die Markierung nicht.
     */
    func testStoreFilesExcludedFromBackup() throws {
        // Die Kern-Tests laufen am Mac und unter Linux, nie als iOS: der Vorgabewert des iPhones steht deshalb im Quelltext.
        let source = try String(contentsOf: URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent()
            .appendingPathComponent("Sources/StundenplanCore/PrivateFiles.swift"), encoding: .utf8)
        XCTAssertTrue(source.contains("#if os(iOS)\n    static var excludeFromBackup = true\n    #else\n    static var excludeFromBackup = false\n"),
                      "iPhone: Dateien des Speichers ohne Backup, Mac und Linux mit")
        #if !os(iOS)
        XCTAssertFalse(PrivateFiles.excludeFromBackup, "Mac: Time Machine sichert weiter")
        #endif
        #if canImport(Darwin)
        func excluded(_ name: String) throws -> Bool? {
            try dir.appendingPathComponent(name).resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup
        }
        // Mac-Vorgabe: nichts wird markiert
        try store.saveAccount(account("m1"), password: "x")
        XCTAssertEqual(try excluded("config.json"), false)
        try FileManager.default.removeItem(at: dir.appendingPathComponent("config.json"))

        let before = PrivateFiles.excludeFromBackup
        PrivateFiles.excludeFromBackup = true
        defer { PrivateFiles.excludeFromBackup = before }
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        try Data("{}".utf8).write(to: dir.appendingPathComponent("state-alt.json"))   // vor dem Update angelegt
        try Data("x".utf8).write(to: dir.appendingPathComponent("fremd.txt"))
        let phone = try Store(dir: dir, secrets: secrets, ownFolder: false)
        try phone.saveAccount(account(), password: "x")
        phone.saveData(account(), AccountData(fetchedAt: 1))
        phone.errors.log(UntisError(1, "x"))
        FileRunState(url: dir.appendingPathComponent("runtime.json")).setLoading(true)
        for name in ["config.json", "state-a1.json", "state-alt.json", "error.log", "runtime.json"] {
            XCTAssertEqual(try excluded(name), true, name)
        }
        XCTAssertEqual(try excluded("fremd.txt"), false)
        try Data("kaputt".utf8).write(to: dir.appendingPathComponent("config.json"))   // überschreibt, Markierung bleibt
        _ = phone.loadConfig()
        XCTAssertEqual(try excluded("config.unlesbar.json"), true, "zur Seite gelegt, weiter ohne Backup")
        #endif
    }

    /** Liegen gebliebene Zwischendateien (Prozess beim Schreiben beendet) räumt der Start weg – laufende bleiben. */
    func testStartRemovesOrphanedTempFiles() throws {
        let old = dir.appendingPathComponent(".config.json.\(UUID().uuidString)")
        let fresh = dir.appendingPathComponent(".state-a1.json.\(UUID().uuidString)")
        let foreign = dir.appendingPathComponent(".fremd.txt.\(UUID().uuidString)")
        for url in [old, fresh, foreign] { try Data("{}".utf8).write(to: url) }
        let past = Date().addingTimeInterval(-PrivateFiles.tempMaxAge - 60)
        for url in [old, foreign] {
            try FileManager.default.setAttributes([.modificationDate: past], ofItemAtPath: url.path)
        }
        _ = try Store(dir: dir, secrets: secrets, ownFolder: false)
        XCTAssertFalse(FileManager.default.fileExists(atPath: old.path), "alt: weg")
        XCTAssertTrue(FileManager.default.fileExists(atPath: fresh.path), "läuft womöglich noch: bleibt")
        XCTAssertTrue(FileManager.default.fileExists(atPath: foreign.path), "nicht vom Speicher: bleibt")
        XCTAssertFalse(PrivateFiles.isTempFile(".config.json"))
        XCTAssertFalse(PrivateFiles.isTempFile("config.json.\(UUID().uuidString)"))
    }

    /** SI-6: Lässt sich der Ordner nicht anlegen, gibt es keinen Ausweichordner; nichts wird gespeichert, auch kein Passwort. */
    func testUnavailableStoreSavesNothingAnywhere() throws {
        let blocker = dir.appendingPathComponent("datei")
        try Data("x".utf8).write(to: blocker)   // unter einer Datei lässt sich kein Ordner anlegen
        let target = blocker.appendingPathComponent("store", isDirectory: true)
        XCTAssertThrowsError(try Store(dir: target, secrets: secrets))
        let before = try FileManager.default.contentsOfDirectory(atPath: FileManager.default.temporaryDirectory.path).sorted()
        let unavailable = Store(unavailable: target, secrets: secrets)
        XCTAssertFalse(unavailable.isAvailable)
        XCTAssertThrowsError(try unavailable.saveAccount(account(), password: "x")) { XCTAssertTrue($0 is StoreUnavailableError) }
        XCTAssertThrowsError(try unavailable.updateConfig { $0.accounts = [] })
        XCTAssertThrowsError(try unavailable.removeAccount("a1"))
        unavailable.saveData(account(), AccountData(fetchedAt: 1))
        unavailable.updateWidgetState("k") { $0.index = 1 }
        unavailable.errors.log(UntisError(1, "x"))
        XCTAssertEqual(secrets.items, [:])
        XCTAssertEqual(unavailable.loadConfig().accounts, [])
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: FileManager.default.temporaryDirectory.path).sorted(), before)
        XCTAssertEqual(try files(), ["datei"])
        XCTAssertEqual(StoreUnavailableError().errorDescription, Texte.einstSpeicherNichtVerfuegbar)
    }

    /** SI-6: Zugang entfernen löscht Passwort und Zwischenspeicher. */
    func testRemoveAccount() throws {
        try store.saveAccount(account(), password: "x")
        try store.saveAccount(account("b2", user: "eltern"), password: "y")
        store.saveData(account(), AccountData(fetchedAt: 1))
        try store.updateConfig { c in
            c.aliases = ["a1:1": "Max", "b2:2": "Mia"]
            c.birthdays = ["a1:1": "1.2."]
        }
        try store.removeAccount("a1")
        let cfg = store.loadConfig()
        XCTAssertEqual(cfg.accounts.map { $0.id }, ["b2"])
        XCTAssertEqual(cfg.aliases, ["b2:2": "Mia"])
        XCTAssertEqual(cfg.birthdays, [:])
        XCTAssertEqual(secrets.items, ["b2": "y"])
        XCTAssertEqual(try files(), ["config.json"])
    }

    /** SI-2: Schlägt der Schlüsselbund fehl, wird nichts gespeichert. */
    func testNothingSavedWithoutSecretStore() throws {
        secrets.failure = SecretError(message: "Schlüsselbund nicht verfügbar", status: -1)
        XCTAssertThrowsError(try store.saveAccount(account(), password: "x"))
        XCTAssertEqual(try files(), [])
        XCTAssertEqual(store.loadConfig().accounts, [])
    }

    func testNewAccountNeedsPassword() throws {
        XCTAssertThrowsError(try store.saveAccount(account(), password: nil))
        XCTAssertThrowsError(try store.saveAccount(account(), password: ""))
        XCTAssertEqual(store.loadConfig().accounts, [])
    }

    /** Neues Passwort: alter Stand samt „Passwort falsch“ gilt nicht mehr; ohne Passwort bleibt er. */
    func testNewPasswordDropsCache() throws {
        try store.saveAccount(account(), password: "falsch")
        store.saveData(account(), AccountData(fetchedAt: 1, error: "Passwort falsch", errorCode: -8504))
        let revision = store.revision("a1")
        try store.saveAccount(account(), password: nil)
        XCTAssertEqual(store.loadData(account()).errorCode, -8504)
        XCTAssertEqual(secrets.items["a1"], "falsch")
        try store.saveAccount(account(), password: "richtig")
        XCTAssertEqual(store.loadData(account()), AccountData())
        XCTAssertGreaterThan(store.revision("a1"), revision)
    }

    /** SI-7: Auch bei fremden Fehlern (mit Pfad, Name, Adresse in Text und Zusatzangaben) bleibt nur Typ, Bereich, Nummer und Stelle. */
    func testErrorLogOfForeignErrorsHasNoUserInfo() throws {
        let info: [String: Any] = [NSLocalizedDescriptionKey: "Max Muster bei gym-musterstadt", NSFilePathErrorKey: "/Users/max/Library/x",
                                   NSURLErrorFailingURLStringErrorKey: "https://\(MockDaten.server)/WebUntis"]
        store.errors.log(NSError(domain: NSCocoaErrorDomain, code: 513, userInfo: info))
        let text = try String(contentsOf: dir.appendingPathComponent("error.log"), encoding: .utf8)
        XCTAssertTrue(text.contains("NSCocoaErrorDomain 513"), text)
        for word in ["Max", "Muster", "gym-musterstadt", "/Users", "max", MockDaten.server, "WebUntis"] {
            XCTAssertFalse(text.contains(word), "Protokoll enthält „\(word)“: \(text)")
        }
    }

    /** SI-7: Im Protokoll stehen Fehlertyp und Stelle, keine Texte. */
    func testErrorLogWithoutMessages() throws {
        store.errors.log(UntisError(-8504, "Max Muster: geheimer Text"))
        let text = try String(contentsOf: dir.appendingPathComponent("error.log"), encoding: .utf8)
        XCTAssertTrue(text.contains("UntisError"), text)
        XCTAssertTrue(text.contains("testErrorLogWithoutMessages"), text)
        XCTAssertFalse(text.contains("Max Muster"), text)
        XCTAssertFalse(text.contains("geheim"), text)
    }

    // ---- gemeinsame Einstellungen (iPhone und Mac)

    func testSharedSettingsRoundtrip() throws {
        try store.updateConfig { c in
            c.refreshMinutes = 60
            c.shortNames = true
            c.showTeacher = false
            c.aliases = ["a1:1": "Max"]
            c.birthdays = ["a1:1": "14.03."]
            c.theme = ThemeSettings(theme: "saisonal", festival: "chanukka", islamicOffset: -1)
        }
        let cfg = try Store(dir: dir, secrets: secrets).loadConfig()
        XCTAssertEqual([cfg.refreshMinutes], [60])
        XCTAssertTrue(cfg.shortNames)
        XCTAssertFalse(cfg.showTeacher)
        XCTAssertEqual(cfg.aliases, ["a1:1": "Max"])
        XCTAssertEqual(cfg.birthdays, ["a1:1": "14.03."])
        XCTAssertEqual(cfg.theme, ThemeSettings(theme: "saisonal", festival: "chanukka", islamicOffset: -1))
    }

    /** RFB-28: das Abrufintervall ist frei von 5 bis 240 Minuten (wie unter Linux), alles andere wird zurechtgerückt. */
    func testRefreshIntervalIsFreeWithin5And240() throws {
        func minutes(_ json: String) throws -> Int {
            try Data(json.utf8).write(to: dir.appendingPathComponent("config.json"))
            return store.loadConfig().refreshMinutes
        }
        XCTAssertEqual(try minutes(#"{"refreshMinutes":45}"#), 45)
        XCTAssertEqual(try minutes(#"{"refreshMinutes":5}"#), 5)
        XCTAssertEqual(try minutes(#"{"refreshMinutes":240}"#), 240)
        XCTAssertEqual(try minutes(#"{"refreshMinutes":1}"#), 5)
        XCTAssertEqual(try minutes(#"{"refreshMinutes":9999}"#), 240)
        XCTAssertEqual(try minutes(#"{"refreshMinutes":"x"}"#), 30)
        XCTAssertEqual(try minutes(#"{}"#), 30)
    }

    func testUnknownThemeFallsBack() throws {
        try Data(#"{"theme":{"theme":"neon","festival":"quatsch","islamicOffset":9}}"#.utf8)
            .write(to: dir.appendingPathComponent("config.json"))
        let t = store.loadConfig().theme
        XCTAssertEqual([t.theme, t.festival], ["standard", ""])
        XCTAssertEqual(t.islamicOffset, 2)
    }

    // ---- Zustand der Widgets und Stand des Abrufs (iPhone)

    func testWidgetStateIsKeptPerKey() throws {
        XCTAssertEqual(store.widgetState("a|b"), WidgetState())
        store.updateWidgetState("a|b") { $0.index += 1 }
        store.updateWidgetState("a|b") { $0.index += 1; $0.section = "exams" }
        store.updateWidgetState("c") { $0.index = 5 }
        XCTAssertEqual(store.widgetState("a|b"), WidgetState(index: 2, section: "exams"))
        XCTAssertEqual(store.widgetState("c").index, 5)
        XCTAssertEqual(try mode(dir.appendingPathComponent("widgets.json")), 0o600)
    }

    func testFileRunStateSurvivesANewProcess() throws {
        let url = dir.appendingPathComponent("runtime.json")
        let first = FileRunState(url: url)
        let moment = Date(timeIntervalSince1970: 1_700_000_000)
        first.setAttempt("a1", moment)
        first.setLoading(true)
        let second = FileRunState(url: url)               // ein neuer Prozess liest dieselbe Datei
        XCTAssertEqual(second.lastAttempt("a1"), moment)
        XCTAssertNil(second.lastAttempt("b2"))
        XCTAssertTrue(second.isLoading)
        second.setLoading(false)
        second.setAttempt("a1", nil)
        XCTAssertFalse(first.isLoading)
        XCTAssertNil(first.lastAttempt("a1"))
        XCTAssertEqual(try mode(url), 0o600)
    }

    func testLoadingFlagExpires() throws {
        let url = dir.appendingPathComponent("runtime.json")
        let old = Date().timeIntervalSince1970 - 181
        try Data(#"{"loadingSince":\#(old),"attempts":{}}"#.utf8).write(to: url)
        XCTAssertFalse(FileRunState(url: url).isLoading)         // ein abgestürzter Abruf hält die Anzeige nicht fest
    }

    /** Auf dem iPhone halten App und Widgets die Sperre in einer Datei: ein Widget wartet nicht, die App schon. */
    func testFileSessionLockSkipsWithoutWaiting() throws {
        let lock = FileSessionLock(path: dir.appendingPathComponent("refresh.lock").path)
        let inside = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0), done = DispatchSemaphore(value: 0)
        Thread { _ = lock.run(wait: true) { inside.signal(); release.wait() }; done.signal() }.start()
        inside.wait()
        XCTAssertNil(lock.run(wait: false) { 1 })
        release.signal()
        XCTAssertEqual(done.wait(timeout: .now() + 5), .success)
        XCTAssertEqual(lock.run(wait: false) { 1 }, 1)
        XCTAssertEqual(try mode(dir.appendingPathComponent("refresh.lock")), 0o600)
    }

    func testProcessLockSkipsWithoutWaiting() throws {
        let lock = ProcessLock()
        let inside = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0), done = DispatchSemaphore(value: 0)
        Thread { _ = lock.run(wait: true) { inside.signal(); release.wait() }; done.signal() }.start()
        inside.wait()
        XCTAssertNil(lock.run(wait: false) { 1 })
        release.signal()
        XCTAssertEqual(done.wait(timeout: .now() + 5), .success)
        XCTAssertEqual(lock.run(wait: false) { 1 }, 1)
    }
}
