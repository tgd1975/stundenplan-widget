package de.stundenplanwidget.app.core

import java.time.Instant
import java.time.ZoneId

/**
 * Abrufplan eines Zugangs als reine Funktionen (RFB-40, wie needs_refresh in linux/stundenplan.py): ohne Android,
 * mit Test. Der Schutz vor der Kontosperre nach falschen Zugangsdaten hängt daran.
 */
object Refresh {
    /** Nach einem Fehler so lange bis zum nächsten Versuch – gemessen ab dem Versuch, nicht ab dem letzten Erfolg. */
    const val RETRY_MILLIS = 5 * 60_000L

    /**
     * Muss der Zugang neu geladen werden? [attemptedAt]: Zeit des letzten Versuchs (0 = keiner bekannt). Bei falschen
     * Zugangsdaten (-8504/-8500) nie automatisch (Kontosperre vermeiden) – nur bei [force] (manuelles Aktualisieren).
     * Nach einem Fehler gilt die Pause von [RETRY_MILLIS] ab dem Versuch: ab dem letzten Erfolg wäre sie sofort um, und
     * jedes Widget-Update stieße den Abruf neu an. Ist kein Versuch bekannt, zählen die 5 min ab dem letzten Erfolg. Sonst: älter als [minAgeMillis] oder von einem anderen Tag.
     */
    fun due(
        data: AccountData, attemptedAt: Long, minAgeMillis: Long, force: Boolean = false,
        now: Long = System.currentTimeMillis(), zone: ZoneId = ZoneId.systemDefault(),
    ): Boolean {
        if (force) return true
        if (data.credentialsRejected) return false
        if (data.error.isNotEmpty() && attemptedAt > 0) return now - attemptedAt >= RETRY_MILLIS
        if (data.fetchedAt <= 0) return true
        val otherDay = Instant.ofEpochMilli(data.fetchedAt).atZone(zone).toLocalDate() != Instant.ofEpochMilli(now).atZone(zone).toLocalDate()
        // Fehler ohne bekannten Versuch (Zwischenspeicher aus Version 1): 5 min ab dem letzten Erfolg, wie Linux (retry = 300)
        return now - data.fetchedAt >= (if (data.error.isNotEmpty()) RETRY_MILLIS else minAgeMillis) || otherDay
    }

    /**
     * Ein Abruf: bei einem Fehler bleiben die letzten Daten stehen, dazu der Fehler (Text und Nummer – die Nummer
     * entscheidet über [due]). [unexpected] bekommt jede andere Ausnahme (zum Protokollieren), sie zeigt sich
     * als „Interner Fehler“ mit Art und Text.
     */
    fun attempt(old: AccountData, fetch: () -> AccountData, unexpected: (Throwable) -> Unit = {}): AccountData = try {
        fetch()
    } catch (e: UntisException) {
        old.copy(error = e.message.orEmpty(), errorCode = e.code)
    } catch (e: Throwable) {
        unexpected(e)   // fester Text im Protokoll: die Bezeichnung nennt Benutzer und Schule (SI-7)
        old.copy(error = Texte.fehlerIntern(e.javaClass.simpleName, e.message.orEmpty()), errorCode = 0)
    }
}
