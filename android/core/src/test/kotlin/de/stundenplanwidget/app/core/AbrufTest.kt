package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import java.net.URL
import java.time.LocalDate

/**
 * Sollverhalten des Abrufs (Konzept review.md, Inhalt 2, RF-2) gegen tools/mock_untis.py; die Fälle schaltet
 * /_config?fehler=… ein (Kopf des Mocks). Dieselben Fälle prüfen Linux (AbrufRobust), iPhone/Mac und Windows.
 * Läuft nur mit -Duntis.mock=http://127.0.0.1:8765.
 */
private const val VERSION_UNGEPRUEFT = "Unerwartete Antwort – mit WebUntis 2027.5.4 nicht geprüft."   // fester Text (gemeinsam/texte.json)

class AbrufTest {
    private val mock: String = System.getProperty("untis.mock").orEmpty()
    private val school = "gym-musterstadt"
    private val heute = LocalDate.of(2026, 12, 7)   // ein Montag vor den Ferien des Mocks: nichts hängt vom Tag des Laufs ab
    private val rest = "rest/view/v1/"
    private var verlauf = emptyList<JSONObject>()

    private fun get(path: String) = URL(mock + path).readText()
    private fun config(query: String) { get("/_config?$query") }
    private fun log(): List<JSONObject> = JSONArray(get("/_log")).let { a -> (0 until a.length()).map { a.getJSONObject(it) } }

    @Before fun setUp() {
        assumeTrue("Mock-Server nicht angegeben", mock.isNotEmpty())
        Http.allowLocalHttp = true   // nur in den Tests: Mock-Server auf diesem Rechner (SI-5)
        config("reset=1")
    }

    @After fun tearDown() { if (mock.isNotEmpty()) config("reset=1") }

    private fun abruf(user: String = "eltern", previous: AccountData? = null): AccountData {
        config("heute=20261207")
        val n = log().size
        try {
            return Untis.fetchAccount(mock, school, user, "geheim", today = heute, previous = previous)
        } finally {
            verlauf = log().drop(n)
        }
    }

    private fun untisFehler(block: () -> Unit): UntisException {
        try { block() } catch (e: UntisException) { return e }
        throw AssertionError("kein UntisException")
    }

    private fun anmeldungen() = verlauf.map { it.getString("method") }.filter { it == "authenticate" || it == "logout" }
    private fun methoden(name: String) = verlauf.filter { it.getString("method") == name }
    private fun pfade(ende: String) = verlauf.filter { it.getString("path").endsWith(ende) }

    // ------------------------------------------------------------------ 401

    @Test fun neuanmeldungEinmalJeSitzungAbmeldenUndNeuAnmelden() {
        config("fehler=${rest}exams:401:1")
        val acc = abruf()
        assertEquals(listOf("authenticate", "logout", "authenticate", "logout"), anmeldungen())
        assertEquals(listOf(emptyMap<String, String>(), emptyMap()), acc.children.map { it.errors })
        assertEquals(2, acc.children[0].exams.size)
    }

    @Test fun danachIstEs401EinFehlerDesBereichs() {
        config("fehler=${rest}exams:401")
        val acc = abruf()
        assertEquals(2, anmeldungen().count { it == "authenticate" })   // nicht je Kind und Bereich eine weitere
        for (cd in acc.children) {
            assertTrue(cd.errors.toString(), cd.errors["exams"]!!.startsWith("HTTP-Fehler 401"))
            assertEquals(listOf("exams"), cd.errors.keys.toList())
            assertTrue(cd.homework.isNotEmpty())
        }
        assertEquals("", acc.error)
    }

    @Test fun neuanmeldungGescheitertIstEinFehlerDesZugangs() {
        config("fehler=${rest}exams:401:1,authenticate:rpc-8504:-1:1")
        val e = untisFehler { abruf() }
        assertEquals(-8504, e.code)
        assertTrue(e.account)
        assertEquals(listOf("authenticate", "logout", "authenticate"), anmeldungen())
    }

    // ------------------------------------------------------------------ Kinderliste

    @Test fun kinderlisteOhneAntwortIstEinFehlerDesZugangs() {
        for (art in listOf("abbruch", "503")) {
            config("reset=1")
            config("fehler=${rest}timetable/menu:$art")
            val e = untisFehler { abruf() }
            assertTrue(art, e.connection && !e.account)
            assertEquals(art, listOf("authenticate", "logout"), anmeldungen())
        }
    }

    @Test fun kinderliste401NachDerNeuanmeldungIstEinFehlerDesZugangs() {
        for (fehler in listOf("${rest}timetable/menu:401", "${rest}timetable/menu:401,${rest}app/data:401")) {
            config("reset=1")
            config("fehler=$fehler")
            val e = untisFehler { abruf() }
            assertTrue(fehler, e.code == 401 && e.account)
            assertEquals(fehler, listOf("authenticate", "logout", "authenticate", "logout"), anmeldungen())   // nur eine Neuanmeldung
        }
    }

    @Test fun kinderlisteAbgesagtFaelltAufDieNaechsteQuelleZurueck() {
        config("fehler=${rest}timetable/menu:403")
        assertEquals(listOf("Max Muster", "Mia Muster"), abruf().children.map { it.child.name })
    }

    // ------------------------------------------------------------------ unerwartete Antworten

    @Test fun bereichMitUnerwarteterAntwort() {
        config("fehler=rest/view/v1/classreg/homework/list:kaputt")
        val acc = abruf()
        for (cd in acc.children) {
            assertEquals(mapOf("homework" to VERSION_UNGEPRUEFT), cd.errors)   // Anzeige: mit der Version der Schule
            assertEquals(mapOf("homework" to "0: ${Http.UNEXPECTED}"), cd.errorsReport)   // Diagnose: fester Text (SI-7)
            assertTrue(cd.lessons.isNotEmpty() && cd.exams.isNotEmpty())
        }
        assertEquals("", acc.error)
    }

    @Test fun unerwarteteAntwortOhneBekannteVersionOhneHinweis() {
        config("startseite=0")
        config("fehler=rest/view/v1/classreg/homework/list:kaputt")
        val acc = abruf()
        assertEquals(mapOf("homework" to Http.UNEXPECTED), acc.children[0].errors)
        assertEquals("", acc.serverVersion)
    }

    /** Verbindungsfehler und 403 bleiben, wie sie sind. */
    @Test fun nurUnerwarteteAntwortenNennenDieVersion() {
        config("fehler=${rest}messages:403,classreg/absences:503")
        val acc = abruf("max")
        assertEquals(listOf("absences"), acc.children[0].errors.keys.toList())
        assertFalse(acc.children[0].errors["absences"]!!.contains("nicht geprüft"))
        assertTrue(acc.messagesError.isNotEmpty() && !acc.messagesError.contains("nicht geprüft"))
    }

    /** Eine geänderte Schulversion liefert typisch HTML statt JSON: auch das nennt die Version, die Diagnose behält „kein JSON“. */
    @Test fun bereichMitHtmlStattJson() {
        config("fehler=${rest}exams:keinjson")
        val cd = abruf().children[0]
        assertEquals(listOf("exams"), cd.errors.keys.toList())
        assertEquals(VERSION_UNGEPRUEFT, cd.errors["exams"])
        assertEquals("0: ${Texte.fehlerKeinJsonKurz}", cd.errorsReport["exams"])
        assertTrue(cd.homework.isNotEmpty())
    }

    @Test fun htmlStattJsonOhneBekannteVersionBleibtDerAlteText() {
        config("startseite=0")
        config("fehler=${rest}exams:keinjson")
        val text = abruf().children[0].errors["exams"]!!
        assertTrue(text, text.startsWith("Unerwartete Antwort (") && text.contains("kein JSON") && !text.contains("nicht geprüft"))
    }

    @Test fun htmlStattJsonImKlassenbuchNenntDieVersion() {
        config("fehler=classreg/classregevents:keinjson")
        val cd = abruf().children[0]
        assertEquals(VERSION_UNGEPRUEFT, cd.errors["classreg"])
        assertEquals(0, methoden("getClassregEvents").size)   // keine Absage: kein Rückfall
    }

    /** RFE-2: Bei „Keine Berechtigung“ (-8509) steht der Hinweis auf die Klasse dabei, in der Kurzfassung nicht. */
    @Test fun keineBerechtigungNenntDieKlasse() {
        config("classregWeb=404&fehler=getClassregEvents:rpc-8509")
        val cd = abruf().children[0]
        assertEquals("Keine Berechtigung. Ggf. beim Zugang eine Klasse eintragen.", cd.errors["classreg"])
        assertEquals("Keine Berechtigung.", Http.RPC_ERRORS[-8509])
        assertEquals("Keine Berechtigung. Ggf. beim Zugang eine Klasse eintragen.", Http.rpcText(-8509))
        assertEquals(Http.RPC_ERRORS[-8500], Http.rpcText(-8500))
    }

    @Test fun bereichMitTextStattListeImRpc() {
        config("classregWeb=404&fehler=getClassregEvents:kaputt")
        val cd = abruf().children[0]
        assertEquals(listOf("classreg"), cd.errors.keys.toList())
        assertTrue(cd.lessons.isNotEmpty())
    }

    @Test fun bereichMitTextStattZeilenImWebAbruf() {
        config("fehler=classreg/classregevents:kaputt")
        val cd = abruf().children[0]
        assertEquals(listOf("classreg"), cd.errors.keys.toList())
        assertEquals(VERSION_UNGEPRUEFT, cd.errors["classreg"])
        assertEquals(0, methoden("getClassregEvents").size)   // keine Absage: kein Rückfall
        assertTrue(cd.lessons.isNotEmpty())
    }

    @Test fun ausnahmeBeimAuslesenIstEinFehlerDesBereichs() {
        val (wert, fehler) = Http.guarded<Int> { throw IllegalStateException("x") }
        assertEquals(null, wert)
        assertEquals(Http.UNEXPECTED, fehler!!.message)
        assertEquals("0: ${Http.UNEXPECTED}", fehler.report())
        // ein Fehler des Zugangs geht weiter
        untisFehler { Http.guarded<Int> { throw UntisException(-8504, "x", account = true) } }
    }

    /** Die Ausnahme im Auslesen läuft durch dieselbe Stelle wie im Abruf (Bereiche): Anzeige mit Version, Diagnose fest. */
    @Test fun ausnahmeBeimAuslesenNenntImAbrufDieVersion() {
        val version = Session(mock, school).serverVersion()
        assertEquals("2027.5.4", version)
        val b = Untis.Bereiche(false, version)
        val liste = b.abrufen<Int>("exams", { emptyList() }) { throw IllegalStateException("x") }
        assertEquals(emptyList<Int>(), liste)
        assertEquals(mapOf("exams" to VERSION_UNGEPRUEFT), b.errors)
        assertEquals(mapOf("exams" to "0: ${Http.UNEXPECTED}"), b.report)
        val c = Untis.Bereiche(false, "")   // ohne Version: der feste Text
        c.abrufen<Int>("exams", { emptyList() }) { throw IllegalStateException("x") }
        assertEquals(mapOf("exams" to Http.UNEXPECTED), c.errors)
    }

    @Test fun unmoeglicheTageZaehlenNicht() {
        config("ungueltigesDatum=1")
        val cd = abruf("max").children[0]
        assertEquals(emptyMap<String, String>(), cd.errors)
        assertEquals(4, cd.homework.size)
        assertFalse(cd.lessons.any { it.date == 20261345 })
        assertEquals(listOf(0, 0, 0, 0), listOf("2026-02-30", 20261345, "20261301", Double.NaN).map { Parse.date(it) })
        assertEquals(0, Parse.date(1e19))
        assertEquals(20240229, Parse.date("2024-02-29"))   // Schalttag
    }

    // ------------------------------------------------------------------ Verbindungsfehler im Bereich

    @Test fun verbindungsfehlerImBereichBehaeltDieLetztenDaten() {
        val gut = abruf()
        data class Fall(val ziel: String, val art: String, val bereich: String)
        for (f in listOf(Fall("${rest}exams", "abbruch", "exams"), Fall("rest/view/v1/classreg/homework/list", "503", "homework"),
            Fall("getTimetable", "503", "timetable"), Fall("rest/view/v1/classreg/homework/list", "502", "homework"))) {
            config("reset=1")
            config("fehler=${f.ziel}:${f.art}")
            val acc = abruf(previous = gut)
            fun inhalt(cd: ChildData): List<Any> = when (f.bereich) { "exams" -> cd.exams; "homework" -> cd.homework; else -> cd.lessons }
            for ((neu, alt) in acc.children.zip(gut.children)) {
                assertEquals(f.ziel, inhalt(alt), inhalt(neu))
                assertEquals(f.ziel, listOf(f.bereich), neu.errors.keys.toList())
                assertEquals(alt.child.classId to alt.child.className, neu.child.classId to neu.child.className)
            }
            assertTrue(acc.children[0].errors[f.bereich]!!.let { it.startsWith("Keine Verbindung") || it.startsWith("HTTP-Fehler 50") })
            assertEquals("", acc.error)
            // ohne letzte Daten: leer, dazu der Fehler (wie bisher)
            assertEquals(emptyList<Any>(), inhalt(abruf().children[0]))
        }
    }

    @Test fun klassenbuchUndAbwesenheitenBleibenGetrenntErhalten() {
        val gut = abruf()
        val arten = { a: AccountData -> a.children[0].classreg.map { it.kind }.sorted() }
        config("fehler=classreg/absences:abbruch")
        var acc = abruf(previous = gut)
        assertEquals(arten(gut), arten(acc))
        assertEquals(listOf("absences"), acc.children[0].errors.keys.toList())
        config("reset=1")
        config("fehler=classreg/classregevents:abbruch")
        acc = abruf(previous = gut)
        assertEquals(arten(gut), arten(acc))
        assertEquals(listOf("classreg"), acc.children[0].errors.keys.toList())
    }

    @Test fun absageDesServersLeertDenBereichWieBisher() {
        val gut = abruf()
        config("fehler=classreg/absences:403")
        val cd = abruf(previous = gut).children[0]
        assertEquals(listOf("absences"), cd.errors.keys.toList())
        assertEquals(listOf("entry", "entry"), cd.classreg.map { it.kind })   // die Abwesenheiten sind weg, nicht erhalten
    }

    // ------------------------------------------------------------------ Mitteilungen

    @Test fun mitteilungenGescheitertNachrichtenDesTagesKommen() {
        config("messagesRest=403")
        val acc = abruf("max")
        assertEquals("Keine Berechtigung (von der Schule nicht freigegeben).", acc.messagesError)
        assertEquals(listOf("news"), acc.messages.map { it.kind })
    }

    @Test fun nachrichtenDesTagesFehlenIstKeinFehler() {
        config("news=404")
        val acc = abruf("max")
        assertEquals("", acc.messagesError)
        assertEquals(listOf("message", "message"), acc.messages.map { it.kind })
    }

    @Test fun beideQuellenGescheitert() {
        config("messagesRest=403&news=403")
        val acc = abruf("max")
        assertNotEquals("", acc.messagesError)
        assertEquals(emptyList<Message>(), acc.messages)
    }

    @Test fun mitteilungenOhneAntwortBehaltenDieLetzten() {
        val gut = abruf("max")
        config("fehler=${rest}messages:abbruch")
        val acc = abruf("max", gut)
        assertTrue(acc.messagesError.startsWith("Keine Verbindung"))
        assertEquals(gut.messages.filter { it.kind == "message" }.map { it.subject }, acc.messages.filter { it.kind == "message" }.map { it.subject })
        assertEquals(listOf("news"), acc.messages.filter { it.kind == "news" }.map { it.kind })   // frisch, nicht von gestern
    }

    // ------------------------------------------------------------------ Namen

    @Test fun leererNameWirdKindMitNummer() {
        config("namenLeer=1")
        val acc = abruf()
        assertEquals(listOf("Kind 1234", "Kind 1235"), acc.children.map { it.child.name })
        assertEquals("Kind", Rules.firstName(acc.children[0].child.name))
        assertEquals(listOf("", "Max", "Max"), listOf(Rules.firstName(""), Rules.firstName("Max Muster"), Rules.firstName("  Max  ")))
        // die Übersicht stürzt auch bei einem leeren Namen nicht ab
        val kinder = listOf(ChildData(Child(1, "")), ChildData(Child(2, "  ")))
        assertEquals(emptyList<OverviewItem>(), Rules.overview(kinder, emptyList(), java.time.LocalDateTime.of(2026, 12, 7, 8, 0)))
    }

    // ------------------------------------------------------------------ Kinderliste und Klasse (GU-11)

    /** Schülerkonto: das Menü sagt ab (403), app/data kennt keine Schüler – das Kind ist das Konto selbst, mit dem Namen aus app/data. */
    @Test fun schuelerkontoOhneMenuNimmtDenNamenAusDerApp() {
        config("fehler=${rest}timetable/menu:403")
        val acc = abruf("max")
        assertEquals(listOf(1234), acc.children.map { it.child.id })
        assertEquals(listOf("Max Muster"), acc.children.map { it.child.name })
        assertEquals("", acc.error)
    }

    /** Beide Wege sagen ab: das Kind heißt wie der Benutzer – nie leer, nie ein Fehler des Zugangs. */
    @Test fun schuelerkontoOhneMenuUndAppHeisstWieDerBenutzer() {
        config("fehler=${rest}timetable/menu:403,${rest}app/data:403")
        val acc = abruf("max")
        assertEquals(listOf(1234 to "max"), acc.children.map { it.child.id to it.child.name })
        assertEquals("", acc.error)
    }

    /** Das Menü liefert Text statt Objekt: der nächste Weg gilt, die Liste bleibt nicht leer. */
    @Test fun kinderlisteMitTextStattObjektFaelltAufDieNaechsteQuelleZurueck() {
        config("fehler=${rest}timetable/menu:kaputt,${rest}app/data:kaputt")
        val acc = abruf("max")
        assertEquals(listOf("max"), acc.children.map { it.child.name })
    }

    /** Der Stundenplan eines Kindes ist gesperrt (-8509): mit eingetragener Klasse kommt der Plan der Klasse. */
    @Test fun gesperrterStundenplanNimmtDenPlanDerEingetragenenKlasse() {
        config("heute=20261207&fehler=getTimetable:rpc-8509:1")
        val n = log().size
        val acc = Untis.fetchAccount(mock, school, "max", "geheim", className = "8b", today = heute)
        verlauf = log().drop(n)
        assertEquals("", acc.children[0].errors["timetable"].orEmpty())
        assertTrue(acc.children[0].lessons.isNotEmpty())
        assertEquals(1, methoden("getKlassen").size)   // die Klasse wurde gesucht
        // ohne Klasse bleibt der Fehler beim Bereich
        config("fehler=getTimetable:rpc-8509:1")
        val ohne = abruf("max")
        assertEquals("Keine Berechtigung. Ggf. beim Zugang eine Klasse eintragen.", ohne.children[0].errors["timetable"])
    }

    /** Nachrichten ohne vorherige Liste: bei einem Verbindungsfehler bleibt nichts stehen (nichts von gestern erfinden). */
    @Test fun mitteilungenOhneVorherigeListe() {
        config("fehler=${rest}messages:abbruch")
        val s = Session(mock, school)
        s.login("max", "geheim")
        try {
            val r = s.messages(heute)
            assertEquals(listOf("news"), r.messages.map { it.kind }.distinct())
            assertTrue(r.error!!.connection)
        } finally { s.logout() }
    }

    // ------------------------------------------------------------------ Rückfälle

    @Test fun hausuebungenRueckfallBei400403404405() {
        for (status in listOf(400, 403, 404, 405)) {
            config("homeworkRest=$status")
            val cd = abruf("max").children[0]
            assertEquals(status.toString(), emptyMap<String, String>(), cd.errors)
            assertEquals(status.toString(), 4, cd.homework.size)
            assertTrue(status.toString(), pfade("api/homeworks/lessons").isNotEmpty())
        }
    }

    @Test fun hausuebungenOhneRueckfallBei5xx() {
        config("homeworkRest=500")
        val cd = abruf("max").children[0]
        assertTrue(cd.errors["homework"]!!.startsWith("HTTP-Fehler 500"))
        assertTrue(pfade("api/homeworks/lessons").isEmpty())
    }

    @Test fun zeitraumWirdBei7004Und8507Kleiner() {
        val spans = { methoden("getTimetable").map { it.getInt("span") } }
        config("fehler=getTimetable:rpc-7004:1")
        assertTrue(abruf("max").children[0].lessons.isNotEmpty())
        assertEquals(listOf(13, 6), spans())
        config("reset=1"); config("fehler=getTimetable:rpc-8507:2")
        assertTrue(abruf("max").children[0].lessons.isNotEmpty())
        assertEquals(listOf(13, 6, 2), spans())
        config("reset=1"); config("fehler=getTimetable:rpc-7004")
        val cd = abruf("max").children[0]
        assertEquals(listOf(13, 6, 2, 0), spans())
        assertEquals(emptyList<Lesson>() to emptyMap<String, String>(), cd.lessons to cd.errors)   // Ferien: kein Fehler
    }

    @Test fun klassenbuchOhneElementBei32602() {
        config("classregWeb=404&classregElement=0")
        val cd = abruf("max").children[0]
        assertEquals(listOf(true, false), methoden("getClassregEvents").map { it.getBoolean("element") })
        assertEquals(2, cd.classreg.count { it.kind == "entry" })
        assertEquals(emptyMap<String, String>(), cd.errors)
    }

    @Test fun geloeschteTestsBleibenWeg() {
        config("examsDeleted=1")
        val cd = abruf("max").children[0]
        assertEquals(2, cd.exams.size)
        assertFalse(cd.exams.any { it.name == "Gelöscht" })
    }

    @Test fun klassenbucheintraegeVorAbwesenheiten() {
        abruf("max")
        val wege = verlauf.map { it.getString("path") }
        assertTrue(wege.indexOfFirst { it.endsWith("classreg/classregevents") } < wege.indexOfFirst { it.endsWith("absences/students") })
    }

    @Test fun webAbrufZuerstJsonRpcNurAlsRueckfall() {
        abruf("max")
        assertEquals(0, methoden("getClassregEvents").size)
        val web = pfade("classreg/classregevents")
        assertEquals(1, web.size)
        assertTrue(!web[0].isNull("cookie") && web[0].isNull("auth"))   // Sitzungs-Cookie wie bei den Abwesenheiten
        val start = verlauf.filter { it.getString("path") == "/WebUntis/" }
        assertEquals(1, start.size)
        assertTrue(start[0].isNull("cookie") && start[0].isNull("auth"))   // die Startseite geht ohne Cookie und Token (SI-4)
        for (status in listOf(400, 403, 404, 405)) {   // abgewiesen: Rückfall auf JSON-RPC
            config("reset=1&classregWeb=$status")
            val cd = abruf("max").children[0]
            assertEquals("$status", 2, cd.classreg.count { it.kind == "entry" })
            assertEquals("$status", emptyMap<String, String>(), cd.errors)
            assertTrue("$status", methoden("getClassregEvents").isNotEmpty())
        }
    }

    @Test fun webAbrufMitVerbindungsfehlerBleibtEinVerbindungsfehler() {
        val gut = abruf("max")
        config("fehler=classreg/classregevents:503")
        val acc = abruf("max", previous = gut)
        assertEquals(listOf("classreg"), acc.children[0].errors.keys.toList())
        assertEquals(gut.children[0].classreg.map { it.kind }.sorted(), acc.children[0].classreg.map { it.kind }.sorted())
        assertEquals(0, methoden("getClassregEvents").size)   // kein Rückfall bei 503
    }

    /** Web-Abruf abgewiesen (404), der Rückfall bricht ab: kein „nicht freigegeben“, die letzten Einträge bleiben. */
    @Test fun verbindungsfehlerImRpcRueckfallBleibtEinVerbindungsfehler() {
        val gut = abruf("max")
        config("classregWeb=404&fehler=getClassregEvents:abbruch")
        val acc = abruf("max", previous = gut)
        assertEquals(listOf("classreg"), acc.children[0].errors.keys.toList())
        assertTrue(acc.children[0].errors["classreg"]!!.startsWith("Keine Verbindung"))
        assertNotEquals(Rules.CLASSREG_NOT_OFFERED, acc.children[0].errors["classreg"])
        assertEquals(gut.children[0].classreg.map { it.kind }.sorted(), acc.children[0].classreg.map { it.kind }.sorted())
    }

    @Test fun webAbrufFragt60TageBisHeute() {
        abruf()
        val web = pfade("classreg/classregevents")
        assertEquals(2, web.size)   // je Kind einer
        assertEquals(listOf(60 to 0, 60 to 0), web.map { it.getInt("von") to it.getInt("bis") })
    }

    @Test fun klassenbuchUeberDenWebAbruf() {
        config("classreg=0")   // ohne JSON-RPC: die Einträge kommen trotzdem, kein „nicht freigegeben“
        val acc = abruf()
        val (max, mia) = acc.children
        assertEquals(emptyMap<String, String>(), max.errors)
        val e = max.classreg.filter { it.kind == "entry" }
        assertEquals(listOf(Triple("Hausübung vergessen", "Deutsch", ""),   // Zahlformat; zweite Zeile: ISO-Text, Kategorie statt Grund
            Triple("Mitarbeit", "Mathematik", "Sehr gute Mitarbeit bei der Gruppenarbeit")), e.map { Triple(it.title, it.subject, it.text) })
        assertTrue(e.all { it.date > 20200101 })
        assertEquals(listOf("Turnsachen vergessen" to "Sport"), mia.classreg.filter { it.kind == "entry" }.map { it.title to it.subject })
    }

    @Test fun klassenbuchNurZeilenDesKindes() {
        config("classregFremd=1")
        val titel = abruf("max").children[0].classreg.filter { it.kind == "entry" }.map { it.title }
        assertEquals(listOf("Hausübung vergessen", "Mitarbeit", "Ohne Kennung"), titel)   // fremdes Kind weg, ohne studentId bleibt
    }

    @Test fun serverVersionAusDerStartseite() {
        val acc = abruf("max")
        assertEquals("2027.5.4", acc.serverVersion)
        assertEquals("2027.5.4", CacheJson.fromJson(CacheJson.toJson(acc)).serverVersion)   // Zwischenspeicher
        for (startseite in listOf(0, 2)) {   // 404 und eine Seite ohne Version: unbekannt, kein Fehler
            config("startseite=$startseite")
            val a = abruf("max")
            assertEquals("", a.serverVersion)
            assertEquals("", a.error)
            assertEquals(emptyMap<String, String>(), a.children[0].errors)
        }
    }

    /** SI-5: eine 302 (hier auf http://, mit Version) heißt „unbekannt“; kein Fehler, ein Abruf, nie das Ziel. */
    @Test fun startseiteMitWeiterleitungWirdNichtVerfolgt() {
        config("startseite=3")
        val acc = abruf("max")
        assertEquals("", acc.serverVersion)
        assertEquals("", acc.error)
        assertEquals(emptyMap<String, String>(), acc.children[0].errors)
        assertEquals(1, verlauf.count { it.getString("path") == "/WebUntis/" })
        assertEquals(0, verlauf.count { it.getString("path").startsWith("/WebUntis/static/") })
    }

    @Test fun versionNurAusZiffern() {
        for ((html, erwartet) in listOf(
            "<script src=\"https://c.example/WebUntis/static/2027.5.4/a.js\">" to "2027.5.4",
            "static/2026.11.12/x static/2027.1.1/y" to "2026.11.12",
            "static/abc.1.2/" to "", "static/2027.5/" to "", "" to "",
            "static/2027.5.4\"><script>alert(1)</script>" to "2027.5.4"))
            assertEquals(html, erwartet, Session.VERSION_RE.find(html)?.groupValues?.get(1).orEmpty())
    }
}
