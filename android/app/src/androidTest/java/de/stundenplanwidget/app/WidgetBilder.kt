package de.stundenplanwidget.app

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.view.View
import android.view.ViewGroup
import android.widget.BaseAdapter
import android.widget.FrameLayout
import android.widget.ListView
import android.widget.RemoteViews
import android.widget.TextView
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import de.stundenplanwidget.app.core.Feste
import de.stundenplanwidget.app.core.WidgetKind
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime

/**
 * Bilder der Android-Widgets für die Website (docs/assets/bilder/android-*.png), gegen
 * tools/mock_untis.py. Läuft nur mit dem Argument bilder=hell bzw. bilder=dunkel – der
 * Emulator-Workflow ruft ihn auf Android 15 zweimal auf (Hell/Dunkel über „cmd uimode night“),
 * holt die Dateien aus files/bilder und lädt sie als Artefakt „android-bilder“ hoch.
 *
 * Die Widgets werden wie auf dem Startbildschirm aus ihren RemoteViews aufgebaut; nur die Liste,
 * die dort der RemoteViewsService füllt, füllt der Test selbst mit denselben Zeilen (RowViews).
 */
@RunWith(AndroidJUnit4::class)
class WidgetBilder {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val args get() = InstrumentationRegistry.getArguments()
    private val mock: String get() = args.getString("mock") ?: "http://10.0.2.2:8765"

    @Test
    fun bilder() {
        val modus = args.getString("bilder")
        assumeTrue("nur mit -e bilder hell|dunkel", modus == "hell" || modus == "dunkel")

        ctx.getSharedPreferences("settings", Context.MODE_PRIVATE).edit().clear().commit()
        val acc = Settings.saveAccount(ctx, Account(Settings.newAccountId(ctx), mock, "gym-musterstadt", "eltern"), "geheim")
        check(Repository.refresh(ctx, acc).error.isEmpty()) { "Abruf vom Mock-Server fehlgeschlagen" }

        // Feste Uhrzeit, damit die Bilder vergleichbar sind: Schultag 10:40 (Wochenende → Montag)
        var tag = LocalDate.now()
        while (tag.dayOfWeek == DayOfWeek.SATURDAY || tag.dayOfWeek == DayOfWeek.SUNDAY) tag = tag.plusDays(1)
        val jetzt = LocalDateTime.of(tag, LocalTime.of(10, 40))

        val ordner = File(ctx.filesDir, "bilder").apply { mkdirs() }
        for ((design, name) in listOf("standard" to "android-widgets", "saisonal" to "android-feste")) {
            Settings.saveTheme(ctx, design, Feste.FESTIVALS.toSet(), 0)
            val cfg = Settings.load(ctx)
            val env = WidgetRenderer.Env(cfg, Repository.views(ctx, cfg), false, jetzt)
            val arten = listOf(WidgetKind.OVERVIEW, WidgetKind.COMBINED, WidgetKind.HOMEWORK, WidgetKind.TIMETABLE)
            val bild = zusammensetzen(arten.mapIndexed { i, k -> widget(env, 9000 + i, k) }, modus == "dunkel")
            val suffix = if (modus == "dunkel") "-dunkel" else ""
            File(ordner, "$name$suffix.png").outputStream().use { bild.compress(Bitmap.CompressFormat.PNG, 100, it) }
        }
    }

    /** Ein Widget, 300 × 400 dp, als Bild. */
    private fun widget(env: WidgetRenderer.Env, id: Int, kind: WidgetKind): Bitmap {
        val screen = WidgetRenderer.screen(ctx, env, id, kind)
        // WidgetRenderer.build ist privat; der Test nutzt es unverändert über Reflection.
        val build = WidgetRenderer::class.java.getDeclaredMethod(
            "build", Context::class.java, WidgetRenderer.Env::class.java, Int::class.javaPrimitiveType, WidgetKind::class.java,
        ).apply { isAccessible = true }
        val rv = build.invoke(WidgetRenderer, ctx, env, id, kind) as RemoteViews

        val dp = ctx.resources.displayMetrics.density
        val w = (300 * dp).toInt()
        val h = (400 * dp).toInt()
        lateinit var bmp: Bitmap
        InstrumentationRegistry.getInstrumentation().runOnMainSync {
            val parent = FrameLayout(ctx)
            val view = rv.apply(ctx, parent)
            view.findViewById<ListView>(R.id.list)?.adapter = object : BaseAdapter() {
                override fun getCount() = screen.rows.size
                override fun getItem(position: Int) = screen.rows[position]
                override fun getItemId(position: Int) = position.toLong()
                override fun getView(position: Int, convertView: View?, p: ViewGroup): View =
                    RowViews.build(ctx, screen.rows[position]).apply(ctx, p)
            }
            parent.addView(view, FrameLayout.LayoutParams(w, h))
            parent.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(h, View.MeasureSpec.EXACTLY))
            parent.layout(0, 0, w, h)
            vorZeichnen(parent)
            bmp =Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
            parent.draw(Canvas(bmp))
        }
        return bmp
    }

    /**
     * Was Android sonst kurz vor dem Zeichnen im Fenster erledigt: einzeilige, zentrierte Texte
     * (z. B. die Reiter des Sammelwidgets) an ihren Platz schieben. Ohne Fenster bleibt der Text
     * sonst weit außerhalb des sichtbaren Bereichs.
     */
    private fun vorZeichnen(v: View) {
        if (v is TextView) v.onPreDraw()
        if (v is ViewGroup) for (i in 0 until v.childCount) vorZeichnen(v.getChildAt(i))
    }

    /** Widgets nebeneinander auf ruhigem Hintergrund, auf 1600 px Breite verkleinert. */
    private fun zusammensetzen(bilder: List<Bitmap>, dunkel: Boolean): Bitmap {
        val rand = bilder[0].width / 16
        val w = bilder.sumOf { it.width } + rand * (bilder.size + 1)
        val h = bilder.maxOf { it.height } + 2 * rand
        val gesamt = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
        val c = Canvas(gesamt)
        c.drawColor(if (dunkel) Color.rgb(0x12, 0x14, 0x18) else Color.rgb(0xDD, 0xE3, 0xEA))
        var x = rand
        for (b in bilder) {
            c.drawBitmap(b, x.toFloat(), rand.toFloat(), null)
            x += b.width + rand
        }
        val breite = 1600
        return Bitmap.createScaledBitmap(gesamt, breite, h * breite / w, true)
    }
}
