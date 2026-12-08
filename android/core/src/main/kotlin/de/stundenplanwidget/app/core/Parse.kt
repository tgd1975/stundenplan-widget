package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject

/*
 * Hilfen für JSON-Werte mit Python-Semantik ("x or ''"). Bewusst ohne optString & Co.:
 * Androids org.json liefert für JSON-null "null" statt des Standardwerts.
 */

/** Python-Wahrheitswert eines JSON-Werts. */
internal fun truthy(v: Any?): Boolean = when (v) {
    null, JSONObject.NULL -> false
    is Boolean -> v
    is Number -> v.toDouble() != 0.0
    is String -> v.isNotEmpty()
    is JSONArray -> v.length() > 0
    is JSONObject -> v.length() > 0
    else -> true
}

/** str(v) – Zahlen ohne ".0". */
internal fun asStr(v: Any?): String = when (v) {
    null, JSONObject.NULL -> ""
    is String -> v
    is Double, is Float -> (v as Number).toDouble().let { if (it == Math.floor(it) && !it.isInfinite()) it.toLong().toString() else it.toString() }
    else -> v.toString()
}

/** int(v or 0) */
internal fun asInt(v: Any?): Int = asLong(v).toInt()

internal fun asLong(v: Any?): Long = when (v) {
    null, JSONObject.NULL -> 0
    is Boolean -> if (v) 1 else 0
    is Number -> v.toLong()
    is String -> v.trim().toLongOrNull() ?: v.trim().toDoubleOrNull()?.toLong() ?: 0
    else -> 0
}

/** str(x.get(key) or "") */
internal fun JSONObject.s(key: String): String = opt(key).let { if (truthy(it)) asStr(it) else "" }

/** int(x.get(key) or 0) */
internal fun JSONObject.i(key: String): Int = asInt(opt(key))

internal fun JSONObject.l(key: String): Long = asLong(opt(key))

/** Objekt oder null (auch bei JSON-null bzw. anderem Typ). */
internal fun JSONObject.obj(key: String): JSONObject? = opt(key) as? JSONObject

internal fun JSONObject.arr(key: String): JSONArray? = opt(key) as? JSONArray

internal fun JSONArray?.objects(): List<JSONObject> =
    if (this == null) emptyList() else (0 until length()).mapNotNull { opt(it) as? JSONObject }

internal fun JSONArray?.values(): List<Any?> =
    if (this == null) emptyList() else (0 until length()).map { opt(it) }

/** Parser für WebUntis-Antworten (parse_* in untis.py). */
object Parse {
    private val DATE_RE = Regex("^(\\d{4})-?(\\d{2})-?(\\d{2})")
    private val T_TIME_RE = Regex("T(\\d{2}):(\\d{2})")
    private val TIME_RE = Regex("^(\\d{1,2}):(\\d{2})")
    private val BLOCK_END_RE = Regex("<br\\s*/?>|</p>|</div>|</li>", RegexOption.IGNORE_CASE)
    private val TAG_RE = Regex("<[^>]+>")
    private val SPACES_RE = Regex("[ \\t]+")
    private val ENTITY_RE = Regex("&(#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);")
    private val ENTITIES = mapOf(
        "amp" to "&", "lt" to "<", "gt" to ">", "quot" to "\"", "apos" to "'", "nbsp" to " ",
        "auml" to "ä", "ouml" to "ö", "uuml" to "ü", "Auml" to "Ä", "Ouml" to "Ö", "Uuml" to "Ü", "szlig" to "ß",
        "euro" to "€", "ndash" to "–", "mdash" to "—", "hellip" to "…", "bull" to "•", "middot" to "·",
        "laquo" to "«", "raquo" to "»", "bdquo" to "„", "ldquo" to "“", "rdquo" to "”", "lsquo" to "‘",
        "rsquo" to "’", "sbquo" to "‚", "shy" to "­", "copy" to "©", "reg" to "®", "deg" to "°",
        "sect" to "§", "para" to "¶", "times" to "×", "divide" to "÷", "frac12" to "½",
        "eacute" to "é", "egrave" to "è", "ecirc" to "ê", "aacute" to "á", "agrave" to "à", "acirc" to "â",
        "oacute" to "ó", "ograve" to "ò", "ocirc" to "ô", "uacute" to "ú", "ugrave" to "ù", "ucirc" to "û",
        "iacute" to "í", "igrave" to "ì", "icirc" to "î", "ccedil" to "ç", "ntilde" to "ñ",
        "Eacute" to "É", "Ccedil" to "Ç", "scaron" to "š", "Scaron" to "Š", "zcaron" to "ž", "Zcaron" to "Ž",
    )

    /** Beliebige WebUntis-Datumsangabe → yyyymmdd (0 = unbekannt, auch ein Tag, den es nicht gibt).
     *  Akzeptiert 20261207, "20261207", "2026-12-07", "2026-12-07T08:00[:00][Z|+01:00]". */
    fun date(v: Any?): Int {
        if (v == null || v == JSONObject.NULL || v == "" || v is Boolean) return 0
        if (v is Number) {
            val i = v.toLong()
            return if (i in 19000101..29991231 && validDate(i.toInt())) i.toInt() else 0
        }
        val m = DATE_RE.find(v.toString().trim()) ?: return 0
        val i = (m.groupValues[1] + m.groupValues[2] + m.groupValues[3]).toInt()
        return if (validDate(i)) i else 0
    }

    /** Ist yyyymmdd ein Tag im Kalender? (20261345 nicht – damit rechnet nichts weiter.) */
    fun validDate(i: Int): Boolean = try { Rules.fromUntis(i); true } catch (_: java.time.DateTimeException) { false }

    /** Uhrzeit → hmm (z. B. 745). Akzeptiert 745, "0745", "07:45", "2026-12-07T07:45". */
    fun time(v: Any?): Int {
        if (v == null || v == JSONObject.NULL || v == "") return 0
        if (v is Boolean) return if (v) 1 else 0
        if (v is Number) return v.toInt()
        val s = v.toString()
        val m = T_TIME_RE.find(s) ?: TIME_RE.find(s)
        if (m != null) return m.groupValues[1].toInt() * 100 + m.groupValues[2].toInt()
        return if (s.isNotEmpty() && s.all { it in '0'..'9' }) s.toIntOrNull() ?: 0 else 0
    }

    fun stripHtml(s: String?): String {
        var t = BLOCK_END_RE.replace(s ?: "", "\n")
        t = TAG_RE.replace(t, "")
        t = unescape(t)
        return SPACES_RE.replace(t, " ").trim()
    }

    fun unescape(s: String): String = ENTITY_RE.replace(s) { m ->
        val e = m.groupValues[1]
        when {
            e.startsWith("#x") || e.startsWith("#X") -> e.substring(2).toIntOrNull(16)?.let(::codePoint) ?: m.value
            e.startsWith("#") -> e.substring(1).toIntOrNull()?.let(::codePoint) ?: m.value
            else -> ENTITIES[e] ?: m.value
        }
    }

    private fun codePoint(cp: Int): String? =
        if (cp in 1..0x10FFFF && cp !in 0xD800..0xDFFF) String(Character.toChars(cp)) else null

    /** name_of: erster nicht leerer Schlüssel eines Objekts, ein String selbst, sonst "". */
    fun nameOf(v: Any?, vararg keys: String): String {
        if (v is JSONObject) {
            for (k in keys) v.opt(k).let { if (truthy(it)) return asStr(it) }
            return ""
        }
        return v as? String ?: ""
    }

    fun joinNames(arr: Any?, vararg keys: String): String =
        (arr as? JSONArray).values().map { nameOf(it, *keys) }.filter { it.isNotEmpty() }.joinToString(", ")

    private class Names(val short: String, val long: String, val org: String, val changed: Boolean)

    private fun names(arr: Any?): Names {
        val short = ArrayList<String>(); val long = ArrayList<String>(); val org = ArrayList<String>()
        var changed = false
        for (d in (arr as? JSONArray).objects()) {
            val n = d.s("name"); val ln = d.s("longname")
            if (n.isNotEmpty()) short += n
            if (n.isNotEmpty() || ln.isNotEmpty()) long += ln.ifEmpty { n }
            if (d.has("orgid") || truthy(d.opt("orgname"))) {
                changed = true
                if (truthy(d.opt("orgname"))) org += d.s("orgname")
            }
        }
        return Names(short.joinToString(", "), long.joinToString(", "), org.joinToString(", "), changed)
    }

    fun lesson(v: Any?): Lesson? {
        val d = v as? JSONObject ?: return null
        val date = date(d.opt("date"))
        if (date == 0) return null   // fehlt oder gibt es nicht (20261345)
        val su = names(d.opt("su")); val te = names(d.opt("te")); val ro = names(d.opt("ro"))
        var subject = su.short
        var subjectLong = su.long
        if (subject.isEmpty()) {   // Veranstaltung ohne Fach
            subject = d.s("lstext").ifEmpty { d.s("activityType") }
            subjectLong = subject
        }
        val infos = ArrayList<String>()
        for (k in arrayOf("substText", "lstext", "info")) {
            val x = d.s(k).trim()
            if (x.isNotEmpty() && x != subject && x !in infos) infos += x
        }
        val kl = (d.opt("kl") as? JSONArray).objects().firstOrNull()
        return Lesson(
            date = date, start = d.i("startTime"), end = d.i("endTime"),
            subject = subject, subjectLong = subjectLong,
            teacher = te.short, teacherLong = te.long, teacherOrg = te.org, teacherChanged = te.changed,
            room = ro.short, roomLong = ro.long, roomOrg = ro.org, roomChanged = ro.changed,
            code = d.s("code"), lsType = d.s("lstype"), info = infos.joinToString(" · "),
            classId = kl?.i("id") ?: 0, className = kl?.s("name") ?: "",
        )
    }

    fun homework(v: Any?): Homework? {
        val x = v as? JSONObject ?: return null
        val due = date(x.opt("dueDate"))
        if (due == 0) return null
        val subject = x.opt("subject")
        val subj = if (subject is JSONObject) nameOf(subject, "name", "longName", "displayName", "nameShort")
        else if (truthy(subject)) asStr(subject) else ""
        val text = x.opt("homework").let { if (truthy(it)) asStr(it) else x.s("text") }
        return Homework(x.l("id"), subj, due, date(x.opt("date")), stripHtml(text), stripHtml(x.s("remark")),
            truthy(x.opt("completed")))
    }

    fun examRest(x: JSONObject): Exam = Exam(
        id = x.opt("examId").let { if (truthy(it)) asLong(it) else x.l("id") },
        date = date(x.opt("examStart")), start = time(x.opt("examStart")), end = time(x.opt("examEnd")),
        subject = nameOf(x.opt("subject"), "longName", "displayName", "shortName"),
        kind = nameOf(x.opt("examType"), "longName", "displayName", "shortName"),
        name = x.s("examName"), text = stripHtml(x.s("examText")),
        rooms = joinNames(x.opt("rooms"), "shortName", "displayName"),
        teachers = joinNames(x.opt("teachers"), "displayName", "shortName"),
    )

    fun examLegacy(x: JSONObject): Exam = Exam(
        id = x.l("id"), date = date(x.opt("examDate")), start = time(x.opt("startTime")), end = time(x.opt("endTime")),
        subject = x.s("subject"), kind = x.s("examType"), name = x.s("name"), text = stripHtml(x.s("text")),
        rooms = x.arr("rooms").values().joinToString(", ") { asStr(it) },
        teachers = x.arr("teachers").values().joinToString(", ") { asStr(it) },
    )

    fun absence(v: Any?): ClassregItem? {
        val x = v as? JSONObject ?: return null
        val reason = x.s("reason")
        val low = reason.lowercase()
        val late = "versp" in low || "late" in low
        val excused = x.opt("isExcused")
        val status = x.s("excuseStatus").ifEmpty {
            if (truthy(excused)) Texte.abwesenheitEntschuldigt else if (excused == false) Texte.abwesenheitOffen else ""
        }
        return ClassregItem(
            kind = if (late) "late" else "absence", date = date(x.opt("startDate")),
            start = time(x.opt("startTime")), end = time(x.opt("endTime")), endDate = date(x.opt("endDate")),
            title = reason.ifEmpty { Texte.abwesenheitVorgabe }, text = stripHtml(x.s("text")), subject = "",
            status = status, excused = excused as? Boolean,
        )
    }
}
