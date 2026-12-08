package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject
import java.math.BigDecimal
import java.math.BigInteger
import java.time.LocalDateTime
import java.time.temporal.ChronoUnit

/** Eine aufgezeichnete Antwort für die Diagnose: was (Pfad oder "rpc:Methode"), HTTP-Status, Inhalt. */
class TraceEntry(val what: String, val status: Int, val payload: Any?)

/*
 * Diagnose – Port von cmd_diagnose (linux/stundenplan.py) und anonymize, KEEP_STRING_KEYS, ENUM_RE, DATE_RE
 * (linux/untis.py, Abschnitt „Diagnose“). Dieselben Regeln und dasselbe JSON-Format (version 2), damit sich eine
 * Diagnose von jeder Plattform gleich auswerten lässt. Testfälle für alle Plattformen:
 * src/test/resources/diagnose/anonymisieren.json.
 *
 * SI-7: Der Bericht enthält nur Aufbau und Aufzählungswerte der Serverantworten.
 *  1. Texte werden zu „<Text, N Zeichen>“ (N = Unicode-Codepunkte); behalten werden nur "", "true", "false",
 *     Datums- und Zeitformen (DATE_RE) und Aufzählungswerte unter KEEP_STRING_KEYS (ENUM_RE).
 *  2. Zahlen > 0 unter "id" oder unter Schlüsseln, die auf Id/id/ID/Ids/ids/IDs enden, und Objektschlüssel aus nur
 *     ASCII-Ziffern werden durch Ersatznummern 1, 2, 3 … ersetzt (gleiche Zahl = gleiche Nummer im ganzen
 *     Bericht). Zahlen bis 0 bleiben.
 *  3. Werte unter Schlüsseln mit „birth“ werden „<Datum>“ (null, true, false bleiben).
 *  4. Listen: die ersten 3 Einträge, dann „… N Einträge insgesamt“; tiefer als 12 Ebenen: „…“.
 * Fehler stehen nur als fester Text „<Code>: <fester Text>“ im Bericht (UntisException.report), nie als Text vom
 * Server, aus der Ausnahme oder mit Werten aus dem Zugang. Weder Passwort noch Token noch Sitzungsschlüssel
 * kommen hinein. Es wird keine Datei geschrieben (SI-6): der Bericht steht nur im Dialog und geht auf Wunsch
 * über „Teilen“ weiter.
 */
object Diagnose {
    const val VERSION = 2

    /** Werte dieser Schlüssel sind Aufzählungen, keine persönlichen Texte. */
    val KEEP_STRING_KEYS = setOf(
        "type", "status", "code", "lstype", "cellState", "roles", "errorCode", "dateRangeType",
        "availableTimetables", "icons", "excuseStatus", "resourceType", "lessonType", "activityType",
        "views", "permissions", "messageKey", "role", "timetableType", "layout",
    )

    /** Ein Aufzählungswert: nur A-Z a-z 0-9 _ -, 1 bis 40 Zeichen (kein Punkt, kein Doppelpunkt, kein Leerzeichen). */
    private val ENUM_RE = Regex("[A-Za-z0-9_-]{1,40}")

    /** Den Wert nur zurückgeben, wenn er ein Aufzählungswert ist (SI-7: nie freier Text vom Server), sonst "". */
    fun enumOr(v: String?): String = if (v != null && ENUM_RE.matches(v)) v else ""

    /** Datum, Datum mit Uhrzeit und Zone, Uhrzeit – nur ASCII-Ziffern, der ganze Text (Sekundenbruchteil 1 bis 9 Stellen). */
    private val DATE_RE = Regex(
        "[0-9]{4}-[0-9]{2}-[0-9]{2}([T ][0-9]{2}:[0-9]{2}(:[0-9]{2}(\\.[0-9]{1,9})?)?)?(Z|[+-][0-9]{2}:?[0-9]{2})?" +
            "|[0-9]{1,2}:[0-9]{2}(:[0-9]{2})?"
    )
    private val DIGITS_RE = Regex("[0-9]+")

    private const val HEAD_CHARS = 500

    /** Die ersten 500 Zeichen (Python: text[:500]) – Antworttext eines Fehlers, nur als Text zu ersetzen. */
    fun head(text: String): String {
        val n = text.codePointCount(0, text.length)
        return if (n <= HEAD_CHARS) text else text.substring(0, text.offsetByCodePoints(0, HEAD_CHARS))
    }

    private fun isIdKey(key: String): Boolean =
        key == "id" || listOf("Id", "id", "ID", "Ids", "ids", "IDs").any { key.endsWith(it) }

    /**
     * Der Wert einer Zahl als Vergleichsschlüssel: Ziffern ohne führende und nachgestellte Nullen, dazu der Zehnerexponent
     * ("1234", 1234.0, 1234e0, 1.234e3 und der Ziffern-Schlüssel "01234" sind alle "1234e0"; 1.5 ist "15e-1", Null "0").
     * Nie ausgeschrieben: 1e999999999 bleibt "1e999999999". Gleicher Schlüssel genau dann, wenn der Wert
     * mathematisch gleich ist (ohne Rundung). [positive]: größer als 0.
     */
    private class NumKey(val negative: Boolean, digits: String, exp: BigInteger) {
        val zero: Boolean
        val key: String
        init {
            val d = digits.trimStart('0')
            val t = d.trimEnd('0')
            zero = t.isEmpty()
            key = if (zero) "0" else "${t}e${exp.add(BigInteger.valueOf((d.length - t.length).toLong()))}"
        }
        val positive: Boolean get() = !negative && !zero
    }

    /** Aus dem Text einer JSON-Zahl oder einer Ziffernfolge ("-12.5e3", "007"). */
    private fun numKey(text: String): NumKey {
        val m = Regex("(-?)([0-9]*)(?:\\.([0-9]*))?(?:[eE]([+-]?[0-9]+))?").matchEntire(text)!!
        val frac = m.groupValues[3]
        val exp = (m.groupValues[4].ifEmpty { "0" }.removePrefix("+")).let { BigInteger(it) }
        return NumKey(m.groupValues[1] == "-", m.groupValues[2] + frac, exp.subtract(BigInteger.valueOf(frac.length.toLong())))
    }

    private fun numKey(n: Number): NumKey? = when (n) {
        is JsonNumber -> numKey(n.text)
        is BigInteger -> NumKey(n.signum() < 0, n.abs().toString(), BigInteger.ZERO)
        is BigDecimal -> NumKey(n.signum() < 0, n.unscaledValue().abs().toString(), BigInteger.valueOf(-n.scale().toLong()))
        is Double, is Float -> if (n.toDouble().isFinite()) numKey(BigDecimal(n.toDouble().toString())) else null
        else -> numKey(BigDecimal.valueOf(n.toLong()))
    }

    /** Für Tests: der Vergleichsschlüssel einer Zahl (null: keine Zahl oder nicht endlich). */
    internal fun valueKey(n: Any?): String? = when (n) {
        is JsonNumber -> numKey(n.text).let { (if (it.negative && !it.zero) "-" else "") + it.key }
        is Number -> numKey(n)?.let { (if (it.negative && !it.zero) "-" else "") + it.key }
        else -> null
    }

    /** Eine Zahl, die nicht ersetzt wird, wie org.json sie schreiben kann (dort ist alles außerhalb von double verboten). */
    private fun keepNumber(n: Any): Any {
        if (n !is JsonNumber) return n
        return try {
            val d = BigDecimal(n.text)
            val f = d.toDouble()
            if (f.isFinite() && (f != 0.0 || d.signum() == 0)) d else n.text   // wie die Referenz: sonst der Text des Wertes
        } catch (_: NumberFormatException) { n.text }
    }

    /**
     * Struktur und Aufzählungswerte behalten, Texte, Namen und Kennungen ersetzen, Listen auf 3 Einträge kürzen –
     * so lässt sich die Antwort auswerten, ohne persönliche Daten. [ids] ordnet Kennungen ihren Ersatznummern zu;
     * für einen ganzen Bericht dieselbe Tabelle übergeben (sonst beginnt jeder Aufruf bei 1).
     * Eingabe: JSONObject, JSONArray, Map, List, String, Zahl, Boolean oder null/JSONObject.NULL (Map und List
     * erlauben Tests mit geordneten Objekten auf der JVM). Ausgabe: JSONObject, JSONArray, String, Zahl, Boolean
     * oder JSONObject.NULL.
     */
    fun anonymize(v: Any?, key: String = "", depth: Int = 0, ids: MutableMap<String, Int> = HashMap()): Any {
        fun alias(text: String): Int = ids.getOrPut(text) { ids.size + 1 }
        // Ein Objektschlüssel aus nur ASCII-Ziffern ist eine Kennung (führende Nullen zählen nicht).
        fun newKey(k: String): String =
            if (DIGITS_RE.matches(k)) alias(numKey(k).key).toString() else k

        if (depth > 12) return "…"
        val isNull = v == null || v == JSONObject.NULL
        if ("birth" in key.lowercase() && !isNull && v !is Boolean) return "<Datum>"
        return when {
            isNull -> JSONObject.NULL
            v is JSONObject -> JSONObject().also { out ->
                for (k in v.keys()) { val nk = newKey(k); out.put(nk, anonymize(v.opt(k), k, depth + 1, ids)) }
            }
            v is Map<*, *> -> JSONObject().also { out ->
                for ((k, x) in v) { val nk = newKey(k.toString()); out.put(nk, anonymize(x, k.toString(), depth + 1, ids)) }
            }
            v is JSONArray -> JSONArray().also { out ->
                for (i in 0 until minOf(v.length(), 3)) out.put(anonymize(v.opt(i), key, depth + 1, ids))
                if (v.length() > 3) out.put("… ${v.length()} Einträge insgesamt")
            }
            v is List<*> -> JSONArray().also { out ->
                for (x in v.take(3)) out.put(anonymize(x, key, depth + 1, ids))
                if (v.size > 3) out.put("… ${v.size} Einträge insgesamt")
            }
            v is String ->
                if ((key in KEEP_STRING_KEYS && ENUM_RE.matches(v)) || DATE_RE.matches(v) || v == "" || v == "true" || v == "false") v
                else "<Text, ${v.codePointCount(0, v.length)} Zeichen>"
            v is Number || v is JsonNumber -> {
                val k = if (v is JsonNumber) numKey(v.text) else numKey(v as Number)
                if (k != null && k.positive && isIdKey(key)) alias(k.key) else keepNumber(v)   // Zahlen bis 0 bleiben
            }
            else -> v!!   // Wahrheitswerte
        }
    }

    /**
     * Ein Zugang im Bericht. [fetch] ruft den Zugang ab und füllt dabei die Liste mit den Antworten;
     * Fehler werden – wie unter Linux – als Eintrag „error“ festgehalten, die bis dahin aufgezeichneten
     * Antworten bleiben im Bericht. Ein Fehler steht nur als fester Text da (UntisException.report); bei jedem
     * anderen nur der Name der Fehlerklasse, nie ihre Nachricht (SI-7).
     * [ids]: dieselbe Tabelle für alle Zugänge eines Berichts.
     */
    fun accountEntry(
        number: Int, ids: MutableMap<String, Int>, fetch: (MutableList<TraceEntry>) -> AccountData,
    ): JSONObject {
        val trace = ArrayList<TraceEntry>()
        val entry = JSONObject().put("account", number).put("error", JSONObject.NULL)
        try {
            val data = fetch(trace)
            entry.put("children", data.children.size)
            entry.put("sectionErrors", JSONArray().also { list ->
                for (cd in data.children) list.put(JSONObject().also { o -> for ((k, v) in cd.errorsReport) o.put(k, v) })
            })
            entry.put("messagesError", data.messagesErrorReport)
        } catch (e: UntisException) {
            entry.put("error", e.report())
        } catch (e: Exception) {
            entry.put("error", foreignError(e))
        }
        try {
            entry.put("calls", JSONArray().also { calls ->
                for (t in trace) calls.put(JSONObject().put("what", t.what).put("status", t.status).put("body", anonymize(t.payload, ids = ids)))
            })
        } catch (e: Exception) {   // kein Inhalt in die Meldung; die übrigen Zugänge laufen weiter (wie cmd_diagnose)
            failAnonymizing(entry, e)
        } catch (e: StackOverflowError) {
            failAnonymizing(entry, e)
        }
        return entry
    }

    private fun failAnonymizing(entry: JSONObject, e: Throwable) {
        entry.put("calls", JSONArray())
        if (entry.isNull("error")) entry.put("error", foreignError(e))
    }

    /** Fehlertext der Diagnose für eine fremde Ausnahme: nur der Name des Typs (SI-7). */
    fun foreignError(e: Throwable): String = "0: ${e.javaClass.simpleName}"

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

    /** Wenn die Diagnose scheitert: dieser feste Satz, nichts aus der Ausnahme (SI-7). */
    const val FAILED = "Die Diagnose konnte nicht erstellt werden."

    /** Knopf „Kopieren“ der Versionen: wird für [COPIED_MS] zu „Kopiert“ (wie unter Linux, Mac, iPhone und Windows). */
    const val COPY = "Kopieren"
    const val COPIED = "Kopiert"
    const val COPIED_MS = 2000L

    /** Hinweis nach dem Erstellen (Wortlaut wie unter Linux). */
    const val NOTE = "Enthalten sind Aufbau und Statuswerte der Serverantworten; Namen und Texte sind durch " +
        "Platzhalter ersetzt, Kennungen durch fortlaufende Nummern. Bitte vor dem Weitergeben kurz durchsehen."
}
