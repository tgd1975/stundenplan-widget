import Foundation

/*
 * Datenmodell – entspricht den Dataclasses in linux/untis.py (Referenzimplementierung) bzw.
 * core/Model.kt auf Android. Datumsangaben als yyyymmdd (Int), Uhrzeiten als hmm (Int, z. B. 745).
 * Codable für den Zwischenspeicher (Feldnamen wie in den anderen Plattformen).
 */

/** Fehler von WebUntis oder der Verbindung. code: JSON-RPC-Fehlercode, HTTP-Status oder 0. */
struct UntisError: Error, LocalizedError, Equatable {
    let code: Int
    let message: String
    /**
     * Fester Text für die Diagnose (SI-7): ohne Werte aus dem Zugang (Server, Schule, Benutzer, Klasse) und ohne
     * Text vom Server. Enthält `message` nichts Veränderliches, gilt sie selbst.
     */
    let fixed: String
    /** Keine Antwort, Zeitüberschreitung oder 5xx: die letzten Daten bleiben (RFE-1). */
    let connection: Bool
    /** Fehler des ganzen Zugangs (Anmeldung), nicht eines Bereichs. */
    var account: Bool
    /** Die Antwort ließ sich nicht lesen (Aufbau anders als erwartet), kein Netz- oder Rechtefehler. */
    let unexpected: Bool

    init(_ code: Int, _ message: String, fixed: String? = nil, connection: Bool = false, account: Bool = false,
         unexpected: Bool = false) {
        self.code = code
        self.message = message
        self.fixed = fixed ?? message
        self.connection = connection
        self.account = account
        self.unexpected = unexpected
    }

    /** Fehlertext im Diagnose-Bericht: „<Code>: <fester Text>“ (wie `UntisError.report` in linux/untis.py). */
    var report: String { "\(code): \(fixed)" }

    var errorDescription: String? { message }
}

struct MergeKey: Hashable {
    let subject, teacher, teacherOrg, room, roomOrg, code, lsType, info: String
    let teacherChanged, roomChanged: Bool
}

struct Lesson: Codable, Equatable {
    var date: Int
    var start: Int
    var end: Int
    var subject: String = ""
    var subjectLong: String = ""
    var teacher: String = ""
    var teacherLong: String = ""
    var teacherOrg: String = ""
    var teacherChanged: Bool = false
    var room: String = ""
    var roomLong: String = ""
    var roomOrg: String = ""
    var roomChanged: Bool = false
    var code: String = ""        // "", "cancelled", "irregular"
    var lsType: String = ""      // "ls", "ex" (Prüfung) …
    var info: String = ""
    var periodFrom: String = ""
    var periodTo: String = ""
    var classId: Int = 0
    var className: String = ""

    var cancelled: Bool { code == "cancelled" }
    var irregular: Bool { code == "irregular" }
    var exam: Bool { lsType == "ex" }
    var changed: Bool { irregular || teacherChanged || roomChanged }

    var mergeKey: MergeKey {
        MergeKey(subject: subject, teacher: teacher, teacherOrg: teacherOrg, room: room, roomOrg: roomOrg, code: code,
                 lsType: lsType, info: info, teacherChanged: teacherChanged, roomChanged: roomChanged)
    }
}

/** Zeitraster: day 1 = Sonntag … 7 = Samstag (WebUntis-Zählung). */
struct TimeUnit: Equatable {
    let day: Int
    let name: String
    let start: Int
    let end: Int
}

struct Homework: Codable, Equatable {
    var id: Int64
    var subject: String
    var dueDate: Int
    var date: Int = 0            // aufgegeben am
    var text: String = ""
    var remark: String = ""
    var completed: Bool = false
}

struct Exam: Codable, Equatable {
    var id: Int64
    var date: Int
    var start: Int = 0
    var end: Int = 0
    var subject: String = ""
    var kind: String = ""        // Art des Eintrags (Schularbeit, Test, …)
    var name: String = ""
    var text: String = ""
    var rooms: String = ""
    var teachers: String = ""
}

struct ClassregItem: Codable, Equatable {
    var kind: String             // "absence", "late", "entry"
    var date: Int
    var start: Int = 0
    var end: Int = 0
    var endDate: Int = 0
    var title: String = ""       // Grund / Kategorie
    var text: String = ""
    var subject: String = ""
    var status: String = ""      // Status der Abwesenheit (nur Abwesenheiten)
    var excused: Bool? = nil
}

struct Message: Codable, Equatable {
    var id: Int64
    var kind: String             // "message" (Mitteilung) oder "news" (Nachricht des Tages)
    var date: Int = 0
    var time: Int = 0
    var subject: String = ""
    var sender: String = ""
    var preview: String = ""
    var unread: Bool = false
}

struct Child: Codable, Equatable {
    var id: Int                  // Schüler-ID in WebUntis
    var name: String
    var classId: Int = 0
    var className: String = ""
}

struct ChildData: Codable, Equatable {
    var child: Child
    var lessons: [Lesson] = []
    var homework: [Homework] = []
    var exams: [Exam] = []
    var classreg: [ClassregItem] = []
    var errors: [String: String] = [:]   // Bereich → Fehlermeldung
    var errorsReport: [String: String] = [:]   // Bereich → fester Text für die Diagnose (nicht im Zwischenspeicher)

    private enum CodingKeys: String, CodingKey { case child, lessons, homework, exams, classreg, errors }
}

struct AccountData: Codable, Equatable {
    var children: [ChildData] = []
    var messages: [Message] = []
    var messagesError: String = ""
    var messagesErrorReport: String = ""   // fester Text für die Diagnose (nicht im Zwischenspeicher)
    var fetchedAt: Int64 = 0     // Millisekunden seit 1970
    var error: String = ""       // Kontofehler (Anmeldung, Netz)
    var errorCode: Int = 0
    var serverVersion: String = ""   // WebUntis-Version der Schule („2027.5.4“), leer = unbekannt

    private enum CodingKeys: String, CodingKey { case children, messages, messagesError, fetchedAt, error, errorCode, serverVersion }

    /** Falsche Zugangsdaten bzw. Schule: keine automatischen Wiederholungen (Kontosperre vermeiden). */
    var credentialsRejected: Bool { errorCode == -8504 || errorCode == -8500 }
}

struct OverviewItem: Equatable {
    var date: Int
    var time: Int
    var prio: Int                // 0 = am wichtigsten
    var kind: String             // "news", "message", "cancel", "change", "exam", "homework", "absence", "entry"
    var title: String
    var detail: String = ""
    var child: String = ""
}

struct DayView: Equatable {
    let date: Day
    let isToday: Bool
    let title: String
    let dateText: String
    let lessons: [Lesson]
}

struct SchoolInfo: Equatable, Identifiable, Hashable {
    let displayName: String
    let loginName: String
    let server: String
    let serverUrl: String
    let address: String

    var id: String { serverUrl + "|" + loginName }
}

// ---------------------------------------------------------------------- Hilfen

extension String {
    /** Kotlins ifEmpty / Pythons "x or y". */
    func ifEmpty(_ other: @autoclosure () -> String) -> String { isEmpty ? other() : self }

    var trimmed: String { trimmingCharacters(in: .whitespacesAndNewlines) }

    var isBlank: Bool { trimmed.isEmpty }
}

extension Array {
    /** Stabile Sortierung (Kotlins sortedWith ist stabil). */
    func stableSorted(by less: (Element, Element) -> Bool) -> [Element] {
        enumerated().sorted { a, b in
            if less(a.element, b.element) { return true }
            if less(b.element, a.element) { return false }
            return a.offset < b.offset
        }.map { $0.element }
    }
}

/** Lexikografischer Vergleich mehrerer Schlüssel (compareBy). */
func lexLess(_ a: [Int], _ b: [Int]) -> Bool {
    for (x, y) in zip(a, b) where x != y { return x < y }
    return a.count < b.count
}

extension AccountData {
    /// Ein Zwischenspeicher aus der Zeit vor der Version der Schule hat den Schlüssel noch nicht: dann „unbekannt“.
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        children = try c.decode([ChildData].self, forKey: .children)
        messages = try c.decode([Message].self, forKey: .messages)
        messagesError = try c.decode(String.self, forKey: .messagesError)
        fetchedAt = try c.decode(Int64.self, forKey: .fetchedAt)
        error = try c.decode(String.self, forKey: .error)
        errorCode = try c.decode(Int.self, forKey: .errorCode)
        serverVersion = try c.decodeIfPresent(String.self, forKey: .serverVersion) ?? ""
    }
}
