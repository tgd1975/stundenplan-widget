package de.stundenplanwidget.app

import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Eine Sitzung je Zugang (RFB-7): Abruf, Verbindungstest und Diagnose nehmen dieselbe Sperre. */
class SessionLockTest {
    private val acc = Account(id = "a1", server = "https://Demo.example.invalid", school = "Gym", user = "Eltern")

    @Test fun keyIsTheSameForTheSameWebUntisAccount() {
        // ein noch nicht gespeicherter Zugang (Verbindungstest) und der gespeicherte gehören zusammen
        assertEquals(SessionLock.key(acc), SessionLock.key("demo.example.invalid", "gym", "eltern "))
        assertEquals(SessionLock.key(acc), SessionLock.key(acc.copy(id = "a2", className = "8b")))
        assertFalse(SessionLock.key(acc) == SessionLock.key(acc.copy(user = "anderer")))
        assertFalse(SessionLock.key(acc) == SessionLock.key(acc.copy(school = "andere")))
    }

    @Test fun sameAccountRunsOneAtATime() {
        val running = AtomicInteger()
        val peak = AtomicInteger()
        val done = CountDownLatch(4)
        repeat(4) {
            Thread {
                SessionLock.exclusive(acc) {   // wie Job, Verbindungstest und Diagnose zugleich
                    peak.accumulateAndGet(running.incrementAndGet()) { a, b -> maxOf(a, b) }
                    Thread.sleep(40)
                    running.decrementAndGet()
                }
                done.countDown()
            }.start()
        }
        assertTrue(done.await(10, TimeUnit.SECONDS))
        assertEquals(1, peak.get())
    }

    @Test fun anotherAccountDoesNotWait() {
        val holding = CountDownLatch(1)
        val release = CountDownLatch(1)
        val t = Thread { SessionLock.exclusive(acc) { holding.countDown(); release.await(10, TimeUnit.SECONDS) } }
        t.start()
        assertTrue(holding.await(5, TimeUnit.SECONDS))
        try {
            // läuft sofort durch, obwohl der erste Zugang gesperrt ist
            assertEquals("frei", SessionLock.exclusive(acc.copy(user = "max")) { "frei" })
        } finally {
            release.countDown()
            t.join(5000)
        }
    }

    @Test fun waitingCallRunsAfterTheFirstEnds() {
        val order = java.util.Collections.synchronizedList(mutableListOf<String>())
        val holding = CountDownLatch(1)
        val release = CountDownLatch(1)
        val first = Thread { SessionLock.exclusive(acc) { holding.countDown(); release.await(10, TimeUnit.SECONDS); order.add("abruf") } }
        first.start()
        assertTrue(holding.await(5, TimeUnit.SECONDS))
        val test = Thread { SessionLock.exclusive(acc) { order.add("test") } }
        test.start()
        Thread.sleep(150)
        assertEquals(emptyList<String>(), order.toList())   // der Verbindungstest wartet
        release.countDown()
        first.join(5000)
        test.join(5000)
        assertEquals(listOf("abruf", "test"), order.toList())
    }

    @Test fun lockIsReleasedAfterAnError() {
        try {
            SessionLock.exclusive(acc) { error("Abruf scheitert") }
        } catch (_: IllegalStateException) {
        }
        assertEquals("frei", SessionLock.exclusive(acc) { "frei" })
    }
}
