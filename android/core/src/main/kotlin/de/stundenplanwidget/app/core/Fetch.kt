package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject
import java.time.LocalDate

/*
 * Abruf aus WebUntis – Port von linux/untis.py (fetch_account, search_schools und die Endpunkte der Sitzung).
 *
 * Schnittstellen:
 * - JSON-RPC  /WebUntis/jsonrpc.do            Anmeldung, Stundenplan, Zeitraster, Klassenbucheinträge
 * - REST      /WebUntis/api/rest/view/v1/...  Kinder, Hausübungen, Tests, Mitteilungen (Bearer-Token)
 * - alt       /WebUntis/api/...               Rückfall für Hausübungen/Tests, Abwesenheiten, Nachrichten des Tages
 */
object Untis {
    /** [baseUrls] sind die Adressen der Schulsuche (nur die Tests setzen sie, damit ein Fehlschlag nie ins Internet geht). */
    fun searchSchools(query: String, extraUrls: List<String> = emptyList(), baseUrls: List<String> = Http.SEARCH_URLS): List<SchoolInfo> {
        val q = query.trim()
        if (q.length < 3) throw UntisException(-6003, Texte.fehlerSucheZuKurz)
        val body = JSONObject()
            .put("id", "wu_schulsuche-" + System.currentTimeMillis())
            .put("method", "searchSchool")
            .put("params", JSONArray().put(JSONObject().put("search", q.lowercase())))
            .put("jsonrpc", "2.0")
            .toString().toByteArray(Charsets.UTF_8)
        var last: UntisException? = null
        for (url in extraUrls + baseUrls) {
            try {
                val (status, text) = Http.http("POST", url, mapOf("Content-Type" to "application/json", "Accept" to "application/json"), body)
                val root = Http.json(text, "Schulsuche") as? JSONObject ?: throw UntisException(0, Texte.fehlerUnerwartet("Schulsuche"))
                if (truthy(root.opt("error"))) {
                    val err = root.obj("error")
                    val code = err?.i("code") ?: 0
                    throw UntisException(if (code != 0) code else -1,
                        Http.RPC_ERRORS[code] ?: err?.s("message")?.ifEmpty { null } ?: Texte.fehlerWebuntisStandard,
                        Http.RPC_ERRORS[code] ?: Texte.fehlerWebuntisKurz)   // fester Text für den Bericht: nie die Servermeldung
                }
                if (status >= 400) throw Http.httpError(status, text, "Schulsuche")
                return root.obj("result")?.arr("schools").objects().map {
                    SchoolInfo(it.s("displayName"), it.s("loginName"), it.s("server"), it.s("serverUrl"), it.s("address"))
                }
            } catch (e: UntisException) {
                if (e.code != 0 && e.code !in 300..599) throw e
                last = e
            }
        }
        throw last ?: UntisException(0, Texte.fehlerSucheNichtErreichbar)
    }

    /**
     * Die Bereiche eines Kindes abrufen: Fehler eines Bereichs landen in [errors] (Anzeige) und [report] (fester Text
     * für die Diagnose); bei einem Verbindungsfehler bleiben die letzten Daten stehen (RFE-1). Fehler des Zugangs gehen
     * weiter (Http.guarded).
     */
    internal class Bereiche(private val hatAlt: Boolean, private val version: String) {
        val errors = LinkedHashMap<String, String>()
        val report = LinkedHashMap<String, String>()

        fun <T> abrufen(section: String, letzte: () -> List<T>, fn: () -> List<T>): List<T> {
            val (value, err) = Http.guarded(fn)
            if (err == null) return value.orEmpty()
            val shown = Http.withVersion(err, version)
            errors[section] = shown.message.orEmpty(); report[section] = shown.report()
            return if (err.connection && hatAlt) letzte() else emptyList()
        }
    }

    /**
     * Alles für einen Zugang holen (eine Sitzung, seriell). Fehler einzelner Bereiche landen in
     * ChildData.errors, jede unerwartete Antwort als „Unerwartete Antwort.“ (RFB-3). Anmeldefehler und Fehler des
     * ganzen Zugangs (keine Antwort bei der Kinderliste, Neuanmeldung gescheitert) werden als UntisException geworfen;
     * der Aufrufer behält dann seine alten Daten. [previous]: die letzten Daten – bei einem Verbindungsfehler
     * (keine Antwort, Zeitüberschreitung, 5xx) bleiben die letzten Daten dieses Bereichs stehen, dazu der Fehler
     * (RFE-1); eine Absage des Servers (403, nicht freigegeben) leert den Bereich wie bisher. Mit [trace] landen die
     * Antworten für die Diagnose (Diagnose.kt) in der Liste – dort werden sie anonymisiert.
     */
    fun fetchAccount(
        server: String, school: String, user: String, password: String, className: String = "",
        today: LocalDate = LocalDate.now(), nowMillis: Long = System.currentTimeMillis(),
        trace: MutableList<TraceEntry>? = null, previous: AccountData? = null,
    ): AccountData {
        val s = Session(server, school)
        s.trace = trace
        s.login(user, password)
        try {
            val version = s.serverVersion()
            val kids = s.children()
            val grid = Http.guarded { s.timegrid() }.first.orEmpty()
            val children = ArrayList<ChildData>()
            for (k in kids) {
                var kid = k
                val old = previous?.children?.firstOrNull { it.child.id == k.id }
                val b = Bereiche(old != null, version)
                val lessons = b.abrufen("timetable", {
                    kid = kid.copy(classId = old!!.child.classId, className = old.child.className)
                    old.lessons
                }) {
                    val raw = try {
                        s.upcoming(kid.id, 5, today)
                    } catch (e: UntisException) {
                        if (e.account || className.isBlank()) throw e
                        s.upcoming(s.findClassId(className), 1, today)
                    }
                    val l = Rules.applyTimegrid(raw, grid)
                    if (l.isNotEmpty()) {
                        val (id, name) = Rules.mostCommonClass(l)
                        kid = kid.copy(classId = id, className = name)
                    }
                    l
                }
                val homework = b.abrufen("homework", { old!!.homework }) { s.homework(kid, today) }
                val exams = b.abrufen("exams", { old!!.exams }) { s.exams(kid, today) }
                // Klassenbucheinträge und Abwesenheiten: zwei Abrufe mit eigenem Fehler, eine Liste (Zwischenspeicher)
                val classreg = ArrayList<ClassregItem>()
                classreg += b.abrufen("classreg", { old!!.classreg.filter { it.kind == "entry" } }) { s.classreg(kid, today) }
                classreg += b.abrufen("absences", { old!!.classreg.filter { it.kind != "entry" } }) { s.absences(kid, today) }
                children += ChildData(kid, lessons, homework, exams, classreg, b.errors, b.report)
            }
            val msgs = s.messages(today, previous?.messages?.filter { it.kind == "message" })
            val msgError = msgs.error?.let { Http.withVersion(it, version) }
            val error = if (kids.isEmpty()) Texte.fehlerKeineSchueler else ""
            return AccountData(children, msgs.messages, msgError?.message.orEmpty(), msgError?.report().orEmpty(), nowMillis, error, 0, version)
        } finally {
            s.logout()
        }
    }
}

// ---------------------------------------------------------------- Kinder

/**
 * Ein Weg zur Kinderliste: Verbindungsfehler und Fehler des Zugangs gehen weiter, jede andere Ausnahme (unerwartete
 * Antwort) heißt: dieser Weg gibt nichts her, der nächste kommt dran.
 */
private inline fun weg(kids: MutableList<Child>, fn: () -> Unit) {
    try {
        fn()
    } catch (e: UntisException) {
        if (e.code == 401) e.account = true   // 401 heißt: Zugang abgelehnt, auch auf den Nebenwegen
        if (e.connection || e.account) throw e
    } catch (_: Exception) {
        kids.clear()
    }
}

/**
 * Schülerkonto: das Kind selbst. Eltern-Konto: alle verknüpften Kinder. Kein Weg ist Pflicht: fehlt einer (403,
 * 404, unerwartete Antwort), gilt der nächste. Kein Netz, 5xx und ein Fehler der Anmeldung dagegen sind ein Fehler
 * des Zugangs – sonst wäre die Kinderliste leer und der Zwischenspeicher überschrieben (RFB-2).
 */
fun Session.children(): List<Child> {
    val kids = ArrayList<Child>()
    weg(kids) {
        val menu = rest("GET", "api/rest/view/v1/timetable/menu") as? JSONObject ?: JSONObject()
        for (dep in menu.arr("dependents").objects()) {
            val r = dep.obj("resource") ?: JSONObject()
            if (dep.s("type").uppercase() == "STUDENT" && truthy(r.opt("id")))
                kids += Child(r.i("id"), Parse.nameOf(r, "displayName", "longName", "shortName").ifEmpty { Texte.kindNameVorgabe(asInt(r.opt("id")).toString()) })
        }
        val mine = menu.obj("myTimetable") ?: JSONObject()
        val r = mine.obj("resource")
        if (kids.isEmpty() && mine.s("type").uppercase() == "STUDENT" && r != null && truthy(r.opt("id")))
            kids += Child(r.i("id"), Parse.nameOf(r, "displayName", "longName", "shortName").ifEmpty { Texte.kindNameVorgabe(asInt(r.opt("id")).toString()) })
    }
    if (kids.isEmpty()) {
        weg(kids) {
            ensureApp()
            for (st in app?.obj("user")?.arr("students").objects()) {
                val sid = listOf("id", "personId", "studentId").map { st.opt(it) }.firstOrNull { truthy(it) }
                if (sid != null) {
                    val id = asInt(sid)
                    kids += Child(id, Parse.nameOf(st, "displayName", "name", "longName").ifEmpty { Texte.kindNameVorgabe(id.toString()) })
                }
            }
        }
    }
    if (kids.isEmpty() && personType == 5) {
        var name = ""
        weg(kids) {
            ensureApp()
            name = Parse.nameOf(app?.obj("user")?.opt("person"), "displayName")
        }
        kids += Child(personId, name.ifEmpty { user })
    }
    return kids
}

// ---------------------------------------------------------------- Stundenplan

fun Session.timegrid(): List<TimeUnit> {
    val out = ArrayList<TimeUnit>()
    for (d in (rpc("getTimegridUnits") as? JSONArray).objects())
        for (u in d.arr("timeUnits").objects())
            out += TimeUnit(d.i("day"), u.s("name"), u.i("startTime"), u.i("endTime"))
    return out
}

fun Session.findClassId(name: String): Int {
    for (k in (rpc("getKlassen") as? JSONArray).objects())
        if (k.s("name").trim().lowercase() == name.trim().lowercase()) return k.i("id")
    throw UntisException(0, Texte.fehlerKlasseNichtGefunden(name), Texte.fehlerKlasseNichtGefundenKurz)
}

fun Session.timetable(elId: Int, elType: Int, start: LocalDate, end: LocalDate): List<Lesson> {
    val fields = JSONArray(listOf("id", "name", "longname"))
    val opts = JSONObject()
        .put("element", JSONObject().put("id", elId).put("type", elType))
        .put("startDate", Rules.toUntis(start)).put("endDate", Rules.toUntis(end))
        .put("showInfo", true).put("showSubstText", true).put("showLsText", true)
        .put("showBooking", true).put("showStudentgroup", true)
        .put("klasseFields", fields).put("roomFields", fields)
        .put("subjectFields", fields).put("teacherFields", fields)
    val res = rpc("getTimetable", JSONObject().put("options", opts))
    if (truthy(res) && res !is JSONArray) throw Http.unexpected()
    return (res as? JSONArray).values().mapNotNull { Parse.lesson(it) }
}

/** Heute + 13 Tage; reicht der Zeitraum über das Schuljahr hinaus, wird er verkleinert. */
fun Session.upcoming(elId: Int, elType: Int, today: LocalDate): List<Lesson> {
    for (span in longArrayOf(Rules.TIMETABLE_DAYS, 6, 2, 0)) {
        try {
            return timetable(elId, elType, today, today.plusDays(span))
        } catch (e: UntisException) {
            if (e.code != -7004 && e.code != -8507) throw e
        }
    }
    return emptyList()   // heute außerhalb des Schuljahres (Ferien)
}

// ---------------------------------------------------------------- Hausübungen

fun Session.homework(child: Child, today: LocalDate): List<Homework> {
    val start = today.plusDays(Rules.HOMEWORK_FROM)
    val end = today.plusDays(Rules.HOMEWORK_TO)
    try {
        val body = JSONObject()
            .put("classId", if (child.classId != 0) child.classId else JSONObject.NULL)
            .put("teacherId", JSONObject.NULL).put("subjectId", JSONObject.NULL)
            .put("dateRange", JSONObject().put("start", start.toString()).put("end", end.toString()))
            .put("dateRangeType", "WEEK")
        val res = rest("POST", "api/rest/view/v1/classreg/homework/list", body = body)
        if (truthy(res) && res !is JSONObject) throw Http.unexpected()
        return (res as? JSONObject)?.arr("homeworkList").values().mapNotNull { Parse.homework(it) }
    } catch (e: UntisException) {
        if (e.code !in intArrayOf(400, 403, 404, 405)) throw e
    }
    val data = legacy("api/homeworks/lessons", listOf("startDate" to Rules.toUntis(start), "endDate" to Rules.toUntis(end)))
    val subjects = HashMap<Long, String>()
    for (l in data.arr("lessons").objects()) subjects[l.l("id")] = Parse.nameOf(l, "subject", "name")
    val out = ArrayList<Homework>()
    for (x in data.arr("homeworks").values()) {
        val h = Parse.homework(x) ?: continue
        out += if (h.subject.isNotEmpty()) h else h.copy(subject = subjects[(x as JSONObject).l("lessonId")] ?: "")
    }
    return out
}

// ---------------------------------------------------------------- Tests

fun Session.exams(child: Child, today: LocalDate): List<Exam> {
    val start = today
    val end = today.plusDays(Rules.EXAMS_TO)
    try {
        val res = rest("GET", "api/rest/view/v1/exams",
            listOf("start" to start.toString(), "end" to end.toString(), "withDeleted" to "false"))
        if (truthy(res) && res !is JSONObject) throw Http.unexpected()
        val out = ArrayList<Exam>()
        for (x in (res as? JSONObject)?.arr("exams").objects()) {
            if (truthy(x.opt("deleted"))) continue
            val ids = x.arr("students").objects().map { it.l("id") }
            val classes = x.arr("classes").objects().map { it.l("id") }
            if (ids.isNotEmpty() && child.id.toLong() !in ids) continue
            if (ids.isEmpty() && classes.isNotEmpty() && child.classId != 0 && child.classId.toLong() !in classes) continue
            out += Parse.examRest(x)
        }
        return out
    } catch (e: UntisException) {
        if (e.code !in intArrayOf(400, 403, 404, 405)) throw e
    }
    val data = legacy("api/exams", listOf("startDate" to Rules.toUntis(start), "endDate" to Rules.toUntis(end),
        "klasseId" to (if (child.classId != 0) child.classId else -1), "withGrades" to "false"))
    val out = ArrayList<Exam>()
    for (x in data.arr("exams").objects()) {
        val ids = x.arr("assignedStudents").objects().map { it.l("id") }
        if (ids.isNotEmpty() && child.id.toLong() !in ids) continue
        out += Parse.examLegacy(x)
    }
    return out
}

// ---------------------------------------------------------------- Abwesenheiten, Klassenbucheinträge

/** Abwesenheiten und Verspätungen (eigener Bereich "absences"). */
fun Session.absences(child: Child, today: LocalDate): List<ClassregItem> {
    val start = today.plusDays(Rules.CLASSREG_FROM)
    val data = legacy("api/classreg/absences/students", listOf("startDate" to Rules.toUntis(start),
        "endDate" to Rules.toUntis(today), "studentId" to child.id, "excuseStatusId" to -1))
    return data.arr("absences").values().mapNotNull { Parse.absence(it) }
}

/**
 * Klassenbucheinträge (Bereich "classreg"): zuerst der Web-Abruf der Weboberfläche; scheitert er mit 400, 403, 404 oder
 * 405, der JSON-RPC-Rückfall getClassregEvents. „Nicht freigegeben“ nur, wenn auch der -32601 meldet.
 */
fun Session.classreg(child: Child, today: LocalDate): List<ClassregItem> {
    val start = today.plusDays(Rules.CLASSREG_FROM)
    try {
        val data = legacy("api/classreg/classregevents", listOf("startDate" to Rules.toUntis(start),
            "endDate" to Rules.toUntis(today), "studentId" to child.id))
        val rows = data.opt("rows")
        if (truthy(rows) && rows !is JSONArray) throw Http.unexpected()
        return (rows as? JSONArray).objects().mapNotNull { Parse.classregRow(it, child) }
    } catch (e: UntisException) {
        if (e.code !in intArrayOf(400, 403, 404, 405)) throw e
    }
    val out = ArrayList<ClassregItem>()
    val params = JSONObject().put("startDate", Rules.toUntis(start)).put("endDate", Rules.toUntis(today))
        .put("element", JSONObject().put("id", child.id).put("type", 5))
    val res = try {
        try {
            rpc("getClassregEvents", params)
        } catch (e: UntisException) {
            if (e.code != -32602 && e.code != -32600) throw e
            rpc("getClassregEvents", JSONObject().put("startDate", Rules.toUntis(start)).put("endDate", Rules.toUntis(today)))
        }
    } catch (e: UntisException) {
        if (e.code == -32601) throw UntisException(e.code, Rules.CLASSREG_NOT_OFFERED)
        throw e
    }
    if (truthy(res) && res !is JSONArray) throw Http.unexpected()
    for (x in (res as? JSONArray).objects()) {
        if (truthy(x.opt("studentid")) && x.i("studentid") != child.id) continue
        out += ClassregItem("entry", Parse.date(x.opt("date")), title = x.s("reason"), text = x.s("text"), subject = x.s("subject"))
    }
    return out
}

// ---------------------------------------------------------------- Mitteilungen

/** Mitteilungen und Nachrichten des Tages; [error]: der Fehler der Mitteilungen (RFB-4). */
class MessagesResult(val messages: List<Message>, val error: UntisException?)

/**
 * Nachrichten des Tages und Mitteilungen. Scheitern die Mitteilungen, kommen die Nachrichten des Tages trotzdem
 * (RFB-4); bei einem Verbindungsfehler bleiben die letzten Mitteilungen ([previous], RFE-1). Die Nachrichten des
 * Tages gelten nur für heute und bleiben nie stehen; fehlen sie, ist das kein Fehler – nicht jede Schule bietet
 * sie an.
 */
fun Session.messages(today: LocalDate, previous: List<Message>? = null): MessagesResult {
    val out = ArrayList<Message>()
    out += Http.guarded {
        val data = legacy("api/public/news/newsWidgetData", listOf("date" to Rules.toUntis(today)))
        data.arr("messagesOfDay").objects().map { x ->
            Message(x.l("id"), "news", Rules.toUntis(today), 0, Parse.stripHtml(x.s("subject")), "", Parse.stripHtml(x.s("text")))
        }
    }.first.orEmpty()
    val (found, error) = Http.guarded {
        val res = rest("GET", "api/rest/view/v1/messages")
        if (truthy(res) && res !is JSONObject) throw Http.unexpected()
        ((res as? JSONObject) ?: JSONObject()).arr("incomingMessages").objects().map { x ->
            Message(x.l("id"), "message", Parse.date(x.opt("sentDateTime")), Parse.time(x.opt("sentDateTime")),
                x.s("subject"), Parse.nameOf(x.opt("sender"), "displayName"), Parse.stripHtml(x.s("contentPreview")),
                !truthy(x.opt("isMessageRead")))
        }
    }
    out += found ?: (if (error?.connection == true) previous.orEmpty() else emptyList())
    return MessagesResult(out, error)
}
