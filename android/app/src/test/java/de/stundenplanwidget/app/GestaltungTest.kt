package de.stundenplanwidget.app

import de.stundenplanwidget.app.core.Feste
import de.stundenplanwidget.app.core.ThemeState
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * Farben der Gestaltung (docs/gestaltung/tokens.json) in den Android-Ressourcen und in Feste.PALETTES.
 * Arbeitsverzeichnis = app/ (Gradle) oder -Dstundenplan.res / -Dstundenplan.tokens.
 */
class GestaltungTest {
    private val res = System.getProperty("stundenplan.res")?.takeIf { it.isNotEmpty() }?.let(::File) ?: File("src/main/res")
    private val tokens = JSONObject(
        (System.getProperty("stundenplan.tokens")?.takeIf { it.isNotEmpty() }?.let(::File)
            ?: File("../../docs/gestaltung/tokens.json")).readText())

    /** Token → (hell, dunkel), Werte groß geschrieben ohne #. */
    private val colors: Map<String, Pair<String, String>> = buildMap {
        val list = tokens.getJSONObject("color").getJSONArray("tokens")
        for (i in 0 until list.length()) {
            val t = list.getJSONObject(i)
            val v = t.get("value")
            put(t.getString("name"), if (v is JSONObject) hex(v.getString("light")) to hex(v.getString("dark")) else hex(v as String) to hex(v))
        }
    }

    private fun hex(s: String) = s.removePrefix("#").uppercase()

    /** <color name="…">#…</color> einer Ressourcendatei; Verweise (@android:color/…) bleiben außen vor. */
    private fun resColors(dir: String, file: String = "colors.xml"): Map<String, String> =
        Regex("""<color name="(\w+)">#([0-9A-Fa-f]{6,8})</color>""").findAll(File(res, "$dir/$file").readText())
            .associate { it.groupValues[1] to it.groupValues[2].uppercase() }

    private fun solid(dir: String, name: String): String =
        Regex("""<solid android:color="#([0-9A-Fa-f]{6,8})" />""").find(File(res, "$dir/$name.xml").readText())!!.groupValues[1].uppercase()

    @Test fun widgetColorsFollowTokens() {
        val light = resColors("values")
        val dark = resColors("values-night")
        // Ressource → Token; screen_bg ist bg der App-Seiten (ohne Material You)
        val names = mapOf("bg" to "bg", "screen_bg" to "bg", "ink" to "ink", "muted" to "muted", "faded" to "faded",
            "line" to "line", "now" to "now", "accent" to "accent", "cancel" to "cancel", "change" to "change",
            "exam" to "exam", "on_status" to "on-status", "tinte" to "tinte")
        assertEquals(names.keys, light.keys)
        assertEquals(names.keys, dark.keys)
        for ((r, t) in names) {
            assertEquals("hell $r", colors.getValue(t).first, light[r])
            assertEquals("dunkel $r", colors.getValue(t).second, dark[r])
        }
        assertEquals("App-Symbol", colors.getValue("tinte").first, resColors("values", "icon.xml")["icon_bg"])
    }

    /** Ab Android 12 kommen nur bg, ink, muted, now und accent aus Material You, die Statusfarben nie; im Hellen folgt control (gefüllte Bedienelemente) accent. */
    @Test fun materialYouOnlyForBaseColors() {
        val base = setOf("bg", "ink", "muted", "now", "accent")
        fun names(dir: String) = Regex("""<color name="(\w+)">""").findAll(File(res, "$dir/colors.xml").readText()).map { it.groupValues[1] }.toSet()
        assertEquals("values-v31", base + "control", names("values-v31"))
        assertTrue("""<color name="control">@color/accent</color>""" in File(res, "values-v31/colors.xml").readText())
        assertEquals("values-night-v31", base, names("values-night-v31"))   // dunkel ist control schon accent
    }

    /**
     * Gefüllte Bedienelemente (angehakte Felder, Auswahlpunkte, Fokuslinie): hell tinte, dunkel accent (tinte hat auf dem
     * dunklen Grund nur 2,4:1). Text und Links bleiben accent, Fehler cancel (docs/gestaltung/README.md, „Einstellungen“).
     */
    @Test fun filledControlsAreTinteLightAndAccentDark() {
        for ((dir, want) in listOf("values" to "tinte", "values-night" to "accent")) {
            assertTrue(dir, """<color name="control">@color/$want</color>""" in File(res, "$dir/colors.xml").readText())
            val theme = File(res, "$dir/themes.xml").readText()
            assertTrue(dir, """<item name="android:colorControlActivated">@color/control</item>""" in theme)
            assertTrue(dir, """<item name="android:colorAccent">@color/accent</item>""" in theme)   // Text (Dialogknöpfe, Links)
        }
    }

    /** Gruppen-Überschriften der Einstellungen und der Info in der Textfarbe, Links in accent. */
    @Test fun sectionHeadingsUseInkLinksAccent() {
        val themes = File(res, "values/themes.xml").readText()
        fun color(style: String) = Regex("""<style name="$style">.*?android:textColor">@color/(\w+)<""", RegexOption.DOT_MATCHES_ALL).find(themes)!!.groupValues[1]
        assertEquals("ink", color("Section"))
        assertEquals("accent", color("Link"))
    }

    @Test fun seasonalPalettesFollowTokens() {
        val palettes = tokens.getJSONObject("seasonal").getJSONObject("palettes")
        val templates = tokens.getJSONObject("templates").getJSONObject("palettes")
        assertEquals(templates.keys().asSequence().toSet(), Feste.COLOR_THEMES.keys)
        for (key in Feste.COLOR_THEMES.keys) {
            assertEquals(templates.getJSONObject(key).getString("name"), Feste.COLOR_THEMES[key])
            palettes.put(key, templates.getJSONObject(key))
        }
        val keys = palettes.keys().asSequence().toSet()
        assertEquals(keys, Feste.PALETTES.keys)
        for (key in keys) {
            val p = palettes.getJSONObject(key)
            val (dark, light) = Feste.PALETTES.getValue(key)
            for ((mode, pal) in listOf("light" to light, "dark" to dark)) {
                val t = p.getJSONObject(mode)
                assertEquals("$key $mode bg", hex(t.getString("bg")), pal.bg)
                assertEquals("$key $mode accent", hex(t.getString("accent")), pal.accent)
                if (key != "standard") {
                    val dir = if (mode == "light") "drawable" else "drawable-night"
                    assertEquals("$dir/bg_$key", hex(t.getString("bg")), solid(dir, "bg_$key"))
                    if (key in Feste.COLOR_THEMES || key in Feste.SEASONS) assertEquals("$dir/row_current_$key", hex(t.getString("now")), solid(dir, "row_current_$key"))
                }
            }
        }
    }

    @Test fun alwaysDarkPillsUseDarkTokens() {
        for (s in listOf("cancel", "change", "exam")) assertEquals(s, colors.getValue(s).second, solid("drawable", "pill_dark_$s"))
    }

    @Test fun statusShapesUseStatusColors() {
        for (s in listOf("cancel", "change", "exam")) {
            val pill = File(res, "drawable/pill_$s.xml").readText()
            assertTrue(s, "@color/$s" in pill && "999dp" in pill)
        }
        for (s in listOf("cancel", "change", "exam", "accent", "muted")) {
            val bar = File(res, "drawable/bar_$s.xml").readText()
            assertTrue(s, "@color/$s" in bar && "android:radius=\"2dp\"" in bar && "android:width=\"4dp\"" in bar)
        }
    }

    /** TD-80: Die Faktoren der Zeilensymbole (Spalte Android) stehen im README der Gestaltung wie im Code. */
    @Test fun symbolFactorsFollowReadme() {
        val readme = (System.getProperty("stundenplan.tokens")?.takeIf { it.isNotEmpty() }?.let(::File)
            ?: File("../../docs/gestaltung/tokens.json")).resolveSibling("README.md").readLines()
        for ((symbol, code) in mapOf("★" to "\u2605", "✉" to "\u2709", "☐" to "\u2610", "✎" to "\u270E")) {
            val row = readme.first { it.startsWith("| $symbol |") }
            val cells = row.split("|").map { it.trim() }.filter { it.isNotEmpty() }
            assertEquals(symbol, cells[3].replace(',', '.').toFloat(), Stil.symbolFaktor(code), 0.0001f)
        }
    }
}
