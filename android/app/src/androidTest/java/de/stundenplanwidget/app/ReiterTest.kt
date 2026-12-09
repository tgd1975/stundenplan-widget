package de.stundenplanwidget.app

import android.appwidget.AppWidgetHost
import android.appwidget.AppWidgetHostView
import android.appwidget.AppWidgetManager
import android.content.ComponentName
import android.content.Context
import android.graphics.Bitmap
import android.os.SystemClock
import android.util.Log
import android.view.MotionEvent
import android.view.View
import android.widget.FrameLayout
import android.widget.TextView
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import de.stundenplanwidget.app.core.Section
import de.stundenplanwidget.app.core.Untis
import de.stundenplanwidget.app.core.WidgetKind
import de.stundenplanwidget.app.core.WidgetSpec
import org.junit.After
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.net.HttpURLConnection
import java.net.URL
import java.time.LocalDate

/**
 * Reiter des Sammelwidgets, wie ein Startbildschirm sie benutzt: ein AppWidgetHost holt die RemoteViews vom
 * Provider, ein echter Fingertipp (Pointer-Ereignisse) löst den PendingIntent des Reiters aus. Nach jedem Tipp muss
 * die Hervorhebung des Reiters (Pixel im Bildschirmfoto) und die Liste (Zeilen des Adapters) zum angetippten Bereich
 * passen – und zwar bei jedem Tipp, auch beim Zurück auf einen Reiter von vorhin und schnell hintereinander.
 */
@RunWith(AndroidJUnit4::class)
class ReiterTest {
    private val inst get() = InstrumentationRegistry.getInstrumentation()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val mock: String get() = InstrumentationRegistry.getArguments().getString("mock") ?: "http://10.0.2.2:8765"
    private val sh get() = inst.uiAutomation

    private var id = 0
    private lateinit var konto: Account
    private val tag = LocalDate.of(2026, 11, 9)
    private lateinit var host: AppWidgetHost
    private lateinit var hostView: AppWidgetHostView

    private fun shell(cmd: String) {
        sh.executeShellCommand(cmd).use { f -> java.io.FileInputStream(f.fileDescriptor).readBytes() }
    }

    @Before
    fun aufbauen() {
        URL("$mock/_config?bilder=1&heute=20261109").openConnection().let { (it as HttpURLConnection).apply { check(responseCode == 200) } }
        ctx.getSharedPreferences("settings", Context.MODE_PRIVATE).edit().clear().commit()
        val acc = Settings.saveAccount(ctx, Account(Settings.newAccountId(ctx), mock, "gym-musterstadt", "eltern"), "geheim")
        val stand = tag.atTime(9, 42).atZone(java.time.ZoneId.systemDefault()).toInstant().toEpochMilli()
        val daten = Untis.fetchAccount(mock, "gym-musterstadt", "eltern", "geheim", today = tag, nowMillis = stand)
        check(daten.error.isEmpty()) { "Abruf fehlgeschlagen" }
        Repository.save(ctx, acc, daten)
        konto = acc
        Settings.saveTheme(ctx, "standard", "", 0)
    }

    @After
    fun abbauen() {
        if (id != 0) { host.stopListening(); host.deleteAppWidgetId(id) }
        shell("cmd uimode night auto")
    }

    private fun widgetStellen(a: android.app.Activity): AppWidgetHostView {
        shell("appwidget grantbind --package ${ctx.packageName}")
        host = AppWidgetHost(ctx, 4711)
        host.deleteHost()
        id = host.allocateAppWidgetId()
        val mgr = AppWidgetManager.getInstance(ctx)
        check(mgr.bindAppWidgetIdIfAllowed(id, ComponentName(ctx, CombinedWidget::class.java))) { "Bindung abgelehnt" }
        WidgetPrefs.save(ctx, id, WidgetSpec(layout = WidgetSpec.TABS))
        host.startListening()
        val v = host.createView(a, id, mgr.getAppWidgetInfo(id))
        val dp = a.resources.displayMetrics.density
        a.addContentView(v, FrameLayout.LayoutParams((340 * dp).toInt(), (420 * dp).toInt()))
        return v
    }

    private fun tab(s: Section): TextView = hostView.findViewById(when (s) {
        Section.TIMETABLE -> R.id.tab_timetable
        Section.HOMEWORK -> R.id.tab_homework
        Section.EXAMS -> R.id.tab_exams
        Section.CLASSREG -> R.id.tab_classreg
        Section.ABSENCES -> R.id.tab_absences
        Section.MESSAGES -> R.id.tab_messages
    })

    private fun tippen(v: View) {
        val xy = IntArray(2)
        inst.runOnMainSync { v.getLocationOnScreen(xy) }
        val x = xy[0] + v.width / 2f
        val y = xy[1] + v.height / 2f
        val t = SystemClock.uptimeMillis()
        inst.sendPointerSync(MotionEvent.obtain(t, t, MotionEvent.ACTION_DOWN, x, y, 0))
        inst.sendPointerSync(MotionEvent.obtain(t, t + 60, MotionEvent.ACTION_UP, x, y, 0))
    }

    private fun foto(): Bitmap = checkNotNull(sh.takeScreenshot())

    /** Die Reiter, deren Hintergrund sich vom Grund der anderen abhebt (Pixel im Bildschirmfoto, Mehrheit = Grund). */
    private fun hervorgehoben(): List<Section> {
        val bmp = foto()
        val xy = IntArray(2)
        val pixel = Section.values().associateWith { s ->
            val v = tab(s)
            inst.runOnMainSync { v.getLocationOnScreen(xy) }
            bmp.getPixel(xy[0] + 6, xy[1] + v.height / 2)
        }
        val grund = pixel.values.groupingBy { it }.eachCount().maxByOrNull { it.value }!!.key
        return pixel.filter { (_, p) -> (0..2).sumOf { k -> Math.abs(((p shr (8 * k)) and 255) - ((grund shr (8 * k)) and 255)) } > 12 }.keys.toList()
    }

    private fun texte(v: View): String =
        if (v is android.view.ViewGroup) (0 until v.childCount).joinToString(" ") { texte(v.getChildAt(it)) }
        else (v as? TextView)?.text?.toString().orEmpty()

    /** Was die Liste des Widgets gerade zeigt: Zahl der Zeilen und der Text der ersten. */
    private fun liste(): Pair<Int, String> {
        var r = 0 to ""
        inst.runOnMainSync {
            val l = hostView.findViewById<android.widget.ListView>(R.id.list)
            r = l.adapter.count to (if (l.childCount > 0) texte(l.getChildAt(0)) else "")
        }
        return r
    }

    /** Die Zeilen, die die Liste zum aktuellen Stand der Einstellungen haben muss (reine Rechnung, ohne das Widget). */
    private fun erwartet(): List<de.stundenplanwidget.app.core.Row> =
        WidgetRenderer.screen(ctx, WidgetRenderer.env(ctx), id, WidgetKind.COMBINED).rows

    private fun listeStimmt(): Boolean {
        val soll = erwartet()
        val (n, erste) = liste()
        return n == soll.size && (soll.isEmpty() || erste.contains(soll.first().title))
    }

    private fun warteBis(ms: Long, bedingung: () -> Boolean): Long {
        val t0 = SystemClock.uptimeMillis()
        while (!bedingung()) {
            if (SystemClock.uptimeMillis() - t0 > ms) return -1
            SystemClock.sleep(100)
        }
        return SystemClock.uptimeMillis() - t0
    }

    /** Tippt [s] an; danach müssen Hervorhebung und Liste stimmen (innerhalb von 6 s, sonst bleibt der Fehler stehen). */
    private fun tippeUndPruefe(s: Section, n: Int, was: String, pause: Long) {
        tippen(tab(s))
        val reiter = warteBis(6000) { hervorgehoben() == listOf(s) }
        val liste = warteBis(6000) { listeStimmt() }
        Log.i("REITER", "$was Tipp $n auf ${s.key}: Reiter ${reiter}ms, Liste ${liste}ms")
        assertTrue("$was, Tipp $n auf ${s.key}: Reiter nicht hervorgehoben (jetzt ${hervorgehoben().map { it.key }})", reiter >= 0)
        assertTrue("$was, Tipp $n auf ${s.key}: Liste zeigt noch einen anderen Bereich (${liste()}, erwartet ${erwartet().size} Zeilen)", liste >= 0)
        if (pause > 0) SystemClock.sleep(pause)
    }

    private fun lauf(was: String, theme: String, nacht: Boolean, abruf: Boolean, pause: Long) {
        shell("cmd uimode night " + if (nacht) "yes" else "no")
        SystemClock.sleep(1500)
        Settings.saveTheme(ctx, theme, "", 0)
        // Mit Rückkehr auf frühere Reiter (der Fall, in dem das System eine alte Liste wiederverwendet hat)
        val folge = listOf(Section.MESSAGES, Section.ABSENCES, Section.TIMETABLE, Section.ABSENCES, Section.MESSAGES, Section.EXAMS,
            Section.ABSENCES, Section.HOMEWORK, Section.MESSAGES, Section.ABSENCES, Section.TIMETABLE, Section.MESSAGES)
        ActivityScenario.launch(AboutActivity::class.java).use { sz ->
            sz.onActivity { a -> hostView = widgetStellen(a) }
            WidgetRenderer.renderAll(ctx)
            assertTrue("$was: Ausgangszustand", warteBis(8000) { hervorgehoben() == listOf(Section.TIMETABLE) && listeStimmt() } >= 0)
            for ((n, s) in folge.withIndex()) {
                if (abruf && n % 3 == 2) {   // ein Abruf mit anschließendem Neuzeichnen zwischen den Tipps
                    Repository.save(ctx, konto, Untis.fetchAccount(mock, "gym-musterstadt", "eltern", "geheim", today = tag, nowMillis = System.currentTimeMillis()))
                    WidgetRenderer.renderAll(ctx)
                }
                tippeUndPruefe(s, n, was, pause)
            }
        }
    }

    @Test fun standardHell() = lauf("standard-hell", "standard", false, false, 700)
    @Test fun standardDunkel() = lauf("standard-dunkel", "standard", true, false, 700)
    @Test fun farbvorlageDunkel() = lauf("ozean-dunkel", "ozean", true, false, 700)
    @Test fun schnellHintereinander() = lauf("schnell", "standard", false, false, 0)
    @Test fun mitAbruf() = lauf("abruf", "standard", false, true, 300)

    /** Einrichtung: von „Reiter“ auf „Liste“ und zurück – die Reiterleiste muss mit der Liste zugleich verschwinden und kommen. */
    @Test fun darstellungWechseln() {
        shell("cmd uimode night no")
        SystemClock.sleep(1500)
        ActivityScenario.launch(AboutActivity::class.java).use { sz ->
            sz.onActivity { a -> hostView = widgetStellen(a) }
            WidgetRenderer.renderAll(ctx)
            assertTrue("Reiter am Anfang", warteBis(8000) { hostView.findViewById<View>(R.id.tabs).visibility == View.VISIBLE && hervorgehoben() == listOf(Section.TIMETABLE) } >= 0)
            for (runde in 1..3) {
                WidgetPrefs.save(ctx, id, WidgetPrefs.load(ctx, id).copy(layout = WidgetSpec.LIST))
                WidgetRenderer.renderOne(ctx, id)
                assertTrue("Liste, Runde $runde: Reiterleiste noch da", warteBis(6000) { hostView.findViewById<View>(R.id.tabs).visibility == View.GONE } >= 0)
                assertTrue("Liste, Runde $runde: Zeilen", warteBis(6000) { listeStimmt() } >= 0)
                WidgetPrefs.save(ctx, id, WidgetPrefs.load(ctx, id).copy(layout = WidgetSpec.TABS, section = Section.ABSENCES.key))
                WidgetRenderer.renderOne(ctx, id)
                assertTrue("Reiter, Runde $runde: Hervorhebung", warteBis(6000) { hostView.findViewById<View>(R.id.tabs).visibility == View.VISIBLE && hervorgehoben() == listOf(Section.ABSENCES) } >= 0)
                assertTrue("Reiter, Runde $runde: Zeilen", warteBis(6000) { listeStimmt() } >= 0)
            }
        }
    }
}
