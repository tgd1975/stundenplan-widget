import Foundation

/*
 * Eigener kleiner JSON-Typ statt JSONSerialization: dort sind Wahrheitswerte und Zahlen beide
 * NSNumber (auf Darwin und Linux verschieden unterscheidbar), und große Ganzzahlen werden zu
 * Double. Hilfen mit Python-Semantik ("x or ''") wie Parse.kt.
 */
enum JSON: Equatable {
    case null
    case bool(Bool)
    case int(Int64)
    case double(Double)
    case string(String)
    case array([JSON])
    case object([String: JSON])

    // ------------------------------------------------------------------ Zugriff

    subscript(key: String) -> JSON? {
        if case .object(let o) = self { return o[key] }
        return nil
    }

    var objectValue: [String: JSON]? {
        if case .object(let o) = self { return o }
        return nil
    }

    var arrayValue: [JSON]? {
        if case .array(let a) = self { return a }
        return nil
    }

    var isObject: Bool { objectValue != nil }

    /** str(x.get(key) or "") */
    func s(_ key: String) -> String { truthy(self[key]) ? asStr(self[key]) : "" }

    /** int(x.get(key) or 0) */
    func i(_ key: String) -> Int { Int(truncatingIfNeeded: asLong(self[key])) }

    func l(_ key: String) -> Int64 { asLong(self[key]) }

    /** Objekt oder nil (auch bei null bzw. anderem Typ). */
    func obj(_ key: String) -> JSON? {
        if let v = self[key], v.isObject { return v }
        return nil
    }

    /** Liste oder nil. */
    func arr(_ key: String) -> [JSON]? { self[key]?.arrayValue }

    func has(_ key: String) -> Bool { self[key] != nil }

    // ------------------------------------------------------------------ Lesen

    static func parse(_ text: String) throws -> JSON {
        var p = JSONReader(Array(text.utf8))
        p.skipSpace()
        let v = try p.value()
        p.skipSpace()
        if !p.atEnd { throw JSONReader.Failure() }
        return v
    }

    // ------------------------------------------------------------------ Schreiben

    var serialized: String {
        switch self {
        case .null: return "null"
        case .bool(let b): return b ? "true" : "false"
        case .int(let i): return String(i)
        case .double(let d):
            if d.isFinite && d == d.rounded() && abs(d) < 1e15 { return String(Int64(d)) }
            return d.isFinite ? String(d) : "null"
        case .string(let s): return JSON.quote(s)
        case .array(let a): return "[" + a.map { $0.serialized }.joined(separator: ",") + "]"
        case .object(let o):
            return "{" + o.keys.sorted().map { JSON.quote($0) + ":" + o[$0]!.serialized }.joined(separator: ",") + "}"
        }
    }

    static func quote(_ s: String) -> String {
        var out = "\""
        for u in s.unicodeScalars {
            switch u {
            case "\"": out += "\\\""
            case "\\": out += "\\\\"
            case "\u{08}": out += "\\b"
            case "\u{0C}": out += "\\f"
            case "\n": out += "\\n"
            case "\r": out += "\\r"
            case "\t": out += "\\t"
            default:
                if u.value < 0x20 { out += String(format: "\\u%04x", u.value) } else { out.unicodeScalars.append(u) }
            }
        }
        return out + "\""
    }
}

extension JSON: ExpressibleByStringLiteral, ExpressibleByIntegerLiteral, ExpressibleByBooleanLiteral,
    ExpressibleByArrayLiteral, ExpressibleByDictionaryLiteral, ExpressibleByNilLiteral {
    init(stringLiteral value: String) { self = .string(value) }
    init(integerLiteral value: Int) { self = .int(Int64(value)) }
    init(booleanLiteral value: Bool) { self = .bool(value) }
    init(arrayLiteral elements: JSON...) { self = .array(elements) }
    init(dictionaryLiteral elements: (String, JSON)...) {
        var o: [String: JSON] = [:]
        for (k, v) in elements { o[k] = v }
        self = .object(o)
    }
    init(nilLiteral: ()) { self = .null }
}

extension Optional where Wrapped == [JSON] {
    /** Nur die Objekte einer (evtl. fehlenden) Liste. */
    var objects: [JSON] { (self ?? []).filter { $0.isObject } }
    var values: [JSON] { self ?? [] }
}

extension Array where Element == JSON {
    var objects: [JSON] { filter { $0.isObject } }
}

/** Python-Wahrheitswert. */
func truthy(_ v: JSON?) -> Bool {
    switch v {
    case nil, .null?: return false
    case .bool(let b)?: return b
    case .int(let i)?: return i != 0
    case .double(let d)?: return d != 0
    case .string(let s)?: return !s.isEmpty
    case .array(let a)?: return !a.isEmpty
    case .object(let o)?: return !o.isEmpty
    }
}

/** str(v) – Zahlen ohne ".0". */
func asStr(_ v: JSON?) -> String {
    switch v {
    case nil, .null?: return ""
    case .string(let s)?: return s
    case .int(let i)?: return String(i)
    case .double(let d)?:
        if d.isFinite && d == d.rounded() && abs(d) < 9.2e18 { return String(Int64(d)) }
        return String(d)
    case .bool(let b)?: return b ? "true" : "false"
    case let x?: return x.serialized
    }
}

/** int(v or 0) */
func asLong(_ v: JSON?) -> Int64 {
    switch v {
    case .bool(let b)?: return b ? 1 : 0
    case .int(let i)?: return i
    case .double(let d)?: return d.isFinite && abs(d) < 9.2e18 ? Int64(d) : 0
    case .string(let s)?:
        let t = s.trimmingCharacters(in: .whitespaces)
        if let i = Int64(t) { return i }
        if let d = Double(t), d.isFinite, abs(d) < 9.2e18 { return Int64(d) }
        return 0
    default: return 0
    }
}

func asInt(_ v: JSON?) -> Int { Int(truncatingIfNeeded: asLong(v)) }

// ---------------------------------------------------------------------- Leser

struct JSONReader {
    struct Failure: Error {}

    /** Tiefer verschachtelt wird nicht gelesen (wie RawJson.cs): ein Fehler statt eines Absturzes (RFB-6). */
    static let maxDepth = 1000

    let b: [UInt8]
    var i = 0
    var depth = 0

    init(_ bytes: [UInt8]) { b = bytes }

    var atEnd: Bool { i >= b.count }

    mutating func skipSpace() {
        while i < b.count, b[i] == 0x20 || b[i] == 0x0A || b[i] == 0x0D || b[i] == 0x09 { i += 1 }
    }

    mutating func value() throws -> JSON {
        skipSpace()
        guard i < b.count else { throw Failure() }
        switch b[i] {
        case UInt8(ascii: "{"): return try object()
        case UInt8(ascii: "["): return try array()
        case UInt8(ascii: "\""): return .string(try string())
        case UInt8(ascii: "t"): try literal("true"); return .bool(true)
        case UInt8(ascii: "f"): try literal("false"); return .bool(false)
        case UInt8(ascii: "n"): try literal("null"); return .null
        default: return try number()
        }
    }

    mutating func literal(_ s: String) throws {
        let u = Array(s.utf8)
        guard i + u.count <= b.count, Array(b[i..<i + u.count]) == u else { throw Failure() }
        i += u.count
    }

    private mutating func object() throws -> JSON {
        i += 1
        depth += 1
        defer { depth -= 1 }
        if depth > JSONReader.maxDepth { throw Failure() }
        var o: [String: JSON] = [:]
        skipSpace()
        if i < b.count, b[i] == UInt8(ascii: "}") { i += 1; return .object(o) }
        while true {
            skipSpace()
            guard i < b.count, b[i] == UInt8(ascii: "\"") else { throw Failure() }
            let k = try string()
            skipSpace()
            guard i < b.count, b[i] == UInt8(ascii: ":") else { throw Failure() }
            i += 1
            o[k] = try value()
            skipSpace()
            guard i < b.count else { throw Failure() }
            if b[i] == UInt8(ascii: ",") { i += 1; continue }
            if b[i] == UInt8(ascii: "}") { i += 1; return .object(o) }
            throw Failure()
        }
    }

    private mutating func array() throws -> JSON {
        i += 1
        depth += 1
        defer { depth -= 1 }
        if depth > JSONReader.maxDepth { throw Failure() }
        var a: [JSON] = []
        skipSpace()
        if i < b.count, b[i] == UInt8(ascii: "]") { i += 1; return .array(a) }
        while true {
            a.append(try value())
            skipSpace()
            guard i < b.count else { throw Failure() }
            if b[i] == UInt8(ascii: ",") { i += 1; continue }
            if b[i] == UInt8(ascii: "]") { i += 1; return .array(a) }
            throw Failure()
        }
    }

    private mutating func hex4() throws -> UInt32 {
        guard i + 4 <= b.count, let v = UInt32(String(decoding: b[i..<i + 4], as: UTF8.self), radix: 16) else { throw Failure() }
        i += 4
        return v
    }

    mutating func string() throws -> String {
        i += 1
        var bytes: [UInt8] = []
        while true {
            guard i < b.count else { throw Failure() }
            let c = b[i]
            i += 1
            if c == UInt8(ascii: "\"") { break }
            if c != UInt8(ascii: "\\") { bytes.append(c); continue }
            guard i < b.count else { throw Failure() }
            let e = b[i]
            i += 1
            switch e {
            case UInt8(ascii: "\""), UInt8(ascii: "\\"), UInt8(ascii: "/"): bytes.append(e)
            case UInt8(ascii: "b"): bytes.append(0x08)
            case UInt8(ascii: "f"): bytes.append(0x0C)
            case UInt8(ascii: "n"): bytes.append(0x0A)
            case UInt8(ascii: "r"): bytes.append(0x0D)
            case UInt8(ascii: "t"): bytes.append(0x09)
            case UInt8(ascii: "u"):
                var cp = try hex4()
                if (0xD800...0xDBFF).contains(cp), i + 6 <= b.count, b[i] == UInt8(ascii: "\\"), b[i + 1] == UInt8(ascii: "u") {
                    let save = i
                    i += 2
                    let lo = try hex4()
                    if (0xDC00...0xDFFF).contains(lo) { cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00) } else { i = save }
                }
                let scalar = Unicode.Scalar(cp) ?? "\u{FFFD}"
                bytes.append(contentsOf: Array(String(Character(scalar)).utf8))
            default: throw Failure()
            }
        }
        return String(decoding: bytes, as: UTF8.self)
    }

    private mutating func number() throws -> JSON {
        let start = i
        var isDouble = false
        while i < b.count {
            let c = b[i]
            if (c >= 0x30 && c <= 0x39) || c == UInt8(ascii: "-") || c == UInt8(ascii: "+") {
                i += 1
            } else if c == UInt8(ascii: ".") || c == UInt8(ascii: "e") || c == UInt8(ascii: "E") {
                isDouble = true
                i += 1
            } else {
                break
            }
        }
        let s = String(decoding: b[start..<i], as: UTF8.self)
        if s.isEmpty { throw Failure() }
        if !isDouble, let v = Int64(s) { return .int(v) }
        guard let d = Double(s) else { throw Failure() }
        return .double(d)
    }
}
