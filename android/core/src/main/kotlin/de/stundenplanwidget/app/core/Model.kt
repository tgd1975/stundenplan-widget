package de.stundenplanwidget.app.core

import java.time.LocalDate

/*
 * Datenmodell – entspricht den Dataclasses in linux/untis.py (Referenzimplementierung).
 * Nur java.* und org.json, damit der Kern ohne Android auf der JVM testbar ist.
 * Datumsangaben als yyyymmdd (Int), Uhrzeiten als hmm (Int, z. B. 745).
 */

/**
 * Fehler von WebUntis oder der Verbindung. code: JSON-RPC-Fehlercode, HTTP-Status oder 0.
 * [message] wird in der App angezeigt, [fixed] steht in der Diagnose (SI-7): ein fester Text ohne Werte aus dem
 * Zugang (Server, Schule, Benutzer, Klasse) und ohne Text vom Server. Enthält message nichts Veränderliches,
 * ist fixed gleich message; sonst muss es angegeben werden (wie UntisError in linux/untis.py).
 */
class UntisException(val code: Int, message: String, fixed: String? = null, val connection: Boolean = false,
                     var account: Boolean = false, val unexpected: Boolean = false) : Exception(message) {
    val fixed: String = fixed ?: message
    // connection: keine Antwort, Zeitüberschreitung oder 5xx – die letzten Daten bleiben (RFE-1).
    // account: Fehler des ganzen Zugangs (Anmeldung), nicht eines Bereichs.
    // unexpected: die Antwort ließ sich nicht lesen (Aufbau anders als erwartet), kein Netz- oder Rechtefehler.

    /** Der Fehlertext im Bericht der Diagnose: "<Code>: <fester Text>". */
    fun report(): String = "$code: $fixed"
}

data class Lesson(
    val date: Int,
    val start: Int,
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
    val code: String = "",      // "", "cancelled", "irregular"
    val lsType: String = "",    // "ls", "ex" (Prüfung) …
    val info: String = "",
    val periodFrom: String = "",
    val periodTo: String = "",
    val classId: Int = 0,
    val className: String = "",
) {
    val cancelled: Boolean get() = code == "cancelled"
    val irregular: Boolean get() = code == "irregular"
    val exam: Boolean get() = lsType == "ex"
    val changed: Boolean get() = irregular || teacherChanged || roomChanged

    fun mergeKey(): List<Any> =
        listOf(subject, teacher, teacherOrg, room, roomOrg, code, lsType, info, teacherChanged, roomChanged)
}

/** Zeitraster: day 1 = Sonntag … 7 = Samstag (WebUntis-Zählung). */
data class TimeUnit(val day: Int, val name: String, val start: Int, val end: Int)

data class Homework(
    val id: Long,
    val subject: String,
    val dueDate: Int,
    val date: Int = 0,          // aufgegeben am
    val text: String = "",
    val remark: String = "",
    val completed: Boolean = false,
)

data class Exam(
    val id: Long,
    val date: Int,
    val start: Int = 0,
    val end: Int = 0,
    val subject: String = "",
    val kind: String = "",      // Art laut Schule, z. B. Schularbeit
    val name: String = "",
    val text: String = "",
    val rooms: String = "",
    val teachers: String = "",
)

data class ClassregItem(
    val kind: String,           // "absence", "late", "entry"
    val date: Int,
    val start: Int = 0,
    val end: Int = 0,
    val endDate: Int = 0,
    val title: String = "",     // Grund / Kategorie
    val text: String = "",
    val subject: String = "",
    val status: String = "",    // Text laut Texte: entschuldigt, offen (nur Abwesenheiten)
    val excused: Boolean? = null,
)

data class Message(
    val id: Long,
    val kind: String,           // "message" (Mitteilung) oder "news" (Nachricht des Tages)
    val date: Int = 0,
    val time: Int = 0,
    val subject: String = "",
    val sender: String = "",
    val preview: String = "",
    val unread: Boolean = false,
)

data class Child(
    val id: Int,                // Schüler-ID in WebUntis
    val name: String,
    val classId: Int = 0,
    val className: String = "",
)

data class ChildData(
    val child: Child,
    val lessons: List<Lesson> = emptyList(),
    val homework: List<Homework> = emptyList(),
    val exams: List<Exam> = emptyList(),
    val classreg: List<ClassregItem> = emptyList(),
    val errors: Map<String, String> = emptyMap(),   // Bereich → Fehlermeldung
    val errorsReport: Map<String, String> = emptyMap(),   // Bereich → fester Text für die Diagnose
)

data class AccountData(
    val children: List<ChildData> = emptyList(),
    val messages: List<Message> = emptyList(),
    val messagesError: String = "",
    val messagesErrorReport: String = "",   // fester Text für die Diagnose
    val fetchedAt: Long = 0,    // Millisekunden seit 1970 (Python: Sekunden)
    val error: String = "",     // Kontofehler (Anmeldung, Netz)
    val errorCode: Int = 0,
    val serverVersion: String = "",   // WebUntis-Version der Schule („2027.5.4“), leer = unbekannt
) {
    /** Falsche Zugangsdaten bzw. Schule: keine automatischen Wiederholungen (Kontosperre vermeiden). */
    val credentialsRejected: Boolean get() = errorCode == -8504 || errorCode == -8500
}

data class OverviewItem(
    val date: Int,
    val time: Int,
    val prio: Int,              // 0 = am wichtigsten
    val kind: String,           // "news", "message", "cancel", "change", "exam", "homework", "absence", "entry"
    val title: String,
    val detail: String = "",
    val child: String = "",
    val source: String = "",    // Zugang, aus dem der Eintrag kommt (RFB-22); "" = unbekannt
)

/**
 * Eine Zeile von „Nächste Stunde“ (NextRow in linux/untis.py). key: now, pause, next, after. [roomAccent]: „change“ bei
 * geändertem Raum, sonst leer. [sign] ✗ bei Entfall, ⇄ bei einer Änderung – immer mit dem Wort in [change] (Grundsatz 3).
 * [whenText]: „2. Stunde, bis 09:35“, „bis 09:50“, „1. Stunde 07:50“, „morgen 07:50“ – oder leer. [start]/[end] als hmm (745 = 07:45); bei der
 * Pause ist start der Beginn der nächsten Stunde und end 0.
 */
data class NextRow(
    val key: String, val label: String, val subject: String = "", val teacher: String = "", val room: String = "",
    val roomAccent: String = "", val strike: Boolean = false, val sign: String = "", val change: String = "",
    val whenText: String = "", val date: Int = 0, val start: Int = 0, val end: Int = 0,
)

/**
 * Was „Nächste Stunde“ zeigt (NextView in linux/untis.py). state: before, now, pause, after, none. [head]: Überschrift bei after
 * und none, sonst leer. [stand]: „Stand 09:12“ (leer ohne Abruf), [standOld]: ab dem Vortag (die kleinen Formen zeigen es nur dann).
 */
data class NextView(val state: String, val head: String = "", val rows: List<NextRow> = emptyList(),
                    val stand: String = "", val standOld: Boolean = false)

data class DayView(
    val date: LocalDate,
    val isToday: Boolean,
    val title: String,
    val dateText: String,
    val lessons: List<Lesson>,
)

data class SchoolInfo(
    val displayName: String,
    val loginName: String,
    val server: String,
    val serverUrl: String,
    val address: String,
)
