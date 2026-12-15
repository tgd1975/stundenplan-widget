package de.stundenplanwidget.app

import de.stundenplanwidget.app.core.WidgetKind
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.w3c.dom.Element
import java.io.File
import javax.xml.parsers.DocumentBuilderFactory

/**
 * Sperrbildschirm (SB-3, SBE-5): Ab Android 16 QPR2 bietet das System jedes Widget am Sperrbildschirm an, das sich nicht
 * mit „not_keyguard“ ausnimmt. Klassenbuch, Abwesenheiten, Mitteilungen, Übersicht und Sammel tragen das in
 * res/xml-v36/ (nur dieser Ordner kennt die Kategorie, ältere Android-Versionen bleiben wie sie waren); Nächste Stunde,
 * Stundenplan, Tests und Hausübungen bleiben erlaubt. Arbeitsverzeichnis ist app/ (Gradle).
 */
class WidgetSperrbildschirmTest {
    private val gesperrt = setOf(WidgetKind.CLASSREG, WidgetKind.ABSENCES, WidgetKind.MESSAGES, WidgetKind.COMBINED, WidgetKind.OVERVIEW)

    private fun xml(path: String) = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(File(path)).documentElement

    /** Name der Provider-Datei je Art, aus dem Manifest. */
    private fun infoName(kind: WidgetKind): String {
        val provider = kind.name.lowercase().replaceFirstChar { it.uppercase() } + "Widget"
        val receivers = xml("src/main/AndroidManifest.xml").getElementsByTagName("receiver")
        val receiver = (0 until receivers.length).map { receivers.item(it) as Element }.firstOrNull { it.getAttribute("android:name") == ".$provider" }
        assertNotNull("kein Empfänger .$provider für $kind", receiver)
        return (receiver!!.getElementsByTagName("meta-data").item(0) as Element).getAttribute("android:resource").removePrefix("@xml/")
    }

    /** Die Kategorien aus `widgetCategory`: Namen oder die Zahl (compileSdk 35 kennt „not_keyguard“ nicht, die Zahl 8 ist es). */
    private fun kategorien(datei: String): Set<String> {
        val wert = xml(datei).getAttribute("android:widgetCategory")
        assertTrue("$datei: widgetCategory fehlt", wert.isNotEmpty())
        wert.toIntOrNull()?.let { zahl ->
            return mapOf(1 to "home_screen", 2 to "keyguard", 4 to "searchbox", 8 to "not_keyguard").filterKeys { zahl and it != 0 }.values.toSet()
        }
        return wert.split("|").toSet()
    }

    private fun attribute(datei: String): Map<String, String> {
        val a = xml(datei).attributes
        return (0 until a.length).associate { a.item(it).nodeName to a.item(it).nodeValue }.filterKeys { it != "android:widgetCategory" }
    }

    @Test fun genauDieFuenfHeiklenSindAusgesperrt() {
        for (kind in WidgetKind.values()) {
            val info = infoName(kind)
            val basis = "src/main/res/xml/$info.xml"
            val neu = File("src/main/res/xml-v36/$info.xml")
            assertFalse("$kind: $info.xml in xml/ darf not_keyguard nicht nennen (ältere Android-Versionen bleiben unverändert)", "not_keyguard" in kategorien(basis))
            if (kind in gesperrt) {
                assertTrue("$kind: xml-v36/$info.xml fehlt", neu.isFile)
                val k = kategorien(neu.path)
                assertTrue("$kind: not_keyguard fehlt in $k", "not_keyguard" in k)
                assertTrue("$kind: home_screen muss bleiben, sonst fehlt das Widget am Startbildschirm", "home_screen" in k)
                assertFalse("$kind: keyguard widerspricht not_keyguard", "keyguard" in k)
                assertEquals("$kind: xml-v36/$info.xml weicht außer der Kategorie von xml/$info.xml ab", attribute(basis), attribute(neu.path))
            } else {
                assertFalse("$kind darf am Sperrbildschirm erscheinen (SBE-5), xml-v36/$info.xml darf es nicht geben", neu.exists())
            }
        }
    }

    @Test fun imOrdnerV36LiegenNurDieFuenf() {
        val dateien = File("src/main/res/xml-v36").listFiles()!!.map { it.name }.toSet()
        assertEquals(gesperrt.map { infoName(it) + ".xml" }.toSet(), dateien)
    }
}
