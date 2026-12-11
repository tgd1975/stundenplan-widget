package de.stundenplanwidget.app.core

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import java.time.LocalDateTime

/**
 * Was die gemeinsamen Fälle (gemeinsam/faelle/) nicht abdecken, weil es nur diese Umsetzung betrifft: Zwischenspeicher,
 * Adressen und Anmeldung, der Text des Verbindungstests, org.json auf Android. Die Regeln selbst stehen in
 * FaelleRegelnTest, FaelleAuslesenTest und FaelleFesteTest.
 */
class RulesTest {
    private val lessons: List<Lesson> by lazy { Faelle.webuntisStunden() }

    @Test fun nextBoundaryIsNextBoundary() {
        assertEquals(LocalDateTime.of(2026, 11, 30, 9, 30), Rules.nextBoundary(lessons, LocalDateTime.of(2026, 11, 30, 9, 0)))
        assertEquals(LocalDateTime.of(2026, 12, 1, 0, 0), Rules.nextBoundary(lessons, LocalDateTime.of(2026, 11, 30, 16, 0)))
    }

    @Test fun mostCommonClass() {
        assertEquals(71 to "8b", Rules.mostCommonClass(lessons))
        assertEquals(0 to "", Rules.mostCommonClass(emptyList()))
    }

    @Test fun parseNullsLikePython() {
        // JSON-null muss wie fehlend behandelt werden (Androids optString lieferte "null")
        val h = Parse.homework(JSONObject("""{"id":3,"dueDate":"2026-12-08","homework":null,"text":"Lesen","remark":null,"subject":{"name":null,"longName":"Deutsch"}}"""))!!
        assertEquals("Lesen", h.text); assertEquals("", h.remark); assertEquals("Deutsch", h.subject); assertEquals(20261208, h.dueDate)
        assertNull(Parse.homework(JSONObject("""{"id":4,"dueDate":null}""")))
        val a = Parse.absence(JSONObject("""{"startDate":20261201,"reason":"Verspätung","isExcused":false,"excuseStatus":null}"""))!!
        assertEquals("late", a.kind); assertEquals("offen", a.status); assertEquals(false, a.excused)
        val b = Parse.absence(JSONObject("""{"startDate":20261201,"reason":"","isExcused":null}"""))!!
        assertEquals("absence", b.kind); assertEquals("Abwesenheit", b.title); assertEquals("", b.status); assertNull(b.excused)
        val e = Parse.examRest(JSONObject("""{"examId":7,"examStart":"2026-12-09T08:00","examEnd":"2026-12-09T09:30",
            "subject":{"longName":"Mathematik"},"examType":{"displayName":"Schularbeit"},"rooms":[{"shortName":"101"},{"displayName":"PH2"}],
            "teachers":[{"displayName":"Müller"}],"examText":"<b>Brüche</b>"}"""))
        assertEquals(Exam(7, 20261209, 800, 930, "Mathematik", "Schularbeit", "", "Brüche", "101, PH2", "Müller"), e)
        val l = Parse.examLegacy(JSONObject("""{"id":8,"examDate":20261210,"startTime":950,"endTime":1035,"subject":"Deutsch","examType":"Test","rooms":["012"],"teachers":["SCH","HOF"]}"""))
        assertEquals(Exam(8, 20261210, 950, 1035, "Deutsch", "Test", "", "", "012", "SCH, HOF"), l)
    }

    @Test fun lessonWithoutSubjectUsesText() {
        val l = Parse.lesson(JSONObject("""{"date":20261207,"startTime":800,"endTime":845,"lstext":"Wandertag","su":[],"code":null}"""))!!
        assertEquals("Wandertag", l.subject); assertEquals("", l.info); assertEquals("", l.code)
        assertNull(Parse.lesson(JSONObject("""{"date":0}""")))
    }

    @Test fun cacheRoundTrip() {
        val l = lessons.first { it.roomChanged }
        assertEquals(l, CacheJson.lesson(JSONObject(CacheJson.lesson(l).toString())))
        val acc = AccountData(
            children = listOf(ChildData(Child(1234, "Max Muster", 71, "8b"), lessons.take(3),
                listOf(Homework(1, "M", 20261208, 20261201, "Text", "Bem.", true)),
                listOf(Exam(2, 20261209, 800, 930, "Mathe", "SA", "SA Mathe", "Brüche", "101", "MUE")),
                listOf(ClassregItem("absence", 20261201, 800, 845, 20261201, "Krankheit", "", "", "offen", false),
                    ClassregItem("entry", 20261202, title = "Mitarbeit")),
                mapOf("homework" to "Keine Berechtigung"))),
            messages = listOf(Message(31, "message", 20261205, 1015, "Elternabend", "Schmidt", "Liebe Eltern", true)),
            messagesError = "", fetchedAt = 1_765_000_000_000, error = "Fehler", errorCode = -8504,
        )
        assertEquals(acc, CacheJson.fromJson(JSONObject(CacheJson.toJson(acc).toString())))
        assertTrue(acc.credentialsRejected)
    }

    /** SI-5: http:// wird abgelehnt. */
    @Test fun httpIsRejected() {
        val before = Http.allowLocalHttp
        try {
            for (local in listOf(false, true)) {   // auch mit Mock-Schalter nur der eigene Rechner
                Http.allowLocalHttp = local
                for (server in listOf("http://${Faelle.Fiktiv.server}", "HTTP://${Faelle.Fiktiv.server}", "ftp://${Faelle.Fiktiv.server}",
                        "http://127.0.0.1@${Faelle.Fiktiv.server}", "http://192.168.0.2:8765")) {
                    try { Session(server, "gym-musterstadt"); fail(server) } catch (e: UntisException) { assertTrue(server, "https://" in e.message!!) }
                    try { Http.http("POST", "$server/x", emptyMap()); fail(server) } catch (e: UntisException) { assertEquals(0, e.code) }
                    assertEquals("", Http.webUrl(server, "gym-musterstadt"))
                }
            }
            Http.allowLocalHttp = false
            try { Session("http://10.0.2.2:8765", "gym-musterstadt"); fail() } catch (_: UntisException) { }
            assertEquals("https://${Faelle.Fiktiv.server}", Session(Faelle.Fiktiv.server, "gym-musterstadt").base)
        } finally {
            Http.allowLocalHttp = before
        }
    }

    /** SI-2: ohne Passwort wird nicht angemeldet. */
    @Test fun noLoginWithoutPassword() {
        try { Session(Faelle.Fiktiv.server, "gym-musterstadt").login("max", ""); fail() }
        catch (e: UntisException) { assertTrue("Kein Passwort" in e.message!!) }
    }

    @Test fun urlParsing() {
        assertEquals("https://${Faelle.Fiktiv.server}", Http.normalizeServer("https://${Faelle.Fiktiv.server}/WebUntis/?school=x#/basic/login"))
        assertEquals("https://${Faelle.Fiktiv.server}", Http.normalizeServer(Faelle.Fiktiv.server))
        assertEquals("http://127.0.0.1:8765", Http.normalizeServer("http://127.0.0.1:8765/"))
        assertEquals("", Http.normalizeServer("  "))
        val coded = Faelle.Fiktiv.schuleBindestrich.replace(" ", "+").replace("-", "%2D")   // wie ein Browser Leerzeichen und Strich schreibt
        assertEquals(Faelle.Fiktiv.schuleBindestrich, Http.schoolFromUrl("https://${Faelle.Fiktiv.server}/WebUntis/?school=$coded#/basic/login"))
        assertEquals("", Http.schoolFromUrl(Faelle.Fiktiv.server))
        assertEquals("https://${Faelle.Fiktiv.server2}/WebUntis/?school=${Faelle.Fiktiv.schuleLeerzeichen.replace(" ", "%20")}",
            Http.webUrl(Faelle.Fiktiv.server2, Faelle.Fiktiv.schuleLeerzeichen))
    }

    /** Ganzer Text des Verbindungstests, Zeichen für Zeichen wie linux/test_stundenplan.py test_fenstertext_wie_auf_den_anderen_plattformen. */
    @Test fun connectionReportLooksLikeOnTheOtherPlatforms() {
        val kid = ChildData(Child(1235, "Mia Muster", 52, "5a"),
            lessons = List(2) { Lesson(20261207, 800, 845) }, homework = listOf(Homework(1, "D", 20261208)),
            classreg = listOf(ClassregItem("entry", 20261207)),
            errors = mapOf("absences" to "Keine Berechtigung (von der Schule nicht freigegeben)."))
        val data = AccountData(listOf(kid), listOf(Message(1, "message", 20261207)), error = "Dies ist ein Fehler")
        assertEquals("Verbindung OK.\n\n" +
            "✓ Mia Muster (5a): 2 Stunden, 1 Hausübung, 0 Tests, 1 Klassenbucheintrag, 0 Abwesenheiten\n" +
            "   nicht verfügbar – Abwesenheiten: Keine Berechtigung (von der Schule nicht freigegeben).\n\n" +
            "✓ 1 Mitteilung/Nachricht\n\nWebUntis-Version: unbekannt\n\n⚠ Dies ist ein Fehler", Rules.connectionReport(data))
        assertEquals("Verbindung OK.\n\nMitteilungen nicht verfügbar – Keine Berechtigung.\n\nWebUntis-Version: 2027.5.4",
            Rules.connectionReport(AccountData(messagesError = "Keine Berechtigung.", serverVersion = "2027.5.4")))
    }

    /** Gesperrte Bereiche stehen in der Reihenfolge der Bereiche, nicht des Eintragens; Unbekanntes danach. */
    @Test fun lockedSectionsFollowTheSectionOrder() {
        val kid = ChildData(Child(1, "Max Muster", 71, "8b"), errors = linkedMapOf("absences" to "A.", "zeug" to "Z.", "homework" to "H."))
        assertTrue(Rules.connectionReport(AccountData(listOf(kid))).contains("\n   nicht verfügbar – Hausübungen: H.; Abwesenheiten: A.; zeug: Z.\n"))
    }

    /** Ohne Klasse steht im Verbindungstest „Klasse ?“ (wie test_klasse_unbekannt unter Linux). */
    @Test fun summaryWithoutClassName() {
        assertTrue(Rules.childSummary(ChildData(Child(1, "Max Muster"))).startsWith("Max Muster (Klasse ?): 0 Stunden"))
        assertTrue(Rules.childSummary(ChildData(Child(1234, "Max Muster", 71, "8b"))).startsWith("Max Muster (8b): "))
    }
}
