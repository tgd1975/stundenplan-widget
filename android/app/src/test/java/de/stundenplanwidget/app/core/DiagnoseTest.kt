package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import java.io.File
import java.net.InetAddress
import java.net.ServerSocket
import java.net.URL
import java.time.LocalDate
import java.time.LocalDateTime

/**
 * Diagnose (core/Diagnose.kt) gegen linux/untis.py: dieselben Regeln, dasselbe Format.
 *
 * Die Fälle der Regeln und die Vorlagen der festen Fehlertexte stehen in
 * src/test/resources/diagnose/anonymisieren.json (alle Plattformen) und werden hier nur gelesen und geprüft,
 * nicht abgeschrieben. Testwerte (Namen, Benutzer, Schulen, Klassen, Geburtstage) kommen nur aus
 * tools/mock_untis.py. Die Mock-Tests laufen nur mit -Duntis.mock=http://127.0.0.1:<Port>.
 */
class DiagnoseTest {
    private val mock: String = System.getProperty("untis.mock").orEmpty()
    private val school = "gym-musterstadt"

    private fun get(path: String) = URL(mock + path).readText()

    // ---------------------------------------------------------------- Werte aus tools/mock_untis.py

    /** Arbeitsverzeichnis ist app/ (Gradle), wie bei AboutTest. */
    private val mockSource: String by lazy { File("../../tools/mock_untis.py").readText() }

    private fun mockString(name: String): String =
        Regex("""^$name = "([^"]*)"""", RegexOption.MULTILINE).find(mockSource)!!.groupValues[1]

    private fun birthdays(): Map<Int, String> {
        val body = Regex("""^GEBURTSTAGE = \{(.*)\}""", RegexOption.MULTILINE).find(mockSource)!!.groupValues[1]
        return Regex("""(\d+): "([^"]*)"""").findAll(body).associate { it.groupValues[1].toInt() to it.groupValues[2] }
    }

    // ---------------------------------------------------------------- die gemeinsame Datei

    private val shared: Map<String, Any?> by lazy {
        @Suppress("UNCHECKED_CAST")
        ExactJson.parse(javaClass.getResource("/diagnose/anonymisieren.json")!!.readText()) as Map<String, Any?>
    }

    @Suppress("UNCHECKED_CAST")
    private fun list(name: String) = shared[name] as List<Map<String, Any?>>

    /** Alle Fälle der Datei: jede Antwort eines Falls durch anonymize, alle mit einer Tabelle (leer am Anfang des Falls). */
    @Test fun sharedCases() {
        val cases = list("faelle")
        assertTrue("Fälle gelesen: ${cases.size}", cases.size >= 61)
        for (c in cases) {
            val ids = HashMap<String, Int>()
            val input = c["eingabe"] as List<*>
            val expected = c["erwartet"] as List<*>
            assertEquals(c["name"].toString(), expected.size, input.size)
            for (i in input.indices)
                assertEquals("${c["name"]} [$i]", Json.canon(expected[i]), Json.canon(Diagnose.anonymize(input[i], ids = ids)))
        }
    }

    /** Der echte Pfad (JSONObject/JSONArray aus org.json) liefert dasselbe wie Map und List – hier ohne Abhängigkeit von der Schlüsselfolge. */
    @Test fun jsonObjectInputGivesTheSameAsMaps() {
        val doc = JSONObject("""{"a": {"studentId": [1234, 1235, 1234, 4711, 4712]}, "birthDate": "${MockDaten.geburtstagIso(1234)}", "t": [["x", 1, null], true]}""")
        val out = Diagnose.anonymize(doc) as JSONObject
        assertEquals("[#1e0,#2e0,#1e0,\"… 5 Einträge insgesamt\"]", Json.canon(out.getJSONObject("a").getJSONArray("studentId")))
        assertEquals("<Datum>", out.getString("birthDate"))
        assertEquals("[[\"<Text, 1 Zeichen>\",#1e0,null],true]", Json.canon(out.getJSONArray("t")))
    }

    /** Jede Zahl > 0 unter einem Kennungsschlüssel wird zur Ersatznummer, in jeder Schreibweise und Größe; gleicher Wert = gleiche Nummer. */
    @Test fun exactNumbers() {
        fun run(json: String) = Diagnose.anonymize(ExactJson.parse(json)) as JSONObject
        // gleicher Wert in allen Schreibweisen, auch als Ziffern-Schlüssel
        val same = run("""{"personId": 1234, "a": {"studentId": 1234.0, "klasseId": 1234e0, "x": {"elementId": 1.234e3, "lessonId": 12340e-1,
            "userId": 1234E+0000, "id": 0.1234e4, "tenantId": 1234e0000000}}, "1234": 5, "01234": 6, "12340e-1": 7}""")
        assertEquals(1, same.getInt("personId"))
        val a = same.getJSONObject("a")
        for (k in listOf("studentId", "klasseId")) assertEquals(k, 1, a.getInt(k))
        for (k in listOf("elementId", "lessonId", "userId", "id", "tenantId")) assertEquals(k, 1, a.getJSONObject("x").getInt(k))
        assertEquals(setOf("personId", "a", "1", "12340e-1"), same.keys().asSequence().toSet())   // "1234" und "01234" fallen zusammen
        // verschiedene Werte, auch wenn sie als double gleich wären (keine Rundung)
        val diff = run("""{"personId": 1.5, "klasseId": 1.50000000000000000001, "studentId": 1.5000, "elementId": 12345678901234567890,
            "lessonId": 12345678901234567891, "userId": 1e-400, "id": 10e-401, "tenantId": 2e-400}""")
        assertEquals(listOf(1, 2, 1, 3, 4, 5, 5, 6), listOf("personId", "klasseId", "studentId", "elementId", "lessonId", "userId", "id", "tenantId").map { diff.getInt(it) })
        // außerhalb von double und Long, nie als Rohtext durchgereicht, nie ausgeschrieben
        val big = "9".repeat(400)
        val out = run("""{"personId": 123456789e400, "klasseId": 1.23456789e408, "studentId": $big, "elementId": ${big}0e-1, "lessonId": 1e999999999,
            "userId": 10e999999998, "id": 1e99999999999999999999, "tenantId": -1e400, "x": 0e400, "y": -0}""")
        assertEquals(listOf(1, 1, 2, 2, 3, 3, 4), listOf("personId", "klasseId", "studentId", "elementId", "lessonId", "userId", "id").map { out.getInt(it) })
        assertEquals("-1e400", out.getString("tenantId").lowercase().replace("+", ""))   // negativ: bleibt (nur als Text, org.json kennt keine solche Zahl)
        assertEquals(0, out.getInt("x"))
        val text = out.toString()
        assertFalse(text, text.contains("123456789") || text.contains("99999999"))
        // Nullen, negative Zahlen und Zahlen, die keine Kennung sind, bleiben
        val keep = run("""{"personId": 0, "klasseId": 0.0, "studentId": -1, "elementId": -0.5, "lessonId": 0e5, "count": 12, "time": 745, "ratio": 2.5}""")
        val expected = mapOf("personId" to "0", "klasseId" to "0", "studentId" to "-1e0", "elementId" to "-5e-1", "lessonId" to "0",
            "count" to "12e0", "time" to "745e0", "ratio" to "25e-1")
        for ((k, e) in expected) assertEquals(k, "#$e", Json.canon(keep.opt(k)))
    }

    @Test fun keepKeysAreTheLinuxOnes() {
        assertEquals(
            setOf("type", "status", "code", "lstype", "cellState", "roles", "errorCode", "dateRangeType", "availableTimetables",
                "icons", "excuseStatus", "resourceType", "lessonType", "activityType", "views", "permissions", "messageKey",
                "role", "timetableType", "layout"),
            Diagnose.KEEP_STRING_KEYS)
    }

    // ---------------------------------------------------------------- feste Fehlertexte

    private var server: ServerSocket? = null

    @After fun stopServer() { server?.close(); server = null; Untis.allowLocalHttp = false }

    /** Ein Server auf diesem Rechner, der jede Anfrage mit Status 200 und diesem Text beantwortet (nur für Fehlerfälle). */
    private fun canned(body: String): String {
        server?.close()
        val s = ServerSocket(0, 5, InetAddress.getByName("127.0.0.1"))
        server = s
        Thread {
            while (!s.isClosed) {
                try {
                    s.accept().use { c ->
                        val input = c.getInputStream().buffered()
                        var length = 0
                        while (true) {   // Kopfzeilen bis zur Leerzeile, dann den Inhalt der Anfrage überlesen
                            val line = StringBuilder()
                            while (true) { val b = input.read(); if (b < 0 || b == '\n'.code) break; if (b != '\r'.code) line.append(b.toChar()) }
                            if (line.isEmpty()) break
                            if (line.startsWith("Content-Length:", ignoreCase = true)) length = line.substring(15).trim().toInt()
                        }
                        repeat(length) { input.read() }
                        val bytes = body.toByteArray(Charsets.UTF_8)
                        c.getOutputStream().apply {
                            write("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: ${bytes.size}\r\nConnection: close\r\n\r\n".toByteArray())
                            write(bytes); flush()
                        }
                    }
                } catch (_: java.io.IOException) { }
            }
        }.apply { isDaemon = true }.start()
        Untis.allowLocalHttp = true
        return "http://127.0.0.1:${s.localPort}"
    }

    private fun failure(block: () -> Unit): String {
        try { block() } catch (e: UntisException) { return e.report() }
        fail("kein Fehler")
        return ""
    }

    /** Die Art eines Fehlertextes in anonymisieren.json → der Text, den diese App dafür in den Bericht schreibt. */
    private fun produced(art: String): String? = when (art) {
        "verbindung" -> { Untis.allowLocalHttp = true; failure { Untis.http("GET", "http://127.0.0.1:1/x", emptyMap()) } }
        "zertifikat", "zeitueberschreitung" -> null   // derselbe Weg wie „verbindung“ (IOException → Typname), hier nicht herzustellen
        "http_status" -> Untis.httpError(500, "", "exams").report()
        "http_status_mit_errorcode" -> Untis.httpError(500, JSONObject().put("errorCode", "ERR_X").toString(), "exams").report()
        "http_status_errorcode_ungueltig" -> Untis.httpError(500, JSONObject().put("errorCode", "Max Muster").toString(), "exams").report()
        "http_403" -> Untis.httpError(403, "", "exams").report()
        "http_404" -> Untis.httpError(404, "", "exams").report()
        "http_umleitung" -> Untis.httpError(302, "", "exams").report()
        "rpc_code_bekannt" -> failure { Session(canned("""{"error": {"code": -8504, "message": "Max Muster"}}"""), "x").rpc("getKlassen") }
        "rpc_code_unbekannt" -> failure { Session(canned("""{"error": {"code": -9999, "message": "Max Muster"}}"""), "x").rpc("getKlassen") }
        "messagekey_gueltig" -> failure {
            Session(canned("""{"data": {"error": {"data": {"messageKey": "not_allowed"}, "message": "Max Muster"}}}"""), "x")
                .legacy("api/x", emptyList())
        }
        "messagekey_ungueltig" -> failure {
            Session(canned("""{"data": {"error": {"data": {"messageKey": "app.error: Max Muster"}}}}"""), "x").legacy("api/x", emptyList())
        }
        "fehler_kein_objekt" -> failure { Session(canned("""{"data": {"error": "Max Muster"}}"""), "x").legacy("api/x", emptyList()) }
        "klasse_nicht_gefunden" -> failure {
            Session(canned("""{"result": [{"id": 52, "name": "5a"}]}"""), "x").findClassId(mockString("KLASSE_UNBEKANNT"))
        }
        "kein_token" -> failure { Session(canned("<html>Max Muster</html>"), "x").rest("GET", "api/rest/view/v1/x", tenant = false) }
        "keine_sitzung" -> failure { Session(canned("""{"result": {"personId": 1}}"""), "x").login("max", "geheim") }
        "kein_json" -> failure { Session(canned("<html>Max Muster</html>"), "x").rpc("getKlassen") }
        "unerwartete_antwort" -> failure { Session(canned("[1, 2]"), "x").rpc("getKlassen") }
        "https_erforderlich" -> { Untis.allowLocalHttp = false; failure { Session("http://${MockDaten.server}", "x") } }
        "klassenbuch_nicht_freigegeben" -> failure {
            Session(canned("""{"error": {"code": -32601, "message": "Max Muster"}}"""), "x").classreg(Child(1234, "Max"), LocalDate.of(2026, 12, 7))
        }
        "kein_passwort" -> failure { Session(canned("{}"), "x").login("max", "") }
        "fremde_ausnahme" -> Diagnose.foreignError(IllegalStateException("Pfad /home/max"))
        // Linux: secret-tool und Schlüsselbund-Dienst. Android hat nur den Keystore: seine Texte prüft DiagnoseDeviceTest.
        "schluesselbund_nicht_erreichbar", "schluesselbund_lesen", "schluesselbund_speichern", "schluesselbund_zugriff",
        "schluesselbund_werkzeug_fehlt" -> null
        else -> { fail("Fehlerart in der Datei, die dieser Test nicht kennt: $art"); null }
    }

    /** Die Vorlage als Regex: Platzhalter in <…> stehen für den Wert, alles andere Wort für Wort. */
    private fun template(vorlage: String): Regex {
        val hole = Regex("<[A-Za-z]+>")
        val parts = hole.split(vorlage).map { Regex.escape(it) }
        val holes = hole.findAll(vorlage).map {
            when (it.value) {
                "<Typname>" -> "[A-Za-z][A-Za-z0-9_$]*"
                "<Status>", "<Code>" -> "-?[0-9]+"
                "<errorCode>", "<messageKey>" -> "[A-Za-z0-9_-]{1,40}"
                else -> { fail("Platzhalter unbekannt: ${it.value}"); "" }
            }
        }.toList()
        return Regex(parts.withIndex().joinToString("") { (i, p) -> p + holes.getOrElse(i) { "" } })
    }

    /** Alle Arten der Datei: die Vorlage passt auf das Beispiel (Python) und, wo es sie gibt, auf den Text dieser App. */
    @Test fun fixedErrorTexts() {
        val texts = list("fehlertexte")
        assertTrue("Fehlertexte gelesen: ${texts.size}", texts.size >= 28)
        var checked = 0
        for (t in texts) {
            val art = t["art"].toString()
            val rx = template(t["vorlage"].toString())
            assertTrue("$art: Vorlage passt nicht auf das Beispiel ${t["beispiel"]}", rx.matches(t["beispiel"].toString()))
            val own = produced(art) ?: continue
            checked++
            // Android sagt „Android-Keystore“, wo Linux „Schlüsselbund“ sagt
            val rxOwn = if (art == "kein_passwort") template(t["vorlage"].toString().replace("Schlüsselbund", "Android-Keystore")) else rx
            assertTrue("$art: \"$own\" passt nicht auf ${rxOwn.pattern}", rxOwn.matches(own))
        }
        assertTrue("eigene Fehler geprüft: $checked", checked >= 21)
    }

    /** Ein Fehler beim Verbinden nennt nur den Typ der Ausnahme, nie Host oder Text des Systems. */
    @Test fun connectionErrorKeepsOnlyTheType() {
        Untis.allowLocalHttp = true
        val e = try { Untis.http("GET", "http://127.0.0.1:1/x", emptyMap()); null } catch (x: UntisException) { x }!!
        assertTrue(e.message!!.contains("127.0.0.1"))   // die Anzeige in der App bleibt ausführlich
        assertTrue(e.report(), Regex("""0: Keine Verbindung \([A-Za-z]+\)""").matches(e.report()))
    }

    /** Die Anzeige in der App bleibt ausführlich, der Bericht nicht: der Klassenname steht nur in der Anzeige. */
    @Test fun unknownClassIsShownButNotReported() {
        val klasse = mockString("KLASSE_UNBEKANNT")
        val e = try { Session(canned("""{"result": [{"id": 52, "name": "5a"}]}"""), "x").findClassId(klasse); null } catch (x: UntisException) { x }!!
        assertTrue(e.message!!.contains(klasse))
        assertEquals("0: Klasse nicht gefunden.", e.report())
    }

    // ---------------------------------------------------------------- ein Zugang im Bericht

    @Test fun accountEntryOnError() {
        val e = Diagnose.accountEntry(2, HashMap()) { trace ->
            trace += TraceEntry("rpc:authenticate", 200, JSONObject().put("sessionId", "geheimer-schluessel").put("personId", 7))
            throw UntisException(-8504, "Benutzername oder Passwort falsch.")
        }
        assertEquals(2, e.getInt("account"))
        assertEquals("-8504: Benutzername oder Passwort falsch.", e.getString("error"))
        assertFalse(e.has("children"))
        val call = e.getJSONArray("calls").getJSONObject(0)
        assertEquals("rpc:authenticate", call.getString("what")); assertEquals(200, call.getInt("status"))
        assertEquals("<Text, 19 Zeichen>", call.getJSONObject("body").getString("sessionId"))
        assertEquals(1, call.getJSONObject("body").getInt("personId"))   // Ersatznummer statt Kennung
    }

    /** Die Anzeige-Meldung eines Fehlers kommt nie in den Bericht, nur sein fester Text. */
    @Test fun errorReportUsesFixedTextNotMessage() {
        val e = Diagnose.accountEntry(1, HashMap()) {
            throw UntisException(0, "Keine Verbindung zu ${MockDaten.server} (UnknownHostException: ${MockDaten.server})", "Keine Verbindung (UnknownHostException)")
        }
        assertEquals("0: Keine Verbindung (UnknownHostException)", e.getString("error"))
        assertFalse(e.toString().contains(MockDaten.server))
    }

    /** Unerwartete Fehler: nur der Klassenname, nie die Nachricht (SI-7). */
    @Test fun unexpectedErrorKeepsNoMessage() {
        val e = Diagnose.accountEntry(1, HashMap()) { throw IllegalStateException("Max Muster, Passwort geheim") }
        assertEquals("0: IllegalStateException", e.getString("error"))
        assertFalse(e.toString().contains("geheim"))
        assertFalse(e.toString().contains("Max"))
    }

    /** Scheitert das Anonymisieren eines Zugangs, steht nur der Typname da, die übrigen Zugänge laufen weiter (wie cmd_diagnose). */
    @Test fun anonymizeFailureStaysInItsAccount() {
        val broken = object : AbstractMap<String, Any?>() {
            override val entries: Set<Map.Entry<String, Any?>> get() = throw IllegalStateException("Max Muster")
        }
        val ids = HashMap<String, Int>()
        val first = Diagnose.accountEntry(1, ids) { trace -> trace += TraceEntry("rpc:x", 200, broken); AccountData() }
        val second = Diagnose.accountEntry(2, ids) { trace -> trace += TraceEntry("rpc:x", 200, mapOf("personId" to JsonNumber("1234"))); AccountData() }
        val withError = Diagnose.accountEntry(3, ids) { trace ->
            trace += TraceEntry("rpc:x", 200, broken)
            throw UntisException(-8504, "Benutzername oder Passwort falsch.")
        }
        assertEquals("0: IllegalStateException", first.getString("error"))
        assertEquals(0, first.getJSONArray("calls").length())
        assertTrue(second.isNull("error"))
        assertEquals(1, second.getJSONArray("calls").getJSONObject(0).getJSONObject("body").getInt("personId"))
        assertEquals("-8504: Benutzername oder Passwort falsch.", withError.getString("error"))   // der erste Fehler bleibt
        assertFalse(Diagnose.report(listOf(first, second, withError)).contains("Max Muster"))
    }

    /** Scheitert die Diagnose, zeigt die Info den festen Satz – ohne Klassenname, ohne Text der Ausnahme, ohne Eintrag im Fehlerbericht. */
    @Test fun failureMessageIsFixed() {
        assertEquals("Die Diagnose konnte nicht erstellt werden.", Diagnose.FAILED)
        val source = File("src/main/java/de/stundenplanwidget/app/AboutActivity.kt").readText()
        val handler = source.substringAfter("} catch (_: Throwable) {").substringBefore("return@execute")
        assertTrue(handler, handler.contains("setStatus(Diagnose.FAILED, true)"))
        assertFalse(handler, handler.contains("simpleName") || handler.contains("CrashLog") || handler.contains(".message"))
    }

    @Test fun reportFormat() {
        val kid = ChildData(Child(1, "Max"), errors = mapOf("homework" to "Text vom Server"),
            errorsReport = mapOf("homework" to "403: Keine Berechtigung (von der Schule nicht freigegeben)."))
        val entry = Diagnose.accountEntry(1, HashMap()) {
            AccountData(listOf(kid), messagesError = "Text vom Server", messagesErrorReport = "404: Von diesem WebUntis-Server nicht angeboten.")
        }
        val r = JSONObject(Diagnose.report(listOf(entry), LocalDateTime.of(2026, 12, 7, 21, 45, 30)))
        assertEquals(setOf("version", "created", "accounts"), r.keys().asSequence().toSet())
        assertEquals(2, r.getInt("version"))
        assertEquals("2026-12-07T21:45", r.getString("created"))
        val a = r.getJSONArray("accounts").getJSONObject(0)
        assertEquals(setOf("account", "error", "children", "sectionErrors", "messagesError", "calls"), a.keys().asSequence().toSet())
        assertTrue(a.isNull("error"))
        assertEquals(1, a.getInt("children"))
        assertEquals("403: Keine Berechtigung (von der Schule nicht freigegeben).", a.getJSONArray("sectionErrors").getJSONObject(0).getString("homework"))
        assertEquals("404: Von diesem WebUntis-Server nicht angeboten.", a.getString("messagesError"))
        assertFalse(a.toString().contains("Text vom Server"))
        assertEquals(0, a.getJSONArray("calls").length())
    }

    /** Geburtstage aus tools/mock_untis.py: unter „birth…“ steht nur „<Datum>“, auch in einem Bericht mit mehreren Zugängen. */
    @Test fun birthdaysNeverReachTheReport() {
        val days = birthdays()
        assertTrue(days.size >= 3)
        val ids = HashMap<String, Int>()
        val entries = days.entries.mapIndexed { i, (id, day) ->
            Diagnose.accountEntry(i + 1, ids) { trace ->
                trace += TraceEntry("rpc:x", 200, JSONObject().put("birthDate", day).put("id", id).put("dateOfBirth", day.replace("-", "")))
                AccountData()
            }
        }
        val report = Diagnose.report(entries)
        for ((id, day) in days) {
            assertFalse("Geburtstag im Bericht: $day", report.contains(day))
            assertFalse("Geburtstag im Bericht: ${day.replace("-", "")}", report.contains(day.replace("-", "")))
            assertFalse("Kennung im Bericht: $id", Regex("""\b$id\b""").containsMatchIn(report))
        }
        assertTrue(report.contains("\"birthDate\": \"<Datum>\""))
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
        "geheim", "eltern",
    )

    /** Die Liste oben enthält keinen erfundenen Wert: jeder Eintrag steht in tools/mock_untis.py. */
    @Test fun forbiddenWordsAreFromTheMock() {
        for (w in forbidden) assertTrue("nicht in tools/mock_untis.py: $w", mockSource.contains(w))
    }

    private fun reportFor(user: String, password: String): String {
        val entry = Diagnose.accountEntry(1, HashMap()) { trace -> Untis.fetchAccount(mock, school, user, password, trace = trace) }
        return Diagnose.report(listOf(entry))
    }

    /** Alle Zahlen unter Id-Schlüsseln und alle Ziffern-Schlüssel eines Berichts. */
    private fun collectIds(v: Any?, key: String, out: MutableList<Int>) {
        when (v) {
            is JSONObject -> v.keys().forEach { k ->
                if (k.isNotEmpty() && k.all { it in '0'..'9' }) out += k.toInt()
                collectIds(v.opt(k), k, out)
            }
            is JSONArray -> for (i in 0 until v.length()) collectIds(v.opt(i), key, out)
            is Number -> if (key == "id" || key.endsWith("Id") || key.endsWith("Ids") || key.endsWith("id") || key.endsWith("ID")) out += v.toInt()
        }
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

        // Kennungen: nur Ersatznummern 1, 2, 3 … ohne Lücke, im ganzen Bericht
        val ids = ArrayList<Int>()
        collectIds(r, "", ids)
        assertTrue("Kennungen gefunden: $ids", ids.size >= 5)
        val positive = ids.filter { it > 0 }.toSortedSet()
        assertEquals("Ersatznummern ohne Lücke: $positive", (1..positive.size).toList(), positive.toList())
    }

    @Test fun mockReportKeepsFailedCalls() {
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

    /** Ist ein Bereich nicht freigegeben (Klassenbuch), steht in sectionErrors nur der feste Text, nicht der Text der Schule. */
    @Test fun mockReportSectionErrorIsFixedText() {
        assumeTrue("Mock-Server nicht angegeben", mock.isNotEmpty())
        get("/_config?classreg=0")
        val report = try { reportFor("eltern", "geheim") } finally { get("/_config?classreg=1") }
        val sections = JSONObject(report).getJSONArray("accounts").getJSONObject(0).getJSONArray("sectionErrors")
        assertEquals(2, sections.length())
        for (i in 0 until sections.length())
            assertEquals("-32601: Klassenbucheinträge gibt die Schule für Apps nicht frei.", sections.getJSONObject(i).getString("classreg"))
    }

    @Test fun mockReportOnWrongPassword() {
        assumeTrue("Mock-Server nicht angegeben", mock.isNotEmpty())
        val report = reportFor("max", "eltern")   // ein Wort aus dem Mock, das nicht das Passwort ist
        for (w in listOf("eltern", "geheim")) assertFalse("im Bericht: $w", report.contains(w))
        val a = JSONObject(report).getJSONArray("accounts").getJSONObject(0)
        assertEquals("-8504: Benutzername oder Passwort falsch.", a.getString("error"))
        assertFalse(a.has("children"))
        assertNotEquals(0, a.getJSONArray("calls").length())
    }
}

/** Vergleichbare Form für die Tests: Objektschlüssel sortiert, Zahlen nach ihrem Wert (0.0 = 0, 1234.0 = 1234e0 = 1.234e3). */
internal object Json {
    fun canon(v: Any?): String = when (v) {
        is Map<*, *> -> v.entries.map { it.key.toString() to it.value }.sortedBy { it.first }
            .joinToString(",", "{", "}") { "${quote(it.first)}:${canon(it.second)}" }
        is JSONObject -> v.keys().asSequence().sorted().joinToString(",", "{", "}") { "${quote(it)}:${canon(v.opt(it))}" }
        is List<*> -> v.joinToString(",", "[", "]") { canon(it) }
        is JSONArray -> (0 until v.length()).joinToString(",", "[", "]") { canon(v.opt(it)) }
        is String -> quote(v)
        null, JSONObject.NULL -> "null"
        is Number, is JsonNumber -> "#" + Diagnose.valueKey(v)
        else -> v.toString()
    }

    private fun quote(s: String) = "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n") + "\""
}
