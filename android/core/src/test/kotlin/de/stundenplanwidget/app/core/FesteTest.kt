package de.stundenplanwidget.app.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDate
import java.time.LocalDateTime

/**
 * Nur was die gemeinsamen Fälle (gemeinsam/faelle/feste.json, FaelleFesteTest) nicht abdecken: Umrechnung der Zählung,
 * alte Einstellungen, Geburtstagsformate, Weckzeit an Chanukka, Farbvorlagen mit Fest, Paletten.
 */
class FesteTest {
    private val xmas = ThemeSettings("saisonal", "weihnachten")
    private val hanu = ThemeSettings("saisonal", "chanukka")
    private val ram = ThemeSettings("saisonal", "ramadan")

    private fun at(s: String, settings: ThemeSettings, bdays: List<Pair<String, String>> = emptyList()) =
        Feste.themeFor(LocalDateTime.parse(s.replace(" ", "T")), settings, bdays)

    @Test fun ordinalLikePython() {
        assertEquals(LocalDate.of(1, 1, 1), Feste.fromOrdinal(1))
        assertEquals(738_000L, Feste.toOrdinal(Feste.fromOrdinal(738_000)))
    }

    @Test fun festivalFromOldList() {
        assertEquals("chanukka", Feste.festivalFromList(listOf("chanukka", "weihnachten")))
        assertEquals("ramadan", Feste.festivalFromList(listOf("zuckerfest")))
        assertEquals("", Feste.festivalFromList(emptyList()))
        assertEquals("", Feste.festivalFromList(listOf("ostern")))
    }

    @Test fun birthdayFormats() {
        assertEquals(Triple(6, 12, 0), Feste.parseBirthday("6.12"))
        assertEquals(Triple(14, 3, 2012), Feste.parseBirthday(Faelle.Fiktiv.geburtstag(1234)))   // Max, aus dem Mock
        assertNull(Feste.parseBirthday("31.02."))
        assertNull(Feste.parseBirthday(""))
        // Schalttag: Name aus STUDENTS, Datum aus tools/mock_untis.py (fiktiv, SI-7)
        val kid = listOf("Mia" to Faelle.Fiktiv.schalttag)
        assertEquals(listOf("Mia"), Feste.birthdayToday(kid, LocalDate.of(2027, 2, 28)))
        assertEquals(emptyList<String>(), Feste.birthdayToday(kid, LocalDate.of(2028, 2, 28)))
        assertEquals(listOf("Mia"), Feste.birthdayToday(kid, LocalDate.of(2028, 2, 29)))
    }

    @Test fun nextChangeAt16DuringHanukkah() {
        assertEquals(LocalDateTime.of(2026, 12, 4, 16, 0), Feste.nextChange(LocalDateTime.of(2026, 12, 4, 9, 0), hanu))
        assertNull(Feste.nextChange(LocalDateTime.of(2026, 12, 4, 17, 0), hanu))
        assertNull(Feste.nextChange(LocalDateTime.of(2026, 11, 20, 9, 0), hanu))
        assertNull(Feste.nextChange(LocalDateTime.of(2026, 12, 4, 9, 0), xmas))
    }

    @Test fun festivalsApplyToEveryDesign() {   // an anderen Tagen gilt das Design
        for (key in listOf("standard") + Feste.COLOR_THEMES.keys) {
            val fest = ThemeSettings(key, "weihnachten")
            assertEquals("weihnachten" to "krippe", at("2026-12-24 10:00", fest).let { it.key to it.ornament })
            assertEquals(key to "", at("2026-11-09 10:00", fest).let { it.key to it.ornament })
            assertEquals("geburtstag", at("2026-11-09 10:00", ThemeSettings(key), bdays = listOf("Mia" to "9.11.")).key)
        }
        assertEquals("standard", at("2026-11-09 10:00", ThemeSettings("gibtsnicht")).key)
    }

    @Test fun palettesComplete() {
        for (k in listOf("standard", "winter", "fruehling", "sommer", "herbst", "weihnachten", "chanukka", "ramadan",
            "zuckerfest", "geburtstag", "neujahr")) assertTrue(k, k in Feste.PALETTES)
        assertEquals(0xFF8EA0FF.toInt(), ThemeState("standard").palette(true).accentArgb)
        assertEquals(0xFFFBFAF6.toInt(), ThemeState("standard").palette(false).bgArgb)
    }
}
