package de.stundenplanwidget.app.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDateTime
import java.time.ZoneId

/** Abrufplan (RFB-40): der Schutz vor der Kontosperre und die Pause nach einem Fehler – reine Funktionen, ohne Android. */
class RefreshTest {
    private val zone = ZoneId.of("Europe/Vienna")
    private fun ms(h: Int, m: Int, day: Int = 7) = LocalDateTime.of(2026, 12, day, h, m).atZone(zone).toInstant().toEpochMilli()
    private val minute = 60_000L
    private val fine = AccountData(fetchedAt = ms(8, 0))

    private fun due(d: AccountData, attempted: Long, now: Long, minAge: Long = 10 * minute, force: Boolean = false) =
        Refresh.due(d, attempted, minAge, force, now, zone)

    @Test fun neverLoadedIsDue() {
        assertTrue(due(AccountData(), 0, ms(8, 0)))
    }

    @Test fun freshDataIsNotDueUntilOldEnough() {
        assertFalse(due(fine, ms(8, 0), ms(8, 9)))
        assertTrue(due(fine, ms(8, 0), ms(8, 10)))
    }

    @Test fun otherDayIsAlwaysDue() {
        assertTrue(due(fine, ms(8, 0), ms(0, 5, day = 8), minAge = 600 * minute))
    }

    /** -8504 und -8500: nie automatisch (nach Stunden nicht, nach Tagen nicht) – nur manuell. */
    @Test fun rejectedCredentialsAreNeverRetriedAutomatically() {
        for (code in listOf(-8504, -8500)) {
            val d = fine.copy(error = "Benutzername oder Passwort falsch.", errorCode = code)
            assertFalse("$code", due(d, ms(8, 0), ms(8, 1)))
            assertFalse("$code", due(d, ms(8, 0), ms(23, 59)))
            assertFalse("$code", due(d, ms(8, 0), ms(8, 0, day = 20)))
            assertTrue("$code", due(d, ms(8, 0), ms(8, 1), force = true))
        }
    }

    /** Nach einem anderen Fehler zählt die Pause von 5 min ab dem Versuch, nicht ab dem letzten Erfolg. */
    @Test fun pauseAfterAnErrorCountsFromTheAttempt() {
        val failed = fine.copy(error = "Keine Verbindung", errorCode = 0)   // letzter Erfolg 8:00
        assertFalse(due(failed, ms(9, 0), ms(9, 4)))
        assertTrue(due(failed, ms(9, 0), ms(9, 5)))
        assertEquals(5 * minute, Refresh.RETRY_MILLIS)
        // ohne bekannten Versuch (Zwischenspeicher aus Version 1): 5 min ab dem letzten Erfolg, wie Linux (retry = 300)
        assertTrue(due(failed, 0, ms(9, 0)))
        val failedRecently = failed.copy(fetchedAt = ms(9, 0))
        assertFalse(due(failedRecently, 0, ms(9, 4), minAge = 30 * minute))
        assertTrue(due(failedRecently, 0, ms(9, 5), minAge = 30 * minute))
        // ein erster Abruf, der scheitert, wird nicht sofort wiederholt
        assertFalse(due(AccountData(error = "Keine Verbindung"), ms(9, 0), ms(9, 1)))
    }

    @Test fun forceAlwaysRuns() {
        assertTrue(due(fine, ms(8, 0), ms(8, 0), force = true))
    }

    /** Ein Abruf, der scheitert, lässt die letzten Daten stehen und merkt sich Text und Nummer des Fehlers. */
    @Test fun attemptKeepsOldDataOnError() {
        val old = fine.copy(children = listOf(ChildData(Child(1, "Max"))))
        val rejected = Refresh.attempt(old, { throw UntisException(-8504, "Benutzername oder Passwort falsch.") })
        assertEquals(old.children, rejected.children)
        assertEquals(-8504, rejected.errorCode); assertTrue(rejected.credentialsRejected)
        assertFalse(due(rejected, ms(9, 0), ms(23, 0)))

        val seen = ArrayList<Throwable>()
        val crashed = Refresh.attempt(old, { throw IllegalStateException("Geheimnis") }) { seen += it }
        assertEquals(old.children, crashed.children)
        assertEquals("Interner Fehler: IllegalStateException: Geheimnis", crashed.error)
        assertEquals(0, crashed.errorCode); assertEquals(1, seen.size)

        val fresh = AccountData(children = emptyList(), fetchedAt = 5)
        assertEquals(fresh, Refresh.attempt(old, { fresh }))
    }
}
