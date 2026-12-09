package de.stundenplanwidget.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Android scrollt zur laufenden Stunde (Näherung, siehe WidgetRenderer.scrollTarget): Ziel und geschätzte sichtbare Zeilen. */
class LaufendeStundeScrollTest {
    @Test fun keineLaufendeStundeKeinScrollen() {
        assertEquals(-1, WidgetRenderer.scrollTarget(-1, 8, 4))
        assertEquals(-1, WidgetRenderer.scrollTarget(3, 0, 4))
    }

    @Test fun ersteZeileOderAllesSichtbarKeinScrollen() {
        assertEquals(-1, WidgetRenderer.scrollTarget(0, 8, 4))
        assertEquals(-1, WidgetRenderer.scrollTarget(3, 4, 4))
        assertEquals(-1, WidgetRenderer.scrollTarget(3, 3, 4))
    }

    /** Ein Ziel unterhalb richtet ListView am unteren Rand aus: focus + sichtbare − 1, nie über die letzte Zeile. */
    @Test fun zielIstFocusPlusSichtbareMinusEins() {
        assertEquals(6, WidgetRenderer.scrollTarget(3, 10, 4))
        assertEquals(9, WidgetRenderer.scrollTarget(8, 10, 4))
        assertEquals(3, WidgetRenderer.scrollTarget(3, 10, 1))
        assertEquals(3, WidgetRenderer.scrollTarget(3, 10, 0))   // mindestens eine Zeile
    }

    @Test fun sichtbareZeilenSchaetztVorsichtig() {
        assertEquals(1, WidgetRenderer.visibleRows(0, false, false, false))       // Höhe unbekannt
        assertEquals(1, WidgetRenderer.visibleRows(100, true, true, false))        // nie weniger als eine
        assertTrue(WidgetRenderer.visibleRows(400, false, false, true) > WidgetRenderer.visibleRows(400, false, false, false))
        assertTrue(WidgetRenderer.visibleRows(400, true, true, false) < WidgetRenderer.visibleRows(400, false, false, false))
    }
}
