package de.stundenplanwidget.app

import android.content.Context
import android.widget.Button
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import androidx.lifecycle.Lifecycle
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import de.stundenplanwidget.app.core.CacheJson
import de.stundenplanwidget.app.core.Feste
import de.stundenplanwidget.app.core.Untis
import de.stundenplanwidget.app.core.WidgetKind
import org.json.JSONObject
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Rauchtest auf einem echten Android (Emulator in der CI) gegen tools/mock_untis.py.
 * Der Mock-Server läuft auf dem Rechner; der Emulator erreicht ihn unter 10.0.2.2.
 * Start: ./gradlew connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.mock=http://10.0.2.2:8765
 */
@RunWith(AndroidJUnit4::class)
class DeviceSmokeTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val mock: String get() = InstrumentationRegistry.getArguments().getString("mock") ?: "http://10.0.2.2:8765"

    @Before
    fun reset() {
        ctx.getSharedPreferences("settings", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences("runtime", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.filesDir.listFiles()?.forEach { it.deleteRecursively() }
    }

    @After
    fun noCrashReport() {
        assertFalse("Fehlerbericht vorhanden:\n" + CrashLog.read(ctx), CrashLog.exists(ctx))
    }

    /** Wartet, bis [probe] einen Wert liefert (Netzabruf im Hintergrund). */
    private fun <T : Any> waitFor(millis: Long, probe: () -> T?): T {
        val until = System.currentTimeMillis() + millis
        while (System.currentTimeMillis() < until) {
            probe()?.let { return it }
            Thread.sleep(200)
        }
        throw AssertionError("Zeitüberschreitung nach $millis ms")
    }

    @Test
    fun coreFetchOnDevice() {
        val parent = Untis.fetchAccount(mock, "gym-musterstadt", "eltern", "geheim")
        assertEquals("", parent.error)
        assertEquals(listOf("Max Muster", "Mia Muster"), parent.children.map { it.child.name })
        assertTrue(parent.children.all { it.lessons.isNotEmpty() && it.errors.isEmpty() })
        assertEquals(listOf("8b", "5a"), parent.children.map { it.child.className })
        assertTrue(parent.children[0].homework.isNotEmpty() && parent.children[0].exams.isNotEmpty())
        assertTrue(parent.messages.any { it.kind == "news" } && parent.messages.any { it.kind == "message" })

        val student = Untis.fetchAccount(mock, "gym-musterstadt", "max", "geheim")
        assertEquals(listOf("Max Muster"), student.children.map { it.child.name })

        // Zwischenspeicher mit Androids org.json hin und zurück
        val back = CacheJson.fromJson(JSONObject(CacheJson.toJson(parent).toString()))
        assertEquals(parent.children.map { it.child }, back.children.map { it.child })
        assertEquals(parent.children.map { it.lessons.size }, back.children.map { it.lessons.size })
    }

    @Test
    fun setupAccountLikeAUser() {
        val scenario = ActivityScenario.launch(AccountActivity::class.java)
        scenario.onActivity { a ->
            a.findViewById<EditText>(R.id.server)!!.setText(mock)
            a.findViewById<EditText>(R.id.school)!!.setText("gym-musterstadt")
            a.findViewById<EditText>(R.id.user)!!.setText("eltern")
            a.findViewById<EditText>(R.id.password)!!.setText("geheim")
            a.findViewById<Button>(R.id.test)!!.performClick()
        }
        // Jede Antwort nach „Verbinde …“ ist ein Ergebnis, auch „Keine Verbindung zu …“ – sonst wartet der Test bis zur Zeitüberschreitung
        // und meldet nicht, was die App gezeigt hat. Dass der Emulator den Mock schon erreicht, stellt tools/ci/emulator_netz.sh vorher sicher.
        val status = waitFor(45_000) {
            var t = ""
            scenario.onActivity { t = it.findViewById<TextView>(R.id.status)!!.text.toString() }
            t.takeIf { it.isNotEmpty() && !it.startsWith("Verbinde") }
        }
        assertTrue(status, status.startsWith("Verbindung OK"))
        assertTrue(status, status.contains("Mia Muster"))

        scenario.onActivity { it.findViewById<Button>(R.id.save)!!.performClick() }
        waitFor(10_000) { if (scenario.state == Lifecycle.State.DESTROYED) true else null }
        assertEquals(1, Settings.load(ctx).accounts.size)

        // Die App öffnen – wie nach dem Einrichten, zweimal hintereinander
        repeat(2) {
            ActivityScenario.launch(SettingsActivity::class.java).use { s ->
                assertEquals(Lifecycle.State.RESUMED, s.state)
                s.onActivity { a ->
                    assertEquals(1, a.findViewById<LinearLayout>(R.id.accounts)!!.childCount)
                    assertEquals(2, a.findViewById<LinearLayout>(R.id.kids)!!.childCount)
                }
            }
        }
    }

    @Test
    fun einstellungenSchliessenMitFertig() {
        ActivityScenario.launch(SettingsActivity::class.java).use { s ->
            assertEquals(Lifecycle.State.RESUMED, s.state)
            var knopf: Button? = null
            s.onActivity { a ->
                knopf = a.findViewById<Button>(R.id.done)
                assertEquals("Fertig", knopf!!.text.toString())
                knopf!!.performClick()
            }
            waitFor(10_000) { if (s.state == Lifecycle.State.DESTROYED) true else null }
            assertEquals(Lifecycle.State.DESTROYED, s.state)
        }
    }

    @Test
    fun backgroundRefreshAndWidgetContents() {
        val acc = Settings.saveAccount(ctx, Account(Settings.newAccountId(ctx), mock, "gym-musterstadt", "eltern"), "geheim")
        val data = Repository.refresh(ctx, acc)
        assertEquals("", data.error)
        assertEquals(2, data.children.size)

        UpdateJobService.run(ctx, UpdateJobService.MODE_FORCE)   // wie der Hintergrund-Job
        WidgetRenderer.renderAll(ctx)                            // ohne platzierte Widgets

        val instr = InstrumentationRegistry.getInstrumentation()
        var rows = 0
        for (theme in Feste.DESIGNS) {
            Settings.saveTheme(ctx, theme, "weihnachten", 0)
            val env = WidgetRenderer.env(ctx)
            for (kind in WidgetKind.values()) {
                val screen = WidgetRenderer.screen(ctx, env, 4711, kind)
                rows += screen.rows.size
                instr.runOnMainSync {
                    val parent = FrameLayout(ctx)
                    // RemoteViews wie auf dem Startbildschirm anwenden: prüft Layouts und erlaubte Methoden
                    for (row in screen.rows) RowViews.build(ctx, row, screen.theme).apply(ctx, parent)
                }
            }
        }
        assertTrue("keine einzige Widget-Zeile erzeugt", rows > 0)
    }

    @Test
    fun oldFestivalListBecomesOneFestival() {   // bis 2.0.0-beta: mehrere Feste als Liste gespeichert
        val p = ctx.getSharedPreferences("settings", Context.MODE_PRIVATE)
        p.edit().putString("theme", "saisonal").putString("festivals", "[\"zuckerfest\",\"weihnachten\"]").commit()
        assertEquals("ramadan", Settings.load(ctx).festival)
        Settings.saveTheme(ctx, "saisonal", "chanukka", 0)
        assertEquals("chanukka", Settings.load(ctx).festival)
        assertFalse(p.contains("festivals"))
        Settings.saveTheme(ctx, "saisonal", "", 0)
        assertEquals("", Settings.load(ctx).festival)
    }

    @Test
    fun crashScreenShowsReport() {
        CrashLog.record(ctx, "Test", IllegalStateException("Testabsturz"), fatal = true)
        ActivityScenario.launch(CrashActivity::class.java).use { s ->
            s.onActivity { a ->
                val text = (a.window.decorView.rootView as android.view.ViewGroup).allText()
                // SI-7: Typ und Aufrufe stehen im Bericht, die Meldung der Ausnahme nicht
                assertTrue(text, text.contains("IllegalStateException") && text.contains("Die App ist abgestürzt"))
                assertFalse(text, text.contains("Testabsturz"))
            }
        }
        CrashLog.clear(ctx)
    }

    private fun android.view.View.allText(): String = when (this) {
        is TextView -> text.toString()
        is android.view.ViewGroup -> (0 until childCount).joinToString("\n") { getChildAt(it).allText() }
        else -> ""
    }
}
