package de.stundenplanwidget.app.core

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertSame
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.Base64

/**
 * SI-1, SI-2: jede Entscheidung des Passwortspeichers (core/PasswordBox.kt), ohne Android. Der „Keystore“ ist hier eine Funktion,
 * die den Klartext verdreht; so zeigt jeder Test, was gespeichert wird – und was nie.
 */
class PasswordBoxTest {
    private val iv = ByteArray(PasswordBox.IV_BYTES) { (it + 1).toByte() }

    /** Ein „Schlüssel“, der Bytes umkehrt und vor den IV stellt; das Gegenstück zum Entschlüsseln. */
    private val encrypt: (ByteArray) -> ByteArray = { iv + it.reversedArray() }
    private val decrypt: (ByteArray, ByteArray) -> ByteArray = { gotIv, ct ->
        assertArrayEquals(iv, gotIv)
        ct.reversedArray()
    }

    @Test fun speichernUndLesenKommenAufDasselbeZurueck() {
        val stored = PasswordBox.seal("geheim äöü", encrypt)
        assertTrue(stored, stored.startsWith("v1:"))
        assertEquals("geheim äöü", PasswordBox.open(stored, decrypt))
        assertEquals("geheim äöü", PasswordBox.openOrEmpty(stored, decrypt))
    }

    @Test fun gespeichertWirdNieDerKlartext() {
        val stored = PasswordBox.seal("geheim", encrypt)
        assertFalse(stored, "geheim" in stored)
        val bytes = Base64.getDecoder().decode(stored.removePrefix("v1:"))
        assertArrayEquals(iv, bytes.copyOfRange(0, PasswordBox.IV_BYTES))   // IV vorn, danach der Chiffretext
        assertFalse(String(bytes, Charsets.UTF_8).contains("geheim"))
    }

    @Test fun formatIstBase64OhneUmbruchWieBisher() {
        val lang = "x".repeat(200)   // android.util.Base64.NO_WRAP: auch bei langen Passwörtern eine Zeile mit Auffüllung
        val stored = PasswordBox.seal(lang, encrypt)
        assertFalse(stored.contains('\n') || stored.contains('\r'))
        assertTrue(stored.endsWith("="))
        assertEquals(lang, PasswordBox.open(stored, decrypt))
    }

    @Test fun leeresPasswortRuftDenKeystoreNie() {
        assertEquals("", PasswordBox.seal("", { throw AssertionError("kein Aufruf") }))
    }

    @Test fun fehlerDesKeystoresBeimSpeichernIstEinFesterTextOhneKlartextOderSystemtext() {
        val e = assertThrows(UntisException::class.java) {
            PasswordBox.seal("geheim", { throw IllegalStateException("alias password_key in /data/misc/keystore") })
        }
        assertEquals(PasswordBox.SAVE_FAILED, e.message)
        assertEquals("Android-Keystore: Speichern fehlgeschlagen", e.fixed)
        assertFalse(e.message!!.contains("alias") || e.message!!.contains("geheim"))
        assertFalse(e.fixed.contains("alias") || e.fixed.contains("geheim"))
    }

    @Test fun ohnePraefixIstEsKeinPasswort() {
        for (stored in listOf("", "geheim", "v2:AAAA", "V1:AAAA")) {
            assertEquals(stored, "", PasswordBox.open(stored, { _, _ -> throw AssertionError("kein Aufruf") }))
        }
    }

    @Test fun kaputterTextOderKeystoreFehlerBeimLesenIstEinFesterText() {
        val kaputt = listOf(
            "v1:!!!kein base64",                                   // nicht lesbar
            "v1:" + Base64.getEncoder().encodeToString(ByteArray(5)),   // kürzer als der IV
            PasswordBox.seal("geheim", encrypt),                    // lesbar, aber der Keystore sagt nein
        )
        for ((i, stored) in kaputt.withIndex()) {
            val e = assertThrows(stored, UntisException::class.java) {
                PasswordBox.open(stored, { _, _ -> throw SecurityException("Schlüssel ungültig: /data/misc/keystore") })
            }
            assertEquals("$i", "Android-Keystore: Lesen fehlgeschlagen", e.message)
            assertEquals("$i", e.message, e.fixed)
            assertEquals("$i", "", PasswordBox.openOrEmpty(stored, { _, _ -> throw SecurityException("weg") }))   // die App: „Passwort fehlt“
        }
    }

    @Test fun gleichesPasswortBehaeltDenAltenWert() {
        val alt = PasswordBox.seal("geheim", encrypt)
        val neu = PasswordBox.valueToStore(alt, "geheim", { PasswordBox.openOrEmpty(it, decrypt) }, { throw AssertionError("kein neuer Wert") })
        assertSame(alt, neu)
    }

    @Test fun anderesOderErstesPasswortWirdNeuVerschluesselt() {
        val alt = PasswordBox.seal("geheim", encrypt)
        val lesen: (String) -> String = { PasswordBox.openOrEmpty(it, decrypt) }
        assertEquals("neu:x", PasswordBox.valueToStore(alt, "x", lesen) { "neu:$it" })
        assertEquals("neu:geheim", PasswordBox.valueToStore(null, "geheim", lesen) { "neu:$it" })
        assertEquals("neu:geheim", PasswordBox.valueToStore("v1:kaputt", "geheim", lesen) { "neu:$it" })   // alter Wert unlesbar: neu
    }

    @Test fun scheitertDasVerschluesselnGibtEsKeinenWertUndKeinenRueckfall() {
        val e = assertThrows(UntisException::class.java) {
            PasswordBox.valueToStore(null, "geheim", { "" }) { PasswordBox.seal(it, { throw IllegalStateException("weg") }) }
        }
        assertEquals(PasswordBox.SAVE_FAILED, e.message)
    }
}
