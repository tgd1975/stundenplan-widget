package de.stundenplanwidget.app

import de.stundenplanwidget.app.core.Untis
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.locks.ReentrantLock

/**
 * Eine Sitzung je Zugang (Grundsatz 3 der Entwicklung): Hintergrundabruf, „Verbindung testen“ und die Diagnose
 * nehmen alle dieselbe Sperre des Zugangs und warten aufeinander – sonst hätte das Konto zwei Sitzungen (RFB-7).
 * Die Sperre gilt je Zugang, nicht für alle: ein zweiter Zugang wartet nicht. Alles läuft im Prozess der App,
 * eine Sperre im Speicher genügt (wie bisher der Job).
 */
object SessionLock {
    private val locks = ConcurrentHashMap<String, ReentrantLock>()

    /** Schlüssel des WebUntis-Kontos: Server, Schule und Benutzer – so, wie sie auch ein noch nicht gespeicherter Zugang hat. */
    fun key(server: String, school: String, user: String): String =
        listOf(Untis.normalizeServer(server).lowercase(), school.trim().lowercase(), user.trim().lowercase()).joinToString("|")

    fun key(acc: Account): String = key(acc.server, acc.school, acc.user)

    fun <T> exclusive(key: String, block: () -> T): T {
        val lock = locks.computeIfAbsent(key) { ReentrantLock() }
        lock.lock()
        try {
            return block()
        } finally {
            lock.unlock()
        }
    }

    fun <T> exclusive(acc: Account, block: () -> T): T = exclusive(key(acc), block)
}
