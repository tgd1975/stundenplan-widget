package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder
import java.util.Base64

/**
 * Eine Anmeldung (JSON-RPC) plus Bearer-Token für die REST-Schnittstelle.
 * WebUntis lässt pro Konto nur eine Sitzung zu – deshalb wird die JSON-RPC-Sitzung (JSESSIONID)
 * auch für REST verwendet, statt sich ein zweites Mal anzumelden.
 */
class Session(server: String, school: String) {
    companion object {
        /** Die Version steht in den Adressen der Skripte der Startseite (…/WebUntis/static/2027.5.4/…). */
        internal val VERSION_RE = Regex("static/([0-9]{4}\\.[0-9]{1,4}\\.[0-9]{1,4})\\b")
    }

    val base: String = Http.normalizeServer(server)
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
    internal var app: JSONObject? = null
        private set
    private var appLoaded = false
    internal var user = ""
        private set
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
        if (base.isEmpty()) throw UntisException(0, Texte.fehlerKeinServer)
        if (!Http.urlAllowed(base)) throw UntisException(0, Http.HTTPS_ONLY)
        if (this.school.isEmpty()) throw UntisException(0, Texte.fehlerKeinSchulname)
    }

    private fun cookie(): Map<String, String> {
        val sid = sessionId ?: return emptyMap()
        val b64 = "_" + Base64.getEncoder().encodeToString(school.toByteArray(Charsets.UTF_8))
        return mapOf("Cookie" to "JSESSIONID=$sid; schoolname=" + URLEncoder.encode(b64, "UTF-8"))
    }

    // ---------------------------------------------------------------- JSON-RPC

    fun rpc(method: String, params: Any? = null): Any? {
        val url = "$base/WebUntis/jsonrpc.do?school=" + Http.quote(school)
        val body = JSONObject().put("id", Http.CLIENT_ID).put("method", method)
            .put("params", params ?: JSONObject()).put("jsonrpc", "2.0")
        val (status, text) = Http.http("POST", url,
            mapOf("Content-Type" to "application/json; charset=UTF-8", "Accept" to "application/json") + cookie(),
            body.toString().toByteArray(Charsets.UTF_8))
        if (status in 300..399) throw Http.httpError(status, text, method)
        val parsed = try {
            Http.json(text, method)
        } catch (e: UntisException) {
            if (status >= 500) throw Http.httpError(status, text, method)   // Seite des Servers statt JSON
            throw e
        }
        val root = parsed as? JSONObject ?: throw UntisException(0, Texte.fehlerUnerwartet(method), Texte.fehlerUnerwartetKurz, unexpected = true)
        if (status >= 500 && !root.has("result") && !root.has("error")) throw Http.httpError(status, text, method)
        recordText("rpc:$method", status, text, if (root.has("result")) root.opt("result") else root.opt("error"), pick = true)
        val err = root.opt("error")
        if (truthy(err)) {
            val e = err as? JSONObject
            val code = e?.i("code") ?: 0
            throw UntisException(code, Http.rpcText(code) ?: Http.webuntisFehler(code, e?.s("message") ?: asStr(err)),
                Http.RPC_ERRORS[code] ?: Texte.fehlerWebuntisKurz)
        }
        return root.opt("result").takeUnless { it == JSONObject.NULL }
    }

    /**
     * WebUntis-Version der Schule aus der Startseite (ein GET ohne Cookie); "" = unbekannt. Scheitert der Abruf oder
     * steht keine Version darin, ist das kein Fehler. Nur Ziffern und Punkte werden übernommen (SI-7).
     */
    fun serverVersion(): String {
        val (status, text) = try {
            Http.http("GET", "$base/WebUntis/?school=" + Http.quote(school), mapOf("Accept" to "text/html"))
        } catch (_: UntisException) {
            return ""
        }
        return if (status == 200) VERSION_RE.find(text)?.groupValues?.get(1).orEmpty() else ""
    }

    fun login(user: String, password: String) {
        if (user.isBlank()) throw UntisException(0, Texte.fehlerKeinBenutzer)
        // SI-2: nie mit leerem Passwort anmelden – das zählt beim Server als Fehlversuch.
        if (password.isEmpty())
            throw UntisException(0, Texte.schluesselKeinPasswort, Texte.schluesselKeinPasswortKurz)
        this.user = user
        this.password = password
        val res = rpc("authenticate", JSONObject().put("user", user).put("password", password).put("client", Http.CLIENT_ID))
            as? JSONObject
        if (res == null || !truthy(res.opt("sessionId")))
            throw UntisException(0, Texte.fehlerAnmeldung)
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
        val (status, text) = Http.http("GET", "$base/WebUntis/api/token/new", mapOf("Accept" to "*/*") + cookie())
        val tok = text.trim()
        if (status != 200 || tok.isEmpty() || tok.startsWith("<"))
            throw UntisException(status, Texte.fehlerRestToken)
        token = tok
    }

    internal fun ensureApp() {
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
        if (!params.isNullOrEmpty()) url += "?" + Http.urlencode(params)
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
        val (status, text) = Http.http(method, url, headers, data)
        if (status == 401 && !relogged) {
            relogin()
            return rest(method, path, params, body, tenant)
        }
        if (status >= 300) {
            record(path, status, Diagnose.head(text))
            throw Http.httpError(status, text, path.substringAfterLast('/'))
        }
        val result = Http.json(text, path)
        recordText(path, status, text, result)
        return result
    }

    /** Ältere Endpunkte unter /WebUntis/api/… (Sitzungs-Cookie). Liefert das Feld "data". */
    fun legacy(path: String, params: List<Pair<String, Any?>>): JSONObject {
        val url = "$base/WebUntis/$path?" + Http.urlencode(params)
        val (status, text) = Http.http("GET", url, mapOf("Accept" to "application/json") + cookie())
        if (status >= 300) {
            record(path, status, Diagnose.head(text))
            throw Http.httpError(status, text, path.substringAfterLast('/'))
        }
        val root = Http.json(text, path)
        recordText(path, status, text, root)
        val data = (root as? JSONObject)?.obj("data") ?: throw UntisException(0, Texte.fehlerUnerwartet(path), Texte.fehlerUnerwartetKurz, unexpected = true)
        val err = data.opt("error")
        if (truthy(err)) {
            val key = (err as? JSONObject)?.obj("data")?.s("messageKey").orEmpty()
            val kurz = Diagnose.enumOr(key)
            throw UntisException(-1, Texte.fehlerWebuntisMeldet(key.ifEmpty { asStr(err) }),
                if (kurz.isNotEmpty()) Texte.fehlerWebuntisMeldetSchluesselKurz(kurz) else Texte.fehlerWebuntisMeldetKurz)
        }
        return data
    }
}
