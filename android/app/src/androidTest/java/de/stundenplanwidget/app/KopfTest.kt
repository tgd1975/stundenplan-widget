package de.stundenplanwidget.app

import android.view.LayoutInflater
import android.view.View
import android.widget.TextView
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith

/** Der Kopf eines 300 dp breiten Widgets: Das Datum steht ganz da, auch neben dem Schmuckbild. */
@RunWith(AndroidJUnit4::class)
class KopfTest {
    @Test
    fun datumNebenDemSchmuckbildIstGanzZuLesen() {
        val ctx = InstrumentationRegistry.getInstrumentation().targetContext
        InstrumentationRegistry.getInstrumentation().runOnMainSync {
            val view = LayoutInflater.from(ctx).inflate(R.layout.widget, null)
            view.findViewById<TextView>(R.id.title).text = "Hausübungen"   // der längste Titel
            val datum = view.findViewById<TextView>(R.id.date)
            datum.text = "Mo, 28.12."
            view.findViewById<View>(R.id.decor).visibility = View.VISIBLE

            val dp = ctx.resources.displayMetrics.density
            view.measure(View.MeasureSpec.makeMeasureSpec((300 * dp).toInt(), View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec((300 * dp).toInt(), View.MeasureSpec.EXACTLY))
            view.layout(0, 0, view.measuredWidth, view.measuredHeight)

            val zeile = datum.layout
            assertEquals("Datum abgeschnitten", 0, zeile.getEllipsisCount(0))
            assertEquals("Datum nicht in einer Zeile", datum.text.length, zeile.getLineEnd(0))
        }
    }
}
