package de.stundenplanwidget.app

import de.stundenplanwidget.app.core.UntisException
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class CryptoTest {
    /** SI-2: Auf der JVM gibt es keinen Android-Keystore – genau der Fehlerfall: fester Text mit Abhilfe. */
    @Test
    fun speichernOhneKeystoreWirftFestenText() {
        val e = assertThrows(UntisException::class.java) { Crypto.encrypt("geheim") }
        assertEquals(Crypto.SAVE_FAILED, e.message)
        assertEquals("Android-Keystore: Speichern fehlgeschlagen", e.fixed)
    }
}
