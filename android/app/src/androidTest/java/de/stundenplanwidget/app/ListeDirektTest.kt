package de.stundenplanwidget.app

import android.os.Build
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import de.stundenplanwidget.app.core.Row
import de.stundenplanwidget.app.core.RowType
import de.stundenplanwidget.app.core.ThemeState
import org.junit.Assert.assertEquals
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Ab API 31 kommen die Listenzeilen als RemoteCollectionItems, eine je Zeile des Ergebnisses (siehe WidgetRenderer.setList). */
@RunWith(AndroidJUnit4::class)
class ListeDirektTest {
    @Test
    fun jedeZeileWirdZumElementDerSammlung() {
        assumeTrue(Build.VERSION.SDK_INT >= 31)
        val ctx = InstrumentationRegistry.getInstrumentation().targetContext
        val rows = listOf(
            Row(type = RowType.SECTION, title = "Abschnitt"),
            Row(type = RowType.LESSON, title = "Mathematik", start = "08:00", end = "08:50"),
            Row(type = RowType.LESSON, title = "Deutsch", compact = true),
            Row(type = RowType.ITEM, title = "Eintrag"),
            Row(type = RowType.NOTE, title = "Hinweis"),
        )
        val items = WidgetRenderer.listItems(ctx, rows, ThemeState("standard"))
        assertEquals(rows.size, items.itemCount)
        assertEquals(WidgetRenderer.LIST_VIEW_TYPES, items.viewTypeCount)
        assertEquals(false, items.hasStableIds())
    }

    @Test
    fun auchVieleZeilenWerdenGebaut() {
        assumeTrue(Build.VERSION.SDK_INT >= 31)
        val ctx = InstrumentationRegistry.getInstrumentation().targetContext
        val rows = List(300) { Row(type = RowType.ITEM, title = "Eintrag $it", left = "Mo", detail = "Detail") }
        assertEquals(300, WidgetRenderer.listItems(ctx, rows, ThemeState("standard")).itemCount)
    }
}
