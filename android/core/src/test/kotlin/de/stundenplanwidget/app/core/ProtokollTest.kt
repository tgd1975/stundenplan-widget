package de.stundenplanwidget.app.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * SI-7 für Protokolle (Fehlerbericht crash.txt, Logcat): nur feste Texte, Typ und Aufrufe – keine Namen, Schule,
 * Server oder Meldungen von Ausnahmen; dazu die Einzahl im Verbindungstest. Was nur im Quelltext der App steht
 * (kein Log-Aufruf, Sicherungen aus), prüft QuellenTest in :app.
 */
class ProtokollTest {
    private val geheim = "Max Muster eltern@gym-musterstadt ${Faelle.Fiktiv.server} 8b /data/user/0/de.stundenplanwidget.app/files/Max"
    private val tabu = listOf("Max", "Muster", "eltern", "gym-musterstadt", Faelle.Fiktiv.server, "8b", "/data/user")

    private fun inner(): Throwable =
        try { throw IllegalStateException(geheim) } catch (e: IllegalStateException) { RuntimeException("außen $geheim", e) }

    @Test fun reportNamesTypeAndCallsButNeverTheMessage() {
        val text = try { throw IllegalStateException(geheim) } catch (e: Exception) { ErrorReport.describe(e) }
        assertTrue(text, text.startsWith("java.lang.IllegalStateException\n"))
        assertTrue(text, "ProtokollTest" in text)   // eigene Aufrufe stehen drin
        for (w in tabu) assertFalse("$w in: $text", w in text)
    }

    @Test fun reportFollowsTheCauseWithoutItsMessage() {
        val text = ErrorReport.describe(inner())
        assertTrue(text, "Caused by: java.lang.IllegalStateException" in text)
        for (w in tabu + "außen") assertFalse("$w in: $text", w in text)
    }

    @Test fun untisExceptionShowsOnlyItsFixedText() {
        val e = UntisException(-8504, "Falsches Passwort für eltern bei gym-musterstadt", "Benutzername oder Passwort falsch.")
        val text = ErrorReport.describe(e)
        assertTrue(text, text.startsWith("de.stundenplanwidget.app.core.UntisException (-8504: Benutzername oder Passwort falsch.)\n"))
        for (w in tabu) assertFalse("$w in: $text", w in text)
    }

    @Test fun systemGetsOnlyTypeAndStackNotTheMessage() {
        val e = inner()
        val s = ErrorReport.sanitized(e)
        val full = s.stackTraceToString()
        assertEquals("java.lang.RuntimeException", s.javaClass.superclass?.name)
        assertTrue(full, "java.lang.RuntimeException" in full)   // Typ des Originals
        assertTrue(full, "ProtokollTest" in full)                // Stapel des Originals
        assertEquals(null, s.cause)
        for (w in tabu + "außen") assertFalse("$w in: $full", w in full)
        val untis = ErrorReport.sanitized(UntisException(-8504, "Falsches Passwort für eltern", "Benutzername oder Passwort falsch."))
        assertTrue(untis.message!!, "Benutzername oder Passwort falsch." in untis.message!!)
        assertFalse(untis.message!!, "eltern" in untis.message!!)
    }

    @Test fun singularForExactlyOne() {
        fun kid(l: Int, h: Int, e: Int, entries: Int, abs: Int) = ChildData(
            Child(1235, "Mia Muster", 52, "5a"),
            lessons = List(l) { Lesson(20261207, 800, 845) },
            homework = List(h) { Homework(it.toLong(), "D", 20261208) },
            exams = List(e) { Exam(it.toLong(), 20261208) },
            classreg = List(entries) { ClassregItem("entry", 20261207) } + List(abs) { ClassregItem("absence", 20261207) },
        )
        assertEquals("Mia Muster (5a): 1 Stunde, 1 Hausübung, 1 Test, 1 Klassenbucheintrag, 1 Abwesenheit", Rules.childSummary(kid(1, 1, 1, 1, 1)))
        assertEquals("Mia Muster (5a): 0 Stunden, 2 Hausübungen, 3 Tests, 0 Klassenbucheinträge, 2 Abwesenheiten", Rules.childSummary(kid(0, 2, 3, 0, 2)))
        assertEquals(listOf("0 Mitteilungen/Nachrichten", "1 Mitteilung/Nachricht", "2 Mitteilungen/Nachrichten"), listOf(0, 1, 2).map { Rules.messagesSummary(it) })
    }
}
