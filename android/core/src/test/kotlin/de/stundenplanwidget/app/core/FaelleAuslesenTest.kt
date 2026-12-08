package de.stundenplanwidget.app.core

import de.stundenplanwidget.app.core.Faelle.abschnitt
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Das Auslesen der Antworten von WebUntis (gemeinsam/faelle/auslesen.json) gegen den Kern: Datum, Uhrzeit, HTML-Zeichen
 * (alle 252 benannten Zeichen von HTML 4, RFB-30) und die Modelle aus den Rohantworten. Ersetzt die kopierten Tests.
 */
class FaelleAuslesenTest {
    private val doc = Faelle.laden("auslesen.json")

    private fun <T : Any> vergleiche(name: String, ist: (Any?) -> T?, modell: (JSONObject) -> T) {
        for (f in abschnitt(doc, name)) {
            val soll = f.get("ergebnis")
            val erwartet = if (soll == JSONObject.NULL) null else modell(soll as JSONObject)
            assertEquals("$name: ${f.opt("name") ?: f.opt("eingabe")}", erwartet, ist(f.get("eingabe")))
        }
    }

    @Test fun parseDate() {
        for (f in abschnitt(doc, "parse_date")) assertEquals("parse_date: ${f.get("eingabe")}", f.getInt("ergebnis"), Parse.date(f.get("eingabe")))
    }

    @Test fun parseTime() {
        for (f in abschnitt(doc, "parse_time")) assertEquals("parse_time: ${f.get("eingabe")}", f.getInt("ergebnis"), Parse.time(f.get("eingabe")))
    }

    @Test fun stripHtml() {
        for (f in abschnitt(doc, "strip_html")) {
            val eingabe = f.get("eingabe").let { if (it == JSONObject.NULL) null else it as String }
            assertEquals("strip_html: $eingabe", f.getString("ergebnis"), Parse.stripHtml(eingabe))
        }
    }

    @Test fun parseLesson() = vergleiche("parse_lesson", { Parse.lesson(it) }, Faelle::lesson)
    @Test fun parseHomework() = vergleiche("parse_homework", { Parse.homework(it) }, Faelle::homework)
    @Test fun parseExamRest() = vergleiche("parse_exam_rest", { Parse.examRest(it as JSONObject) }, Faelle::exam)
    @Test fun parseExamLegacy() = vergleiche("parse_exam_legacy", { Parse.examLegacy(it as JSONObject) }, Faelle::exam)
    @Test fun parseAbsence() = vergleiche("parse_absence", { Parse.absence(it) }, Faelle::classreg)

    @Test fun stundenAusDenRohantworten() {
        val f = abschnitt(doc, "webuntis_stunden")[0]
        assertEquals(Faelle.lessons(f.getJSONArray("ergebnis")), Faelle.webuntisStunden())
        assertTrue(f.getJSONArray("ergebnis").length() > 10)
    }
}
