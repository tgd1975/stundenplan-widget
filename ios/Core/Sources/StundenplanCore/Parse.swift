import Foundation

/** Reguläre Ausdrücke (NSRegularExpression – gleich auf Darwin und Linux). */
struct Re {
    let rx: NSRegularExpression

    init(_ pattern: String, ignoreCase: Bool = false) {
        rx = try! NSRegularExpression(pattern: pattern, options: ignoreCase ? [.caseInsensitive] : [])
    }

    /** Erster Treffer: [ganzer Treffer, Gruppe 1, …] (fehlende Gruppen als ""). */
    func find(_ s: String) -> [String]? {
        let ns = s as NSString
        guard let m = rx.firstMatch(in: s, range: NSRange(location: 0, length: ns.length)) else { return nil }
        return (0..<m.numberOfRanges).map { m.range(at: $0).location == NSNotFound ? "" : ns.substring(with: m.range(at: $0)) }
    }

    func matches(_ s: String) -> Bool {
        let ns = s as NSString
        guard let m = rx.firstMatch(in: s, range: NSRange(location: 0, length: ns.length)) else { return false }
        return m.range.location == 0 && m.range.length == ns.length
    }

    func replace(_ s: String, with template: String) -> String {
        let ns = s as NSString
        return rx.stringByReplacingMatches(in: s, range: NSRange(location: 0, length: ns.length),
                                           withTemplate: NSRegularExpression.escapedTemplate(for: template))
    }

    /** Ersetzen mit Funktion (Gruppen wie bei find). */
    func replace(_ s: String, _ f: ([String]) -> String) -> String {
        let ns = s as NSString
        var out = ""
        var last = 0
        for m in rx.matches(in: s, range: NSRange(location: 0, length: ns.length)) {
            out += ns.substring(with: NSRange(location: last, length: m.range.location - last))
            let groups = (0..<m.numberOfRanges).map { m.range(at: $0).location == NSNotFound ? "" : ns.substring(with: m.range(at: $0)) }
            out += f(groups)
            last = m.range.location + m.range.length
        }
        out += ns.substring(from: last)
        return out
    }

    func split(_ s: String) -> [String] {
        let ns = s as NSString
        var out: [String] = []
        var last = 0
        for m in rx.matches(in: s, range: NSRange(location: 0, length: ns.length)) {
            out.append(ns.substring(with: NSRange(location: last, length: m.range.location - last)))
            last = m.range.location + m.range.length
        }
        out.append(ns.substring(from: last))
        return out
    }
}

/** Parser für WebUntis-Antworten (parse_* in untis.py, Parse.kt). */
enum Parse {
    private static let dateRe = Re("^(\\d{4})-?(\\d{2})-?(\\d{2})")
    private static let tTimeRe = Re("T(\\d{2}):(\\d{2})")
    private static let timeRe = Re("^(\\d{1,2}):(\\d{2})")
    private static let blockEndRe = Re("<br\\s*/?>|</p>|</div>|</li>", ignoreCase: true)
    private static let tagRe = Re("<[^>]+>")
    private static let spacesRe = Re("[ \\t]+")
    private static let entityRe = Re("&(#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);")
    /** Benannte Zeichen: die 252 von HTML 4 (wie `html.unescape` in der Referenz) und `apos`; Wert = Codepoint.
     *  `&nbsp;` bleibt ein geschütztes Leerzeichen (RFB-30). */
    static let entities: [String: UInt32] = [
        "apos": 39,
        "AElig": 198, "Aacute": 193, "Acirc": 194, "Agrave": 192, "Alpha": 913, "Aring": 197, "Atilde": 195,
        "Auml": 196, "Beta": 914, "Ccedil": 199, "Chi": 935, "Dagger": 8225, "Delta": 916, "ETH": 208,
        "Eacute": 201, "Ecirc": 202, "Egrave": 200, "Epsilon": 917, "Eta": 919, "Euml": 203, "Gamma": 915,
        "Iacute": 205, "Icirc": 206, "Igrave": 204, "Iota": 921, "Iuml": 207, "Kappa": 922, "Lambda": 923,
        "Mu": 924, "Ntilde": 209, "Nu": 925, "OElig": 338, "Oacute": 211, "Ocirc": 212, "Ograve": 210,
        "Omega": 937, "Omicron": 927, "Oslash": 216, "Otilde": 213, "Ouml": 214, "Phi": 934, "Pi": 928,
        "Prime": 8243, "Psi": 936, "Rho": 929, "Scaron": 352, "Sigma": 931, "THORN": 222, "Tau": 932,
        "Theta": 920, "Uacute": 218, "Ucirc": 219, "Ugrave": 217, "Upsilon": 933, "Uuml": 220, "Xi": 926,
        "Yacute": 221, "Yuml": 376, "Zeta": 918, "aacute": 225, "acirc": 226, "acute": 180, "aelig": 230,
        "agrave": 224, "alefsym": 8501, "alpha": 945, "amp": 38, "and": 8743, "ang": 8736, "aring": 229,
        "asymp": 8776, "atilde": 227, "auml": 228, "bdquo": 8222, "beta": 946, "brvbar": 166, "bull": 8226,
        "cap": 8745, "ccedil": 231, "cedil": 184, "cent": 162, "chi": 967, "circ": 710, "clubs": 9827,
        "cong": 8773, "copy": 169, "crarr": 8629, "cup": 8746, "curren": 164, "dArr": 8659, "dagger": 8224,
        "darr": 8595, "deg": 176, "delta": 948, "diams": 9830, "divide": 247, "eacute": 233, "ecirc": 234,
        "egrave": 232, "empty": 8709, "emsp": 8195, "ensp": 8194, "epsilon": 949, "equiv": 8801, "eta": 951,
        "eth": 240, "euml": 235, "euro": 8364, "exist": 8707, "fnof": 402, "forall": 8704, "frac12": 189,
        "frac14": 188, "frac34": 190, "frasl": 8260, "gamma": 947, "ge": 8805, "gt": 62, "hArr": 8660,
        "harr": 8596, "hearts": 9829, "hellip": 8230, "iacute": 237, "icirc": 238, "iexcl": 161, "igrave": 236,
        "image": 8465, "infin": 8734, "int": 8747, "iota": 953, "iquest": 191, "isin": 8712, "iuml": 239,
        "kappa": 954, "lArr": 8656, "lambda": 955, "lang": 9001, "laquo": 171, "larr": 8592, "lceil": 8968,
        "ldquo": 8220, "le": 8804, "lfloor": 8970, "lowast": 8727, "loz": 9674, "lrm": 8206, "lsaquo": 8249,
        "lsquo": 8216, "lt": 60, "macr": 175, "mdash": 8212, "micro": 181, "middot": 183, "minus": 8722,
        "mu": 956, "nabla": 8711, "nbsp": 160, "ndash": 8211, "ne": 8800, "ni": 8715, "not": 172, "notin": 8713,
        "nsub": 8836, "ntilde": 241, "nu": 957, "oacute": 243, "ocirc": 244, "oelig": 339, "ograve": 242,
        "oline": 8254, "omega": 969, "omicron": 959, "oplus": 8853, "or": 8744, "ordf": 170, "ordm": 186,
        "oslash": 248, "otilde": 245, "otimes": 8855, "ouml": 246, "para": 182, "part": 8706, "permil": 8240,
        "perp": 8869, "phi": 966, "pi": 960, "piv": 982, "plusmn": 177, "pound": 163, "prime": 8242,
        "prod": 8719, "prop": 8733, "psi": 968, "quot": 34, "rArr": 8658, "radic": 8730, "rang": 9002,
        "raquo": 187, "rarr": 8594, "rceil": 8969, "rdquo": 8221, "real": 8476, "reg": 174, "rfloor": 8971,
        "rho": 961, "rlm": 8207, "rsaquo": 8250, "rsquo": 8217, "sbquo": 8218, "scaron": 353, "sdot": 8901,
        "sect": 167, "shy": 173, "sigma": 963, "sigmaf": 962, "sim": 8764, "spades": 9824, "sub": 8834,
        "sube": 8838, "sum": 8721, "sup": 8835, "sup1": 185, "sup2": 178, "sup3": 179, "supe": 8839,
        "szlig": 223, "tau": 964, "there4": 8756, "theta": 952, "thetasym": 977, "thinsp": 8201, "thorn": 254,
        "tilde": 732, "times": 215, "trade": 8482, "uArr": 8657, "uacute": 250, "uarr": 8593, "ucirc": 251,
        "ugrave": 249, "uml": 168, "upsih": 978, "upsilon": 965, "uuml": 252, "weierp": 8472, "xi": 958,
        "yacute": 253, "yen": 165, "yuml": 255, "zeta": 950, "zwj": 8205, "zwnj": 8204,
    ]

    /** Beliebige WebUntis-Datumsangabe → yyyymmdd (0 = unbekannt, auch ein Tag, den es nicht gibt).
     *  Akzeptiert 20261207, "20261207", "2026-12-07", "2026-12-07T08:00[:00][Z|+01:00]". */
    static func date(_ v: JSON?) -> Int {
        switch v {
        case nil, .null?, .bool?: return 0
        case .int(let i)?: return (19000101...29991231).contains(i) && validDate(Int(i)) ? Int(i) : 0
        case .double?: return date(.int(asLong(v)))   // asLong: nie ein Absturz bei NaN, Infinity oder 1e19 (RFB-6)
        case .string(let s)?:
            if s.isEmpty { return 0 }
            guard let m = dateRe.find(s.trimmed), let i = Int(m[1] + m[2] + m[3]) else { return 0 }
            return validDate(i) ? i : 0
        default: return 0
        }
    }

    /** Ist yyyymmdd ein Tag im Kalender? (20261345 nicht – damit rechnet nichts weiter.) */
    static func validDate(_ i: Int) -> Bool {
        let (y, m, d) = (i / 10000, i / 100 % 100, i % 100)
        guard y >= 1, (1...12).contains(m), d >= 1 else { return false }
        let leap = (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
        return d <= [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    }

    /** Uhrzeit → hmm (z. B. 745). Akzeptiert 745, "0745", "07:45", "2026-12-07T07:45". */
    static func time(_ v: JSON?) -> Int {
        switch v {
        case nil, .null?: return 0
        case .bool(let b)?: return b ? 1 : 0
        case .int(let i)?: return Int(i)
        case .double?: return Int(truncatingIfNeeded: asLong(v))   // nie ein Absturz bei NaN, Infinity oder 1e19 (RFB-6)
        case .string(let s)?:
            if s.isEmpty { return 0 }
            if let m = tTimeRe.find(s) ?? timeRe.find(s) { return (Int(m[1]) ?? 0) * 100 + (Int(m[2]) ?? 0) }
            return s.allSatisfy({ $0 >= "0" && $0 <= "9" }) ? (Int(s) ?? 0) : 0
        default: return 0
        }
    }

    static func stripHtml(_ s: String?) -> String {
        var t = blockEndRe.replace(s ?? "", with: "\n")
        t = tagRe.replace(t, with: "")
        t = unescape(t)
        return spacesRe.replace(t, with: " ").trimmed
    }

    static func unescape(_ s: String) -> String {
        entityRe.replace(s) { m in
            let e = m[1]
            if e.hasPrefix("#x") || e.hasPrefix("#X") {
                return UInt32(e.dropFirst(2), radix: 16).flatMap(codePoint) ?? m[0]
            }
            if e.hasPrefix("#") { return UInt32(e.dropFirst()).flatMap(codePoint) ?? m[0] }
            return entities[e].flatMap(codePoint) ?? m[0]
        }
    }

    private static func codePoint(_ cp: UInt32) -> String? {
        guard cp >= 1, cp <= 0x10FFFF, !(0xD800...0xDFFF).contains(cp), let u = Unicode.Scalar(cp) else { return nil }
        return String(Character(u))
    }

    /** name_of: erster nicht leerer Schlüssel eines Objekts, ein String selbst, sonst "". */
    static func nameOf(_ v: JSON?, _ keys: String...) -> String { nameOf(v, keys) }

    static func nameOf(_ v: JSON?, _ keys: [String]) -> String {
        if let v = v, v.isObject {
            for k in keys where truthy(v[k]) { return asStr(v[k]) }
            return ""
        }
        if case .string(let s)? = v { return s }
        return ""
    }

    static func joinNames(_ arr: JSON?, _ keys: String...) -> String {
        (arr?.arrayValue ?? []).map { nameOf($0, keys) }.filter { !$0.isEmpty }.joined(separator: ", ")
    }

    private struct Names {
        let short: String, long: String, org: String, changed: Bool
    }

    private static func names(_ arr: JSON?) -> Names {
        var short: [String] = [], long: [String] = [], org: [String] = []
        var changed = false
        for d in (arr?.arrayValue ?? []).objects {
            let n = d.s("name"), ln = d.s("longname")
            if !n.isEmpty { short.append(n) }
            if !n.isEmpty || !ln.isEmpty { long.append(ln.ifEmpty(n)) }
            if d.has("orgid") || truthy(d["orgname"]) {
                changed = true
                if truthy(d["orgname"]) { org.append(d.s("orgname")) }
            }
        }
        return Names(short: short.joined(separator: ", "), long: long.joined(separator: ", "),
                     org: org.joined(separator: ", "), changed: changed)
    }

    static func lesson(_ v: JSON?) -> Lesson? {
        guard let d = v, d.isObject else { return nil }
        let date = Parse.date(d["date"])
        if date == 0 { return nil }   // fehlt oder gibt es nicht (20261345)
        let su = names(d["su"]), te = names(d["te"]), ro = names(d["ro"])
        var subject = su.short
        var subjectLong = su.long
        if subject.isEmpty {   // Veranstaltung ohne Fach
            subject = d.s("lstext").ifEmpty(d.s("activityType"))
            subjectLong = subject
        }
        var infos: [String] = []
        for k in ["substText", "lstext", "info"] {
            let x = d.s(k).trimmed
            if !x.isEmpty && x != subject && !infos.contains(x) { infos.append(x) }
        }
        let kl = d.arr("kl").objects.first
        return Lesson(
            date: date, start: d.i("startTime"), end: d.i("endTime"),
            subject: subject, subjectLong: subjectLong,
            teacher: te.short, teacherLong: te.long, teacherOrg: te.org, teacherChanged: te.changed,
            room: ro.short, roomLong: ro.long, roomOrg: ro.org, roomChanged: ro.changed,
            code: d.s("code"), lsType: d.s("lstype"), info: infos.joined(separator: " · "),
            classId: kl?.i("id") ?? 0, className: kl?.s("name") ?? ""
        )
    }

    static func homework(_ v: JSON?) -> Homework? {
        guard let x = v, x.isObject else { return nil }
        let due = date(x["dueDate"])
        if due == 0 { return nil }
        let subject = x["subject"]
        let subj: String
        if let s = subject, s.isObject {
            subj = nameOf(s, "name", "longName", "displayName", "nameShort")
        } else {
            subj = truthy(subject) ? asStr(subject) : ""
        }
        let text = truthy(x["homework"]) ? asStr(x["homework"]) : x.s("text")
        return Homework(id: x.l("id"), subject: subj, dueDate: due, date: date(x["date"]), text: stripHtml(text),
                        remark: stripHtml(x.s("remark")), completed: truthy(x["completed"]))
    }

    static func examRest(_ x: JSON) -> Exam {
        Exam(
            id: truthy(x["examId"]) ? asLong(x["examId"]) : x.l("id"),
            date: date(x["examStart"]), start: time(x["examStart"]), end: time(x["examEnd"]),
            subject: nameOf(x["subject"], "longName", "displayName", "shortName"),
            kind: nameOf(x["examType"], "longName", "displayName", "shortName"),
            name: x.s("examName"), text: stripHtml(x.s("examText")),
            rooms: joinNames(x["rooms"], "shortName", "displayName"),
            teachers: joinNames(x["teachers"], "displayName", "shortName")
        )
    }

    static func examLegacy(_ x: JSON) -> Exam {
        Exam(
            id: x.l("id"), date: date(x["examDate"]), start: time(x["startTime"]), end: time(x["endTime"]),
            subject: x.s("subject"), kind: x.s("examType"), name: x.s("name"), text: stripHtml(x.s("text")),
            rooms: x.arr("rooms").values.map { asStr($0) }.joined(separator: ", "),
            teachers: x.arr("teachers").values.map { asStr($0) }.joined(separator: ", ")
        )
    }

    /**
     * Eine Zeile von api/classreg/classregevents: Datum ← createDate, Grund ← eventReasonName (leer: categoryName),
     * Text ← text, Fach ← subjectName. Eine Zeile mit anderer studentId gehört einem anderen Kind; fehlt sie, bleibt
     * die Zeile. Nicht angezeigt wird, wer sie angelegt und wer sie bestätigt hat.
     */
    static func classregRow(_ x: JSON, _ child: Child) -> ClassregItem? {
        let sid = x["studentId"]
        var id = 0
        if case .string(let t)? = sid { id = Int(t.trimmed) ?? 0 } else if truthy(sid) { id = x.i("studentId") }
        if id != 0 && id != child.id { return nil }
        return ClassregItem(kind: "entry", date: date(x["createDate"]),
                            title: x.s("eventReasonName").ifEmpty(x.s("categoryName")), text: x.s("text"), subject: x.s("subjectName"))
    }

    static func absence(_ v: JSON?) -> ClassregItem? {
        guard let x = v, x.isObject else { return nil }
        let reason = x.s("reason")
        let low = reason.lowercased()
        let late = low.contains("versp") || low.contains("late")
        let excused = x["isExcused"]
        var excusedBool: Bool? = nil
        if case .bool(let b)? = excused { excusedBool = b }
        let status = x.s("excuseStatus").ifEmpty(truthy(excused) ? Texte.abwesenheitEntschuldigt : (excusedBool == false ? Texte.abwesenheitOffen : ""))
        return ClassregItem(
            kind: late ? "late" : "absence", date: date(x["startDate"]),
            start: time(x["startTime"]), end: time(x["endTime"]), endDate: date(x["endDate"]),
            title: reason.ifEmpty(Texte.abwesenheitVorgabe), text: stripHtml(x.s("text")), subject: "",
            status: status, excused: excusedBool
        )
    }
}
