package de.stundenplanwidget.app.core

import java.time.LocalDate
import java.time.LocalDateTime
import java.time.temporal.ChronoUnit

/** Regeln für Stundenplan und Listen (wie linux/untis.py, siehe docs/DESIGN.md). */
object Rules {
    val DAY_NAMES = arrayOf("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
    val DAY_SHORT = arrayOf("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")

    /**
     * Bereiche (Reiter des Sammel-Widgets, Schlüssel in ChildData.errors). Begriffe wie in WebUntis:
     * Klassenbucheinträge und Abwesenheiten sind getrennt; "messages" gilt für den Zugang, nicht ein Kind.
     */
    val SECTIONS = listOf("timetable", "homework", "exams", "classreg", "absences", "messages")
    val SECTION_TITLES = mapOf(
        "timetable" to "Stundenplan", "homework" to "Hausübungen", "exams" to "Tests",
        "classreg" to "Klassenbucheinträge", "absences" to "Abwesenheiten", "messages" to "Mitteilungen",
    )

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

    fun moreText(more: Int) = "+ $more weitere"

    /** Zahl mit Wort in Einzahl (genau 1) oder Mehrzahl: „1 Test“, „0 Tests“, „2 Tests“. */
    fun countText(n: Int, one: String, many: String) = "$n ${if (n == 1) one else many}"

    /** Zeile des Verbindungstests je Kind (wie child_summary in linux/untis.py). */
    fun childSummary(cd: ChildData): String {
        val entries = cd.classreg.count { it.kind == "entry" }
        return "${cd.child.name} (${cd.child.className.ifEmpty { "Klasse ?" }}): " +
            "${countText(cd.lessons.size, "Stunde", "Stunden")}, ${countText(cd.homework.size, "Hausübung", "Hausübungen")}, " +
            "${countText(cd.exams.size, "Test", "Tests")}, ${countText(entries, "Klassenbucheintrag", "Klassenbucheinträge")}, " +
            countText(cd.classreg.size - entries, "Abwesenheit", "Abwesenheiten")
    }

    fun messagesSummary(n: Int) = countText(n, "Mitteilung/Nachricht", "Mitteilungen/Nachrichten")

    /**
     * Ergebnis des Verbindungstests, Aufbau wie connection_report in linux/untis.py: Kopfzeile, je Kind ein Block mit Leerzeile davor
     * (bei gesperrten Bereichen eine Zeile mit 3 Leerzeichen Einzug, Bereiche in der Reihenfolge der Reiter, Unbekanntes danach),
     * die Mitteilungen, ein Fehler des Zugangs. Bildschirmtext: Servertexte dürfen hier stehen (SI-7 gilt für Dateien und Protokolle).
     */
    fun connectionReport(data: AccountData): String {
        val sb = StringBuilder("Verbindung OK.")
        for (cd in data.children) {
            sb.append("\n\n✓ ").append(childSummary(cd))
            val errors = SECTIONS.filter { it in cd.errors }.map { "${SECTION_TITLES[it]}: ${cd.errors[it]}" } +
                cd.errors.filterKeys { it !in SECTIONS }.map { "${it.key}: ${it.value}" }
            if (errors.isNotEmpty()) sb.append("\n   nicht verfügbar – ").append(errors.joinToString("; "))
        }
        sb.append("\n\n").append(if (data.messagesError.isNotEmpty()) "Mitteilungen nicht verfügbar – ${data.messagesError}"
        else "✓ ${messagesSummary(data.messages.size)}")
        if (data.error.isNotEmpty()) sb.append("\n\n⚠ ").append(data.error)
        return sb.toString()
    }

    /**
     * getClassregEvents gibt es nicht auf jedem Server (-32601 „method not found“): dann ist das kein Fehler, die
     * Schule gibt die Einträge für Apps nur nicht frei – ob es welche gibt, lässt sich so nicht sagen.
     */
    const val CLASSREG_NOT_OFFERED = "Klassenbucheinträge gibt die Schule für Apps nicht frei."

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
    fun shortDate(d: LocalDate) = "${DAY_SHORT[d.dayOfWeek.value - 1]}, ${pad2(d.dayOfMonth)}.${pad2(d.monthValue)}."

    /** 'heute', 'morgen', 'gestern' oder 'Mo 07.12.'. */
    fun dayLabel(d: Int, today: LocalDate): String {
        if (d == 0) return ""
        val day = fromUntis(d)
        return when (ChronoUnit.DAYS.between(today, day)) {
            0L -> "heute"
            1L -> "morgen"
            -1L -> "gestern"
            else -> "${DAY_SHORT[day.dayOfWeek.value - 1]} ${pad2(day.dayOfMonth)}.${pad2(day.monthValue)}."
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
                0L -> "Heute"
                1L -> "Morgen"
                else -> DAY_NAMES[d.dayOfWeek.value - 1]
            }
            val text = if (diff > 6) "${pad2(d.dayOfMonth)}.${pad2(d.monthValue)}.${d.year}" else shortDate(d)
            return DayView(d, diff == 0L, title, text, merge(day))
        }
        return null
    }

    fun lessonTag(l: Lesson) = when {
        l.cancelled -> "Entfall"
        l.exam -> "Prüfung"
        l.teacherChanged -> "Vertretung"
        l.roomChanged -> "Raumänderung"
        l.irregular -> "Änderung"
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
    fun messagesView(messages: List<Message>, today: LocalDate, days: Long = 30): List<Message> {
        val t = toUntis(today.minusDays(days))
        return messages.filter { it.kind == "news" || it.unread || it.date >= t }
            .distinctBy { it.kind to it.id }
            .sortedWith(compareBy({ if (it.kind == "news") 0 else 1 }, { -it.date }, { -it.time }))
    }

    /**
     * Das Wichtigste aller angegebenen Kinder in einer Liste:
     * Nachrichten des Tages und ungelesene Mitteilungen, Stundenplanänderungen heute (noch nicht
     * vorbei) bis +3 Tage, Tests bis +14 Tage, offene Hausübungen bis +3 Tage, Klassenbucheinträge und
     * Abwesenheiten der letzten 7 Tage. Sortierung: Heutiges/Kommendes nach (Datum, Priorität, Uhrzeit), Vergangenes danach.
     */
    fun overview(data: List<ChildData>, messages: List<Message>, now: LocalDateTime, limit: Int = 12): List<OverviewItem> {
        val today = now.toLocalDate()
        val t = toUntis(today)
        val nowMin = now.hour * 60 + now.minute
        val multi = data.size > 1
        val out = ArrayList<OverviewItem>()
        for (m in messages) {
            if (m.kind == "news" && (m.date == 0 || m.date == t))
                out += OverviewItem(t, 0, 0, "news", m.subject, cut(m.preview, 120))
            else if (m.kind == "message" && m.unread)
                out += OverviewItem(t, 0, 1, "message", m.subject, if (m.sender.isNotEmpty()) "von ${m.sender}" else "")
        }
        for (cd in data) {
            val who = if (multi) firstName(cd.child.name) else ""
            val horizon = toUntis(today.plusDays(3))
            for (l in merge(cd.lessons)) {
                if (l.date < t || l.date > horizon || !(l.cancelled || l.changed)) continue
                if (l.date == t && minutes(l.end) <= nowMin) continue
                val per = if (l.periodFrom.isNotEmpty()) {
                    if (l.periodFrom == l.periodTo || l.periodTo.isEmpty()) "${l.periodFrom}. Std"
                    else "${l.periodFrom}.–${l.periodTo}. Std"
                } else hhmm(l.start)
                var detail = lessonTag(l)
                if (l.teacherChanged && l.teacherOrg.isNotEmpty())
                    detail += " (${l.teacherLong.ifEmpty { l.teacher }} statt ${l.teacherOrg})"
                else if (l.roomChanged && l.room.isNotEmpty())
                    detail += " (Raum ${l.room}" + (if (l.roomOrg.isNotEmpty() && l.roomOrg != l.room) " statt ${l.roomOrg})" else ")")
                out += OverviewItem(l.date, l.start, if (l.cancelled) 2 else 3, if (l.cancelled) "cancel" else "change",
                    "${dayLabel(l.date, today)} $per ${l.subjectLong.ifEmpty { l.subject }}", detail, who)
            }
            val examHorizon = toUntis(today.plusDays(14))
            for (e in examsView(cd.exams, today)) {
                if (e.date > examHorizon) break
                out += OverviewItem(e.date, e.start, 2, "exam", "${e.kind.ifEmpty { "Test" }} ${e.subject}".trim(),
                    dayLabel(e.date, today) + (if (e.start != 0) ", ${hhmm(e.start)}" else "") +
                        (if (e.text.isNotEmpty()) " · ${e.text}" else ""), who)
            }
            val hwHorizon = toUntis(today.plusDays(3))
            for (h in cd.homework) {
                if (h.completed || h.dueDate < t || h.dueDate > hwHorizon) continue
                out += OverviewItem(h.dueDate, 0, 3, "homework", "HÜ ${h.subject}".trim(),
                    "bis ${dayLabel(h.dueDate, today)}: ${h.text}", who)
            }
            val since = toUntis(today.minusDays(7))
            for (c in cd.classreg) {
                if (c.date < since) continue
                val title = when (c.kind) { "absence" -> "Abwesend"; "late" -> "Verspätet"; else -> "Klassenbucheintrag" }
                var detail = "${dayLabel(c.date, today)}: ${c.title}" + (if (c.subject.isNotEmpty()) " (${c.subject})" else "")
                if (c.kind != "entry" && c.status.isNotEmpty()) detail += " – ${c.status}"
                out += OverviewItem(c.date, c.start, 4, if (c.kind == "entry") "entry" else "absence", title, detail, who)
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
