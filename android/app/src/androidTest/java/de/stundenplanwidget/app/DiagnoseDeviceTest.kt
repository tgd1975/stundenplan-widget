package de.stundenplanwidget.app

import android.content.Context
import android.widget.Button
import android.widget.TextView
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import de.stundenplanwidget.app.core.Diagnose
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

    @Test
    fun anonymizeOnDevice() {
        assertEquals("2026-12-07", Diagnose.anonymize("2026-12-07", "dueDate"))
        assertEquals("2026-12-07T08:00:00+01:00", Diagnose.anonymize("2026-12-07T08:00:00+01:00", "start"))
        assertEquals("08:45", Diagnose.anonymize("08:45", "x"))
        assertEquals("STUDENT", Diagnose.anonymize("STUDENT", "type"))
        assertEquals("<Text, 10 Zeichen>", Diagnose.anonymize("Max Muster", "displayName"))
        val list = Diagnose.anonymize(JSONArray(listOf("a", "b", "c", "d")), "x") as JSONArray
        assertEquals("… 4 Einträge insgesamt", list.getString(3))
    }

    @Test
    fun reportAgainstMockOnDevice() {
        Untis.allowLocalHttp = true
        val entry = Diagnose.accountEntry(1) { trace -> Untis.fetchAccount(mock, "gym-musterstadt", "eltern", "geheim", trace = trace) }
        val report = Diagnose.report(listOf(entry))
        for (w in listOf("Max Muster", "Mia Muster", "geheim", "Gymnasium Musterstadt")) assertFalse("im Bericht: $w", report.contains(w))
        val a = JSONObject(report).getJSONArray("accounts").getJSONObject(0)
        assertTrue(a.isNull("error"))
        assertEquals(2, a.getInt("children"))
        assertTrue(a.getJSONArray("calls").length() > 5)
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
