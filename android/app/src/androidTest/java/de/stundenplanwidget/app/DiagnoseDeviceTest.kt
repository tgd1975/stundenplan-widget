package de.stundenplanwidget.app

import android.content.Context
import android.widget.Button
import android.widget.TextView
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import de.stundenplanwidget.app.core.Diagnose
import de.stundenplanwidget.app.core.ExactJson
import de.stundenplanwidget.app.core.Http
import de.stundenplanwidget.app.core.JsonNumber
import de.stundenplanwidget.app.core.Session
import de.stundenplanwidget.app.core.Untis
import org.json.JSONArray
import org.json.JSONObject
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Info und Diagnose auf einem echten Android: Der Regex-Dialekt (ICU) und org.json sind hier die
 * des Systems, nicht die der JVM-Tests. Der Mock-Server läuft auf dem Rechner (10.0.2.2).
 */
@RunWith(AndroidJUnit4::class)
class DiagnoseDeviceTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val mock: String get() = InstrumentationRegistry.getArguments().getString("mock") ?: "http://10.0.2.2:8765"

    @After
    fun noCrashReport() {
        assertFalse("Fehlerbericht vorhanden:\n" + CrashLog.read(ctx), CrashLog.exists(ctx))
    }

    /**
     * Die Fälle aus diagnose.json (dieselbe Datei wie in den JVM-Tests), hier mit den Typen des Systems: ICU-Regex
     * und Androids org.json für die Ausgabe. Die Eingabe liest wie in der App [ExactJson] (Zahlen mit Rohtext).
     */
    @Test
    fun sharedCasesOnDevice() {
        @Suppress("UNCHECKED_CAST")
        val doc = ExactJson.parse(javaClass.getResource("/faelle/diagnose.json")!!.readText()) as Map<String, Any?>
        @Suppress("UNCHECKED_CAST")
        val cases = doc["faelle"] as List<Map<String, Any?>>
        assertTrue("Fälle gelesen: ${cases.size}", cases.size >= 61)
        for (c in cases) {
            val ids = HashMap<String, Int>()
            val input = c["eingabe"] as List<*>
            val expected = c["erwartet"] as List<*>
            for (i in input.indices)
                assertEquals("${c["name"]} [$i]", canon(expected[i]), canon(Diagnose.anonymize(input[i], ids = ids)))
        }
    }

    /** Vergleichbare Form: Schlüssel sortiert, Zahlen nach ihrem Wert (0.0 = 0). */
    private fun canon(v: Any?): String = when (v) {
        is Map<*, *> -> v.entries.map { it.key.toString() to it.value }.sortedBy { it.first }
            .joinToString(",", "{", "}") { "\"${it.first}\":" + canon(it.second) }
        is JSONObject -> v.keys().asSequence().sorted().joinToString(",", "{", "}") { "\"$it\":" + canon(v.opt(it)) }
        is List<*> -> v.joinToString(",", "[", "]") { canon(it) }
        is JSONArray -> (0 until v.length()).joinToString(",", "[", "]") { canon(v.opt(it)) }
        is String -> "\"" + v.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n") + "\""
        null, JSONObject.NULL -> "null"
        is Number, is JsonNumber -> "#" + Diagnose.valueKey(v)
        else -> v.toString()
    }

    /** Die festen Texte des Keystores: analog zu den Schlüsselbund-Einträgen der Datei, ohne Text des Systems. */
    @Test
    fun keystoreTextsMatchTheSharedTemplates() {
        @Suppress("UNCHECKED_CAST")
        val texts = (ExactJson.parse(javaClass.getResource("/faelle/diagnose.json")!!.readText()) as Map<String, Any?>)["fehlertexte"]
            as List<Map<String, Any?>>
        fun vorlage(art: String): String = texts.first { it["art"] == art }["vorlage"].toString().replace("Schlüsselbund", "Android-Keystore")
        // Lesen: ein Eintrag, den der Keystore nicht entschlüsseln kann
        val read = try { Crypto.decryptChecked("v1:AAAA"); null } catch (e: de.stundenplanwidget.app.core.UntisException) { e }!!
        assertEquals(vorlage("schluesselbund_lesen"), read.report())
        assertEquals("", Crypto.decrypt("v1:AAAA"))   // die App selbst zeigt dann wie bisher „kein Passwort“
        // Kein Passwort gespeichert
        val none = try { Session("https://${InstrumentationRegistry.getArguments().getString("fiktiverServer")!!}", "x").login("max", ""); null } catch (e: de.stundenplanwidget.app.core.UntisException) { e }!!
        assertEquals(vorlage("kein_passwort"), none.report())
    }

    @Test
    fun reportAgainstMockOnDevice() {
        Http.allowLocalHttp = true
        val ids = HashMap<String, Int>()
        val entry = Diagnose.accountEntry(1, ids) { trace -> Untis.fetchAccount(mock, "gym-musterstadt", "eltern", "geheim", trace = trace) }
        val report = Diagnose.report(listOf(entry))
        for (w in listOf("Max Muster", "Mia Muster", "geheim", "Gymnasium Musterstadt")) assertFalse("im Bericht: $w", report.contains(w))
        val a = JSONObject(report).getJSONArray("accounts").getJSONObject(0)
        assertTrue(a.isNull("error"))
        assertEquals(2, a.getInt("children"))
        assertTrue(a.getJSONArray("calls").length() > 5)
        assertFalse("Schrägstriche ohne Maskierung", report.contains("\\/"))
        assertTrue("Ersatznummern", ids.size >= 3 && ids.values.toSortedSet().toList() == (1..ids.size).toList())
    }

    @Test
    fun aboutPageShowsVersions() {
        ActivityScenario.launch(AboutActivity::class.java).use { scenario ->
            scenario.onActivity { a ->
                val info = a.findViewById<TextView>(R.id.debug_info).text.toString()
                assertTrue(info, info.startsWith("Stundenplan-Widget ") && info.contains("Android ") && info.contains("(API "))
                assertTrue(a.findViewById<TextView>(R.id.version).text.startsWith("Version "))
                assertTrue(a.findViewById<Button>(R.id.diagnose).isEnabled)
            }
        }
    }
}
