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
import org.junit.Assert.assertEquals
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
    private val tag = LocalDate.now()
    private lateinit var host: AppWidgetHost
    private lateinit var hostView: AppWidgetHostView

    private fun shell(cmd: String) {
        sh.executeShellCommand(cmd).use { f -> java.io.FileInputStream(f.fileDescriptor).readBytes() }
    }

    @Before
    fun aufbauen() {
        URL("$mock/_config?bilder=1&heute=" + (tag.year * 10000 + tag.monthValue * 100 + tag.dayOfMonth)).openConnection().let { (it as HttpURLConnection).apply { check(responseCode == 200) } }
        ctx.getSharedPreferences("settings", Context.MODE_PRIVATE).edit().clear().commit()
        val acc = Settings.saveAccount(ctx, Account(Settings.newAccountId(ctx), mock, "gym-musterstadt", "eltern"), "geheim")
        val stand = System.currentTimeMillis()
        val daten = Untis.fetchAccount(mock, "gym-musterstadt", "eltern", "geheim", today = tag, nowMillis = stand)
        check(daten.error.isEmpty()) { "Abruf fehlgeschlagen" }
        Repository.save(ctx, acc, daten)
        konto = acc
        Settings.saveTheme(ctx, "standard", "", 0)
    }

    /** Ein platziertes Widget: Kennung und die Ansicht, die der Startbildschirm daraus aufbaut. */
    private class Platz(val id: Int, val view: AppWidgetHostView)
    private val plaetze = mutableListOf<Platz>()

    @After
    fun abbauen() {
        if (plaetze.isNotEmpty()) host.stopListening()
        for (p in plaetze) host.deleteAppWidgetId(p.id)
        shell("cmd uimode night auto")
        // Den Mock-Server so zurücklassen, wie ihn die anderen Tests erwarten
        runCatching { (URL("$mock/_config?bilder=0&heute=0").openConnection() as HttpURLConnection).apply { responseCode; disconnect() } }
    }

    /** Das Widget, das die Hilfen gerade prüfen. */
    private fun waehle(p: Platz) { id = p.id; hostView = p.view }

    private fun widgetStellen(a: android.app.Activity, breite: Int = 340, hoehe: Int = 420, oben: Int = 0, spec: WidgetSpec = WidgetSpec(layout = WidgetSpec.TABS)): Platz {
        shell("appwidget grantbind --package ${ctx.packageName}")
        if (plaetze.isEmpty()) {
            host = AppWidgetHost(ctx, 4711)
            host.deleteHost()
        }
        val neu = host.allocateAppWidgetId()
        val mgr = AppWidgetManager.getInstance(ctx)
        check(mgr.bindAppWidgetIdIfAllowed(neu, ComponentName(ctx, CombinedWidget::class.java))) { "Bindung abgelehnt" }
        WidgetPrefs.save(ctx, neu, spec)
        // die Breite, die der Startbildschirm dem Widget mitteilt (die Reiter wählen danach ihre Schriftgröße)
        mgr.updateAppWidgetOptions(neu, android.os.Bundle().apply { putInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, breite) })
        host.startListening()
        val v = host.createView(a, neu, mgr.getAppWidgetInfo(neu))
        val dp = a.resources.displayMetrics.density
        a.addContentView(v, FrameLayout.LayoutParams((breite * dp).toInt(), (hoehe * dp).toInt()).apply { topMargin = (oben * dp).toInt() })
        val p = Platz(neu, v)
        plaetze += p
        waehle(p)
        return p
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

    /**
     * Die Reiter mit Hervorhebung (Pixel im Bildschirmfoto): je Reiter in der Mitte der Breite ein Punkt in der Hervorhebung
     * (14 dp unter dem Rand des Reiters, 2 dp unter ihrem Rand, über der Schrift) gegen einen Punkt 6 dp unter dem Rand,
     * darüber liegt sie nicht – so zählt auch ein Verlauf im Hintergrund nicht als Hervorhebung.
     */
    private fun hervorgehoben(): List<Section> {
        val bmp = foto()
        val xy = IntArray(2)
        return Section.values().filter { s ->
            val v = tab(s)
            inst.runOnMainSync { v.getLocationOnScreen(xy) }
            val dp = v.resources.displayMetrics.density
            val x = xy[0] + v.width / 2
            val innen = bmp.getPixel(x, xy[1] + (14 * dp).toInt())
            val aussen = bmp.getPixel(x, xy[1] + (6 * dp).toInt())
            (0..2).sumOf { k -> Math.abs(((innen shr (8 * k)) and 255) - ((aussen shr (8 * k)) and 255)) } > 12
        }
    }

    private fun texte(v: View): String =
        if (v is android.view.ViewGroup) (0 until v.childCount).joinToString(" ") { texte(v.getChildAt(it)) }
        else (v as? TextView)?.text?.toString().orEmpty()

    /** Was die Liste des Widgets gerade zeigt: Zahl der Zeilen und der Text der ersten. */
    private fun liste(): Pair<Int, String> {
        var r = 0 to ""
        inst.runOnMainSync {
            val l = hostView.findViewById<android.widget.ListView>(R.id.list)
            r = (l.adapter?.count ?: -1) to (if (l.childCount > 0) texte(l.getChildAt(0)) else "")
        }
        return r
    }

    /** Die Zeilen, die die Liste zum aktuellen Stand der Einstellungen haben muss (reine Rechnung, ohne das Widget). */
    private fun soll() = WidgetRenderer.screen(ctx, WidgetRenderer.env(ctx), id, WidgetKind.COMBINED)
    private fun erwartet(): List<de.stundenplanwidget.app.core.Row> = soll().rows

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
            sz.onActivity { a -> widgetStellen(a) }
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
            sz.onActivity { a -> widgetStellen(a) }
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

    // ------------------------------------------------------------------ Kind wechseln

    private fun kindName() = hostView.findViewById<TextView>(R.id.kid_name).text.toString()

    /** ◀ oder ▶ antippen: Name des Kindes und Liste müssen die des anderen Kindes sein (ACTION_CHILD). */
    private fun tippeKind(taste: Int, n: Int) {
        val vorher = kindName()
        tippen(hostView.findViewById(taste))
        val ms = warteBis(6000) { kindName() != vorher && kindName() == soll().kidName && listeStimmt() }
        assertTrue("Kindwechsel $n: Name „${kindName()}“ (vorher „$vorher“, erwartet „${soll().kidName}“), Liste ${liste()}, erwartet ${erwartet().size} Zeilen", ms >= 0)
    }

    @Test fun kindWechseln() {
        shell("cmd uimode night no")
        SystemClock.sleep(1500)
        ActivityScenario.launch(AboutActivity::class.java).use { sz ->
            sz.onActivity { a -> widgetStellen(a) }
            // ein Bereich, dessen Zeilen sich je Kind unterscheiden (sonst sagt der Test über die Liste nichts)
            fun zeilen(i: Int, b: Section): List<String> {
                WidgetPrefs.save(ctx, id, WidgetPrefs.load(ctx, id).copy(section = b.key, index = i))
                return erwartet().map { it.toString() }
            }
            val bereich = Section.values().firstOrNull { zeilen(0, it) != zeilen(1, it) }
            assertTrue("kein Bereich mit verschiedenen Zeilen je Kind im Mock-Server", bereich != null)
            WidgetPrefs.save(ctx, id, WidgetPrefs.load(ctx, id).copy(section = bereich!!.key, index = 0))
            WidgetRenderer.renderOne(ctx, id)
            assertTrue("Ausgangszustand", warteBis(8000) { hervorgehoben() == listOf(bereich) && kindName() == soll().kidName && listeStimmt() } >= 0)
            val erster = kindName()
            for (n in 1..6) tippeKind(if (n % 3 == 0) R.id.kid_prev else R.id.kid_next, n)
            // zurück bei „Alle“ auf dem ersten Kind angekommen? (6 Schritte: 2 vor, 1 zurück, 2 vor, 1 zurück → anderes Kind)
            assertTrue("Kind hat gewechselt", kindName() != "" && erster != "")
            // ein Reiterwechsel danach zeigt weiterhin das Kind von eben
            val anderer = Section.values().first { it != bereich }
            tippeUndPruefe(anderer, 99, "nach Kindwechsel", 0)
            assertEquals(soll().kidName, kindName())
        }
    }

    // ------------------------------------------------------------------ Zwei Widgets derselben Art

    @Test fun zweiWidgetsBleibenGetrennt() {
        shell("cmd uimode night no")
        SystemClock.sleep(1500)
        ActivityScenario.launch(AboutActivity::class.java).use { sz ->
            lateinit var a1: Platz
            lateinit var a2: Platz
            sz.onActivity { a ->
                a1 = widgetStellen(a, hoehe = 300, oben = 0, spec = WidgetSpec(section = Section.TIMETABLE.key, layout = WidgetSpec.TABS))
                a2 = widgetStellen(a, hoehe = 300, oben = 305, spec = WidgetSpec(section = Section.MESSAGES.key, layout = WidgetSpec.TABS))
            }
            WidgetRenderer.renderAll(ctx)
            val soll = mutableMapOf(a1 to Section.TIMETABLE, a2 to Section.MESSAGES)
            fun pruefe(was: String) {
                for ((p, s) in soll) {
                    waehle(p)
                    assertTrue("$was: Widget ${p.id} soll ${s.key} zeigen, hervorgehoben ${hervorgehoben().map { it.key }}, Liste ${liste()}, erwartet ${erwartet().size} Zeilen",
                        warteBis(6000) { hervorgehoben() == listOf(s) && listeStimmt() } >= 0)
                }
            }
            pruefe("Ausgangszustand")
            assertTrue("die beiden Widgets zeigen im Test verschiedene Zeilen",
                run { waehle(a1); erwartet().map { it.title } } != run { waehle(a2); erwartet().map { it.title } })
            val folge = listOf(a2 to Section.ABSENCES, a1 to Section.MESSAGES, a2 to Section.TIMETABLE, a1 to Section.ABSENCES, a1 to Section.TIMETABLE, a2 to Section.MESSAGES)
            for ((n, w) in folge.withIndex()) {
                waehle(w.first)
                tippen(tab(w.second))
                soll[w.first] = w.second
                pruefe("Tipp $n auf ${w.second.key} im Widget ${w.first.id}")
            }
        }
    }

    // ------------------------------------------------------------------ Tippfläche und Platz der Reiterleiste

    /** Jeder Reiter ist mindestens 48 dp hoch, liegt in der Breite der Trennlinie, zeigt mindestens ein Zeichen und ist mindestens so breit wie angegeben – auch in einem schmalen Widget. */
    private fun leiste(breite: Int, gekuerzt: Boolean, mindestBreite: Float = 0f) {
        // Mit -e reiterbilder hell|dunkel entstehen files/bilder/reiterleiste-<Breite>-<hell|dunkel>-<Reiter>.png (für Berichte)
        val bilder = InstrumentationRegistry.getArguments().getString("reiterbilder")
        shell("cmd uimode night " + if (bilder == "dunkel") "yes" else "no")
        SystemClock.sleep(1500)
        ActivityScenario.launch(AboutActivity::class.java).use { sz ->
            sz.onActivity { a -> widgetStellen(a, breite = breite) }
            WidgetRenderer.renderAll(ctx)
            assertTrue("Reiter am Anfang", warteBis(8000) { hostView.findViewById<View>(R.id.tabs).visibility == View.VISIBLE && hervorgehoben() == listOf(Section.TIMETABLE) } >= 0)
            val dp = ctx.resources.displayMetrics.density
            for (s in Section.values()) {
                tippeUndPruefe(s, 0, "Breite $breite dp", 0)
                val fehler = mutableListOf<String>()
                inst.runOnMainSync {
                    val xy = IntArray(2)
                    val linie = hostView.findViewById<View>(R.id.divider)
                    linie.getLocationOnScreen(xy)
                    val rechts = xy[0] + linie.width
                    val links = xy[0]
                    for (t in Section.values()) {
                        val v = tab(t)
                        v.getLocationOnScreen(xy)
                        if (v.height < (48 * dp).toInt() - 1) fehler += "$t: ${v.height} px hoch, mindestens ${(48 * dp).toInt()}"
                        if (xy[0] < links - 1) fehler += "$t reicht links über die Trennlinie (${xy[0]} < $links)"
                        if (xy[0] + v.width > rechts + 1) fehler += "$t reicht rechts über die Trennlinie (${xy[0] + v.width} > $rechts)"
                        if (!gekuerzt && v.layout.getEllipsisCount(0) != 0) fehler += "$t: Beschriftung gekürzt"
                        // sichtbarer Text: mindestens ein Zeichen der Beschriftung bleibt stehen, und der Reiter ist breit genug zum Tippen
                        if (v.text.length - v.layout.getEllipsisCount(0) < 1) fehler += "$t: kein Zeichen der Beschriftung sichtbar (Breite ${v.width / dp} dp)"
                        if (v.width < mindestBreite * dp - 1) fehler += "$t: ${v.width / dp} dp breit, mindestens $mindestBreite"
                    }
                }
                assertTrue("Breite $breite dp, Tipp auf ${s.key}: $fehler", fehler.isEmpty())
                if (bilder != null && (s == Section.ABSENCES || s == Section.MESSAGES)) {
                    val xy = IntArray(2)
                    inst.runOnMainSync { hostView.getLocationOnScreen(xy) }
                    val ordner = java.io.File(ctx.filesDir, "bilder").apply { mkdirs() }
                    val bild = Bitmap.createBitmap(foto(), xy[0], xy[1], hostView.width, hostView.height)
                    java.io.File(ordner, "reiterleiste-$breite-$bilder-${s.key}.png").outputStream().use { bild.compress(Bitmap.CompressFormat.PNG, 100, it) }
                }
            }
        }
    }

    @Test fun reiterleisteNormal() = leiste(340, gekuerzt = false, mindestBreite = 30f)
    @Test fun reiterleisteStandardbreite() = leiste(250, gekuerzt = false, mindestBreite = 24f)
    @Test fun reiterleisteSchmal() = leiste(200, gekuerzt = true, mindestBreite = 17f)
    @Test fun reiterleisteSchmalster() = leiste(180, gekuerzt = true, mindestBreite = 15f)
}
