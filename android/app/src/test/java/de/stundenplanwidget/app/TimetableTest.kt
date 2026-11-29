package de.stundenplanwidget.app

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.time.LocalDate
import java.time.LocalDateTime

class TimetableTest {
    private fun res(name: String) = javaClass.classLoader!!.getResource(name)!!.readText()

    private val lessons: List<Lesson> by lazy {
        val tt = JSONObject(res("timetable.json")).getJSONArray("result")
        val raw = (0 until tt.length()).mapNotNull { UntisClient.parseLesson(tt.getJSONObject(it)) }
        val tg = JSONObject(res("timegrid.json")).getJSONArray("result")
        val grid = ArrayList<TimeUnit>()
        for (i in 0 until tg.length()) {
            val d = tg.getJSONObject(i)
            val u: JSONArray = d.getJSONArray("timeUnits")
            for (j in 0 until u.length()) {
                val x = u.getJSONObject(j)
                grid += TimeUnit(d.getInt("day"), x.getString("name"), x.getInt("startTime"), x.getInt("endTime"))
            }
        }
        Timetable.applyTimegrid(raw, grid)
    }

    private fun at(y: Int, m: Int, d: Int, h: Int, min: Int) = Timetable.pickDay(lessons, LocalDateTime.of(y, m, d, h, min))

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
        assertTrue(mo[1].cancelled); assertTrue(mo[1].info.contains("Fortbildung"))
        assertTrue(mo[2].roomChanged); assertEquals("101", mo[2].roomOrg)
        val di = at(2026, 12, 1, 7, 0)!!.lessons
        // Physik 2.+3. Stunde über die große Pause zusammengefasst
        assertEquals("Physik", di[1].subjectLong); assertEquals(845, di[1].start); assertEquals(1035, di[1].end)
        assertTrue(di[1].teacherChanged); assertEquals("WEB", di[1].teacherOrg)
        // Mittagspause (50 min) trennt dagegen
        assertFalse(Timetable.merge(listOf(
            Lesson(20261130, 1225, 1310, "M"), Lesson(20261130, 1400, 1445, "M"))).size == 1)
    }

    @Test fun nextChangeIsNextBoundary() {
        val n = Timetable.nextChange(lessons, LocalDateTime.of(2026, 11, 30, 9, 0))
        assertEquals(LocalDateTime.of(2026, 11, 30, 9, 30), n)
        assertEquals(LocalDateTime.of(2026, 12, 1, 0, 0), Timetable.nextChange(lessons, LocalDateTime.of(2026, 11, 30, 16, 0)))
    }

    @Test fun cacheRoundTrip() {
        val l = lessons.first { it.roomChanged }
        assertEquals(l, Lesson.fromJson(JSONObject(l.toJson().toString())))
    }

    @Test fun urlParsing() {
        assertEquals("https://nessa.webuntis.com", UntisClient.normalizeServer("https://nessa.webuntis.com/WebUntis/?school=x#/basic/login"))
        assertEquals("https://nessa.webuntis.com", UntisClient.normalizeServer("nessa.webuntis.com"))
        assertEquals("http://127.0.0.1:8765", UntisClient.normalizeServer("http://127.0.0.1:8765/"))
        assertEquals("gym abc-x", UntisClient.schoolFromUrl("https://nessa.webuntis.com/WebUntis/?school=gym+abc%2Dx#/basic/login"))
        assertEquals("", UntisClient.schoolFromUrl("nessa.webuntis.com"))
    }

    /** Läuft nur, wenn der Mock-Server erreichbar ist: -Duntis.mock=http://127.0.0.1:8765 */
    @Test fun againstMockServer() {
        val mock = System.getProperty("untis.mock")
        assumeTrue(!mock.isNullOrEmpty())
        val cfg = Config(server = mock!!, school = "gym-musterstadt", user = "max", password = "geheim")
        val list = Repository.fetch(cfg, LocalDate.of(2026, 11, 30))
        assertEquals(60, list.size)
        assertTrue(list.all { it.periodFrom.isNotEmpty() })
        try { Repository.fetch(cfg.copy(password = "x")); throw AssertionError() } catch (e: UntisException) { assertEquals(-8504, e.code) }
        try { Repository.fetch(cfg.copy(school = "nix")); throw AssertionError() } catch (e: UntisException) { assertEquals(-8500, e.code) }
        UntisClient.searchUrls = listOf("$mock/schoolquery2")
        assertEquals("gym-musterstadt", UntisClient.searchSchools("muster").single().loginName)
        try { UntisClient.searchSchools("ab"); throw AssertionError() } catch (e: UntisException) { assertEquals(-6003, e.code) }
    }
}
