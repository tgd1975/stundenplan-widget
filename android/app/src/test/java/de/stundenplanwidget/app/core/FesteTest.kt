package de.stundenplanwidget.app.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.temporal.ChronoUnit

/** Entspricht class Festivals in linux/test_stundenplan.py. */
class FesteTest {
    private val xmas = ThemeSettings("saisonal", "weihnachten")
    private val hanu = ThemeSettings("saisonal", "chanukka")
    private val ram = ThemeSettings("saisonal", "ramadan")

    private fun at(s: String, settings: ThemeSettings, bdays: List<Pair<String, String>> = emptyList()) =
        Feste.themeFor(LocalDateTime.parse(s.replace(" ", "T")), settings, bdays)

    @Test fun hanukkahDates() {   // erster Tag (25. Kislew); bekannte Termine
        val want = mapOf(2023 to "2023-12-08", 2024 to "2024-12-26", 2025 to "2025-12-15", 2026 to "2026-12-05",
            2027 to "2027-12-25", 2028 to "2028-12-13", 2029 to "2029-12-02", 2030 to "2030-12-21")
        for ((y, d) in want) assertEquals(d, Feste.hanukkahFirstDay(y).toString())
    }

    @Test fun ordinalLikePython() {
        assertEquals(LocalDate.of(1, 1, 1), Feste.fromOrdinal(1))
        assertEquals(738_000L, Feste.toOrdinal(Feste.fromOrdinal(738_000)))
    }

    @Test fun ramadanEidCloseToObserved() {   // tabellarisch: ±1 Tag zur Beobachtung
        val observed = mapOf(2024 to ("2024-03-11" to "2024-04-10"), 2025 to ("2025-03-01" to "2025-03-30"),
            2026 to ("2026-02-18" to "2026-03-20"))
        for ((y, re) in observed) {
            val start = Feste.ramadanRanges(y)[0].first
            val eid = Feste.eidAlFitrDays(y)[0]
            assertTrue(Math.abs(ChronoUnit.DAYS.between(LocalDate.parse(re.first), start)) <= 1)
            assertTrue(Math.abs(ChronoUnit.DAYS.between(LocalDate.parse(re.second), eid)) <= 1)
        }
        assertEquals(2, Feste.ramadanRanges(2030).size)   // Jänner und Dezember 2030
        assertEquals(Feste.ramadanRanges(2026)[0].first.plusDays(1), Feste.ramadanRanges(2026, 1)[0].first)
    }

    @Test fun advent() {
        assertEquals(LocalDate.of(2026, 11, 29), Feste.adventSunday(2026, 1))
        assertEquals(LocalDate.of(2026, 12, 20), Feste.adventSunday(2026, 4))
        assertEquals(LocalDate.of(2027, 12, 19), Feste.adventSunday(2027, 4))   // 25.12.2027 ist ein Samstag
        assertEquals(LocalDate.of(2022, 12, 18), Feste.adventSunday(2022, 4))   // 25.12.2022 ist ein Sonntag
    }

    @Test fun oneFestival() {   // Geburtstag > gewähltes Fest > Jahreszeit
        assertEquals("standard", at("2026-12-24 10:00", ThemeSettings()).key)
        assertEquals("winter", at("2026-12-24 10:00", ThemeSettings("saisonal")).key)   // kein Fest gewählt
        assertEquals("chanukka" to 2, at("2026-12-06 10:00", hanu).let { it.key to it.candles })
        assertEquals("winter", at("2026-12-04 15:00", hanu).key)          // Chanukka erst ab dem Abend
        assertEquals(1, at("2026-12-04 17:00", hanu).candles)
        assertEquals("chanukka1", at("2026-12-04 17:00", hanu).ornament)
        assertEquals(8, at("2026-12-12 20:00", hanu).candles)                    // letzter Tag, nicht mehr als 8
        assertEquals("winter", at("2026-12-24 10:00", hanu).key)          // kein Weihnachten bei Chanukka
        assertEquals("chanukka", at("2027-12-25 10:00", hanu).key)
        assertEquals("weihnachten", at("2027-12-25 10:00", xmas).key)
        assertEquals("advent2", at("2026-12-06 10:00", xmas).ornament)  // kein Chanukka bei Weihnachten
        assertEquals("zuckerfest", at("2027-03-10 10:00", ram).key)
        assertEquals("ramadan", at("2027-02-20 10:00", ram).key)
        assertEquals("ramadan", at("2031-01-03 10:00", ram).key)
        assertEquals("winter", at("2030-12-24 10:00", ram).key)
        assertEquals("winter", at("2027-02-20 10:00", xmas).key)
        assertEquals("herbst" to "sommer", at("2027-10-01 10:00", xmas).key to at("2027-07-01 10:00", xmas).key)
        val b = at("2026-12-06 10:00", hanu, bdays = listOf("Mia Muster" to "06.12."))
        assertEquals("geburtstag" to "geburtstag", b.key to b.ornament)
        val two = at("2026-12-06 10:00", hanu, bdays = listOf("Mia Muster" to "6.12.", "Max Muster" to "06.12."))
        assertEquals("geburtstag", two.key)
    }

    @Test fun festivalFromOldList() {
        assertEquals("chanukka", Feste.festivalFromList(listOf("chanukka", "weihnachten")))
        assertEquals("ramadan", Feste.festivalFromList(listOf("zuckerfest")))
        assertEquals("", Feste.festivalFromList(emptyList()))
        assertEquals("", Feste.festivalFromList(listOf("ostern")))
    }

    @Test fun adventAndChristmas() {   // nur Farben und Bild, kein Text
        val x = xmas
        assertEquals(listOf("advent1", "strohstern", "advent2", "geschenk", "krippe", "weihnachten", "engel", "weihnachten"),   // Kranz nur am Adventsonntag, sonst Tagesbild, dann Krippe, Baum, Engel
            listOf("11-29", "12-05", "12-06", "12-23", "12-24", "12-25", "12-26", "12-28").map { at("2026-$it 10:00", x).ornament })
        assertEquals("weihnachten" to "krippe", at("2026-12-06 10:00", x).key to at("2028-12-24 10:00", x).ornament)
        assertEquals(listOf("weihnachten", "weihnachten", "stern"), listOf("2026-12-30", "2027-01-03", "2027-01-06").map { at("$it 10:00", x).ornament })   // dazwischen Silvester und Neujahr
        assertEquals("winter", at("2027-01-07 10:00", x).key)
        assertEquals("herbst", at("2026-11-28 10:00", x).key)
        assertEquals("schneemann", at("2026-11-30 10:00", x).ornament)   // 1. Advent im November, Tag danach
    }

    @Test fun adventDailyImages() {
        val x = xmas
        assertEquals(listOf("advent1", "schneemann", "advent2", "schlitten", "advent3", "vanillekipferl", "advent4", "schneemann", "geschenk"),
            listOf("2026-11-29", "2026-11-30", "2026-12-06", "2026-12-07", "2026-12-13", "2026-12-15", "2026-12-20", "2026-12-22", "2026-12-23").map { at("$it 10:00", x).ornament })
        assertEquals("strohstern", at("2026-12-05 10:00", x).ornament)
        assertEquals("stiefel", at("2027-12-06 10:00", x).ornament)   // Nikolaus (Montag), kein Adventsonntag
        assertEquals("advent2", at("2026-12-06 10:00", x).ornament)   // Nikolaus am Adventsonntag: Kranz
        assertEquals("krippe" to "bratapfel", at("2028-12-24 10:00", x).ornament to at("2028-12-23 10:00", x).ornament)   // 4. Advent = Heiligabend
        assertEquals("advent1", at("2028-12-03 10:00", x).ornament)
        for (y in 2026..2029) {   // jeden Tag ein anderes Bild
            val first = Feste.adventSunday(y, 1)
            val names = generateSequence(first) { it.plusDays(1) }.takeWhile { !it.isAfter(LocalDate.of(y, 12, 23)) }
                .map { at("$it 10:00", x).ornament }.toList()
            for (i in 1 until names.size) assertTrue("$y $names", names[i] != names[i - 1])
        }
    }

    @Test fun ramadanDailyImages() {   // jeden Tag ein anderes Bild, der Reihe nach ab dem 1. Ramadan, nach 15 Tagen von vorn
        fun orn(t: String, s: ThemeSettings = ram) = at("$t 10:00", s).ornament
        assertEquals(listOf("ramadan", "ramadan_laterne", "ramadan_lokum", "ramadan", "ramadan_laterne", "ramadan_lokum"),
            listOf("2027-02-08", "2027-02-09", "2027-02-22", "2027-02-23", "2027-02-24", "2027-03-09").map { orn(it) })   // Tag 1, 2, 15, 16, 17, 30
        assertEquals(Feste.RAMADAN_MOTIVE, (0 until 15).map { orn("2027-02-%02d".format(8 + it)) })
        assertEquals("ramadan_tee", orn("2027-02-17"))   // Tag 10
        assertEquals(listOf("zuckerfest", "zuckerfest_suesses", "zuckerfest_geschenk"), listOf("2027-03-10", "2027-03-11", "2027-03-12").map { orn(it) })
        assertEquals(listOf("zuckerfest", "zuckerfest", "zuckerfest"), listOf("2027-03-10", "2027-03-11", "2027-03-12").map { at("$it 10:00", ram).key })
        assertEquals("fruehling", at("2027-03-13 10:00", ram).key)   // danach wieder das Design
        assertEquals("winter", at("2027-02-07 23:59", ram).key)   // Tageswechsel um Mitternacht
        assertEquals("ramadan", at("2027-02-08 00:00", ram).ornament)
        for ((off, daten) in mapOf(1 to ("2027-02-09" to "2027-03-11"), -2 to ("2027-02-06" to "2027-03-08"))) {
            val fest = ThemeSettings("saisonal", "ramadan", off)   // Zählung ab dem verschobenen Beginn
            val (start, eid) = daten.let { LocalDate.parse(it.first) to LocalDate.parse(it.second) }
            assertEquals(listOf("ramadan", "ramadan_laterne", "ramadan_lokum"), listOf(0L, 1L, 14L).map { orn(start.plusDays(it).toString(), fest) })
            val letzter = eid.minusDays(1)
            assertEquals("ramadan" to "ramadan_lokum", at("$letzter 10:00", fest).key to orn(letzter.toString(), fest))   // Tag 30
            assertEquals(listOf("zuckerfest", "zuckerfest_suesses", "zuckerfest_geschenk"), (0L..2L).map { orn(eid.plusDays(it).toString(), fest) })
        }
        assertEquals("winter", at("2027-02-08 10:00", ThemeSettings("saisonal", "ramadan", 1)).key)   // +1: erst am 9. Februar
        assertEquals("ramadan_datteln", orn("2027-02-08", ThemeSettings("saisonal", "ramadan", -2)))   // -2: schon Tag 3
        // Jahreswechsel im Ramadan 2030/31 (1. Ramadan am 26. Dezember): Feuerwerk geht vor, die Zählung läuft weiter
        assertEquals(listOf("ramadan", "ramadan_laterne", "ramadan_girlande", "neujahr", "neujahr", "ramadan_pide", "ramadan_vollmond"),
            listOf("2030-12-26", "2030-12-27", "2030-12-30", "2030-12-31", "2031-01-01", "2031-01-02", "2031-01-03").map { orn(it) })
        assertEquals(listOf("ramadan_lokum", "zuckerfest", "zuckerfest_geschenk", "winter"),
            listOf(orn("2031-01-24"), orn("2031-01-25"), orn("2031-01-27"), at("2031-01-28 10:00", ram).key))
        val b = at("2027-02-20 10:00", ram, bdays = listOf("Mia Muster" to "20.02."))   // Geburtstag geht vor
        assertEquals("geburtstag" to "geburtstag", b.key to b.ornament)
    }

    @Test fun newYearWithoutFestival() {   // Geburtstag > Silvester und Neujahr > gewähltes Fest > Jahreszeit
        for (s in listOf(xmas, hanu, ram, ThemeSettings("saisonal"))) {
            val n = at("2031-01-01 10:00", s)   // 2031: Ramadan am 1.1.
            assertEquals("neujahr" to "neujahr", n.key to n.ornament)
            assertEquals(listOf("neujahr", "neujahr"), listOf("2026-12-31 00:00", "2027-01-01 23:59").map { at(it, s).key })
            assertNotEquals("neujahr", at("2027-01-02 00:00", s).key)   // am 2. Jänner gilt wieder das gewählte Fest
        }
        assertEquals("neujahr", at("2027-01-01 10:00", ThemeSettings()).key)   // auch zum Standard
        assertEquals("weihnachten" to "weihnachten", at("2027-01-02 10:00", xmas).let { it.key to it.ornament })   // 2. Jänner: Weihnachten, kein Feuerwerk
        assertNotEquals("neujahr", at("2027-01-02 10:00", ThemeSettings()).key)   // ohne Fest kein Feuerwerk mehr
        assertEquals(listOf("neujahr", "chanukka"), listOf("2036-01-01 10:00", "2036-01-02 10:00").map { at(it, hanu).key })   // 2035/36: 8. Licht am 2.1. wieder da
        assertEquals("winter", at("2027-01-03 10:00", hanu).key)
        assertEquals("chanukka", at("2027-12-30 10:00", hanu).key)   // 2027/28: 8. Licht am 1.1. weicht Neujahr
        assertEquals("geburtstag", at("2027-01-01 10:00", xmas, bdays = listOf("Mia Muster" to MockDaten.geburtstag(1235))).key)
    }

    @Test fun birthdayFormats() {
        assertEquals(Triple(6, 12, 0), Feste.parseBirthday("6.12"))
        assertEquals(Triple(14, 3, 2012), Feste.parseBirthday(MockDaten.geburtstag(1234)))   // Max, aus dem Mock
        assertNull(Feste.parseBirthday("31.02."))
        assertNull(Feste.parseBirthday(""))
        // Schalttag: Name aus STUDENTS, Datum aus tools/mock_untis.py (fiktiv, SI-7)
        val kid = listOf("Mia" to MockDaten.schalttag)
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

    /** Schmuckbilder als Android-Ressourcen (drawable-nodpi); Arbeitsverzeichnis = app/ oder -Dstundenplan.res. */
    @Test fun allOrnamentsExist() {
        val res = System.getProperty("stundenplan.res")?.takeIf { it.isNotEmpty() }?.let(::File) ?: File("src/main/res")
        for (n in Feste.ORNAMENTS) assertTrue(n, File(res, "drawable-nodpi/$n.png").isFile)
    }
}
