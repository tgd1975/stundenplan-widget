package de.stundenplanwidget.app.core

import de.stundenplanwidget.app.core.Faelle.abschnitt
import de.stundenplanwidget.app.core.Faelle.objects
import de.stundenplanwidget.app.core.Faelle.tag
import de.stundenplanwidget.app.core.Faelle.zeit
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/**
 * Die Regeln der Referenz (gemeinsam/faelle/regeln.json) gegen den Kern: dieselben Eingaben, dasselbe „jetzt“, dasselbe
 * Ergebnis. Ersetzt die von Hand kopierten Regeltests (RFB-44). Weicht ein Ergebnis ab, ist der Kern nachzuziehen – oder,
 * wenn die Referenz belegt falsch ist, dort zu ändern und die Datei mit tools/gemeinsam.py neu zu erzeugen.
 */
class FaelleRegelnTest {
    private val doc = Faelle.laden("regeln.json")

    @Test fun listCutUndMoreText() {
        for (f in abschnitt(doc, "list_cut"))
            assertEquals(f.toString(), listOf(f.getJSONArray("ergebnis").getInt(0), f.getJSONArray("ergebnis").getInt(1)),
                Rules.listCut(f.getString("bereich"), f.getInt("anzahl")).toList())
        for (f in abschnitt(doc, "more_text")) assertEquals(f.getString("ergebnis"), Rules.moreText(f.getInt("weitere")))
    }

    @Test fun dayLabel() {
        for (f in abschnitt(doc, "day_label"))
            assertEquals(f.toString(), f.getString("ergebnis"), Rules.dayLabel(f.getInt("datum"), tag(f.getString("heute"))))
    }

    @Test fun merge() {
        for (f in abschnitt(doc, "merge"))
            assertEquals(f.getString("name"), Faelle.lessons(f.getJSONArray("ergebnis")), Rules.merge(Faelle.lessons(f.getJSONArray("eingabe"))))
    }

    @Test fun pickDay() {
        for (f in abschnitt(doc, "pick_day")) {
            val stunden = if (f.optString("quelle") == "webuntis") Faelle.webuntisStunden() else Faelle.lessons(f.getJSONArray("stunden"))
            val view = Rules.pickDay(stunden, zeit(f.getString("jetzt")))
            val soll = f.opt("ergebnis")
            if (soll == null || soll == JSONObject.NULL) { assertNull(f.getString("name"), view); continue }
            soll as JSONObject
            view!!
            assertEquals(f.getString("name"),
                listOf(soll.getString("datum"), soll.getBoolean("ist_heute"), soll.getString("titel"), soll.getString("datum_text")),
                listOf(view.date.toString(), view.isToday, view.title, view.dateText))
            assertEquals(f.getString("name"), Faelle.lessons(soll.getJSONArray("stunden")), view.lessons)
        }
    }

    @Test fun listenDerWidgets() {
        for (f in abschnitt(doc, "homework_view"))
            assertEquals(f.getString("name"), f.getJSONArray("ergebnis").objects().map(Faelle::homework),
                Rules.homeworkView(f.getJSONArray("eingabe").objects().map(Faelle::homework), tag(f.getString("heute"))))
        for (f in abschnitt(doc, "exams_view"))
            assertEquals(f.getString("name"), f.getJSONArray("ergebnis").objects().map(Faelle::exam),
                Rules.examsView(f.getJSONArray("eingabe").objects().map(Faelle::exam), tag(f.getString("heute"))))
        for (f in abschnitt(doc, "classreg_view"))
            assertEquals(f.getString("name"), f.getJSONArray("ergebnis").objects().map(Faelle::classreg),
                Rules.classregView(f.getJSONArray("eingabe").objects().map(Faelle::classreg), tag(f.getString("heute")),
                    f.getLong("tage"), f.getBoolean("eintraege")))
        for (f in abschnitt(doc, "messages_view"))
            assertEquals(f.getString("name"), f.getJSONArray("ergebnis").objects().map(Faelle::message),
                Rules.messagesView(f.getJSONArray("eingabe").objects().map(Faelle::message), tag(f.getString("heute")), f.getLong("tage")))
    }

    @Test fun uebersicht() {
        for (f in abschnitt(doc, "overview")) {
            val kinder = f.getJSONArray("kinder").objects().map(Faelle::kind)
            val nachrichten = f.getJSONArray("nachrichten").objects().map(Faelle::message)
            val jetzt = zeit(f.getString("jetzt"))
            val ist = if (f.has("limit")) Rules.overview(kinder, nachrichten, jetzt, f.getInt("limit")) else Rules.overview(kinder, nachrichten, jetzt)
            val soll = f.getJSONArray("ergebnis").objects().map {
                OverviewItem(it.getInt("date"), it.optInt("time", 0), it.getInt("prio"), it.getString("kind"), it.getString("title"),
                    it.optString("detail", ""), it.optString("child", ""))
            }
            assertEquals(f.getString("name"), soll, ist)
        }
    }
}
