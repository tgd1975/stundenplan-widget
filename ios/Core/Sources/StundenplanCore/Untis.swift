import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

/*
 * Abruf aus WebUntis – Port von linux/untis.py (Session, fetch_account, search_schools) bzw. Session.kt.
 *
 * Schnittstellen:
 * - JSON-RPC  /WebUntis/jsonrpc.do            Anmeldung, Stundenplan, Zeitraster, Klassenbucheinträge
 * - REST      /WebUntis/api/rest/view/v1/...  Kinder, Hausübungen, Tests, Mitteilungen (Bearer-Token)
 * - alt       /WebUntis/api/...               Rückfall für Hausübungen/Tests, Abwesenheiten, Nachrichten des Tages
 *
 * Bewusst blockierend (wie auf Android/Windows): aufrufen nur außerhalb des Haupt-Threads.
 */

/** Weiterleitungen nicht verfolgen – 3xx kommt als Status zurück (Server/Schulname falsch). */
private final class NoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}

private final class ResultBox: @unchecked Sendable {
    var data: Data?
    var response: URLResponse?
    var error: Error?
}

enum Untis {
    static let clientId = "StundenplanWidget"
    static var userAgent = "Mozilla/5.0 (iPhone; iOS) StundenplanWidget/2.0"
    static let searchUrls = ["https://schoolsearch.webuntis.com/schoolquery2", "https://mobile.webuntis.com/ms/schoolquery2"]

    static let rpcErrors: [Int: String] = [
        -8500: Texte.rpc8500,
        -8504: Texte.rpc8504,
        -8520: Texte.rpc8520,
        -8509: Texte.rpc8509,
        -7004: Texte.rpc7004,
        -8507: Texte.rpc8507,
        -6003: Texte.rpc6003,
    ]

    /** Text zu einem RPC-Code für die Anzeige; „Keine Berechtigung“ mit Hinweis auf die Klasse (nicht in der Schulsuche, dort ohne). */
    static func rpcText(_ code: Int) -> String? {
        code == -8509 ? Texte.rpc8509 + " " + Texte.hinweisKlasseEintragen : rpcErrors[code]
    }

    private static let session: URLSession = {
        let c = URLSessionConfiguration.ephemeral
        c.httpShouldSetCookies = false
        c.httpCookieAcceptPolicy = .never
        c.httpCookieStorage = nil
        c.urlCache = nil
        c.requestCachePolicy = .reloadIgnoringLocalCacheData
        c.timeoutIntervalForRequest = 20
        c.timeoutIntervalForResource = 45
        // SI-5: mindestens TLS 1.2 – ausdrücklich, nicht nur über App Transport Security (die für ein mit SwiftPM
        // gebautes Mac-Programm nicht sicher greift, RFB-15)
        #if canImport(Darwin)
        c.tlsMinimumSupportedProtocolVersion = .TLSv12
        #endif
        return URLSession(configuration: c, delegate: NoRedirect(), delegateQueue: nil)
    }()

    // ------------------------------------------------------------------ URLs

    private static let formSafe = Set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-*_".utf8)

    /** URLEncoder.encode wie Java/Python urlencode (Leerzeichen als +). */
    static func formEncode(_ s: String) -> String {
        var out = ""
        for b in s.utf8 {
            if formSafe.contains(b) { out.unicodeScalars.append(Unicode.Scalar(b)) }
            else if b == 0x20 { out += "+" }
            else { out += String(format: "%%%02X", b) }
        }
        return out
    }

    /** quote(): Leerzeichen als %20 (für Pfad/Cookie). */
    static func quote(_ s: String) -> String { formEncode(s).replacingOccurrences(of: "+", with: "%20") }

    static func urlencode(_ params: [(String, JSON)]) -> String {
        params.map { formEncode($0.0) + "=" + formEncode(asStr($0.1)) }.joined(separator: "&")
    }

    static func formDecode(_ s: String) -> String {
        s.replacingOccurrences(of: "+", with: " ").removingPercentEncoding ?? ""
    }

    /** Akzeptiert "nessa.webuntis.com" oder eine komplette WebUntis-URL. */
    static func normalizeServer(_ server: String?) -> String {
        var s = (server ?? "").trimmed
        if s.isEmpty { return "" }
        if !s.contains("://") { s = "https://" + s.drop(while: { $0 == "/" }) }
        guard let u = URLComponents(string: s), let scheme = u.scheme, let host = u.percentEncodedHost, !host.isEmpty
        else { return "" }
        return scheme + "://" + host + (u.port.map { ":\($0)" } ?? "")
    }

    /*
     * SI-5 (docs/entwicklung/sicherheit.md): nur HTTPS. Einzige Ausnahme ist der Mock-Server
     * tools/mock_untis.py auf dem eigenen Rechner – und die gibt es nur in Debug-Builds (Tests):
     * im ausgelieferten Programm (Release) gibt es den Schalter nicht (RFB-15).
     */
    #if DEBUG
    static var allowLocalHttp = false
    #endif
    /** Kein lesbares Passwort im Schlüsselspeicher (SI-2): keine Anmeldung. */
    static var noPassword: UntisError {
        UntisError(0, Texte.schluesselKeinPasswort, fixed: Texte.schluesselKeinPasswortKurz)
    }

    static var httpsOnly: String { Texte.fehlerNurHttps }

    static func urlAllowed(_ url: String) -> Bool {
        guard let u = URL(string: url), let scheme = u.scheme?.lowercased() else { return false }
        if scheme == "https" { return true }
        #if DEBUG
        return allowLocalHttp && scheme == "http" && ["127.0.0.1", "localhost"].contains(u.host ?? "")
        #else
        return false
        #endif
    }

    /** Liest den Parameter "school" aus einer WebUntis-URL. */
    static func schoolFromUrl(_ url: String?) -> String {
        let u = url ?? ""
        guard let q = u.firstIndex(of: "?") else { return "" }
        let query = u[u.index(after: q)...].split(separator: "#", omittingEmptySubsequences: false).first ?? ""
        for part in query.split(separator: "&") {
            let kv = part.split(separator: "=", maxSplits: 1, omittingEmptySubsequences: false)
            if kv.count == 2, kv[0].lowercased() == "school" { return formDecode(String(kv[1])).trimmed }
        }
        return ""
    }

    /** "" für eine Adresse, die nicht benutzt werden darf. */
    static func webUrl(_ server: String, _ school: String) -> String {
        let base = normalizeServer(server)
        return urlAllowed(base) ? base + "/WebUntis/?school=" + quote(school.trimmed) : ""
    }

    // ------------------------------------------------------------------ HTTP

    /** Liefert (Status, Text). Weiterleitungen werden nicht verfolgt (3xx kommt als Status zurück). */
    static func http(_ method: String, _ url: String, _ headers: [String: String], _ body: Data? = nil) throws -> (Int, String) {
        if !urlAllowed(url) { throw UntisError(0, httpsOnly) }
        guard let u = URL(string: url), let host = u.host, !host.isEmpty else { throw UntisError(0, Texte.fehlerServerAdresseUngueltig) }
        var req = URLRequest(url: u, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 20)
        req.httpMethod = method
        req.setValue(userAgent, forHTTPHeaderField: "User-Agent")
        req.setValue("no-cache", forHTTPHeaderField: "Cache-Control")
        req.setValue("no-cache", forHTTPHeaderField: "Pragma")
        req.setValue("XMLHttpRequest", forHTTPHeaderField: "X-Requested-With")
        for (k, v) in headers { req.setValue(v, forHTTPHeaderField: k) }
        req.httpBody = body
        let box = ResultBox()
        let sem = DispatchSemaphore(value: 0)
        let task = session.dataTask(with: req) { d, r, e in
            box.data = d
            box.response = r
            box.error = e
            sem.signal()
        }
        task.resume()
        sem.wait()
        if let e = box.error { throw connectionError(e, host: host) }
        guard let r = box.response as? HTTPURLResponse else {
            throw UntisError(0, Texte.fehlerKeineVerbindungOhneGrund(host), fixed: Texte.fehlerKeineVerbindungKurz("HTTPURLResponse"), connection: true)
        }
        return (r.statusCode, String(decoding: box.data ?? Data(), as: UTF8.self))
    }

    // Fehler mit festem Text für die Diagnose (SI-7), an einer Stelle, damit die Tests sie gegen
    // gemeinsam/faelle/diagnose.json (fehlertexte) prüfen können.

    static func connectionError(_ e: Error, host: String) -> UntisError {
        UntisError(0, Texte.fehlerKeineVerbindung(host, e.localizedDescription), fixed: Texte.fehlerKeineVerbindungKurz(Diagnose.typeName(e)),
                   connection: true)
    }

    static func unexpectedResponse(_ what: String) -> UntisError {
        UntisError(0, Texte.fehlerUnerwartet(what), fixed: Texte.fehlerUnerwartetKurz, unexpected: true)
    }

    /** Fester Text für jede Antwort, aus der sich nichts lesen lässt (RFB-3). */
    static let unexpectedText = Texte.fehlerUnerwartetKurz
    static var unexpected: UntisError { UntisError(0, unexpectedText, unexpected: true) }

    /**
     * Eine unerwartete Antwort nennt die WebUntis-Version, mit der sie nicht geprüft ist (Anzeige). Der feste Text der
     * Diagnose bleibt wie er ist (SI-7: nichts vom Server); ohne bekannte Version und bei jedem anderen Fehler bleibt
     * alles beim Alten.
     */
    static func withVersion(_ e: UntisError, _ version: String) -> UntisError {
        if !e.unexpected || version.isEmpty { return e }
        return UntisError(e.code, Texte.fehlerUnerwartetVersion(version), fixed: e.fixed, connection: e.connection,
                          account: e.account, unexpected: true)
    }

    /**
     * Ein Bereich in einem Aufruf: Ergebnis oder Fehler des Bereichs. Fehler des Zugangs (account) gehen weiter;
     * jede andere Ausnahme beim Auslesen ist ein Fehler des Bereichs mit festem Text (RFB-3).
     */
    static func guarded<T>(_ fn: () throws -> T) throws -> (T?, UntisError?) {
        do {
            return (try fn(), nil)
        } catch let e as UntisError {
            if e.account { throw e }
            return (nil, e)
        } catch {
            return (nil, unexpected)
        }
    }

    /**
     * Einen Bereich abrufen: ein Fehler landet mit der Version der Schule in [errors] (Anzeige) und mit festem Text in
     * [report] (Diagnose); bei einem Verbindungsfehler bleiben die letzten Daten (last) stehen (RFE-1).
     */
    static func abrufen<T>(_ section: String, version: String, hatAlt: Bool, errors: inout [String: String],
                           report: inout [String: String], last: () -> [T], _ fn: () throws -> [T]) throws -> [T] {
        let (value, err) = try guarded(fn)
        guard let raw = err else { return value ?? [] }
        let e = withVersion(raw, version)
        errors[section] = e.message
        report[section] = e.report
        return e.connection && hatAlt ? last() : []
    }

    static func classNotFound(_ name: String) -> UntisError {
        UntisError(0, Texte.fehlerKlasseNichtGefunden(name), fixed: Texte.fehlerKlasseNichtGefundenKurz)
    }

    static func noToken(_ status: Int) -> UntisError { UntisError(status, Texte.fehlerRestToken) }

    static var noSession: UntisError { UntisError(0, Texte.fehlerAnmeldung) }

    /** Anzeigetext eines unbekannten WebUntis-Fehlers; ohne Meldung des Servers ohne Doppelpunkt. */
    static func webuntisFehler(_ code: Int, _ meldung: String) -> String {
        meldung.isEmpty ? Texte.fehlerWebuntisCodeOhneMeldung(String(code)) : Texte.fehlerWebuntisCode(String(code), meldung)
    }

    /** Fehler einer JSON-RPC-Antwort (`error`): bekannte Codes mit eigenem Text, sonst der Text des Servers (nur im Widget). */
    static func rpcError(_ err: JSON?) -> UntisError {
        let code = err?.isObject == true ? err!.i("code") : 0
        let msg = err?.isObject == true ? err!.s("message") : asStr(err)
        return UntisError(code, rpcText(code) ?? webuntisFehler(code, msg), fixed: rpcErrors[code] ?? Texte.fehlerWebuntisKurz)
    }

    /** Fehler einer Antwort der älteren Endpunkte (`data.error`); in der Diagnose nur der Aufzählungswert `messageKey`. */
    static func legacyError(_ err: JSON?) -> UntisError {
        let key = err?.obj("data")?.s("messageKey") ?? ""
        var enumKey = ""
        if case .string(let k)? = err?.obj("data")?["messageKey"], Diagnose.isEnum(k) { enumKey = k }
        return UntisError(-1, Texte.fehlerWebuntisMeldet(key.ifEmpty(asStr(err))),
                          fixed: enumKey.isEmpty ? Texte.fehlerWebuntisMeldetKurz : Texte.fehlerWebuntisMeldetSchluesselKurz(enumKey))
    }

    static func json(_ text: String, _ what: String) throws -> JSON {
        do {
            return try JSON.parse(text.trimmed)
        } catch {
            throw UntisError(0, Texte.fehlerKeinJson(what) + " " + Texte.hinweisServerPruefen, fixed: Texte.fehlerKeinJsonKurz,
                             unexpected: true)
        }
    }

    static func httpError(_ status: Int, _ text: String, _ what: String) -> UntisError {
        let parsed = (try? json(text, what)) ?? .null
        let code = parsed.s("errorCode")
        // Diagnose: errorCode nur als Aufzählungswert (kein freier Text vom Server)
        var enumCode = ""
        if case .string(let c)? = parsed["errorCode"], Diagnose.isEnum(c) { enumCode = c }
        switch status {
        case 403: return UntisError(403, Texte.fehlerHttp403)
        case 404: return UntisError(404, Texte.fehlerHttp404)
        case 300...399: return UntisError(status, Texte.fehlerHttpUmleitung(status))
        default:
            return UntisError(status, code.isEmpty ? Texte.fehlerHttp(status, what) : Texte.fehlerHttpMitCode(status, what, code),
                              fixed: enumCode.isEmpty ? Texte.fehlerHttpKurz(status) : Texte.fehlerHttpMitCodeKurz(status, enumCode),
                              connection: status >= 500)
        }
    }

    // ------------------------------------------------------------------ Schulsuche

    static func searchSchools(_ query: String, extraUrls: [String] = []) throws -> [SchoolInfo] {
        let q = query.trimmed
        if q.count < 3 { throw UntisError(-6003, Texte.fehlerSucheZuKurz) }
        let body: JSON = [
            "id": .string("wu_schulsuche-\(Int64(Date().timeIntervalSince1970 * 1000))"),
            "method": "searchSchool",
            "params": [["search": .string(q.lowercased())]],
            "jsonrpc": "2.0",
        ]
        var last: UntisError?
        for url in extraUrls + searchUrls {
            do {
                let (status, text) = try http("POST", url, ["Content-Type": "application/json", "Accept": "application/json"],
                                              Data(body.serialized.utf8))
                let root = try json(text, "Schulsuche")
                guard root.isObject else { throw UntisError(0, Texte.fehlerUnerwartet("Schulsuche")) }
                if truthy(root["error"]) {
                    let err = root.obj("error")
                    let code = err?.i("code") ?? 0
                    throw UntisError(code != 0 ? code : -1, rpcErrors[code] ?? err?.s("message").ifEmpty(Texte.fehlerWebuntisStandard) ?? Texte.fehlerWebuntisStandard,
                                     fixed: rpcErrors[code] ?? Texte.fehlerWebuntisKurz)   // fester Text für den Bericht: nie die Servermeldung
                }
                if status >= 400 { throw httpError(status, text, "Schulsuche") }
                return root.obj("result")?.arr("schools").objects.map {
                    SchoolInfo(displayName: $0.s("displayName"), loginName: $0.s("loginName"), server: $0.s("server"),
                               serverUrl: $0.s("serverUrl"), address: $0.s("address"))
                } ?? []
            } catch let e as UntisError {
                if e.code != 0 && !(300...599).contains(e.code) { throw e }
                last = e
            }
        }
        throw last ?? UntisError(0, Texte.fehlerSucheNichtErreichbar)
    }

    // ------------------------------------------------------------------ Abruf eines Zugangs

    /**
     * Alles für einen Zugang holen (eine Sitzung, seriell). Fehler einzelner Bereiche landen in
     * ChildData.errors, jede unerwartete Antwort als „Unerwartete Antwort.“ (RFB-3). Anmeldefehler und Fehler des
     * ganzen Zugangs (keine Antwort bei der Kinderliste, Neuanmeldung gescheitert) werden als UntisError geworfen;
     * der Aufrufer behält dann seine alten Daten. previous: die letzten Daten – bei einem Verbindungsfehler (keine
     * Antwort, Zeitüberschreitung, 5xx) bleiben die letzten Daten dieses Bereichs stehen, dazu der Fehler (RFE-1);
     * eine Absage des Servers (403, nicht freigegeben) leert den Bereich wie bisher.
     */
    static func fetchAccount(_ server: String, _ school: String, _ user: String, _ password: String, className: String = "",
                             today: Day = DateTime.now.day,
                             nowMillis: Int64 = Int64(Date().timeIntervalSince1970 * 1000),
                             trace: DiagnoseTrace? = nil, previous: AccountData? = nil) throws -> AccountData {
        let s = try Session(server, school)
        s.trace = trace
        try s.login(user, password)
        defer { s.logout() }
        let version = s.serverVersion()
        let kids = try s.children()
        let grid = try guarded { try s.timegrid() }.0 ?? []
        var children: [ChildData] = []
        for k in kids {
            var kid = k
            let old = previous?.children.first { $0.child.id == k.id }
            var errors: [String: String] = [:]
            var report: [String: String] = [:]
            /** Einen Bereich abrufen; bei einem Verbindungsfehler bleiben die letzten Daten (last) stehen (RFE-1). */
            func bereich<T>(_ section: String, last: () -> [T], _ fn: () throws -> [T]) throws -> [T] {
                try abrufen(section, version: version, hatAlt: old != nil, errors: &errors, report: &report, last: last, fn)
            }
            let lessons: [Lesson] = try bereich("timetable", last: {
                kid.classId = old!.child.classId
                kid.className = old!.child.className
                return old!.lessons
            }) {
                let raw: [Lesson]
                do {
                    raw = try s.upcoming(kid.id, 5, today)
                } catch let e as UntisError {
                    if e.account || className.isBlank { throw e }
                    raw = try s.upcoming(try s.findClassId(className), 1, today)
                }
                let l = Rules.applyTimegrid(raw, grid)
                if !l.isEmpty {
                    let (id, name) = Rules.mostCommonClass(l)
                    kid.classId = id
                    kid.className = name
                }
                return l
            }
            let homework: [Homework] = try bereich("homework", last: { old!.homework }) { try s.homework(kid, today) }
            let exams: [Exam] = try bereich("exams", last: { old!.exams }) { try s.exams(kid, today) }
            // Klassenbucheinträge und Abwesenheiten: zwei Abrufe mit eigenem Fehler, eine Liste (Zwischenspeicher)
            var classreg: [ClassregItem] = []
            classreg += try bereich("classreg", last: { old!.classreg.filter { $0.kind == "entry" } }) { try s.classreg(kid, today) }
            classreg += try bereich("absences", last: { old!.classreg.filter { $0.kind != "entry" } }) { try s.absences(kid, today) }
            children.append(ChildData(child: kid, lessons: lessons, homework: homework, exams: exams, classreg: classreg,
                                      errors: errors, errorsReport: report))
        }
        let msgs = try s.messages(today, previous: previous?.messages.filter { $0.kind == "message" })
        let msgError = msgs.error.map { withVersion($0, version) }
        let error = kids.isEmpty ? Texte.fehlerKeineSchueler : ""
        return AccountData(children: children, messages: msgs.messages, messagesError: msgError?.message ?? "",
                           messagesErrorReport: msgError?.report ?? "", fetchedAt: nowMillis, error: error, errorCode: 0,
                           serverVersion: version)
    }
}

/**
 * Eine Anmeldung (JSON-RPC) plus Bearer-Token für die REST-Schnittstelle.
 * WebUntis lässt pro Konto nur eine Sitzung zu – deshalb wird die JSON-RPC-Sitzung (JSESSIONID)
 * auch für REST verwendet, statt sich ein zweites Mal anzumelden.
 */
final class Session {
    let base: String
    let school: String
    private(set) var sessionId: String?
    private(set) var personId = 0
    private(set) var personType = 0
    private(set) var tenantId: String?
    private var token: String?
    private var app: JSON?
    private var appLoaded = false
    private var user = ""
    private var password = ""
    private var relogged = false   // höchstens eine Neuanmeldung je Sitzung (401)
    /** Für die Diagnose: zeichnet nur anonymisierte Antworten auf (SI-7), nie Rohdaten. */
    var trace: DiagnoseTrace?

    init(_ server: String, _ school: String) throws {
        base = Untis.normalizeServer(server)
        self.school = school.trimmed
        if base.isEmpty { throw UntisError(0, Texte.fehlerKeinServer) }
        if !Untis.urlAllowed(base) { throw UntisError(0, Untis.httpsOnly) }
        if self.school.isEmpty { throw UntisError(0, Texte.fehlerKeinSchulname) }
    }

    private func cookie() -> [String: String] {
        guard let sid = sessionId else { return [:] }
        let b64 = "_" + Data(school.utf8).base64EncodedString()
        return ["Cookie": "JSESSIONID=\(sid); schoolname=" + Untis.formEncode(b64)]
    }

    private func with(_ a: [String: String], _ b: [String: String]) -> [String: String] { a.merging(b) { _, new in new } }

    // ---------------------------------------------------------------- JSON-RPC

    @discardableResult
    func rpc(_ method: String, _ params: JSON? = nil) throws -> JSON {
        let url = "\(base)/WebUntis/jsonrpc.do?school=" + Untis.quote(school)
        let body: JSON = ["id": .string(Untis.clientId), "method": .string(method), "params": params ?? [:], "jsonrpc": "2.0"]
        let (status, text) = try Untis.http("POST", url,
            with(["Content-Type": "application/json; charset=UTF-8", "Accept": "application/json"], cookie()),
            Data(body.serialized.utf8))
        if (300...399).contains(status) { throw Untis.httpError(status, text, method) }
        let root: JSON
        do {
            root = try Untis.json(text, method)
        } catch let e as UntisError {
            if status >= 500 { throw Untis.httpError(status, text, method) }   // Seite des Servers statt JSON
            throw e
        }
        guard root.isObject else { throw Untis.unexpectedResponse(method) }
        if status >= 500 && !root.has("result") && !root.has("error") { throw Untis.httpError(status, text, method) }
        trace?.recordRpc(method, status, text)
        let err = root["error"]
        if truthy(err) { throw Untis.rpcError(err) }
        return root["result"] ?? .null
    }

    /**
     * WebUntis-Version der Schule aus der Startseite (ein GET ohne Cookie); "" = unbekannt. Scheitert der Abruf oder
     * steht keine Version darin, ist das kein Fehler. Die Version steht in den Adressen der Skripte
     * (…/WebUntis/static/2027.5.4/…); nur Ziffern und Punkte werden übernommen (SI-7).
     */
    func serverVersion() -> String {
        guard let (status, text) = try? Untis.http("GET", "\(base)/WebUntis/?school=" + Untis.quote(school), ["Accept": "text/html"]),
              status == 200 else { return "" }
        return Session.version(in: text)
    }

    static func version(in text: String) -> String {
        guard let r = text.range(of: "static/[0-9]{4}\\.[0-9]{1,4}\\.[0-9]{1,4}\\b", options: .regularExpression) else { return "" }
        return String(text[r].dropFirst("static/".count))
    }

    func login(_ user: String, _ password: String) throws {
        if user.isBlank { throw UntisError(0, Texte.fehlerKeinBenutzer) }
        // SI-2: nie mit leerem Passwort anmelden – das zählt beim Server als Fehlversuch.
        if password.isEmpty { throw Untis.noPassword }
        self.user = user
        self.password = password
        let res = try rpc("authenticate", ["user": .string(user), "password": .string(password), "client": .string(Untis.clientId)])
        guard res.isObject, truthy(res["sessionId"]) else { throw Untis.noSession }
        sessionId = res.s("sessionId")
        personId = res.i("personId")
        personType = res.i("personType")
        token = nil
    }

    func logout() {
        if sessionId != nil { _ = try? rpc("logout") }
        sessionId = nil
        token = nil
    }

    // ---------------------------------------------------------------- REST

    private func ensureToken() throws {
        if token != nil { return }
        let (status, text) = try Untis.http("GET", "\(base)/WebUntis/api/token/new", with(["Accept": "*/*"], cookie()))
        let tok = text.trimmed
        if status != 200 || tok.isEmpty || tok.hasPrefix("<") { throw Untis.noToken(status) }
        token = tok
    }

    private func ensureApp() throws {
        if appLoaded { return }
        let res = try rest("GET", "api/rest/view/v1/app/data", tenant: false)
        app = res.isObject ? res : nil
        appLoaded = res != .null
        let tid = app?.obj("tenant")?["id"]
        tenantId = truthy(tid) ? asStr(tid) : nil
    }

    /**
     * Sitzung verloren (REST antwortet 401): einmal je Sitzung abmelden und neu anmelden (RFB-1). Scheitert die
     * Anmeldung (Passwort geändert, Schule), ist das ein Fehler des Zugangs – kein Bereich versucht es noch einmal.
     */
    private func relogin() throws {
        relogged = true
        logout()
        do {
            try login(user, password)
        } catch var e as UntisError {
            e.account = true
            throw e
        }
    }

    /** Aufruf der REST-Schnittstelle. path relativ zu /WebUntis/, z. B. "api/rest/view/v1/exams". */
    func rest(_ method: String, _ path: String, _ params: [(String, JSON)]? = nil, body: JSON? = nil,
              tenant: Bool = true) throws -> JSON {
        try ensureToken()
        if tenant { try ensureApp() }
        var url = "\(base)/WebUntis/\(path)"
        if let p = params, !p.isEmpty { url += "?" + Untis.urlencode(p) }
        var headers = ["Authorization": "Bearer \(token ?? "")", "Accept": "application/json, text/plain, */*"]
        headers = with(headers, cookie())
        if tenant, let t = tenantId { headers["Tenant-Id"] = t }
        var data: Data?
        if let b = body {
            headers["Content-Type"] = "application/json"
            data = Data(b.serialized.utf8)
        }
        let (status, text) = try Untis.http(method, url, headers, data)
        if status == 401 && !relogged {
            try relogin()
            return try rest(method, path, params, body: body, tenant: tenant)
        }
        if status >= 300 {
            trace?.recordFailure(path, status, text)
            throw Untis.httpError(status, text, String(path.split(separator: "/").last ?? ""))
        }
        let result = try Untis.json(text, path)
        trace?.recordBody(path, status, text)
        return result
    }

    /** Ältere Endpunkte unter /WebUntis/api/… (Sitzungs-Cookie). Liefert das Feld "data". */
    func legacy(_ path: String, _ params: [(String, JSON)]) throws -> JSON {
        let url = "\(base)/WebUntis/\(path)?" + Untis.urlencode(params)
        let (status, text) = try Untis.http("GET", url, with(["Accept": "application/json"], cookie()))
        if status >= 300 {
            trace?.recordFailure(path, status, text)
            throw Untis.httpError(status, text, String(path.split(separator: "/").last ?? ""))
        }
        let root = try Untis.json(text, path)
        trace?.recordBody(path, status, text)
        guard let data = root.obj("data") else { throw Untis.unexpectedResponse(path) }
        let err = data["error"]
        if truthy(err) { throw Untis.legacyError(err) }
        return data
    }

    // ---------------------------------------------------------------- Kinder

    /**
     * Schülerkonto: das Kind selbst. Eltern-Konto: alle verknüpften Kinder. Kein Weg ist Pflicht: fehlt einer (403,
     * 404, unerwartete Antwort), gilt der nächste. Kein Netz, 5xx und ein Fehler der Anmeldung dagegen sind ein Fehler
     * des Zugangs – sonst wäre die Kinderliste leer und der Zwischenspeicher überschrieben (RFB-2).
     */
    func children() throws -> [Child] {
        var kids: [Child] = []
        do {
            let menu = try rest("GET", "api/rest/view/v1/timetable/menu")
            for dep in menu.arr("dependents").objects {
                let r = dep.obj("resource") ?? [:]
                if dep.s("type").uppercased() == "STUDENT" && truthy(r["id"]) {
                    kids.append(Child(id: r.i("id"), name: Parse.nameOf(r, "displayName", "longName", "shortName").ifEmpty(Texte.kindNameVorgabe("\(r.i("id"))"))))
                }
            }
            let mine = menu.obj("myTimetable") ?? [:]
            if kids.isEmpty, mine.s("type").uppercased() == "STUDENT", let r = mine.obj("resource"), truthy(r["id"]) {
                kids.append(Child(id: r.i("id"), name: Parse.nameOf(r, "displayName", "longName", "shortName").ifEmpty(Texte.kindNameVorgabe("\(r.i("id"))"))))
            }
        } catch let e as UntisError {
            var z = e
            if z.code == 401 { z.account = true }
            if z.connection || z.account { throw z }
        }
        if kids.isEmpty {
            do {
                try ensureApp()
                for st in (app?.obj("user")?.arr("students")).objects {
                    if let sid = ["id", "personId", "studentId"].map({ st[$0] }).first(where: { truthy($0) }) {
                        let id = asInt(sid)
                        kids.append(Child(id: id, name: Parse.nameOf(st, "displayName", "name", "longName").ifEmpty(Texte.kindNameVorgabe("\(id)"))))
                    }
                }
            } catch let e as UntisError {
                var z = e
                if z.code == 401 { z.account = true }
                if z.connection || z.account { throw z }
            }
        }
        if kids.isEmpty && personType == 5 {
            var name = ""
            do {
                try ensureApp()
                name = Parse.nameOf(app?.obj("user")?["person"], "displayName")
            } catch let e as UntisError {
                var z = e
                if z.code == 401 { z.account = true }
                if z.connection || z.account { throw z }
            }
            kids.append(Child(id: personId, name: name.ifEmpty(user)))
        }
        return kids
    }

    // ---------------------------------------------------------------- Stundenplan

    func timegrid() throws -> [TimeUnit] {
        var out: [TimeUnit] = []
        for d in try rpc("getTimegridUnits").arrayValue.objects {
            for u in d.arr("timeUnits").objects {
                out.append(TimeUnit(day: d.i("day"), name: u.s("name"), start: u.i("startTime"), end: u.i("endTime")))
            }
        }
        return out
    }

    func findClassId(_ name: String) throws -> Int {
        for k in try rpc("getKlassen").arrayValue.objects where k.s("name").trimmed.lowercased() == name.trimmed.lowercased() {
            return k.i("id")
        }
        throw Untis.classNotFound(name)
    }

    func timetable(_ elId: Int, _ elType: Int, _ start: Day, _ end: Day) throws -> [Lesson] {
        let fields: JSON = ["id", "name", "longname"]
        let opts: JSON = [
            "element": ["id": .int(Int64(elId)), "type": .int(Int64(elType))],
            "startDate": .int(Int64(start.untis)), "endDate": .int(Int64(end.untis)),
            "showInfo": true, "showSubstText": true, "showLsText": true, "showBooking": true, "showStudentgroup": true,
            "klasseFields": fields, "roomFields": fields, "subjectFields": fields, "teacherFields": fields,
        ]
        let res = try rpc("getTimetable", ["options": opts])
        if truthy(res) && res.arrayValue == nil { throw Untis.unexpected }
        return res.arrayValue.values.compactMap { Parse.lesson($0) }
    }

    /** Heute + 13 Tage; reicht der Zeitraum über das Schuljahr hinaus, wird er verkleinert. */
    func upcoming(_ elId: Int, _ elType: Int, _ today: Day) throws -> [Lesson] {
        for span in [Rules.timetableDays, 6, 2, 0] {
            do {
                return try timetable(elId, elType, today, today.plus(span))
            } catch let e as UntisError {
                if e.code != -7004 && e.code != -8507 { throw e }
            }
        }
        return []   // heute außerhalb des Schuljahres (Ferien)
    }

    // ---------------------------------------------------------------- Hausübungen

    func homework(_ child: Child, _ today: Day) throws -> [Homework] {
        let start = today.plus(Rules.homeworkFrom)
        let end = today.plus(Rules.homeworkTo)
        do {
            let body: JSON = [
                "classId": child.classId != 0 ? .int(Int64(child.classId)) : .null,
                "teacherId": .null, "subjectId": .null,
                "dateRange": ["start": .string(start.description), "end": .string(end.description)],
                "dateRangeType": "WEEK",
            ]
            let res = try rest("POST", "api/rest/view/v1/classreg/homework/list", body: body)
            if truthy(res) && !res.isObject { throw Untis.unexpected }
            return res.arr("homeworkList").values.compactMap { Parse.homework($0) }
        } catch let e as UntisError {
            if ![400, 403, 404, 405].contains(e.code) { throw e }
        }
        let data = try legacy("api/homeworks/lessons", [("startDate", .int(Int64(start.untis))), ("endDate", .int(Int64(end.untis)))])
        var subjects: [Int64: String] = [:]
        for l in data.arr("lessons").objects { subjects[l.l("id")] = Parse.nameOf(l, "subject", "name") }
        var out: [Homework] = []
        for x in data.arr("homeworks").values {
            guard var h = Parse.homework(x) else { continue }
            if h.subject.isEmpty { h.subject = subjects[x.l("lessonId")] ?? "" }
            out.append(h)
        }
        return out
    }

    // ---------------------------------------------------------------- Tests

    func exams(_ child: Child, _ today: Day) throws -> [Exam] {
        let start = today
        let end = today.plus(Rules.examsTo)
        do {
            let res = try rest("GET", "api/rest/view/v1/exams",
                               [("start", .string(start.description)), ("end", .string(end.description)), ("withDeleted", "false")])
            if truthy(res) && !res.isObject { throw Untis.unexpected }
            var out: [Exam] = []
            for x in res.arr("exams").objects {
                if truthy(x["deleted"]) { continue }
                let ids = x.arr("students").objects.map { $0.l("id") }
                let classes = x.arr("classes").objects.map { $0.l("id") }
                if !ids.isEmpty && !ids.contains(Int64(child.id)) { continue }
                if ids.isEmpty && !classes.isEmpty && child.classId != 0 && !classes.contains(Int64(child.classId)) { continue }
                out.append(Parse.examRest(x))
            }
            return out
        } catch let e as UntisError {
            if ![400, 403, 404, 405].contains(e.code) { throw e }
        }
        let data = try legacy("api/exams", [("startDate", .int(Int64(start.untis))), ("endDate", .int(Int64(end.untis))),
                                            ("klasseId", .int(Int64(child.classId != 0 ? child.classId : -1))), ("withGrades", "false")])
        var out: [Exam] = []
        for x in data.arr("exams").objects {
            let ids = x.arr("assignedStudents").objects.map { $0.l("id") }
            if !ids.isEmpty && !ids.contains(Int64(child.id)) { continue }
            out.append(Parse.examLegacy(x))
        }
        return out
    }

    // ---------------------------------------------------------------- Abwesenheiten, Klassenbucheinträge

    /** Abwesenheiten und Verspätungen (eigener Bereich "absences"). */
    func absences(_ child: Child, _ today: Day) throws -> [ClassregItem] {
        let start = today.plus(Rules.classregFrom)
        let data = try legacy("api/classreg/absences/students", [
            ("startDate", .int(Int64(start.untis))), ("endDate", .int(Int64(today.untis))),
            ("studentId", .int(Int64(child.id))), ("excuseStatusId", -1),
        ])
        return data.arr("absences").values.compactMap { Parse.absence($0) }
    }

    /**
     * Klassenbucheinträge (Bereich "classreg"): zuerst der Web-Abruf der Weboberfläche; scheitert er mit 400, 403, 404
     * oder 405, der JSON-RPC-Rückfall getClassregEvents. „Nicht freigegeben“ nur, wenn auch der -32601 meldet.
     */
    func classreg(_ child: Child, _ today: Day) throws -> [ClassregItem] {
        let start = today.plus(Rules.classregFrom)
        do {
            let data = try legacy("api/classreg/classregevents", [
                ("startDate", .int(Int64(start.untis))), ("endDate", .int(Int64(today.untis))),
                ("studentId", .int(Int64(child.id))),
            ])
            if truthy(data["rows"]) && data.arr("rows") == nil { throw Untis.unexpected }
            return data.arr("rows").objects.compactMap { Parse.classregRow($0, child) }
        } catch let e as UntisError where [400, 403, 404, 405].contains(e.code) {
        }
        var out: [ClassregItem] = []
        let params: JSON = ["startDate": .int(Int64(start.untis)), "endDate": .int(Int64(today.untis)),
                            "element": ["id": .int(Int64(child.id)), "type": 5]]
        let res: JSON
        do {
            do {
                res = try rpc("getClassregEvents", params)
            } catch let e as UntisError {
                if e.code != -32602 && e.code != -32600 { throw e }
                res = try rpc("getClassregEvents", ["startDate": .int(Int64(start.untis)), "endDate": .int(Int64(today.untis))])
            }
        } catch let e as UntisError where e.code == -32601 {
            throw UntisError(e.code, Rules.classregNotOffered)
        }
        if truthy(res) && res.arrayValue == nil { throw Untis.unexpected }
        for x in res.arrayValue.objects {
            if truthy(x["studentid"]) && x.i("studentid") != child.id { continue }
            out.append(ClassregItem(kind: "entry", date: Parse.date(x["date"]), title: x.s("reason"), text: x.s("text"),
                                    subject: x.s("subject")))
        }
        return out
    }

    // ---------------------------------------------------------------- Mitteilungen

    /**
     * Nachrichten des Tages und Mitteilungen; error: der Fehler der Mitteilungen (RFB-4). Scheitern die Mitteilungen,
     * kommen die Nachrichten des Tages trotzdem; bei einem Verbindungsfehler bleiben die letzten Mitteilungen
     * (previous, RFE-1). Die Nachrichten des Tages gelten nur für heute und bleiben nie stehen; fehlen sie, ist das
     * kein Fehler – nicht jede Schule bietet sie an.
     */
    func messages(_ today: Day, previous: [Message]? = nil) throws -> (messages: [Message], error: UntisError?) {
        var out: [Message] = []
        out += try Untis.guarded { () throws -> [Message] in
            let data = try legacy("api/public/news/newsWidgetData", [("date", .int(Int64(today.untis)))])
            return data.arr("messagesOfDay").objects.map { x in
                Message(id: x.l("id"), kind: "news", date: today.untis, time: 0, subject: Parse.stripHtml(x.s("subject")),
                        sender: "", preview: Parse.stripHtml(x.s("text")))
            }
        }.0 ?? []
        let (found, error) = try Untis.guarded { () throws -> [Message] in
            let res = try rest("GET", "api/rest/view/v1/messages")
            if truthy(res) && !res.isObject { throw Untis.unexpected }
            return res.arr("incomingMessages").objects.map { x in
                Message(id: x.l("id"), kind: "message", date: Parse.date(x["sentDateTime"]), time: Parse.time(x["sentDateTime"]),
                        subject: x.s("subject"), sender: Parse.nameOf(x["sender"], "displayName"),
                        preview: Parse.stripHtml(x.s("contentPreview")), unread: !truthy(x["isMessageRead"]))
            }
        }
        out += found ?? (error?.connection == true ? previous ?? [] : [])
        return (out, error)
    }
}
