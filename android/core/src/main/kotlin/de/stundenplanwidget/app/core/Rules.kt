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
     * (bei gesperrten Bereichen eine Zeile mit 3 Leerzeichen Einzug, Bereiche in der Reihenfolge der Sammel-Liste, Unbekanntes danach),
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

    /** Fach: kurz („M“) oder lang („Mathematik“), jeweils mit dem anderen als Ersatz. */
    fun lessonSubject(l: Lesson, shortNames: Boolean) =
        if (shortNames) l.subject.ifEmpty { l.subjectLong } else l.subjectLong.ifEmpty { l.subject }

    /**
     * Die eine Zeile einer Stunde in der kompakten Sicht (Einstellung „Kompakt – eine Zeile je Stunde“, compact_line in
     * linux/untis.py): Nummer, Uhrzeit „von–bis“, Fach, Raum, bei einer Änderung die Pill. Farben als Accent.
     */
    data class CompactLine(
        val period: String = "", val time: String = "", val subject: String = "", val subjectAccent: Accent = Accent.NONE,
        val strike: Boolean = false, val room: String = "", val roomAccent: Accent = Accent.NONE, val pill: String = "",
        val pillAccent: Accent = Accent.NONE, val bar: Accent = Accent.NONE, val current: Boolean = false, val faded: Boolean = false,
    )

    /** [grid]: hat der Tag Stundennummern – sonst entfällt die Spalte. Laufend und vergangen gibt es nur am heutigen Tag. */
    fun compactLine(l: Lesson, now: LocalDateTime, shortNames: Boolean = false, grid: Boolean = true): CompactLine {
        val nowMin = now.hour * 60 + now.minute
        val today = l.date == toUntis(now.toLocalDate())
        val current = today && minutes(l.start) <= nowMin && nowMin < minutes(l.end)
        val past = today && nowMin >= minutes(l.end)
        val tag = lessonTag(l)
        val period = when {
            !grid -> ""
            l.periodTo.isEmpty() || l.periodTo == l.periodFrom -> l.periodFrom
            else -> Texte.vonBis(l.periodFrom, l.periodTo)
        }
        return CompactLine(
            period = period, time = Texte.vonBis(hhmm(l.start), hhmm(l.end)), subject = lessonSubject(l, shortNames),
            subjectAccent = if (l.cancelled) Accent.RED else Accent.NONE, strike = l.cancelled,
            room = l.room.ifEmpty { l.roomLong }, roomAccent = if (l.roomChanged && !l.cancelled) Accent.ORANGE else Accent.NONE,
            pill = if (tag == Texte.tagRaumaenderung) Texte.stundeMarkeRaumKurz else tag,
            pillAccent = when { l.cancelled -> Accent.RED; l.exam -> Accent.PURPLE; tag.isNotEmpty() -> Accent.ORANGE; else -> Accent.NONE },
            bar = when { l.cancelled -> Accent.RED; l.exam -> Accent.PURPLE; l.changed -> Accent.ORANGE; current -> Accent.BLUE; else -> Accent.NONE },
            current = current, faded = past || l.cancelled,
        )
    }

    /**
     * Welche Stunde bei knappem Platz oben stehen soll (Index in [DayView.lessons]): am heutigen Tag die laufende, in einer
     * Pause die nächste, vor Beginn die erste; nach der letzten Stunde und an jedem anderen Tag die erste.
     */
    fun lessonFocus(lessons: List<Lesson>, now: LocalDateTime): Int {
        val today = toUntis(now.toLocalDate())
        val nowMin = now.hour * 60 + now.minute
        val i = lessons.indexOfFirst { it.date == today && nowMin < minutes(it.end) }
        return if (i < 0) 0 else i
    }

    /**
     * Erste gezeigte Stunde, wenn nur [capacity] Stunden passen: [lessonFocus] oben, aber nie weiter, als dass die letzte
     * Stunde noch unten steht (wie ein Scrollen bis zum Ende der Liste); passt alles, 0.
     */
    fun firstVisible(lessons: List<Lesson>, now: LocalDateTime, capacity: Int): Int {
        val n = lessons.size
        if (capacity <= 0 || n <= capacity) return 0
        return minOf(lessonFocus(lessons, now), n - capacity)
    }

    // ------------------------------------------------------------------ Kind einer Widget-Einstellung

    /** Zeigt die Einstellung die Auswahl des Kindes? Nicht bei genau einem Kind über alle Zugänge (Schlüssel „konto:schülerId“). */
    fun kidChoiceShown(kidKeys: List<String>) = kidKeys.size != 1

    /** Kind eines Widgets: bei genau einem Kind dieses, bei jedem Widget (auch mit „alle“ oder anderem Kind gespeichert; beim Anlegen
     *  und bei jeder Anzeige); sonst das gespeicherte ([stored]) oder „alle“. */
    fun kidForWidget(kidKeys: List<String>, stored: String? = null): String =
        if (kidKeys.size == 1) kidKeys[0] else stored ?: WidgetSpec.ALL

    fun lessonTag(l: Lesson) = when {
        l.cancelled -> Texte.tagEntfall
        l.exam -> Texte.tagPruefung
        l.teacherChanged -> Texte.tagVertretung
        l.roomChanged -> Texte.tagRaumaenderung
        l.irregular -> Texte.tagAenderung
        else -> ""
    }

    /**
     * Nächster Stundenbeginn oder nächstes Stundenende von heute, sonst Mitternacht: wann das Widget „Stundenplan“ (laufende
     * Stunde, vergangene Stunden) neu zu zeichnen ist. „Nächste Stunde“ braucht [nextChange].
     */
    fun nextBoundary(lessons: List<Lesson>, now: LocalDateTime): LocalDateTime {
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

    // ------------------------------------------------------------------ Stand und „Nächste Stunde“

    /**
     * Der Stand-Text aller Widgets (stand_text in linux/untis.py): („Stand 09:12“, ab_dem_Vortag). Heute nur die Uhrzeit, gestern
     * „Stand gestern 16:30“, früher „Stand 12.12. 16:30“ (Tage nach dem Kalendertag von [now], nicht nach 24 Stunden); ein
     * Abruf in der Zukunft zählt als heute; ohne Abruf („“, false).
     */
    fun standText(fetched: LocalDateTime?, now: LocalDateTime): Pair<String, Boolean> {
        if (fetched == null) return "" to false
        val time = pad2(fetched.hour) + ":" + pad2(fetched.minute)
        return when (ChronoUnit.DAYS.between(fetched.toLocalDate(), now.toLocalDate())) {
            in Long.MIN_VALUE..0L -> Texte.statusStand(time) to false
            1L -> Texte.statusStandGestern(time) to true
            else -> Texte.statusStand("${pad2(fetched.dayOfMonth)}.${pad2(fetched.monthValue)}. $time") to true
        }
    }

    private fun lessonPeriod(l: Lesson) = when {
        l.periodFrom.isEmpty() -> ""
        l.periodTo.isEmpty() || l.periodTo == l.periodFrom -> l.periodFrom
        else -> Texte.vonBis(l.periodFrom, l.periodTo)
    }

    /** (Zeichen, Wort) einer Stunde: Entfall, sonst die Änderungen (Raum, Lehrkraft, sonst „Änderung“); ohne: („“, „“). */
    private fun lessonChange(l: Lesson): Pair<String, String> {
        if (l.cancelled) return Texte.symbolEntfall to Texte.tagEntfall
        val parts = ArrayList<String>()
        val room = l.room.ifEmpty { l.roomLong }
        if (l.roomChanged) parts += if (l.roomOrg.isNotEmpty() && l.roomOrg != room && room.isNotEmpty())
            Texte.naechsteRaumStatt(room, l.roomOrg) else Texte.tagRaumaenderung
        if (l.teacherChanged) parts += if (l.teacherOrg.isNotEmpty()) Texte.naechsteVertretungStatt(l.teacherOrg) else Texte.tagVertretung
        if (parts.isEmpty() && l.irregular) parts += Texte.tagAenderung
        return if (parts.isEmpty()) "" to "" else Texte.symbolAenderung to parts.joinToString(", ")
    }

    /**
     * Das Widget „Nächste Stunde“ (next_lesson in linux/untis.py): Jetzt, Pause, Dann und Danach aus den Stunden und der Uhrzeit,
     * ohne neuen Abruf. Nur Tage mit mindestens einer stattfindenden Stunde zählen als Schultag; der heutige endet mit der
     * letzten stattfindenden Stunde. Dann ist die nächste Stunde in der Zeit, auch wenn sie entfällt; Danach die folgende
     * desselben Tages – entfällt Dann, die nächste, die stattfindet. [fetched]: Zeitpunkt des letzten Abrufs.
     */
    fun nextLesson(lessons: List<Lesson>, now: LocalDateTime, shortNames: Boolean = false, fetched: LocalDateTime? = null): NextView {
        val today = toUntis(now.toLocalDate())
        val nowMin = now.hour * 60 + now.minute
        val byDate = merge(lessons.filter { it.date >= today }).groupBy { it.date }.toSortedMap()
        val days = byDate.filterValues { day -> day.any { !it.cancelled } }.keys.toList()
        val todayLessons = if (today in days) byDate.getValue(today) else emptyList()
        val active = todayLessons.filter { !it.cancelled }
        val over = active.isNotEmpty() && nowMin >= active.maxOf { minutes(it.end) }
        val ahead = ArrayList<Lesson>()   // was noch nicht begonnen hat, in der Zeit
        for (d in days) {
            if (d == today && over) continue
            ahead += byDate.getValue(d).filter { d > today || minutes(it.start) > nowMin }
        }
        val (stand, old) = standText(fetched, now)

        fun row(key: String, label: String, l: Lesson, whenText: String = ""): NextRow {
            val (sign, change) = lessonChange(l)
            val teacher = if (shortNames) l.teacher.ifEmpty { l.teacherLong } else l.teacherLong.ifEmpty { l.teacher }
            return NextRow(key, label, lessonSubject(l, shortNames), teacher, l.room.ifEmpty { l.roomLong },
                if (l.roomChanged && !l.cancelled) "change" else "", l.cancelled, sign, change, whenText, l.date, l.start, l.end)
        }

        // Wann eine kommende Stunde beginnt, wo das nicht aus dem Zusammenhang folgt: an einem anderen Tag und vor der Schule.
        fun whenAhead(l: Lesson, before: Boolean): String {
            val nr = lessonPeriod(l)
            if (l.date != today) return Texte.naechsteTagBeginn(dayLabel(l.date, now.toLocalDate()), hhmm(l.start))
            if (before) return if (nr.isNotEmpty()) Texte.naechsteStundeBeginn(nr, hhmm(l.start)) else hhmm(l.start)
            return ""
        }

        fun following(before: Boolean = false): List<NextRow> {
            if (ahead.isEmpty()) return emptyList()
            val first = ahead[0]
            val out = arrayListOf(row("next", Texte.naechsteDann, first, whenAhead(first, before)))
            val rest = ahead.drop(1).filter { it.date == first.date }
            val second = if (first.cancelled) rest.firstOrNull { !it.cancelled } else rest.firstOrNull()
            if (second != null) out += row("after", Texte.naechsteDanach, second, whenAhead(second, before))
            return out
        }

        if (todayLessons.isEmpty() || over) {
            if (todayLessons.isNotEmpty()) return NextView("after", Texte.naechsteSchluss, following(), stand, old)   // heute war Schule, nun ist sie aus
            if (ahead.isNotEmpty())
                return NextView("none", Texte.naechsteKeineStundenBis(dayLabel(ahead[0].date, now.toLocalDate())), following(), stand, old)
            return NextView("none", Texte.leerStundenplan, emptyList(), stand, old)
        }
        val current = active.firstOrNull { minutes(it.start) <= nowMin && nowMin < minutes(it.end) }
        if (current != null) {
            val nr = lessonPeriod(current)
            val until = hhmm(current.end)
            val whenText = if (nr.isNotEmpty()) Texte.naechsteStundeBis(nr, until) else Texte.naechsteBis(until)
            return NextView("now", "", listOf(row("now", Texte.naechsteJetzt, current, whenText)) + following(), stand, old)
        }
        if (nowMin < active.minOf { minutes(it.start) }) return NextView("before", "", following(true), stand, old)
        val resume = ahead.first { !it.cancelled }   // heute läuft noch eine, sonst wäre der Tag aus
        val pause = NextRow("pause", Texte.naechstePause, whenText = Texte.naechsteBis(hhmm(resume.start)), date = today, start = resume.start)
        return NextView("pause", "", listOf(pause) + following(), stand, old)
    }

    /**
     * Wann sich [nextLesson] das nächste Mal ändert, ohne neue Daten (next_change in linux/untis.py, für den Wecker): der erste
     * Beginn oder das Ende einer Stunde von heute, nach dem die Zeilen anders sind, sonst Mitternacht („heute“, „morgen“ und
     * „Stand gestern“ wechseln dann). Ein Wechsel gilt ab der vollen Minute.
     */
    fun nextChange(lessons: List<Lesson>, now: LocalDateTime): LocalDateTime {
        val today = now.toLocalDate()
        val midnight = today.plusDays(1).atStartOfDay()
        val base = nextLesson(lessons, now)
        val marks = lessons.filter { it.date == toUntis(today) }.flatMap { listOf(it.start, it.end) }.toSortedSet()
            .map { today.atTime(it / 100, it % 100) }
        val from = now.withSecond(0).withNano(0)
        for (at in marks) {
            if (at.isAfter(from) && at.isBefore(midnight)) {
                val v = nextLesson(lessons, at)
                if (v.state != base.state || v.head != base.head || v.rows != base.rows) return at
            }
        }
        return midnight
    }

    /** Klasse des Kindes = häufigste Klassenangabe im Stundenplan. */
    fun mostCommonClass(lessons: List<Lesson>): Pair<Int, String> {
        val counts = LinkedHashMap<Pair<Int, String>, Int>()
        for (l in lessons) if (l.classId != 0) counts.merge(l.classId to l.className, 1, Int::plus)
        return counts.maxByOrNull { it.value }?.key ?: (0 to "")
    }

    // ------------------------------------------------------------------ Listen für die Widgets

    /** So weit zurück zeigt die Einstellung „Überfällige Hausübungen zeigen“ (= der Abruf, HOMEWORK_FROM). */
    const val HOMEWORK_OVERDUE_DAYS = -HOMEWORK_FROM

    /**
     * Überfällig: nicht erledigt und der Termin liegt vor heute. WebUntis hat dafür kein eigenes Feld (nur `completed` und
     * `dueDate`, docs/entwicklung/schnittstellen.md); „überfällig“ ist abgeleitet.
     */
    fun homeworkOverdue(h: Homework, today: LocalDate) = !h.completed && h.dueDate < toUntis(today)

    /**
     * Offene Hausübungen ab heute (nach Fälligkeit), danach erledigte der nächsten Tage. [overdue] (Einstellung des
     * Widgets): zuerst die überfälligen der letzten [HOMEWORK_OVERDUE_DAYS] Tage.
     */
    fun homeworkView(hw: List<Homework>, today: LocalDate, overdue: Boolean = false): List<Homework> {
        val t = toUntis(today)
        val first = toUntis(today.minusDays(HOMEWORK_OVERDUE_DAYS))
        val order = compareBy<Homework>({ it.dueDate }, { it.subject })
        val late = if (overdue) hw.filter { homeworkOverdue(it, today) && it.dueDate >= first }.sortedWith(order) else emptyList()
        return late + hw.filter { !it.completed && it.dueDate >= t }.sortedWith(order) +
            hw.filter { it.completed && it.dueDate >= t }.sortedWith(order)
    }

    /** Orange: nicht erledigt und bis morgen fällig (auch überfällig). */
    fun homeworkDueSoon(h: Homework, today: LocalDate) = !h.completed && h.dueDate <= toUntis(today.plusDays(1))

    /** Farbe einer Hausübung in der Liste: überfällig rot, bis morgen fällig orange, sonst keine. */
    fun homeworkAccent(h: Homework, today: LocalDate): Accent = when {
        homeworkOverdue(h, today) -> Accent.RED
        homeworkDueSoon(h, today) -> Accent.ORANGE
        else -> Accent.NONE
    }

    fun examsView(exams: List<Exam>, today: LocalDate): List<Exam> {
        val t = toUntis(today)
        return exams.filter { it.date >= t }.sortedWith(compareBy({ it.date }, { it.start }))
    }

    /** Einstellungen je Widget „Entschuldigte ausblenden“ und „Gelesene ausblenden“: nach so vielen Tagen, 0 = nie. */
    val HIDE_CHOICES = listOf(3, 7, 14, 0)
    const val HIDE_EXCUSED_DAYS = 7     // Vorgabe bei Abwesenheiten, auch wenn die Einstellung fehlt
    const val HIDE_READ_DAYS = 14       // Vorgabe bei Mitteilungen, auch wenn die Einstellung fehlt

    /** Gespeicherter Wert einer Einstellung „… ausblenden“; fehlt er oder steht er nicht zur Wahl, gilt die Vorgabe. */
    fun hideDays(value: Int?, default: Int): Int = if (value != null && value in HIDE_CHOICES) value else default

    /**
     * Klassenbucheinträge (entries = true) oder Abwesenheiten/Verspätungen der letzten [days] Tage, neueste zuerst.
     * [hideExcused] (Einstellung des Widgets, 0 = nie): entschuldigte Abwesenheiten und Verspätungen, deren Datum vor
     * heute − hideExcused Tagen liegt, fallen weg. Offene, solche ohne Angabe und Klassenbucheinträge bleiben.
     */
    fun classregView(items: List<ClassregItem>, today: LocalDate, days: Long = 30, entries: Boolean = true,
                     hideExcused: Int = 0): List<ClassregItem> {
        val t = toUntis(today.minusDays(days))
        val old = if (hideExcused > 0 && !entries) toUntis(today.minusDays(hideExcused.toLong())) else 0
        return items.filter { it.date >= t && (it.kind == "entry") == entries && !(it.excused == true && it.date < old) }
            .sortedWith(compareBy({ -it.date }, { -it.start }))
    }

    /**
     * Nachrichten des Tages zuerst, dann Mitteilungen neueste zuerst: ungelesene immer, gelesene der letzten [days] Tage.
     * [hideRead] (Einstellung des Widgets, 0 = nie): gelesene Mitteilungen, deren Datum vor heute − hideRead Tagen liegt,
     * fallen weg (WebUntis nennt kein Lesedatum). Ungelesene und Nachrichten des Tages bleiben.
     */
    fun messagesView(messages: List<Message>, today: LocalDate, days: Long = 30, hideRead: Int = 0): List<Message> =
        messagesViewOf(messages, today, days, hideRead) { it }

    /** Wie [messagesView] für Einträge, die eine Nachricht tragen (zum Beispiel mit ihrem Zugang, RFB-22). */
    fun <T> messagesViewOf(items: List<T>, today: LocalDate, days: Long = 30, hideRead: Int = 0, message: (T) -> Message): List<T> {
        val t = toUntis(today.minusDays(days))
        val old = if (hideRead > 0) toUntis(today.minusDays(hideRead.toLong())) else 0
        return items.filter {
            val m = message(it)
            (m.kind == "news" || m.unread || m.date >= t) && !(m.kind == "message" && !m.unread && m.date < old)
        }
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
