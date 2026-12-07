import Foundation

/*
 * Diagnose – Port von cmd_diagnose (linux/stundenplan.py) und anonymize (linux/untis.py).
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

/** Aufzeichnung der Antworten einer Sitzung, schon anonymisiert. */
final class DiagnoseTrace {
    struct Call {
        let what: String
        let status: Int
        let body: JSON
    }

    private(set) var calls: [Call] = []

    func record(_ what: String, _ status: Int, _ payload: JSON) {
        calls.append(Call(what: what, status: status, body: Diagnose.anonymize(payload)))
    }
}

/** Ergebnis für einen Zugang. */
struct DiagnoseAccount {
    let index: Int                 // ab 1
    var error: String?
    var children: Int?
    var sectionErrors: [[String: String]]?
    var messagesError: String?
    var calls: [DiagnoseTrace.Call] = []
}

enum Diagnose {
    /** Hinweis nach dem Erstellen (Wortlaut wie unter Linux). */
    static let hint = "Enthalten sind Aufbau und Statuswerte der Serverantworten; Namen und Texte sind durch Platzhalter ersetzt. Bitte vor dem Weitergeben kurz durchsehen."

    static let keepStringKeys: Set<String> = [
        "type", "status", "code", "lstype", "cellState", "roles", "errorCode", "dateRangeType",
        "availableTimetables", "icons", "excuseStatus", "resourceType", "lessonType", "activityType",
        "views", "permissions", "messageKey", "role", "timetableType", "layout",
    ]

    private static let dateRe = try! NSRegularExpression(
        pattern: #"^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?(Z|[+-]\d{2}:?\d{2})?$|^\d{1,2}:\d{2}(:\d{2})?$"#)

    private static func isDate(_ s: String) -> Bool {
        dateRe.firstMatch(in: s, range: NSRange(s.startIndex..., in: s)) != nil
    }

    /**
     * Struktur und Aufzählungswerte behalten, Texte und Namen durch Platzhalter ersetzen, Listen auf
     * 3 Einträge kürzen. Zahlen und Wahrheitswerte bleiben; die Länge zählt Unicode-Zeichen wie Python.
     */
    static func anonymize(_ v: JSON, key: String = "", depth: Int = 0) -> JSON {
        if depth > 12 { return .string("…") }
        switch v {
        case .object(let o):
            return .object(o.reduce(into: [:]) { $0[$1.key] = anonymize($1.value, key: $1.key, depth: depth + 1) })
        case .array(let a):
            var items = a.prefix(3).map { anonymize($0, key: key, depth: depth + 1) }
            if a.count > 3 { items.append(.string("… \(a.count) Einträge insgesamt")) }
            return .array(items)
        case .string(let s):
            if keepStringKeys.contains(key) || isDate(s) || ["", "true", "false"].contains(s) { return v }
            return .string("<Text, \(s.unicodeScalars.count) Zeichen>")
        default:
            return v
        }
    }

    /**
     * Einen Zugang abrufen und mitschneiden (blockierend, nicht im Haupt-Thread aufrufen).
     * Anmeldefehler stehen als `error`, Fehler einzelner Bereiche in `sectionErrors`.
     */
    static func run(index: Int, server: String, school: String, user: String, password: String,
                    className: String = "", today: Day = DateTime.now.day) -> DiagnoseAccount {
        let trace = DiagnoseTrace()
        var entry = DiagnoseAccount(index: index)
        do {
            let data = try Untis.fetchAccount(server, school, user, password, className: className, today: today, trace: trace)
            entry.children = data.children.count
            entry.sectionErrors = data.children.map { $0.errors }
            entry.messagesError = data.messagesError
        } catch let e as UntisError {
            entry.error = "\(e.code): \(e.message)"
        } catch {
            entry.error = "0: Unerwarteter Fehler"
        }
        entry.calls = trace.calls
        return entry
    }

    /** Zugang, dessen Abruf gar nicht erst möglich war (zum Beispiel Schlüsselbund gesperrt). */
    static func failed(index: Int, code: Int = 0, message: String) -> DiagnoseAccount {
        var entry = DiagnoseAccount(index: index)
        entry.error = "\(code): \(message)"
        return entry
    }

    /** Der Bericht als Text im Format von `json.dumps(report, indent=1, ensure_ascii=False)`. */
    static func report(accounts: [DiagnoseAccount], created: DateTime = DateTime.now) -> String {
        let accountTexts = accounts.map { a -> String in
            var pairs: [(String, String)] = [("account", String(a.index)), ("error", a.error.map { JSON.quote($0) } ?? "null")]
            if let n = a.children { pairs.append(("children", String(n))) }
            if let s = a.sectionErrors {
                pairs.append(("sectionErrors", array(s.map { pretty(.object($0.mapValues { .string($0) }), 4) }, 3)))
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

    /** Schlüssel sortiert, Zahlen wie JSON; `level` ist die Einrückung der Zeile, in der der Wert beginnt. */
    private static func pretty(_ v: JSON, _ level: Int) -> String {
        switch v {
        case .object(let o): return object(o.keys.sorted().map { ($0, pretty(o[$0]!, level + 1)) }, level)
        case .array(let a): return array(a.map { pretty($0, level + 1) }, level)
        default: return v.serialized
        }
    }
}
