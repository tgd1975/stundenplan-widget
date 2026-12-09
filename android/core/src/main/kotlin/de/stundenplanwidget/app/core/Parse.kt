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
    /** Die 252 benannten Zeichen aus HTML 4 (wie html.entities.name2codepoint in Python) und &apos;: Name=Codepunkt (hex). */
    private val ENTITY_TABLE = """
        quot=22 amp=26 lt=3c gt=3e nbsp=a0 iexcl=a1 cent=a2 pound=a3 curren=a4 yen=a5 brvbar=a6 sect=a7 uml=a8 copy=a9
        ordf=aa laquo=ab not=ac shy=ad reg=ae macr=af deg=b0 plusmn=b1 sup2=b2 sup3=b3 acute=b4 micro=b5 para=b6
        middot=b7 cedil=b8 sup1=b9 ordm=ba raquo=bb frac14=bc frac12=bd frac34=be iquest=bf Agrave=c0 Aacute=c1
        Acirc=c2 Atilde=c3 Auml=c4 Aring=c5 AElig=c6 Ccedil=c7 Egrave=c8 Eacute=c9 Ecirc=ca Euml=cb Igrave=cc
        Iacute=cd Icirc=ce Iuml=cf ETH=d0 Ntilde=d1 Ograve=d2 Oacute=d3 Ocirc=d4 Otilde=d5 Ouml=d6 times=d7 Oslash=d8
        Ugrave=d9 Uacute=da Ucirc=db Uuml=dc Yacute=dd THORN=de szlig=df agrave=e0 aacute=e1 acirc=e2 atilde=e3
        auml=e4 aring=e5 aelig=e6 ccedil=e7 egrave=e8 eacute=e9 ecirc=ea euml=eb igrave=ec iacute=ed icirc=ee iuml=ef
        eth=f0 ntilde=f1 ograve=f2 oacute=f3 ocirc=f4 otilde=f5 ouml=f6 divide=f7 oslash=f8 ugrave=f9 uacute=fa
        ucirc=fb uuml=fc yacute=fd thorn=fe yuml=ff OElig=152 oelig=153 Scaron=160 scaron=161 Yuml=178 fnof=192
        circ=2c6 tilde=2dc Alpha=391 Beta=392 Gamma=393 Delta=394 Epsilon=395 Zeta=396 Eta=397 Theta=398 Iota=399
        Kappa=39a Lambda=39b Mu=39c Nu=39d Xi=39e Omicron=39f Pi=3a0 Rho=3a1 Sigma=3a3 Tau=3a4 Upsilon=3a5 Phi=3a6
        Chi=3a7 Psi=3a8 Omega=3a9 alpha=3b1 beta=3b2 gamma=3b3 delta=3b4 epsilon=3b5 zeta=3b6 eta=3b7 theta=3b8
        iota=3b9 kappa=3ba lambda=3bb mu=3bc nu=3bd xi=3be omicron=3bf pi=3c0 rho=3c1 sigmaf=3c2 sigma=3c3 tau=3c4
        upsilon=3c5 phi=3c6 chi=3c7 psi=3c8 omega=3c9 thetasym=3d1 upsih=3d2 piv=3d6 ensp=2002 emsp=2003 thinsp=2009
        zwnj=200c zwj=200d lrm=200e rlm=200f ndash=2013 mdash=2014 lsquo=2018 rsquo=2019 sbquo=201a ldquo=201c
        rdquo=201d bdquo=201e dagger=2020 Dagger=2021 bull=2022 hellip=2026 permil=2030 prime=2032 Prime=2033
        lsaquo=2039 rsaquo=203a oline=203e frasl=2044 euro=20ac image=2111 weierp=2118 real=211c trade=2122
        alefsym=2135 larr=2190 uarr=2191 rarr=2192 darr=2193 harr=2194 crarr=21b5 lArr=21d0 uArr=21d1 rArr=21d2
        dArr=21d3 hArr=21d4 forall=2200 part=2202 exist=2203 empty=2205 nabla=2207 isin=2208 notin=2209 ni=220b
        prod=220f sum=2211 minus=2212 lowast=2217 radic=221a prop=221d infin=221e ang=2220 and=2227 or=2228 cap=2229
        cup=222a int=222b there4=2234 sim=223c cong=2245 asymp=2248 ne=2260 equiv=2261 le=2264 ge=2265 sub=2282
        sup=2283 nsub=2284 sube=2286 supe=2287 oplus=2295 otimes=2297 perp=22a5 sdot=22c5 lceil=2308 rceil=2309
        lfloor=230a rfloor=230b lang=2329 rang=232a loz=25ca spades=2660 clubs=2663 hearts=2665 diams=2666 apos=27
    """
    private val ENTITIES: Map<String, Int> = ENTITY_TABLE.trim().split(Regex("\\s+")).associate { it.substringBefore('=') to it.substringAfter('=').toInt(16) }

    /** Beliebige WebUntis-Datumsangabe → yyyymmdd (0 = unbekannt, auch ein Tag, den es nicht gibt).
     *  Akzeptiert 20261207, "20261207", "2026-12-07", "2026-12-07T08:00[:00][Z|+01:00]". */
    fun date(v: Any?): Int {
        if (v == null || v == JSONObject.NULL || v == "" || v is Boolean) return 0
        if (v is Number) {
            // Erst als Kommazahl prüfen: ein BigDecimal oder Long jenseits des Bereichs darf nicht beim Umwandeln überlaufen und im Bereich landen.
            val d = v.toDouble()
            if (d.isNaN() || d < 19000101.0 || d >= 29991232.0) return 0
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
            else -> ENTITIES[e]?.let(::codePoint) ?: m.value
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

    /**
     * Eine Zeile von api/classreg/classregevents: Datum ← createDate, Grund ← eventReasonName (leer: categoryName),
     * Text ← text, Fach ← subjectName. Eine Zeile mit anderer studentId gehört einem anderen Kind; fehlt sie, bleibt
     * die Zeile. Nicht angezeigt wird, wer sie angelegt und wer sie bestätigt hat.
     */
    fun classregRow(x: JSONObject, child: Child): ClassregItem? {
        val sid = x.opt("studentId")
        val id = when (sid) { is Number -> sid.toLong(); is String -> sid.trim().toLongOrNull() ?: 0L; else -> 0L }
        if (id != 0L && id != child.id.toLong()) return null
        return ClassregItem("entry", date(x.opt("createDate")),
            title = x.s("eventReasonName").ifEmpty { x.s("categoryName") }, text = x.s("text"), subject = x.s("subjectName"))
    }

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
