package de.stundenplanwidget.app.core

import java.time.LocalDate
import java.time.LocalDateTime
import java.time.temporal.ChronoUnit

/*
 * Design „Jahreszeiten & Feste“ – Port von linux/feste.py (Referenz, siehe docs/DESIGN.md).
 *
 * Kalender:
 * - Chanukka: 25. Kislew im jüdischen Kalender, acht Tage (Dershowitz/Reingold, "Calendrical Calculations").
 * - Ramadan/Zuckerfest: arithmetischer islamischer Kalender; der tatsächliche Beginn hängt von der
 *   Mondsichtung ab und kann um 1–2 Tage abweichen → einstellbare Verschiebung (islamicOffset).
 */

/** Farben eines Designs als "RRGGBB". Textfarben bleiben die des Grunddesigns (Lesbarkeit). */
data class Palette(val bg: String, val accent: String) {
    val accentArgb: Int get() = (0xFF000000L or accent.toLong(16)).toInt()
    val bgArgb: Int get() = (0xFF000000L or bg.toLong(16)).toInt()
}

data class ThemeState(
    val key: String,              // Schlüssel aus Feste.PALETTES
    val ornament: String = "",    // Bildname ohne Endung (assets/decor/<ornament>.png), "" = keins
    val candles: Int = 0,         // Chanukka: Zahl der Lichter (1–8)
) {
    val isStandard: Boolean get() = key == "standard"
    /** Farbvorlagen und Jahreszeiten färben auch Titel und laufende Stunde; Feste nur Akzent und Schmuck. */
    val isVivid: Boolean get() = key in Feste.COLOR_THEMES || key in Feste.SEASONS
    val isAlwaysDark: Boolean get() = key in Feste.ALWAYS_DARK
    fun palette(dark: Boolean): Palette = Feste.PALETTES.getValue(key).let { if (dark) it.first else it.second }
}

data class ThemeSettings(
    val theme: String = "standard",          // eines aus Feste.DESIGNS
    val festival: String = "",               // "" oder eines aus Feste.FESTIVALS
    val islamicOffset: Int = 0,              // −2 … +2 Tage
)

object Feste {
    /** Wählbare Feste – höchstens eines. "ramadan" umfasst Ramadan und Zuckerfest. */
    val FESTIVALS = listOf("weihnachten", "chanukka", "ramadan")
    val FESTIVAL_NAMES = mapOf(
        "weihnachten" to Texte.festWeihnachten, "chanukka" to Texte.festChanukka, "ramadan" to Texte.festRamadan,
    )

    /** Auswahl älterer Versionen (Liste, mehrere Feste) → ein Fest: das erste der Liste,
     *  "zuckerfest" zählt als "ramadan". */
    fun festivalFromList(old: List<String>): String =
        old.map { if (it.trim() == "zuckerfest") "ramadan" else it.trim() }.firstOrNull { it in FESTIVALS }.orEmpty()

    /** Bilder an den Tagen zwischen den Adventsonntagen, der Reihe nach ab dem 1. Advent (wie ADVENT_MOTIVE in feste.py). */
    val ADVENT_MOTIVE = listOf("tanne", "schneemann", "geschenk", "glocke", "kerze", "vanillekipferl", "strohstern", "kugel", "schlitten",
        "bratapfel", "faeustlinge")

    /** Bilder im Ramadan, der Reihe nach ab dem 1. Ramadan (Tag 1 = Index 0), danach wieder von vorn (wie RAMADAN_MOTIVE in feste.py). */
    val RAMADAN_MOTIVE = listOf("ramadan", "ramadan_laterne", "ramadan_datteln", "ramadan_kalender", "ramadan_girlande", "ramadan_kekse",
        "ramadan_fenster", "ramadan_pide", "ramadan_vollmond", "ramadan_tee", "ramadan_suppe", "ramadan_kaffee",
        "ramadan_laternen", "ramadan_sterne", "ramadan_lokum")

    /** Bilder am 1., 2. und 3. Schawwal (wie ZUCKERFEST_MOTIVE in feste.py). */
    val ZUCKERFEST_MOTIVE = listOf("zuckerfest", "zuckerfest_suesses", "zuckerfest_geschenk")

    /** Alle Schmuckbilder (assets/decor/<name>.png bzw. res/drawable-nodpi/<name>.png). */
    val ORNAMENTS = listOf("winter", "fruehling", "sommer", "herbst", "weihnachten", "geburtstag", "neujahr") +
        (1..8).map { "chanukka$it" } + (1..4).map { "advent$it" } +
        listOf("krippe", "engel", "stern", "stiefel") + ADVENT_MOTIVE + RAMADAN_MOTIVE + ZUCKERFEST_MOTIVE

    /** Farbvorlagen: feste Farben ohne Schmuckbild, wählbar statt "standard" oder "saisonal". Schlüssel → Name. */
    val COLOR_THEMES: Map<String, String> = linkedMapOf(
        "weltraum" to Texte.designWeltraum, "ozean" to Texte.designOzean, "dschungel" to Texte.designDschungel,
        "einhorn" to Texte.designEinhorn, "lava" to Texte.designLava, "goth" to Texte.designGoth,
    )

    /** Schwarz, auch wenn das Gerät auf hell steht: Texte und Status mit den dunklen Farben. */
    val ALWAYS_DARK = setOf("goth")
    val SEASONS = listOf("winter", "fruehling", "sommer", "herbst")
    val DESIGNS: List<String> get() = listOf("standard", "saisonal") + COLOR_THEMES.keys

    /** Farben je Design: (dunkel, hell). */
    val PALETTES: Map<String, Pair<Palette, Palette>> = linkedMapOf(
        "standard" to (Palette("151931", "8EA0FF") to Palette("FBFAF6", "2B45D4")),
        "winter" to (Palette("122637", "DDF4FF") to Palette("E8F6FF", "0B628C")),
        "fruehling" to (Palette("132818", "8BE8A2") to Palette("EDFAEF", "14743F")),
        "sommer" to (Palette("2A2406", "FFDA45") to Palette("FFF8D6", "875800")),
        "herbst" to (Palette("2C1D0A", "F5A443") to Palette("FDF3E3", "96480A")),
        "weihnachten" to (Palette("2A1B1F", "E9C46A") to Palette("FBF6EC", "B22234")),
        "chanukka" to (Palette("172036", "A8CCFF") to Palette("F2F5FC", "1F4E9C")),
        "ramadan" to (Palette("1A1D33", "E9C46A") to Palette("F7F4EC", "866A1E")),
        "zuckerfest" to (Palette("211D36", "F2C94C") to Palette("FAF6FF", "7B3FB8")),
        "geburtstag" to (Palette("2A1E2D", "FF8FAB") to Palette("FFF4F7", "C2185B")),
        "neujahr" to (Palette("14202E", "7FE0D2") to Palette("F1F8F9", "0F766E")),
        "weltraum" to (Palette("181140", "FFD45C") to Palette("F5F2FF", "5B2FC0")),
        "ozean" to (Palette("0A2231", "4FD8E8") to Palette("ECFAFC", "006C7A")),
        "dschungel" to (Palette("13230F", "A6E35A") to Palette("F2F9E9", "3D6B12")),
        "einhorn" to (Palette("2A1433", "FF8EE0") to Palette("FFF1FA", "A8158A")),
        "lava" to (Palette("29130F", "FF8A4C") to Palette("FFF3EC", "B23A00")),
        "goth" to (Palette("000000", "C9CED9") to Palette("000000", "C9CED9")),
    )

    /** Python date.fromordinal / toordinal (R.D.: 1 = 1. Jänner 1). */
    private const val ORDINAL_1970 = 719163L
    fun fromOrdinal(rd: Long): LocalDate = LocalDate.ofEpochDay(rd - ORDINAL_1970)
    fun toOrdinal(d: LocalDate): Long = d.toEpochDay() + ORDINAL_1970

    // ------------------------------------------------------------------ Jüdischer Kalender
    private const val HEBREW_EPOCH = -1373427L   // R.D. des 1. Tischri 1

    private fun hebrewElapsedDays(y: Long): Long {
        val months = Math.floorDiv(235 * y - 234, 19L)
        val parts = 12084 + 13753 * months
        val days = 29 * months + Math.floorDiv(parts, 25920L)
        return if (Math.floorMod(3 * (days + 1), 7L) < 3) days + 1 else days
    }

    private fun hebrewNewYear(y: Long): Long {
        val ny0 = hebrewElapsedDays(y - 1); val ny1 = hebrewElapsedDays(y); val ny2 = hebrewElapsedDays(y + 1)
        val correction = if (ny2 - ny1 == 356L) 2 else if (ny1 - ny0 == 382L) 1 else 0
        return HEBREW_EPOCH + ny1 + correction
    }

    private fun hebrewYearDays(y: Long) = hebrewNewYear(y + 1) - hebrewNewYear(y)

    /** Erster Tag (25. Kislew) des Chanukka-Fests im Dezember (bzw. Ende November) dieses Jahres.
     *  Die erste Kerze brennt am Abend davor. */
    fun hanukkahFirstDay(gregYear: Int): LocalDate {
        val y = gregYear + 3761L                   // jüdisches Jahr, das im Herbst dieses Jahres beginnt
        val length = hebrewYearDays(y)
        val marheshvan = if (length == 355L || length == 385L) 30 else 29
        // 1. Tischri + 30 Tage Tischri + Marcheschwan + 24 Tage = 25. Kislew
        return fromOrdinal(hebrewNewYear(y) + 30 + marheshvan + 24)
    }

    // ------------------------------------------------------------------ Islamischer Kalender
    private const val ISLAMIC_EPOCH = 227015L    // R.D. des 1. Muharram 1

    fun islamicToDate(year: Int, month: Int, day: Int): LocalDate {
        val rd = day + 29L * (month - 1) + Math.floorDiv(6L * month - 1, 11L) + (year - 1) * 354L +
            Math.floorDiv(3 + 11L * year, 30L) + ISLAMIC_EPOCH - 1
        return fromOrdinal(rd)
    }

    /** Ein gregorianisches Jahr kann zwei Ramadan-Monate berühren. */
    private fun islamicYearsAround(gregYear: Int): List<Int> {
        val approx = ((gregYear - 622) * 33 / 32.0).toInt() + 1
        return (approx - 2 until approx + 2).toList()
    }

    /** (1. Ramadan, letzter Ramadan-Tag) für alle Ramadan-Monate, die dieses Jahr berühren. */
    fun ramadanRanges(gregYear: Int, offset: Int = 0): List<Pair<LocalDate, LocalDate>> =
        islamicYearsAround(gregYear).map { iy ->
            islamicToDate(iy, 9, 1).plusDays(offset.toLong()) to islamicToDate(iy, 10, 1).plusDays(offset - 1L)
        }.filter { (s, e) -> s.year == gregYear || e.year == gregYear }

    /** Erster Tag des Zuckerfests (1. Schawwal) – gefeiert werden meist drei Tage. */
    fun eidAlFitrDays(gregYear: Int, offset: Int = 0): List<LocalDate> =
        islamicYearsAround(gregYear).map { islamicToDate(it, 10, 1).plusDays(offset.toLong()) }.filter { it.year == gregYear }

    // ------------------------------------------------------------------ Christliche Zeiten

    /** n-ter Advent (1–4): der 4. Advent ist der Sonntag vor dem 25. Dezember. */
    fun adventSunday(year: Int, n: Int): LocalDate {
        val xmas = LocalDate.of(year, 12, 25)
        val back = (xmas.dayOfWeek.value % 7).let { if (it == 0) 7 else it }   // (weekday + 1) % 7 or 7
        return xmas.minusDays(back.toLong()).minusWeeks(4L - n)
    }

    /** Meteorologische Jahreszeit (Nordhalbkugel). */
    fun season(d: LocalDate): String = when (d.monthValue) {
        12, 1, 2 -> "winter"
        3, 4, 5 -> "fruehling"
        6, 7, 8 -> "sommer"
        else -> "herbst"
    }

    // ------------------------------------------------------------------ Geburtstage

    /** "14.03." / "14.3" / "14.03.2014" → (Tag, Monat, Jahr oder 0), ungültig → null. */
    fun parseBirthday(s: String?): Triple<Int, Int, Int>? {
        val parts = (s ?: "").trim().replace("-", ".").split(".").filter { it.isNotEmpty() }
        return try {
            val d = parts[0].trim().toInt()
            val m = parts[1].trim().toInt()
            val y = if (parts.size > 2) parts[2].trim().toInt() else 0
            LocalDate.of(2000, m, d)   // gültig? (29.02. erlaubt)
            Triple(d, m, y)
        } catch (_: Exception) {
            null
        }
    }

    fun isLeap(y: Int) = y % 4 == 0 && (y % 100 != 0 || y % 400 == 0)

    /** Namen der Kinder mit Geburtstag am Tag d. Am 28.02. feiern 29.02.-Kinder in Nicht-Schaltjahren mit. */
    fun birthdayToday(birthdays: List<Pair<String, String>>, d: LocalDate): List<String> {
        val out = ArrayList<String>()
        for ((name, spec) in birthdays) {
            val (day, month, _) = parseBirthday(spec) ?: continue
            var hit = d.dayOfMonth == day && d.monthValue == month
            if (day == 29 && month == 2 && !isLeap(d.year)) hit = d.dayOfMonth == 28 && d.monthValue == 2
            if (hit) out += name
        }
        return out
    }

    // ------------------------------------------------------------------ Aktives Design

    /** Aktives Design: Geburtstag > Silvester und Neujahr > gewähltes Fest > gewähltes Design. Feste gelten zu jedem Design. */
    fun themeFor(now: LocalDateTime, settings: ThemeSettings, birthdays: List<Pair<String, String>> = emptyList()): ThemeState {
        val d = now.toLocalDate()
        val fest = settings.festival

        if (birthdayToday(birthdays, d).isNotEmpty()) return ThemeState("geburtstag", "geburtstag")

        if ((d.monthValue == 12 && d.dayOfMonth == 31) || (d.monthValue == 1 && d.dayOfMonth == 1))
            return ThemeState("neujahr", "neujahr")   // Silvester und Neujahr: unabhängig vom Fest

        if (fest == "weihnachten") {
            val ersterAdvent = adventSunday(d.year, 1)
            if (!d.isBefore(ersterAdvent) && d.isBefore(LocalDate.of(d.year, 12, 24))) {   // auch ein 1. Advent im November
                val n = (1..4).firstOrNull { d == adventSunday(d.year, it) }
                if (n != null) return ThemeState("weihnachten", "advent$n")   // Adventkranz nur am Adventsonntag
                if (d.monthValue == 12 && d.dayOfMonth == 6) return ThemeState("weihnachten", "stiefel")   // Nikolaus
                val tage = ChronoUnit.DAYS.between(ersterAdvent, d).toInt()
                return ThemeState("weihnachten", ADVENT_MOTIVE[tage % ADVENT_MOTIVE.size])   // sonst jeden Tag ein anderes Bild
            }
            if ((d.monthValue == 12 && d.dayOfMonth >= 24) || (d.monthValue == 1 && d.dayOfMonth <= 6))
                return ThemeState("weihnachten", when (d.monthValue to d.dayOfMonth) {   // Krippe, Engel, Stern zu Dreikönig, sonst Christbaum
                    12 to 24 -> "krippe"; 12 to 26 -> "engel"; 1 to 6 -> "stern"; else -> "weihnachten"
                })
        }

        if (fest == "chanukka") {
            for (y in intArrayOf(d.year, d.year - 1)) {
                val first = hanukkahFirstDay(y)
                val eve = first.minusDays(1)
                val lit = ChronoUnit.DAYS.between(eve, d) + (if (now.hour >= 16) 1 else 0)
                if (!d.isBefore(eve) && !d.isAfter(first.plusDays(7)) && lit >= 1) {
                    val n = minOf(8L, lit).toInt()
                    return ThemeState("chanukka", "chanukka$n", n)
                }
            }
        }

        if (fest == "ramadan") {
            val off = settings.islamicOffset.coerceIn(-2, 2)
            for (y in intArrayOf(d.year, d.year - 1))
                for (first in eidAlFitrDays(y, off))
                    if (!d.isBefore(first) && !d.isAfter(first.plusDays(2)))
                        return ThemeState("zuckerfest", ZUCKERFEST_MOTIVE[ChronoUnit.DAYS.between(first, d).toInt()])
            for (y in intArrayOf(d.year, d.year - 1))
                for ((start, end) in ramadanRanges(y, off))
                    if (!d.isBefore(start) && !d.isAfter(end)) {
                        val tage = ChronoUnit.DAYS.between(start, d).toInt()
                        return ThemeState("ramadan", RAMADAN_MOTIVE[tage % RAMADAN_MOTIVE.size])   // jeden Tag ein anderes Bild
                    }
        }

        if (settings.theme == "saisonal") {
            val s = season(d)
            return ThemeState(s, s)
        }
        return ThemeState(if (settings.theme in COLOR_THEMES) settings.theme else "standard")
    }

    /**
     * Nächster Zeitpunkt (heute), an dem sich das Design ohne Datumswechsel ändert: 16 Uhr während
     * Chanukka (ein weiteres Licht). Tageswechsel deckt Rules.nextChange ab. null = keiner.
     */
    fun nextChange(now: LocalDateTime, settings: ThemeSettings): LocalDateTime? {
        if (settings.festival != "chanukka" || now.hour >= 16) return null
        val d = now.toLocalDate()
        for (y in intArrayOf(d.year, d.year - 1)) {
            val first = hanukkahFirstDay(y)
            if (!d.isBefore(first.minusDays(1)) && !d.isAfter(first.plusDays(7))) return d.atTime(16, 0)
        }
        return null
    }
}
