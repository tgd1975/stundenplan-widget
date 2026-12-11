package de.stundenplanwidget.app

import android.graphics.Rect
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.TextView
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Der Kopf mit Schmuckbild: Das Datum steht ganz da, gekürzt wird der Titel, und ⟳ und ⚙ bleiben
 * im Widget. In ganz schmalen Widgets weicht das Schmuckbild.
 */
@RunWith(AndroidJUnit4::class)
class KopfTest {
    private val ctx get() = InstrumentationRegistry.getInstrumentation().targetContext

    @Test
    fun langerTitelBei300Dp() = pruefen(300, "Klassenbucheinträge", gekuerzt = true)

    @Test
    fun langerTitelBei250Dp() = pruefen(250, "Klassenbucheinträge", gekuerzt = true)

    /** Die kleinste einstellbare Breite: Ohne das Schmuckbild bleiben das Datum ganz und ein Stück Titel. */
    @Test
    fun ganzSchmalOhneSchmuckbild() {
        assertFalse(WidgetRenderer.showsDecor(180))
        pruefen(180, "Klassenbucheinträge", gekuerzt = true)
    }

    /** Passt alles, wird nichts gekürzt, und das Datum steht direkt neben dem Titel, nicht am rechten Rand. */
    @Test
    fun kurzerTitelBleibtGanzUndDasDatumDaneben() = pruefen(300, "Tests", gekuerzt = false)

    private fun pruefen(breite: Int, text: String, gekuerzt: Boolean) {
        InstrumentationRegistry.getInstrumentation().runOnMainSync {
            val view = LayoutInflater.from(ctx).inflate(R.layout.widget, null) as ViewGroup
            val titel = view.findViewById<TextView>(R.id.title)
            titel.text = text
            val datum = view.findViewById<TextView>(R.id.date)
            datum.text = "Mo, 28.12."
            val schmuck = view.findViewById<View>(R.id.decor)
            schmuck.visibility = if (WidgetRenderer.showsDecor(breite)) View.VISIBLE else View.GONE

            val dp = ctx.resources.displayMetrics.density
            val w = (breite * dp).toInt()
            view.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec((300 * dp).toInt(), View.MeasureSpec.EXACTLY))
            view.layout(0, 0, view.measuredWidth, view.measuredHeight)
            fun lage(v: View) = Rect(0, 0, v.width, v.height).also { view.offsetDescendantRectToMyCoords(v, it) }

            val zeile = datum.layout
            assertEquals("Datum abgeschnitten", 0, zeile.getEllipsisCount(0))
            assertEquals("Datum nicht in einer Zeile", datum.text.length, zeile.getLineEnd(0))

            assertTrue("Titel ganz verdrängt", titel.width > 0)
            assertEquals("Titel gekürzt", gekuerzt, titel.layout.getEllipsisCount(0) > 0)
            assertEquals("Datum nicht direkt neben dem Titel", lage(titel).right, lage(datum).left)

            // Datum, Schmuckbild (falls da), ⟳ und ⚙ nacheinander, alles im Widget
            val reihe = listOf(R.id.date, R.id.decor, R.id.refresh, R.id.settings).map { view.findViewById<View>(it) }
                .filter { it.visibility == View.VISIBLE }.map { lage(it) }
            for ((links, rechts) in reihe.zipWithNext()) assertTrue("überlappt: $links $rechts", links.right <= rechts.left)
            assertTrue("⚙ aus dem Widget geschoben", reihe.last().right <= w - view.paddingRight)
            for (id in listOf(R.id.refresh, R.id.settings))
                assertEquals("Symbol gestaucht", (32 * dp).toInt().toFloat(), view.findViewById<View>(id).width.toFloat(), 1f)
        }
    }
}
