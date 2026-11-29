package de.stundenplanwidget.app

import org.json.JSONObject
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.temporal.ChronoUnit

data class Lesson(
    val date: Int,          // yyyymmdd
    val start: Int,         // hmm
    val end: Int,
    val subject: String = "",
    val subjectLong: String = "",
    val teacher: String = "",
    val teacherLong: String = "",
    val teacherOrg: String = "",
    val teacherChanged: Boolean = false,
    val room: String = "",
    val roomLong: String = "",
    val roomOrg: String = "",
    val roomChanged: Boolean = false,
    val code: String = "",   // "", "cancelled", "irregular"
    val lsType: String = "", // "ls", "ex" (Prüfung), ...
    val info: String = "",
    val periodFrom: String = "",
    val periodTo: String = "",
) {
    val cancelled get() = code == "cancelled"
    val irregular get() = code == "irregular"
    val exam get() = lsType == "ex"
    val changed get() = irregular || teacherChanged || roomChanged

    fun mergeKey() = listOf(subject, teacher, teacherOrg, room, roomOrg, code, lsType, info, teacherChanged, roomChanged)
        .joinToString("|")

    fun toJson(): JSONObject = JSONObject()
        .put("date", date).put("start", start).put("end", end)
        .put("su", subject).put("suL", subjectLong)
        .put("te", teacher).put("teL", teacherLong).put("teO", teacherOrg).put("teC", teacherChanged)
        .put("ro", room).put("roL", roomLong).put("roO", roomOrg).put("roC", roomChanged)
        .put("code", code).put("type", lsType).put("info", info).put("pF", periodFrom).put("pT", periodTo)

    companion object {
        fun fromJson(o: JSONObject) = Lesson(
            date = o.optInt("date"), start = o.optInt("start"), end = o.optInt("end"),
            subject = o.optString("su"), subjectLong = o.optString("suL"),
            teacher = o.optString("te"), teacherLong = o.optString("teL"), teacherOrg = o.optString("teO"),
            teacherChanged = o.optBoolean("teC"),
            room = o.optString("ro"), roomLong = o.optString("roL"), roomOrg = o.optString("roO"),
            roomChanged = o.optBoolean("roC"),
            code = o.optString("code"), lsType = o.optString("type"), info = o.optString("info"),
            periodFrom = o.optString("pF"), periodTo = o.optString("pT"),
        )
    }
}

data class TimeUnit(val day: Int, val name: String, val start: Int, val end: Int)

data class SchoolInfo(
    val displayName: String,
    val loginName: String,
    val server: String,
    val serverUrl: String,
    val address: String,
)

data class DayView(
    val date: LocalDate,
    val isToday: Boolean,
    val title: String,
    val dateText: String,
    val lessons: List<Lesson>,
)

object Timetable {
    private val dayNames = arrayOf("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
    private val dayShort = arrayOf("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")

    fun minutes(hmm: Int) = hmm / 100 * 60 + hmm % 100
    fun hhmm(hmm: Int) = "%02d:%02d".format(hmm / 100, hmm % 100)
    fun toUntisDate(d: LocalDate) = d.year * 10000 + d.monthValue * 100 + d.dayOfMonth
    fun fromUntisDate(i: Int): LocalDate = LocalDate.of(i / 10000, i / 100 % 100, i % 100)

    /** WebUntis zählt die Wochentage 1 = Sonntag … 7 = Samstag. */
    fun untisWeekday(d: LocalDate) = d.dayOfWeek.value % 7 + 1

    /** Ordnet Stundennummern über das Zeitraster der Schule zu. */
    fun applyTimegrid(lessons: List<Lesson>, grid: List<TimeUnit>): List<Lesson> {
        if (grid.isEmpty()) return lessons
        return lessons.map { l ->
            val day = untisWeekday(fromUntisDate(l.date))
            val units = grid.filter { it.day == day }
            var from = units.firstOrNull { it.start <= l.start && l.start < it.end }?.name ?: ""
            var to = units.lastOrNull { it.start < l.end && l.end <= it.end }?.name ?: ""
            if (to.isEmpty()) to = from
            if (from.isEmpty()) from = to
            l.copy(periodFrom = from, periodTo = to)
        }
    }

    /**
     * Fasst aufeinanderfolgende gleiche Stunden (Doppelstunden) zusammen – auch über eine
     * kurze Pause (≤ 25 min), nicht aber über eine Freistunde oder die Mittagspause.
     */
    fun merge(lessons: List<Lesson>): List<Lesson> {
        val sorted = lessons.sortedWith(compareBy<Lesson>({ it.date }, { it.start }, { it.subject }))
        val result = ArrayList<Lesson>()
        val seen = HashSet<String>()
        for (l in sorted) {
            if (!seen.add("${l.date}/${l.start}/${l.end}/${l.mergeKey()}")) continue
            val idx = result.indexOfFirst { r ->
                val gap = minutes(l.start) - minutes(r.end)
                r.date == l.date && gap in 0..25 && r.mergeKey() == l.mergeKey()
            }
            if (idx >= 0) {
                val r = result[idx]
                result[idx] = r.copy(end = l.end, periodTo = l.periodTo.ifEmpty { r.periodTo })
            } else {
                result.add(l)
            }
        }
        return result
    }

    /**
     * Heute, solange die letzte nicht entfallene Stunde noch läuft (entfallen alle: die letzte
     * überhaupt), danach der nächste Tag mit Unterricht. null = keine Stunden im Zeitraum.
     */
    fun pickDay(all: List<Lesson>, now: LocalDateTime): DayView? {
        val today = toUntisDate(now.toLocalDate())
        val nowMin = now.hour * 60 + now.minute
        val byDate = all.filter { it.date >= today }.groupBy { it.date }.toSortedMap()
        for ((date, list) in byDate) {
            if (date == today) {
                val lastActive = list.filter { !it.cancelled }.maxOfOrNull { minutes(it.end) }
                val end = lastActive ?: list.maxOf { minutes(it.end) }
                if (nowMin >= end) continue
            }
            val d = fromUntisDate(date)
            val diff = ChronoUnit.DAYS.between(now.toLocalDate(), d)
            val title = when (diff) {
                0L -> "Heute"
                1L -> "Morgen"
                else -> dayNames[d.dayOfWeek.value - 1]
            }
            val dateText = if (diff > 6) "%02d.%02d.%d".format(d.dayOfMonth, d.monthValue, d.year)
            else "%s, %02d.%02d.".format(dayShort[d.dayOfWeek.value - 1], d.dayOfMonth, d.monthValue)
            return DayView(d, diff == 0L, title, dateText, merge(list))
        }
        return null
    }

    /** Nächster Zeitpunkt, an dem sich die Anzeige ändert (Stundenbeginn/-ende, Tageswechsel). */
    fun nextChange(all: List<Lesson>, now: LocalDateTime): LocalDateTime {
        val today = now.toLocalDate()
        val t = toUntisDate(today)
        var next = today.plusDays(1).atStartOfDay()
        for (l in all) {
            if (l.date != t) continue
            for (hmm in intArrayOf(l.start, l.end)) {
                val at = today.atTime(hmm / 100, hmm % 100)
                if (at.isAfter(now) && at.isBefore(next)) next = at
            }
        }
        return next
    }
}
