package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject
import org.json.JSONTokener
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URI
import java.net.URL
import java.net.URLDecoder
import java.net.URLEncoder
import java.time.LocalDate
import java.util.Base64
import javax.net.ssl.HttpsURLConnection

/*
 * Abruf aus WebUntis – Port von linux/untis.py (Session, fetch_account, search_schools).
 *
 * Schnittstellen:
 * - JSON-RPC  /WebUntis/jsonrpc.do            Anmeldung, Stundenplan, Zeitraster, Klassenbucheinträge
 * - REST      /WebUntis/api/rest/view/v1/...  Kinder, Hausübungen, Tests, Mitteilungen (Bearer-Token)
 * - alt       /WebUntis/api/...               Rückfall für Hausübungen/Tests, Abwesenheiten, Nachrichten des Tages
 */
object Untis {
    const val CLIENT_ID = "StundenplanWidget"
    var userAgent = "Mozilla/5.0 (Linux; Android) StundenplanWidget/2.0"
    val SEARCH_URLS = listOf("https://schoolsearch.webuntis.com/schoolquery2", "https://mobile.webuntis.com/ms/schoolquery2")

    val RPC_ERRORS = mapOf(
        -8500 to "Schule nicht gefunden – Schulname prüfen.",
        -8504 to "Benutzername oder Passwort falsch.",
        -8520 to "Nicht angemeldet (Sitzung abgelaufen).",
        -8509 to "Keine Berechtigung.",
        -7004 to "Datum liegt außerhalb des Schuljahres.",
        -8507 to "Datum liegt außerhalb des Schuljahres.",
        -6003 to "Zu viele Treffer – bitte genauer suchen.",
    )

    /** quote(): Leerzeichen als %20 (für Pfad/Cookie). */
    internal fun quote(s: String): String = URLEncoder.encode(s, "UTF-8").replace("+", "%20")

    /** urlencode() wie in Python (Leerzeichen als +). */
    internal fun urlencode(params: List<Pair<String, Any?>>): String =
        params.joinToString("&") { (k, v) -> URLEncoder.encode(k, "UTF-8") + "=" + URLEncoder.encode(asStr(v), "UTF-8") }

    /** Akzeptiert "nessa.webuntis.com" oder eine komplette WebUntis-URL. */
    fun normalizeServer(server: String?): String {
        var s = (server ?: "").trim()
        if (s.isEmpty()) return ""
        if (!s.contains("://")) s = "https://" + s.trimStart('/')
        return try {
            val u = URI(s)
            if (u.host.isNullOrEmpty() || u.rawAuthority.isNullOrEmpty()) "" else u.scheme + "://" + u.rawAuthority
        } catch (_: Exception) { "" }
    }

    /*
     * SI-5 (docs/entwicklung/sicherheit.md): nur HTTPS. Einzige Ausnahme ist der Mock-Server
     * tools/mock_untis.py auf dem eigenen Rechner (im Emulator 10.0.2.2) – den Schalter setzen nur
     * Tests und Debug-Builds (StundenplanApp), in der Release-APK bleibt er aus.
     */
    @Volatile var allowLocalHttp = false
    private val LOCAL_HOSTS = setOf("127.0.0.1", "localhost", "10.0.2.2")
    const val HTTPS_ONLY = "Nur https:// ist erlaubt – über http:// ginge das Passwort unverschlüsselt durchs Netz." +
        " Server-Adresse ohne „http://“ eingeben."

    @Suppress("DEPRECATION")
    fun urlAllowed(url: String): Boolean {
        val u = try { URL(url) } catch (_: Exception) { return false }
        return u.protocol == "https" || (allowLocalHttp && u.protocol == "http" && u.host in LOCAL_HOSTS)
    }

    /** Liest den Parameter "school" aus einer WebUntis-URL. */
    fun schoolFromUrl(url: String?): String {
        val q = (url ?: "").substringAfter('?', "").substringBefore('#')
        for (part in q.split('&')) {
            val k = part.substringBefore('=')
            if (k.equals("school", ignoreCase = true) && part.contains('='))
                return try { URLDecoder.decode(part.substringAfter('='), "UTF-8").trim() } catch (_: Exception) { "" }
        }
        return ""
    }

    /** "" für eine Adresse, die nicht benutzt werden darf. */
    fun webUrl(server: String, school: String): String {
        val base = normalizeServer(server)
        return if (urlAllowed(base)) base + "/WebUntis/?school=" + quote(school.trim()) else ""
    }

    /** Liefert (Status, Text). Weiterleitungen werden nicht verfolgt (3xx kommt als Status zurück). */
    @Suppress("DEPRECATION")   // URL(String): auf der JVM ab Java 20 abgekündigt, auf Android nicht
    internal fun http(method: String, url: String, headers: Map<String, String>, body: ByteArray? = null): Pair<Int, String> {
        if (!urlAllowed(url)) throw UntisException(0, HTTPS_ONLY)
        val host = try { URL(url).host } catch (_: Exception) { url }
        val c = try { URL(url).openConnection() as HttpURLConnection } catch (_: Exception) {
            throw UntisException(0, "Ungültige Server-Adresse.")
        }
        try {
            (c as? HttpsURLConnection)?.sslSocketFactory = Tls12SocketFactory.instance   // SI-5
            c.requestMethod = method
            c.instanceFollowRedirects = false
            c.useCaches = false
            c.connectTimeout = 15000
            c.readTimeout = 20000
            c.setRequestProperty("User-Agent", userAgent)
            c.setRequestProperty("Cache-Control", "no-cache")
            c.setRequestProperty("Pragma", "no-cache")
            c.setRequestProperty("X-Requested-With", "XMLHttpRequest")
            for ((k, v) in headers) c.setRequestProperty(k, v)
            if (body != null) {
                c.doOutput = true
                c.outputStream.use { it.write(body) }
            }
            val status = c.responseCode
            val stream = if (status >= 400) c.errorStream else c.inputStream
            val text = stream?.use { String(it.readBytes(), Charsets.UTF_8) } ?: ""
            return status to text
        } catch (e: IOException) {
            throw UntisException(0, "Keine Verbindung zu $host (${e.javaClass.simpleName}: ${e.message})",
                "Keine Verbindung (${e.javaClass.simpleName})", connection = true)
        } finally {
            c.disconnect()
        }
    }

    /** Fester Text für jede Antwort, aus der sich nichts lesen lässt (RFB-3). */
    const val UNEXPECTED = "Unerwartete Antwort."

    fun unexpected() = UntisException(0, UNEXPECTED)

    /**
     * Ein Bereich in einem Aufruf: Ergebnis oder Fehler des Bereichs. Fehler des Zugangs (account) gehen weiter; jede
     * andere Ausnahme beim Auslesen ist ein Fehler des Bereichs mit festem Text (RFB-3).
     */
    internal fun <T> guarded(fn: () -> T): Pair<T?, UntisException?> = try {
        fn() to null
    } catch (e: UntisException) {
        if (e.account) throw e
        null to e
    } catch (_: Exception) {
        null to unexpected()
    }

    /** json.loads: Objekt, Liste, String, Zahl, Wahrheitswert oder null; sonst Fehler. */
    internal fun json(text: String, what: String): Any? {
        val t = text.trim()
        try {
            when {
                t.startsWith("{") -> return JSONObject(t)
                t.startsWith("[") -> return JSONArray(t)
                t == "null" -> return null
                t == "true" -> return true
                t == "false" -> return false
                t.startsWith("\"") -> return JSONTokener(t).nextValue()
                Regex("-?\\d+(\\.\\d+)?([eE][+-]?\\d+)?").matches(t) -> return t.toLongOrNull() ?: t.toDouble()
            }
        } catch (_: Exception) {
        } catch (_: StackOverflowError) {   // zu tief verschachtelt: wie kein JSON
        }
        throw UntisException(0, "Unerwartete Antwort ($what) – kein JSON.", "Unerwartete Antwort – kein JSON.")
    }

    internal fun httpError(status: Int, text: String, what: String): UntisException {
        val code = try { (json(text, what) as? JSONObject)?.s("errorCode").orEmpty() } catch (_: UntisException) { "" }
        return when {
            status == 403 -> UntisException(403, "Keine Berechtigung (von der Schule nicht freigegeben).")
            status == 404 -> UntisException(404, "Von diesem WebUntis-Server nicht angeboten.")
            status in 300..399 -> UntisException(status, "Server leitet um (HTTP $status) – Server und Schulname prüfen.")
            else -> UntisException(status, "HTTP-Fehler $status bei $what" + if (code.isNotEmpty()) " ($code)" else "",
                "HTTP-Fehler $status" + Diagnose.enumOr(code).let { if (it.isNotEmpty()) " ($it)" else "" },
                connection = status >= 500)
        }
    }

    fun searchSchools(query: String, extraUrls: List<String> = emptyList()): List<SchoolInfo> {
        val q = query.trim()
        if (q.length < 3) throw UntisException(-6003, "Bitte mindestens 3 Zeichen eingeben.")
        val body = JSONObject()
            .put("id", "wu_schulsuche-" + System.currentTimeMillis())
            .put("method", "searchSchool")
            .put("params", JSONArray().put(JSONObject().put("search", q.lowercase())))
            .put("jsonrpc", "2.0")
            .toString().toByteArray(Charsets.UTF_8)
        var last: UntisException? = null
        for (url in extraUrls + SEARCH_URLS) {
            try {
                val (status, text) = http("POST", url, mapOf("Content-Type" to "application/json", "Accept" to "application/json"), body)
                val root = json(text, "Schulsuche") as? JSONObject ?: throw UntisException(0, "Unerwartete Antwort (Schulsuche).")
                if (truthy(root.opt("error"))) {
                    val err = root.obj("error")
                    val code = err?.i("code") ?: 0
                    throw UntisException(if (code != 0) code else -1, RPC_ERRORS[code] ?: err?.s("message")?.ifEmpty { null } ?: "Fehler",
                        RPC_ERRORS[code] ?: "WebUntis-Fehler")   // fester Text für den Bericht: nie die Servermeldung
                }
                if (status >= 400) throw httpError(status, text, "Schulsuche")
                return root.obj("result")?.arr("schools").objects().map {
                    SchoolInfo(it.s("displayName"), it.s("loginName"), it.s("server"), it.s("serverUrl"), it.s("address"))
                }
            } catch (e: UntisException) {
                if (e.code != 0 && e.code !in 300..599) throw e
                last = e
            }
        }
        throw last ?: UntisException(0, "Schulsuche nicht erreichbar.")
    }

    /**
     * Alles für einen Zugang holen (eine Sitzung, seriell). Fehler einzelner Bereiche landen in
     * ChildData.errors, jede unerwartete Antwort als „Unerwartete Antwort.“ (RFB-3). Anmeldefehler und Fehler des
     * ganzen Zugangs (keine Antwort bei der Kinderliste, Neuanmeldung gescheitert) werden als UntisException geworfen;
     * der Aufrufer behält dann seine alten Daten. [previous]: die letzten Daten – bei einem Verbindungsfehler
     * (keine Antwort, Zeitüberschreitung, 5xx) bleiben die letzten Daten dieses Bereichs stehen, dazu der Fehler
     * (RFE-1); eine Absage des Servers (403, nicht freigegeben) leert den Bereich wie bisher. Mit [trace] landen die
     * Antworten für die Diagnose (Diagnose.kt) in der Liste – dort werden sie anonymisiert.
     */
    fun fetchAccount(
        server: String, school: String, user: String, password: String, className: String = "",
        today: LocalDate = LocalDate.now(), nowMillis: Long = System.currentTimeMillis(),
        trace: MutableList<TraceEntry>? = null, previous: AccountData? = null,
    ): AccountData {
        val s = Session(server, school)
        s.trace = trace
        s.login(user, password)
        try {
            val kids = s.children()
            val grid = guarded { s.timegrid() }.first.orEmpty()
            val children = ArrayList<ChildData>()
            for (k in kids) {
                var kid = k
                val old = previous?.children?.firstOrNull { it.child.id == k.id }
                val errors = LinkedHashMap<String, String>()
                val report = LinkedHashMap<String, String>()   // Bereich → fester Text für die Diagnose
                /** Einen Bereich abrufen; bei einem Verbindungsfehler bleiben die letzten Daten (last) stehen (RFE-1). */
                fun <T> bereich(section: String, last: () -> List<T>, fn: () -> List<T>): List<T> {
                    val (value, err) = guarded(fn)
                    if (err == null) return value.orEmpty()
                    errors[section] = err.message.orEmpty(); report[section] = err.report()
                    return if (err.connection && old != null) last() else emptyList()
                }
                val lessons = bereich("timetable", {
                    kid = kid.copy(classId = old!!.child.classId, className = old.child.className)
                    old.lessons
                }) {
                    val raw = try {
                        s.upcoming(kid.id, 5, today)
                    } catch (e: UntisException) {
                        if (e.account || className.isBlank()) throw e
                        s.upcoming(s.findClassId(className), 1, today)
                    }
                    val l = Rules.applyTimegrid(raw, grid)
                    if (l.isNotEmpty()) {
                        val (id, name) = Rules.mostCommonClass(l)
                        kid = kid.copy(classId = id, className = name)
                    }
                    l
                }
                val homework = bereich("homework", { old!!.homework }) { s.homework(kid, today) }
                val exams = bereich("exams", { old!!.exams }) { s.exams(kid, today) }
                // Klassenbucheinträge und Abwesenheiten: zwei Abrufe mit eigenem Fehler, eine Liste (Zwischenspeicher)
                val classreg = ArrayList<ClassregItem>()
                classreg += bereich("classreg", { old!!.classreg.filter { it.kind == "entry" } }) { s.classreg(kid, today) }
                classreg += bereich("absences", { old!!.classreg.filter { it.kind != "entry" } }) { s.absences(kid, today) }
                children += ChildData(kid, lessons, homework, exams, classreg, errors, report)
            }
            val msgs = s.messages(today, previous?.messages?.filter { it.kind == "message" })
            val error = if (kids.isEmpty()) "Für dieses Konto wurden keine Schüler gefunden." else ""
            return AccountData(children, msgs.messages, msgs.error?.message.orEmpty(), msgs.error?.report().orEmpty(), nowMillis, error, 0)
        } finally {
            s.logout()
        }
    }
}

/**
 * Eine Anmeldung (JSON-RPC) plus Bearer-Token für die REST-Schnittstelle.
 * WebUntis lässt pro Konto nur eine Sitzung zu – deshalb wird die JSON-RPC-Sitzung (JSESSIONID)
 * auch für REST verwendet, statt sich ein zweites Mal anzumelden.
 */
class Session(server: String, school: String) {
    val base: String = Untis.normalizeServer(server)
    val school: String = school.trim()
    var sessionId: String? = null
        private set
    var personId = 0
        private set
    var personType = 0
        private set
    var tenantId: String? = null
        private set
    private var token: String? = null
    private var app: JSONObject? = null
    private var appLoaded = false
    private var user = ""
    private var password = ""
    private var relogged = false   // höchstens eine Neuanmeldung je Sitzung (401)

    /** Für die Diagnose: jede Antwort (Was, Status, Inhalt) – nur im Arbeitsspeicher, anonymisiert wird erst beim Bericht. */
    var trace: MutableList<TraceEntry>? = null

    private fun record(what: String, status: Int, payload: Any?) {
        trace?.add(TraceEntry(what, status, payload))
    }

    /**
     * Eine Antwort mit ihrem Text aufzeichnen: für die Diagnose wird der Text noch einmal genau gelesen
     * ([ExactJson]: Reihenfolge der Schlüssel, Zahlen mit Rohtext), weil org.json große und
     * Exponentzahlen zu Double macht (SI-7: gleiche Kennungen müssen gleiche Nummern bekommen).
     * [pick]: bei JSON-RPC nur "result", sonst "error". Lässt sich der Text so nicht lesen, gilt [parsed].
     */
    private fun recordText(what: String, status: Int, text: String, parsed: Any?, pick: Boolean = false) {
        if (trace == null) return
        val exact = try { ExactJson.parse(text) } catch (_: Exception) { record(what, status, parsed); return }
        record(what, status, if (pick && exact is Map<*, *>) (if (exact.containsKey("result")) exact["result"] else exact["error"]) else exact)
    }

    init {
        if (base.isEmpty()) throw UntisException(0, "Kein Server eingetragen.")
        if (!Untis.urlAllowed(base)) throw UntisException(0, Untis.HTTPS_ONLY)
        if (this.school.isEmpty()) throw UntisException(0, "Kein Schulname eingetragen.")
    }

    fun webUrl() = "$base/WebUntis/?school=" + Untis.quote(school)

    private fun cookie(): Map<String, String> {
        val sid = sessionId ?: return emptyMap()
        val b64 = "_" + Base64.getEncoder().encodeToString(school.toByteArray(Charsets.UTF_8))
        return mapOf("Cookie" to "JSESSIONID=$sid; schoolname=" + URLEncoder.encode(b64, "UTF-8"))
    }

    // ---------------------------------------------------------------- JSON-RPC

    fun rpc(method: String, params: Any? = null): Any? {
        val url = "$base/WebUntis/jsonrpc.do?school=" + Untis.quote(school)
        val body = JSONObject().put("id", Untis.CLIENT_ID).put("method", method)
            .put("params", params ?: JSONObject()).put("jsonrpc", "2.0")
        val (status, text) = Untis.http("POST", url,
            mapOf("Content-Type" to "application/json; charset=UTF-8", "Accept" to "application/json") + cookie(),
            body.toString().toByteArray(Charsets.UTF_8))
        if (status in 300..399) throw Untis.httpError(status, text, method)
        val parsed = try {
            Untis.json(text, method)
        } catch (e: UntisException) {
            if (status >= 500) throw Untis.httpError(status, text, method)   // Seite des Servers statt JSON
            throw e
        }
        val root = parsed as? JSONObject ?: throw UntisException(0, "Unerwartete Antwort ($method).", "Unerwartete Antwort.")
        if (status >= 500 && !root.has("result") && !root.has("error")) throw Untis.httpError(status, text, method)
        recordText("rpc:$method", status, text, if (root.has("result")) root.opt("result") else root.opt("error"), pick = true)
        val err = root.opt("error")
        if (truthy(err)) {
            val e = err as? JSONObject
            val code = e?.i("code") ?: 0
            throw UntisException(code, Untis.RPC_ERRORS[code] ?: "WebUntis-Fehler $code: ${e?.s("message") ?: asStr(err)}",
                Untis.RPC_ERRORS[code] ?: "WebUntis-Fehler")
        }
        return root.opt("result").takeUnless { it == JSONObject.NULL }
    }

    fun login(user: String, password: String) {
        if (user.isBlank()) throw UntisException(0, "Kein Benutzername eingetragen.")
        // SI-2: nie mit leerem Passwort anmelden – das zählt beim Server als Fehlversuch.
        if (password.isEmpty())
            throw UntisException(0, "Kein Passwort gespeichert – beim Zugang neu eingeben.", "Kein Passwort im Android-Keystore")
        this.user = user
        this.password = password
        val res = rpc("authenticate", JSONObject().put("user", user).put("password", password).put("client", Untis.CLIENT_ID))
            as? JSONObject
        if (res == null || !truthy(res.opt("sessionId")))
            throw UntisException(0, "Anmeldung fehlgeschlagen (keine Sitzung erhalten).")
        sessionId = res.s("sessionId")
        personId = res.i("personId")
        personType = res.i("personType")
        token = null
    }

    fun logout() {
        if (sessionId != null) {
            try { rpc("logout") } catch (_: UntisException) { }
        }
        sessionId = null
        token = null
    }

    // ---------------------------------------------------------------- REST

    private fun ensureToken() {
        if (token != null) return
        val (status, text) = Untis.http("GET", "$base/WebUntis/api/token/new", mapOf("Accept" to "*/*") + cookie())
        val tok = text.trim()
        if (status != 200 || tok.isEmpty() || tok.startsWith("<"))
            throw UntisException(status, "REST-Zugang nicht möglich (kein Token).")
        token = tok
    }

    private fun ensureApp() {
        if (appLoaded) return
        val res = rest("GET", "api/rest/view/v1/app/data", tenant = false)
        app = res as? JSONObject
        appLoaded = res != null
        tenantId = app?.obj("tenant")?.opt("id")?.let { if (truthy(it)) asStr(it) else null }
    }

    /**
     * Sitzung verloren (REST antwortet 401): einmal je Sitzung abmelden und neu anmelden (RFB-1). Scheitert die
     * Anmeldung (Passwort geändert, Schule), ist das ein Fehler des Zugangs – kein Bereich versucht es noch einmal.
     */
    private fun relogin() {
        relogged = true
        logout()
        try {
            login(user, password)
        } catch (e: UntisException) {
            e.account = true
            throw e
        }
    }

    /** Aufruf der REST-Schnittstelle. path relativ zu /WebUntis/, z. B. "api/rest/view/v1/exams". */
    fun rest(method: String, path: String, params: List<Pair<String, Any?>>? = null, body: Any? = null,
             tenant: Boolean = true): Any? {
        ensureToken()
        if (tenant) ensureApp()
        var url = "$base/WebUntis/$path"
        if (!params.isNullOrEmpty()) url += "?" + Untis.urlencode(params)
        val headers = LinkedHashMap<String, String>()
        headers["Authorization"] = "Bearer $token"
        headers["Accept"] = "application/json, text/plain, */*"
        headers += cookie()
        if (tenant && tenantId != null) headers["Tenant-Id"] = tenantId!!
        var data: ByteArray? = null
        if (body != null) {
            headers["Content-Type"] = "application/json"
            data = body.toString().toByteArray(Charsets.UTF_8)
        }
        val (status, text) = Untis.http(method, url, headers, data)
        if (status == 401 && !relogged) {
            relogin()
            return rest(method, path, params, body, tenant)
        }
        if (status >= 300) {
            record(path, status, Diagnose.head(text))
            throw Untis.httpError(status, text, path.substringAfterLast('/'))
        }
        val result = Untis.json(text, path)
        recordText(path, status, text, result)
        return result
    }

    /** Ältere Endpunkte unter /WebUntis/api/… (Sitzungs-Cookie). Liefert das Feld "data". */
    fun legacy(path: String, params: List<Pair<String, Any?>>): JSONObject {
        val url = "$base/WebUntis/$path?" + Untis.urlencode(params)
        val (status, text) = Untis.http("GET", url, mapOf("Accept" to "application/json") + cookie())
        if (status >= 300) {
            record(path, status, Diagnose.head(text))
            throw Untis.httpError(status, text, path.substringAfterLast('/'))
        }
        val root = Untis.json(text, path)
        recordText(path, status, text, root)
        val data = (root as? JSONObject)?.obj("data") ?: throw UntisException(0, "Unerwartete Antwort ($path).", "Unerwartete Antwort.")
        val err = data.opt("error")
        if (truthy(err)) {
            val key = (err as? JSONObject)?.obj("data")?.s("messageKey").orEmpty()
            throw UntisException(-1, "WebUntis meldet: " + key.ifEmpty { asStr(err) },
                "WebUntis meldet einen Fehler" + Diagnose.enumOr(key).let { if (it.isNotEmpty()) " ($it)" else "" })
        }
        return data
    }

    // ---------------------------------------------------------------- Kinder

    /**
     * Schülerkonto: das Kind selbst. Eltern-Konto: alle verknüpften Kinder. Kein Weg ist Pflicht: fehlt einer (403,
     * 404, unerwartete Antwort), gilt der nächste. Kein Netz, 5xx und ein Fehler der Anmeldung dagegen sind ein Fehler
     * des Zugangs – sonst wäre die Kinderliste leer und der Zwischenspeicher überschrieben (RFB-2).
     */
    fun children(): List<Child> {
        val kids = ArrayList<Child>()
        try {
            val menu = rest("GET", "api/rest/view/v1/timetable/menu") as? JSONObject ?: JSONObject()
            for (dep in menu.arr("dependents").objects()) {
                val r = dep.obj("resource") ?: JSONObject()
                if (dep.s("type").uppercase() == "STUDENT" && truthy(r.opt("id")))
                    kids += Child(r.i("id"), Parse.nameOf(r, "displayName", "longName", "shortName").ifEmpty { "Kind ${asInt(r.opt("id"))}" })
            }
            val mine = menu.obj("myTimetable") ?: JSONObject()
            val r = mine.obj("resource")
            if (kids.isEmpty() && mine.s("type").uppercase() == "STUDENT" && r != null && truthy(r.opt("id")))
                kids += Child(r.i("id"), Parse.nameOf(r, "displayName", "longName", "shortName").ifEmpty { "Kind ${asInt(r.opt("id"))}" })
        } catch (e: UntisException) {
            if (e.code == 401) e.account = true
            if (e.connection || e.account) throw e
        } catch (_: Exception) {   // unerwartete Antwort: der nächste Weg
            kids.clear()
        }
        if (kids.isEmpty()) {
            try {
                ensureApp()
                for (st in app?.obj("user")?.arr("students").objects()) {
                    val sid = listOf("id", "personId", "studentId").map { st.opt(it) }.firstOrNull { truthy(it) }
                    if (sid != null) {
                        val id = asInt(sid)
                        kids += Child(id, Parse.nameOf(st, "displayName", "name", "longName").ifEmpty { "Kind $id" })
                    }
                }
            } catch (e: UntisException) {
                if (e.code == 401) e.account = true
                if (e.connection || e.account) throw e
            } catch (_: Exception) {
                kids.clear()
            }
        }
        if (kids.isEmpty() && personType == 5) {
            var name = ""
            try {
                ensureApp()
                name = Parse.nameOf(app?.obj("user")?.opt("person"), "displayName")
            } catch (e: UntisException) {
                if (e.code == 401) e.account = true
                if (e.connection || e.account) throw e
            } catch (_: Exception) {
                name = ""
            }
            kids += Child(personId, name.ifEmpty { user })
        }
        return kids
    }

    // ---------------------------------------------------------------- Stundenplan

    fun timegrid(): List<TimeUnit> {
        val out = ArrayList<TimeUnit>()
        for (d in (rpc("getTimegridUnits") as? JSONArray).objects())
            for (u in d.arr("timeUnits").objects())
                out += TimeUnit(d.i("day"), u.s("name"), u.i("startTime"), u.i("endTime"))
        return out
    }

    fun findClassId(name: String): Int {
        for (k in (rpc("getKlassen") as? JSONArray).objects())
            if (k.s("name").trim().lowercase() == name.trim().lowercase()) return k.i("id")
        throw UntisException(0, "Klasse \"$name\" nicht gefunden.", "Klasse nicht gefunden.")
    }

    fun timetable(elId: Int, elType: Int, start: LocalDate, end: LocalDate): List<Lesson> {
        val fields = JSONArray(listOf("id", "name", "longname"))
        val opts = JSONObject()
            .put("element", JSONObject().put("id", elId).put("type", elType))
            .put("startDate", Rules.toUntis(start)).put("endDate", Rules.toUntis(end))
            .put("showInfo", true).put("showSubstText", true).put("showLsText", true)
            .put("showBooking", true).put("showStudentgroup", true)
            .put("klasseFields", fields).put("roomFields", fields)
            .put("subjectFields", fields).put("teacherFields", fields)
        val res = rpc("getTimetable", JSONObject().put("options", opts))
        if (truthy(res) && res !is JSONArray) throw Untis.unexpected()
        return (res as? JSONArray).values().mapNotNull { Parse.lesson(it) }
    }

    /** Heute + 13 Tage; reicht der Zeitraum über das Schuljahr hinaus, wird er verkleinert. */
    fun upcoming(elId: Int, elType: Int, today: LocalDate): List<Lesson> {
        for (span in longArrayOf(Rules.TIMETABLE_DAYS, 6, 2, 0)) {
            try {
                return timetable(elId, elType, today, today.plusDays(span))
            } catch (e: UntisException) {
                if (e.code != -7004 && e.code != -8507) throw e
            }
        }
        return emptyList()   // heute außerhalb des Schuljahres (Ferien)
    }

    // ---------------------------------------------------------------- Hausübungen

    fun homework(child: Child, today: LocalDate): List<Homework> {
        val start = today.plusDays(Rules.HOMEWORK_FROM)
        val end = today.plusDays(Rules.HOMEWORK_TO)
        try {
            val body = JSONObject()
                .put("classId", if (child.classId != 0) child.classId else JSONObject.NULL)
                .put("teacherId", JSONObject.NULL).put("subjectId", JSONObject.NULL)
                .put("dateRange", JSONObject().put("start", start.toString()).put("end", end.toString()))
                .put("dateRangeType", "WEEK")
            val res = rest("POST", "api/rest/view/v1/classreg/homework/list", body = body)
            if (truthy(res) && res !is JSONObject) throw Untis.unexpected()
            return (res as? JSONObject)?.arr("homeworkList").values().mapNotNull { Parse.homework(it) }
        } catch (e: UntisException) {
            if (e.code !in intArrayOf(400, 403, 404, 405)) throw e
        }
        val data = legacy("api/homeworks/lessons", listOf("startDate" to Rules.toUntis(start), "endDate" to Rules.toUntis(end)))
        val subjects = HashMap<Long, String>()
        for (l in data.arr("lessons").objects()) subjects[l.l("id")] = Parse.nameOf(l, "subject", "name")
        val out = ArrayList<Homework>()
        for (x in data.arr("homeworks").values()) {
            val h = Parse.homework(x) ?: continue
            out += if (h.subject.isNotEmpty()) h else h.copy(subject = subjects[(x as JSONObject).l("lessonId")] ?: "")
        }
        return out
    }

    // ---------------------------------------------------------------- Tests

    fun exams(child: Child, today: LocalDate): List<Exam> {
        val start = today
        val end = today.plusDays(Rules.EXAMS_TO)
        try {
            val res = rest("GET", "api/rest/view/v1/exams",
                listOf("start" to start.toString(), "end" to end.toString(), "withDeleted" to "false"))
            if (truthy(res) && res !is JSONObject) throw Untis.unexpected()
            val out = ArrayList<Exam>()
            for (x in (res as? JSONObject)?.arr("exams").objects()) {
                if (truthy(x.opt("deleted"))) continue
                val ids = x.arr("students").objects().map { it.l("id") }
                val classes = x.arr("classes").objects().map { it.l("id") }
                if (ids.isNotEmpty() && child.id.toLong() !in ids) continue
                if (ids.isEmpty() && classes.isNotEmpty() && child.classId != 0 && child.classId.toLong() !in classes) continue
                out += Parse.examRest(x)
            }
            return out
        } catch (e: UntisException) {
            if (e.code !in intArrayOf(400, 403, 404, 405)) throw e
        }
        val data = legacy("api/exams", listOf("startDate" to Rules.toUntis(start), "endDate" to Rules.toUntis(end),
            "klasseId" to (if (child.classId != 0) child.classId else -1), "withGrades" to "false"))
        val out = ArrayList<Exam>()
        for (x in data.arr("exams").objects()) {
            val ids = x.arr("assignedStudents").objects().map { it.l("id") }
            if (ids.isNotEmpty() && child.id.toLong() !in ids) continue
            out += Parse.examLegacy(x)
        }
        return out
    }

    // ---------------------------------------------------------------- Abwesenheiten, Klassenbucheinträge

    /** Abwesenheiten und Verspätungen (eigener Bereich "absences"). */
    fun absences(child: Child, today: LocalDate): List<ClassregItem> {
        val start = today.plusDays(Rules.CLASSREG_FROM)
        val data = legacy("api/classreg/absences/students", listOf("startDate" to Rules.toUntis(start),
            "endDate" to Rules.toUntis(today), "studentId" to child.id, "excuseStatusId" to -1))
        return data.arr("absences").values().mapNotNull { Parse.absence(it) }
    }

    /** Klassenbucheinträge (Bereich "classreg"). */
    fun classreg(child: Child, today: LocalDate): List<ClassregItem> {
        val start = today.plusDays(Rules.CLASSREG_FROM)
        val out = ArrayList<ClassregItem>()
        val params = JSONObject().put("startDate", Rules.toUntis(start)).put("endDate", Rules.toUntis(today))
            .put("element", JSONObject().put("id", child.id).put("type", 5))
        val res = try {
            try {
                rpc("getClassregEvents", params)
            } catch (e: UntisException) {
                if (e.code != -32602 && e.code != -32600) throw e
                rpc("getClassregEvents", JSONObject().put("startDate", Rules.toUntis(start)).put("endDate", Rules.toUntis(today)))
            }
        } catch (e: UntisException) {
            if (e.code == -32601) throw UntisException(e.code, Rules.CLASSREG_NOT_OFFERED)
            throw e
        }
        if (truthy(res) && res !is JSONArray) throw Untis.unexpected()
        for (x in (res as? JSONArray).objects()) {
            if (truthy(x.opt("studentid")) && x.i("studentid") != child.id) continue
            out += ClassregItem("entry", Parse.date(x.opt("date")), title = x.s("reason"), text = x.s("text"), subject = x.s("subject"))
        }
        return out
    }

    // ---------------------------------------------------------------- Mitteilungen

    /** Mitteilungen und Nachrichten des Tages; [error]: der Fehler der Mitteilungen (RFB-4). */
    class MessagesResult(val messages: List<Message>, val error: UntisException?)

    /**
     * Nachrichten des Tages und Mitteilungen. Scheitern die Mitteilungen, kommen die Nachrichten des Tages trotzdem
     * (RFB-4); bei einem Verbindungsfehler bleiben die letzten Mitteilungen ([previous], RFE-1). Die Nachrichten des
     * Tages gelten nur für heute und bleiben nie stehen; fehlen sie, ist das kein Fehler – nicht jede Schule bietet
     * sie an.
     */
    fun messages(today: LocalDate, previous: List<Message>? = null): MessagesResult {
        val out = ArrayList<Message>()
        out += Untis.guarded {
            val data = legacy("api/public/news/newsWidgetData", listOf("date" to Rules.toUntis(today)))
            data.arr("messagesOfDay").objects().map { x ->
                Message(x.l("id"), "news", Rules.toUntis(today), 0, Parse.stripHtml(x.s("subject")), "", Parse.stripHtml(x.s("text")))
            }
        }.first.orEmpty()
        val (found, error) = Untis.guarded {
            val res = rest("GET", "api/rest/view/v1/messages")
            if (truthy(res) && res !is JSONObject) throw Untis.unexpected()
            ((res as? JSONObject) ?: JSONObject()).arr("incomingMessages").objects().map { x ->
                Message(x.l("id"), "message", Parse.date(x.opt("sentDateTime")), Parse.time(x.opt("sentDateTime")),
                    x.s("subject"), Parse.nameOf(x.opt("sender"), "displayName"), Parse.stripHtml(x.s("contentPreview")),
                    !truthy(x.opt("isMessageRead")))
            }
        }
        out += found ?: (if (error?.connection == true) previous.orEmpty() else emptyList())
        return MessagesResult(out, error)
    }
}
