package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import java.net.URL
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalDateTime

/**
 * Gegen tools/mock_untis.py (entspricht AgainstMock in linux/test_stundenplan.py).
 * Läuft nur mit -Duntis.mock=http://127.0.0.1:8765 (Gradle: ./gradlew test -Duntis.mock=…).
 */
class MockServerTest {
    private val mock: String = System.getProperty("untis.mock").orEmpty()
    private val school = "gym-musterstadt"

    private fun get(path: String) = URL(mock + path).readText()

    /** Der Mock hat Weihnachtsferien (23.12.2026–6.1.2027); Stunden nur, wenn im Zeitraum ein Schultag liegt. */
    private fun expectLessons(today: LocalDate = LocalDate.now()) = (0L..13L).map { today.plusDays(it) }.any {
        it.dayOfWeek != DayOfWeek.SATURDAY && it.dayOfWeek != DayOfWeek.SUNDAY &&
            (it.isBefore(LocalDate.of(2026, 12, 23)) || it.isAfter(LocalDate.of(2027, 1, 6)))
    }

    @Before fun setUp() {
        assumeTrue("Mock-Server nicht angegeben", mock.isNotEmpty())
        Untis.allowLocalHttp = true   // nur in den Tests: Mock-Server auf diesem Rechner (SI-5)
        get("/_config?examsRest=200")
    }

    @Test fun studentAccount() {
        val acc = Untis.fetchAccount(mock, school, "max", "geheim")
        assertEquals(1, acc.children.size)
        val cd = acc.children[0]
        assertEquals(1234, cd.child.id); assertEquals("Max Muster", cd.child.name)
        assertEquals(emptyMap<String, String>(), cd.errors)
        assertTrue(cd.lessons.all { it.periodFrom.isNotEmpty() })
        if (expectLessons()) {
            assertTrue(cd.lessons.isNotEmpty())
            assertEquals(71, cd.child.classId); assertEquals("8b", cd.child.className)
        }
        assertEquals(4, cd.homework.size); assertEquals(1, cd.homework.count { it.completed })
        assertEquals(2, cd.exams.size); assertEquals("Mathematik", cd.exams[0].subject)
        assertEquals(setOf("absence", "late", "entry"), cd.classreg.map { it.kind }.toSet())
        assertEquals(setOf("news", "message"), acc.messages.map { it.kind }.toSet())
        assertEquals("Schulfrei am Freitag", acc.messages.first { it.kind == "news" }.subject)
        assertEquals("Wegen der Lehrerkonferenz ist am Freitag schulfrei.", acc.messages.first { it.kind == "news" }.preview)
        assertEquals("", acc.error); assertEquals("", acc.messagesError); assertTrue(acc.fetchedAt > 0)
        // REST mit Bearer-Token und Tenant-Id, User-Agent gesetzt
        val log = JSONArray(get("/_log"))
        val rest = (0 until log.length()).map { log.getJSONObject(it) }
            .filter { "/api/rest/" in it.getString("path") && !it.getString("path").endsWith("app/data") }
        assertTrue(rest.isNotEmpty())
        for (x in rest.takeLast(4)) {
            assertEquals("4711", x.optString("tenant")); assertTrue(x.optString("auth").startsWith("Bearer "))
            assertTrue(x.optString("cookie").contains("JSESSIONID=")); assertTrue(x.optString("ua").contains("StundenplanWidget"))
        }
    }

    @Test fun parentAccountTwoChildren() {
        val acc = Untis.fetchAccount(mock, school, "eltern", "geheim")
        assertEquals(listOf("Max Muster", "Mia Muster"), acc.children.map { it.child.name })
        val mia = acc.children[1]
        if (expectLessons()) {
            assertEquals(52, mia.child.classId); assertEquals("5a", mia.child.className)
            assertEquals(2, mia.homework.size)            // nur Mias Klasse
        }
        assertEquals(listOf("Deutsch"), mia.exams.map { it.subject })
        assertEquals(listOf("entry"), mia.classreg.map { it.kind })
        assertTrue(mia.lessons.all { it.className == "5a" })
        assertEquals(emptyMap<String, String>(), mia.errors)
    }

    @Test fun examFallbackToLegacy() {
        get("/_config?examsRest=403")
        val acc = try { Untis.fetchAccount(mock, school, "eltern", "geheim") } finally { get("/_config?examsRest=200") }
        assertEquals(listOf("Deutsch"), acc.children[1].exams.map { it.subject })
        assertEquals(2, acc.children[0].exams.size)
        assertFalse("exams" in acc.children[0].errors)
        assertEquals("Mathematik", acc.children[0].exams.minByOrNull { it.date }!!.subject)
    }

    @Test fun classregMethodMissing() {
        get("/_config?classreg=0")
        val acc = try { Untis.fetchAccount(mock, school, "eltern", "geheim") } finally { get("/_config?classreg=1") }
        val max = acc.children[0]
        assertEquals(Rules.CLASSREG_NOT_OFFERED, max.errors["classreg"])
        assertTrue(max.classreg.any { it.kind == "absence" })   // Abwesenheiten kommen trotzdem
        assertFalse("absences" in max.errors)
    }

    @Test fun badLoginAndSchool() {
        try { Untis.fetchAccount(mock, school, "eltern", "falsch"); fail() } catch (e: UntisException) { assertEquals(-8504, e.code) }
        try { Untis.fetchAccount(mock, "nix", "eltern", "geheim"); fail() } catch (e: UntisException) { assertEquals(-8500, e.code) }
        try { Untis.fetchAccount("http://127.0.0.1:1", school, "max", "geheim"); fail() } catch (e: UntisException) { assertEquals(0, e.code) }
    }

    @Test fun schoolSearch() {
        assertEquals("gym-musterstadt", Untis.searchSchools("muster", listOf("$mock/schoolquery2")).first().loginName)
        try { Untis.searchSchools("ab", listOf("$mock/schoolquery2")); fail() } catch (e: UntisException) { assertEquals(-6003, e.code) }
    }

    /** Alle sechs Widget-Arten mit echten (Mock-)Daten, entspricht test_cli_render_all_widgets. */
    @Test fun renderAllWidgets() {
        val acc = Untis.fetchAccount(mock, school, "eltern", "geheim")
        val data = CacheJson.fromJson(CacheJson.toJson(acc))   // über den Zwischenspeicher
        assertEquals(acc, data)
        val accounts = listOf(AccountView("a1", "eltern", data))
        val now = LocalDateTime.now()
        for (kind in WidgetKind.values()) {
            for (kid in listOf("alle", "mia", "1234", "a1:1235")) {
                val s = Present.screen(kind, accounts, emptyMap(), Display(), WidgetSpec(kid), now)
                assertTrue("$kind/$kid", s.title.isNotEmpty())
                assertTrue("$kind/$kid", s.rows.isNotEmpty() || s.empty.isNotEmpty())
                assertFalse("$kind/$kid", s.empty.contains("nicht gefunden"))
                assertEquals("$kind/$kid", "", s.error)
            }
        }
        assertEquals("Mia Muster", Present.screen(WidgetKind.HOMEWORK, accounts, emptyMap(), Display(), WidgetSpec("mia"), now).kidName)
        val ov = Present.screen(WidgetKind.OVERVIEW, accounts, emptyMap(), Display(), WidgetSpec(), now)
        assertTrue(ov.rows.any { "Elternabend" in it.title }); assertTrue(ov.rows.any { "Schulfrei" in it.title })
        assertEquals("Max, Mia", ov.kidName)
        val kids = Present.selectKids(Present.allKids(accounts, emptyMap()), "alle")
        assertEquals(listOf("Max", "Mia"), kids.map { it.firstName })
        assertEquals(2, Present.selectKids(Present.allKids(accounts, emptyMap()), "Muster").size)
        val combined = Present.screen(WidgetKind.COMBINED, accounts, emptyMap(), Display(), WidgetSpec(index = 1, section = "homework", layout = WidgetSpec.TABS), now)
        assertEquals("Mia Muster", combined.kidName); assertEquals("2/2", combined.kidPos); assertEquals("homework", combined.section)
    }
}
