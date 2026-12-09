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

/** Einstellungen je Widget: „Darstellung“ wird gespeichert, geladen und mit dem Widget gelöscht. */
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
    fun darstellungWirdGespeichertUndGeladen() {
        WidgetPrefs.save(ctx, id, WidgetSpec(tabs = listOf("timetable", "homework"), layout = WidgetSpec.TABS))
        assertEquals(WidgetSpec.TABS, WidgetPrefs.load(ctx, id).layout)
        WidgetPrefs.save(ctx, id, WidgetSpec(layout = WidgetSpec.LIST))
        assertEquals(WidgetSpec.LIST, WidgetPrefs.load(ctx, id).layout)
    }

    @Test
    fun fehlendeDarstellungIstListe() {
        // Widgets aus älteren Versionen kennen den Schlüssel nicht
        ctx.getSharedPreferences("widgets", Context.MODE_PRIVATE).edit().putString("$id.section", "homework").commit()
        assertEquals(WidgetSpec.LIST, WidgetPrefs.load(ctx, id).layout)
    }

    @Test
    fun darstellungWirdMitDemWidgetGeloescht() {
        WidgetPrefs.save(ctx, id, WidgetSpec(layout = WidgetSpec.TABS))
        WidgetPrefs.save(ctx, id + 1, WidgetSpec(layout = WidgetSpec.TABS))
        WidgetPrefs.delete(ctx, intArrayOf(id))
        val p = ctx.getSharedPreferences("widgets", Context.MODE_PRIVATE)
        assertEquals(false, p.contains("$id.layout"))
        assertEquals(WidgetSpec.LIST, WidgetPrefs.load(ctx, id).layout)    // zurück auf die Vorgabe
        assertEquals(WidgetSpec.TABS, WidgetPrefs.load(ctx, id + 1).layout)   // das andere Widget bleibt
    }

    @Test
    fun kompaktUndUeberfaelligeWerdenGespeichertUndMitDemWidgetGeloescht() {
        // ältere Einstellungen kennen beide Schlüssel nicht: ausführlich, ohne Überfällige, nicht eingerichtet
        ctx.getSharedPreferences("widgets", Context.MODE_PRIVATE).edit().putString("$id.section", "homework").commit()
        assertEquals(false, WidgetPrefs.load(ctx, id).compact)
        assertEquals(false, WidgetPrefs.load(ctx, id).overdue)
        assertEquals(false, WidgetPrefs.isConfigured(ctx, id))
        WidgetPrefs.save(ctx, id, WidgetSpec(compact = true, overdue = true))
        assertEquals(true, WidgetPrefs.load(ctx, id).compact)
        assertEquals(true, WidgetPrefs.load(ctx, id).overdue)
        assertEquals(true, WidgetPrefs.isConfigured(ctx, id))
        WidgetPrefs.delete(ctx, intArrayOf(id))
        assertEquals(false, WidgetPrefs.load(ctx, id).compact)
        assertEquals(false, WidgetPrefs.isConfigured(ctx, id))
    }
}
