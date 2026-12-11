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
                Rules.homeworkView(f.getJSONArray("eingabe").objects().map(Faelle::homework), tag(f.getString("heute")),
                    f.optBoolean("ueberfaellig", false)))
        for (f in abschnitt(doc, "homework_accent", 5))
            assertEquals(f.getString("name"), accent(f.getString("ergebnis")),
                Rules.homeworkAccent(Faelle.homework(f.getJSONObject("hausuebung")), tag(f.getString("heute"))))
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
        for (f in abschnitt(doc, "classreg_ausblenden", 5))
            assertEquals(f.getString("name"), f.getJSONArray("ergebnis").objects().map(Faelle::classreg),
                Rules.classregView(f.getJSONArray("eingabe").objects().map(Faelle::classreg), tag(f.getString("heute")),
                    f.getLong("tage"), f.getBoolean("eintraege"), f.optInt("ausblenden", 0)))
        for (f in abschnitt(doc, "messages_ausblenden", 4))
            assertEquals(f.getString("name"), f.getJSONArray("ergebnis").objects().map(Faelle::message),
                Rules.messagesView(f.getJSONArray("eingabe").objects().map(Faelle::message), tag(f.getString("heute")),
                    f.getLong("tage"), f.optInt("ausblenden", 0)))
    }

    private fun accent(token: String) = Accent.values().first { it.token == token }

    @Test fun kompakteZeile() {
        for (f in abschnitt(doc, "compact_line", 20)) {
            val o = f.getJSONObject("ergebnis")
            val soll = Rules.CompactLine(
                o.optString("period"), o.optString("time"), o.optString("subject"), accent(o.optString("subject_accent")),
                o.optBoolean("strike"), o.optString("room"), accent(o.optString("room_accent")), o.optString("pill"),
                accent(o.optString("pill_accent")), accent(o.optString("bar")), o.optBoolean("current"), o.optBoolean("faded"))
            assertEquals(f.getString("name"), soll, Rules.compactLine(Faelle.lesson(f.getJSONObject("stunde")), zeit(f.getString("jetzt")),
                f.optBoolean("kurznamen", false), f.optBoolean("raster", true)))
        }
    }

    @Test fun obenStehendeStunde() {
        for (f in abschnitt(doc, "first_visible", 15)) {
            val stunden = Faelle.lessons(f.getJSONArray("stunden"))
            val jetzt = zeit(f.getString("jetzt"))
            val soll = f.getJSONObject("ergebnis")
            assertEquals(f.getString("name"), listOf(soll.getInt("fokus"), soll.getInt("erste")),
                listOf(Rules.lessonFocus(stunden, jetzt), Rules.firstVisible(stunden, jetzt, f.getInt("kapazitaet"))))
        }
    }

    @Test fun kindAuswahl() {
        for (f in abschnitt(doc, "kid_choice", 8)) {
            val kinder = f.getJSONArray("kinder").let { a -> (0 until a.length()).map { a.getString(it) } }
            val soll = f.getJSONObject("ergebnis")
            val gespeichert = if (f.has("gespeichert")) f.getString("gespeichert") else null
            assertEquals(f.getString("name"), listOf(soll.getBoolean("auswahl"), soll.getString("kind")),
                listOf(Rules.kidChoiceShown(kinder), Rules.kidForWidget(kinder, gespeichert)))
        }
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

    /** Die Stunden eines benannten Plans (next_lesson_plaene), von dem die Fälle von „Nächste Stunde“ ausgehen. */
    private val plaene by lazy { abschnitt(doc, "next_lesson_plaene").associate { it.getString("name") to Faelle.lessons(it.getJSONArray("stunden")) } }
    private fun plan(f: JSONObject) = plaene[f.getString("plan")] ?: error("Plan fehlt: ${f.getString("plan")}")

    private fun nextRow(o: JSONObject) = NextRow(
        o.getString("key"), o.getString("label"), o.optString("subject"), o.optString("teacher"), o.optString("room"),
        o.optString("room_accent"), o.optBoolean("strike"), o.optString("sign"), o.optString("change"), o.optString("when"),
        o.optInt("date"), o.optInt("start"), o.optInt("end"))

    @Test fun naechsteStunde() {
        for (f in abschnitt(doc, "next_lesson", 50)) {
            val soll = f.getJSONObject("ergebnis")
            val abruf = if (f.has("abruf") && !f.isNull("abruf")) zeit(f.getString("abruf")) else null
            val ist = Rules.nextLesson(plan(f), zeit(f.getString("jetzt")), f.optBoolean("kurznamen", false), abruf)
            val erwartet = NextView(soll.getString("state"), soll.optString("head"), soll.optJSONArray("rows")?.objects().orEmpty().map(::nextRow),
                soll.optString("stand"), soll.optBoolean("stand_old"))
            assertEquals(f.getString("name"), erwartet, ist)
        }
    }

    @Test fun wannSichDieNaechsteStundeAendert() {
        for (f in abschnitt(doc, "next_change", 15))
            assertEquals(f.getString("name"), zeit(f.getString("ergebnis")), Rules.nextChange(plan(f), zeit(f.getString("jetzt"))))
    }

    @Test fun standText() {
        for (f in abschnitt(doc, "stand_text", 12)) {
            val abruf = if (f.isNull("abruf")) null else zeit(f.getString("abruf"))
            val soll = f.getJSONObject("ergebnis")
            assertEquals(f.getString("name"), soll.getString("text") to soll.getBoolean("ab_dem_vortag"),
                Rules.standText(abruf, zeit(f.getString("jetzt"))))
        }
    }
}
