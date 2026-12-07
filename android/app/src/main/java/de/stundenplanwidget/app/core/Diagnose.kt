package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject
import java.time.LocalDateTime
import java.time.temporal.ChronoUnit

/** Eine aufgezeichnete Antwort für die Diagnose: was (Pfad oder "rpc:Methode"), HTTP-Status, Inhalt. */
class TraceEntry(val what: String, val status: Int, val payload: Any?)

/*
 * Diagnose – Port von cmd_diagnose (linux/stundenplan.py) und anonymize, KEEP_STRING_KEYS, DATE_RE
 * (linux/untis.py, Abschnitt „Diagnose“). Dieselben Regeln und dasselbe JSON-Format (version 2),
 * damit sich eine Diagnose von jeder Plattform gleich auswerten lässt.
 *
 * SI-7: Der Bericht enthält nur Aufbau und Aufzählungswerte der Serverantworten. Texte und Namen
 * werden durch „<Text, N Zeichen>“ ersetzt, Listen auf 3 Einträge gekürzt. Weder Passwort noch
 * Token noch Sitzungsschlüssel kommen hinein (sie stehen nicht in den aufgezeichneten Antworten
 * oder werden als Text ersetzt).
 */
object Diagnose {
    const val VERSION = 2

    /** Werte dieser Schlüssel sind Aufzählungen, keine persönlichen Texte. */
    val KEEP_STRING_KEYS = setOf(
        "type", "status", "code", "lstype", "cellState", "roles", "errorCode", "dateRangeType",
        "availableTimetables", "icons", "excuseStatus", "resourceType", "lessonType", "activityType",
        "views", "permissions", "messageKey", "role", "timetableType", "layout",
    )

    /**
     * Datum, Datum mit Uhrzeit und Zone, Uhrzeit. `\p{Nd}` statt `\d`: dieselben Ziffern wie in Python, auf der
     * JVM wie unter Android (dessen ICU-Regex kennt `(?U)` nicht); `\n?`: Pythons `$` erlaubt ein Zeilenende.
     */
    private val DATE_RE = Regex("""(?:\p{Nd}{4}-\p{Nd}{2}-\p{Nd}{2}(?:[T ][\p{Nd}:.]+)?(?:Z|[+-]\p{Nd}{2}:?\p{Nd}{2})?|\p{Nd}{1,2}:\p{Nd}{2}(?::\p{Nd}{2})?)\n?""")

    private const val HEAD_CHARS = 500

    /** Die ersten 500 Zeichen (Python: text[:500]) – Antworttext eines Fehlers, nur als Text zu ersetzen. */
    fun head(text: String): String {
        val n = text.codePointCount(0, text.length)
        return if (n <= HEAD_CHARS) text else text.substring(0, text.offsetByCodePoints(0, HEAD_CHARS))
    }

    /**
     * Struktur und Aufzählungswerte behalten, Texte und Namen durch Platzhalter ersetzen, Listen auf
     * 3 Einträge kürzen – so lässt sich die Antwort auswerten, ohne persönliche Daten.
     * Liefert JSONObject, JSONArray, String, Zahl, Boolean oder JSONObject.NULL.
     */
    fun anonymize(v: Any?, key: String = "", depth: Int = 0): Any {
        if (depth > 12) return "…"
        return when (v) {
            null, JSONObject.NULL -> JSONObject.NULL
            is JSONObject -> JSONObject().also { out ->
                for (k in v.keys()) out.put(k, anonymize(v.opt(k), k, depth + 1))
            }
            is JSONArray -> JSONArray().also { out ->
                for (i in 0 until minOf(v.length(), 3)) out.put(anonymize(v.opt(i), key, depth + 1))
                if (v.length() > 3) out.put("… ${v.length()} Einträge insgesamt")
            }
            is String ->
                if (key in KEEP_STRING_KEYS || DATE_RE.matches(v) || v == "" || v == "true" || v == "false") v
                else "<Text, ${v.codePointCount(0, v.length)} Zeichen>"
            else -> v   // Zahlen und Wahrheitswerte
        }
    }

    /**
     * Ein Zugang im Bericht. [fetch] ruft den Zugang ab und füllt dabei die Liste mit den Antworten;
     * Fehler werden – wie unter Linux – als Eintrag „error“ festgehalten, die bis dahin
     * aufgezeichneten Antworten bleiben im Bericht. Bei unerwarteten Fehlern steht nur der Name
     * der Fehlerklasse da, nie ihre Nachricht (SI-7).
     */
    fun accountEntry(number: Int, fetch: (MutableList<TraceEntry>) -> AccountData): JSONObject {
        val trace = ArrayList<TraceEntry>()
        val entry = JSONObject().put("account", number).put("error", JSONObject.NULL)
        try {
            val data = fetch(trace)
            entry.put("children", data.children.size)
            entry.put("sectionErrors", JSONArray().also { list ->
                for (cd in data.children) list.put(JSONObject().also { o -> for ((k, v) in cd.errors) o.put(k, v) })
            })
            entry.put("messagesError", data.messagesError)
        } catch (e: UntisException) {
            entry.put("error", "${e.code}: ${e.message}")
        } catch (e: Exception) {
            entry.put("error", "Interner Fehler: ${e.javaClass.simpleName}")
        }
        entry.put("calls", JSONArray().also { calls ->
            for (t in trace) calls.put(JSONObject().put("what", t.what).put("status", t.status).put("body", anonymize(t.payload)))
        })
        return entry
    }

    /**
     * Der ganze Bericht als Text (Einrückung 1 wie unter Linux). Androids org.json schreibt jeden
     * Schrägstrich als `\/`; das ist gültiges JSON, liest sich aber schlecht – und ein Schrägstrich
     * steht dort nie anders (ein Rückwärtsschrägstrich davor wäre `\\\/`, bleibt also erhalten).
     */
    fun report(accounts: List<JSONObject>, now: LocalDateTime = LocalDateTime.now()): String =
        JSONObject().put("version", VERSION)
            .put("created", now.truncatedTo(ChronoUnit.MINUTES).toString())
            .put("accounts", JSONArray(accounts))
            .toString(1).replace("\\/", "/")

    /** Hinweis nach dem Erstellen (Wortlaut wie unter Linux). */
    const val NOTE = "Enthalten sind Aufbau und Statuswerte der Serverantworten; Namen und Texte sind durch " +
        "Platzhalter ersetzt. Bitte vor dem Weitergeben kurz durchsehen."
}
