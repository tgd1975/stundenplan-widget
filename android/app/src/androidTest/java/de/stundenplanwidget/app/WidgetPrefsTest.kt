package de.stundenplanwidget.app

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import de.stundenplanwidget.app.core.WidgetSpec
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** Einstellungen je Widget: gewählte Bereiche, kompakt und überfällige werden gespeichert, geladen und mit dem Widget gelöscht. */
@RunWith(AndroidJUnit4::class)
class WidgetPrefsTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val id = 987654

    @Before
    @After
    fun clean() {
        WidgetPrefs.delete(ctx, intArrayOf(id, id + 1))
    }

    @Test
    fun bereicheWerdenGespeichertUndGeladen() {
        WidgetPrefs.save(ctx, id, WidgetSpec(sections = listOf("timetable", "homework")))
        assertEquals(listOf("timetable", "homework"), WidgetPrefs.load(ctx, id).sections)
        WidgetPrefs.save(ctx, id, WidgetSpec())
        assertEquals(emptyList<String>(), WidgetPrefs.load(ctx, id).sections)
    }

    @Test
    fun alteSchluesselWerdenIgnoriertUndMitDemWidgetGeloescht() {
        // Widgets aus älteren Versionen: Darstellung, gemerkter Bereich und Auswahl unter den alten Schlüsseln
        val p = ctx.getSharedPreferences("widgets", Context.MODE_PRIVATE)
        p.edit().putString("$id.section", "homework").putString("$id.tabs", "exams")
            .putString("$id.layout", "list").commit()
        assertEquals(emptyList<String>(), WidgetPrefs.load(ctx, id).sections)
        WidgetPrefs.delete(ctx, intArrayOf(id))
        for (alt in listOf("tabs", "section", "layout")) assertEquals(false, p.contains("$id.$alt"))
    }

    @Test
    fun ausblendenWirdGespeichertUndHatEineVorgabe() {
        // fehlen die Schlüssel (ältere Einstellungen): entschuldigte nach 7, gelesene nach 14 Tagen
        ctx.getSharedPreferences("widgets", Context.MODE_PRIVATE).edit().putString("$id.kid", "alle").commit()
        assertEquals(7, WidgetPrefs.load(ctx, id).hideExcused)
        assertEquals(14, WidgetPrefs.load(ctx, id).hideRead)
        WidgetPrefs.save(ctx, id, WidgetSpec(hideExcused = 0, hideRead = 3))
        assertEquals(0, WidgetPrefs.load(ctx, id).hideExcused)
        assertEquals(3, WidgetPrefs.load(ctx, id).hideRead)
        WidgetPrefs.delete(ctx, intArrayOf(id))
        assertEquals(7, WidgetPrefs.load(ctx, id).hideExcused)
        assertEquals(14, WidgetPrefs.load(ctx, id).hideRead)
    }

    @Test
    fun kompaktUndUeberfaelligeWerdenGespeichertUndMitDemWidgetGeloescht() {
        // fehlen beide Schlüssel (ohne Art des Widgets): ausführlich, ohne Überfällige
        ctx.getSharedPreferences("widgets", Context.MODE_PRIVATE).edit().putString("$id.kid", "alle").commit()
        assertEquals(false, WidgetPrefs.load(ctx, id).compact)
        assertEquals(false, WidgetPrefs.load(ctx, id).overdue)
        WidgetPrefs.save(ctx, id, WidgetSpec(compact = true, overdue = true))
        assertEquals(true, WidgetPrefs.load(ctx, id).compact)
        assertEquals(true, WidgetPrefs.load(ctx, id).overdue)
        WidgetPrefs.save(ctx, id + 1, WidgetSpec(sections = listOf("exams")))
        WidgetPrefs.delete(ctx, intArrayOf(id))
        assertEquals(false, WidgetPrefs.load(ctx, id).compact)
        assertEquals(listOf("exams"), WidgetPrefs.load(ctx, id + 1).sections)   // das andere Widget bleibt
    }
}
