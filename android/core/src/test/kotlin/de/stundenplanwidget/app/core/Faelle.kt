package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject
import java.time.LocalDate
import java.time.LocalDateTime

/**
 * Die gemeinsamen Testfälle aller Plattformen (gemeinsam/faelle/, erzeugt von tools/gemeinsam.py aus der Referenz
 * linux/untis.py und linux/feste.py) und die fiktiven Daten (gemeinsam/fiktiv.json, SI-7). Gradle legt den Ordner
 * gemeinsam/ als Test-Ressource ab (core/build.gradle.kts); die Dateien werden nur gelesen. Felder, die der Standardwert
 * ist, fehlen in den Fällen und werden hier wieder eingesetzt.
 */
object Faelle {
    fun text(pfad: String): String =
        (Faelle::class.java.getResourceAsStream("/$pfad") ?: error("Ressource fehlt: $pfad (gemeinsam/ als Test-Ressource?)"))
            .use { String(it.readBytes(), Charsets.UTF_8) }

    fun laden(name: String) = JSONObject(text("faelle/$name"))

    /** Ein Abschnitt einer Falldatei; ein leerer Abschnitt ist ein Fehler (sonst bliebe ein Test grün, der nichts prüft). */
    fun abschnitt(doc: JSONObject, name: String, mindestens: Int = 1): List<JSONObject> {
        val liste = doc.getJSONArray(name).objects()
        check(liste.size >= mindestens) { "$name: weniger als $mindestens Fälle (${liste.size})" }
        return liste
    }

    fun JSONArray.objects(): List<JSONObject> = (0 until length()).map { getJSONObject(it) }
    private fun JSONObject.liste(k: String): List<JSONObject> = optJSONArray(k)?.objects().orEmpty()
    private fun JSONObject.s(k: String) = if (has(k) && !isNull(k)) getString(k) else ""
    private fun JSONObject.i(k: String) = if (has(k) && !isNull(k)) getInt(k) else 0
    private fun JSONObject.b(k: String) = has(k) && !isNull(k) && getBoolean(k)

    fun tag(s: String): LocalDate = LocalDate.parse(s)
    fun zeit(s: String): LocalDateTime = LocalDateTime.parse(s)

    fun lesson(o: JSONObject) = Lesson(
        o.i("date"), o.i("start"), o.i("end"), o.s("subject"), o.s("subjectLong"), o.s("teacher"), o.s("teacherLong"),
        o.s("teacherOrg"), o.b("teacherChanged"), o.s("room"), o.s("roomLong"), o.s("roomOrg"), o.b("roomChanged"),
        o.s("code"), o.s("lsType"), o.s("info"), o.s("periodFrom"), o.s("periodTo"), o.i("classId"), o.s("className"),
    )
    fun lessons(a: JSONArray) = a.objects().map(::lesson)
    fun homework(o: JSONObject) = Homework(o.getLong("id"), o.s("subject"), o.i("dueDate"), o.i("date"), o.s("text"),
        o.s("remark"), o.b("completed"))
    fun exam(o: JSONObject) = Exam(o.getLong("id"), o.i("date"), o.i("start"), o.i("end"), o.s("subject"), o.s("kind"),
        o.s("name"), o.s("text"), o.s("rooms"), o.s("teachers"))
    fun classreg(o: JSONObject) = ClassregItem(o.getString("kind"), o.i("date"), o.i("start"), o.i("end"), o.i("endDate"),
        o.s("title"), o.s("text"), o.s("subject"), o.s("status"), if (o.has("excused") && !o.isNull("excused")) o.getBoolean("excused") else null)
    fun message(o: JSONObject) = Message(o.getLong("id"), o.getString("kind"), o.i("date"), o.i("time"), o.s("subject"),
        o.s("sender"), o.s("preview"), o.b("unread"))
    fun child(o: JSONObject) = Child(o.getInt("id"), o.getString("name"), o.i("classId"), o.s("className"))
    fun kind(o: JSONObject) = ChildData(child(o.getJSONObject("child")), o.liste("lessons").map(::lesson),
        o.liste("homework").map(::homework), o.liste("exams").map(::exam), o.liste("classreg").map(::classreg))

    /** Stunden aus den Rohantworten von WebUntis (Stundenplan und Zeitraster), wie die App sie verarbeitet. */
    fun webuntisStunden(): List<Lesson> {
        val tt = JSONObject(text("faelle/webuntis/timetable.json")).getJSONArray("result")
        val raw = (0 until tt.length()).mapNotNull { Parse.lesson(tt.get(it)) }
        val tg = JSONObject(text("faelle/webuntis/timegrid.json")).getJSONArray("result")
        val grid = ArrayList<TimeUnit>()
        for (d in tg.objects()) for (x in d.getJSONArray("timeUnits").objects())
            grid += TimeUnit(d.getInt("day"), x.getString("name"), x.getInt("startTime"), x.getInt("endTime"))
        return Rules.applyTimegrid(raw, grid)
    }

    /** gemeinsam/fiktiv.json: Namen, Klassen, Fächer, Geburtstage und Server des Mocks (nur erfunden, SI-7). */
    object Fiktiv {
        private val doc by lazy { JSONObject(text("fiktiv.json")) }
        val server: String get() = doc.getString("server")
        val server2: String get() = doc.getString("server_2")
        val schuleBindestrich: String get() = doc.getString("schule_mit_bindestrich")
        val schuleLeerzeichen: String get() = doc.getString("schule_mit_leerzeichen")
        val klasseUnbekannt: String get() = doc.getString("klasse_unbekannt")

        /** Geburtstag der Person mit dieser Kennung (Schüler oder Eltern-Konto) als „TT.MM.JJJJ“. */
        fun geburtstag(id: Int): String = geburtstagIso(id).split("-").reversed().joinToString(".")

        /** Wie [geburtstag], aber als „JJJJ-MM-TT“, wie ihn WebUntis liefert. */
        fun geburtstagIso(id: Int): String =
            (doc.getJSONObject("schueler").optJSONObject("$id") ?: doc.getJSONObject("eltern").getJSONObject("$id")).getString("geburtstag")

        /** Alle Geburtstage der fiktiven Personen: Kennung → „JJJJ-MM-TT“. */
        fun geburtstage(): Map<Int, String> =
            listOf("schueler", "eltern").flatMap { g -> doc.getJSONObject(g).keys().asSequence().map { it.toInt() to geburtstagIso(it.toInt()) } }.toMap()

        val schalttag: String get() = doc.getString("geburtstag_schalttag").split("-").reversed().joinToString(".")
    }
}
