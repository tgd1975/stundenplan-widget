package de.stundenplanwidget.app.core

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import java.time.LocalDate
import java.time.LocalDateTime

/** Entspricht DayLogic und Parsing in linux/test_stundenplan.py (gleiche Fixtures). */
class RulesTest {
    companion object {
        fun res(name: String) = RulesTest::class.java.classLoader!!.getResource(name)!!.readText()

        val lessons: List<Lesson> by lazy {
            val tt = JSONObject(res("timetable.json")).getJSONArray("result")
            val raw = (0 until tt.length()).mapNotNull { Parse.lesson(tt.get(it)) }
            val tg = JSONObject(res("timegrid.json")).getJSONArray("result")
            val grid = ArrayList<TimeUnit>()
            for (i in 0 until tg.length()) {
                val d = tg.getJSONObject(i)
                val u = d.getJSONArray("timeUnits")
                for (j in 0 until u.length()) {
                    val x = u.getJSONObject(j)
                    grid += TimeUnit(d.getInt("day"), x.getString("name"), x.getInt("startTime"), x.getInt("endTime"))
                }
            }
            Rules.applyTimegrid(raw, grid)
        }
    }

    private fun at(y: Int, m: Int, d: Int, h: Int, min: Int) = Rules.pickDay(lessons, LocalDateTime.of(y, m, d, h, min))

    // ------------------------------------------------------------------ Tageslogik

    @Test fun morningShowsToday() {
        val v = at(2026, 11, 30, 7, 0)!!
        assertTrue(v.isToday); assertEquals("Heute", v.title); assertEquals(5, v.lessons.size)
    }

    @Test fun switchesAfterLastLesson() {
        assertTrue(at(2026, 11, 30, 15, 29)!!.isToday)
        val v = at(2026, 11, 30, 15, 30)!!
        assertEquals("Morgen", v.title); assertEquals(LocalDate.of(2026, 12, 1), v.date)
        assertEquals("Di, 01.12.", v.dateText)
    }

    @Test fun cancelledLastLessonDoesNotCount() {
        assertTrue(at(2026, 12, 3, 11, 19)!!.isToday)
        assertEquals("Morgen", at(2026, 12, 3, 11, 20)!!.title)
    }

    @Test fun fridayAfternoonShowsMonday() {
        val v = at(2026, 12, 4, 12, 25)!!
        assertEquals("Montag", v.title); assertEquals(LocalDate.of(2026, 12, 7), v.date)
        assertEquals("Montag", at(2026, 12, 5, 9, 0)!!.title)
    }

    @Test fun nothingAfterRange() = assertNull(at(2026, 12, 13, 9, 0))

    @Test fun mergesDoubleLessonsAndMarksChanges() {
        val mo = at(2026, 11, 30, 7, 0)!!.lessons
        assertEquals("1", mo[0].periodFrom); assertEquals("2", mo[0].periodTo)
        assertEquals(800, mo[0].start); assertEquals(930, mo[0].end)
        assertEquals(71, mo[0].classId); assertEquals("8b", mo[0].className)
        assertTrue(mo[1].cancelled); assertTrue(mo[1].info.contains("Fortbildung"))
        assertTrue(mo[2].roomChanged); assertEquals("101", mo[2].roomOrg)
        val di = at(2026, 12, 1, 7, 0)!!.lessons
        // Physik 2.+3. Stunde über die große Pause zusammengefasst
        assertEquals("Physik", di[1].subjectLong); assertEquals(845, di[1].start); assertEquals(1035, di[1].end)
        assertTrue(di[1].teacherChanged); assertEquals("WEB", di[1].teacherOrg)
        // Mittagspause (50 min) trennt dagegen
        assertFalse(Rules.merge(listOf(Lesson(20261130, 1225, 1310, "M"), Lesson(20261130, 1400, 1445, "M"))).size == 1)
    }

    @Test fun nextChangeIsNextBoundary() {
        assertEquals(LocalDateTime.of(2026, 11, 30, 9, 30), Rules.nextChange(lessons, LocalDateTime.of(2026, 11, 30, 9, 0)))
        assertEquals(LocalDateTime.of(2026, 12, 1, 0, 0), Rules.nextChange(lessons, LocalDateTime.of(2026, 11, 30, 16, 0)))
    }

    @Test fun mostCommonClass() {
        assertEquals(71 to "8b", Rules.mostCommonClass(lessons))
        assertEquals(0 to "", Rules.mostCommonClass(emptyList()))
    }

    // ------------------------------------------------------------------ Parser

    @Test fun datesAndTimes() {
        for (v in listOf<Any>(20261207, "20261207", "2026-12-07", "2026-12-07T08:00", "2026-12-07T08:00:00+01:00"))
            assertEquals(v.toString(), 20261207, Parse.date(v))
        assertEquals(0, Parse.date(null)); assertEquals(0, Parse.date(JSONObject.NULL)); assertEquals(0, Parse.date(12))
        for ((v, want) in listOf<Pair<Any, Int>>(745 to 745, "0745" to 745, "07:45" to 745, "2026-12-07T07:45" to 745))
            assertEquals(want, Parse.time(v))
        assertEquals(0, Parse.time("abc"))
    }

    @Test fun html() {
        assertEquals("Wegen der Lehrerkonferenz ist frei.", Parse.stripHtml("<p>Wegen der <b>Lehrerkonferenz</b> ist frei.</p>"))
        assertEquals("a & b\nÄpfel – x", Parse.stripHtml("a &amp; b<br/>&Auml;pfel &ndash;   x"))
        assertEquals("&unknown; <b>", Parse.stripHtml("&unknown; &lt;b&gt;"))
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

    @Test fun dayLabels() {
        val today = LocalDate.of(2026, 12, 7)
        assertEquals("heute", Rules.dayLabel(20261207, today)); assertEquals("morgen", Rules.dayLabel(20261208, today))
        assertEquals("gestern", Rules.dayLabel(20261206, today)); assertEquals("Mi 09.12.", Rules.dayLabel(20261209, today))
        assertEquals("", Rules.dayLabel(0, today))
        assertEquals("abc…", Rules.cut("abcdef", 4)); assertEquals("ab", Rules.cut("ab", 4))
    }

    // ------------------------------------------------------------------ Listen und Übersicht

    @Test fun listViewsOrder() {
        val today = LocalDate.of(2026, 12, 7)
        val hw = listOf(Homework(1, "M", 20261210), Homework(2, "D", 20261208, completed = true),
            Homework(3, "E", 20261208), Homework(4, "BIO", 20261201))
        assertEquals(listOf(3L, 1L, 2L), Rules.homeworkView(hw, today).map { it.id })
        val ex = listOf(Exam(1, 20261210, 950), Exam(2, 20261210, 800), Exam(3, 20261204))
        assertEquals(listOf(2L, 1L), Rules.examsView(ex, today).map { it.id })
        val cr = listOf(ClassregItem("entry", 20261201), ClassregItem("absence", 20261204, 800),
            ClassregItem("late", 20261204, 1000), ClassregItem("entry", 20261001))
        assertEquals(listOf(20261201), Rules.classregView(cr, today).map { it.date })
        assertEquals(listOf(1000, 800), Rules.classregView(cr, today, entries = false).map { it.start })
    }

    @Test fun overviewOrder() {
        val cd = ChildData(Child(1, "Max Muster"),
            lessons = listOf(Lesson(20261207, 800, 845, "M", "Mathe", code = "cancelled", periodFrom = "1", periodTo = "1"),
                Lesson(20261207, 845, 930, "D", "Deutsch")),
            exams = listOf(Exam(1, 20261209, 800, 930, "Mathe", "Schularbeit")),
            homework = listOf(Homework(1, "Englisch", 20261208, text = "Vokabeln"), Homework(2, "Bio", 20261208, completed = true)),
            classreg = listOf(ClassregItem("entry", 20261204, title = "Hausübung vergessen", subject = "Deutsch")))
        val msgs = listOf(Message(1, "message", 20261206, subject = "Elternabend", unread = true),
            Message(2, "message", 20261201, subject = "alt", unread = false))
        val items = Rules.overview(listOf(cd), msgs, LocalDateTime.of(2026, 12, 7, 7, 0))
        assertEquals(listOf("message", "cancel", "homework", "exam", "entry"), items.map { it.kind })
        assertEquals("Klassenbucheintrag", items.last().title)
        assertTrue(items[1].title.contains("1. Std"))
        assertEquals("", items[1].child)
        // nach Stundenende ist der Entfall heute vorbei
        assertFalse(Rules.overview(listOf(cd), msgs, LocalDateTime.of(2026, 12, 7, 8, 45)).any { it.kind == "cancel" })
    }

    @Test fun overviewWithSeveralChildrenNamesThem() {
        val a = ChildData(Child(1, "Max Muster"), homework = listOf(Homework(1, "Englisch", 20261208, text = "Vokabeln")))
        val b = ChildData(Child(2, "Mia Muster"), exams = listOf(Exam(1, 20261208, 800, 0, "Deutsch", "")))
        val items = Rules.overview(listOf(a, b), listOf(Message(5, "news", 0, subject = "Schulfrei", preview = "x")),
            LocalDateTime.of(2026, 12, 7, 7, 0))
        assertEquals(listOf("news", "exam", "homework"), items.map { it.kind })
        assertEquals(listOf("", "Mia", "Max"), items.map { it.child })
        assertEquals("Test Deutsch", items[1].title); assertEquals("morgen, 08:00", items[1].detail)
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
        val before = Untis.allowLocalHttp
        try {
            for (local in listOf(false, true)) {   // auch mit Mock-Schalter nur der eigene Rechner
                Untis.allowLocalHttp = local
                for (server in listOf("http://${MockDaten.server}", "HTTP://${MockDaten.server}", "ftp://${MockDaten.server}",
                        "http://127.0.0.1@${MockDaten.server}", "http://192.168.0.2:8765")) {
                    try { Session(server, "gym-musterstadt"); fail(server) } catch (e: UntisException) { assertTrue(server, "https://" in e.message!!) }
                    try { Untis.http("POST", "$server/x", emptyMap()); fail(server) } catch (e: UntisException) { assertEquals(0, e.code) }
                    assertEquals("", Untis.webUrl(server, "gym-musterstadt"))
                }
            }
            Untis.allowLocalHttp = false
            try { Session("http://10.0.2.2:8765", "gym-musterstadt"); fail() } catch (_: UntisException) { }
            assertEquals("https://${MockDaten.server}", Session(MockDaten.server, "gym-musterstadt").base)
        } finally {
            Untis.allowLocalHttp = before
        }
    }

    /** SI-2: ohne Passwort wird nicht angemeldet. */
    @Test fun noLoginWithoutPassword() {
        try { Session(MockDaten.server, "gym-musterstadt").login("max", ""); fail() }
        catch (e: UntisException) { assertTrue("Kein Passwort" in e.message!!) }
    }

    @Test fun urlParsing() {
        assertEquals("https://${MockDaten.server}", Untis.normalizeServer("https://${MockDaten.server}/WebUntis/?school=x#/basic/login"))
        assertEquals("https://${MockDaten.server}", Untis.normalizeServer(MockDaten.server))
        assertEquals("http://127.0.0.1:8765", Untis.normalizeServer("http://127.0.0.1:8765/"))
        assertEquals("", Untis.normalizeServer("  "))
        val coded = MockDaten.schuleBindestrich.replace(" ", "+").replace("-", "%2D")   // wie ein Browser Leerzeichen und Strich schreibt
        assertEquals(MockDaten.schuleBindestrich, Untis.schoolFromUrl("https://${MockDaten.server}/WebUntis/?school=$coded#/basic/login"))
        assertEquals("", Untis.schoolFromUrl(MockDaten.server))
        assertEquals("https://${MockDaten.server2}/WebUntis/?school=${MockDaten.schuleLeerzeichen.replace(" ", "%20")}",
            Untis.webUrl(MockDaten.server2, MockDaten.schuleLeerzeichen))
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
            "✓ 1 Mitteilung/Nachricht\n\n⚠ Dies ist ein Fehler", Rules.connectionReport(data))
        assertEquals("Verbindung OK.\n\nMitteilungen nicht verfügbar – Keine Berechtigung.",
            Rules.connectionReport(AccountData(messagesError = "Keine Berechtigung.")))
    }

    /** Gesperrte Bereiche stehen in der Reihenfolge der Reiter, nicht des Eintragens; Unbekanntes danach. */
    @Test fun lockedSectionsFollowTheTabs() {
        val kid = ChildData(Child(1, "Max Muster", 71, "8b"), errors = linkedMapOf("absences" to "A.", "zeug" to "Z.", "homework" to "H."))
        assertTrue(Rules.connectionReport(AccountData(listOf(kid))).contains("\n   nicht verfügbar – Hausübungen: H.; Abwesenheiten: A.; zeug: Z.\n"))
    }

    /** Ohne Klasse steht im Verbindungstest „Klasse ?“ (wie test_klasse_unbekannt unter Linux). */
    @Test fun summaryWithoutClassName() {
        assertTrue(Rules.childSummary(ChildData(Child(1, "Max Muster"))).startsWith("Max Muster (Klasse ?): 0 Stunden"))
        assertTrue(Rules.childSummary(ChildData(Child(1234, "Max Muster", 71, "8b"))).startsWith("Max Muster (8b): "))
    }

    /** Sammelwidget als Liste – dasselbe Beispiel wie list_cut in linux/test_stundenplan.py. */
    @Test fun listCutRule() {
        assertEquals(8 to 0, Rules.listCut("timetable", 8))
        assertEquals(3 to 2, Rules.listCut("homework", 5))
        assertEquals(3 to 0, Rules.listCut("exams", 3))
        assertEquals(2 to 0, Rules.listCut("classreg", 2))
        assertEquals(3 to 1, Rules.listCut("messages", 4))
        assertEquals(0 to 0, Rules.listCut("absences", 0))
        assertEquals("+ 2 weitere", Rules.moreText(2))
    }
}
