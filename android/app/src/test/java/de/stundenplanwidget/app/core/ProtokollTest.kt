package de.stundenplanwidget.app.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import javax.xml.parsers.DocumentBuilderFactory

/**
 * SI-7 für Protokolle (Fehlerbericht crash.txt, Logcat): nur feste Texte, Typ und Aufrufe – keine Namen, Schule,
 * Server oder Meldungen von Ausnahmen. Dazu: Info-Texte, Einzahl im Verbindungstest, Regeln gegen Sicherungen.
 * Arbeitsverzeichnis ist app/ (Gradle), wie bei AboutTest.
 */
class ProtokollTest {
    private val geheim = "Max Muster eltern@gym-musterstadt ${MockDaten.server} 8b /data/user/0/de.stundenplanwidget.app/files/Max"
    private val tabu = listOf("Max", "Muster", "eltern", "gym-musterstadt", MockDaten.server, "8b", "/data/user")

    private fun src(path: String) = File("src/main/$path").readText()

    private fun inner(): Throwable =
        try { throw IllegalStateException(geheim) } catch (e: IllegalStateException) { RuntimeException("außen $geheim", e) }

    @Test fun reportNamesTypeAndCallsButNeverTheMessage() {
        val text = try { throw IllegalStateException(geheim) } catch (e: Exception) { ErrorReport.describe(e) }
        assertTrue(text, text.startsWith("java.lang.IllegalStateException\n"))
        assertTrue(text, "ProtokollTest" in text)   // eigene Aufrufe stehen drin
        for (w in tabu) assertFalse("$w in: $text", w in text)
    }

    @Test fun reportFollowsTheCauseWithoutItsMessage() {
        val text = ErrorReport.describe(inner())
        assertTrue(text, "Caused by: java.lang.IllegalStateException" in text)
        for (w in tabu + "außen") assertFalse("$w in: $text", w in text)
    }

    @Test fun untisExceptionShowsOnlyItsFixedText() {
        val e = UntisException(-8504, "Falsches Passwort für eltern bei gym-musterstadt", "Benutzername oder Passwort falsch.")
        val text = ErrorReport.describe(e)
        assertTrue(text, text.startsWith("de.stundenplanwidget.app.core.UntisException (-8504: Benutzername oder Passwort falsch.)\n"))
        for (w in tabu) assertFalse("$w in: $text", w in text)
    }

    @Test fun crashLogWritesNoMessageAndNoAccountLabel() {
        val log = src("java/de/stundenplanwidget/app/CrashLog.kt")
        assertTrue(log.contains("ErrorReport.describe(e)"))
        assertFalse("stackTraceToString schreibt die Meldung", log.contains("stackTraceToString"))
        val logLine = log.lines().first { "Log.e(" in it }
        assertFalse("Logcat: kein Throwable (seine Meldung stünde im Protokoll): $logLine", Regex("""Log\.e\([^)]*,\s*e\)""").containsMatchIn(logLine))
        // kein Aufruf trägt Benutzer, Schule oder Server in den Ort des Fehlers
        for (f in File("src/main/java").walkTopDown().filter { it.extension == "kt" }) {
            for (l in f.readLines().filter { "CrashLog.record(" in it || "CrashLog.guard(" in it || "CrashLog.thread(" in it })
                assertFalse("${f.name}: $l", Regex("""\$\{?(acc|account|a|it)\.(label|user|school|server|name)""").containsMatchIn(l))
        }
        assertFalse(src("java/de/stundenplanwidget/app/Repository.kt").contains("Abruf \${"))
        // sonst schreibt niemand Fehler in Logcat oder in eine Datei
        for (f in File("src/main/java").walkTopDown().filter { it.extension == "kt" && it.name != "CrashLog.kt" })
            assertFalse("${f.name} ruft Log auf", Regex("""\bLog\.[a-z]\(|printStackTrace|stackTraceToString""").containsMatchIn(f.readText()))
    }

    @Test fun systemGetsOnlyTypeAndStackNotTheMessage() {
        val e = inner()
        val s = ErrorReport.sanitized(e)
        val full = s.stackTraceToString()
        assertEquals("java.lang.RuntimeException", s.javaClass.superclass?.name)
        assertTrue(full, "java.lang.RuntimeException" in full)   // Typ des Originals
        assertTrue(full, "ProtokollTest" in full)                // Stapel des Originals
        assertEquals(null, s.cause)
        for (w in tabu + "außen") assertFalse("$w in: $full", w in full)
        val untis = ErrorReport.sanitized(UntisException(-8504, "Falsches Passwort für eltern", "Benutzername oder Passwort falsch."))
        assertTrue(untis.message!!, "Benutzername oder Passwort falsch." in untis.message!!)
        assertFalse(untis.message!!, "eltern" in untis.message!!)
        // der Handler der App gibt nie die Ausnahme selbst weiter
        assertTrue(src("java/de/stundenplanwidget/app/CrashLog.kt").contains("uncaughtException(t, ErrorReport.sanitized(e))"))
    }

    @Test fun inputHandlersOnTheMainThreadAreGuarded() {
        val acc = src("java/de/stundenplanwidget/app/AccountActivity.kt")
        for (h in listOf("doSearch()", "doTest()", "doSave()", "doRemove()", "parseServerField()", "pick(s)"))
            assertTrue("$h ungeschützt", acc.contains("guarded(") && Regex("""guarded\("[^"]+"\)\s*\{\s*${Regex.escape(h)}""").containsMatchIn(acc))
        assertTrue(acc.contains("guarded(\"Zugang anzeigen\")"))
        assertTrue("Bestätigen von „Entfernen“ ungeschützt", Regex("""setPositiveButton\("Entfernen"\) \{ _, _ ->\s*guarded\(""").containsMatchIn(acc))
        // Zugang einrichten für ein Widget: Anzeige und „Fertig“
        val cfg = src("java/de/stundenplanwidget/app/WidgetConfigActivity.kt")
        assertTrue(cfg.contains("CrashLog.guard(this@WidgetConfigActivity, \"Widget einrichten (anzeigen)\")"))
        assertTrue(cfg.contains("CrashLog.guard(this, \"Widget einrichten (fertig)\") { done() }"))
        // Servermeldungen der Schulsuche gelangen nie in den festen Text für den Bericht
        assertTrue(src("java/de/stundenplanwidget/app/core/Session.kt").contains("RPC_ERRORS[code] ?: \"WebUntis-Fehler\")"))
        // Bildschirmtext bei unerwarteten Fehlern: einer für den Wächter und den Verbindungstest (Typ und Meldung, wie auf den anderen Plattformen)
        assertEquals(3, Regex("""internalError\(""").findAll(acc).count())   // Definition und beide Aufrufer
        assertEquals(1, Regex("""Interner Fehler""").findAll(acc).count())
        assertTrue(src("java/de/stundenplanwidget/app/SettingsActivity.kt").contains("CrashLog.guard(this, \"Jetzt aktualisieren\")"))
    }

    @Test fun singularForExactlyOne() {
        fun kid(l: Int, h: Int, e: Int, entries: Int, abs: Int) = ChildData(
            Child(1235, "Mia Muster", 52, "5a"),
            lessons = List(l) { Lesson(20261207, 800, 845) },
            homework = List(h) { Homework(it.toLong(), "D", 20261208) },
            exams = List(e) { Exam(it.toLong(), 20261208) },
            classreg = List(entries) { ClassregItem("entry", 20261207) } + List(abs) { ClassregItem("absence", 20261207) },
        )
        assertEquals("Mia Muster (5a): 1 Stunde, 1 Hausübung, 1 Test, 1 Klassenbucheintrag, 1 Abwesenheit", Rules.childSummary(kid(1, 1, 1, 1, 1)))
        assertEquals("Mia Muster (5a): 0 Stunden, 2 Hausübungen, 3 Tests, 0 Klassenbucheinträge, 2 Abwesenheiten", Rules.childSummary(kid(0, 2, 3, 0, 2)))
        assertEquals(listOf("0 Mitteilungen/Nachrichten", "1 Mitteilung/Nachricht", "2 Mitteilungen/Nachrichten"), listOf(0, 1, 2).map { Rules.messagesSummary(it) })
    }

    /** Die Info-Texte stehen wie unter Linux in der Info (Layout und AboutActivity). */
    @Test fun aboutTexts() {
        val layout = File("src/main/res/layout/activity_about.xml").readText()
        assertTrue(layout.contains("Inoffizielles Projekt, nicht mit der Untis GmbH verbunden."))
        assertTrue(layout.contains("Keine Werbung, kein Tracking, keine Server außer WebUntis."))
        assertTrue(layout.contains("© 2026 tgd1975 · MIT-Lizenz"))
        val about = src("java/de/stundenplanwidget/app/AboutActivity.kt")
        assertTrue(about.contains("\"Diagnose wird erstellt … (kann eine halbe Minute dauern)\""))
        assertTrue(about.contains("\"Bitte zuerst einen Zugang hinzufügen.\""))
        assertTrue(about.contains("setStatus(Diagnose.FAILED, true)"))
        // „Kopieren“ wird für 2 s zu „Kopiert“, kein Toast
        assertEquals(listOf("Kopieren", "Kopiert", 2000L), listOf(Diagnose.COPY, Diagnose.COPIED, Diagnose.COPIED_MS))
        assertTrue(layout.contains("android:text=\"${Diagnose.COPY}\""))
        assertTrue(about.contains("copy.text = Diagnose.COPIED") && about.contains("copy.postDelayed(reset, Diagnose.COPIED_MS)"))
        assertFalse(about.contains("Versionen kopiert"))
    }

    /** SI-3, SI-6: keine Sicherung und keine Übertragung auf ein anderes Gerät – auch nicht über die Regeln ab Android 12. */
    @Test fun nothingIsBackedUpOrTransferred() {
        val manifest = src("AndroidManifest.xml")
        assertTrue(manifest.contains("android:allowBackup=\"false\""))
        assertTrue(manifest.contains("android:dataExtractionRules=\"@xml/data_extraction_rules\""))
        val doc = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(File("src/main/res/xml/data_extraction_rules.xml"))
        val root = doc.documentElement
        assertEquals("data-extraction-rules", root.tagName)
        for (section in listOf("cloud-backup", "device-transfer")) {
            val nodes = root.getElementsByTagName(section)
            assertEquals(section, 1, nodes.length)
            val excluded = nodes.item(0).childNodes.let { list -> (0 until list.length).map { list.item(it) }.filter { it.nodeName == "exclude" } }
            assertEquals("$section: nichts ist erlaubt", 0, nodes.item(0).childNodes.let { l -> (0 until l.length).count { l.item(it).nodeName == "include" } })
            val domains = excluded.map { it.attributes.getNamedItem("domain").nodeValue }.toSet()
            for (d in listOf("root", "file", "database", "sharedpref", "external", "device_root", "device_file", "device_database", "device_sharedpref")) assertTrue("$section schließt $d aus", d in domains)
            assertTrue(excluded.all { it.attributes.getNamedItem("path").nodeValue == "." })
        }
    }
}
