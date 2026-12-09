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
 * alte Einstellungen, Geburtstagsformate, Chanukka ganztägig, Farbvorlagen mit Fest, Paletten.
 */
class FesteTest {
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

    /** Tageswechsel um Mitternacht: Lichter = min(8, Tage seit dem Tag des 1. Abends + 1), 0–24 Uhr; Silvester und Neujahr gehen vor. */
    @Test fun hanukkahAllDay() {
        for (y in listOf(2026, 2027, 2035)) {
            val eve = Feste.hanukkahFirstDay(y).minusDays(1)
            for (k in -2L..11L) {
                val d = eve.plusDays(k)
                val neujahr = (d.monthValue == 12 && d.dayOfMonth == 31) || (d.monthValue == 1 && d.dayOfMonth == 1)
                val soll = if (k < 0 || k > 8) 0 else minOf(8L, k + 1).toInt()
                for (uhr in listOf("00:00", "07:30", "15:59", "16:00", "23:59")) {
                    val t = at("$d $uhr", hanu)
                    when {
                        soll > 0 && neujahr -> assertEquals("$d $uhr", "neujahr", t.key)
                        soll > 0 -> assertEquals("$d $uhr", "chanukka" to "chanukka$soll", t.key to t.ornament)
                        else -> assertNotEquals("$d $uhr", "chanukka", t.key)
                    }
                }
            }
        }
        assertEquals((1..8).toList() + 8, (4..12).map { at("2026-12-${it.toString().padStart(2, '0')} 12:00", hanu).ornament.removePrefix("chanukka").toInt() })
        assertEquals((1..7).toList(), (24..30).map { at("2027-12-$it 12:00", hanu).ornament.removePrefix("chanukka").toInt() })   // 2027/28: dann Feuerwerk
        assertEquals(listOf("neujahr", "neujahr", "winter"), listOf("2027-12-31", "2028-01-01", "2028-01-02").map { at("$it 12:00", hanu).key })
        assertEquals((1..6).toList(), (25..30).map { at("2035-12-$it 12:00", hanu).ornament.removePrefix("chanukka").toInt() })   // 2035/36
        assertEquals(listOf("neujahr", "neujahr", "chanukka8", "winter"), listOf("2035-12-31", "2036-01-01", "2036-01-02", "2036-01-03").map { at("$it 12:00", hanu).let { t -> t.ornament.ifEmpty { t.key } } })
        assertEquals("winter", at("2026-12-03 23:59", hanu).key)
        assertEquals("chanukka1", at("2026-12-04 00:00", hanu).ornament)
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
    }
}
