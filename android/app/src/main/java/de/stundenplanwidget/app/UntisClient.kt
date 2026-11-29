package de.stundenplanwidget.app

import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URI
import java.net.URL
import java.net.URLDecoder
import java.net.URLEncoder
import java.time.LocalDate
import java.util.Base64

class UntisException(val code: Int, message: String) : Exception(message)

/** Client für die JSON-RPC-Schnittstelle von WebUntis. */
class UntisClient(server: String, school: String) {
    val baseUrl: String = normalizeServer(server)
    val school: String = school.trim()
    private var sessionId: String? = null
    var personId = 0
        private set
    var personType = 0
        private set

    init {
        if (baseUrl.isEmpty()) throw UntisException(0, "Kein Server eingetragen.")
        if (this.school.isEmpty()) throw UntisException(0, "Kein Schulname eingetragen.")
    }

    fun webUrl() = "$baseUrl/WebUntis/?school=" + enc(school)

    private fun cookie(): String? {
        val sid = sessionId ?: return null
        val b64 = "_" + Base64.getEncoder().encodeToString(school.toByteArray(Charsets.UTF_8))
        return "JSESSIONID=$sid; schoolname=" + enc(b64)
    }

    private fun rpc(method: String, params: Any?): Any? {
        val body = JSONObject()
            .put("id", CLIENT_ID)
            .put("method", method)
            .put("params", params ?: JSONObject())
            .put("jsonrpc", "2.0")
        val url = "$baseUrl/WebUntis/jsonrpc.do?school=" + enc(school)
        return parseRpc(post(url, body.toString(), cookie()))
    }

    fun login(user: String, password: String) {
        if (user.isBlank()) throw UntisException(0, "Kein Benutzername eingetragen.")
        val res = rpc("authenticate", JSONObject().put("user", user).put("password", password).put("client", CLIENT_ID))
            as? JSONObject
        val sid = res?.optString("sessionId").orEmpty()
        if (sid.isEmpty()) throw UntisException(0, "Anmeldung fehlgeschlagen (keine Sitzung erhalten).")
        sessionId = sid
        personId = res!!.optInt("personId")
        personType = res.optInt("personType")
    }

    fun logout() {
        if (sessionId == null) return
        try { rpc("logout", null) } catch (_: Exception) { }
        sessionId = null
    }

    fun timegrid(): List<TimeUnit> {
        val days = rpc("getTimegridUnits", null) as? JSONArray ?: return emptyList()
        val out = ArrayList<TimeUnit>()
        for (i in 0 until days.length()) {
            val d = days.optJSONObject(i) ?: continue
            val units = d.optJSONArray("timeUnits") ?: continue
            for (j in 0 until units.length()) {
                val u = units.optJSONObject(j) ?: continue
                out += TimeUnit(d.optInt("day"), u.optString("name"), u.optInt("startTime"), u.optInt("endTime"))
            }
        }
        return out
    }

    fun findClassId(name: String): Int {
        val arr = rpc("getKlassen", null) as? JSONArray
        if (arr != null) for (i in 0 until arr.length()) {
            val k = arr.optJSONObject(i) ?: continue
            if (k.optString("name").trim().equals(name.trim(), ignoreCase = true)) return k.optInt("id")
        }
        throw UntisException(0, "Klasse \"$name\" nicht gefunden.")
    }

    fun timetable(elementId: Int, elementType: Int, from: LocalDate, to: LocalDate): List<Lesson> {
        val fields = JSONArray(listOf("id", "name", "longname"))
        val options = JSONObject()
            .put("element", JSONObject().put("id", elementId).put("type", elementType))
            .put("startDate", Timetable.toUntisDate(from))
            .put("endDate", Timetable.toUntisDate(to))
            .put("showInfo", true).put("showSubstText", true).put("showLsText", true)
            .put("showBooking", true).put("showStudentgroup", true)
            .put("klasseFields", fields).put("roomFields", fields)
            .put("subjectFields", fields).put("teacherFields", fields)
        val arr = rpc("getTimetable", JSONObject().put("options", options)) as? JSONArray ?: return emptyList()
        return (0 until arr.length()).mapNotNull { parseLesson(arr.optJSONObject(it)) }
    }

    /** Heute + 13 Tage; reicht der Zeitraum über das Schuljahr hinaus, wird er verkleinert. */
    fun upcoming(elementId: Int, elementType: Int, today: LocalDate): List<Lesson> {
        for (span in longArrayOf(13, 6, 2, 0)) {
            try {
                return timetable(elementId, elementType, today, today.plusDays(span))
            } catch (e: UntisException) {
                if (e.code != -7004 && e.code != -8507) throw e
            }
        }
        return emptyList()   // heute außerhalb des Schuljahres (Ferien)
    }

    companion object {
        const val CLIENT_ID = "StundenplanWidget"
        const val USER_AGENT = "Mozilla/5.0 (Linux; Android) StundenplanWidget/1.0"
        /** Für Tests überschreibbar. */
        var searchUrls = listOf(
            "https://schoolsearch.webuntis.com/schoolquery2",
            "https://mobile.webuntis.com/ms/schoolquery2",
        )

        private fun enc(s: String) = URLEncoder.encode(s, "UTF-8").replace("+", "%20")

        /** Akzeptiert "nessa.webuntis.com" oder eine komplette WebUntis-URL. */
        fun normalizeServer(server: String): String {
            var s = server.trim()
            if (s.isEmpty()) return ""
            if (!s.contains("://")) s = "https://" + s.trimStart('/')
            return try {
                val u = URI(s)
                if (u.host.isNullOrEmpty()) "" else u.scheme + "://" + u.rawAuthority
            } catch (_: Exception) { "" }
        }

        /** Liest den Parameter "school" aus einer WebUntis-URL. */
        fun schoolFromUrl(url: String): String {
            val q = url.substringAfter('?', "").substringBefore('#')
            for (part in q.split('&')) {
                val k = part.substringBefore('=')
                if (k.equals("school", ignoreCase = true) && part.contains('='))
                    return URLDecoder.decode(part.substringAfter('='), "UTF-8").trim()
            }
            return ""
        }

        fun errorText(code: Int, msg: String): String = when (code) {
            -8500 -> "Schule nicht gefunden – Schulname prüfen."
            -8504 -> "Benutzername oder Passwort falsch."
            -8520 -> "Nicht angemeldet (Sitzung abgelaufen)."
            -8509 -> "Keine Berechtigung für diesen Stundenplan. Ggf. in den Einstellungen eine Klasse eintragen."
            -7004, -8507 -> "Datum liegt außerhalb des Schuljahres."
            -6003 -> "Zu viele Treffer – bitte genauer suchen."
            else -> "WebUntis-Fehler $code" + if (msg.isNotEmpty()) ": $msg" else ""
        }

        private fun post(url: String, body: String, cookie: String?): String {
            val host = try { URL(url).host } catch (_: Exception) { url }
            val c = try { URL(url).openConnection() as HttpURLConnection } catch (e: Exception) {
                throw UntisException(0, "Ungültige Server-Adresse.")
            }
            try {
                c.requestMethod = "POST"
                c.instanceFollowRedirects = false
                c.connectTimeout = 15000
                c.readTimeout = 20000
                c.doOutput = true
                c.setRequestProperty("Content-Type", "application/json; charset=UTF-8")
                c.setRequestProperty("Accept", "application/json")
                c.setRequestProperty("User-Agent", USER_AGENT)
                c.setRequestProperty("Cache-Control", "no-cache")
                c.setRequestProperty("Pragma", "no-cache")
                c.setRequestProperty("X-Requested-With", "XMLHttpRequest")
                if (cookie != null) c.setRequestProperty("Cookie", cookie)
                val status = try {
                    c.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                    c.responseCode
                } catch (e: IOException) {
                    throw UntisException(0, "Keine Verbindung zu $host (${e.javaClass.simpleName}: ${e.message})")
                }
                if (status in 300..399) throw UntisException(0, "Server leitet um (HTTP $status) – Server und Schulname prüfen.")
                val stream = if (status >= 400) c.errorStream else c.inputStream
                val text = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
                if (status >= 400 && !text.trimStart().startsWith("{")) throw UntisException(0, "HTTP-Fehler $status von $host")
                return text
            } finally {
                c.disconnect()
            }
        }

        private fun parseRpc(text: String): Any? {
            val root = try { JSONObject(text) } catch (_: Exception) {
                throw UntisException(0, "Unerwartete Antwort vom Server (kein JSON) – Server-Adresse prüfen.")
            }
            root.optJSONObject("error")?.let {
                val code = it.optInt("code")
                throw UntisException(code, errorText(code, it.optString("message")))
            }
            return root.opt("result")
        }

        private class Names(val short: String, val long: String, val org: String, val changed: Boolean)

        private fun names(arr: JSONArray?): Names {
            val s = ArrayList<String>(); val l = ArrayList<String>(); val org = ArrayList<String>()
            var changed = false
            if (arr != null) for (i in 0 until arr.length()) {
                val d = arr.optJSONObject(i) ?: continue
                val n = d.optString("name"); val ln = d.optString("longname")
                if (n.isNotEmpty()) s += n
                if (ln.isNotEmpty() || n.isNotEmpty()) l += ln.ifEmpty { n }
                if (d.has("orgid") || d.optString("orgname").isNotEmpty()) {
                    changed = true
                    if (d.optString("orgname").isNotEmpty()) org += d.optString("orgname")
                }
            }
            return Names(s.joinToString(", "), l.joinToString(", "), org.joinToString(", "), changed)
        }

        fun parseLesson(d: JSONObject?): Lesson? {
            if (d == null || d.optInt("date") == 0) return null
            val su = names(d.optJSONArray("su"))
            val te = names(d.optJSONArray("te"))
            val ro = names(d.optJSONArray("ro"))
            var subject = su.short
            var subjectLong = su.long
            if (subject.isEmpty()) {
                // Veranstaltung ohne Fach – Text als Titel verwenden
                subject = d.optString("lstext").ifEmpty { d.optString("activityType") }
                subjectLong = subject
            }
            val infos = LinkedHashSet<String>()
            for (k in arrayOf("substText", "lstext", "info")) {
                val v = d.optString(k).trim()
                if (v.isNotEmpty() && v != subject) infos += v
            }
            return Lesson(
                date = d.optInt("date"), start = d.optInt("startTime"), end = d.optInt("endTime"),
                subject = subject, subjectLong = subjectLong,
                teacher = te.short, teacherLong = te.long, teacherOrg = te.org, teacherChanged = te.changed,
                room = ro.short, roomLong = ro.long, roomOrg = ro.org, roomChanged = ro.changed,
                code = d.optString("code"), lsType = d.optString("lstype"), info = infos.joinToString(" · "),
            )
        }

        fun searchSchools(query: String): List<SchoolInfo> {
            val q = query.trim()
            if (q.length < 3) throw UntisException(-6003, "Bitte mindestens 3 Zeichen eingeben.")
            val body = JSONObject()
                .put("id", "wu_schulsuche-" + System.currentTimeMillis())
                .put("method", "searchSchool")
                .put("params", JSONArray().put(JSONObject().put("search", q.lowercase())))
                .put("jsonrpc", "2.0")
                .toString()
            var last: UntisException? = null
            for (url in searchUrls) {
                try {
                    val res = parseRpc(post(url, body, null)) as? JSONObject
                    val arr = res?.optJSONArray("schools") ?: return emptyList()
                    return (0 until arr.length()).mapNotNull { i ->
                        val s = arr.optJSONObject(i) ?: return@mapNotNull null
                        SchoolInfo(s.optString("displayName"), s.optString("loginName"), s.optString("server"),
                            s.optString("serverUrl"), s.optString("address"))
                    }
                } catch (e: UntisException) {
                    if (e.code != 0) throw e   // echte Antwort, z. B. zu viele Treffer
                    last = e
                }
            }
            throw last ?: UntisException(0, "Schulsuche nicht erreichbar.")
        }
    }
}
