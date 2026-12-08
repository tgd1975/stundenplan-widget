package de.stundenplanwidget.app.core

import de.stundenplanwidget.app.DebugInfo
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Info-Seite: Adressen, Lizenztext und Versionszeilen. */
class AboutTest {
    @Test fun linksAreHttps() {
        for (u in listOf(Links.WEBSITE, Links.ANLEITUNG, Links.QUELLTEXT, Links.PROBLEM)) assertTrue(u, u.startsWith("https://"))
        assertEquals("https://tgd1975.github.io/stundenplan-widget/anleitung/android/", Links.ANLEITUNG)
    }

    /** Der Lizenztext der Info entsteht beim Bauen aus der LICENSE des Repos (Gradle: generateLicense) und ist unverändert (MIT). */
    @Test fun licenseTextIsTheRepoLicense() {
        val built = File("build/generated/lizenz/res/raw/lizenz.txt").readText()   // Arbeitsverzeichnis app/ (Gradle)
        assertEquals(File("../../LICENSE").readText(), built)
        assertTrue(built.startsWith("MIT License"))
    }

    @Test fun debugInfoLines() {
        assertEquals("Stundenplan-Widget 2.0.0\nAndroid 14 (API 34)", DebugInfo.text("2.0.0", "14 (API 34)"))
    }

    /** Dasselbe Beispiel wie in linux/test_stundenplan.py (Info.BEISPIEL), Swift und Windows. */
    @Test fun deviceLinkExample() {
        assertEquals(
            "https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml&plattform=Linux%20%28Conky%29" +
                "&geraet=M%C3%BCller%20Laptop%20X1&system=Ubuntu%2024.04.1%20LTS%2C%20GNOME%20%28wayland%29&version=2.0.0-beta.7",
            Links.geraetLink("Linux (Conky)", "Müller Laptop X1", "Ubuntu 24.04.1 LTS, GNOME (wayland)", "2.0.0-beta.7"))
    }

    @Test fun deviceLinkEmptyValuesAndSpecialCharacters() {
        assertEquals(Links.GERAET_VORLAGE + "&plattform=Android&system=Android%2015&version=2.0.0",
            Links.geraetLink("Android", "  ", "Android 15", " 2.0.0 "))
        assertEquals(Links.GERAET_VORLAGE + "&plattform=iPhone%20oder%20iPad&geraet=a%26b%3Dc%2Bd%2Fe%25%23%27%2A~_.-",
            Links.geraetLink("iPhone oder iPad", "a&b=c+d/e%#'*~_.-", "", ""))
        assertEquals(Links.GERAET_VORLAGE + "&plattform=Mac", Links.geraetLink("Mac", "", "", ""))
        assertTrue(Links.geraetLink("Android", "x", "y", "z").startsWith("https://"))   // SI-5
        assertEquals("Android", Links.PLATTFORM)
    }

    /** SI-7: nur die vier Felder der Vorlage, kein weiterer Parameter. */
    @Test fun deviceLinkOnlyTemplateFields() {
        val link = Links.geraetLink(Links.PLATTFORM, "Google Pixel 7", "Android 15", "2.0.0")
        val names = link.substringAfter("?").split("&").map { it.substringBefore("=") }
        assertEquals(listOf("template", "plattform", "geraet", "system", "version"), names)
    }

    @Test fun deviceModel() {
        assertEquals("samsung SM-S918B", Links.geraetModell("samsung", "SM-S918B"))
        assertEquals("LENOVO 20XW", Links.geraetModell("LENOVO", "LENOVO 20XW"))
        assertEquals("Pixel 7", Links.geraetModell("", "Pixel 7"))
        assertEquals("Dell", Links.geraetModell("Dell", ""))
        assertEquals("", Links.geraetModell(null, null))
    }
}
