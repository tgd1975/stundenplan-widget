package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import java.net.URL
import java.time.LocalDateTime

/**
 * Diagnose (core/Diagnose.kt) gegen linux/untis.py: dieselben Regeln, dasselbe Format.
 * Die Mock-Tests laufen nur mit -Duntis.mock=http://127.0.0.1:<Port> (tools/mock_untis.py).
 */
class DiagnoseTest {
    private val mock: String = System.getProperty("untis.mock").orEmpty()
    private val school = "gym-musterstadt"

    private fun resource(name: String) = JSONObject(javaClass.getResource("/$name")!!.readText())

    private fun get(path: String) = URL(mock + path).readText()

    // ---------------------------------------------------------------- anonymize (ohne Mock-Server)

    /**
     * diagnose_out.json hat linux/untis.py anonymize(diagnose_in.json) geliefert (python3: Datei lesen,
     * `untis.anonymize(...)`, schreiben) – die Kotlin-Fassung muss dasselbe ergeben.
     */
    @Test fun anonymizeLikeLinux() {
        val actual = Diagnose.anonymize(resource("diagnose_in.json")) as JSONObject
        val expected = resource("diagnose_out.json")
        assertEquals(canon(expected), canon(actual))
    }

    /** Vergleichbare Form: Schlüssel sortiert, Zahlen als Text (JSONObject hat hier kein similar()). */
    private fun canon(v: Any?): String = when (v) {
        is JSONObject -> v.keys().asSequence().sorted().joinToString(",", "{", "}") { "\"$it\":" + canon(v.opt(it)) }
        is JSONArray -> (0 until v.length()).joinToString(",", "[", "]") { canon(v.opt(it)) }
        is String -> "\"" + v.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n") + "\""
        null, JSONObject.NULL -> "null"
        is Number -> v.toDouble().toString()
        else -> v.toString()
    }

    @Test fun textsBecomePlaceholders() {
        assertEquals("<Text, 10 Zeichen>", Diagnose.anonymize("Max Muster", "displayName"))
        assertEquals("<Text, 5 Zeichen>", Diagnose.anonymize("Hi 😀!"))   // Zeichen, nicht UTF-16-Einheiten
        assertEquals("STUDENT", Diagnose.anonymize("STUDENT", "type"))
        assertEquals("<Text, 7 Zeichen>", Diagnose.anonymize("STUDENT", "name"))
        assertEquals("2026-12-07", Diagnose.anonymize("2026-12-07", "x"))
        assertEquals("08:45", Diagnose.anonymize("08:45", "x"))
        assertEquals("<Text, 11 Zeichen>", Diagnose.anonymize("2026-12-07x", "x"))
    }

    @Test fun listsAreCutToThree() {
        val list = Diagnose.anonymize(JSONArray(listOf("Anna", "Bert", "Cora", "Dora")), "names") as JSONArray
        assertEquals(4, list.length())
        assertEquals("<Text, 4 Zeichen>", list.getString(0))
        assertEquals("… 4 Einträge insgesamt", list.getString(3))
        assertEquals(3, (Diagnose.anonymize(JSONArray(listOf("a", "b", "c")), "x") as JSONArray).length())
    }

    @Test fun depthIsLimitedToTwelve() {
        var deep: Any = "Name"
        repeat(14) { deep = JSONObject().put("k", deep) }
        var v: Any = Diagnose.anonymize(deep)
        repeat(13) { v = (v as JSONObject).get("k") }
        assertEquals("…", v)
    }

    @Test fun keepKeysAreTheLinuxOnes() {
        assertEquals(
            setOf("type", "status", "code", "lstype", "cellState", "roles", "errorCode", "dateRangeType", "availableTimetables",
                "icons", "excuseStatus", "resourceType", "lessonType", "activityType", "views", "permissions", "messageKey",
                "role", "timetableType", "layout"),
            Diagnose.KEEP_STRING_KEYS)
    }

    @Test fun accountEntryOnError() {
        val e = Diagnose.accountEntry(2) { trace ->
            trace += TraceEntry("rpc:authenticate", 200, JSONObject().put("sessionId", "geheimer-schluessel").put("personId", 7))
            throw UntisException(-8504, "Benutzername oder Passwort falsch.")
        }
        assertEquals(2, e.getInt("account"))
        assertEquals("-8504: Benutzername oder Passwort falsch.", e.getString("error"))
        assertFalse(e.has("children"))
        val call = e.getJSONArray("calls").getJSONObject(0)
        assertEquals("rpc:authenticate", call.getString("what")); assertEquals(200, call.getInt("status"))
        assertEquals("<Text, 19 Zeichen>", call.getJSONObject("body").getString("sessionId"))
        assertEquals(7, call.getJSONObject("body").getInt("personId"))
    }

    /** Unerwartete Fehler: nur der Klassenname, nie die Nachricht (SI-7). */
    @Test fun unexpectedErrorKeepsNoMessage() {
        val e = Diagnose.accountEntry(1) { throw IllegalStateException("Max Muster, Passwort geheim") }
        assertEquals("Interner Fehler: IllegalStateException", e.getString("error"))
        assertFalse(e.toString().contains("geheim"))
    }

    @Test fun reportFormat() {
        val entry = Diagnose.accountEntry(1) { AccountData(listOf(ChildData(Child(1, "Max"), errors = mapOf("homework" to "x"))), messagesError = "m") }
        val r = JSONObject(Diagnose.report(listOf(entry), LocalDateTime.of(2026, 12, 7, 21, 45, 30)))
        assertEquals(setOf("version", "created", "accounts"), r.keys().asSequence().toSet())
        assertEquals(2, r.getInt("version"))
        assertEquals("2026-12-07T21:45", r.getString("created"))
        val a = r.getJSONArray("accounts").getJSONObject(0)
        assertEquals(setOf("account", "error", "children", "sectionErrors", "messagesError", "calls"), a.keys().asSequence().toSet())
        assertTrue(a.isNull("error"))
        assertEquals(1, a.getInt("children"))
        assertEquals("x", a.getJSONArray("sectionErrors").getJSONObject(0).getString("homework"))
        assertEquals("m", a.getString("messagesError"))
        assertEquals(0, a.getJSONArray("calls").length())
    }

    // ---------------------------------------------------------------- gegen den Mock-Server

    @Before fun setUp() {
        if (mock.isEmpty()) return
        Untis.allowLocalHttp = true   // nur in den Tests: Mock-Server auf diesem Rechner (SI-5)
        get("/_config?examsRest=200")
    }

    /** Alles aus tools/mock_untis.py, das ein Mensch oder ein Geheimnis ist – darf nie im Bericht stehen (SI-7). */
    private val forbidden = listOf(
        "Max Muster", "Mia Muster", "Eltern Muster", "Max", "Mia", "Muster", "MusMax", "MusMia",
        "Müller", "Schmidt", "Weber", "Becker", "Hoffmann", "Direktion",
        "Mathematik", "Deutsch", "Englisch", "Biologie", "Geschichte", "Physik", "Kunst", "Informatik",
        "Gymnasium Musterstadt", "gym-musterstadt", "Musterstadt", "Elternabend", "Schulfrei", "Lehrerkonferenz",
        "Bus verpasst", "Hausaufgaben", "Fortbildung", "Vertretung",
        "geheim", "falsch", "eltern",
    )

    private fun reportFor(user: String, password: String): String {
        val entry = Diagnose.accountEntry(1) { trace -> Untis.fetchAccount(mock, school, user, password, trace = trace) }
        return Diagnose.report(listOf(entry))
    }

    @Test fun mockReportHasNoNamesTextsOrSecrets() {
        assumeTrue("Mock-Server nicht angegeben", mock.isNotEmpty())
        // Zugangsdaten und Schlüssel der Sitzung: Token und JSESSIONID aus dem Protokoll des Mock-Servers
        val report = reportFor("eltern", "geheim")
        val log = JSONArray(get("/_log"))
        val secrets = HashSet<String>()
        for (i in 0 until log.length()) {
            val x = log.getJSONObject(i)
            x.optString("auth").removePrefix("Bearer ").takeIf { it.isNotEmpty() && it != "null" }?.let(secrets::add)
            Regex("""JSESSIONID=([^;\s]+)""").find(x.optString("cookie"))?.let { secrets += it.groupValues[1] }
        }
        assertTrue("Token und Sitzungsschlüssel im Protokoll gefunden", secrets.size >= 2)
        for (s in secrets) assertFalse("Geheimnis im Bericht: ${s.take(6)}…", report.contains(s))
        for (w in forbidden) assertFalse("im Bericht: $w", report.contains(w))
        for (p in listOf("password", "Authorization", "Bearer ", "Cookie")) assertFalse("im Bericht: $p", report.contains(p, ignoreCase = true))

        // Format wie unter Linux
        val r = JSONObject(report)
        assertEquals(2, r.getInt("version"))
        val a = r.getJSONArray("accounts").getJSONObject(0)
        assertTrue(a.isNull("error"))
        assertEquals(2, a.getInt("children"))
        assertEquals(2, a.getJSONArray("sectionErrors").length())
        assertEquals("", a.getString("messagesError"))
        val calls = a.getJSONArray("calls")
        val whats = (0 until calls.length()).map { calls.getJSONObject(it).getString("what") }
        assertEquals("rpc:authenticate", whats.first())
        assertEquals("rpc:logout", whats.last())
        for (w in listOf("api/rest/view/v1/timetable/menu", "rpc:getTimetable", "api/rest/view/v1/exams", "api/rest/view/v1/messages"))
            assertTrue("fehlt: $w in $whats", w in whats)
        assertTrue("Schrägstriche ohne Maskierung", report.contains("\"api/rest/view/v1/timetable/menu\"") && !report.contains("\\/"))
        // Aufbau bleibt auswertbar: Aufzählungswerte und Statuscodes stehen noch da
        val menu = (0 until calls.length()).map { calls.getJSONObject(it) }.first { it.getString("what").endsWith("timetable/menu") }
        assertEquals(200, menu.getInt("status"))
        val dependents = menu.getJSONObject("body").getJSONArray("dependents")
        assertEquals("STUDENT", dependents.getJSONObject(0).getString("type"))
        assertEquals("<Text, 10 Zeichen>", dependents.getJSONObject(0).getJSONObject("resource").getString("displayName"))
        val auth = calls.getJSONObject(0).getJSONObject("body")
        assertTrue(auth.getString("sessionId"), Regex("""<Text, \d+ Zeichen>""").matches(auth.getString("sessionId")))
    }

    @Test fun mockReportKeepsSectionErrorsAndFailedCalls() {
        assumeTrue("Mock-Server nicht angegeben", mock.isNotEmpty())
        get("/_config?examsRest=403")
        val report = try { reportFor("eltern", "geheim") } finally { get("/_config?examsRest=200") }
        val a = JSONObject(report).getJSONArray("accounts").getJSONObject(0)
        val calls = a.getJSONArray("calls")
        // Der Fehlerantwort (403) steht als Platzhalter im Bericht, nicht als Text
        val failed = (0 until calls.length()).map { calls.getJSONObject(it) }.first { it.getInt("status") == 403 }
        assertTrue(failed.get("body").toString().startsWith("<Text, "))
        assertFalse(report.contains("FORBIDDEN"))
    }

    @Test fun mockReportOnWrongPassword() {
        assumeTrue("Mock-Server nicht angegeben", mock.isNotEmpty())
        val report = reportFor("eltern", "falsch-geheim")
        for (w in listOf("falsch-geheim", "geheim")) assertFalse("im Bericht: $w", report.contains(w))
        val a = JSONObject(report).getJSONArray("accounts").getJSONObject(0)
        assertEquals("-8504: Benutzername oder Passwort falsch.", a.getString("error"))
        assertFalse(a.has("children"))
        assertNotEquals(0, a.getJSONArray("calls").length())
    }
}
