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
import javax.net.ssl.HttpsURLConnection

/*
 * Transport zu WebUntis: Adressen, HTTPS-Prüfung (SI-5), eine Anfrage, JSON lesen, Fehler aus dem Status.
 * Port von linux/untis.py (Teil Transport). Weiß nichts von Anmeldung oder Endpunkten – das steht in
 * Session.kt und Fetch.kt.
 */
object Http {
    const val CLIENT_ID = "StundenplanWidget"
    private const val USER_AGENT = "Mozilla/5.0 (Linux; Android) StundenplanWidget/2.0"
    val SEARCH_URLS = listOf("https://schoolsearch.webuntis.com/schoolquery2", "https://mobile.webuntis.com/ms/schoolquery2")

    val RPC_ERRORS = mapOf(
        -8500 to Texte.rpc8500,
        -8504 to Texte.rpc8504,
        -8520 to Texte.rpc8520,
        -8509 to Texte.rpc8509,
        -7004 to Texte.rpc7004,
        -8507 to Texte.rpc8507,
        -6003 to Texte.rpc6003,
    )

    /** Text zu einem RPC-Code für die Anzeige; „Keine Berechtigung“ mit Hinweis auf die Klasse (nicht in der Schulsuche, dort ohne). */
    fun rpcText(code: Int): String? =
        if (code == -8509) Texte.rpc8509 + " " + Texte.hinweisKlasseEintragen else RPC_ERRORS[code]

    /** Anzeigetext eines unbekannten WebUntis-Fehlers; ohne Meldung des Servers ohne Doppelpunkt. */
    fun webuntisFehler(code: Int, meldung: String): String =
        if (meldung.isEmpty()) Texte.fehlerWebuntisCodeOhneMeldung(code.toString()) else Texte.fehlerWebuntisCode(code.toString(), meldung)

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
    const val HTTPS_ONLY = Texte.fehlerNurHttps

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
    fun http(method: String, url: String, headers: Map<String, String>, body: ByteArray? = null): Pair<Int, String> {
        if (!urlAllowed(url)) throw UntisException(0, HTTPS_ONLY)
        val host = try { URL(url).host } catch (_: Exception) { url }
        val c = try { URL(url).openConnection() as HttpURLConnection } catch (_: Exception) {
            throw UntisException(0, Texte.fehlerServerAdresseUngueltig)
        }
        try {
            (c as? HttpsURLConnection)?.sslSocketFactory = Tls12SocketFactory.instance   // SI-5
            c.requestMethod = method
            c.instanceFollowRedirects = false
            c.useCaches = false
            c.connectTimeout = 15000
            c.readTimeout = 20000
            c.setRequestProperty("User-Agent", USER_AGENT)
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
            throw UntisException(0, Texte.fehlerKeineVerbindung(host, "${e.javaClass.simpleName}: ${e.message}"),
                Texte.fehlerKeineVerbindungKurz(e.javaClass.simpleName), connection = true)
        } finally {
            c.disconnect()
        }
    }

    /** Fester Text für jede Antwort, aus der sich nichts lesen lässt (RFB-3). */
    const val UNEXPECTED = Texte.fehlerUnerwartetKurz

    fun unexpected() = UntisException(0, UNEXPECTED, unexpected = true)

    /**
     * Eine unerwartete Antwort nennt die WebUntis-Version, mit der sie nicht geprüft ist (Anzeige). Der feste Text der
     * Diagnose bleibt wie er ist (SI-7: nichts vom Server); ohne bekannte Version und bei jedem anderen Fehler
     * bleibt alles beim Alten.
     */
    fun withVersion(e: UntisException, version: String): UntisException =
        if (!e.unexpected || version.isEmpty()) e
        else UntisException(e.code, Texte.fehlerUnerwartetVersion(version), e.fixed, e.connection, e.account, unexpected = true)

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
        throw UntisException(0, Texte.fehlerKeinJson(what) + " " + Texte.hinweisServerPruefen, Texte.fehlerKeinJsonKurz, unexpected = true)
    }

    internal fun httpError(status: Int, text: String, what: String): UntisException {
        val code = try { (json(text, what) as? JSONObject)?.s("errorCode").orEmpty() } catch (_: UntisException) { "" }
        return when {
            status == 403 -> UntisException(403, Texte.fehlerHttp403)
            status == 404 -> UntisException(404, Texte.fehlerHttp404)
            status in 300..399 -> UntisException(status, Texte.fehlerHttpUmleitung(status))
            else -> {
                val kurz = Diagnose.enumOr(code)
                UntisException(status,
                    if (code.isNotEmpty()) Texte.fehlerHttpMitCode(status, what, code) else Texte.fehlerHttp(status, what),
                    if (kurz.isNotEmpty()) Texte.fehlerHttpMitCodeKurz(status, kurz) else Texte.fehlerHttpKurz(status),
                    connection = status >= 500)
            }
        }
    }
}
