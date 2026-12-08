package de.stundenplanwidget.app.core

import de.stundenplanwidget.app.core.Faelle.abschnitt
import de.stundenplanwidget.app.core.Faelle.objects
import de.stundenplanwidget.app.core.Faelle.tag
import org.json.JSONArray
import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime

/**
 * Feste und Jahreszeiten (gemeinsam/faelle/feste.json) gegen den Kern: Kalender 2023–2035 (Advent, Chanukka, Ramadan,
 * Zuckerfest), Geburtstage und für jede Einstellung das Design und Schmuckbild jedes Tages. Ersetzt die kopierten Tests.
 */
class FaelleFesteTest {
    private val doc = Faelle.laden("feste.json")

    private fun paare(a: JSONArray) = (0 until a.length()).map { a.getJSONArray(it).let { p -> p.getString(0) to p.getString(1) } }

    @Test fun kalender() {
        val jahre = abschnitt(doc, "kalender", 13)
        assertEquals((2023..2035).toList(), jahre.map { it.getInt("jahr") })
        for (k in jahre) {
            val j = k.getInt("jahr")
            assertEquals("$j Advent", (0 until 4).map { k.getJSONArray("advent").getString(it) }, (1..4).map { Feste.adventSunday(j, it).toString() })
            assertEquals("$j Chanukka", k.getString("chanukka_erster_tag"), Feste.hanukkahFirstDay(j).toString())
            assertEquals("$j Ramadan", paare(k.getJSONArray("ramadan")), Feste.ramadanRanges(j).map { it.first.toString() to it.second.toString() })
            assertEquals("$j Zuckerfest", (0 until k.getJSONArray("zuckerfest_erster_tag").length()).map { k.getJSONArray("zuckerfest_erster_tag").getString(it) },
                Feste.eidAlFitrDays(j).map { it.toString() })
        }
    }

    private fun kinder(a: JSONArray) = paare(a)

    @Test fun geburtstage() {
        for (f in abschnitt(doc, "geburtstage")) {
            val soll = f.getJSONArray("ergebnis").let { a -> (0 until a.length()).map { a.getJSONArray(it).getString(0) to a.getJSONArray(it).getInt(1) } }
            val ist = Feste.birthdayToday(kinder(f.getJSONArray("kinder")), tag(f.getString("tag")))
            assertEquals(f.toString(), soll.map { it.first }, ist)
        }
        for (f in abschnitt(doc, "design_am_geburtstag")) {
            val t = Feste.themeFor(LocalDateTime.of(tag(f.getString("tag")), LocalTime.NOON), ThemeSettings("saisonal", f.getString("fest")),
                kinder(f.getJSONArray("kinder")))
            assertEquals(f.toString(), listOf(f.getJSONArray("ergebnis").getString(0), f.getJSONArray("ergebnis").getString(1)), listOf(t.key, t.ornament))
        }
    }

    @Test fun verlaeufeTagFuerTag() {
        for (v in abschnitt(doc, "verlaeufe", 9)) {
            val einst = ThemeSettings(v.getString("design"), v.getString("fest"), v.getInt("versatz"))
            val stunde = v.getString("uhrzeit").substring(0, 2).toInt()
            var erwartet = LocalDate.of(2023, 1, 1)
            val zeitraeume = v.getJSONArray("zeitraeume")
            for (i in 0 until zeitraeume.length()) {
                val z = zeitraeume.getJSONArray(i)
                assertEquals("${v.getString("name")}: Lücke oder Überlappung", erwartet, tag(z.getString(0)))
                var d = tag(z.getString(0))
                while (!d.isAfter(tag(z.getString(1)))) {
                    val t = Feste.themeFor(LocalDateTime.of(d, LocalTime.of(stunde, 0)), einst)
                    assertEquals("${v.getString("name")} $d", z.getString(2) to z.getString(3), t.key to t.ornament)
                    d = d.plusDays(1)
                }
                erwartet = d
            }
            assertEquals("${v.getString("name")}: die Zeiträume enden nicht am 31.12.2035", LocalDate.of(2036, 1, 1), erwartet)
        }
    }
}
