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

    /** res/raw/lizenz.txt ist die LICENSE des Repos (MIT). */
    @Test fun licenseTextIsTheRepoLicense() {
        val res = System.getProperty("stundenplan.res")?.takeIf { it.isNotEmpty() }?.let(::File) ?: File("src/main/res")
        val repo = File(res, "raw/lizenz.txt").readText()
        assertEquals(File("../../LICENSE").readText(), repo)   // Arbeitsverzeichnis app/ (Gradle)
        assertTrue(repo.startsWith("MIT License"))
    }

    @Test fun debugInfoLines() {
        assertEquals("Stundenplan-Widget 2.0.0\nAndroid 14 (API 34)", DebugInfo.text("2.0.0", "14 (API 34)"))
    }
}
