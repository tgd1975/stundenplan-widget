package de.stundenplanwidget.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Zugang und Einstellungen als Daten (Config.kt): wann ein Zugang vollständig ist und was ihn im Zwischenspeicher bezeichnet. */
class ConfigTest {
    private val voll = Account("a1", "nessa.webuntis.com", "gym-test", "eltern")

    @Test fun zugangIstNurMitServerSchuleUndBenutzerVollstaendig() {
        assertTrue(voll.isComplete)
        for (luecke in listOf(voll.copy(server = ""), voll.copy(school = " "), voll.copy(user = "")))
            assertFalse(luecke.toString(), luecke.isComplete)
    }

    @Test fun zwischenspeicherSchluesselNenntKlasseAberNieDasPasswort() {
        val mitKlasse = voll.copy(className = "8b", passwordEnc = "v1:AAAA")
        assertEquals("nessa.webuntis.com|gym-test|eltern|8b", mitKlasse.cacheKey)
        assertFalse(mitKlasse.cacheKey.contains("AAAA"))
        assertTrue(voll.label.contains("eltern") && voll.label.contains("gym-test"))
    }

    @Test fun einstellungenFindenDenZugangUndZeigenNurVollstaendige() {
        val cfg = Config(accounts = listOf(voll, Account("a2", user = "x")))
        assertEquals(listOf("a1"), cfg.complete.map { it.id })
        assertTrue(cfg.isComplete)
        assertFalse(Config(accounts = listOf(Account("a2"))).isComplete)
        assertEquals("a2", cfg.account("a2")?.id)
        assertNull(cfg.account("gibt-es-nicht"))
        assertNull(cfg.account(null))
    }

    @Test fun anzeigeUndAussehenKommenAusDenEinstellungen() {
        val cfg = Config(shortNames = true, showTeacher = false, theme = "winter", festival = "ramadan", islamicOffset = -1,
            birthdays = mapOf("a1:5" to "05.06."))
        assertEquals(true to false, cfg.display.shortNames to cfg.display.showTeacher)
        assertEquals("winter", cfg.look.theme.theme)
        assertEquals("ramadan", cfg.look.theme.festival)
        assertEquals(-1, cfg.look.theme.islamicOffset)
        assertEquals(mapOf("a1:5" to "05.06."), cfg.look.birthdays)
    }
}
