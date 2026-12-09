package de.stundenplanwidget.app

import de.stundenplanwidget.app.core.Feste
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * Schmuckbilder: assets/decor/ ist die einzige Quelle, Gradle macht daraus beim Bauen die Ressourcen (generateDecor, RFB-41).
 * Dieser Test sorgt dafür, dass kein Bild ohne Zuordnung bleibt: ein neues Bild ohne Zweig in Themes.ornament fehlte sonst
 * im Widget, ohne dass es jemand merkt. Arbeitsverzeichnis ist app/ (Gradle).
 */
class SchmuckTest {
    private val decor = File("../../assets/decor")

    private fun bilder() = decor.listFiles { f -> f.extension == "png" }!!.map { it.nameWithoutExtension }.sorted()

    @Test fun jedesBildHatEineRessource() {
        assertTrue("Bilder gefunden: ${bilder().size}", bilder().size >= 50)
        for (name in bilder()) assertNotEquals("Themes.ornament kennt „$name“ nicht", 0, Themes.ornament(name))
    }

    @Test fun jedesBildAusDemKernIstEinePngDatei() {
        assertEquals(emptyList<String>(), Feste.ORNAMENTS.filter { it !in bilder() })
    }

    @Test fun jedesBildAusDenGemeinsamenFaellenHatEineRessource() {
        val doc = org.json.JSONObject(File("../../gemeinsam/faelle/feste.json").readText())
        val verlaeufe = doc.getJSONArray("verlaeufe")
        val namen = HashSet<String>()
        for (i in 0 until verlaeufe.length()) {
            val z = verlaeufe.getJSONObject(i).getJSONArray("zeitraeume")
            for (j in 0 until z.length()) z.getJSONArray(j).getString(3).takeIf { it.isNotEmpty() }?.let(namen::add)
        }
        assertTrue(namen.size > 20)
        for (name in namen) assertNotEquals("Themes.ornament kennt „$name“ nicht", 0, Themes.ornament(name))
    }
}
