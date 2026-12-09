package de.stundenplanwidget.app

import de.stundenplanwidget.app.core.WidgetKind
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.w3c.dom.Element
import java.io.File
import javax.xml.parsers.DocumentBuilderFactory

/**
 * Die Vorschau in der Widget-Auswahl des Startbildschirms: Jede Art zeigt ihr eigenes Beispiel
 * (res/layout/widget_preview_<art>.xml). Ein kopierter Eintrag zeigte bei Abwesenheiten und Mitteilungen das Beispiel
 * der Klassenbucheinträge. Arbeitsverzeichnis ist app/ (Gradle).
 */
class WidgetVorschauTest {
    private fun xml(path: String) = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(File(path)).documentElement

    /** Provider-Klasse und Vorschau-Layout je Art; der Stundenplan behielt die Namen aus Version 1. */
    private fun erwartet(kind: WidgetKind): Pair<String, String> {
        val name = kind.name.lowercase()
        return name.replaceFirstChar { it.uppercase() } + "Widget" to (if (kind == WidgetKind.TIMETABLE) "widget_preview" else "widget_preview_$name")
    }

    @Test fun everyKindPointsToItsOwnPreview() {
        val receivers = xml("src/main/AndroidManifest.xml").getElementsByTagName("receiver")
        val used = mutableListOf<String>()
        for (kind in WidgetKind.values()) {
            val (provider, layout) = erwartet(kind)
            val receiver = (0 until receivers.length).map { receivers.item(it) as Element }.firstOrNull { it.getAttribute("android:name") == ".$provider" }
            assertNotNull("kein Empfänger .$provider für $kind", receiver)
            val info = (receiver!!.getElementsByTagName("meta-data").item(0) as Element).getAttribute("android:resource").removePrefix("@xml/")
            val preview = xml("src/main/res/xml/$info.xml").getAttribute("android:previewLayout")
            assertEquals("$kind ($info.xml): previewLayout", "@layout/$layout", preview)
            assertTrue("$layout.xml fehlt", File("src/main/res/layout/$layout.xml").isFile)
            used += preview
        }
        assertEquals("zwei Arten teilen sich eine Vorschau", used.size, used.toSet().size)
    }
}
