package de.stundenplanwidget.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import javax.xml.parsers.DocumentBuilderFactory

/**
 * Regeln, die nur der Quelltext und die Konfiguration der App zeigen – als Wächter, nicht als Spiegel des Codes:
 * SI-7 (nichts Persönliches in Protokolle) und SI-3 und SI-6 (keine Sicherung, keine Übertragung). Arbeitsverzeichnis
 * ist app/ (Gradle).
 */
class QuellenTest {
    private fun kotlinDateien() = (File("src/main/java").walkTopDown() + File("../core/src/main/kotlin").walkTopDown())
        .filter { it.isFile && it.extension == "kt" }.toList()

    /** Nur CrashLog schreibt Fehler in Logcat oder eine Datei, und nie mit der Meldung der Ausnahme (SI-7). */
    @Test fun nobodyLogsExceptionsButCrashLog() {
        val log = File("src/main/java/de/stundenplanwidget/app/CrashLog.kt").readText()
        assertTrue(log.contains("ErrorReport.describe(e)"))
        val app = File("src/main/java/de/stundenplanwidget/app/App.kt").readText()
        assertTrue("der Handler gibt nie die Ausnahme selbst weiter", app.contains("uncaughtException(t, ErrorReport.sanitized(e))"))
        assertFalse("stackTraceToString schreibt die Meldung", log.contains("stackTraceToString"))
        val logLine = log.lines().first { "Log.e(" in it }
        assertFalse("Logcat: kein Throwable (seine Meldung stünde im Protokoll): $logLine", Regex("""Log\.e\([^)]*,\s*e\)""").containsMatchIn(logLine))
        for (f in kotlinDateien().filter { it.name != "CrashLog.kt" })
            assertFalse("${f.name} ruft Log auf", Regex("""\bLog\.[a-z]\(|printStackTrace|stackTraceToString""").containsMatchIn(f.readText()))
    }

    /** Kein Aufruf trägt Benutzer, Schule oder Server in den Ort des Fehlers (er landet im Bericht). */
    @Test fun crashLogLocationsCarryNoAccountData() {
        for (f in kotlinDateien()) {
            for (l in f.readLines().filter { "CrashLog.record(" in it || "CrashLog.guard(" in it || "CrashLog.thread(" in it })
                assertFalse("${f.name}: $l", Regex("""\$\{?(acc|account|a|it)\.(label|user|school|server|name)""").containsMatchIn(l))
        }
        assertFalse(File("src/main/java/de/stundenplanwidget/app/Repository.kt").readText().contains("Abruf \${"))
    }

    /** SI-3, SI-6: keine Sicherung und keine Übertragung auf ein anderes Gerät – auch nicht über die Regeln ab Android 12. */
    @Test fun nothingIsBackedUpOrTransferred() {
        val manifest = File("src/main/AndroidManifest.xml").readText()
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

    /** Der Sofortabruf-Job hat keine Frist (setOverrideDeadline(0) liefe auch ohne Netz); die API zeigt eine Frist von 0 nicht an. */
    @Test fun immediateJobsHaveNoDeadline() {
        assertFalse(File("src/main/java/de/stundenplanwidget/app/Scheduler.kt").readText().contains("setOverrideDeadline"))
    }

    /** SI-3/SI-6: Der Vordergrunddienst ist nicht von außen startbar. */
    @Test fun refreshServiceIsNotExported() {
        val doc = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(File("src/main/AndroidManifest.xml"))
        val services = doc.getElementsByTagName("service")
        val refresh = (0 until services.length).map { services.item(it) }
            .single { it.attributes.getNamedItem("android:name").nodeValue == ".RefreshService" }
        assertEquals("false", refresh.attributes.getNamedItem("android:exported").nodeValue)
        assertEquals("kein intent-filter", 0, (0 until refresh.childNodes.length).count { refresh.childNodes.item(it).nodeName == "intent-filter" })
    }

    /** SI-5 (Nachweis für SI-12): Der Schalter für http:// zum Mock-Server wird in genau einer Stelle gesetzt, nur bei FLAG_DEBUGGABLE. */
    @Test fun httpExceptionIsSetOnlyForDebuggableBuilds() {
        val treffer = kotlinDateien().flatMap { f -> f.readLines().filter { Regex("""\ballowLocalHttp\s*=[^=]""").containsMatchIn(it) }.map { f.name to it } }
        assertEquals(treffer.toString(), 2, treffer.size)   // Http.kt (Vorgabe false) und App.kt
        val (app, http) = treffer.partition { it.first == "App.kt" }
        assertEquals(treffer.toString(), 1, app.size)
        assertTrue(app.single().second, "FLAG_DEBUGGABLE" in app.single().second)
        assertEquals(treffer.toString(), "Http.kt", http.single().first)
        assertTrue(http.single().second, Regex("""var allowLocalHttp\s*=\s*false\b""").containsMatchIn(http.single().second))
    }

    /**
     * Ab API 31 stehen die Zeilen direkt im Widget (RemoteCollectionItems): Ein setRemoteAdapter(Intent) wandelt das System im
     * App-Prozess asynchron um, und der Prozess wird vorher eingefroren. Der Intent-Weg darf nur im Zweig für API < 31 stehen,
     * und die Zahl der Layouttypen ist für Factory und Sammlung dieselbe Konstante.
     */
    @Test fun listIsSetDirectlyFromApi31() {
        val src = File("src/main/java/de/stundenplanwidget/app/WidgetRenderer.kt").readText()
        val intentCalls = Regex("""setRemoteAdapter\(R\.id\.list,\s*svc\)""").findAll(src).toList()
        assertEquals(1, intentCalls.size)
        val direct = src.indexOf("private fun setList")
        val intentPos = intentCalls.single().range.first
        val directReturn = src.indexOf("return", direct)
        assertTrue("Intent-Weg steht nach dem Zweig für API >= 31", direct in 0 until directReturn && directReturn < intentPos)
        assertTrue(src.contains("setRemoteAdapter(R.id.list, listItems(ctx, s.rows, s.theme))"))
        assertTrue(src.contains("if (Build.VERSION.SDK_INT >= 31) {\n            rv.setRemoteAdapter(R.id.list, listItems"))
        assertEquals(2, Regex("""SDK_INT < 31\) mgr\.notifyAppWidgetViewDataChanged""").findAll(src).count())
        assertEquals(2, Regex("""notifyAppWidgetViewDataChanged\\(""").findAll(src).count())   // renderAll, renderOne – beide nur < 31
        assertTrue(File("src/main/java/de/stundenplanwidget/app/WidgetListService.kt").readText().contains("getViewTypeCount() = WidgetRenderer.LIST_VIEW_TYPES"))
    }
}
