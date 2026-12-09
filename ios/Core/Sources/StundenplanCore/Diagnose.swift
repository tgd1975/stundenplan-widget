import Foundation

/*
 * Diagnose – Port von cmd_diagnose (linux/stundenplan.py) und anonymize (linux/untis.py). Die Regeln stehen
 * in linux/untis.py (Abschnitt „Diagnose“), die gemeinsamen Testfälle in
 * gemeinsam/faelle/diagnose.json.
 *
 * Eine Diagnose zeichnet die Antworten des WebUntis-Servers auf, damit sich ein Fehler auswerten
 * lässt, ohne dass persönliche Daten weitergegeben werden (SI-7): Aufbau und Aufzählungswerte
 * bleiben, Texte und Namen werden durch Platzhalter ersetzt, Listen auf 3 Einträge gekürzt.
 * Die Rohantwort verlässt die Sitzung nie: DiagnoseTrace anonymisiert beim Aufzeichnen.
 * Passwort, Token und Sitzungsschlüssel werden nicht aufgezeichnet; die Antwort der Anmeldung
 * enthält den Sitzungsschlüssel, der als Text zu einem Platzhalter wird.
 *
 * Dasselbe Format auf jeder Plattform (version 2): created, accounts[] mit account, error,
 * children, sectionErrors, messagesError, calls[] mit what, status, body.
 */

/**
 * Baum einer JSON-Antwort für die Diagnose: Reihenfolge der Schlüssel und der genaue Text der Zahlen bleiben
 * erhalten (die Nummerierung der Kennungen hängt von der Reihenfolge ab, und große Zahlen dürfen nicht überlaufen).
 */
enum DiagNode: Equatable {
    case null
    case bool(Bool)
    case number(String)          // Zahl als Text wie im JSON (oder Ersatznummer)
    case string(String)
    case array([DiagNode])
    case object([DiagMember])

    struct DiagMember: Equatable {
        let key: String
        var value: DiagNode
    }

    subscript(key: String) -> DiagNode? {
        if case .object(let members) = self { return members.first { $0.key == key }?.value }
        return nil
    }

    /** Liest einen Text als JSON (ganzer Text, Leerraum außen erlaubt); nil, wenn es keines ist. */
    static func parse(_ text: String) -> DiagNode? {
        var r = JSONReader(Array(text.utf8))
        r.skipSpace()
        guard let v = try? r.diagValue() else { return nil }
        r.skipSpace()
        return r.atEnd ? v : nil
    }
}

extension JSONReader {
    fileprivate mutating func diagValue() throws -> DiagNode {
        skipSpace()
        guard i < b.count else { throw Failure() }
        switch b[i] {
        case UInt8(ascii: "{"): return try diagObject()
        case UInt8(ascii: "["): return try diagArray()
        case UInt8(ascii: "\""): return .string(try string())
        case UInt8(ascii: "t"): try literal("true"); return .bool(true)
        case UInt8(ascii: "f"): try literal("false"); return .bool(false)
        case UInt8(ascii: "n"): try literal("null"); return .null
        default: return try diagNumber()
        }
    }

    private mutating func diagObject() throws -> DiagNode {
        i += 1
        var members: [DiagNode.DiagMember] = []
        var index: [String: Int] = [:]
        skipSpace()
        if i < b.count, b[i] == UInt8(ascii: "}") { i += 1; return .object(members) }
        while true {
            skipSpace()
            guard i < b.count, b[i] == UInt8(ascii: "\"") else { throw Failure() }
            let k = try string()
            skipSpace()
            guard i < b.count, b[i] == UInt8(ascii: ":") else { throw Failure() }
            i += 1
            let v = try diagValue()
            // doppelter Schlüssel: der spätere Wert gewinnt, die Stelle bleibt (wie json.loads in Python)
            if let at = index[k] { members[at].value = v } else { index[k] = members.count; members.append(.init(key: k, value: v)) }
            skipSpace()
            guard i < b.count else { throw Failure() }
            if b[i] == UInt8(ascii: ",") { i += 1; continue }
            if b[i] == UInt8(ascii: "}") { i += 1; return .object(members) }
            throw Failure()
        }
    }

    private mutating func diagArray() throws -> DiagNode {
        i += 1
        var items: [DiagNode] = []
        skipSpace()
        if i < b.count, b[i] == UInt8(ascii: "]") { i += 1; return .array(items) }
        while true {
            items.append(try diagValue())
            skipSpace()
            guard i < b.count else { throw Failure() }
            if b[i] == UInt8(ascii: ",") { i += 1; continue }
            if b[i] == UInt8(ascii: "]") { i += 1; return .array(items) }
            throw Failure()
        }
    }

    /** JSON-Zahl: -?(0|[1-9][0-9]*)(.[0-9]+)?([eE][+-]?[0-9]+)? – der Text bleibt, wie er ist. */
    private mutating func diagNumber() throws -> DiagNode {
        let start = i
        func digits() -> Int {
            var n = 0
            while i < b.count, b[i] >= 0x30, b[i] <= 0x39 { i += 1; n += 1 }
            return n
        }
        if i < b.count, b[i] == UInt8(ascii: "-") { i += 1 }
        guard i < b.count else { throw Failure() }
        if b[i] == UInt8(ascii: "0") { i += 1 } else if digits() == 0 { throw Failure() }
        if i < b.count, b[i] == UInt8(ascii: ".") {
            i += 1
            if digits() == 0 { throw Failure() }
        }
        if i < b.count, b[i] == UInt8(ascii: "e") || b[i] == UInt8(ascii: "E") {
            i += 1
            if i < b.count, b[i] == UInt8(ascii: "+") || b[i] == UInt8(ascii: "-") { i += 1 }
            if digits() == 0 { throw Failure() }
        }
        return .number(String(decoding: b[start..<i], as: UTF8.self))
    }
}

/** Ersatznummern für Kennungen: 1, 2, 3 … in der Reihenfolge des ersten Auftretens, für einen ganzen Bericht. */
final class IdTable {
    private var numbers: [String: Int] = [:]

    /** `text` ist die Kennung als Dezimaltext ohne führende Nullen. */
    func alias(_ text: String) -> Int {
        if let n = numbers[text] { return n }
        let n = numbers.count + 1
        numbers[text] = n
        return n
    }
}

/** Aufzeichnung der Antworten einer Sitzung, schon anonymisiert. */
final class DiagnoseTrace {
    struct Call {
        let what: String
        let status: Int
        let body: DiagNode
    }

    private(set) var calls: [Call] = []
    private let ids: IdTable

    init(ids: IdTable = IdTable()) { self.ids = ids }

    private func add(_ what: String, _ status: Int, _ node: DiagNode) {
        calls.append(Call(what: what, status: status, body: Diagnose.anonymize(node, ids: ids)))
    }

    /** Antwort eines JSON-RPC-Aufrufs: `result`, sonst `error` (wie `root.get("result", root.get("error"))`). */
    func recordRpc(_ method: String, _ status: Int, _ text: String) {
        let root = DiagNode.parse(text) ?? .null
        add("rpc:\(method)", status, root["result"] ?? root["error"] ?? .null)
    }

    /** Antwort eines REST- oder älteren Aufrufs. */
    func recordBody(_ path: String, _ status: Int, _ text: String) {
        add(path, status, DiagNode.parse(text) ?? .null)
    }

    /** Fehlerantwort: die ersten 500 Zeichen als Text (also ein Platzhalter). */
    func recordFailure(_ path: String, _ status: Int, _ text: String) {
        add(path, status, .string(String(text.unicodeScalars.prefix(500))))
    }
}

/** Ergebnis für einen Zugang. */
struct DiagnoseAccount {
    let index: Int                 // ab 1
    var error: String?
    var serverVersion: String = ""   // nur Ziffern und Punkte, "" = unbekannt
    var children: Int?
    var sectionErrors: [[String: String]]?
    var messagesError: String?
    var calls: [DiagnoseTrace.Call] = []
}

enum Diagnose {
    /** Hinweis nach dem Erstellen (Wortlaut wie unter Linux). */
    static let hint = Texte.diagnoseNachher

    static let keepStringKeys: Set<String> = [
        "type", "status", "code", "lstype", "cellState", "roles", "errorCode", "dateRangeType",
        "availableTimetables", "icons", "excuseStatus", "resourceType", "lessonType", "activityType",
        "views", "permissions", "messageKey", "role", "timetableType", "layout",
    ]

    /** Reihenfolge der Bereiche in `sectionErrors` (wie beim Abruf). */
    static let sectionOrder = ["timetable", "homework", "exams", "classreg", "absences"]

    /** DATE_RE: ganzes Datum, Zeit oder Zeitpunkt (nur ASCII-Ziffern). */
    private static let dateRe = try! NSRegularExpression(
        pattern: #"\A(?:[0-9]{4}-[0-9]{2}-[0-9]{2}([T ][0-9]{2}:[0-9]{2}(:[0-9]{2}(\.[0-9]{1,9})?)?)?(Z|[+-][0-9]{2}:?[0-9]{2})?"#
            + #"|[0-9]{1,2}:[0-9]{2}(:[0-9]{2})?)\z"#)

    private static func isDate(_ s: String) -> Bool {
        dateRe.firstMatch(in: s, range: NSRange(s.startIndex..., in: s)) != nil
    }

    /** ENUM_RE: ein Aufzählungswert – nur A-Z a-z 0-9 _ -, 1 bis 40 Zeichen (kein Punkt, Doppelpunkt, Leerzeichen). */
    static func isEnum(_ s: String) -> Bool {
        let n = s.unicodeScalars.count
        guard (1...40).contains(n) else { return false }
        return s.unicodeScalars.allSatisfy {
            ($0.value >= 0x30 && $0.value <= 0x39) || ($0.value >= 0x41 && $0.value <= 0x5A) || ($0.value >= 0x61 && $0.value <= 0x7A)
                || $0 == "_" || $0 == "-"
        }
    }

    /** Schlüssel einer Kennung: „id“ oder eine Endung auf Id, id, ID, Ids, ids, IDs. */
    static func isIdKey(_ key: String) -> Bool {
        key == "id" || ["Id", "id", "ID", "Ids", "ids", "IDs"].contains { key.utf8.count >= $0.utf8.count && key.utf8.suffix($0.utf8.count).elementsEqual($0.utf8) }
    }

    private static func isAsciiDigits(_ s: String) -> Bool {
        !s.isEmpty && s.unicodeScalars.allSatisfy { $0.value >= 0x30 && $0.value <= 0x39 }
    }

    /**
     * Wert einer JSON-Zahl als Dezimalzahl: Vorzeichen, Ziffern ohne führende und angehängte Nullen und die Zahl der
     * Stellen vor dem Komma (`point`, als Text ohne Längengrenze). Nichts wird ausgeschrieben oder gerundet; gleich
     * ist, was mathematisch gleich ist: 1234, 1234.0, 1.234e3, 12340e-1, 1234e0000000 und der Schlüssel „01234“.
     */
    struct DecimalValue: Equatable {
        let negative: Bool
        let digits: String      // "" = null
        let point: String       // Stellen vor dem Komma als ganze Zahl in Textform (kann negativ und beliebig groß sein)

        var isZero: Bool { digits.isEmpty }
        var isPositive: Bool { !negative && !isZero }

        /** Vergleichsschlüssel: gleiche Zahl, gleicher Schlüssel (nur zum Vergleichen, nicht für den Bericht). */
        var key: String { isZero ? "0" : (negative ? "-" : "") + digits + "E" + point }

        init?(_ raw: String) {
            var s = Substring(raw)
            let neg = s.first == "-"
            if neg { s = s.dropFirst() }
            var mantissa = s
            var exponent = BigInteger(0)
            if let e = s.firstIndex(where: { $0 == "e" || $0 == "E" }) {
                mantissa = s[s.startIndex..<e]
                var expText = s[s.index(after: e)...]
                let expNegative = expText.first == "-"
                if expText.first == "+" || expText.first == "-" { expText = expText.dropFirst() }
                guard !expText.isEmpty, expText.allSatisfy({ $0.isASCII && $0.isNumber }) else { return nil }
                exponent = BigInteger(negative: expNegative, digits: expText)
            }
            let parts = mantissa.split(separator: ".", omittingEmptySubsequences: false)
            guard let intPart = parts.first, parts.count <= 2, !intPart.isEmpty,
                  (intPart + (parts.count == 2 ? parts[1] : "")).allSatisfy({ $0.isASCII && $0.isNumber }) else { return nil }
            var all = Substring(intPart + (parts.count == 2 ? parts[1] : ""))
            var shift = intPart.count
            while all.first == "0" { all = all.dropFirst(); shift -= 1 }
            while all.last == "0" { all = all.dropLast() }
            negative = neg
            digits = String(all)
            point = all.isEmpty ? "0" : exponent.adding(shift).text
        }
    }

    /** Ganze Zahl beliebiger Größe, nur so viel, wie der Exponent einer Zahl braucht: Text lesen, eine kleine Zahl addieren. */
    struct BigInteger: Equatable {
        private(set) var negative: Bool
        private(set) var magnitude: [UInt8]     // Ziffern 0–9, höchste zuerst, ohne führende Nullen; leer = 0

        init(_ value: Int) {
            negative = value < 0
            magnitude = Array(String(value.magnitude).utf8).map { $0 - 0x30 }
            if value == 0 { magnitude = [] }
        }

        init(negative: Bool, digits: Substring) {
            var m = Array(digits.utf8).map { $0 - 0x30 }
            while m.first == 0 { m.removeFirst() }
            magnitude = m
            self.negative = negative && !m.isEmpty
        }

        var text: String { magnitude.isEmpty ? "0" : (negative ? "-" : "") + String(decoding: magnitude.map { $0 + 0x30 }, as: UTF8.self) }

        func adding(_ delta: Int) -> BigInteger {
            let d = BigInteger(delta)
            if negative == d.negative || d.magnitude.isEmpty {
                var r = self
                r.magnitude = BigInteger.add(magnitude, d.magnitude)
                if r.magnitude.isEmpty { r.negative = false } else if magnitude.isEmpty { r.negative = d.negative }
                return r
            }
            // verschiedene Vorzeichen: die kleinere Größe von der größeren abziehen
            let cmp = BigInteger.compare(magnitude, d.magnitude)
            if cmp == 0 { return BigInteger(0) }
            var r = self
            if cmp > 0 {
                r.magnitude = BigInteger.subtract(magnitude, d.magnitude)
            } else {
                r.magnitude = BigInteger.subtract(d.magnitude, magnitude)
                r.negative = d.negative
            }
            return r
        }

        private static func compare(_ a: [UInt8], _ b: [UInt8]) -> Int {
            if a.count != b.count { return a.count < b.count ? -1 : 1 }
            for (x, y) in zip(a, b) where x != y { return x < y ? -1 : 1 }
            return 0
        }

        private static func add(_ a: [UInt8], _ b: [UInt8]) -> [UInt8] {
            var out: [UInt8] = []
            var carry: UInt8 = 0
            var i = a.count - 1, j = b.count - 1
            while i >= 0 || j >= 0 || carry > 0 {
                let sum = (i >= 0 ? a[i] : 0) + (j >= 0 ? b[j] : 0) + carry
                out.append(sum % 10)
                carry = sum / 10
                i -= 1
                j -= 1
            }
            return Array(out.reversed())
        }

        /** a − b, a ≥ b. */
        private static func subtract(_ a: [UInt8], _ b: [UInt8]) -> [UInt8] {
            var out: [UInt8] = []
            var borrow: Int = 0
            var j = b.count - 1
            for i in stride(from: a.count - 1, through: 0, by: -1) {
                var v = Int(a[i]) - borrow - (j >= 0 ? Int(b[j]) : 0)
                if v < 0 { v += 10; borrow = 1 } else { borrow = 0 }
                out.append(UInt8(v))
                j -= 1
            }
            var r = Array(out.reversed())
            while r.first == 0 { r.removeFirst() }
            return r
        }
    }

    /**
     * Struktur und Aufzählungswerte behalten, Texte, Namen und Kennungen ersetzen, Listen auf 3 Einträge kürzen.
     * Die Regeln stehen bei `anonymize` in linux/untis.py; `ids` ist die Zuordnung Kennung → Ersatznummer eines
     * ganzen Berichts. Die Länge zählt Unicode-Codepunkte wie Python (nicht `count`).
     */
    static func anonymize(_ v: DiagNode, key: String = "", depth: Int = 0, ids: IdTable = IdTable()) -> DiagNode {
        if depth > 12 { return .string("…") }
        if key.lowercased().contains("birth") {
            switch v {
            case .null, .bool: break
            default: return .string("<Datum>")
            }
        }
        switch v {
        case .object(let members):
            var out: [DiagNode.DiagMember] = []
            var index: [String: Int] = [:]
            for m in members {
                let nk = isAsciiDigits(m.key) ? String(ids.alias(DecimalValue(m.key)?.key ?? m.key)) : m.key
                let value = anonymize(m.value, key: m.key, depth: depth + 1, ids: ids)
                // zwei Schlüssel mit derselben Nummer: der spätere gewinnt, die Stelle bleibt (wie bei einem Dictionary)
                if let at = index[nk] { out[at].value = value } else { index[nk] = out.count; out.append(.init(key: nk, value: value)) }
            }
            return .object(out)
        case .array(let a):
            var items = a.prefix(3).map { anonymize($0, key: key, depth: depth + 1, ids: ids) }
            if a.count > 3 { items.append(.string("… \(a.count) Einträge insgesamt")) }
            return .array(items)
        case .string(let s):
            if (keepStringKeys.contains(key) && isEnum(s)) || isDate(s) || ["", "true", "false"].contains(s) { return v }
            return .string("<Text, \(s.unicodeScalars.count) Zeichen>")
        case .number(let raw):
            if isIdKey(key), let d = DecimalValue(raw), d.isPositive { return .number(String(ids.alias(d.key))) }
            return v
        default:
            return v
        }
    }

    /** Name des Fehlertyps für die Diagnose („0: <Typname>“, „Keine Verbindung (<Typname>)“): nie die Meldung. */
    static func typeName(_ error: Error) -> String {
        if let e = error as? URLError {
            // Namen wie unter Linux, damit Berichte vergleichbar bleiben
            switch e.code {
            case .timedOut: return "TimeoutError"
            case .cannotConnectToHost: return "ConnectionRefusedError"
            case .secureConnectionFailed, .serverCertificateHasBadDate, .serverCertificateUntrusted,
                 .serverCertificateHasUnknownRoot, .serverCertificateNotYetValid, .clientCertificateRejected,
                 .clientCertificateRequired:
                return "SSLCertVerificationError"
            default: return "URLError"
            }
        }
        let name = String(describing: type(of: error)).unicodeScalars.filter {
            ($0.value >= 0x30 && $0.value <= 0x39) || ($0.value >= 0x41 && $0.value <= 0x5A) || ($0.value >= 0x61 && $0.value <= 0x7A) || $0 == "_"
        }
        return name.isEmpty ? "Error" : String(String.UnicodeScalarView(name))
    }

    /**
     * Einen Zugang abrufen und mitschneiden (blockierend, nicht im Haupt-Thread aufrufen).
     * Anmeldefehler stehen als `error` (fester Text), Fehler einzelner Bereiche in `sectionErrors`.
     * `ids` für alle Zugänge eines Berichts dieselbe Tabelle.
     */
    static func run(index: Int, server: String, school: String, user: String, password: String,
                    className: String = "", today: Day = DateTime.now.day, ids: IdTable = IdTable()) -> DiagnoseAccount {
        let trace = DiagnoseTrace(ids: ids)
        var entry = DiagnoseAccount(index: index)
        if password.isEmpty {
            entry.error = Untis.noPassword.report      // SI-2: ohne Passwort keine Anmeldung
            return entry
        }
        do {
            let data = try Untis.fetchAccount(server, school, user, password, className: className, today: today, trace: trace)
            entry.serverVersion = data.serverVersion
            entry.children = data.children.count
            entry.sectionErrors = data.children.map { $0.errorsReport }
            entry.messagesError = data.messagesErrorReport
        } catch let e as UntisError {
            entry.error = e.report
        } catch {
            entry.error = foreignReport(error)
        }
        entry.calls = trace.calls
        return entry
    }

    /** Fehlertext für eine fremde Ausnahme (nicht aus der Untis-Schicht): nur der Typ (SI-7). */
    static func foreignReport(_ error: Error) -> String { "0: \(typeName(error))" }

    /** Zugang, dessen Abruf gar nicht erst möglich war (zum Beispiel Schlüsselbund gesperrt): fester Fehlertext. */
    static func failed(index: Int, error: String) -> DiagnoseAccount {
        var entry = DiagnoseAccount(index: index)
        entry.error = error
        return entry
    }

    /** Der Bericht als Text im Format von `json.dumps(report, indent=1, ensure_ascii=False)`. */
    static func report(accounts: [DiagnoseAccount], created: DateTime = DateTime.now) -> String {
        let accountTexts = accounts.map { a -> String in
            var pairs: [(String, String)] = [("account", String(a.index)), ("error", a.error.map { JSON.quote($0) } ?? "null"),
                                          ("serverVersion", JSON.quote(a.serverVersion))]
            if let n = a.children { pairs.append(("children", String(n))) }
            if let s = a.sectionErrors {
                pairs.append(("sectionErrors", array(s.map { sectionObject($0, 4) }, 3)))
            }
            if let m = a.messagesError { pairs.append(("messagesError", JSON.quote(m))) }
            pairs.append(("calls", array(a.calls.map { c in
                object([("what", JSON.quote(c.what)), ("status", String(c.status)), ("body", pretty(c.body, 5))], 4)
            }, 3)))
            return object(pairs, 2)
        }
        return object([("version", "2"), ("created", JSON.quote(created.description)), ("accounts", array(accountTexts, 1))], 0)
    }

    // ------------------------------------------------------------------ Ausgabe (Python-Layout, Einrückung 1)

    private static func indent(_ level: Int) -> String { String(repeating: " ", count: level) }

    private static func array(_ items: [String], _ level: Int) -> String {
        if items.isEmpty { return "[]" }
        return "[\n" + items.map { indent(level + 1) + $0 }.joined(separator: ",\n") + "\n" + indent(level) + "]"
    }

    private static func object(_ pairs: [(String, String)], _ level: Int) -> String {
        if pairs.isEmpty { return "{}" }
        return "{\n" + pairs.map { indent(level + 1) + JSON.quote($0.0) + ": " + $0.1 }.joined(separator: ",\n")
            + "\n" + indent(level) + "}"
    }

    /** Fehler der Bereiche eines Kindes in der Reihenfolge des Abrufs. */
    private static func sectionObject(_ errors: [String: String], _ level: Int) -> String {
        let keys = sectionOrder.filter { errors[$0] != nil } + errors.keys.filter { !sectionOrder.contains($0) }.sorted()
        return object(keys.map { ($0, JSON.quote(errors[$0]!)) }, level)
    }

    /** Schlüssel in der Reihenfolge der Antwort, Zahlen wie im JSON; `level` ist die Einrückung der Zeile, in der der Wert beginnt. */
    static func pretty(_ v: DiagNode, _ level: Int) -> String {
        switch v {
        case .null: return "null"
        case .bool(let b): return b ? "true" : "false"
        case .number(let n): return n
        case .string(let s): return JSON.quote(s)
        case .object(let members): return object(members.map { ($0.key, pretty($0.value, level + 1)) }, level)
        case .array(let a): return array(a.map { pretty($0, level + 1) }, level)
        }
    }
}
