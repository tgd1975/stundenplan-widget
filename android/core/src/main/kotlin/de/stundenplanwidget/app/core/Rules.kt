package de.stundenplanwidget.app.core

import java.time.LocalDate
import java.time.LocalDateTime
import java.time.temporal.ChronoUnit

/** Regeln für Stundenplan und Listen (wie linux/untis.py, siehe docs/DESIGN.md). */
object Rules {
    private val DAY_NAMES = Texte.wochentage
    private val DAY_SHORT = Texte.wochentageKurz

    /**
     * Sammelwidget als Liste: der Stundenplan vollständig, jeder andere Bereich höchstens LIST_LIMIT Einträge, dann
     * „+ N weitere“ (list_cut und more_text in linux/untis.py). Gibt (gezeigt, weitere) zurück.
     */
    const val LIST_LIMIT = 3

    fun listCut(section: String, count: Int): Pair<Int, Int> {
        val n = maxOf(0, count)
        if (section == "timetable") return n to 0
        val shown = minOf(n, LIST_LIMIT)
        return shown to n - shown
    }

    fun moreText(more: Int) = Texte.weitereN(more)

    /** Zeile des Verbindungstests je Kind (wie child_summary in linux/untis.py). */
    fun childSummary(cd: ChildData): String {
        val entries = cd.classreg.count { it.kind == "entry" }
        return Texte.testKindZeile(cd.child.name, cd.child.className.ifEmpty { Texte.testKlasseUnbekannt },
            listOf(Texte.zaehlStunden(cd.lessons.size), Texte.zaehlHausuebungen(cd.homework.size),
                Texte.zaehlTests(cd.exams.size), Texte.zaehlKlassenbucheintraege(entries),
                Texte.zaehlAbwesenheiten(cd.classreg.size - entries)).joinToString(", "))
    }

    fun messagesSummary(n: Int) = Texte.zaehlMitteilungen(n)

    /**
     * Ergebnis des Verbindungstests, Aufbau wie connection_report in linux/untis.py: Kopfzeile, je Kind ein Block mit Leerzeile davor
     * (bei gesperrten Bereichen eine Zeile mit 3 Leerzeichen Einzug, Bereiche in der Reihenfolge der Reiter, Unbekanntes danach),
     * die Mitteilungen, ein Fehler des Zugangs. Bildschirmtext: Servertexte dürfen hier stehen (SI-7 gilt für Dateien und Protokolle).
     */
    fun connectionReport(data: AccountData): String {
        val sb = StringBuilder(Texte.testVerbindungOk)
        for (cd in data.children) {
            sb.append("\n\n").append(Texte.testHaken(childSummary(cd)))
            val keys = Section.values().map { it.key }
            val errors = Section.values().filter { it.key in cd.errors }.map { Texte.setupBereichsfehlerEintrag(it.title, cd.errors[it.key].orEmpty()) } +
                cd.errors.filterKeys { it !in keys }.map { Texte.setupBereichsfehlerEintrag(it.key, it.value) }
            if (errors.isNotEmpty()) sb.append("\n   ").append(Texte.testNichtVerfuegbar(errors.joinToString("; ")))
        }
        sb.append("\n\n").append(if (data.messagesError.isNotEmpty()) Texte.testMitteilungenNichtVerfuegbar(data.messagesError)
        else Texte.testHaken(messagesSummary(data.messages.size)))
        sb.append("\n\n").append(if (data.serverVersion.isNotEmpty()) Texte.testWebuntisVersion(data.serverVersion)
        else Texte.testWebuntisVersionUnbekannt)
        if (data.error.isNotEmpty()) sb.append("\n\n").append(Texte.fehlerZeile(data.error))
        return sb.toString()
    }

    /**
     * Klassenbucheinträge holt zuerst der Web-Abruf (api/classreg/classregevents); getClassregEvents (JSON-RPC) ist nur
     * der Rückfall. Meldet auch der -32601 („method not found“), ist das kein Fehler: die
     * Schule gibt die Einträge für Apps nur nicht frei – ob es welche gibt, lässt sich so nicht sagen.
     */
    const val CLASSREG_NOT_OFFERED = Texte.fehlerKlassenbuchNichtFreigegeben

    // Zeiträume (Tage relativ zu heute)
    const val TIMETABLE_DAYS = 13L
    const val HOMEWORK_FROM = -7L
    const val HOMEWORK_TO = 28L
    const val EXAMS_TO = 42L
    const val CLASSREG_FROM = -60L

    fun minutes(hmm: Int) = hmm / 100 * 60 + hmm % 100
    fun hhmm(hmm: Int) = pad2(hmm / 100) + ":" + pad2(hmm % 100)
    fun pad2(i: Int) = if (i in 0..9) "0$i" else i.toString()
    fun toUntis(d: LocalDate) = d.year * 10000 + d.monthValue * 100 + d.dayOfMonth
    fun fromUntis(i: Int): LocalDate = LocalDate.of(i / 10000, i / 100 % 100, i % 100)

    /** WebUntis zählt die Wochentage 1 = Sonntag … 7 = Samstag. */
    fun untisWeekday(d: LocalDate) = d.dayOfWeek.value % 7 + 1

    /** "So, 06.12." */
    fun shortDate(d: LocalDate) = Texte.kopfWochentagDatum(DAY_SHORT[d.dayOfWeek.value - 1], "${pad2(d.dayOfMonth)}.${pad2(d.monthValue)}.")

    /** 'heute', 'morgen', 'gestern' oder 'Mo 07.12.'. */
    fun dayLabel(d: Int, today: LocalDate): String {
        if (d == 0) return ""
        val day = fromUntis(d)
        return when (ChronoUnit.DAYS.between(today, day)) {
            0L -> Texte.relativHeute
            1L -> Texte.relativMorgen
            -1L -> Texte.relativGestern
            else -> Texte.relativWochentagDatum(DAY_SHORT[day.dayOfWeek.value - 1], "${pad2(day.dayOfMonth)}.${pad2(day.monthValue)}.")
        }
    }

    /** Auf n Zeichen kürzen (mit …), Zeilenumbrüche werden zu Leerzeichen. */
    fun cut(s: String?, n: Int): String {
        val t = (s ?: "").replace("\n", " ")
        return if (t.length <= n) t else t.substring(0, maxOf(1, n - 1)).trimEnd() + "…"
    }

    // ------------------------------------------------------------------ Stundenplan

    /** Stundennummern über das Zeitraster der Schule zuordnen. */
    fun applyTimegrid(lessons: List<Lesson>, grid: List<TimeUnit>): List<Lesson> {
        if (grid.isEmpty()) return lessons
        return lessons.map { l ->
            val day = untisWeekday(fromUntis(l.date))
            val units = grid.filter { it.day == day }
            val f = units.firstOrNull { it.start <= l.start && l.start < it.end }?.name ?: ""
            val t = units.lastOrNull { it.start < l.end && l.end <= it.end }?.name ?: ""
            l.copy(periodFrom = f.ifEmpty { t }, periodTo = t.ifEmpty { f })
        }
    }

    /** Doppelstunden zusammenfassen – auch über eine kurze Pause (≤ 25 min). */
    fun merge(lessons: List<Lesson>): List<Lesson> {
        val out = ArrayList<Lesson>()
        val seen = HashSet<List<Any>>()
        for (l in lessons.sortedWith(compareBy<Lesson>({ it.date }, { it.start }, { it.subject }))) {
            if (!seen.add(listOf(l.date, l.start, l.end, l.mergeKey()))) continue
            val idx = out.indexOfFirst { r ->
                val gap = minutes(l.start) - minutes(r.end)
                r.date == l.date && gap in 0..25 && r.mergeKey() == l.mergeKey()
            }
            if (idx >= 0) {
                val r = out[idx]
                out[idx] = r.copy(end = l.end, periodTo = l.periodTo.ifEmpty { r.periodTo })
            } else {
                out += l
            }
        }
        return out
    }

    /** Heute, solange die letzte nicht entfallene Stunde läuft – sonst der nächste Schultag. */
    fun pickDay(lessons: List<Lesson>, now: LocalDateTime): DayView? {
        val today = toUntis(now.toLocalDate())
        val nowMin = now.hour * 60 + now.minute
        val byDate = lessons.filter { it.date >= today }.groupBy { it.date }.toSortedMap()
        for ((date, day) in byDate) {
            if (date == today) {
                val end = day.filter { !it.cancelled }.maxOfOrNull { minutes(it.end) } ?: day.maxOf { minutes(it.end) }
                if (nowMin >= end) continue
            }
            val d = fromUntis(date)
            val diff = ChronoUnit.DAYS.between(now.toLocalDate(), d)
            val title = when (diff) {
                0L -> Texte.tagtitelHeute
                1L -> Texte.tagtitelMorgen
                else -> DAY_NAMES[d.dayOfWeek.value - 1]
            }
            val text = if (diff > 6) "${pad2(d.dayOfMonth)}.${pad2(d.monthValue)}.${d.year}" else shortDate(d)
            return DayView(d, diff == 0L, title, text, merge(day))
        }
        return null
    }

    fun lessonTag(l: Lesson) = when {
        l.cancelled -> Texte.tagEntfall
        l.exam -> Texte.tagPruefung
        l.teacherChanged -> Texte.tagVertretung
        l.roomChanged -> Texte.tagRaumaenderung
        l.irregular -> Texte.tagAenderung
        else -> ""
    }

    /** Nächster Zeitpunkt, an dem sich die Anzeige ändert (Stundenbeginn/-ende, Tageswechsel). */
    fun nextChange(lessons: List<Lesson>, now: LocalDateTime): LocalDateTime {
        val today = now.toLocalDate()
        val t = toUntis(today)
        var next = today.plusDays(1).atStartOfDay()
        for (l in lessons) {
            if (l.date != t) continue
            for (hmm in intArrayOf(l.start, l.end)) {
                val h = hmm / 100; val m = hmm % 100
                if (h !in 0..23 || m !in 0..59) continue
                val at = today.atTime(h, m)
                if (at.isAfter(now) && at.isBefore(next)) next = at
            }
        }
        return next
    }

    /** Klasse des Kindes = häufigste Klassenangabe im Stundenplan. */
    fun mostCommonClass(lessons: List<Lesson>): Pair<Int, String> {
        val counts = LinkedHashMap<Pair<Int, String>, Int>()
        for (l in lessons) if (l.classId != 0) counts.merge(l.classId to l.className, 1, Int::plus)
        return counts.maxByOrNull { it.value }?.key ?: (0 to "")
    }

    // ------------------------------------------------------------------ Listen für die Widgets

    /** Offene Hausübungen ab heute (nach Fälligkeit), danach erledigte der nächsten Tage. */
    fun homeworkView(hw: List<Homework>, today: LocalDate): List<Homework> {
        val t = toUntis(today)
        val order = compareBy<Homework>({ it.dueDate }, { it.subject })
        return hw.filter { !it.completed && it.dueDate >= t }.sortedWith(order) +
            hw.filter { it.completed && it.dueDate >= t }.sortedWith(order)
    }

    fun examsView(exams: List<Exam>, today: LocalDate): List<Exam> {
        val t = toUntis(today)
        return exams.filter { it.date >= t }.sortedWith(compareBy({ it.date }, { it.start }))
    }

    /** Klassenbucheinträge (entries = true) oder Abwesenheiten/Verspätungen der letzten [days] Tage, neueste zuerst. */
    fun classregView(items: List<ClassregItem>, today: LocalDate, days: Long = 30, entries: Boolean = true): List<ClassregItem> {
        val t = toUntis(today.minusDays(days))
        return items.filter { it.date >= t && (it.kind == "entry") == entries }.sortedWith(compareBy({ -it.date }, { -it.start }))
    }

    /** Nachrichten des Tages zuerst, dann Mitteilungen neueste zuerst: ungelesene immer, gelesene der letzten [days] Tage. */
    fun messagesView(messages: List<Message>, today: LocalDate, days: Long = 30): List<Message> =
        messagesViewOf(messages, today, days) { it }

    /** Wie [messagesView] für Einträge, die eine Nachricht tragen (zum Beispiel mit ihrem Zugang, RFB-22). */
    fun <T> messagesViewOf(items: List<T>, today: LocalDate, days: Long = 30, message: (T) -> Message): List<T> {
        val t = toUntis(today.minusDays(days))
        return items.filter { val m = message(it); m.kind == "news" || m.unread || m.date >= t }
            .distinctBy { val m = message(it); m.kind to m.id }
            .sortedWith(compareBy({ if (message(it).kind == "news") 0 else 1 }, { -message(it).date }, { -message(it).time }))
    }

    /**
     * Das Wichtigste aller angegebenen Kinder in einer Liste:
     * Nachrichten des Tages und ungelesene Mitteilungen, Stundenplanänderungen heute (noch nicht
     * vorbei) bis +3 Tage, Tests bis +14 Tage, offene Hausübungen bis +3 Tage, Klassenbucheinträge und
     * Abwesenheiten der letzten 7 Tage. Sortierung: Heutiges/Kommendes nach (Datum, Priorität, Uhrzeit), Vergangenes danach.
     */
    fun overview(
        data: List<ChildData>, messages: List<Message>, now: LocalDateTime, limit: Int = 12,
        sourceOfChild: (ChildData) -> String = { "" }, sourceOfMessage: (Message) -> String = { "" },
    ): List<OverviewItem> {
        val today = now.toLocalDate()
        val t = toUntis(today)
        val nowMin = now.hour * 60 + now.minute
        val multi = data.size > 1
        val out = ArrayList<OverviewItem>()
        for (m in messages) {
            if (m.kind == "news" && (m.date == 0 || m.date == t))
                out += OverviewItem(t, 0, 0, "news", m.subject, cut(m.preview, 120), source = sourceOfMessage(m))
            else if (m.kind == "message" && m.unread)
                out += OverviewItem(t, 0, 1, "message", m.subject, if (m.sender.isNotEmpty()) Texte.uebersichtVonAbsender(m.sender) else "",
                    source = sourceOfMessage(m))
        }
        for (cd in data) {
            val who = if (multi) firstName(cd.child.name) else ""
            val source = sourceOfChild(cd)
            val horizon = toUntis(today.plusDays(3))
            for (l in merge(cd.lessons)) {
                if (l.date < t || l.date > horizon || !(l.cancelled || l.changed)) continue
                if (l.date == t && minutes(l.end) <= nowMin) continue
                val per = if (l.periodFrom.isNotEmpty()) {
                    if (l.periodFrom == l.periodTo || l.periodTo.isEmpty()) Texte.uebersichtStundeEine(l.periodFrom)
                    else Texte.uebersichtStundeBereich(l.periodFrom, l.periodTo)
                } else hhmm(l.start)
                var detail = lessonTag(l)
                if (l.teacherChanged && l.teacherOrg.isNotEmpty())
                    detail += " " + Texte.uebersichtVertretungStatt(l.teacherLong.ifEmpty { l.teacher }, l.teacherOrg)
                else if (l.roomChanged && l.room.isNotEmpty())
                    detail += " " + (if (l.roomOrg.isNotEmpty() && l.roomOrg != l.room) Texte.uebersichtRaumStatt(l.room, l.roomOrg)
                        else Texte.uebersichtRaum(l.room))
                out += OverviewItem(l.date, l.start, if (l.cancelled) 2 else 3, if (l.cancelled) "cancel" else "change",
                    "${dayLabel(l.date, today)} $per ${l.subjectLong.ifEmpty { l.subject }}", detail, who, source)
            }
            val examHorizon = toUntis(today.plusDays(14))
            for (e in examsView(cd.exams, today)) {
                if (e.date > examHorizon) break
                out += OverviewItem(e.date, e.start, 2, "exam", "${e.kind.ifEmpty { Texte.uebersichtTestVorgabe }} ${e.subject}".trim(),
                    dayLabel(e.date, today) + (if (e.start != 0) ", ${hhmm(e.start)}" else "") +
                        (if (e.text.isNotEmpty()) " · ${e.text}" else ""), who, source)
            }
            val hwHorizon = toUntis(today.plusDays(3))
            for (h in cd.homework) {
                if (h.completed || h.dueDate < t || h.dueDate > hwHorizon) continue
                out += OverviewItem(h.dueDate, 0, 3, "homework", Texte.uebersichtHausuebungTitel(h.subject).trim(),
                    Texte.uebersichtHausuebungDetail(dayLabel(h.dueDate, today), h.text), who, source)
            }
            val since = toUntis(today.minusDays(7))
            for (c in cd.classreg) {
                if (c.date < since) continue
                val title = when (c.kind) {
                    "absence" -> Texte.abwesenheitAbwesend; "late" -> Texte.uebersichtVerspaetet; else -> Texte.uebersichtKlassenbucheintrag
                }
                var detail = Texte.uebersichtEintragDetail(dayLabel(c.date, today), c.title) +
                    (if (c.subject.isNotEmpty()) " " + Texte.uebersichtFachKlammer(c.subject) else "")
                if (c.kind != "entry" && c.status.isNotEmpty()) detail += " " + Texte.uebersichtStatus(c.status)
                out += OverviewItem(c.date, c.start, 4, if (c.kind == "entry") "entry" else "absence", title, detail, who, source)
            }
        }
        // Zukünftiges/Heutiges nach Datum aufsteigend, Vergangenes (Klassenbuch) danach, neueste zuerst
        val sorted = out.sortedWith(compareBy<OverviewItem>(
            { if (it.date >= t) 0 else 1 }, { if (it.date >= t) it.date else -it.date }, { it.prio }, { it.time },
        ))
        return sorted.take(limit)
    }

    /** Erstes Wort eines Namens ("Mia Muster" → "Mia"). */
    fun firstName(name: String): String = name.trim().split(Regex("\\s+")).firstOrNull().orEmpty()
}
