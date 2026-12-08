package de.stundenplanwidget.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Info-Seite der App: Lizenztext und Versionszeilen. Arbeitsverzeichnis ist app/ (Gradle). */
class AboutAppTest {
    /** Der Lizenztext der Info entsteht beim Bauen aus der LICENSE des Repos (Gradle: generateLicense) und ist unverändert (MIT). */
    @Test fun licenseTextIsTheRepoLicense() {
        val built = File("build/generated/lizenz/res/raw/lizenz.txt").readText()   
        assertEquals(File("../../LICENSE").readText(), built)
        assertTrue(built.startsWith("MIT License"))
    }

    @Test fun debugInfoLines() {
        assertEquals("Stundenplan-Widget 2.0.0\nAndroid 14 (API 34)", DebugInfo.text("2.0.0", "14 (API 34)"))
    }
}
